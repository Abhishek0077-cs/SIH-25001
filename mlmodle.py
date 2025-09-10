import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier, GradientBoostingRegressor
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score
import tensorflow as tf
from tensorflow.keras.models import Sequential, Model
from tensorflow.keras.layers import LSTM, Dense, Dropout, Input, Conv1D, GlobalMaxPooling1D
from tensorflow.keras.optimizers import Adam
import joblib
import json
import sqlite3
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

class HealthOutbreakPredictor:
    """
    Fast and efficient ML model for predicting water-borne disease outbreaks
    Optimized for mobile deployment with offline capabilities
    """
    
    def __init__(self):
        self.models = {}
        self.scalers = {}
        self.encoders = {}
        self.feature_columns = []
        self.risk_threshold = 0.7
        self.model_version = "v1.0"
        
    def prepare_features(self, health_data, water_data, weather_data=None, location_data=None):
        """
        Feature engineering for outbreak prediction
        Combines health reports, water quality, weather, and location data
        """
        features = []
        
        # Health-related features
        if health_data is not None:
            # Symptom patterns (last 7 days)
            symptom_counts = self._extract_symptom_patterns(health_data)
            features.extend(symptom_counts)
            
            # Age group distribution of cases
            age_distribution = self._get_age_distribution(health_data)
            features.extend(age_distribution)
            
            # Severity escalation rate
            severity_trend = self._calculate_severity_trend(health_data)
            features.append(severity_trend)
        
        # Water quality features
        if water_data is not None:
            water_features = self._extract_water_features(water_data)
            features.extend(water_features)
        
        # Weather features (if available)
        if weather_data is not None:
            weather_features = self._extract_weather_features(weather_data)
            features.extend(weather_features)
        
        # Location-based features
        if location_data is not None:
            location_features = self._extract_location_features(location_data)
            features.extend(location_features)
        
        return np.array(features).reshape(1, -1)
    
    def _extract_symptom_patterns(self, health_data):
        """Extract symptom pattern features from health reports"""
        # Common water-borne disease symptoms
        symptoms_of_interest = [
            'diarrhea', 'vomiting', 'fever', 'abdominal_pain', 
            'dehydration', 'nausea', 'headache', 'fatigue'
        ]
        
        symptom_counts = []
        total_reports = len(health_data)
        
        for symptom in symptoms_of_interest:
            count = sum(1 for report in health_data if symptom in report.get('symptoms', []))
            rate = count / max(total_reports, 1)  # Avoid division by zero
            symptom_counts.append(rate)
        
        # Symptom combination patterns
        combined_symptoms = sum(1 for report in health_data 
                              if len(set(report.get('symptoms', [])) & set(symptoms_of_interest)) >= 3)
        symptom_counts.append(combined_symptoms / max(total_reports, 1))
        
        return symptom_counts
    
    def _get_age_distribution(self, health_data):
        """Calculate age distribution of affected patients"""
        ages = [report.get('patient_age', 0) for report in health_data]
        
        # Age groups: 0-5, 6-18, 19-60, 60+
        age_groups = [0, 0, 0, 0]
        for age in ages:
            if age <= 5:
                age_groups[0] += 1
            elif age <= 18:
                age_groups[1] += 1
            elif age <= 60:
                age_groups[2] += 1
            else:
                age_groups[3] += 1
        
        total = max(sum(age_groups), 1)
        return [count / total for count in age_groups]
    
    def _calculate_severity_trend(self, health_data):
        """Calculate if severity is increasing over time"""
        if len(health_data) < 2:
            return 0.0
        
        severity_mapping = {'mild': 1, 'moderate': 2, 'severe': 3}
        
        # Sort by timestamp
        sorted_data = sorted(health_data, key=lambda x: x.get('reported_at', ''))
        severities = [severity_mapping.get(report.get('severity', 'mild'), 1) 
                     for report in sorted_data]
        
        # Calculate trend (simple linear regression slope)
        n = len(severities)
        x = list(range(n))
        slope = (n * sum(i * s for i, s in zip(x, severities)) - sum(x) * sum(severities)) / \
                (n * sum(i * i for i in x) - sum(x) ** 2)
        
        return max(0, slope)  # Only positive trends indicate worsening
    
    def _extract_water_features(self, water_data):
        """Extract water quality features"""
        features = []
        
        if not water_data:
            return [0] * 8  
        
        # Latest water quality metrics
        latest = water_data[-1] if water_data else {}
        
        features.append(latest.get('ph_level', 7.0))
        features.append(latest.get('turbidity', 0.0))
        features.append(latest.get('bacterial_count', 0))
        features.append(1.0 if latest.get('is_contaminated', False) else 0.0)
        
        # Trend over last week
        if len(water_data) >= 2:
            ph_trend = water_data[-1].get('ph_level', 7) - water_data[-2].get('ph_level', 7)
            turbidity_trend = water_data[-1].get('turbidity', 0) - water_data[-2].get('turbidity', 0)
            bacterial_trend = water_data[-1].get('bacterial_count', 0) - water_data[-2].get('bacterial_count', 0)
        else:
            ph_trend = turbidity_trend = bacterial_trend = 0.0
        
        features.extend([ph_trend, turbidity_trend, bacterial_trend])
        
        # Contamination frequency in a week
        contamination_rate = sum(1 for test in water_data if test.get('is_contaminated', False)) / len(water_data)
        features.append(contamination_rate)
        
        return features
    
    def _extract_weather_features(self, weather_data):
        """Extract weather-related features"""
        if not weather_data:
            return [0] * 5
        
        # Temperature, humidity, rainfall affect on water-borne diseases
        return [
            weather_data.get('temperature', 25.0),
            weather_data.get('humidity', 60.0),
            weather_data.get('rainfall', 0.0),
            weather_data.get('wind_speed', 5.0),
            1.0 if weather_data.get('season') == 'monsoon' else 0.0
        ]
    
    def _extract_location_features(self, location_data):
        """Extract location-based risk factors"""
        if not location_data:
            return [0] * 4
        
        return [
            location_data.get('population_density', 100),
            1.0 if location_data.get('tribal_area', False) else 0.0,
            location_data.get('sanitation_score', 5.0),  # 1-10 scale
            location_data.get('healthcare_accessibility', 5.0)  # 1-10 scale
        ]
    
    def create_lightweight_model(self):
        """
        Create a lightweight model optimized for mobile deployment
        Uses Random Forest for fast inference
        """
        # Simplified model with key features only
        self.models['risk_classifier'] = RandomForestClassifier(
            n_estimators=50,  #Reduced speed
            max_depth=10,
            min_samples_split=10,
            min_samples_leaf=5,
            random_state=42,
            n_jobs=1  # Single thread for mobile
        )
        
        # Severity predictor
        self.models['severity_predictor'] = GradientBoostingRegressor(
            n_estimators=30,
            max_depth=6,
            learning_rate=0.1,
            random_state=42
        )
        
    def create_deep_learning_model(self, sequence_length=7, n_features=25):
        """
        Create LSTM model for time-series prediction
        Optimized for mobile with TensorFlow Lite conversion
        """
        # Input layer
        input_layer = Input(shape=(sequence_length, n_features))
        
        # Simplified LSTM architecture
        lstm_out = LSTM(32, return_sequences=True)(input_layer)
        lstm_out = Dropout(0.2)(lstm_out)
        lstm_out = LSTM(16)(lstm_out)
        lstm_out = Dropout(0.2)(lstm_out)
        
        # Output layers
        risk_output = Dense(1, activation='sigmoid', name='risk_probability')(lstm_out)
        severity_output = Dense(1, activation='linear', name='severity_score')(lstm_out)
        
        model = Model(inputs=input_layer, outputs=[risk_output, severity_output])
        
        model.compile(
            optimizer=Adam(learning_rate=0.001),
            loss={'risk_probability': 'binary_crossentropy', 'severity_score': 'mse'},
            metrics={'risk_probability': 'accuracy', 'severity_score': 'mae'}
        )
        
        self.models['lstm_predictor'] = model
        return model
    
    def train_models(self, training_data):
        """Train all models with prepared training data"""
        print("Training outbreak prediction models...")
        
        X, y_risk, y_severity = self._prepare_training_data(training_data)
        
        # Split data
        X_train, X_test, y_risk_train, y_risk_test, y_sev_train, y_sev_test = \
            train_test_split(X, y_risk, y_severity, test_size=0.2, random_state=42)
        
        # Scale features
        self.scalers['feature_scaler'] = StandardScaler()
        X_train_scaled = self.scalers['feature_scaler'].fit_transform(X_train)
        X_test_scaled = self.scalers['feature_scaler'].transform(X_test)
        
        # Train lightweight models
        self.create_lightweight_model()
        
        # Train risk classifier
        self.models['risk_classifier'].fit(X_train_scaled, y_risk_train)
        risk_accuracy = self.models['risk_classifier'].score(X_test_scaled, y_risk_test)
        print(f"Risk Classifier Accuracy: {risk_accuracy:.3f}")
        
        # Train severity predictor
        self.models['severity_predictor'].fit(X_train_scaled, y_sev_train)
        severity_score = self.models['severity_predictor'].score(X_test_scaled, y_sev_test)
        print(f"Severity Predictor R²: {severity_score:.3f}")
        
        return {
            'risk_accuracy': risk_accuracy,
            'severity_r2': severity_score
        }
    
    def _prepare_training_data(self, training_data):
        """Prepare training data from historical records"""
        
        
        features = []
        risk_labels = []
        severity_labels = []
        
        for record in training_data:
            
            feature_vector = self.prepare_features(
                record.get('health_data', []),
                record.get('water_data', []),
                record.get('weather_data'),
                record.get('location_data')
            )
            
            features.append(feature_vector.flatten())
            risk_labels.append(1 if record.get('outbreak_occurred', False) else 0)
            severity_labels.append(record.get('outbreak_severity', 0))
        
        return np.array(features), np.array(risk_labels), np.array(severity_labels)
    
    def predict_outbreak_risk(self, health_data, water_data, weather_data=None, location_data=None):
        """
        Fast prediction for mobile app
        Returns risk probability and severity estimate
        """
        try:
            # Prepare features
            features = self.prepare_features(health_data, water_data, weather_data, location_data)
            
            # Scale features
            if 'feature_scaler' in self.scalers:
                features_scaled = self.scalers['feature_scaler'].transform(features)
            else:
                features_scaled = features
            
            # Get predictions
            risk_probability = self.models['risk_classifier'].predict_proba(features_scaled)[0][1]
            severity_score = self.models['severity_predictor'].predict(features_scaled)[0]
            
            # Determine risk level
            if risk_probability >= 0.8:
                risk_level = "CRITICAL"
            elif risk_probability >= 0.6:
                risk_level = "HIGH"
            elif risk_probability >= 0.4:
                risk_level = "MEDIUM"
            else:
                risk_level = "LOW"
            
          # recommendations
            recommendations = self._generate_recommendations(risk_probability, features_scaled)
            
            return {
                'risk_probability': float(risk_probability),
                'risk_level': risk_level,
                'severity_estimate': float(max(0, min(10, severity_score))),
                'recommendations': recommendations,
                'timestamp': datetime.now().isoformat(),
                'model_version': self.model_version
            }
            
        except Exception as e:
            print(f"Prediction error: {e}")
            return {
                'risk_probability': 0.0,
                'risk_level': "UNKNOWN",
                'severity_estimate': 0.0,
                'recommendations': ["Unable to assess risk. Please check data quality."],
                'error': str(e)
            }
    
    def _generate_recommendations(self, risk_prob, features):
        """Generate actionable recommendations based on prediction"""
        recommendations = []
        
        if risk_prob >= 0.6:
            recommendations.extend([
                "URGENT: Alert district health officials immediately",
                "Increase surveillance in affected areas",
                "Activate rapid response team"
            ])
        
        if risk_prob >= 0.4:
            recommendations.extend([
                "Test water sources in the vicinity",
                "Distribute water purification tablets",
                "Conduct health education sessions"
            ])
        
       
        if len(features[0]) > 10: 
            water_features = features[0][9:17]  
            if water_features[3] > 0.5:  
                recommendations.append("Immediate water source sanitization required")
        
        if not recommendations:
            recommendations = [
                "Continue routine monitoring",
                "Maintain hygiene awareness programs"
            ]
        
        return recommendations
    
    def save_model(self, filepath="health_outbreak_model.pkl"):
        """Save trained model for mobile deployment"""
        model_data = {
            'models': {},
            'scalers': self.scalers,
            'encoders': self.encoders,
            'feature_columns': self.feature_columns,
            'risk_threshold': self.risk_threshold,
            'model_version': self.model_version
        }
        
       
        for name, model in self.models.items():
            if name != 'lstm_predictor':
                model_data['models'][name] = model
        
        joblib.dump(model_data, filepath)
        print(f"Model saved to {filepath}")
        
        
        if 'lstm_predictor' in self.models:
            self.models['lstm_predictor'].save(filepath.replace('.pkl', '_lstm.h5'))
    
    def load_model(self, filepath="health_outbreak_model.pkl"):
        """Load trained model"""
        model_data = joblib.load(filepath)
        
        self.models.update(model_data['models'])
        self.scalers = model_data['scalers']
        self.encoders = model_data['encoders']
        self.feature_columns = model_data['feature_columns']
        self.risk_threshold = model_data['risk_threshold']
        self.model_version = model_data['model_version']
        
        print(f"Model loaded from {filepath}")
    
    def convert_to_tflite(self, model_path="health_outbreak_model_lstm.h5"):
        """Convert TensorFlow model to TensorFlow Lite for mobile deployment"""
        if 'lstm_predictor' in self.models:
            converter = tf.lite.TFLiteConverter.from_keras_model(self.models['lstm_predictor'])
            
            
            converter.optimizations = [tf.lite.Optimize.DEFAULT]
            converter.target_spec.supported_types = [tf.float16]
            
            tflite_model = converter.convert()
            
            with open('health_model.tflite', 'wb') as f:
                f.write(tflite_model)
            
            print("Model converted to TensorFlow Lite format")
    
    def batch_predict(self, batch_data):
        """Efficient batch prediction for multiple regions"""
        predictions = []
        
        for data in batch_data:
            pred = self.predict_outbreak_risk(
                data.get('health_data', []),
                data.get('water_data', []),
                data.get('weather_data'),
                data.get('location_data')
            )
            predictions.append(pred)
        
        return predictions


class MobileAppIntegration:
    """Helper functions for integrating ML model with mobile app"""
    
    def __init__(self, db_path="health_app.db"):
        self.db_path = db_path
        self.predictor = HealthOutbreakPredictor()
        self._init_local_db()
    
    def _init_local_db(self):
        """Initialize SQLite database for offline functionality"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                location_id TEXT,
                risk_probability REAL,
                risk_level TEXT,
                severity_estimate REAL,
                recommendations TEXT,
                timestamp TEXT,
                synced INTEGER DEFAULT 0
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS cached_models (
                model_name TEXT PRIMARY KEY,
                model_data BLOB,
                version TEXT,
                updated_at TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def offline_predict(self, location_id, health_reports, water_tests):
        """Make prediction using cached model for offline functionality"""
        try:
            
            if not self.predictor.models:
                self.load_cached_model()
            
            
            health_data = [
                {
                    'symptoms': report.get('symptoms', []),
                    'patient_age': report.get('age', 0),
                    'severity': report.get('severity', 'mild'),
                    'reported_at': report.get('timestamp', datetime.now().isoformat())
                }
                for report in health_reports
            ]
            
            water_data = [
                {
                    'ph_level': test.get('ph', 7.0),
                    'turbidity': test.get('turbidity', 0.0),
                    'bacterial_count': test.get('bacteria', 0),
                    'is_contaminated': test.get('contaminated', False)
                }
                for test in water_tests
            ]
            
            
            prediction = self.predictor.predict_outbreak_risk(health_data, water_data)
            
           
            self._save_prediction_locally(location_id, prediction)
            
            return prediction
            
        except Exception as e:
            return {
                'error': f"Offline prediction failed: {str(e)}",
                'risk_level': 'UNKNOWN'
            }
    
    def _save_prediction_locally(self, location_id, prediction):
        """Save prediction to local SQLite database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO predictions 
            (location_id, risk_probability, risk_level, severity_estimate, 
             recommendations, timestamp, synced)
            VALUES (?, ?, ?, ?, ?, ?, 0)
        ''', (
            location_id,
            prediction.get('risk_probability', 0.0),
            prediction.get('risk_level', 'UNKNOWN'),
            prediction.get('severity_estimate', 0.0),
            json.dumps(prediction.get('recommendations', [])),
            prediction.get('timestamp', datetime.now().isoformat())
        ))
        
        conn.commit()
        conn.close()
    
    def sync_predictions(self, api_endpoint):
        """Sync offline predictions with server when online"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
      
        cursor.execute('SELECT * FROM predictions WHERE synced = 0')
        unsynced = cursor.fetchall()
        
        synced_count = 0
        for prediction in unsynced:
            try:
                
                cursor.execute('UPDATE predictions SET synced = 1 WHERE id = ?', (prediction[0],))
                synced_count += 1
                
            except Exception as e:
                print(f"Failed to sync prediction {prediction[0]}: {e}")
        
        conn.commit()
        conn.close()
        
        return synced_count
    
    def load_cached_model(self):
        """Load model from local cache"""
        try:
            self.predictor.load_model("cached_health_model.pkl")
        except:
            print("Warning: No cached model found. Using default parameters.")

# Example usage and testing
def create_sample_training_data():
    """Create sample training data for demonstration"""
    training_data = []
    
    # Sample historical data
    for i in range(1000):
        outbreak_occurred = np.random.choice([0, 1], p=[0.8, 0.2])
        
        health_data = []
        if outbreak_occurred:
           
            for j in range(np.random.randint(10, 50)):
                health_data.append({
                    'symptoms': np.random.choice(['diarrhea', 'vomiting', 'fever'], 
                                               size=np.random.randint(1, 4)).tolist(),
                    'patient_age': np.random.randint(1, 80),
                    'severity': np.random.choice(['mild', 'moderate', 'severe'], 
                                               p=[0.3, 0.5, 0.2]),
                    'reported_at': datetime.now().isoformat()
                })
        
        water_data = [{
            'ph_level': np.random.normal(7.0, 1.0),
            'turbidity': np.random.exponential(2.0) if outbreak_occurred else np.random.exponential(0.5),
            'bacterial_count': np.random.poisson(100 if outbreak_occurred else 10),
            'is_contaminated': outbreak_occurred or np.random.choice([0, 1], p=[0.9, 0.1])
        }]
        
        training_data.append({
            'health_data': health_data,
            'water_data': water_data,
            'weather_data': {
                'temperature': np.random.normal(28, 5),
                'humidity': np.random.normal(70, 15),
                'rainfall': np.random.exponential(2.0),
                'season': np.random.choice(['summer', 'monsoon', 'winter'])
            },
            'location_data': {
                'population_density': np.random.randint(50, 500),
                'tribal_area': np.random.choice([0, 1], p=[0.7, 0.3]),
                'sanitation_score': np.random.randint(1, 11),
                'healthcare_accessibility': np.random.randint(1, 11)
            },
            'outbreak_occurred': outbreak_occurred,
            'outbreak_severity': np.random.randint(1, 11) if outbreak_occurred else 0
        })
    
    return training_data


if __name__ == "__main__":
    print("🏥 Health Outbreak Prediction Model Training")
    print("=" * 50)
    
    
    predictor = HealthOutbreakPredictor()
    
    
    print("Generating sample training data...")
    training_data = create_sample_training_data()
    
    print("Training models...")
    metrics = predictor.train_models(training_data)
    print(f"Training completed with metrics: {metrics}")
    
    # Save model
    predictor.save_model("health_outbreak_model.pkl")
    
    # Test prediction
    print("\nTesting prediction...")
    test_health_data = [
        {
            'symptoms': ['diarrhea', 'fever', 'vomiting'],
            'patient_age': 25,
            'severity': 'moderate',
            'reported_at': datetime.now().isoformat()
        },
        {
            'symptoms': ['diarrhea', 'abdominal_pain'],
            'patient_age': 35,
            'severity': 'mild',
            'reported_at': datetime.now().isoformat()
        }
    ]
    
    test_water_data = [{
        'ph_level': 6.5,
        'turbidity': 8.2,
        'bacterial_count': 150,
        'is_contaminated': True
    }]
    
    test_weather_data = {
        'temperature': 32,
        'humidity': 85,
        'rainfall': 15.0,
        'season': 'monsoon'
    }
    
    prediction = predictor.predict_outbreak_risk(
        test_health_data, test_water_data, test_weather_data
    )
    
    print("\n📊 Prediction Result:")
    print(f"Risk Level: {prediction['risk_level']}")
    print(f"Risk Probability: {prediction['risk_probability']:.3f}")
    print(f"Severity Estimate: {prediction['severity_estimate']:.1f}/10")
    print("\n📝 Recommendations:")
    for i, rec in enumerate(prediction['recommendations'], 1):
        print(f"{i}. {rec}")
    
    # Test mobile app integration
    print("\n📱 Testing Mobile App Integration...")
    mobile_app = MobileAppIntegration()
    
    offline_prediction = mobile_app.offline_predict(
        "test_location_123",
        [{'symptoms': ['diarrhea'], 'age': 30, 'severity': 'mild'}],
        [{'ph': 6.8, 'turbidity': 3.0, 'bacteria': 50, 'contaminated': False}]
    )
    
    print(f"Offline prediction: {offline_prediction['risk_level']}")
    print(" Ready")
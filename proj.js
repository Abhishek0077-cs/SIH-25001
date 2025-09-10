import React, { useState, useEffect } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Smartphone,
  MessageSquare,
  Phone,
  Wifi,
  WifiOff,
  Users,
  BarChart3,
  Globe,
  Mic,
  Camera,
  RefreshCw,
  Signal,
  AlertCircle,
  CheckCircle,
  Clock,
  Download,
  Upload
} from "lucide-react";

// Mock components for demonstration
const MultilingualForm = ({ onSubmit, language }) => (
  <Card className="w-full">
    <CardHeader>
      <CardTitle className="flex items-center gap-2">
        <Globe className="w-5 h-5" />
        Multilingual Data Entry ({language})
      </CardTitle>
    </CardHeader>
    <CardContent>
      <div className="space-y-4">
        <input 
          className="w-full p-2 border rounded" 
          placeholder="Enter data in current language..."
        />
        <div className="flex gap-2">
          <Button onClick={() => onSubmit({ type: 'form', language })}>
            <Upload className="w-4 h-4 mr-2" />
            Submit
          </Button>
        </div>
      </div>
    </CardContent>
  </Card>
);

const SMSInterface = ({ onSend }) => (
  <Card className="w-full">
    <CardHeader>
      <CardTitle className="flex items-center gap-2">
        <MessageSquare className="w-5 h-5" />
        SMS Collection Interface
      </CardTitle>
    </CardHeader>
    <CardContent>
      <div className="space-y-4">
        <textarea 
          className="w-full p-2 border rounded h-24" 
          placeholder="SMS message content..."
        />
        <div className="flex gap-2">
          <Button onClick={() => onSend({ type: 'sms' })}>
            <MessageSquare className="w-4 h-4 mr-2" />
            Send SMS
          </Button>
        </div>
      </div>
    </CardContent>
  </Card>
);

const OfflineCapabilities = ({ isOnline, queuedItems }) => (
  <Card className="w-full">
    <CardHeader>
      <CardTitle className="flex items-center gap-2">
        {isOnline ? <Wifi className="w-5 h-5" /> : <WifiOff className="w-5 h-5" />}
        Offline Capabilities
      </CardTitle>
    </CardHeader>
    <CardContent>
      <div className="space-y-4">
        <div className="flex items-center gap-2">
          <Badge variant={isOnline ? "default" : "secondary"}>
            {isOnline ? "Online" : "Offline"}
          </Badge>
        </div>
        {queuedItems > 0 && (
          <div className="flex items-center gap-2">
            <Clock className="w-4 h-4" />
            <span>{queuedItems} items queued for sync</span>
          </div>
        )}
        <Button disabled={!isOnline}>
          <Download className="w-4 h-4 mr-2" />
          Sync Offline Data
        </Button>
      </div>
    </CardContent>
  </Card>
);

const DataQualityMonitor = ({ stats }) => (
  <Card className="w-full">
    <CardHeader>
      <CardTitle className="flex items-center gap-2">
        <BarChart3 className="w-5 h-5" />
        Data Quality Monitor
      </CardTitle>
    </CardHeader>
    <CardContent>
      <div className="grid grid-cols-2 gap-4">
        <div className="flex items-center gap-2">
          <CheckCircle className="w-4 h-4 text-green-500" />
          <span className="text-sm">Valid: {stats.valid || 0}</span>
        </div>
        <div className="flex items-center gap-2">
          <AlertCircle className="w-4 h-4 text-orange-500" />
          <span className="text-sm">Pending: {stats.pending || 0}</span>
        </div>
        <div className="flex items-center gap-2">
          <Signal className="w-4 h-4 text-blue-500" />
          <span className="text-sm">Quality Score: {stats.qualityScore || 0}%</span>
        </div>
        <div className="flex items-center gap-2">
          <Users className="w-4 h-4 text-purple-500" />
          <span className="text-sm">Total: {stats.total || 0}</span>
        </div>
      </div>
    </CardContent>
  </Card>
);

// Mock language hook
const useLanguage = () => ({
  t: (key) => key,
  currentLanguage: 'en'
});

const DataCollectionLayer = () => {
  const { t, currentLanguage } = useLanguage();
  const [collectionData, setCollectionData] = useState([
    { id: 1, collection_method: 'mobile', status: 'completed', timestamp: new Date() },
    { id: 2, collection_method: 'sms', status: 'pending', timestamp: new Date() },
    { id: 3, collection_method: 'voice', status: 'completed', timestamp: new Date() },
    { id: 4, collection_method: 'mobile', status: 'completed', timestamp: new Date() },
  ]);
  const [activeTab, setActiveTab] = useState("mobile");
  const [isLoading, setIsLoading] = useState(false);
  const [connectionStatus, setConnectionStatus] = useState("online");
  const [queuedItems, setQueuedItems] = useState(3);

  useEffect(() => {
    loadCollectionData();
    const cleanup = monitorConnectivity();
    return cleanup;
  }, []);

  const loadCollectionData = async () => {
    setIsLoading(true);
    try {
      // Simulate API call
      await new Promise(resolve => setTimeout(resolve, 1000));
      // Data is already set in useState for demo
    } catch (error) {
      console.error("Error loading collection data:", error);
    }
    setIsLoading(false);
  };

  const monitorConnectivity = () => {
    const updateStatus = () => {
      setConnectionStatus(navigator.onLine ? "online" : "offline");
    };

    // Check if window is available (for SSR compatibility)
    if (typeof window !== 'undefined') {
      window.addEventListener("online", updateStatus);
      window.addEventListener("offline", updateStatus);
      updateStatus();

      return () => {
        window.removeEventListener("online", updateStatus);
        window.removeEventListener("offline", updateStatus);
      };
    }

    return () => {}; // Return empty cleanup function if window is not available
  };

  const getMethodStats = () => {
    const stats = {};
    collectionData.forEach((item) => {
      if (item.collection_method) {
        stats[item.collection_method] = (stats[item.collection_method] || 0) + 1;
      }
    });
    return stats;
  };

  const getQualityStats = () => {
    const completed = collectionData.filter(item => item.status === 'completed').length;
    const pending = collectionData.filter(item => item.status === 'pending').length;
    return {
      valid: completed,
      pending: pending,
      total: collectionData.length,
      qualityScore: Math.round((completed / collectionData.length) * 100) || 0
    };
  };

  const handleFormSubmit = (data) => {
    const newItem = {
      id: Date.now(),
      collection_method: data.type,
      status: 'completed',
      timestamp: new Date(),
      language: data.language
    };
    setCollectionData(prev => [newItem, ...prev]);
  };

  const handleSMSSend = (data) => {
    const newItem = {
      id: Date.now(),
      collection_method: 'sms',
      status: 'pending',
      timestamp: new Date()
    };
    setCollectionData(prev => [newItem, ...prev]);
  };

  const isOnline = connectionStatus === "online";
  const methodStats = getMethodStats();
  const qualityStats = getQualityStats();

  return (
    <div className="min-h-screen bg-gray-50 p-4">
      <div className="max-w-7xl mx-auto space-y-6">
        {/* Header */}
        <Card>
          <CardHeader>
            <div className="flex justify-between items-center">
              <CardTitle className="text-2xl font-bold flex items-center gap-3">
                <Smartphone className="w-8 h-8 text-blue-600" />
                Data Collection Layer
              </CardTitle>
              <div className="flex items-center gap-4">
                <Badge variant={isOnline ? "default" : "destructive"} className="flex items-center gap-1">
                  {isOnline ? <Wifi className="w-3 h-3" /> : <WifiOff className="w-3 h-3" />}
                  {connectionStatus}
                </Badge>
                <Button 
                  variant="outline" 
                  onClick={loadCollectionData} 
                  disabled={isLoading}
                  className="flex items-center gap-2"
                >
                  <RefreshCw className={`w-4 h-4 ${isLoading ? 'animate-spin' : ''}`} />
                  Refresh
                </Button>
              </div>
            </div>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              <div className="text-center">
                <div className="text-2xl font-bold text-blue-600">{collectionData.length}</div>
                <div className="text-sm text-gray-500">Total Records</div>
              </div>
              <div className="text-center">
                <div className="text-2xl font-bold text-green-600">{methodStats.mobile || 0}</div>
                <div className="text-sm text-gray-500">Mobile Collections</div>
              </div>
              <div className="text-center">
                <div className="text-2xl font-bold text-purple-600">{methodStats.sms || 0}</div>
                <div className="text-sm text-gray-500">SMS Collections</div>
              </div>
              <div className="text-center">
                <div className="text-2xl font-bold text-orange-600">{queuedItems}</div>
                <div className="text-sm text-gray-500">Queued Items</div>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Main Tabs */}
        <Tabs value={activeTab} onValueChange={setActiveTab}>
          <TabsList className="grid w-full grid-cols-5">
            <TabsTrigger value="mobile" className="flex items-center gap-2">
              <Smartphone className="w-4 h-4" />
              Mobile
            </TabsTrigger>
            <TabsTrigger value="sms" className="flex items-center gap-2">
              <MessageSquare className="w-4 h-4" />
              SMS
            </TabsTrigger>
            <TabsTrigger value="voice" className="flex items-center gap-2">
              <Mic className="w-4 h-4" />
              Voice
            </TabsTrigger>
            <TabsTrigger value="offline" className="flex items-center gap-2">
              <WifiOff className="w-4 h-4" />
              Offline
            </TabsTrigger>
            <TabsTrigger value="analytics" className="flex items-center gap-2">
              <BarChart3 className="w-4 h-4" />
              Analytics
            </TabsTrigger>
          </TabsList>

          {/* Mobile Collection Tab */}
          <TabsContent value="mobile" className="space-y-6">
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <MultilingualForm onSubmit={handleFormSubmit} language={currentLanguage} />
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Camera className="w-5 h-5" />
                    Media Collection
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    <Button className="w-full flex items-center gap-2">
                      <Camera className="w-4 h-4" />
                      Capture Photo
                    </Button>
                    <Button variant="outline" className="w-full flex items-center gap-2">
                      <Mic className="w-4 h-4" />
                      Record Audio
                    </Button>
                  </div>
                </CardContent>
              </Card>
            </div>
          </TabsContent>

          {/* SMS Collection Tab */}
          <TabsContent value="sms" className="space-y-6">
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <SMSInterface onSend={handleSMSSend} />
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Phone className="w-5 h-5" />
                    Voice Collection
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    <Button className="w-full flex items-center gap-2">
                      <Phone className="w-4 h-4" />
                      Start Call Collection
                    </Button>
                    <div className="text-sm text-gray-500">
                      Configure phone numbers and call scripts for automated data collection.
                    </div>
                  </div>
                </CardContent>
              </Card>
            </div>
          </TabsContent>

          {/* Voice Collection Tab */}
          <TabsContent value="voice" className="space-y-6">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Mic className="w-5 h-5" />
                  Voice Data Collection
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <Button size="lg" className="w-full flex items-center gap-2">
                    <Mic className="w-5 h-5" />
                    Start Recording
                  </Button>
                  <div className="text-center text-sm text-gray-500">
                    Press and hold to record voice data
                  </div>
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          {/* Offline Capabilities Tab */}
          <TabsContent value="offline" className="space-y-6">
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <OfflineCapabilities isOnline={isOnline} queuedItems={queuedItems} />
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Download className="w-5 h-5" />
                    Sync Management
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    <div className="flex justify-between items-center">
                      <span className="text-sm">Auto-sync</span>
                      <Badge variant="outline">Enabled</Badge>
                    </div>
                    <div className="flex justify-between items-center">
                      <span className="text-sm">Last sync</span>
                      <Badge variant="outline">2 minutes ago</Badge>
                    </div>
                    <Button variant="outline" className="w-full">
                      <Upload className="w-4 h-4 mr-2" />
                      Force Sync Now
                    </Button>
                  </div>
                </CardContent>
              </Card>
            </div>
          </TabsContent>

          {/* Analytics Tab */}
          <TabsContent value="analytics" className="space-y-6">
            <DataQualityMonitor stats={qualityStats} />
            
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <Card>
                <CardHeader>
                  <CardTitle>Collection Methods</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-3">
                    {Object.entries(methodStats).map(([method, count]) => (
                      <div key={method} className="flex justify-between items-center">
                        <span className="capitalize">{method}</span>
                        <Badge variant="secondary">{count}</Badge>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle>Recent Activity</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-3">
                    {collectionData.slice(0, 5).map((item) => (
                      <div key={item.id} className="flex justify-between items-center text-sm">
                        <div className="flex items-center gap-2">
                          <Badge variant="outline" className="capitalize">
                            {item.collection_method}
                          </Badge>
                          <span>{item.status}</span>
                        </div>
                        <span className="text-gray-500">
                          {item.timestamp.toLocaleTimeString()}
                        </span>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            </div>
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
};

export default DataCollectionLayer;
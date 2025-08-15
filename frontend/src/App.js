import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { Card, CardContent, CardHeader, CardTitle } from './components/ui/card';
import { Button } from './components/ui/button';
import { Input } from './components/ui/input';
import { Label } from './components/ui/label';
import { Badge } from './components/ui/badge';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from './components/ui/dialog';
import { Tabs, TabsContent, TabsList, TabsTrigger } from './components/ui/tabs';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from './components/ui/select';
import { Progress } from './components/ui/progress';
import { Alert, AlertDescription } from './components/ui/alert';
import { 
  Shield, 
  AlertTriangle, 
  Activity, 
  Scan, 
  Brain, 
  Network, 
  Settings, 
  User, 
  LogOut, 
  Play, 
  Eye,
  TrendingUp,
  TrendingDown,
  Globe,
  Lock,
  Unlock,
  Zap,
  Target,
  Search,
  FileText,
  BarChart3
} from 'lucide-react';
import './App.css';

const API_BASE_URL = process.env.REACT_APP_BACKEND_URL || 'http://localhost:8001';

function App() {
  const [user, setUser] = useState(null);
  const [currentView, setCurrentView] = useState('dashboard');
  const [loading, setLoading] = useState(false);
  const [dashboardStats, setDashboardStats] = useState(null);
  const [scans, setScans] = useState([]);
  const [vulnerabilities, setVulnerabilities] = useState([]);
  const [trafficData, setTrafficData] = useState([]);
  const [aiAnalysis, setAiAnalysis] = useState(null);
  const [selectedScan, setSelectedScan] = useState(null);

  // Auth form states
  const [authMode, setAuthMode] = useState('login');
  const [authData, setAuthData] = useState({
    email: '',
    password: '',
    name: ''
  });

  // New scan form
  const [newScan, setNewScan] = useState({
    name: '',
    scan_type: 'nmap',
    target: ''
  });

  useEffect(() => {
    const token = localStorage.getItem('cipher101_token');
    const userData = localStorage.getItem('cipher101_user');
    
    if (token && userData) {
      setUser(JSON.parse(userData));
      axios.defaults.headers.common['Authorization'] = `Bearer ${token}`;
      fetchDashboardData();
    }
  }, []);

  const fetchDashboardData = async () => {
    try {
      const [statsResponse, scansResponse, vulnResponse, trafficResponse] = await Promise.all([
        axios.get(`${API_BASE_URL}/api/dashboard/stats`),
        axios.get(`${API_BASE_URL}/api/scans`),
        axios.get(`${API_BASE_URL}/api/vulnerabilities`),
        axios.get(`${API_BASE_URL}/api/traffic`)
      ]);

      setDashboardStats(statsResponse.data);
      setScans(scansResponse.data);
      setVulnerabilities(vulnResponse.data);
      setTrafficData(trafficResponse.data);
    } catch (error) {
      console.error('Error fetching dashboard data:', error);
    }
  };

  const handleAuth = async (e) => {
    e.preventDefault();
    setLoading(true);
    
    try {
      const endpoint = authMode === 'login' ? 'login' : 'register';
      const response = await axios.post(`${API_BASE_URL}/api/auth/${endpoint}`, authData);
      
      const { access_token, user: userData } = response.data;
      
      localStorage.setItem('cipher101_token', access_token);
      localStorage.setItem('cipher101_user', JSON.stringify(userData));
      axios.defaults.headers.common['Authorization'] = `Bearer ${access_token}`;
      
      setUser(userData);
      setAuthData({ email: '', password: '', name: '' });
      fetchDashboardData();
    } catch (error) {
      alert(error.response?.data?.detail || 'Authentication failed');
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('cipher101_token');
    localStorage.removeItem('cipher101_user');
    delete axios.defaults.headers.common['Authorization'];
    setUser(null);
    setCurrentView('dashboard');
    setDashboardStats(null);
  };

  const createScan = async (e) => {
    e.preventDefault();
    setLoading(true);
    
    try {
      await axios.post(`${API_BASE_URL}/api/scans`, newScan);
      setNewScan({ name: '', scan_type: 'nmap', target: '' });
      fetchDashboardData();
      alert('Scan created successfully!');
    } catch (error) {
      alert('Error creating scan');
    } finally {
      setLoading(false);
    }
  };

  const runAIAnalysis = async (scanId, analysisType = 'comprehensive') => {
    setLoading(true);
    try {
      const response = await axios.post(`${API_BASE_URL}/api/ai/analyze`, {
        scan_id: scanId,
        analysis_type: analysisType
      });
      setAiAnalysis(response.data);
      alert('AI Analysis completed!');
    } catch (error) {
      alert('AI Analysis failed');
    } finally {
      setLoading(false);
    }
  };

  const getSeverityColor = (severity) => {
    switch (severity) {
      case 'critical': return 'bg-red-500';
      case 'high': return 'bg-orange-500';
      case 'medium': return 'bg-yellow-500';
      case 'low': return 'bg-blue-500';
      default: return 'bg-gray-500';
    }
  };

  const getSeverityIcon = (severity) => {
    switch (severity) {
      case 'critical': return <AlertTriangle className="h-4 w-4" />;
      case 'high': return <TrendingUp className="h-4 w-4" />;
      case 'medium': return <Activity className="h-4 w-4" />;
      case 'low': return <TrendingDown className="h-4 w-4" />;
      default: return <Activity className="h-4 w-4" />;
    }
  };

  // Auth Dialog Component
  const AuthDialog = () => (
    <Dialog>
      <DialogTrigger asChild>
        <Button variant="outline" className="flex items-center gap-2 bg-slate-800 border-slate-600 text-white hover:bg-slate-700">
          <User className="h-4 w-4" />
          {user ? user.name : 'Login'}
        </Button>
      </DialogTrigger>
      <DialogContent className="sm:max-w-md bg-slate-900 border-slate-700 text-white">
        <DialogHeader>
          <DialogTitle className="text-cyan-400">
            {authMode === 'login' ? 'Security Login' : 'Register Analyst'}
          </DialogTitle>
        </DialogHeader>
        <form onSubmit={handleAuth} className="space-y-4">
          {authMode === 'register' && (
            <div>
              <Label htmlFor="name" className="text-slate-300">Name</Label>
              <Input
                id="name"
                type="text"
                value={authData.name}
                onChange={(e) => setAuthData({...authData, name: e.target.value})}
                className="bg-slate-800 border-slate-600 text-white"
                required
              />
            </div>
          )}
          <div>
            <Label htmlFor="email" className="text-slate-300">Email</Label>
            <Input
              id="email"
              type="email"
              value={authData.email}
              onChange={(e) => setAuthData({...authData, email: e.target.value})}
              className="bg-slate-800 border-slate-600 text-white"
              required
            />
          </div>
          <div>
            <Label htmlFor="password" className="text-slate-300">Password</Label>
            <Input
              id="password"
              type="password"
              value={authData.password}
              onChange={(e) => setAuthData({...authData, password: e.target.value})}
              className="bg-slate-800 border-slate-600 text-white"
              required
            />
          </div>
          <Button type="submit" className="w-full bg-cyan-600 hover:bg-cyan-700" disabled={loading}>
            {loading ? 'Authenticating...' : (authMode === 'login' ? 'Login' : 'Register')}
          </Button>
          <Button
            type="button"
            variant="ghost"
            className="w-full text-slate-400 hover:text-white"
            onClick={() => setAuthMode(authMode === 'login' ? 'register' : 'login')}
          >
            {authMode === 'login' ? 'Create Account' : 'Back to Login'}
          </Button>
        </form>
      </DialogContent>
    </Dialog>
  );

  return (
    <div className="min-h-screen bg-slate-900 text-white">
      {/* Header */}
      <header className="sticky top-0 z-50 backdrop-blur-md bg-slate-900/90 border-b border-slate-700 shadow-lg">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center h-16">
            <div className="flex items-center space-x-4">
              <div className="flex items-center space-x-2">
                <Shield className="h-8 w-8 text-cyan-400" />
                <h1 className="text-2xl font-bold bg-gradient-to-r from-cyan-400 to-blue-500 bg-clip-text text-transparent">
                  Cipher101
                </h1>
              </div>
              <Badge variant="outline" className="text-xs text-cyan-400 border-cyan-400">
                AI-Powered Security
              </Badge>
            </div>

            {user && (
              <nav className="hidden md:flex space-x-1">
                <Button
                  variant={currentView === 'dashboard' ? 'default' : 'ghost'}
                  onClick={() => setCurrentView('dashboard')}
                  className={currentView === 'dashboard' ? 'bg-cyan-600' : 'text-slate-300 hover:text-white'}
                >
                  <BarChart3 className="h-4 w-4 mr-2" />
                  Dashboard
                </Button>
                <Button
                  variant={currentView === 'scans' ? 'default' : 'ghost'}
                  onClick={() => setCurrentView('scans')}
                  className={currentView === 'scans' ? 'bg-cyan-600' : 'text-slate-300 hover:text-white'}
                >
                  <Scan className="h-4 w-4 mr-2" />
                  Scans
                </Button>
                <Button
                  variant={currentView === 'vulnerabilities' ? 'default' : 'ghost'}
                  onClick={() => setCurrentView('vulnerabilities')}
                  className={currentView === 'vulnerabilities' ? 'bg-cyan-600' : 'text-slate-300 hover:text-white'}
                >
                  <AlertTriangle className="h-4 w-4 mr-2" />
                  Vulnerabilities
                </Button>
                <Button
                  variant={currentView === 'traffic' ? 'default' : 'ghost'}
                  onClick={() => setCurrentView('traffic')}
                  className={currentView === 'traffic' ? 'bg-cyan-600' : 'text-slate-300 hover:text-white'}
                >
                  <Network className="h-4 w-4 mr-2" />
                  Traffic
                </Button>
                <Button
                  variant={currentView === 'ai' ? 'default' : 'ghost'}
                  onClick={() => setCurrentView('ai')}
                  className={currentView === 'ai' ? 'bg-cyan-600' : 'text-slate-300 hover:text-white'}
                >
                  <Brain className="h-4 w-4 mr-2" />
                  AI Analysis
                </Button>
              </nav>
            )}

            <div className="flex items-center space-x-4">
              {user ? (
                <div className="flex items-center space-x-2">
                  <Badge variant="secondary" className="bg-slate-700 text-cyan-400">
                    {user.role}
                  </Badge>
                  <span className="text-sm text-slate-300">{user.name}</span>
                  <Button variant="outline" size="sm" onClick={handleLogout} className="border-slate-600 hover:bg-slate-700">
                    <LogOut className="h-4 w-4" />
                  </Button>
                </div>
              ) : (
                <AuthDialog />
              )}
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {!user ? (
          <div className="text-center py-16">
            <Shield className="h-24 w-24 text-cyan-400 mx-auto mb-6" />
            <h2 className="text-4xl font-bold mb-4 bg-gradient-to-r from-cyan-400 to-blue-500 bg-clip-text text-transparent">
              Welcome to Cipher101
            </h2>
            <p className="text-xl text-slate-400 mb-8 max-w-2xl mx-auto">
              AI-Powered Network Security Scanner for comprehensive vulnerability assessment and traffic analysis
            </p>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6 max-w-4xl mx-auto mb-8">
              <Card className="bg-slate-800 border-slate-700">
                <CardContent className="p-6 text-center">
                  <Scan className="h-8 w-8 text-cyan-400 mx-auto mb-3" />
                  <h3 className="font-semibold text-white mb-2">Network Scanning</h3>
                  <p className="text-sm text-slate-400">Comprehensive network discovery and port scanning</p>
                </CardContent>
              </Card>
              <Card className="bg-slate-800 border-slate-700">
                <CardContent className="p-6 text-center">
                  <Brain className="h-8 w-8 text-cyan-400 mx-auto mb-3" />
                  <h3 className="font-semibold text-white mb-2">AI Analysis</h3>
                  <p className="text-sm text-slate-400">Intelligent vulnerability assessment and recommendations</p>
                </CardContent>
              </Card>
              <Card className="bg-slate-800 border-slate-700">
                <CardContent className="p-6 text-center">
                  <Network className="h-8 w-8 text-cyan-400 mx-auto mb-3" />
                  <h3 className="font-semibold text-white mb-2">Traffic Monitoring</h3>
                  <p className="text-sm text-slate-400">Real-time network traffic analysis and anomaly detection</p>
                </CardContent>
              </Card>
            </div>
            <AuthDialog />
          </div>
        ) : (
          <>
            {currentView === 'dashboard' && dashboardStats && (
              <div>
                <div className="mb-8">
                  <h2 className="text-3xl font-bold text-white mb-2">Security Dashboard</h2>
                  <p className="text-slate-400">Network security overview and threat intelligence</p>
                </div>

                {/* Security Score */}
                <div className="mb-8">
                  <Card className="bg-gradient-to-r from-slate-800 to-slate-700 border-slate-600">
                    <CardContent className="p-6">
                      <div className="flex items-center justify-between mb-4">
                        <div>
                          <h3 className="text-xl font-semibold text-white">Security Score</h3>
                          <p className="text-slate-400">Overall network security health</p>
                        </div>
                        <div className="text-right">
                          <div className="text-3xl font-bold text-cyan-400">{dashboardStats.security_score}/100</div>
                          <div className="text-sm text-slate-400">
                            {dashboardStats.security_score >= 80 ? 'Excellent' : 
                             dashboardStats.security_score >= 60 ? 'Good' : 
                             dashboardStats.security_score >= 40 ? 'Fair' : 'Poor'}
                          </div>
                        </div>
                      </div>
                      <Progress value={dashboardStats.security_score} className="h-3" />
                    </CardContent>
                  </Card>
                </div>

                {/* Stats Grid */}
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
                  <Card className="bg-slate-800 border-slate-700">
                    <CardContent className="p-6">
                      <div className="flex items-center justify-between">
                        <div>
                          <p className="text-slate-400 text-sm">Total Scans</p>
                          <p className="text-2xl font-bold text-white">{dashboardStats.total_scans}</p>
                        </div>
                        <Scan className="h-8 w-8 text-cyan-400" />
                      </div>
                    </CardContent>
                  </Card>

                  <Card className="bg-slate-800 border-slate-700">
                    <CardContent className="p-6">
                      <div className="flex items-center justify-between">
                        <div>
                          <p className="text-slate-400 text-sm">Vulnerabilities</p>
                          <p className="text-2xl font-bold text-white">{dashboardStats.total_vulnerabilities}</p>
                        </div>
                        <AlertTriangle className="h-8 w-8 text-orange-400" />
                      </div>
                    </CardContent>
                  </Card>

                  <Card className="bg-slate-800 border-slate-700">
                    <CardContent className="p-6">
                      <div className="flex items-center justify-between">
                        <div>
                          <p className="text-slate-400 text-sm">Critical Issues</p>
                          <p className="text-2xl font-bold text-red-400">{dashboardStats.critical_vulnerabilities}</p>
                        </div>
                        <Shield className="h-8 w-8 text-red-400" />
                      </div>
                    </CardContent>
                  </Card>

                  <Card className="bg-slate-800 border-slate-700">
                    <CardContent className="p-6">
                      <div className="flex items-center justify-between">
                        <div>
                          <p className="text-slate-400 text-sm">Active Monitoring</p>
                          <p className="text-2xl font-bold text-green-400">Live</p>
                        </div>
                        <Activity className="h-8 w-8 text-green-400" />
                      </div>
                    </CardContent>
                  </Card>
                </div>

                {/* Recent Scans */}
                <Card className="bg-slate-800 border-slate-700">
                  <CardHeader>
                    <CardTitle className="text-white">Recent Security Scans</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <div className="space-y-4">
                      {dashboardStats.recent_scans.map((scan) => (
                        <div key={scan.id} className="flex items-center justify-between p-3 bg-slate-700 rounded-lg">
                          <div className="flex items-center space-x-3">
                            <Badge variant="outline" className={`${scan.status === 'completed' ? 'border-green-500 text-green-400' : 'border-yellow-500 text-yellow-400'}`}>
                              {scan.status}
                            </Badge>
                            <div>
                              <p className="font-medium text-white">{scan.name}</p>
                              <p className="text-sm text-slate-400">{scan.target}</p>
                            </div>
                          </div>
                          <div className="text-right">
                            <p className="text-sm text-slate-400">
                              {new Date(scan.created_at).toLocaleDateString()}
                            </p>
                            <Badge className="text-xs">{scan.scan_type}</Badge>
                          </div>
                        </div>
                      ))}
                    </div>
                  </CardContent>
                </Card>
              </div>
            )}

            {currentView === 'scans' && (
              <div>
                <div className="flex justify-between items-center mb-8">
                  <div>
                    <h2 className="text-3xl font-bold text-white mb-2">Network Scans</h2>
                    <p className="text-slate-400">Manage and review security scans</p>
                  </div>
                  <Dialog>
                    <DialogTrigger asChild>
                      <Button className="bg-cyan-600 hover:bg-cyan-700">
                        <Play className="h-4 w-4 mr-2" />
                        New Scan
                      </Button>
                    </DialogTrigger>
                    <DialogContent className="bg-slate-900 border-slate-700 text-white">
                      <DialogHeader>
                        <DialogTitle className="text-cyan-400">Create New Security Scan</DialogTitle>
                      </DialogHeader>
                      <form onSubmit={createScan} className="space-y-4">
                        <div>
                          <Label htmlFor="scan-name" className="text-slate-300">Scan Name</Label>
                          <Input
                            id="scan-name"
                            value={newScan.name}
                            onChange={(e) => setNewScan({...newScan, name: e.target.value})}
                            className="bg-slate-800 border-slate-600 text-white"
                            placeholder="e.g., Production Network Scan"
                            required
                          />
                        </div>
                        <div>
                          <Label htmlFor="scan-type" className="text-slate-300">Scan Type</Label>
                          <Select value={newScan.scan_type} onValueChange={(value) => setNewScan({...newScan, scan_type: value})}>
                            <SelectTrigger className="bg-slate-800 border-slate-600 text-white">
                              <SelectValue />
                            </SelectTrigger>
                            <SelectContent className="bg-slate-800 border-slate-600">
                              <SelectItem value="nmap">Network Discovery (Nmap)</SelectItem>
                              <SelectItem value="vulnerability">Vulnerability Assessment</SelectItem>
                              <SelectItem value="traffic">Traffic Analysis</SelectItem>
                            </SelectContent>
                          </Select>
                        </div>
                        <div>
                          <Label htmlFor="target" className="text-slate-300">Target</Label>
                          <Input
                            id="target"
                            value={newScan.target}
                            onChange={(e) => setNewScan({...newScan, target: e.target.value})}
                            className="bg-slate-800 border-slate-600 text-white"
                            placeholder="e.g., 192.168.1.0/24, domain.com"
                            required
                          />
                        </div>
                        <Button type="submit" className="w-full bg-cyan-600 hover:bg-cyan-700" disabled={loading}>
                          {loading ? 'Creating...' : 'Start Scan'}
                        </Button>
                      </form>
                    </DialogContent>
                  </Dialog>
                </div>

                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                  {scans.map((scan) => (
                    <Card key={scan.id} className="bg-slate-800 border-slate-700">
                      <CardHeader>
                        <div className="flex justify-between items-start">
                          <div>
                            <CardTitle className="text-white">{scan.name}</CardTitle>
                            <p className="text-slate-400 text-sm">{scan.target}</p>
                          </div>
                          <Badge className={`${scan.status === 'completed' ? 'bg-green-600' : scan.status === 'running' ? 'bg-yellow-600' : 'bg-red-600'}`}>
                            {scan.status}
                          </Badge>
                        </div>
                      </CardHeader>
                      <CardContent>
                        <div className="space-y-3">
                          <div className="flex justify-between text-sm">
                            <span className="text-slate-400">Type:</span>
                            <span className="text-white">{scan.scan_type}</span>
                          </div>
                          <div className="flex justify-between text-sm">
                            <span className="text-slate-400">Created:</span>
                            <span className="text-white">{new Date(scan.created_at).toLocaleString()}</span>
                          </div>
                          {scan.results && (
                            <div className="mt-4 p-3 bg-slate-700 rounded-lg">
                              <h4 className="text-sm font-medium text-cyan-400 mb-2">Results Summary</h4>
                              <div className="text-xs text-slate-300">
                                {Object.entries(scan.results).map(([key, value]) => (
                                  <div key={key} className="flex justify-between">
                                    <span>{key.replace('_', ' ')}:</span>
                                    <span>{value}</span>
                                  </div>
                                ))}
                              </div>
                            </div>
                          )}
                          <div className="flex gap-2 mt-4">
                            <Button size="sm" variant="outline" className="border-slate-600 text-cyan-400 hover:bg-slate-700">
                              <Eye className="h-4 w-4 mr-1" />
                              View Details
                            </Button>
                            <Button 
                              size="sm" 
                              className="bg-purple-600 hover:bg-purple-700"
                              onClick={() => runAIAnalysis(scan.id)}
                            >
                              <Brain className="h-4 w-4 mr-1" />
                              AI Analysis
                            </Button>
                          </div>
                        </div>
                      </CardContent>
                    </Card>
                  ))}
                </div>
              </div>
            )}

            {currentView === 'vulnerabilities' && (
              <div>
                <div className="mb-8">
                  <h2 className="text-3xl font-bold text-white mb-2">Vulnerability Assessment</h2>
                  <p className="text-slate-400">Identified security vulnerabilities and threat analysis</p>
                </div>

                <div className="space-y-4">
                  {vulnerabilities.map((vuln) => (
                    <Card key={vuln.id} className="bg-slate-800 border-slate-700">
                      <CardContent className="p-6">
                        <div className="flex items-start justify-between mb-4">
                          <div className="flex items-start space-x-3">
                            <div className={`p-2 rounded-lg ${getSeverityColor(vuln.severity)}`}>
                              {getSeverityIcon(vuln.severity)}
                            </div>
                            <div>
                              <h3 className="font-semibold text-white text-lg">{vuln.vulnerability}</h3>
                              <p className="text-slate-400 text-sm">{vuln.host}:{vuln.port} - {vuln.service}</p>
                            </div>
                          </div>
                          <div className="text-right">
                            <Badge className={`${getSeverityColor(vuln.severity)} text-white mb-2`}>
                              {vuln.severity.toUpperCase()}
                            </Badge>
                            <div className="text-lg font-bold text-cyan-400">CVSS {vuln.cvss_score}</div>
                          </div>
                        </div>
                        
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                          <div>
                            <h4 className="font-medium text-cyan-400 mb-2">Description</h4>
                            <p className="text-slate-300 text-sm">{vuln.description}</p>
                          </div>
                          <div>
                            <h4 className="font-medium text-green-400 mb-2">Solution</h4>
                            <p className="text-slate-300 text-sm">{vuln.solution}</p>
                          </div>
                        </div>

                        {vuln.ai_recommendation && (
                          <Alert className="mt-4 bg-purple-900/50 border-purple-500">
                            <Brain className="h-4 w-4" />
                            <AlertDescription className="text-purple-200">
                              <strong>AI Recommendation:</strong> {vuln.ai_recommendation}
                            </AlertDescription>
                          </Alert>
                        )}
                      </CardContent>
                    </Card>
                  ))}
                </div>
              </div>
            )}

            {currentView === 'traffic' && (
              <div>
                <div className="mb-8">
                  <h2 className="text-3xl font-bold text-white mb-2">Network Traffic Analysis</h2>
                  <p className="text-slate-400">Real-time network monitoring and anomaly detection</p>
                </div>

                <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
                  <Card className="bg-slate-800 border-slate-700">
                    <CardContent className="p-6 text-center">
                      <Network className="h-8 w-8 text-cyan-400 mx-auto mb-3" />
                      <div className="text-2xl font-bold text-white">{trafficData.length}</div>
                      <p className="text-slate-400 text-sm">Active Connections</p>
                    </CardContent>
                  </Card>
                  
                  <Card className="bg-slate-800 border-slate-700">
                    <CardContent className="p-6 text-center">
                      <AlertTriangle className="h-8 w-8 text-yellow-400 mx-auto mb-3" />
                      <div className="text-2xl font-bold text-white">
                        {trafficData.filter(t => t.anomaly_score > 0.7).length}
                      </div>
                      <p className="text-slate-400 text-sm">Anomalies Detected</p>
                    </CardContent>
                  </Card>
                  
                  <Card className="bg-slate-800 border-slate-700">
                    <CardContent className="p-6 text-center">
                      <Globe className="h-8 w-8 text-green-400 mx-auto mb-3" />
                      <div className="text-2xl font-bold text-white">Live</div>
                      <p className="text-slate-400 text-sm">Monitoring Status</p>
                    </CardContent>
                  </Card>
                </div>

                <Card className="bg-slate-800 border-slate-700">
                  <CardHeader>
                    <CardTitle className="text-white">Recent Network Traffic</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <div className="overflow-x-auto">
                      <table className="w-full text-sm">
                        <thead>
                          <tr className="border-b border-slate-700">
                            <th className="text-left py-2 text-slate-400">Time</th>
                            <th className="text-left py-2 text-slate-400">Source</th>
                            <th className="text-left py-2 text-slate-400">Destination</th>
                            <th className="text-left py-2 text-slate-400">Port</th>
                            <th className="text-left py-2 text-slate-400">Protocol</th>
                            <th className="text-left py-2 text-slate-400">Size</th>
                            <th className="text-left py-2 text-slate-400">Anomaly</th>
                          </tr>
                        </thead>
                        <tbody>
                          {trafficData.slice(0, 20).map((traffic) => (
                            <tr key={traffic.id} className="border-b border-slate-700/50">
                              <td className="py-2 text-slate-300">
                                {new Date(traffic.timestamp).toLocaleTimeString()}
                              </td>
                              <td className="py-2 text-white">{traffic.source_ip}</td>
                              <td className="py-2 text-white">{traffic.destination_ip}</td>
                              <td className="py-2 text-cyan-400">{traffic.port}</td>
                              <td className="py-2">
                                <Badge variant="outline" className="text-xs">
                                  {traffic.protocol}
                                </Badge>
                              </td>
                              <td className="py-2 text-slate-300">{traffic.packet_size}B</td>
                              <td className="py-2">
                                <div className="flex items-center space-x-2">
                                  <div className="w-12 bg-slate-700 rounded-full h-2">
                                    <div 
                                      className={`h-2 rounded-full ${traffic.anomaly_score > 0.7 ? 'bg-red-500' : traffic.anomaly_score > 0.4 ? 'bg-yellow-500' : 'bg-green-500'}`}
                                      style={{ width: `${traffic.anomaly_score * 100}%` }}
                                    />
                                  </div>
                                  <span className="text-xs text-slate-400">
                                    {(traffic.anomaly_score * 100).toFixed(0)}%
                                  </span>
                                </div>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </CardContent>
                </Card>
              </div>
            )}

            {currentView === 'ai' && (
              <div>
                <div className="mb-8">
                  <h2 className="text-3xl font-bold text-white mb-2">AI Security Analysis</h2>
                  <p className="text-slate-400">Intelligent threat assessment and security recommendations</p>
                </div>

                {!aiAnalysis ? (
                  <div className="text-center py-16">
                    <Brain className="h-16 w-16 text-purple-400 mx-auto mb-4" />
                    <p className="text-slate-400 text-lg mb-6">No AI analysis available</p>
                    <p className="text-slate-500 mb-8">Run AI analysis on your scans to get intelligent security insights</p>
                    
                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 max-w-4xl mx-auto">
                      {scans.slice(0, 6).map((scan) => (
                        <Card key={scan.id} className="bg-slate-800 border-slate-700">
                          <CardContent className="p-4">
                            <h3 className="font-medium text-white mb-2">{scan.name}</h3>
                            <p className="text-sm text-slate-400 mb-3">{scan.target}</p>
                            <Button 
                              size="sm" 
                              className="w-full bg-purple-600 hover:bg-purple-700"
                              onClick={() => runAIAnalysis(scan.id)}
                              disabled={loading}
                            >
                              <Brain className="h-4 w-4 mr-2" />
                              {loading ? 'Analyzing...' : 'Run AI Analysis'}
                            </Button>
                          </CardContent>
                        </Card>
                      ))}
                    </div>
                  </div>
                ) : (
                  <div className="space-y-6">
                    {aiAnalysis.vulnerability_analysis && (
                      <Card className="bg-gradient-to-r from-purple-900/50 to-blue-900/50 border-purple-500">
                        <CardHeader>
                          <CardTitle className="text-purple-400 flex items-center">
                            <AlertTriangle className="h-5 w-5 mr-2" />
                            Vulnerability Analysis
                          </CardTitle>
                        </CardHeader>
                        <CardContent>
                          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
                            <div className="text-center">
                              <div className="text-3xl font-bold text-red-400">
                                {aiAnalysis.vulnerability_analysis.ai_risk_score}/10
                              </div>
                              <p className="text-slate-400 text-sm">Risk Score</p>
                            </div>
                            <div className="text-center">
                              <div className="text-3xl font-bold text-orange-400">
                                {aiAnalysis.vulnerability_analysis.critical_issues?.length || 0}
                              </div>
                              <p className="text-slate-400 text-sm">Critical Issues</p>
                            </div>
                            <div className="text-center">
                              <div className="text-3xl font-bold text-cyan-400">
                                {aiAnalysis.vulnerability_analysis.recommendations?.length || 0}
                              </div>
                              <p className="text-slate-400 text-sm">Recommendations</p>
                            </div>
                          </div>
                          
                          <div className="bg-slate-800/50 p-4 rounded-lg">
                            <h4 className="font-medium text-white mb-3">AI Assessment</h4>
                            <p className="text-slate-300 text-sm whitespace-pre-wrap">
                              {aiAnalysis.vulnerability_analysis.analysis}
                            </p>
                          </div>
                          
                          {aiAnalysis.vulnerability_analysis.recommendations && (
                            <div className="mt-4">
                              <h4 className="font-medium text-green-400 mb-3">Priority Recommendations</h4>
                              <div className="space-y-2">
                                {aiAnalysis.vulnerability_analysis.recommendations.map((rec, index) => (
                                  <div key={index} className="flex items-start space-x-2 p-2 bg-slate-800/50 rounded">
                                    <Zap className="h-4 w-4 text-yellow-400 mt-0.5 flex-shrink-0" />
                                    <p className="text-slate-300 text-sm">{rec}</p>
                                  </div>
                                ))}
                              </div>
                            </div>
                          )}
                        </CardContent>
                      </Card>
                    )}

                    {aiAnalysis.traffic_analysis && (
                      <Card className="bg-gradient-to-r from-blue-900/50 to-cyan-900/50 border-cyan-500">
                        <CardHeader>
                          <CardTitle className="text-cyan-400 flex items-center">
                            <Network className="h-5 w-5 mr-2" />
                            Traffic Analysis
                          </CardTitle>
                        </CardHeader>
                        <CardContent>
                          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
                            <div className="text-center">
                              <div className={`text-3xl font-bold ${
                                aiAnalysis.traffic_analysis.threat_level === 'critical' ? 'text-red-400' :
                                aiAnalysis.traffic_analysis.threat_level === 'high' ? 'text-orange-400' :
                                aiAnalysis.traffic_analysis.threat_level === 'medium' ? 'text-yellow-400' :
                                'text-green-400'
                              }`}>
                                {aiAnalysis.traffic_analysis.threat_level?.toUpperCase() || 'LOW'}
                              </div>
                              <p className="text-slate-400 text-sm">Threat Level</p>
                            </div>
                            <div className="text-center">
                              <div className="text-3xl font-bold text-yellow-400">
                                {aiAnalysis.traffic_analysis.anomalies_detected || 0}
                              </div>
                              <p className="text-slate-400 text-sm">Anomalies</p>
                            </div>
                            <div className="text-center">
                              <div className="text-3xl font-bold text-cyan-400">Active</div>
                              <p className="text-slate-400 text-sm">Monitoring</p>
                            </div>
                          </div>
                          
                          <div className="bg-slate-800/50 p-4 rounded-lg">
                            <h4 className="font-medium text-white mb-3">Traffic Assessment</h4>
                            <p className="text-slate-300 text-sm whitespace-pre-wrap">
                              {aiAnalysis.traffic_analysis.analysis}
                            </p>
                          </div>
                        </CardContent>
                      </Card>
                    )}

                    {aiAnalysis.comprehensive_score && (
                      <Card className="bg-gradient-to-r from-slate-800 to-slate-700 border-slate-600">
                        <CardContent className="p-6 text-center">
                          <h3 className="text-xl font-semibold text-white mb-2">Overall Security Rating</h3>
                          <div className="text-4xl font-bold text-cyan-400 mb-2">
                            {aiAnalysis.comprehensive_score.toFixed(1)}/10
                          </div>
                          <p className="text-slate-400">
                            {aiAnalysis.comprehensive_score >= 8 ? 'Excellent Security Posture' :
                             aiAnalysis.comprehensive_score >= 6 ? 'Good Security with Room for Improvement' :
                             aiAnalysis.comprehensive_score >= 4 ? 'Fair Security - Attention Required' :
                             'Poor Security - Immediate Action Needed'}
                          </p>
                        </CardContent>
                      </Card>
                    )}
                  </div>
                )}
              </div>
            )}
          </>
        )}
      </main>
    </div>
  );
}

export default App;
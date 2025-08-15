import os
import uuid
import json
import asyncio
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from fastapi import FastAPI, HTTPException, Depends, status, UploadFile, File
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
from passlib.context import CryptContext
from pymongo import MongoClient
from dotenv import load_dotenv
import xml.etree.ElementTree as ET
from emergentintegrations.llm.chat import LlmChat, UserMessage

load_dotenv()

app = FastAPI(title="Cipher101 - AI Network Security Scanner")

# CORS Configuration
origins = ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# MongoDB connection
MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27017")
client = MongoClient(MONGO_URL)
db = client.cipher101_db

# JWT and Security Configuration
SECRET_KEY = "cipher101-ultra-secure-key-change-in-production"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 480  # 8 hours for security work

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

# AI Configuration
EMERGENT_LLM_KEY = os.getenv("EMERGENT_LLM_KEY")

# Pydantic Models
class User(BaseModel):
    id: str
    email: EmailStr
    name: str
    role: str = "analyst"

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    name: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class NetworkScan(BaseModel):
    id: str
    name: str
    scan_type: str  # "nmap", "vulnerability", "traffic"
    target: str
    status: str  # "completed", "running", "failed"
    created_at: datetime
    completed_at: Optional[datetime]
    results: Dict[str, Any]
    ai_analysis: Optional[Dict[str, Any]] = None

class ScanCreate(BaseModel):
    name: str
    scan_type: str
    target: str
    raw_data: Optional[str] = None

class Vulnerability(BaseModel):
    id: str
    scan_id: str
    host: str
    port: int
    service: str
    vulnerability: str
    severity: str  # "critical", "high", "medium", "low", "info"
    cvss_score: float
    description: str
    solution: str
    ai_risk_score: Optional[float] = None
    ai_recommendation: Optional[str] = None

class TrafficAnalysis(BaseModel):
    id: str
    scan_id: str
    timestamp: datetime
    source_ip: str
    destination_ip: str
    port: int
    protocol: str
    packet_size: int
    anomaly_score: float
    ai_classification: Optional[str] = None

class AIAnalysisRequest(BaseModel):
    scan_id: str
    analysis_type: str  # "vulnerability", "traffic", "comprehensive"

# Helper Functions
def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    import jwt
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        import jwt
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials"
            )
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials"
        )
    
    user = db.users.find_one({"email": email})
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )
    
    return User(
        id=user["id"],
        email=user["email"],
        name=user["name"],
        role=user.get("role", "analyst")
    )

def get_admin_user(current_user: User = Depends(get_current_user)):
    if current_user.role not in ["admin", "senior_analyst"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions"
        )
    return current_user

# AI Analysis Functions
async def analyze_vulnerabilities_with_ai(vulnerabilities: List[Dict]) -> Dict[str, Any]:
    """Analyze vulnerabilities using AI to provide risk assessment and recommendations"""
    if not EMERGENT_LLM_KEY or not vulnerabilities:
        return {"error": "No AI key or vulnerabilities provided"}
    
    try:
        # Prepare vulnerability data for AI analysis
        vuln_summary = []
        for vuln in vulnerabilities:
            vuln_summary.append({
                "host": vuln.get("host"),
                "service": vuln.get("service"),
                "vulnerability": vuln.get("vulnerability"),
                "severity": vuln.get("severity"),
                "cvss_score": vuln.get("cvss_score")
            })
        
        # Initialize AI chat
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"vuln_analysis_{uuid.uuid4()}",
            system_message="""You are Cipher101's AI security analyst. Analyze network vulnerabilities and provide:
1. Overall security risk assessment (1-10 scale)
2. Top 3 critical vulnerabilities that need immediate attention
3. Specific remediation steps prioritized by impact
4. Potential attack vectors and exploitation scenarios
5. Business impact assessment

Be concise, technical, and actionable. Focus on practical security recommendations."""
        ).with_model("openai", "gpt-4o")
        
        analysis_prompt = f"""
Analyze these network vulnerabilities:

{json.dumps(vuln_summary, indent=2)}

Total vulnerabilities found: {len(vulnerabilities)}

Provide a comprehensive security analysis with specific recommendations.
"""
        
        user_message = UserMessage(text=analysis_prompt)
        response = await chat.send_message(user_message)
        
        return {
            "ai_risk_score": extract_risk_score(response),
            "analysis": response,
            "recommendations": extract_recommendations(response),
            "critical_issues": extract_critical_issues(response),
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        return {"error": f"AI analysis failed: {str(e)}"}

async def analyze_traffic_with_ai(traffic_data: List[Dict]) -> Dict[str, Any]:
    """Analyze network traffic patterns using AI"""
    if not EMERGENT_LLM_KEY or not traffic_data:
        return {"error": "No AI key or traffic data provided"}
    
    try:
        # Prepare traffic summary for AI
        traffic_summary = {
            "total_connections": len(traffic_data),
            "unique_ips": len(set([t.get("source_ip") for t in traffic_data])),
            "protocols": list(set([t.get("protocol") for t in traffic_data])),
            "suspicious_patterns": [t for t in traffic_data if t.get("anomaly_score", 0) > 0.7]
        }
        
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"traffic_analysis_{uuid.uuid4()}",
            system_message="""You are Cipher101's AI network traffic analyst. Analyze network traffic patterns and identify:
1. Suspicious network behavior and anomalies
2. Potential security threats (DDoS, port scanning, data exfiltration)
3. Baseline traffic patterns vs anomalies
4. Recommended monitoring and security measures

Provide technical insights and actionable security recommendations."""
        ).with_model("openai", "gpt-4o")
        
        analysis_prompt = f"""
Analyze this network traffic summary:

{json.dumps(traffic_summary, indent=2)}

Sample traffic entries:
{json.dumps(traffic_data[:10], indent=2)}

Identify security threats, anomalies, and provide recommendations.
"""
        
        user_message = UserMessage(text=analysis_prompt)
        response = await chat.send_message(user_message)
        
        return {
            "threat_level": extract_threat_level(response),
            "analysis": response,
            "anomalies_detected": len(traffic_summary["suspicious_patterns"]),
            "recommendations": extract_recommendations(response),
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        return {"error": f"Traffic analysis failed: {str(e)}"}

def extract_risk_score(ai_response: str) -> float:
    """Extract risk score from AI response"""
    try:
        # Simple extraction - look for numbers 1-10
        import re
        matches = re.findall(r'\b([1-9]|10)\b', ai_response)
        if matches:
            return float(matches[0])
        return 5.0  # Default medium risk
    except:
        return 5.0

def extract_threat_level(ai_response: str) -> str:
    """Extract threat level from AI response"""
    response_lower = ai_response.lower()
    if "critical" in response_lower or "severe" in response_lower:
        return "critical"
    elif "high" in response_lower:
        return "high"
    elif "medium" in response_lower or "moderate" in response_lower:
        return "medium"
    elif "low" in response_lower:
        return "low"
    return "medium"

def extract_recommendations(ai_response: str) -> List[str]:
    """Extract recommendations from AI response"""
    try:
        lines = ai_response.split('\n')
        recommendations = []
        for line in lines:
            if any(keyword in line.lower() for keyword in ['recommend', 'should', 'must', 'update', 'patch', 'configure']):
                recommendations.append(line.strip())
        return recommendations[:5]  # Top 5 recommendations
    except:
        return ["Review security configurations", "Update systems", "Monitor network traffic"]

def extract_critical_issues(ai_response: str) -> List[str]:
    """Extract critical issues from AI response"""
    try:
        lines = ai_response.split('\n')
        critical = []
        for line in lines:
            if any(keyword in line.lower() for keyword in ['critical', 'urgent', 'immediate', 'exploit']):
                critical.append(line.strip())
        return critical[:3]  # Top 3 critical issues
    except:
        return ["Critical vulnerabilities detected", "Immediate security review required"]

# Sample Data Initialization
def init_sample_data():
    """Initialize sample security data for demonstration"""
    if db.scans.count_documents({}) > 0:
        return
    
    # Sample network scans
    sample_scans = [
        {
            "id": str(uuid.uuid4()),
            "name": "Corporate Network Scan",
            "scan_type": "nmap",
            "target": "192.168.1.0/24",
            "status": "completed",
            "created_at": datetime.utcnow() - timedelta(hours=2),
            "completed_at": datetime.utcnow() - timedelta(hours=1, minutes=45),
            "results": {
                "hosts_discovered": 23,
                "open_ports": 156,
                "services_identified": 89
            }
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Web Server Vulnerability Scan",
            "scan_type": "vulnerability",
            "target": "webserver.company.com",
            "status": "completed",
            "created_at": datetime.utcnow() - timedelta(hours=6),
            "completed_at": datetime.utcnow() - timedelta(hours=5, minutes=30),
            "results": {
                "vulnerabilities_found": 12,
                "critical": 2,
                "high": 4,
                "medium": 6
            }
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Network Traffic Analysis",
            "scan_type": "traffic",
            "target": "eth0 interface",
            "status": "running",
            "created_at": datetime.utcnow() - timedelta(minutes=30),
            "results": {
                "packets_analyzed": 15420,
                "anomalies_detected": 3
            }
        }
    ]
    
    db.scans.insert_many(sample_scans)
    
    # Sample vulnerabilities
    scan_id = sample_scans[1]["id"]  # Web server scan
    sample_vulnerabilities = [
        {
            "id": str(uuid.uuid4()),
            "scan_id": scan_id,
            "host": "192.168.1.10",
            "port": 443,
            "service": "HTTPS",
            "vulnerability": "SSL/TLS Certificate Expired",
            "severity": "high",
            "cvss_score": 7.5,
            "description": "The SSL certificate has expired, allowing potential man-in-the-middle attacks",
            "solution": "Renew SSL certificate immediately and configure auto-renewal"
        },
        {
            "id": str(uuid.uuid4()),
            "scan_id": scan_id,
            "host": "192.168.1.10",
            "port": 80,
            "service": "HTTP",
            "vulnerability": "Unencrypted HTTP Service",
            "severity": "medium",
            "cvss_score": 5.3,
            "description": "Web service running on unencrypted HTTP protocol",
            "solution": "Redirect all HTTP traffic to HTTPS and disable HTTP service"
        },
        {
            "id": str(uuid.uuid4()),
            "scan_id": scan_id,
            "host": "192.168.1.15",
            "port": 22,
            "service": "SSH",
            "vulnerability": "SSH Weak Ciphers Enabled",
            "severity": "medium",
            "cvss_score": 4.8,
            "description": "SSH server accepts weak encryption ciphers",
            "solution": "Configure SSH to use only strong ciphers and disable legacy algorithms"
        },
        {
            "id": str(uuid.uuid4()),
            "scan_id": scan_id,
            "host": "192.168.1.20",
            "port": 3389,
            "service": "RDP",
            "vulnerability": "Remote Desktop Exposed to Internet",
            "severity": "critical",
            "cvss_score": 9.8,
            "description": "RDP service accessible from internet without proper access controls",
            "solution": "Restrict RDP access to VPN only and enable Network Level Authentication"
        }
    ]
    
    db.vulnerabilities.insert_many(sample_vulnerabilities)
    
    # Sample traffic data
    traffic_scan_id = sample_scans[2]["id"]
    sample_traffic = []
    base_time = datetime.utcnow() - timedelta(minutes=30)
    
    for i in range(50):
        sample_traffic.append({
            "id": str(uuid.uuid4()),
            "scan_id": traffic_scan_id,
            "timestamp": base_time + timedelta(seconds=i*30),
            "source_ip": f"192.168.1.{10 + (i % 20)}",
            "destination_ip": f"8.8.{8 + (i % 2)}.{8 + (i % 2)}",
            "port": [80, 443, 53, 22, 3389][i % 5],
            "protocol": ["TCP", "UDP", "ICMP"][i % 3],
            "packet_size": 64 + (i * 10) % 1500,
            "anomaly_score": 0.1 + (i % 10) * 0.1
        })
    
    db.traffic.insert_many(sample_traffic)
    
    # Create admin user
    admin_user = {
        "id": str(uuid.uuid4()),
        "email": "admin@cipher101.com",
        "name": "Security Admin",
        "password": hash_password("cipher123"),
        "role": "admin"
    }
    
    if not db.users.find_one({"email": "admin@cipher101.com"}):
        db.users.insert_one(admin_user)

# API Routes
@app.on_event("startup")
async def startup_event():
    init_sample_data()

@app.get("/")
async def root():
    return {"message": "Cipher101 - AI Network Security Scanner API", "version": "1.0.0"}

# Authentication Routes
@app.post("/api/auth/register")
async def register(user: UserCreate):
    if db.users.find_one({"email": user.email}):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    user_data = {
        "id": str(uuid.uuid4()),
        "email": user.email,
        "name": user.name,
        "password": hash_password(user.password),
        "role": "analyst"
    }
    
    db.users.insert_one(user_data)
    access_token = create_access_token(data={"sub": user.email})
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user_data["id"],
            "email": user_data["email"],
            "name": user_data["name"],
            "role": user_data["role"]
        }
    }

@app.post("/api/auth/login")
async def login(user: UserLogin):
    db_user = db.users.find_one({"email": user.email})
    if not db_user or not verify_password(user.password, db_user["password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )
    
    access_token = create_access_token(data={"sub": user.email})
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": db_user["id"],
            "email": db_user["email"],
            "name": db_user["name"],
            "role": db_user["role"]
        }
    }

# Dashboard Routes
@app.get("/api/dashboard/stats")
async def get_dashboard_stats(current_user: User = Depends(get_current_user)):
    """Get dashboard statistics"""
    total_scans = db.scans.count_documents({})
    total_vulnerabilities = db.vulnerabilities.count_documents({})
    critical_vulns = db.vulnerabilities.count_documents({"severity": "critical"})
    recent_scans = list(db.scans.find({}, {"_id": 0}).sort("created_at", -1).limit(5))
    
    # Calculate security score (simplified)
    if total_vulnerabilities == 0:
        security_score = 100
    else:
        security_score = max(0, 100 - (critical_vulns * 20 + 
                                      db.vulnerabilities.count_documents({"severity": "high"}) * 10 +
                                      db.vulnerabilities.count_documents({"severity": "medium"}) * 5))
    
    return {
        "total_scans": total_scans,
        "total_vulnerabilities": total_vulnerabilities,
        "critical_vulnerabilities": critical_vulns,
        "security_score": security_score,
        "recent_scans": recent_scans
    }

# Scan Management Routes
@app.get("/api/scans")
async def get_scans(current_user: User = Depends(get_current_user)):
    """Get all network scans"""
    scans = list(db.scans.find({}, {"_id": 0}).sort("created_at", -1))
    return scans

@app.post("/api/scans")
async def create_scan(scan: ScanCreate, current_user: User = Depends(get_current_user)):
    """Create a new network scan"""
    scan_data = {
        "id": str(uuid.uuid4()),
        "name": scan.name,
        "scan_type": scan.scan_type,
        "target": scan.target,
        "status": "completed",  # Simulated for demo
        "created_at": datetime.utcnow(),
        "completed_at": datetime.utcnow(),
        "results": {
            "message": "Simulated scan results",
            "status": "success"
        }
    }
    
    db.scans.insert_one(scan_data)
    
    # Return without MongoDB's _id field
    created_scan = db.scans.find_one({"id": scan_data["id"]}, {"_id": 0})
    return created_scan

@app.get("/api/scans/{scan_id}")
async def get_scan(scan_id: str, current_user: User = Depends(get_current_user)):
    """Get specific scan details"""
    scan = db.scans.find_one({"id": scan_id}, {"_id": 0})
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")
    return scan

# Vulnerability Routes
@app.get("/api/vulnerabilities")
async def get_vulnerabilities(scan_id: Optional[str] = None, current_user: User = Depends(get_current_user)):
    """Get vulnerabilities, optionally filtered by scan"""
    query = {}
    if scan_id:
        query["scan_id"] = scan_id
    
    vulnerabilities = list(db.vulnerabilities.find(query, {"_id": 0}).sort("cvss_score", -1))
    return vulnerabilities

@app.get("/api/vulnerabilities/{vuln_id}")
async def get_vulnerability(vuln_id: str, current_user: User = Depends(get_current_user)):
    """Get specific vulnerability details"""
    vulnerability = db.vulnerabilities.find_one({"id": vuln_id}, {"_id": 0})
    if not vulnerability:
        raise HTTPException(status_code=404, detail="Vulnerability not found")
    return vulnerability

# Traffic Analysis Routes
@app.get("/api/traffic")
async def get_traffic_analysis(scan_id: Optional[str] = None, current_user: User = Depends(get_current_user)):
    """Get network traffic analysis"""
    query = {}
    if scan_id:
        query["scan_id"] = scan_id
    
    traffic = list(db.traffic.find(query, {"_id": 0}).sort("timestamp", -1).limit(100))
    return traffic

# AI Analysis Routes
@app.post("/api/ai/analyze")
async def run_ai_analysis(request: AIAnalysisRequest, current_user: User = Depends(get_current_user)):
    """Run AI analysis on scan results"""
    scan = db.scans.find_one({"id": request.scan_id})
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")
    
    if request.analysis_type == "vulnerability":
        vulnerabilities = list(db.vulnerabilities.find({"scan_id": request.scan_id}, {"_id": 0}))
        ai_result = await analyze_vulnerabilities_with_ai(vulnerabilities)
    elif request.analysis_type == "traffic":
        traffic_data = list(db.traffic.find({"scan_id": request.scan_id}, {"_id": 0}))
        ai_result = await analyze_traffic_with_ai(traffic_data)
    else:
        # Comprehensive analysis
        vulnerabilities = list(db.vulnerabilities.find({"scan_id": request.scan_id}, {"_id": 0}))
        traffic_data = list(db.traffic.find({"scan_id": request.scan_id}, {"_id": 0}))
        
        vuln_analysis = await analyze_vulnerabilities_with_ai(vulnerabilities)
        traffic_analysis = await analyze_traffic_with_ai(traffic_data)
        
        ai_result = {
            "vulnerability_analysis": vuln_analysis,
            "traffic_analysis": traffic_analysis,
            "comprehensive_score": (vuln_analysis.get("ai_risk_score", 5) + 
                                  (8 if traffic_analysis.get("threat_level") == "critical" else 
                                   6 if traffic_analysis.get("threat_level") == "high" else 4)) / 2
        }
    
    # Store AI analysis results
    db.scans.update_one(
        {"id": request.scan_id},
        {"$set": {"ai_analysis": ai_result}}
    )
    
    return ai_result

@app.get("/api/ai/analysis/{scan_id}")
async def get_ai_analysis(scan_id: str, current_user: User = Depends(get_current_user)):
    """Get stored AI analysis for a scan"""
    scan = db.scans.find_one({"id": scan_id}, {"_id": 0})
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")
    
    return scan.get("ai_analysis", {"message": "No AI analysis available"})

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
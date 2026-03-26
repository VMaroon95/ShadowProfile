from pydantic import BaseModel, HttpUrl
from typing import List, Dict, Any, Optional
from datetime import datetime

class HarvestResult(BaseModel):
    url: str
    platform: str  # linkedin, twitter, personal
    raw_text: str
    metadata: Dict[str, Any]
    technical_terms: List[str]
    software_mentioned: List[str]
    post_frequency: str  # "daily", "weekly", "monthly", "rare"
    vocabulary_density: float  # 0-1
    links_found: List[str]
    scraped_at: str

class Archetype(BaseModel):
    name: str
    confidence: float
    evidence: List[str]

class ExposureDimensions(BaseModel):
    professional: int  # 0-100
    financial: int  # 0-100
    political: int  # 0-100
    psychological: int  # 0-100

class ProfileResult(BaseModel):
    archetypes: List[Archetype]
    exposure: ExposureDimensions
    overall_score: float
    analysis_method: str  # "ollama" or "heuristic"

class AttackVector(BaseModel):
    name: str
    severity: int  # 1-10
    description: str
    evidence: List[str]

class PhishingEmail(BaseModel):
    subject: str
    body: str
    sender_name: str
    sender_email: str
    target_hooks: List[str]  # What personal data was used

class AdversaryResult(BaseModel):
    phishing_email: PhishingEmail
    attack_vectors: List[AttackVector]
    overall_risk: int  # 0-100

class ScanRequest(BaseModel):
    url: HttpUrl
    depth: str = "standard"  # "standard" or "deep"

class ScanResponse(BaseModel):
    scan_id: str
    status: str
    message: Optional[str] = None

class ScanStatus(BaseModel):
    scan_id: str
    status: str  # "harvesting", "profiling", "simulating", "complete", "error"
    progress: int  # 0-100
    current_step: Optional[str] = None
    error: Optional[str] = None

class CompleteScanResult(BaseModel):
    scan_id: str
    url: str
    status: str
    harvest_result: Optional[HarvestResult] = None
    profile_result: Optional[ProfileResult] = None
    adversary_result: Optional[AdversaryResult] = None
    created_at: datetime
    completed_at: Optional[datetime] = None

class PoisonRequest(BaseModel):
    text: str
    mode: str  # "synonym", "stealth", "sentiment", "full"

class PoisonChange(BaseModel):
    original: str
    poisoned: str
    method: str
    position: int

class PoisonResponse(BaseModel):
    original: str
    poisoned: str
    changes: List[PoisonChange]
    effectiveness_score: float  # 0-1
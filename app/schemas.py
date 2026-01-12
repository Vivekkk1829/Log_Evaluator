from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional, Dict, Any, List

class LogCreate(BaseModel):
    project: str
    service: str
    level: str
    message: str
    timestamp: datetime 
    
    model_config = ConfigDict(extra='allow')


class LogResponse(LogCreate):
    id: int
    created_at: datetime
    raw_data: Optional[Dict[str, Any]] = None 

    model_config = ConfigDict(from_attributes=True)


# ✅ 1. New Schema for the AI Analysis
class IncidentAnalysisResponse(BaseModel):
    root_cause: str
    suggested_actions: List[str]
    confidence: str
    model_used: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ✅ 2. Updated Incident Schema
class IncidentResponse(BaseModel):
    id: int
    signature: str
    project: str
    service: str
    error_message: str
    count: int
    severity: str
    status: str
    first_seen: datetime
    last_seen: datetime
    
    # Added resolved_at since you have it in DB now
    resolved_at: Optional[datetime] = None 
    
    # The Nested AI Analysis (This was missing!)
    analysis: Optional[IncidentAnalysisResponse] = None

    model_config = ConfigDict(from_attributes=True)
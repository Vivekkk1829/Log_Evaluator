from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional, Dict, Any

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

    class Config:
        from_attributes = True
        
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
    
    class Config:
        from_attributes = True
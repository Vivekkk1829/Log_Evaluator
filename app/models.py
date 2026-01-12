from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from sqlalchemy.dialects.postgresql import JSONB  
from app.database import Base

class LogEntry(Base):
    __tablename__ = "logs"

    id = Column(Integer, primary_key=True, index=True)
    project = Column(String, index=True)
    service = Column(String, index=True)
    level = Column(String, index=True)
    message = Column(Text, nullable=False)

    timestamp = Column(DateTime(timezone=True))

    raw_data = Column(JSONB, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )


class Incident(Base):
    __tablename__="incidents"

    id=Column(Integer,primary_key=True,index=True)
    signature=Column(String,index=True)
    project=Column(String,index=True)
    service=Column(String,index=True)
    error_message=Column(Text)
    count=Column(Integer,default=1)
    first_seen=Column(DateTime(timezone=True))
    last_seen=Column(DateTime(timezone=True))
    severity = Column(String, default="High")
    status = Column(String, default="Open") # Open, Resolved, Ignored
    
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # ✅ ADDED: Link to the AI Analysis (One-to-One)
    analysis = relationship("IncidentAnalysis", back_populates="incident", uselist=False)


# ✅ ADDED: The new table for AI data
class IncidentAnalysis(Base):
    __tablename__ = "incident_analysis"

    id = Column(Integer, primary_key=True, index=True)
    
    # Foreign Key linking to the Incident Table
    incident_id = Column(Integer, ForeignKey("incidents.id"), unique=True, nullable=False)
    
    # AI Output Columns
    root_cause = Column(Text)
    suggested_actions = Column(JSONB) # Storing list of fixes as JSON
    confidence = Column(String)       # HIGH, MEDIUM, LOW
    model_used = Column(String)       # e.g. "gemini-pro"
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Reverse link so we can access incident from analysis
    incident = relationship("Incident", back_populates="analysis")
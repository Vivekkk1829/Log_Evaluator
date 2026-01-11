from sqlalchemy import Column, Integer, String, Text, DateTime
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

    raw_data = Column(JSONB, nullable=True)  # ✅ JSONB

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
    created_at = Column(DateTime(timezone=True), server_default=func.now())
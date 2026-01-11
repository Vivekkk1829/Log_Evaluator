from datetime import datetime, timedelta
from sqlalchemy.future import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Incident

error_buffer = {} 

THRESHOLD_COUNT = 3  
TIME_WINDOW_SECONDS = 120 

async def process_log_for_incidents(log, db: AsyncSession):
    """
    Function creating incidents for the tables 
    """
    
    if log.level not in ["ERROR", "CRITICAL", "FATAL"]:
        return None

    signature = f"{log.project}|{log.service}|{log.message}"

    result = await db.execute(
        select(Incident).where(
            Incident.signature == signature, 
            Incident.status == "Open"
        )
    )
    existing_incident = result.scalar_one_or_none()

    if existing_incident:
        print(f"🔄 Updating existing incident for: {signature}")
        existing_incident.count += 1
        existing_incident.last_seen = log.timestamp
        await db.commit()
        return existing_incident

    # STEP 3: Count in Memory (If no incident exists yet)
    now = datetime.utcnow()
    
    if signature not in error_buffer:
        error_buffer[signature] = []
    
    # Add new timestamp
    error_buffer[signature].append(now)
    
    # Clean up old timestamps (keep only recent ones)
    cutoff = now - timedelta(seconds=TIME_WINDOW_SECONDS)
    error_buffer[signature] = [t for t in error_buffer[signature] if t > cutoff]
    
    current_count = len(error_buffer[signature])
    print(f"⚠️  Detection Counter: {signature} = {current_count}/{THRESHOLD_COUNT}")

    # STEP 4: Define Risky (Threshold Check)
    if current_count >= THRESHOLD_COUNT:
        print(f"🚨 THRESHOLD REACHED! Creating Incident for: {signature}")
        
        new_incident = Incident(
            signature=signature,
            project=log.project,
            service=log.service,
            error_message=log.message,
            count=current_count,
            first_seen=error_buffer[signature][0],
            last_seen=log.timestamp,
            severity = "HIGH" if log.level == "ERROR" else "CRITICAL",
            status="Open"
        )
        
        db.add(new_incident)
        await db.commit()
        await db.refresh(new_incident)  
        
        del error_buffer[signature]
        
        return new_incident
    
    return None
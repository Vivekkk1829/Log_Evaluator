import asyncio
from datetime import datetime, timedelta
from sqlalchemy.future import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Incident, IncidentAnalysis
from app.database import AsyncSessionLocal

# ✅ NEW IMPORTS FOR RAG
from app.ai import run_analysis_chain
from app.vector_store import search_similar_incidents, store_incident_fingerprint

error_buffer = {} 

THRESHOLD_COUNT = 3  
TIME_WINDOW_SECONDS = 120 

# --- 1. THE LOGIC ENGINE ---
async def process_log_for_incidents(log, db: AsyncSession):
    # DEBUG: Check if we are receiving logs
    # print(f"📥 Log Received: {log.service} | {log.level}") 

    if log.level not in ["ERROR", "CRITICAL", "FATAL"]:
        return None

    signature = f"{log.project}|{log.service}|{log.message}"
    now = datetime.utcnow()

    # 1️⃣ Check existing OPEN incident (Database Check)
    try:
        result = await db.execute(
            select(Incident).where(
                Incident.signature == signature,
                Incident.status == "OPEN" 
            )
        )
        existing_incident = result.scalar_one_or_none()

        if existing_incident:
            print(f"🔄 Updating existing incident: {signature}")
            existing_incident.count += 1
            existing_incident.last_seen = now
            await db.commit()
            return existing_incident
    except Exception as e:
        print(f"❌ DB Check Failed: {e}")
        return None

    # 2️⃣ Count in memory (RAM Check)
    timestamps = error_buffer.setdefault(signature, [])
    timestamps.append(now)

    # 3️⃣ Threshold Check
    if len(timestamps) >= THRESHOLD_COUNT:
        cutoff = now - timedelta(seconds=TIME_WINDOW_SECONDS)
        recent_timestamps = [t for t in timestamps if t > cutoff]
        error_buffer[signature] = recent_timestamps
        
        if len(recent_timestamps) >= THRESHOLD_COUNT:
            print(f"🚨 Threshold Reached! Creating Incident: {signature}")
            
            # A. Save the Incident (Hard Fact)
            try:
                new_incident = Incident(
                    signature=signature,
                    project=log.project,
                    service=log.service,
                    error_message=log.message,
                    count=len(recent_timestamps),
                    first_seen=recent_timestamps[0],
                    last_seen=now,
                    severity="CRITICAL" if log.level == "CRITICAL" else "HIGH",
                    status="OPEN"
                )

                db.add(new_incident)
                await db.commit()
                await db.refresh(new_incident)
                print(f"✅ Incident Saved to DB (ID: {new_incident.id})")
            except Exception as e:
                print(f"❌ Failed to save Incident to DB: {e}")
                return None

            # --- 🚀 RAG PIPELINE START ---
            print("🔍 Starting RAG Analysis...")

            # 1. Create Semantic Fingerprint
            fingerprint = (
                f"Error: {new_incident.error_message}. "
                f"Service: {new_incident.service}. "
                f"Project: {new_incident.project}."
            )

            # 2. Search Pinecone (Protected Block)
            rag_context_str = "No similar past incidents found."
            try:
                print("🌲 DEBUG: Searching Pinecone...")
                pinecone_matches = await search_similar_incidents(fingerprint, top_k=3)
                
                if pinecone_matches:
                    print(f"🌲 Found {len(pinecone_matches)} matches in Pinecone.")
                    
                    past_ids = []
                    for m in pinecone_matches:
                        if "incident_id" in m.metadata:
                            past_ids.append(int(m.metadata["incident_id"]))
                    
                    if past_ids:
                        print(f"📚 Fetching SQL history for IDs: {past_ids}")
                        stmt = select(IncidentAnalysis).where(IncidentAnalysis.incident_id.in_(past_ids))
                        result = await db.execute(stmt)
                        past_analyses = result.scalars().all()
                        
                        if past_analyses:
                            rag_context_str = "\n".join([
                                f"- Past Issue Root Cause: {a.root_cause} | Suggested Fixes: {a.suggested_actions}"
                                for a in past_analyses
                            ])
                            print("📚 Retrieved solutions from SQL history.")
            except Exception as e:
                print(f"⚠️ Pinecone/History Lookup Failed (Continuing anyway): {e}")

            # 4. Run the AI Chain (Protected Block)
            print("🧠 Asking Gemini...")
            summary = {
                "project": new_incident.project,
                "service": new_incident.service,
                "error": new_incident.error_message,
                "count": new_incident.count
            }
            
            ai_result = None
            try:
                ai_result = await run_analysis_chain(summary, history_text=rag_context_str)
                if not ai_result:
                    print("⚠️ DEBUG: Gemini returned None (possible parsing error).")
            except Exception as e:
                print(f"❌ AI Chain Failed: {e}")

            if ai_result:
                print("✅ Analysis Received. Saving to DB...")
                
                try:
                    # 5. Save Analysis to SQL
                    analysis_entry = IncidentAnalysis(
                        incident_id=new_incident.id,
                        root_cause=ai_result["root_cause"],
                        suggested_actions=ai_result["suggested_actions"],
                        confidence=ai_result["confidence"],
                        model_used="gemini-rag"
                    )
                    db.add(analysis_entry)
                    await db.commit()
                    print("🎉 Analysis Saved Successfully!")

                    # 6. Index CURRENT Incident in Pinecone
                    print("📌 Indexing current incident in Pinecone...")
                    await store_incident_fingerprint(new_incident, fingerprint)
                    
                except Exception as e:
                    print(f"❌ DB Save Analysis Failed: {e}")

            # ---------------------------------------------

            del error_buffer[signature]
            return new_incident
        
    return None

# --- BACKGROUND CLEANER (Unchanged) ---
async def background_cleaner():
    print("🧹 Background cleaner started...")
    while True:
        await asyncio.sleep(60)
        now = datetime.utcnow()
        
        # Job 1: Clean RAM
        cutoff_buffer = now - timedelta(seconds=TIME_WINDOW_SECONDS)
        keys_to_check = list(error_buffer.keys())
        for signature in keys_to_check:
            timestamps = error_buffer[signature]
            valid_timestamps = [t for t in timestamps if t > cutoff_buffer]
            if not valid_timestamps:
                del error_buffer[signature]
            else:
                error_buffer[signature] = valid_timestamps

        # Job 2: Auto-Resolve DB
        cutoff_db = now - timedelta(minutes=5)
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    select(Incident).where(
                        Incident.status == "OPEN",
                        Incident.last_seen < cutoff_db
                    )
                )
                stale_incidents = result.scalars().all()
                if stale_incidents:
                    print(f"✅ Auto-resolving {len(stale_incidents)} incidents...")
                    for incident in stale_incidents:
                        incident.status = "RESOLVED"
                        incident.resolved_at = now
                    await db.commit()
            except Exception as e:
                print(f"❌ Error in auto-resolve task: {e}")
                await db.rollback()
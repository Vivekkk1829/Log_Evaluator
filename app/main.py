from fastapi import FastAPI, Depends,HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import List
from contextlib import asynccontextmanager
from sqlalchemy.exc import SQLAlchemyError
from app.database import engine, Base, get_db
from app.models import LogEntry,Incident
from app.schemas import LogCreate, LogResponse,IncidentResponse
from app.logic import process_log_for_incidents

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()

app = FastAPI(title="Log Ingestor", lifespan=lifespan)


@app.post("/logs", response_model=LogResponse)
async def create_log(
    log_data: LogCreate,
    db: AsyncSession = Depends(get_db)
):
    try:
        full_json = log_data.model_dump(mode="json")

        new_log = LogEntry(
            project=log_data.project,
            service=log_data.service,
            level=log_data.level,
            message=log_data.message,
            timestamp=log_data.timestamp,
            raw_data=full_json
        )

        db.add(new_log)
        await db.commit()
        await db.refresh(new_log)
        await process_log_for_incidents(new_log, db)
        return new_log

    except SQLAlchemyError as e:
        await db.rollback()
        print(f"❌ Database Error: {str(e)}")
        raise HTTPException(status_code=500, detail="Database error: Could not save log.")

    except Exception as e:
        await db.rollback()
        print(f"❌ Unexpected Error: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal Server Error")
    
@app.get('/')
async def root():
    return {'message':'working'}

@app.get("/incidents", response_model=List[IncidentResponse]) # ✅ Uses the imported schema
async def get_incidents(db: AsyncSession = Depends(get_db)):
    try:
      result = await db.execute(select(Incident).order_by(Incident.last_seen.desc()))
      return result.scalars().all()
    except Exception as e:
        print(f"❌ Unexpected Error: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal Server Error")
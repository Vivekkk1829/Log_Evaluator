from fastapi import FastAPI, Depends,HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from typing import List
import asyncio
from contextlib import asynccontextmanager
from sqlalchemy.exc import SQLAlchemyError
from app.database import engine, Base, get_db
from app.models import LogEntry,Incident
from app.schemas import LogCreate, LogResponse,IncidentResponse
from app.logic import process_log_for_incidents,background_cleaner

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    cleaner_task = asyncio.create_task(background_cleaner())
    yield
    cleaner_task.cancel()
    try:
        await cleaner_task
    except asyncio.CancelledError:
        print("🛑 Background cleaner stopped.")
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

@app.get("/incidents", response_model=List[IncidentResponse])
async def get_incidents(db: AsyncSession = Depends(get_db)):
    try:
        # 2. Update the query with .options(...)
        result = await db.execute(
            select(Incident)
            .options(selectinload(Incident.analysis)) # 👈 Forces DB to fetch AI data too
            .order_by(Incident.last_seen.desc())
        )
        return result.scalars().all()

    except Exception as e:
        print(f"❌ Unexpected Error: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal Server Error")
from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks, Request
from sqlalchemy.orm import Session
from pydantic import BaseModel
from datetime import datetime
import asyncio
from models import WorkItem, RCA
from database import get_db
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

app = FastAPI()

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# In-memory for debouncing
debounce_cache = {}

# In-memory for signals
signals_store = []

class Signal(BaseModel):
    component_id: str
    payload: dict
    timestamp: datetime

class RCAData(BaseModel):
    start_time: datetime
    end_time: datetime
    root_cause_category: str
    fix_applied: str
    prevention_steps: str

class Signal(BaseModel):
    component_id: str
    payload: dict
    timestamp: datetime

class RCAData(BaseModel):
    start_time: datetime
    end_time: datetime
    root_cause_category: str
    fix_applied: str
    prevention_steps: str

@app.post("/signals")
@limiter.limit("1000/minute")
async def ingest_signal(request: Request, signal: Signal, background_tasks: BackgroundTasks):
    # Store raw signal in memory
    signal_doc = {
        "component_id": signal.component_id,
        "payload": signal.payload,
        "timestamp": signal.timestamp.isoformat()
    }
    signals_store.append(signal_doc)
    signal_id = len(signals_store) - 1

    # Debouncing: check if recent signal for component
    now = datetime.utcnow()
    last_time = debounce_cache.get(signal.component_id)
    if not last_time or (now - last_time).total_seconds() > 10:
        # Create work item
        background_tasks.add_task(create_work_item, signal.component_id, str(signal_id))
        # Set debounce
        debounce_cache[signal.component_id] = now

    return {"status": "ingested"}

def create_work_item(component_id: str, signal_id: str):
    # Create work item in DB
    from database import SessionLocal
    db = SessionLocal()
    try:
        work_item = WorkItem(component_id=component_id)
        db.add(work_item)
        db.commit()
        db.refresh(work_item)
        print(f"Created work item {work_item.id} for {component_id}")
    finally:
        db.close()

@app.get("/incidents")
async def get_incidents(db: Session = Depends(get_db)):
    incidents = db.query(WorkItem).all()
    return incidents

@app.get("/incidents/{id}/signals")
async def get_signals(id: int, db: Session = Depends(get_db)):
    work_item = db.query(WorkItem).filter(WorkItem.id == id).first()
    if not work_item:
        raise HTTPException(status_code=404, detail="Incident not found")
    # For simplicity, return all signals for the component
    component_signals = [s for s in signals_store if s["component_id"] == work_item.component_id]
    return component_signals

@app.put("/incidents/{id}/status")
async def update_status(id: int, status: str, db: Session = Depends(get_db)):
    work_item = db.query(WorkItem).filter(WorkItem.id == id).first()
    if not work_item:
        raise HTTPException(status_code=404, detail="Incident not found")
    # State transition logic
    valid_transitions = {
        "OPEN": ["INVESTIGATING"],
        "INVESTIGATING": ["RESOLVED"],
        "RESOLVED": ["CLOSED"]
    }
    if status not in valid_transitions.get(work_item.status, []):
        raise HTTPException(status_code=400, detail="Invalid status transition")
    work_item.status = status
    db.commit()
    return work_item

@app.post("/incidents/{id}/rca")
async def submit_rca(id: int, rca_data: RCAData, db: Session = Depends(get_db)):
    work_item = db.query(WorkItem).filter(WorkItem.id == id).first()
    if not work_item:
        raise HTTPException(status_code=404, detail="Incident not found")
    if work_item.status != "RESOLVED":
        raise HTTPException(status_code=400, detail="Can only submit RCA for RESOLVED incidents")
    
    # Calculate MTTR
    mttr = (rca_data.end_time - rca_data.start_time).total_seconds()
    
    rca = RCA(
        work_item_id=id,
        start_time=rca_data.start_time,
        end_time=rca_data.end_time,
        root_cause_category=rca_data.root_cause_category,
        fix_applied=rca_data.fix_applied,
        prevention_steps=rca_data.prevention_steps,
        mttr=mttr
    )
    db.add(rca)
    db.commit()
    work_item.rca_id = rca.id
    db.commit()
    return rca

@app.get("/health")
async def health():
    return {"status": "healthy"}

# Observability: print throughput every 5 seconds
@app.on_event("startup")
async def startup_event():
    asyncio.create_task(throughput_monitor())

signal_count = 0

async def throughput_monitor():
    global signal_count
    while True:
        await asyncio.sleep(5)
        print(f"Signals/sec: {signal_count / 5}")
        signal_count = 0

@app.middleware("http")
async def count_signals(request, call_next):
    global signal_count
    response = await call_next(request)
    if request.url.path == "/signals":
        signal_count += 1
    return response
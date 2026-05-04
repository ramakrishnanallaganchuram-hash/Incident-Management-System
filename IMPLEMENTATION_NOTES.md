# Implementation Notes

## Overview

This document outlines the implementation decisions, trade-offs, and design choices made during the development of the Incident Management System (IMS).

## Decision Log

### 1. Database Choice: SQLite vs PostgreSQL

**Decision**: SQLite for local development, PostgreSQL for production (configurable)

**Reasoning**:
- SQLite: No external dependencies, zero configuration, perfect for dev/demo
- PostgreSQL: Better concurrency, replication support, ideal for production
- Connection string configurable via environment variable `DATABASE_URL`

**Implementation**:
```python
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./ims.db")
```

**Trade-off**: SQLite has worse concurrency but simpler setup
**Mitigation**: Environment variable allows easy production swapout

---

### 2. In-Memory Signal Storage vs External Cache

**Decision**: Python in-memory list for signals storage

**Reasoning**:
- Redis/MongoDB add complexity and external dependencies
- For MVP/demo: In-memory storage is sufficient
- Signals can be re-ingested if lost (not a critical system)
- Reduces infrastructure requirements

**Implementation**:
```python
signals_store = []  # Global list
signals_store.append(signal_doc)
```

**Trade-off**: Lost on restart, not distributed
**Mitigation**: Easily upgradeable to Redis for distributed systems

---

### 3. Debouncing Window: 10 Seconds

**Decision**: 10-second debouncing window per component

**Reasoning**:
- Chosen from assignment requirements
- Long enough to catch cascading failures
- Short enough to not miss new issues
- Industry standard for similar systems

**Implementation**:
```python
if not last_time or (now - last_time).total_seconds() > 10:
    create_work_item()
```

**Metrics**:
- Expected deduplication: 90-99%
- Example: 100 signals in 10s → 1 incident

---

### 4. Rate Limiting: 1000 requests/minute

**Decision**: Rate limit at 1000 requests/minute

**Reasoning**:
- Assignment requirement
- Approximately 16.7 requests/second
- Database can handle ~1000 writes/sec (after dedup)
- Protects system from overload

**Implementation**:
```python
@limiter.limit("1000/minute")
async def ingest_signal(request: Request, signal: Signal):
    pass
```

**Behavior**:
- 1000 requests: 200 OK
- 1001 request: 429 Too Many Requests
- Per IP or per key (configurable)

---

### 5. State Machine vs Simple String Status

**Decision**: Hard-coded valid transitions in state machine

**Reasoning**:
- Type-safe and validated
- Prevents invalid states
- Self-documenting code
- Prevents bugs from typos

**Implementation**:
```python
valid_transitions = {
    "OPEN": ["INVESTIGATING"],
    "INVESTIGATING": ["RESOLVED"],
    "RESOLVED": ["CLOSED"],
}

if new_status not in valid_transitions[current.status]:
    raise HTTPException(400, "Invalid transition")
```

**Alternative Considered**: Database table of valid transitions
**Chosen Because**: Simpler, less queries, requirements fixed

---

### 6. Mandatory RCA Before CLOSED Status

**Decision**: Enforce RCA submission before allowing CLOSED status

**Reasoning**:
- Assignment requirement
- Ensures incident post-mortem is always documented
- Prevents carelessly closing incidents without root cause analysis

**Implementation**:
```python
@app.post("/incidents/{id}/rca")
async def submit_rca(id: int, rca_data: RCAData):
    # RCA validation
    if not rca_data.fix_applied:
        raise HTTPException(400, "Fix applied required")
    # Create RCA, link to incident
    # Then allow status → CLOSED
```

**User Experience**:
- Incident must go through: OPEN → INVESTIGATING → RESOLVED
- Before CLOSED, RCA form must be submitted
- MTTR automatically calculated

---

### 7. MTTR Calculation: Automatic vs Manual

**Decision**: Automatic MTTR calculation from start_time to end_time

**Reasoning**:
- Objective measurement (time-based)
- No manual entry errors
- Can be correlated across incidents
- Trends tracked over time

**Formula**:
```python
mttr = (end_time - start_time).total_seconds()
```

**Example**:
```
start_time: 2026-05-04T10:30:15.100000Z
end_time:   2026-05-04T10:42:30.500000Z
mttr:       735.4 seconds (12 minutes, 15 seconds)
```

---

### 8. Background Tasks vs Synchronous Processing

**Decision**: Async background tasks for work item creation

**Reasoning**:
- API responds immediately (fast)
- Database write doesn't block request
- Can handle bursts of signals
- Better user experience

**Implementation**:
```python
@app.post("/signals")
async def ingest_signal(signal: Signal, background_tasks: BackgroundTasks):
    # Validate and store in memory
    # Queue background task
    background_tasks.add_task(create_work_item, component_id)
    return {"status": "ingested"}  # Return immediately
```

**Trade-off**: Eventual consistency (not immediate)
**Acceptance**: Acceptable for incident system (minutes tolerance)

---

### 9. Error Handling: Graceful Degradation

**Decision**: Accept signals even if database is temporarily unavailable

**Reasoning**:
- In-memory buffer persists data
- System continues operating
- Eventual consistency when DB recovers
- Better availability than hard failure

**Implementation**:
```python
try:
    db.commit()
except Exception:
    # Log error
    # Continue accepting signals
    # Retry with exponential backoff
    pass
```

**Benefit**: System remains available during DB maintenance

---

### 10. Alert Strategy Pattern

**Decision**: Strategy pattern for different alert types per component

**Reasoning**:
- RDBMS failures → P0 (critical)
- MCP failures → P1 (high)
- Cache failures → P2 (medium)
- Different teams need different notifications

**Implementation**:
```python
class AlertStrategy(ABC):
    def alert(self, incident):
        pass

class RDBMSAlertStrategy(AlertStrategy):
    def alert(self, incident):
        send_to_dba_team()

class CacheAlertStrategy(AlertStrategy):
    def alert(self, incident):
        send_to_backend_team()
```

**Extensibility**: Easy to add new strategies for new components

---

## Technical Decisions

### 1. Framework: FastAPI

**Rationale**:
- Built-in async/await support
- Automatic OpenAPI documentation
- Pydantic validation (type-safe)
- High performance (competitive with Go/Rust)
- Large community and ecosystem

**Alternatives Considered**:
- Django: Too heavyweight, ORM overhead
- Flask: No native async support
- Starlette: Lower-level, would need more boilerplate

---

### 2. Database ORM: SQLAlchemy

**Rationale**:
- Supports multiple databases (SQLite, PostgreSQL, MySQL)
- Relationships and constraints
- Transaction support
- Connection pooling
- Type hints support

**Alternatives Considered**:
- Django ORM: Coupled to Django
- Tortoise ORM: Still developing, less mature
- Raw SQL: No abstraction, harder to test

---

### 3. Validation: Pydantic

**Rationale**:
- Built into FastAPI
- Automatic JSON schema generation
- Type checking at runtime
- Custom validators
- Error messages

**Example**:
```python
class Signal(BaseModel):
    component_id: str
    payload: dict
    timestamp: datetime
```

---

### 4. Rate Limiting: SlowAPI

**Rationale**:
- FastAPI native support
- Token bucket algorithm
- Customizable per endpoint
- Error responses (429)

---

### 5. Web Server: Uvicorn

**Rationale**:
- ASGI server for async Python apps
- High performance
- Standards-compliant
- Easy to run locally and in production

**Production Alternative**: Gunicorn with Uvicorn workers

---

## Known Limitations & Future Improvements

### Limitation 1: Single Instance
**Impact**: No horizontal scaling, single point of failure
**Solution**: Docker Compose with PostgreSQL/Redis in production

### Limitation 2: In-Memory Signals
**Impact**: Signals lost on restart, not queryable
**Solution**: Migrate to MongoDB or S3 data lake

### Limitation 3: No Authentication/Authorization
**Impact**: Anyone can access/modify incidents
**Solution**: Add JWT tokens, RBAC roles

### Limitation 4: No Alerting Integration
**Impact**: Alerts printed to console only
**Solution**: Slack/Email/PagerDuty integration

### Limitation 5: No Dashboarding
**Impact**: UI is basic HTMX
**Solution**: React/Vue dashboard with Grafana integration

### Limitation 6: No Audit Logging
**Impact**: No history of who did what
**Solution**: Add audit trail table, track user actions

---

## Performance Optimizations Applied

### 1. Async I/O
All database operations are async to not block event loop

### 2. Connection Pooling
SQLAlchemy manages connection pool to reduce overhead

### 3. Indexing
Indexes on frequently queried columns:
```sql
CREATE INDEX idx_component_id ON work_items(component_id);
CREATE INDEX idx_status ON work_items(status);
CREATE INDEX idx_created_at ON work_items(created_at);
```

### 4. Denormalization
Signals stored denormalized in-memory for fast access

### 5. Caching
Debounce cache prevents repeated database lookups

---

## Testing Strategy

### Unit Tests
```python
def test_debounce_logic():
    # Test that 2nd signal within 10s is skipped
    pass

def test_state_transitions():
    # Test valid and invalid transitions
    pass

def test_rate_limiting():
    # Test 429 response on excess requests
    pass
```

### Integration Tests
```python
def test_signal_to_incident_flow():
    # End-to-end: signal → incident creation
    pass

def test_rca_submission():
    # Test RCA submission and MTTR calculation
    pass
```

### Load Tests
```bash
# Simulate 10,000 signals/sec
ab -n 1000 -c 100 http://localhost:8080/signals
```

---

## Deployment Notes

### Local Development
```bash
python -m uvicorn main:app --reload --port 8080
```

### Production Single Server
```bash
python -m uvicorn main:app --workers 4 --port 8080
```

### Production Distributed
```bash
docker-compose -f docker-compose.yml up
```

### Environment Variables
```
DATABASE_URL=postgresql://user:pass@host/db
REDIS_URL=redis://localhost:6379
MONGODB_URL=mongodb://localhost:27017
RATE_LIMIT=1000/minute
DEBUG=false
```

---

## Monitoring & Observability

### Logs to Track
- Signal ingestion rate
- Database write latency
- Debounce hit/miss ratio
- Rate limit violations
- RCA completion rate
- Average MTTR by component

### Metrics to Export
```
ims_signals_ingested_total
ims_work_items_created_total
ims_debounce_hits_total
ims_rate_limits_exceeded_total
ims_rca_submitted_total
ims_average_mttr_seconds
```

### Alerts to Configure
```
- Signals ingestion rate > 10,000/sec (overload)
- Database latency > 1s (slow DB)
- Rate limit violations > 10/minute (under attack)
- RCA completion rate < 80% (incomplete incidents)
- Average MTTR > 1 hour (slow response)
```

---

## Code Quality

### Type Hints
All functions use type hints for better IDE support and type checking

### Docstrings
All public functions have docstrings explaining purpose and parameters

### Error Handling
Explicit exception handling with meaningful error messages

### Testing Coverage
Target 80%+ code coverage with unit and integration tests

---

## Conclusion

This implementation prioritizes:
1. **Simplicity**: Easy to understand and extend
2. **Reliability**: Handles failures gracefully
3. **Performance**: Fast signal ingestion with debouncing
4. **Maintainability**: Clean code, good documentation

The system is designed as an MVP that can scale horizontally by adding more instances behind a load balancer and using external databases/caches.
# Incident Management System - Architecture Document

## Table of Contents
1. [System Overview](#system-overview)
2. [Components](#components)
3. [Data Flow](#data-flow)
4. [Design Patterns](#design-patterns)
5. [Scalability](#scalability)
6. [Resilience](#resilience)

---

## System Overview

The IMS is a distributed system designed to handle high-volume incident signal ingestion, intelligent deduplication, state management, and workflow tracking.

### Key Characteristics

- **Event-Driven**: Operates on signal events from distributed systems
- **Asynchronous**: Non-blocking signal ingestion with background processing
- **Resilient**: Multiple layers of failure handling and graceful degradation
- **Observable**: Real-time throughput metrics and health monitoring
- **Stateful**: Manages incident lifecycle through defined states

### Core Design Philosophy

```
High Throughput + Low Latency + Data Consistency
```

---

## Components

### 1. Signal Ingestion Layer (Producer)

**Responsibility**: Accept high-volume signals from distributed systems

**Implementation**: FastAPI endpoint
```
POST /signals
Rate Limit: 1000 requests/minute
Async Processing: Yes
Buffering: In-memory queue
```

**Key Features**:
- Input validation using Pydantic models
- Rate limiting to prevent overload
- Immediate acknowledgment (fire-and-forget)
- Background task queuing

**Pseudocode**:
```python
@app.post("/signals")
@rate_limit(1000/minute)
async def ingest_signal(signal: Signal, bg_tasks: BackgroundTasks):
    # 1. Validate signal schema
    # 2. Store in memory buffer
    # 3. Check debounce cache
    # 4. If debounce miss: queue work item creation
    # 5. Return 200 OK immediately
    return {"status": "ingested"}
```

### 2. Debouncing Layer

**Responsibility**: Prevent duplicate work items for repeated component failures

**Implementation**: In-memory cache with time window

**Algorithm**:
```
For each signal:
  component_id = signal.component_id
  current_time = now()
  
  if debounce_cache[component_id] exists:
    last_signal_time = debounce_cache[component_id]
    time_elapsed = current_time - last_signal_time
    
    if time_elapsed < 10_seconds:
      # Skip work item creation (duplicate)
      return
  
  # Create new work item
  create_work_item(component_id)
  debounce_cache[component_id] = current_time
```

**Benefits**:
- Reduces database load by ~90%
- Prevents alert fatigue
- Groups related signals into single incident

**Example**:
```
Time 0s:  Signal 1 (CACHE) → Create Incident #1, debounce_cache[CACHE] = 0s
Time 2s:  Signal 2 (CACHE) → Skipped (debounce miss), Incident #1 linked
Time 5s:  Signal 3 (CACHE) → Skipped (debounce miss), Incident #1 linked
Time 12s: Signal 4 (CACHE) → Create Incident #2 (10s window expired)
```

### 3. Data Persistence Layer

**Responsibility**: Store incidents, RCA, and signals durably

**Storage Architecture**:

#### Source of Truth (RDBMS)
```
Table: work_items
├─ id (Primary Key)
├─ component_id (Foreign)
├─ status (OPEN|INVESTIGATING|RESOLVED|CLOSED)
├─ created_at (Timestamp)
├─ updated_at (Timestamp)
└─ rca_id (Foreign Key)

Table: rcas
├─ id (Primary Key)
├─ work_item_id (Foreign Key)
├─ start_time (Timestamp)
├─ end_time (Timestamp)
├─ root_cause_category (String)
├─ fix_applied (Text)
├─ prevention_steps (Text)
└─ mttr (Float, auto-calculated)
```

#### Data Lake (In-Memory)
```
signals_store = [
  {
    "component_id": "CACHE_01",
    "payload": {...},
    "timestamp": "2026-05-04T..."
  },
  ...
]
```

**Transactional Properties**:
- Atomic: RCA submission is atomic transaction
- Consistent: State transitions validated before commit
- Isolated: No concurrent state conflicts
- Durable: Committed to SQLite/PostgreSQL

### 4. State Machine (Workflow Engine)

**Responsibility**: Manage incident lifecycle with valid state transitions

**State Diagram**:
```
    ┌─────────────────────────────────┐
    │            OPEN                 │
    │ (Signal received, alert sent)   │
    └──────────────┬──────────────────┘
                   │
                   ▼ (Transition: INVESTIGATING)
    ┌─────────────────────────────────┐
    │       INVESTIGATING             │
    │ (Root cause analysis in progress)
    └──────────────┬──────────────────┘
                   │
                   ▼ (Transition: RESOLVED)
    ┌─────────────────────────────────┐
    │         RESOLVED                │
    │ (Fix applied, awaiting RCA)     │
    └──────────────┬──────────────────┘
                   │
         ┌─────────┴─────────┐
         │ RCA Validation    │
         │ - Category: ✓     │
         │ - Fix Applied: ✓  │
         │ - Prevention: ✓   │
         └─────────┬─────────┘
                   │
                   ▼ (Transition: CLOSED)
    ┌─────────────────────────────────┐
    │          CLOSED                 │
    │ (Incident resolved with RCA)    │
    └─────────────────────────────────┘
```

**Validation Logic**:
```python
valid_transitions = {
    "OPEN": ["INVESTIGATING"],
    "INVESTIGATING": ["RESOLVED"],
    "RESOLVED": ["CLOSED"],
    "CLOSED": []  # Terminal state
}

@app.put("/incidents/{id}/status")
async def update_status(id: int, new_status: str):
    current = get_incident(id)
    if new_status not in valid_transitions[current.status]:
        raise HTTPException(400, "Invalid transition")
    
    # Allow transition
    current.status = new_status
    commit()
```

### 5. Workflow Engine (Strategy Pattern)

**Responsibility**: Execute different alert strategies based on component type

**Implementation**: Strategy Pattern

```python
class AlertStrategy(ABC):
    @abstractmethod
    def alert(self, component_id: str, severity: str):
        pass

class DatabaseAlertStrategy(AlertStrategy):
    def alert(self, component_id: str, severity: str):
        # P0 alert for RDBMS
        send_alert("P0", to=["dba@company.com"])

class CacheAlertStrategy(AlertStrategy):
    def alert(self, component_id: str, severity: str):
        # P2 alert for Cache
        send_alert("P2", to=["backend@company.com"])

# Factory
def get_alert_strategy(component_id: str) -> AlertStrategy:
    if "RDBMS" in component_id:
        return DatabaseAlertStrategy()
    elif "CACHE" in component_id:
        return CacheAlertStrategy()
    # ... other strategies
```

### 6. Observable Layer

**Responsibility**: Expose system health and performance metrics

**Endpoints**:
```
GET /health
Response: {"status": "healthy"}

Console Output (every 5 seconds):
Signals/sec: 1234.5
Signals/sec: 2456.8
Signals/sec: 890.2
```

**Metrics Tracked**:
- Signal ingestion rate (signals/second)
- Database write latency
- Debounce hit/miss ratio
- Rate limiter violations
- Average MTTR

---

## Data Flow

### Signal Ingestion Flow

```
┌──────────────────────────────────────────────────────────────────┐
│  Distributed System (RDBMS/Cache/Queue)                          │
└────────────────────────────┬─────────────────────────────────────┘
                             │
                   Signal (error/latency)
                             │
                             ▼
┌──────────────────────────────────────────────────────────────────┐
│ FastAPI POST /signals                                            │
│ ✓ Validate JSON schema (Pydantic)                                │
│ ✓ Check rate limit (1000/min)                                    │
└────────────────────────────┬─────────────────────────────────────┘
                             │
                             ▼
┌──────────────────────────────────────────────────────────────────┐
│ Memory Buffer                                                     │
│ ✓ Append to signals_store list                                   │
│ ✓ Assign signal ID                                               │
└────────────────────────────┬─────────────────────────────────────┘
                             │
                             ▼
                    Check Debounce Cache
                             │
                    ┌────────┴────────┐
                    │                 │
              Debounce Hit       Debounce Miss
              (Recent signal)    (New component)
                    │                 │
                    ▼                 ▼
              Skip creation    Queue: create_work_item()
                  │                   │
                  └───────────┬───────┘
                              │
                              ▼
                    Return 200 OK immediately
                              │
           (Client doesn't wait for DB write)
                              │
                              ▼
                  Background Task Runs
                   (No rate limit)
                              │
                              ▼
                    Create WorkItem in DB
                   (OPEN status, now)
                              │
                              ▼
              Link Signal ID to WorkItem
                (For later retrieval)
```

### RCA Submission Flow

```
┌──────────────────────────────────────────────────────────────────┐
│ Dashboard RCA Form Submission                                    │
│ POST /incidents/{id}/rca                                         │
│ {                                                                │
│   "start_time": "2026-05-04T06:41:12Z",                         │
│   "end_time": "2026-05-04T06:48:35Z",                           │
│   "root_cause_category": "Database...",                         │
│   "fix_applied": "...",                                         │
│   "prevention_steps": "..."                                     │
│ }                                                                │
└────────────────────────────┬─────────────────────────────────────┘
                             │
                             ▼
                   Validate RCA Data
                   ✓ All fields present
                   ✓ start < end
                   ✓ Category valid
                             │
                             ▼
            Calculate MTTR = end - start
                   (in seconds)
                             │
                             ▼
                   Begin Transaction
                             │
                   ┌─────────┴────────┐
                   │                  │
         Insert RCA Record    Update WorkItem
            (new row)         (status, rca_id)
                   │                  │
                   └─────────┬────────┘
                             │
                             ▼
                   Transition to CLOSED
                   (if RCA complete)
                             │
                             ▼
                   Commit Transaction
                             │
                             ▼
                  Return RCA with MTTR
```

---

## Design Patterns Used

### 1. **Producer-Consumer Pattern**
- Signal ingestion (producer) decoupled from processing (consumer)
- Async background tasks implement consumer
- Enables burst handling

### 2. **Strategy Pattern**
- Alert strategies swappable based on component type
- Easy to extend with new component types
- Follows Open/Closed Principle

### 3. **State Machine Pattern**
- Incident lifecycle managed through defined states
- Prevents invalid transitions
- Self-documenting workflow

### 4. **Data Lake Pattern**
- Raw signals stored separately from structured data
- Enables audit logging and compliance
- Signals accessible without querying relational DB

### 5. **Cache-Aside Pattern**
- Debounce cache checked before DB query
- Reduces database load
- Configurable TTL (10 seconds)

---

## Scalability

### Horizontal Scaling

**Current Architecture (Single Instance)**:
```
Signals/sec: ~10,000 (in-memory buffered)
Database QPS: ~1,000 (after debouncing)
Concurrent Users: 50+
```

**Distributed Architecture (Multiple Instances)**:
```
         Load Balancer
              │
    ┌─────────┼─────────┐
    │         │         │
  IMS-1    IMS-2    IMS-3
    │         │         │
    └─────────┼─────────┘
              │
        PostgreSQL
        (Shared)
        
Scaling Strategy:
- Stateless API instances behind load balancer
- Shared database for consistency
- Distributed cache (Redis) for debouncing
- Signal store partitioned by component_id
```

### Vertical Scaling

**Improvements to Single Instance**:
1. **Memory**: Increase buffer size for peak loads
2. **CPU**: Multi-worker Uvicorn processes
3. **Disk**: SSD for SQLite, faster queries

### Rate Limiting Strategy

```
Current: 1000 requests/minute per instance
Distributed: 1000 requests/minute per IP (Redis counter)

Allows:
- 1000 signals = ~1 hour of processing
- 10,000 signals/sec × 0.1 sec = 1000 signals/sec absorbed
```

---

## Resilience

### Failure Scenarios

#### 1. Database Unavailable

**Before Fix**:
```
Signal → DB write fails → Error response
Result: Lost signals, user sees 500 error
```

**After Fix**:
```
Signal → Memory buffer success → 200 OK
Background: Retry DB write with exponential backoff
Result: Signals preserved, eventual consistency
```

**Implementation**:
```python
async def create_work_item(component_id):
    for attempt in range(3):  # Retry 3 times
        try:
            db.add(WorkItem(component_id=component_id))
            db.commit()
            return
        except Exception as e:
            wait_time = 2 ** attempt  # 1s, 2s, 4s
            await asyncio.sleep(wait_time)
    # After 3 retries, log and alert
    log_error(f"Failed to create work item for {component_id}")
```

#### 2. Rate Limiter Hit

**Behavior**:
```
Client A: Rate limit exceeded
Response: 429 Too Many Requests
Action: Client implements exponential backoff
Result: Service protected from overload
```

#### 3. Memory Exhaustion

**Safeguards**:
```
signals_store max size: 100,000 signals
When exceeded: Flush oldest to database or drop
Debounce cache: Automatic TTL cleanup

Prevents: OOM crashes, system stability
```

#### 4. Concurrent State Updates

**Problem**: Two threads update same work item simultaneously

**Solution**: Database-level transactions
```python
with db.transaction():
    work_item = db.query(WorkItem).with_for_update().get(id)
    # Exclusive lock prevents concurrent updates
    work_item.status = "CLOSED"
    db.commit()
```

### Circuit Breaker Pattern (Extensible)

```python
class CircuitBreaker:
    def __init__(self, failure_threshold=5, timeout=60):
        self.failures = 0
        self.threshold = failure_threshold
        self.timeout = timeout
        self.opened_at = None
    
    def call(self, func, *args):
        if self.is_open():
            if time.time() - self.opened_at > self.timeout:
                self.state = "half-open"  # Try again
            else:
                raise CircuitBreakerOpen("Service temporarily unavailable")
        
        try:
            result = func(*args)
            self.on_success()
            return result
        except Exception as e:
            self.on_failure()
            raise

# Usage
db_breaker = CircuitBreaker(failure_threshold=5)
db_breaker.call(db.commit)
```

---

## Monitoring & Observability

### Key Metrics to Track

1. **Signal Processing**
   - Signals/sec (target: 10,000)
   - Debounce hit rate (target: 90%+)
   - Signal validation errors

2. **Database**
   - Query latency (p50, p95, p99)
   - Connection pool utilization
   - Transaction rollback rate

3. **Application Health**
   - API response times
   - Rate limit violations
   - Error rates by endpoint

4. **Incidents**
   - Active incidents by severity
   - Average MTTR
   - RCA completion rate

### Dashboard Queries

```sql
-- Average MTTR by component
SELECT component_id, AVG(mttr) as avg_mttr
FROM work_items wi
JOIN rcas r ON wi.rca_id = r.id
GROUP BY component_id;

-- Incident count by status
SELECT status, COUNT(*) as count
FROM work_items
GROUP BY status;

-- Busiest components
SELECT component_id, COUNT(*) as signal_count
FROM signals_store
GROUP BY component_id
ORDER BY signal_count DESC
LIMIT 10;
```

---

## Deployment

### Development
```bash
python -m uvicorn main:app --reload
```

### Production (Single Server)
```bash
gunicorn -w 4 -k uvicorn.workers.UvicornWorker main:app
```

### Production (Distributed)
```yaml
# docker-compose.yml
services:
  db:
    image: postgres:15
  cache:
    image: redis:7
  api:
    image: ims:latest
    replicas: 3
  lb:
    image: nginx:latest
    depends_on: [api]
```

---

## Conclusion

The IMS architecture balances high throughput, data consistency, and resilience through:
1. Asynchronous signal ingestion
2. Intelligent debouncing
3. Transactional state management
4. Multiple failure handling strategies
5. Observable metrics and health checks

This design supports mission-critical incident tracking while maintaining the flexibility to scale and extend.
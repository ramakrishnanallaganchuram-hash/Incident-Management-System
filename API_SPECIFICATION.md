# IMS API Specification

## Version 1.0
**Last Updated**: May 4, 2026  
**Base URL**: `http://localhost:8080`  
**Status**: Production Ready

---

## Table of Contents
1. [Overview](#overview)
2. [Authentication](#authentication)
3. [Error Handling](#error-handling)
4. [Rate Limiting](#rate-limiting)
5. [Endpoints](#endpoints)
6. [Data Models](#data-models)
7. [Status Codes](#status-codes)

---

## Overview

The IMS API provides endpoints for:
- Signal ingestion from distributed systems
- Incident management and tracking
- RCA submission and documentation
- System health monitoring

### API Design Principles
- RESTful architecture
- JSON request/response format
- Stateless requests
- Idempotent operations where possible
- Consistent error responses

---

## Authentication

**Current Status**: Not implemented (open for dev/demo)

**Future**: JWT Bearer tokens
```
Authorization: Bearer <jwt_token>
```

---

## Error Handling

### Standard Error Response

```json
{
  "detail": "Error message describing what went wrong",
  "status": "error",
  "code": "ERROR_CODE_NAME"
}
```

### Example Error Responses

**Invalid JSON**:
```json
{
  "detail": "JSON decode error",
  "status": "error"
}
```

**Validation Error**:
```json
{
  "detail": "1 validation error for Signal\ncomponent_id\n  field required (type=value_error.missing)",
  "status": "error"
}
```

**Not Found**:
```json
{
  "detail": "Incident not found",
  "status": "error",
  "code": "INCIDENT_NOT_FOUND"
}
```

---

## Rate Limiting

### Rate Limit Policy

**Endpoint**: POST /signals  
**Limit**: 1000 requests per minute  
**Scope**: Per request IP address

### Rate Limit Headers

Response includes rate limit information:
```
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 999
X-RateLimit-Reset: 1714827660
```

### Exceeding Rate Limit

**Status Code**: 429 Too Many Requests

**Response**:
```json
{
  "detail": "Rate limit exceeded: 1000 per 1 minute",
  "status": "error",
  "retry_after_seconds": 45
}
```

### Client Behavior

Clients should:
1. Check `X-RateLimit-Remaining` header
2. Implement exponential backoff on 429
3. Wait for `retry_after` seconds before retrying
4. Never hammer the endpoint with rapid retries

---

## Endpoints

### 1. Ingest Signal

Receive a signal from distributed systems and create incident if needed.

**Endpoint**: `POST /signals`

**Rate Limit**: 1000 requests/minute ⚠️

**Request Headers**:
```
Content-Type: application/json
```

**Request Body**:
```json
{
  "component_id": "CACHE_CLUSTER_01",
  "payload": {
    "error": "connection timeout",
    "latency_ms": 5000,
    "affected_services": ["service-a", "service-b"]
  },
  "timestamp": "2026-05-04T10:30:15.100000Z"
}
```

**Request Parameters**:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `component_id` | string | Yes | Unique identifier for the failing component |
| `payload` | object | Yes | Error details (custom schema) |
| `timestamp` | ISO 8601 datetime | Yes | When signal occurred |

**Success Response**:

**Status**: 200 OK

```json
{
  "status": "ingested",
  "signal_id": "sig_123456",
  "queued_for_processing": true
}
```

**Error Response**:

**Status**: 400 Bad Request

```json
{
  "detail": "component_id is required",
  "status": "error"
}
```

**Status**: 429 Too Many Requests

```json
{
  "detail": "Rate limit exceeded: 1000 per 1 minute",
  "status": "error"
}
```

**Curl Example**:
```bash
curl -X POST http://localhost:8080/signals \
  -H "Content-Type: application/json" \
  -d '{
    "component_id": "RDBMS_CLUSTER_01",
    "payload": {
      "error": "connection pool exhausted",
      "active_connections": 100
    },
    "timestamp": "2026-05-04T10:30:15Z"
  }'
```

**Behavior**:
1. Validates signal JSON schema
2. Checks rate limit
3. Stores signal in memory
4. Checks debounce cache (10s window)
5. If debounce miss: queues work item creation
6. Returns 200 immediately
7. Background task creates WorkItem in database

---

### 2. Get All Incidents

Retrieve list of all incidents.

**Endpoint**: `GET /incidents`

**Query Parameters**: None

**Success Response**:

**Status**: 200 OK

```json
[
  {
    "id": 1,
    "component_id": "CACHE_CLUSTER_01",
    "status": "OPEN",
    "created_at": "2026-05-04T10:00:00.000000Z",
    "updated_at": "2026-05-04T10:00:00.000000Z",
    "rca_id": null
  },
  {
    "id": 2,
    "component_id": "RDBMS_CLUSTER_01",
    "status": "INVESTIGATING",
    "created_at": "2026-05-04T10:30:15.100000Z",
    "updated_at": "2026-05-04T10:45:30.200000Z",
    "rca_id": null
  }
]
```

**Curl Example**:
```bash
curl http://localhost:8080/incidents
```

**Filtering Note**:
- No query filters implemented in v1
- Future: support filtering by status, component, date range

---

### 3. Get Incident Details

Retrieve specific incident with all signals.

**Endpoint**: `GET /incidents/{id}`

**Path Parameters**:

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `id` | integer | Yes | Incident ID |

**Success Response**:

**Status**: 200 OK

```json
{
  "id": 1,
  "component_id": "CACHE_CLUSTER_01",
  "status": "OPEN",
  "created_at": "2026-05-04T10:00:00.000000Z",
  "updated_at": "2026-05-04T10:00:00.000000Z",
  "rca_id": null,
  "signals": [
    {
      "component_id": "CACHE_CLUSTER_01",
      "payload": {"error": "timeout", "latency_ms": 5000},
      "timestamp": "2026-05-04T10:00:00Z"
    }
  ]
}
```

**Error Response**:

**Status**: 404 Not Found

```json
{
  "detail": "Incident not found",
  "status": "error"
}
```

**Curl Example**:
```bash
curl http://localhost:8080/incidents/1
```

---

### 4. Get Incident Signals

Get all signals linked to an incident.

**Endpoint**: `GET /incidents/{id}/signals`

**Path Parameters**:

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `id` | integer | Yes | Incident ID |

**Success Response**:

**Status**: 200 OK

```json
[
  {
    "component_id": "CACHE_CLUSTER_01",
    "payload": {
      "error": "connection timeout",
      "latency_ms": 5000,
      "failed_requests": 150
    },
    "timestamp": "2026-05-04T10:00:00.000000Z"
  },
  {
    "component_id": "CACHE_CLUSTER_01",
    "payload": {
      "error": "connection timeout",
      "latency_ms": 4800,
      "failed_requests": 180
    },
    "timestamp": "2026-05-04T10:00:02.500000Z"
  }
]
```

**Curl Example**:
```bash
curl http://localhost:8080/incidents/1/signals
```

---

### 5. Update Incident Status

Update incident state with validation.

**Endpoint**: `PUT /incidents/{id}/status`

**Path Parameters**:

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `id` | integer | Yes | Incident ID |

**Request Body**:
```json
{
  "status": "INVESTIGATING"
}
```

**Request Parameters**:

| Field | Type | Options | Required |
|-------|------|---------|----------|
| `status` | string | OPEN, INVESTIGATING, RESOLVED, CLOSED | Yes |

**Valid Transitions**:
```
OPEN              → INVESTIGATING
INVESTIGATING    → RESOLVED
RESOLVED         → CLOSED
CLOSED           → (terminal)
```

**Success Response**:

**Status**: 200 OK

```json
{
  "id": 1,
  "component_id": "CACHE_CLUSTER_01",
  "status": "INVESTIGATING",
  "created_at": "2026-05-04T10:00:00.000000Z",
  "updated_at": "2026-05-04T10:05:30.500000Z",
  "rca_id": null
}
```

**Error Responses**:

**Status**: 400 Bad Request (Invalid Transition)

```json
{
  "detail": "Invalid status transition from OPEN to CLOSED",
  "status": "error"
}
```

**Status**: 404 Not Found

```json
{
  "detail": "Incident not found",
  "status": "error"
}
```

**Curl Example**:
```bash
curl -X PUT http://localhost:8080/incidents/1/status \
  -H "Content-Type: application/json" \
  -d '{"status": "INVESTIGATING"}'
```

---

### 6. Submit RCA

Submit Root Cause Analysis for incident.

**Endpoint**: `POST /incidents/{id}/rca`

**Path Parameters**:

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `id` | integer | Yes | Incident ID |

**Request Body**:
```json
{
  "start_time": "2026-05-04T10:00:00.000000Z",
  "end_time": "2026-05-04T10:05:30.500000Z",
  "root_cause_category": "Cache Connection Pool Exhaustion",
  "fix_applied": "Increased connection pool size from 50 to 100",
  "prevention_steps": "Implement connection pool monitoring with alerts at 80% utilization"
}
```

**Request Parameters**:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `start_time` | ISO 8601 datetime | Yes | When incident started |
| `end_time` | ISO 8601 datetime | Yes | When issue was resolved |
| `root_cause_category` | string | Yes | Classification of root cause |
| `fix_applied` | string | Yes | What fix was applied |
| `prevention_steps` | string | Yes | How to prevent recurrence |

**Validation Rules**:
- `start_time` < `end_time` (must be positive duration)
- All fields required (no null values)
- `fix_applied` and `prevention_steps` must be non-empty strings

**Success Response**:

**Status**: 200 OK

```json
{
  "id": 1,
  "work_item_id": 1,
  "start_time": "2026-05-04T10:00:00.000000Z",
  "end_time": "2026-05-04T10:05:30.500000Z",
  "root_cause_category": "Cache Connection Pool Exhaustion",
  "fix_applied": "Increased connection pool size from 50 to 100",
  "prevention_steps": "Implement connection pool monitoring with alerts at 80% utilization",
  "mttr": 330.5
}
```

**Error Responses**:

**Status**: 400 Bad Request (Validation Error)

```json
{
  "detail": "start_time must be before end_time",
  "status": "error"
}
```

**Status**: 404 Not Found

```json
{
  "detail": "Incident not found",
  "status": "error"
}
```

**Status**: 400 Bad Request (Wrong Status)

```json
{
  "detail": "RCA can only be submitted for RESOLVED incidents",
  "status": "error"
}
```

**Curl Example**:
```bash
curl -X POST http://localhost:8080/incidents/1/rca \
  -H "Content-Type: application/json" \
  -d '{
    "start_time": "2026-05-04T10:00:00Z",
    "end_time": "2026-05-04T10:05:30Z",
    "root_cause_category": "Cache Timeout",
    "fix_applied": "Restarted cache service",
    "prevention_steps": "Add automated restart policy"
  }'
```

**Computed Fields**:
- `mttr`: Automatically calculated as `(end_time - start_time).total_seconds()`

---

### 7. Health Check

Check system health and readiness.

**Endpoint**: `GET /health`

**Query Parameters**: None

**Success Response**:

**Status**: 200 OK

```json
{
  "status": "healthy",
  "database": "ok",
  "timestamp": "2026-05-04T10:45:30.123456Z"
}
```

**Curl Example**:
```bash
curl http://localhost:8080/health
```

**Use Cases**:
- Load balancer health check
- Kubernetes liveness probe
- Monitoring dashboard
- Deployment verification

---

## Data Models

### Signal

Signal from distributed system.

```json
{
  "component_id": "string",
  "payload": "object (custom schema)",
  "timestamp": "ISO 8601 datetime"
}
```

**Example**:
```json
{
  "component_id": "RDBMS_CLUSTER_01",
  "payload": {
    "error": "connection pool exhausted",
    "active_connections": 100,
    "max_connections": 100,
    "queue_length": 45
  },
  "timestamp": "2026-05-04T10:30:15.100000Z"
}
```

---

### WorkItem (Incident)

Incident tracking entity.

```json
{
  "id": "integer (auto-generated)",
  "component_id": "string",
  "status": "OPEN | INVESTIGATING | RESOLVED | CLOSED",
  "created_at": "ISO 8601 datetime",
  "updated_at": "ISO 8601 datetime",
  "rca_id": "integer (null if not submitted) | null"
}
```

**Example**:
```json
{
  "id": 1,
  "component_id": "CACHE_CLUSTER_01",
  "status": "INVESTIGATING",
  "created_at": "2026-05-04T10:00:00.000000Z",
  "updated_at": "2026-05-04T10:05:30.500000Z",
  "rca_id": null
}
```

---

### RCA (Root Cause Analysis)

RCA record.

```json
{
  "id": "integer (auto-generated)",
  "work_item_id": "integer (foreign key)",
  "start_time": "ISO 8601 datetime",
  "end_time": "ISO 8601 datetime",
  "root_cause_category": "string",
  "fix_applied": "string",
  "prevention_steps": "string",
  "mttr": "float (seconds)"
}
```

**Example**:
```json
{
  "id": 1,
  "work_item_id": 1,
  "start_time": "2026-05-04T10:00:00.000000Z",
  "end_time": "2026-05-04T10:05:30.500000Z",
  "root_cause_category": "Cache Connection Pool Exhaustion",
  "fix_applied": "Increased pool size from 50 to 100",
  "prevention_steps": "Add monitoring alerts",
  "mttr": 330.5
}
```

---

## Status Codes

### Success Codes

| Code | Name | When Used |
|------|------|-----------|
| 200 | OK | Successful request |
| 201 | Created | Resource created |

### Client Error Codes

| Code | Name | When Used |
|------|------|-----------|
| 400 | Bad Request | Invalid input, validation error |
| 404 | Not Found | Resource doesn't exist |
| 409 | Conflict | Invalid state transition |
| 429 | Too Many Requests | Rate limit exceeded |

### Server Error Codes

| Code | Name | When Used |
|------|------|-----------|
| 500 | Internal Server Error | Unexpected server error |
| 503 | Service Unavailable | Server temporarily unavailable |

---

## Response Format

All responses follow standard format:

**Success (2xx)**:
```json
{
  "data": { ... }  or  [...]
}
```

**Error (4xx, 5xx)**:
```json
{
  "detail": "Error message",
  "status": "error",
  "code": "ERROR_CODE"
}
```

---

## API Versioning

**Current Version**: 1.0

**Versioning Strategy**:
- Major version in URL: `/api/v1/signals`
- Backwards compatible changes: No version bump
- Breaking changes: Major version bump

**Future Versions**: 
```
/api/v2/incidents  (if significant changes)
```

---

## OpenAPI/Swagger

Interactive API documentation available at:

```
http://localhost:8080/docs
```

Generated from FastAPI's built-in Swagger UI.

Alternative ReDoc documentation:
```
http://localhost:8080/redoc
```

---

## Rate Limiting Details

### Algorithm
Token bucket algorithm

### Configuration
```
Capacity: 1000 tokens
Refill Rate: 1000 tokens per 60 seconds
```

### Behavior
```
At 10:00:00 - 1000 requests available
First 1000 requests in next minute: 200 OK
Request 1001: 429 Too Many Requests
At 10:01:00 - 1000 new tokens available
More requests: 200 OK
```

---

## Best Practices

### 1. Signal Ingestion
- Send signals with accurate timestamps
- Include detailed payload information
- Use consistent component IDs
- Handle 429 responses with backoff

### 2. Status Updates
- Only use valid transitions
- Update incident status as investigation progresses
- Submit RCA before marking CLOSED

### 3. RCA Submission
- Include meaningful root cause
- Describe fix applied
- Document prevention measures
- Submit promptly after resolution

### 4. Health Checks
- Call `/health` every 30 seconds
- Use for load balancer configuration
- Alert on failures

### 5. Error Handling
- Retry on 5xx errors
- Implement exponential backoff
- Log all failed requests
- Monitor error rates
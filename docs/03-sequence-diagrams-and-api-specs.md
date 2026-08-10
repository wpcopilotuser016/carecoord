# Sequence Diagrams & API Specifications
## CareCoord — End-to-End Referral Workflow

---

## 1. Full Referral Workflow — Sequence Diagram

```
Patient/     CareCoord      LangGraph    Payer    Provider    Scheduling  Notification
Provider      FastAPI        Workflow     Mock     Directory     Mock        Mock
   │             │               │          │          │            │           │
   │──login───►  │               │          │          │            │           │
   │◄──JWT──────  │               │          │          │            │           │
   │             │               │          │          │            │           │
   │─create ───► │               │          │          │            │           │
   │  patient    │               │          │          │            │           │
   │◄─PAT-xxx──  │               │          │          │            │           │
   │             │               │          │          │            │           │
   │─create ───► │               │          │          │            │           │
   │  referral   │               │          │          │            │           │
   │◄─REF-xxx──  │               │          │          │            │           │
   │             │               │          │          │            │           │
   │─submit ───► │               │          │          │            │           │
   │  referral   │─status:       │          │          │            │           │
   │◄─SUBMITTED─ │ SUBMITTED     │          │          │            │           │
   │             │               │          │          │            │           │
   │             │─background ──►│          │          │            │           │
   │             │  task         │          │          │            │           │
   │             │               │─intake──►│          │            │           │
   │             │               │  validate│          │            │           │
   │             │               │          │          │            │           │
   │             │               │─eligib──►│          │            │           │
   │             │               │  verify  │          │            │           │
   │             │               │◄─covered─│          │            │           │
   │             │               │          │          │            │           │
   │             │               │─recommend────────►  │            │           │
   │             │               │  by codes│          │            │           │
   │             │               │◄─providers─────────  │            │           │
   │             │               │          │          │            │           │
   │             │               │─summarize│          │            │           │
   │             │               │  (LLM)   │          │            │           │
   │             │               │          │          │            │           │
   │             │               │─schedule──────────────────────► │           │
   │             │               │  appointment        │            │           │
   │             │               │◄─APT-xxx──────────────────────── │           │
   │             │               │          │          │            │           │
   │             │               │─notify──────────────────────────────────►   │
   │             │               │  patient │          │            │           │
   │             │               │◄─sent───────────────────────────────────── │
   │             │               │          │          │            │           │
   │             │               │─finalize │          │            │           │
   │             │◄─status:      │          │          │            │           │
   │             │  COMPLETED    │          │          │            │           │
   │             │               │          │          │            │           │
   │─get ──────► │               │          │          │            │           │
   │  referral   │               │          │          │            │           │
   │◄─workflow─  │               │          │          │            │           │
   │  result     │               │          │          │            │           │
```

---

## 2. AI Chat Sequence

```
User         FastAPI        LLM Gateway       MCP Tools
 │               │               │                │
 │─POST /ai/chat►│               │                │
 │  {message,    │               │                │
 │   referral_id}│               │                │
 │               │─build prompt─►│                │
 │               │  with context │                │
 │               │◄─LLM response─│                │
 │               │  (or fallback)│                │
 │               │               │                │
 │◄─{response,──  │               │                │
 │   suggested   │               │                │
 │   actions}    │               │                │
```

---

## 3. API Specifications

### 3.1 Authentication

**POST /auth/login**
```json
Request:
{
  "username": "coordinator",
  "password": "coordinator123"
}

Response 200:
{
  "access_token": "eyJhbGciOiJIUzI1NiJ9...",
  "token_type": "bearer",
  "role": "coordinator",
  "username": "coordinator"
}

Response 401:
{
  "detail": "Invalid credentials"
}
```

**Available Roles:**
```
patient     / patient123
provider    / provider123
specialist  / specialist123
coordinator / coordinator123
payer       / payer123
admin       / admin123
auditor     / auditor123
```

---

### 3.2 Patient Management

**POST /patients**
```json
Request (requires: provider/coordinator/admin role):
{
  "first_name": "Ayesha",
  "last_name": "Khan",
  "email": "ayesha.khan@example.com",
  "phone": "+1-555-0101",
  "dob": "1988-04-12",
  "mrn": "MRN20260810"
}

Response 201:
{
  "id": "PAT-3D0D8966",
  "first_name": "Ayesha",
  "last_name": "Khan",
  "email": "ayesha.khan@example.com",
  "phone": "+1-555-0101",
  "dob": "1988-04-12",
  "mrn": "MRN20260810",
  "created_at": "2026-08-10T06:00:00+00:00"
}
```

**GET /patients**
```json
Response 200: [ { patient objects... } ]
```

---

### 3.3 Referral Management

**POST /referrals**
```json
Request (requires: provider/coordinator/admin):
{
  "patient_id": "PAT-3D0D8966",
  "specialty": "Cardiology",
  "diagnosis_codes": ["I20.9", "I10"],
  "procedure_codes": ["93000"],
  "symptoms": "Persistent chest discomfort and fatigue",
  "clinical_summary": "Patient needs specialist evaluation for cardiac symptoms.",
  "urgency": "ROUTINE"
}

Response 201:
{
  "id": "REF-16310473",
  "patient_id": "PAT-3D0D8966",
  "specialty": "Cardiology",
  "diagnosis_codes": ["I20.9", "I10"],
  "urgency": "ROUTINE",
  "status": "DRAFT",
  "missing_docs": ["insurance_card", "clinical_notes"],
  "workflow_result": null,
  "created_at": "2026-08-10T06:01:00+00:00",
  "updated_at": "2026-08-10T06:01:00+00:00"
}
```

**POST /referrals/{id}/submit**
```json
Response 200:
{
  "referral_id": "REF-16310473",
  "status": "SUBMITTED",
  "message": "AI workflow started in background"
}
```

**GET /referrals/{id}** *(after workflow completes)*
```json
Response 200:
{
  "id": "REF-16310473",
  "status": "COMPLETED",
  "workflow_result": {
    "status": "COMPLETED",
    "intake": { "validated": true, "missing_fields": [] },
    "eligibility": { "approved": true, "coverage_status": "covered", "prior_auth_required": true },
    "recommendation": {
      "recommended_specialties": ["Cardiology"],
      "providers": [
        { "npi": "1234567890", "name": "Dr. Maya Chen", "specialty": "Cardiology",
          "location": "New York, NY", "rating": 4.9, "wait_days": 3 }
      ]
    },
    "summary": {
      "clinical_summary": "Referral REF-16310473 — Diagnosis: I20.9. Recommended: Cardiology."
    },
    "appointment": {
      "appointment_id": "APT-REF-1631",
      "provider_name": "Dr. Maya Chen",
      "slot": "2026-08-20T10:00:00",
      "status": "booked"
    },
    "notification": { "message": "Your referral has been processed...", "status": "sent" }
  }
}
```

---

### 3.4 AI Endpoints

**GET /ai/health**
```json
Response 200:
{
  "status": "ok",          // or "degraded" if unreachable
  "model": "global.anthropic.claude-sonnet-4-6",
  "base_url": "https://llmgw-wp.tekstac.com",
  "note": "LLM gateway responded successfully."
}
```

**POST /ai/recommend**
```json
Request:
{
  "diagnosis_codes": ["I20.9", "E11.9"],
  "patient_location": "New York",
  "max_wait_days": 14
}

Response 200:
{
  "recommended_specialties": ["Cardiology", "Endocrinology"],
  "providers": [
    { "npi": "1234567890", "name": "Dr. Maya Chen", "specialty": "Cardiology",
      "location": "New York, NY", "rating": 4.9, "wait_days": 3, "match_score": 97.2 }
  ]
}
```

**POST /ai/summarize**
```json
Request:
{ "referral_id": "REF-16310473" }

Response 200:
{
  "referral_id": "REF-16310473",
  "summary": "Referral REF-16310473 — Diagnosis: I20.9. Urgency: ROUTINE. Symptoms: Chest pain.",
  "key_findings": ["Specialist evaluation required"]
}
```

**POST /ai/chat**
```json
Request:
{
  "message": "What should I do next for this referral?",
  "referral_id": "REF-16310473"
}

Response 200:
{
  "response": "The referral REF-16310473 is submitted. Next step: wait for specialist confirmation.",
  "suggested_actions": [
    "Check referral status",
    "Contact care coordinator",
    "View available appointments"
  ],
  "role": "coordinator"
}
```

**POST /ai/guidelines**
```json
Request:
{ "query": "cardiology referral requirements" }

Response 200:
{
  "query": "cardiology referral requirements",
  "answer": "Cardiology referrals require ECG, lipid panel, and BP history within 90 days.",
  "source": "clinical-guidelines-kb"
}
```

---

### 3.5 Mock External Systems

**POST /mock/payer/eligibility/verify**
```json
Request:
{ "patient_id": "PAT-001", "plan_id": "HMO-PLAN-A", "service_type": "specialist_visit" }

Response 200:
{
  "patient_id": "PAT-001",
  "is_eligible": true,
  "coverage_type": "HMO",
  "copay": 30,
  "deductible_remaining": 500.0,
  "prior_auth_required": true
}
```

**POST /mock/scheduling/slots**
```json
Request: { "provider_id": "1234567890" }

Response 200:
{
  "provider_id": "1234567890",
  "available_slots": ["2026-08-13T10:00:00", "2026-08-14T10:00:00", "2026-08-15T10:00:00"]
}
```

**POST /mock/notification/send**
```json
Request:
{
  "recipient": "patient:PAT-001",
  "channel": "email",
  "message": "Your appointment is booked for 2026-08-20.",
  "referral_id": "REF-001"
}

Response 200:
{ "status": "sent", "recipient": "patient:PAT-001", "channel": "email" }
```

---

## 4. Event Catalogue

| Event | Trigger | Payload |
|---|---|---|
| `referral.created` | POST /referrals | `{patient_id, specialty, urgency}` |
| `referral.submitted` | POST /referrals/{id}/submit | `{referral_id, by}` |
| `referral.completed` | Workflow finalize | `{referral_id, workflow_result}` |
| `appointment.booked` | node_schedule | `{appointment_id, provider, slot}` |
| `notification.sent` | node_notify | `{referral_id, recipient, channel}` |
| `eligibility.checked` | node_eligibility | `{patient_id, approved}` |

---

## 5. ADRs — Architecture Decision Records

### ADR-001: MCP via FastApiMCP (auto-conversion)
**Decision:** Use `FastApiMCP` to auto-expose all FastAPI routes as MCP tools instead of building a separate MCP server.
**Rationale:** Eliminates duplication — one codebase serves both REST and MCP clients. External agents (Claude Desktop, GPT) can call any API route via MCP protocol at `/mcp`.
**Trade-off:** Less granular control over MCP tool descriptions vs explicit tool definitions.

### ADR-002: LangGraph as BackgroundTask
**Decision:** Run the 7-node LangGraph workflow as a FastAPI `BackgroundTask`, never blocking the HTTP response.
**Rationale:** Referral submit returns immediately (SUBMITTED status). Workflow runs asynchronously. Client polls for COMPLETED status. This enables non-blocking UX.
**Trade-off:** No real-time push notification (client must poll). Acceptable for healthcare referral timelines.

### ADR-003: SQLite default, PostgreSQL-ready
**Decision:** SQLite as default database; DATABASE_URL env var switches to PostgreSQL for production.
**Rationale:** Zero external dependency for local/lab/demo runs. Same SQLAlchemy-compatible code works with PostgreSQL. Docker volume persists data.
**Trade-off:** SQLite has write concurrency limits; use PostgreSQL for production multi-user load.

### ADR-004: 7-Role RBAC
**Decision:** Implement 7 predefined roles (patient, provider, specialist, coordinator, payer, admin, auditor) with per-endpoint role checks.
**Rationale:** Healthcare systems require strict role separation for HIPAA compliance. Each role has explicit permitted operations.
**Trade-off:** Static role definitions vs dynamic permission system. Sufficient for capstone scope.

### ADR-005: Mock systems as co-hosted FastAPI apps
**Decision:** Each external system (EHR, payer, etc.) is a separate FastAPI app mounted under `/mock/*`.
**Rationale:** Realistic integration contracts. Each mock has its own routes and can be replaced with real services by changing the mount path. Demonstrates proper integration patterns without external dependencies.
**Trade-off:** Co-hosted in one process for simplicity vs separate microservices in production.

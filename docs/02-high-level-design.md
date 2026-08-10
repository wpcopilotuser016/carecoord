# High-Level Design (HLD)
## CareCoord — Intelligent Referral Management Platform

---

## 1. System Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                            CLIENT LAYER                                     │
│                                                                             │
│   ┌──────────────────────────────────────────────────────────────────────┐  │
│   │  Browser Dashboard (Vanilla JS / No Build Step)                      │  │
│   │  /app  →  Login | Patients | Referrals | AI Chat | Analytics         │  │
│   └──────────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────┬───────────────────────────────────────────────┘
                              │ HTTP/REST
┌─────────────────────────────▼───────────────────────────────────────────────┐
│                          API GATEWAY LAYER                                  │
│                                                                             │
│   ┌──────────────────────────────────────────────────────────────────────┐  │
│   │  FastAPI Application  (port 8000)                                    │  │
│   │                                                                      │  │
│   │  /auth/*        → JWT Auth (7 roles)                                 │  │
│   │  /patients/*    → Patient CRUD                                       │  │
│   │  /referrals/*   → Referral CRUD + Workflow trigger                   │  │
│   │  /ai/*          → LLM Health, Summarize, Recommend, Chat, Guidelines │  │
│   │  /notifications → Notification management                            │  │
│   │  /analytics/*   → KPIs and operational metrics                       │  │
│   │  /health        → System health check                                │  │
│   │  /mcp           → FastApiMCP (all routes as MCP tools)               │  │
│   └──────────────────────────────────────────────────────────────────────┘  │
└──────┬──────────────┬──────────────────┬──────────────────┬─────────────────┘
       │              │                  │                  │
┌──────▼──────┐ ┌─────▼──────┐  ┌───────▼───────┐  ┌──────▼──────┐
│  AI/Agent   │ │  Storage   │  │  Mock Systems │  │  MCP Layer  │
│   Layer     │ │   Layer    │  │               │  │             │
└─────────────┘ └────────────┘  └───────────────┘  └─────────────┘
```

---

## 2. Component Architecture

### 2.1 API Layer (FastAPI)
```
app/
├── main.py              ← FastAPI app, middleware, mounts, FastApiMCP
├── core/
│   └── config.py        ← Settings from environment
├── api/routes/
│   ├── auth.py          ← JWT login, 7 roles, token decode
│   ├── patients.py      ← Patient CRUD
│   ├── referrals.py     ← Referral CRUD + submit (triggers LangGraph)
│   ├── ai.py            ← LLM health, summarize, recommend, chat, guidelines
│   └── misc.py          ← Notifications, analytics
└── services/
    └── storage.py       ← SQLite CRUD (zero external dependency)
```

### 2.2 AI / Agent Layer (LangGraph)
```
app/agents/
├── graph.py             ← 7-node LangGraph StateGraph
│   ├── node_intake      ← Validate referral fields
│   ├── node_eligibility ← Check insurance coverage
│   ├── node_recommend   ← Match specialist by diagnosis
│   ├── node_summarize   ← Generate clinical summary
│   ├── node_schedule    ← Book appointment slot
│   ├── node_notify      ← Send patient notification
│   └── node_finalize    ← Persist final workflow result
└── workflow.py          ← run_referral_workflow() as BackgroundTask
```

### 2.3 MCP Integration (FastApiMCP)
```
All FastAPI routes automatically exposed as MCP tools at /mcp
External AI agents (Claude, GPT, etc.) can call:
  - auth_login, list_patients, create_patient
  - create_referral, submit_referral, list_referrals
  - ai_health, ai_summarize, ai_recommend, ai_chat, ai_guidelines
  - analytics_summary, list_notifications
```

### 2.4 Mock External Systems
```
mock_systems/
├── ehr_mock/            → /mock/ehr      (patient records, code extraction)
├── payer_mock/          → /mock/payer    (eligibility, prior auth)
├── provider_directory/  → /mock/directory (provider search)
├── scheduling_mock/     → /mock/scheduling (slots, booking)
└── notification_mock/   → /mock/notification (email/SMS/push)
```

---

## 3. LangGraph Workflow — 7 Node Flow

```
                    ┌─────────────┐
                    │   SUBMIT    │
                    │  (trigger)  │
                    └──────┬──────┘
                           │
                    ┌──────▼──────┐
                    │   INTAKE    │  ← Validate required fields
                    │   Agent 1   │    Check missing docs
                    └──────┬──────┘
                           │
                    ┌──────▼──────┐
                    │ ELIGIBILITY │  ← Verify insurance (Payer Mock)
                    │   Agent 2   │    Check prior auth requirement
                    └──────┬──────┘
                           │
                    ┌──────▼──────┐
                    │  RECOMMEND  │  ← Match specialist by ICD-10 codes
                    │   Agent 3   │    Score by rating + wait time + location
                    └──────┬──────┘
                           │
                    ┌──────▼──────┐
                    │  SUMMARIZE  │  ← Generate clinical summary (LLM/fallback)
                    │   Agent 4   │    Highlight diagnosis + urgency
                    └──────┬──────┘
                           │
                    ┌──────▼──────┐
                    │  SCHEDULE   │  ← Book appointment (Scheduling Mock)
                    │   Agent 5   │    Select best available slot
                    └──────┬──────┘
                           │
                    ┌──────▼──────┐
                    │   NOTIFY    │  ← Send patient notification
                    │   Agent 6   │    Via Notification Mock
                    └──────┬──────┘
                           │
                    ┌──────▼──────┐
                    │  FINALIZE   │  ← Persist workflow_result to DB
                    │   Agent 7   │    Update referral status = COMPLETED
                    └─────────────┘
```

---

## 4. Healthcare Context Diagram

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                        EXTERNAL ACTORS                                       │
│                                                                              │
│  ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐              │
│  │ Patient  │    │ Provider │    │Specialist│    │  Payer   │              │
│  │  Portal  │    │  Portal  │    │  Portal  │    │ Platform │              │
│  └────┬─────┘    └────┬─────┘    └────┬─────┘    └────┬─────┘              │
└───────┼──────────────┼──────────────┼──────────────┼──────────────────────┘
        │              │              │              │
        └──────────────┴──────┬───────┴──────────────┘
                              │  REST/JSON
┌─────────────────────────────▼────────────────────────────────────────────────┐
│                         CARECOORD PLATFORM                                   │
│                                                                              │
│  ┌────────────────────────────────────────────────────────────────────────┐  │
│  │                    FastAPI + FastApiMCP                                │  │
│  │         Auth  │  Referrals  │  Patients  │  AI  │  Analytics          │  │
│  └─────────────────────────────────────────────────────────────────────┬──┘  │
│                                                              LangGraph │      │
│  ┌─────────────────────────────────────────────────────────────────────▼──┐  │
│  │              7-Agent AI Workflow (Background Task)                     │  │
│  │  Intake → Eligibility → Recommend → Summarize → Schedule → Notify     │  │
│  └────────────────────────────────────────────────────────────────────────┘  │
│                                                                              │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐      │
│  │  SQLite  │  │EHR Mock  │  │Payer Mock│  │Scheduling│  │Notif Mock│      │
│  │   DB     │  │/mock/ehr │  │/mock/pay │  │   Mock   │  │/mock/not │      │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘  └──────────┘      │
└──────────────────────────────────────────────────────────────────────────────┘
```

---

## 5. Deployment Architecture

```
┌─────────────────────────────────────────────────────┐
│                 Docker Container                    │
│                                                     │
│  ┌─────────────────────────────────────────────┐    │
│  │         carecoord (Python 3.11)             │    │
│  │                                             │    │
│  │  uvicorn app.main:app  port 8000            │    │
│  │                                             │    │
│  │  - FastAPI + All Routes                     │    │
│  │  - FastApiMCP at /mcp                       │    │
│  │  - Mock systems co-hosted                   │    │
│  │  - Static dashboard at /app                 │    │
│  │  - SQLite DB at /app/data/carecoord.db      │    │
│  └─────────────────────────────────────────────┘    │
│                                                     │
│  Volume: carecoord_data → /app/data                 │
└─────────────────────────────────────────────────────┘

Run: docker compose up --build
URL: http://localhost:8000/app
```

---

## 6. Security Architecture

| Layer | Mechanism |
|---|---|
| Authentication | JWT HS256 tokens, 60 min expiry |
| Authorization | Role-based (7 roles) on every endpoint |
| Token format | `Bearer <jwt>` header |
| Password storage | Role-based credentials (production: bcrypt hash) |
| CORS | Configured, allow-all in dev |
| Audit | Every referral action logged |
| PHI | No real PHI — mock data only |
| HTTPS | Termination at load balancer (production) |

# CareCoord — Intelligent Care Coordination & Referral Management Platform

[![Python](https://img.shields.io/badge/python-3.11+-blue)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009485)](https://fastapi.tiangolo.com)
[![LangGraph](https://img.shields.io/badge/LangGraph-1.0-orange)](https://langchain-ai.github.io/langgraph/)
[![FastApiMCP](https://img.shields.io/badge/FastApiMCP-MCP%20enabled-purple)](https://github.com/tadata-ru/fastapi-mcp)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

> **Capstone Project** — AI-powered referral management platform enabling seamless coordination among patients, primary care providers, specialists, and payers.

---

## What This Platform Does

Patients referred by primary care providers to specialist physicians frequently encounter delays due to disconnected healthcare systems, incomplete clinical information, manual insurance validation, and inefficient appointment scheduling. CareCoord solves this with:

- **AI-Powered Workflow Automation** — 7-node LangGraph multi-agent workflow
- **MCP Integration** — All 30+ API routes auto-exposed as MCP tools via FastApiMCP
- **Real-Time Eligibility Verification** — Mock payer integration
- **Intelligent Specialist Recommendation** — Diagnosis-based matching with scoring
- **Automatic Appointment Scheduling** — Provider availability check and booking
- **Patient Notifications** — Multi-channel (email/SMS) notification system
- **Conversational AI Assistant** — LLM-powered chat (Claude Sonnet 4.6 via LLMGW)
- **Clinical Document Summarization** — Referral context for specialists
- **7-Role RBAC** — patient, provider, specialist, coordinator, payer, admin, auditor
- **Role-Based Dashboard** — No-build HTML/CSS/JS frontend served from FastAPI

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                     Browser / Client                            │
│              http://localhost:8000/app                          │
└─────────────────────┬───────────────────────────────────────────┘
                      │ HTTP
┌─────────────────────▼───────────────────────────────────────────┐
│                  FastAPI Application                            │
│                                                                 │
│  ┌──────────┐  ┌──────────┐  ┌────────┐  ┌──────────────────┐  │
│  │   Auth   │  │Referrals │  │Patients│  │   AI Endpoints   │  │
│  │  /auth   │  │/referrals│  │/patient│  │ /ai/chat         │  │
│  │ 7 roles  │  │  CRUD +  │  │   s    │  │ /ai/summarize    │  │
│  │   JWT    │  │  submit  │  │        │  │ /ai/recommend    │  │
│  └──────────┘  └────┬─────┘  └────────┘  │ /ai/guidelines   │  │
│                     │                    │ /ai/health       │  │
│                     │ BackgroundTask     └──────────────────┘  │
│  ┌──────────────────▼──────────────────────────────────────┐   │
│  │            LangGraph 7-Node Workflow                    │   │
│  │  intake → eligibility → recommend → summarize →        │   │
│  │          schedule → notify → finalize                  │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │         FastApiMCP — /mcp (MCP Protocol Server)         │   │
│  │    All API routes auto-exposed as MCP tools             │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
│  Mock External Systems (mounted as sub-apps):                  │
│  /mock/ehr  /mock/payer  /mock/directory                       │
│  /mock/scheduling  /mock/notification                          │
└─────────────────────────────────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────────────┐
│                   SQLite Database                               │
│  users | patients | referrals | appointments |                  │
│  notifications | audit_logs | analytics_events                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## AI Capabilities Implemented

| # | AI Opportunity | Endpoint / Component |
|---|---|---|
| 1 | Extract diagnosis & procedure codes from referral documents | `POST /mock/ehr/records/extract` |
| 2 | Recommend specialists based on diagnosis, location, insurance | `POST /ai/recommend` + LangGraph node |
| 3 | Summarize referral history for specialists | `POST /ai/summarize` |
| 4 | Identify missing documents before submission | LangGraph intake node |
| 5 | Answer patient queries through conversational assistant | `POST /ai/chat` |
| 6 | Retrieve clinical guidelines | `POST /ai/guidelines` |

---

## MCP Integration

**FastApiMCP** automatically converts all 30+ FastAPI route handlers into MCP tools. External AI agents (Claude Desktop, custom agents) can discover and call these tools over the MCP protocol:

```
MCP Server endpoint: http://localhost:8000/mcp
```

Mock external systems are each separate FastAPI apps with their own MCP namespace:

| System | Mount | MCP Tools |
|---|---|---|
| EHR | `/mock/ehr` | Patient records, code extraction |
| Payer | `/mock/payer` | Eligibility verification, prior auth |
| Provider Directory | `/mock/directory` | Provider search |
| Scheduling | `/mock/scheduling` | Slot availability, appointment booking |
| Notification | `/mock/notification` | Multi-channel notifications |

---

## Project Structure

```
carecoord/
├── app/
│   ├── api/routes/
│   │   ├── auth.py          # JWT auth, 7-role RBAC
│   │   ├── referrals.py     # Referral CRUD + workflow trigger
│   │   ├── patients.py      # Patient management
│   │   ├── ai.py            # AI endpoints (chat, summarize, recommend)
│   │   └── misc.py          # Notifications, Analytics
│   ├── agents/
│   │   ├── graph.py         # LangGraph 7-node StateGraph
│   │   └── workflow.py      # BackgroundTask runner
│   ├── core/
│   │   └── config.py        # Environment-driven settings
│   ├── services/
│   │   └── storage.py       # SQLite data layer
│   └── main.py              # FastAPI app + FastApiMCP + mock mounts
├── mock_systems/
│   ├── ehr_mock/            # Electronic Health Records
│   ├── payer_mock/          # Insurance / Payer
│   ├── provider_directory_mock/
│   ├── scheduling_mock/
│   └── notification_mock/
├── static/
│   ├── index.html           # SPA shell (no npm/build needed)
│   ├── css/app.css
│   └── js/
│       ├── app.js           # Main app logic
│       ├── api.js           # API client
│       ├── router.js        # Hash router
│       ├── state.js         # Auth state
│       ├── utils.js         # Helpers
│       └── pages/
│           ├── patients.js
│           ├── referrals.js
│           ├── chat.js
│           └── analytics.js
├── tests/
│   ├── conftest.py
│   └── test_api.py          # 19 test cases
├── .env.example
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

---

## Quick Start — Docker (Recommended)

### Prerequisites
- Docker + Docker Compose

### Run

```bash
# 1. Clone / extract project
cd carecoord

# 2. Set environment variables
cp .env.example .env
# Edit .env — set your LLMGW_API_KEY

# 3. Start everything with one command
docker compose up --build

# 4. Open browser
# Frontend:  http://localhost:8000/app
# API Docs:  http://localhost:8000/docs
# MCP:       http://localhost:8000/mcp
```

---

## Local Development (No Docker)

```bash
# Python 3.11+
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env               # set LLMGW_API_KEY

uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

---

## Login Credentials

| Role | Username | Password | Access |
|---|---|---|---|
| coordinator | coordinator | coordinator123 | Full access |
| provider | provider | provider123 | Create referrals, patients |
| specialist | specialist | specialist123 | View referrals |
| patient | patient | patient123 | View own referrals |
| payer | payer | payer123 | View referrals |
| admin | admin | admin123 | Full access |
| auditor | auditor | auditor123 | Read-only |

---

## API Endpoints

### Auth
| Method | Path | Description |
|---|---|---|
| POST | `/auth/login` | Login — returns JWT |
| GET | `/auth/me` | Current user info |
| GET | `/auth/roles` | List all roles |

### Patients
| Method | Path | Description |
|---|---|---|
| POST | `/patients` | Register patient |
| GET | `/patients` | List patients |
| GET | `/patients/{id}` | Get patient |
| GET | `/patients/{id}/referrals` | Patient's referrals |

### Referrals
| Method | Path | Description |
|---|---|---|
| POST | `/referrals` | Create referral |
| GET | `/referrals` | List referrals |
| GET | `/referrals/{id}` | Get referral |
| POST | `/referrals/{id}/submit` | Submit → triggers AI workflow |
| PUT | `/referrals/{id}/status` | Update status |

### AI
| Method | Path | Description |
|---|---|---|
| GET | `/ai/health` | LLM gateway status |
| POST | `/ai/chat` | Conversational AI assistant |
| POST | `/ai/summarize` | Clinical summarization |
| POST | `/ai/recommend` | Specialist recommendation |
| POST | `/ai/guidelines` | Clinical guidelines retrieval |

### Analytics & Notifications
| Method | Path | Description |
|---|---|---|
| GET | `/analytics/summary` | KPIs and metrics |
| POST | `/notifications` | Send notification |
| GET | `/notifications` | List notifications |

### Mock Systems
| Method | Path | Description |
|---|---|---|
| POST | `/mock/ehr/records/extract` | Extract clinical codes |
| POST | `/mock/payer/eligibility/verify` | Verify insurance |
| POST | `/mock/directory/search` | Search providers |
| POST | `/mock/scheduling/slots` | Get available slots |
| POST | `/mock/scheduling/book` | Book appointment |
| POST | `/mock/notification/send` | Send notification |

---

## End-to-End Referral Workflow

```
Patient/Provider                    CareCoord                    External Systems
     │                                  │                               │
     │── POST /referrals ──────────────►│                               │
     │◄── REF-xxx (DRAFT) ─────────────│                               │
     │                                  │                               │
     │── POST /referrals/REF-xxx/submit►│                               │
     │◄── {status: SUBMITTED} ─────────│                               │
     │                                  │                               │
     │                          [BackgroundTask]                        │
     │                          LangGraph workflow:                     │
     │                          1. intake node                          │
     │                          2. eligibility ──────────────────────►│
     │                                  │◄── {approved: true} ─────────│
     │                          3. recommend ─────────────────────────►│
     │                                  │◄── [Dr. Maya Chen, ...] ─────│
     │                          4. summarize                            │
     │                          5. schedule ─────────────────────────►│
     │                                  │◄── {slot: 2026-08-20T10:00}──│
     │                          6. notify ───────────────────────────►│
     │                                  │◄── {status: sent} ───────────│
     │                          7. finalize                             │
     │                          DB updated: COMPLETED                  │
     │                                  │                               │
     │── GET /referrals/REF-xxx ───────►│                               │
     │◄── {status: COMPLETED,           │                               │
     │     appointment: {...},           │                               │
     │     providers: [...]} ───────────│                               │
```

---

## LangGraph Workflow Nodes

```
intake ──► eligibility ──► recommend ──► summarize ──► schedule ──► notify ──► finalize
  │              │               │             │            │           │          │
Validate     Check            Match         Generate     Book        Send       Update
referral    insurance        specialists   summary      appointment  notification DB status
data        coverage         by ICD-10     for          with top    to patient  to COMPLETED
                             codes         specialist   provider
```

---

## Running Tests

```bash
python -m pytest tests/test_api.py -v
```

**19 tests covering:**
- Health check
- All 7 role logins
- Patient CRUD
- Full referral flow (create → submit → AI workflow)
- AI endpoints (health, recommend, chat, guidelines)
- All 5 mock system health checks
- Analytics summary

---

## Environment Variables

| Variable | Required | Description |
|---|---|---|
| `LLMGW_API_KEY` | Yes (for LLM) | LLM Gateway API key |
| `LLMGW_BASE_URL` | No | Gateway URL (default: tekstac) |
| `LLMGW_MODEL` | No | Model name (default: claude-sonnet-4-6) |
| `SECRET_KEY` | Yes (prod) | JWT signing secret |
| `DATABASE_URL` | No | SQLite path (default: `./carecoord.db`) |

---

## Technology Stack

| Layer | Technology |
|---|---|
| Backend | FastAPI 0.111 |
| AI Orchestration | LangGraph 1.0 (7-node StateGraph) |
| MCP Protocol | FastApiMCP (auto-converts routes to MCP tools) |
| LLM | Anthropic Claude Sonnet 4.6 via LLMGW |
| Database | SQLite (portable) |
| Auth | JWT (HS256, custom implementation) |
| Frontend | Vanilla HTML/CSS/JS ES modules (no build step) |
| Container | Docker + Docker Compose |
| Testing | pytest (19 tests) |

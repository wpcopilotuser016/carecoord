# Business Capability Map
## CareCoord — Intelligent Referral Management Platform

---

## 1. Core Business Domains

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    CARECOORD BUSINESS CAPABILITY MAP                        │
├─────────────────┬───────────────────┬─────────────────┬─────────────────────┤
│  PATIENT CARE   │  REFERRAL MGMT    │  PROVIDER MGMT  │   PAYER/INSURANCE   │
├─────────────────┼───────────────────┼─────────────────┼─────────────────────┤
│ • Registration  │ • Intake & Triage │ • Search & Match│ • Eligibility Check │
│ • Profile Mgmt  │ • Submission      │ • Availability  │ • Prior Auth        │
│ • History       │ • Status Tracking │ • Scheduling    │ • Coverage Verify   │
│ • Communication │ • Workflow Mgmt   │ • Directory     │ • Claims Support    │
└─────────────────┴───────────────────┴─────────────────┴─────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│                         AI / INTELLIGENCE LAYER                             │
├─────────────────┬───────────────────┬─────────────────┬─────────────────────┤
│ DOCUMENT AI     │  RECOMMENDATION   │  CONVERSATIONAL │   ANALYTICS & OPS   │
├─────────────────┼───────────────────┼─────────────────┼─────────────────────┤
│ • Code Extract  │ • Specialist Rec  │ • AI Chat       │ • KPI Dashboard     │
│ • Summarization │ • Priority Score  │ • Query Resolve │ • Workflow Insights │
│ • Missing Docs  │ • Alt Providers   │ • Status Update │ • Delay Prediction  │
│ • Clinical NLP  │ • Network Match   │ • Guided Flows  │ • Audit Trails      │
└─────────────────┴───────────────────┴─────────────────┴─────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│                      INTEGRATION & COMPLIANCE LAYER                         │
├────────────────────────┬──────────────────────┬──────────────────────────────┤
│   EXTERNAL SYSTEMS     │    MCP INTEGRATION   │      COMPLIANCE              │
├────────────────────────┼──────────────────────┼──────────────────────────────┤
│ • EHR (Mock)           │ • FastApiMCP Server  │ • HIPAA Audit Logs           │
│ • Payer Platform       │ • Tool Namespace     │ • Role-Based Access          │
│ • Provider Directory   │ • Agent Protocols    │ • Data Privacy               │
│ • Scheduling System    │ • LangGraph Agents   │ • Human-in-the-Loop          │
│ • Notification Service │ • Tool Orchestration │ • Immutable Audit Trail      │
└────────────────────────┴──────────────────────┴──────────────────────────────┘
```

---

## 2. Key Capabilities by Role

| Capability | Patient | Provider | Specialist | Coordinator | Payer | Admin | Auditor |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| View own referrals | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Create referral | ❌ | ✅ | ❌ | ✅ | ❌ | ✅ | ❌ |
| Submit referral | ❌ | ✅ | ❌ | ✅ | ❌ | ✅ | ❌ |
| Register patient | ❌ | ✅ | ❌ | ✅ | ❌ | ✅ | ❌ |
| AI Chat | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| View analytics | ❌ | ❌ | ❌ | ✅ | ❌ | ✅ | ✅ |
| Send notifications | ❌ | ✅ | ❌ | ✅ | ❌ | ✅ | ❌ |
| Update status | ❌ | ❌ | ❌ | ✅ | ❌ | ✅ | ❌ |

---

## 3. Non-Functional Requirements

| Category | Requirement | Target |
|---|---|---|
| Performance | API response time | < 500ms p95 |
| Availability | Uptime | 99.9% |
| Scalability | Concurrent users | 100+ |
| Security | Authentication | JWT + RBAC |
| Compliance | Audit trail | 100% coverage |
| AI Accuracy | Code extraction | > 90% confidence |
| Portability | Deployment | Docker single command |
| Data Privacy | PHI protection | HIPAA aligned |

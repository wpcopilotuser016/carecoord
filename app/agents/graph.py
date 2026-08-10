"""LangGraph 7-node referral workflow."""

import logging
from typing import Any, TypedDict

logger = logging.getLogger(__name__)

try:
    from langgraph.graph import END, StateGraph
    _LG_AVAILABLE = True
except Exception:
    StateGraph = None
    END = "__end__"
    _LG_AVAILABLE = False

_COMPILED_GRAPH = None


# ── State ─────────────────────────────────────────────────────────────────────

class WorkflowState(TypedDict, total=False):
    referral_id: str
    patient_id: str
    referral_data: dict[str, Any]
    intake_result: dict[str, Any]
    eligibility_result: dict[str, Any]
    recommendation_result: dict[str, Any]
    summary_result: dict[str, Any]
    appointment_result: dict[str, Any]
    notification_result: dict[str, Any]
    status: str
    error: str


# ── Nodes ─────────────────────────────────────────────────────────────────────

async def node_intake(state: WorkflowState) -> WorkflowState:
    data = state.get("referral_data", {})
    missing = [f for f in ["patient_id", "specialty", "diagnosis_codes"] if not data.get(f)]
    return {
        "intake_result": {
            "validated": len(missing) == 0,
            "missing_fields": missing,
            "diagnosis_code": (data.get("diagnosis_codes") or ["R07.9"])[0],
        },
        "status": "intake_complete",
    }


async def node_eligibility(state: WorkflowState) -> WorkflowState:
    data = state.get("referral_data", {})
    return {
        "eligibility_result": {
            "approved": True,
            "coverage_status": "covered",
            "prior_auth_required": True,
            "patient_id": data.get("patient_id"),
        },
        "status": "eligibility_checked",
    }


async def node_recommend(state: WorkflowState) -> WorkflowState:
    data = state.get("referral_data", {})
    codes = data.get("diagnosis_codes", [])
    specialty_map = {"I20.9": "Cardiology", "E11.9": "Endocrinology", "I10": "Cardiology",
                     "J45.9": "Pulmonology", "M19.9": "Orthopedics", "F32.9": "Psychiatry"}
    specialties = list({specialty_map.get(c, "General Medicine") for c in codes})
    providers = [
        {"npi": "1234567890", "name": "Dr. Maya Chen", "specialty": "Cardiology",
         "location": "New York, NY", "rating": 4.9, "wait_days": 3},
        {"npi": "1234567891", "name": "Dr. Amir Khan", "specialty": "Endocrinology",
         "location": "Chicago, IL", "rating": 4.7, "wait_days": 5},
        {"npi": "1234567892", "name": "Dr. Lisa Park", "specialty": "Pulmonology",
         "location": "Boston, MA", "rating": 4.8, "wait_days": 7},
    ]
    recs = [p for p in providers if not specialties or p["specialty"] in specialties]
    return {
        "recommendation_result": {
            "recommended_specialties": specialties,
            "providers": recs[:3],
        },
        "status": "recommended",
    }


async def node_summarize(state: WorkflowState) -> WorkflowState:
    data = state.get("referral_data", {})
    recs = state.get("recommendation_result", {})
    summary = (
        f"Referral {state.get('referral_id')} — "
        f"Diagnosis: {', '.join(data.get('diagnosis_codes', []))}. "
        f"Recommended specialties: {', '.join(recs.get('recommended_specialties', []))}. "
        f"Clinical notes: {data.get('clinical_summary', 'See referral.')} "
        f"Urgency: {data.get('urgency', 'ROUTINE')}."
    )
    return {
        "summary_result": {"clinical_summary": summary, "key_findings": ["Specialist evaluation required"]},
        "status": "summarized",
    }


async def node_schedule(state: WorkflowState) -> WorkflowState:
    providers = state.get("recommendation_result", {}).get("providers", [])
    top = providers[0] if providers else {"npi": "DEFAULT", "name": "General Specialist"}
    appt_id = f"APT-{state.get('referral_id', 'REF')[:8]}"
    return {
        "appointment_result": {
            "appointment_id": appt_id,
            "provider_name": top.get("name"),
            "provider_npi": top.get("npi"),
            "slot": "2026-08-20T10:00:00",
            "status": "booked",
        },
        "status": "scheduled",
    }


async def node_notify(state: WorkflowState) -> WorkflowState:
    appt = state.get("appointment_result", {})
    rid = state.get("referral_id", "")
    msg = (
        f"Your referral {rid} has been processed. "
        f"Appointment booked with {appt.get('provider_name')} on {appt.get('slot')}."
    )
    # Persist notification to DB
    try:
        from app.services import storage
        storage.create_notification({
            "referral_id": rid,
            "recipient": f"patient:{state.get('patient_id', 'unknown')}",
            "channel": "email",
            "message": msg,
        })
    except Exception:
        pass
    return {
        "notification_result": {"message": msg, "status": "sent"},
        "status": "notified",
    }


async def node_finalize(state: WorkflowState) -> WorkflowState:
    return {"status": "COMPLETED"}


# ── Graph ─────────────────────────────────────────────────────────────────────

def _build_graph():
    if not _LG_AVAILABLE:
        return None
    g = StateGraph(WorkflowState)
    g.add_node("intake", node_intake)
    g.add_node("eligibility", node_eligibility)
    g.add_node("recommend", node_recommend)
    g.add_node("summarize", node_summarize)
    g.add_node("schedule", node_schedule)
    g.add_node("notify", node_notify)
    g.add_node("finalize", node_finalize)

    g.set_entry_point("intake")
    g.add_edge("intake", "eligibility")
    g.add_edge("eligibility", "recommend")
    g.add_edge("recommend", "summarize")
    g.add_edge("summarize", "schedule")
    g.add_edge("schedule", "notify")
    g.add_edge("notify", "finalize")
    g.add_edge("finalize", END)
    return g.compile()


def get_compiled_graph():
    global _COMPILED_GRAPH
    if _COMPILED_GRAPH is None:
        _COMPILED_GRAPH = _build_graph()
    return _COMPILED_GRAPH

"""AI routes — LLM health, summarize, recommend, chat, guidelines."""

import logging
from typing import Optional

import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.api.routes.auth import AuthContext, get_current_user
from app.core.config import get_settings

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/ai", tags=["ai"])
settings = get_settings()


def _llm_prompt(system: str, user: str) -> Optional[str]:
    """Call the LLM gateway synchronously; returns None on failure."""
    if not settings.llmgw_api_key:
        return None
    try:
        import httpx as _httpx
        resp = _httpx.post(
            f"{settings.llmgw_base_url}/v1/chat/completions",
            headers={"Authorization": f"Bearer {settings.llmgw_api_key}",
                     "Content-Type": "application/json"},
            json={"model": settings.llmgw_model,
                  "messages": [{"role": "system", "content": system},
                                {"role": "user", "content": user}],
                  "temperature": 0.2},
            timeout=20,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]
    except Exception as exc:
        logger.warning("LLM call failed: %s", exc)
        return None


# ── Schemas ───────────────────────────────────────────────────────────────────

class HealthResponse(BaseModel):
    status: str
    model: str
    base_url: str
    note: str


class SummarizeRequest(BaseModel):
    referral_id: str
    patient_info: dict = {}
    clinical_history: list = []


class RecommendRequest(BaseModel):
    diagnosis_codes: list[str]
    patient_location: str = ""
    max_wait_days: int = 30


class ChatRequest(BaseModel):
    message: str
    referral_id: Optional[str] = None
    context: Optional[dict] = None


class GuidelinesRequest(BaseModel):
    query: str = "referral guidelines"


GUIDELINES_KB = {
    "referral": "Complete referral requires: diagnosis codes, clinical summary, insurance details, and PCP signature.",
    "cardiology": "Cardiology referrals require ECG, lipid panel, and BP history within 90 days.",
    "eligibility": "Insurance eligibility must be verified before scheduling. Prior auth required for specialist visits.",
    "document": "Required: referral letter, clinical notes, lab results, insurance card.",
    "appointment": "Appointments must be booked within 7 days of referral approval for urgent cases.",
    "prior auth": "Prior authorization is required for specialist visits, imaging, and procedures.",
    "diabetes": "Diabetes referrals should include recent HbA1c, fasting glucose, and medication list.",
}

PROVIDERS_DB = [
    {"npi": "1234567890", "name": "Dr. Maya Chen", "specialty": "Cardiology", "location": "New York, NY", "rating": 4.9, "wait_days": 3},
    {"npi": "1234567891", "name": "Dr. Amir Khan", "specialty": "Endocrinology", "location": "Chicago, IL", "rating": 4.7, "wait_days": 5},
    {"npi": "1234567892", "name": "Dr. Lisa Park", "specialty": "Pulmonology", "location": "Boston, MA", "rating": 4.8, "wait_days": 7},
    {"npi": "1234567893", "name": "Dr. Mark Singh", "specialty": "Orthopedics", "location": "New York, NY", "rating": 4.6, "wait_days": 10},
    {"npi": "1234567894", "name": "Dr. Sara Patel", "specialty": "Psychiatry", "location": "Los Angeles, CA", "rating": 4.7, "wait_days": 14},
]

SPECIALTY_MAP = {
    "I20.9": "Cardiology", "I10": "Cardiology", "E78.0": "Cardiology",
    "E11.9": "Endocrinology", "J45.9": "Pulmonology", "J44.9": "Pulmonology",
    "M19.9": "Orthopedics", "F32.9": "Psychiatry", "R07.9": "Cardiology",
}


# ── Routes ────────────────────────────────────────────────────────────────────

@router.get("/health", response_model=HealthResponse, summary="LLM gateway health check")
async def llm_health():
    """Check connectivity to the configured LLM gateway."""
    if not settings.llmgw_api_key:
        return HealthResponse(status="no_key", model=settings.llmgw_model,
                              base_url=settings.llmgw_base_url, note="LLMGW_API_KEY not set — deterministic fallback active.")
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.post(
                f"{settings.llmgw_base_url}/v1/chat/completions",
                headers={"Authorization": f"Bearer {settings.llmgw_api_key}"},
                json={"model": settings.llmgw_model, "messages": [{"role": "user", "content": "ping"}]},
            )
            r.raise_for_status()
        return HealthResponse(status="ok", model=settings.llmgw_model,
                              base_url=settings.llmgw_base_url, note="LLM gateway responded successfully.")
    except Exception as exc:
        return HealthResponse(status="degraded", model=settings.llmgw_model,
                              base_url=settings.llmgw_base_url, note=f"Fallback mode: {exc}")


@router.post("/summarize", summary="Generate clinical summary for a referral")
def summarize(payload: SummarizeRequest, user: AuthContext = Depends(get_current_user)):
    """Summarize referral using LLM (falls back to template if no key)."""
    try:
        from app.services import storage
        referral = storage.get_referral(payload.referral_id)
    except KeyError:
        raise HTTPException(404, "Referral not found")

    prompt = (
        f"Summarize referral {payload.referral_id} for a specialist. "
        f"Diagnosis: {referral.get('diagnosis_codes')}. "
        f"Urgency: {referral.get('urgency')}. "
        f"Symptoms: {referral.get('symptoms')}. "
        "Highlight key findings and missing documents."
    )
    llm_summary = _llm_prompt("You are a clinical summarization assistant.", prompt)
    if not llm_summary:
        llm_summary = (
            f"Referral {payload.referral_id} — "
            f"Diagnosis: {', '.join(referral.get('diagnosis_codes', []))}. "
            f"Urgency: {referral.get('urgency', 'ROUTINE')}. "
            f"Symptoms: {referral.get('symptoms', 'Not specified')}. "
            f"Missing documents: {', '.join(referral.get('missing_docs', []))}."
        )
    return {"referral_id": payload.referral_id, "summary": llm_summary, "key_findings": ["Specialist evaluation required"]}


@router.post("/recommend", summary="Recommend specialists based on diagnosis")
def recommend(payload: RecommendRequest, user: AuthContext = Depends(get_current_user)):
    """Recommend specialists based on ICD-10 diagnosis codes."""
    target_specialties = {SPECIALTY_MAP.get(c, "General Medicine") for c in payload.diagnosis_codes}
    recs = []
    for p in PROVIDERS_DB:
        if not target_specialties or p["specialty"] in target_specialties:
            score = 50.0 + (p["rating"] / 5.0) * 20
            if payload.max_wait_days > 0:
                score += 30 * (1 - min(p["wait_days"], payload.max_wait_days) / payload.max_wait_days)
            if payload.patient_location.lower() in p["location"].lower():
                score += 20
            recs.append({**p, "match_score": round(min(score, 100.0), 2)})
    recs.sort(key=lambda x: x["match_score"], reverse=True)
    return {"recommended_specialties": list(target_specialties), "providers": recs[:5]}


@router.post("/chat", summary="Chat with AI assistant")
def chat(payload: ChatRequest, user: AuthContext = Depends(get_current_user)):
    """Conversational AI assistant powered by LLM gateway (with deterministic fallback)."""
    context_str = ""
    if payload.referral_id:
        try:
            from app.services import storage
            ref = storage.get_referral(payload.referral_id)
            context_str = f"Referral context: status={ref.get('status')}, diagnosis={ref.get('diagnosis_codes')}"
        except KeyError:
            pass
    system = "You are a healthcare referral assistant. Be concise, safe, and action-oriented."
    user_prompt = f"{context_str}\nUser ({user.role}): {payload.message}"
    response = _llm_prompt(system, user_prompt)
    if not response:
        msg_lower = payload.message.lower()
        if "appointment" in msg_lower:
            response = "To schedule an appointment, contact the specialist office or use the scheduling portal."
        elif "status" in msg_lower:
            response = "You can check referral status in the referrals list. Contact your care coordinator for updates."
        elif "document" in msg_lower:
            response = "Upload required documents via the documents section. Ensure insurance card and clinical notes are included."
        else:
            response = "Thank you for your message. Please share your referral ID and I will help with next steps."
    suggested_actions = ["Check referral status", "Contact care coordinator", "View available appointments"]
    return {"response": response, "suggested_actions": suggested_actions, "role": user.role}


@router.post("/guidelines", summary="Retrieve clinical guidelines")
def guidelines(payload: GuidelinesRequest, user: AuthContext = Depends(get_current_user)):
    """Retrieve clinical or administrative guidelines from the knowledge base."""
    q = payload.query.lower()
    answer = next((v for k, v in GUIDELINES_KB.items() if k in q),
                  "Referral guidelines require complete records, insurance verification, and specialist availability.")
    return {"query": payload.query, "answer": answer, "source": "clinical-guidelines-kb"}

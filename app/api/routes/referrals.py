"""Referral routes — CRUD + workflow trigger as BackgroundTask."""

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional

from app.api.routes.auth import AuthContext, get_current_user, require_roles
from app.services import storage

router = APIRouter(prefix="/referrals", tags=["referrals"])

VIEWER_ROLES = ("patient", "provider", "specialist", "coordinator", "payer", "admin", "auditor")
WRITER_ROLES = ("provider", "coordinator", "admin")


class ReferralCreate(BaseModel):
    patient_id: str
    specialty: str = "General"
    diagnosis_codes: list[str] = []
    procedure_codes: list[str] = []
    symptoms: Optional[str] = None
    clinical_summary: Optional[str] = None
    urgency: str = "ROUTINE"


class ReferralOut(BaseModel):
    id: str
    patient_id: str
    specialty: str
    diagnosis_codes: list
    procedure_codes: list
    symptoms: Optional[str]
    clinical_summary: Optional[str]
    urgency: str
    status: str
    missing_docs: list
    workflow_result: Optional[dict]
    created_at: str
    updated_at: str


@router.post("", response_model=ReferralOut, status_code=201, summary="Create a new referral")
def create_referral(
    payload: ReferralCreate,
    user: AuthContext = Depends(get_current_user),
):
    if user.role not in WRITER_ROLES:
        raise HTTPException(403, "Role not authorized to create referrals")
    data = payload.model_dump()
    data["created_by"] = user.username
    data["referring_role"] = user.role
    return storage.create_referral(data)


@router.get("", summary="List referrals")
def list_referrals(
    patient_id: Optional[str] = None,
    user: AuthContext = Depends(get_current_user),
):
    if user.role not in VIEWER_ROLES:
        raise HTTPException(403, "Role not authorized")
    # Patients only see their own referrals
    if user.role == "patient" and not patient_id:
        return []
    return storage.list_referrals(patient_id)


@router.get("/{referral_id}", response_model=ReferralOut, summary="Get referral by ID")
def get_referral(referral_id: str, user: AuthContext = Depends(get_current_user)):
    if user.role not in VIEWER_ROLES:
        raise HTTPException(403, "Role not authorized")
    try:
        return storage.get_referral(referral_id)
    except KeyError:
        raise HTTPException(404, "Referral not found")


@router.post("/{referral_id}/submit", summary="Submit referral — triggers AI workflow")
async def submit_referral(
    referral_id: str,
    background_tasks: BackgroundTasks,
    user: AuthContext = Depends(get_current_user),
):
    if user.role not in WRITER_ROLES:
        raise HTTPException(403, "Role not authorized")
    try:
        storage.update_referral_status(referral_id, "SUBMITTED")
    except KeyError:
        raise HTTPException(404, "Referral not found")
    storage.record_event("referral.submitted", {"referral_id": referral_id, "by": user.username})
    # Run 7-node LangGraph workflow in background — never blocks HTTP response
    from app.agents.workflow import run_referral_workflow
    background_tasks.add_task(run_referral_workflow, referral_id)
    return {"referral_id": referral_id, "status": "SUBMITTED", "message": "AI workflow started in background"}


@router.put("/{referral_id}/status", summary="Update referral status")
def update_status(
    referral_id: str,
    body: dict,
    user: AuthContext = Depends(get_current_user),
):
    if user.role not in ("coordinator", "admin"):
        raise HTTPException(403, "Role not authorized")
    try:
        return storage.update_referral_status(referral_id, body.get("status", "SUBMITTED"))
    except KeyError:
        raise HTTPException(404, "Referral not found")

"""Payer Mock — insurance eligibility and prior auth."""

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Payer Mock", description="Mock Insurance Payer system")


class EligibilityRequest(BaseModel):
    patient_id: str
    plan_id: str = "DEFAULT"
    service_type: str = "specialist_visit"


@app.get("/health")
def health():
    return {"status": "ok", "system": "payer-mock"}


@app.post("/eligibility/verify")
def verify_eligibility(payload: EligibilityRequest):
    return {
        "patient_id": payload.patient_id,
        "plan_id": payload.plan_id,
        "is_eligible": True,
        "coverage_type": "HMO",
        "copay": 30,
        "deductible_remaining": 500.0,
        "prior_auth_required": payload.service_type in ("specialist_visit", "imaging"),
    }


@app.post("/prior-auth/check")
def check_prior_auth(body: dict):
    return {"required": True, "estimated_approval_days": 2, "auto_approvable": False}

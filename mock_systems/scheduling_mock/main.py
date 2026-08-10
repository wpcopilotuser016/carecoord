"""Scheduling Mock."""

from fastapi import FastAPI
from pydantic import BaseModel
from datetime import datetime, timedelta, timezone

app = FastAPI(title="Scheduling Mock")


class SlotRequest(BaseModel):
    provider_id: str
    days_ahead: int = 30


class BookRequest(BaseModel):
    provider_id: str
    patient_id: str
    slot: str
    referral_id: str = ""


@app.get("/health")
def health():
    return {"status": "ok", "system": "scheduling-mock"}


@app.post("/slots")
def get_slots(payload: SlotRequest):
    base = datetime.now(timezone.utc)
    slots = [(base + timedelta(days=i, hours=10)).strftime("%Y-%m-%dT%H:%M:%S") for i in range(3, min(payload.days_ahead, 10))]
    return {"provider_id": payload.provider_id, "available_slots": slots}


@app.post("/book")
def book_appointment(payload: BookRequest):
    return {
        "appointment_id": f"APT-{payload.provider_id[:4]}-{payload.patient_id[:4]}".upper(),
        "provider_id": payload.provider_id,
        "patient_id": payload.patient_id,
        "slot": payload.slot,
        "status": "booked",
        "confirmation_code": f"CONF-{payload.referral_id[:6].upper()}",
    }

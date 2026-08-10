"""Notification Mock."""

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Notification Mock")


class NotifyRequest(BaseModel):
    recipient: str
    channel: str = "email"
    message: str
    referral_id: str = ""


@app.get("/health")
def health():
    return {"status": "ok", "system": "notification-mock"}


@app.post("/send")
def send_notification(payload: NotifyRequest):
    return {
        "status": "sent",
        "recipient": payload.recipient,
        "channel": payload.channel,
        "message_preview": payload.message[:80],
        "referral_id": payload.referral_id,
    }

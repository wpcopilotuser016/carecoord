"""Notifications, Analytics routes."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import Optional

from app.api.routes.auth import AuthContext, get_current_user
from app.services import storage

router_notifications = APIRouter(prefix="/notifications", tags=["notifications"])
router_analytics = APIRouter(prefix="/analytics", tags=["analytics"])


class NotificationCreate(BaseModel):
    referral_id: Optional[str] = None
    recipient: str
    channel: str = "email"
    message: str


@router_notifications.post("", status_code=201, summary="Send a notification")
def send_notification(payload: NotificationCreate, user: AuthContext = Depends(get_current_user)):
    if user.role not in ("coordinator", "admin", "provider"):
        from fastapi import HTTPException
        raise HTTPException(403, "Role not authorized")
    return storage.create_notification(payload.model_dump())


@router_notifications.get("", summary="List notifications")
def list_notifications(referral_id: Optional[str] = None, user: AuthContext = Depends(get_current_user)):
    return storage.list_notifications(referral_id)


@router_analytics.get("/summary", summary="Get analytics summary")
def analytics_summary(user: AuthContext = Depends(get_current_user)):
    if user.role not in ("coordinator", "admin", "auditor"):
        from fastapi import HTTPException
        raise HTTPException(403, "Role not authorized")
    return storage.get_analytics_summary()


@router_analytics.post("/event", summary="Record analytics event")
def record_event(body: dict, user: AuthContext = Depends(get_current_user)):
    storage.record_event(body.get("event_type", "custom"), body)
    return {"recorded": True}

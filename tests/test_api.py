"""Tests for CareCoord API."""

import pytest
from fastapi.testclient import TestClient
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app.main import app

client = TestClient(app, raise_server_exceptions=False)

ROLES = {
    "coordinator": ("coordinator", "coordinator123"),
    "provider":    ("provider",    "provider123"),
    "admin":       ("admin",       "admin123"),
    "patient":     ("patient",     "patient123"),
}


def get_token(role: str) -> str:
    u, p = ROLES[role]
    r = client.post("/auth/login", json={"username": u, "password": p})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def auth(role: str) -> dict:
    return {"Authorization": f"Bearer {get_token(role)}"}


# ── Health ────────────────────────────────────────────────────────────────────

def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_root():
    r = client.get("/")
    assert r.status_code == 200


# ── Auth ──────────────────────────────────────────────────────────────────────

def test_login_all_roles():
    for role, (u, p) in ROLES.items():
        r = client.post("/auth/login", json={"username": u, "password": p})
        assert r.status_code == 200, f"Login failed for role {role}"
        assert r.json()["role"] == role


def test_login_invalid():
    r = client.post("/auth/login", json={"username": "bad", "password": "wrong"})
    assert r.status_code == 401


def test_me():
    r = client.get("/auth/me", headers=auth("coordinator"))
    assert r.status_code == 200
    assert r.json()["role"] == "coordinator"


# ── Patients ──────────────────────────────────────────────────────────────────

def test_create_patient():
    r = client.post("/patients", json={
        "first_name": "Test", "last_name": "User",
        "email": f"test{os.urandom(4).hex()}@example.com",
    }, headers=auth("coordinator"))
    assert r.status_code == 201
    assert r.json()["id"].startswith("PAT-")


def test_list_patients():
    r = client.get("/patients", headers=auth("admin"))
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_patient_access_denied():
    r = client.post("/patients", json={"first_name": "X", "last_name": "Y", "email": "x@y.com"},
                    headers=auth("patient"))
    assert r.status_code == 403


# ── Referrals ─────────────────────────────────────────────────────────────────

def test_referral_flow():
    # Create patient
    pid_r = client.post("/patients", json={
        "first_name": "Ali", "last_name": "Ahmed",
        "email": f"ali{os.urandom(4).hex()}@test.com",
    }, headers=auth("coordinator"))
    assert pid_r.status_code == 201
    pid = pid_r.json()["id"]

    # Create referral
    ref_r = client.post("/referrals", json={
        "patient_id": pid,
        "specialty": "Cardiology",
        "diagnosis_codes": ["I20.9"],
        "urgency": "ROUTINE",
        "symptoms": "Chest pain",
    }, headers=auth("provider"))
    assert ref_r.status_code == 201
    rid = ref_r.json()["id"]
    assert rid.startswith("REF-")

    # Get referral
    get_r = client.get(f"/referrals/{rid}", headers=auth("coordinator"))
    assert get_r.status_code == 200

    # Submit referral
    sub_r = client.post(f"/referrals/{rid}/submit", headers=auth("provider"))
    assert sub_r.status_code == 200
    assert sub_r.json()["status"] == "SUBMITTED"


# ── AI ────────────────────────────────────────────────────────────────────────

def test_ai_health():
    r = client.get("/ai/health")
    assert r.status_code == 200
    assert "status" in r.json()


def test_ai_recommend():
    r = client.post("/ai/recommend", json={"diagnosis_codes": ["I20.9"]}, headers=auth("coordinator"))
    assert r.status_code == 200
    assert "providers" in r.json()


def test_ai_chat():
    r = client.post("/ai/chat", json={"message": "What is the referral status?"},
                    headers=auth("coordinator"))
    assert r.status_code == 200
    assert "response" in r.json()


def test_ai_guidelines():
    r = client.post("/ai/guidelines", json={"query": "cardiology referral requirements"},
                    headers=auth("coordinator"))
    assert r.status_code == 200
    assert "answer" in r.json()


# ── Mock systems ──────────────────────────────────────────────────────────────

def test_mock_ehr_health():
    r = client.get("/mock/ehr/health")
    assert r.status_code == 200


def test_mock_payer_health():
    r = client.get("/mock/payer/health")
    assert r.status_code == 200


def test_mock_scheduling_health():
    r = client.get("/mock/scheduling/health")
    assert r.status_code == 200


def test_mock_notification_health():
    r = client.get("/mock/notification/health")
    assert r.status_code == 200


def test_mock_directory_health():
    r = client.get("/mock/directory/health")
    assert r.status_code == 200


# ── Analytics ─────────────────────────────────────────────────────────────────

def test_analytics_summary():
    r = client.get("/analytics/summary", headers=auth("admin"))
    assert r.status_code == 200
    assert "total_referrals" in r.json()

"""SQLite storage layer — zero-dependency, runs anywhere."""

import json
import os
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# Resolve DB path from DATABASE_URL env (sqlite:////app/data/x.db) or default
_db_url = os.getenv("DATABASE_URL", "sqlite:///./carecoord.db")
_db_file = _db_url.replace("sqlite:///", "").lstrip("/")
if _db_url.startswith("sqlite:///"):
    _db_file = _db_url[len("sqlite:///"):]
DB_PATH = Path(_db_file)


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def init_db() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = get_conn()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id       TEXT PRIMARY KEY,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role     TEXT NOT NULL DEFAULT 'patient',
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS patients (
            id         TEXT PRIMARY KEY,
            user_id    TEXT REFERENCES users(id),
            first_name TEXT NOT NULL,
            last_name  TEXT NOT NULL,
            email      TEXT UNIQUE NOT NULL,
            phone      TEXT,
            dob        TEXT,
            mrn        TEXT UNIQUE,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS referrals (
            id              TEXT PRIMARY KEY,
            patient_id      TEXT NOT NULL REFERENCES patients(id),
            referring_role  TEXT NOT NULL DEFAULT 'provider',
            created_by      TEXT NOT NULL,
            specialty       TEXT NOT NULL,
            diagnosis_codes TEXT NOT NULL DEFAULT '[]',
            procedure_codes TEXT NOT NULL DEFAULT '[]',
            symptoms        TEXT,
            clinical_summary TEXT,
            urgency         TEXT NOT NULL DEFAULT 'ROUTINE',
            status          TEXT NOT NULL DEFAULT 'DRAFT',
            missing_docs    TEXT NOT NULL DEFAULT '[]',
            workflow_result TEXT,
            created_at      TEXT NOT NULL,
            updated_at      TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS appointments (
            id          TEXT PRIMARY KEY,
            referral_id TEXT NOT NULL REFERENCES referrals(id),
            provider_id TEXT NOT NULL,
            provider_name TEXT,
            slot        TEXT NOT NULL,
            status      TEXT NOT NULL DEFAULT 'booked',
            created_at  TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS notifications (
            id          TEXT PRIMARY KEY,
            referral_id TEXT REFERENCES referrals(id),
            recipient   TEXT NOT NULL,
            channel     TEXT NOT NULL DEFAULT 'email',
            message     TEXT NOT NULL,
            status      TEXT NOT NULL DEFAULT 'sent',
            created_at  TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS audit_logs (
            id         TEXT PRIMARY KEY,
            actor      TEXT NOT NULL,
            action     TEXT NOT NULL,
            resource   TEXT,
            detail     TEXT,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS analytics_events (
            id         TEXT PRIMARY KEY,
            event_type TEXT NOT NULL,
            payload    TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL
        );
    """)
    conn.commit()
    conn.close()


# ── Helpers ──────────────────────────────────────────────────────────────────

def _new_id(prefix: str = "") -> str:
    short = uuid.uuid4().hex[:8].upper()
    return f"{prefix}{short}" if prefix else short


def row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    return dict(row)


# ── Referral CRUD ─────────────────────────────────────────────────────────────

def create_referral(data: dict) -> dict:
    rid = _new_id("REF-")
    now = _utcnow()
    conn = get_conn()
    conn.execute(
        """INSERT INTO referrals
           (id, patient_id, referring_role, created_by, specialty,
            diagnosis_codes, procedure_codes, symptoms, clinical_summary,
            urgency, status, missing_docs, created_at, updated_at)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            rid,
            data["patient_id"],
            data.get("referring_role", "provider"),
            data.get("created_by", "system"),
            data.get("specialty", "General"),
            json.dumps(data.get("diagnosis_codes", [])),
            json.dumps(data.get("procedure_codes", [])),
            data.get("symptoms"),
            data.get("clinical_summary"),
            data.get("urgency", "ROUTINE"),
            "DRAFT",
            json.dumps(["insurance_card", "clinical_notes"]),
            now, now,
        ),
    )
    conn.commit()
    conn.close()
    return get_referral(rid)


def get_referral(rid: str) -> dict:
    conn = get_conn()
    row = conn.execute("SELECT * FROM referrals WHERE id=?", (rid,)).fetchone()
    conn.close()
    if not row:
        raise KeyError(f"Referral {rid} not found")
    d = row_to_dict(row)
    d["diagnosis_codes"] = json.loads(d["diagnosis_codes"])
    d["procedure_codes"] = json.loads(d["procedure_codes"])
    d["missing_docs"] = json.loads(d["missing_docs"])
    d["workflow_result"] = json.loads(d["workflow_result"]) if d["workflow_result"] else None
    return d


def list_referrals(patient_id: str | None = None) -> list[dict]:
    conn = get_conn()
    if patient_id:
        rows = conn.execute("SELECT * FROM referrals WHERE patient_id=? ORDER BY created_at DESC", (patient_id,)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM referrals ORDER BY created_at DESC").fetchall()
    conn.close()
    result = []
    for row in rows:
        d = row_to_dict(row)
        d["diagnosis_codes"] = json.loads(d["diagnosis_codes"])
        d["procedure_codes"] = json.loads(d["procedure_codes"])
        d["missing_docs"] = json.loads(d["missing_docs"])
        d["workflow_result"] = json.loads(d["workflow_result"]) if d["workflow_result"] else None
        result.append(d)
    return result


def update_referral_status(rid: str, status: str, workflow_result: dict | None = None) -> dict:
    now = _utcnow()
    conn = get_conn()
    conn.execute(
        "UPDATE referrals SET status=?, workflow_result=?, updated_at=? WHERE id=?",
        (status, json.dumps(workflow_result) if workflow_result else None, now, rid),
    )
    conn.commit()
    conn.close()
    return get_referral(rid)


# ── Patient CRUD ──────────────────────────────────────────────────────────────

def create_patient(data: dict) -> dict:
    pid = _new_id("PAT-")
    now = _utcnow()
    
    # Support both 'name' field (split into first/last) or direct first_name/last_name
    if "name" in data and "first_name" not in data:
        name_parts = data["name"].strip().split(maxsplit=1)
        first_name = name_parts[0] if name_parts else "Unknown"
        last_name = name_parts[1] if len(name_parts) > 1 else ""
    else:
        first_name = data.get("first_name", "Unknown")
        last_name = data.get("last_name", "")
    
    conn = get_conn()
    conn.execute(
        "INSERT INTO patients (id,user_id,first_name,last_name,email,phone,dob,mrn,created_at) VALUES (?,?,?,?,?,?,?,?,?)",
        (pid, data.get("user_id"), first_name, last_name,
         data.get("email"), data.get("phone"), data.get("date_of_birth") or data.get("dob"),
         data.get("mrn", f"MRN{pid}"), now),
    )
    conn.commit()
    conn.close()
    return get_patient(pid)


def get_patient(pid: str) -> dict:
    conn = get_conn()
    row = conn.execute("SELECT * FROM patients WHERE id=?", (pid,)).fetchone()
    conn.close()
    if not row:
        raise KeyError(f"Patient {pid} not found")
    return row_to_dict(row)


def list_patients() -> list[dict]:
    conn = get_conn()
    rows = conn.execute("SELECT * FROM patients ORDER BY created_at DESC").fetchall()
    conn.close()
    return [row_to_dict(r) for r in rows]


# ── Notifications ─────────────────────────────────────────────────────────────

def create_notification(data: dict) -> dict:
    nid = _new_id("NOT-")
    conn = get_conn()
    conn.execute(
        "INSERT INTO notifications (id,referral_id,recipient,channel,message,status,created_at) VALUES (?,?,?,?,?,?,?)",
        (nid, data.get("referral_id"), data["recipient"], data.get("channel", "email"),
         data["message"], "sent", _utcnow()),
    )
    conn.commit()
    conn.close()
    return {"id": nid, **data, "status": "sent"}


def list_notifications(referral_id: str | None = None) -> list[dict]:
    conn = get_conn()
    if referral_id:
        rows = conn.execute("SELECT * FROM notifications WHERE referral_id=? ORDER BY created_at DESC", (referral_id,)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM notifications ORDER BY created_at DESC").fetchall()
    conn.close()
    return [row_to_dict(r) for r in rows]


# ── Analytics ─────────────────────────────────────────────────────────────────

def record_event(event_type: str, payload: dict = None) -> None:
    conn = get_conn()
    conn.execute(
        "INSERT INTO analytics_events (id,event_type,payload,created_at) VALUES (?,?,?,?)",
        (_new_id(), event_type, json.dumps(payload or {}), _utcnow()),
    )
    conn.commit()
    conn.close()


def get_analytics_summary() -> dict:
    conn = get_conn()
    total_referrals = conn.execute("SELECT COUNT(*) FROM referrals").fetchone()[0]
    submitted = conn.execute("SELECT COUNT(*) FROM referrals WHERE status='SUBMITTED'").fetchone()[0]
    completed = conn.execute("SELECT COUNT(*) FROM referrals WHERE status='COMPLETED'").fetchone()[0]
    total_patients = conn.execute("SELECT COUNT(*) FROM patients").fetchone()[0]
    total_notifications = conn.execute("SELECT COUNT(*) FROM notifications").fetchone()[0]
    conn.close()
    return {
        "total_referrals": total_referrals,
        "submitted": submitted,
        "completed": completed,
        "total_patients": total_patients,
        "notifications_sent": total_notifications,
    }

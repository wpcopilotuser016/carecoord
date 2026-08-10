"""Role-based auth — 7 roles with predefined credentials + JWT."""

import os
import base64
import hmac
import hashlib
import json
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel

router = APIRouter(prefix="/auth", tags=["auth"])

# ── Predefined role credentials (from sample best practice) ──────────────────
ROLE_CREDENTIALS = {
    "patient":     {"username": "patient",     "password": "patient123"},
    "provider":    {"username": "provider",    "password": "provider123"},
    "specialist":  {"username": "specialist",  "password": "specialist123"},
    "coordinator": {"username": "coordinator", "password": "coordinator123"},
    "payer":       {"username": "payer",       "password": "payer123"},
    "admin":       {"username": "admin",       "password": "admin123"},
    "auditor":     {"username": "auditor",     "password": "auditor123"},
}

JWT_SECRET = os.getenv("SECRET_KEY", "carecoord-dev-secret")


# ── Minimal JWT (no external dependency) ─────────────────────────────────────

def _b64u(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _b64u_dec(s: str) -> bytes:
    pad = 4 - len(s) % 4
    if pad < 4:
        s += "=" * pad
    return base64.urlsafe_b64decode(s)


def create_token(username: str, role: str, expires_minutes: int = 60) -> str:
    header = _b64u(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    exp = (datetime.now(timezone.utc) + timedelta(minutes=expires_minutes)).timestamp()
    payload = _b64u(json.dumps({"sub": username, "role": role, "exp": exp}).encode())
    sig_input = f"{header}.{payload}".encode()
    sig = _b64u(hmac.new(JWT_SECRET.encode(), sig_input, hashlib.sha256).digest())
    return f"{header}.{payload}.{sig}"


def decode_token(token: str) -> dict:
    try:
        header_b, payload_b, sig_b = token.split(".")
        sig_input = f"{header_b}.{payload_b}".encode()
        expected = hmac.new(JWT_SECRET.encode(), sig_input, hashlib.sha256).digest()
        if not hmac.compare_digest(expected, _b64u_dec(sig_b)):
            raise ValueError("bad signature")
        payload = json.loads(_b64u_dec(payload_b))
        if payload.get("exp", 0) < datetime.now(timezone.utc).timestamp():
            raise ValueError("expired")
        return payload
    except Exception as exc:
        raise ValueError("invalid token") from exc


# ── Auth context ──────────────────────────────────────────────────────────────

class AuthContext(BaseModel):
    username: str
    role: str


def get_current_user(request: Request) -> AuthContext:
    auth = request.headers.get("authorization", "")
    if not auth.startswith("Bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing bearer token")
    token = auth.split(" ", 1)[1]
    # JWT path
    if token.count(".") == 2:
        try:
            p = decode_token(token)
            return AuthContext(username=p["sub"], role=p["role"])
        except ValueError:
            pass
    # Simple role:password token (dev convenience)
    if ":" in token:
        role, pwd = token.split(":", 1)
        creds = ROLE_CREDENTIALS.get(role, {})
        if creds.get("password") == pwd:
            return AuthContext(username=creds["username"], role=role)
    raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid token")


def require_roles(*roles: str):
    def dep(user: AuthContext = Depends(get_current_user)) -> AuthContext:
        if user.role not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, f"Role '{user.role}' not authorized")
        return user
    return Depends(dep)


# ── Schemas ───────────────────────────────────────────────────────────────────

class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    username: str


# ── Routes ────────────────────────────────────────────────────────────────────

@router.post("/login", response_model=TokenResponse, summary="Login with role credentials")
def login(payload: LoginRequest):
    """
    Login with any of the 7 predefined role accounts:

    | Role        | Username    | Password      |
    |-------------|-------------|---------------|
    | patient     | patient     | patient123    |
    | provider    | provider    | provider123   |
    | specialist  | specialist  | specialist123 |
    | coordinator | coordinator | coordinator123|
    | payer       | payer       | payer123      |
    | admin       | admin       | admin123      |
    | auditor     | auditor     | auditor123    |
    """
    for role, creds in ROLE_CREDENTIALS.items():
        if creds["username"] == payload.username and creds["password"] == payload.password:
            token = create_token(payload.username, role)
            return TokenResponse(access_token=token, role=role, username=payload.username)
    raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid credentials")


@router.get("/me", summary="Get current user info")
def me(user: AuthContext = Depends(get_current_user)):
    return {"username": user.username, "role": user.role}


@router.get("/roles", summary="List all available roles and credentials")
def list_roles():
    return {role: creds["username"] for role, creds in ROLE_CREDENTIALS.items()}

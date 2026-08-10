"""
CareCoord — Intelligent Referral Management Platform
Architecture inspired by best capstone submission (Tikam-Aditi).

Key design decisions:
- FastApiMCP: auto-converts ALL FastAPI routes to MCP tools
- 7-role RBAC: patient, provider, specialist, coordinator, payer, admin, auditor
- Mock systems mounted as separate FastAPI apps under /mock/*
- LangGraph 7-node workflow runs as BackgroundTask (never blocks HTTP)
- SQLite default (portable), upgradeable to PostgreSQL via DATABASE_URL
- Static dashboard HTML served from /app (no build step needed)
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os

from app.core.config import get_settings
from app.services.storage import init_db
from app.api.routes.auth import router as auth_router
from app.api.routes.referrals import router as referrals_router
from app.api.routes.patients import router as patients_router
from app.api.routes.ai import router as ai_router
from app.api.routes.misc import router_notifications, router_analytics

# Mock systems — each is its own FastAPI app (separate MCP tool namespace)
from mock_systems.ehr_mock.main import app as ehr_mock_app
from mock_systems.payer_mock.main import app as payer_mock_app
from mock_systems.provider_directory_mock.main import app as provider_directory_mock_app
from mock_systems.scheduling_mock.main import app as scheduling_mock_app
from mock_systems.notification_mock.main import app as notification_mock_app

settings = get_settings()
logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    logger.info("CareCoord starting up…")
    init_db()
    logger.info("Database ready")
    yield
    logger.info("CareCoord shutting down")


app = FastAPI(
    title=settings.app_name,
    version=settings.version,
    description=(
        "Intelligent Care Coordination & Referral Management Platform. "
        "All API routes are automatically exposed as MCP tools via FastApiMCP."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Core API routes ───────────────────────────────────────────────────────────
app.include_router(auth_router)
app.include_router(patients_router)
app.include_router(referrals_router)
app.include_router(ai_router)
app.include_router(router_notifications)
app.include_router(router_analytics)


@app.get("/health", tags=["health"])
def health():
    return {"status": "ok", "version": settings.version, "app": settings.app_name}


@app.get("/", tags=["info"])
def root():
    static_index = os.path.join(os.path.dirname(__file__), "..", "static", "index.html")
    if os.path.exists(static_index):
        return FileResponse(static_index)
    return {"app": settings.app_name, "version": settings.version, "docs": "/docs"}


# ── Mock external systems — mounted as separate sub-apps ─────────────────────
# Each mock has its own MCP tool namespace (see FastApiMCP mounts below)
app.mount("/mock/ehr", ehr_mock_app)
app.mount("/mock/payer", payer_mock_app)
app.mount("/mock/directory", provider_directory_mock_app)
app.mount("/mock/scheduling", scheduling_mock_app)
app.mount("/mock/notification", notification_mock_app)

# ── Static dashboard ──────────────────────────────────────────────────────────
_static_dir = os.path.join(os.path.dirname(__file__), "..", "static")
if os.path.isdir(_static_dir):
    app.mount("/app", StaticFiles(directory=_static_dir, html=True), name="dashboard")

# ── FastApiMCP — exposes ALL routes above as MCP tools ───────────────────────
# Must be mounted LAST so all operation_ids are finalized
try:
    from fastapi_mcp import FastApiMCP
    mcp = FastApiMCP(app)
    mcp.mount_http()
    logger.info("FastApiMCP mounted — all API routes exposed as MCP tools")
except Exception as exc:
    logger.warning("FastApiMCP not available: %s", exc)

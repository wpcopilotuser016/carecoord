"""Run referral workflow as a FastAPI BackgroundTask."""

import logging

from app.agents.graph import get_compiled_graph
from app.services import storage

logger = logging.getLogger(__name__)


async def run_referral_workflow(referral_id: str) -> None:
    """Run the LangGraph 7-node workflow and persist the result."""
    logger.info("Starting referral workflow: %s", referral_id)
    try:
        referral = storage.get_referral(referral_id)
    except KeyError:
        logger.warning("Workflow: referral %s not found", referral_id)
        return

    initial_state = {
        "referral_id": referral_id,
        "patient_id": referral.get("patient_id", ""),
        "referral_data": referral,
        "status": "intake_processing",
    }

    graph = get_compiled_graph()
    if graph is not None:
        try:
            result = await graph.ainvoke(initial_state)
            workflow_result = {
                "status": result.get("status", "COMPLETED"),
                "intake": result.get("intake_result"),
                "eligibility": result.get("eligibility_result"),
                "recommendation": result.get("recommendation_result"),
                "summary": result.get("summary_result"),
                "appointment": result.get("appointment_result"),
                "notification": result.get("notification_result"),
            }
        except Exception as exc:
            logger.error("LangGraph workflow error: %s", exc)
            workflow_result = {"status": "FAILED", "error": str(exc)}
    else:
        # Linear fallback when LangGraph is unavailable
        from app.agents.graph import (
            node_eligibility, node_finalize, node_intake,
            node_notify, node_recommend, node_schedule, node_summarize,
        )
        state = initial_state.copy()
        for node in [node_intake, node_eligibility, node_recommend,
                     node_summarize, node_schedule, node_notify, node_finalize]:
            state.update(await node(state))
        workflow_result = {
            "status": state.get("status", "COMPLETED"),
            "intake": state.get("intake_result"),
            "eligibility": state.get("eligibility_result"),
            "recommendation": state.get("recommendation_result"),
            "summary": state.get("summary_result"),
            "appointment": state.get("appointment_result"),
            "notification": state.get("notification_result"),
        }

    storage.update_referral_status(referral_id, "COMPLETED", workflow_result)
    logger.info("Workflow complete: %s → %s", referral_id, workflow_result.get("status"))

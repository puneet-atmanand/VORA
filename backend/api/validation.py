"""
Validation API routes — POST /api/validate, GET /api/reports
"""
import asyncio
import logging
import uuid
from datetime import datetime
from typing import List

from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from models.schemas import StartupInput, ValidationResponse, ReportData, ReportListItem
from models.state import AgentState
from agents.graph import get_validation_graph
from database.mongodb_client import projects_col, reports_col, users_col
from utils.jwt_utils import decode_token
from utils.streaming import stream_agent_event
from utils.email import send_report_ready_email
from utils.country_resolver import resolve_country

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["validation"])
security = HTTPBearer()


async def _send_report_email(user_id: str, startup_name: str, score: int, verdict: str, report_id: str):
    """Background helper: look up user and dispatch a 'report ready' email."""
    try:
        from config import settings
        col = users_col()
        user = await col.find_one({"id": user_id}, {"email": 1, "name": 1})
        if not user:
            return
        report_url = f"{settings.frontend_url}/dashboard/reports/{report_id}"
        await send_report_ready_email(
            to_email=user["email"],
            user_name=user.get("name", ""),
            startup_name=startup_name,
            score=score,
            verdict=verdict,
            report_url=report_url,
        )
    except Exception as e:
        logger.error(f"_send_report_email error: {e}")


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    payload = decode_token(credentials.credentials)
    if not payload or payload.get("type") != "access":
        raise HTTPException(status_code=401, detail="Unauthorized")
    return payload


async def run_validation_pipeline(project_id: str, startup_input: StartupInput, user_id: str):
    """Run the full multi-agent validation pipeline in background."""
    proj_col = projects_col()
    rep_col = reports_col()
    try:
        # Mark project as processing
        await proj_col.update_one({"id": project_id}, {"$set": {"status": "processing"}})

        # Resolve and validate target country
        country_res = resolve_country(startup_input.target_country)
        if not country_res.is_valid:
            error_msg = f"Validation aborted: invalid target country '{startup_input.target_country}': {country_res.error}"
            logger.error(error_msg)
            await proj_col.update_one({"id": project_id}, {"$set": {"status": "failed", "error": error_msg}})
            await stream_agent_event(project_id, "Orchestrator", "failed", f"❌ {error_msg}")
            return
        resolved_country = country_res.standard_name

        # Build initial state
        initial_state: AgentState = {
            "project_id": project_id,
            "user_id": user_id,
            "startup_name": startup_input.startup_name,
            "idea": startup_input.idea,
            "industry": startup_input.industry,
            "target_customers": startup_input.target_customers,
            "target_country": resolved_country,
            "business_model": startup_input.business_model,
            "current_stage": startup_input.current_stage,
            "key_competitors": startup_input.key_competitors,
            "unique_differentiator": startup_input.unique_differentiator,
            "market_data": None,
            "competitor_data": None,
            "swot_data": None,
            "personas": None,
            "revenue_models": None,
            "risk_flags": None,
            "refinement_suggestions": None,
            "funding_data": None,
            "score_breakdown": None,
            "score_explanations": None,
            "overall_score": None,
            "verdict": None,
            "executive_summary": None,
            "action_plan": None,
            "sources": [],
            "evidence": [],
            "claims": [],
            "financial_validation": None,
            "messages": [],
            "errors": [f"Country resolution note: {country_res.error}"] if not country_res.is_valid else [],
            "completed_agents": [],
        }

        # Run graph
        graph = get_validation_graph()
        final_state = await graph.ainvoke(initial_state)

        # Check for Quota Exhastion
        errors = final_state.get("errors", [])
        if any("ResourceExhausted" in str(err) or "429" in str(err) for err in errors):
            raise ValueError("Daily AI Quota Met (429 Rate Limit). Please wait 24h or upgrade your limits.")

        # Build and store report document
        report_id = str(uuid.uuid4())
        now = datetime.utcnow().isoformat()

        report_doc = {
            "_id": report_id,
            "id": report_id,
            "project_id": project_id,
            "user_id": user_id,
            "startup_name": startup_input.startup_name,
            "industry": startup_input.industry,
            "target_country": final_state.get("target_country", resolved_country),
            "overall_score": final_state.get("overall_score", 0),
            "verdict": final_state.get("verdict", "Potential"),
            "executive_summary": final_state.get("executive_summary", ""),
            "market_data": final_state.get("market_data"),
            "competitor_data": final_state.get("competitor_data"),
            "swot_data": final_state.get("swot_data"),
            "personas": final_state.get("personas") or [],
            "revenue_models": final_state.get("revenue_models") or [],
            "risk_flags": final_state.get("risk_flags") or [],
            "refinement_suggestions": final_state.get("refinement_suggestions") or [],
            "funding_data": final_state.get("funding_data"),
            "score_breakdown": final_state.get("score_breakdown"),
            "score_explanations": final_state.get("score_explanations"),
            "action_plan": final_state.get("action_plan") or [],
            "sources": final_state.get("sources") or [],
            "evidence": final_state.get("evidence") or [],
            "claims": final_state.get("claims") or [],
            "financial_validation": final_state.get("financial_validation"),
            "pitch_deck_data": final_state.get("pitch_deck"),
            "created_at": now,
        }

        await rep_col.insert_one(report_doc)

        # Mark project as completed
        await proj_col.update_one({"id": project_id}, {"$set": {"status": "completed"}})

        # Notify frontend via WebSocket
        await stream_agent_event(
            project_id, "Orchestrator", "completed",
            "🎉 Validation complete! Report ready.",
            {"report_id": report_id, "score": final_state.get("overall_score"), "verdict": final_state.get("verdict")}
        )

        # ── Email notification (fire-and-forget, never blocks pipeline) ──────
        asyncio.create_task(_send_report_email(
            user_id=user_id,
            startup_name=startup_input.startup_name,
            score=final_state.get("overall_score") or 0,
            verdict=final_state.get("verdict") or "Potential",
            report_id=report_id,
        ))

    except Exception as e:
        logger.error(f"Pipeline error for {project_id}: {e}")
        await proj_col.update_one({"id": project_id}, {"$set": {"status": "failed"}})
        await stream_agent_event(project_id, "Orchestrator", "failed", f"❌ Validation failed: {str(e)}")


@router.post("/validate", response_model=ValidationResponse)
async def validate_startup(
    startup_input: StartupInput,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user)
):
    """Trigger a startup validation job."""
    try:
        # Validate country strictly before accepting job
        country_res = resolve_country(startup_input.target_country)
        if not country_res.is_valid:
            raise HTTPException(
                status_code=400,
                detail=country_res.error or f"Invalid target country '{startup_input.target_country}'."
            )

        from database.mongodb_client import projects_col, reports_col
        user_id = current_user["sub"]
        
        # Check Quota
        rep_col = reports_col()
        now = datetime.utcnow()
        start_of_month = datetime(now.year, now.month, 1).isoformat()
        usage_count = await rep_col.count_documents({
            "user_id": user_id,
            "created_at": {"$gte": start_of_month}
        })
        if usage_count >= 10:
            raise HTTPException(status_code=429, detail="Monthly quota reached. Please upgrade to create more reports.")

        proj_col = projects_col()
        project_id = str(uuid.uuid4())
        now_str = now.isoformat()

        # Create project record
        await proj_col.insert_one({
            "_id": project_id,
            "id": project_id,
            "user_id": user_id,
            "startup_name": startup_input.startup_name,
            "idea": startup_input.idea,
            "industry": startup_input.industry,
            "target_customers": startup_input.target_customers,
            "target_country": startup_input.target_country,
            "business_model": startup_input.business_model,
            "current_stage": startup_input.current_stage,
            "key_competitors": startup_input.key_competitors,
            "unique_differentiator": startup_input.unique_differentiator,
            "status": "pending",
            "created_at": now_str,
        })

        # Launch background pipeline
        background_tasks.add_task(run_validation_pipeline, project_id, startup_input, user_id)

        return ValidationResponse(
            project_id=project_id,
            status="pending",
            message="Validation started. Connect to WebSocket for live updates."
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Validate error: {e}")
        raise HTTPException(status_code=500, detail="Failed to start validation")


@router.get("/reports", response_model=List[ReportListItem])
async def list_reports(current_user: dict = Depends(get_current_user)):
    """List all reports for the current user."""
    try:
        rep_col = reports_col()
        cursor = rep_col.find(
            {"user_id": current_user["sub"]},
            {"id": 1, "project_id": 1, "startup_name": 1, "industry": 1,
             "overall_score": 1, "verdict": 1, "created_at": 1, "is_starred": 1}
        ).sort("created_at", -1)

        items = []
        async for row in cursor:
            items.append(ReportListItem(
                id=row["id"],
                project_id=row["project_id"],
                startup_name=row.get("startup_name") or "Unknown",
                industry=row.get("industry") or "",
                overall_score=row.get("overall_score") or 0,
                verdict=row.get("verdict") or "Potential",
                created_at=row.get("created_at") or "",
                is_starred=row.get("is_starred") or False,
            ))
        return items
    except Exception as e:
        logger.error(f"List reports error: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch reports")


@router.get("/reports/{report_id}", response_model=ReportData)
async def get_report(report_id: str, current_user: dict = Depends(get_current_user)):
    """Get a full report by ID."""
    try:
        rep_col = reports_col()
        row = await rep_col.find_one({"id": report_id, "user_id": current_user["sub"]})
        if not row:
            raise HTTPException(status_code=404, detail="Report not found")

        # Guard: empty dicts {} must become None so Optional nested models don't fail validation
        def _safe(val):
            """Return val if it's a non-empty dict/list, else None."""
            if val is None:
                return None
            if isinstance(val, dict) and not val:
                return None
            return val

        return ReportData(
            id=row["id"],
            project_id=row["project_id"],
            startup_name=row.get("startup_name", ""),
            industry=row.get("industry", ""),
            target_country=row.get("target_country", ""),
            overall_score=row.get("overall_score") or 0,
            verdict=row.get("verdict") or "Potential",
            executive_summary=row.get("executive_summary") or "",
            market_data=_safe(row.get("market_data")),
            competitor_data=_safe(row.get("competitor_data")),
            swot_data=_safe(row.get("swot_data")),
            personas=row.get("personas") or [],
            revenue_models=row.get("revenue_models") or [],
            risk_flags=row.get("risk_flags") or [],
            refinement_suggestions=row.get("refinement_suggestions") or [],
            funding_data=_safe(row.get("funding_data")),
            score_breakdown=_safe(row.get("score_breakdown")),
            score_explanations=row.get("score_explanations"),
            action_plan=row.get("action_plan") or [],
            sources=row.get("sources") or [],
            evidence=row.get("evidence") or [],
            claims=row.get("claims") or [],
            financial_validation=_safe(row.get("financial_validation")),
            pitch_deck_data=row.get("pitch_deck_data") or row.get("pitch_deck"),
            created_at=row.get("created_at", ""),
            is_starred=row.get("is_starred", False),
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get report error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to fetch report: {str(e)}")


@router.post("/reports/{report_id}/star")
async def toggle_star_report(report_id: str, current_user: dict = Depends(get_current_user)):
    """Toggle the is_starred status of a report."""
    try:
        rep_col = reports_col()
        report = await rep_col.find_one({"id": report_id, "user_id": current_user["sub"]})
        if not report:
            raise HTTPException(status_code=404, detail="Report not found")
        
        current_status = report.get("is_starred", False)
        new_status = not current_status
        
        await rep_col.update_one(
            {"id": report_id, "user_id": current_user["sub"]},
            {"$set": {"is_starred": new_status}}
        )
        
        return {"status": "success", "is_starred": new_status}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Toggle star error: {e}")
        raise HTTPException(status_code=500, detail="Failed to toggle star")

        
@router.get("/projects/{project_id}/status")
async def get_project_status(project_id: str, current_user: dict = Depends(get_current_user)):
    """Poll project status."""
    try:
        proj_col = projects_col()
        project = await proj_col.find_one(
            {"id": project_id, "user_id": current_user["sub"]},
            {"status": 1}
        )
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")
        return {"project_id": project_id, "status": project["status"]}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/projects/{project_id}/report")
async def get_project_report(project_id: str, current_user: dict = Depends(get_current_user)):
    """Return the report_id once the pipeline for this project has completed."""
    try:
        rep_col = reports_col()
        row = await rep_col.find_one(
            {"project_id": project_id, "user_id": current_user["sub"]},
            {"id": 1}
        )
        if not row:
            raise HTTPException(status_code=404, detail="Report not ready yet")
        return {"report_id": row["id"]}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


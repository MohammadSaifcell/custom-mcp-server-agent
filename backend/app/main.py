import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.agent import agent_graph, analyze_lead, approve_and_resume
from backend.app.config import settings
from backend.app.database import close_db, get_db, init_db, AsyncSessionLocal
from backend.app.models import AgentAuditLog, Lead
from backend.app.schemas import AnalyzeRequest, ApproveRequest
from mcp_server.server import mcp

logging.basicConfig(level=settings.log_level)
logger = logging.getLogger(__name__)

DEMO_LEADS = [
    {"name": "Rahul Sharma", "company": "Pune Diagnostic Centre", "phone": "919876543210", "email": "rahul@example.com"},
    {"name": "Priya Mehta", "company": "NextGen HR Solutions", "phone": "919876543211", "email": "priya@example.com"},
    {"name": "Amit Verma", "company": "ABC Pathology Lab", "phone": "919876543212", "email": "amit@example.com"},
]

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    if settings.allow_demo_data:
        async with AsyncSessionLocal() as db:
            if (await db.execute(select(Lead.id).limit(1))).first() is None:
                db.add_all([Lead(**x, intent="Cold", summary="Demo lead awaiting analysis.", next_action="Analyze transcript.") for x in DEMO_LEADS])
                await db.commit()
    yield
    await close_db()

app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=[settings.frontend_origin, "http://localhost:5173"], allow_credentials=True, allow_methods=["GET", "POST"], allow_headers=["*"])

@app.get("/")
async def root() -> dict[str, Any]:
    return {"application": settings.app_name, "status": "running", "docs": "/docs", "ai_mode": "gemini" if settings.ai_enabled else "simulation"}

@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "healthy"}

@app.post("/api/analyze")
async def analyze(request: AnalyzeRequest, db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    if await db.get(Lead, request.lead_id) is None:
        raise HTTPException(404, "CRM lead not found")
    try:
        thread_id, state = await analyze_lead(request.lead_id, request.transcript_text)
        snap = await agent_graph.aget_state({"configurable": {"thread_id": thread_id}})
        return {"success": True, "thread_id": thread_id,
            "status": "awaiting_human_approval" if snap.next else state.get("final_status", "completed"),
            "classification": {k: state.get(k) for k in ("intent", "confidence", "concise_summary", "pain_points")},
            "whatsapp": {"draft": state.get("drafted_whatsapp"), "requires_approval": True, "dispatched": False},
            "execution_trace": state.get("execution_trace", []), "mcp_trace": state.get("mcp_trace", []),
            "checkpoint": {"paused": bool(snap.next), "next_nodes": list(snap.next)}}
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    except Exception as exc:
        logger.exception("Analysis failed")
        raise HTTPException(500, "Lead analysis failed") from exc

@app.post("/api/approve")
async def approve(request: ApproveRequest) -> dict[str, Any]:
    try:
        result = await approve_and_resume(request.thread_id, request.approved, request.edited_message)
        return {"success": True, "thread_id": request.thread_id, "approved": request.approved,
                "status": result.get("final_status"), "dispatch_result": result.get("dispatch_result"),
                "execution_trace": result.get("execution_trace", []), "mcp_trace": result.get("mcp_trace", [])}
    except ValueError as exc:
        raise HTTPException(404, str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(403, str(exc)) from exc

@app.get("/api/leads")
async def get_leads(db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    leads = (await db.execute(select(Lead).order_by(Lead.id))).scalars().all()
    output = []
    for lead in leads:
        logs = (await db.execute(select(AgentAuditLog).where(AgentAuditLog.lead_id == lead.id).order_by(AgentAuditLog.created_at.desc()).limit(10))).scalars().all()
        output.append({"id": lead.id, "name": lead.name, "company": lead.company, "phone": lead.phone,
            "email": lead.email, "intent": lead.intent, "summary": lead.summary, "next_action": lead.next_action,
            "created_at": lead.created_at.isoformat(), "updated_at": lead.updated_at.isoformat(),
            "recent_audit_logs": [{"id": x.id, "action": x.action, "details": x.details, "status": x.status, "created_at": x.created_at.isoformat()} for x in logs]})
    return {"success": True, "count": len(output), "leads": output}

@app.get("/api/mcp-tools")
async def get_mcp_tools() -> dict[str, Any]:
    tools = await mcp.list_tools()
    return {"success": True, "count": len(tools), "tools": [{"name": x.name, "description": x.description, "inputSchema": x.inputSchema} for x in tools]}

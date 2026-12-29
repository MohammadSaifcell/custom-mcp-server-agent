from typing import Any, Literal
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.database import AsyncSessionLocal
from backend.app.models import AgentAuditLog, Lead


async def query_crm_leads(search_term: str = "", intent_filter: str | None = None) -> list[dict[str, Any]]:
    async with AsyncSessionLocal() as db:
        stmt = select(Lead)
        if search_term:
            term = f"%{search_term.strip()}%"
            stmt = stmt.where(or_(Lead.name.ilike(term), Lead.company.ilike(term), Lead.phone.ilike(term)))
        if intent_filter:
            stmt = stmt.where(Lead.intent == intent_filter)
        rows = (await db.execute(stmt.order_by(Lead.id))).scalars().all()
        return [{"id": x.id, "name": x.name, "company": x.company, "phone": x.phone, "intent": x.intent} for x in rows]


async def update_lead_record(lead_id: int, intent: Literal["Hot", "Warm", "Cold"], summary: str, next_action: str) -> dict[str, Any]:
    async with AsyncSessionLocal() as db:
        lead = await db.get(Lead, lead_id)
        if lead is None:
            raise ValueError(f"Lead {lead_id} not found")
        lead.intent = intent
        lead.summary = summary
        lead.next_action = next_action
        db.add(AgentAuditLog(lead_id=lead_id, action="lead_classified", details=f"Intent={intent}; summary={summary}; next_action={next_action}", status="success"))
        await db.commit()
        return {"lead_id": lead_id, "intent": intent, "status": "updated"}


async def generate_aisensy_whatsapp_draft(lead_name: str, company: str, intent: str, key_pain_point: str) -> dict[str, Any]:
    message = (
        f"Hello {lead_name}, thank you for speaking with us at Aljadeed Techlabs. "
        f"We understand that {key_pain_point}. We would be happy to discuss a suitable "
        f"solution for {company}. May we arrange the next step?"
    )
    return {"campaignName": "", "destination": "", "userName": lead_name, "templateParams": [], "message": message, "intent": intent, "company": company, "draft_only": True}


async def dispatch_whatsapp_message(lead_id: int, phone: str, message_text: str, human_approved: bool) -> dict[str, Any]:
    if not human_approved:
        raise PermissionError("Human approval is required before WhatsApp dispatch.")
    from backend.app.config import settings
    if settings.aisensy_sandbox_mode or not settings.aisensy_api_key:
        return {"mode": "sandbox", "status": "simulated", "message_id": f"sandbox-{lead_id}-{abs(hash(message_text)) % 10**8}", "phone": phone, "message": message_text}
    import httpx
    payload = {"apiKey": settings.aisensy_api_key, "campaignName": settings.aisensy_campaign_name, "destination": phone, "userName": "CRM Lead", "templateParams": [message_text]}
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.post(settings.aisensy_api_url, json=payload)
        response.raise_for_status()
        return {"mode": "live", "status": "accepted", "provider_response": response.json()}

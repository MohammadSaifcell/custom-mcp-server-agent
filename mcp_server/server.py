import argparse
from typing import Any, Literal
from mcp.server.fastmcp import FastMCP
from mcp_server import tools_impl

mcp = FastMCP("Custom CRM Lead Automation", host="0.0.0.0", port=8001)

@mcp.tool()
async def query_crm_leads(search_term: str = "", intent_filter: str | None = None) -> list[dict[str, Any]]:
    """Search CRM leads by name, company, or phone with an optional intent filter."""
    return await tools_impl.query_crm_leads(search_term, intent_filter)

@mcp.tool()
async def update_lead_record(lead_id: int, intent: Literal["Hot", "Warm", "Cold"], summary: str, next_action: str) -> dict[str, Any]:
    """Update a lead classification and create an audit log entry."""
    return await tools_impl.update_lead_record(lead_id, intent, summary, next_action)

@mcp.tool()
async def generate_aisensy_whatsapp_draft(lead_name: str, company: str, intent: str, key_pain_point: str) -> dict[str, Any]:
    """Generate a personalized WhatsApp follow-up draft without sending it."""
    return await tools_impl.generate_aisensy_whatsapp_draft(lead_name, company, intent, key_pain_point)

@mcp.tool()
async def dispatch_whatsapp_message(lead_id: int, phone: str, message_text: str, human_approved: bool) -> dict[str, Any]:
    """Dispatch a WhatsApp message only after explicit human approval."""
    return await tools_impl.dispatch_whatsapp_message(lead_id, phone, message_text, human_approved)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--transport", choices=["stdio", "streamable-http", "sse"], default="stdio")
    args = parser.parse_args()
    mcp.run(transport=args.transport)

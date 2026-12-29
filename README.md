# Custom MCP Server & Autonomous CRM Lead/Follow-up AI Agent

A runnable starter project demonstrating a custom FastMCP server, FastAPI backend,
LangGraph human approval checkpoint, Pydantic-validated lead classification,
SQLAlchemy async CRM storage, and a React demo dashboard.

## Quick start (Windows)

1. Install Docker Desktop and start it.
2. Extract this ZIP.
3. Open the extracted `custom-mcp-server-agent` folder in CMD or PowerShell.
4. Run:

```powershell
Copy-Item .env.example .env
docker compose up --build
```

Or double-click `run-windows.bat`.

Open:
- Dashboard: http://localhost:5173
- API docs: http://localhost:8000/docs
- MCP tool registry: http://localhost:8000/api/mcp-tools
- MCP Streamable HTTP endpoint: http://localhost:8001/mcp

## Gemini

Default is simulation mode so the demo can start without API credentials.
To enable Gemini, edit `.env`:

```env
GEMINI_API_KEY=your_key
AI_SIMULATION_MODE=false
GEMINI_MODEL=gemini-2.5-flash
```

Restart with `docker compose up --build`.

## AiSensy

Default is sandbox mode. The approval workflow returns a simulated receipt and
does not deliver a real WhatsApp message. Set `AISENSY_SANDBOX_MODE=false` and
configure valid provider credentials only after verifying the current AiSensy
API endpoint, campaign, template and payload for your account.

## Useful commands

```powershell
docker compose ps
docker compose logs -f api
docker compose logs -f mcp
docker compose down
docker compose down -v
```

`docker compose down -v` deletes the local PostgreSQL volume and its demo data.

## MCP tools

| Tool | Purpose | Guardrail |
|---|---|---|
| query_crm_leads | Search leads | Parameterized SQLAlchemy query |
| update_lead_record | Update classification | Literal intent values + audit |
| generate_aisensy_whatsapp_draft | Create draft | Draft only; no dispatch |
| dispatch_whatsapp_message | Send follow-up | `human_approved=True` required |

For Claude Desktop or Cursor, run the MCP server in stdio mode from the project
root in the same Python environment:

```bash
python -m mcp_server.server --transport stdio
```

Example MCP configuration:

```json
{
  "mcpServers": {
    "custom-crm-agent": {
      "command": "python",
      "args": ["-m", "mcp_server.server", "--transport", "stdio"],
      "cwd": "ABSOLUTE_PATH_TO_PROJECT"
    }
  }
}
```

## Architecture

```mermaid
flowchart TD
  A[React Dashboard] --> B[FastAPI]
  B --> C[LangGraph StateGraph]
  C --> D[Input Guardrails]
  D --> E[PydanticAI + Gemini]
  E --> F[Structured Lead Classification]
  F --> G[Custom FastMCP Tools]
  G --> H[(PostgreSQL)]
  G --> I[Audit Log]
  G --> J[WhatsApp Draft]
  J --> K[Human Approval Checkpoint]
  K -->|Approved| L[AiSensy Dispatch]
  K -->|Rejected| M[No Dispatch]
```

## Important scope notes

This is a development/demo starter, not a security-certified production system.
Before real customer data or live WhatsApp traffic, add authentication and RBAC,
tenant isolation, durable LangGraph checkpoint storage, Alembic migrations,
provider idempotency, webhook verification, rate limiting, secrets management,
monitoring, backups, and integration tests. The in-memory LangGraph checkpointer
does not survive process restarts. The sample UI is zero-login by design and
must not be exposed publicly with real CRM data.

Impact metrics such as 55% less manual data entry are targets to measure in a
pilot, not independently verified results.

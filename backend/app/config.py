from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Custom MCP Server & Autonomous CRM Lead/Follow-up AI Agent"
    app_env: str = "development"
    log_level: str = "INFO"
    database_url: str | None = None
    frontend_origin: str = "http://localhost:5173"
    allow_demo_data: bool = True
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.5-flash"
    ai_simulation_mode: bool = True
    aisensy_api_key: str | None = None
    aisensy_api_url: str = "https://backend.aisensy.com/campaign/t1/api/v2"
    aisensy_campaign_name: str = ""
    aisensy_sandbox_mode: bool = True
    mcp_host: str = "0.0.0.0"
    mcp_port: int = 8001

    @property
    def effective_database_url(self) -> str:
        return self.database_url or "sqlite+aiosqlite:///./data/crm_agent.db"

    @property
    def ai_enabled(self) -> bool:
        return bool(self.gemini_api_key) and not self.ai_simulation_mode


settings = Settings()

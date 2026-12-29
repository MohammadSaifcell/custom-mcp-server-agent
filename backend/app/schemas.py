from pydantic import BaseModel, Field


class AnalyzeRequest(BaseModel):
    lead_id: int = Field(gt=0)
    transcript_text: str = Field(min_length=10, max_length=20000)


class ApproveRequest(BaseModel):
    thread_id: str = Field(min_length=1)
    approved: bool
    edited_message: str | None = Field(default=None, max_length=4000)


class LeadClassification(BaseModel):
    intent: str = Field(pattern="^(Hot|Warm|Cold)$")
    confidence: float = Field(ge=0, le=1)
    concise_summary: str
    pain_points: list[str]
    drafted_whatsapp: str
    next_action: str

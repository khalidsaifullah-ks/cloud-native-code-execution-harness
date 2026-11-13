from pydantic import BaseModel, Field


class LlmConfig(BaseModel):
    api_key: str | None = None
    base_url: str | None = None
    model: str | None = None


class SendMessageRequest(BaseModel):
    prompt: str = Field(..., min_length=1)
    llm_config: LlmConfig | None = None

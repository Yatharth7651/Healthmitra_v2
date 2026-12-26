from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class MedicalResponse(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    response: str = Field(..., description="Clear, empathetic response in the user's language")
    confidence: float = Field(default=0.85, ge=0.0, le=1.0)
    should_escalate: bool = Field(default=False, description="True if emergency care is needed")
    ai_diagnosis: Optional[str] = Field(default="General Health Guidance")
    recommended_action: Optional[str] = Field(default="Monitor symptoms and consult a qualified doctor")
    provider: str = Field(default="deterministic_fallback")
    model_used: Optional[str] = Field(default=None)
    fallback_used: bool = Field(default=False)
    disclaimer: str = Field(
        default="AI-generated preliminary health guidance only — NOT a confirmed medical diagnosis. In an emergency, call 108 or 112 immediately."
    )

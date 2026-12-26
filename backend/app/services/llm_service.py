import logging
from typing import Dict, Any

try:
    from groq import AsyncGroq
except ImportError:
    AsyncGroq = None

from app.config import settings
from app.services.chat.engine import chat_engine

logger = logging.getLogger(__name__)


class HealthMitraLLM:
    """Healthcare LLM service wrapper using env-configured Groq models."""

    def __init__(self):
        self.client = (
            AsyncGroq(api_key=settings.GROQ_API_KEY)
            if (AsyncGroq and settings.GROQ_API_KEY)
            else None
        )
        self.model = settings.GROQ_MODEL

    async def get_medical_response(self, text: str, language: str) -> Dict[str, Any]:
        return await chat_engine.get_medical_response(text, language)


llm_service = HealthMitraLLM()

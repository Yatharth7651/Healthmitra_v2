import logging
from typing import Dict, Any

from .models import MedicalResponse
from .prompts import is_emergency_text
from .groq_client import GroqChatClient
from .clinical_fallback import get_emergency_response, get_clinical_fallback_response

logger = logging.getLogger(__name__)


class HealthMitraChatEngine:
    """Modular healthcare chat orchestrator:
    1. Deterministic pre-LLM emergency red-flag check
    2. Live Groq LLM multi-model cascade (with timeout & 429 retry)
    3. Post-LLM safety check + deterministic 5-language fallback
    """

    def __init__(self):
        self.groq_client = GroqChatClient()

    async def get_medical_response(self, text: str, language: str) -> Dict[str, Any]:
        # Step 1: Deterministic emergency safety check BEFORE calling AI
        if is_emergency_text(text):
            logger.info("Emergency keyword detected in chat; escalating immediately.")
            return get_emergency_response(language)

        # Step 2: Live Groq LLM response
        try:
            llm_result: MedicalResponse = await self.groq_client.generate_response(text, language)
            if llm_result:
                # Step 3: Post-LLM safety verification
                if is_emergency_text(text) and not llm_result.should_escalate:
                    return get_emergency_response(language)
                return llm_result.model_dump()
        except Exception as exc:
            logger.error(f"Unexpected error during LLM chat generation: {exc}")

        # Step 4: Deterministic localized fallback
        logger.info(f"Serving deterministic clinical fallback for language '{language}'.")
        fallback_data = get_clinical_fallback_response(text, language)
        return MedicalResponse.model_validate(fallback_data).model_dump()


chat_engine = HealthMitraChatEngine()

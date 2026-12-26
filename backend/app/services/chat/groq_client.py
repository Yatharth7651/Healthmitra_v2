import asyncio
import json
import logging
import re
from typing import Optional, Dict, Any
import httpx

from app.config import settings
from .models import MedicalResponse
from .prompts import build_system_prompt

logger = logging.getLogger(__name__)

GROQ_ENDPOINT = "https://api.groq.com/openai/v1/chat/completions"


def clean_completed_response(text: str) -> str:
    """Remove trailing dangling numbered fragments (e.g., ' 5.') if output truncated."""
    if not text:
        return ""
    cleaned = text.strip()
    cleaned = re.sub(r"(?:\s|^)[0-9]{1,2}\.?\s*$", "", cleaned).strip()
    return cleaned


def extract_json_from_llm(raw_text: str) -> Optional[Dict[str, Any]]:
    """Strip markdown fences and parse a valid JSON object containing 'response'."""
    if not raw_text:
        return None
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)

    for candidate in (cleaned,):
        try:
            data = json.loads(candidate)
            if isinstance(data, dict) and "response" in data:
                data["response"] = clean_completed_response(str(data["response"]))
                return data
        except Exception:
            pass

    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end > start:
        try:
            data = json.loads(cleaned[start : end + 1])
            if isinstance(data, dict) and "response" in data:
                data["response"] = clean_completed_response(str(data["response"]))
                return data
        except Exception:
            pass

    match = re.search(r'"response"\s*:\s*"([^"\\]*(?:\\.[^"\\]*)*)', cleaned)
    if match:
        response_text = match.group(1).replace(r'\"', '"').replace(r"\n", "\n")
        return {
            "response": clean_completed_response(response_text),
            "confidence": 0.80,
            "should_escalate": False,
            "ai_diagnosis": "Healthcare Guidance",
            "recommended_action": "Follow self-care guidance or consult a qualified doctor",
        }
    return None


class GroqChatClient:
    """Async Groq client with configurable model cascade, rate-limit backoff, and timeouts."""

    def __init__(self):
        self.endpoint = GROQ_ENDPOINT

    @property
    def api_key(self) -> str:
        return settings.GROQ_API_KEY

    @property
    def models(self) -> list[str]:
        return settings.groq_model_chain

    async def generate_response(self, text: str, language: str) -> Optional[MedicalResponse]:
        if not self.api_key:
            logger.info("GROQ_API_KEY not configured; using deterministic clinical fallback.")
            return None

        system_prompt = build_system_prompt(language)
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "User-Agent": "HealthMitra/3.0",
        }

        timeout = httpx.Timeout(settings.GROQ_TIMEOUT_SECONDS, connect=5.0)
        async with httpx.AsyncClient(timeout=timeout) as client:
            for model_name in self.models:
                payload = {
                    "model": model_name,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": text},
                    ],
                    "max_tokens": 900,
                    "temperature": 0.2,
                }
                for attempt in range(2):
                    try:
                        resp = await client.post(self.endpoint, json=payload, headers=headers)
                        if resp.status_code == 200:
                            data = resp.json()
                            choices = data.get("choices", [])
                            if choices:
                                content = choices[0].get("message", {}).get("content", "")
                                parsed_dict = extract_json_from_llm(content)
                                if parsed_dict:
                                    parsed_dict["provider"] = "groq"
                                    parsed_dict["model_used"] = model_name
                                    parsed_dict["fallback_used"] = False
                                    return MedicalResponse.model_validate(parsed_dict)
                                if content.strip():
                                    return MedicalResponse(
                                        response=clean_completed_response(content),
                                        confidence=0.80,
                                        should_escalate=False,
                                        ai_diagnosis="Healthcare Guidance",
                                        recommended_action="Consult a qualified physician if symptoms persist",
                                        provider="groq",
                                        model_used=model_name,
                                        fallback_used=False,
                                    )
                            break

                        if resp.status_code == 429 and attempt == 0:
                            retry_after = float(resp.headers.get("retry-after", "1.0"))
                            wait_s = min(max(retry_after, 0.5), 3.0)
                            logger.warning(f"[Groq] 429 rate limit on {model_name}; retrying in {wait_s}s.")
                            await asyncio.sleep(wait_s)
                            continue

                        logger.warning(
                            f"[Groq] Model {model_name} HTTP {resp.status_code}: {resp.text[:160]}"
                        )
                        break
                    except httpx.TimeoutException:
                        logger.warning(f"[Groq] Timeout on {model_name} (attempt {attempt + 1}).")
                        if attempt == 0:
                            continue
                        break
                    except Exception as exc:
                        logger.warning(f"[Groq] Error on {model_name}: {type(exc).__name__}: {exc}")
                        break

        return None

import json
import logging
import re
from typing import Any

from openai import APIConnectionError, APITimeoutError, OpenAI, OpenAIError

from app.config import get_settings

logger = logging.getLogger(__name__)
_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def _sanitize(value: object, max_length: int = 500) -> str:
    return _CONTROL_CHARS.sub("", str(value)).strip()[:max_length]


def _mock_response(metrics: dict[str, Any], decision: str, context: dict[str, Any]) -> dict[str, str]:
    risk = str(metrics.get("risk_level", "medium"))
    confidence = str(metrics.get("confidence_level", "medium"))
    return {
        "summary": f"Decision '{decision}' was produced with {risk} modeled risk.",
        "risk": risk,
        "reason": (
            f"Risk score is {metrics.get('risk_score')} with {confidence} confidence. "
            f"Primary factors: {metrics.get('factors', {})}."
        ),
        "recommendation": "Proceed according to policy controls and retain the decision record.",
    }


def _extract_json(content: str) -> dict[str, Any]:
    try:
        parsed = json.loads(content)
    except json.JSONDecodeError:
        start = content.find("{")
        end = content.rfind("}")
        if start < 0 or end <= start:
            raise
        parsed = json.loads(content[start : end + 1])
    if not isinstance(parsed, dict):
        raise ValueError("LLM response was not a JSON object")
    return parsed


def _coerce_insights(value: dict[str, Any]) -> dict[str, str]:
    insights = {
        "summary": _sanitize(value.get("summary", "")),
        "risk": _sanitize(value.get("risk", "")),
        "reason": _sanitize(value.get("reason", "")),
        "recommendation": _sanitize(value.get("recommendation", "")),
    }
    if not all(insights.values()):
        raise ValueError("LLM response omitted required fields")
    return insights


def structured_completion(
    prompt: str,
    metrics: dict[str, Any],
    decision: str,
    context: dict[str, Any],
) -> dict[str, str]:
    settings = get_settings()
    if settings.use_mock_llm:
        logger.info("Using mock LLM reasoning")
        return _mock_response(metrics, decision, context)

    if not settings.openai_api_key or settings.openai_api_key == "your-openai-api-key":
        logger.warning("OPENAI_API_KEY missing or placeholder; falling back to mock LLM")
        return _mock_response(metrics, decision, context)

    try:
        logger.info("Using OpenAI model %s", settings.openai_model)
        client = OpenAI(api_key=settings.openai_api_key, timeout=8.0)
        response = client.chat.completions.create(
            model=settings.openai_model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
            max_tokens=150,
        )
        content = response.choices[0].message.content if response.choices else None
        if not content:
            raise ValueError("empty LLM response")
        return _coerce_insights(_extract_json(content))
    except (APITimeoutError, APIConnectionError, OpenAIError, ValueError, json.JSONDecodeError) as exc:
        logger.warning("LLM call failed; falling back to mock reasoning: %s", exc)
        return _mock_response(metrics, decision, context)

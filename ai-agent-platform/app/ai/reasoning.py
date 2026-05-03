import json
from typing import Any

from app.ai.llm_client import structured_completion


def generate_reasoning(metrics: dict[str, Any], decision: str, context: dict[str, Any]) -> dict[str, str]:
    prompt = f"""You are an enterprise decision system.

Given:
{json.dumps({"metrics": metrics, "context": context}, sort_keys=True, default=str)}
Decision: {decision}

Return ONLY JSON:

{{
  "summary": "...",
  "risk": "...",
  "reason": "...",
  "recommendation": "..."
}}

Be concise."""
    return structured_completion(prompt, metrics, decision, context)

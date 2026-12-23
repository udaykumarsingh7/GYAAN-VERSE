import json
from typing import Any

from flask import current_app

from app.extensions import ApiError

try:
    from groq import Groq
except ImportError:  # pragma: no cover
    Groq = None  # type: ignore[assignment,misc]


def _get_groq_client() -> Any:
    override = current_app.config.get("GROQ_CLIENT")
    if override is not None:
        return override

    api_key = (current_app.config.get("GROQ_API_KEY") or "").strip()
    if not api_key:
        raise ApiError(
            503,
            "GROQ_NOT_CONFIGURED",
            "GROQ_API_KEY is not configured on the server.",
        )
    if Groq is None:
        raise ApiError(503, "GROQ_NOT_INSTALLED", "groq Python SDK is not installed.")
    return Groq(api_key=api_key)


def generate_json_completion(
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.2,
    max_tokens: int = 2048,
) -> dict[str, Any]:
    """Call Groq chat completions with JSON mode and retry once on malformed JSON."""
    client = _get_groq_client()
    model = current_app.config.get("GROQ_MODEL", "openai/gpt-oss-120b")

    last_error: Exception | None = None
    for _attempt in range(2):
        try:
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=temperature,
                max_tokens=max_tokens,
                response_format={"type": "json_object"},
            )
            raw = (response.choices[0].message.content or "").strip()
            return json.loads(raw)
        except json.JSONDecodeError as exc:
            last_error = exc
            continue
        except ApiError:
            raise
        except Exception as exc:
            raise ApiError(
                502,
                "AI_PROVIDER_ERROR",
                f"AI generation failed: {exc}",
            ) from exc

    raise ApiError(
        502,
        "AI_INVALID_OUTPUT",
        "The AI returned an unreadable response. Please try again.",
    ) from last_error

"""LLM calling logic — parallel async calls via LiteLLM."""

import asyncio
import logging
import os
import re
import time
import litellm

# Silence litellm's verbose logging.
litellm.suppress_debug_info = True
logger = logging.getLogger("modelmux")

# Map model-id prefixes to the env var they need.
_KEY_MAP = {
    "gemini/": "GEMINI_API_KEY",
    "nvidia_nim/": "NVIDIA_NIM_API_KEY",
    "openrouter/": "OPENROUTER_API_KEY",
    "gpt-": "OPENAI_API_KEY",
    "anthropic/": "ANTHROPIC_API_KEY",
}

# Status codes that should NOT be retried.
_NO_RETRY_CODES = {401, 404, 410}


def _required_key(model_id: str) -> str | None:
    """Return the env-var name this model needs, or None if unknown."""
    for prefix, key in _KEY_MAP.items():
        if model_id.startswith(prefix):
            return key
    return None


def clean_keys():
    """Strip whitespace and surrounding quotes from all known API keys."""
    for key_name in _KEY_MAP.values():
        val = os.environ.get(key_name)
        if val:
            os.environ[key_name] = val.strip().strip("'\"")


def check_key(model_id: str) -> bool:
    """Return True if the required API key is present."""
    key_name = _required_key(model_id)
    if key_name is None:
        return True  # unknown prefix — let litellm try
    return bool(os.environ.get(key_name))


def _mask_keys(text: str) -> str:
    """Replace any API key values in text with ***."""
    for key_name in _KEY_MAP.values():
        val = os.environ.get(key_name)
        if val and len(val) > 8:
            text = text.replace(val, "***")
    return text


def _friendly_error(e: Exception) -> str:
    """Return a short, readable error message based on status code."""
    status = getattr(e, "status_code", None)
    if status == 401:
        return "Invalid API key. Check your .env"
    if status in (404, 410):
        return "Model retired or renamed. Update models.py"
    if status == 429:
        return "Rate limit reached. Try again in a minute"
    if status == 503:
        return "Provider is busy. Try again shortly"
    # Fallback: first 150 chars.
    return str(e)[:150]


async def _call_model(model_id: str, prompt: str, timeout: float = 90.0) -> dict:
    """Call one model with retries and timeout. Returns {model, answer|error, time}."""
    if not check_key(model_id):
        key_name = _required_key(model_id)
        return {"model": model_id, "error": f"API key missing: {key_name}", "time": 0}

    start = time.time()
    last_err = None
    max_attempts = 3  # initial + 2 retries

    for attempt in range(max_attempts):
        try:
            resp = await asyncio.wait_for(
                litellm.acompletion(
                    model=model_id,
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=1024,
                ),
                timeout=timeout,
            )
            elapsed = round(time.time() - start, 2)
            # Some reasoning models put text in reasoning_content instead of content.
            msg = resp.choices[0].message
            answer = msg.content or getattr(msg, "reasoning_content", None) or "Empty response from model"
            return {"model": model_id, "answer": answer, "time": elapsed}

        except asyncio.TimeoutError:
            last_err_msg = "Timed out after 90s"
            logger.warning("[%s] attempt %d: timeout", model_id, attempt + 1)
            if attempt < max_attempts - 1:
                await asyncio.sleep(3)
                continue
            return {"model": model_id, "error": last_err_msg, "time": round(time.time() - start, 2)}

        except Exception as e:
            last_err = e
            status = getattr(e, "status_code", None)
            logger.warning("[%s] attempt %d: %s", model_id, attempt + 1, _mask_keys(str(e)))
            # Don't retry on auth/not-found errors.
            if status in _NO_RETRY_CODES:
                break
            # Retry on 429, 503, or unknown errors.
            if attempt < max_attempts - 1:
                await asyncio.sleep(3)
                continue
            break

    elapsed = round(time.time() - start, 2)
    return {"model": model_id, "error": _friendly_error(last_err), "time": elapsed}


async def run_models(prompt: str, model_ids: list[str]) -> list[dict]:
    """Run all selected models in parallel. Returns list of result dicts."""
    tasks = [_call_model(mid, prompt) for mid in model_ids]
    return await asyncio.gather(*tasks)


async def combine_answers(prompt: str, results: list[dict], judge_model: str) -> dict:
    """Ask the judge model to merge the best parts of all answers."""
    from models import MODELS

    # Only include successful, non-empty answers.
    parts = []
    for r in results:
        ans = r.get("answer", "")
        if ans and ans != "Empty response from model":
            parts.append(f"---\n{ans}")
    if not parts:
        return {"error": "No successful answers to combine."}

    judge_prompt = (
        "You are given several AI answers to the same question. Write ONE "
        "clear final answer combining the best parts. Output only the final "
        "answer. No headings, no markdown symbols like ***, and no "
        "'Sources' or 'Contributions' section. Do not mention the models.\n\n"
        f"Question: {prompt}\n\n"
        "Answers:\n" + "\n".join(parts)
    )

    # Try judge model, then fall back to other free models.
    candidates = [judge_model] + [m["id"] for m in MODELS if m["free"] and m["id"] != judge_model]
    for model in candidates:
        if not check_key(model):
            continue
        result = await _call_model(model, judge_prompt, timeout=90.0)
        if "answer" in result:
            return result
        logger.warning("Judge %s failed, trying next fallback", model)

    return {"error": "All judge models failed."}

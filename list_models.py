"""Helper: list available model IDs from NVIDIA NIM and OpenRouter free tier."""

import os
import requests
from dotenv import load_dotenv

load_dotenv(override=True)


def _clean(val: str) -> str:
    """Strip whitespace and surrounding quotes."""
    return val.strip().strip("'\"") if val else ""


def list_nvidia_models():
    """Print all model IDs from NVIDIA NIM API."""
    key = _clean(os.environ.get("NVIDIA_NIM_API_KEY", ""))
    if not key:
        print("[NVIDIA] NVIDIA_NIM_API_KEY not set, skipping.")
        return
    print(f"[NVIDIA] Using key: {key[:6]}...{key[-4:]}")
    try:
        resp = requests.get(
            "https://integrate.api.nvidia.com/v1/models",
            headers={"Authorization": f"Bearer {key}"},
            timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()
        ids = sorted(m["id"] for m in data.get("data", []))
        print(f"[NVIDIA] {len(ids)} models found:")
        for mid in ids:
            print(f"  nvidia_nim/{mid}")
    except Exception as e:
        print(f"[NVIDIA] Error: {e}")


def list_openrouter_free():
    """Print all free model IDs from OpenRouter."""
    print("[OpenRouter] Fetching free models...")
    try:
        resp = requests.get("https://openrouter.ai/api/v1/models", timeout=15)
        resp.raise_for_status()
        data = resp.json()
        free = sorted(
            m["id"] for m in data.get("data", [])
            if m["id"].endswith(":free")
        )
        print(f"[OpenRouter] {len(free)} free models found:")
        for mid in free:
            print(f"  openrouter/{mid}")
    except Exception as e:
        print(f"[OpenRouter] Error: {e}")


if __name__ == "__main__":
    list_nvidia_models()
    print()
    list_openrouter_free()

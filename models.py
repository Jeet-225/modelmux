"""
Model registry for ModelMux.
Each entry: {"id": "<litellm model string>", "name": "<display name>", "free": bool}

Free model names change often — verify them with list_models.py.

To add paid models later, just append to MODELS, e.g.:
  {"id": "gpt-4o", "name": "GPT-4o", "free": False},
  {"id": "anthropic/claude-sonnet-4-20250514", "name": "Claude Sonnet", "free": False},
and set OPENAI_API_KEY / ANTHROPIC_API_KEY in your .env.
"""

MODELS = [
    # --- Gemini (free) ---
    {"id": "gemini/gemini-3.8-flash", "name": "Gemini 3.8 Flash", "free": True},

    # --- OpenRouter free ---
    {"id": "openrouter/nvidia/nemotron-3.5-super-vl:free", "name": "Nemotron 3.5 Super VL (OpenRouter)", "free": True},
    {"id": "openrouter/openrouter/free", "name": "OpenRouter Free Router", "free": True},
    {"id": "openrouter/nvidia/nemotron-3.5-lightning:free", "name": "Nemotron 3.5 Lightning (OpenRouter)", "free": True},
]

# Default judge model for "combine answers" feature.
JUDGE_MODEL = "openrouter/openrouter/free"

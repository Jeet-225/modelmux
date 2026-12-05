# ModelMux

One prompt, every model, side by side. A lightweight Flask + LiteLLM web app for querying multiple LLMs in parallel, comparing responses and latency, and optionally merging the best parts into a single answer.

## Features

- **Parallel model calls:** Queries all selected models concurrently via `litellm.acompletion` with a 90s per-request timeout and automatic retries (excluding `401`, `404`, and `410`).
- **Combine answers:** Optional judge pass (`JUDGE_MODEL`) synthesizes all successful responses into one final answer, falling back across configured free models if needed.
- **Response stats & markdown:** Renders model replies as sanitized Markdown (`marked` + `DOMPurify`), displays word count and latency (`<words> words · <elapsed>s`), marks the fastest successful model, and includes one-click copy buttons.
- **API key status checks:** `/models` verifies required environment variables and shows live availability dots and `key missing` badges on model pills.
- **Keyboard & example shortcuts:** Clickable starter prompts in the empty state, `Enter` to send, and `Shift+Enter` for a new line.

## Project Structure

```text
modelmux/
├── app.py              # Flask routes (/, /ask, /models)
├── llm.py              # Async LiteLLM calls, retries, key checks, judge synthesis
├── models.py           # Model registry (MODELS) and JUDGE_MODEL
├── list_models.py      # Helper to list NVIDIA NIM and OpenRouter :free model IDs
├── requirements.txt    # flask, litellm, python-dotenv, requests
├── .env.example        # Environment variable template
├── templates/
│   └── index.html      # Main page template
└── static/
    ├── style.css       # Flat dark dev-tool UI styles
    └── script.js       # Frontend model loading, requests, and markdown rendering
```

## Setup

1. Create your `.env` file from the example and fill in your API keys:

   ```bash
   cp .env.example .env
   ```

   Supported environment variables (mapped by model prefix in `llm.py`):
   - `GEMINI_API_KEY` (`gemini/...`)
   - `OPENROUTER_API_KEY` (`openrouter/...`)
   - `NVIDIA_NIM_API_KEY` (`nvidia_nim/...`)
   - `OPENAI_API_KEY` (`gpt-...`)
   - `ANTHROPIC_API_KEY` (`anthropic/...`)

2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Start the server:

   ```bash
   python app.py
   ```

4. Open **http://localhost:5000**.

## Managing Models

Default models in `models.py`:
- `gemini/gemini-3.8-flash` — Gemini 3.8 Flash
- `openrouter/nvidia/nemotron-3.5-super-vl:free` — Nemotron 3.5 Super VL (OpenRouter)
- `openrouter/openrouter/free` — OpenRouter Free Router (also default `JUDGE_MODEL`)
- `openrouter/nvidia/nemotron-3.5-lightning:free` — Nemotron 3.5 Lightning (OpenRouter)

To discover current NVIDIA NIM and OpenRouter free-tier model IDs:

```bash
python list_models.py
```

Add or update entries in `models.py` using `{"id": "<litellm-model-id>", "name": "<display-name>", "free": bool}`. For paid models, set `"free": False` and add the matching provider key to `.env`.

> **Note:** `.env` is listed in `.gitignore`. Never commit your API keys.

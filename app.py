"""ModelMux — Flask app entry point."""

import asyncio
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv

load_dotenv(override=True)  # reads .env (never hardcodes keys)

from models import MODELS, JUDGE_MODEL
import llm

# Clean whitespace/quotes from API keys after loading .env.
llm.clean_keys()

app = Flask(__name__)


@app.route("/")
def index():
    """Serve the main page with model list."""
    return render_template("index.html", models=MODELS)


@app.route("/ask", methods=["POST"])
def ask():
    """Run selected models in parallel, optionally combine answers."""
    data = request.get_json()
    prompt = data.get("prompt", "").strip()
    selected = data.get("models", [])
    combine = data.get("combine", False)

    if not prompt:
        return jsonify({"error": "Prompt is empty."}), 400
    if not selected:
        return jsonify({"error": "No models selected."}), 400

    # Run all models in parallel.
    results = asyncio.run(llm.run_models(prompt, selected))

    response = {"results": results}

    # Optionally combine answers with judge model.
    if combine:
        combined = asyncio.run(llm.combine_answers(prompt, results, JUDGE_MODEL))
        response["combined"] = combined

    return jsonify(response)


@app.route("/models")
def get_models():
    """Return the model list with key-availability status."""
    out = []
    for m in MODELS:
        out.append({**m, "key_ok": llm.check_key(m["id"])})
    return jsonify(out)


if __name__ == "__main__":
    app.run(debug=True, port=5000)

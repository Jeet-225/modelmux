import asyncio, os
from dotenv import load_dotenv
load_dotenv(override=True)
import llm
llm.clean_keys()
from models import MODELS, JUDGE_MODEL

print("=== Models ===")
for m in MODELS:
    key_ok = llm.check_key(m["id"])
    print(f"  {m['id']} -> {m['name']} (key_ok={key_ok})")

print(f"\nJudge: {JUDGE_MODEL}")
print(f"Total models: {len(MODELS)}")

ids = [m["id"] for m in MODELS]
assert "nvidia_nim/nvidia/nemotron-3-nano-30b-a3b" not in ids, "Nano model should be removed!"
print("Nano model correctly removed.")

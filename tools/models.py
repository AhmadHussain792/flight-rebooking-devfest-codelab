"""Pick working Gemini models for this project, or test one. Used by setup.sh and check.sh.

    uv run python -m tools.models pick     # prints SMALL_MODEL=... and STRONG_MODEL=...
    uv run python -m tools.models ping     # one tiny call with SMALL_MODEL from .env
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env", override=False)

# Newest first. setup.sh keeps the first one that answers in this project.
SMALL_CANDIDATES = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-2.5-flash-lite"]
STRONG_CANDIDATES = ["gemini-3.5-flash", "gemini-3-flash", "gemini-2.5-flash"]


def ping(model: str) -> str | None:
    """Return None if the model answers, else a short error."""
    from google import genai
    from google.genai import types

    try:
        client = genai.Client()
        r = client.models.generate_content(
            model=model, contents="Reply with the word ready.",
            config=types.GenerateContentConfig(max_output_tokens=16, temperature=0))
        return None if r.candidates else "no answer"
    except Exception as e:  # report, don't crash the setup script
        return f"{type(e).__name__}: {str(e).splitlines()[0][:160]}"


def first_working(candidates: list[str], preferred: str | None) -> tuple[str | None, list[str]]:
    errors = []
    for m in ([preferred] if preferred else []) + [c for c in candidates if c != preferred]:
        err = ping(m)
        if err is None:
            return m, errors
        errors.append(f"{m}: {err}")
    return None, errors


def main(argv: list[str]) -> int:
    cmd = argv[1] if len(argv) > 1 else "ping"
    if cmd == "pick":
        ok = True
        for key, cands in (("SMALL_MODEL", SMALL_CANDIDATES), ("STRONG_MODEL", STRONG_CANDIDATES)):
            model, errors = first_working(cands, os.environ.get(key))
            for e in errors:
                print(f"# not available: {e}", file=sys.stderr)
            if model:
                print(f"{key}={model}")
            else:
                ok = False
        return 0 if ok else 1
    model = argv[2] if len(argv) > 2 else os.environ.get("SMALL_MODEL", SMALL_CANDIDATES[0])
    err = ping(model)
    print(f"{model}: {'ok' if err is None else err}")
    return 0 if err is None else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))

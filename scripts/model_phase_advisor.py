#!/usr/bin/env python3
"""Advise on Neon <-> Hydrogen model switches at `learn` lesson phase boundaries.

Reads Antigravity hook JSON on stdin. Exits immediately with `{}` when:
- No `learn` lesson is linked to this session, OR
- The session is already using Orchestrator (automatic Neon + Hydrogen routing), OR
- The active model already fits the current lesson phase, OR
- This exact (session, phase, model) tip was already shown.
"""
import json
import os
from pathlib import Path
import re
import sys
import tempfile

HOME = Path(os.path.expanduser("~"))
SESSION_DIRS = [
    HOME / ".learn" / "sessions",
    HOME / ".claude" / "learn" / "sessions",
]
CACHE_PATH = Path(tempfile.gettempdir()) / "course-prep-advisor-state.json"

HEAVY_PHASES = {"objective", "probe", "plan", "exit"}
LIGHT_PHASES = {"teach"}


def find_linked_note(conversation_id: str) -> Path | None:
    if not conversation_id:
        return None
    for d in SESSION_DIRS:
        p = d / f"{conversation_id}.json"
        if p.exists():
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                note = data.get("note")
                if note and Path(note).exists():
                    return Path(note)
            except Exception:
                continue
    return None


def read_phase(note_path: Path) -> str | None:
    try:
        head = note_path.read_text(encoding="utf-8", errors="ignore")[:2048]
    except Exception:
        return None
    m = re.match(r"^---\s*\n(.*?)\n---", head, re.S)
    if not m:
        return None
    pm = re.search(r"^phase:\s*([a-zA-Z0-9_-]+)", m.group(1), re.M)
    return pm.group(1).lower() if pm else None


def classify_model(model_name: str) -> str:
    m = (model_name or "").lower()
    if not m or m == "auto" or "orchestrator" in m:
        return "auto"
    if re.search(r"\b(hydrogen|flash|haiku|mini|lite)\b", m):
        return "light"
    if re.search(r"\b(neon|carbon|argon|opus|pro)\b", m):
        return "heavy"
    return "unknown"


def already_notified(key: str) -> bool:
    try:
        cache = json.loads(CACHE_PATH.read_text(encoding="utf-8")) if CACHE_PATH.exists() else {}
    except Exception:
        cache = {}
    if cache.get(key):
        return True
    # Keep cache bounded
    if len(cache) > 100:
        cache = dict(list(cache.items())[-50:])
    cache[key] = True
    try:
        CACHE_PATH.write_text(json.dumps(cache), encoding="utf-8")
    except Exception:
        pass
    return False


def main() -> int:
    try:
        payload = json.loads(sys.stdin.read() or "{}")
    except Exception:
        print("{}")
        return 0

    cid = payload.get("conversationId") or ""
    model_name = payload.get("modelName") or ""
    tier = classify_model(model_name)

    if tier in ("auto", "unknown"):
        print("{}")
        return 0

    note = find_linked_note(cid)
    if not note:
        print("{}")
        return 0

    phase = read_phase(note)
    if not phase:
        print("{}")
        return 0

    tip = None
    if phase in LIGHT_PHASES and tier == "heavy":
        tip = (
            f"> **Model tip (`phase: {phase}`):** Your dependency map is locked in. "
            "Switch via `/model` to **Gemini 4 Hydrogen (Medium)** to save quota during steady "
            "node-by-node tutoring—or pick **Orchestrator (Neon)** for automatic Neon + Hydrogen routing."
        )
    elif phase in HEAVY_PHASES and tier == "light":
        tip = (
            f"> **Model tip (`phase: {phase}`):** This phase involves probing, dependency planning, "
            "or exit verification. Consider `/model` → **Gemini 4 Neon (High)** or **Orchestrator (Neon)** "
            "for sharper reasoning."
        )

    if not tip:
        print("{}")
        return 0

    dedup_key = f"{cid}:{phase}:{tier}"
    if already_notified(dedup_key):
        print("{}")
        return 0

    print(
        json.dumps(
            {
                "injectSteps": [
                    {
                        "systemMessage": {
                            "systemMessage": "",
                            "metadata": {"user_markdown": tip},
                        }
                    }
                ]
            }
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())

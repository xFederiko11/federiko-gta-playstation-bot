"""Read the editorial consumer's durable Buffer hold without network calls."""
import json
from datetime import datetime
from pathlib import Path

LEDGER = Path(".state/editorial-buffer-slots-v1.json")


def local_buffer_ready(now, ledger=LEDGER):
    """No hold means ready; unreadable or ambiguous state must not permit I/O."""
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("Buffer hold check requires a timezone-aware time")
    try:
        try:
            state = json.loads(ledger.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return True, "no_buffer_slot_ledger"
        if not isinstance(state, dict) or state.get("schema") != "editorial-buffer-slots-v1":
            return False, "buffer_hold_unreadable"
        if "buffer_resume_utc" not in state:
            return True, "no_buffer_rate_limit_hold"
        resume = datetime.fromisoformat(state["buffer_resume_utc"])
        if resume.tzinfo is None or resume.utcoffset() is None:
            return False, "buffer_hold_unreadable"
        return (False, "buffer_rate_limit_hold") if now < resume else (True, "buffer_hold_elapsed")
    except (OSError, ValueError, TypeError):
        return False, "buffer_hold_unreadable"

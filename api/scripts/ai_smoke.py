"""One tiny real call to check the Anthropic key and model (about 30 tokens, well under a cent).

    python scripts/ai_smoke.py

Reads STIP_ANTHROPIC_API_KEY (or ANTHROPIC_API_KEY) and STIP_DRAFT_MODEL. Prints ok and the token counts, or the
error type. Never prints the key. Not a draft: no request text, nothing stored.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from stip.config import get_settings  # noqa: E402


def main() -> int:
    import anthropic

    s = get_settings()
    if not s.anthropic_api_key:
        print("no key: set STIP_ANTHROPIC_API_KEY")
        return 2
    client = anthropic.Anthropic(api_key=s.anthropic_api_key, max_retries=0, timeout=60)
    try:
        r = client.messages.create(model=s.draft_model, max_tokens=16, output_config={"effort": "low"},
                                   messages=[{"role": "user", "content": "Reply with the word ok."}])
    except anthropic.APIStatusError as e:
        msg = getattr(e, "body", {}) or {}
        detail = (msg.get("error") or {}).get("message", "") if isinstance(msg, dict) else ""
        print(f"failed: {e.status_code} {type(e).__name__} {detail[:120]}")
        return 1
    print(f"ok: model={r.model} stop={r.stop_reason} in={r.usage.input_tokens} out={r.usage.output_tokens}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

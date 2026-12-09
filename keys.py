"""Load the API key without ever printing it.

Order: environment variable ANTHROPIC_API_KEY, then Streamlit secrets
(.streamlit/secrets.toml, which is git-ignored).
"""
import os
import re
from pathlib import Path


def api_key() -> str | None:
    if os.environ.get("ANTHROPIC_API_KEY"):
        return os.environ["ANTHROPIC_API_KEY"]
    p = Path(__file__).parent / ".streamlit" / "secrets.toml"
    if p.exists():
        m = re.search(r'^\s*ANTHROPIC_API_KEY\s*=\s*"([^"]+)"', p.read_text(encoding="utf-8-sig"), re.M)
        if m:
            return m.group(1)
    return None

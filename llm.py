"""Optional LLM client (standard library only). Reads ANTHROPIC_API_KEY or OPENAI_API_KEY from the
environment or a local .env file. Returns None on any failure so callers fall back safely.
The LLM is only ever used to read text; it never sets a price."""
import json
import os
import urllib.request
from pathlib import Path

TIMEOUT = 8


def _load_env():
    env = Path(__file__).resolve().parent / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"'))


_load_env()


def available():
    return bool(os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("OPENAI_API_KEY"))


def complete(system, user, max_tokens=300):
    try:
        if os.environ.get("ANTHROPIC_API_KEY"):
            req = urllib.request.Request(
                "https://api.anthropic.com/v1/messages",
                data=json.dumps({"model": os.environ.get("COUNTERFOIL_MODEL", "claude-haiku-5-5"),
                                 "max_tokens": max_tokens, "system": system,
                                 "messages": [{"role": "user", "content": user}]}).encode(),
                headers={"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01",
                         "content-type": "application/json"})
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                return json.load(r)["content"][0]["text"]
        if os.environ.get("OPENAI_API_KEY"):
            req = urllib.request.Request(
                "https://api.openai.com/v1/chat/completions",
                data=json.dumps({"model": os.environ.get("COUNTERFOIL_MODEL", "gpt-4o-mini"),
                                 "max_tokens": max_tokens,
                                 "messages": [{"role": "system", "content": system},
                                              {"role": "user", "content": user}]}).encode(),
                headers={"authorization": f"Bearer {os.environ['OPENAI_API_KEY']}",
                         "content-type": "application/json"})
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                return json.load(r)["choices"][0]["message"]["content"]
    except Exception:
        return None
    return None


def complete_json(system, user, max_tokens=300):
    text = complete(system, user, max_tokens)
    if not text:
        return None
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        return json.loads(text[start:end + 1])
    except ValueError:
        return None

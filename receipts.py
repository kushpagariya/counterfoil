"""Per-round evidence log. Written to outputs/receipts/ only when COUNTERFOIL_RECEIPTS=1."""
import json
import os
from pathlib import Path

ENABLED = os.environ.get("COUNTERFOIL_RECEIPTS") == "1"
OUT = Path(__file__).resolve().parent / "outputs" / "receipts"


class Log:
    def __init__(self, nid):
        self.nid, self.rows = nid, []

    def add(self, rnd, kind, data):
        self.rows.append({"round": rnd, "kind": kind, "data": data})
        if not ENABLED:
            return
        try:
            name = "".join(c for c in str(self.nid) if c.isalnum() or c in "-_") or "neg"
            OUT.mkdir(parents=True, exist_ok=True)
            with open(OUT / f"{name}.jsonl", "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"round": rnd, "kind": kind, "data": data}, default=str) + "\n")
        except Exception:
            pass

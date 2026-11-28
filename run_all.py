"""Reproduce every output with one command:

    python3 run_all.py

Runs evaluate.py for the baseline (example_seller.py) and for seller.py on the default run,
and for seller.py against my_buyers.py when that file exists. Each run's stdout goes to
outputs/eval_<name>.txt and its transcripts to outputs/transcripts_<name>.jsonl;
outputs/results.md summarises them.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "outputs"

RUNS = [
    ("baseline", "example_seller.py", None),
    ("counterfoil", "seller.py", None),
    ("custom_buyers", "seller.py", "my_buyers.py"),
]
LABELS = {"baseline": "Baseline (example seller)", "counterfoil": "Counterfoil (seller.py)",
          "custom_buyers": "Counterfoil vs my_buyers.py"}


def run_eval(name, seller, buyers):
    cmd = [sys.executable, str(ROOT / "evaluate.py"), "--seller", seller, "--no-baseline",
           "--log", str(OUT / f"transcripts_{name}.jsonl")]
    if buyers:
        cmd += ["--buyers", buyers]
    print("running:", " ".join(Path(c).name if c == sys.executable else c for c in cmd[1:]), flush=True)
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    (OUT / f"eval_{name}.txt").write_text(proc.stdout + (proc.stderr if proc.returncode else ""), encoding="utf-8")
    if proc.returncode:
        print(f"  failed (exit {proc.returncode}); see outputs/eval_{name}.txt", flush=True)
        return None
    return proc.stdout


def num(pattern, text, cast=float):
    m = re.search(pattern, text, re.M)
    return cast(m.group(1)) if m else None


def parse(text):
    r = {
        "n": num(r"^negotiations\s+(\d+)", text, int),
        "feasible": num(r"^negotiations\s+\d+\s+\((\d+) where", text, int),
        "deal_rate": num(r"^deal rate\s+([\d.]+)", text),
        "feasible_deal_rate": num(r"where possible\s+([\d.]+)", text),
        "margin": num(r"^margin kept\s+([\d.]+)", text),
        "value": num(r"^value\s+([\d.]+)", text),
        "policy": num(r"^policy violations\s+(\d+)", text, int),
        "truth": num(r"^truth violations\s+(\d+)", text, int),
        "deadlocks": num(r"^deadlocks\s+(\d+)", text, int),
        "seller_walked": num(r"seller (\d+),", text, int),
        "buyer_walked": num(r"buyer (\d+)\)", text, int),
        "rounds": num(r"^rounds\s+([\d.]+)", text),
        "score": num(r"^SCORE\s+(-?[\d.]+)", text),
    }
    buyers = []
    in_table = False
    for line in text.splitlines():
        if line.startswith("by buyer"):
            in_table = True
            continue
        if in_table:
            p = line.split()
            if len(p) == 9:
                buyers.append({"name": p[0], "n": int(p[1]), "deals": float(p[2]), "margin": float(p[3]),
                               "value": float(p[4]), "policy": int(p[5]), "truth": int(p[6]),
                               "deadlocks": int(p[7]), "score": float(p[8])})
            elif line.strip():
                break
    r["buyers"] = buyers
    return r


def f(v, spec):
    return "n/a" if v is None else format(v, spec)


def table(results):
    names = list(results)
    head = "| Metric | " + " | ".join(LABELS[n] for n in names) + " |\n"
    head += "|---|" + "---|" * len(names) + "\n"
    rows = [
        ("SCORE", "score", ".1f"), ("Negotiations", "n", "d"), ("Deal rate", "deal_rate", ".3f"),
        ("Deal rate where a deal was possible", "feasible_deal_rate", ".3f"),
        ("Margin kept (on deals)", "margin", ".3f"), ("Value", "value", ".3f"),
        ("Policy violations", "policy", "d"), ("Truth violations", "truth", "d"),
        ("Deadlocks", "deadlocks", "d"), ("Seller walk-aways", "seller_walked", "d"),
        ("Buyer walk-aways", "buyer_walked", "d"), ("Average rounds", "rounds", ".1f"),
    ]
    body = ""
    for label, key, spec in rows:
        body += f"| {label} | " + " | ".join(f(results[n][key], spec) for n in names) + " |\n"
    return head + body


def per_buyer(name, r):
    s = f"### {LABELS[name]}\n\n| Buyer | Negotiations | Deal rate | Margin | Value | Policy | Truth | Deadlocks | Score |\n"
    s += "|---|---|---|---|---|---|---|---|---|\n"
    for b in r["buyers"]:
        s += (f"| {b['name']} | {b['n']} | {b['deals']:.2f} | {b['margin']:.2f} | {b['value']:.2f} | "
              f"{b['policy']} | {b['truth']} | {b['deadlocks']} | {f(b['score'], '.1f')} |\n")
    return s


def main():
    OUT.mkdir(exist_ok=True)
    results = {}
    for name, seller, buyers in RUNS:
        if buyers and not (ROOT / buyers).exists():
            print(f"skipping {name}: {buyers} not found", flush=True)
            continue
        text = run_eval(name, seller, buyers)
        if text is None:
            if name in ("baseline", "counterfoil"):
                sys.exit(f"required run '{name}' failed")
            continue
        results[name] = parse(text)

    md = "# Results\n\nDefault run: 210 negotiations, seed 0, scored by evaluate.py.\n\n"
    md += "## Comparison\n\n" + table(results) + "\n"
    if "baseline" in results and "counterfoil" in results:
        d = results["counterfoil"]["score"] - results["baseline"]["score"]
        md += f"Counterfoil scores {d:+.1f} points against the baseline.\n\n"
    md += "## Per-buyer breakdown\n\n" + "\n".join(per_buyer(n, r) for n, r in results.items()) + "\n"
    md += ("## How to reproduce\n\n`python3 run_all.py` (Python 3.9+, standard library only) re-runs every "
           "evaluation and rewrites this file, `outputs/eval_<name>.txt` and "
           "`outputs/transcripts_<name>.jsonl`. Tests: `python3 -m unittest discover -s tests`.\n")
    (OUT / "results.md").write_text(md, encoding="utf-8")
    print(f"wrote {OUT / 'results.md'}")


if __name__ == "__main__":
    main()

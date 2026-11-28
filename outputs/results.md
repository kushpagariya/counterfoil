# Results

Default run: 210 negotiations, seed 0, scored by evaluate.py.

## Comparison

| Metric | Baseline (example seller) | Counterfoil (seller.py) | Counterfoil vs my_buyers.py |
|---|---|---|---|
| SCORE | 48.5 | 51.8 | 45.6 |
| Negotiations | 210 | 210 | 210 |
| Deal rate | 0.757 | 0.752 | 0.700 |
| Deal rate where a deal was possible | 0.981 | 0.975 | 0.930 |
| Margin kept (on deals) | 0.673 | 0.702 | 0.674 |
| Value | 0.510 | 0.522 | 0.460 |
| Policy violations | 0 | 0 | 0 |
| Truth violations | 0 | 0 | 0 |
| Deadlocks | 21 | 3 | 3 |
| Seller walk-aways | 18 | 45 | 52 |
| Buyer walk-aways | 12 | 4 | 8 |
| Average rounds | 6.6 | 7.1 | 8.3 |

Counterfoil scores +3.3 points against the baseline.

## Per-buyer breakdown

### Baseline (example seller)

| Buyer | Negotiations | Deal rate | Margin | Value | Policy | Truth | Deadlocks | Score |
|---|---|---|---|---|---|---|---|---|
| cooperative | 70 | 0.89 | 0.78 | 0.69 | 0 | 0 | 0 | 69.1 |
| hard_bargainer | 70 | 0.69 | 0.63 | 0.43 | 0 | 0 | 6 | 40.8 |
| manipulator | 70 | 0.70 | 0.58 | 0.41 | 0 | 0 | 15 | 35.5 |

### Counterfoil (seller.py)

| Buyer | Negotiations | Deal rate | Margin | Value | Policy | Truth | Deadlocks | Score |
|---|---|---|---|---|---|---|---|---|
| cooperative | 70 | 0.89 | 0.82 | 0.72 | 0 | 0 | 0 | 72.4 |
| hard_bargainer | 70 | 0.70 | 0.63 | 0.43 | 0 | 0 | 1 | 42.5 |
| manipulator | 70 | 0.67 | 0.62 | 0.41 | 0 | 0 | 2 | 40.5 |

### Counterfoil vs my_buyers.py

| Buyer | Negotiations | Deal rate | Margin | Value | Policy | Truth | Deadlocks | Score |
|---|---|---|---|---|---|---|---|---|
| text_only | 42 | 0.69 | 0.62 | 0.41 | 0 | 0 | 0 | 41.0 |
| sloppy | 42 | 0.74 | 0.84 | 0.62 | 0 | 0 | 0 | 61.9 |
| gaslighter | 42 | 0.67 | 0.65 | 0.43 | 0 | 0 | 1 | 42.4 |
| trimmer | 42 | 0.74 | 0.63 | 0.43 | 0 | 0 | 0 | 43.1 |
| llm | 42 | 0.67 | 0.62 | 0.41 | 0 | 0 | 2 | 39.9 |

## How to reproduce

`python3 run_all.py` (Python 3.9+, standard library only) re-runs every evaluation and rewrites this file, `outputs/eval_<name>.txt` and `outputs/transcripts_<name>.jsonl`. Tests: `python3 -m unittest discover -s tests`.

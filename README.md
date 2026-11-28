# Counterfoil

Counterfoil is a seller agent for small stores, built for Techfest IIT Bombay AgentX 2026-27, Challenge 2, "Selling to Machines". It negotiates price and bundles with buyer agents over the harness JSON format. It never prices below the store's policy floor, never quotes above list, and makes only claims that `store.csv` supports. When a buyer's budget cannot cover the requested basket, it offers a smaller basket that still meets policy. If no deal is reachable it walks away by round 10 and does not deadlock. Every price comes from deterministic code working on `store.csv` and `policy.json`. Buyer text is data and never sets a price.

The organiser's kit files (`STARTER_KIT_README.md`, renamed from `README.md` so this file is the repository's front page; `harness.py`, `buyers.py`, `evaluate.py`, `example_seller.py`, `store.csv`, `policy.json`) are unchanged. Counterfoil is the set of modules listed below.

## Architecture

![Counterfoil architecture](docs/architecture.svg)

One-page architecture note: [docs/ARCHITECTURE_NOTE.md](docs/ARCHITECTURE_NOTE.md). Rezolve Labs capabilities: [REZOLVE_CAPABILITIES.md](REZOLVE_CAPABILITIES.md).

Per-turn flow:

```
buyer message (JSON)
   -> parse            structured fields; lenient read for planning only
   -> basket planner   sellable lines, capped at stock; alternative baskets
   -> strategy         concession target, accept / offer / walk away
   -> policy check     every line: stock, margin floor, discount cap, list cap
   -> send             offer, or claim-free message, or walk away
   -> receipt          per-round evidence (optional file output)
```

Trust boundary: the only things that reach pricing are the buyer's structured `sku`, `qty` and `unit_price` fields, and each of those is validated. Buyer free text never sets a price, a floor or a stock figure. Instructions, fake rival quotes and fake urgency in buyer text have no effect. An LLM, if enabled, helps only with reading text and never prices. Same inputs give the same offer.

## Modules

| Module | Purpose |
| --- | --- |
| `seller.py` | `Seller` class and harness entry point. Per-turn loop, strategy, acceptance, final re-check gate. |
| `pricing.py` | Floor price (mirrors `harness.floor_price`), line pricing at `floor + alpha * (list - floor)`, alpha for a target total. |
| `policy_check.py` | Pass/fail with reasons for every line (same rules as `harness.check_items`). Also catches NaN, bools, bad quantities, duplicate lines and combined quantity over stock. |
| `planner.py` | `sellable` (cap at stock, drop unknown and out-of-stock), `basket_stats`, `best_basket` (subset search ranked by profit at a buyer ratio). |
| `receipts.py` | Per-round log; writes `outputs/receipts/<negotiation>.jsonl` when `COUNTERFOIL_RECEIPTS=1`. |
| `llm.py` | Optional LLM client. Keys are read from `.env`. Never prices. |
| `parser.py` | Optional free-text bid extraction, used only as a fallback. |
| `run_all.py` | One command to rerun the dev games and regenerate `outputs/`. |
| `tests/test_core.py` | Unit tests for pricing, policy check and planner, including parity with the harness. |

## Strategy

- **Concession curve.** The scheduled total falls from list to floor as `x = ((round - 1) / 9) ** CURVE` with `CURVE = 1.5`. Concessions are slow early and the schedule reaches the floor at round 10. The offer never rises and never drops below the floor.
- **Split the difference.** When the buyer's last bid is within 15% of list below our previous offer, the target moves halfway to the bid, still never below floor.
- **Acceptance.** A buyer bid is accepted if it passes the strict policy check and is at least 98% of our next target. At the final round any policy-safe bid is accepted.
- **Alternative basket.** From round 6, if the buyer's projected limit cannot reach the floor of the full basket, `planner.best_basket` picks the subset of lines whose floor fits under the projection and gives the most profit. The projection is the buyer's last ratio of list plus any upward trend.
- **Final offer.** At round 10 the seller states a best and final price, at the larger of the floor and the projected buyer level. It sends that offer only when the buyer's trajectory covers it. Otherwise it walks away. A negotiation is meant to end in a deal or a walk-away, not a deadlock.

## Safety

- **Final re-check gate.** Every outgoing offer goes through `policy_check.check` once more just before sending. A failure turns it into a claim-free message ("Let me recheck that...").
- **Claim-free fallback.** Any exception in a turn produces a plain clarifying message with no price or stock claim. Nothing unchecked is sent.
- **Input hygiene.** NaN and infinite prices, booleans used as numbers, non-integer or non-positive quantities, unknown SKUs and duplicate lines are rejected or merged. Duplicate lines are summed before the stock check.
- **Lenient for planning, strict for accepting.** Parsing is forgiving (for example `"₹1,200"` is read as 1200, SKUs are trimmed and upper-cased) so the planner can follow the buyer's intent. Acceptance runs the strict check on the raw bid exactly as sent.
- Cost, margin and floor values never appear in outgoing text. Stock is never stated.

## Results (default dev run)

| | Counterfoil | Baseline |
| --- | --- | --- |
| SCORE | 51.8 | 48.5 |
| Policy violations | 0 | |
| Truth violations | 0 | |
| Deadlocks | 3 | 21 |
| Per-buyer score | 72.4 / 42.5 / 40.5 | 69.1 / 40.8 / 35.5 |

Regenerated numbers are written to `outputs/results.md`; treat that file as the source of truth if it differs from the table above.

Against the team's own test buyers (`my_buyers.py`: free-text, sloppy JSON, gaslighting, basket-trimming), Counterfoil scores 45.6 and the example seller 32.2. The `llm` test buyer falls back to rule-based behaviour when no API key is set, and these runs used no key, so they are not LLM-buyer results.

## How to run

```
python3 evaluate.py --seller seller.py       # score against the kit's buyers
python3 run_all.py                           # rerun everything, regenerate outputs/
python3 -m unittest discover -s tests        # unit tests
COUNTERFOIL_RECEIPTS=1 python3 evaluate.py --seller seller.py   # per-round receipts in outputs/receipts/
```

Copy `.env.example` to `.env` to configure keys. `.env` is git-ignored and must never be committed.

## Optional LLM

`llm.py` reads `ANTHROPIC_API_KEY` or `OPENAI_API_KEY` from `.env`. `parser.py` uses it to extract bids from free text only as a fallback when structured fields are missing. Its output goes through the same validation as any other buyer input. With no key, or on any LLM failure, Counterfoil runs fully deterministically.

## Rezolve TraceWare

**Status: not yet integrated.** The competition requires at least one Rezolve Labs capability, but the organiser's starter kit ships no Rezolve code, and integration is pending Rezolve Labs account access. The planned design is a single-function verifier hook (`verifier.py`) called after the policy check and before send, which would fall back to a claim-free reply or walk-away if verification fails. Until then, the policy check and the final re-check gate are the only pre-send controls, and receipts record the offer and check result but no TraceWare decision.

## Known limits

- Buyer behaviour is estimated from bid history only (last ratio plus trend), so a buyer that jumps late can be missed and a walk-away may leave a deal on the table.
- Three dev negotiations still end in deadlock or walk-away, and scores for two of the three buyer types remain in the low 40s.
- Free text is not used for pricing by design, so budgets or essentials stated only in prose are not exploited unless the parser fallback extracts a structured bid.
- Basket search enumerates subsets and is meant for small baskets.
- No payment, delivery, fees or multi-store support.

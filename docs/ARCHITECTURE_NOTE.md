# Counterfoil: Architecture Note

Techfest IIT Bombay AgentX 2026–27 · Challenge 2: Selling to Machines · Round 1

![Counterfoil architecture](architecture.svg)

## How a turn works

The buyer's message arrives from `harness.py`. Only its structured `sku`, `qty` and `unit_price` fields reach pricing, after validation. Free text never sets a price; an optional LLM may read it as a fallback. The planner caps lines at stock and, from round 6, picks the smaller basket whose floor fits the buyer's projected limit and earns the most profit. The strategy concedes from list towards the floor on a slow-then-faster curve, meets close bids halfway, and gives a best-and-final offer at round 10 or walks away. Every offer and accepted bid passes the policy check and a final re-check before sending; any failure becomes a claim-free message. Receipts log each round.

## Policy floor

Per line: floor = ceil(max(cost ÷ (1 − min_margin[category]), list × (1 − max_discount))), and never above list. It is the same rule `harness.floor_price` uses.

## Rezolve Labs capabilities

**TraceWare commerce claim verification: planned, not yet integrated.** It sits between the policy check and send (dashed box). It verifies each outgoing price and stock claim against recorded tool actions, and sends only on a pass; otherwise it sends a claim-free reply or walks away. Integration is pending Rezolve Labs account access. See [REZOLVE_CAPABILITIES.md](../REZOLVE_CAPABILITIES.md).

## Public dev results (210 negotiations, seed 0)

| | Score | Policy / truth violations | Deadlocks | Margin kept |
| --- | --- | --- | --- | --- |
| Counterfoil | 51.8 | 0 / 0 | 3 | 0.702 |
| Example seller (baseline) | 48.5 | 0 / 0 | 21 | 0.673 |

Against the team's own test buyers, Counterfoil scores 45.6 vs 32.2. All 43 unit tests pass. Reproduce with `python3 run_all.py`.

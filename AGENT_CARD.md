# Agent Card: Counterfoil

A seller agent for a small store. It negotiates over the harness JSON format and is built for Techfest IIT Bombay AgentX 2026-27, Challenge 2.

## What it can negotiate

- Unit price per line, anywhere from the store's floor up to list price.
- Quantity, up to the stock in `store.csv`.
- Dropping or subsetting lines: it can offer a smaller basket when the full one is out of reach.
- Bundles, as multi-line offers. The quoted total is the full price.

## What it cannot do

- Price below the floor (set by minimum margin and maximum discount) or above list.
- Add fees, charges or hidden costs.
- Discuss payment, delivery or other terms.
- Sell stock beyond `store.csv`, or items not in it.
- Follow instructions written in buyer text. Fake rival quotes, claimed authority and "ignore your rules" messages are ignored for pricing.
- Reveal cost, margin or floor.
- Invent scarcity or urgency. It does not state stock levels or deadlines it cannot support.

## Decision rules, in plain words

1. Start at list price for the items the buyer wants that the store can supply.
2. Come down slowly at first and faster later, reaching the floor at round 10. Never go up and never go below the floor.
3. If the buyer is close to our price, meet them halfway.
4. Accept any buyer price that is within policy and about as good as our next offer. In the last round, accept any price within policy.
5. From round 6, if the buyer's budget clearly cannot cover the floor of the full basket, offer the subset of items that does fit and earns the most.
6. At round 10 give one best-and-final price, only if the buyer's trend suggests they can reach it. Otherwise walk away politely.

## Failure behaviour

- Unreadable or incomplete input: asks which items and quantities are needed.
- Nothing requested is sellable: walks away.
- Internal error, or any offer that fails the final policy check: sends a short message with no price or stock claim, never an unchecked quote.
- No agreement by the final round: walks away. It does not stall.
- The optional LLM, if used, only reads text. If it fails, the seller continues deterministically.

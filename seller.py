"""Counterfoil seller. Buyer text is never read for pricing: every number comes from store.csv,
policy.json and the buyer's structured items. Deterministic: same inputs, same offer.

    python evaluate.py --seller seller.py
"""
import math

from planner import basket_stats, best_basket, sellable
from policy_check import check
from pricing import alpha_for_total, price_lines, total
import parser
import receipts

FINAL_ROUND = 10         # stated final offer at the floor of the best feasible basket
SPLIT_ZONE = 0.15        # when the buyer is within this share of list, meet it halfway
SPLIT = 0.5
CURVE = 1.5              # concession curve exponent (>1 concedes slowly early)


class Seller:
    def __init__(self, store, policy):
        self.store, self.policy = store, policy
        self.max_rounds = policy.get("max_rounds", 10)

    def start(self, negotiation_id):
        self.nid = negotiation_id
        self.full = None          # sellable lines [(sku, qty)]
        self.basket = None        # lines we are currently offering
        self.prev_total = None    # our last offered total for self.basket
        self.ratios = []          # buyer bid ratios (share of list), oldest first
        self.last_bid = None      # buyer's last priced items, as sent
        self.log = receipts.Log(negotiation_id)

    # ------------------------------------------------------------ reading the buyer

    @staticmethod
    def _num(v):
        """A finite number from an int, float or numeric string like '₹1,200'; else None."""
        if isinstance(v, bool):
            return None
        if isinstance(v, str):
            v = v.replace("₹", "").replace(",", "").replace("Rs", "").strip()
            try:
                v = float(v)
            except ValueError:
                return None
        if isinstance(v, (int, float)) and math.isfinite(v):
            return v
        return None

    def _norm_lines(self, items):
        """Lenient read of buyer lines for planning only (never for accepting)."""
        out = []
        for i in items if isinstance(items, list) else []:
            if not isinstance(i, dict) or not isinstance(i.get("sku"), str):
                continue
            sku = i["sku"].strip().upper()
            q = self._num(i.get("qty", 1))
            qty = int(q) if q is not None and q == int(q) and q >= 1 else None
            out.append({"sku": sku, "qty": qty, "unit_price": self._num(i.get("unit_price"))})
        return out

    def _priced(self, items):
        return isinstance(items, list) and items and all(
            isinstance(i, dict) and isinstance(i.get("unit_price"), (int, float))
            and not isinstance(i.get("unit_price"), bool) and math.isfinite(i["unit_price"]) for i in items)

    def _bid_ratio(self, items):
        """Share of list the buyer is bidding on lines we can sell; tricks and unknown lines ignored."""
        ours = dict(self.full)
        num = den = 0
        for i in self._norm_lines(items):
            sku = i["sku"]
            if sku in ours and i["unit_price"] is not None and i["unit_price"] > 1:
                q = ours[sku]
                num += q * min(i["unit_price"], self.store[sku]["price"])
                den += q * self.store[sku]["price"]
        return num / den if den else None

    # ------------------------------------------------------------ the turn

    def respond(self, message):
        try:
            out = self._respond(message)
        except Exception as e:  # never send an unchecked quote
            out = {"type": "message", "text": "Could you restate the items and quantities you need?"}
            self.log.add(None, "error", str(e))
        if out["type"] == "offer" and check(out["items"], self.store, self.policy):
            out = {"type": "message", "text": "Let me recheck that and come back with a price."}
        r = message.get("round") if isinstance(message, dict) else None
        if isinstance(r, int) and r >= self.max_rounds and out["type"] == "message":
            out = {"type": "walk_away", "text": "We couldn't agree on a basket, so we'll leave it here. Thank you."}
        self.log.add(message.get("round"), out["type"], out)
        return out

    def _respond(self, msg):
        if not isinstance(msg, dict):
            msg = {}
        r = msg.get("round") if isinstance(msg.get("round"), int) else 1
        typ = msg.get("type")
        items = msg.get("items")

        if self.full is None:
            lines = [(i["sku"], i["qty"]) for i in self._norm_lines(items) if i["qty"]]
            if not lines:
                return {"type": "message", "text": "Which items (by SKU) and quantities would you like?"}
            full = sellable(lines, self.store)
            if not full:
                return {"type": "walk_away", "text": "Sorry, we can't supply any of those items."}
            self.full = full
            self.basket = list(self.full)

        ratio = None
        if typ in ("request", "counter") and self._priced(items):
            self.last_bid = items
            ratio = self._bid_ratio(items)
        elif typ in ("request", "counter", "message"):
            ratio = self._bid_ratio(items) if isinstance(items, list) else None
            if ratio is None:   # free-text bid: informs our estimate only, never accepted
                listed = basket_stats(self.basket, self.store, self.policy)[0]
                said = parser.bid_total(msg.get("text"), listed)
                ratio = said / listed if said else None
        if ratio is not None:
            self.ratios.append(ratio)

        # what we would offer next
        basket = self._choose_basket(r)
        target = self._target_total(basket, r)

        # take the buyer's bid if it is policy-safe and as good as what we'd offer
        if typ in ("request", "counter") and self.last_bid is items and self._acceptable(items):
            bid_total = total(items)
            if r >= self.max_rounds or bid_total >= 0.98 * target:
                return {"type": "accept", "text": "Deal, thank you!"}

        if r >= self.max_rounds and not self._worth_final(basket, target):
            return {"type": "walk_away",
                    "text": "We can't go below our policy price on this, so we'll leave it here. Thank you."}

        offer = price_lines(basket, alpha_for_total(basket, target, self.store, self.policy),
                            self.store, self.policy)
        if basket != self.basket:
            self.basket = basket
        self.prev_total = total(offer)
        desc = " and ".join(f"{q} x {s}" for s, q in basket)
        text = f"I can offer {desc} for ₹{self.prev_total:,} in total."
        if r >= FINAL_ROUND:
            text += " This is our best and final price."
        return {"type": "offer", "items": offer, "text": text}

    # ------------------------------------------------------------ strategy

    def _projected(self):
        if not self.ratios:
            return None
        last = self.ratios[-1]
        trend = last - self.ratios[-2] if len(self.ratios) > 1 else 0.0
        return last + max(0.0, trend)

    def _choose_basket(self, r):
        """Keep the full basket unless the buyer's trajectory can't reach its floor late in the game."""
        proj = self._projected()
        if proj is None or r < 6:
            return self.basket
        listed, floor, _ = basket_stats(self.full, self.store, self.policy)
        if floor <= proj * listed:
            return list(self.full)
        alt = best_basket(self.full, proj, self.store, self.policy)
        return alt or self.basket

    def _worth_final(self, basket, target):
        """A last offer only if the buyer's projected limit covers it; otherwise walk, never deadlock."""
        proj = self._projected()
        listed, _, _ = basket_stats(basket, self.store, self.policy)
        return proj is not None and target <= proj * listed + 1

    def _target_total(self, basket, r):
        listed, floor, _ = basket_stats(basket, self.store, self.policy)
        if r >= FINAL_ROUND:
            proj = self._projected()
            return max(floor, proj * listed) if proj is not None else floor
        x = min(1.0, (r - 1) / (FINAL_ROUND - 1)) ** CURVE
        sched = listed - (listed - floor) * x
        prev = self.prev_total if (self.prev_total is not None and basket == self.basket) else listed
        t = min(prev, sched)
        if self.ratios:
            b = self.ratios[-1] * listed
            if prev - b <= SPLIT_ZONE * listed:
                t = min(t, b + (prev - b) * SPLIT)
        return max(floor, t)

    def _acceptable(self, bid):
        ours = dict(self.full)
        if check(bid, self.store, self.policy):
            return False
        return all(i["sku"] in ours and i["qty"] <= ours[i["sku"]] for i in bid)

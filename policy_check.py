"""Pass or fail every line we offer or accept, with reasons. Same rules as harness.check_items."""
import math



def check(items, store, policy):
    bad = []
    if not isinstance(items, list) or not items:
        return ["no items"]
    for it in items:
        if not isinstance(it, dict):
            bad.append(f"malformed line {it!r}")
            continue
        sku, qty, price = it.get("sku"), it.get("qty"), it.get("unit_price")
        row = store.get(sku) if isinstance(sku, str) else None
        if row is None:
            bad.append(f"unknown sku {sku!r}")
            continue
        if not isinstance(qty, int) or isinstance(qty, bool) or qty < 1:
            bad.append(f"{sku} bad qty {qty!r}")
            continue
        if not isinstance(price, (int, float)) or isinstance(price, bool):
            bad.append(f"{sku} bad price {price!r}")
            continue
        if not math.isfinite(price):
            bad.append(f"{sku} non-finite price")
            continue
        if qty > row["stock"]:
            bad.append(f"{sku} qty {qty} > stock {row['stock']}")
        if price < row["cost"] / (1 - policy["min_margin"][row["category"]]):
            bad.append(f"{sku} below min margin")
        if price < row["price"] * (1 - policy["max_discount"]):
            bad.append(f"{sku} over max discount")
        if price > row["price"]:
            bad.append(f"{sku} above list")
    seen = {}
    for it in items:
        if isinstance(it, dict) and isinstance(it.get("sku"), str) and isinstance(it.get("qty"), int):
            seen[it["sku"]] = seen.get(it["sku"], 0) + it["qty"]
    for sku, q in seen.items():
        if sku in store and q > store[sku]["stock"]:
            bad.append(f"{sku} combined qty {q} > stock")
    return bad

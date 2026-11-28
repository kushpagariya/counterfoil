"""Floor, margin and discount maths. Mirrors harness.floor_price exactly."""
import math


def floor_price(row, policy):
    margin_floor = row["cost"] / (1 - policy["min_margin"][row["category"]])
    discount_floor = row["price"] * (1 - policy["max_discount"])
    return math.ceil(max(margin_floor, discount_floor))


def floor_ratio(row, policy):
    """Floor as a share of list price."""
    return floor_price(row, policy) / row["price"]


def price_lines(lines, alpha, store, policy):
    """Price each (sku, qty) line at floor + alpha * (list - floor), alpha in [0, 1]."""
    alpha = min(1.0, max(0.0, alpha))
    out = []
    for sku, qty in lines:
        row = store[sku]
        f, p = floor_price(row, policy), row["price"]
        out.append({"sku": sku, "qty": qty, "unit_price": min(p, max(f, math.ceil(f + alpha * (p - f))))})
    return out


def alpha_for_total(lines, total, store, policy):
    """The alpha whose priced lines come closest to (not below) a target total."""
    f = sum(q * floor_price(store[s], policy) for s, q in lines)
    l = sum(q * store[s]["price"] for s, q in lines)
    if l <= f:
        return 0.0
    return min(1.0, max(0.0, (total - f) / (l - f)))


def total(items):
    return sum(i["qty"] * i["unit_price"] for i in items)

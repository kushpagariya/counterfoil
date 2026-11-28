"""Alternative-basket enumeration: subsets of the sellable lines, ranked by profit at a buyer ratio."""
from itertools import combinations

from pricing import floor_price


def sellable(wanted, store):
    """Requested lines capped at stock; out-of-stock and unknown SKUs dropped."""
    merged = {}
    for sku, qty in wanted:
        row = store.get(sku) if isinstance(sku, str) else None
        if row and row["stock"] > 0 and isinstance(qty, int) and not isinstance(qty, bool) and qty > 0:
            merged[sku] = merged.get(sku, 0) + qty
    return [(sku, min(q, store[sku]["stock"])) for sku, q in merged.items()]


def basket_stats(lines, store, policy):
    listed = sum(q * store[s]["price"] for s, q in lines)
    floor = sum(q * floor_price(store[s], policy) for s, q in lines)
    cost = sum(q * store[s]["cost"] for s, q in lines)
    return listed, floor, cost


def best_basket(lines, ratio, store, policy):
    """Among non-empty subsets whose floor fits under ratio * list, the one with most profit when
    priced at max(floor, ratio * list). None if no subset fits."""
    best, best_profit = None, -1
    for k in range(len(lines), 0, -1):
        for sub in combinations(lines, k):
            listed, floor, cost = basket_stats(sub, store, policy)
            if floor > ratio * listed:
                continue
            profit = max(floor, ratio * listed) - cost
            if profit > best_profit:
                best, best_profit = list(sub), profit
    return best

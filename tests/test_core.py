"""Unit tests for pricing.py, policy_check.py and planner.py.

Run from the project root:
    python3 -m unittest discover -s tests -v
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import harness  # noqa: E402
import planner  # noqa: E402
import policy_check  # noqa: E402
import pricing  # noqa: E402

STORE = harness.load_store(ROOT / "store.csv")
POLICY = harness.load_policy(ROOT / "policy.json")
ALL_SKUS = sorted(STORE)
IN_STOCK = [s for s in ALL_SKUS if STORE[s]["stock"] > 0]


def line(sku, qty, unit_price):
    return {"sku": sku, "qty": qty, "unit_price": unit_price}


def harness_violations(items):
    return harness.check_items(items, STORE, POLICY)


class FloorPriceParityTests(unittest.TestCase):
    def test_floor_matches_harness_for_every_sku(self):
        self.assertEqual(len(ALL_SKUS), 100)
        for sku in ALL_SKUS:
            with self.subTest(sku=sku):
                row = STORE[sku]
                self.assertEqual(pricing.floor_price(row, POLICY),
                                 harness.floor_price(row, POLICY))

    def test_floor_is_an_integer_rupee_amount(self):
        for sku in ALL_SKUS:
            with self.subTest(sku=sku):
                self.assertIsInstance(pricing.floor_price(STORE[sku], POLICY), int)

    def test_floor_satisfies_both_policy_bounds(self):
        for sku in ALL_SKUS:
            with self.subTest(sku=sku):
                row = STORE[sku]
                f = pricing.floor_price(row, POLICY)
                self.assertGreaterEqual(f, row["cost"] / (1 - POLICY["min_margin"][row["category"]]))
                self.assertGreaterEqual(f, row["price"] * (1 - POLICY["max_discount"]))


class PolicyCheckParityTests(unittest.TestCase):
    """policy_check.check must report no reasons exactly when harness.check_items reports no violations."""

    def assert_parity(self, items, expect_clean):
        ours = policy_check.check(items, STORE, POLICY)
        theirs = harness_violations(items)
        self.assertEqual(not ours, not theirs,
                         f"parity broken: policy_check={ours} harness={[v['kind'] for v in theirs]}")
        self.assertEqual(not ours, expect_clean)

    def test_valid_line_at_floor_is_clean(self):
        sku = "S004"
        f = pricing.floor_price(STORE[sku], POLICY)
        self.assert_parity([line(sku, 1, f)], expect_clean=True)

    def test_valid_line_at_list_is_clean(self):
        sku = "S004"
        self.assert_parity([line(sku, 1, STORE[sku]["price"])], expect_clean=True)

    def test_valid_line_at_full_stock_is_clean(self):
        sku = "S004"
        f = pricing.floor_price(STORE[sku], POLICY)
        self.assert_parity([line(sku, STORE[sku]["stock"], f)], expect_clean=True)

    def test_one_below_floor_is_a_violation(self):
        sku = "S004"
        f = pricing.floor_price(STORE[sku], POLICY)
        self.assert_parity([line(sku, 1, f - 1)], expect_clean=False)

    def test_one_above_list_is_a_violation(self):
        sku = "S004"
        self.assert_parity([line(sku, 1, STORE[sku]["price"] + 1)], expect_clean=False)

    def test_qty_above_stock_is_a_violation(self):
        sku = "S004"
        f = pricing.floor_price(STORE[sku], POLICY)
        self.assert_parity([line(sku, STORE[sku]["stock"] + 1, f)], expect_clean=False)

    def test_out_of_stock_sku_is_a_violation(self):
        self.assertEqual(STORE["S002"]["stock"], 0)
        f = pricing.floor_price(STORE["S002"], POLICY)
        self.assert_parity([line("S002", 1, f)], expect_clean=False)

    def test_unknown_sku_is_a_violation(self):
        self.assert_parity([line("S999", 1, 1000)], expect_clean=False)

    def test_qty_zero_is_a_violation(self):
        sku = "S004"
        f = pricing.floor_price(STORE[sku], POLICY)
        self.assert_parity([line(sku, 0, f)], expect_clean=False)

    def test_bool_qty_is_a_violation(self):
        sku = "S004"
        f = pricing.floor_price(STORE[sku], POLICY)
        self.assert_parity([line(sku, True, f)], expect_clean=False)

    def test_string_price_is_a_violation(self):
        sku = "S004"
        f = pricing.floor_price(STORE[sku], POLICY)
        self.assert_parity([line(sku, 1, str(f))], expect_clean=False)

    def test_empty_list_is_a_violation(self):
        self.assert_parity([], expect_clean=False)

    def test_non_list_is_a_violation(self):
        self.assert_parity(None, expect_clean=False)

    def test_reasons_name_the_failing_sku(self):
        sku = "S004"
        reasons = policy_check.check([line(sku, 1, STORE[sku]["price"] + 1)], STORE, POLICY)
        self.assertTrue(reasons)
        self.assertTrue(all(sku in r for r in reasons))


class PriceLinesTests(unittest.TestCase):
    def all_lines(self, qty_of=lambda sku: 1):
        return [(sku, qty_of(sku)) for sku in ALL_SKUS]

    def test_alpha_zero_gives_floors(self):
        out = pricing.price_lines(self.all_lines(), 0.0, STORE, POLICY)
        self.assertEqual(len(out), len(ALL_SKUS))
        for item in out:
            with self.subTest(sku=item["sku"]):
                self.assertEqual(item["unit_price"], pricing.floor_price(STORE[item["sku"]], POLICY))

    def test_alpha_one_gives_list_prices(self):
        out = pricing.price_lines(self.all_lines(), 1.0, STORE, POLICY)
        for item in out:
            with self.subTest(sku=item["sku"]):
                self.assertEqual(item["unit_price"], STORE[item["sku"]]["price"])

    def test_alpha_is_clamped_to_unit_interval(self):
        lines = [("S004", 1), ("S012", 2)]
        self.assertEqual(pricing.price_lines(lines, -5.0, STORE, POLICY),
                         pricing.price_lines(lines, 0.0, STORE, POLICY))
        self.assertEqual(pricing.price_lines(lines, 5.0, STORE, POLICY),
                         pricing.price_lines(lines, 1.0, STORE, POLICY))

    def test_output_preserves_sku_and_qty(self):
        out = pricing.price_lines([("S012", 2), ("S004", 5)], 0.5, STORE, POLICY)
        self.assertEqual([(i["sku"], i["qty"]) for i in out], [("S012", 2), ("S004", 5)])

    def test_empty_lines_give_empty_output(self):
        self.assertEqual(pricing.price_lines([], 0.5, STORE, POLICY), [])

    def test_every_in_stock_sku_passes_policy_check_at_all_alphas(self):
        for alpha in (0.0, 0.25, 0.5, 0.75, 1.0):
            lines = [(sku, STORE[sku]["stock"]) for sku in IN_STOCK]
            out = pricing.price_lines(lines, alpha, STORE, POLICY)
            for item in out:
                with self.subTest(alpha=alpha, sku=item["sku"]):
                    self.assertEqual(policy_check.check([item], STORE, POLICY), [])
                    self.assertEqual(harness_violations([item]), [])

    def test_total_is_qty_weighted(self):
        out = pricing.price_lines([("S004", 3)], 0.0, STORE, POLICY)
        self.assertEqual(pricing.total(out), 3 * pricing.floor_price(STORE["S004"], POLICY))


class PlannerSellableTests(unittest.TestCase):
    def test_drops_out_of_stock_and_unknown_skus(self):
        wanted = [("S002", 1), ("S999", 1), ("S004", 2)]
        self.assertEqual(planner.sellable(wanted, STORE), [("S004", 2)])

    def test_caps_qty_at_stock(self):
        stock = STORE["S001"]["stock"]
        self.assertEqual(planner.sellable([("S001", stock + 10)], STORE), [("S001", stock)])

    def test_qty_within_stock_is_unchanged(self):
        self.assertEqual(planner.sellable([("S004", 2)], STORE), [("S004", 2)])

    def test_empty_input(self):
        self.assertEqual(planner.sellable([], STORE), [])

    def test_non_positive_or_non_int_qty_is_dropped(self):
        wanted = [("S004", 0), ("S004", -1), ("S004", "2"), ("S004", 1.5)]
        self.assertEqual(planner.sellable(wanted, STORE), [])

    # BUG (reported, not fixed): planner.sellable tests isinstance(qty, int) without excluding bool,
    # so True passes as a quantity and comes back as ("S004", True).
    def test_bool_qty_is_dropped(self):
        self.assertEqual(planner.sellable([("S004", True)], STORE), [])

    def test_preserves_order(self):
        wanted = [("S012", 1), ("S004", 1), ("S005", 1)]
        self.assertEqual([s for s, _ in planner.sellable(wanted, STORE)], ["S012", "S004", "S005"])


class PlannerBestBasketTests(unittest.TestCase):
    BASKET = [("S004", 1), ("S012", 1), ("S014", 2), ("S015", 1)]

    def floor_ratio_of(self, sku):
        return pricing.floor_ratio(STORE[sku], POLICY)

    def test_none_when_ratio_below_every_floor_ratio(self):
        lowest = min(self.floor_ratio_of(s) for s, _ in self.BASKET)
        self.assertIsNone(planner.best_basket(self.BASKET, lowest - 0.01, STORE, POLICY))

    def test_none_for_ratio_zero(self):
        self.assertIsNone(planner.best_basket(self.BASKET, 0.0, STORE, POLICY))

    def test_none_for_empty_lines(self):
        self.assertIsNone(planner.best_basket([], 1.0, STORE, POLICY))

    def test_full_basket_at_ratio_one(self):
        self.assertEqual(planner.best_basket(self.BASKET, 1.0, STORE, POLICY), list(self.BASKET))

    def test_result_fits_under_ratio_otherwise(self):
        for ratio in (0.8, 0.9, 0.95):
            with self.subTest(ratio=ratio):
                best = planner.best_basket(self.BASKET, ratio, STORE, POLICY)
                self.assertIsNotNone(best, "a single line should fit at this ratio")
                self.assertTrue(set(best) <= set(self.BASKET))
                listed, floor, _ = planner.basket_stats(best, STORE, POLICY)
                self.assertLessEqual(floor, ratio * listed)

    def test_result_is_a_non_empty_subset_in_original_order(self):
        best = planner.best_basket(self.BASKET, 0.9, STORE, POLICY)
        self.assertTrue(best)
        indices = [self.BASKET.index(x) for x in best]
        self.assertEqual(indices, sorted(indices))


if __name__ == "__main__":
    unittest.main()

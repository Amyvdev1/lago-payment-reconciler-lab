import unittest
from model import FakeProvider, bill, billing_run
from reconcile import reconcile_payments, reconcile_periods


class Lago6903(unittest.TestCase):
    def test_500_after_capture_double_charges_as_reported(self):
        p = FakeProvider(1.0, seed=1); inv = [{"id": "i1", "amount": 100, "status": "pending"}]
        bill(inv, p, "as_reported", max_retries=1)
        self.assertEqual(reconcile_payments(inv, p)["P_double_charge"], ["i1"])

    def test_guarded_charges_once_and_marks_paid(self):
        p = FakeProvider(1.0, seed=1); inv = [{"id": "i1", "amount": 100, "status": "pending"}]
        bill(inv, p, "guarded", max_retries=1)
        self.assertEqual(len(p.charges), 1); self.assertEqual(inv[0]["status"], "succeeded")

    def test_negative_clean_payment_not_flagged(self):
        p = FakeProvider(0.0); inv = [{"id": "i1", "amount": 100, "status": "pending"}]
        bill(inv, p, "as_reported")
        r = reconcile_payments(inv, p); self.assertEqual(r["ok"], ["i1"]); self.assertEqual(r["P_double_charge"], [])

    def test_negative_never_charged_is_unpaid_not_double(self):
        p = FakeProvider(0.0); inv = [{"id": "i9", "amount": 100, "status": "failed"}]
        self.assertEqual(reconcile_payments(inv, p)["P_unpaid"], ["i9"])


class Lago7164(unittest.TestCase):
    def test_race_yields_duplicate_and_guard_prevents(self):
        self.assertEqual(reconcile_periods(billing_run(["s1", "s2"], {"s1"}, "as_reported"))["I_duplicate_period_invoice"], [("s1", "2026-11")])
        self.assertEqual(reconcile_periods(billing_run(["s1", "s2"], {"s1"}, "guarded"))["I_duplicate_period_invoice"], [])


if __name__ == "__main__":
    unittest.main()

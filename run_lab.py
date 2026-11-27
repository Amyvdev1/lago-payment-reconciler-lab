import json, random
from model import FakeProvider, bill, billing_run
from reconcile import reconcile_payments, reconcile_periods
from approval import build_plan, approve, apply, AppliedStore

res = {}
for mode in ("as_reported", "guarded"):
    p = FakeProvider(fail_after_capture_rate=0.05, seed=6903)
    invs = [{"id": f"inv_{i:04d}", "amount": 4900, "status": "pending"} for i in range(1000)]
    bill(invs, p, mode)
    r = reconcile_payments(invs, p)
    extra = sum(max(0, sum(1 for c in p.charges if c["invoice_id"] == i["id"]) - 1) for i in invs)
    res[f"6903_{mode}"] = {"invoices": 1000, "injected_500_after_capture_rate": 0.05,
        "double_charged_invoices": len(r["P_double_charge"]), "extra_charges_cents": extra * 4900,
        "paid_but_marked_failed": len(r["P_paid_but_marked_failed"]), "ok": len(r["ok"])}
# Approval-bound repair for as_reported: mark paid invoices, refund extras (dry list, no money moves in the lab).
p = FakeProvider(0.05, seed=6903); invs = [{"id": f"inv_{i:04d}", "amount": 4900, "status": "pending"} for i in range(1000)]
bill(invs, p, "as_reported"); r = reconcile_payments(invs, p)
items = [{"key": f"refund_extra:{i}", "invoice": i} for i in r["P_double_charge"]] + [{"key": f"mark_paid:{i}", "invoice": i} for i in r["P_paid_but_marked_failed"]]
plan = build_plan(items, "alice", "lago-payment-repair", now=0); ap = approve(plan, "bob", now=0)
store, done = AppliedStore(), []
for _ in range(3): apply(plan, ap, lambda it: done.append(it["key"]), store, now=1)
res["repair_plan"] = {"items": len(plan["body"]["items"]), "applies": 3, "actions_executed": len(done), "digest": plan["digest"]}
rng = random.Random(7164); subs = [f"sub_{i}" for i in range(500)]; term = set(rng.sample(subs, 25))
for mode in ("as_reported", "guarded"):
    res[f"7164_{mode}"] = {"subscriptions": 500, "terminating_during_run": 25,
                           "duplicate_period_invoices": len(reconcile_periods(billing_run(subs, term, mode))["I_duplicate_period_invoice"])}
json.dump(res, open("results/measurements.json", "w"), indent=2); print(json.dumps(res, indent=2))

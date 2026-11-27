"""Read-only reconciler: provider ledger vs invoice state."""
from collections import Counter


def reconcile_payments(invoices, provider):
    by_inv = {}
    for ch in provider.charges:
        if ch["status"] == "succeeded":
            by_inv.setdefault(ch["invoice_id"], []).append(ch["id"])
    out = {"P_paid_but_marked_failed": [], "P_double_charge": [], "P_unpaid": [], "ok": []}
    for inv in invoices:
        n = len(by_inv.get(inv["id"], []))
        if n > 1:
            out["P_double_charge"].append(inv["id"])
        elif n == 1 and inv["status"] != "succeeded":
            out["P_paid_but_marked_failed"].append(inv["id"])
        elif n == 0:
            out["P_unpaid"].append(inv["id"])
        else:
            out["ok"].append(inv["id"])
    return out


def reconcile_periods(finalized):
    c = Counter((f["sub"], f["period"]) for f in finalized)
    return {"I_duplicate_period_invoice": sorted(k for k, v in c.items() if v > 1)}

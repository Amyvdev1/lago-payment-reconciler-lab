"""Model of the payment and invoice paths in getlago/lago-api#6903 and #7164. Not Lago code.

#6903  The provider captures the charge, then answers HTTP 500. The invoice is marked failed and
       the next retry charges the card again.
#7164  A termination whose transaction is still open at the periodic billing run yields two
       finalized invoices for one (subscription, period).
FakeProvider is a documented fake: it keeps its own ledger, which is the reconciler's source of truth.
"""
import random


class ProviderError(Exception):
    pass


class FakeProvider:
    def __init__(self, fail_after_capture_rate=0.0, seed=0):
        self.charges, self.by_key = [], {}
        self.rng, self.rate = random.Random(seed), fail_after_capture_rate

    def create_charge(self, invoice_id, amount, idempotency_key=None):
        if idempotency_key and idempotency_key in self.by_key:
            return self.by_key[idempotency_key]           # provider-side idempotency
        ch = {"id": f"ch_{len(self.charges)}", "invoice_id": invoice_id, "amount": amount, "status": "succeeded"}
        self.charges.append(ch)
        if idempotency_key:
            self.by_key[idempotency_key] = ch
        if self.rng.random() < self.rate:
            raise ProviderError("500 after capture")       # money moved, client sees an error
        return ch

    def find_by_key(self, key):
        return self.by_key.get(key)


def bill(invoices, provider, mode, max_retries=2):
    """mode 'as_reported': no key, failure => invoice failed, retry charges again.
       mode 'guarded': stable key per invoice + look up the provider before any retry."""
    for inv in invoices:
        for attempt in range(max_retries + 1):
            key = f"inv:{inv['id']}" if mode == "guarded" else None
            if mode == "guarded" and attempt > 0:
                found = provider.find_by_key(key)
                if found:
                    inv.update(status="succeeded", charge=found["id"]); break
            try:
                ch = provider.create_charge(inv["id"], inv["amount"], key)
                inv.update(status="succeeded", charge=ch["id"]); break
            except ProviderError:
                inv["status"] = "failed"


def billing_run(subs, terminating, mode):
    """Periodic run plus terminations racing it. 'guarded' uses a unique (subscription, period) finalize key."""
    finalized, keys = [], set()
    def finalize(sub, period, source):
        k = (sub, period)
        if mode == "guarded" and k in keys:
            return
        keys.add(k); finalized.append({"sub": sub, "period": period, "source": source})
    for s in subs:
        finalize(s, "2026-11", "periodic")
        if s in terminating:
            finalize(s, "2026-11", "termination")          # the open termination txn finalizes the same period
    return finalized

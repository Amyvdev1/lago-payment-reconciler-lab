# Payment ↔ invoice reconciler lab for Lago

Independent engineering lab by Amy Villa. **Not affiliated with or endorsed by Lago.** It cites public issues and status updates by link; the reporters and maintainers did that work, and this repository does not claim to have discovered any of it. The goal is the fix side: reconciliation, safe repair and regression tests.

> **This is a model, not Lago's product.** The code here re-creates the failure path *as it is described in the public sources below*, plus a read-only reconciler and a guarded alternative. Nothing in this repository was run against Lago's code, service, API or infrastructure. Numbers below are measurements of this model, not of Lago.

## The problem (public sources, checked 27 Nov 2026)

| What the source describes | Source | Date (UTC) | Status on 27 Nov 2026 |
|---|---|---|---|
| lago-api #6903 A Stripe 500 on a payment that went through marks the invoice failed; the retry charges again | [link](https://github.com/getlago/lago-api/issues/6903) | 2026-10-27 | OPEN |
| lago-api #7164 Subscription terminated during the hourly billing run gets two finalized invoices for one period (v1.57.0) | [link](https://github.com/getlago/lago-api/issues/7164) | 2026-11-14 | OPEN |
| lago-api #6974 Flutterwave charge.completed dropped when verify fails; paid invoice stays pending | [link](https://github.com/getlago/lago-api/issues/6974) | 2026-10-31 | OPEN |
| lago-api #6902 A database blip leaves an invoice stuck in 'generating' forever | [link](https://github.com/getlago/lago-api/issues/6902) | 2026-10-26 | OPEN |
| lago-api #6901 Termination during a Redis outage never issues its final invoice | [link](https://github.com/getlago/lago-api/issues/6901) | 2026-10-26 | OPEN |

Five open issues filed in the last five weeks report money-path integrity gaps. A charge that went through is marked failed and charged again (#6903). One period gets two finalized invoices (#7164). Paid charges are dropped (#6974), invoices get stuck (#6902), and final invoices go missing (#6901).

## What this lab models
A documented fake payment provider that keeps its own ledger and can return 500 after capturing; a billing loop as reported (no key, retry charges again) and guarded (stable idempotency key per invoice plus a provider lookup before any retry); a periodic-run vs. termination race for #7164; a read-only reconciler; and an approval-bound repair plan.

Approach, in three parts (the same pattern as the [Inngest Run Integrity Auditor](https://github.com/Amyvdev1/inngest-run-integrity-audit)):
1. **Reproduce** the described failure deterministically (seeded, no network beyond 127.0.0.1).
2. **Reconcile** read-only: compare what was accepted or promised with what actually happened, and sort every item into named buckets.
3. **Repair safely** where it applies: a deduplicated plan pinned to a SHA-256 digest, approved by someone other than the proposer, with an expiry, and idempotent when applied again.

## Run it
Requirements: Python 3.10 or newer. Standard library only; nothing to install. No credentials, accounts or containers.

```bash
python3 -m unittest -v && python3 run_lab.py
```
Outputs land in `results/` (`test-output.txt`, `run-output.txt`, `measurements.json`). The committed copies are from the run on 27 Nov 2026.

## Measured results (this model, 27 Nov 2026)
- 10/10 tests pass (2 negative: clean payment not flagged, never-charged invoice reported as unpaid not double; plus 5 approval negative tests).
- 1,000 invoices of $49 with an assumed 5% rate of 500-after-capture: as reported, 54 invoices double-charged ($2,842.00 extra); guarded, 0 double-charged and 1,000 of 1,000 exactly once.
- Repair plan for the 54: applied 3 times, 54 actions executed once each (the lab lists actions; no money moves).
- #7164 race, 500 subscriptions with 25 terminating during the run: 25 duplicate period invoices as reported, 0 with a unique (subscription, period) finalize key.

## Tests, including negative tests
10 tests in total. Negative tests (things that must **not** be flagged, or must be refused):
- `test_approval.py`: test_self_approval_refused
- `test_approval.py`: test_tampered_plan_refused
- `test_approval.py`: test_expired_approval_refused
- `test_approval.py`: test_reapply_is_noop
- `test_lab.py`: test_negative_clean_payment_not_flagged
- `test_lab.py`: test_negative_never_charged_is_unpaid_not_double

## NOT TESTED
- Not run against lago-api, Stripe or Flutterwave; no provider credentials used.
- The 5% failure rate is an assumption for the demo, not Lago's real rate.
- #6974, #6902 and #6901 are not modelled.
- Not run against Lago's product, staging or production in any form.

## Related work
- [Inngest Run Integrity Auditor](https://github.com/Amyvdev1/inngest-run-integrity-audit): the same reconcile-and-safe-replay pattern, measured against a real self-hosted Inngest server ([case study](https://amy-villa-signal-gallery.vercel.app/projects/inngest-run-integrity-audit)).

## License
MIT. See `LICENSE`.

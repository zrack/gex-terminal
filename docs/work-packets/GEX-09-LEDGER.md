# GEX 0.9 · Decision ledger and performance dashboard

**Specification.** An ES or NQ trader can reconstruct a week of personal
Watch choices after restarting, explain changes by second-look group, annotate
one decision and recover the same history in a fresh workspace. Performance
means paired observed visits. No order, account or live service is involved.

[Guide](../decision-ledger.md) · [ADR 006](../decisions/ADR-006-decision-ledger.md)

| Work packet | Acceptance | Verification |
| --- | --- | --- |
| Inventory | Read prior receipts unchanged. Separate sources, skip pending cases, identify invalid items and repeats before filtering | Ledger fixtures, lock and capacity tests |
| Dashboard | Keep blind tasks clear of earlier results. Show week, month, market, cutoff, assignment, availability, outcomes, denominators and exclusions. Withhold incomplete net | Chrome walkthrough, ledger and CLI tests |
| Journal | Append a bounded private note, reload and reopen the original receipt without changing it | API, browser and checksum tests |
| Portability | Export all completed personal decisions and notes. Reject damaged or contradictory inputs and existing destinations. Reproduce original records | Archive round trip, invalid inputs, browser download and restore |

An engineering pass provides no evidence of retention, a causal gamma effect,
predictive value or provider readiness. Test repeat use separately.

# GEX 12F · Multi-batch Wind Tunnel study

L3 · Baseline `dc4d026` · [12F](../../ROADMAP.md#0120-personal-edge-validation)
· [Evidence requirements](../research-governance.md)

The maintainer owns the protocol. This sequence stays inside 12F and the MIT
core. Keep 12E, personal review, frozen v1 files and their scorers intact.

| Packet | Deliverable | Independent check |
| --- | --- | --- |
| 12F.1 | Offline precision calculator | Compare against the current scorer around 3,830 independent cases and the coverage floor. |
| 12F.2 | Study registration and bounded private batches | Reject substitution, omissions, duplicate identities and weaker gates. |
| 12F.3 | Balanced allocation and isolated views | Check both margins, global locks and reviewer isolation across files. |
| 12F.4 | Global scoring | Rebuild dependencies across batches. Reconcile unknowns, controls and withheld contrasts. |
| 12F.5 | Reproducibility and operator handoff | Replay through an installed wheel and exercise failure cases and scale. |

Roll back commands in reverse order while retaining original files and the
exact build for replay. Only offline engineering is in scope. Independent
methodological approval, rights, external anchoring, untouched splits,
customer evidence, provider qualification and commercial gates remain open.

## Offline verification

The [procedure](../offline-research.md#rehearse-and-export-at-scale) and
[ADR 008](../decisions/ADR-008-multi-batch-study.md) describe the file chain,
block dependency and remaining assumptions.

| Packet | Review evidence |
| --- | --- |
| 12F.1 | Matched the original scorer on both sides of the precision boundary, including a stricter custom value where floating-point evaluation order mattered. |
| 12F.2 | Registered 1,008 cases across two files. Rejected date-shaped fixture IDs, extra future map fields and future confluence observations. |
| 12F.3 | An independent run over 1,200 practice seeds reproduced all 12 Latin squares. Reviewer and date margins balanced. The review identified shared randomization as another dependency. |
| 12F.4 | An independent comparison against 300 generated dependency graphs agreed with the aggregation. Changing individual files in 15 replay probes invalidated verification. |
| 12F.5 | A separate installed-wheel run verified 1,008 cases and isolated 3,006 case views across three reviewers. Original v1 example bytes matched the baseline. |

The Python 3.12.16 wheel rehearsal used 3,830 complete synthetic blocks,
34,470 assignments and 35 batches. Registration, private exports, first and
final locks, global scoring and exact replay succeeded. Every arm had 3,830
gains, 3,830 losses and 3,830 ties. Both measured differences were zero.
Each interval extended about 0.099999914 in each direction, so both
estimates fit the width limit and neither cleared the useful difference.
With two blocks across four files both estimates were withheld.

These generated cases test the implementation only. They provide no market
observations, independent reviewers for a real study, recruitment evidence,
predictive result or permission to commercialize.

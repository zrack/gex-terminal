# ADR 008 · One 12F study across bounded offline files

## Decision

Keep [ADR 007](ADR-007-offline-validation.md) readers and the 1,000-case
v1 study intact. The v2 protocol registers one preset, one fixed case set,
one stopping rule and one analysis. It keeps the 1,000-case population
batch and 32 MiB file limits. A batch boundary has no statistical meaning.

Each input file stays private. Registration stores the plan, canonical
population digests and exclusions. The first lock binds registration, choice
digests, assignment and regenerated second views. The final lock binds that
lock and every final choice. Each score file references the same final lock
and its observation digest. The report binds all score files. Verification
reconstructs this chain from original inputs. An unkeyed digest cannot prove
timing, identity, rights or independence. Preserve the complete directory
and register the stage digests with an external authority.

## Inference

A three-by-three Latin square balances conditions within reviewer and date.
The randomized permutation also links the three observations per arm in
each block. A simple example shows why. Suppose three reviewers each gain
only on the date matching their row number. A permutation that assigns all
three matches to one condition produces three gains together.

Use connected groups spanning blocks, reviewers and dates. A missing
observation can still connect two blocks. Preserve all such links before
measuring the scored weight of each group in each arm. For scored group
sizes s and total n, the arm half-width is the square root of
`2 × ln(120) × Σ(s/n)²`. The existing 5% error budget covers all three arm
means. Add the two widths for each adjacent comparison. Keep the original
coverage, precision and useful-difference gates. Tighter preregistered
limits still apply. Keep review order, market dependence, attrition and
multiple-study claims subject to independent methods review.

## Consequences

One registration can exceed 1,000 cases. The number of independent groups
can remain small. The tool retains compact case information in memory during
verification, so total memory use grows with the study. A single reviewer
export verifies the complete study. Bulk export amortizes that work across
reviewers. Both require a trusted operator. The result describes observed
visits and cannot establish fills, account returns or demand.

See the [operator procedure](../offline-research.md#register-one-multi-batch-12f-study)
and [packet checks](../work-packets/GEX-12F-SCALE.md).

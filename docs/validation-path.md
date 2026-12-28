# Offline validation procedures

[Packet sequence](work-packets/GEX-VALIDATION-PATH.md) · [Existing study](offline-research.md#register-one-multi-batch-12f-study)

All command names below follow `gex-terminal wind-tunnel research`.
For single receipts, omit input for synthetic practice, use `--template` to
inspect assumptions and `--input file.json --output new.json` to create a
private file. Prefix the operation with `verify-` and supply the receipt
as input to replay. Keep files outside Git.

## 12F.6 Recruitment and interruptions

Run `study-operations` for the ten-block example. One block assumes three
distinct dates, three new reviewers, nine cases and two rounds. The forecast
uses independent attendance and conditional retention rates. Second-round effort requires every first choice across the study.
Invite counts
use expected acceptance. Setup applies to starters, operator time to all
enrolled reviewers and the illustrative hourly cost to both time totals.
Zero cost is a placeholder. Reported hours omit licensing and overhead.
Intact blocks are a planning statistic. Do not discard incomplete blocks to
rescue an analysis.

Stop review and distribution immediately on withdrawal. Before a final lock,
place `stops.json` in the private registered directory. It maps reviewer IDs
to `withdrawn`, `interrupted`, `non-start` or `lost-contact`. Once present it
blocks further review and scoring. Keep only permitted completed records,
including all unaffected reviewers. Supply one partial choice object per
batch for the interrupted round, using `{}` when empty. Explain every missing
reviewer. Before first lock supply only first files. After first lock keep
that lock and its original inputs and supply the partial final files.

Run `series-stop --input private-directory`, then `verify-series-stop` with
the same directory. The terminal receipt records registered, excluded,
eligible and missing counts. Arm counts require a verified first lock.
There are no estimates, substitutions or invented choices. A completed
study cannot be recast as an interruption. Preserve the original audit
chain only as permitted. Honor consent and deletion even when removing
records prevents replay. Follow the organizer's withdrawal procedure for
any request after finalization. Local files cannot enforce custody or
prevent someone from deleting a stop marker. Externally anchor each stage.

## 12F.7 Human pilot preparation

This separate practice edition uses synthetic observations and a public
practice seed. Do not distribute it as an authorized human study. It leaves
the September and October cohorts and the six-person discovery task intact.

```sh
mkdir -m 700 rehearsal
gex-terminal wind-tunnel research pilot-prepare --input rehearsal
gex-terminal wind-tunnel research verify-pilot-prepare --input rehearsal
gex-terminal wind-tunnel research pilot-record --input rehearsal/private/slots.json --output blank-check.json
```

The participant folder contains only the task and a blank consent form.
The private folder contains the frozen operator instructions, kit identity,
blank practice log and one registered opening-range population. Verify before
use. Rehearse [the two rounds](offline-research.md#lock-both-rounds-across-every-batch)
inside `rehearsal/private`. Each of 30 slots sees three cases, with ten
blocks spanning 30 synthetic dates. Three minutes per round gives three
participant-hours of chart observation across all slots, before overhead.

Keep the blank log unchanged. Rehearse updates on a private copy. Mark
unfilled, declined, non-start, interrupted, withdrawn or completed. The
`pilot-record` receipt counts all slots. Counts declare administrative
progress only. They cannot prove consent, chronology or decisions. Record no
names, recordings, contacts or notes in these files. Keep permissions separate
and treat blank as no. Stop on any withdrawal or exposure incident.

Before real participation the owner must approve the protocol, delivery,
contact and incentive terms, consent, deletion plan, eligible population,
private seed and externally anchored build and study identities. Keep
participant and operator materials separate. This packet generated no
recruitment, acceptance, observation or outcome evidence.

## 12E.1 Historical input inventory

Use `history-audit --template` to inspect the synthetic input. Run
`history-audit --input inventory.json --output audit.json` and
`verify-history-audit --input audit.json`. This operation reads local
metadata and original 12E maps. It does not fetch a provider feed, score
prices or open a holdout outcome file.

Supply the registered calibration plan, a split for every case, and source
and terms digests for SPX, volatility, ES, the session calendar and contract
identity. Record historical use, retention, non-display calculation, derived
display, external distribution, support access and termination terms separately
as `allowed`, `denied` or `unknown`. Missing evidence can be `null`.
Any unconfirmed required use blocks qualification. Distribution and support
are separate permissions. Never infer them from local research rights.

Record when the anchor, volatility value, basis prices, calendar and contract
were actually available. Use ISO timestamps with offsets or null for unknown.
An input published after the preceding close cannot count as timely. Record
only timestamp indexes and contract identifiers for later cash sessions,
including both endpoints. Keep later prices out of this file. Missing
endpoints, gaps above five minutes, rolls and stale projections count against
completeness. Daily and weekly cases retain separate denominators. Shared
dates count once in the inventory and cannot cross split boundaries.

Coverage describes technical completeness. A source digest and a declared
permission cannot establish lawful use, authenticity, calendar completeness,
independence or an untouched test population. Follow [research governance](research-governance.md)
and externally anchor authorized inputs, split assignments and the plan
before any later evaluation. This inventory cannot qualify 12F gamma inputs.

## 12F.8 Methods comparison

Run `methods-review` for a reproducible, synthetic comparison. Replay the
receipt with `verify-methods-review`. Only the simulation seed, bounded
workload and stricter thresholds can vary. Pin the interpreter and source
revision. This command cannot read outcome files or select a new scorer.

The fixture uses three block-level arm means between −1 and 1. It measures
how often both comparison intervals contain their generating differences.
A second output counts numerical coverage, sample and width checks alone.
Small runs illustrate failures and do not establish valid coverage.
Each candidate gets a separate diagnostic. Selecting the best observed
method would require its own multiplicity control and new registration.

| Approach | Diagnostic | Limitation |
| --- | --- | --- |
| Frozen reference | Equal groups give half-width 2 × √(2 ln(120) / n). | Real unequal weights and shared identities require the full [v2 procedure](decisions/ADR-008-multi-batch-study.md). |
| Direct contrast | For independent equal-weight block differences in [−2, 2], allocate 0.05 over two comparisons and two tails. Hoeffding gives √(8 ln(80) / n). | Even this hypothetical rule takes 3,506 complete independent blocks for width alone. |
| Variance-adaptive | Scale differences to [0, 1], apply [Maurer and Pontil, theorem 4](https://arxiv.org/abs/0907.3740) to each tail with δ = 0.0125 and scale back. | Requires independent identically distributed blocks and a fixed sample. Apparent low variance can hide common shocks. |
| Randomization | Enumerate all 12 Latin squares for a fixed diagonal response pattern under a sharp null. Use the largest absolute adjacent contrast. | A tail fraction is not an interval for the mean benefit. Assignment law, concealment and interference still require review. |
| Repeat reviewers | A common reviewer connects all blocks into one group. | Repeated decisions do not solve the independence constraint. |

Simulations include a null, beneficial and adverse effects, alternating
effects, one hidden shock shared across nominal blocks, and preferential
loss of positive middle-arm observations. The last two deliberately break
assumptions. The shared-shock illustration treats linked rows as independent
to expose the failure. The production scorer still merges known links.
No candidate changes the research contract. Before considering a replacement,
obtain independent methods sign-off, prespecify the estimand and missingness
rule, justify simultaneous coverage under the actual design and validate on
untouched data under a new identity.

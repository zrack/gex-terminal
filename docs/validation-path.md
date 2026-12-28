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

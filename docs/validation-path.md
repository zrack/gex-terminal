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

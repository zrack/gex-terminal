# Offline ES research

Start in **Explore & investigate → Overview**. A checkpoint with 6,000 as
its gamma wall may have most of that exposure in a single expiration. Select
the strike or an expiry to open Persistence, remove the nearest expiry and
restore it. Return to Overview to see the original totals. The arrows beside
◆ locate price relative to the marked row. Paging affects only the display.

The workspace opens Personal baseline and blind review independently. Its
familiarity reminder uses browser storage for sources launched in Explore
from that workspace origin. A missing reminder cannot establish unseen status.

Saved checkpoints may omit the contract month. Enter a known contract from
the original record in Overview. That label stays in the current tab for
that checkpoint and cannot establish a projection or change a receipt.
The neutral launcher hides saved titles that could disclose a prior choice.

## Expected move

Run these commands from a private folder outside the repository.

```sh
gex-terminal wind-tunnel research map --template --output inputs.json
gex-terminal wind-tunnel research map --input inputs.json --output original.json
gex-terminal wind-tunnel research verify-map --input original.json --output copy.json
```

Under **Overview → Expected move**, choose **Synthetic example** or open a
local map receipt. The [chart and table](../assets/workspace/expected-move-screen.png)
use the verified map, independently of the active gamma checkpoint. Both
horizons use the same point scale. The diamond marks the anchor, the circles
show the shelves and the end bars mark the walls. On narrow screens, follow
the guide lines from the labels to the markers. SPX appears above each range.
The ES contract appears below it only when the projection applies to that horizon.
If the basis comes from a later observation, its timestamp appears beside the
basis. The footer identifies the SPX anchor. When prices round to the same
value on the chart, check the extra decimal places in the table.

For manual or authorized historical work, set `origin` to `manual` or `authorized-history`. Identify
the source of each observation in `source`. Declare the exchange calendar,
every scheduled date of the target week, any abbreviated dates, and the
preceding SPX cash close. The operator owns the holiday list. Each scheduled
session counts once. A one-day map uses the first date. Times need offsets and at most six fractional digits.

For a 6,000 close and annual volatility of 15.8745078664 percentage points,
multiply 6,000 by 0.158745078664 and by the square root of sessions divided
by 252. The daily move is 60 points to display precision. Each shelf is
halfway from the anchor to a wall. Four sessions give 120 points and five
give 134.16. This volatility proxy cannot establish intraday containment.

Use the actual cash close (16:00 or 13:00 Eastern), a volatility observation
at most five minutes earlier and a cutoff within five minutes of the close.
For ES, supply a dated active contract, matching observed contract and
synchronized ES and SPX prices at the declared projection cutoff. Both
prints must be within five minutes and within one second of each other.
Set `projection.active_on` to the Eastern date you verified the selected
contract was active. Use the full year if the delivery code is ambiguous.
The month check cannot determine the actual roll inside that month.
A basis observed after the first session can project only the weekly map.
A basis of 6,025 minus 6,000 adds 25 points to every native level. A new
contract needs its own observations. Missing projection leaves SPX visible.

For a separate gap scenario, include the entire original receipt as
`original`, give a `reason`, and replace the anchor, volatility, observation
times, cutoff and projection with the first 09:30 Eastern cash-open inputs.
Use a parent already available at that cutoff. Keep the calendar and prior-close reference. Save under a new name. Reopening
verifies the stored inputs and result without fetching later prices. Digests
detect changes relative to a trusted original. They cannot prove provenance.

## Model agreement and confluence

Choose **Compare three positioning models** on Overview. At synthetic Lab
checkpoint 33 each model selects 6,000. Only raw volume has positive net
exposure. Removing the nearest expiration leaves the OI wall 100 points
below the two volume walls. The chart connects each original wall to the
wall each model selects after removal. The underlying price stays fixed.
If the contracts differ or a wall is unavailable, check the status rows
in the table. Save the comparison to reopen both states and the chart.

```sh
gex-terminal wind-tunnel research agreement --output models.json
gex-terminal wind-tunnel research verify-agreement --input models.json
gex-terminal wind-tunnel research confluence --template --output overlay.json
gex-terminal wind-tunnel research confluence --input overlay.json --output group.json
gex-terminal wind-tunnel research verify-confluence --input group.json
```

Open `group.json` under **Overview → Confluence**. Its synthetic fixture
declares ESU26 for Lab 33 and a single-session calendar. The chart pairs
each SPX level with its ES projection for the selected horizon. The
September 3 cash close anchors the SPX levels. The September 4 prices
set the basis. Follow the highlighted lower shelf from SPX 5,970 to
ESU26 6,000. If the comparison is unavailable, the chart keeps any
valid native SPX levels.

To use a saved checkpoint, pass a Wind Tunnel calculation request with
its portable `terminal_checkpoint` to `agreement --input`. Supply that
receipt and the verified map as `agreement` and `map`. Bind the contract to the
checkpoint digest in `contract_checkpoint` from your own source records.
The checkpoint format alone cannot verify the delivery month. Never infer it
from an option expiry. Keep your original files private.

The projected price and checkpoint must agree on spot and time. An opening
range requires an explicit completed observation at or after 07:00 Pacific.
Each group spans at most `tolerance_ticks` times 0.25 ES points. Overlapping
groups can share rows. A gamma wall, call wall and put wall from one chain
have one options lineage. Positive distance means a level is above spot.
Negative room means price is beyond that wall. The IV age screen uses five
minutes for this comparison. Change the tolerance in the inputs and save a
new receipt to compare group membership. No group indicates a probability.

Use **Verify saved comparison** to reopen a saved three-model comparison.
Check the displayed source, digest and time before comparing it with a chart.
A priced option can lack a usable trade direction. The contributor count
shows how many rows entered the model. If contributors differ by contract
or pricing inputs, the receipt keeps the standalone results and withholds
shared votes and expiry removal. An empty scenario explains why it has no wall.

The input summary reports the oldest checkpoint event and any missing OI
reference dates. A default IV without an observation age cannot qualify a
gamma level for a cluster. Each level carries its own contract and cutoff.
Use one stable source name per independent observation. Relabeling a copy
cannot establish independence. The tool recognizes repeated identifiers and
reserved receipt digests, but cannot verify a person's source declaration.

## Presets and paired review

In Personal baseline, select one saved ES capture, enter the session date
and choose Opening range or 8 EMA. The Pacific cutoffs are 07:00 and 07:50.
The chart-first workflow still locks both Watches against the same 30
minutes. Its [original visit rule](personal-baseline.md) still applies.

For a separate price prefix, use `research preset --template` with the
command prefix below. Supply dated, single-contract price observations and a
premarked personal level. The prior regular session supplies high, low and
pivots if covered. The EMA preset needs eight completed ten-minute bars
starting at 06:30. The last observation in each bar supplies the close.
Use separate days. These fixed weekday presets require operator checks for
holidays and session changes.

```sh
gex-terminal wind-tunnel research preset --output prefix.json
gex-terminal wind-tunnel research paired-plan --output thresholds.json
gex-terminal wind-tunnel research paired --output practice-pair.json
gex-terminal wind-tunnel research verify-paired --input practice-pair.json
```

The paired example creates a temporary practice ledger. Its ordinary
second-look assignment and lock times can vary between new runs. To review
your saved decisions, supply a JSON object containing `plan` (the saved
thresholds receipt) and `ledger` (a private export from `wind-tunnel ledger`)
to `research paired --input`. The report retains first locks before filtering,
repeats, pending counts, distances and nearest visits. It groups existing
reviews by clock time and available references. The old receipt cannot
prove someone deliberately selected a preset. Register thresholds before
review. A retrospective grouping supports descriptive use only.

## Reaction and calibration

```sh
gex-terminal wind-tunnel research reaction-plan --output rule.json
gex-terminal wind-tunnel research reaction --output reaction.json
gex-terminal wind-tunnel research calibration-plan --output population.json
gex-terminal wind-tunnel research calibration --output coverage.json
gex-terminal wind-tunnel research verify-calibration --input coverage.json
```

Without `--input`, commands use independent synthetic examples. For custom
runs, use `--template` on the plan command, edit the input, then register
with `--input` and a new `--output`. The scoring command's template shows
where to put the resulting `plan` receipt and later observations. Keep the
registered original. Use `verify-reaction` or `verify-calibration` on the
result to rerun its checks.

For a reaction, supply the Watch reference, contract, cutoff, level and
direction (+1 for an approach from below, −1 from above). After the first
observed price within one tick, signed movement is the change from that
print multiplied by direction. Whichever threshold is reached first sets
the classification. Excursions and the fixed move use the full registered
interval. A missing endpoint leaves the reaction unknown.

For calibration, register one row per ES date or week. Use original maps
projected at the preceding close. A missing map is `null`. Supply cash-session
paths keyed by case and scheduled date, including open and close. Record
offset timestamps and the same ES contract throughout. Five minutes is the
maximum gap. An abbreviated session ends at 13:00 Eastern. Use a nonblank
string ID for each case and the same observations wherever daily and weekly
paths share a contract and date. Conflicting complete paths stop scoring.
A malformed observation time leaves that case unknown.

Register `first_touch` as `at or beyond` for both the calibration edge and
its reaction. A print one tick short cannot trigger either. A breach requires a
strict crossing outside. A return to the edge or inside counts as re-entry.
A close on the wall is inside. Reactions start at the first observed edge
touch and cannot cross overnight. The largest absolute excursion from the
projected anchor is divided by that horizon's move. Absolute opening gap
uses the same denominator. Volatility and gap values on a threshold join
the higher bucket. Each horizon and stratum reports its denominator, coverage
and descriptive 95% Wilson interval for closes inside. That interval assumes
independent sessions. Overlapping daily and weekly samples remain separate.

## Three-arm incremental study

This section covers v1. For a new study spanning multiple files, use
[the v2 procedure](#register-one-multi-batch-12f-study). Never pool v1 results.

Run `gex-terminal wind-tunnel research incremental --output example.json`
to inspect a complete synthetic replay. Use `--template` to inspect its input
chain. The private files contain the registration, assignment and decisions.
Only `study-view` produces reviewer material. Keep the operator and reviewer
separate. Never show a reviewer the template, private files or later prices.

| Operation after `gex-terminal wind-tunnel research` | Input | Purpose |
| --- | --- | --- |
| `study-commitment` | Complete private evidence file by ID, including any known missing cases | Put the returned `evidence_sha256` in the plan. Supply the identical file at reveal. |
| `incremental-plan` | Plan template with preset receipts, pseudonymous reviewers, unseen case IDs, training dates, fresh private random seed, time and thresholds | Register before decisions. Use sequential opaque IDs in intended order. |
| `study-view` | Plan receipt | Show each reviewer only their own price charts and references. |
| `study-first` | Prior plan and one choice per eligible ID | Lock first price and rationale before assigning within reviewer and preset. |
| `study-reveal` | Prior first lock and evidence by ID | Supply original daily map and verified confluence sharing that map. Missing evidence remains explicit. |
| `study-view` | Reveal receipt | Show the assigned chart, chart with EM, or chart with EM and modeled gamma. |
| `study-final` | Prior reveal and one choice per eligible ID | Lock final choices including unchanged Watches. |
| `incremental` | Prior final lock and subsequent price observations by ID | Score both choices and the controls on one path. |
| `verify-incremental` | Completed receipt | Reproduce all stages, including exclusions and withheld comparisons. |

Assign case IDs such as `C001` and `C002` using C followed by two to four
digits. Keep dates and filenames in private records. Run each view separately,
for example `gex-terminal wind-tunnel research study-view --input plan.json
--reviewer R1 --output R1-first.json`. Repeat with the reveal receipt and a
new output file. A multi-reviewer plan requires the reviewer pseudonym.
Each reviewer can have only one chart under observation at a time. Start
second looks after the entire batch has locked its first choices. Use review
times for these decisions and market times for price observations.

Give each operation a **new** `--output` file. Use `--input` for the new
JSON object and `--prior` for each prior stage indicated above. Choice files
map IDs to `price`, `rationale`, `opened_at` and `locked_at`. The time between
the two stamps must equal the registered seconds. The operator owns timing
and access control. A local receipt can verify reported durations and order,
but cannot establish what a person actually saw.

A visit is an observed price within one tick. The mirrored control reflects
the final Watch across spot to the nearest tick. Final visit minus first
visit gives −1, 0 or +1. Count unknowns before comparing arms. For uncertainty,
group observations linked by reviewer or session into connected components.
The conservative Hoeffding half-width uses the sum of squared component
weights and a 5% error budget divided across arms. Contrasts add the two
half-widths. A single personal ledger cannot establish independent replication.
The example thresholds and private seed are for practice. At the v1 1,000-case
limit even an optimistic split of 500 independent cases per compared arm
gives a contrast half-width of about 0.277. The default 0.10 precision gate
therefore cannot clear in this design. A single personal ledger always
contributes one reviewer component per scored arm. Keep the thresholds
fixed and treat both examples as exercises in recording observations.

Missing coverage, sample size or precision suppresses estimates. These
outcomes support no execution or profit claims. A separate registered study must account for
timing, fills, slippage and fees.

[Research governance](research-governance.md) still controls rights,
availability at cutoff, independent selection, untouched evaluation splits,
external registration and any empirical claim.

### Plan precision before enrolling reviewers

Run `gex-terminal wind-tunnel research study-feasibility --template` for one
preset. For each arm enter the assigned count and one positive integer per
connected group of scored cases. Link cases sharing a reviewer or ES session
date, including indirect links. For example, `[2, 1]` describes three scored
cases with two linked. Missing cases count toward assignments only. Use
`--input plan.json --output forecast.json` without the template flag, then
`verify-study-feasibility --input forecast.json` to reproduce the forecast.

The effective count is the squared scored total divided by the sum of
squared group sizes. Each arm needs at least 30 scores and 95% coverage.
The sum of the two arm half-widths must be at most 0.10. With equal effective
counts this takes 3,830 per arm. The example assumes 3,990 independent
scores out of 4,200 assignments in each arm. It does not establish
independence, actual coverage or a useful difference. A governed comparison
requires the interval's lower bound to reach 0.05 to clear that last test.
See the [12F work packets](work-packets/GEX-12F-SCALE.md).

### Register one multi-batch 12F study

Use an empty private directory. Each command creates files exclusively or
checks existing files. Keep the directory and the random seed away from
reviewers. The example spans two files and one complete block.

```sh
mkdir -m 700 practice
gex-terminal wind-tunnel research series-example --input practice
gex-terminal wind-tunnel research series-register --input practice
gex-terminal wind-tunnel research verify-series-register --input practice
```

For a new protocol, prepare a separate directory before registration. Use
the example's `plan.json` fields. Give the study its own identity, preset,
origin, precommitted private seed, budgets, thresholds, exact case and batch
counts. Use `reserved_days` for all training, calibration and previously
exposed dates. Bind the externally registered study protocol in
`protocol_sha256`, including selection, split identities, rights, controls,
coverage, missingness, multiplicity and the fixed stopping rule. The example
digest and seed are for practice only. Verify these declarations outside the
software before any historical evaluation.

Number `population-000001.json` onward without gaps. Each file contains
1–1,000 distinct case IDs. Use C, R and B followed by eight digits for
cases, stable reviewer pseudonyms and blocks respectively. Number the cases
from one through the registered count in a private randomized order. Supply each
reviewer's familiarity, verified preset and cutoff evidence. Use an empty
evidence object for known missing inputs. Each date shares one market
prefix and evidence across reviewers. Only the personal marker can vary.
Never place choices or later prices in a population file.

A block spans all nine pairs of three reviewers and three ES dates, even
across files. Do not repeat a reviewer/date pair. A reserved date, familiar
case or missing preset excludes the block before assignment. The manifest
keeps the reason for each exclusion. Preserve the entire directory, including
`registration.json`, and anchor that manifest externally before decisions.
Changing a population or plan invalidates replay. Every file retains the
32 MiB limit. Split large batches before registration.

### Lock both rounds across every batch

Use the registered directory as `--input practice` with each operation below.
Only the operator may read the study directory. Transfer each export solely
to the assigned reviewer under supervised timing. Keep the operator's files
and reviewer outputs separate.

1. Use `series-view --reviewer R00000002 --output R2-first.json` to produce
   that reviewer's price-only charts. Repeat for each eligible reviewer.
2. Record the first choices in `first-000001.json` and subsequent matching
   batch files. Use each eligible case ID exactly once in its original batch.
   Supply `{}` for an all-excluded batch. Each choice contains `price`,
   `rationale`, `opened_at` and `locked_at`. Use actual review times with
   explicit offsets, the registered duration and one Watch per chart.
3. Run `series-lock` once. Anchor the resulting private `lock.json`. It binds
   every first choice and second view. The private seed determines a permutation
   of dates, reviewers and conditions for each three-by-three Latin square.
   Each reviewer sees each condition once per block. Each date occurs once
   in each condition.
4. Run `series-reveal --reviewer R00000002 --output R2-second.json` for
   that reviewer. Repeat for the others. No second look can start before the
   last first lock across all batches. A reviewer cannot have overlapping
   windows. Use the same budget even when the choice stays unchanged.
5. Save choices in `final-000001.json` and subsequent batches, then run
   `series-final`. Preserve and externally anchor `final.json` before outcomes.

Balance constrains assignment. It cannot prove independent responses or
remove carryover between decisions. Register order, concealment and review
procedures in advance. A separate methods review must address within-block
dependence and the scope of any inference. The local clock checks validate
the submitted records only.

### Reproduce the whole study

After anchoring the final choices, provide `paths-000001.json` and the
other matching batches. Include every assigned ID and no excluded IDs.
Use the same next 30 minutes of ES observations for all reviewers of a
session. Each observation needs `contract`, `time` with UTC offset and
`price`. Preserve missing paths as explicit `null` values. Gaps, invalid
clocks and contract changes remain unknown under the original visit rule.

```sh
gex-terminal wind-tunnel research series-score --input practice
gex-terminal wind-tunnel research verify-series-score --input practice
```

Keep `report.json`, all `scores-*.json` files and the complete input chain.
Verification regenerates every score from the registered cases, both choice
rounds and the shared paths. A different case, control, batch or digest
invalidates replay. The per-case files preserve both distances, nearest
price and mirrored control. The report counts exclusions, gains, losses,
ties, unchanged choices and unknown reasons across all files.

The v2 analysis links cases through shared reviewers, ES dates **and
randomized blocks**. It preserves indirect links through unscored assignments.
Within an arm, all three cases drawn from one Latin square share an allocation
decision. Enter one component of size three per independent complete block
when using the feasibility calculator. Merge components for linked blocks.
The calculator's default independent-row example is optimistic for this design.

With complete equal-sized blocks and no links between them, the 0.10
contrast half-width requires at least 3,830 independent blocks per preset,
or 34,470 assignments in total. More observations from the same reviewers
or dates need not add independent information. Missing scores can reduce
precision or coverage. A passing width permits an estimate only. Retain
null and adverse outcomes and require separate evidence for any claim.

Pin the exact Python interpreter, dependencies and source revision or wheel
digest alongside the protocol. The original scorer sums floating-point
weights in the runtime's evaluation order. Different Python versions can
round a very close boundary differently. Verify with the registered runtime
and preserve the original result on any mismatch.

### Rehearse and export at scale

Use the same installed wheel for the Python interpreter and the
`gex-terminal` command. From outside the checkout, run the script from the
matching source revision. It creates and cleans up its own synthetic
directory. Start with two blocks. The second command writes tens of thousands
of temporary files and exercises the equal-block precision boundary.

```sh
python /path/to/scripts/verify_study_series.py --blocks 2 --batch-size 5
python /path/to/scripts/verify_study_series.py --blocks 3830 --batch-size 1000
```

For a registered study with many reviewers, export a whole round in one
pass. Use `series-export-first --input practice --output first-private`
before the first lock and `series-export-second --input practice --output
second-private` after it. Both are operations of `gex-terminal wind-tunnel
research`. Each command needs a fresh private destination. Each reviewer
gets a separate folder with numbered JSON files. After a successful export, give each
reviewer only their own folder for the current round. Never share the parent directory.
A single-file reviewer view is limited to 1,000 cases.

If interrupted, preserve partial output for inspection. Rehearse recovery
in a fresh private directory from the last externally anchored chain and
identical inputs. Verify the digests before proceeding. Never replace a
prior decision or treat a second run as independent replication. Keep
unrelated studies, opening and EMA populations, practice and authorized
history separate. See [ADR 008](decisions/ADR-008-multi-batch-study.md).

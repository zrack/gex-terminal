# Roadmap

This file contains planned and deferred work only. Shipped work belongs in
[CHANGELOG.md](CHANGELOG.md), the current system belongs in
[Architecture](docs/architecture.md), durable outcomes belong in
[Product Vision](docs/product-vision.md), and the evidence behind the strategy
belongs in [Competitive Landscape](docs/market-analysis.md).

## Release sequence

**December 27, 2026 · Planned only.** The next three core releases retain
Market Overview, Model Agreement and Personal Edge Validation, and add an
independent expected-move map, confluence analysis and Wind Tunnel validation.
Implementation has not started. Release numbers set the order and carry no
delivery dates. The calculation, display and research layers remain part of
the MIT core; no commercial launch or provider-readiness change is implied.

| Planned release | Trader question | Deployable increments |
| --- | --- | --- |
| [0.10.0 · Market Overview + Expected Move Map](#0100-market-overview) | Where is exposure concentrated relative to the modeled session and weekly range? | 10A Session summary → 10B Strike and expiry charts → 10C Persistence drill-down → 10D Expected-move engine → 10E ES projection and gap scenario |
| [0.11.0 · Model Agreement + Confluence](#0110-model-agreement) | Which distinct level families converge, and which disagree? | 11A Model comparison → 11B Agreement summary → 11C Expiry comparison → 11D Confluence |
| [0.12.0 · Personal Edge + Wind Tunnel Validation](#0120-personal-edge-validation) | Does gamma or confluence add value beyond price and expected move alone? | 12A Opening range → 12B EMA pullback → 12C Paired review → 12D Reaction study → 12E Expected-move calibration → 12F Incremental-value study |

Build on the [workspace](docs/work-packets/GEX-07-WORKSPACE.md),
[personal baseline](docs/work-packets/GEX-08-BASELINE.md) and
[decision ledger](docs/work-packets/GEX-09-LEDGER.md). Keep one path for
exploration and another for a blind decision. A trader who wants to test a
first impression must be able to start without seeing gamma for that case.

## Direction as of December 26, 2026

**Find out when gamma deserves space on a trader's chart.** Start with
self-directed ES traders who already mark levels, retain authorized history
and review missed opportunities. The first product to test is a weekly
Market Wind Tunnel review that shows the original choice, what changed it,
which opportunity was given up and what happened to both levels. The trader
should leave knowing what to investigate next, even when the simpler plan won.

The [December source review](docs/application-review.md) and
[competitive analysis](docs/market-analysis.md) support a change in emphasis.
The two-pass scorecard already measures swaps among gamma-selected cases.
The independent baseline now permits a chart-first choice and a chart-only
second look. Measure how people use both arms, control time spent and test
the comparison on an independently selected population.

| Horizon | Product decision | Evidence that earns the next investment |
| --- | --- | --- |
| Now · Phase 0 | Will a trader come back to review decisions, including passes? | Observe the existing workflow and a separate current-build task. Identify what users give up, how they bring data and why they return. |
| Next · Phases 1 and 3 | Can one local review replace the weekly screenshot or spreadsheet ritual? | One authorized ES input, a repeatable review, original receipts reopened and the existing activation, replacement and retention gates. |
| Evidence · Phase 4 | Does showing the additional information help under a predeclared rule? | Independent chart baseline, second-look control, unseen sessions, adequate coverage and uncertainty, including null and adverse results. |
| Scale · Phases 5 and 6 | Is there a paid individual workflow or a stronger team or developer use case? | Conversion and support economics for the selected branch. Fund one [longer-term experiment](#big-bets) at a time. |

[Market-fit experiments](#market-fit-experiments) define the next decisions.
[Changelog](CHANGELOG.md) tracks releases and changes on the main branch. [Wind Tunnel](docs/wind-tunnel.md) owns behavior and receipt
contracts. This plan changes priorities without changing release status,
frozen protocols, provider readiness or authority to collect data.

## Current Work Order

Treat setup and product usefulness as separate questions. The October study
measures setup and the original research workflow. Prepare the separate
decision-review task in parallel so the older build never stands in for the
new experience.

The [release plan](#deployable-increments) sets the next engineering sequence.
The expected-move, confluence and validation increments are core work before
investment in payment, hosted infrastructure or proprietary delivery. Customer
discovery and authorized input qualification can continue in parallel; the
existing commercial gates and frozen studies remain unchanged.
The immediate priority remains observing the current workflow with real
users. Record where they need help, whether they return and which manual
step the review replaces. Keep the October kit frozen. The decision-review
task still needs its own build and case set. Correctness regressions take
priority over feature work.

Prepared protocols are ready to use, but preparation is not a passed gate.
Preserve the exact repaired build and frozen September 20 materials identified
through [Study Build](docs/study-build.md). The
[October guided-intake cohort](docs/studies/guided-intake-2026-10-18.md) now
identifies the exact source, wheel, runtime and materials for that
workflow. Use its separately identified
[participant delivery](docs/studies/participant-delivery-2026-10-18.md) and
[recruitment procedure](docs/study-recruitment.md) for the six observations.
Zero participant sessions have been observed. Neither the old tag nor an
unchanged package version identifies this build; never rewrite historical
results to imply that the newer experience was observed.

| Order | Work | Why now | Completion evidence |
| --- | --- | --- | --- |
| 1a — Observe the frozen intake workflow | Run six observed offline task sessions on the October guided-intake study kit, including local session intake and the explicit checkpoint handoff | Tests cannot establish whether a non-developer understands or trusts the result | Unaided outcomes, timing, non-starts, intervention log, recurring job and reproduced trust defects |
| 1b — Test weekly review | Freeze a separate ES decision task and build. Observe first and repeat use with unfamiliar cases | The original study predates the scorecards | Score unaided use, correct interpretation, voluntary return and named replacement separately from the October cohort |
| 2 — Qualify user input and the offer | Test one rights-authorized historical/capture path, recruit design partners, compare concepts and obtain price/cost evidence | The research job and commercial path can be tested without recurring live operation | Phase 0 gates plus input lineage, quality limits, repeat use and a lawful historical research offer |
| 3 — Choose the narrow beta | Enter the historical-research branch of Phase 3 when its gates pass; run live ES only under separately accepted authority | Historical research and a live cockpit have different operating obligations | Branch-specific activation, use, replacement, trust and product-path decision |

Two tracks can progress alongside that order:

- **Customer evidence — Phase 0:** use the frozen guided supplement in
  [Product Validation](docs/product-validation.md) for the named October
  study while retaining the old materials;
  use comparable paper concepts, scorecard, rights questions and cost worksheet. Recruitment,
  interviews, commitments, and provider answers require real participants or
  owners; a written protocol does not complete those gates.
- **Live evidence — Phase 2:** review the prepared [GEX-LIVE-002](docs/work-packets/GEX-LIVE-002.md)
  recurrence criteria and run
  bounded ES observations when credentials, entitlements, and data-use authority
  are available. NQ needs independent evidence.

The September 4 authorization covered the earlier offline priorities.
The 0.10–0.12 sequence is approved for planning only. Customer discovery,
provider certification, research validation and commercial decisions retain
their separate evidence requirements.

Provider queue reconciliation is recorded in [Good First Issues](docs/good-first-issues.md).
Databento issues #5 and #35 are closed after the merged fixture/provider
repairs. Tradovate [PR #10](https://github.com/zrack/gex-terminal/pull/10) is
merged with synthetic production-path regressions and offline lifecycle repairs.
The [read-only raw collector](docs/tradovate-capture.md) prepares bounded private
observations without changing adapter readiness. **Keep issue #4 open until
actual sanitized demo/live Tradovate ES/NQ payloads establish its mapping and
availability claims.** The collector and merged regressions do not close that
payload gate. Next obtain authorized access/retention decisions, collect both
products, review permitted derivatives, and validate their observed mappings.
Do not duplicate completed implementation or promote offline evidence into a
live-provider claim.

## Product Destination

Build the auditable, local-first ES/NQ market-structure instrument: a user can
preflight a source, inspect a current structural proxy, trace it to contracts
and assumptions, compare credible position models on identical inputs, save the
receipt, and replay the later outcome.

The roadmap does not assume that GEX predicts price. It separates seven claims:

1. the software path behaves as specified;
2. a provider supplied usable data in a declared window;
3. that behavior recurs within a defined operating envelope;
4. a structural proxy is descriptively stable or informative;
5. an alert has out-of-sample predictive value;
6. an execution rule survives timing, fills, and costs; and
7. a commercial product retains customers at viable economics.

Evidence at one level does not promote the next.

## Strategic Choice

Test a **local, bring-your-own-data decision review** first. A trader keeps
their chart and journal. Wind Tunnel supplies the missing record of what they
passed over and why. ES is the first discovery population to keep the input
and task consistent. Preserve saved NQ functionality and validate it separately.
Keep the MIT research kernel useful, including the expected-move map,
confluence and research comparison. Test paid convenience in session setup,
repeat review, preserved builds and support. Do not move these basic analytical
capabilities behind a commercial entitlement. Defer new payment, hosted or
private-product infrastructure until the core workflow earns investment through
the applicable discovery, rights and beta gates.

The strongest alternative is a **hosted ES/NQ tactical cockpit** with simple
levels, explanations, push alerts, and chart delivery. It has a clearer retail
promise but requires substantially stronger data licensing, uptime, support,
mobile UX, and unit economics. Phase 0 decides whether that alternative earns a
live comparator pilot. Phase 3 is the authoritative product-path decision for
the branch actually tested; an authorized historical-research beta can reach
that decision without passing a live certification gate. It cannot establish
that a live cockpit is supported or that an unrun alternative is inferior.

## Market-fit experiments

These are proposed tests as of December 12, 2026. Time boxes start when
participants and appropriate inputs are available. They guide prioritization
and leave the formal phase exits below intact. Freeze the protocol, build,
case set, thresholds and exclusions before measurement. No results are assumed.

### First 30 days of discovery

1. **Find the existing habit.** Within the Phase 0 interviews, ask each trader
   to reconstruct the last time two levels competed for attention. Identify
   how they marked them, the evidence they ignored and the record they kept.
   Include people who stopped using gamma. Collect no account or position data.
   Run the six October intake observations under their original protocol.
2. **Test the current experience separately.** Prepare a distinct source,
   wheel, synthetic ES case set, answer key and task record. Observe six
   decision-review users. Give each six unfamiliar sessions on distinct
   days. Ask for one Watch, then a second locked choice for each session.
   Have them open the ledger, explain a lost or gained test, annotate the
   decision and reopen the original receipt. Include a tie and an unscored example in the
   interpretation task. Record non-starts, help and incorrect explanations.
3. **Offer a second set within seven days.** Count a return only when the
   participant independently completes a fresh review without a facilitated
   session. Record starts and completions separately. Synthetic cases test
   usability. Only authorized personal inputs can demonstrate replacement.
4. **Decide.** Proposed discovery screen: at least 4 of 6 complete unaided in
   15 minutes after setup and correctly distinguish a visit from a hold or
   profit, and at least 3 of 6 complete the optional second set. If setup
   fails, fix the dominant obstacle and retest with a fresh cohort. If users
   understand the score but do not return, pause dashboard work and test the
   facilitator or developer job. Six people cannot validate predictive value.

### Days 31–90 if discovery passes

- **Observe the weekly review.** Compare the 0.9 dashboard with each
  participant's existing journal or screenshot routine. Record time to find
  the original rationale, correctly identify an exclusion, and name one
  change to investigate. Preserve abandonment and manual workarounds.
  Automate only a remaining step users repeatedly perform.
- **Test one offer.** For a self-directed ES user, test $39 per month for
  guided weekly review, local history, updates and setup support. This is a
  price hypothesis in USD. The user supplies authorized data separately.
  Record all-in cost, support minutes, explicit acceptance and refusals using
  [Product Validation](docs/product-validation.md). Set cancellation, refund
  and support terms before presenting it. No charge or launch is proposed
  during discovery. If users want the review but the data bill blocks them,
  test a permitted synthetic practice product with educators separately.
- **Make the comparison credible.** Evaluate the independent baseline below
  with fixed cutoffs, registered rules and fresh sessions. Do not build a charting platform
  or connect a broker for this experiment. Use the Phase 0 partner and rights
  gates, Phase 1 setup evidence and Phase 3 four-week beta criteria for the
  actual investment decision.

### The comparison that matters

Keep two questions separate. The existing two-pass scorecard tests disclosure
of extra drivers for preselected gamma walls. The proposed study tests whether
adding gamma to a normal chart improves the allocation of attention.

1. Pick one time and market rule per study independently of flips. For
   example, freeze ES at 7:00 a.m. Pacific after the opening 30 minutes on
   eligible regular sessions. Assign distinct session days to the opening
   range and EMA studies for each trader to avoid a second look at a known
   day. Use the session calendar, contract and information available at
   that cutoff. Include no-flip days. Register missing or stale inputs.
2. Before showing GEX levels or using them to select cases, lock the user's
   own price-only candidates, one Watch and its rationale. The opening range,
   prior-session high/low or a premarked pivot are examples. Keep the chart,
   information cutoff, observation time and Watch budget fixed. For example,
   a trader initially watches the opening-range high. A nearer gamma wall
   then wins the Watch. A visit to that wall may simply reflect its shorter
   distance, so keep the original level and distance comparison in view.
3. Randomly assign unseen sessions within each user to an equal-time second
   look with either the same chart alone or the chart plus gamma evidence.
   Allow the original choice to stand. Hide dates and filenames where practical,
   flag familiar cases and block overlapping sessions across training and test.
   Score both choices against the same subsequent path. Use a separate
   matched-candidate study if isolating explanations from new levels.
4. Primary comparison: for each scorable pair, subtract the original Watch's
   30-minute test indicator from the final Watch's indicator. Compare mean
   changes between the gamma and chart-only groups. Retain unchanged picks
   as zero when observable. Report all assigned cases, missingness by group,
   distances, gains, losses and ties. Predeclare coverage floors, minimum useful
   difference, sample size and uncertainty accounting for repeated users and
   shared sessions. Suppress conclusions if coverage or precision fails.
5. Keep nearest-level and distance-matched comparisons visible. Use a separate
   protocol for reactions after touch, forecast calibration or execution.
   If the result is flat or worse, show it. Test whether time saved or a
   simpler process still sustains paid use. Never infer P&L from a visit.

## Deployable increments

Each row is a change a trader can use on its own once its prerequisites
are in place. Ship in the order shown. Each increment must work with the
bundled offline examples, handle incomplete inputs, and preserve existing
commands, saved sessions and decision records. Verify the relevant example
and failure case before release. A rollback must leave earlier workflows
and their original records usable without rescoring them.

Use authorized historical ES sessions for the first user evaluation.
Keep synthetic practice separate and preserve existing NQ workflows.
Record the build, inputs and results for each evaluation. The checks below
establish software behavior. The [discovery study](#first-30-days-of-discovery)
and [Phase 4](#phase-4--governed-evidence-moat) determine what conclusions
the evidence supports.

### 0.10.0 Market Overview

**Goal.** Give a trader one place to read a selected session before
opening a research tool. Make Overview the default for exploration.
Keep Personal baseline and blind replay directly accessible from a
neutral start. Exclude exposure data from blind screens and their payloads
until the assigned reveal. Flag a previously explored case as familiar.

| ID | Deployable change | Acceptance check |
| --- | --- | --- |
| 10A | **Session summary.** Open a labeled demo or a saved checkpoint. Show contract, source, Pacific as-of time, underlying price, selected positioning model, net GEX per 1% move, gamma wall, call wall and put wall. | Match the existing calculation at the same cutoff. Show pricing coverage and IV age separately. Label a replay as historical, distinguish missing data from zero and clear prior values on a failed session switch. |
| 10B | **Strike and expiry charts.** Add signed exposure by strike with a price marker, then a histogram of net exposure by expiration. Show exact values and units in a table. | Each full chart reconciles to the same priced total in 10A. Keep same-day expiry times distinct, label undated rows and disclose any off-screen strikes. Filtering the display must leave the total unchanged. |
| 10C | **Persistence drill-down.** Select a strike or expiration to open the existing [heatmap](docs/wind-tunnel.md#gamma-persistence-heatmap). Carry the checkpoint, model and selection into the comparison and back. | In the synthetic ES volume example, 6,000 shows a 91.5% nearest-expiry share. Removing that expiry moves the wall to 6,050. Restoring it reproduces the original values. Withhold the share when coverage is incomplete. |
| 10D | **Expected-move engine.** Calculate native SPX daily and weekly five-level maps from a declared cash-close anchor, annualized volatility proxy and exchange-calendar session count. Accept manually entered or authorized historical inputs first; label synthetic examples and stale/missing inputs. | Reproduce the synthetic 6,000 anchor, VIX 15.8745078664, 252-session convention: daily ±60, shelves ±30; four-session week ±120, five-session week ±134.16 (display rounding only). Preserve formula version, actual inputs, horizon, as-of and source. No look-ahead or fallback to zero. |
| 10E | **ES projection and gap scenario.** Show native SPX reference and projected levels in the active ES contract, using a synchronized, contract-specific ES minus SPX basis fixed at the declared cutoff. Add an explicitly requested/configured gap re-anchor scenario separate from the original map; default to original. | A synthetic +25 basis maps SPX 6,060 to ES 6,085; sign reversal, stale/missing spot, mismatch and rollover are tested. Never silently remap with stale overnight cash prints or carry a basis across contracts. Reopening the original map reproduces it unchanged, and any cash-open re-anchor records its own anchor, volatility inputs, cutoff and reason. |

**User check.** Compare the current workspace and Overview on unfamiliar
sessions. Measure time and errors when identifying the source, cutoff,
dominant strike and most influential expiry. Use the existing ten-replay
Persistence task to check whether the drill-down improves interpretation.

**Expected-move contract.** Define `EM_n = S × (V / 100) × sqrt(n / 252)`
where `S` is the prior SPX cash close, `V` is the observed VIX-style annualized
volatility input (quoted in percentage points), and `n` is the number of trading
sessions in the horizon. Publish `S + k × EM_n` for `k = -1, -0.5, 0, 0.5, 1`;
keep full numerical precision until display rounding. This is a volatility proxy under a
square-root-of-time convention, not a direct same-day option-implied distribution,
a prediction of direction, guaranteed intraday containment or a gamma calculation.
A holiday-aware weekly horizon counts scheduled trading sessions; preserve calendar
identity and any abbreviated-session convention. Do not change the existing option
pricing day-count conventions to implement this distinct model. A native ES-options
expected-move model is a later, independently qualified comparator, not the same
calculation. Missing/stale cross-market inputs make the projected level unavailable
for scored research; an explicitly labeled historical reference may remain visible.
Use offline fixtures first, and obtain data rights and availability evidence before
any live SPX/VIX feed or collection.

### 0.11.0 Model Agreement

**Goal.** Show when models agree on a level but disagree on the sign of
exposure. Reuse the [positioning models](docs/model-assumptions.md) on
the same frozen checkpoint. Keep each model's inputs and coverage visible.

| ID | Deployable change | Acceptance check |
| --- | --- | --- |
| 11A | **Model comparison.** Place open interest (OI), raw trade volume and directionalized volume side by side under 10A. Show each model's net GEX, sign, dominant strike, coverage and input date or age where available. | Hold the contract universe, spot, cutoff and pricing assumptions fixed. Reconcile each column to its standalone result. Identify any volume-to-OI fallback in the terminal view separately. Missing OI or trade direction stays visible. |
| 11B | **Agreement summary.** Compare dominant strike and net sign separately. Show how many models support each result, which differ and which lack usable data. | At synthetic ES Lab checkpoint 33, all three pick 6,000. Raw volume is positive while OI and directionalized volume are negative. If one model is unavailable, show two available out of three and withhold any claim of three-way agreement. Treat zero as a distinct sign state. |
| 11C | **Expiry comparison.** Combine 10C and 11B. Remove the same nearest dated expiry across models, compare the remaining walls and save the original and scenario assumptions with the result. | At checkpoint 33 the volume and directionalized walls move to 6,050 while OI moves to 5,950. Restore and reopen the comparison to reproduce both states. Explain unavailable comparisons when expiry identity or pricing is insufficient. |
| 11D | **Confluence analysis.** Overlay the projected EM shelves and walls with independently labeled native ES gamma levels, model-dependent call/put walls and flips, and completed opening-range or personal levels when available. Display distance in points, ticks and EM units, configurable clustering tolerance, signed model disagreement, source lineage, and remaining distance to a wall. | On synthetic fixtures, aligned same-cutoff levels cluster within a declared tolerance; just-outside, opposite-sign, stale, missing, different-contract and duplicate-source cases remain distinguishable. Preserve each level, unit, source and model, never count duplicate projections as independent evidence, and suppress clusters when inputs cannot be aligned. No confluence score may masquerade as a calibrated probability or trade signal. |

**User check.** Ask traders to explain one agreement, one conflict and one
missing-input case. Track interpretation errors separately. Agreement is a
count of model results. It conveys neither a probability of a price reaction
nor observed dealer inventory. The confluence view must also make clear that
expected-move levels are volatility-derived, gamma levels are model-dependent,
and price/OR levels are observations. Keep all exploration-only inputs hidden
from the blind baseline until their assigned reveal.

### 0.12.0 Personal Edge Validation

**Goal.** Use the [personal baseline](docs/personal-baseline.md) and
[ledger](docs/decision-ledger.md) to test whether gamma changes the value
of a trader's existing process. Follow [the comparison protocol](#the-comparison-that-matters).
Choose cases independently of gamma, include no-flip days and lock the first
Watch and rationale before assigning the equal-time second look.

| ID | Deployable change | Acceptance check |
| --- | --- | --- |
| 12A | **Opening-range review.** Offer a saved ES study preset at 7:00 a.m. Pacific with the completed 30-minute opening range, prior-session support and resistance, pivots and a personal level. | Use only information available at cutoff. Mark incomplete references unavailable. Lock both choices and score them on the same next 30 minutes. A coverage gap or contract change leaves the pair unknown under the existing rule. |
| 12B | **EMA pullback review.** Add a separate preset for the 8 EMA on completed 10-minute regular-session bars. Record cutoff, session convention and bar coverage. | With continuous observations from 6:30 a.m. Pacific, the first eligible value appears at 7:50 a.m. Pacific. Verify it is absent at 7:49 and when required bars are missing. Keep the opening-range and EMA samples separate. |
| 12C | **Paired review.** Group decisions by preset and second-look assignment. Compare the change in 30-minute visits for chart-plus-gamma versus chart alone. Show distances, nearest-level comparison, repeats, exclusions and missing evidence. | Reconcile gains, losses, ties, unchanged choices and unknowns to original records. Preserve the first eligible decision per session under the ledger rule. Withhold estimates when registered coverage or precision requirements fail. Retain adverse and flat results. |
| 12D | **Reaction study.** Add a separate optional report after 12C. Predeclare direction, first-touch rule, horizon and thresholds for rejection and continuation. Measure maximum favorable and adverse excursion and the fixed-horizon move. | Replay known paths covering a rejection, continuation, unresolved reaction, no touch and missing observations. Keep the original visit score unchanged. Report excursions only where the declared path and direction support them. |
| 12E | **Expected-move calibration.** Register a separate point-in-time population of eligible ES sessions and weekly horizons with original native/projection receipts. Distinguish close-inside, intraday touch of each shelf/wall, first reaction, breach, re-entry and maximum normalized excursion. Segment by declared volatility, gap and horizon; retain no-touch, stale, missing and unscorable cases. | Synthetic paths cover close-inside after a breach, no touch, exact boundary, both-edge touch, rejection, continuation and unknown coverage. Daily and weekly measures remain distinct. A retrospective re-anchor or later volatility value cannot change the original score. Publish denominator, coverage, uncertainty and adverse/null results; visibly distinguish model calibration from trading returns. |
| 12F | **Incremental-value study.** Test a separately registered price-only baseline, price plus expected move, and price plus expected move and GEX/confluence with equal time and Watch budget, independent case selection, unseen sessions and preserved initial/final decisions. Keep the existing chart-only versus chart-plus-gamma protocol and results intact. | Frozen synthetic assignment and replay reproduce the original receipts and outcomes, including unchanged picks, ties, gains/losses, exclusions and missing inputs. Predeclare useful difference, distance-matched control, sample, precision and coverage thresholds. A visit or reaction cannot establish profitability; require an independently registered execution-cost study before an execution claim. |

**User check.** Have traders reopen a prior choice, explain what they
gained or gave up, and complete a second review on unfamiliar sessions.
Measure repeat use separately from the outcome comparison. A visit or
reaction alone cannot establish a fill, profit or predictive edge.

### Follow-on decisions

| Deferred option | When to revisit | Boundary |
| --- | --- | --- |
| Strike-by-expiry 3D surface | After 10C, if users still struggle to locate concentrations with the histogram and heatmap | Test an optional view of the same priced cells against the existing two-dimensional views. Keep exact values accessible and distinguish this from the price-by-time scenario landscape. |
| Execution-cost study | After 12D, with an independently registered rule and suitable authorized data | Model timing, executable prices, unfilled orders, slippage and fees separately. Preserve descriptive results. Brokerage execution remains out of scope. |

## Priority And Gate Map

Phases describe dependencies, not delivery dates. Phase 0 and bounded offline
work can overlap. Historical research follows 0 → 1 → 3 (research) → 5;
live delivery additionally requires Phase 2 before 3 (live). Phase 4 evidence
can progress alongside either branch when its source-specific rights and
point-in-time gates pass. A phase advances on its exit evidence.

| Phase | Outcome | Can proceed without live data? | Primary gate |
| --- | --- | ---: | --- |
| 0 — Now | Prove the customer wedge and qualify or retire the hosted alternative | Yes | Repeated user job, design partners, data-rights path, and paid-pilot intent |
| 1 — Acceptance remaining | Validate clean-machine use of the shipped offline foundation | Yes, with participants | Observed activation and evidence-backed distribution/support choice |
| 2 — Parallel external gate | Certify one narrow recurring ES/Databento operating envelope | No | Credential, entitlement, capture authority, exact-run evidence, and predeclared recurrence |
| 3 | Run a design-partner historical-research or certified-live beta | Yes for authorized historical research | Branch-specific activation, weekly use, workflow replacement, and no severe trust defects |
| 4 — Evidence track | Build the governed evidence moat | Yes with authorized point-in-time history | Licensed corpus, preregistered evaluation, reproducibility, and appropriately narrow claims |
| 5 — Commercial track | Establish a paid descriptive-tool beta for the accepted Phase 3 branch | Yes for the historical offer | Distribution/legal readiness, retention, support load, and positive unit economics; predictive success is not a prerequisite |
| 6 | Expand from proven demand | Depends | Independent symbol/provider evidence and demonstrated user demand |

The recommended counts and thresholds below are hypotheses to predeclare in a
work packet. They are not existing measurements and can be changed before data
collection with a recorded reason.

## Prioritized Feature Candidates

The checkpoint handoff, guided native capture intake, saved-session model
comparisons, flip investigations and blind review are implemented in their
bounded offline scopes. The guides and work packets record their use and
evidence. The [release sequence](#release-sequence) sets delivery order.
The table below tracks validation priorities and remaining candidates.
Reuse existing research, export and lifecycle capabilities before adding
parallel systems.

| Priority | Candidate | Acceptance or demand gate |
| --- | --- | --- |
| P1 | Make one weekly review repeatable | Observe a second unaided dashboard review on fresh sessions. Require correct interpretation of repeat exclusions and evidence of a named workflow replaced |
| P1 | Validate the [gamma persistence heatmap](docs/wind-tunnel.md#gamma-persistence-heatmap) | On ten unfamiliar replays, alternate which view traders use first. Measure time and accuracy identifying the new wall after expiry removal in Persistence and Compare. Record unknowns separately and keep the independent baseline blind |
| P1 | Evaluate the independent baseline | Measure time per arm, prior exposure and outcomes on predeclared sessions. Require the observed job and Phase 4 gates for any empirical claim |
| P1 | Qualify real-user session input | Bounded native captured-session intake is shipped; remaining gates are authorized real-user inputs, source/rights and quality qualification, and a user completing and repeating the named investigation; any additional format needs its own demand and contract decision |
| P1 | Quote freshness and chain bootstrap | Captured health, pricing coverage and accepted-IV ages are shipped. Extend evidence to quote age/spreads and provider bootstrap only when those inputs and an explicit IV policy are available; do not infer quote freshness from an accepted IV timestamp |
| P2 | Attribute multiple input changes | Extend the shipped one-update flip investigation to decompose how expiry, quantity, IV, time and price act together across a selected interval. Require a repeat research task and make interactions explicit |
| P1 | Preserve and compare builds | Retain the executable environment for an old receipt; separately identify original-model reproduction and intentional current-model restatement; fail clearly if unavailable |
| P1 | Contract/session conventions | Declare exercise style, expiry timezone, session/holiday rules, futures linkage and supported approximations; validate authoritative metadata independently |
| P2 | Skew and term-structure stresses | Require usable IV inputs and an explicit surface policy; distinguish observed and assumed regions before moving beyond uniform IV shifts |
| P2 | Quality-aware alerts and one chart handoff | Require observed workflow demand and recurring live scope for live alerts; existing static TradingView export is not a new feature |
| P2/P3 | Small SDK/read-only API, then MCP | Demonstrated developer job and versioned domain semantics; the internal Wind loopback service is a starting point, not a supported public API |
| P3 | Native-versus-proxy comparison | Additional licensed chains, aligned cutoffs and visible basis/model differences; do not assume native inputs predict better |
| P3 | Selected higher Greeks or portfolio P&L | Repeated user task, reliable inputs, contract conventions and independent numerical gates; broad portfolio management requires a separate product choice |

Artifact-grounded assistance remains later work: exact-input citations,
abstention and evidence-ceiling enforcement must precede a natural-language
interface. Generalized AI trade calls, broad symbol/provider growth and
platform breadth do not advance merely because competitors advertise them.

## Phase 0 — Prove The Wedge

**Purpose:** determine whether a recurring job is valuable enough to build
around and whether the hosted alternative deserves a later live pilot. The
local research instrument remains the low-regret lead through Phase 1; this
phase does not make the final product-path decision.

### Questions to answer

- Which level did the trader stop watching the last time extra information
  changed a plan? How did they later decide whether that change helped?
- Does the strongest user want to interrogate and reproduce a structural model,
  or mainly want trusted ES/NQ levels delivered with minimal effort?
- Will that user connect an existing provider account, or do they require data
  bundled into the product?
- Which existing manual step or paid tool would the product replace?
- How much setup, model control, and uncertainty will the user tolerate?
- Is the buying unit an individual trader, a quantitative researcher, a small
  desk, or a developer team?
- Do provider terms permit the proposed display, retention, derived output,
  support, and commercial use?

### Work

Use [Product Validation](docs/product-validation.md) as the canonical study kit.
The following are collection and decision obligations, not another request to
rebuild its templates or concepts.

1. Recruit 12–15 interview candidates split between quantitative/developer
   users and advanced ES/NQ traders. Treat existing personas as hypotheses.
2. Run at least six observed task sessions with the separately frozen
   [October cohort](docs/studies/guided-intake-2026-10-18.md) and participant
   delivery, using its synthetic ES/NQ inputs.
   Ask users to reach a trusted view, explain one level, compare models, save a
   receipt, and replay the session without developer help.
   Run the [separate decision-review task](#first-30-days-of-discovery) on its
   own identified build. Keep outcomes and denominators distinct.
3. Test the prepared comparable-fidelity product concepts:
   - professional local instrument: Today, Explain, Compare, Replay, Review;
   - hosted tactical cockpit: current levels, simple explanation, alert, and
     chart delivery.
4. Record task completion, time to insight, trust questions, install tolerance,
   existing data accounts, workflow replacement, and price reaction.
5. Obtain written answers for the prepared provider/data-rights matrix covering personal and professional
   use, non-display calculation, local retention, derived display, external
   distribution, support access, and termination obligations.
6. Populate and challenge the first-year economics worksheet for bring-your-own
   data, bundled data, and a developer/support product using real quotes and
   observed support effort. Keep exchange fees and support time explicit.

### Exit gate

- Five users commit to a design-partner beta with a named recurring job.
- At least three have legitimate access to the selected historical inputs or,
  for a live offer, will connect an entitled existing data account. Record the
  actual branch; historical access does not establish live entitlements.
- At least two accept a defined paid-pilot offer at a tested price, subject to
  the product and commercial terms becoming available.
- The common recurring job and initial buying-unit hypothesis are explicit;
  feature enthusiasm alone is insufficient.
- The bring-your-own-data lead has a written rights path and plausible unit
  economics.
- The hosted alternative is either retired or qualifies for the Phase 3
  comparator with named users, a rights-feasible delivery method, and explicit
  reasons it could outperform the lead.

### Redirect rules

- If traders want delivery but will not bring data, do not build the hosted
  comparator until commercial data rights and margin are known.
- If researchers value the engine but not a desktop workflow, redirect toward
  a stable SDK plus paid integration/certification support.
- If neither group identifies a recurring job or replacement, stop product
  expansion and keep the project an open research workbench.

## Phase 1 — Distributable Research Foundation

**Purpose:** make the existing offline capability installable, coherent, and
supportable before live beta risk is added. This foundation remains useful as
the user-facing local product or as the inspectable operator/research layer
behind a later hosted product.

The repository-owned 1A–1D work is recorded in the release packets and
[Changelog](CHANGELOG.md), not repeated as an open implementation checklist.
Current command and compatibility contracts live in [First Run](docs/first-run.md),
[Doctor](docs/doctor.md), [Demo Lab](docs/demo-lab.md) and
[Local Support](docs/local-support.md).

### Remaining acceptance

- Preserve both frozen [study builds](docs/study-build.md) and observe the
  original starter, terminal and Wind workflow using the October cohort's
  exact build and frozen [Product Validation](docs/product-validation.md)
  scoring supplement. Record the actual participant environment, assistance, refusals
  and non-starts. Treat subsequent build changes as separately identified
  observations; regression tests are not unaided user acceptance.
- Observe a new user installing without a checkout, reaching a correct replay
  insight in under ten minutes, and completing the scoped loop in under fifteen
  minutes without developer help. These are proposed study thresholds, not
  existing measurements. Record failures and assisted attempts.
- Select the commercial distribution channel and supported customer platform
  from Phase 0 evidence. A tested wheel is the technical baseline, not that
  product decision. Additional installers, automatic updating or a desktop
  redesign require observed demand and a new packet.
- Confirm that the supported file-based lifecycle and environment-based
  credential procedure fit the selected beta. A platform credential-store
  implementation, licensed captures/session-store lifecycle, database or
  generalized migration framework is a separately routed need, not implied
  support for every local file.

Phase 1's engineering acceptance does not complete its real-user acceptance.
Close the phase only after those observations and the scoped distribution/
support decision; retain the external Phase 2 live gate independently.

## Phase 2 — Narrow Live ES Certification

**Purpose:** establish a bounded, recurring live operating envelope before
asking design partners to depend on the product.

This phase requires explicit credential, entitlement, data-owner, retention,
and research authority. It can run in parallel with Phase 1 but cannot be
declared complete from offline evidence.

### Work

1. Route the exact-run authority and select the canonical ES multiplier,
   versioned policy, credential/entitlement scope, and declared read-only
   observation window.
2. Before running or reviewing the first observation, accept and freeze the
   prepared [GEX-LIVE-002](docs/work-packets/GEX-LIVE-002.md) population, exact
   windows, failure tolerance, retention and promotion logic. Preparation does
   not supply execution authority.
3. Run the existing `databento-certify` path and retain redacted successes and
   failures. Classify authentication, entitlement, coverage, payload, temporal,
   lifecycle, and policy failures separately.
4. Measure actual chain breadth, freshness, event ordering, IV path, OI state,
   restart behavior, shutdown, and any observed disconnect/recovery behavior.
5. Add watchdog, restart recovery, state resynchronization, and visible degraded
   modes only where observed evidence identifies the need.
6. Define the exact supported symbol, session, provider version, configuration,
   entitlement scope, fallback policy, and operator response for the first beta.
7. Decide separately whether any live capture may be retained for research. A
   provider connection does not grant capture or redistribution rights.
8. After the recurrence gate passes, route a versioned readiness-promotion
   decision that binds the accepted observation population, policy identity,
   provider and SDK versions, environment, supported scope, and unresolved
   limitations. Update the provider registry, documentation, and regression
   tests together; a passing certification report cannot promote readiness by
   itself.

### Exit gate

- A redacted exact-run report passes the versioned ES policy for its declared
  environment and window.
- Recurring observations satisfy the predeclared promotion rule; failures are
  retained and explained rather than removed from the population.
- No silent fallback, stale state, wrong multiplier, cross-contract
  contamination, or unexplained loss is observed in the accepted envelope.
- Failure and restart behavior have bounded evidence. An unobserved reconnect
  remains unclaimed.
- A reviewed promotion record links the accepted recurrence evidence to the
  exact registry, documentation, and test changes that establish the new
  readiness state.
- `live-certified` names the exact scope and unresolved limitations. It does
  not imply provider-wide reliability, predictive value, execution quality, or
  profitability.

### Stop conditions

- If required OI, IV, or chain coverage cannot support the selected job, narrow
  the job or change the source; do not weaken the evidence label.
- If licensing prohibits the needed live use, retain offline certification and
  stop that live commercial path until a lawful alternative exists. A different
  authorized historical offer must satisfy its own rights and beta gates.
- If recurring reliability cannot be demonstrated, do not expose the path as a
  supported live beta.

## Phase 3 — Design-Partner Workflow Beta

**Purpose:** determine whether supported inputs become a repeated user
workflow. Select and declare one branch before recruiting or measuring the
beta. Both require Phase 0 and observed Phase 1 acceptance:

- **Historical research:** authorized historical inputs, explicit quality and
  point-in-time limits, a complete checkpoint → inspect → stress → reproduce →
  review workflow, and retained environment/input identity. Recurring live
  certification is not an entry requirement.
- **Live cockpit:** the accepted Phase 2 operating envelope in addition to
  the workflow, recovery and user commitments below. Historical beta success
  cannot waive that gate.

### Work

- Before onboarding a design partner, establish a signed beta agreement,
  privacy notice, explicit consent for any optional telemetry, data-handling promises,
  risk disclaimer, security/vulnerability path, support limits, and incident
  contact. Phase 5 can harden these for paid scale; it cannot introduce them
  after beta use begins.
- Deliver the branch's primary workflows: inspect/Today, Explain, Compare,
  Replay and Review. Historical research must accept the selected user input
  and preserve an immutable checkpoint; Review can begin with daily evidence
  packs. Bundled synthetic examples alone do not establish recurring value.
- Use the [Model Agreement](#0110-model-agreement) checks to verify that
  users can distinguish agreement on a wall from agreement on sign, spot
  missing inputs and trace each conclusion to its own quantity source.
- For a live branch, add local rule-based alerts that carry provider, model, as-of, quality, and
  readiness provenance. A degraded feed suppresses or clearly downgrades an
  alert according to a predeclared rule.
- Build one integration only if Phase 0/observed use identifies it as necessary.
  Prefer a local file or webhook/chart bridge before another charting surface.
- For live delivery, add background operation, bounded recovery, user-visible
  incident state and redacted diagnostics. Historical research instead needs
  reliable local input, save/open and fresh-process reproduction paths.
- Measure activation and workflow use through observed sessions and weekly
  reviews first. If needed, add opt-in, privacy-safe product analytics;
  never collect raw market data, credentials, private research, or trade/account
  activity by default.
- If Phase 0 keeps the hosted alternative viable and written data rights permit
  it, run a parallel four-week concierge or simulated-delivery cockpit pilot
  with a comparable cohort and the same activation, repeated-use, replacement,
  and willingness-to-pay measures. Do not centralize raw licensed data merely
  to run the comparison.
- Run structured weekly reviews with design partners and preserve requested
  features separately from observed workflow failures.

### Exit gate

- Every participant has the applicable beta agreement; telemetry consent is
  required only when optional telemetry is enabled. Non-consenting users can
  participate with observed sessions and reviews. Support, incident, security,
  risk, and data-handling commitments were usable throughout the pilot.
- At least five design partners use the product weekly for four consecutive
  weeks.
- At least 80% install and reach the selected branch's supported source without
  developer intervention.
- Median launch-to-trusted-view is under five minutes after setup: a selected
  historical checkpoint for research, or a live view within accepted scope.
- At least three users say it replaced a named manual step or paid-tool
  workflow and demonstrate that replacement during observation.
- At least two users agree to a paid beta for the same defined product.
- No unresolved high-severity defect can misstate source, freshness, contract,
  model, or recovery state.

### Product decision

Record whether the accepted local offer is historical research or live
delivery. Its commercial offer cannot imply capabilities of the other branch.
If the hosted-cockpit pilot qualified and ran, compare its results with the
local beta while disclosing different data/operating scope. Choose the hosted
path only if its activation, four-week retention,
and willingness to pay are materially stronger and the data-rights economics
remain viable. Continue locally only when the local beta meets its own gates.
If Phase 0 retired the hosted alternative or its rights gate prevented a pilot,
decide between continuing the validated local product and narrowing/stopping;
do not assume evidence from an unrun comparison.

- **Local wins:** retain the current product vision and use the local-path
  commercial offer in Phase 5.
- **Hosted wins:** stop before commercial build-out, update the product vision
  and this roadmap, and route a hosted architecture/data-rights/privacy/support
  packet. The Phase 5 local offer does not apply until it is replaced by an
  accepted hosted plan.
- **Inconclusive:** extend or narrow the beta; do not start commercial scale
  work merely to force a decision.

## Phase 4 — Governed Evidence Moat

**Purpose:** learn what the models describe and whether any narrow outcome claim
survives point-in-time evaluation.

Rights-authorized historical research can begin without Phase 2 when the
source's retention, derived-use and point-in-time gates pass. Live collection
can begin during Phase 2 only after the applicable capture gate passes. This
evidence track can continue alongside Phase 5. A paid
descriptive research tool does not require a successful predictive study;
predictive or execution claims do require their corresponding evidence.

### Work

- Build a licensed corpus spanning volatility, expiry, event, overnight, trend,
  range, and data-quality regimes.
- Add an indexed catalog only if observed search or scale needs exceed the
  existing stores. Keep it rebuildable from canonical artifacts and test any
  required migrations, backup/restore, retention, and deletion separately.
- Register immutable train, calibration, and untouched test identities before
  evaluating outcomes.
- Apply the [Research Governance](docs/research-governance.md) distinction
  between source registration and point-in-time evaluation eligibility. Prove
  source-specific availability at the declared cutoff before empirical use;
  corpus integrity alone cannot establish that eligibility.
- Externally sign or anchor corpus and manifest identities. Existing unkeyed
  hashes establish internal consistency, not source authenticity or historical
  immutability.
- Compare OI, raw-volume, and directionalized-volume models on identical
  sessions. Add a licensed participant-attribution model only if its fields and
  rights establish the claimed semantics.
- Predeclare horizons, coverage floors, costs, missing-data treatment,
  multiplicity controls, and promotion criteria.
- Publish descriptive stability and disagreement first. Preserve null,
  negative, unresolved, and failed-data results.
- Keep the [paired visit and reaction studies](#0120-personal-edge-validation)
  separate. Distinguish maximum favorable and adverse excursion, fixed-horizon
  move, rule-based execution and account return.

### Exit gate

- A clean machine reproduces every published artifact from authorized inputs
  and registered profiles.
- The untouched test period remains untouched until the declared decision
  point; all model changes after inspection receive a new evaluation identity.
- Coverage and statistical adequacy are reported before interpretation.
- Claims are promoted only to the narrow level supported by the evidence.
- If no predictive edge survives, the product remains an explainable
  market-structure instrument and does not become a signal service.

## Phase 5 — Paid Commercial Beta

**Purpose:** test whether product value exceeds distribution, data, and support
costs without weakening the evidence contract.

Entry requires the accepted Phase 3 product decision, the supported inputs and
workflow for that branch, and the commercial requirements below. A historical
research or developer-support offer can enter without recurring live
certification; it must have an authorized input/rights path and cannot market
live support. A live offer additionally requires the accepted Phase 2 scope.
Phase 4 may still be in progress; its unmeasured outcomes remain unclaimed.

### Local-path offer hypothesis

This offer applies only if the Phase 3 decision selects the local professional
product. A hosted decision requires a replacement commercial plan before this
phase begins.

- Keep the MIT offline research kernel available.
- Test paid value in guided setup, supported historical investigation,
  automation/integration, governed local evidence storage, reproducibility,
  updates and support. Signed distribution or supported live operation/alerts
  enter the offer only when demand and their separate acceptance gates pass.
- Use bring-your-own credentials first. Treat bundled or hosted data as a
  separate business decision requiring written provider and exchange authority.
- Do not make previously MIT-licensed code scarce retroactively; any future
  proprietary module needs a deliberate boundary and user-visible value.

### Work

- Convert the beta agreement, privacy/telemetry notice, data-handling promises,
  support limits, incident process, and risk disclaimer into production-facing
  commercial terms; add refunds and vendor obligations and obtain the
  appropriate professional review.
- Add payment and entitlement only after Phase 0 and Phase 3 price evidence.
- Operate the release, update/rollback, support, and local-data lifecycle accepted
  in Phase 1; harden signing, channel access, vulnerability response, and incident
  operations for the selected commercial offer.
- Measure activation, active use, retention, cancellation reason, support time,
  infrastructure, vendor fees, payment costs, and refunds.
- Keep marketing claims linked to the live, empirical, and commercial evidence
  that actually supports them.

### Exit gate

- Ten paying pilots use the same supported offer.
- At least 60% remain active through eight weeks.
- Activation onto the offer's supported historical input or live provider is
  under fifteen minutes for the median new customer; report the branch and
  do not combine unlike activation populations.
- Support burden remains below thirty minutes per customer per week after the
  first two weeks.
- Gross contribution is positive after provider, distribution, payment,
  infrastructure, refund, and support costs.
- No commercial claim exceeds the declared provider, model, or outcome evidence.

These are pilot thresholds, not a forecast of market size or revenue.

## Phase 6 — Expand From Proven Demand

Expansion is a sequence of separate gates, not a bundle:

1. **NQ:** certify independently with its multiplier, contract family, chain
   coverage, sessions, and policy. ES evidence cannot certify NQ.
2. **Supported local service:** stabilize the domain contract around observed
   developer needs before promoting the existing private Wind loopback service
   into a public headless/WebSocket contract.
3. **REST or MCP:** add the interface users actually request while preserving
   the same provenance and rights controls. Do not expose raw licensed data by
   accident.
4. **Second integration:** choose from demonstrated user workflow, not vendor
   logo count.
5. **Multi-symbol scan:** rank structural change only across provider paths
   with comparable certified coverage and quality.
6. **Research teams:** share rights-cleared derived artifacts, manifests, and
   evaluation results; keep credentials and raw licensed inputs local unless a
   separate agreement permits central handling.
7. **Higher Greeks:** add vanna, charm, delta exposure, or scenario P/L only
   when the chosen user job requires them and independent numerical/evidence
   gates exist.
8. **Additional futures complexes:** evaluate rates, metals, or energy one
   contract family at a time. Liquidity, expiry, multiplier, exercise, and data
   semantics require their own policies.
9. **Evidence-aware assistance:** allow natural-language explanation over
   authorized local artifacts only after citations, abstention, and proof-ceiling
   enforcement are testable. Do not create automated trade calls.
10. **Hosted delivery:** centralize derived or raw data only after written
    rights, privacy, support, reliability, and unit economics justify it.

## Big bets

These are options for discovery, ordered by proximity to the proposed job.
Each has a low-cost way to disprove demand before investing in infrastructure.

| Bet | What the user could do | Smallest test and reason to stop |
| --- | --- | --- |
| 1 · Blind indicator challenge | Put personal pivots, opening range, native gamma and an authorized mapped level into a common format. Choose a level before the source is named. Reveal which label changed the decision when the price stayed the same. | Use anonymous, manually entered levels on synthetic cases. Randomize label disclosure with honest source labels. Stop if users cannot act on the distinction. Keep source attribution separate from the chart-plus-GEX experiment. |
| 2 · Personal counterexamples | Select a conviction such as “agreement makes a wall more useful.” Reopen similar past setups where it failed, alongside cases where it worked. See the full eligible denominator. | Hand-curate matched examples using only cutoff features. Ask users to specify what would change their rule and test it on unseen days. Stop if matching requires future information or users only want anecdotes. |
| 3 · Replay a model change across my history | Compare the original calculation with a new build or IV policy at every retained cutoff. Show which levels move and which recorded choices lose their original rationale. | Recompute a small authorized set under two pinned builds. Keep the original untouched. Ask a researcher to resolve a real discrepancy. Stop if few decisions are sensitive or no review time is saved. Never invent a revised human choice. |
| 4 · A shared blind session for a desk | A coach assigns identical cases. Everyone commits privately before the group sees where decisions diverged. Each participant can reproduce the case locally. | Use synthetic cases and a facilitator with a simple comparison sheet. Require a second independently scheduled session and a named buyer before building collaboration. Share licensed derivatives only with explicit rights. |
| 5 · Cross-market replication network | Independent researchers run the same signed study locally on separately entitled datasets. Compare permitted aggregate results, including failures, without centralizing raw feeds. | Start with two operators reproducing one synthetic study. Require independent demand, reproducibility, privacy review and explicit output rights before a real pilot. Stop if results cannot be reconciled or legally shared. |

The long-term ambition is to let someone test **any piece of market context**
against the decisions they would otherwise make. Earn that extension with one
credible ES comparison first. Further markets and integrations keep their
Phase 6 prerequisites.

## Cross-Cutting Product Metrics

| Dimension | Measure | Why it matters |
| --- | --- | --- |
| Activation | Time to first replay insight or user checkpoint; time to trusted live view, reported separately | Separates feature completion from user access |
| Decision review | Unique users completing a fresh locked review and revisiting a prior decision in a week, divided by enrolled users that week | Separates repeat learning from reopening the same receipt |
| Information value | Change in observed tests versus the equal-time control, with coverage, distances and uncertainty | Keeps descriptive choices distinct from usefulness and profitability |
| Repeated value | Weekly completion of the chosen recurring job | A product needs habit or repeated workflow replacement |
| Trust | Provenance/staleness defects, suppressed alerts, unresolved data incidents | One silent wrong state can destroy the core promise |
| Research integrity | Reproducibility rate, corpus coverage, split violations, null-result retention | Measures whether the evidence moat is real |
| Reliability | Accepted-window success, freshness, recovery, and clean-stop evidence within exact scope | Prevents “connected once” from becoming a service claim |
| Commercial fit | Paid conversion, eight-week retention, replacement evidence, and cancellations | Tests actual value rather than compliments |
| Economics | Contribution after data, support, distribution, payment, and infrastructure costs | Prevents a popular workflow from becoming an unviable product |

Metric definitions, populations, and observation windows must be fixed before a
phase uses them as a gate.

## Principal Risks And Responses

| Risk | Early signal | Response |
| --- | --- | --- |
| Commodity feature trap | Users compare only walls and price | Lead with dissent, provenance, replay, and receipts; stop chasing panel parity |
| No recurring user job | Interviews produce feature lists but no repeated replacement | Remain a research project or narrow to the SDK/support path |
| Data-rights mismatch | Desired hosted/display use is not authorized or destroys margin | Keep bring-your-own credentials and local processing; narrow the offer |
| Live path instability | Recurrence failures or silent degradation | Do not promote readiness; repair from evidence or change provider |
| False causal certainty | Users interpret GEX as observed dealer inventory or guaranteed support | Make proxy, quality, alternative models, and disconfirmation visible |
| Research overfitting | Results change after test inspection or only wins are retained | Enforce registered splits, new identities, full populations, and null results |
| Support-heavy distribution | Setup and data issues consume the margin | Improve doctor/setup, narrow the supported envelope, or sell higher-touch B2B support |
| Open-core confusion | Paid value appears to hide previously open calculation | Keep the kernel useful and charge for operational layers with explicit boundaries |
| Premature breadth | Higher Greeks, flow, news, mobile, and AI delay the core loop | Require repeated user evidence and a phase gate for every expansion |

## Explicitly Not Now

- Broad equity-options flow or dark-pool aggregation
- Political, news, social, or community feeds
- Automated trade recommendations or brokerage execution
- A mobile-first application
- A centrally hosted raw market-data lake
- A proprietary composite score that hides model disagreement
- Multi-provider or multi-asset breadth before the selected ES input/workflow is supported
- Higher Greeks added solely for competitive checklist parity
- REST, MCP, or numerous chart integrations before the domain contract is stable
- Predictive, execution, or profitability marketing before corresponding evidence

## Immediate Continuation Point

**Planning checkpoint.** The first planned deployment remains
[10A · Session summary](#0100-market-overview). When implementation begins,
limit that increment to the summary and protected chart-first entry. The
three added core workstreams are 0.10 expected-move map (10D–10E), 0.11
confluence (11D), and 0.12 Wind Tunnel validation (12E–12F), in that order
and with the earlier increments intact. Each is ready for a separate work
packet and implementation authorization. No release is in progress; the
roadmap authorizes planning only, not live data collection, purchases,
commercial delivery or implementation.

Follow the [Current Work Order](#current-work-order): recruit and run six
consented observations using the prepared October guided-intake cohort and its
participant-only delivery. Follow [Study Recruitment](docs/study-recruitment.md)
and the frozen [Product Validation](docs/product-validation.md) supplement;
preserve the September 20 study and October full kit unchanged. Record
assistance, non-starts, failed attempts and trust defects. Use those observations
to qualify the shipped native captured-session path and choose the next bounded
engineering slice; neither the rest of the candidate list nor a commercial launch is
implicitly authorized. Product selection remains in the applicable Phase 3
branch.

In parallel, prepare the [separate weekly decision task](#first-30-days-of-discovery).
Keep the original build and study materials intact. The first deliverable is
an observed comparison of the current workflow with the user's own review
routine, including reasons to abandon the product.

Separately, obtain owner approval for the prepared ES observation population
and use [Live Population Preparation](docs/live-population-prep.md) to validate
the frozen plan before any authorized live run. Offline product completion
does not supply credentials, data rights or live-readiness evidence.

The [deployable increments](#deployable-increments) define release scope.
Contributor-sized offline tasks remain in [Good First Issues](docs/good-first-issues.md).

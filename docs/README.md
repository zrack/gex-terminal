# Documentation Map

This index routes each topic to one canonical document. Keep summaries and links
outside the owning document; do not copy full command references, contracts, or
status checklists into multiple files.

The usage guides describe the current source. Dated studies, work packets and
ADRs retain their original build identities and evidence. The frozen October 18
study covers its identified build. Later pricing, flip investigation and blind
review changes need their own evidence. Current
screenshots and diagram provenance are indexed in [Visual Assets](../assets/README.md).

## Canonical Ownership

| Topic | Canonical document | What belongs there |
| --- | --- | --- |
| Project front door | [README](../README.md) | Positioning, evidence boundary, install, quick start, and links to detailed guides |
| Current system | [Architecture](architecture.md) | Repository map, component responsibilities, runtime flows, state ownership, and verification map |
| Application health | [Application Review](application-review.md) | Latest dated state assessment, open review findings, reproductions, and verification limits |
| Setup and interface review | [Deployment And Terminal Experience Review](deployment-ux-review.md) | Dated setup and screen findings, implemented responses, captured views and remaining experience limits |
| Planned work | [Roadmap](../ROADMAP.md) | Now/next/later sequencing, dependencies, and exit criteria for work not yet shipped |
| Shipped history | [Changelog](../CHANGELOG.md) | Released or merged capabilities and version history |
| Durable direction | [Product Vision](product-vision.md) | Target users, product outcomes, and non-goals without implementation status |
| Market evidence | [Competitive Analysis](market-analysis.md) | Dated competitor/persona evidence and implications; not active delivery status |
| Customer validation | [Product Validation](product-validation.md) | Interview/tasks, matched-fidelity concepts, scorecard, rights questions and assumption-based economics |
| Study build handoff | [Study Build](study-build.md) | Exact source/wheel/runtime and frozen materials, automated rehearsal and build-record routing |
| Dated study build evidence | [October 18 guided-intake build](studies/guided-intake-2026-10-18.md) and [September build](studies/offline-first-use-2026-09-20.md) | Separate immutable cohort identities and technical rehearsal results; no private participant records |
| Recruitment and scheduling | [Study Recruitment](study-recruitment.md) | Blank sources, participant-only delivery, consent choices and private organizer workflow |
| Dated participant delivery | [October 18 delivery amendment](studies/participant-delivery-2026-10-18.md) | Exact participant/organizer archive identities and packaging evidence; no observed outcomes |
| Install and first use | [First Run](first-run.md) | Reviewed wheel setup, Terminal/Wind Tunnel/Both starter, guided journey and package lifecycle |
| Weekly review | [Decision ledger](decision-ledger.md) | Session counts, original choices, private notes and recovery |
| Independent levels | [Personal baseline](personal-baseline.md) | Price-only chart, second look, saved decisions and verification |
| Research workspace | [Workspace guide](workspace.md) | One launch, saved sessions and recent decisions |
| Market Wind Tunnel | [Wind Tunnel](wind-tunnel.md) | Browser scenarios, frozen Terminal checkpoint handoff, sampled search and reproducible experiments |
| Expiry concentration | [Gamma persistence heatmap](wind-tunnel.md#gamma-persistence-heatmap) | Compare modeled strike exposure with and without the nearest expiry |
| Saved flip investigations | [Saved Session Flips](wind-tunnel.md#investigate-saved-session-flips) | Timeline markers, contract contributions, driving-update removal and paired investigations |
| Blind Replay Review | [Blind Replay Review](wind-tunnel.md#review-a-saved-flip-blind) | Committed reads, 30-minute outcomes, independent paired reviews and receipt reproduction |
| Blind Replay Study | [Blind Replay Study](wind-tunnel.md#blind-replay-study) | Locked calls, 30-minute outcomes, baseline scoring, miss evidence and reproducible saved-study comparisons |
| Saved ES or NQ decision briefs | [Decision brief](wind-tunnel.md#saved-es-or-nq-decision-brief) | Freeze a level and commit an attention decision and a 30-minute price-test call |
| Level Watchlist | [One saved flip](wind-tunnel.md#saved-es-or-nq-level-watchlist) · [Two saved sessions](wind-tunnel.md#compare-two-saved-flips-in-level-watchlist) · [Receipts](exports.md#level-watchlist-receipts) | Pick by distance, inspect wall drivers and score each locked Watch against closest. |
| Saved ES or NQ Watch/Pass scorecards | [One pass](wind-tunnel.md#saved-es-watchpass-scorecard) · [Two passes](wind-tunnel.md#two-pass-es-scorecard) · [NQ launch and receipts](wind-tunnel.md#saved-nq-scorecards) · [ES/NQ comparison](wind-tunnel.md#compare-es-and-nq-scorecards-side-by-side) · [Compare two session sets](wind-tunnel.md#compare-two-saved-scorecard-sets) | Compare a fixed Watch allocation with the closest walls or measure which swaps caught an additional test after seeing GEX |
| Model comparisons | [Model Comparison](model-comparison.md) | Side-by-side default/directionalized results, price/IV/time grid, exact values and separate CLI artifacts |
| Documentation visuals | [Visual Assets](../assets/README.md) | Current synthetic screenshots, architecture diagrams, capture settings, image hashes and archived concepts |
| Offline diagnosis | [Doctor](doctor.md) | Preflight checks, exit codes, privacy and diagnostic limits |
| Local support and recovery | [Local Support](local-support.md) | Shareable diagnostics versus private backup, whole-artifact retention, recovery and credential/uninstall boundaries |
| Normalized provider contract | [Market-Data Adapters](adapters.md) | Message shapes, quantity semantics, provider readiness, and adapter extension rules |
| Model meaning | [Model Assumptions](model-assumptions.md) | Equations, pricing models, units, position proxies, levels, and limitations |
| Model evidence | [Model Validation](model-validation.md) | Numerical oracles, deterministic gates, provenance, and proof ceiling |
| Databento mapping | [Databento Fixture Mapping](databento-fixtures.md) | Provider-specific requests, record mapping, certification policy, and lifecycle evidence semantics |
| Databento credit setup | [Databento Credit Trial](databento-credit-trial.md) | Private API-key setup, cost-previewed historical ES/NQ downloads, and local dashboard replay |
| Offline provider evidence | [Offline Validation](offline-validation.md) | Replay, temporal, adversarial, and scripted-lifecycle checks plus their proof ceiling |
| Study feasibility | [Validation path](validation-path.md) | Interrupted studies, practice kit, historical audit, methods and decision |
| Offline ES research | [Maps and validation](offline-research.md) | SPX and ES inputs, model agreement, confluence, calibration and study locks |
| Capture safety | [Capture Governance](capture-governance.md) | Pre-capture rights, retention, redaction, research-use decisions, and logging safeguards |
| Tradovate raw evidence | [Tradovate Raw-Payload Capture](tradovate-capture.md) | Read-only bounded ES/NQ collection, private output, omissions, review and actual-payload validation gate |
| Live observation preparation | [Live Population Preparation](live-population-prep.md) | Offline population preregistration, canonical identities, full-result accounting, and external authority gates |
| Research authority | [Research Governance](research-governance.md) | Model profiles, manifests, corpus gates, split identity, and evidence ladder |
| Contribution workflow | [Contributing](../CONTRIBUTING.md) | Setup, verification commands, development rules, and pull-request checklist |
| Offline CI evidence | [Offline CI](offline-ci.md) | Verification matrix, synthetic artifact inventory, failure accounting and retained build identity |
| Change governance | [SAED Adoption Profile](SAED_ADOPTION_PROFILE.md) | Change rigor, authority, invariants, active-packet rules, and release evidence |
| Security | [Security](../SECURITY.md) | Credential handling and vulnerability reporting |

An active work packet under `work-packets/` owns the status of its authorized
change. [GEX-WIND-REVIEW-001](work-packets/GEX-WIND-REVIEW-001.md) records the
saved flip investigation, comparison and blind review scope and integration
conditions. Closed [GEX-TRADOVATE-CAPTURE-001](work-packets/GEX-TRADOVATE-CAPTURE-001.md)
records the read-only raw collector and its offline regression evidence,
integrated through [PR #43](https://github.com/zrack/gex-terminal/pull/43).
Actual ES/NQ collection and validation remain open under issue #4.
Closed [GEX-TRADOVATE-OFFLINE-010](work-packets/GEX-TRADOVATE-OFFLINE-010.md)
records PR #10's bounded offline rework and integration conditions; actual Tradovate payloads remain required
by issue #4. Closed [GEX-DOC-CLOSEOUT-001](work-packets/GEX-DOC-CLOSEOUT-001.md) records
the documentation, recruitment-source and branch closeout slice through
[PR #42](https://github.com/zrack/gex-terminal/pull/42), subject to its final
integration conditions.
Closed [GEX-INTAKE-STUDY-001](work-packets/GEX-INTAKE-STUDY-001.md) records guided
capture intake and the separately frozen current-build study integrated through
[PR #41](https://github.com/zrack/gex-terminal/pull/41).
Closed [GEX-WIND-HANDOFF-001](work-packets/GEX-WIND-HANDOFF-001.md) records the
roadmap reconciliation and offline Terminal checkpoint handoff integrated through
[PR #40](https://github.com/zrack/gex-terminal/pull/40).
Closed [GEX-DATABENTO-035](work-packets/GEX-DATABENTO-035.md) records the
Databento issue #35 correctness fixes and offline verification integrated through
[PR #36](https://github.com/zrack/gex-terminal/pull/36). Credentialed provider
observation remains open.
Closed [GEX-TRADOVATE-ACK-001](work-packets/GEX-TRADOVATE-ACK-001.md) records the
Tradovate acknowledgement-frame repair integrated through
[PR #38](https://github.com/zrack/gex-terminal/pull/38). Issue #4's actual
provider-payload requirement remains open.
Closed [GEX-START-001](work-packets/GEX-START-001.md) owns the unified
offline starter and its bounded process lifecycle; the original `0.6.0` release
identity remains unchanged. Closed [GEX-WIND-001](work-packets/GEX-WIND-001.md) owns the Market
Wind Tunnel release and its final integration conditions. Closed [GEX-UX-002](work-packets/GEX-UX-002.md) records the setup and
terminal experience improvement and its integration conditions.
Closed packets are historical evidence and do not make a roadmap item
active. Closed [GEX-OFFLINE-002](work-packets/GEX-OFFLINE-002.md) owns the offline
verification and maintainer-automation slice. Closed [GEX-STUDY-001](work-packets/GEX-STUDY-001.md) owns the study-build and
documentation slice. Closed [GEX-UX-001](work-packets/GEX-UX-001.md) owns the replay-picker
keyboard repair and its verification. Closed [GEX-OFFLINE-001](work-packets/GEX-OFFLINE-001.md) owns the
offline release record; the closed preflight, support, installation and
research-loop packets own their contributor evidence. `GEX-HEALTH-001` through `005` record
merged correctness repairs. [GEX-LIVE-002](work-packets/GEX-LIVE-002.md) is
prepared only; it grants no live execution authority.
[GEX-LIVE-PREP-001](work-packets/GEX-LIVE-PREP-001.md) owns only the bounded
offline live-population contract that supports that later external gate.

## Start Here By Goal

### Review a decision

1. [Open the workspace](workspace.md) with bundled practice or saved sessions.
2. [Try a chart-first decision](personal-baseline.md#follow-a-synthetic-decision) and see how both levels scored.
3. [Review your week](decision-ledger.md) and save your notes.

### Understand The System

- [Architecture](architecture.md) — layers, data flow, state ownership, and
  verification.
- [Application Review](application-review.md) — current health evidence and
  open correctness/usability findings.
- [Market-Data Adapters](adapters.md) — normalized messages and provider paths.
- [Model Assumptions](model-assumptions.md) — GEX definitions and limitations.
- [Export Formats](exports.md) — snapshot, overlay, comparison, and certification
  artifact formats.

### Work Offline

- [First Run](first-run.md) — wheel installation, **Saved data — Both** for ES/NQ
  full sessions, and the guided research loop.
- [Market Wind Tunnel](wind-tunnel.md) — landscape, scenario comparison, fragility
  search and reproducible synthetic experiments.
- [Saved Session Flips](wind-tunnel.md#investigate-saved-session-flips) — inspect
  and compare modeled changes in saved ES/NQ captures.
- [Blind Replay Review](wind-tunnel.md#review-a-saved-flip-blind) — commit reads
  before revealing later evidence from one or two saved captures.
- [Blind Replay Study](wind-tunnel.md#blind-replay-study) — score blind calls
  across captures and compare two studies from the same or different markets.
- [Watch/Pass and two-pass comparisons](wind-tunnel.md#compare-two-saved-scorecard-sets) — compare two ES or NQ session sets, inspect which changed Watches gained or lost a 30-minute test, and reopen one receipt with the original sets.
- [Model Comparison](model-comparison.md) — default/directionalized views,
  focused strikes and explicit price/IV/time sensitivity cases.
- [Study Build](study-build.md) — freeze a reviewed wheel and materials before
  observed first use; the protocol remains in Product Validation.
- [Study Recruitment](study-recruitment.md) — participant-only delivery, blank
  invitation/consent and private scheduling for six observed sessions.
- [Doctor](doctor.md) — safe text/JSON installation checks without provider I/O.
- [Local Support](local-support.md) — safe diagnostics and private lifecycle.
- [Replay Research](replay-research.md) — choose the right replay or local
  research workflow.
- [Replay Lab](replay-lab.md) — multi-session reports and alert checks.
- [Demo Lab](demo-lab.md) — screenshot and shareable artifact packs.
- [Provider Injection](provider-injection.md) — provider-shaped fixture input.
- [Offline Validation](offline-validation.md) — temporal, adversarial,
  price-action, and position-model checks.
- [Provider Fixture Example](examples/provider_fixture_lab.md) — scorecard
  interpretation.

### Capture And Compare Research

- [Capture Governance](capture-governance.md) — required live-capture policy,
  retention decisions, and logging/redaction safeguards.
- [Tradovate Raw-Payload Capture](tradovate-capture.md) — bounded private provider
  shape evidence before normalization, with explicit access and sharing gates.
- [Captured Sessions](captured-sessions.md) — normalized event files and replay.
- [Historical Session Store](historical-sessions.md) — computed snapshot archive.
- [Research Journal](research-journal.md) — local study entries and comparisons.
- [Research Governance](research-governance.md) — model profiles, experiment
  manifests, corpus registration, batch comparison, and certification gates.
- [Directionalized-Volume Comparison](model-comparison.md) — model separation,
  directional coverage, and comparison semantics.

### Work With Providers

- [Market-Data Adapters](adapters.md) — shared contract and provider selection.
- [Tradovate Raw-Payload Capture](tradovate-capture.md) — prepare and review
  actual ES/NQ raw samples for issue #4 without order operations.
- [Databento Fixture Mapping](databento-fixtures.md) — Databento-specific mapping
  and live-certification boundary.
- [Live Population Preparation](live-population-prep.md) — freeze and validate a
  prospective ES population without contacting a provider.
- [Provider Injection](provider-injection.md) — offline provider-shaped samples.
- [Captured Sessions](captured-sessions.md) — sanitized normalized captures.

### Contribute Or Govern A Change

- [Contributing](../CONTRIBUTING.md) — setup, tests, and pull requests.
- [Code of Conduct](../CODE_OF_CONDUCT.md) — community participation rules.
- [Good First Issues](good-first-issues.md) — bounded starter work.
- [SAED Adoption Profile](SAED_ADOPTION_PROFILE.md) — routing and evidence rules.
- [ADR 008](decisions/ADR-008-multi-batch-study.md) — 12F registration, randomized blocks and global scoring.
- [ADR-001](decisions/ADR-001-offline-research-authority.md) — append-only,
  contract-driven research identity decision.
- [GEX-ORC-001](work-packets/GEX-ORC-001.md) — closed `0.3.0` work-packet record;
  it is not an active packet.
- [GEX-LIVE-001](work-packets/GEX-LIVE-001.md) — closed `0.4.0` pre-live
  hardening and release record; credentialed validation remains external
  follow-on work.
- [GEX-OFFLINE-001](work-packets/GEX-OFFLINE-001.md) — closed `0.5.0` offline
  product integration, verification and release record.
- [GEX-UX-001](work-packets/GEX-UX-001.md) — closed replay-picker keyboard
  repair and real-keyboard regression acceptance; no new release tag.
- [GEX-LIVE-PREP-001](work-packets/GEX-LIVE-PREP-001.md) — closed offline
  preregistration and result-manifest contract; no live execution is authorized.

## Editing Rules

- Keep the README short enough to install and start the app without becoming a
  command manual.
- Keep current implementation detail in architecture and topic guides; the
  README may summarize user-visible capabilities and readiness.
- Put future sequencing only in the roadmap and completed delivery only in the
  changelog or a closed packet.
- Keep dated build identities and rehearsal evidence in study build records;
  the reusable protocol owns scoring, and private participant records stay out
  of the repository.
- Keep detailed normalized payload examples in `adapters.md`; provider-specific
  guides should document mapping differences rather than copy the base schema.
- Keep equations and metric semantics in `model-assumptions.md`.
- Link to a workflow guide instead of repeating its complete command sequence.
- State whether evidence is offline, live, descriptive, predictive, or
  unmeasured whenever that boundary affects a claim.

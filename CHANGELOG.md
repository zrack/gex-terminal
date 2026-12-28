# Changelog

All notable project changes should be recorded here so the README and roadmap
can stay focused on current usage and future direction.

The source/package version is `0.9.0`. Release tags identify verified merged
trees; prior `v0.4.0` remains unchanged. No PyPI publication or hosted GitHub
Release is claimed.

## Unreleased

- Wind Tunnel Overview now charts the [three-model wall comparison and SPX-to-ES projection](docs/offline-research.md#model-agreement-and-confluence) above their tables. Both charts also work with verified local receipts.

- The [Expected Move Map](docs/offline-research.md#expected-move) now plots daily and weekly levels above the table in Wind Tunnel. The chart uses the same verified inputs for synthetic examples and saved receipts.

- [Offline validation path](docs/validation-path.md) adds interrupted-study accounting, a separate practice kit, historical input checks, synthetic methods diagnostics and the historical ES study decision.

- [12F.1–12F.5](docs/work-packets/GEX-12F-SCALE.md) add precision planning, one registration across multiple private files, balanced reviewer views, global scoring and offline replay.

- [0.12 work](docs/work-packets/GEX-12-VALIDATION.md) adds saved ES presets, paired and reaction reports, original-map calibration and separate three-arm offline studies.

- [0.11 work](docs/work-packets/GEX-11-CONFLUENCE.md) compares three models and the same expiry removal, then groups aligned ES levels by distance.

- [0.10 work](docs/work-packets/GEX-10-MAP.md) adds checkpoint Overview, Persistence navigation and offline [SPX maps and ES projection](docs/offline-research.md).

- [Gamma persistence heatmap](docs/wind-tunnel.md#gamma-persistence-heatmap)
  compares signed exposure by strike and expiration. Select a level and remove
  the nearest expiry to see both modeled walls and the remaining exposure.
  Undated contracts and incomplete pricing are flagged. The [illustrated
  example](README.md#which-expiry-holds-up-the-gamma-wall) uses bundled synthetic ES data.
  [Acceptance checks](docs/work-packets/GEX-WIND-PERSISTENCE.md) cover the display and its limits.

## 0.9.0 — 2026-12-12 — Decision ledger

- [Review completed personal decisions](docs/decision-ledger.md) across weeks
  and months. Compare chart-only and gamma-assisted second looks. Separate
  synthetic practice, repeats, pending choices and unknown outcomes.
- Reopen 0.8 receipts in place and append private notes. Export completed
  decisions and notes with `wind-tunnel ledger` and recover them in a new
  workspace with `wind-tunnel restore-ledger`.
- Validate stored chart and observation consistency, withhold incomplete net
  counts and release open case slots after incompatible resume attempts.

## 0.8.0 — 2026-12-12 — Personal baseline

- [Lock a personal Watch](docs/personal-baseline.md) on a price-only chart
  at a Pacific cutoff selected independently of gamma. Use calculated price
  references or a manually chosen level.
- Reconsider with a chart-only or gamma-assisted second look. Preserve both
  rationales, score the same half-hour path and keep incomplete cases unknown.
- Reopen durable decisions and run `wind-tunnel verify-baseline` on their
  original inputs. Existing flip review semantics remain separate.

## 0.7.0 — 2026-12-12 — Research workspace

- Open [one local workspace](docs/workspace.md) for seven research tools.
  Register completed captures once, select by digest and reuse active tools.
- Persist selection preferences and read recent receipts across separate tool
  stores. Preserve independent blind locks and private local origins.
- Existing standalone commands remain available. Keep prior builds to
  reproduce their version-bound Wind Tunnel receipts.

### Included since 0.6.0

<a id="unreleased--level-watchlist-session-comparisons"></a>

### Level Watchlist Session Comparisons

- Choose one wall at a saved ES or NQ flip, inspect its contract drivers, then lock the Watch to reveal 30-minute wall tests and score against closest.
- Compare two distinct captures side by side, including two from the same market. Each Watch reveals independently. One receipt reproduces both decisions from the original captures in either order. [Walkthrough and screenshots](docs/wind-tunnel.md#compare-two-saved-flips-in-level-watchlist)

<a id="unreleased--saved-nq-scorecards"></a>

<a id="unreleased--saved-scorecard-comparisons"></a>

### Saved Scorecard Comparisons

- Compare two saved session sets in either scorecard, including ES/ES and NQ/NQ.
  Each set has its own blind reads, Watch budget and closest-wall baseline.
  Inspect gains and losses and reopen both results from [one receipt](docs/wind-tunnel.md#compare-two-saved-scorecard-sets).

- Compare ES and NQ side by side in either scorecard. Each market locks its own
  budget and reads, exposes its own results, and contributes a complete scorecard
  to one reproducible [comparison receipt](docs/wind-tunnel.md#compare-es-and-nq-scorecards-side-by-side).

- Switch between saved ES and NQ in one window in either scorecard mode. Each
  market keeps its drafts, Watch budget, closest-wall baseline, reveal and
  receipt. [Switch between scorecards](docs/wind-tunnel.md#switch-between-es-and-nq-scorecards)

- Run either scorecard with saved NQ captures. Both reads use the same Watch
  budget and closest-wall baseline. Reopen one receipt to inspect each swap
  and its original 30-minute prices. [Saved NQ scorecards](docs/wind-tunnel.md#saved-nq-scorecards)

<a id="unreleased--es-watchpass-scorecard"></a>

### ES Watch/Pass Scorecard

- Commit an ES distance-only read, revise it after inspecting GEX evidence and
  score each Watch swap against the same 30-minute observations. Both reads
  reopen from one receipt. Swaps with insufficient coverage stay unscored.
  [Two-pass scorecard](docs/wind-tunnel.md#two-pass-es-scorecard)

- Allocate a fixed watch budget across saved ES decision briefs and reveal all
  30-minute price tests together. Compare with the closest walls, inspect
  disagreements and unscored coverage, and reproduce the study from one receipt.
  [Watch/Pass scorecard](docs/wind-tunnel.md#saved-es-watchpass-scorecard)

<a id="unreleased--wind-tunnel-decision-briefs"></a>

### Wind Tunnel Decision Briefs

- Compare the frozen gamma wall, spot price, and effect of removing the driving
  update across two saved ES or NQ sessions. Each brief reveals its observed
  30-minute price test after the operator commits an attention decision and
  forecast. The pair can be saved and reproduced as one receipt.
  [Decision briefs](docs/wind-tunnel.md#saved-es-or-nq-decision-brief)
- View recorded prices against the test band, or compare both revealed paths
  on a shared ticks-from-wall scale.
- Inspect signed GEX changes by contract or strike in flip investigations, both
  comparison panes, and saved decision briefs before committing a call.

<a id="unreleased--es-and-nq-blind-replay-studies"></a>

### ES And NQ Blind Replay Studies

- Compare two saved studies from the same or different markets. Study A and
  Study B use separate capture sets, submissions, and baseline scores with
  one reproducible receipt. [Compare two saved studies](docs/wind-tunnel.md#compare-two-saved-studies)
- Compare saved ES and NQ studies side by side with independent reveal gates,
  scorecards, and miss investigations. Save and reopen one reproducible
  receipt for both capture sets. [Study comparison](docs/wind-tunnel.md#compare-saved-es-and-nq-studies)
- Open saved ES and NQ studies in one Wind Tunnel window and switch with
  **Saved market**. Each capture set retains separate calls, outcomes, scores,
  and reproducible receipts. [Same-window studies](docs/wind-tunnel.md#switch-between-saved-es-and-nq-studies)
- Choose saved NQ captures for a study with the same locked calls, 30-minute
  outcomes, baseline scoring, and reproducible cohort receipt.
  [Saved NQ study](docs/wind-tunnel.md#run-a-saved-nq-blind-replay-study)
- Choose a set of saved ES captures for Blind Replay Study. Run the same blind
  submission and scoring workflow, then reproduce the receipt using the
  original captures matched by checksum. [Saved ES study](docs/wind-tunnel.md#run-a-saved-es-blind-replay-study)
- Submit a complete set of blind calls before seeing any 30-minute outcome.
  Compare your score against an always-holds baseline, inspect missed flips,
  and save, export, or reopen one reproducible study receipt.
  [Blind Replay Study](docs/wind-tunnel.md#blind-replay-study)
- Document synthetic and saved-study workflows, comparison launch flags and
  receipt reproduction. Add synthetic browser captures of the call gate and
  the two-study result. [Visual Assets](assets/README.md)

<a id="unreleased--es-and-nq-flip-investigations"></a>

### ES And NQ Flip Investigations

- Review two saved flips side by side in blind review. Pair two ES captures, two
  NQ captures, or one of each. Commit each read and reveal its outcome
  independently, then save, reopen or export a single comparison receipt linked
  to both original captures. See the
  [blind comparison walkthrough](docs/wind-tunnel.md#compare-two-blind-reviews).
- Open saved ES and NQ flips in the same blind review window, or open one market
  on its own. Switch markets while preserving each review's progress. Commit a
  read to reveal the 30-minute net-GEX sign and observed futures price path.
  Save and reopen each receipt with its original capture. See the
  [blind review walkthrough](docs/wind-tunnel.md#review-a-saved-flip-blind).
- Compare flips from two distinct saved captures side by side. Pair two ES
  sessions, two NQ sessions, or one of each. Inspect each session's contract
  contributions and update-removal result, then save and reopen the pair as one
  receipt bound to both captures. See the
  [flip comparison walkthrough](docs/wind-tunnel.md#compare-flips-across-saved-sessions).
- Switch between saved ES and NQ in one Wind Tunnel window. Flip markers,
  contract contributions, driving-update removal and receipt reproduction use
  the capture checksum for the selected investigation.
- Scan a verified saved ES or NQ capture for net-GEX sign flips and select a timeline
  marker to reconcile the before-and-after exposure by contract. Recalculate
  the later cutoff with the driving event omitted. Saved investigation receipts
  reproduce against the same local capture. See the
  [saved session walkthrough](docs/wind-tunnel.md#investigate-saved-session-flips).

- Inspect both sides of the bundled ES net-GEX sign flip in Wind Tunnel, trace
  the change to contract contributions, and recalculate with the call-volume
  update removed. Save, reopen and reproduce the investigation as a local
  receipt. See [the Wind Tunnel guide](docs/wind-tunnel.md#investigate-the-synthetic-es-flip).

<a id="unreleased--documentation-and-visual-refresh"></a>

### Documentation And Visual Refresh

- Reconcile setup, saved full sessions, pricing models, IV age, comparisons,
  private artifacts and contributor guidance with the current source.
- Refresh the actual synthetic Terminal, replay-picker and Wind Tunnel captures;
  add paired-model and focused-strike views. Refresh both architecture diagrams
  and the two-component social preview with file-level provenance.
- Preserve older visual captures and dated study/build records. Keep historical
  data validation separate from live readiness and observed participant evidence.
- Correct stale security/package and fixture-result examples. This refresh
  changes documentation and visuals, with no pricing or runtime changes.

<a id="unreleased--wind-tunnel-model-comparisons"></a>

### Wind Tunnel Model Comparisons

- Compare the default and aggressor-directionalized proxies side by side from
  one frozen checkpoint, with shared price, IV and time assumptions, matched
  strike axes and separate pricing coverage and exclusions.
- Add isolated-shock presets and an explicit, bounded 54-case sensitivity grid
  per market. Unavailable cases remain distinct from zero; sign and wall
  stability describe only evaluated points, not future market behavior.
- Keep model-comparison requests and results in portable, reproducible local
  receipts. All calculations and chart assets remain offline.
- Allow explicitly supplied saved ES/NQ checkpoints in one workbench. The saved
  starter offers the other registered checkpoint when it remains valid; source
  selection does not download data or request provider credentials.
- Separate captured source health from replay/demo mode. Show accepted-IV age
  beside pricing coverage, with original observation clocks for retained IV,
  explicit unknown ages and capture-precision ambiguity, and scenario model time.
  The five-minute age reference does not change IV validity or pricing selection.
- Add original/scenario futures-price markers and matched **Focused** / **Full
  range** strike charts. Focus changes only presentation; all strikes remain in
  totals and exact-values tables.
- Reuse exact gamma vectors within one bounded calculation request and omit
  redundant contribution rows/checkpoint echoes from browser model comparisons.
  Save full portable receipts from the original input, preserving deterministic
  reproduction and separate model cohorts without provider requests.

<a id="unreleased--full-historical-sessions"></a>

### Full Historical Sessions

- Stream and verify explicit local captures up to 1 GiB / 2 million events,
  replay only a detached verified disk copy, and keep browser intake bounded
  at 4 MiB / 5,000 events. Large-session cancellation releases its spool.
- Expand checkpoint transport to 8 MiB and JSON requests/receipts to 32 MiB
  for full-session detail, retaining 5,000 rows and separate 4 MiB browser intake.
- Load long saved sessions without source-time delays; retain 60× replay for
  short samples. Show the verified time span, event count and selected policy
  in the starter, with a final checkpoint for Wind Tunnel.
- Batch offline compatibility-summary refreshes while preserving every canonical
  event update. Publish a complete accepted prefix before yielding, snapshots
  and checkpoints, and flush on cancellation; ordinary per-event behavior remains.
- Open large frozen sources in Compare and calculate their labeled coarse
  landscape only on request. Preserve valid comparison/coverage on a surface
  failure, and yield between sampled cells for bounded cancellation.
- Add a metadata-quoted, $5-capped full-day ES/NQ acquisition helper with
  immutable plans, fresh cost checks, private progress receipts and no retries.
  Convert native data with a disk-backed causal merge and one consumer across
  midnight; validate raw quantities, identity, pricing and checkpoint receipts.
- Keep downloaded payloads, normalized captures and validation evidence private.
  [Full-day instructions](docs/databento-credit-trial.md#full-trading-day-es-and-nq)
  define the sampled BBO, matched-future and trade-volume scope.

<a id="unreleased--saved-data-starter"></a>

### Saved Data Starter

- Add **Saved data — Both** to fresh reviewed setup choosers, with ES/NQ
  selection and explicit CLI launch or registration-only commands.
- Verify completed normalized captures, retain a private frozen source by symbol
  in the research folder, and reconstruct a fresh final checkpoint on each
  launch without modifying the original capture.
- Apply captured multiplier, rate and fallback DTE to both views, with explicit
  defaults only for missing values and refusal of supplied invalid assumptions.
- Open Wind Tunnel on the final checkpoint while Terminal replays at 60×;
  subsequent selections remain independent. Preserve unpriced exposure and
  use no provider requests or credits.
- Keep existing installed launchers unchanged; a fresh reviewed setup supplies
  the new saved-data choice. [First Run](docs/first-run.md#open-saved-es-or-nq-data)
  owns startup and source-registration instructions.

<a id="unreleased--pricing-coverage-displays"></a>

### Pricing Coverage Displays

- Add visible Terminal and Wind Tunnel coverage panels with priced/selected
  contract and quantity counts, percentages, and explicit complete, partial,
  all-unpriced, empty and unreported states.
- Explain unavailable IV using captured premium bounds and quote inputs in
  details. Preserve unavailable IV and raw quantity; scenario shifts do not
  rewrite the original failed-inversion evidence or fill its exposure.
- Add presentation and browser/Terminal regressions for pricing gaps, retained
  IV, empty selections, rounding and stale-source clearing. Pricing calculations
  and portable result formats are unchanged.

<a id="unreleased--iv-resolution-and-american-futures-pricing"></a>

### IV Resolution And American Futures Pricing

- Replace new Databento 15% IV defaults with qualified earlier same-contract
  observations or explicit unavailable IV. Preserve raw quantity, exclude
  unpriced exposure, and show raw/priced/retained coverage across Terminal,
  exports, comparisons, sensitivity and Wind Tunnel.
- Price confirmed American futures options with a zero-drift early-exercise
  CRR lattice for both IV and call/put-specific gamma. Use adjacent trees and a
  European control variate; test against independent finite-difference values.
- Preserve new pricing provenance through capture/checkpoint/import workflows.
  Historical captures retain their selected model and strict receipt behavior;
  numerical discretization and empirical pricing accuracy remain qualified.

<a id="unreleased--databento-trade-reconciliation"></a>

### Databento Trade Reconciliation

- Preserve a deterministic native trade fingerprint so distinct Databento fills
  sharing a venue sequence accumulate correctly. Continue suppressing exact
  retransmissions and older sequences with a bounded current-sequence cache.
- Preserve the validated identity through guided Wind Tunnel capture import;
  keep internal duplicate evidence out of frozen checkpoints and public
  snapshots. Legacy, cumulative and OI ordering remains unchanged.
- Add synthetic native-SDK and conversion/replay/import regressions. Broader
  private ES/NQ samples validate both sides across weekly, month-end and
  quarterly expirations; IV fallbacks and American pricing approximation remain
  explicitly qualified.

<a id="unreleased--sparse-side-displays-and-pricing-assumptions"></a>

### Sparse-Side Displays And Pricing Assumptions

- Show calls-only, puts-only and empty selected quantities explicitly. Export an
  absent-side wall and an undefined call/put ratio as `null`; omit unavailable
  walls from overlays, and preserve absence in saved-session comparisons.
- Preserve Databento exercise style and CFI through normalized state and frozen
  checkpoints. Surface European-exercise pricing assumptions, configured rates
  and ACT/365 timing in Terminal details, exports and Wind Tunnel results.
  American early exercise remains unmodeled with unmeasured approximation error;
  older captures without style metadata remain explicitly unknown.
- Add sparse-data and model-provenance regressions. Saved ES/NQ validation now
  checks current displays, exports and raw-data re-normalization in addition to
  independent arithmetic and scenario reproduction, without provider requests.
- Keep exact historical Demo Lab reproduction strict when corrected sparse-side
  metrics change decision hashes. The prior-version gate verifies immutable old
  evidence, checks only documented corrections and metadata additions, and
  requires exact reproduction of the corrected current pack.

<a id="unreleased--databento-historical-credit-trial"></a>

### Databento Historical Credit Trial

- Add checkout helpers for private key setup, bounded historical cost previews
  and explicitly acknowledged ES/NQ downloads within declared credits.
- Default historical underlying sampling to interval-end BBO-1s midpoints;
  preserve trade detail and stop safely on cost, record, input or provider errors.
- Convert saved DBN/JSON files to captured sessions for Terminal and Wind Tunnel,
  with offline budget, timing, privacy and capture round-trip regressions.
  See [the operator guide](docs/databento-credit-trial.md) and
  [GEX-DATABENTO-TRIAL-001](docs/work-packets/GEX-DATABENTO-TRIAL-001.md).

<a id="unreleased--read-only-tradovate-raw-collector"></a>

### Read-Only Tradovate Raw Collector

- Add `tradovate-capture` for bounded private contract REST and market-data
  WebSocket evidence before normalization. Require explicit network
  acknowledgement, a valid capture policy, and a new owner-only output directory.
- Exclude authentication and outgoing frames, account for safety omissions,
  retain policy identity and file hashes, bound requests/frames/bytes/time, and
  clean up owned network resources. No order operations are available.
- Disable HTTP redirects and verify the final WebSocket endpoint before sending
  a Tradovate token. Retrieve simultaneous receive/heartbeat failures so raw
  provider exceptions do not escape through orphan-task logs.
- Add offline mocked regressions and an operator guide for separate ES/NQ runs,
  access/rights decisions, private retention, and review before sharing.
  [GEX-TRADOVATE-CAPTURE-001](docs/work-packets/GEX-TRADOVATE-CAPTURE-001.md)
  owns acceptance. Issue #4 remains open until actual ES/NQ payloads are captured
  and validated; Tradovate readiness stays `scaffold`.

<a id="unreleased--tradovate-offline-verification"></a>

### Tradovate Offline Verification

- Rework PR #10 into explicitly synthetic ES/NQ discovery and quote coverage
  through the production adapter, consumer and engine. Replace fixture-only
  checks and add parameter, lifecycle and negative certification regressions.
- Reject malformed numeric parameters and quantities before lossy coercion;
  bound retry delays, preserve complete owned cleanup after background failures,
  and keep raw provider values out of rejection logs and probe errors.
- Tighten probe evidence gates and document implemented mappings, unverified
  aliases and access requirements. Actual sanitized ES/NQ demo or live payloads
  remain required by issue #4; Tradovate stays `scaffold`.
- [GEX-TRADOVATE-OFFLINE-010](docs/work-packets/GEX-TRADOVATE-OFFLINE-010.md)
  owns acceptance and integration of [PR #10](https://github.com/zrack/gex-terminal/pull/10).

<a id="unreleased--documentation-and-recruitment-source-closeout"></a>

### Documentation And Recruitment Source Closeout

- Reconcile architecture and component diagrams with guided capture intake and
  immutable Terminal handoff, including the Terminal-owned listener lifetime.
  Refresh current assessment, roadmap, study routing and dated design evidence.
- Track blank recruitment/consent sources and delivery-generation tools with
  packaging regressions. Record the participant-only delivery amendment while
  preserving frozen application, tasks, study kits and original delivery bytes.
  Actual participant sessions and issue #4's payload gate remain open.
- [GEX-DOC-CLOSEOUT-001](docs/work-packets/GEX-DOC-CLOSEOUT-001.md) owns acceptance.

<a id="unreleased--guided-session-intake-and-current-build-study"></a>

### Guided Session Intake And Current-Build Study

- Open a local complete capture in Wind Tunnel, verify integrity, inspect source,
  time and model assumptions, and freeze a selected capture prefix. Use the
  production consumer and existing opaque portable checkpoint/receipt format.
- Bound uploads and in-memory retention; omit arbitrary private metadata and
  extensions from responses and artifacts. Preserve the previous valid source
  when an inspection fails or is canceled.
- Prepare a separately identified current-build study kit with synthetic ES/NQ
  captures, frozen task/scoring materials, exact wheel/source/dependency hashes
  and blank participant scorecards. Preserve the September study unchanged;
  automated rehearsal does not count as observed participant evidence.
- [GEX-INTAKE-STUDY-001](docs/work-packets/GEX-INTAKE-STUDY-001.md) owns acceptance.
  Issue #4 stays open for actual Tradovate payloads.

<a id="unreleased--terminal-checkpoint-handoff"></a>

### Terminal Checkpoint Handoff

- Press `w` in Terminal to freeze demo/replay state and open Wind Tunnel on
  that exact checkpoint. Capture effective assumptions, the expiry filter,
  source quality and separated quantities without following later events.
- Preserve Terminal's trade-first/OI-fallback selection as an explicit model;
  keep volume, OI and directionalized comparison models independent. Export
  a checkpoint with `--wind-tunnel-checkpoint PATH` and open it with
  `wind-tunnel --checkpoint PATH`; scenario receipts embed the frozen input.
- Keep live capture and issue #4's actual Tradovate payload requirement open.
  [GEX-WIND-HANDOFF-001](docs/work-packets/GEX-WIND-HANDOFF-001.md) owns acceptance.
- Reconcile the roadmap's historical research and live delivery paths, refresh
  the current project/market assessments and retain observed-user gates.

<a id="unreleased--tradovate-acknowledgement-frames"></a>

### Tradovate Acknowledgement Frames

- Preserve market-data events after a successful acknowledgement in the same
  WebSocket frame; process the frame before reporting authorization or
  subscription success, and reject trailing explicit errors.
- Add synthetic frame/session regressions and document their reproduction and
  evidence limits. [GEX-TRADOVATE-ACK-001](docs/work-packets/GEX-TRADOVATE-ACK-001.md)
  owns the repair. Issue #4 remains open pending actual Tradovate ES/NQ payloads.

<a id="unreleased--databento-correctness"></a>

### Databento Correctness

- Replace Databento's deliverable multiplier with validated dollar contract
  units, retaining a visible configured fallback when metadata is unavailable.
- Subscribe to declared ES/NQ quarterly, daily, weekly and month-end option
  products and preserve their actual futures underlying identity.
- Reject undefined OI quantities, preserve reference dates and update actions,
  and invalidate deleted OI without replacing newer-reference observations or
  disturbing trade volume. Add offline regressions including real SDK records.
- [GEX-DATABENTO-035](docs/work-packets/GEX-DATABENTO-035.md) owns this change's
  verification and integration status. Databento remains `live-uncertified`.
- Preserve provider-scoped futures identity through rollover and reconnect,
  quarantining retained old-contract exposure. Reject undefined timestamps and
  preserve nanosecond ordering. Add independent parameter/state tests, fresh
  installed CLI/DBN/terminal verification and a measured provider-path load gate;
  [Offline Validation](docs/offline-validation.md) owns reproduction commands.
- Clear stale terminal metrics, expiry totals, selected quantities and flow
  when a rollover leaves no active contracts; stale snapshot export is blocked.
- Preserve saved identity-free research decision hashes by emitting feed-quality
  identity provenance only when contract, quarantine or rejection evidence exists.

## 2026-09-27 — Unified Starter

- Fresh setup folders offer **Terminal**, **Wind Tunnel** or **Both** through
  one starter, with direct shortcuts retained. Both owns the local Wind Tunnel
  process it starts and stops it when the terminal exits; the two interfaces
  retain independent research state.
- Existing installed launcher bytes, separate research, the original 0.6.0
  setup and the immutable `v0.6.0` tag are preserved. This is a setup-helper
  enhancement using the existing application wheel, without a version bump or
  new tag. [GEX-START-001](docs/work-packets/GEX-START-001.md) owns its acceptance
  and integration status; [First Run](docs/first-run.md) owns usage.

## 0.6.0 — 2026-09-27 — Market Wind Tunnel

### Added

- Packaged offline browser Wind Tunnel with calculated 3D/2D exposure, matched
  scenario comparison, sampled fragility maps, checkpoint selection and bounded
  search across spot, IV, time, expiry and separated position assumptions.
- Immutable experiment receipts with source and calculation identity, local
  save/reopen/export/reproduce workflows and three reproducible synthetic examples.
- A loopback-only service with capability-protected APIs, bounded research
  storage and bundled chart assets; fresh setup folders include a Wind Tunnel
  launcher. See [Wind Tunnel](docs/wind-tunnel.md) and
  [GEX-WIND-001](docs/work-packets/GEX-WIND-001.md) for acceptance status.

- A reviewed-wheel setup helper and local handoff bundle with reusable macOS/POSIX
  launchers, isolated offline configuration, separate research storage, exact
  payload verification and safe reuse/update selection. Python remains required;
  dependency wheels can be included for installation without downloads.
- A focused replay chooser, contextual keyboard help and source/assumption
  details, plus readable essential table columns from 100×32 cells.
- Fixture-specific replay expectations for alert meaning, event timing and
  structural levels, extending identity and report-format checks.
- Linux/macOS verification across Python 3.11/3.12 with retained, bounded
  synthetic reports and previews, build/runtime identity, file hashes and
  explicit failed or missing check outputs. See [Offline CI](docs/offline-ci.md).
- A repeatable maintainer preview-refresh command using explicit synthetic
  inputs and a local provenance manifest. See [Demo Lab](docs/demo-lab.md#contributor-preview).
  [GEX-OFFLINE-002](docs/work-packets/GEX-OFFLINE-002.md) owns verification;
  frozen study materials and external evidence gates are unchanged.

### Fixed

- Table selection now follows the chosen strike through ordinary refreshes.
  Replay choices stay visible while browsing. Saved snapshots have collision-
  resistant filenames and visible destination feedback.
- Generated demo-preview table headings and regime-label layout; the onboarding
  preview uses enough rows to expose its replay choices.
- Replay-picker keyboard routing repair and real-keyboard regression coverage
  for selection/loading from a focused strike table, with normal table and
  overlay controls preserved. [GEX-UX-001](docs/work-packets/GEX-UX-001.md) owns
  acceptance evidence. Live/capture restrictions and replay-writer settlement
  remain unchanged; this is not part of the original `v0.5.0` tag or wheel.

### Changed

- Terminal hierarchy emphasizes four research metrics, instrument/source and
  primary actions with a restrained amber/cyan palette. Compatibility-level and
  quantity labels preserve their proxy meaning; unchanged samples are labeled
  rather than rendered as a misleading full-height trend strip.
  [GEX-UX-002](docs/work-packets/GEX-UX-002.md) owns review and verification.
- Prepared an exact offline study-build handoff with frozen source, wheel,
  runtime, synthetic fixtures and scoring materials; automated rehearsal remains
  separate from observed participant acceptance. [GEX-STUDY-001](docs/work-packets/GEX-STUDY-001.md)
  owns verification and [Study Build](docs/study-build.md) owns the procedure.
- Extended local documentation checks to heading fragments and clarified
  architecture/diagram maintenance and canonical documentation ownership in the
  contributor workflow. Detailed study/build records stay outside the README.
- First-run controls and architecture document conditional picker key ownership;
  the roadmap prioritizes observed offline use on an exact repaired build.
  Automated keyboard checks do not establish unaided customer acceptance.

## 0.5.0 - 2026-09-04 — Offline Research Foundation

### Added

- Offline privacy-safe doctor with text/JSON diagnostics, meaningful exit codes,
  installed-resource checks and a lightweight missing-dependency fallback.
- Dedicated synthetic NQ ×20 schema-v2 replay and a portable 20-artifact Demo
  Lab loop with copied input, separated position models, explicit runtime
  compatibility and verifiable/reproducible review receipts.
- Guided wheel installation and a repeatable disposable install/upgrade/
  failed-upgrade/rollback/uninstall check that preserves research byte identity.
- Redacted local support bundles and private whole-artifact backup, verification
  and restore. Retention requires a matching verified backup, exact plan
  confirmation, staged revalidation and bounded recovery; no real user data was
  deleted during verification.
- Offline prospective live-population plan/result validation with canonical
  policy identity and complete failed/missed-attempt accounting. The supplied
  template intentionally fails until approved declarations are supplied; no
  live execution or readiness promotion is added.
- Prepared customer interview/task kit, comparable paper concepts, rights
  questions and assumption-based first-year economics; no collected customer
  or pricing evidence is implied.

### Fixed

- Terminal refresh callbacks now belong to the dashboard screen and revalidate
  ownership after asynchronous work, preventing render/cache publication after
  shutdown, quit or screen replacement. Resize remains dashboard-bound behind
  overlays. Six deterministic regressions raise the full suite to 425 tests;
  genuine mounted rendering errors remain visible.
- Compact terminal rendering at 140×42 and above, clear guidance below the
  supported minimum, and state-preserving resize coverage.
- Experiment v2 manifests now bind complete specification, profile, input,
  implementation and result identities. Reproduction rejects inconsistent or
  unsupported metadata and nonempty output targets; legacy v1 verification is
  explicitly partial rather than silently promoted.

- Numeric configuration now fails closed across environment, direct construction
  and CLI/UI replacement, with secret-safe errors and stale-threshold guards.
  Offline injection/fixture reports now label replay origin and no-network
  evidence instead of live connection health.

- Replay reports now create analytical transitions only for accepted consumer
  updates, align snapshot time with model as-of, and separate raw input audit
  timestamps from accepted-state chronology. Untimed input is explicitly
  processing-time evidence, not observed market time.

- Replay selection now settles the previous CLI writer before resetting state;
  active fixed-delay/event-clock streams cannot contaminate a replacement
  session. Failed writers block replacement and remain visible at shutdown.

- Bound bundled replay workflows to catalog instrument identity and rejected
  unsupported symbol labels on the seeded ES demo. Snapshot exports now
  distinguish the configured fallback multiplier from actual selected-contract
  multipliers, including heterogeneous inputs.

### Changed

- Accepted offline engineering through PR #25 after independent review, four
  hosted checks and 419 tests on clean merged main. Closed contributor packets
  while keeping customer activation, rights and live observations open.
- Reprioritized the roadmap around application correctness, offline preflight,
  reuse of existing research packs, and one usable installation path; corrected
  phase dependencies and separated commercial and empirical research tracks.
- Refreshed the application health review with repair evidence and remaining
  customer/live boundaries. Shipped work is removed from the roadmap's active
  implementation checklist; README links to canonical guides and architecture.
- Corpus verification explicitly labels point-in-time evaluation eligibility
  not assessed; registration integrity is not empirical-research approval.
- Source distributions include canonical docs, maintainer lifecycle checks and
  referenced assets, without local credentials or generated research packs.
- Refreshed the September 2026 competitive landscape with Nightglass,
  GammaTape, FlashAlpha, current industry evidence, a narrower native-futures
  positioning, and a gated path from research kernel to commercial product.
- Expanded the product vision and roadmap around a bring-your-own-data desktop
  hypothesis, a comparable hosted-cockpit alternative, customer validation,
  distributable offline workflows, bounded live certification, design-partner
  evidence, governed outcome research, and commercial exit criteria.
- Updated GitHub CI to the Node 24-based `actions/checkout@v7` and
  `actions/setup-python@v7` releases after the hosted runner reported the older
  Node 20 action runtimes as deprecated.

## 0.4.0 - 2026-08-31 — Pre-Live Certification Hardening

### Added

- Versioned, fail-closed ES and NQ Databento certification policies with
  canonical multipliers, explicit chain/freshness/sequence/IV thresholds, and
  observed-versus-required report checks.
- Databento certification report schema v2 with distinct transport,
  target-identity, chain-ingestion, quantitative-input, and open-interest
  results plus an explicit evidence ceiling.
- Optional live `statistics` request and open-interest normalization with
  observed, unavailable, unsupported, entitlement-denied, and not-requested
  states that remain separate from trade volume.
- Scripted Databento lifecycle coverage for request failures, provider errors,
  malformed records, reconnect callbacks, post-reconnect frames, cancellation,
  disconnect completion, and bounded shutdown.
- Warning-level default process logging, configurable validated log levels, and
  central recursive redaction for secrets, sensitive identifiers, and labeled
  private payload fields.
- Versioned live-capture policy validation for rights, retention, redaction, and
  research use. Captures retain only policy identity; captured-session corpus
  registration requires an exact matching approved policy, matching rights and
  redistribution metadata, and verified redaction.

### Changed

- Reorganized documentation ownership: the README is now a concise user front
  door, architecture owns system structure, the roadmap contains only planned
  work, and `docs/README.md` routes each technical and research topic.
- Closed the repository-owned implementation work packet after contributor and
  closeout pull requests, branch and merged-tree gates, and release tagging.
  The immediate roadmap is now limited to credentialed exact-run evidence and
  predeclared recurrence; no credentialed run or readiness promotion is
  claimed.
- Databento subscription diagnostics now call SDK return values local request
  IDs rather than provider acknowledgements and use actual records/errors for
  observation evidence.
- Trade-schema venue sequence discontinuities and duplicates are descriptive;
  the certification integrity gate uses provider maybe-bad-book flags and
  observed out-of-order values.
- Databento shutdown now bounds awaitable stop implementations and
  `wait_for_close`, records failures, and uses a termination fallback without
  claiming a clean stop.

### Security

- Live capture now fails before provider connection when no valid capture
  policy is supplied.
- Log and certification paths sanitize configured credentials, bearer tokens,
  account/subscription identifiers, and recursively labeled sensitive values.

## 0.3.0 - 2026-08-19 — Offline Research Certification Workbench

### Added

- Offline Databento JSON/JSONL/DBN record replay through the live record handler,
  plus a twelve-case adversarial software certification matrix.
- Descriptive saved-price-action evaluation with chronological data splits and a
  point-in-time OI/raw-volume/directionalized model comparison.
- Versioned model-profile and experiment-spec contracts, reproducible manifests
  with input/profile/semantic-result digests, and fail-closed reproduction.
- Append-only hash-chained research-corpus registration with source integrity,
  immutable dataset/split identity, rights, redaction, outcome, and cost fields.
- Batch day/expiry/DTE-layer comparisons that preserve position-source
  separation and leave low-coverage directional results unscored.
- Model-property, provider-fault, and generated-chain performance certification
  reports with explicit budgets and offline evidence ceilings.
- Canonical provider-readiness states separate from runtime connection state.
- SAED 1.3 repository adoption profile, routed work packet, research governance
  guide, decision record, and current architecture diagram.

- Optional schema-v2 aggressor-side and direction-source provenance for
  incremental trade volume, including Databento trade-side fixture mapping.
- A parallel aggressor-directionalized volume GEX model with explicit coverage,
  unknown-volume, participant/open-close limitations, and unchanged default
  model behavior.
- JSON, CSV, and Markdown model-comparison reports with regime/strike sign
  agreement, wall distances, strike rank correlation, normalized profile
  distance, and an explicit `unmeasured` predictive-validity ceiling.
- A bounded Black-76 implied-volatility inversion with no-arbitrage checks,
  deterministic bisection, and per-tick price, futures-midpoint, time, rate,
  convergence, and error provenance.
- Mixed-schema Databento live ingestion for ES/NQ definitions, option trades,
  and continuous-futures `mbp-1` quotes, plus a redacted, fail-closed
  `databento-certify` transport/chain/model-input report.

### Changed

- Black-76 IV inversion now requires an aligned futures midpoint and records its
  age and maximum permitted age. Stale, future-dated, crossed, incomplete, and
  wrong-contract inputs fail closed; Databento trade sequences are preserved.

- Schema-v2 `iv_source` now distinguishes provider IV, Black-76-inverted IV,
  and configured fallback IV. Only configured fallback values degrade IV
  quality accounting.
- Live Databento documentation now distinguishes the optional SDK from the base
  install, states ES/NQ multiplier requirements, and documents the fail-closed
  certification exit status.
- Terminal and documentation semantics now say `GEX Proxy Regime` and
  `live-uncertified`; neither a runtime `LIVE` state nor a proxy calculation is
  presented as provider certification or observed dealer inventory.

## 0.2.0 - 2026-08-04

### Added

- Normalized message schema v2 with provider-scoped contract identity, strict
  timezone-bearing event time, expiry and instrument class, incremental versus
  cumulative volume semantics, position source, and optional per-contract
  multiplier; schema v1 remains supported.
- First-class `all`, `0dte`, and exact-expiry filtering in configuration, CLI,
  consumer state, exports, and the terminal `x` control.
- Black-76 gamma for futures options, Black-Scholes with carry support for
  equity/index options, and per-contract DTE/multiplier pricing before
  same-strike aggregation.
- Separate strike-profile flip and nearest-neutral outputs, with the historical
  `zero_gamma` field retained as a documented compatibility alias/fallback.
- Append-only captured-session schema with header/event/footer records,
  per-message and aggregate unkeyed SHA-256 consistency checks, crash-visible
  `.partial` files, atomic finalization, event-time replay, speed/gap controls,
  session-store inventory, and journal ingestion.
- Bounded `model-evidence` JSON/Markdown reports with independent
  Black-Scholes/Black-76 oracles, ES dollar-GEX scaling, deterministic checks,
  and predictive market validity explicitly reported as `unmeasured`.
- Explicit `tradovate-certify` read-only network probe with mandatory user
  acknowledgement, redacted evidence, failed-closed exit status, and separate
  transport versus quantitative-GEX results.
- Package-resource helpers and installed-wheel tests for bundled replay sessions
  and provider fixtures from an arbitrary working directory, with stable public
  resource identities instead of installation-specific absolute paths.
- Python 3.11/3.12 CI coverage with build, metadata validation, wheel install,
  CWD `.env` loading, `--version`, named replay, demo-lab, provider injection,
  and fixture-lab smoke tests.

### Changed

- Tradovate transport now uses raw-token WebSocket authorization, waits for
  authorization/subscription acknowledgements, maps nested official quote
  entries, handles cumulative total-volume/open-interest values, renews tokens,
  backs off on retryable failures, and unsubscribes during shutdown. Registry
  status remains `scaffold` pending a successful credentialed certification.
- Model sensitivity keeps its base scenario aligned with the contract-aware
  snapshot instead of silently falling back to scalar legacy assumptions.
- Snapshot schema v2 records model version, normalized schema versions, pricing
  models, position sources/conflicts, contract counts, expiry filter, units,
  day count, aggregation, as-of time, and strike-profile semantics.
- Bundled data moved from the former repository-root replay/fixture directories
  into `gex_terminal/data/` so offline workflows survive wheel installation.

### Earlier baseline additions

- Provider Health panel with simulated/demo-ready feed-quality summaries,
  stale checks, latency, malformed/dropped payload counters, and entitlement
  placeholders.
- TradingView overlay exports in JSON or CSV via `--tradingview-overlay PATH`.
- Replay Research Mode catalog with trend-day, chop-day, volatility-spike,
  zero-gamma-flip, expiration-compression, and quality-stress JSONL fixtures.
- Replay Research Lab reports with offline replay alerts, session comparisons,
  leaderboards, saved snapshot baselines, and Markdown/JSON/CSV output.
- Demo Lab command that generates a no-credential demo pack with a color SVG
  preview, color-themed Textual screenshot, snapshot exports, TradingView
  overlays, Replay Lab reports, Provider Fixture Lab reports, and a manifest.
- Historical Research Journal command for local replay-session entries,
  entry-to-entry comparisons, and Markdown/CSV/JSON report exports.
- Color-aware Textual SVG screenshot export helper so actual terminal captures
  match the public README preview palette more closely.
- First-run terminal guide with an in-app replay session browser for demo/replay
  workflows, plus consumer state reset support for clean offline session loads.
- Terminal-side DTE, contract multiplier, and risk-free rate controls for quick
  model-assumption checks while studying offline sessions.
- Historical Session Store command for local snapshot records, record lists, and
  Markdown/CSV/JSON report exports.
- Good-first issue template and issue-ready contributor starter list.
- Replay-browser README onboarding screenshot generated from the actual Textual
  terminal.
- Gap-fade and call-wall-breakout synthetic ES replay sessions.
- Fixture validation command for normalized JSONL submissions.
- Model sensitivity reports for multiplier, expiry, rate, IV, and volume/OI
  proxy assumptions.
- Snapshot sharing exports in CSV and Markdown in addition to JSON.
- Snapshot Markdown/CSV sections for replay alerts and feed-quality metadata
  when those fields are present.
- Offline provider-health scenarios for stale, partial-chain, dropped-message,
  latency, and combined stress cases.
- Delayed yfinance adapter path for SPY/QQQ-style ETF option-chain research.
- Databento fixture mapping helpers, sanitized synthetic GLBX.MDP3 fixtures, and
  contributor documentation for definitions, trades, `mbp-1` quotes, and
  statistics-style open interest.
- Additional sanitized Tradovate contract-discovery and yfinance option-chain
  fixture examples.
- Tradovate live-frame diagnostics, malformed quote quarantine, stricter
  normalized schema validation, and a sanitized live-sample fixture that drives
  the adapter, consumer, and engine path in regression tests.
- Offline provider injection command for Tradovate raw frames, Databento fixture
  joins, yfinance option-chain samples, and Cboe-style option quote CSV samples.
- Offline Provider Fixture Workbench command for bundled provider-shaped fixture
  scorecards, feed-health counters, and Markdown/JSON/CSV report exports.
- Live Gamma Regime Map prototype showing current regime, spot, zero-gamma,
  gamma wall, next trigger, and positive/negative/transition/pinned states.
- Code of Conduct for community participation expectations.
- GitHub social-preview source asset for sharing the project.
- Model assumptions documentation covering position proxies, sign convention,
  strike-profile compatibility behavior, and known limitations.
- Product vision notes for signature capabilities and contributor-facing ideas.
- Synthetic ES 0DTE full-session replay dataset for no-credential testing.
- Zero-gamma interpolation edge-case tests.

## 2026-06-12

### Added

- High-impact roadmap concepts for the Live Gamma Regime Map, replayable market
  days, TradingView overlay export, GEX alert engine, and multi-symbol scanner.
- Live Gamma Regime Map mockup asset.
- README positioning for `gex-terminal` as an open-source, local-first,
  explainable GEX research terminal.
- Provider registry with Tradovate, replay, Databento, IBKR, and yfinance
  adapter scaffolds.
- Provider selection CLI support with `--provider` and `--providers`.

### Changed

- Roadmap now separates shipped work, near-term reliability items, and
  longer-horizon research workflow ideas.
- Repository metadata and docs now emphasize provider-agnostic market-data
  ingestion and replayable research.

## 2026-05-30

### Added

- Installable package metadata and `gex-terminal` console entry point.
- Contributor guidelines, security policy, issue templates, and CI smoke test.
- Replay mode and normalized market-data adapter contract.
- Initial Textual terminal UI, GEX engine, consumer state model, and sample data.

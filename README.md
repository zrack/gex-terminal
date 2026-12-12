# gex-terminal

**One local installation. Two research interfaces: Terminal and Market Wind Tunnel.**

`gex-terminal` is an open-source workbench for inspecting gamma exposure (GEX)
proxies in ES, NQ, and related options markets. Use the **Terminal** to inspect a
session and its strike-level structure. Use **Market Wind Tunnel** to stress
assumptions, explain changes in a saved session, and review what happened after
a modeled flip. Start either component on its own, or choose **Both** in the starter.

Both components work offline with bundled synthetic data. **Saved data — Both**
opens a completed ES or NQ capture in both views without new provider requests.

[Install](#install) · [Quick start](#quick-start) ·
[Architecture](docs/architecture.md#c4-views) · [Roadmap](ROADMAP.md)

## Open the research workspace

After installing, run `gex-terminal wind-tunnel workspace`. Choose bundled
practice or register your own completed ES and NQ captures. Switch tools
without restarting the application. [Workspace guide](docs/workspace.md).

Try [Personal baseline](docs/personal-baseline.md) to lock a chart-only Watch
and compare it with a second decision over the next 30 recorded minutes.

Open [Review decisions](docs/decision-ledger.md) to compare a week or month
of first and final Watches, inspect repeats, add notes and export your ledger.

## Two Components, One Installation

| Component | What you do | What you see |
| --- | --- | --- |
| [Terminal](#terminal) | Load a replay, inspect exposure and source quality, adjust model controls, export a snapshot | A keyboard-driven dashboard with metrics, strike rows, walls and replay controls |
| [Market Wind Tunnel](#market-wind-tunnel) | Stress assumptions, investigate saved flips, score blind calls and preserve receipts | A local browser workbench with exposure charts, replay reviews and side-by-side studies |

### Terminal

Inspect the structure of a session: exposure by strike, modeled levels, source
quality and the assumptions behind the numbers. Press `p` to select a replay,
`v` to inspect source and model details, and `e` to export a snapshot.

Confirmed American futures observations use an early-exercise lattice;
European futures rows use Black-76. Historical approximations and unknown
exercise style stay explicitly qualified. Unresolved IV preserves raw volume
and shows unavailable exposure. Missing call/put sides show unavailable levels
rather than inferred walls. See [model assumptions](docs/model-assumptions.md).

![Terminal component: GEX research dashboard showing synthetic exposure metrics, strike-level rows and replay controls](assets/gex-terminal-actual.png)

*Actual Terminal capture with seeded synthetic data. The dashboard is operated
with the keyboard. [Terminal guide](docs/first-run.md).*

### Market Wind Tunnel

Ask “what changes if…?” without changing the source checkpoint. Shift spot,
implied volatility or model time, exclude the nearest expiry, and compare the
recalculated structure. Save a scenario receipt to verify or reproduce later.

Open **Model comparison** to put the default and directionalized proxies side
by side on the same frozen input. Shared price, IV and time controls reprice
both models, with separate coverage and unpriced-contract details. Run the
explicit **54-case grid** to inspect which net signs and dominant walls survive
the tested combinations. ES uses ±25 price points; NQ uses ±100; both use
±1 IV point and 0/30/60 minutes. These are finite sensitivity tests, with no
provider requests or predicted market outcomes. See the
[comparison guide](docs/model-comparison.md).

Read **Mode** and captured **Health** separately: a saved replay can retain
degraded source health. **Accepted-IV age** separates recent, older and unknown
observations from pricing coverage; advancing model time adds no observations.
Strike charts mark the original and scenario futures prices. **Focused** shows
their surrounding range and dominant walls; **Full range** restores all strikes.
Both views retain every modeled strike in their totals and exact-values tables.
Comparisons reuse identical pricing work locally and send smaller display
responses; saved receipts retain the complete inputs and contribution details.

![Market Wind Tunnel component: browser workbench showing a calculated ES exposure landscape and controls for price, volatility, time and expiry assumptions](assets/market-wind-tunnel.png)

*Current Wind Tunnel capture: bundled synthetic ES, final replay checkpoint,
IV shifted by +2 volatility points. Cyan marks the original state and gold the
recalculated scenario. [Wind Tunnel guide](docs/wind-tunnel.md).*

![Current Wind Tunnel model charts with matched axes, focused strike range and original and scenario price markers](assets/wind-tunnel-focused-strikes.png)

*The paired charts use a frozen checkpoint exported from the bundled synthetic
NQ replay: +100 price points, +1 IV point and +30 minutes of model time.
[Comparison cards](assets/wind-tunnel-model-comparison.png) expose each model's
result and accepted-IV age. This legacy fixture has no reportable pricing
coverage metadata; the app leaves that coverage unavailable. The figures are
conditional examples, not observations from the saved Databento day.*

### Investigate A Flip And Review Its Outcome

Choose the bundled **Zero-Gamma Flip** replay and select **Investigate net-GEX
flip**. Compare the exact before-and-after states, trace the exposure change to
the 5,950 call-volume update, and remove that update at the same cutoff to see
whether the modeled flip survives. [Synthetic walkthrough](docs/wind-tunnel.md#investigate-the-synthetic-es-flip)

On a [saved ES or NQ capture](docs/wind-tunnel.md#investigate-saved-session-flips),
select **Find net-GEX flips** and open a timeline marker. Inspect the contract
changes ranked by contract, or switch to **Strike total** to see where calls and puts
offset one another. Remove the driving update to test whether the flip survives. You can
compare flips from two distinct saved sessions and reproduce the comparison
with both original captures. [Saved flip comparison](docs/wind-tunnel.md#compare-flips-across-saved-sessions)

The **saved ES or NQ decision brief** freezes the gamma wall at a flip. See which update
changes the read, commit **Watch** or **Pass**, and call whether price will test
the wall in 30 minutes. Compare two saved sessions side by side, including two ES or two NQ
captures. Reveal each outcome after its own commitment and save both decisions in one reproducible receipt. [Decision brief walkthrough](docs/wind-tunnel.md#saved-es-or-nq-decision-brief)

In **Blind Replay Review**, commit your read before revealing the modeled sign
at 30 minutes and the observed futures price path. Review two distinct captures
side by side, including two ES sessions, two NQ sessions, or one of each. Each
side reveals independently. Save one comparison receipt after both reveals.
[Blind replay walkthrough](docs/wind-tunnel.md#review-a-saved-flip-blind)

![Blind Replay Review comparing two synthetic ES captures with committed reads and revealed 30-minute paths](assets/wind-tunnel-blind-session-comparison.png)

*Two synthetic ES captures in Blind Replay Review. Each panel keeps its own
flip, read and observed path.*

### Choose one wall at a saved flip

**Level Watchlist** gives you one Watch at a net-GEX flip. Pick a wall by its
distance from spot, lock that first pick, then inspect the contracts behind each
wall. Keep your pick or switch. Locking the Watch reveals which walls price
tested in the next 30 minutes and how your choice scored against the closest wall.

Compare flips from two ES sessions, two NQ sessions, or one of each. Each column
has its own cutoff and reveal. After both Watches lock, save one receipt and
reopen it against the original files in either order. [Launch a Level Watchlist comparison](docs/wind-tunnel.md#compare-two-saved-flips-in-level-watchlist)

![Two synthetic ES sessions. Session A gained a test by watching 4,999. Session B lost a test by watching 5,024.](assets/wind-tunnel-level-watchlist-es-es.png)

### Compare Watch decisions across saved sessions

Would you have caught more 30-minute wall tests by watching the closest levels?
Open **Set A** and **Set B** in the **Watch/Pass scorecard**. Each set contains
2–12 saved sessions from one market. Compare two ES sets, two NQ sets, or one
of each. Commit Watch or Pass and a price-test call for every case in a set
to reveal how your picks scored against its closest walls at the same Watch
budget. [Launch a set comparison](docs/wind-tunnel.md#compare-two-saved-scorecard-sets)

![Side-by-side synthetic ES Watch/Pass scorecards. Set A catches one test the closest walls missed. Set B passes one they caught.](assets/wind-tunnel-watch-scorecard-comparison.png)

The **two-pass scorecard** measures what changed when you saw the GEX evidence.
Lock a distance-only read, inspect the contract drivers, then keep or revise
your Watches. In the synthetic NQ example below, the swap in Set A gained one
test and the swap in Set B lost one. Click either level in a swap to inspect
its observed price path. [Two-pass walkthrough](docs/wind-tunnel.md#two-pass-es-scorecard)

![Two synthetic NQ sets showing distance-only, GEX-informed and closest-wall scores, with a gained test on the left and a lost test on the right.](assets/wind-tunnel-two-pass-scorecard-comparison.png)

Each panel stays blind until you commit its own read. After both reveals,
**Save comparison** records both budgets, calls and results in one receipt.
Reopen it with the original captures assigned to their original sets.
[Receipt and verification](docs/exports.md#watchpass-scorecard-receipts)

### Score Blind Calls Across Sessions

**Blind Replay Study** gives you the evidence at each starting flip. Call whether
its modeled net-GEX sign will hold 30 minutes later. Lock every eligible call in
the study to reveal the outcomes and compare your score with **Always holds**.
Open a miss to see the contract drivers, what happens when the driving update is
removed at the same cutoff, and the observed futures price path.

Try `gex-terminal wind-tunnel serve --blind-study` with the built-in synthetic ES
cases. Choose saved ES or NQ captures to build your own study, or compare two
capture sets from the same or different markets. Each side reveals independently.
Save both studies in one receipt and reopen it with the original capture sets.
[Blind Replay Study guide](docs/wind-tunnel.md#blind-replay-study)

![Wind Tunnel showing two completed synthetic ES studies, each with its own score, always-holds baseline, and selected miss](assets/wind-tunnel-study-comparison.png)

*Study A and Study B use separate sets of synthetic ES captures. Each scorecard
keeps its own cases, and **Save comparison** records both.*

Capture settings, source identity and image hashes are recorded in
[Visual Assets](assets/README.md). Older study screenshots remain dated records.

## How The Components Fit Together

![One GEX starter offers Terminal, Market Wind Tunnel or Both. The two interfaces reuse the same calculation code, run with independent state and save research locally.](assets/workbench-components.svg)

The **Terminal** runs in a terminal window. The **Wind Tunnel** runs in your
browser through a loopback Python service on your computer. Standalone Wind
Tunnel and **Both** use a separate Python process. Its charts and scripts are
included in the installation; no hosted service is needed.

Choosing **Both** starts the two components together. Quitting Terminal stops
that session's Wind Tunnel server; closing only the browser tab does not.
A separately launched instance keeps running. Replay choices, checkpoints and
scenario changes are **not automatically synchronized** between the views.
**Saved data — Both** starts both views from one verified private capture;
subsequent selections and scenarios remain independent.
Press **`w`** in Terminal to freeze its current demo/replay checkpoint and open
Wind Tunnel with the same effective assumptions and quantities. This explicit
handoff owns its listener inside the Terminal process and stops it on exit.
Later Terminal changes cannot alter that checkpoint. See the [handoff guide](docs/wind-tunnel.md#stress-a-terminal-checkpoint).

The shared engine is reusable calculation code, not a central market-state service
or shared live session. The [architecture diagrams](docs/architecture.md#c4-views)
show the process, state and local storage boundaries.

## Install

Use Python 3.11/3.12 and a reviewed setup folder supplied by your maintainer.
On macOS, open **Install.command**; on Linux, run `sh Install.command`.
Setup checks the build. In a fresh Wind Tunnel-capable setup, open
**GEX App/Start GEX.command** on macOS or run **`"./GEX App/run-gex" --choose`**
on Linux to choose **Terminal**, **Wind Tunnel**, **Both**, or **Saved data — Both**.
The interactive installer offers the same choice. No environment activation or provider
credentials are needed. Research stays in a separate **GEX App Research** folder.

The first setup downloads dependencies unless the supplied folder includes
dependency wheels for your platform and Python version. The app then runs
offline. Keep its installation folder in place. Follow
[First Run](docs/first-run.md) for setup details, the manual wheel alternative,
the guided journey, update and uninstall.
Developers start with [Contributing](CONTRIBUTING.md).
Maintainers preparing observed first use follow [Study Build](docs/study-build.md).

## Quick Start

To use data you already downloaded, choose **Saved data — Both**, then **ES** or
**NQ**. On first use, select its completed normalized `*.gex-session.jsonl` capture;
later launches reuse the remembered private source. See
[saved-data startup](docs/first-run.md#open-saved-es-or-nq-data) for capture
selection, launch commands and the fresh-setup requirement.

Saved-data startup supports complete local sessions up to **1 GiB / 2 million
events** using streaming verification. Long sessions load to their final state;
short samples replay at 60×. Wind Tunnel opens the same final checkpoint, with
pricing coverage and unavailable-IV details. Use the
[full-day historical workflow](docs/databento-credit-trial.md#full-trading-day-es-and-nq)
to quote, acquire, convert and validate a bounded ES/NQ day before registering it.

Choose **Wind Tunnel** in the starter for browser research, or **Both** to
open it alongside the terminal. Both manages their lifetime together: quitting
the terminal also stops that Wind Tunnel server. The two views keep independent
research state. The direct **Start Wind Tunnel.command** / **run-wind-tunnel**
shortcuts remain available. For a manual wheel installation:

```bash
gex-terminal wind-tunnel
```

The local browser workbench includes three worked scenario examples. Change
spot, IV, time or expiry assumptions, compare the structure and save a receipt.
Choose **Zero-Gamma Flip** to investigate a synthetic sign change. Charts and
calculations use bundled synthetic data and work without a provider account or
internet connection. See [Market Wind Tunnel](docs/wind-tunnel.md).

Choose **Terminal**, open **Start Terminal.command**, or run **`"./GEX App/run-gex"`**
to open a bundled synthetic replay directly. For a manual wheel installation,
start with seeded offline data:

```bash
gex-terminal --demo
```

Press `p` to open the replay browser, use Up/Down to choose a session, and press
Enter to load it. Press `e` to save a snapshot, `v` for source and model details,
`?` for help, and `q` to quit. The terminal works from 100×32 cells; 140×42 gives
the full table more room. Press `c` to switch between essential and full columns.
See First Run for model controls and interpretation.

Run a named replay or list the packaged catalog:

```bash
gex-terminal list-replays
gex-terminal --replay-session zero-gamma-flip
```

Credentials belong in the local environment and must never be committed. See
[Security](SECURITY.md) before using a live provider.

## What It Does

The two interfaces are backed by the same research tools:

- Price European futures rows with Black-76, confirmed American futures rows
  with an early-exercise lattice, and equity/index rows with Black-Scholes before
  strike aggregation.
- Keep open interest, raw trade volume, and directionalized volume as separate
  position models.
- Replay bundled sessions and provider-shaped fixtures without credentials.
- Reconcile modeled exposure changes in saved futures sessions and record a
  read before reviewing later evidence.
- Build portable packs with authorized input, separated model comparisons and
  verifiable receipts; support local diagnosis, backup and recovery.
- Keep provider readiness, runtime connection state, model verification and
  predictive validity as separate claims.

The intended users are quant/model researchers, Python/data engineers, and
advanced traders who want an inspectable local workflow. See
[Model Assumptions](docs/model-assumptions.md) for definitions and limitations.

> For market research and engineering experimentation. Proxy calculations are
> not observed dealer inventory, market forecasts or financial advice.

## Current Status

Version **0.9.0 — Decision ledger** is a research alpha. The current source
supports saved ES and NQ flip investigations, blind reviews, studies and decision
briefs. On either market, the Watch/Pass scorecards measure which 30-minute
wall tests you caught and what changed after you saw the GEX evidence.
Level Watchlist compares one wall choice per flip across two saved sessions.
[Level Watchlist changes](CHANGELOG.md#level-watchlist-session-comparisons).
The repository and its reviewed Git tags are the release record.

Bundled demo/replay is `offline-certified`. Databento is `live-uncertified`;
Tradovate and IBKR remain scaffolds; yfinance is delayed. Details belong in
[Market-Data Adapters](docs/adapters.md) and the dated
[Application Review](docs/application-review.md).

`predictive_validity` remains `unmeasured`. Offline tests and fixtures verify
software behavior. A credentialed certification report can establish bounded
transport and input evidence for its exact run, but neither form of evidence
establishes a forecasting edge, durable provider-wide reliability, execution
quality, or profitability.

## Common Workflows

The README is the front door, not the command reference. Each workflow has one
canonical guide:

| Goal | Starting command | Guide |
| --- | --- | --- |
| Open saved ES or NQ in both components | Starter → **Saved data — Both** | [Saved-data startup](docs/first-run.md#open-saved-es-or-nq-data) |
| Compare default and directionalized scenarios | Wind Tunnel → **Model comparison** | [Model Comparison](docs/model-comparison.md) |
| Investigate a saved net-GEX flip | Wind Tunnel → **Find net-GEX flips** | [Saved Flip Investigations](docs/wind-tunnel.md#investigate-saved-session-flips) |
| Commit a read and reveal later evidence | `gex-terminal wind-tunnel serve --blind-review` with the capture flags | [Blind Replay Review](docs/wind-tunnel.md#review-a-saved-flip-blind) |
| Score a set of blind calls or compare two studies | `gex-terminal wind-tunnel serve --blind-study` | [Blind Replay Study](docs/wind-tunnel.md#blind-replay-study) · [Compare two saved studies](docs/wind-tunnel.md#compare-two-saved-studies) |
| Allocate a fixed watch budget across saved ES or NQ sessions | `gex-terminal wind-tunnel serve --watch-scorecard` with one `--saved-es-capture` or `--saved-nq-capture` per file, 2–12 per market | [Watch/Pass scorecard](docs/wind-tunnel.md#saved-es-watchpass-scorecard) |
| Choose one wall per saved ES or NQ flip | `gex-terminal wind-tunnel serve --level-watchlist` with one capture flag per file. Repeat `--saved-es-capture` or `--saved-nq-capture` to compare sessions in the same market | [Pick by distance, inspect drivers, and score against closest](docs/wind-tunnel.md#saved-es-or-nq-level-watchlist) |
| Measure what changed after seeing GEX | `gex-terminal wind-tunnel serve --two-pass-scorecard` with the same capture flags | [ES example](docs/wind-tunnel.md#two-pass-es-scorecard) · [NQ example](docs/wind-tunnel.md#saved-nq-scorecards) |
| Compare two saved session sets in either scorecard | Use either scorecard mode with `--study-a-capture` and `--study-b-capture`, repeated per file | [Compare and reopen Set A and Set B](docs/wind-tunnel.md#compare-two-saved-scorecard-sets) |
| Inspect a local captured session | `gex-terminal wind-tunnel` → **Open local session** | [Guided Intake](docs/wind-tunnel.md#bring-a-local-captured-session) |
| Stress market structure offline | `gex-terminal wind-tunnel` | [Market Wind Tunnel](docs/wind-tunnel.md) |
| Diagnose a local installation | `gex-terminal doctor` | [Offline Doctor](docs/doctor.md) |
| Explore bundled market days | `gex-terminal --replay-session trend-day` | [Replay Research](docs/replay-research.md) |
| Generate a shareable offline pack | `gex-terminal demo-lab demo_lab` | [Demo Lab](docs/demo-lab.md) |
| Exercise provider-shaped fixtures | `gex-terminal fixture-lab report.md` | [Provider Injection](docs/provider-injection.md) |
| Record and replay normalized events | `gex-terminal --replay-session trend-day --record-session` | [Captured Sessions](docs/captured-sessions.md) |
| Validate model math | `gex-terminal model-evidence report.json` | [Model Validation](docs/model-validation.md) |
| Compare position models | `gex-terminal position-model-compare INPUT.json OUTPUT.json` | [Offline Validation](docs/offline-validation.md) |
| Run reproducible governed research | `gex-terminal experiment-run SPEC.json OUTPUT_DIR` | [Research Governance](docs/research-governance.md) |
| Export snapshots and overlays | `gex-terminal --demo --export snapshot.json` | [Export Formats](docs/exports.md) |

Private backup/recovery and safe support output belong in
[Local Support](docs/local-support.md).

Use `gex-terminal --help` for the complete command surface.

## Documentation

[Documentation Map](docs/README.md) lists the canonical owner for each topic and
routes readers to the detailed guides.

- [Architecture](docs/architecture.md) — current structure and state ownership.
- [Roadmap](ROADMAP.md) — planned and deferred work, including the next gate.
- [Changelog](CHANGELOG.md) — shipped history.
- [Product Vision](docs/product-vision.md) — durable product direction.
- [Competitive Analysis](docs/market-analysis.md) — dated market evidence and
  positioning.
- [Contributing](CONTRIBUTING.md) — setup, verification, and pull-request rules.
- [Security](SECURITY.md) — credential handling and vulnerability reporting.

## Contributing

Start with [Contributing](CONTRIBUTING.md) and the scoped
[Good First Issues](docs/good-first-issues.md). Material model, provider, live
data, or research-authority changes must follow the repository's
[SAED adoption profile](docs/SAED_ADOPTION_PROFILE.md).

## License

Licensed under the MIT License. See [LICENSE](LICENSE).

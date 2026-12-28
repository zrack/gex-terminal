# Visual Assets

Current visuals describe the two-component local product: Terminal and Market
Wind Tunnel. Screenshots use bundled or script-generated synthetic inputs.
Architecture and social artwork illustrate the product.

## Current Assets

| Asset | Source and owner | What it shows |
| --- | --- | --- |
| [Terminal](gex-terminal-actual.png), [source SVG](gex-terminal-actual.svg) | Current source CLI, seeded demo, 140×42 cells; [First Run](../docs/first-run.md) | Actual Terminal with strike rows, source health, pricing qualifications and coverage availability |
| [Wind Tunnel landscape](market-wind-tunnel.png) | Actual browser; ES Wind Tunnel Lab, checkpoint 33, Volume proxy, IV +2, price/time unchanged | Original and recalculated synthetic exposure surfaces, coverage and accepted-IV age |
| [Model comparison](wind-tunnel-model-comparison.png) | Actual browser; Terminal-exported `nq-research-loop` checkpoint, +100 price, +1 IV point, +30 model minutes | Separate default/directionalized cards, net signs, walls and observation ages |
| [Focused strikes](wind-tunnel-focused-strikes.png) | Same NQ checkpoint and scenario | Matched chart axes, original/scenario futures-price markers, Focused selector and exact-value access |
| [Saved flip investigation](wind-tunnel-saved-flip.png) | Actual browser with a synthetic ES futures tick from 5,000 to 5,012 | Six signed contract changes across four strikes, with a negative sign after removing the tick |
| [Blind review with one outcome gated](wind-tunnel-blind-session-gate.png) | Actual browser with two synthetic ES captures | A's locked read, 30-minute sign and observed prices beside B's editable read before commitment |
| [Revealed blind comparison](wind-tunnel-blind-session-comparison.png) | Same two synthetic ES captures after both read commitments | Both drivers and removal results, each 30-minute net-GEX sign and price path, and the combined Save comparison action |
| [Blind study before submission](wind-tunnel-study-blind.png) | Actual browser with the built-in synthetic ES study | Case queue, starting-flip evidence and a draft call, before the scorecard and later outcomes are revealed |
| [Revealed study comparison](wind-tunnel-study-comparison.png) | Actual browser with two separate sets of synthetic saved ES captures | Study A/B, both accuracy and always-holds scores, each selected miss and observed price path, and Save comparison |
| [ES Watch/Pass scorecard](wind-tunnel-watch-scorecard.png) | Actual browser with three synthetic ES sessions and one Watch | Selected level caught one test, closest wall caught zero, one session unscored |
| [Two-pass ES scorecard](wind-tunnel-two-pass-scorecard.png) | Same sessions and budget, after both reads | Distance-only and GEX scores, plus the specific swap that gained a test |
| [Side-by-side ES Watch/Pass sets](wind-tunnel-watch-scorecard-comparison.png) | Two synthetic ES sets, one Watch in A and two in B | Selecting 5,025 gains one observed test in A. Passing 5,100 loses one in B. |
| [Side-by-side NQ two-pass sets](wind-tunnel-two-pass-scorecard-comparison.png) | Two synthetic NQ sets after both commitments | The swap to 20,025 gains one test in A. Dropping 20,100 loses one in B. |
| [Independent ES and NQ reads](wind-tunnel-scorecard-independent-reads.png) | One two-pass window with synthetic ES and NQ captures | ES has revealed its score. NQ still shows the distance-only read with no calls committed. |
| [Level Watchlist · ES/NQ](wind-tunnel-level-watchlist-es-nq.png) | One synthetic saved capture per market | ES shows the put contract at 4,999 while NQ still shows only wall prices and distances. |
| [Level Watchlist · NQ/NQ](wind-tunnel-level-watchlist-nq-nq.png) | Two synthetic NQ sessions, one Watch locked | Session A reveals a gained test and its price path. Session B can still inspect the 20,024 put before locking. |
| [Level Watchlist · ES/ES](wind-tunnel-level-watchlist-es-es.png) | Two synthetic ES sessions with both Watches locked | The paths and wall-test tables show why switching gained a test in A and lost a test in B. |
| [Demo pack](gex-terminal-demo-lab.svg), [replay picker](gex-terminal-onboarding.svg) | Maintained synthetic preview command; bundled `zero-gamma-flip`; [Demo Lab](../docs/demo-lab.md#contributor-preview) | Generated research graphic and actual replay-picker capture |
| [Product architecture](workbench-components.svg) | Derived from [Architecture](../docs/architecture.md#c4-views) | Starter, saved sessions, independent Terminal/Wind Tunnel state, checkpoint handoff and capture-bound study receipts |
| [Research architecture](offline-research-architecture.svg) | [Architecture](../docs/architecture.md#offline-research-flow) and [Research Governance](../docs/research-governance.md) | Input bounds, calculation/cache boundaries, saved flip replays, blind call gates and receipt inputs |
| [Social preview SVG](github-social-preview.svg), [PNG](github-social-preview.png) | Product presentation artwork, 1280×640 | Illustrated two-component overview with Wind Tunnel replay study scoring |

The Terminal, scenario and model images retain their October 19 runtime at
`2d6a239edd509a5dde8eb5019d0b634311c1784b` with Python 3.12.13. The blind review captures use November 14 runtime
`b3f155169bd2d669ecaae3cf4e1e776e7c7e87e1` with Python 3.12.16. Both runtimes
report application version `0.6.0`. The Blind Replay Study batch records its
own source and runtime. The December 4 saved-flip image uses the multi-strike ES
fixture and the chart source hashes recorded in its own capture batch. Visual provenance records file hashes, dimensions,
synthetic inputs and reproduction settings by capture batch.
[Visual provenance](visual-provenance.json).

The Terminal seeded demo and the NQ comparison fixture retain legacy coverage
metadata. Their explicit “not reported” or “unavailable” coverage labels are
intentional; the images do not invent percentages. Accepted-IV age can still be
reported from qualified observation clocks. The ES landscape has separate
complete coverage metadata. Exercise style remains unknown in these older
synthetic fixtures and is shown as unqualified. These examples do not represent
the later private Databento ES/NQ captures or validate empirical pricing accuracy.

## Reproduce And Review

Use a source environment with the app's installed runtime dependencies. Keep
provider credentials and ambient configuration out of capture processes. The
maintained preview command isolates its child processes and records source,
runtime, input and asset identities:

```bash
python scripts/refresh_previews.py --include-onboarding --write-assets
```

It stages a fresh directory under ignored `dist/previews-*`, verifies the demo
pack and refreshes only the demo and replay-picker SVGs. It does not modify a
frozen study bundle or refresh either front-door screenshot automatically.

The Terminal front-door view uses the source CLI with `--demo --screenshot
assets/gex-terminal-actual.svg --screenshot-width 140 --screenshot-height 42`.
Run it through `source_command` and `clean_environment` from the maintained
preview helper, from a scratch working directory. Use the same clean source
invocation to export a new checkpoint with `--replay-session nq-research-loop
--wind-tunnel-checkpoint NEW_CHECKPOINT.json`.

For the browser images:

1. Start a loopback Wind Tunnel with bundled sources; choose **ES Wind Tunnel
   Lab**, its last checkpoint, **Volume proxy**, and IV **+2**. Capture
   **Exposure landscape** after “Calculated locally.”
2. Start a new workbench with the explicit synthetic NQ checkpoint. Open
   **Model comparison**, set price **+100**, IV **+1**, time **+30**, and leave
   expiry removal off. Wait for “Both models ready.” Capture the cards, then
   scroll to **Focused** and the two marker charts. Do not alter chart values.
3. Inspect source labels, units, assumptions, readouts, legends, clipping and
   overflow. Save native browser pixels without editing labels or numbers.
   Encode actual PNG bytes even when a capture API returns another raster format.

The landscape is a complete 1280×1432 page captured from the normal 1280×720
viewport. Its measured document width is 1280, with no horizontal overflow.
The two comparison images are 1280×720 viewport captures. The Terminal PNG is
1726×1075, rendered locally from the unchanged new SVG with Sharp. No raster
resize, chart repaint or numerical editing is applied. Fonts, SVG identifiers,
report clocks and UI timing can change on a later regeneration; these hashes
identify the reviewed files, not a promise of universal pixel identity.

The saved flip and blind review images use the local Chromium browser and
Playwright CLI. With those installed, run the source checkout's capture helper.

```bash
python scripts/refresh_wind_tunnel_review_previews.py dist/wind-tunnel-review-previews
```

The output directory must be new. Pass `--playwright-cli` with the executable or
wrapper path when it is outside `PATH`. The helper creates three complete synthetic
ES captures in a scratch directory with fixed event, receipt and monotonic
clocks. Session A flips on the 5,000 call on October 18 and remains positive at
the horizon. Session B flips on the 5,025 call on October 19 and turns negative
by the horizon. The third capture flips when a futures tick reprices six options
at four strikes. The helper launches the source app locally, clicks through each
flow and writes three PNGs plus the capture and image hashes. Its browser
viewports include the complete contract table, read gates and price charts.
Commitment times reflect capture execution, so image hashes can vary on a rerun.

Use the study capture helper with the same Playwright CLI and Chromium setup:

```bash
python scripts/refresh_wind_tunnel_study_previews.py dist/wind-tunnel-study-previews
```

Choose a new output directory. Use `--playwright-cli` if the browser CLI needs
an explicit executable path. The helper opens the built-in synthetic ES study,
records a draft call, then runs a separate Study A/B comparison from generated
saved captures. It submits both call sets and opens a miss in each study.
See [Blind Replay Study](../docs/wind-tunnel.md#blind-replay-study) for the same
flows in the application.

To refresh the two ES scorecards, use the same browser setup and a new output directory.

```bash
python scripts/refresh_wind_tunnel_scorecard_previews.py dist/wind-tunnel-scorecard-previews
```

The helper generates three synthetic sessions, checks the results in the browser,
and captures each score panel at native resolution. The output manifest includes
both image hashes and the three input hashes. Use `--playwright-cli` to select
an installed executable. [Scorecard walkthrough](../docs/wind-tunnel.md#saved-es-watchpass-scorecard).

To reproduce the three side-by-side views, run the comparison capture helper
with the same browser setup and a new output directory.

```bash
python scripts/refresh_wind_tunnel_scorecard_comparisons.py dist/wind-tunnel-scorecard-comparisons
```

The helper writes completed synthetic sessions, commits the visible forms and
opens the gained and lost tests. It checks that revealing one side keeps the
other blind. The output includes three native Chromium screenshots and a manifest
with their hashes and the hashes of the input captures. [Comparison walkthrough](../docs/wind-tunnel.md#compare-two-saved-scorecard-sets)

For the Level Watchlist comparisons, use a new output directory and the same Chromium setup.

```bash
python scripts/refresh_wind_tunnel_watchlist_comparisons.py dist/wind-tunnel-watchlist-comparisons
```

The helper creates four synthetic saved captures, runs the distance and driver
reads in the browser, and saves three PNGs with input and image hashes. It checks
the gained and lost ES tests, independent NQ reveal, and mixed-market blind
reads. Use `--playwright-cli` to select an installed executable.
[Level Watchlist walkthrough](../docs/wind-tunnel.md#compare-two-saved-flips-in-level-watchlist)

The December 4 single-scorecard screenshots and their hash inventory remain
available in the [original ES scorecard commit](https://github.com/zrack/gex-terminal/tree/d771f9d23fc9644cffd4206a52a55de4e3e6c194/assets).

Update architecture prose and C4 views before reconciling derived SVGs.
Inspect a rendered version of each diagram; XML parsing alone cannot detect
clipped text or misleading arrows. Keep overview labels legible at README
width, and keep implementation detail in the technical diagram.

## Historical Captures And Concepts

The previous current captures are preserved byte-for-byte in [history](history/).
They retain the settings and evidence ceilings of their original reviews:

- [Earlier Terminal SVG](history/terminal-before-20261019.svg) and
  [PNG](history/terminal-before-20261019.png): SVG originally entered Git in
  `b4c37d5481ac3917d58c47bea9e8b5611a16b2e9`; the reviewed 140×42 capture is
  documented in [Deployment Review](../docs/deployment-ux-review.md).
- [Earlier Wind Tunnel landscape](history/wind-tunnel-before-20261019.png):
  original source entered Git in `c6545c53268a37035167af2fba695f8cfd8bee96`;
  `d59e34203fc9d1748631b6ac61e0d9cb37d8616c` stored correct PNG encoding.
  [Design QA](../design-qa.md) preserves the original 1487×1058 review scope.
- The earlier [replay picker](history/onboarding-before-20261019.svg),
  [demo graphic](history/demo-lab-before-20261019.svg) and
  [social preview](history/social-preview-before-20261019.png) retain the
  pre-refresh bytes. Their hashes are in the provenance inventory.

`gex-terminal-mockup.png`, `gex-terminal-mockup 2.png`,
`live-gamma-regime-map-mockup.svg` and `github-social-preview 2.png` are retained
concepts or maintainer-supplied alternatives. Labels such as LIVE, dealer
regime, connectivity and OI status in a concept are illustrative. They do not
override [current status](../README.md#current-status), model semantics or
provider-readiness gates. Do not present them as current application captures.

Dated September/October study records and participant materials remain frozen.
A fresh source screenshot is implementation evidence; it does not establish
unaided usability, live access, predictive validity or trading performance.

## Gamma persistence heatmap

The [wide](workspace/persistence.svg) and [narrow](workspace/persistence-mobile.svg)
diagrams use the [synthetic ES walkthrough](../docs/wind-tunnel.md#gamma-persistence-heatmap).
They show the three strikes that retain priced rows after removing the 7 a.m.
Pacific expiry. Both walls come from the full calculation. The arrow connects
the dominant strike in each calculation and represents no movement in price.

With the checkout installed, regenerate both layouts into a new directory.

```sh
python scripts/refresh_persistence_preview.py /tmp/gex-expiry-charts
diff assets/workspace/persistence.svg /tmp/gex-expiry-charts/persistence.svg
diff assets/workspace/persistence-mobile.svg /tmp/gex-expiry-charts/persistence-mobile.svg
```

The [generator](../scripts/refresh_persistence_preview.py) uses checkpoint 33
of ES Wind Tunnel Lab and the volume proxy. Only the nearest-expiry exclusion
changes. The diagram uses the same signed sums and square-root color scale as
the browser. File hashes, dimensions and input identity are in the
[visual inventory](visual-provenance.json).

## Workspace browser evidence

The [0.9.0 run](https://github.com/zrack/gex-terminal/actions/runs/49011563603)
at [5825080](https://github.com/zrack/gex-terminal/commit/58250800a8315158a3cd82a991b284f1c83d1bce)
produced the four original Chrome screenshots below. The repository retains
the unmodified PNGs and [capture manifest](workspace/workspace-capture.json)
after the temporary CI archive expires.

| Screen | What to look for |
| --- | --- |
| [Workspace](workspace/workspace.png) | Two selected ES sessions and the available research tools |
| [Chart](workspace/baseline-chart.png) | First Watch before the second look |
| [Reveal](workspace/baseline-review.png) | Gamma evidence, both Watches and first qualifying times |
| [Ledger](workspace/ledger.png) | Weekly synthetic review with the saved note |

The README [wide](workspace/replay.svg) and [narrow](workspace/replay-mobile.svg)
charts illustrate that decision. The application shows the pre-cutoff chart
and result separately. The illustration puts them on one time axis for
retrospective review. The dotted lines extend the two prices back for
reference. Gamma evidence was hidden during the first choice.

To check the drawing, generate the bundled capture with
[`personal_baseline.demo`](../gex_terminal/personal_baseline.py) and compare
its digest to `synthetic_baseline_sha256` in the manifest. Plot the 61
underlying ticks in order from 6:30 to 7:30 a.m. Pacific at one-minute
intervals. Mark the first observation within 0.25 points of each choice
strictly after 7:00. The [worked example](../docs/personal-baseline.md#follow-a-synthetic-decision)
lists both prices and times. The second look is randomized, so another
run can show only the chart. Lock times and journal times also vary.

The Ubuntu Python 3.12 CI job generates the **workspace-previews** artifact
with a fresh desktop screenshot and a checksum manifest. It uses generated
ES/NQ captures, checks selection persistence, narrow screens and an isolated
two-pass launch. Download it from the corresponding Actions run within 14
days. Regenerate in an installed checkout with Google Chrome and the CI test
dependency `playwright==1.55.0` using
`python scripts/refresh_workspace_preview.py /tmp/new-workspace-previews`.
The output directory must be new. No customer data is used.

The 0.8 walkthrough adds `baseline-chart.png` and `baseline-review.png` and
verifies the downloaded decision against its checksum.

The 0.9 walkthrough adds `ledger.png` after a synthetic weekly review and
journal reload. It checks filtering, archive recovery, and the original
receipt opened from the ledger. All images are regenerated on each CI run.

## Wind Tunnel Lab and Confluence

The [landscape](workspace/exposure-landscape.png) and
[heatmap](workspace/expiry-removal.png) show two views of a single
synthetic calculation in the [source build](https://github.com/zrack/gex-terminal/commit/36bcd503255bc7b1613f507eb894bf61d31f5411).
Use **ES Wind Tunnel Lab** at the last checkpoint (index 33). Keep the volume
proxy and zero price, volatility and time shifts. In Overview, select the
6,000 strike and remove the nearest expiry. Capture Persistence with
**Original expiries** selected. Switch to Exposure landscape and rotate
the 3D chart to see the two surfaces in profile.

Both screenshots use the app's own controls and unedited Chrome pixels.
The viewport is 1200 × 1040 at device scale 1. The capture starts at the
research tabs and spans 1200 × 820 pixels. Browser time is Pacific.
See the [visual inventory](visual-provenance.json) for hashes and versions.

The two new diagrams are editable SVGs. Reproduce the values from an installed
source checkout in a private folder with new filenames.

```sh
gex-terminal wind-tunnel research confluence --output lab.json
gex-terminal wind-tunnel research verify-confluence --input lab.json
```

- **Model walls** ([wide](workspace/model-walls.svg), [narrow](workspace/model-walls-mobile.svg)).
  Compare each model's `gamma_wall` with `without_nearest.gamma_wall`
  under `inputs.agreement.result.models`. The branches compare calculations
  at fixed spot. No time passes.
- **SPX basis** ([wide](workspace/spx-basis.svg), [narrow](workspace/spx-basis-mobile.svg)).
  Compare the `spx` and `es` levels under `inputs.map.result.maps.daily`.
  The fixture declares ESU26 and a +30 basis at 13:35 UTC on September 4.
  The separate Expected move example uses +25 on August 21.

### Standalone Expected Move Map

The [desktop diagram](workspace/expected-move.svg), [phone diagram](workspace/expected-move-mobile.svg)
and [results panel](workspace/expected-move-screen.png) use the August 21
synthetic close. In **Overview → Expected move**, choose **Synthetic example**.
The screenshot captures the expanded panel in Chrome at a viewport of
1180 × 1150 and device scale 1. The synthetic ESU26 and SPX observations
at 20:00 UTC give a basis of 6,025 − 6,000 = 25 points.

```sh
gex-terminal wind-tunnel research map --output map.json
gex-terminal wind-tunnel research verify-map --input map.json --output replay.json
```

Use each horizon under `result.maps`. The diagrams and the app place the two anchors
on the same vertical line. Horizontal distance measures points from the
respective anchor on a common scale. The labels show native SPX and
projected ESU26 levels rounded to two decimal places where needed. No
price path or later observations enter the illustration.

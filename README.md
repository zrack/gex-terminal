# GEX Terminal

GEX Terminal is an open-source app for studying gamma exposure (GEX) in ES
and NQ futures. Inspect the options behind a price level in **Terminal**.
Open **Market Wind Tunnel** in your browser to see which levels move when
you change an assumption, or replay a decision against the prices that followed.

[Try the offline demo](#try-the-demo) · [Expected Move Map](#expected-move-map) · [Review a decision](#would-you-have-changed-your-mind)

![Wind Tunnel exposure landscape. With the nearest expiry removed, the gold surface is flatter than the original cyan surface. The dominant ES gamma wall changes from 6,000 to 6,050.](assets/workspace/exposure-landscape.png)

*In this synthetic ES replay, price stays at 6,005. Removing one expiration
moves the gamma wall, the strike with the largest absolute net exposure,
from **6,000** to **6,050**.* [Full-size landscape](assets/workspace/exposure-landscape.png)

## Try the demo

From a checkout of `main` on macOS or Linux, run the following commands.
For Python 3.11, use `python3.11` on the first line. After installation,
the examples run locally without a market data account.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install .
gex-terminal wind-tunnel workspace
```

1. Leave all sessions unselected. Choose **Explore & investigate** and keep the workspace tab open.
2. In **ES Wind Tunnel Lab**, select **6000** in the Overview strike chart. That opens **Persistence**.
3. Choose **Remove nearest expiry**. Compare the original and scenario columns, then open **Exposure landscape**. Rotate the 3D chart or use the 2D time slices that appear when WebGL is unavailable.

Keep the workspace running while you explore. To try **Terminal** alongside
it, open a second shell in the repository, activate the same environment
and run `gex-terminal --demo`. Press **w** to send a copy of the current
checkpoint to Wind Tunnel. Press **Ctrl+C** in the first shell when
you’re done with the workspace.

[Installation guide](docs/first-run.md) · [Use saved ES or NQ sessions](docs/workspace.md#review-saved-sessions)

[Plan your own comparison](https://github.com/zrack/zrack/blob/main/playbooks/README.md#4-run-an-experiment-and-decide-next) with the field manual. Write down what you expect to move before removing the expiry.

## Which expiry holds up the gamma wall?

Look at **6,050** in the [full-size heatmap](assets/workspace/expiry-removal.png). Its exposure barely changes when you
remove the 7 a.m. Pacific expiry. How did it become the dominant wall?

![Persistence heatmap in the synthetic ES lab. The 6,000 row drops from +408.09M to +34.80M USD per 1% move. The 6,050 row shows +53.56M in both columns at display precision.](assets/workspace/expiry-removal.png)

The answer is one row down. The expiring options account for **91.5%** of
the exposure at 6,000 in this example. Take them out and exposure there
drops from **$408.09 million** to **$34.80 million** per 1% move. At 6,050
it stays near **$53.56 million**.

This calculation uses volume as a proxy for positions. Return to **Overview**
and choose **Compare three positioning models**. All three start with the
same wall. With the nearest expiry removed, both volume models select
**6,050**. Open interest puts the wall 100 points lower at **5,950**.

<picture>
  <source media="(max-width: 640px)" srcset="assets/workspace/model-walls-mobile.svg">
  <img src="assets/workspace/model-walls.svg" width="100%" alt="All three models select 6,000. Without the nearest expiry, both volume models select 6,050 and open interest selects 5,950. ES remains at 6,005.">
</picture>

[How the heatmap works](docs/wind-tunnel.md#gamma-persistence-heatmap) · [Model assumptions](docs/model-assumptions.md#gamma-wall-and-concentration)

## Expected Move Map

In **Overview → Expected move**, choose **Synthetic example**. The August 21
SPX close is **6,000**. Using the same volatility estimate, the map puts
the daily walls 60 points on either side of that close. For five sessions,
the distance grows to 60 × √5, or **134.16 points**.

The September ES contract (ESU26) is at **6,025** at that close. The
difference between the futures price and SPX is the basis. Add those
**25 points** to each SPX level to find its ESU26 equivalent.

<picture>
  <source media="(max-width: 640px)" srcset="assets/workspace/expected-move-mobile.svg">
  <img src="assets/workspace/expected-move.svg" width="100%" alt="Synthetic Expected Move Map. Daily walls span 5,940 to 6,060 on SPX and 5,965 to 6,085 on ESU26. Weekly walls span 5,865.84 to 6,134.16 on SPX and 5,890.84 to 6,159.16 on ESU26. Each shelf is halfway from the anchor to a wall.">
</picture>

The diamond marks the anchor. The circles mark the shelves halfway to
each wall. The map estimates the size of a move. It cannot tell you which
way price will go or whether it will stay inside the walls.

<details>
<summary><strong>See the daily and weekly levels in Wind Tunnel</strong></summary>

![The app’s Expected Move Map and table for the August 21 synthetic close, with both sets of SPX walls, shelves and anchors alongside the ESU26 projection.](assets/workspace/expected-move-screen.png)

[Full-size results](assets/workspace/expected-move-screen.png) · [Save and verify a map](docs/offline-research.md#expected-move)

</details>

## Where does an SPX level land on ES?

Choose **Overview → Confluence → Synthetic ES example**. This September 4
example has the same daily SPX lower shelf at **5,970**. In the August
map it projected to **5,995** on ESU26. Why does it land at **6,000** here?

At the September checkpoint, ESU26 is at 6,005 and SPX is at 5,975.
The basis is now **+30 points**. Each projection uses synchronized
prices for that contract and time. If those prices are missing, the
[map](docs/offline-research.md#expected-move) still shows the native SPX levels.

<picture>
  <source media="(max-width: 640px)" srcset="assets/workspace/spx-basis-mobile.svg">
  <img src="assets/workspace/spx-basis.svg" width="100%" alt="The five native SPX levels from 5,940 to 6,060 project to ESU26 levels from 5,970 to 6,090. The lower shelf at 5,970 projects to 6,000.">
</picture>

The projected shelf lands on the original gamma wall. A personal level at
**6,000.50** joins the group within two ticks. Confluence shows how close
the levels are. Several walls calculated from the same options chain still
share one source.

## Would you have changed your mind?

Back in the workspace, clear the session selection and choose
[**Personal baseline**](docs/personal-baseline.md) → **Start or resume**.
Pick a level on the price chart and lock your reasoning. The app randomly
gives you a second look with or without gamma information. Keep your level
or change it, then lock your final choice.

<picture>
  <source media="(max-width: 640px)" srcset="assets/workspace/replay-mobile.svg">
  <img src="assets/workspace/replay.svg" width="100%" alt="Separate synthetic ES replay. Price comes within one tick of 5,000 at 7:02 a.m. Pacific and 5,002.50 at 7:22. Both choices score one test.">
</picture>

Both choices get the same 30 minutes. In this separate synthetic replay,
you switch to **5,002.50**. At 7:22 a.m. Pacific, price
comes within one tick. Your first choice, **5,000**, passed the same
test 20 minutes earlier. The [decision ledger](docs/decision-ledger.md)
records a tie.

<details>
<summary><strong>See the price chart, the reveal and the weekly ledger</strong></summary>

![Personal baseline with a first choice of 5,000 on a price-only ES chart](assets/workspace/baseline-chart.png)

![Gamma evidence and the original and revised levels scored against the same 30 minutes](assets/workspace/baseline-review.png)

Choose **Review decisions → Synthetic practice** to reopen the decision and add a private note.

![Weekly ledger with one synthetic ES session, a tie and a journal note](assets/workspace/ledger.png)

</details>

## What changed on main?

These additions to the open-source core remain [unreleased](CHANGELOG.md#unreleased).

| Work | What you can check |
| --- | --- |
| [0.10 · Expected Move Map](docs/offline-research.md#expected-move) | Save daily and weekly SPX levels with their ES projection. Reopen the original inputs when you compare a gap scenario. |
| [0.11 · Confluence](docs/offline-research.md#model-agreement-and-confluence) | Compare three positioning models and inspect nearby levels by source, contract and cutoff. |
| [0.12 · Wind Tunnel Validation](docs/offline-research.md#reaction-and-calibration) | Compare first and final choices, examine what followed a visit and check original maps against later sessions. Missing coverage stays visible. |

The [offline study tools](docs/validation-path.md) let you rehearse a pilot
and verify saved inputs and results as of the original cutoff. Even if
every weekday in the ES history under review were usable, we could form
at most **2,548** independent three-date blocks. A confidence interval
with a half-width of 0.10 requires at least **3,830** under this design.
[Why the confirmatory study is on hold](docs/validation-path.md#12f9-confirmatory-study-decision)

## Current status

**Research alpha · 0.9.0**. The examples and screenshots use synthetic data.
Gamma exposure is a modeled estimate. A price visit tells you nothing about
fills or profit. Predictive validity remains unmeasured. Check
[provider readiness](docs/adapters.md) before using external data.

[All guides](docs/README.md) · [Visual sources](assets/README.md#wind-tunnel-lab-and-confluence) ·
[Architecture](docs/architecture.md#c4-views) · [Roadmap](ROADMAP.md) ·
[Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) ·
[Security](SECURITY.md) · [MIT license](LICENSE)

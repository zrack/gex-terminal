# GEX Terminal

**Would seeing gamma exposure change which level you watch?**

GEX Terminal is an open-source research tool for ES and NQ futures. Lock your
first choice on a price chart. Take a second look with or without gamma data.
Then replay the same 30 minutes for **both choices**, even if you never placed a trade.

<picture>
  <source media="(max-width: 640px)" srcset="assets/workspace/replay-mobile.svg">
  <img src="assets/workspace/replay.svg" width="100%" alt="Synthetic ES replay. The first choice of 5,000 was tested at 7:02 a.m. Pacific and the revised choice of 5,002.50 at 7:22. Both scored one test.">
</picture>

In this synthetic replay, you switch from **5,000** to the **5,002.50** gamma
wall. At 7:22 a.m. Pacific, price comes within one tick of the new level.
**Your first choice passed the same test 20 minutes earlier.** The ledger
records a tie.

<details>
<summary><strong>See the actual replay and weekly review</strong></summary>

**Before the reveal** · Lock your first level and explain why you chose it.

![Price-only ES chart and first choice of 5,000 in Personal baseline](assets/workspace/baseline-chart.png)

**After the reveal** · Compare the first and final choices against the same prices.

![Gamma evidence and a tie between the original and revised levels](assets/workspace/baseline-review.png)

**At the end of the week** · Reopen the decision, compare outcomes and add a private note.

![Weekly decision ledger with one synthetic ES session, one tie and a journal note](assets/workspace/ledger.png)

[How these visuals were made](assets/README.md#workspace-browser-evidence)

</details>

## Which expiry holds up the gamma wall?

In this synthetic ES example, **6,000** is the dominant gamma wall. Remove
the contracts expiring at 7 a.m. Pacific and **6,050** takes its place.
Exposure at 6,050 barely changes. Most of the exposure at 6,000 disappears.

<picture>
  <source media="(max-width: 640px)" srcset="assets/workspace/persistence-mobile.svg">
  <img src="assets/workspace/persistence.svg" width="100%" alt="Synthetic ES gamma heatmap. Removing the 7 a.m. Pacific expiry reduces modeled net exposure at 6,000 from +408.09M to +34.80M USD per 1% move. The dominant wall shifts to 6,050.">
</picture>

[Try the heatmap](docs/wind-tunnel.md#gamma-persistence-heatmap) in **Explore & investigate → Persistence**.

## Try the demo

Run these commands from the repository folder on macOS or Linux. Use
`python3.11` in the first line if you have Python 3.11. The demo runs
offline after installation, without a market data account.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install .
gex-terminal wind-tunnel workspace
```

1. In **Personal baseline**, leave the session selection empty and choose **Start or resume**.
2. Lock a level and your reasoning. The app randomly assigns a chart-only or gamma-assisted second look. Keep or change your level, then lock again.
3. Open **Review decisions** and choose **Synthetic practice** to find your result.

[Installation guide](docs/first-run.md) · [Use saved ES or NQ sessions](docs/workspace.md#review-saved-sessions)

## Explore further

| What you want to know | Where to look |
| --- | --- |
| Where do the modeled SPX shelves fall on ES? | [Offline research](docs/offline-research.md) |
| Which strikes drive the modeled exposure? | [Terminal](docs/first-run.md) · `gex-terminal --demo` |
| Would the levels move if volatility changed? | [Market Wind Tunnel](docs/model-comparison.md) |
| Did switching levels gain or lose a test? | [Personal baseline](docs/personal-baseline.md) |
| How often did my original choice do just as well? | [Decision ledger](docs/decision-ledger.md) |

## Current status

**Research alpha · 0.9.0 with [unreleased changes](CHANGELOG.md#unreleased).** Gamma exposure (GEX) is a [modeled estimate](docs/model-assumptions.md).
Missing coverage leaves a result unknown. A test measures a price visit.
It says nothing about fills or profit. Predictive validity remains unmeasured. Check
[provider readiness](docs/adapters.md) before using external data.

[All guides](docs/README.md) · [Architecture](docs/architecture.md#c4-views) ·
[Roadmap](ROADMAP.md) · [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) ·
[Security](SECURITY.md) · [MIT license](LICENSE)

# Personal baseline

[Saved ES presets and separate validation reports](offline-research.md#presets-and-paired-review) use the existing chart-first records.

**Question** — At a chosen time, which price would I watch without seeing
options data? Did revisiting that choice add an observed price test?

1. Run `gex-terminal wind-tunnel workspace` and open **Personal baseline**.
   Clear the session selection to practice with a deterministic synthetic ES
   example, or register and select one [saved ES or NQ capture](workspace.md).
2. For saved data, enter the Pacific minute you chose **before inspecting the
   outcome**. Blank selects 7:00 a.m. on the first day with a price in the
   6:30–7:00 a.m. Pacific window. The demo uses October 12, 2026 at 7:00 a.m.
   Pacific. No flip is needed. Preserve no-flip days in any planned sample.
3. Choose a price-only reference or enter a personal level. Lock one positive
   quarter-point Watch and a short rationale. The line connects up to 480
   sampled observations. It cannot establish a visit between recorded prices.
4. The server assigns a second chart-only look or the same chart with gamma
   evidence after the first lock. If the linked option data cannot support a
   level, the gamma arm says so. The assignment remains fixed on reopening.
   Keep or change the Watch, explain why and lock again.
5. Inspect both outcomes and the nearest original reference. Download the
   decision record. A record includes private reasoning and derived chart
   data. Keep it local and confirm your rights before any sharing.

## Follow a synthetic decision

At 7:00 a.m. Pacific, the last recorded ES price is 4,999.50. The trader
locks 5,000, a round number that is also the high of the opening 15 minutes.

![The chart stops at the cutoff. The first Watch and rationale are ready to lock.](../assets/workspace/baseline-chart.png)

In this run, the second look shows gamma evidence. The trader switches
to 5,002.50, where the modeled gamma and call walls coincide. You may get
the chart-only second look instead.

![Completed comparison showing both choices, their first test times and a tie](../assets/workspace/baseline-review.png)

The first qualifying prices are 4,999.75 at 7:02 and 5,002.25 at 7:22.
Each is one tick below its respective level. Both choices score one test.
The [weekly ledger](decision-ledger.md) records a tie after a change.

## Reading the result

A price test requires an accepted observation within one tick of the Watch,
strictly after the cutoff and within 30 minutes. A price can be a midpoint.
Both choices require the horizon, the same underlying provider and contract,
ordered events and price gaps no larger than five minutes. Missing coverage
means **unknown**, even when an early visit was observed. This is stricter
than the separate flip decision brief. A gained test counts +1 and a lost
test counts −1. A tie counts zero when both choices are observable. Closest
uses absolute distance to spot across the first Watch and automatic price
references, with lower price breaking ties.

The exercise does not measure a bounce, execution, profitability or causal
value. Random assignment alone cannot remove case selection, memory,
differences in time spent, or repeated exposure to the same trading day.
The clock is market event time. Point-in-time feed availability remains a
separate research requirement.

## Which prices appear

| Reference | Calculation and limits |
| --- | --- |
| Opening range | First 15, 30 and 60 completed minutes from 6:30 a.m. Pacific |
| Overnight | 3:00 p.m. on the previous calendar day through the regular open |
| Prior session and pivots | Prior weekday 6:30 a.m.–1:00 p.m. Pacific high, low and last observed close. P = (H + L + C) / 3, R1 = 2P − L, S1 = 2P − H |
| EMA | 8, 9, 20 and 21 periods on completed 10-minute bars from the open, seeded with the simple mean |
| VWAP | Observed regular-session futures trades only. Requires positive integer incremental volume and explicit futures trade price source throughout. A quote-only stream is insufficient |
| Round levels | Multiples of 25 ES or 100 NQ points bracketing spot |
| Gamma arm | Terminal positioning proxy for linked contracts. Coincident walls share a price. A strike-profile crossing is rounded to the tick |

Research windows use fixed weekdays in America/Los_Angeles, with no exchange
holiday or early-close adjustment. Completed ranges exclude the right edge.
Sparse or unfinished windows are labeled unavailable. Check the session and
roll calendar before relying on any reference.

## Resume and verify

Use the same workspace, capture, cutoff and build to resume. The workspace
keeps first and final commitments and a completed JSON record. Interrupted
scoring can finish on reopening. Record identity uses the capture bytes and
cutoff. A second file of the same day is not independent evidence. The hub
supports eight unfinished cases in memory. Restart to release unused cases.
Back up the workspace including lock files and retain the separate original
capture and build. A stored result can be viewed after upgrading. Exact
recomputation requires the original version and matching calculation identity.

```sh
gex-terminal wind-tunnel verify-baseline ./practice.json
gex-terminal wind-tunnel verify-baseline ./decision.json --capture ./original.gex-session.jsonl
```

The first command regenerates the built-in example. The second reads the
specified original. Success checks the recorded prefix, disclosed evidence,
choices and numerical outcomes. A checksum detects accidental changes. It
cannot establish a person's intent or authenticate a historical timestamp.

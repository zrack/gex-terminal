# GEX 0.10 · Market Overview and Expected Move Map

L2 · Local implementation · [Roadmap](../../ROADMAP.md#0100-market-overview)

Before opening the heatmap, a trader should be able to tell which contract,
time and assumptions produced a wall. Start on a neutral workspace. Keep
blind decisions free of exploration data and flag prior exploration.

| Order | Delivery | Independent check |
| --- | --- | --- |
| 10A | Overview of the original checkpoint, Pacific clock, walls, net, pricing and IV age | Compare with the calculation. Switch to missing data and check for old values. |
| 10B | Signed strike and expiry charts with exact tables | Sum both against priced net. Distinguish intraday expiries and undated rows. |
| 10C | Open Persistence on the selected strike or expiry and restore | Lab 33 volume at 6,000 has 91.5% nearest share. Removal shifts the wall to 6,050. |
| 10D | Freeze native SPX close, annual volatility percent, calendar, source and cutoff in a versioned offline receipt | 6,000 and 15.8745078664 give 30/60 daily, 120 over four sessions and 134.16 over five. Reject future inputs. |
| 10E | Add synchronized ES minus SPX for the named contract. Save a cash-open scenario separately with its reason | Check both basis signs, rollover, stale cash, replay and write refusal. 6,060 plus 25 gives 6,085. |

The maintainer owns release review. Revert the incremental commits in reverse
order to disable these views. Preserve original files. The ten-replay task
and unfamiliar-session timing still need participants.

## Local evidence

The [guide](../offline-research.md) describes the offline inputs. Chrome
(`python -m scripts.verify_overview`, optional Playwright) summed both tables
against the displayed net, removed and restored the nearest expiry, and
displayed 6,085. A wheel installed to an isolated target outside the checkout
reproduced the original bytes and refused overwrite. The lab supplies the
ES root only. A missing contract month stays unverified in Overview.

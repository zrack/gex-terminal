# Review decisions

Use the dashboard to answer one question each week. **When I changed a
Watch, which observed visits did I gain and which did I give up?** Keep the
chart-only group visible when evaluating a gamma-assisted second look.

1. Open `gex-terminal wind-tunnel workspace` in the same directory you used
   for [Personal baseline](personal-baseline.md). Finish any active case.
2. Choose **Review decisions**. Saved captures appear by default. Choose
   **Synthetic practice** to see the bundled example. These groups stay separate.
3. Select **Weekly**, a session week and ES or NQ. Use **Monthly** for a
   longer view. Compare the paired counts for each second look. Check how
   often a gamma assignment actually supplied levels. Inspect unknowns and
   repeats before narrowing to changed prices or a cutoff window.
4. Open **Review** on a lost visit. Compare both rationales, the nearest
   price reference, the capture identity and the build. Return and use the
   journal to record one rule to test on unfamiliar sessions. Notes append
   separately. Reopening or annotating a decision never rescores it.
5. Choose **Print summary** for the filtered report. **Export full private
   ledger** downloads all completed personal decisions and notes across
   filters and sources. Keep exports private and respect data permissions.

![Weekly synthetic ES review showing one paired decision, zero net tests and a journal entry](../assets/workspace/ledger.png)

*In the [worked example](personal-baseline.md#follow-a-synthetic-decision),
the trader moved the Watch ten ticks. Both levels were tested. The ledger
records one tie and zero net tests. The chart-only group has no observations.*

## Read the counts

A test is a matching recorded price within one tick of a Watch in the next
30 minutes. Both Watches need usable coverage. The dashboard compares
visits, without modeling entry, direction, fills, risk, fees or P&L.

| Result | First Watch | Final Watch |
| --- | --- | --- |
| Gained | No test | Tested |
| Lost | Tested | No test |
| Tied after a change | Both tested or neither tested | Same outcome at a different price |
| Unchanged | Known outcome | Same price |
| Unknown | Either side lacks a usable observation window | Excluded from paired counts |

Net tests equal gains minus losses. For example, two gains and one loss
would give +1 observed visit. If a fourth included decision is unknown, net
is withheld. An empty paired sample or invalid ledger item also hides net.
Filtering to gains alone changes the question. Check all decisions first.
Neither arm comparison nor a favorable count establishes a causal effect.

For each market, source category and Pacific session day, the completed
decision with the earliest first lock counts. The decision ID breaks ties.
All other reviews remain available. Eligibility is applied before filters,
even across contracts, cutoffs and builds. Completing an earlier pending
decision can change eligibility. Session days advance at 3 p.m. Pacific,
weeks start on Monday and months use the session date. These are grouping
rules without exchange holiday adjustments. They cannot detect prior
knowledge or repeated reviews in other workspaces.

## Keep a recoverable copy

Stop writers before backup. Retain the full private workspace, original
normalized captures and original runtime separately. For a portable subset,
run the following commands using new output and restore paths.

```sh
gex-terminal wind-tunnel ledger --workspace ./wind_tunnel_workspace
gex-terminal wind-tunnel ledger --workspace ./wind_tunnel_workspace --output ./decisions.json
gex-terminal wind-tunnel restore-ledger ./decisions.json --workspace ./recovered
gex-terminal wind-tunnel workspace --workspace ./recovered
```

The JSON includes chart samples, levels, choices, rationales, outcomes,
receipt hashes and timestamped notes. It excludes raw captures, separate lock
files, incomplete decisions, preferences and other research tools. Restore
checks the archive in a temporary directory and requires a new destination.
Keep the original until the recovered counts and receipts agree.

The ledger reads completed 0.8 decisions in place. To resume an older
unfinished decision or [recompute a result](personal-baseline.md#resume-and-verify),
use the original build and environment. Checksums detect accidental changes.
They cannot prove authenticity, source permissions or participant behavior.

A workspace supports up to 1,000 personal decisions including pending cases,
1,000 journal notes of 1–500 printable characters, 4,096 directory entries and
128 MiB of decision, lock and journal data. JSON export is limited to 32 MiB.
If a limit is reached, preserve the full workspace and start a new one.
If an item is invalid, preserve the directory and recover from a known good
copy. Export stops on invalid items to avoid creating an incomplete archive.

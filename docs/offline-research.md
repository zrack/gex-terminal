# Offline ES research

Start in **Explore & investigate → Overview**. A checkpoint with 6,000 as
its gamma wall may have most of that exposure in a single expiration. Select
the strike or an expiry to open Persistence, remove the nearest expiry and
restore it. Return to Overview to see the original totals. The arrows beside
◆ locate price relative to the marked row. Paging affects only the display.

The workspace opens Personal baseline and blind review independently. Its
familiarity reminder uses browser storage for sources launched in Explore
from that workspace origin. A missing reminder cannot establish unseen status.

Saved checkpoints may omit the contract month. Enter a known contract from
the original record in Overview. That label stays in the current tab for
that checkpoint and cannot establish a projection or change a receipt.
The neutral launcher hides saved titles that could disclose a prior choice.

## Expected move

Run these commands from a private folder outside the repository.

```sh
gex-terminal wind-tunnel research map --template --output inputs.json
gex-terminal wind-tunnel research map --input inputs.json --output original.json
gex-terminal wind-tunnel research verify-map --input original.json --output copy.json
```

Open the receipt under **Overview → Expected move**. The synthetic example
is independent of the active gamma checkpoint. For manual or authorized
historical work, set `origin` to `manual` or `authorized-history`. Identify
the source of each observation in `source`. Declare the exchange calendar,
every scheduled date of the target week, any abbreviated dates, and the
preceding SPX cash close. The operator owns the holiday list. Each scheduled
session counts once. A one-day map uses the first date. Times need offsets and at most six fractional digits.

For a 6,000 close and annual volatility of 15.8745078664 percentage points,
multiply 6,000 by 0.158745078664 and by the square root of sessions divided
by 252. The daily move is 60 points to display precision. Each shelf is
halfway from the anchor to a wall. Four sessions give 120 points and five
give 134.16. This volatility proxy cannot establish intraday containment.

Use the actual cash close (16:00 or 13:00 Eastern), a volatility observation
at most five minutes earlier and a cutoff within five minutes of the close.
For ES, supply a dated active contract, matching observed contract and
synchronized ES and SPX prices at the declared projection cutoff. Both
prints must be within five minutes and within one second of each other.
Set `projection.active_on` to the Eastern date you verified the selected
contract was active. Use the full year if the delivery code is ambiguous.
The month check cannot determine the actual roll inside that month.
A basis observed after the first session can project only the weekly map.
A basis of 6,025 minus 6,000 adds 25 points to every native level. A new
contract needs its own observations. Missing projection leaves SPX visible.

For a separate gap scenario, include the entire original receipt as
`original`, give a `reason`, and replace the anchor, volatility, observation
times, cutoff and projection with the first 09:30 Eastern cash-open inputs.
Use a parent already available at that cutoff. Keep the calendar and prior-close reference. Save under a new name. Reopening
verifies the stored inputs and result without fetching later prices. Digests
detect changes relative to a trusted original. They cannot prove provenance.

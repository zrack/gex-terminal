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

## Model agreement and confluence

Choose **Compare three positioning models** on Overview. At synthetic Lab
checkpoint 33 each model selects 6,000. Only raw volume has positive net
exposure. Removing the nearest expiration leaves the OI wall 100 points
below the two volume walls. Save the comparison to keep both states.

```sh
gex-terminal wind-tunnel research agreement --output models.json
gex-terminal wind-tunnel research verify-agreement --input models.json
gex-terminal wind-tunnel research confluence --template --output overlay.json
gex-terminal wind-tunnel research confluence --input overlay.json --output group.json
gex-terminal wind-tunnel research verify-confluence --input group.json
```

Open `group.json` under **Overview → Confluence**. Its synthetic fixture
declares ESU26 for Lab 33 and a single-session calendar. To use a saved
checkpoint, pass a Wind Tunnel calculation request with its portable
`terminal_checkpoint` to `agreement --input`. Supply that receipt and the
verified map as `agreement` and `map`. Bind the actual contract to the
checkpoint digest in `contract_checkpoint` from your own source records.
The checkpoint format alone cannot verify the delivery month. Never infer it
from an option expiry. Keep your original files private.

The projected price and checkpoint must agree on spot and time. An opening
range requires an explicit completed observation at or after 07:00 Pacific.
Each group spans at most `tolerance_ticks` times 0.25 ES points. Overlapping
groups can share rows. A gamma wall, call wall and put wall from one chain
have one options lineage. Positive distance means a level is above spot.
Negative room means price is beyond that wall. The IV age screen uses five
minutes for this comparison. Change the tolerance in the inputs and save a
new receipt to compare group membership. No group indicates a probability.

Use **Verify saved comparison** to reopen a saved three-model comparison.
Check the displayed source, digest and time before comparing it with a chart.
A priced option can lack a usable trade direction. The contributor count
shows how many rows entered the model. If contributors differ by contract
or pricing inputs, the receipt keeps the standalone results and withholds
shared votes and expiry removal. An empty scenario explains why it has no wall.

The input summary reports the oldest checkpoint event and any missing OI
reference dates. A default IV without an observation age cannot qualify a
gamma level for a cluster. Each level carries its own contract and cutoff.
Use one stable source name per independent observation. Relabeling a copy
cannot establish independence. The tool recognizes repeated identifiers and
reserved receipt digests, but cannot verify a person's source declaration.

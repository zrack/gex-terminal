# GEX 0.11 · Model Agreement and Confluence

L2 · Depends on 10E · [Roadmap](../../ROADMAP.md#0110-model-agreement)

A wall can survive a change of model even if net exposure changes sign.
Show each input and each model on the same checkpoint before comparing
native ES observations with projected volatility levels.

| Order | Delivery | Independent check |
| --- | --- | --- |
| 11A | Separate OI, raw volume and directionalized volume under Overview | Reconcile each to its standalone calculation. Preserve unavailable inputs and fallback labels. |
| 11B | Count wall and sign support separately | Lab 33 has three 6,000 walls, two negative nets and one positive. Exercise missing and zero states. |
| 11C | Remove the same exact nearest expiration, retain original and scenario | Reopen OI 5,950 and both volume walls 6,050. Withhold ambiguous comparisons. |
| 11D | Overlay native ES levels and verified ES projection with provenance, signed distances and bounded clusters | Test the tolerance boundary, disagreement, duplicate origins, stale, incomplete and wrong-contract observations. |

The maintainer can roll back this layer without converting 0.10 maps.
Leave interpretation and comprehension checks open for users. No probability,
inventory or trade signal follows from agreement.

## Local evidence

[Offline guide](../offline-research.md#model-agreement-and-confluence).
Standalone results matched the three columns. Chrome opened the synthetic
overlay and expiry comparison. A separately installed wheel reproduced both
files byte for byte. The boundary fixture uses the square root of 252 as
its volatility percent so a half-point span is exact. With the rounded
10D input the computed span is just over two ticks and correctly separates.
The local checks leave contract identity and data rights with the operator.

## Independent review checks

Lab 31 has 16 OI contributors and 15 volume contributors. Shared votes and
removal must be absent. Lab 4 removes the only expiry and must explain the
empty result. A simulated saved checkpoint cannot join an authorized-history
map. Test default IVs, copied digests and mismatched markets before accepting
a cluster. The Chrome check saves and reopens the three columns.

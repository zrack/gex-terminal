# Competitive Landscape and Product Strategy

## December 12, 2026 assessment

**Test Market Wind Tunnel as a weekly decision review for ES traders who
already mark their own levels.** Offer a way to find out whether the extra
information changed what they watched, and whether that switch helped under
a rule they chose in advance. Preserve the option to conclude that their
simpler process was enough. Start alongside the trader's chart and journal.
The first thing to replace is a folder of screenshots and a manual Sunday
review.

This refresh compares public product, methodology and price pages with
[tracked source through PR #56](application-review.md#december-12-2026-review-of-the-decision-workflow)
and the [changelog](../CHANGELOG.md). These are vendor descriptions, without
paid trials, interviews or independent performance measurements. Silence on a
feature means unknown. Prices are USD monthly examples reviewed on this date.
Plans differ in data, billing, access and support. The older comparison below
is dated context.

### Where a buyer can already do the job

| Buyer need | Documented alternative | Implication for GEX Terminal |
| --- | --- | --- |
| Put levels on my current futures chart | [Quant Data](https://help.quantdata.us/en/articles/17701536-gex-levels-for-es-and-nq-futures-spx-and-ndx-gamma-exposure) maps SPX to ES and NDX to NQ. [GammaTape](https://gammatape.com/methodology) maps same-day index and ETF chains, records minute history and documents historical recalculation. [Plans](https://gammatape.com/pricing) start at $24 with 30 days of replay, $49 buys 90 days. | A low-cost substitute for a trader who wants a line. Explain which chain and basis produced the line and preserve what was originally seen. |
| Assess whether a level held | MenthorQ describes [options on futures](https://menthorq.com/academy/gamma-levels/lessons/understanding-gamma-levels/) and separately a [backtesting panel](https://menthorq.com/guide/gamma-levels-backtesting-indicator/) with regime-conditioned close, breach and recovery statistics. [Premium](https://menthorq.com/pricing/) shows $129 after month one. [GEX Levels](https://gex-levels.com/level-stats) publishes an NQ touch, bounce and breach study with sensitivity to thresholds. | A generic wall report already has competition. Close, bounce and our 30-minute visit answer different questions. Never rank vendors by these incompatible rates. |
| Understand intraday positioning | [SpotGamma TRACE](https://spotgamma.com/trace-reloaded-hub/) emphasizes S&P positioning and volatility. [GEXBot](https://docs.gexbot.com/tools/playback/) plays back Classic, State and Orderflow charts. | A new heatmap or timeline has weak switching power. Reconstruct the specific contract update that persuaded the user. |
| Build a quant workflow | [FlashAlpha](https://flashalpha.com/articles/backtesting-futures-gamma-es-nq-historical-gex) describes live options-on-futures analytics and a historical workflow using cash/ETF proxies. [FinzData](https://finzdata.com/point-in-time-gex) markets end-of-day stock and ETF GEX history. | A developer can buy inputs. Demonstrate the difference between replaying native futures-option observations and translating another book. Whether either is more useful is an experiment. |
| Practice decisions without hindsight | [Brier](https://brier.app/) hides future bars, requires a commitment and scores judgment and calibration. | The closest substitute for the **learning experience**. Blind replay and a confidence score alone give little reason to switch. Compare the same person's choices before and after a specific piece of evidence. |
| Review trades or coach a group | [TradeZella](https://www.tradezella.com/trade-replay) replays executions and offers [mentor review](https://www.tradezella.com/mentor-mode). Its [pricing](https://www.tradezella.com/pricing) lists $35 and $59 monthly tiers. | Investigate decisions that never produced an order, including levels dismissed and missed. A team dashboard alone would duplicate an established workflow. |
| Keep my current process | Trader's own levels, chart replay, notes and spreadsheet. This is a proposed interview comparator. | The buyer may need no additional subscription. Measure setup time, repeat effort and which manual step actually disappears. |

### What is different today

The strongest combination found in this sample is a local, capture-bound
experiment with **two locked choices, a fixed attention budget, contract-level
evidence and an explicit cost for the level dropped**. The operator can
inspect the alternative model, remove the driving update at the same cutoff,
and reopen the decisions with the original captures. A first-party page
describing that entire combination did not surface in this review. This
supports a positioning test, not a claim of exclusivity.

For example, imagine six saved ES sessions and only two Watches. The trader
chooses A and B by distance, sees the contract evidence and replaces B with E.
If E is tested and B is not, that swap adds one observed test. If both are
tested it adds zero. If B is unobservable the change is unknown. The closest
two walls are a separate mechanical comparison. None of those outcomes
establishes whether a trade made money. This example illustrates the scoring
rule and contains no study results.

The current experiment asks whether **additional evidence about gamma-selected
levels** changed a choice. Even the first round uses gamma to supply candidates
and timing. It cannot answer the bigger buyer question, “Would I have done as
well with my own levels?” That requires an independently chosen time, a
genuine chart-only plan and a control for taking a second look.

### Which market to test first

| Order | User and trigger | What could earn payment | Evidence that would change the choice |
| --- | --- | --- | --- |
| 1 | Self-directed ES trader with authorized history, an existing level routine and weekly review | Bring a week of sessions, replay choices and reopen the exact disagreements in one sitting | Users cannot supply inputs, cannot name a step replaced, or do not return after the novelty wears off |
| 2 | Futures educator or small desk reviewing the same setup with multiple people | Assign unseen cases and compare independent rationales without collecting positions or accounts | Test only if a facilitator repeats the exercise and case distribution or local reconstruction is permitted |
| 3 | Quant team comparing positioning models | Reproduce a disputed result across builds and data policies with a small supported library | Move up if researchers repeatedly request programmatic reproduction while traders reject the desktop |
| Defer | Retail buyer seeking continuous alerts and turnkey market data | Hosted delivery with a materially easier workflow | Reconsider only with observed preference, feasible data terms and support economics |

The durable advantage, if earned, would be a **user-owned history of decisions
and matched counterexamples** that grows more useful each week. A competitor
can copy a scorecard. Rebuilding a trader's past choices before the outcome
was known is harder. Keep this history exportable. A private archive has no
automatic network effect, and the repository shows no evidence of a paying
market yet. [Roadmap](../ROADMAP.md#market-fit-experiments) owns the tests.

## October 2026 comparison archive

Reviewed October 18, 2026 against the then-current `0.6.0` source and first-party
vendor materials. Local capability notes were refreshed October 19 for saved
ES/NQ sessions and the paired-model Wind Tunnel; vendor prices and claims were
not rechecked during that offline documentation pass. This replaces the
September 3 / `0.4.0` capability snapshot;
earlier assessments remain in Git. [Application Review](application-review.md)
owns current capabilities and historical verification limits;
[Roadmap](../ROADMAP.md) owns sequencing, authorization and exit gates.
Pricing, coverage, rights and product features change: recheck linked sources
before a purchase or commercial decision.

## Assessment

The project has a substantial offline research foundation. Its best product
hypothesis is a bring-your-own-data futures workbench that lets a researcher
inspect what produced a structural read, test the assumptions that change it,
and reproduce the explanation later. That combination still needs observed
repeat use and willingness-to-pay evidence.

Native futures coverage, Black-76, GEX charts, scenarios, higher Greeks, replay,
APIs, MCP and reproducible packs individually already have substitutes. The
commercial test is whether contract semantics, visible data limitations,
controlled model disagreement, local inputs and preserved calculation identity
make a recurring investigation materially easier. This is a product hypothesis,
not a uniqueness, adoption or trading-performance claim.

## Method and Evidence Boundary

The October review combined current source and canonical project documents,
recent merged repair packets, and official vendor product, pricing, method and
source pages. It did not include paid trials, independently measured vendor
latency or uptime, customer interviews, retention, subscriber verification,
contract advice or trading-performance measurement. Vendor claims remain
vendor claims. An undocumented public detail is unknown, not assumed absent.

The supporting full assessment is a derived local report; it does not replace
source authorities or promote readiness. Historical engineering results are
retained in [Application Review](application-review.md). Current strategy must
not interpret those results as user acceptance, live-provider certification or
predictive validity.

<a id="current-product-truth"></a>

## October product snapshot

| Foundation available | Material boundary |
| --- | --- |
| Contract-aware Black-76/Black-Scholes and confirmed-American futures pricing, effective multipliers, explicit pricing/IV/time provenance and visible unpriced coverage | The finite early-exercise model and trade-price IV inversion have declared assumptions; broader expiry/session calendars and independent calibration remain open |
| Separate OI, raw-trade-volume and aggressor-directionalized models, with contribution and disagreement reports | They are distinct proxies; dealer/customer and opening/closing states remain unobserved |
| Captures, deterministic replay, journals, experiments, corpus registration, model profiles and portable receipts | Authorized input, point-in-time eligibility and the retained executable environment are separate obligations |
| Browser Wind Tunnel, scenarios, paired default/directionalized models, price/IV/time grid, sampled fragility and full saved receipts; immutable checkpoints from Terminal or saved ES/NQ sessions | Default launch uses bundled replays; guided capture intake and full-session saved startup have distinct bounds; no general importer, live capture or continuous synchronization |
| Reviewed wheel setup, reusable offline starter, saved ES/NQ full-session combined launch, diagnostics and backup/recovery | Python remains required; data must be locally available and authorized; signed native distribution and generalized licensed-capture migration are not established |
| Exports, static TradingView overlay and a capability-protected Wind loopback HTTP service | The internal service is not a supported public SDK/REST/MCP contract; continuous chart synchronization is not shipped |
| Databento provider normalization and offline multiplier/product/OI repairs; Tradovate ACK-frame repair | Databento remains `live-uncertified`; Tradovate/IBKR remain `scaffold`; fixtures cannot certify actual access or payload coverage |

The checkpoint implementation connects existing capabilities: `w` freezes
demo/replay Terminal state, while `--wind-tunnel-checkpoint PATH` and
`wind-tunnel --checkpoint PATH` provide explicit local CLI transfer. The
`terminal_selected` model preserves Terminal's per-contract trade-first/OI
fallback selection. Self-contained receipts preserve the detached input and
assumption identity for reproduction without the original file/server.
[Wind Tunnel](wind-tunnel.md) owns the user/receipt contract and
[GEX-WIND-HANDOFF-001](work-packets/GEX-WIND-HANDOFF-001.md) owns integration
evidence. This connection does not establish observed user value or authorize
live capture. Complete native captured-session intake and full-session saved
startup are now available in declared bounds; recurring investigation and
observed user value remain separate product questions.

Option-chain quality remains a material product boundary. The current Databento
path uses option trades to derive IV without subscribing to option bid/ask
quotes. The Wind Tunnel now separates captured health, replay mode, contract and
quantity pricing coverage, unpriced explanations and accepted-IV age. Older
observations remain visible rather than acquiring a new clock from a later
underlying tick. This improves interpretation of saved data; it does not create
a synchronized closing chain. Provider quote initialization and calibration
policy still need separately routed work.

Price markers, matched focused/full strike views and compact comparison
transport improve the local review surface. Controlled saved-data benchmarks
and numerical parity checks describe this implementation, not independently
measured speed or UX superiority over the vendors below. No competitor latency,
accessibility or unaided-task benchmark was run in the October 19 offline pass.

No recorded participant activation, tested price, commercial data agreement or
supported recurring live operating envelope is established by this review.
`predictive_validity` remains `unmeasured`.

<a id="current-market-benchmarks"></a>

## October market benchmarks

These are different bundles and jobs. Prices below are the regular public
monthly offers observed in October, not comparable total costs;
professional status, exchange fees, rights and usage limits can change them.

| Product or substitute | Officially documented overlap | Consequence for this project |
| --- | --- | --- |
| [MenthorQ](https://menthorq.com/pricing/) | Premium $129/month after introductory pricing; Pro $349. Its [gamma guide](https://menthorq.com/academy/gamma-levels/lessons/understanding-gamma-levels/) describes native options-on-futures analytics. Integrations and education are prominent. | Native ES/NQ availability alone is insufficient differentiation. Test inspectability and the research workflow rather than assuming a coverage gap. |
| [FlashAlpha](https://flashalpha.com/pricing) | Growth $299/month, Alpha $1,499; [native ES/NQ/API coverage](https://flashalpha.com/for-ai-agents). Its [official futures integration notes](https://github.com/FlashAlpha-lab/flashalpha-mcp#futures-cme) describe futures historical replay as forthcoming. | Direct developer competition; an API, MCP surface or Black-76 calculation alone is a weak commercial boundary. |
| [GammaTape](https://gammatape.com/methodology) | Starter $24, Pro $49, Max $99/month; 30/90-day replay. Inputs are SPX/SPY and NDX/QQQ same-day chains, translated to futures context using basis or ratios. | Strong low-price competition for delivered levels. Preserve the distinction between mapped cash/ETF context and native CME option contracts. |
| [GEXBot](https://docs.gexbot.com/) | Positioning/flow models, higher Greeks, history, APIs, research tools and chart integrations. Its [URL guide](https://docs.gexbot.com/tools/urls/) includes synthetic index-to-future combinations. | OI/flow separation, history and higher Greeks already have commercial substitutes. Native CME chain support was not established by the reviewed documentation. |
| [SpotGamma](https://spotgamma.com/subscribe-to-spotgamma/) | Research, proprietary positioning/flow views, IV and calculator workflows. The reviewed public pricing page contains inconsistent tier/price text, so no single clean price is asserted here. | Polished interpretation and daily habit are substantial competition. A technically richer model needs a coherent recurring user job. |
| [OptionsDepth](https://www.optionsdepth.com/faq) | Intraday positioning/history and API access; the FAQ describes minute snapshots and a 30-day intraday lookback, with separate API fees/limits. | A scenario surface or history alone is insufficient; input semantics, reproducibility and the workflow matter. |
| [CME QuikStrike](https://www.cmegroup.com/tools-information/quikstrike.html) | Options pricing, Greeks, volatility, OI/volume and strategy tools, with free introductory analytics. | Standard calculations and basic scenario work already have an established exchange-backed substitute. |
| [IBKR Risk Navigator](https://www.interactivebrokers.com/en/trading/risk-navigator.php) | Actual/hypothetical portfolio risk and price/volatility/time scenarios. IBKR separately offers [CME equity-index options](https://www.interactivebrokers.com/en/trading/cme-equity-index-options-on-futures.php). | Broad portfolio risk is a different competitive choice. Specific ES/NQ workflow behavior was not independently tested. |
| [Databento](https://databento.com/pricing/) | CME Standard $199/month for personal use; raw market data and historical usage-based access. Its [official Greeks tutorial](https://databento.com/blog/option-greeks) already demonstrates historical/live Black-76 analytics and a dashboard. | A shared historical/live calculation pipeline alone is not distinctive. Personal data access does not authorize redistribution. |
| [QuantLib](https://github.com/lballabio/QuantLib/blob/master/ql/pricingengines/blackcalculator.hpp), [OpenBB](https://docs.openbb.co/odp/python/reference/cboe/options/chains), [Strata](https://strata.opengamma.io/product_coverage/) | Independent Black-model math, options-data tooling and scenario infrastructure respectively. Reviewed OpenBB/Strata pages do not establish a turnkey native ES/NQ chain workflow. | Reuse independent checks and interoperable inputs where useful; an open math kernel alone is a weak moat. |
| [ThetaData](https://www.thetadata.net/faq) | The FAQ says CME futures are not currently supplied; the [roadmap](https://www.thetadata.net/roadmap) places futures/options on the horizon. | Announced coverage is not an available ES/NQ dependency. |

### Replay and receipt distinctions

GammaTape states that archived sessions were recomputed after a September 27
rule change. Its replay is documented as prior-only within a minute, but the
method can be restated across history. That creates a useful product question:
does a user need the calculation as originally produced, an intentional
restatement under the current model, or both? Keep those identities separate;
do not equate restatement with future-data leakage.

FlashAlpha's [October 17 changelog](https://flashalpha.com/docs/changelog)
announces versioned, hash-verified research packs, initially a SPY/QQQ income
pilot. It also documents expiry-impact/strike-dependency analytics. A blanket
claim that only this project supplies reproducible packs or expiry
concentration is therefore unsupported. Futures scope, exact model identity,
authorized input portability and a usable local workflow are more precise
comparison questions.

## Strategic Opening

The strongest opening remains a completed futures research loop:

1. Bring one authorized source into a declared cutoff and contract scope.
2. See missing, stale, fallback and excluded inputs before interpreting a level.
3. Compare separate quantity models on identical inputs and inspect dissent.
4. Carry the exact checkpoint into a controlled scenario.
5. Explain the model-output change and preserve input/build identity.
6. Reproduce and revisit the result, retaining null and failed-data cases.

Scenario effects explain a model output under assumptions. They do not identify
what caused a market move or establish a profitable trade. A governed real
session corpus may strengthen this workflow over time, but that prospective
asset is not an existing moat or a substitute for customer evidence.

Historical research and a live tactical cockpit have different prerequisites.
A rights-authorized historical workbench can test repeat use and payment before
recurring live certification. A live offer additionally needs entitlement,
chain-quality, timing, recurrence, recovery and support evidence. Neither path
is selected solely by this competitive review.

## Recommendations Routed To The Roadmap

The checkpoint handoff is implemented in its bounded demo/replay scope, with
integration status recorded in its packet. The remaining recommendations are
hypotheses with explicit dependencies, not a feature bundle or delivery
commitment:

- Follow the handoff with one supported user-owned capture/historical input
  only when its recurring investigation and rights path are clear.
- Prioritize chain-health/IV initialization, matched-result explanation,
  preserved-build reproduction and explicit contract/session conventions.
- Assemble the existing research tools into a daily review workflow before
  creating a new backtester or storage system.
- Consider skew/term-structure stresses only after IV inputs and surface policy
  support them. Current uniform shifts are useful sensitivity tests.
- Choose quality-aware alerts and one chart integration from observed demand;
  the static TradingView export already exists.
- Stabilize a small SDK/read-only domain interface for a named developer job;
  MCP can be a later client of that contract.
- Gate native-versus-proxy comparisons, selected higher Greeks and portfolio
  P&L on licensed inputs, conventions and an observed task.
- Defer broad provider/symbol coverage, generalized platform APIs, hosted/mobile
  breadth, automated trade calls and free-form AI advice. Artifact-grounded
  explanations need citations, abstention and testable evidence ceilings first.

Keep the MIT kernel useful. Any paid offer must earn its value through the
completed job, supported workflow and viable costs. Databento's personal data
cost and cheap mapped-level competitors make raw-price competition unattractive;
software pricing still requires actual offer tests, rights answers and observed
support effort.

## Historical Context

The September assessment also reviewed Nightglass, Unusual Whales, Quant Data,
Optionomics, TradingFlow and open dashboards. Those remain possible workflow
benchmarks, but their earlier prices and feature inventories were not refreshed
as part of this focused October comparison and are not current claims here.
Nightglass's [terms](https://nightglass.trade/terms) restrict competitive reuse;
public category lessons do not authorize copying interfaces, outputs or
proprietary scoring. Earlier market-volume observations likewise retain their
original observation periods in Git rather than being presented as October
measurements.

[Roadmap](../ROADMAP.md) owns work order and gates;
[Product Vision](product-vision.md) owns durable direction. This review does not
authorize provider connections, purchases, data redistribution, commercial
launch, readiness promotion or predictive claims.

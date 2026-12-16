# Gamma persistence in Market Wind Tunnel

**GEX-WIND-PERSISTENCE · L2 · Offline research**
Base [ce0a712](https://github.com/zrack/gex-terminal/commit/ce0a712193e3881cc6e545dca1a69d5e01a1a0fa).
[User guide](../wind-tunnel.md#gamma-persistence-heatmap) · [Architecture](../architecture.md)

A trader can select a strike, inspect how much each dated expiration contributes,
and test whether the dominant wall changes when the nearest expiry is excluded.
The browser reads existing calculation results. The engine owns repricing,
exclusion and wall selection. The experiment receipt, provider contracts and
blind decision workflow stay unchanged.

| Acceptance | Verification |
| --- | --- |
| Keep same-day expirations separate and reconcile signed cell sums with strike totals | Run `python -m unittest tests.test_wind_tunnel_persistence` across volume, directional volume, open interest, time and IV changes |
| Keep missing rows distinct from a priced zero and withhold shares for unsupported inputs | Check assumed DTE, missing nearest cell, offsetting signs, zero denominator and partial coverage in the same suite |
| Preserve the selected strike when testing an exclusion | In the bundled ES walkthrough, select 6,000. The wall moves to 6,050 and the original nearest share remains 91.5%. Restore the expiry and verify the original totals |
| Keep the README reproducible on phones and desktops | [Regenerate and compare both charts](../../assets/README.md#gamma-persistence-heatmap) |

The separate [validation task](../../ROADMAP.md) measures usability. These
checks establish calculation and display behavior only. Predictive market
validity remains unmeasured.

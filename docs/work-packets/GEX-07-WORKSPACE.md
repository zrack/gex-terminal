# GEX 0.7 · Unified workspace

**Job.** Move from a saved session to a second research activity without
restarting the CLI. The operator controls the files available to the browser.

| Acceptance | Verification |
| --- | --- |
| One entry point, seven mode choices, synthetic first use and valid saved-session ranges | CLI parser, selection and browser tests |
| Independent protected origins, bounded launch and cleanup, no arbitrary paths | Workspace tests including unauthorized requests and cancellation |
| Remember selection and list recent receipts after restart without disclosing blind titles | Workspace history tests |
| Preserve original version checks, commands and research integrity | Compatibility tests, distribution checks and existing CI |

[Guide](../workspace.md) · [Architecture decision](../decisions/ADR-004-research-workspace.md).
The release makes no claims about participant adoption or live operation.

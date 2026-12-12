# ADR 004 · Separate origins for research tools

**Accepted for 0.7.0.** One local workspace owns source registration, preferences
and the lifecycle of tool tabs. A tool keeps its existing CLI preparation,
request contract, capability, receipt store and reveal rules. Run it as an
async task on a distinct ephemeral loopback origin. The workspace passes only
registered selections to an allowlisted mode. The browser supplies no paths.
A launch returns a private fragment link to a detached tab.

This retains independently testable tools and avoids a shared reveal state.
The tradeoff is a tab per tool and a limit of eight active sessions. The
workspace stores only selection identifiers and a tool name as preferences.
Read recent summaries from existing immutable receipts, suppress blind names
and isolate invalid stores. Do not copy captures into a shared database. Keep
the original CLI and checkpoint handoff for scripts and specialized comparisons.

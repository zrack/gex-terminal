# Research workspace

Start the local workspace from a private, writable directory after installing
the package. No provider settings are needed.

```sh
gex-terminal wind-tunnel workspace
```

With **no selection**, try **Explore & investigate** to inspect the bundled
strike structure, or **Blind replay study** to make calls before revealing
synthetic outcomes. Keep the first tab open. Each tool opens in its own local
tab. Allow new tabs for this local site if the browser blocks them.

To try the [gamma persistence heatmap](wind-tunnel.md#gamma-persistence-heatmap),
open **Explore & investigate** without a selection. In **ES Wind Tunnel Lab**,
choose **Persistence**, select **6,000** and click **Remove nearest expiry**.
You can also inspect a saved checkpoint. Exact expiry times and complete
original pricing coverage are needed to report the nearest share.

For a chart-first review, use [Personal baseline](personal-baseline.md) in
the workspace itself. Clear all sessions for practice or select one saved day.

After completing a case, choose [Review decisions](decision-ledger.md).
Select **Synthetic practice** to find the bundled review. Reopen a decision,
append a note and export the private history. Older pending decisions need
the environment that created them.

![Workspace with two synthetic ES sessions selected, a third NQ session available and seven research tools](../assets/workspace/workspace.png)

*Two selected ES sessions enable comparisons. Clear the selection for the
bundled Personal baseline example.*

## Review saved sessions

Only register completed, authorized, normalized ES or NQ captures. Supply the
paths in the terminal so a browser cannot ask the application to read arbitrary
files. Use the same folder and file arguments to resume a later session.

```sh
gex-terminal wind-tunnel workspace --workspace ./wind_tunnel_workspace \
  --saved-es-capture ./monday.gex-session.jsonl \
  --saved-es-capture ./tuesday.gex-session.jsonl
```

Repeat the ES or NQ flag up to 24 files total. Select sessions by market, file
name and digest prefix. The selection and last tool are saved locally. Clear
the selection to return to synthetic examples. A missing file is never silently
substituted by another file with the same name.

| Tool | Selection | Task |
| --- | --- | --- |
| Explore & investigate | None or 1–2 | Inspect a checkpoint, compare assumptions and trace modeled flips |
| Blind replay study | None or 1–8 from one market | Lock calls across a set and review modeled signs |
| Blind replay review | 1–2 | Commit a read before seeing later price and modeled sign |
| Decision brief | 1–2 | Make separate attention and price-test calls |
| Level watchlist | 1–2 | Pick one wall, inspect the drivers and reconsider |
| Watch / Pass scorecard | 2–12 from one market | Allocate a fixed number of Watches |
| Two-pass scorecard | 2–12 from one market | Compare choices before and after contract evidence |

The [standalone commands](wind-tunnel.md) remain available for explicit
checkpoint handoff, choosing a particular flip and advanced two-set comparisons.
A saved workflow can still decline a capture without a qualifying event.

## Save and return

1. Save a receipt **inside the tool**. Return to the first tab and choose
   **Refresh workspace**. The 20 newest receipts are listed across tools.
   Blind decision titles are hidden to avoid giving away the result.
2. Reopen the same tool with the original captures. Use its receipt controls
   to reproduce the calculation. Keep the reviewed application build and
   dependencies. A later version can list an older receipt but exact Wind
   Tunnel reproduction checks the version. Keep old builds for old receipts.
3. Reopening a running tool with the same selection reuses its server. A new
   tab does not restore unsaved browser edits. Save before **End sessions**
   or Ctrl+C. Up to eight tool sessions can run at once.
4. Back up the entire private workspace and the separately stored authorized
   originals. Never share a launch link, raw capture or private receipt by
   default. Preserve damaged folders for recovery and select a new empty
   workspace if necessary. No automatic import from old receipt directories.

Use `--port 0` for a free port or `--no-browser` to open the printed private
link yourself. A workspace is a local process. The application cannot prevent
someone with access to the original data from recognizing a day or inspecting
its future elsewhere.

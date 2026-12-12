"""Smoke-test the loopback workspace and capture its synthetic desktop view.

Run with the project dependencies, Playwright for Python and Google Chrome.
A fresh scratch directory holds only generated sessions. The output contains
screenshots and checksums, never the browser profile, raw sessions or URLs.
"""
import argparse
import asyncio
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys
import tempfile
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from refresh_previews import ROOT, sha256
from refresh_wind_tunnel_scorecard_previews import write_capture


async def synthetic_sessions(directory):
    start = datetime(2026, 10, 12, 15, 30, tzinfo=timezone.utc)
    sessions = []
    for day, (symbol, wall) in enumerate((("ES", 5000), ("ES", 5025), ("NQ", 20000))):
        path = directory / f"synthetic-{symbol}-{day+1}.gex-session.jsonl"
        prices = [(minute, 1 if day == 0 else 0) for minute in range(5, 31, 5)]
        await write_capture(path, start + timedelta(days=day), wall, 0.5, prices,
                            symbol=symbol, put_strike=wall - 1)
        sessions.append((symbol, path))
    return sessions


async def check_width(page, width):
    await page.set_viewport_size({"width": width, "height": 820})
    if await page.locator("body").evaluate("b => b.scrollWidth > b.clientWidth + 1"):
        raise RuntimeError(f"Horizontal overflow at width {width}")


async def check_workspace(page, output):
    from playwright.async_api import expect

    sources = page.locator("#captures input")
    launch = page.locator("#launch-two-pass-scorecard")
    await expect(sources).to_have_count(3)
    await expect(page.locator("#launch-explore")).to_be_enabled()
    await expect(launch).to_be_disabled()
    for index in (0, 2):
        await sources.nth(index).check()
    await expect(page.locator("#refresh")).to_be_enabled()
    await expect(launch).to_be_disabled()
    await sources.nth(2).uncheck()
    await sources.nth(1).check()
    await expect(launch).to_be_enabled()
    await page.reload()
    await expect(launch).to_be_enabled()
    await expect(sources.nth(0)).to_be_checked()
    await expect(sources.nth(1)).to_be_checked()
    await expect(sources.nth(2)).not_to_be_checked()
    await check_width(page, 390)
    await check_width(page, 1360)
    await page.screenshot(path=output / "workspace.png", full_page=True, animations="disabled")

    # Follow a real user click through the workspace's separate child origin.
    async with page.context.expect_page() as child:
        await launch.click()
    scorecard = await child.value
    await scorecard.get_by_role("button", name="Freeze cases and budget").click()
    await expect(scorecard.get_by_role("heading", name="Read 1 · Wall distance")).to_be_visible()
    if (urlsplit(page.url).port == urlsplit(scorecard.url).port or
            "#cap=" in scorecard.url or await scorecard.evaluate("window.opener !== null")):
        raise RuntimeError("The child must be isolated and consume its launch capability.")
    await expect(scorecard.locator(".gex-rank")).to_have_count(0)
    await scorecard.close()


def check_receipt(receipt):
    from gex_terminal.wind_tunnel_server import digest

    fields = {"schema", "chart", "first", "final", "arm", "outcome", "sha256", "capture_sha256", "calculation"}
    if (not isinstance(receipt, dict) or not fields.issubset(receipt)
            or receipt["schema"] != "gex-terminal.personal-baseline.v1"
            or receipt["first"]["price"] != 5000 or receipt["final"]["price"] != 5002.5):
        raise RuntimeError("Downloaded baseline does not match the two locked Watches.")
    if receipt["sha256"] != digest({key: value for key, value in receipt.items() if key != "sha256"}):
        raise RuntimeError("Downloaded decision failed its integrity check.")
    chart = receipt["chart"]
    cutoff = datetime.fromisoformat(chart["cutoff"])
    if (chart["symbol"] != "ES" or chart["synthetic"] is not True
            or cutoff.astimezone(ZoneInfo("America/Los_Angeles")).strftime("%H:%M") != "07:00"
            or not chart["prices"] or any(datetime.fromisoformat(row["time"]) > cutoff for row in chart["prices"])):
        raise RuntimeError("Expected the synthetic ES price prefix through 07:00 Pacific.")


async def check_baseline(page, output):
    """Use the real built-in demo. Both assignment arms must support a manual revision."""
    from playwright.async_api import expect

    panel = page.locator("#baseline")
    price = page.locator("#baseline-price")
    reason = page.locator("#baseline-reason")
    lock = page.locator("#baseline-lock")
    result = page.locator("#baseline-result")
    download = page.locator("#baseline-download")
    await page.locator("#clear").click()
    await expect(page.locator("#captures input:checked")).to_have_count(0)
    await page.locator("#baseline-start").click()
    await expect(panel).to_have_attribute("data-stage", "chart")
    await expect(page.locator("#baseline-chart svg")).to_be_visible()
    await expect(page.locator("#baseline-evidence")).to_be_empty()
    await expect(result).to_be_hidden()
    await expect(download).to_be_hidden()
    await expect(page.locator("#ledger-open")).to_be_disabled()
    await price.fill("5000")
    await reason.fill("Watch the round number on the first read.")
    await reason.blur()
    await check_width(page, 390)
    await check_width(page, 1360)
    await panel.screenshot(path=output / "baseline-chart.png", animations="disabled")
    await lock.click()
    await expect(panel).to_have_attribute("data-stage", "second")
    await expect(result).to_be_hidden()
    await expect(download).to_be_hidden()
    await expect(page.locator("#ledger-open")).to_be_disabled()
    await price.fill("5002.5")
    await reason.fill("Move my Watch 10 ticks higher for the second read.")
    await lock.click()
    await expect(result).to_be_visible()
    await expect(download).to_be_visible()
    await check_width(page, 390)
    await check_width(page, 1360)
    await panel.screenshot(path=output / "baseline-review.png", animations="disabled")
    receipt = await download_json(page, download)
    check_receipt(receipt)
    return receipt


async def download_json(page, button):
    from gex_terminal.wind_tunnel_server import decode_json

    async with page.expect_download() as pending:
        await button.click()
    artifact = await pending.value
    try:
        return decode_json((await artifact.path()).read_bytes())
    finally:
        await artifact.delete()


def check_export(ledger, receipt, note):
    from gex_terminal.ledger_io import restore

    if ledger.get("schema") != "gex-terminal.decision-ledger.v1" or len(ledger["records"]) != 1:
        raise RuntimeError("Expected exactly one baseline decision after reload.")
    record = ledger["records"][0]
    check_receipt(record["receipt"])
    if record["receipt"] != receipt or [item["text"] for item in record["notes"]] != [note]:
        raise RuntimeError("Ledger export differs from the original decision or its journal.")
    # Exercise the real schema, checksums and note bindings on a disposable copy.
    with tempfile.TemporaryDirectory(prefix="gex-export-check-") as temp:
        restored = restore(ledger, Path(temp) / "restored")
        if restored != {"restored": 1, "pending_excluded": 0}:
            raise RuntimeError("The downloaded ledger could not restore the complete practice review.")


async def check_ledger(page, output, receipt):
    from playwright.async_api import expect

    panel = page.locator("#ledger-panel")
    source = page.locator("#ledger-source")
    review = page.locator("#ledger-rows .review")
    journal = page.locator("#ledger-rows .journal")
    notes = page.locator("#ledger-notes li")
    note = "Synthetic exercise. Compare the two distances before interpreting a visit."

    async def open_practice():
        await expect(panel).to_be_hidden()
        await page.locator("#ledger-open").click()
        await expect(panel).to_be_visible()
        await expect(source).to_have_value("saved")
        await expect(review).to_have_count(0)
        await source.select_option("synthetic")
        await expect(review).to_have_count(1)
        await page.locator("#ledger-market").select_option("NQ")
        await expect(review).to_have_count(0)
        await page.locator("#ledger-market").select_option("ES")
        await expect(review).to_have_count(1)
        for period in ("month", "week"):
            await page.locator("#ledger-period").select_option(period)
            await expect(page.locator("#ledger-range option")).to_have_count(1)
            await expect(review).to_have_count(1)
        await journal.click()

    await open_practice()
    await page.locator("#ledger-note").fill(note)
    await page.locator("#ledger-save").click()
    await expect(notes).to_contain_text(note)
    await page.reload()
    await expect(page.locator("#baseline-result")).to_be_hidden()
    await open_practice()
    await expect(notes).to_have_count(1)
    await expect(notes).to_contain_text(note)
    await page.locator("#ledger-note").blur()
    await check_width(page, 390)
    await check_width(page, 1360)
    await page.locator("#ledger").screenshot(path=output / "ledger.png", animations="disabled")
    ledger = await download_json(page, page.locator("#ledger-export"))
    check_export(ledger, receipt, note)
    await review.click()
    await expect(page.locator("#baseline")).to_have_attribute("data-record-id", receipt["id"])
    await expect(page.locator("#baseline-result")).to_be_visible()
    reopened = await download_json(page, page.locator("#baseline-download"))
    if reopened != receipt:
        raise RuntimeError("Reopening the decision changed the downloaded receipt.")


async def loopback_only(route):
    if urlsplit(route.request.url).hostname == "127.0.0.1":
        await route.continue_()
    else:
        await route.abort()


async def refresh(output):
    from playwright.async_api import async_playwright

    sys.path.insert(0, str(ROOT))
    from gex_terminal import __version__
    from gex_terminal.wind_tunnel_workspace import start_workspace

    output.mkdir(parents=True, exist_ok=False)
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(channel="chrome", headless=True)
        try:
            context = await browser.new_context(locale="en-US", timezone_id="America/Los_Angeles",
                                                service_workers="block")
            await context.route("**/*", loopback_only)
            errors = []
            context.on("weberror", lambda error: errors.append(type(error.error).__name__))
            context.set_default_timeout(15000)
            with tempfile.TemporaryDirectory(prefix="gex-workspace-preview-") as scratch:
                directory = Path(scratch)
                sessions = await synthetic_sessions(directory)
                runner, url = await start_workspace(directory / "home", sessions, port=0)
                try:
                    page = await context.new_page()
                    await page.goto(url)
                    await check_workspace(page, output)
                    receipt = await check_baseline(page, output)
                    await check_ledger(page, output, receipt)
                    if errors:
                        raise RuntimeError(f"Unexpected browser errors: {errors}")
                    manifest = {
                        "version": __version__,
                        "browser": browser.version,
                        "synthetic_baseline_sha256": receipt["capture_sha256"],
                        "synthetic_capture_sha256": {path.name: sha256(path) for _, path in sessions},
                        "images": {path.name: sha256(path) for path in sorted(output.glob("*.png"))},
                    }
                    (output / "workspace-capture.json").write_text(
                        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
                finally:
                    await runner.cleanup()
        finally:
            await browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New directory for the images and capture manifest.")
    args = parser.parse_args()
    asyncio.run(refresh(args.output.absolute()))

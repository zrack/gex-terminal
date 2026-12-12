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
                    if errors:
                        raise RuntimeError(f"Unexpected browser errors: {errors}")
                    manifest = {
                        "version": __version__,
                        "browser": browser.version,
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

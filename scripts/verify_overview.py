"""Optional local Chrome acceptance check. Run from a build with Playwright installed."""

import asyncio
import math
import tempfile

from playwright.async_api import async_playwright
from gex_terminal.wind_tunnel_server import start_server


async def main():
    async with async_playwright() as pw:
        temporary = tempfile.TemporaryDirectory()
        workspace = temporary.name
        runner, url = await start_server(workspace, port=0)
        try:
            browser = await pw.chromium.launch(channel="chrome")
            page = await browser.new_page()
            page.set_default_timeout(8000)
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            await page.goto(url)
            await page.wait_for_selector("#original-summary dd")
            print(await page.inner_text("#original-summary"), flush=True)
            net = float(await page.locator("#original-summary dd").nth(1).inner_text())
            charts = page.locator(".distribution")
            assert await charts.count() == 2
            for chart in await charts.all():
                values = await chart.locator("td:last-child").all_text_contents()
                assert math.isclose(sum(map(float, values)), net, abs_tol=1e-5)
            await page.locator(".distribution button", has_text="6000").first.click()
            detail = page.locator(".persistence-detail")
            assert "91.5%" in await detail.inner_text()
            await page.click(".persistence-toggle")
            await page.wait_for_selector(".persistence-toggle:text('Restore nearest expiry')")
            assert "6,050" in await page.inner_text("#metric-scenario-wall")
            await page.click(".persistence-toggle")
            await page.wait_for_selector(".persistence-toggle:text('Remove nearest expiry')")
            await page.click("#tab-overview")
            await page.click("#agreement")
            await page.wait_for_selector("#agreement-result table")
            assert "5950" in await page.inner_text("#agreement-result")
            async with page.expect_download() as download:
                await page.click("#agreement-result button")
            await page.set_input_files("#agreement-open", await (await download.value).path())
            await page.wait_for_selector("#agreement-result :text('Verified comparison')")
            assert "5950" in await page.inner_text("#agreement-result")
            await page.click("#confluence summary")
            await page.click("#confluence-demo")
            await page.wait_for_selector("#confluence-output table")
            assert "ESU26" in await page.inner_text("#confluence-output")
            await page.click(".map-panel:not(#confluence) summary")
            await page.click("#map-demo")
            await page.wait_for_selector("#map-output table")
            assert "6,085" in await page.inner_text("#map-output")
            assert not errors, errors
            await browser.close()
        finally:
            await runner.cleanup()
            temporary.cleanup()


if __name__ == "__main__":
    asyncio.run(main())

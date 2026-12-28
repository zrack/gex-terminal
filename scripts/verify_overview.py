"""Optional local Chrome acceptance check. Run from a build with Playwright installed."""

import asyncio
import json
import math
import tempfile

from playwright.async_api import async_playwright
from gex_terminal import confluence, expected_move
from gex_terminal.wind_tunnel_server import start_server


async def check_comparisons(page):
    wall, basis = page.locator(".wall-chart"), page.locator(".basis-chart")
    assert await wall.locator(".wall-branches strong").all_text_contents() == ["6,050", "5,950"]
    assert "SPX 5,970 → ESU26 6,000" in await basis.inner_text()
    assert "SPX anchor · Sep 3, 2026 · Cash close" in await basis.inner_text()
    assert "Basis as of 2026-09-04T13:35:00Z" in await basis.inner_text()
    assert await basis.locator("circle").count() == 10

    async def check_layout():
        for width in (1280, 901, 390, 320):
            await page.set_viewport_size({"width": width, "height": 880})
            for selector in ("body", "#panel-overview", "#agreement-result", "#confluence-output",
                             ".wall-chart", ".basis-chart"):
                assert await page.locator(selector).evaluate("e => e.scrollWidth <= e.clientWidth"), (selector, width)
            if not await basis.locator("svg").is_visible():
                assert await basis.evaluate("""e => {
                    const [spx, es] = e.querySelectorAll('.basis-prices');
                    return [...spx.children].every((el, i) =>
                        el.getBoundingClientRect().top === es.children[i].getBoundingClientRect().top);
                }"""), width
            for row in await basis.locator(".basis-prices").all():
                assert await row.evaluate("""e => {
                    const boxes = [...e.children].map(el => el.getBoundingClientRect());
                    return boxes.slice(1).every((b, i) => b.left >= boxes[i].right || b.top >= boxes[i].bottom);
                }"""), width
    await check_layout()

    async def upload(record):
        await page.set_input_files("#confluence-file", {
            "name": "group.json", "mimeType": "application/json", "buffer": json.dumps(record).encode()
        })

    data = await confluence.example()
    inputs = data["map"]["inputs"]
    projection = {**inputs["projection"], "spx": 6015.25}
    record = expected_move.build({**inputs, "projection": projection})
    await upload(await confluence.build({**data, "map": record, "horizon": "weekly"}))
    await basis.get_by_text("SPX 5,970 → ESU26 5,959.75").wait_for()
    assert "Weekly expected move" in await basis.inner_text()
    await check_layout()
    projection = {**inputs["projection"], "spx": 5974.875}
    record = expected_move.build({**inputs, "projection": projection})
    await upload(await confluence.build({**data, "map": record}))
    await basis.get_by_text("SPX 5,970 → ESU26 6,000.125").wait_for()
    assert "+30.125 points at every level" in await basis.inner_text()
    await check_layout()
    await upload(await confluence.build({**data, "contract": "ESZ26"}))
    await basis.get_by_text("Native SPX levels").wait_for()
    assert "SPX anchor · Sep 3, 2026 · Cash close" in await basis.inner_text()
    assert "Basis as of" not in await basis.inner_text()
    assert not await basis.locator(".move-es").count()
    assert await basis.locator("circle").count() == 5


async def check_map(page):
    await page.click(".map-panel:not(#confluence) summary")
    await page.click("#map-demo")
    await page.wait_for_selector("#map-output table")
    chart = page.locator(".move-chart")
    assert await chart.locator(".move-prices strong").count() == 20
    assert "6,085" in await chart.inner_text()
    assert "±134.16 points" in await chart.inner_text()
    for width in (1280, 901, 390, 320):
        await page.set_viewport_size({"width": width, "height": 880})
        for selector in ("body", "#panel-overview", ".move-chart"):
            assert await page.locator(selector).evaluate("e => e.scrollWidth <= e.clientWidth"), (selector, width)
        for band in await chart.locator(".move-scale").all():
            assert await band.evaluate("""e => {
                const marks = e.querySelectorAll('line[stroke-width="4"]');
                const left = marks[0].getBoundingClientRect().x;
                const right = marks[1].getBoundingClientRect().x;
                const anchor = e.querySelector('rect').getBoundingClientRect();
                return Math.abs((left + right - anchor.left - anchor.right) / 2) < 1;
            }""")

    async def upload(record):
        await page.set_input_files("#map-file", {
            "name": "receipt.json", "mimeType": "application/json", "buffer": json.dumps(record).encode()
        })

    later = expected_move.projection_input("ESU26", "2026-08-25T14:00:00Z", 5961.75, 6000)
    record = expected_move.build({**expected_move.example(), "projection": later})
    await upload(record)
    await chart.get_by_text("ESU26 unavailable · basis after daily session").wait_for()
    assert await chart.locator(".move-es").count() == 1
    assert "5,961.75" in await chart.inner_text()
    assert "Basis as of 2026-08-25T14:00:00Z" in await chart.inner_text()
    assert "SPX anchor · Aug 21, 2026" in await chart.inner_text()

    record = expected_move.build({**expected_move.example(), "origin": "manual", "vol_percent": 0.0001})
    await upload(record)
    await chart.get_by_text("±0.00038 points").wait_for()
    assert "5,999.99962" in await page.inner_text("#map-output table")
    assert not await chart.locator(".move-intro time").count()
    record["result"]["basis"] = 0
    await upload(record)
    await page.get_by_text("Unknown or damaged research receipt.").wait_for()
    assert not await chart.count()


async def main():
    async with async_playwright() as pw:
        temporary = tempfile.TemporaryDirectory()
        workspace = temporary.name
        runner, url = await start_server(workspace, port=0)
        try:
            browser = await pw.chromium.launch(channel="chrome")
            page = await browser.new_page(locale="en-US")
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
            assert "ES held at 6,005" in await page.inner_text(".wall-chart")
            async with page.expect_download() as download:
                await page.click("#agreement-result button")
            await page.set_input_files("#agreement-open", await (await download.value).path())
            await page.wait_for_selector("#agreement-result :text('Verified comparison')")
            assert "5950" in await page.inner_text("#agreement-result")
            await page.click("#confluence summary")
            await page.click("#confluence-demo")
            await page.wait_for_selector("#confluence-output table")
            assert "ESU26" in await page.inner_text("#confluence-output")
            await check_comparisons(page)
            await check_map(page)
            assert not errors, errors
            await browser.close()
        finally:
            await runner.cleanup()
            temporary.cleanup()


if __name__ == "__main__":
    asyncio.run(main())

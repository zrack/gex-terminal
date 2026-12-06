"""Capture the one-pass and two-pass ES scorecards from the same three synthetic sessions."""

import argparse
import asyncio
from datetime import datetime, timedelta, timezone
from itertools import count
import json
from pathlib import Path
import shutil
import sys
import tempfile
import uuid

from refresh_previews import ROOT, sha256
from refresh_wind_tunnel_review_previews import browser, wind_tunnel


async def write_capture(path, start, wall, distance, prices, *, symbol="ES", put_strike=None):
    from gex_terminal.session_capture import CapturedSessionWriter

    received, ticks = count(), count()
    multiplier = {"ES": 50, "NQ": 20}[symbol]
    writer = CapturedSessionWriter(
        path, source={"provider": "replay", "mode": "replay", "symbol": symbol, "synthetic": True},
        model_inputs={"days_to_expiry": .01, "risk_free_rate": .045, "contract_multiplier": multiplier, "expiry_filter": "all"},
        label=f"Synthetic {symbol} {'scorecard' if put_strike is None else 'Watchlist'} {start.date()}",
        clock=lambda: start + timedelta(seconds=next(received)),
        monotonic_ns=lambda: next(ticks) * 1_000_000_000,
    )
    base = {"schema_version": 2, "provider": "synthetic", "symbol": symbol}
    underlying = {**base, "type": "underlying_tick", "contract_id": f"{symbol}Z6"}
    expiry = (start + timedelta(days=1)).replace(hour=20, minute=0)
    option = {**base, "type": "options_volume_tick", "underlying_contract_id": underlying["contract_id"],
              "strike": wall, "iv": .2, "iv_source": "provider", "expiry": expiry.date().isoformat(),
              "expiry_timestamp": expiry.isoformat(), "instrument_class": "futures_option",
              "volume_semantics": "cumulative", "position_source": "open_interest", "contract_multiplier": multiplier}
    await writer.start()
    await writer.append({**underlying, "event_time": start.isoformat(), "price": wall + distance})
    for second, side, volume in ((1, "P", 10), (2, "C", 40)):
        strike = put_strike if side == "P" and put_strike is not None else wall
        await writer.append({**option, "strike": strike, "option_type": side, "contract_id": f"{side}-{strike}", "volume": volume,
                             "sequence": second, "event_time": (start + timedelta(seconds=second)).isoformat()})
    for minute, offset in prices:
        await writer.append({**underlying, "price": wall + offset,
                             "event_time": (start + timedelta(seconds=2, minutes=minute)).isoformat()})
    await writer.finalize()


STEPS = """
async page => {
  const twoPass = TWO_PASS;
  await page.setViewportSize({width: 1120, height: 900});
  await page.getByRole('button', {name: 'Freeze cases and budget'}).click();
  async function read(watched) {
    for (const wall of ['5,000', '5,025', '5,050']) {
      await page.locator('#queue button').filter({hasText: wall}).click();
      await page.getByLabel('Attention', {exact:true}).selectOption(wall === watched ? 'watch' : 'pass');
      await page.getByLabel('30-minute price call').selectOption(wall === watched ? 'tests' : 'no_test');
    }
    if (await page.locator('#scores').isVisible()) throw Error('Premature reveal');
    await page.locator('#submit').click();
  }
  if (twoPass) {
    await page.getByRole('heading', {name: 'Read 1 · Wall distance'}).waitFor();
    if (await page.locator('.gex-rank').count()) throw Error('First read exposed GEX evidence');
    await read('5,000');
    await page.getByRole('heading', {name: 'Read 2 · GEX evidence'}).waitFor();
  }
  await page.locator('.gex-rank').waitFor();
  await read('5,025');
  const scores = page.locator('#scores');
  await scores.waitFor();
  const cards = await page.locator('#score-grid strong').allTextContents();
  const expected = twoPass ? ['0 tests caught', '1 test caught', '0 tests caught'] : ['1 test caught', '0 tests caught'];
  if (JSON.stringify(cards) !== JSON.stringify(expected)) throw Error('Unexpected scored selections');
  if (!(await scores.textContent()).includes('1 case unscored') && !(await scores.textContent()).includes('1 unscored')) {
    throw Error('Expected one unscored capture');
  }
  if (twoPass && !(await page.locator('#swap-results').textContent()).includes('tests caught: +1')) throw Error('Wrong swap score');
  await page.evaluate(() => window.scrollTo(0, 0));
  const box = await scores.boundingBox();
  await page.screenshot({path: IMAGE, animations: 'disabled', clip: {x:0, y:0, width:1120, height:Math.ceil(box.y + box.height + 12)}});
}
"""


async def refresh(output, cli):
    sys.path.insert(0, str(ROOT))
    output.mkdir(parents=True, exist_ok=False)
    start = datetime(2026, 10, 12, 15, 30, tzinfo=timezone.utc)
    cases = [(5000, .5, [(minute, 1) for minute in range(5, 31, 5)]),
             (5025, 2, [(2, 0)]), (5050, 4, [(2, 3)])]
    with tempfile.TemporaryDirectory(prefix="gex-scorecard-previews-") as scratch:
        directory = Path(scratch)
        flags, inputs, images = [], {}, {}
        for index, (wall, distance, prices) in enumerate(cases):
            path = directory / f"synthetic-{wall}.gex-session.jsonl"
            await write_capture(path, start + timedelta(days=index), wall, distance, prices)
            inputs[path.name] = sha256(path)
            flags.extend(("--saved-es-capture", str(path)))
        for mode in ("watch-scorecard", "two-pass-scorecard"):
            image = f"wind-tunnel-{mode}.png"
            recipe = directory / f"{mode}.js"
            recipe.write_text(STEPS.replace("TWO_PASS", json.dumps(mode == "two-pass-scorecard"))
                              .replace("IMAGE", json.dumps(image)), encoding="utf-8")
            session = f"-s=gex-scorecard-preview-{uuid.uuid4().hex[:10]}"
            async with wind_tunnel(directory, directory / mode, "--" + mode, *flags) as launch:
                try:
                    await browser(cli, session, directory, "open", launch, "--browser=chromium")
                    await browser(cli, session, directory, "run-code", "--filename", str(recipe))
                finally:
                    await browser(cli, session, directory, "close")
            shutil.copyfile(directory / image, output / image)
            images[image] = sha256(output / image)
    (output / "scorecard-preview-capture.json").write_text(
        json.dumps({"synthetic_capture_sha256": inputs, "images": images}, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New directory for screenshots and their hash manifest.")
    parser.add_argument("--playwright-cli", default="playwright-cli", help="Installed Playwright CLI or wrapper.")
    args = parser.parse_args()
    executable = shutil.which(args.playwright_cli)
    if executable is None:
        parser.error("Specify an installed Playwright CLI with --playwright-cli.")
    asyncio.run(refresh(args.output.absolute(), executable))

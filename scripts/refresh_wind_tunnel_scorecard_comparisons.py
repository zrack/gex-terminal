"""Capture side-by-side Watch/Pass and two-pass scorecards from saved synthetic sessions."""

import argparse
import asyncio
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import shutil
import sys
import tempfile
import uuid

from refresh_previews import ROOT, sha256
from refresh_wind_tunnel_review_previews import browser, wind_tunnel
from refresh_wind_tunnel_scorecard_previews import write_capture


STEPS = """
async page => {
  const {mode, markets, levels, image} = CONFIG;
  const staged = mode === 'two-pass-scorecard';
  const mixed = markets[0] !== markets[1];
  await page.setViewportSize({width: 1500, height: 1100});
  if (mixed) await page.getByLabel('Saved market', {exact:true}).selectOption('both');
  const panels = markets.map((market, i) => {
    const label = mixed ? market : 'Set ' + ['A','B'][i] + ' · ' + market;
    return page.getByRole('region', {name:label + ' scorecard', exact:true});
  });
  const field = (panel, name) => panel.locator('[data-field="' + name + '"]');
  const save = page.getByRole('button', {name:'Save comparison', exact:true});
  for (const [i, panel] of panels.entries()) {
    await panel.getByLabel('Watch budget').fill(String(i + 1));
    await panel.getByRole('button', {name:'Freeze cases and budget'}).click();
    await field(panel, 'queue').getByRole('button').first().waitFor();
  }
  async function read(i, picks) {
    const panel = panels[i];
    for (const [j, wall] of levels[i].entries()) {
      await field(panel, 'queue').getByRole('button').filter({hasText:wall.toLocaleString('en-US')}).click();
      await panel.getByLabel('Attention', {exact:true}).selectOption(picks.includes(j) ? 'watch' : 'pass');
      await panel.getByLabel('30-minute price call').selectOption(picks.includes(j) ? 'tests' : 'no_test');
    }
    await field(panel, 'submit').click();
  }
  for (const [i, panel] of panels.entries()) {
    if (staged) {
      await read(i, i === 0 ? [0] : [0,1]);
      await panel.getByRole('heading', {name:'Read 2 · GEX evidence'}).waitFor();
    }
    await read(i, i === 0 ? [1] : [1,2]);
    await field(panel, 'scores').waitFor();
    const expected = i === 0 ? 'Gained one observed test' : 'Lost one observed test';
    const change = panel.locator('.swap-row').filter({hasText:expected});
    await change.getByRole('button').last().click();
    await panel.locator('.price-plot .main-svg').first().waitFor();
    if (i === 0) {
      const right = panels[1];
      if (await field(right, 'scores').isVisible() || await right.locator('.price-plot').count()
            || !await save.isDisabled()) throw Error('Expected the other outcome and comparison save to be locked.');
      if (mixed) {
        await right.getByRole('heading', {name:'Read 1 · Wall distance'}).waitFor();
        break;
      }
    }
  }
  if (!mixed) {
    await save.click();
    await page.getByRole('button', {name:'Download comparison receipt'}).waitFor();
  }
  await page.evaluate(() => window.scrollTo(0, 0));
  const boxes = await Promise.all(panels.map(p => p.boundingBox()));
  if (boxes[1].x < boxes[0].x + boxes[0].width - 1) throw Error('Expected side-by-side panels.');
  const results = await Promise.all(panels.map((p, i) =>
    field(p, mixed && i === 1 ? 'study' : 'scores').boundingBox()));
  await page.screenshot({path:image, animations:'disabled',
    clip:{x:0, y:0, width:1500, height:Math.ceil(Math.max(...results.map(b=>b.y+b.height)) + 12)}});
}
"""


async def refresh(output, cli):
    sys.path.insert(0, str(ROOT))
    output.mkdir(parents=True, exist_ok=False)
    start = datetime(2026, 10, 12, 15, 30, tzinfo=timezone.utc)
    inputs, images = {}, {}
    with tempfile.TemporaryDirectory(prefix="gex-scorecard-comparisons-") as scratch:
        directory = Path(scratch)
        cases = {}
        for symbol, base in (("ES", 5000), ("NQ", 20000)):
            for side, offsets in (("a", (0, 25)), ("b", (100, 125, 150))):
                case_list = []
                for i, offset in enumerate(offsets):
                    wall = base + offset
                    tested = (side == "a" and i == 1) or (side == "b" and i == 0)
                    prices = [(2, 0)] if tested else [(minute, 1) for minute in range(5, 31, 5)]
                    path = directory / f"{symbol}-{side}-{wall}.gex-session.jsonl"
                    day = start + timedelta(days=i + (7 if side == "b" else 0))
                    await write_capture(path, day, wall, (.5, 2, 4)[i], prices, symbol=symbol)
                    inputs[path.name] = sha256(path)
                    case_list.append((wall, path))
                cases[symbol, side] = case_list
        for mode, markets, image in (
            ("watch-scorecard", ("ES", "ES"), "wind-tunnel-watch-scorecard-comparison.png"),
            ("two-pass-scorecard", ("NQ", "NQ"), "wind-tunnel-two-pass-scorecard-comparison.png"),
            ("two-pass-scorecard", ("ES", "NQ"), "wind-tunnel-scorecard-independent-reads.png"),
        ):
            flags, levels = [], []
            for side, symbol in zip(("a", "b"), markets):
                flag = f"--study-{side}-capture" if markets[0] == markets[1] else f"--saved-{symbol.lower()}-capture"
                levels.append([wall for wall, _ in cases[symbol, side]])
                for _, path in cases[symbol, side]:
                    flags.extend((flag, str(path)))
            recipe = directory / "comparison.js"
            config = dict(mode=mode, markets=markets, levels=levels, image=str(output / image))
            recipe.write_text(STEPS.replace("CONFIG", json.dumps(config)), encoding="utf-8")
            session = f"-s=gex-scorecard-sets-{uuid.uuid4().hex[:10]}"
            async with wind_tunnel(directory, directory / Path(image).stem, "--" + mode, *flags) as launch:
                try:
                    await browser(cli, session, directory, "open", launch, "--browser=chromium")
                    await browser(cli, session, directory, "run-code", "--filename", str(recipe))
                finally:
                    await browser(cli, session, directory, "close")
            images[image] = sha256(output / image)
    (output / "comparison-preview-capture.json").write_text(
        json.dumps({"synthetic_capture_sha256": inputs, "images": images}, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New output directory for screenshots and input hashes.")
    parser.add_argument("--playwright-cli", default="playwright-cli", help="Installed Playwright CLI or wrapper.")
    args = parser.parse_args()
    executable = shutil.which(args.playwright_cli)
    if executable is None:
        parser.error("Specify an installed Playwright CLI with --playwright-cli.")
    asyncio.run(refresh(args.output.absolute(), executable))

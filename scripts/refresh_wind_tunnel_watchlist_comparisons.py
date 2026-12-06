"""Capture Level Watchlist comparisons in Chromium using deterministic synthetic saved sessions."""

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
  const {markets, walls, image} = CONFIG;
  const mixed = markets[0] !== markets[1];
  const completed = !mixed && markets[0] === 'ES';
  const width = 1440;
  await page.setViewportSize({width, height: 1100});
  const panels = markets.map((symbol, i) => {
    const label = mixed ? symbol : 'Session ' + ['A', 'B'][i] + ' · ' + symbol;
    return page.getByRole('article', {name:label + ' Level Watchlist', exact:true});
  });
  for (const [i, panel] of panels.entries()) {
    await panel.getByRole('heading', {name:'Pick by distance'}).waitFor();
    if (mixed && i === 1) continue;
    const radio = level => page.getByRole('radio', {name:level.toLocaleString('en-US'), exact:true});
    await panel.getByRole('radio', {name:walls[i].toLocaleString('en-US'), exact:true}).check();
    await panel.getByRole('button', {name:'Lock distance pick and see drivers'}).click();
    await panel.getByRole('heading', {name:'Review the drivers'}).waitFor();
    await panel.getByRole('radio', {name:(walls[i] - 1).toLocaleString('en-US'), exact:true}).check();
    if (mixed || (!completed && i === 1)) {
      const details = panel.locator('.wall').filter({has:radio(walls[i] - 1)}).locator('summary');
      await details.click();
      await panel.getByRole('listitem').filter({hasText:'P-' + (walls[i]-1)}).waitFor();
    } else {
      await panel.getByRole('button', {name:'Lock Watch and reveal'}).click();
      await panel.getByRole('heading', {name:i ? 'Lost one test' : 'Gained one test'}).waitFor();
      await panel.locator('.price-path .main-svg').first().waitFor();
    }
  }
  const save = page.getByRole('button', {name:'Save comparison', exact:true});
  if (completed) {
    await save.click();
    await page.getByRole('button', {name:'Download comparison receipt'}).waitFor();
  } else if (!await save.isDisabled() || await panels[1].getByRole('table').isVisible()) {
    throw Error('The second session must still be blind.');
  }
  await page.evaluate(() => window.scrollTo(0, 0));
  const boxes = await Promise.all(panels.map(p => p.boundingBox()));
  if (boxes[1].x < boxes[0].x + boxes[0].width - 1) throw Error('Expected two columns.');
  const regions = mixed ? panels.map(p => p.locator('form').first()) :
    completed ? panels : [panels[0].locator('.path-key'), panels[1].locator('form').first()];
  const frames = await Promise.all(regions.map(region => region.boundingBox()));
  const height = Math.ceil(Math.max(...frames.map(box => box.y + box.height)) + 12);
  await page.screenshot({path:image, fullPage:true, animations:'disabled', clip:{x:0, y:0, width, height}});
}
"""


async def refresh(output, cli):
    sys.path.insert(0, str(ROOT))
    output.mkdir(parents=True, exist_ok=False)
    start = datetime(2026, 10, 12, 15, 30, tzinfo=timezone.utc)
    inputs, images = {}, {}
    with tempfile.TemporaryDirectory(prefix="gex-watchlist-previews-") as scratch:
        directory = Path(scratch)
        cases = {}
        for symbol, base in (("ES", 5000), ("NQ", 20000)):
            for i, offsets in enumerate(((-.5, -1, -1.5, -2, -1, -.75), (.75, 1, .75, .25, .5, 1))):
                wall = base + 25 * i
                path = directory / f"{symbol}-{wall}.gex-session.jsonl"
                prices = list(zip(range(5, 31, 5), offsets))
                await write_capture(path, start + timedelta(days=i), wall, 0, prices, symbol=symbol, put_strike=wall - 1)
                inputs[path.name] = sha256(path)
                cases[symbol, i] = wall, path
        for markets in (("ES", "ES"), ("NQ", "NQ"), ("ES", "NQ")):
            stem = "wind-tunnel-level-watchlist-" + "-".join(markets).lower()
            image = output / (stem + ".png")
            flags, walls = [], []
            for i, symbol in enumerate(markets):
                wall, path = cases[symbol, i]
                flags.extend((f"--saved-{symbol.lower()}-capture", str(path)))
                walls.append(wall)
            recipe = directory / "capture.js"
            config = dict(markets=markets, walls=walls, image=str(image))
            recipe.write_text(STEPS.replace("CONFIG", json.dumps(config)), encoding="utf-8")
            session = f"-s=watchlist-{uuid.uuid4().hex[:10]}"
            async with wind_tunnel(directory, directory / stem, "--level-watchlist", *flags) as launch:
                try:
                    await browser(cli, session, directory, "open", launch, "--browser=chromium")
                    await browser(cli, session, directory, "run-code", "--filename", str(recipe))
                finally:
                    await browser(cli, session, directory, "close")
            images[image.name] = sha256(image)
    manifest = {"synthetic_capture_sha256": inputs, "images": images}
    (output / "watchlist-preview-capture.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New directory for screenshots and their capture hashes.")
    parser.add_argument("--playwright-cli", default="playwright-cli", help="Installed Playwright CLI or wrapper.")
    args = parser.parse_args()
    cli = shutil.which(args.playwright_cli)
    if cli is None:
        parser.error("Specify an installed Playwright CLI with --playwright-cli.")
    asyncio.run(refresh(args.output.absolute(), cli))

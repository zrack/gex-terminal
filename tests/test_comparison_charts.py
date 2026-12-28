"""Exercise both Overview comparisons with offline receipts and the shipped controller."""

from importlib.resources import files
import json
import shutil
import subprocess
import unittest

from gex_terminal import confluence, expected_move, model_agreement
from tests.test_wind_tunnel_assets import BROWSER_DOM_HARNESS


class ComparisonChartTests(unittest.IsolatedAsyncioTestCase):
    @unittest.skipUnless(shutil.which("node"), "requires Node.js")
    async def test_comparison_receipts(self):
        data = await confluence.example()
        models = [await model_agreement.build({**model_agreement.example(), "checkpoint": i})
                  for i in (33, 26, 22, 31, 4)]
        maps = [await confluence.build(data)]
        inputs = data["map"]["inputs"]
        for spx in (6005, 6015.25, 5900, 5974.875, None):
            projection = {**inputs["projection"], "spx": spx}
            record = expected_move.build({**inputs, "projection": projection})
            maps.append(await confluence.build({**data, "map": record, "horizon": "weekly"}))
        maps.append(await confluence.build({**data, "contract": "ESZ26"}))
        maps.append(await confluence.build({**data, "map": expected_move.build({**inputs, "anchor": None})}))
        root = files("gex_terminal").joinpath("wind_tunnel_web")
        result = subprocess.run(
            [shutil.which("node"), "-e", BROWSER_DOM_HARNESS + CHECKS, str(root)],
            input=json.dumps([models, maps]), text=True, capture_output=True, timeout=15,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("comparison checks passed", result.stdout)


CHECKS = r"""
document.createElementNS = (ns, tag) => new Element(tag);
vm.runInThisContext(fs.readFileSync(root + '/app.js','utf8').replace('  initialize();',
  '  state.calculation = {request:{}}; Object.assign(globalThis, {compareThree, showConfluence});'));
const [models, maps] = JSON.parse(fs.readFileSync(0, 'utf8'));
const wall = elements.get('#agreement-result'), basis = elements.get('#confluence-output');
const all = e => [e, ...e.children.flatMap(all)];
const named = (e, name) => all(e).filter(el => el.className === name);
const words = e => all(e).map(n => n.textContent).join(' ');
const response = receipt => ({ok:true, json:async () => receipt, text:async () => JSON.stringify(receipt)});
const file = receipt => ({size:2, text:async () => JSON.stringify(receipt)});
const fmt = n => n.toLocaleString(undefined, {maximumFractionDigits:2});
(async () => {
  for (const [i, receipt] of models.entries()) {
    global.fetch = async url => {assert.equal(url, '/api/agreement'); return response(receipt);};
    await compareThree(i ? file(receipt) : undefined);
    const chart = named(wall, 'wall-chart')[0];
    assert(all(wall).some(el => el.tagName === 'TABLE'));
    if (i >= 3) {
      assert(!chart);
      assert(words(wall).includes(receipt.result.unavailable || 'Wall chart unavailable'));
      continue;
    }
    const rows = named(chart, 'wall-row');
    assert.equal(rows.length, [1, 2, 1][i]);
    assert.equal(all(chart).filter(el => el.tagName === 'PATH').length, [2, 2, 1][i]);
    for (const model of receipt.result.models) {
      const row = rows.find(el => words(el.children[0]).includes(fmt(model.gamma_wall)));
      const branch = row.children[2].children.find(el => el.children[0].textContent === fmt(model.without_nearest.gamma_wall));
      const names = {raw_trade_volume:'Volume proxy', directionalized_trade_volume:'Directionalized volume', open_interest:'Open interest'};
      assert(words(branch).includes(names[model.model]));
    }
  }
  for (const [i, receipt] of maps.entries()) {
    global.fetch = async url => {assert.equal(url, '/api/confluence'); return response(receipt);};
    await showConfluence(i ? file(receipt) : undefined);
    const chart = named(basis, 'basis-chart')[0];
    assert(all(basis).some(el => el.tagName === 'TABLE'));
    const {map, horizon} = receipt.inputs, levels = map.result.maps[horizon];
    if (!levels) {assert(!chart); continue;}
    assert(words(chart).includes('SPX anchor · Sep 3, 2026 · Cash close'));
    assert(words(basis).includes('ES checkpoint 2026-09-04T13:35:00Z'));
    const prices = family => named(chart, 'basis-prices move-' + family)[0]?.children.map(el => el.textContent);
    const keys = ['lower_wall','lower_shelf','anchor','upper_shelf','upper_wall'];
    assert.deepEqual(prices('spx'), keys.map(k => fmt(levels.spx[k])));
    const link = all(chart).find(el => el.class === 'shelf-link');
    if (receipt.result.unavailable) {
      assert(!link && !prices('es'));
      assert(!words(chart).includes('Basis as of'));
      assert(words(basis).includes(receipt.result.unavailable));
    } else {
      assert(words(chart).includes('Basis as of 2026-09-04T13:35:00Z'));
      assert.deepEqual(prices('es'), keys.map(k => levels.es[k].toLocaleString()));
      if (map.result.basis === 30.125) {
        assert(words(chart).includes('SPX ' + fmt(5970) + ' → ESU26 ' + (6000.125).toLocaleString()));
      }
      assert(words(chart).includes(horizon === 'daily' ? 'Daily' : 'Weekly'));
      assert.equal(Math.sign(parseFloat(link.x2) - parseFloat(link.x1)), Math.sign(map.result.basis));
      assert.equal(words(chart).includes('compressed'), Math.abs(map.result.basis) > levels.em / 2);
    }
  }
  for (const [load, record, target] of [[compareThree, models[0], wall], [showConfluence, maps[0], basis]]) {
    let finish;
    global.fetch = () => new Promise(resolve => {finish = resolve;});
    const pending = load();
    global.fetch = async () => ({ok:false, json:async () => ({error:{message:'Rejected receipt'}})});
    await load(file(record));
    finish(response(record));
    await pending;
    assert.equal(target.textContent, 'Rejected receipt');
    assert(!all(target).some(el => el.tagName === 'FIGURE'));
  }
  console.log('comparison checks passed');
})().catch(error => {console.error(error);process.exitCode = 1;});
"""

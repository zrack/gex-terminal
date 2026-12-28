"""Exercise the shipped map controller with real offline receipts."""

from importlib.resources import files
import json
import shutil
import subprocess
import unittest

from gex_terminal.expected_move import build, example, projection_input
from tests.test_wind_tunnel_assets import BROWSER_DOM_HARNESS


class MapChartTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "requires Node.js")
    def test_chart_tracks_verified_rows_and_clears_stale_results(self):
        original = build(example())
        late = projection_input("ESU26", "2026-08-25T14:00:00Z", 5961.75, 6000)
        opening = "2026-08-24T13:30:00Z"
        cases = [
            original,
            build({**example(), "origin": "manual", "projection": None, "sessions": example()["sessions"][:1]}),
            build({**example(), "projection": late, "sessions": example()["sessions"][:4]}),
            build({**example(), "original": original, "reason": "Gap", "anchor": 6015.75, "vol_percent": 17,
                   "cutoff": opening, "anchor_at": opening, "vol_at": opening,
                   "projection": projection_input("ESU26", opening, 6013, 6015.75)}),
            build({**example(), "origin": "manual", "vol_percent": 0.0001}),
            build({**example(), "vol_percent": None}),
        ]
        root = files("gex_terminal").joinpath("wind_tunnel_web")
        result = subprocess.run(
            [shutil.which("node"), "-e", BROWSER_DOM_HARNESS + CHECKS, str(root)],
            input=json.dumps(cases), text=True, capture_output=True, timeout=15,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("map checks passed", result.stdout)


CHECKS = r"""
document.createElementNS = (ns, tag) => new Element(tag);
vm.runInThisContext(fs.readFileSync(root + '/app.js','utf8')
    .replace('  initialize();', '  globalThis.loadMap = openMap;'));
const cases = JSON.parse(fs.readFileSync(0, 'utf8'));
const output = elements.get('#map-output');
const all = e => [e, ...e.children.flatMap(all)];
const named = (e, name) => all(e).filter(child => child.className === name);
const words = e => all(e).map(n => n.textContent).join(' ');
const response = receipt => ({ok:true, json:async () => receipt});
const file = {size:2, text:async () => '{}'};
const fmt = (n, digits = 2) => n.toLocaleString(undefined, {maximumFractionDigits:digits});
(async () => {
  for (const [index, receipt] of cases.entries()) {
    global.fetch = async url => {assert.equal(url, '/api/expected-move'); return response(receipt);};
    await loadMap(index ? file : undefined);
    const charts = named(output, 'move-chart');
    if (receipt.result.status !== 'available') {
      assert.equal(charts.length, 0);
      assert.match(words(output), /Map unavailable .*missing vol_percent/);
      continue;
    }
    assert.equal(charts.length, 1);
    const chart = charts[0], maps = receipt.result.maps;
    assert(words(chart).includes(receipt.inputs.origin));
    assert(words(chart).includes(receipt.result.scenario === 'cash-open' ? 'Cash open' : 'Cash close'));
    assert(words(chart).includes(receipt.result.contract || 'SPX only'));
    if (receipt.result.as_of && receipt.result.as_of !== receipt.inputs.anchor_at) {
      assert(words(chart).includes('Basis as of ' + receipt.result.as_of));
      assert(words(chart).includes('SPX anchor · Aug 21, 2026'));
    } else {
      assert(!words(chart).includes('Basis as of'));
    }
    const bands = named(chart, 'move-horizon');
    assert.equal(bands.length, 2);
    for (const [i, map] of [maps.daily, maps.weekly].entries()) {
      const band = bands[i];
      if (receipt.inputs.vol_percent === 0.0001) {
        assert(words(band).includes('±' + fmt(map.em, 5)));
        assert(words(chart).includes('Chart prices round to two decimals'));
        const table = all(output).find(el => el.tagName === 'TABLE');
        const prices = table.children.slice(1 + 5*i, 6 + 5*i).map(row => row.children[2].textContent);
        assert.equal(new Set(prices).size, 5);
      } else {
        assert(words(band).includes('±' + fmt(map.em)));
      }
      assert(words(band).includes(map.n + ' session'));
      if (map.unavailable) assert(words(band).includes(map.unavailable));
      for (const family of ['spx', 'es']) {
        const rows = named(band, 'move-prices move-' + family);
        assert.equal(rows.length, map[family] ? 1 : 0);
        if (!map[family]) continue;
        const keys = ['lower_wall','lower_shelf','anchor','upper_shelf','upper_wall'];
        assert.deepEqual(rows[0].children.slice(1).map(el => el.textContent), keys.map(k => fmt(map[family][k])));
      }
      const walls = all(band).filter(el => el.tagName === 'LINE' && el['stroke-width'] === 4);
      assert.equal(walls.length, 2);
      const span = parseFloat(walls[1].x1) - parseFloat(walls[0].x1);
      assert(Math.abs(span / 80 - map.em / maps.weekly.em) < 1e-10);
    }
  }
  let finish;
  global.fetch = () => new Promise(resolve => {finish = resolve;});
  const pending = loadMap();
  global.fetch = async () => ({ok:false, json:async () => ({error:{message:'Rejected map'}})});
  await loadMap(file);
  finish(response(cases[0]));
  await pending;
  assert.equal(output.textContent, 'Rejected map');
  assert.equal(named(output, 'move-chart').length, 0);
  console.log('map checks passed');
})().catch(error => {console.error(error);process.exitCode = 1;});
"""

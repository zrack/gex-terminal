"""Cross-check the browser heatmap against full Wind Tunnel calculations."""

from importlib.resources import files
import json
import shutil
import subprocess
import unittest

from gex_terminal.wind_tunnel import calculate
from gex_terminal.wind_tunnel_server import packaged_assets
from tests.test_wind_tunnel_assets import BROWSER_DOM_HARNESS


class PersistenceTests(unittest.IsolatedAsyncioTestCase):
    def test_heatmap_is_packaged_locally(self):
        assets = packaged_assets()
        html = assets["/"][0].decode()
        for ext, mime in (("js", "text/javascript"), ("css", "text/css")):
            path = f"/static/persistence.{ext}"
            self.assertEqual(assets[path][1], mime)
            self.assertIn(path, html)
        self.assertLess(html.index("persistence.js"), html.index("app.js"))
        self.assertIn('aria-controls="panel-persistence"', html)

    @unittest.skipUnless(shutil.which("node"), "requires Node.js")
    async def test_priced_cells_reconcile_across_models_and_stress_cases(self):
        lab = {"session": "wind-tunnel-lab", "checkpoint": 33}
        reports = [
            await calculate({**lab, "exclude_nearest_expiry": True}),
            await calculate({**lab, "time_advance": 30, "iv_shift": 1, "spot_shift": 10}),
            await calculate({**lab, "model": "open_interest"}),
            await calculate({**lab, "model": "directionalized_trade_volume"}),
            await calculate({"session": "zero-gamma-flip", "exclude_nearest_expiry": True}),
        ]
        root = files("gex_terminal").joinpath("wind_tunnel_web")
        result = subprocess.run(
            [shutil.which("node"), "-e", BROWSER_DOM_HARNESS + CHECKS, str(root)],
            input=json.dumps(reports), capture_output=True, text=True, timeout=15,
        )
        self.assertEqual(result.returncode, 0, result.stderr)


CHECKS = r"""
const app = fs.readFileSync(root + '/app.js', 'utf8');
vm.runInThisContext(app.replace('  initialize();', '  globalThis.getCoverage = coverageOf;'));
vm.runInThisContext(fs.readFileSync(root + '/persistence.js', 'utf8'));
const {build, frontShare, percent} = GammaPersistence;
const reports = JSON.parse(fs.readFileSync(0, 'utf8'));
const grids = reports.map(report => build(report, getCoverage));
for (const grid of grids) {
  for (const side of [grid.original, grid.scenario]) {
    assert.equal(side.cells.size, side.totals.size);
    for (const [strike, total] of side.totals) {
      const net = [...side.cells.get(strike).values()].reduce((sum, cell) => sum + cell.net, 0);
      assert(Math.abs(net - total) <= Math.max(1e-6, Math.abs(total) * 1e-10));
    }
  }
}
const [grid, advanced, oi, directional, legacy] = grids;
assert.equal(grid.expiries.length, 2);
assert.notEqual(grid.expiries[0].label, grid.expiries[1].label);
assert.deepEqual(grid.strikes, [6100, 6050, 6000, 5950, 5900]);
const first = grid.expiries[0].key;
assert.equal(grid.original.cells.get(6000).get(first).count, 2);
assert.equal(grid.original.wall, 6000);
assert.equal(grid.scenario.wall, 6050);
assert.equal(percent(frontShare(grid, 6000)), '91.5%');
assert.equal(percent(frontShare(grid, 6050)), '<0.1%');
assert.equal(grid.peak, grid.original.cells.get(6000).get(first).net);
assert(!grid.scenario.cells.get(6000).has(first));
assert(!grid.scenario.totals.has(6100));
assert(!advanced.scenario.cells.get(6000).has(first));
assert(oi.original.cells.size && directional.original.cells.size);
assert.equal(legacy.expiries[0].label, 'Assumed DTE');
assert.equal(frontShare(legacy, legacy.original.wall), null);
assert.equal(legacy.scenario.cells.size, 0);

const report = reports[0];
report.baseline.pricing_coverage = {unpriced_contract_count: 1};
assert.equal(frontShare(build(report, getCoverage), 6000), null);
// Opposite expiry signs must not inflate concentration. A missing cell is not a zero.
const line = grid.original.cells.get(6000);
line.get(first).net = 50;
line.get(grid.expiries[1].key).net = -50;
assert.equal(frontShare(grid, 6000), .5);
line.get(first).net = 0;
assert.equal(frontShare(grid, 6000), 0);
line.get(grid.expiries[1].key).net = 0;
assert.equal(frontShare(grid, 6000), null);
line.delete(first);
assert.equal(frontShare(grid, 6000), null);
"""


@unittest.skipUnless(shutil.which("node"), "requires Node.js")
class OverviewTests(unittest.TestCase):
    def test_tail_price_does_not_hide_rows_and_old_data_is_cleared(self):
        root = files("gex_terminal").joinpath("wind_tunnel_web")
        probe = r"""
const app = fs.readFileSync(root + '/app.js', 'utf8');
vm.runInThisContext(app.replace('  initialize();', '  globalThis.probe = {drawDistribution,invalidateCalculation};'));
const target = new Element();
probe.drawDistribution(target,'Strike',Array.from({length:10},(_,i)=>({key:i,label:String(i),net:i})),9);
assert.equal(target.children[0].children[0].children[1].children.length,10);
elements.get('#comparison-table tbody').append(new Element('tr'));
elements.get('#source-fingerprint').textContent='prior';
probe.invalidateCalculation();
assert.equal(elements.get('#comparison-table tbody').children.length,0);
assert(!elements.get('#source-fingerprint').textContent.includes('prior'));
"""
        result = subprocess.run([shutil.which("node"), "-e", BROWSER_DOM_HARNESS + probe, str(root)],
                                capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)

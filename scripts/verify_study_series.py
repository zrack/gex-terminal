"""Disposable synthetic rehearsal against the installed gex-terminal executable."""

import argparse
from datetime import date, datetime, time, timedelta
import json
from pathlib import Path
import subprocess
import tempfile

from gex_terminal import expected_move, reactions, study_presets, study_series as series
from gex_terminal.offline_receipts import stamp
from gex_terminal.wind_tunnel_server import canonical_bytes


def write(path, data):
    with path.open("xb") as stream:
        stream.write(canonical_bytes(data))


def market(day):
    # Deliberately artificial calendar and prices. No provider inputs.
    contract = "ES" + "HMUZ"[(day.month-1)//3] + str(day.year)
    raw = study_presets.example(day.isoformat())
    raw["contract"] = contract
    for tick in [*raw["prices"], raw["personal"]]:
        tick["contract"] = contract
    prefix = study_presets.build(raw)
    cutoff = prefix["result"]["cutoff"]
    prior = day - timedelta(days=3 if day.weekday() == 0 else 1)
    close = datetime.combine(prior, time(16), expected_move.EASTERN).isoformat()
    data = {**expected_move.example(), "calendar": "Synthetic one-session calendar",
            "sessions": [day.isoformat()], "prior_close": close, "cutoff": close,
            "vol_at": close, "anchor_at": close,
            "projection": expected_move.projection_input(contract, cutoff, prefix["result"]["spot"], 5970)}
    return {"preset": prefix, "familiar": False, "evidence": {
        "map": expected_move.build(data), "synthetic_gamma": {"at": cutoff, "contract": contract, "wall": 6003}}}


def population(root, blocks, size):
    count = 9 * blocks
    plan = {**series.example_plan(), "registered": count, "batch_count": (count + size - 1) // size}
    write(root / "plan.json", plan)
    rows = {}
    number = batch = 0
    for block in range(blocks):
        days = [market(date(2030, 1, 7) + timedelta(days=(j//5)*7+j%5))
                for j in range(3*block, 3*block+3)]
        for user in range(3):
            for case in days:
                number += 1
                rows[f"C{number:08d}"] = {**case, "block": f"B{block+1:08d}",
                                          "user": f"R{block*3+user+1:08d}"}
                if len(rows) == size or number == count:
                    batch += 1
                    write(root / f"population-{batch:06d}.json", rows)
                    rows = {}
    return plan


def inputs(root, plan, stage):
    for batch, cases in series.files(root, "population", plan):
        data = {}
        for key, case in cases.items():
            j = (int(key[1:])-1) % 3
            preset = case["preset"]
            if stage == "paths":
                data[key] = reactions.observations(stamp(preset["result"]["cutoff"]),
                                                   preset["inputs"]["contract"], [(6001, 6003, 6000)[j]]*6)
            else:
                t = stamp("2200-01-01T14:00:00Z") + timedelta(minutes=j + (3 if stage == "final" else 0))
                data[key] = {"price": 6001 if stage == "first" else 6003, "rationale": "Practice",
                             "opened_at": t.isoformat(), "locked_at": (t+timedelta(minutes=1)).isoformat()}
        write(root / f"{stage}-{batch}.json", data)


def rehearse(root, blocks, size):
    plan = population(root, blocks, size)

    def run(stage, *args):
        subprocess.run(["gex-terminal", "wind-tunnel", "research", stage, "--input", root, *args],
                       check=True, stdout=subprocess.DEVNULL)

    run("series-register")
    run("verify-series-register")
    for phase, order in (("first", "first"), ("final", "second")):
        target = root / order
        run("series-export-" + order, "--output", target)
        if len(list(target.iterdir())) != 3 * blocks:
            raise ValueError("Missing reviewer directories.")
        inputs(root, plan, phase)
        run("series-lock" if phase == "first" else "series-final")
    inputs(root, plan, "paths")
    run("series-score")
    run("verify-series-score")
    result = json.loads((root / "report.json").read_bytes())["result"]
    if result["assigned"] != 9*blocks or any(
            a["components"] != blocks or a["scored"] != 3*blocks
            or [a["gains"], a["losses"], a["ties"]] != [blocks]*3 for a in result["arms"].values()):
        raise ValueError("Case and component totals did not reconcile.")
    for comparison in result["contrasts"].values():
        if (comparison is not None) != (blocks >= 3830) or (comparison and (
                comparison["difference"] != 0 or comparison["clears_useful_difference"])):
            raise ValueError("Precision suppression or useful difference failed.")
    return {"synthetic": True, "blocks": blocks, "batches": plan["batch_count"],
            "assigned": result["assigned"], "contrasts": result["contrasts"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blocks", type=int, default=2)
    parser.add_argument("--batch-size", type=int, default=5)
    args = parser.parse_args()
    if not 1 <= args.blocks <= 10000 or not 1 <= args.batch_size <= 1000:
        parser.error("Use 1–10,000 synthetic blocks and 1–1,000 rows per file.")
    with tempfile.TemporaryDirectory() as folder:
        print(json.dumps(rehearse(Path(folder), args.blocks, args.batch_size), indent=2))

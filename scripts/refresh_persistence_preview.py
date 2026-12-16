"""Render the README's two views of the synthetic ES expiry-removal example."""
import argparse
import asyncio
from collections import defaultdict
from datetime import datetime
from math import sqrt
from pathlib import Path
from xml.sax.saxutils import escape
from zoneinfo import ZoneInfo

from gex_terminal.wind_tunnel import calculate


def amount(value):
    sign = "−" if value < 0 else "+" if value else ""
    magnitude = abs(value)
    if magnitude >= 1e6:
        return f"{sign}{magnitude / 1e6:.2f}M"
    return f"{sign}{magnitude:.2f}"


def diagram(report, mobile):
    original, scenario = report["baseline"], report["scenario"]
    nets = defaultdict(float)
    for row in original["contracts"]:
        if row["expiry_authority"] != "exact_timestamp":
            raise ValueError("The example needs exact expirations")
        nets[row["strike"], row["expiry_timestamp"]] += row["net_gex"]
    early, later = sorted({expiry for _, expiry in nets})
    expiry_times = [datetime.fromisoformat(e).astimezone(ZoneInfo("America/Los_Angeles")) for e in (early, later)]
    if [d.isoformat() for d in expiry_times] != ["2026-09-04T07:00:00-07:00", "2026-09-04T13:00:00-07:00"]:
        raise ValueError("Revisit the illustrated expiration labels")
    totals = [dict(zip(s["matrix"]["strikes"], s["matrix"]["net_gex"], strict=True)) for s in (original, scenario)]
    strikes = sorted(totals[1], reverse=True)
    before, after = [s["summary"]["gamma_wall"] for s in (original, scenario)]
    if strikes != [6050, 6000, 5950] or (before, after) != (6000, 6050):
        raise ValueError("Revisit the example and wall annotations")
    peak = max(map(abs, nets.values()))
    share = abs(nets[before, early]) / sum(abs(nets[before, e]) for e in (early, later))
    w, h = (640, 856) if mobile else (1200, 490)
    cyan, gold, white, muted = "#58def3", "#ffca63", "#f1f6fa", "#adc2d5"
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="title desc">',
        '<title id="title">Gamma persistence · synthetic ES replay</title>',
        f'<desc id="desc">The first expiry accounts for {share:.1%} of absolute expiry nets at 6,000. '
        'Removing it shifts the dominant wall from 6,000 to 6,050. Three strikes shown, USD per 1% move.</desc>',
        '<defs><linearGradient id="sky" x2="1" y2="1"><stop stop-color="#14283c"/>'
        '<stop offset=".56" stop-color="#0a1827"/><stop offset="1" stop-color="#08131f"/></linearGradient>'
        '<linearGradient id="move"><stop stop-color="#58def3"/><stop offset="1" stop-color="#ffca63"/></linearGradient></defs>',
        f'<rect width="{w}" height="{h}" rx="22" fill="url(#sky)"/>',
        '<g font-family="Arial, Helvetica, sans-serif">',
    ]

    def text(x, y, label, size=23, color=white, weight=600, anchor="middle"):
        svg.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}" '
                   f'text-anchor="{anchor}">{escape(label)}</text>')

    def tile(x, y, width, fill, stroke="none"):
        svg.append(f'<rect x="{x - width // 2}" y="{y - 32}" width="{width}" height="64" '
                   f'rx="8" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')

    left = 30 if mobile else 44
    text(left, 48, "GAMMA PERSISTENCE", 20, cyan, 700, "start")
    text(w-left, 48, "ES   /   SYNTHETIC REPLAY", 18, muted, 600, "end")
    text(left, 103, "Remove the 7 a.m. expiry", 38, white, 700, "start")
    if not mobile:
        text(w-left, 100, "Sep 4, 2026   ·   Pacific time   ·   Spot 6,005", 21, muted, 400, "end")
    else:
        text(left, 144, "Sep 4, 2026   ·   Pacific time   ·   Spot 6,005", 22, muted, 400, "start")

    # On phones the result sits directly below the heatmap, with strike labels repeated.
    heat_y, result_y = (240, 563) if mobile else (218, 218)
    strike_x, first_x, second_x = (88, 255, 493) if mobile else (102, 278, 505)
    old_x, new_x = (238, 514) if mobile else (782, 1056)
    size = 25 if mobile else 23
    for x, label in ((strike_x, "Strike"), (first_x, "7 a.m. expiry"), (second_x, "1 p.m. expiry")):
        text(x, heat_y - 56, label, size-2, muted)
    if mobile:
        text(strike_x, result_y - 56, "Strike", size-2, muted)
    else:
        svg.append('<path d="M644 140V401" stroke="#365066"/>')
    text(old_x, result_y - 56, "Original net", size-2, cyan)
    text(new_x, result_y - 56, "Scenario net", size-2, gold)
    for i, strike in enumerate(strikes):
        y = heat_y + i * 74
        text(strike_x, y+8, f"{strike:,.0f}", size)
        for x, expiry in ((first_x, early), (second_x, later)):
            value = nets[strike, expiry]
            strength = sqrt(abs(value) / peak)
            tile(x, y, 218, "#0b1520")
            color = "#f46a7d" if value < 0 else "#20d6c1"
            svg.append(f'<rect x="{x-109}" y="{y-32}" width="218" height="64" rx="8" '
                       f'fill="{color}" opacity="{.09 + .78 * strength:.4f}"/>')
            text(x, y+8, amount(value), size, "#04161b" if strength > .64 else white)
        y = result_y + i * 74
        if mobile:
            text(strike_x, y+8, f"{strike:,.0f}", size)
        for x, wall, values, color, fill in ((old_x, before, totals[0], cyan, "#0c3243"),
                                             (new_x, after, totals[1], gold, "#352c1d")):
            if strike == wall:
                tile(x, y, 192, fill, color)
                text(x, y-2, amount(values[strike]), size, color, 700)
                text(x, y+21, "WALL", 16, color, 700)
            else:
                text(x, y+8, amount(values[strike]), size, muted, 400)
    mid = (old_x + new_x) // 2
    svg.append(f'<path d="M{old_x+102} {result_y+74} C{mid+10} {result_y+74} {mid-10} {result_y} {new_x-108} {result_y}" '
               'fill="none" stroke="url(#move)" stroke-width="4"/>')
    svg.append(f'<path d="M{new_x-115} {result_y-8}l13 8-13 8Z" fill="{gold}"/>')
    if mobile:
        text(left, 796, f"7 a.m. share at 6,000   ·   {share:.1%}", 25, cyan, 700, "start")
        text(left, 831, "Three strikes shown   ·   USD per 1% move", 21, muted, 400, "start")
    else:
        text(left, 452, f"7 a.m. share at 6,000   ·   {share:.1%}", 23, cyan, 700, "start")
        text(w-left, 452, "Three strikes shown   ·   USD per 1% move", 20, muted, 400, "end")
    return "\n".join([*svg, "</g>", "</svg>", ""])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New directory for both SVG files")
    output = parser.parse_args().output
    result = asyncio.run(calculate({"session": "wind-tunnel-lab", "checkpoint": 33,
                                    "model": "raw_trade_volume", "exclude_nearest_expiry": True}))
    output.mkdir(parents=True, exist_ok=False)
    for narrow, filename in ((False, "persistence.svg"), (True, "persistence-mobile.svg")):
        (output / filename).write_text(diagram(result, narrow), encoding="utf-8")

"""Reproduce a synthetic TCP retransmission timeout experiment (milliseconds)."""
from __future__ import annotations

import argparse
import csv
from pathlib import Path
from statistics import mean, pstdev

TRACES = {
    "Stable": (145, 150, 155, 150, 145, 150, 155, 150),
    "Variable": (80, 85, 90, 105, 120, 160, 250, 310),
}
COLORS = {"Stable": "#126287", "Variable": "#9d361c"}
FLOOR, GRANULARITY = 1000.0, 1.0


def estimate(samples):
    """Yield (sample, srtt, rttvar, raw_rto, floored_rto) after each ACK."""
    srtt = rttvar = None
    for r in samples:
        if srtt is None:
            srtt, rttvar = float(r), r / 2
        else:
            rttvar = 0.75 * rttvar + 0.25 * abs(srtt - r)
            srtt = 0.875 * srtt + 0.125 * r
        raw = srtt + max(GRANULARITY, 4 * rttvar)
        yield r, srtt, rttvar, raw, max(FLOOR, raw)


def render_chart(series):
    """Produce a self-contained SVG: left = RTT, right = RTO."""
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 410" role="img" aria-labelledby="title desc">',
        '<title id="title">Same mean RTT, different jitter</title>',
        '<desc id="desc">The raw RTO responds to variation, but both traces share the 1-second floor.</desc>',
        '<rect width="900" height="410" rx="18" fill="#fff"/>',
    ]

    def line(x1, y1, x2, y2, color, dash=""):
        out.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="1.5" stroke-dasharray="{dash}"/>')

    def text(x, y, label, size=13, anchor="start", weight=400):
        out.append(f'<text x="{x}" y="{y}" font-family="system-ui,sans-serif" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="#172335">{label}</text>')

    text(44, 33, "Same mean RTT, different jitter", 25, weight=700)
    text(44, 57, "Two synthetic traces with mean RTT = 150 ms", 14)
    for left, ceiling, step, metric, title in [
        (65, 350, 70, 0, "Observed RTT (ms)"),
        (505, 1000, 250, 3, "Retransmission timeout (ms)"),
    ]:
        right, top, bottom = left + 335, 104, 305
        text(left, 86, title, 15, weight=600)
        def px(i):
            return left + 9 + i * (right - left - 18) / 7
        def py(v):
            return bottom - v * (bottom - top) / ceiling
        for tick in range(0, ceiling + 1, step):
            yy = py(tick)
            line(left, yy, right, yy, "#dce4ed")
            text(left - 8, yy + 4, tick, 11, "end")
        line(left, top, left, bottom, "#748398")
        for i in range(8):
            text(px(i), 324, i + 1, 11, "middle")
        text((right + left) / 2, 344, "RTT sample", 12, "middle")
        if metric == 3:
            line(left, py(FLOOR), right, py(FLOOR), "#3d4a60", "7 4")
        for name, records in series.items():
            color = COLORS[name]
            points = " ".join(f"{px(i):.2f},{py(row[metric]):.2f}" for i, row in enumerate(records))
            out.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="2.7" stroke-linecap="round" stroke-linejoin="round"/>')
            for i, row in enumerate(records):
                out.append(f'<circle cx="{px(i):.2f}" cy="{py(row[metric]):.2f}" r="3" fill="{color}"/>')

    for x, y, label, color, dash in [
        (65, 379, "Stable trace", COLORS["Stable"], ""),
        (225, 379, "Variable trace", COLORS["Variable"], ""),
        (505, 379, "RTO with 1 s floor (both traces)", "#3d4a60", "7 4"),
    ]:
        line(x, y - 4, x + 25, y - 4, color, dash)
        text(x + 32, y, label)
    return "\n".join(out + ["</svg>"]) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("results"))
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    series = {name: list(estimate(samples)) for name, samples in TRACES.items()}
    with (args.output_dir / "results.csv").open("w", encoding="utf-8", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["trace", "sample", "rtt_ms", "srtt_ms", "rttvar_ms", "raw_rto_ms", "floored_rto_ms"])
        for name, values in series.items():
            for i, row in enumerate(values, start=1):
                writer.writerow([name.lower(), i, *(f"{v:.3f}" for v in row)])
            print(f"{name}: RTT mean {mean(TRACES[name]):.1f} ms, population SD "
                  f"{pstdev(TRACES[name]):.1f} ms; final raw / floored RTO "
                  f"{values[-1][3]:.1f} / {values[-1][4]:.1f} ms")
    (args.output_dir / "rto.svg").write_text(render_chart(series), encoding="utf-8")
    print(f"Wrote {args.output_dir / 'results.csv'} and {args.output_dir / 'rto.svg'}")


if __name__ == "__main__":
    main()

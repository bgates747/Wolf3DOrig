"""Check each completed arm before starting the next one."""

import argparse
import json
from pathlib import Path
import statistics

from present.decode import decode
from score_weapon import score_arm


def score_presentation(folder, direct):
    rows, waits, max_gap = decode((folder / "latches.bin").read_bytes(), direct)
    intervals = [row[3] for row in rows[1:]]
    return {
        "changed_pages": len(rows),
        "latch_fps": 1_000_000 * len(intervals) / sum(intervals),
        "median_latch_us": statistics.median(intervals),
        "p95_latch_us": statistics.quantiles(intervals, n=100, method="inclusive")[94],
        "maximum_input_gap_ms": max_gap,
        "acquire_wait_median_ms": statistics.median(wait[0] for wait in waits) if waits else None,
        "retire_wait_median_ms": statistics.median(wait[1] for wait in waits) if waits else None,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("series", type=Path)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("label")
    args = parser.parse_args()
    series = json.loads((args.series / "series.json").read_text())
    arm = args.evidence / args.label
    run = arm / f"run-{args.label}"
    folder = run / "results"
    if args.label.startswith("present-"):
        result = score_presentation(folder, args.label == "present-b")
    else:
        result = score_arm(folder, series["cases"][args.label], mirror_off=True)
        baseline = "weapon-baseline" if args.label.startswith("weapon-") else "wolf-a1"
        if baseline != args.label:
            control = json.loads((args.evidence / baseline / "score.json").read_text())
            if control["work"] != result["work"]:
                raise ValueError(f"Simulation work differs between {baseline} and {args.label}")
    with (arm / "score.json").open("x") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")

"""Join the measured full-game display latches to the stock frame profile."""

import argparse
import hashlib
import json
from pathlib import Path
import statistics
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "VDPL-063"))
from score_weapon import decode, require, score_arm, u24

EXPECTED_WORK = {
    "demo_records": 1152, "simulation_steps": 1975,
    "final_x": 1640295, "final_y": 3776708, "final_angle": 166, "kills": 0,
}
WORD_MASK = (1 << 32) - 1


def describe(values):
    require(values, "No observations")
    return {"samples": len(values), "median": statistics.median(values),
            "p95": statistics.quantiles(values, n=100, method="inclusive")[94] if len(values) > 1 else values[0],
            "max": max(values)}


def display_report(raw, profile, case):
    require(raw[:4] == b"NBP1" and raw[4:24] == bytes.fromhex(case["tag"]),
            "Wrong presentation record or run tag")
    require(len(raw) >= 36, "Short presentation header")
    count, max_gap, busy, polls = [u24(raw, i) for i in range(24, 36, 3)]
    require(1 < count <= 3000 and len(raw) == 36 + 17 * count, "Incomplete presentation records")
    require(polls >= count if case["nonblocking"] else polls == busy == 0,
            "Page poll counts disagree with selected mode")

    by_id = {frame["id"]: frame for frame in profile["frames"]}
    # Reset/startup renders can have NORMAL purpose but only the measured
    # gameplay seam is recorded. Consecutive profile IDs and consecutive
    # display serials are required to use an interval.
    all_intervals, clean = [], []
    acquire_waits, retirement_waits = [], []
    last_id = 0
    last_serial = last_time = 0
    for offset in range(36, len(raw), 17):
        frame_id = u24(raw, offset)
        serial, stamp = struct.unpack_from("<II", raw, offset+3)
        acquire, retire = u24(raw, offset+11), u24(raw, offset+14)
        require(frame_id > last_id and frame_id in by_id, "Invalid presentation sequence")
        frame = by_id[frame_id]
        require(frame["purpose"] == 0, "Non-gameplay frame entered the normal display stream")
        require(case["nonblocking"] or acquire == retire == 0, "Unexpected page wait in blocking arm")
        require(acquire < 5000 and retire < 5000, "Unbounded page wait")
        acquire_waits.append(acquire)
        retirement_waits.append(retire)
        if frame_id == last_id+1 and (serial-last_serial) & WORD_MASK == 1 and last_id:
            interval = (stamp-last_time) & WORD_MASK
            require(0 < interval < 5_000_000, "Invalid latch timestamp interval")
            all_intervals.append(interval)
            previous = by_id[last_id]
            if not (frame["logging_cue"] or previous["logging_cue"]):
                clean.append(interval)
        last_id, last_serial, last_time = frame_id, serial, stamp

    return {
        "ordinary_frames": count,
        "record_sha256": hashlib.sha256(raw).hexdigest(),
        "observed_latch_intervals_us": describe(all_intervals),
        "logging_excluded_latch_intervals_us": describe(clean),
        "logging_excluded_latch_fps": 1_000_000 * len(clean) / sum(clean),
        "excluded_discontinuous_intervals": count - 1 - len(all_intervals),
        "maximum_input_service_gap_ms_including_cues": max_gap,
        "page_busy_replies": busy, "page_polls": polls,
        "acquire_wait_ms": describe(acquire_waits) if case["nonblocking"] else None,
        "submit_to_retire_ms": describe(retirement_waits) if case["nonblocking"] else None,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("series", type=Path)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("label")
    args = parser.parse_args()
    case = json.loads((args.series / "series.json").read_bytes())["cases"][args.label]
    arm = args.evidence / args.label
    folder = arm / f"run-{args.label}" / "results"
    result = score_arm(folder, case, mirror_off=True)
    result["display"] = display_report((folder / "NBSTAT.BIN").read_bytes(),
                                       decode((folder / "WOLFPROF.BIN").read_bytes()), case)
    result["equal_reference_work"] = result["work"] == EXPECTED_WORK
    with (arm / "score.json").open("x") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
    require(result["equal_reference_work"], "Terminal pose or work differs from the retained weapon tests")


if __name__ == "__main__":
    main()

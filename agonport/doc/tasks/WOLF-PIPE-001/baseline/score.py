"""Verify baseline stop/readout evidence and decode the two independent clocks."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import statistics
import struct

MASK32 = (1 << 32) - 1
HEADER_BYTES = 70
CYCLES_PER_MS = 240_000


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def u24(raw, offset):
    return int.from_bytes(raw[offset:offset+3], "little")


def score(raw, case):
    require(len(raw) >= HEADER_BYTES and raw[:4] == b"RBP1", "Wrong baseline report header")
    require(raw[4:24] == bytes.fromhex(case["tag"]), "Wrong baseline invocation tag")
    initial_serial, initial_us, final_serial, final_us = struct.unpack_from("<IIII", raw, 24)
    require(initial_serial != 0, "Start latch still points to the initial scanout page")
    first, last, draws, special, flips, raw_size = [u24(raw, i) for i in range(40, 58, 3)]
    pose = struct.unpack_from("<iiHH", raw, 58)
    require(len(raw) == HEADER_BYTES + raw_size, "Incomplete baseline report")
    latches = (final_serial - initial_serial) & MASK32
    elapsed_us = (final_us - initial_us) & MASK32
    require(0 < latches <= flips and 9_500_000 <= elapsed_us <= 90_000_000, "Invalid DMA window/count")
    fps = latches * 1e6 / elapsed_us
    arm = case["arm"]
    if arm == 2:
        require(first == last == draws == special == 0 and flips == 600, "Unexpected light workload")
        require(fps > 30, "Light calibration failed to show more than 30 changed pages/s")
    else:
        require(60 <= first < 70 and last == 420 and 0 <= special <= draws <= flips,
                "Unexpected E1L1 simulation workload")
        require(draws > 0 and pose[2] < 360, "Missing rendered gameplay state")
    cycles = None
    core = None
    if arm == 1:
        require(raw_size >= 24 and raw[70:74] == b"RBT1", "Missing native draw record")
        count, core, capacity = struct.unpack_from("<III", raw, 74)
        require(count == draws and 1 < count <= capacity == 1024 and raw_size == 16 + 4 * count,
                "Native draw extent/count disagrees with guest")
        cycles = struct.unpack_from(f"<{count}I", raw, 86)
        require(all(0 < ticks < 240_000_000 for ticks in cycles), "Invalid native draw interval")
    else:
        require(raw_size == 0, "Trace-off arm returned native draw data")
    return {
        "raw_sha256": hashlib.sha256(raw).hexdigest(),
        "dma": {"first_serial": initial_serial, "last_serial": final_serial,
                "first_us": initial_us, "last_us": final_us, "interval_us": elapsed_us,
                "changed_pages": latches, "visible_fps": fps},
        "completed_draws": draws, "special_draws": special, "flip_submissions": flips,
        "first_physics_step": first, "last_physics_step": last,
        "final_pose_x_y_heading_kills": list(pose) if arm != 2 else None,
        "nominal_cpu_hz": 240_000_000 if cycles else None,
        "native_core": core,
        "draw_cycles": list(cycles) if cycles else None,
        "draw_ms_at_nominal_cpu": None if not cycles else {
            "mean": statistics.mean(cycles) / CYCLES_PER_MS,
            "median": statistics.median(cycles) / CYCLES_PER_MS,
            "p95": statistics.quantiles(cycles, n=100, method="inclusive")[94] / CYCLES_PER_MS,
            "max": max(cycles) / CYCLES_PER_MS,
        },
    }


def verify_return(run, cwd):
    dispatch = json.loads((run / "dispatch-run.json").read_bytes())
    require(dispatch["command"] == "RUN &040000", "Wrong guest launch")
    require((run / "dispatch-run-mirror-witness.json").is_file(), "Missing MOS return witness")
    raw = (run / "results/vdp-usb.bin").read_bytes().lower()
    lines = [line.lstrip(b"\x0c") for line in re.split(rb"[\r\n]+", raw)]
    prompt = (cwd + " *").encode().lower()
    require(lines.count(b"wolfbase pass") == 1 and b"wolfbase fail" not in lines
            and any(a == b"wolfbase pass" and b.startswith(prompt) for a,b in zip(lines, lines[1:])),
            "Missing exact success and MOS prompt")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("series", type=Path)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("label")
    args = parser.parse_args()
    case = json.loads((args.series / "series.json").read_bytes())["cases"][args.label]
    evidence = args.evidence / args.label
    folder = evidence / f"run-{args.label}"
    verify_return(folder, case["cwd"])
    result = score((folder / "results/BASELINE.BIN").read_bytes(), case)
    if case["arm"] != 2 and args.label != "control-1":
        reference = json.loads((args.evidence / "control-1/score.json").read_bytes())
        require(result["final_pose_x_y_heading_kills"] == reference["final_pose_x_y_heading_kills"],
                "Matched E1L1 arms reached different final states")
    with (evidence / "score.json").open("x") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()

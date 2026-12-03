"""Decode the light-only diagnostic without a minimum FPS threshold."""

import argparse
import hashlib
import json
from pathlib import Path
import statistics
import struct

from score import HEADER_BYTES, MASK32, require, u24, verify_return

MASK24 = (1 << 24) - 1


def diagnostic(raw, case):
    require(len(raw) == HEADER_BYTES + 19 + 600 * 9, "Missing diagnostic records")
    require(raw[:4] == b"RBP1" and raw[4:24] == bytes.fromhex(case["tag"]),
            "Wrong diagnostic invocation")
    s0, t0, s1, t1 = struct.unpack_from("<IIII", raw, 24)
    require([u24(raw, i) for i in range(40, 55, 3)] == [0, 0, 0, 0, 600],
            "Unexpected diagnostic requests or gameplay activity")
    require(u24(raw, 55) == len(raw) - HEADER_BYTES and raw[70:74] == b"CAL1",
            "Unexpected diagnostic payload")
    mos0, prt0, mos1, prt1, prt2 = [u24(raw, i) for i in range(74, 89, 3)]
    samples = [tuple(u24(raw, i + j) for j in (0, 3, 6)) for i in range(89, len(raw), 9)]
    send = [(after - before) & MASK24 for _, before, after in samples]
    between = [(b[1] - a[2]) & MASK24 for a, b in zip(samples, samples[1:])]
    mos_spans = [(b[0] - a[0]) & MASK24 for a, b in zip(samples, samples[1:])]
    interval = (t1 - t0) & MASK32
    issued_ms = (prt1 - prt0) & MASK24
    tail_ms = (prt2 - prt1) & MASK24
    latches = (s1 - s0) & MASK32
    require(0 < latches <= 600 and 0 < interval < 180_000_000, "Invalid DMA record")
    require(0 < issued_ms < 180_000 and tail_ms < 180_000, "Invalid guest PRT window")
    require(sum(send) + sum(between) <= issued_ms, "Guest brackets exceed their window")
    return {
        "sha256": hashlib.sha256(raw).hexdigest(),
        "dma": {"serial_start": s0, "serial_end": s1, "latches": latches,
                "timestamp_start_us": t0, "timestamp_end_us": t1,
                "elapsed_us": interval, "visible_fps": latches * 1e6 / interval},
        "guest_issue_prt_ms": issued_ms, "guest_tail_prt_ms": tail_ms,
        "guest_issue_mos_units": (mos1 - mos0) & MASK24,
        "within_c3_sender_prt_ms": {"total": sum(send), "median": statistics.median(send), "max": max(send)},
        "between_c3_sends_prt_ms": {"total": sum(between), "median": statistics.median(between), "max": max(between)},
        "mos_units_between_sends": {"median": statistics.median(mos_spans), "max": max(mos_spans)},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("series", type=Path)
    parser.add_argument("evidence", type=Path)
    args = parser.parse_args()
    name = "light-attribution"
    case = json.loads((args.series / "series.json").read_bytes())["cases"][name]
    run = args.evidence / f"run-{name}"
    verify_return(run, case["cwd"])
    result = diagnostic((run / "results/BASELINE.BIN").read_bytes(), case)
    with (args.evidence / "calibration-score.json").open("x") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()

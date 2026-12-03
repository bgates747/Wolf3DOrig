"""Decode collected Wolf fixture results. Runs offline with the adjacent WPF1 decoder."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

HERE = Path(__file__).resolve().parent
if not (HERE / "decode_profile.py").exists():
    sys.path.insert(0, str(HERE.parents[3] / "src/asm/wolf3d/scripts"))
from decode_profile import decode, delta, summary, u24

ORDER = ("wolf-a1", "wolf-b1", "wolf-b2", "wolf-a2")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def verify_return(transcript, cwd, *, mirror_off=False):
    prompt = (cwd + " *").encode().lower()
    lines = re.split(rb"[\r\n]+", transcript.lower())
    command = b"run &040000"
    starts = [n for n, line in enumerate(lines) if line in (command, prompt + command)]
    if mirror_off:
        require(not starts, "Unexpected mirrored RUN in this arm")
        starts = [-1]
    else:
        require(len(starts) == 1, "Missing or repeated RUN in this directory")
    for n in range(starts[0] + 1, len(lines)):
        line = lines[n].lstrip(b"\x0c")
        require(not line.startswith(b"wolfplot fail"), "Guest reported FAIL")
        if line.startswith(prompt):
            if mirror_off and (not n or lines[n-1].lstrip(b"\x0c") != b"wolfplot pass"):
                continue  # CLI before the command or after the return witness.
            require(n > starts[0]+1 and lines[n-1].lstrip(b"\x0c") == b"wolfplot pass",
                    "MOS returned without the exact PASS marker")
            return
    raise ValueError("Missing MOS return to the fixture directory")


def intervals(samples):
    total = sum(samples)
    require(total > 0, "No measurable completed-frame intervals")
    return {**summary(samples), "total_ms": total, "fps": 1000 * len(samples) / total,
            "histogram_ms": dict(sorted(Counter(samples).items()))}


def score_arm(folder, case, *, mirror_off=False):
    log = (folder / "vdp-usb.bin").read_bytes()
    if mirror_off:
        dispatch = json.loads((folder.parent / "dispatch-run.json").read_text())
        require(dispatch["command"] == "RUN &040000", "Missing the guarded RUN dispatch")
        require((folder.parent / "dispatch-run-mirror-witness.json").is_file(),
                "Missing the runner's post-RUN MOS witness")
    verify_return(log, case["cwd"], mirror_off=mirror_off)
    seal = (folder / "WOLFEND.BIN").read_bytes()
    profile = (folder / "WOLFPROF.BIN").read_bytes()
    tag = bytes.fromhex(case["tag"])
    require(len(seal) == 48 and seal[:4] == b"WPE1" and seal[4:24] == tag,
            "Wrong or incomplete terminal work record")
    require(profile[16:32] == tag[:16], "Profile belongs to another run")
    size, steps, count, blocks = (u24(seal, i) for i in (24,27,30,33))
    require(size == case["module"]["bytes"] == u24(tag,16) and steps == 1975,
            "Module length or completed simulation work differs")
    report = decode(profile)
    frames = report["frames"]
    headers = report["complete_blocks"]
    require(len(frames) == count and len(headers) == blocks, "Profile and final guest counts disagree")
    require(profile[5:8] == bytes((1,1,0)) and not any(b["status"] for b in headers),
            "Unexpected profiler mode or guest error")
    require(not report["discarded_attempts"], "Incomplete render attempt")
    clean, all_intervals = [], []
    at = 0
    for block in headers:
        require(profile[at+5:at+8] == bytes((1,1,0)), "Changed backend, clock or native mode")
        at += 32 + 64 * block["frames"]
    require([f["id"] for f in frames] == list(range(1, count+1))
            and [f["id"] for f in frames if f["session_start"]] == [1],
            "Incomplete or restarted session")
    block_starts = set()
    at = 0
    for block in headers:
        block_starts.add(at)
        at += block["frames"]
    for i in range(1,count):
        prev, cur = frames[i-1:i+1]
        elapsed = delta(cur["fence"], prev["fence"])
        all_intervals.append(elapsed)
        if i not in block_starts and not (cur["logging_cue"] or prev["logging_cue"]):
            clean.append(elapsed)
    wall_ms = delta(frames[-1]["fence"], frames[0]["prepare"])
    require(wall_ms > 0, "Empty workload time")
    x, y, angle, kills = struct.unpack_from("<iiHH", seal, 36)
    require(angle < 360, "Invalid terminal pose")
    return {"completed_presentations": count, "work": {"demo_records": 1152, "simulation_steps": steps,
            "final_x": x, "final_y": y, "final_angle": angle, "kills": kills},
            "module_sha256": case["module"]["sha256"], "guest_sha256": case["guest"],
            "profile_sha256": report["sha256"], "seal_sha256": hashlib.sha256(seal).hexdigest(),
            "blocks": blocks, "first_prepare_to_last_fence_ms": wall_ms,
            "whole_measured_window_fps": 1000 * count / wall_ms,
            "all_fence_intervals": intervals(all_intervals), "logging_excluded_intervals": intervals(clean),
            "excluded_intervals": len(all_intervals)-len(clean), "logged_gaps": report["closed_logging_gaps"],
            "terminal_logging_gap": report["terminal_logging_gap"]}


def compare(results):
    pairs = []
    for a, b in ((ORDER[0],ORDER[1]), (ORDER[3],ORDER[2])):
        if a in results and b in results:
            ra, rb = results[a], results[b]
            require(ra["guest_sha256"] == rb["guest_sha256"] and ra["work"] == rb["work"],
                    f"Terminal simulation or guest differs in {a}/{b}")
            pairs.append({"order": [n for n in ORDER if n in (a,b)],
                "logging_excluded_B_vs_A_percent": 100 * (
                    rb["logging_excluded_intervals"]["fps"] / ra["logging_excluded_intervals"]["fps"] - 1),
                "whole_window_B_vs_A_percent": 100 * (
                    rb["whole_measured_window_fps"] / ra["whole_measured_window_fps"] - 1)})
    return pairs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--cases", type=Path, default=HERE/"cases.json")
    parser.add_argument("--arms", choices=ORDER, nargs="+", default=ORDER)
    args = parser.parse_args()
    cases = json.loads(args.cases.read_bytes())
    results, errors = {}, {}
    for arm in ORDER:
        if arm in args.arms:
            try:
                results[arm] = score_arm(args.evidence/("run-"+arm)/"results", cases[arm])
            except (OSError, ValueError) as exc:
                errors[arm] = str(exc)
    pairs = []
    try:
        pairs = compare(results)
    except ValueError as exc:
        errors["comparison"] = str(exc)
    print(json.dumps({"clock": "eZ80 PRT, nominal 1000 Hz; intervals in ms",
                      "boundary": "Post-swap ordered MODE reply; physical scanout unobserved",
                      "arms": results, "pairs": pairs, "errors": errors}, indent=2))
    sys.exit(bool(errors))


if __name__ == "__main__":
    main()

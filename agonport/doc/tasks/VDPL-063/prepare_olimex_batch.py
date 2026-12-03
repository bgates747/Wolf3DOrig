"""Pin one managed-root manifest per arm of the shared firmware comparison."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import secrets


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BUILD = ROOT / "agonport/build"
BENCH = Path("/Agon/mystuff/olimex-bench")
VDPLET = Path("/Agon/mystuff/agon-vdplet")


def read(path):
    return json.loads(path.read_text())


def write(path, value):
    with path.open("x") as stream:
        json.dump(value, stream, indent=2)
        stream.write("\n")


def pin(path, expected=None):
    path = Path(path).resolve()
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if expected is not None and digest != expected:
        raise ValueError(f"Source digest mismatch for {path}")
    return {"path": str(path), "bytes": path.stat().st_size, "sha256": digest}


def inputs(fixture):
    return {
        row["sd_path"].removeprefix(fixture["cwd"] + "/"): row["source"]
        for row in fixture["inputs"]
    }


def prepare(out, sources, firmware_manifest, config, *, typed):
    manifest = read(firmware_manifest)
    current = VDPLET / "build/dev-target"
    app_name = manifest["selected_app"]
    if app_name != "firmware.bin":
        raise ValueError("Expected provisional root firmware.bin")
    app = pin(current / app_name, manifest["artifacts"][app_name]["sha256"])
    standard = read(BENCH / "docs/olimex-firmware-standard.json")["vdp"]
    release = BENCH / "docs" / standard["retained_assets"]
    firmware = {
        "mainboard": {
            "method": "agon-flash",
            "candidate_app": app,
            "restore_app": pin(release / standard["asset"], standard["sha256"]),
            "partition_table": pin(current / "partitions.bin", manifest["artifacts"]["partitions.bin"]["sha256"]),
        }
    }

    stage = read(ROOT / "tools/olimex-stage.json")
    remote = stage["root"]
    original = read(BUILD / "checkpoint-olimex-direct-01/job.json")["fixtures"][0]
    common = {**inputs(original), "wolf3d.bin": original["agon"]}
    if len(common) != 67:
        raise ValueError("Expected the complete baseline inventory")
    card = read(BENCH / "production/olimex-sd-firmware.json")
    startup = read(Path(read(config)["inventory"]))["components"]["startup_sha256"]
    if not re.fullmatch(r"[0-9a-f]{64}", startup):
        raise ValueError("Commissioned inventory lacks a valid startup hash")
    preserve = {
        "/autoexec.txt": startup,
        "/emos/sdserve.bin": card["tools"]["/emos/sdserve.bin"]["sha256"],
    }

    actual95 = read(HERE.parent / "WOLF-PERF-022/results/actual95/kit.json")
    room_cfg = actual95["stage"]["wolf3d.cfg"]
    common["ROOM.CFG"] = pin(room_cfg, actual95["inputs"][room_cfg])
    for difficulty in ("baby", "easy", "medium", "hard"):
        state = actual95["stage"][f"level_00/state_{difficulty}.w3l"]
        common[f"level_00/room_{difficulty}.w3l"] = pin(state, actual95["inputs"][state])
    room_module = pin(actual95["modules"]["combined"], actual95["combined_module_sha256"])
    cropped_job = read(BUILD / "wolf-weapon-olimex.W63pyGPD/olimex-r02/job.json")
    baseline, cropped = map(inputs, cropped_job["fixtures"])
    crop_asset = baseline["level_00/sprites.agnb"]
    if crop_asset["sha256"] != cropped["level_00/sprites.agnb"]["sha256"]:
        raise ValueError("Weapon fixture assets differ")
    common["level_00/crops.agnb"] = crop_asset

    plot_arms = [("weapon-baseline", baseline["wolf3d.vdpl"]), ("weapon-crop", cropped["wolf3d.vdpl"])]
    if typed:
        prior = read(VDPLET / "build/vdpl063/wolf-olimex-r02/job.json")
        plot_arms.extend((row["id"], inputs(row)["wolf3d.vdpl"]) for row in prior["fixtures"])

    order = []
    cases = {}

    def emit(label, guest, module, outputs, success, failure, tag=None):
        files = {**common, "BENCH.VDP": module}
        if tag is not None:
            files["WOLFRUN.ID"] = pin(tag)
            cases[label] = {"cwd": remote, "tag": tag.read_bytes().hex(),
                            "module": module, "guest": guest["sha256"]}
        fixture = {
            "id": label, "cwd": remote, "sd_program": f"{remote}/WPRUN.BIN", "agon": guest,
            "address": "040000", "seconds": 300, "success": success, "failure": failure,
            "run_mirror": "off", "report_retention": "numbered",
            "results": [f"{remote}/{name}" for name in outputs],
            "inputs": [{"sd_path": f"{remote}/{name}", "source": entry} for name, entry in sorted(files.items())],
        }
        template = out / f"{label}.template.json"
        write(template, {"schema": 3, "namespace": out.name, "transfer": "uart",
                         "firmware": firmware, "preserve": preserve, "fixtures": [fixture],
                         "incremental_stage": stage})
        order.append(label)

    # One directory and one receipt, with a fresh phase evidence root per named arm.
    for arm in "ab":
        label = f"present-{arm}"
        emit(label, pin(sources / label / "wolf3d.bin"), room_module,
             ("latches.bin", "timing.bin", "native.bin"),
             "WOLF-PERF-003 COMPLETE", "WOLF-PERF-003 FAILED",)
    guest = pin(sources / "weapon/wolf3d.bin")
    for index, (label, module) in enumerate(plot_arms, 1):
        tag = out / f"{label}.id"
        with tag.open("xb") as stream:
            stream.write(secrets.token_bytes(16) + module["bytes"].to_bytes(3, "little") + bytes([index]))
        emit(label, guest, module, ("WOLFPROF.BIN", "WOLFEND.BIN"), "WOLFPLOT PASS", "WOLFPLOT FAIL", tag)
    write(out / "series.json", {"order": order, "cases": cases, "manifest": str(firmware_manifest.resolve())})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Fresh directory with a bench namespace as its name")
    parser.add_argument("--sources", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True, help="Commissioned bench config")
    parser.add_argument("--typed", action="store_true", help="Include the released bitmap ABI arms")
    args = parser.parse_args()
    args.output.mkdir()
    prepare(args.output, args.sources, args.manifest, args.config, typed=args.typed)

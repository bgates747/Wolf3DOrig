"""Prepare the commissioned single-checkout E1L1 control/trace series."""

import argparse
from copy import deepcopy
import json
from pathlib import Path
import re
import secrets
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "VDPL-063"))
from prepare_olimex_batch import pin, read, write

CASES = {"light": 2, "control-1": 0, "trace-1": 1, "trace-2": 1, "control-2": 0}
SERIES = {
    "initial": CASES,
    "light-attribution": {"light-attribution": 2},
    "gameplay": {name: arm for name, arm in CASES.items() if arm != 2},
}


def prepare(output, template, manifest, guest, module, config, sequence):
    output.mkdir()
    (output / "vdpl-manifest.json").write_bytes(manifest.read_bytes())
    source = read(template)
    startup = read(Path(read(config)["inventory"]))["components"]["startup_sha256"]
    if not re.fullmatch(r"[0-9a-f]{64}", startup):
        raise ValueError("Missing current commissioned startup digest")
    guest_pin, module_pin = pin(guest), pin(module)
    cases = {}
    for label, arm in SERIES[sequence].items():
        job = deepcopy(source)
        fixture, = job["fixtures"]
        cwd = fixture["cwd"]
        tag = secrets.token_bytes(16) + module_pin["bytes"].to_bytes(3, "little") + bytes([arm])
        tag_path = output / f"{label}.id"
        tag_path.write_bytes(tag)
        files = {entry["sd_path"]: entry for entry in fixture["inputs"]}
        files[f"{cwd}/BENCH.VDP"]["source"] = module_pin
        files[f"{cwd}/WOLFRUN.ID"]["source"] = pin(tag_path)
        fixture.update(id=label, agon=guest_pin, seconds=180,
                       success="WOLFBASE PASS", failure="WOLFBASE FAIL",
                       results=[f"{cwd}/BASELINE.BIN"])
        job["namespace"] = output.name
        job["preserve"]["/autoexec.txt"] = startup
        cases[label] = {"cwd": cwd, "tag": tag.hex(), "arm": arm, "guest": guest_pin, "module": module_pin}
        write(output / f"{label}.template.json", job)
    write(output / "series.json", {"order": list(cases), "cases": cases,
                                  "manifest_sha256": pin(manifest)["sha256"]})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for path in ("output", "template", "manifest", "guest", "module", "config"):
        parser.add_argument(path, type=Path)
    parser.add_argument("--sequence", choices=SERIES, default="initial")
    prepare(**vars(parser.parse_args()))

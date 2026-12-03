"""Pin the four full-game arms in the same managed Olimex directory."""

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

# Reverse the weapon order in the second pair. The low two tag bits select
# weapon and presentation independently. Module size and hash stay explicit.
ARMS = (
    ("scale-blocking", "baseline", 0x10),
    ("crop-blocking", "crop", 0x11),
    ("crop-nonblocking", "crop", 0x13),
    ("scale-nonblocking", "baseline", 0x12),
)


def prepare(output, prior, guest_path, config):
    output.mkdir()
    guest = pin(guest_path)
    inventory = read(Path(read(config)["inventory"]))
    startup = inventory["components"]["startup_sha256"]
    if not re.fullmatch(r"[0-9a-f]{64}", startup):
        raise ValueError("Invalid live startup pin")
    manifest = pin(prior / "vdpl-manifest.json")
    (output / "vdpl-manifest.json").write_bytes(Path(manifest["path"]).read_bytes())
    cases = {}
    prior_series = read(prior / "series.json")["cases"]
    for label, weapon, mode in ARMS:
        key = f"weapon-{weapon}"
        template = deepcopy(read(prior / f"{key}.template.json"))
        fixture, = template["fixtures"]
        cwd = fixture["cwd"]
        module = prior_series[key]["module"]
        if pin(module["path"], module["sha256"]) != module:
            raise ValueError(f"Changed module bytes for {key}")
        files = {entry["sd_path"]: entry for entry in fixture["inputs"]}
        if files[f"{cwd}/BENCH.VDP"]["source"] != module:
            raise ValueError(f"Wrong module for {key}")
        tag = output / f"{label}.id"
        tag.write_bytes(secrets.token_bytes(16) + module["bytes"].to_bytes(3, "little") + bytes([mode]))
        files[f"{cwd}/WOLFRUN.ID"]["source"] = pin(tag)
        fixture.update(id=label, agon=guest,
                       results=[f"{cwd}/{name}" for name in ("WOLFPROF.BIN", "WOLFEND.BIN", "NBSTAT.BIN")])
        template["namespace"] = output.name
        template["preserve"]["/autoexec.txt"] = startup
        write(output / f"{label}.template.json", template)
        cases[label] = {"cwd": cwd, "tag": tag.read_bytes().hex(), "module": module,
                        "guest": guest["sha256"], "nonblocking": bool(mode & 2)}
    write(output / "series.json", {"order": list(cases), "cases": cases, "manifest": manifest["sha256"]})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--prior", required=True, type=Path)
    parser.add_argument("--guest", required=True, type=Path)
    parser.add_argument("--config", required=True, type=Path)
    args = parser.parse_args()
    prepare(args.output, args.prior, args.guest, args.config)

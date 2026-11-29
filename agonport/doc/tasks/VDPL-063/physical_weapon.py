"""Assemble the common Wolf guest and export schema-3 fixture rows for the coordinator."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import secrets
import shutil
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "WOLF-WEAPON-001"))
from fullgame import ASSEMBLY, parse_container, patch_benchmark, patch_uncapped, replace_once

ROOT = HERE.parents[3]
BASE = ROOT / "agonport/build/wolf-weapon-olimex.W63pyGPD"
RELEASE = ROOT / "agonport/build/vdpl063-plots.uW8pLJXT/final"
ARMS = ("wolf-a1", "wolf-b1", "wolf-b2", "wolf-a2")
MODULES = {
    "a": ("stock", 21196, "0f1172c8248c308231a000ba7e45e8bc0ed850e157db7b017cd5baf799a4c1c9"),
    "b": ("typed", 21168, "072b8ceb9ec1a2f7b15f3f3d690983efc83f23255500804948de81b5cea35524"),
}
PROVIDER = "0b8246278340500e4f42ef7140d1ce6619c3c5e065f681e38e63a1a2f643b31b"


def pin(path):
    data = path.read_bytes()
    return {"path": str(path.resolve()), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def write(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")


def verify_guest(binary, listing, builder):
    """Compare the load, handoff and instrumentation opcodes in the BIN to their symbols."""
    data, text = binary.read_bytes(), listing.read_text()

    def address(label):
        hits = re.findall(r"^([0-9A-F]{6})\s+\d+\**\s+" + re.escape(label) + r":\s*$", text, re.M)
        if not hits:  # A symbol can emit its storage on the same line.
            hits = re.findall(r"^([0-9A-F]{6})[^\n]*?\s" + re.escape(label) + r":\s+(?:dl|db|ds)\s", text, re.M)
        assert len(hits) == 1, (label, hits)
        return int(hits[0], 16)

    def le(label):
        return address(label).to_bytes(3, "little")

    joins = {}
    def check(label, code, span=0):
        start = address(label) - 0x40000
        matches = list(re.finditer(re.escape(code), data[start:start+len(code)+span]))
        assert len(matches) == 1, (label, code.hex(), matches)
        joins.setdefault(label, []).append(hex(start + 0x40000 + matches[0].start()))

    # RST.LIL 10h is encoded 5B D7 in ADL mode.
    check("start", bytes.fromhex("3e 03 5b d7 cd") + le("w3d_profile_initialize"), 16)
    check("w3d_weapon_bench_report", bytes.fromhex("3e 02 5b d7"))
    check("start", b"\xcd"+le("main")+b"\xcd"+le("w3d_profile_finish")+b"\xcd"+le("w3d_weapon_bench_report"), 32)
    check("w3d_vdplet_read_package", b"\xc3"+le("phys_read_package"))
    check("phys_read_package", b"\x11"+le("w3d_vdplet_package_storage")+b"\x01"+(21197).to_bytes(3,"little"), 8)
    check("w3d_vdplet_upload_package", b"\xed\x5b"+le("phys_module_bytes")+b"\xc3"+le("w3d_vdplet_upload_buffer"), 12)
    check("w3d_vdplet_load_module", b"\x2a"+le("phys_module_bytes"))
    check("w3d_demo_advance_step", b"\x2a"+le("phys_steps")+b"\x23\x22"+le("phys_steps"), 32)
    start = address("w3d_demo_stream_0") - 0x40000
    end = address("w3d_demo_stream_0_end") - 0x40000
    stream = data[start:end]
    assert len(stream) == 3460 and stream[:4] == bytes.fromhex("00 84 0d 00")
    ref_listing = next((BASE / "build/cropped-build").glob("*.lst")).read_text()
    ref_start = int(re.search(r"^([0-9A-F]{6})\s+\d+\**\s+w3d_demo_stream_0:", ref_listing, re.M)[1],16) - 0x40000
    old = (BASE / "build/cropped/wolf3d.bin").read_bytes()
    assert hashlib.sha256(old).hexdigest() == "c69a8113fcfa3b1c457fd83db2d2260595b02c4208dff6cefb5b92c4083563a1"
    assert stream == old[ref_start:ref_start+3460]
    return {"storage": builder.verify_package_storage(binary, listing, 21197), "linked_checks": joins,
            "stream": {"sha256": hashlib.sha256(stream).hexdigest(), "bytes": len(stream), "records": 1152,
                       "fixed_steps": 1975}, "guest": pin(binary)}


def assemble(work):
    spec = importlib.util.spec_from_file_location("game_builder", ASSEMBLY)
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    source = Path(shutil.copytree(builder.SOURCE, work / "source"))
    asm = source / "wolf3d.asm"
    patch_uncapped(asm)
    patch_benchmark(asm)
    shutil.copyfile(HERE/"physical_weapon.inc", source/"weapon_bench.inc")
    replace_once(asm, "    W3D_PROFILE_CALL w3d_profile_initialize",
                 "    ld a,3\n    rst.lil 10h\n    W3D_PROFILE_CALL w3d_profile_initialize")
    replace_once(asm, "    call w3d_restore_original_screen_mode\n    ld hl,(w3d_exit_message_ptr)",
                 "    call w3d_restore_original_screen_mode\n    jr nc,@phys_restored\n"
                 "    xor a\n    ld (phys_done),a\n@phys_restored:\n    ld hl,(w3d_exit_message_ptr)")
    client = source / "wolf3d_vdplet_client.inc"
    original = client.read_text()
    start, stop = original.index("w3d_vdplet_read_package:\n"), original.index("; Upload the selected package")
    replace_once(client, original[start:stop], "w3d_vdplet_read_package:\n    jp phys_read_package\n\n")
    for reg in ("de", "hl"):
        replace_once(client, f"ld {reg},W3D_VDPLET_PACKAGE_BYTES", f"ld {reg},(phys_module_bytes)")
    demo = source/"wolf3d_demo.inc"
    replace_once(demo, "    ret nz\n    ld a,(w3d_demo_cadence)",
                 "    ret nz\n    ld hl,(phys_steps)\n    inc hl\n    ld (phys_steps),hl\n    ld a,(w3d_demo_cadence)")
    profile = source/"wolf3d_profile.inc"
    replace_once(profile, "    ld bc,16\n    ldir\n    .if W3D_PROFILE_NATIVE",
                 "    ld bc,16\n    ldir\n    call phys_tag_first_block\n    .if W3D_PROFILE_NATIVE")
    builder.select_backend(source/"wolf3d_backend.inc", "vdplet-direct")
    builder.select_profile(source/"wolf3d_backend.inc", True, False)
    builder.select_package(source/"wolf3d_vdplet_package.inc", 21197)
    binary = work/"wolf.bin"
    assembler = builder.resolve_assembler(None)
    subprocess.run([assembler, "wolf3d.asm", "../wolf.bin", "-l", "-c"], cwd=source, check=True)
    checked = verify_guest(binary, source/"wolf3d.lst", builder)
    checked["assembler"] = pin(assembler)
    return checked


def assets():
    old = json.loads((BASE/"olimex-r02/job.json").read_text())["fixtures"][1]
    inputs = {}
    for entry in old["inputs"]:
        name = entry["sd_path"].removeprefix(old["cwd"] + "/")
        if name == "wolf3d.vdpl":
            continue
        inputs[name] = pin(Path(entry["source"]["path"]))
        assert inputs[name] == entry["source"]
    assert set(inputs) == {"shell.agnb","sfx.agnb","hud.agnb","level_00/state_hard.w3l",
                           "level_00/tiles.agnb","level_00/sprites.agnb"}
    data, records = parse_container(Path(inputs["level_00/sprites.agnb"]["path"]))
    rects = json.loads((BASE/"oryx-bundle02/rectangles.json").read_text())
    crops = {}
    for i, shape in enumerate(range(416, 436)):
        record, = [r for r in records if r.bufferId == 0x5700+i]
        crop = data[record.dataOffset:record.dataOffset+record.dataSize]
        assert (record.width, record.height) == tuple(rects[i][2:])
        assert len(crop) == record.width * record.height
        assert crop == (BASE/f"build/weapon-{shape}.rgba2222").read_bytes()
        crops[shape] = hashlib.sha256(crop).hexdigest()
    return inputs, crops


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path, help="new packet directory")
    parser.add_argument("--namespace", default="vdpl063-bitmap-r01")
    args = parser.parse_args()
    work = args.work.resolve()
    work.mkdir()
    proof = assemble(work)
    common, proof["crops"] = assets()
    rows, cases = [], {}
    for index, label in enumerate(ARMS):
        name, size, sha = MODULES[label[5]]
        module = pin(RELEASE/name/"wolf_weapon.vdpl")
        assert (module["bytes"], module["sha256"]) == (size, sha)
        header = Path(module["path"]).read_bytes()[:64]
        assert struct.unpack_from("<I", header, 8)[0] == size
        tag = secrets.token_bytes(16) + size.to_bytes(3,"little") + bytes([index+1])
        path = work/(label+".id")
        path.write_bytes(tag)
        cwd = f"/test/{args.namespace}/{label}"
        files = {**common, "wolf3d.vdpl": module, "WOLFRUN.ID": pin(path)}
        rows.append(dict(id=label, cwd=cwd, agon=proof["guest"], sd_program=cwd+"/wolf.bin",
                         address="040000", seconds=300, success="WOLFPLOT PASS", failure="WOLFPLOT FAIL",
                         results=[cwd+"/WOLFPROF.BIN", cwd+"/WOLFEND.BIN"],
                         inputs=[{"sd_path":cwd+"/"+n,"source":p} for n,p in files.items()]))
        cases[label] = dict(tag=tag.hex(), module=module, guest=proof["guest"]["sha256"], cwd=cwd)
    write(work/"fixture-rows.json", rows)
    write(work/"cases.json", cases)
    write(work/"proof.json", {**proof, "required_provider_sha256": PROVIDER})
    for file in (HERE/"score_weapon.py", ASSEMBLY.parent/"decode_profile.py"):
        shutil.copyfile(file, work/file.name)
    print(json.dumps({row["id"]:sum(f["source"]["bytes"] for f in row["inputs"])+row["agon"]["bytes"]
                      for row in rows}))


if __name__ == "__main__":
    main()

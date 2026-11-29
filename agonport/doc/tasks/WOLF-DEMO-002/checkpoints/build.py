"""Generate and bind an E1L1-only overlay for the accepted game, retaining all ordinary entry points."""

import gzip
import hashlib
import json
import re
import struct
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
root = here.parents[4]
game = here.parents[1] / "WOLF-PROD-002/build/game/wolf3d-vdplet-direct"
out = Path(sys.argv[1])
raw = game.with_suffix(".bin").read_bytes()
assert (
    hashlib.sha256(raw).hexdigest()
    == "47fdb5736d6c6437915c098b97dbf5708c39cae4126229e6e974f1db8ef031ba"
)
listing = game.with_suffix(".lst").read_text()
origin = 0x40000 + len(raw)
hooks = {
    "w3d_demo_begin_session": "cp_new",
    "w3d_demo_prepare_motion_step": "cp_prepare",
    "w3d_demo_apply_turn_step": "cp_turn",
    "w3d_demo_advance_step": "cp_advance",
    "w3d_player_select_attack_target": "cp_aim",
}


def address(text, name):
    hits = set(re.findall(r"^([0-9A-F]{6})[^\n]*\b" + name + r":", text, re.M))
    assert len(hits) == 1, (name, hits)
    return int(hits.pop(), 16)


if len(sys.argv) > 2:
    overlay = (out / "overlay.bin").read_bytes()
    linked = (out / "overlay.lst").read_text()
    for mode in (0, 1):
        data = bytearray(raw + overlay)
        for name, target in hooks.items():
            operands = re.findall(
                r"^([0-9A-F]{6}) (C[3D] (?:[0-9A-F]{2} ){2}[0-9A-F]{2})\s+\d+\**\s+(?:call|jp) "
                + name
                + r"\s*(?:;[^\n]*)?$",
                listing,
                re.M,
            )
            assert len(operands) == (2 if target == "cp_aim" else 1), (name, operands)
            for at, code in operands:
                pos = int(at, 16) - 0x40000
                assert data[pos : pos + 4] == bytes.fromhex(code) and int.from_bytes(
                    data[pos + 1 : pos + 4], "little"
                ) == address(listing, name)
                data[pos + 1 : pos + 4] = address(linked, target).to_bytes(3, "little")
        scale_start = address(listing, "w3d_scale_motion_component") - 0x40000
        instruction = b"\xcd" + address(listing, "w3d_smul16x16_32").to_bytes(
            3, "little"
        )
        at = raw.index(instruction, scale_start, scale_start + 60)
        data[at + 1 : at + 4] = address(linked, "cp_product").to_bytes(3, "little")
        data[address(linked, "cp_mode") - 0x40000] = mode
        (out / f"game-{mode}.bin").write_bytes(data)
        data[1:4] = address(linked, "cp_entry").to_bytes(3, "little")
        (out / f"trace-{mode}.bin").write_bytes(data)
    sys.exit()
source = (root / "src/asm/wolf3d/src/wolf3d_demo.inc").read_text()
prepare = source.split("w3d_demo_prepare_motion_step:\n")[1].split(
    "; A=unsigned magnitude"
)[0]
turn = source.split("w3d_demo_apply_turn_step:\n")[1].split(
    "w3d_demo_store_turn_fraction:"
)[0]
start = turn.index("    add.s hl,hl")
end = turn.index("    ld de,0", start)
turn = turn[:start] + turn[end:]
turn = turn.replace("ld de,60", "ld de,5")
prepare = prepare.replace("w3d_demo_magnitude_350", "cp_forward").replace(
    "w3d_demo_magnitude_back", "cp_backward"
)
prepare = (
    prepare.replace("ld de,270", "ld de,TEMP")
    .replace("ld de,90", "ld de,270")
    .replace("ld de,TEMP", "ld de,90")
)
multiply = """
cp_forward:
    ld de,600
    jr cp_scale
cp_backward:
    ld de,400
cp_scale:
    ld b,a
    ld hl,0
@add:
    add hl,de
    djnz @add
    ld de,45055
    or a
    sbc hl,de
    jr nc,@cap
    add hl,de
    ret
@cap:
    ex de,hl
    ret
"""
timed = "cp_timed_prepare:\n" + prepare + multiply + "\ncp_timed_turn:\n" + turn
(out / "timed.inc").write_text(timed)
rows = [
    json.loads(line) for line in gzip.open(here.parent / "results/stock-a.jsonl.gz")
]
assert len(rows) == 1055 and all(
    x["after"] == y["before"] for x, y in zip(rows, rows[1:])
)
records = []
for i, row in enumerate(rows):
    buttons = int(row["controls"][:2], 16)
    prior = int(rows[i - 1]["controls"][:2], 16) if i else 0
    gate = i % 7 == 0 or bool(buttons & ~prior & 9)
    records.append(struct.pack("<BiiH", gate, *row["before"]))
records.append(struct.pack("<BiiH", 0, *rows[-1]["after"]))
(out / "reference.inc").write_text(
    "".join(" db " + ",".join(map(str, r)) + "\n" for r in records)
)
asm = (here / "overlay.asm").read_text()
symbols = {"trace_origin": origin}
for name in sorted(set(re.findall(r"\bw3d_\w+", asm + timed))):
    symbols[name] = address(listing, name)
(out / "symbols.inc").write_text(
    "".join(f"{n}: equ 0{v:x}h\n" for n, v in symbols.items())
)
(out / "overlay.asm").write_text(asm)

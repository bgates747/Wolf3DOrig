"""Bind the trace harness to the accepted regular-game executable and listing."""
from pathlib import Path
import hashlib
import re
import sys

here = Path(__file__).resolve().parent
game = here.parents[1] / "WOLF-PROD-002/build/game/wolf3d-vdplet-direct"
out = Path(sys.argv[1])
binary = game.with_suffix(".bin").read_bytes()
assert hashlib.sha256(binary).hexdigest() == "47fdb5736d6c6437915c098b97dbf5708c39cae4126229e6e974f1db8ef031ba"
origin = len(binary) + 0x40000
assert binary[0] == 0xc3
if len(sys.argv) > 2:
    overlay = (out / "trace.bin").read_bytes()
    (out / "wolf3d.bin").write_bytes(b'\xc3' + origin.to_bytes(3,"little") + binary[4:] + overlay)
else:
    listing = game.with_suffix(".lst").read_text()
    source = (here/"trace.asm").read_text()
    symbols = {"trace_origin": origin}
    for name in sorted(set(re.findall(r"\bw3d_\w+", source))):
        matches = re.findall(r"^([0-9A-F]{6})[^\n]*\b"+name+r":", listing, re.M)
        assert len(set(matches)) == 1, name
        symbols[name] = int(matches[0],16)
    (out/"trace.asm").write_text(source)
    (out/"symbols.inc").write_text("".join(f"{name}: equ 0{value:x}h\n" for name,value in symbols.items()))

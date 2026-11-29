"""Change only the regular pre-movement checkpoint spacing in an assembled sparse arm."""

import gzip
import json
import re
import sys
from pathlib import Path

p = Path(sys.argv[1])
period = int(sys.argv[2])
assert period >= 1
rows = [
    json.loads(line)
    for line in gzip.open(
        Path(__file__).resolve().parents[1] / "results/stock-a.jsonl.gz"
    )
]
offset = (
    int(
        re.search(
            r"^([0-9A-F]{6})[^\n]*reference:", (p / "overlay.lst").read_text(), re.M
        )[1],
        16,
    )
    - 0x40000
)
for kind in ("game", "trace"):
    data = bytearray((p / f"{kind}-1.bin").read_bytes())
    assert len(data) - offset == 1056 * 11
    previous = 0
    for i, row in enumerate(rows):
        buttons = int(row["controls"][:2], 16)
        edge = buttons & ~previous & 9
        assert data[offset + 11 * i] == bool(i % 7 == 0 or edge)
        data[offset + 11 * i] = bool(i % period == 0 or edge)
        previous = buttons
    (p / f"{kind}-every{period}.bin").write_bytes(data)

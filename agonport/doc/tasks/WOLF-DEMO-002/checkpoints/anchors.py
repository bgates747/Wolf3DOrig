"""Retain periodic/action anchors and add entries where the dense trial needed a larger correction."""

from pathlib import Path
import gzip
import json
import math
import re
import struct
import sys

p = Path(sys.argv[1])
rows = [
    json.loads(line)
    for line in gzip.open(
        Path(__file__).resolve().parents[1] / "results/stock-a.jsonl.gz"
    )
]
dense = list(struct.iter_unpack("<iiH4B", (p / "dense-result.bin").read_bytes()[9:]))
assert len(dense) == len(rows) and dense[-1][3] == 16
offset = (
    int(
        re.search(
            r"^([0-9A-F]{6})[^\n]*reference:", (p / "overlay.lst").read_text(), re.M
        )[1],
        16,
    )
    - 0x40000
)
for threshold in (0, 128, 1024):
    for kind in ("trace", "game"):
        data = bytearray((p / f"{kind}-1.bin").read_bytes())
        count = 0
        for i, row in enumerate(rows[1:], 1):
            x, y, a = row["before"]
            px, py, pa = dense[i - 1][:3]
            if a != pa or math.hypot(x - px, y - py) > threshold:
                data[offset + i * 11] = 1
            count += data[offset + i * 11]
        (p / f"{kind}-anchors{threshold}.bin").write_bytes(data)
    print(threshold, count + 1)

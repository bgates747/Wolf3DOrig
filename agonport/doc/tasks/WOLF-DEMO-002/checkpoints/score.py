"""Read completed record boundaries; the final partial record can contain live actions."""

import gzip
import json
import math
import statistics
import struct
import sys
from pathlib import Path

stock = [
    json.loads(line)
    for line in gzip.open(
        Path(__file__).resolve().parent.parent / "results/stock-a.jsonl.gz"
    )
]


def score(path):
    data = path.read_bytes()
    assert len(data) == 14779 and data[:5] == b"CP01\0"
    count = int.from_bytes(data[5:8], "little")
    assert 0 < count <= len(stock) and (data[8] or count == 1055)
    rows = list(struct.iter_unpack("<iiH4B", data[9 : 9 + count * 14]))
    errors = [
        math.hypot(a - r["after"][0], b - r["after"][1]) / 65536
        for (a, b, *_), r in zip(rows, stock)
    ]

    def first(col):
        return next((i for i, row in enumerate(rows, 1) if row[col]), None)

    return dict(
        records=count,
        dead=bool(data[8]),
        first_kill=first(3),
        first_secret=first(4),
        first_discharge=first(6),
        last=list(rows[-1]),
        median_tiles=statistics.median(errors),
        max_tiles=max(errors),
        first_forward_raw_x_error=rows[1][0] - stock[1]["after"][0],
        use444=list(rows[443]) if count >= 444 else None,
    )


if __name__ == "__main__":
    for name in sys.argv[1:]:
        print(name, json.dumps(score(Path(name)), indent=2))

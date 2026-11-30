"""Decode the bounded, completed playable E1L1 timeline on Alexe or Olimex."""

from collections import Counter
from pathlib import Path
import json
import struct
import sys


def decode(path, layout):
    data = path.read_bytes()
    if data[:5] != b"WEV2\0":
        raise ValueError("Bad header or recording overflow")
    actors = {}
    for slot in range(1, 150):
        at = 5 + 39 * slot
        x, y = struct.unpack_from("<ii", data, at)
        if x or y:
            actors[slot] = [data[at + 13], x // 65536, y // 65536]
    stride = 8 + sum(n for _, n in layout) + 13
    rows = []
    for start in range(5855, len(data), stride):
        row = data[start : start + stride]
        if len(row) != stride:
            raise ValueError("Partial event")
        event, operand = row[:2]
        tick = int.from_bytes(row[2:5], "little")
        step = int.from_bytes(row[5:8], "little")
        rec = dict(event=event, result=operand, mos_tick=tick, sim_step=step)
        at = 8
        for n, width in layout:
            value = row[at : at + width]
            if n.endswith("_pose"):
                v = list(struct.unpack("<iiH", value))
            elif n.endswith("_buttons"):
                v = list(struct.unpack("<Bbb", value))
            else:
                v = int.from_bytes(value, "little")
            rec[n.removeprefix("w3d_")] = v
            at += width
        ident, x, y, tx, ty, hp = struct.unpack_from("<BiiBBh", row, at)
        rec.update(
            actor=actors.get(ident), slot=ident, actor_xy=[x, y], tile=[tx, ty], hp=hp
        )
        rows.append(rec)
    if (
        rows[-1]["event"] != 20
        or rows[-2]["event"] != 21
        or rows[-1]["result"] not in (2, 6)
    ):
        raise ValueError("Missing normal demo/game-over shutdown")
    if any(a["sim_step"] > b["sim_step"] for a, b in zip(rows, rows[1:])):
        raise ValueError("Clock order")
    return rows


if __name__ == "__main__":
    rows = decode(Path(sys.argv[1]), json.load(open(sys.argv[2])))
    if len(sys.argv) > 3:
        Path(sys.argv[3]).write_text("".join(json.dumps(r) + "\n" for r in rows))
    print(
        json.dumps(
            dict(
                events=len(rows),
                counts=dict(Counter(r["event"] for r in rows)),
                terminal=rows[-2:],
            ),
            indent=2,
        )
    )

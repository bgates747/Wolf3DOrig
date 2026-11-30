"""Build a stock event timeline. Endpoint-only changes share an ordering boundary."""

import gzip
import json
import sys
from pathlib import Path


def load(path):
    with gzip.open(path, "rt") as f:
        return [json.loads(s) for s in f]


def stock_events(probes, poses):
    spawns = {
        a[0]: [a[1], a[2] // 65536, a[3] // 65536] for a in probes[0]["actors"][1:]
    }
    prev = None
    events = []
    for snap in probes:
        record = snap["record"]
        phase = snap["phase"]
        player = snap["actors"][0]
        base = dict(
            input=record,
            elapsed_tics=record * 4,
            stock_clock=snap["clock"],
            phase=phase,
        )

        def emit(kind, **kw):
            events.append(dict(**base, kind=kind, **kw))

        if phase == "before":
            buttons = int(poses[record - 1]["controls"][:2], 16)
            old = int(poses[record - 2]["controls"][:2], 16) if record > 1 else 0
            for bit, name in ((1, "fire_pressed"), (8, "use_pressed")):
                if buttons & ~old & bit:
                    emit(name)
        if phase in ("discharge", "accepted_damage"):
            chosen = None
            best = 2**31 - 1
            candidates = []
            for slot, klass, x, y, angle, hp, flags, vx, vh, depth in snap["actors"][
                1:
            ]:
                if not flags & 1:
                    continue
                vx = (vx + 32768) % 65536 - 32768
                visible = bool(flags & 8)
                in_cone = abs(vx - snap["center"]) < snap["cone"]
                if visible and in_cone and depth < best:
                    chosen = spawns.get(slot)
                    best = depth
                candidates.append(
                    dict(
                        actor=spawns.get(slot),
                        visible=visible,
                        viewx=vx,
                        depth=depth,
                        hp=hp,
                    )
                )
            emit(
                phase,
                pose=player[2:5],
                candidate=chosen,
                candidates=candidates,
                rng_index=snap["random_index"],
                last_rng_value=snap["random_value"],
            )
        if phase in ("blocked_full_vector", "pickup_awarded"):
            emit(phase, pose=player[2:5])
        if prev:
            for key in ("ammo", "health", "push"):
                if snap[key] != prev[key] and (
                    key != "push" or not prev[key] or not snap[key]
                ):
                    emit(key, before=prev[key], after=snap[key])
            oldactors = {a[0]: a for a in prev["actors"][1:]}
            for a in snap["actors"][1:]:
                old = oldactors.get(a[0])
                if old and old[5] != a[5]:
                    emit("actor_hp", actor=spawns.get(a[0]), before=old[5], after=a[5])
            olditems = {
                (x, y, k) for x, y, k, shape in prev["pickups"] if shape != 65535
            }
            newitems = {
                (x, y, k) for x, y, k, shape in snap["pickups"] if shape != 65535
            }
            for x, y, k in sorted(olditems - newitems):
                emit("pickup_removed", tile=[x, y], item=k)
            for old, new in zip(prev["doors"], snap["doors"]):
                if old != new:
                    emit("door", tile=new[:2], before=old[2], after=new[2])
        prev = snap
    emit("exit", playstate=poses[-1]["playstate"], kills=poses[-1]["kills"])
    return events


if __name__ == "__main__":
    events = stock_events(load(sys.argv[1]), load(sys.argv[2]))
    with gzip.open(sys.argv[3], "wt") as f:
        for e in events:
            f.write(json.dumps(e) + "\n")

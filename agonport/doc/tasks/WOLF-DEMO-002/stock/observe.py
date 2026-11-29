# Loaded into GDB after the unmodified guest has unpacked itself.
import gdb, os, json, hashlib
from pathlib import Path

base = int(os.environ["WOLF_BASE"])
mem = gdb.selected_inferior()


def read(addr, n):
    return bytes(mem.read_memory(addr, n))


def u16(addr):
    return int.from_bytes(read(addr, 2), "little")


ds = base + 0x37830
ram = base - (u16(base + 1) - 0x3783) * 16
demo = Path("../demo0.bin").read_bytes()
last = None
rows = []


def pose():
    p = ds + u16(ds + 0x8BDA)
    return [int.from_bytes(read(p + i, 4), "little", signed=True) for i in [16, 20]] + [
        u16(p + 42)
    ]


def sample(after):
    global last
    if u16(ds + 0x9908) != 1:
        return False
    cursor = ram + 16 * u16(ds + 0x9906) + u16(ds + 0x9904)
    end = ram + 16 * u16(ds + 0x9902) + u16(ds + 0x9900)
    offset = len(demo) - (end - cursor) - 3
    if after:
        assert last and last["offset"] == offset
        last.update(
            after=pose(),
            secret=u16(ds + 0x8BE0 + 40),
            treasure=u16(ds + 0x8BE0 + 42),
            kills=u16(ds + 0x8BE0 + 44),
            playstate=u16(ds + 0x8BDE),
        )
        rows.append(last)
        log.write(json.dumps(last) + "\n")
        last = None
        if rows[-1]["playstate"] != 0:
            assert rows[-1]["playstate"] == 2 or (
                cursor == end and rows[-1]["playstate"] == 1
            )
            Path("complete").write_text(str(len(rows)))
            return True
    else:
        assert offset == 4 + len(rows) * 3 and last is None, (offset, len(rows))
        if not rows:
            assert read(end - len(demo), len(demo)) == demo
        assert u16(ds + 0x991C) == 4
        last = dict(
            record=len(rows),
            offset=offset,
            controls=read(cursor - 3, 3).hex(),
            tics=4,
            before=pose(),
        )
    return False


log = open("poses.jsonl", "w", buffering=1)


class Fetch(gdb.Breakpoint):
    def __init__(self, offset, after):
        self.after = after
        super().__init__(
            "*(unsigned char*)" + hex(base + offset),
            type=gdb.BP_WATCHPOINT,
            wp_class=gdb.WP_ACCESS,
            internal=True,
        )

    def stop(self):
        try:
            return sample(self.after)
        except Exception as e:
            Path("error").write_text(repr(e))
            return True


hooks = [Fetch(0xD919, False), Fetch(0xD94D, True)]
gdb.execute("continue")

"""Loaded by the existing DOSBox GDB observer. Object links are near DS pointers."""

import struct


def snapshot():
    block = read(ds, 65536)

    def word(at):
        return struct.unpack_from("<H", block, at)[0]

    def long(at):
        return struct.unpack_from("<i", block, at)[0]

    actors = []
    actor = word(0x8BDA)
    seen = set()
    while actor:
        assert actor not in seen and len(seen) < 150
        seen.add(actor)
        actors.append(
            [
                actor,
                word(actor + 4),
                long(actor + 16),
                long(actor + 20),
                word(actor + 42),
                struct.unpack_from("<h", block, actor + 44)[0],
                block[actor + 8],
                word(actor + 30),
                word(actor + 32),
                long(actor + 34),
            ]
        )
        actor = word(actor + 56)
    doors = [
        [block[at - 6], block[at - 5], word(at)]
        for at in range(0x7CDE, 0x7CDE + 10 * word(0xD12E), 10)
    ]
    statics = [
        [block[at], block[at + 1], block[at + 7], word(at + 4)]
        for at in range(0x7F5A, word(0x7F58), 8)
        if block[at + 6] & 2
    ]
    return dict(
        doors=doors,
        pickups=statics,
        push=word(0x4944),
        clock=long(0x9520),
        tics=word(0x991C),
        health=word(0x8BF2),
        ammo=word(0x8BF4),
        weapon=word(0x8BFA),
        actors=actors,
    )


class EventFetch(gdb.Breakpoint):
    def __init__(self, offset, name):
        self.name = name
        super().__init__(
            "* (unsigned char *)" + hex(base + offset),
            type=gdb.BP_WATCHPOINT,
            wp_class=gdb.WP_ACCESS,
            internal=True,
        )

    def stop(self):
        if u16(ds + 0x9908) != 1 or (last is None and not rows):
            return False
        try:
            state = snapshot()
            event_log.write(
                json.dumps(
                    dict(
                        record=len(rows) + int(last is not None),
                        phase=self.name,
                        random_index=u16(base + 0x209F0),
                        random_value=read(base + 0x209F2 + u16(base + 0x209F0), 1)[0],
                        center=u16(ds + 0x8EB8),
                        cone=u16(ds + 0x8EB6),
                        **state,
                    )
                )
                + "\n"
            )
        except Exception as error:
            Path("error").write_text(repr(error))
            return True
        return False

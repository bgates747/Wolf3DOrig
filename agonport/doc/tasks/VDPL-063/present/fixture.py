"""Wolf host fixture for the foreground presentation protocol at 0fb3ebf."""

from pathlib import Path
from struct import pack

SCENE = (
    Path(__file__).resolve().parents[2]
    / "WOLF-PERF-022/results/actual95"
    / "evidence/04-vdplet-room/timing.bin"
)


def poses():
    data = SCENE.read_bytes()
    assert data[:5] == b"WPF3\x01" and data[29:33] == bytes([34, 36, 0, 2])
    assert int.from_bytes(data[8:11], "little") == 600 and len(data) == 33 + 600 * 27
    for index in range(600):
        start = 33 + index * 27
        number = int.from_bytes(data[start : start + 3], "little")
        angle = int.from_bytes(data[start + 3 : start + 6], "little")
        assert number == index + 1 and angle == (720 * number // 600) % 360
        yield number, angle


def payload(tag, action, epoch=0, token=0, sequence=0):
    return pack("<BBHBB5H", 1, 11, tag, 1, 0, action, epoch, token, sequence, 0)


def play(io, direct):
    """io.request validates the reply tag/status and raises on terminal errors."""
    tag = 0

    def request(action, epoch=0, token=0, sequence=0):
        nonlocal tag
        tag = tag % 65535 + 1
        io.service_input_and_simulation()
        return io.request(payload(tag, action, epoch, token, sequence))

    def expect(reply, status):
        if reply[0] != status:
            raise ValueError(f"expected {status}, got {reply}")
        return reply[1]

    def snapshot():
        initial = request(8)
        while initial[0] == "BUSY":
            initial = request(8)
        words = [expect(initial, "VALUE")] + [
            expect(request(action), "VALUE") for action in (9, 10, 11)
        ]
        return words[0] | words[1] << 16, words[2] | words[3] << 16

    if io.info(29) != 1:
        raise ValueError("presentation observations unsupported")
    previous_serial, previous_time = snapshot()
    observations = []
    if direct:
        epoch = expect(request(1), "VALUE")
        if not epoch:
            raise ValueError("invalid display epoch")

    for sequence, angle in poses():
        if direct:
            reply = request(2, epoch, sequence=sequence)
            while reply[0] == "BUSY":
                reply = request(2, epoch, sequence=sequence)
            token = expect(reply, "VALUE")
        else:
            io.service_input_and_simulation()
        io.draw_and_release(sequence, angle)
        if not direct:
            io.c3_and_fence()
        else:
            reply = request(3, epoch, token, sequence)
            while reply[0] == "BUSY":
                reply = request(3, epoch, token, sequence)
            expect(reply, "DONE")
            previous = 0
            while True:
                bits = expect(request(4, epoch, token, sequence), "VALUE")
                if bits not in (1, 3, 7) or bits & previous != previous:
                    raise ValueError("invalid cumulative progress")
                if bits == 7:
                    break
                previous = bits
        serial, timestamp = snapshot()
        while serial == previous_serial:
            serial, timestamp = snapshot()
        if (serial - previous_serial) & 0xFFFFFFFF != 1:
            raise ValueError(f"missed display observation at frame {sequence}")
        if direct:
            low, high = [
                expect(request(action, epoch, token, sequence), "VALUE")
                for action in (6, 7)
            ]
            if timestamp != low | high << 16:
                raise ValueError("submitted and common latch times disagree")
        interval = (timestamp - previous_time) & 0xFFFFFFFF if sequence > 1 else None
        observations.append((sequence, serial, timestamp, interval))
        previous_serial, previous_time = serial, timestamp
    if direct:
        expect(request(5, epoch), "DONE")
    return observations

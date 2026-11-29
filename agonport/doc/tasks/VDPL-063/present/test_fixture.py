from struct import unpack
from itertools import pairwise

from fixture import payload, play, poses


class Display:
    def __init__(self):
        self.clock = 0
        self.inputs = []
        self.draws = []
        self.latches = []
        self.waits = []
        self.frame = None
        self.owned = None
        self.pending = None
        self.retried = False
        self.last_tag = 0

    def info(self, field):
        assert field == 29
        return 1

    def service_input_and_simulation(self):
        self.inputs.append(self.clock)

    def draw_and_release(self, seq, angle):
        assert self.pending is None and seq == len(self.draws) + 1
        self.draws.append((seq, angle))
        self.clock += 2

    def latch(self):
        self.frame = self.draws[-1]
        self.latches.append((self.frame, self.clock))

    def c3_and_fence(self):
        self.clock += 4
        self.latch()
        self.clock += 2

    def request(self, data):
        version, op, tag, flags, reserved, action, epoch, token, seq, tail = unpack(
            "<BBHBB5H", data
        )
        assert (version, op, flags, reserved, tail) == (1, 11, 1, 0, 0)
        assert tag == self.last_tag + 1
        self.last_tag = tag
        self.clock += 1
        if 8 <= action <= 11:
            assert epoch == token == seq == 0
            if action == 8:
                self.serial = (0xFFFFFFFE + len(self.latches)) & 0xFFFFFFFF
                self.time = (
                    0xFFFFFFF0 + (self.latches[-1][1] if self.latches else 0)
                ) & 0xFFFFFFFF
            return "VALUE", (
                self.serial,
                self.serial >> 16,
                self.time,
                self.time >> 16,
            )[action - 8] & 0xFFFF
        if action in (6, 7):
            assert (epoch, seq, token) == (87, self.frame[0], self.frame[0] % 2 + 100)
            return "VALUE", (self.time >> (16 * (action - 6))) & 0xFFFF
        if action == 1:
            assert (epoch, token, seq) == (0, 0, 0)
            return "VALUE", 87
        assert epoch == 87
        if action == 2:
            assert token == 0 and self.pending is None and self.owned is None
            self.owned = (seq, (seq % 2) + 100)
            return "VALUE", self.owned[1]
        if action == 3:
            assert (seq, token) == self.owned and self.draws[-1][0] == seq
            if not self.retried:
                self.retried = True
                return "BUSY", 0
            self.retried = False
            self.pending, self.owned = self.owned, None
            self.progress = iter((1, 1, 3, 3, 7))
            self.wait_start = self.clock
            return "DONE", 0
        if action == 4:
            assert self.pending == (seq, token)
            bits = next(self.progress)
            if bits == 3 and self.frame != self.draws[-1]:
                self.latch()
            if bits == 7:
                self.pending = None
                self.waits.append(self.clock - self.wait_start)
            return "VALUE", bits
        assert action == 5 and token == seq == 0 and self.pending is self.owned is None
        return "DONE", 0


def test_payload():
    assert payload(0x1234, 3, 87, 101, 600).hex() == "010b3412010003005700650058020000"


def test_matched_presentation():
    expected = list(poses())
    for direct in (False, True):
        display = Display()
        observations = play(display, direct)
        assert display.draws == [frame for frame, _ in display.latches] == expected
        assert display.frame == (600, 0)
        gaps = [b - a for a, b in pairwise(display.inputs)]
        intervals = [b[1] - a[1] for a, b in pairwise(display.latches)]
        assert set(intervals) == ({16} if direct else {12})
        assert [row[3] for row in observations[1:]] == intervals
        assert max(gaps) == (3 if direct else 8)
        if direct:
            assert display.waits == [5] * 600


def test_acquire_busy_keeps_servicing_before_draw():
    class DelayedPage(Display):
        attempts = 0

        def request(self, data):
            if data[6] == 2 and not self.draws and self.attempts < 4:
                self.attempts += 1
                self.clock += 1
                self.last_tag += 1
                return "BUSY", 0
            return super().request(data)

    display = DelayedPage()
    play(display, True)
    assert display.attempts == 4
    assert display.inputs[:6] == list(range(6))
    assert len(display.draws) == len(display.latches) == 600


def test_binary_log_and_missed_observations():
    import struct
    import pytest
    from decode import decode

    for direct in (False, True):
        display = Display()
        rows = play(display, direct)
        data = bytearray(struct.pack("<II", 0xFFFFFFFE, 0xFFFFFFF0))
        for _, serial, timestamp, _ in rows:
            data.extend(struct.pack("<II", serial, timestamp))
            if direct:
                data.extend(struct.pack("<I", timestamp))
                data.extend(bytes((1, 0, 0, 5, 0, 0)))
        data.extend((3, 0, 0))
        assert decode(data, direct) == (rows, [(1, 5)] * 600 if direct else [], 3)
        data[8] ^= 1
        with pytest.raises(ValueError, match="nonconsecutive"):
            decode(data, direct)


def test_pixel_page_replay():
    import hashlib
    from fixture import SCENE
    import pytest

    frame_size = 320 * 240
    path = (
        SCENE.parents[5]
        / "WOLF-PERF-021/build/r01/candidate/host-results/frames600.bin"
    )
    if not path.exists():
        pytest.skip("retained PERF-021 host pixel corpus absent")
    frames = path.read_bytes()
    assert (
        hashlib.sha256(frames).hexdigest()
        == "8f6c99ac8ba1c67c5139df9544a6b11cfe5d7f047d5206e274c93dcaf2c66c20"
    )

    class PixelDisplay(Display):
        def __init__(self):
            super().__init__()
            self.pages = [bytearray(frame_size), bytearray(frame_size)]
            self.front = 0

        def draw_and_release(self, seq, angle):
            super().draw_and_release(seq, angle)
            page = self.owned[1] - 100 if self.owned else 1 - self.front
            assert page != self.front
            self.pages[page][:] = frames[(seq - 1) * frame_size : seq * frame_size]

        def latch(self):
            super().latch()
            self.front = self.pending[1] - 100 if self.pending else 1 - self.front
            seq = self.frame[0]
            assert (
                self.pages[self.front]
                == frames[(seq - 1) * frame_size : seq * frame_size]
            )

    for direct in (False, True):
        display = PixelDisplay()
        play(display, direct)
        assert display.pages[display.front] == frames[-frame_size:]


def test_delayed_stock_dma_and_wrong_submission_stamp():
    import pytest

    class LateStock(Display):
        delayed = False

        def request(self, data):
            reply = super().request(data)
            if data[6] == 8 and len(self.draws) == 1 and not self.delayed:
                self.delayed = True
                self.serial, self.time = 0xFFFFFFFE, 0xFFFFFFF0
                return "VALUE", 0xFFFE
            return reply

    class WrongStamp(Display):
        def request(self, data):
            status, value = super().request(data)
            return status, value ^ int(data[6] == 7)

    display = LateStock()
    assert len(play(display, False)) == 600 and display.delayed
    with pytest.raises(ValueError, match="times disagree"):
        play(WrongStamp(), True)

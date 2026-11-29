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
        play(display, direct)
        assert display.draws == [frame for frame, _ in display.latches] == expected
        assert display.frame == (600, 0)
        gaps = [b - a for a, b in pairwise(display.inputs)]
        intervals = [b[1] - a[1] for a, b in pairwise(display.latches)]
        assert set(intervals) == ({10} if direct else {8})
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

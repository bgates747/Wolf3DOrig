"""Headless correctness only. Wait for the DOS-style MOS marker after file close."""

from pathlib import Path
import os
import signal
import subprocess
import time

root = Path.cwd()
therm = next(
    p.parent / "temp1_input"
    for p in Path("/sys/class/hwmon").glob("hwmon*/name")
    if p.read_text().strip() == "k10temp"
)
assert not list((root / "sdcard/wolf3d").glob("EVENTS.BIN"))
t = time.monotonic()
with open("emulator.log", "w") as log:
    proc = subprocess.Popen(
        ["./flexe-agon-emulator"],
        env={**os.environ, "SDL_VIDEODRIVER": "dummy", "SDL_AUDIODRIVER": "dummy"},
        stdout=log,
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    try:
        wire = root / "last-run/mos-to-vdp.bin"
        while time.monotonic() - t < 320:
            assert (
                int(therm.read_text()) < 80000
                and Path("/sys/devices/system/cpu/cpufreq/boost").read_text().strip()
                == "0"
            )
            assert proc.poll() is None
            if wire.exists():
                data = wire.read_bytes()
                if b"WOLFEVENT FAIL" in data:
                    raise RuntimeError("guest failure")
                if b"WOLFEVENT PASS" in data:
                    break
            time.sleep(0.5)
        else:
            raise TimeoutError("no final marker")
    finally:
        if proc.poll() is None:
            os.killpg(proc.pid, signal.SIGTERM)
        try:
            proc.wait(5)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()

import sys, time, os, signal, subprocess, shutil, json
from pathlib import Path

root = Path.cwd()
label = sys.argv[1]
cycles = int(sys.argv[2]) if len(sys.argv) > 2 else 24000
assert cycles in (12000,24000)
out = root / label
out.mkdir()
os.chdir(out)
stock = Path.home() / "Agon/mystuff/Wolf3dOrig/orig/data"
shutil.copytree(stock, "data")
Path("stock.conf").write_text(
    f"[sdl]\noutput=surface\n[dosbox]\nmachine=svga_s3\n[cpu]\ncore=normal\ncycles=fixed {cycles}\n[mixer]\nnosound=true\n[autoexec]\nmount c "
    + str(out / "data")
    + "\nc:\nWOLF3D.EXE\n"
)
temp = next(
    f.parent / "temp1_input"
    for f in Path("/sys/class/hwmon").glob("hwmon*/name")
    if f.read_text().strip() == "k10temp"
)
start = time.monotonic()
proc = subprocess.Popen(
    [
        "xvfb-run",
        "-a",
        "-s",
        "-screen 0 1024x768x24",
        "env",
        "SDL_AUDIODRIVER=dummy",
        "python3",
        "../start.py",
    ],
    start_new_session=True,
    stdout=open("debug.log", "w"),
    stderr=subprocess.STDOUT,
)
try:
    while proc.poll() is None:
        if (
            int(temp.read_text()) >= 80000
            or Path("/sys/devices/system/cpu/cpufreq/boost").read_text().strip() != "0"
            or time.monotonic() - start > 220
        ):
            raise RuntimeError("temperature/boost/time bound")
        time.sleep(0.4)
    if proc.returncode or not Path("complete").exists():
        raise RuntimeError("no validated end")
finally:
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    proc.wait()

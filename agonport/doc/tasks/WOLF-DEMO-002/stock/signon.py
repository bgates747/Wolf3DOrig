from pathlib import Path
import os, subprocess, sys, time

directory = Path(sys.argv[1])
pid = int((directory / "guest.pid").read_text())
env = dict(os.environ)
for s in Path(f"/proc/{pid}/environ").read_bytes().split(b"\0"):
    if s.startswith((b"DISPLAY=", b"XAUTHORITY=")):
        k, v = s.decode().split("=", 1)
        env[k] = v
win = subprocess.check_output(
    ["xdotool", "search", "--onlyvisible", "--name", "DOSBox"], env=env, text=True
).splitlines()[-1]
subprocess.run(
    ["xdotool", "windowfocus", "--sync", win, "key", "--clearmodifiers", "space"],
    env=env,
    check=True,
)

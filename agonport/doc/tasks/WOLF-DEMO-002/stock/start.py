from pathlib import Path
import os, subprocess, sys, time, signal

p = subprocess.Popen(
    ["dosbox", "-conf", "stock.conf", "-noconsole"],
    stdout=open("dosbox.log", "w"),
    stderr=subprocess.STDOUT,
)
Path("guest.pid").write_text(str(p.pid))
signature = Path("../stock.img").read_bytes()[0xCC9C:0xCCC3]
for _ in range(250):
    if p.poll() is not None:
        raise SystemExit(p.returncode or 1)
    time.sleep(0.1)
    with open(f"/proc/{p.pid}/mem", "rb", buffering=0) as mem:
        for line in Path(f"/proc/{p.pid}/maps").read_text().splitlines():
            extent, perm, _, _, inode, *names = line.split()
            lo, hi = (int(x, 16) for x in extent.split("-"))
            if (
                perm[:2] != "rw"
                or inode != "0"
                or not 1024**2 < hi - lo < 128 * 1024**2
            ):
                continue
            try:
                mem.seek(lo)
                buf = mem.read(hi - lo)
            except OSError:
                continue
            at = buf.find(signature)
            if at < 0:
                continue
            base = lo + at - 0xCC9C
            mem.seek(base + 0xD929)
            if mem.read(9) != bytes.fromhex("a1 da 8b a3 6c ab eb 15 ff"):
                continue
            mem.seek(base)
            head = mem.read(4)
            if head[0] != 0xBA or head[3] != 0x2E:
                continue
            os.environ["WOLF_BASE"] = str(base)
            os.execlp(
                "gdb",
                "gdb",
                "-nx",
                "-q",
                "-batch",
                "-iex",
                "set debuginfod enabled off",
                "-p",
                str(p.pid),
                "-ex",
                "set confirm off",
                "-ex",
                "set pagination off",
                "-ex",
                "set print thread-events off",
                "-ex",
                "source ../observe.py",
                "-ex",
                "kill",
            )
p.terminate()
p.wait()
raise SystemExit("guest image not found")

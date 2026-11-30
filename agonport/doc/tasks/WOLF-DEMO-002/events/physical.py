"""Prepare one additive executable in the same directory as the accepted 67-file job."""

import hashlib
import json
import sys
from pathlib import Path

old, out = map(Path, sys.argv[1:])
previous = json.loads((old / "job.json").read_text())
job = previous["fixtures"][0]
items = {r["sd_path"]: r["source"] for r in job["inputs"]}
seen = {}
for path in sorted((old / "evidence/stage").glob("stage-file-*.receipt.json")):
    r = json.loads(path.read_text())
    if r["target"] == job["sd_program"]:
        continue
    spec = items[r["target"]]
    assert r["activated"] and r["result"]["error"] == 0 and r["result"]["phase"] == 4
    assert r["bytes"] == spec["bytes"] and r["source_sha256"] == spec["sha256"]
    assert hashlib.sha256(Path(spec["path"]).read_bytes()).hexdigest() == spec["sha256"]
    seen[r["target"]] = spec["sha256"]
assert len(seen) == len(items) == 66
game = (out / "wolf3d.bin").resolve()
data = game.read_bytes()
assert b"WEV2" in data and b"WOLFEVENT PASS" in data
root = job["cwd"]
guest = dict(path=str(game), bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
packet = dict(
    schema=3,
    namespace="wolf-demo002-events01",
    transfer="uart",
    firmware={},
    preserve=previous["preserve"],
    fixtures=[
        dict(
            id="events",
            cwd=root,
            sd_program=root + "/EVTRACE.BIN",
            agon=guest,
            address="040000",
            inputs=[],
            results=[root + "/EVENTS.BIN"],
            seconds=360,
            success="WOLFEVENT PASS",
            failure="WOLFEVENT FAIL",
        )
    ],
)
(out / "retained-assets.json").write_text(json.dumps(seen, indent=2))
(out / "job.json").write_text(json.dumps(packet, indent=2))
print(
    f"Upload one executable ({len(data)} bytes); reuse {len(seen)} uploads from the prior completed job."
)

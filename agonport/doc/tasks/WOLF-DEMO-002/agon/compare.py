"""Compare the captured Agon prefix with stock by control record and exact shared time."""
import gzip
import json
import struct
from pathlib import Path

here = Path(__file__).resolve().parent
stock = [json.loads(line) for line in gzip.decompress((here.parent/"results/stock-a.jsonl.gz").read_bytes()).splitlines()]
raw = (here/"poses.bin").read_bytes()
assert raw[:6] == b"WPD1\x00\x26" and len(raw) == 6 + 24*28
previous = stock[0]["before"]
record = phase = 0
for step, row in enumerate(struct.iter_unpack("<3sHBiiHiiHH",raw[6:]),1):
    controls, offset, cadence, *pose, requested = row
    ref = stock[record]
    assert controls.hex() == ref["controls"] and offset == ref["offset"] and phase == cadence
    assert pose[:3] == previous
    previous = pose[3:]
    phase += 70
    if phase >= 120:
        phase -= 120
        print(f"input {record+1:2} step {step:2} elapsed original tics {7*step}/3 "
              f"Agon {previous} stock {ref['after']} delta X {previous[0]-ref['after'][0]}")
        record += 1

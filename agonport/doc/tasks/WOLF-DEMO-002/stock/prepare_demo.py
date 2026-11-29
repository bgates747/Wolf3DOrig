"""From the repository root, extract the independent expected demo beside the observer."""

import hashlib
import re
from pathlib import Path

assembly = Path("src/asm/wolf3d/src/wolf3d_demo_assets.inc").read_text()
stream = assembly.split("\nw3d_demo_stream_0:\n")[1].split("\nw3d_demo_stream_0_end:")[
    0
]
data = bytes(int(value, 16) for value in re.findall(r"\b([0-9a-fA-F]+)h\b", stream))
assert (
    hashlib.sha256(data).hexdigest()
    == "d98f82c94e1729d588f7b65682cbe428f29a066209b1d7d5ef8144d30870f85f"
)
Path(__file__).with_name("demo0.bin").write_bytes(data)

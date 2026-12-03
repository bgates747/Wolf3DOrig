"""Check that the linked benchmark guest owns the expected packet and report bytes."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "src/asm/wolf3d/scripts"))
from build import verify_package_storage


def check(directory):
    image = directory / "wolf3d.bin"
    listing = image.with_suffix(".lst")
    storage = verify_package_storage(image, listing, 22461)
    data = image.read_bytes()
    listing_text = listing.read_text()

    def location(name):
        match = re.search(rf"^([0-9A-F]{{6}})[^\n]*\b{name}:", listing_text, re.M)
        if not match:
            raise ValueError(f"Missing linked label {name}")
        return int(match[1], 16)

    packets = {
        "nb_info": bytes.fromhex("17 00 d8 08 00 01 04 00 00 01 00 1d 00"),
        "nb_packet": bytes.fromhex("17 00 d8 10 00 01 0b 00 00 01 00") + bytes(10),
        "nb_report": b"NBP1" + b"\xff" * 20 + bytes(12),
        "nb_records": b"\xff" * (3000 * 17),
    }
    addresses = {name: location(name) for name in packets}
    for name, expected in packets.items():
        offset = addresses[name] - 0x40000
        if data[offset:offset+len(expected)] != expected:
            raise ValueError(f"Unexpected linked extent for {name}")
    if addresses["nb_records"] + len(packets["nb_records"]) != location("nb_snapshot"):
        raise ValueError("Unexpected presentation record storage boundary")
    return {"image": str(image), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
            "package_storage": storage, "labels": addresses}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("guest", type=Path)
    args = parser.parse_args()
    print(json.dumps(check(args.guest), indent=2))

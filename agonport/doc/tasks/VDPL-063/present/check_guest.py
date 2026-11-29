"""Check the linked application calls and presentation envelopes in one assembled arm."""

import hashlib
import re
from pathlib import Path


def inspect(folder: Path, direct: bool):
    listing = (folder / "wolf3d.lst").read_text()
    binary = (folder / "wolf3d.bin").read_bytes()

    def address(name):
        match = re.search(rf"^([0-9A-F]{{6}})[^\n]*\b{name}:", listing, re.M)
        if not match:
            raise ValueError(f"listing missing {name}")
        return int(match[1], 16)

    def linked(name, size):
        offset = address(name) - 0x40000
        return binary[offset : offset + size]

    assert linked("display_packet", 21) == bytes.fromhex(
        "1700d81000010b00000100"
    ) + bytes(10)
    assert linked("display_info", 13) == bytes.fromhex("1700d808000104000001001d00")
    start = address("wp_next")
    stop = address("wp_dump_code")
    calls = []
    for match in re.finditer(
        r"^([0-9A-F]{6}) (CD (?:[0-9A-F]{2} ){2}[0-9A-F]{2})\s+\d+\*?\s+call (\w+)\b",
        listing,
        re.M,
    ):
        pc, encoded, target = match.groups()
        pc = int(pc, 16)
        if start <= pc < stop:
            assert (
                binary[pc - 0x40000 : pc - 0x40000 + 4]
                == bytes.fromhex(encoded)
                == b"\xcd" + address(target).to_bytes(3, "little")
            )
            calls.append(target)
    expected = (
        [
            "display_acquire",
            "w3d_vdplet_send_run",
            "w3d_vdplet_wait_run",
            "display_submit",
            "display_next_snapshot",
            "display_timestamp",
            "display_close",
        ]
        if direct
        else [
            "w3d_vdplet_send_run",
            "w3d_vdplet_wait_run",
            "w3d_vdu_present",
            "w3d_audio_wait_for_vdp_ingress",
            "display_next_snapshot",
        ]
    )
    cursor = 0
    for target in expected:
        cursor = calls.index(target, cursor) + 1
    assert ("w3d_vdu_present" in calls) != direct
    return {
        "bytes": len(binary),
        "sha256": hashlib.sha256(binary).hexdigest(),
        "verified_calls": expected,
    }

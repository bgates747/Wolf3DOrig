"""Generate a private bench.inc from the frozen actual95 room source."""

import argparse
import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = (
    HERE.parents[1] / "WOLF-PERF-021/results/guests01/candidate/room/source/bench.inc"
)


def generate(direct):
    data = SOURCE.read_bytes()
    assert (
        hashlib.sha256(data).hexdigest()
        == "3477a40774d34af7a955ebe840eb3f9634b22cc065241ab4cee7dda193def6e1"
    )
    text = data.decode()

    def insert(old, new):
        nonlocal text
        assert text.count(old) == 1, old
        text = text.replace(old, new)

    insert(
        "    ; Empty 600-iteration",
        """    call display_discover
    ld hl,display_rows
    ld (display_output),hl
    ld hl,(wp_ticks)
    ld (display_last_input),hl
    ld (display_frame_begin),hl
    call display_snapshot
    ld hl,display_rows
    ld de,display_last_serial
    ld bc,4
    ldir
"""
        + ("    call display_open\n" if direct else "")
        + "    ; Empty 600-iteration",
    )
    insert("    ld de,wp_angles", "    ld de,display_angles")
    insert(
        "wp_next:\n",
        "wp_next:\n    ld hl,(wp_ticks)\n    ld (display_frame_begin),hl\n",
    )
    if direct:
        insert(
            "    ; Exact scripted pose",
            "    call display_acquire\n    ld hl,(wp_ticks)\n    ld de,(display_wait_start)\n    or a\n    sbc hl,de\n    ld (display_acquire_wait),hl\n    ; Exact scripted pose",
        )
    start = text.index("    call w3d_vdu_present\n    ; Ordered INFO")
    end = text.index("    ld ix,(wp_row_ptr)", start)
    text = (
        text[:start]
        + ("    call display_submit\n" if direct else text[start:end])
        + text[end:]
    )
    insert(
        "    ld (ix+21),hl",
        "    ld (ix+21),hl\n    call display_next_snapshot"
        + ("\n    call display_timestamp" if direct else ""),
    )
    insert(
        "    ; Presentation is outside",
        ("    call display_close\n" if direct else "")
        + """    ld hl,(display_max_gap)
    ld (display_rows_end),hl
    ld hl,display_filename
    ld ix,display_rows
    ld de,display_rows_end-display_rows+3
    call wp_write
    jp c,wp_failed
    ; Presentation is outside""",
    )
    return (
        text
        + "\n"
        + (HERE / "display.inc").read_text()
        + f"\ndisplay_rows: ds {8 + 600 * (18 if direct else 8)}\ndisplay_rows_end: dl 0\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arm", choices=["a", "b"])
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with args.output.open("x") as output:
        output.write(generate(args.arm == "b"))

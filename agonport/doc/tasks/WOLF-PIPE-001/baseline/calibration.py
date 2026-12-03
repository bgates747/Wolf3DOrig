"""Add independent clock boundaries to the original light-only C3 fixture."""

import argparse
import hashlib
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "VDPL-063"))
from prepare_batch_guests import replace, source_copy


def prepare(source, timer_source, destination):
    if hashlib.sha256((source / "wolf3d.bin").read_bytes()).hexdigest() != (
        "67f9b7e31ed67960e46f1f0c19f2f4d8f67de993928eda8b9c9d1c38b2581742"
    ):
        raise ValueError("Unexpected retained C3 guest")
    source_copy(source, destination)
    bench = destination / "weapon_bench.inc"
    timer = timer_source.read_text()
    timer = timer[timer.index("wp_prt_init:"):timer.index("wp_clock:")]
    timer = timer.replace("wp_", "rpd_").replace("jp nz,rpd_failed", "jp nz,rpd_timer_error")
    timer = timer.replace("    ld (rpd_owned),a\n    ret", "    ld (rpd_owned),a\n    or a\n    ret")
    replace(bench, "rp_light:\n    call w3d_vdu_present",
            "rp_light:\n    call rpd_prt_init\n    ret c\n    call w3d_vdu_present")
    replace(bench, """    call rp_begin
    ret c
    ld hl,RP_FLIP_COUNT""", """    call rp_begin
    jp c,rpd_abort
    ld hl,RP_FLIP_COUNT""")
    replace(bench, """    ld (rp_light_next),hl
@next:""", """    ld (rp_light_next),hl
    ld (rpd_mos_start),hl
    ld hl,(rpd_ticks)
    ld (rpd_ms_start),hl
    ld hl,rpd_rows
    ld (rpd_row),hl
@next:""")
    replace(bench, """    jp m,@wait
    call w3d_vdu_present
    ld hl,(rp_remaining)""", """    jp m,@wait
    call rpd_send
    ld hl,(rp_remaining)""")
    replace(bench, """    jr nz,@next
    jp rp_end""", """    jr nz,@next
    ld ix,(w3d_sysvars_pointer)
    ld hl,(ix+sysvar_time)
    ld (rpd_mos_end),hl
    ld hl,(rpd_ticks)
    ld (rpd_ms_end_send),hl
    call rp_end
    jp c,rpd_abort
    ld hl,(rpd_ticks)
    ld (rpd_ms_end_drain),hl
    ld hl,rpd_end-rp_raw
    ld (rp_raw_size),hl
    jp rpd_prt_stop""")
    replace(bench, "rp_raw: ds RP_TRACE_BYTES", """rp_raw: db "CAL1"
rpd_mos_start: dl 0
rpd_ms_start: dl 0
rpd_mos_end: dl 0
rpd_ms_end_send: dl 0
rpd_ms_end_drain: dl 0
rpd_rows: ds RP_FLIP_COUNT*9
rpd_end:

; Snapshot the guest clock and independent nominal-ms PRT around RST 18.
; Every timestamp is a local RAM store. The C3 bytes remain unchanged.
rpd_send:
    ld ix,(w3d_sysvars_pointer)
    ld hl,(ix+sysvar_time)
    ld ix,(rpd_row)
    ld (ix+0),hl
    ld hl,(rpd_ticks)
    ld (ix+3),hl
    call w3d_vdu_present
    ld ix,(rpd_row)
    ld hl,(rpd_ticks)
    ld (ix+6),hl
    lea hl,ix+9
    ld (rpd_row),hl
    ret

rpd_abort:
    call rpd_prt_stop
rpd_timer_error:
    jp rp_failed

rpd_old_ctl: db 0
rpd_old_iss: db 0
rpd_old_vector: dl 0
rpd_owned: db 0
rpd_restored: db 0
rpd_ticks: dl 0
rpd_row: dl 0
""" + timer)
    # The additional guest is intentionally admitted for only the light case.
    replace(bench, """    cp 3
    ret nc
    xor a""", """    cp 2
    ret nz
    xor a""")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for path in ("source", "timer_source", "destination"):
        parser.add_argument(path, type=Path)
    prepare(**vars(parser.parse_args()))

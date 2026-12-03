"""Adapt retained timing guests to the commissioned bench exit contract."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BUILD = ROOT / "agonport/build"


def replace(path, old, new):
    source = path.read_text()
    if source.count(old) != 1:
        raise ValueError(f"Expected one match in {path}: {old!r}")
    path.write_text(source.replace(old, new))


def source_copy(original, destination):
    destination.mkdir()
    for path in original.iterdir():
        if path.suffix in (".asm", ".inc"):
            shutil.copyfile(path, destination / path.name)


def freeze_config(source, filename):
    config = source / "wolf3d_config.inc"
    if '"wolf3d.cfg"' not in config.read_text():
        config = source / "wolf3d.asm"
    replace(config, '"wolf3d.cfg"', f'"{filename}"')
    replace(source / "wolf3d.asm", "    call w3d_config_save\n", "")
    replace(source / "wolf3d_vdplet_client.inc", '"wolf3d.vdpl"', '"BENCH.VDP"')


def prepare_present(arm, destination):
    source = BUILD / "present.4hyla9mG" / arm
    pins = json.loads((HERE / "present/guests.json").read_text())
    if hashlib.sha256((source / "wolf3d.bin").read_bytes()).hexdigest() != pins[arm]["sha256"]:
        raise ValueError(f"Retained arm {arm} changed")
    source_copy(source, destination)
    freeze_config(destination, "ROOM.CFG")
    main = destination / "wolf3d.asm"
    harness = destination / "bench.inc"
    level = destination / "wolf3d_level_loader.inc"
    for difficulty in ("baby", "easy", "medium", "hard"):
        replace(level, f'"level_00/state_{difficulty}.w3l"', f'"level_00/room_{difficulty}.w3l"')
    replace(
        main,
        "    call w3d_restore_original_screen_mode\n    ld hl,(w3d_exit_message_ptr)",
        """    call w3d_restore_original_screen_mode
    jr nc,@present_mode_restored
    xor a
    ld (wp_bench_done),a
@present_mode_restored:
    ld hl,(w3d_exit_message_ptr)""",
    )
    replace(
        main,
        "    call main\n    call wp_loading_save\n    call wpl3_save\n",
        """    call main
    ld a,2
    rst.lil 10h
    ld hl,wp_fail_msg
    ld a,(w3d_gameplay_result)
    cp W3D_GAMEPLAY_RESULT_FATAL
    jr z,@present_report
    ld a,(wp_bench_done)
    or a
    jr z,@present_report
    ld hl,wp_done_msg
@present_report:
    call printString
""",
    )
    replace(harness, "    ld hl,wp_before_name\n    call wp_dump_code\n", "")
    replace(
        harness,
        """    ld hl,wp_after_name
    call wp_dump_code
    ld hl,wp_stack_name
    ld de,256
    ld ix,0bfe00h
    call wp_write
    jp c,wp_failed
    ld hl,wp_done_msg
    call printString
""",
        "    ld a,1\n    ld (wp_bench_done),a\n",
    )
    replace(
        harness,
        """@report:
    ld a,(wp_restored)
    or a
    ld hl,wp_fail_msg
    jr z,@print
    ld hl,wp_fail_restored_msg
@print:
    call printString
@hold: jr @hold
""",
        """    ld a,(wp_restored)
    or a
    jr z,@unsafe
@report:
    ld sp,(wp_entry_sp)
    pop iy
    pop ix
    ret
@unsafe:
    ld a,2
    rst.lil 10h
    ld hl,wp_fail_msg
    call printString
@hold: jr @hold
wp_bench_done: db 0
""",
    )


def prepare_weapon(destination):
    original = BUILD / "demo-collision.rP7ocevM"
    guest = original / "packet/wolf.bin"
    if hashlib.sha256(guest.read_bytes()).hexdigest() != (
        "700e4a47a0c9a31ca86d9eef009fabb85580a40369261eb6892cbb9120ac7802"
    ):
        raise ValueError("Retained four-arm timing guest changed")
    source_copy(original / "packet/source", destination)
    freeze_config(destination, "WPFIX.CFG")
    replace(
        destination / "wolf3d_level_loader.inc",
        '"level_00/sprites.agnb"',
        '"level_00/crops.agnb"',
    )
    replace(
        destination / "wolf3d_vdplet_package.inc",
        "W3D_VDPLET_PACKAGE_STORAGE_BYTES: equ 21197",
        "W3D_VDPLET_PACKAGE_STORAGE_BYTES: equ 22461",
    )
    replace(
        destination / "weapon_bench.inc",
        """    ld de,21168
    or a
    sbc hl,de
    jr nz,@bad
@header:
""",
        """    ld de,21168
    or a
    sbc hl,de
    jr z,@header
    ld hl,(phys_module_bytes)
    ld de,21852
    or a
    sbc hl,de
    jr z,@header
    ld hl,(phys_module_bytes)
    ld de,22460
    or a
    sbc hl,de
    jr nz,@bad
@header:
""",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    for arm in "ab":
        prepare_present(arm, args.output / f"present-{arm}")
    prepare_weapon(args.output / "weapon")

"""Prepare baseline-only overlays on the current renderer and validated guest."""

import argparse
import hashlib
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path.insert(0, str(HERE.parents[1] / "VDPL-063"))
from prepare_batch_guests import replace, source_copy


def module_source(destination):
    production = ROOT / "agonport/vdplet/production"
    destination.mkdir()
    for path in production.iterdir():
        if path.is_file() and path.name.startswith(("wolf3d_", "original_")):
            shutil.copyfile(path, destination / path.name)
    shutil.copyfile(HERE / "record.inc", destination / "record.inc")
    module = destination / "wolf3d_module.cpp"
    replace(module, "static ModuleState g_module;", 'static ModuleState g_module;\n\n#include "record.inc"')
    replace(module, """    const uint32_t workspace_bytes = direct_rows
        ? static_cast<uint32_t>(W3P_DIRECT_WORKSPACE_BYTES)""",
            """    if (baseline_active && (!direct_rows || baseline_count >= kBaselineCapacity ||
                            baseline_core != baseline_prid()))
        return VDPL_E_LIMIT;
    const uint32_t workspace_bytes = direct_rows
        ? static_cast<uint32_t>(W3P_DIRECT_WORKSPACE_BYTES)""")
    replace(module, """            const RenderDetail rendered = render_world_direct(
                g_module.mirror, resources, target);""",
            """            const uint32_t draw_start = baseline_active ? baseline_ticks() : 0;
            const RenderDetail rendered = render_world_direct(
                g_module.mirror, resources, target);
            if (baseline_active) baseline_draw = baseline_ticks() - draw_start;""")
    replace(module, """    if (status == VDPL_OK) mark_mirror_presented(g_module.mirror);
    return status;
}""",
            """    if (status == VDPL_OK) {
        mark_mirror_presented(g_module.mirror);
        if (baseline_active) {
            if (baseline_core != baseline_prid()) return VDPL_E_LIMIT;
            baseline_samples[baseline_count++] = baseline_draw;
        }
    }
    return status;
}""")
    replace(module, """    if (request->operation == VDPL_INIT) {
        clear_module();""", """    if (request->operation == VDPL_INIT) {
        baseline_active = false;
        clear_module();""")
    replace(module, """    switch (request->entry_id) {
    case W3P_ENTRY_CONFIG:""",
            """    switch (request->entry_id) {
    case 100:
        baseline_count = 0;
        baseline_core = baseline_prid();
        baseline_active = true;
        return VDPL_OK;
    case 101:
        return baseline_export(host);
    case W3P_ENTRY_CONFIG:""")


def guest_source(original, destination, package):
    original_guest = original / "wolf3d.bin"
    if hashlib.sha256(original_guest.read_bytes()).hexdigest() != (
        "d70e47961a8dee4914a59271fd4cc6862a2cfbab2d1411b619f6cafb71948db1"
    ):
        raise ValueError("Wrong retained guest")
    source_copy(original, destination)
    retained = (original / "weapon_bench.inc").read_text()
    readable = retained[retained.index("phys_read_file:"):retained.index("; Header zero")]
    readable = readable.replace("ld hl,(phys_module_bytes)\n    ld de,21196", f"ld hl,(phys_module_bytes)\n    ld de,{package.stat().st_size}")
    start = readable.index("    jr z,@header")
    stop = readable.index("@header:\n", start)
    readable = readable[:start] + "    jr nz,@bad\n" + readable[stop:]
    readable = readable.replace('phys_tag','rp_tag')
    (destination / "weapon_bench.inc").write_text((HERE / "bench.inc").read_text() + "\n" + readable)

    backend = destination / "wolf3d_backend.inc"
    replace(backend, "W3D_PROFILE: equ 1", "W3D_PROFILE: equ 0")
    storage = destination / "wolf3d_vdplet_package.inc"
    size = max(package.stat().st_size, 4096)
    replace(storage, "W3D_VDPLET_PACKAGE_STORAGE_BYTES: equ 22461",
            f"W3D_VDPLET_PACKAGE_STORAGE_BYTES: equ {size}")

    main = destination / "wolf3d.asm"
    replace(main, "ld (phys_done),a", "ld (rp_saved),a")
    replace(main, '    include "wolf3d_profile.inc"\n    include "weapon_bench.inc"\n    .endif',
            '    include "wolf3d_profile.inc"\n    .endif\n    include "weapon_bench.inc"')
    replace(main, """    W3D_STARTUP_TRACE 06ch
    .endif
    call w3d_music_start_current_floor""", """    W3D_STARTUP_TRACE 06ch
    .endif
    ld a,(rp_tag+19)
    cp 2
    jr nz,@normal_fixture
    call rp_light
    jp c,w3d_gameplay_fatal_shutdown
    jp w3d_gameplay_demo_done_shutdown
@normal_fixture:
    call w3d_music_start_current_floor""")
    replace(main, """@ordinary_render:
    ld a,1
    ld (w3d_player_dirty),a""", """@ordinary_render:
    call rp_maybe_begin
    jp c,w3d_gameplay_fatal_shutdown
    ld a,1
    ld (w3d_player_dirty),a""")
    replace(main, """    ld (w3d_gameplay_result),a
    W3D_PROFILE_CALL w3d_profile_game_close""", """    ld (w3d_gameplay_result),a
    call rp_game_end
    W3D_PROFILE_CALL w3d_profile_game_close""")

    motion = destination / "wolf3d_motion.inc"
    replace(motion, """; Attract playback may cross a solid wall or valid door slab. Leave the
; map intact so recorded Use presses still operate doors and pushwalls.
@wall_or_door:
    ld a,(w3d_demo_active)
    or a
    ret
""", """@wall_or_door:
    jr @blocked
""")
    if "W3D_SIMULATION_STEP_TICKS:      equ 4" not in motion.read_text():
        raise ValueError("Guest no longer runs at one step per four MOS ticks")

    demo = destination / "wolf3d_demo.inc"
    replace(demo, """@store:
    ld (w3d_demo_cadence),a
    ret

w3d_demo_active:""", """@store:
    ld (w3d_demo_cadence),a
    ld hl,(phys_steps)
    ld de,RP_END_STEPS
    or a
    sbc hl,de
    ret nz
    ld a,1
    ld (w3d_demo_finished),a
    ret

w3d_demo_active:""")
    render = destination / "wolf3d_render_async.inc"
    replace(render, "w3d_publish_render_completion:\n    di",
            "w3d_publish_render_completion:\n    call rp_draw_done\n    di")
    replace(render, "w3d_vdu_present:\n    ld hl,@command",
            "w3d_vdu_present:\n    call rp_flip\n    ld hl,@command")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--donor", type=Path)
    parser.add_argument("--package", type=Path)
    args = parser.parse_args()
    if (args.donor is None) != (args.package is None):
        parser.error("--donor and --package are needed together")
    if args.donor:
        guest_source(args.donor, args.output, args.package)
    else:
        module_source(args.output)


if __name__ == "__main__":
    main()

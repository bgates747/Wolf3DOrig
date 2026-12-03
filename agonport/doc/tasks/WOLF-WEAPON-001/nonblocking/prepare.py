"""Create the shared full-game guest source without editing production assembly."""

import argparse
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "VDPL-063"))
from prepare_batch_guests import replace, source_copy


def prepare(original, destination):
    source_copy(original, destination)
    shutil.copyfile(HERE / "fullgame_present.inc", destination / "fullgame_present.inc")

    main = destination / "wolf3d.asm"
    replace(main, '    include "weapon_bench.inc"\n',
            '    include "weapon_bench.inc"\n    include "fullgame_present.inc"\n')
    replace(main, """    W3D_PROFILE_CALL w3d_profile_input_begin
    call w3d_poll_keys""", """    W3D_PROFILE_CALL w3d_profile_input_begin
    call nb_input_sample
    call w3d_poll_keys""")
    replace(main, """@ordinary_render:
    ld a,1
    ld (w3d_player_dirty),a
    call w3d_death_prepare_next_render
    call w3d_submit_dirty_world_render""", """@ordinary_render:
    ld a,1
    ld (w3d_player_dirty),a
    call w3d_death_prepare_next_render
    ld a,(w3d_next_render_purpose)
    or a
    jr nz,@legacy_render
    call nb_prepare_frame
    jp c,mainloop
    jr @submit_render
@legacy_render:
    call nb_end_streak
    jp c,w3d_gameplay_fatal_shutdown
@submit_render:
    call w3d_submit_dirty_world_render""")
    replace(main, """@classify_completion:
    call w3d_level_completion_is_victory""", """@classify_completion:
    call nb_end_streak
    jp c,w3d_gameplay_fatal_shutdown
    call w3d_level_completion_is_victory""")
    replace(main, "w3d_gameplay_pause:\n",
            "w3d_gameplay_pause:\n    call nb_end_streak\n    jp c,w3d_gameplay_fatal_shutdown\n")
    replace(main, """    ld (w3d_gameplay_result),a
    W3D_PROFILE_CALL w3d_profile_game_close""", """    ld (w3d_gameplay_result),a
    call nb_end_streak
    jr nc,@close_profile
    ld a,W3D_GAMEPLAY_RESULT_FATAL
    ld (w3d_gameplay_result),a
@close_profile:
    W3D_PROFILE_CALL w3d_profile_game_close""")
    # Choose the already-supported direct SFX transport in all arms. A
    # buffered command is a conflicting legacy VDU operation while pending.
    replace(main, "    call w3d_audio_install_available_command_buffers\n", """
    call w3d_audio_install_available_command_buffers
    ld a,W3D_AUDIO_TRANSPORT_DIRECT
    call w3d_audio_select_transport
""")
    replace(main, """    W3D_STARTUP_TRACE 06ch
    .endif
    call w3d_music_start_current_floor""", """    W3D_STARTUP_TRACE 06ch
    call nb_discover
    jp c,w3d_gameplay_fatal_shutdown
    .endif
    call w3d_music_start_current_floor""")

    replace(destination / "wolf3d_death.inc", "w3d_death_foreground_update:\n",
            "w3d_death_foreground_update:\n    call nb_pump\n")
    backend = destination / "wolf3d_vdplet_backend.inc"
    replace(backend, """w3d_vdplet_submit_level_reset:
    call w3d_vdplet_reset_module""", """w3d_vdplet_submit_level_reset:
    call nb_end_streak
    ret c
    call w3d_vdplet_reset_module""")
    replace(backend, """@failed:
    ld a,(w3d_vdplet_status)
    cp W3D_VDPLET_STATUS_RUNTIME""", """@failed:
    ld a,(nb_frame)
    or a
    jp nz,nb_fail
    ld a,(w3d_vdplet_status)
    cp W3D_VDPLET_STATUS_RUNTIME""")

    render = destination / "wolf3d_render_async.inc"
    replace(render, """w3d_publish_render_completion:
    di""", """w3d_publish_render_completion:
    ld a,(nb_frame)
    or a
    jp nz,nb_present_frame
    jp nb_publish_legacy
nb_publish_finished:
    call nb_release_render_owner
    jr nb_emit_render_event
nb_publish_legacy:
    call nb_release_render_owner
    W3D_PROFILE_CALL w3d_profile_before_present
    call w3d_vdu_present
    jr nb_emit_render_event
nb_release_render_owner:
    di""")
    replace(render, """nb_release_render_owner:
    di
    xor a
    ld (w3d_render_in_flight),a
    ld (w3d_async_owner),a
    ei
; Mode 8+128 is double buffered: present exactly once, only after the VDP has
; completed the hidden surface associated with this validated sequence.
    W3D_PROFILE_CALL w3d_profile_before_present
    call w3d_vdu_present
    W3D_PROFILE_CALL w3d_profile_after_present""", """nb_release_render_owner:
    di
    xor a
    ld (w3d_render_in_flight),a
    ld (w3d_async_owner),a
    ei
    ret
nb_emit_render_event:
    W3D_PROFILE_CALL w3d_profile_after_present""")

    profile = destination / "wolf3d_profile.inc"
    replace(profile, """    ld ix,(wp_current)
    ld hl,(wp_ticks)
    ld (ix+9),hl
    set 2,(ix+42)""", """    ld ix,(wp_current)
    bit 2,(ix+42)                  ; keep native DONE across tagged display replies
    ret nz
    ld hl,(wp_ticks)
    ld (ix+9),hl
    set 2,(ix+42)""")

    report = destination / "weapon_bench.inc"
    replace(report, """    ret nz
    xor a
    ld (w3d_demo_next_index),a""", """    ret nz
    ld a,(phys_tag+19)
    and 0fch
    cp 010h
    ret nz
    xor a
    ld (w3d_demo_next_index),a""")
    replace(report, """    ld hl,phys_seal_name
    ld c,fa_write|fa_create_always""", """    call nb_write_report
    jp c,@failure
    ld hl,phys_seal_name
    ld c,fa_write|fa_create_always""")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("original", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    prepare(args.original, args.destination)

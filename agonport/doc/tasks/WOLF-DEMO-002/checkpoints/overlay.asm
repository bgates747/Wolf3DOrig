    assume adl=1
    include "symbols.inc"
    org trace_origin
; Test mode 0 = four-tic movement only, 1 = add sparse stock corrections.
cp_mode: db 0
cp_new:
    call w3d_demo_begin_session
    ld hl,0
    ld (cp_index),hl
    ld (cp_fired),hl
    ld hl,reference
    ld (cp_ref),hl
    ret

; Other demos use their original paths.
cp_prepare:
    ld a,(w3d_demo_selected_index)
    or a
    jp nz,w3d_demo_prepare_motion_step
    ld a,(w3d_demo_cadence)
    cp 70
    jr nc,cp_clear_motion
    ld hl,(cp_ref)
    ld b,(hl)
    ld a,(cp_mode)
    and b
    jr z,cp_no_snap
    inc hl
    call cp_apply_pose
cp_no_snap:
    jp cp_timed_prepare
cp_clear_motion:
    xor a
    ld hl,0
    ld (w3d_demo_forward_distance),a
    ld (w3d_demo_forward_distance+1),a
    ld (w3d_demo_strafe_distance),a
    ld (w3d_demo_strafe_distance+1),a
    ld (w3d_player_thrustspeed),a
    ld (w3d_player_thrustspeed+1),a
    ret
cp_turn:
    ld a,(w3d_demo_selected_index)
    or a
    jp nz,w3d_demo_apply_turn_step
    ld a,(w3d_demo_cadence)
    cp 70
    ret nc
    jp cp_timed_turn

cp_apply_pose:
    ld de,w3d_player_pose
    ld bc,10
    ldir
    ld a,1
    ld (w3d_player_dirty),a
    ld (w3d_world_dirty),a
    jp w3d_refresh_player_area

; Stock T_Attack resolves an actual shot after movement. The following
; row's before-pose is the current row's after-pose (validated at generation).
cp_aim:
    ld a,(w3d_demo_active)
    or a
    jp z,w3d_player_select_attack_target
    ld a,(w3d_demo_selected_index)
    or a
    jp nz,w3d_player_select_attack_target
    ld hl,(cp_fired)
    inc hl
    ld (cp_fired),hl
    ld a,(cp_mode)
    or a
    jr z,cp_aim_done
    ld hl,(cp_ref)
    ld de,12
    add hl,de
    call cp_apply_pose
cp_aim_done:
    jp w3d_player_select_attack_target

cp_advance:
    ld a,(w3d_demo_active)
    or a
    ret z
    ld a,(w3d_demo_selected_index)
    or a
    jp nz,w3d_demo_advance_step
    call w3d_demo_advance_step
    ld a,(w3d_demo_cadence)
    cp 70
    ret nc
    ld hl,(cp_ref)
    ld de,11
    add hl,de
    ld (cp_ref),hl
    ld hl,(cp_index)
    inc hl
    ld (cp_index),hl
    ld de,1055
    or a
    sbc hl,de
    ret nz
    ld a,1
    ld (w3d_demo_finished),a
    ret
cp_ref: dl reference
cp_index: dl 0
cp_fired: dl 0
; The real multiplier accepts signed operands. A four-tic distance can
; exceed 32767. Correct the high product word by the signed component.
cp_product:
    bit 7,d
    jp z,w3d_smul16x16_32
    push hl
    call w3d_smul16x16_32
    pop bc
    add.s hl,bc
    ret
    include "timed.inc"

; Offline entry uses the regular game binary and the same overlay as the visual build.
cp_entry:
    push ix
    push iy
    xor a
    ld (w3d_demo_next_index),a
    ld (w3d_audio_sfx_enabled),a
    ld (w3d_music_enabled),a
    call w3d_demo_prepare_next
    ld a,(w3d_requested_difficulty)
    ld b,a
    ld a,(w3d_demo_level)
    call w3d_load_level_package
    ld (cp_status),a
    or a
    jp nz,cp_save
    call w3d_initialize_motion_state
    call w3d_initialize_death_state
    call cp_new
    ld hl,cp_rows
    ld (cp_out),hl
cp_loop:
    ld hl,(cp_index)
    ld (cp_old),hl
    call w3d_simulate_player_step
    ld hl,(cp_index)
    ld de,(cp_old)
    or a
    sbc hl,de
    jr z,cp_check_end
    ld de,(cp_out)
    ld hl,w3d_player_pose
    ld bc,10
    ldir
    ld hl,w3d_player_kill_count
    ldi
    ld hl,w3d_player_secret_count
    ldi
    ld hl,w3d_player_health
    ldi
    ld hl,cp_fired
    ldi
    ld (cp_out),de
cp_check_end:
    ld a,(w3d_player_dead)
    or a
    jr nz,cp_save
    ld a,(w3d_demo_finished)
    or a
    jr z,cp_loop
cp_save:
    ld hl,(cp_index)
    ld (cp_count),hl
    ld a,(w3d_player_dead)
    ld (cp_dead),a
    ld hl,cp_name
    ld c,10
    ld a,0ah
    rst.lil 08h
    ld c,a
    push bc
    ld hl,cp_result
    ld de,cp_end-cp_result
    ld a,01bh
    rst.lil 08h
    pop bc
    ld a,00bh
    rst.lil 08h
    pop iy
    pop ix
    ld hl,0
    ret
cp_out: dl cp_rows
cp_old: dl 0
cp_name: db "poses.bin",0
cp_result: db "CP01"
cp_status: db 255
cp_count: dl 0
cp_dead: db 0
cp_rows: ds 1055*14
cp_end:
reference:
    include "reference.inc"

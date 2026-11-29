; Linked after the accepted DOS-style MOS executable. Enter with a single JP.
    assume adl=1
    include "symbols.inc"
    org trace_origin
entry:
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
    ld (status),a
    or a
    jr nz,save
    call w3d_initialize_motion_state
    call w3d_initialize_death_state
    call w3d_demo_begin_session
    ld a,(w3d_actor_count)
    ld (actors),a
    ld de,rows
    ld b,24
step:
    push bc
    ld hl,(w3d_demo_cursor)
    push hl
    ld bc,3
    ldir
    pop hl
    push de
    ld de,w3d_demo_stream_0
    or a
    sbc hl,de
    pop de
    ld a,l
    ld (de),a
    inc de
    ld a,h
    ld (de),a
    inc de
    ld hl,w3d_demo_cadence
    ldi
    ld hl,w3d_player_pose
    ld bc,10
    ldir
    push de
    call w3d_simulate_player_step
    pop de
    ld hl,w3d_player_pose
    ld bc,10
    ldir
    ld hl,w3d_demo_forward_distance
    ld bc,2
    ldir
    pop bc
    djnz step
save:
    ld hl,name
    ld c,10
    ld a,0ah
    rst.lil 08h
    ld c,a
    push bc
    ld hl,result
    ld de,result_end-result
    ld a,01bh
    rst.lil 08h
    pop bc
    ld a,00bh
    rst.lil 08h
    pop iy
    pop ix
    ld hl,0
    ret
name: db "poses.bin",0
result: db "WPD1"
status: db 255
actors: db 0
rows: ds 24*28
result_end:

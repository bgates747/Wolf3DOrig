; WOLFRUN.ID contains 16 nonce bytes, a u24 package size and an arm byte.
; Arms 0 and 1 run E1L1 with ordinary collisions. Arm 2 is a light page-flip
; calibration at nominal 60 Hz, with no world draw.
RP_WARM_STEPS: equ 60
RP_END_STEPS: equ 420
RP_FLIP_COUNT: equ 600
RP_TRACE_BUFFER: equ 0f000h
RP_TRACE_BYTES: equ 4112

w3d_weapon_bench_demo:
    ld hl,rp_tag_name
    ld de,rp_tag
    ld bc,21
    call phys_read_file
    ret c
    ld de,20
    or a
    sbc hl,de
    ret nz
    ld a,(rp_tag+19)
    cp 3
    ret nc
    xor a
    ld (w3d_demo_next_index),a
    call w3d_demo_prepare_next
    call w3d_run_gameplay_session
    cp W3D_GAMEPLAY_RESULT_DEMO_DONE
    ret nz
    ld a,(rp_state)
    cp 2
    ret nz
    ld a,1
    ld (rp_saved),a
    ret

; Trigger once, before ordinary render admission after warm-up.
rp_maybe_begin:
    ld a,(rp_state)
    or a
    ret nz
    ld hl,(phys_steps)
    ld de,RP_WARM_STEPS
    or a
    sbc hl,de
    jr nc,rp_begin
    or a
    ret

rp_begin:
    call rp_discover
    ret c
    ld a,(rp_tag+19)
    cp 1
    jr nz,@drain
    ld bc,100
    call rp_run_entry
    ret c
@drain:
    call rp_drain
    ret c
    ld de,rp_start_latch
    call rp_snapshot
    ret c
    ld hl,(phys_steps)
    ld (rp_first_step),hl
    ld a,1
    ld (rp_state),a
    or a
    ret

; Called after native DONE, independent of the C3 counter below.
rp_draw_done:
    ld a,(rp_state)
    cp 1
    ret nz
    ld hl,(rp_draws)
    inc hl
    ld (rp_draws),hl
    ld a,(w3d_render_in_flight_purpose)
    or a
    ret z
    ld hl,(rp_special)
    inc hl
    ld (rp_special),hl
    ret

; Used by the existing ordinary C3 entry. Preserve its caller's registers.
rp_flip:
    push af
    push hl
    ld a,(rp_state)
    cp 1
    jr nz,@done
    ld hl,(rp_flips)
    inc hl
    ld (rp_flips),hl
@done:
    pop hl
    pop af
    ret

; Called at demo shutdown after the final native reply/C3, before mode or
; module teardown. Endpoint readout and all file I/O are outside the window.
rp_game_end:
    ld a,(rp_state)
    cp 1
    ret nz
    ld a,(w3d_gameplay_result)
    cp W3D_GAMEPLAY_RESULT_DEMO_DONE
    jp nz,rp_failed
    ld hl,(phys_steps)
    ld de,RP_END_STEPS
    or a
    sbc hl,de
    jp nz,rp_failed
    ld hl,w3d_player_pose
    ld de,rp_pose
    ld bc,8
    ldir
    call w3d_load_player_angle
    ld a,l
    ld (rp_pose+8),a
    ld a,h
    ld (rp_pose+9),a
    ld hl,w3d_player_kill_count
    ld de,rp_pose+10
    ld bc,2
    ldir
    jp rp_end

rp_end:
    xor a
    ld (rp_state),a
    call rp_drain
    jp c,rp_failed
    ld de,rp_end_latch
    call rp_snapshot
    jp c,rp_failed
    ld hl,(phys_steps)
    ld (rp_last_step),hl
    ld a,(rp_tag+19)
    cp 1
    jr nz,@complete
    call rp_collect
    jp c,rp_failed
@complete:
    ld a,2
    ld (rp_state),a
    or a
    ret

rp_failed:
    ld a,3
    ld (rp_state),a
    scf
    ret

; Known light workload. Use absolute 120 Hz guest deadlines and one C3
; every other tick. Unbounded catch-up would intentionally queue many flips.
rp_light:
    call w3d_vdu_present
    call w3d_vdu_present
    call rp_begin
    ret c
    ld hl,RP_FLIP_COUNT
    ld (rp_remaining),hl
    ld hl,(w3d_sysvars_pointer)
    push hl
    pop ix
    ld hl,(ix+sysvar_time)
    ld (rp_light_next),hl
@next:
    ld hl,(rp_light_next)
    inc hl
    inc hl
    ld (rp_light_next),hl
@wait:
    ld ix,(w3d_sysvars_pointer)
    ld hl,(ix+sysvar_time)
    ld de,(rp_light_next)
    or a
    sbc hl,de
    jp m,@wait
    call w3d_vdu_present
    ld hl,(rp_remaining)
    dec hl
    ld (rp_remaining),hl
    ld a,h
    or l
    jr nz,@next
    jp rp_end

; Order a mode-info reply after C3, then give the final row-zero DMA
; observation time to land. The timestamp readout reports the edge itself.
rp_drain:
    call w3d_audio_wait_for_vdp_ingress
    ret c
    ld ix,(w3d_sysvars_pointer)
    ld de,(ix+sysvar_time)
@wait:
    ld hl,(ix+sysvar_time)
    or a
    sbc hl,de
    ld a,l
    cp 5
    jr c,@wait
    or a
    ret

rp_discover:
    ld a,W3D_VDPL_REPLY_VALUE
    ld hl,rp_info_tag
    call w3d_vdplet_arm_request
    ret c
    ld hl,rp_info
    ld bc,rp_info_end-rp_info
    rst.lil 18h
    call w3d_vdplet_wait_reply
    ret c
    dec hl
    ld a,h
    or l
    ret z
    scf
    ret
rp_info: db 23,0,0d8h
    dw 8
    db 1,W3D_VDPL_OP_INFO
rp_info_tag: dw 0
    db 1,0
    dw 29
rp_info_end:

; DE points to one eight-byte little-endian display serial/time pair.
rp_snapshot:
    ld (rp_word_ptr),de
    ld a,8
@word:
    ld (rp_action),a
    ld a,W3D_VDPL_REPLY_VALUE
    ld hl,rp_snapshot_tag
    call w3d_vdplet_arm_request
    ret c
    ld hl,rp_packet
    ld bc,rp_packet_end-rp_packet
    rst.lil 18h
    call w3d_vdplet_wait_reply
    ret c
    ld de,(rp_word_ptr)
    ld a,l
    ld (de),a
    inc de
    ld a,h
    ld (de),a
    inc de
    ld (rp_word_ptr),de
    ld a,(rp_action)
    inc a
    cp 12
    jr nz,@word
    ret
rp_packet: db 23,0,0d8h
    dw 16
    db 1,11
rp_snapshot_tag: dw 0
    db 1,0
rp_action: dw 0,0,0,0,0
rp_packet_end:

rp_run_entry:
    ld de,W3D_VDPLET_ARGUMENT_BUFFER
    call w3d_vdplet_send_run
    ret c
    jp w3d_vdplet_wait_run

rp_collect:
    ld hl,rp_create
    ld bc,rp_create_end-rp_create
    rst.lil 18h
    ld bc,101
    call rp_run_entry
    ret c
    ld hl,0
    ld (rp_offset),hl
    ld hl,rp_raw
    ld (rp_word_ptr),hl
    ld hl,16
    call rp_read
    ret c
    ld hl,(rp_raw+4)
    ld de,(rp_draws)
    or a
    sbc hl,de
    jr nz,@invalid
    ld hl,(rp_draws)
    ld de,1025
    or a
    sbc hl,de
    jr nc,@invalid
    add hl,de
    ld a,h
    or l
    jr z,@invalid
    add hl,hl
    add hl,hl
    push hl
    ld de,16
    add hl,de
    ld (rp_raw_size),hl
    pop hl
    call rp_read
    ret c
    ld hl,rp_clear
    ld bc,rp_clear_end-rp_clear
    rst.lil 18h
    jp w3d_audio_wait_for_vdp_ingress
@invalid:
    scf
    ret
rp_create:
    db 23,0,0a0h
    dw RP_TRACE_BUFFER
    db 2
    db 23,0,0a0h
    dw RP_TRACE_BUFFER
    db 3
    dw RP_TRACE_BYTES
rp_create_end:
rp_clear:
    db 23,0,0a0h
    dw RP_TRACE_BUFFER
    db 2
rp_clear_end:

; HL even nonzero byte length. READ16 is performed only after final drain.
rp_read:
    ld (rp_read_left),hl
@word:
    ld hl,(rp_offset)
    ld (rp_read_offset),hl
    ld hl,(w3d_vdplet_handle)
    ld (rp_read_handle),hl
    ld a,RP_TRACE_BUFFER & 0ffh
    ld (rp_read_buffer),a
    ld a,W3D_VDPL_REPLY_VALUE
    ld hl,rp_read_tag
    call w3d_vdplet_arm_request
    ret c
    ld hl,rp_read_packet
    ld bc,rp_read_packet_end-rp_read_packet
    rst.lil 18h
    call w3d_vdplet_wait_reply
    ret c
    ld de,(rp_word_ptr)
    ld a,l
    ld (de),a
    inc de
    ld a,h
    ld (de),a
    inc de
    ld (rp_word_ptr),de
    ld hl,(rp_offset)
    inc hl
    inc hl
    ld (rp_offset),hl
    ld hl,(rp_read_left)
    dec hl
    dec hl
    ld (rp_read_left),hl
    ld a,h
    or l
    jr nz,@word
    ret
rp_read_packet: db 23,0,0d8h
    dw 12
    db 1,5
rp_read_tag: dw 0
rp_read_handle: dw 0
rp_read_buffer: dw RP_TRACE_BUFFER
rp_read_offset: db 0,0,0,0
rp_read_packet_end:

w3d_weapon_bench_report:
    ld a,2
    rst.lil 10h
    ld a,(rp_saved)
    or a
    jp z,@failed
    ld hl,rp_tag
    ld de,rp_report_tag
    ld bc,20
    ldir
    ld hl,rp_output_name
    ld c,fa_write|fa_create_always
    MOSCALL mos_fopen
    or a
    jr z,@failed
    ld (phys_handle),a
    ld hl,(rp_raw_size)
    ld de,rp_raw-rp_report
    add hl,de
    ld (rp_write_size),hl
    ex de,hl
    ld hl,rp_report
    ld c,a
    MOSCALL mos_fwrite
    push de
    ld a,(phys_handle)
    ld c,a
    MOSCALL mos_fclose
    pop hl
    ld de,(rp_write_size)
    or a
    sbc hl,de
    jr nz,@failed
    ld hl,rp_pass
    jp printString
@failed:
    ld hl,rp_fail
    jp printString

rp_tag_name: asciz "WOLFRUN.ID"
rp_output_name: asciz "BASELINE.BIN"
rp_pass: db 13,10,"WOLFBASE PASS",13,10,0
rp_fail: db 13,10,"WOLFBASE FAIL",13,10,0
rp_state: db 0
rp_saved: db 0
rp_tag: ds 21
rp_offset: dl 0
rp_word_ptr: dl 0
rp_read_left: dl 0
rp_write_size: dl 0
rp_remaining: dl 0
rp_light_next: dl 0
phys_steps: dl 0
phys_handle: db 0
phys_module_bytes: dl 0

rp_report: db "RBP1"
rp_report_tag: ds 20
rp_start_latch: ds 8
rp_end_latch: ds 8
rp_first_step: dl 0
rp_last_step: dl 0
rp_draws: dl 0
rp_special: dl 0
rp_flips: dl 0
rp_raw_size: dl 0
rp_pose: ds 12
rp_raw: ds RP_TRACE_BYTES

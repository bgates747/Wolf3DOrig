; Test-only guest. Both arms execute this same image.
w3d_weapon_bench_demo:
    ld hl,phys_tag_name
    ld de,phys_tag
    ld bc,21                         ; 20 expected bytes plus overflow detector
    call phys_read_file
    ret c
    ld de,20
    or a
    sbc hl,de
    ret nz
    xor a
    ld (w3d_demo_next_index),a
    call w3d_demo_prepare_next
    call w3d_run_gameplay_session
    cp W3D_GAMEPLAY_RESULT_DEMO_DONE
    ret nz
    ld a,(w3d_demo_aborted)
    or a
    ret nz
    ld hl,(w3d_demo_cursor)
    ld de,w3d_demo_stream_0_end
    or a
    sbc hl,de
    ret nz
    ld hl,(phys_steps)
    ld de,1975
    or a
    sbc hl,de
    ret nz
    ld hl,w3d_player_pose
    ld de,phys_pose
    ld bc,8
    ldir
    call w3d_load_player_angle
    ld a,l
    ld (phys_pose+8),a
    ld a,h
    ld (phys_pose+9),a
    ld hl,w3d_player_kill_count
    ld de,phys_kills
    ld bc,2
    ldir
    ld a,1
    ld (phys_done),a
    ret

; HL filename, DE writable destination, BC capacity. Return the MOS read
; count in HL across close. Preserve IX/IY as in the original package path.
phys_read_file:
    push ix
    push iy
    push de
    push bc
    ld c,fa_read
    MOSCALL mos_fopen
    pop de
    pop hl
    or a
    jr z,@error
    ld (phys_handle),a
    ld c,a
    MOSCALL mos_fread
    push de
    ld a,(phys_handle)
    ld c,a
    MOSCALL mos_fclose
    pop hl
    or a
    jr @return
@error:
    scf
@return:
    pop iy
    pop ix
    ret

; Called by startup in place of the static-size file read. The loader also
; checks the complete VDPL envelope and capability requirements itself.
phys_read_package:
    ld hl,w3d_vdplet_package_filename
    ld de,W3D_VDPLET_PACKAGE_ADDRESS
    ld bc,W3D_VDPLET_PACKAGE_STORAGE_BYTES
    call phys_read_file
    jr c,@bad
    ld (phys_module_bytes),hl
    ld de,(phys_tag+16)
    or a
    sbc hl,de
    jr nz,@bad
    ld hl,(phys_module_bytes)
    ld de,21196
    or a
    sbc hl,de
    jr z,@header
    ld hl,(phys_module_bytes)
    ld de,21168
    or a
    sbc hl,de
    jr nz,@bad
@header:
    ld a,(W3D_VDPLET_PACKAGE_ADDRESS+11)
    or a
    jr nz,@bad
    ld hl,(W3D_VDPLET_PACKAGE_ADDRESS+8)
    ld de,(phys_module_bytes)
    or a
    sbc hl,de
    ret z
@bad:
    ld a,W3D_VDPLET_STATUS_PACKAGE
    ld (w3d_vdplet_status),a
    scf
    ret

; Header zero ordinarily contains no previous flush. Give the detached
; decoder a per-invocation tag without changing any timestamps or file sizes.
phys_tag_first_block:
    ld hl,(wp_block)
    ld de,0
    or a
    sbc hl,de
    ret nz
    ld hl,phys_tag
    ld de,wp_header+16
    ld bc,16
    ldir
    ret

; After module/audio teardown, profile close and timer restoration. The final
; seal joins the number of completed records and blocks to this exact run.
w3d_weapon_bench_report:
    ld a,2
    rst.lil 10h                       ; restore the runner's printer mirror
    ld a,(phys_done)
    dec a
    jp nz,@failure
    ld a,(wp_status)
    ld hl,wp_pending
    or (hl)
    ld hl,wp_count
    or (hl)
    ld hl,wp_game_open
    or (hl)
    ld hl,wp_owned
    or (hl)
    jp nz,@failure
    ld hl,(wp_dropped)
    ld de,0
    or a
    sbc hl,de
    jp nz,@failure
    ld hl,(wp_sequence)
    ld (phys_frames),hl
    or a
    sbc hl,de
    jp z,@failure
    ld hl,(wp_block)
    ld (phys_blocks),hl
    ld hl,phys_tag
    ld de,phys_seal_tag
    ld bc,20
    ldir
    ld hl,phys_seal_name
    ld c,fa_write|fa_create_always
    MOSCALL mos_fopen
    or a
    jp z,@failure
    ld (phys_handle),a
    ld c,a
    ld hl,phys_seal
    ld de,phys_seal_end-phys_seal
    MOSCALL mos_fwrite
    push de
    ld a,(phys_handle)
    ld c,a
    MOSCALL mos_fclose
    pop hl
    ld de,phys_seal_end-phys_seal
    or a
    sbc hl,de
    jp nz,@failure
    ld hl,phys_pass
    jp printString
@failure:
    ld hl,phys_fail
    jp printString

phys_tag_name:  db "WOLFRUN.ID",0
phys_seal_name: db "WOLFEND.BIN",0
phys_pass:      db 13,10,"WOLFPLOT PASS",13,10,0
phys_fail:      db 13,10,"WOLFPLOT FAIL",13,10,0
phys_handle:    db 0
phys_done:      db 0
phys_tag:       ds 21
phys_seal:      db "WPE1"
phys_seal_tag:  ds 20
phys_module_bytes: dl 0
phys_steps:     dl 0
phys_frames:    dl 0
phys_blocks:    dl 0
phys_pose:       ds 10
phys_kills:      ds 2
phys_seal_end:

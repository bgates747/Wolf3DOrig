; D8 op11. Tuple fields are individual u16s, including under ADL.
display_discover:
    ld a,W3D_VDPL_REPLY_VALUE
    ld hl,display_info_tag
    call w3d_vdplet_arm_request
    jp c,wp_failed
    ld hl,display_info
    ld bc,display_info_end-display_info
    rst.lil 18h
    call w3d_vdplet_wait_reply
    jp c,wp_failed
    dec hl
    ld a,h
    or l
    jp nz,wp_failed
    ret
display_info: db 23,0,0d8h
    dw 8
    db 1,W3D_VDPL_OP_INFO
display_info_tag: dw 0
    db 1,0
    dw 29
display_info_end:
display_call:
    ld (display_action),a
    ; A lost latch must terminate the fixture even if POLL keeps returning VALUE.
    ld hl,(wp_ticks)
    ld de,(display_frame_begin)
    or a
    sbc hl,de
    ld de,5000
    or a
    sbc hl,de
    jp nc,wp_failed
    call w3d_shell_read_keyboard
    ; Produce the next immutable scripted pose while transport is servicing a frame.
    ld hl,(display_produced)
    ld de,600
    or a
    sbc hl,de
    jr nc,@poses_ready
    add hl,de
    inc hl
    ld (display_produced),hl
    dec hl
    add hl,hl
    push hl
    ld de,wp_angles
    add hl,de
    ld c,(hl)
    inc hl
    ld b,(hl)
    pop hl
    ld de,display_angles
    add hl,de
    ld (hl),c
    inc hl
    ld (hl),b
@poses_ready:
    ld hl,(wp_ticks)
    ld de,(display_last_input)
    ld (display_last_input),hl
    or a
    sbc hl,de
    ld de,(display_max_gap)
    or a
    sbc hl,de
    jr c,@measured
    add hl,de
    ld (display_max_gap),hl
@measured:
    ld a,(display_action)
    cp 3
    jr z,@done
    cp 5
    jr z,@done
    ld a,W3D_VDPL_REPLY_VALUE
    jr @arm
@done:
    ld a,W3D_VDPL_REPLY_DONE
@arm:
    ld hl,display_tag
    call w3d_vdplet_arm_request
    ret c
    ld hl,display_packet
    ld bc,display_end-display_packet
    rst.lil 18h
    jp w3d_vdplet_wait_reply
display_packet: db 23,0,0d8h
    dw 16
    db 1,11
display_tag: dw 0
    db 1,0
display_action: dw 0
display_epoch: dw 0
display_token: dw 0
display_seq: dw 0
    dw 0
display_end:

display_zero:
    xor a
    ld hl,display_epoch
    ld b,6
@loop:
    ld (hl),a
    inc hl
    djnz @loop
    ret

display_snapshot:
    call display_zero
    ld a,8
    call display_retry_busy
    call display_save_word
    ld a,9
@word:
    push af
    call display_call
    jp c,wp_failed
    call display_save_word
    pop af
    inc a
    cp 12
    jr nz,@word
    ret
display_next_snapshot:
    ld hl,(display_output)
    ld (display_frame_start),hl
@read:
    ld hl,(display_frame_start)
    ld (display_output),hl
    call display_snapshot
    ld hl,(display_frame_start)
    ld de,display_last_serial
    ld b,4
@compare:
    ld a,(de)
    cp (hl)
    jr nz,@changed
    inc hl
    inc de
    djnz @compare
    jr @read
@changed:
    ld hl,(display_frame_start)
    ld de,display_last_serial
    ld bc,4
    ldir
    ret
display_frame_start: dl 0
display_last_serial: ds 4
display_last_input: dl 0
display_max_gap: dl 0
display_frame_begin: dl 0
display_save_word:
    ld de,(display_output)
    ld a,l
    ld (de),a
    inc de
    ld a,h
    ld (de),a
    inc de
    ld (display_output),de
    ret

display_open:
    call display_zero
    ld a,1
    call display_call
    jp c,wp_failed
    ld (display_session),hl
    ld a,h
    or l
    jp z,wp_failed
    ret

display_tuple:
    ld hl,(display_session)
    ld a,l
    ld (display_epoch),a
    ld a,h
    ld (display_epoch+1),a
    ld hl,(wp_n)
    ld a,l
    ld (display_seq),a
    ld a,h
    ld (display_seq+1),a
    ret
display_acquire:
    ld hl,(wp_ticks)
    ld (display_wait_start),hl
    call display_zero
    call display_tuple
    ld a,2
    call display_retry_busy
    ld (display_page),hl
    ret
display_token_tuple:
    call display_tuple
    ld hl,(display_page)
    ld a,l
    ld (display_token),a
    ld a,h
    ld (display_token+1),a
    ret
display_retry_busy:
    push af
    call display_call
    jr nc,@success
    ld a,(w3d_vdplet_status)
    cp W3D_VDPLET_STATUS_RUNTIME
    jp nz,wp_failed
    ld hl,(w3d_vdplet_last_value)
    ld a,h
    or a
    jp nz,wp_failed
    ld a,l
    cp 7
    jp nz,wp_failed
    pop af
    jr display_retry_busy
@success:
    pop af
    ret
display_submit:
    call display_token_tuple
    ld a,3
    call display_retry_busy
    ld hl,(wp_ticks)
    ld (display_wait_start),hl
@poll:
    ld a,4
    call display_call
    jp c,wp_failed
    ld a,h
    or a
    jp nz,wp_failed
    ld a,l
    cp 1
    jr z,@poll
    cp 3
    jr z,@poll
    cp 7
    jp nz,wp_failed
    ld hl,(wp_ticks)
    ld de,(display_wait_start)
    or a
    sbc hl,de
    ld (display_pending_wait),hl
    ret
display_timestamp:
    call display_token_tuple
    ld a,6
    call display_call
    jp c,wp_failed
    call display_save_word
    ld a,7
    call display_call
    jp c,wp_failed
    call display_save_word
    ld hl,display_acquire_wait
    ld de,(display_output)
    ld bc,6
    ldir
    ld (display_output),de
    ret
display_wait_start: dl 0
display_acquire_wait: dl 0
display_pending_wait: dl 0
display_close:
    call display_zero
    call display_tuple
    xor a
    ld (display_seq),a
    ld (display_seq+1),a
    ld a,5
    call display_call
    jp c,wp_failed
    ret
display_angles: ds 1200
display_produced: dl 0
display_output: dl 0
display_session: dl 0
display_page: dl 0
display_filename: asciz "latches.bin"

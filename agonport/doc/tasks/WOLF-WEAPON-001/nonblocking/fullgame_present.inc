; Fixture-only foreground presentation. WOLFRUN.ID bit 1 selects the
; nonblocking pair. Only ordinary gameplay frames enter this state machine.
NB_MAX_FRAMES: equ 3000
NB_RECORD_BYTES: equ 17
NB_TIMEOUT_MS: equ 5000

nb_discover:
    ld a,W3D_VDPL_REPLY_VALUE
    ld hl,nb_info_tag
    call w3d_vdplet_arm_request
    ret c
    ld hl,nb_info
    ld bc,nb_info_end-nb_info
    rst.lil 18h
    call w3d_vdplet_wait_reply
    ret c
    dec hl
    ld a,l
    or h
    ret z
    scf
    ret
nb_info: db 23,0,0d8h
    dw 8
    db 1,W3D_VDPL_OP_INFO
nb_info_tag: dw 0
    db 1,0
    dw 29
nb_info_end:

; Call with A=action. Session fields are kept separately so the passive
; observer always sends zeros without changing the acquired tuple.
nb_call:
    ld (nb_action),a
    push af
    ld hl,nb_packet_epoch
    ld b,6
    xor a
@zero:
    ld (hl),a
    inc hl
    djnz @zero
    pop af
    cp 1
    jr z,@value
    cp 8
    jr nc,@value
    push af
    ld hl,(nb_epoch)
    ld (nb_packet_epoch),hl   ; third byte is overwritten below
    xor a
    ld (nb_packet_token),a
    pop af
    cp 5
    jr z,@done
    push af
    ld hl,(nb_token)
    ld (nb_packet_token),hl   ; third byte is overwritten below
    ld hl,(nb_sequence)
    ld (nb_packet_sequence),hl ; sequence is u16, reserved high byte stays zero
    pop af
    cp 3
    jr nz,@value
@done:
    ld a,W3D_VDPL_REPLY_DONE
    jr @arm
@value:
    ld a,W3D_VDPL_REPLY_VALUE
@arm:
    ld hl,nb_packet_tag
    call w3d_vdplet_arm_request
    ret c
    ld hl,nb_packet
    ld bc,nb_packet_end-nb_packet
    rst.lil 18h
    jp w3d_vdplet_wait_reply
nb_packet: db 23,0,0d8h
    dw 16
    db 1,11
nb_packet_tag: dw 0
    db 1,0
nb_action: dw 0
nb_packet_epoch: dw 0
nb_packet_token: dw 0
nb_packet_sequence: dw 0
    dw 0
nb_packet_end:

; Caller branches on Z for explicit BUSY, and on carry for a time window
; that has not yet expired. No other refusal is retried.
nb_is_busy:
    ld a,(w3d_vdplet_status)
    cp W3D_VDPLET_STATUS_RUNTIME
    ret nz
    ld hl,(w3d_vdplet_last_value)
    ld de,7
    or a
    sbc hl,de
    ret
nb_elapsed_before_limit:
    ld hl,(wp_ticks)
    or a
    sbc hl,de
    ld de,NB_TIMEOUT_MS
    or a
    sbc hl,de
    ret

; The original loop calls this after simulation and before admitting a
; normal render. BUSY retains the next sequence and returns to mainloop.
nb_prepare_frame:
    ld a,(phys_tag+19)
    bit 1,a
    jr z,@ready
    ld hl,(nb_epoch)
    ld a,h
    or l
    jr nz,@open
    ld a,1
    call nb_call
    jr c,@refused_open
    ld a,h
    or l
    jp z,nb_fail
    ld (nb_epoch),hl
    ld hl,1
    ld (nb_sequence),hl
@open:
    ld a,2
    call nb_call
    jr c,@busy
    ld a,h
    or l
    jp z,nb_fail
    ld (nb_token),hl
    call nb_acquire_elapsed
@ready:
    ld a,1
    ld (nb_frame),a
    or a
    ret
@refused_open:
@busy:
    call nb_is_busy
    jp nz,nb_fail
    ld hl,(nb_busy_count)
    inc hl
    ld (nb_busy_count),hl
    ld a,(nb_waiting_acquire)
    or a
    jr nz,@check_time
    inc a
    ld (nb_waiting_acquire),a
    ld hl,(wp_ticks)
    ld (nb_acquire_start),hl
@check_time:
    ld de,(nb_acquire_start)
    call nb_elapsed_before_limit
    ret c
    jp nb_fail

nb_acquire_elapsed:
    ld hl,0
    ld a,(nb_waiting_acquire)
    or a
    jr z,@store
    xor a
    ld (nb_waiting_acquire),a
    ld hl,(wp_ticks)
    ld de,(nb_acquire_start)
    or a
    sbc hl,de
@store:
    ld (nb_acquire_wait),hl
    ret

; Close before reset, non-normal drawing, legacy screen transitions or
; unload. Refuse to abandon a pending frame on any error.
nb_end_streak:
    xor a
    ld (nb_last_valid),a
    ld (nb_waiting_acquire),a
    ld a,(nb_pending)
    or a
    jp nz,nb_fail
    ld hl,(nb_epoch)
    ld a,h
    or l
    ret z
    ld a,5
    call nb_call
    jp c,nb_fail
    ld hl,0
    ld (nb_epoch),hl
    ld (nb_token),hl
    or a
    ret

nb_input_sample:
    ld hl,(wp_ticks)
    ld de,(nb_last_input)
    ld (nb_last_input),hl
    ld a,(nb_input_seen)
    or a
    jr nz,@gap
    inc a
    ld (nb_input_seen),a
    ret
@gap:
    or a
    sbc hl,de
    ld de,(nb_max_input_gap)
    or a
    sbc hl,de
    ret c
    add hl,de
    ld (nb_max_input_gap),hl
    ret

; Enter only after validated native DONE. The in-flight owner stays asserted
; until the old page has retired and the common display latch is recorded.
nb_present_frame:
    ld a,(nb_last_valid)
    or a
    jr nz,@baseline_ready
    call nb_start_deadline
    call nb_observe_until_ready
    ret c
    call nb_remember_serial
@baseline_ready:
    W3D_PROFILE_CALL w3d_profile_before_present
    call nb_start_deadline
    ld a,(phys_tag+19)
    bit 1,a
    jr nz,@async
    call w3d_vdu_present
    jp nb_finish_frame
@async:
    ld a,1
    ld (nb_pending),a
    jp nb_submit_pending

nb_start_deadline:
    ld hl,(wp_ticks)
    ld (nb_deadline_start),hl
    ret

nb_submit_pending:
    ld a,3
    call nb_call
    jr c,@refusal
    ld a,2
    ld (nb_pending),a
    ret
@refusal:
    call nb_is_busy
    jp nz,nb_fail
    ld hl,(nb_busy_count)
    inc hl
    ld (nb_busy_count),hl
    ret

; Called from the stock main loop, including its final drain. After each
; accepted submit, each foreground pass services input, simulation and
; audio before its next ordinary poll. No drawing can reuse the old page
; while this function is still returning values 1 or 3.
nb_pump:
    ld a,(nb_pending)
    or a
    ret z
    ld de,(nb_deadline_start)
    call nb_elapsed_before_limit
    jp nc,nb_fail
    ld a,(nb_pending)
    cp 1
    jr z,nb_submit_pending
    ld hl,(nb_poll_count)
    inc hl
    ld (nb_poll_count),hl
    ld a,4
    call nb_call
    jp c,nb_fail
    ld a,h
    or a
    jp nz,nb_fail
    ld a,l
    cp 1
    ret z
    cp 3
    ret z
    cp 7
    jp nz,nb_fail
    ld hl,(wp_ticks)
    ld de,(nb_deadline_start)
    or a
    sbc hl,de
    ld (nb_pending_wait),hl
    ld hl,0
    ld (nb_token),hl
    ld hl,(nb_sequence)
    inc hl
    ld (nb_sequence),hl
    xor a
    ld (nb_pending),a
    jp nb_finish_frame

; Both arms observe the same changed-page serial and row-zero timestamp.
; The legacy C3 return alone may precede that observation.
nb_finish_frame:
    call nb_observe_until_ready
    ret c
    ld hl,nb_snapshot
    ld de,nb_last_serial
    ld b,4
@compare:
    ld a,(de)
    cp (hl)
    jr nz,@changed
    inc de
    inc hl
    djnz @compare
    ld de,(nb_deadline_start)
    call nb_elapsed_before_limit
    jr c,nb_finish_frame
    jp nb_fail
@changed:
    call nb_remember_serial
    ld hl,(nb_count)
    ld de,NB_MAX_FRAMES
    or a
    sbc hl,de
    jp nc,nb_fail
    add hl,de
    inc hl
    ld (nb_count),hl
    ld ix,(nb_record_next)
    ld hl,(wp_sequence)
    ld (ix+0),hl
    push ix
    pop hl
    ld de,3
    add hl,de
    ex de,hl
    ld hl,nb_snapshot
    ld bc,14
    ldir
    ld (nb_record_next),de
    xor a
    ld (nb_frame),a
    ld hl,0
    ld (nb_acquire_wait),hl
    ld (nb_pending_wait),hl
    jp nb_publish_finished

nb_observe_until_ready:
    ld a,8
    call nb_call
    jr nc,@read
    call nb_is_busy
    jp nz,nb_fail
    ld de,(nb_deadline_start)
    call nb_elapsed_before_limit
    jr c,nb_observe_until_ready
    jp nb_fail
@read:
    ld de,nb_snapshot
    ld (nb_word_next),de
    ld a,8
@word:
    ld de,(nb_word_next)
    ex de,hl
    ld (hl),e
    inc hl
    ld (hl),d
    inc hl
    ld (nb_word_next),hl
    inc a
    cp 12
    ret z
    push af
    call nb_call
    pop bc
    jp c,nb_fail
    ld a,b
    jr @word

nb_remember_serial:
    ld hl,nb_snapshot
    ld de,nb_last_serial
    ld bc,4
    ldir
    ld a,1
    ld (nb_last_valid),a
    ret

nb_fail:
    ld a,1
    ld (nb_fault),a
    ld (w3d_callback_error),a
    ld (w3d_exit_requested),a
    scf
    ret

; Write once, after the ordinary profiler stopped. The header carries the
; full per-invocation tag. Record layout: u24 profile sequence, u32 display
; serial, u32 latch microseconds, u24 acquire wait and u24 submit-to-retire ms.
nb_write_report:
    ld a,(nb_fault)
    or a
    jr nz,@error
    ld hl,(nb_count)
    ld a,h
    or l
    jr z,@error
    ld hl,phys_tag
    ld de,nb_report_tag
    ld bc,20
    ldir
    ld hl,nb_name
    ld c,fa_write|fa_create_always
    MOSCALL mos_fopen
    or a
    jr z,@error
    ld (phys_handle),a
    ld hl,(nb_record_next)
    ld de,nb_report
    or a
    sbc hl,de
    ld (nb_write_size),hl
    ex de,hl
    ld c,a
    MOSCALL mos_fwrite
    push de
    ld a,(phys_handle)
    ld c,a
    MOSCALL mos_fclose
    pop hl
    ld de,(nb_write_size)
    or a
    sbc hl,de
    ret z
@error:
    scf
    ret

nb_epoch: dl 0
nb_token: dl 0
nb_sequence: dl 0
nb_pending: db 0
nb_frame: db 0
nb_fault: db 0
nb_waiting_acquire: db 0
nb_acquire_start: dl 0
nb_deadline_start: dl 0
nb_last_valid: db 0
nb_last_serial: ds 4
nb_word_next: dl 0
nb_input_seen: db 0
nb_last_input: dl 0
nb_record_next: dl nb_records
nb_write_size: dl 0
nb_name: asciz "NBSTAT.BIN"
nb_report: db "NBP1"
nb_report_tag: ds 20
nb_count: dl 0
nb_max_input_gap: dl 0
nb_busy_count: dl 0
nb_poll_count: dl 0
nb_records: ds NB_MAX_FRAMES*NB_RECORD_BYTES

; Contiguous for the per-frame copy.
nb_snapshot: ds 8
nb_acquire_wait: dl 0
nb_pending_wait: dl 0

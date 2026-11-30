"""Bind observation thunks at calls in the already-selected direct-launch executable."""

import json
import re
import sys
import hashlib
from pathlib import Path

out, guest, production, checkpoint = map(Path, sys.argv[1:5])
image = bytearray(guest.read_bytes())
assert (
    hashlib.sha256(image).hexdigest()
    == "ed476dbbc7f5f15acca502e819edadad1447af435ba2fcb443317fdff58b9639"
)
names = {}
for listing in (checkpoint, production):
    for offset, name in re.findall(
        r"^([0-9A-F]{6})[^\n]*?\s((?:w3d_|cp_)\w+):", listing.read_text(), re.M
    ):
        names[name] = int(offset, 16)
origin = 0x40000 + len(image)


def addr(name):
    return names[name].to_bytes(3, "little")


asm = [" assume adl=1", " org 0%xh" % origin]
fields = [
    ("cp_index", 2),
    ("w3d_demo_cadence", 1),
    ("w3d_demo_buttons", 3),
    ("w3d_player_pose", 10),
    ("w3d_player_health", 1),
    ("w3d_player_ammo", 1),
    ("w3d_player_weapon", 1),
    ("w3d_player_kill_count", 1),
    ("w3d_player_secret_count", 1),
    ("w3d_player_treasure_count", 1),
    ("w3d_player_last_attacker", 1),
    ("w3d_current_actor_index", 1),
    ("w3d_player_target_scan", 1),
    ("w3d_player_attack_target", 1),
    ("w3d_player_last_attack_damage", 1),
    ("w3d_current_door_index", 1),
    ("w3d_current_static_index", 2),
    ("w3d_random_index", 1),
    ("w3d_actor_projection_nx", 2),
    ("w3d_actor_projection_left_product", 4),
]
wrapper = []
sites = {}


def wrap(label, target, at, before=0, after=0, custom=""):
    assert at, label
    for offset in at:
        ix = offset - 0x40000
        assert image[ix] in (0xCD, 0xC3) and image[ix + 1 : ix + 4] == addr(target), (
            label,
            hex(offset),
        )
        sites[ix + 1] = label
    wrapper.append(label + ":")

    def log(kind):
        if kind:
            wrapper.extend(
                [
                    " ld (operand),a",
                    " push af",
                    " ld a,%d" % kind,
                    " call record",
                    " pop af",
                ]
            )

    log(before)
    wrapper.append(" call " + target)
    log(after)
    if custom:
        wrapper.append(custom)
    wrapper.append(" ret")


wrap("step", "w3d_simulate_player_step", [0x745F4], custom=" call step_tick")
wrap("frame", "cp_timed_prepare", [names["cp_no_snap"]], before=1)
wrap(
    "snap",
    "cp_apply_pose",
    [
        m.start() + 0x40000
        for m in re.finditer(re.escape(b"\xcd" + addr("cp_apply_pose")), image)
        if names["cp_new"] <= m.start() + 0x40000 < names["cp_ref"]
    ],
    before=2,
    after=3,
)
wrap("shot", "w3d_player_gun_attack", [0x79424], before=4, after=5)
wrap("target", "w3d_player_select_attack_target", [names["cp_aim_done"]], after=6)
wrap("cone", "w3d_player_target_in_shoot_cone", [0x79592], after=7)
wrap("sight", "w3d_CheckLine", [0x7959E], after=8)
wrap("damage", "w3d_damage_actor", [0x7970D], before=9, after=10)
wrap("hurt", "w3d_take_player_damage", [0x6F97C, 0x6F9B4, 0x709CC], before=11, after=12)
wrap("killed", "w3d_kill_actor", [0x6FB4A], before=13)
wrap("pickup", "w3d_request_current_pickup_sound", [0x75156], before=14)
wrap("pushwall", "w3d_try_pushwall", [0x7558E], before=15, after=16)


# Only the player's collision path, excluding regular actor movement.
def calls(name, low, high):
    return [
        i + 0x40000
        for i in range(low - 0x40000, high - 0x40000)
        if image[i : i + 4] == b"\xcd" + addr(name)
    ]


wrap(
    "blocked",
    "w3d_request_hitwall_sound",
    calls("w3d_request_hitwall_sound", 0x749E1, 0x74C00),
    before=17,
)
wrap("use", "w3d_use_adjacent_door", [0x754BD], before=18)
wrap("door", "w3d_mark_current_door_dirty", [0x75614, 0x75654], before=22)
wrap("shutdown", "w3d_audio_stop_channels", [0x8653B], before=21)
wrap("rand", "w3d_random_byte", [0x796D3, 0x796E6, 0x796F0, 0x796FA], after=19)
wrap(
    "session",
    "w3d_run_gameplay_session",
    [0x860D6],
    after=20,
    custom=" call save_trace\n xor a",
)
names["main"] = 0x85FD7
assert image[0x458BB:0x458BF] == b"\xcd" + addr("main")
sites[0x458BC] = "main_entry"
asm += [
    "main_entry:",
    " ld a,3",
    " rst.lil 10h",
    " call 085fd7h",
    " ld a,2",
    " rst.lil 10h",
    " ld hl,fail_msg",
    " ld a,(saved_ok)",
    " or a",
    " jr z,print_msg",
    " ld hl,pass_msg",
    "print_msg:",
    " ld a,(hl)",
    " or a",
    " ret z",
    " inc hl",
    " rst.lil 10h",
    " jr print_msg",
    'pass_msg: db 13,10,"WOLFEVENT PASS",13,10,0',
    'fail_msg: db 13,10,"WOLFEVENT FAIL",13,10,0',
]
asm += wrapper
asm += [
    "step_tick:",
    " push hl",
    " ld hl,(step_no)",
    " inc hl",
    " ld (step_no),hl",
    " pop hl",
    " ret",
    "record:",
    " ld (kind),a",
    " push bc",
    " push de",
    " push hl",
    " push ix",
    " ld a,(saved)",
    " or a",
    " jp nz,done",
    " ld a,(spawn_ready)",
    " or a",
    " jr nz,spawn_done",
    " inc a",
    " ld (spawn_ready),a",
    " ld hl,w3d_actors",
    " ld de,spawn_table",
    " ld bc,5850",
    " ldir",
    "spawn_done:",
    " ld a,(kind)",
    " cp 7",
    " jr z,early",
    " cp 8",
    " jr nz,space",
    "early:",
    " ld hl,(cp_index)",
    " ld de,120",
    " or a",
    " sbc hl,de",
    " jp nc,done",
    "space:",
    " ld hl,(cursor)",
    " ld de,0bf000h",
    " or a",
    " sbc hl,de",
    " jr c,store",
    " ld a,1",
    " ld (overflow),a",
    " jp done",
    "store:",
    " ld de,(cursor)",
    " ld a,(kind)",
    " ld (de),a",
    " inc de",
    " ld a,(operand)",
    " ld (de),a",
    " inc de",
    " ld ix,(w3d_sysvars_pointer)",
    " ld hl,(ix+0)",
    " ex de,hl",
    " ld (hl),de",
    " inc hl",
    " inc hl",
    " inc hl",
    " ex de,hl",
]
for name, size in [("step_no", 3)] + fields:
    asm += [" ld hl," + name, " ld bc,%d" % size, " ldir"]
asm += [
    " ld a,(kind)",
    " cp 7",
    " jr z,scan_id",
    " cp 8",
    " jr z,scan_id",
    " cp 9",
    " jr z,operand_id",
    " cp 13",
    " jr z,operand_id",
    " cp 11",
    " jr z,attacker_id",
    " cp 12",
    " jr z,attacker_id",
    " ld a,(w3d_player_attack_target)",
    " jr actor_id",
    "scan_id:",
    " ld a,(w3d_player_target_scan)",
    " jr actor_id",
    "operand_id:",
    " ld a,(operand)",
    " jr actor_id",
    "attacker_id:",
    " ld a,(w3d_current_actor_index)",
    "actor_id:",
    " ld (de),a",
    " inc de",
    " ld hl,empty_actor",
    " cp 150",
    " jr nc,copy_actor",
    " ld bc,0",
    " ld c,a",
    " ld b,39",
    " mlt bc",
    " ld hl,w3d_actors",
    " add hl,bc",
    "copy_actor:",
    " push hl",
    " ld bc,10",
    " ldir",
    " pop hl",
    " ld bc,25",
    " add hl,bc",
    " ld bc,2",
    " ldir",
]
asm += [
    " ld (cursor),de",
    "done:",
    " pop ix",
    " pop hl",
    " pop de",
    " pop bc",
    " ret",
    "save_trace:",
    " push af",
    " ld a,(saved)",
    " or a",
    " jr nz,skip_save",
    " inc a",
    " ld (saved),a",
    " push hl",
    " push de",
    " push bc",
    " push ix",
    " push iy",
    " ld hl,(cursor)",
    " ld de,header",
    " or a",
    " sbc hl,de",
    " push hl",
    " pop bc",
    " ld hl,filename",
    " ld a,2",
    " rst.lil 08h",
    " or a",
    " jr nz,save_done",
    " ld a,(overflow)",
    " or a",
    " jr nz,save_done",
    " inc a",
    " ld (saved_ok),a",
    "save_done:",
    " pop iy",
    " pop ix",
    " pop bc",
    " pop de",
    " pop hl",
    "skip_save:",
    " pop af",
    " ret",
    "empty_actor: ds 27",
    'filename: db "EVENTS.BIN",0',
    "saved: db 0",
    "spawn_ready: db 0",
    "saved_ok: db 0",
    "kind: db 0",
    "operand: db 0",
    "step_no: dl 0",
    "cursor: dl rows",
    'header: db "WEV2"',
    "overflow: db 0",
    "spawn_table: ds 5850",
    "rows:",
]
used = set(re.findall(r"\b(?:w3d_|cp_)\w+", "\n".join(asm)))
(out / "event.asm").write_text(
    "\n".join(["%s: equ 0%xh" % (k, names[k]) for k in sorted(used)] + asm) + "\n"
)
if len(sys.argv) > 5:
    listing = (out / "event.lst").read_text()
    for at, label in sites.items():
        val = int(
            re.search(r"^([0-9A-F]{6})[^\n]*\b" + label + r":", listing, re.M)[1], 16
        )
        image[at : at + 3] = val.to_bytes(3, "little")
    image.extend((out / "event.bin").read_bytes())
    (out / "wolf3d.bin").write_bytes(image)
    (out / "layout.json").write_text(json.dumps(fields))

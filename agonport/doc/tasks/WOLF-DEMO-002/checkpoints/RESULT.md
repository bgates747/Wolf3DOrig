# Periodic pose corrections in the first attract demo

The E1L1 demo reached the stock final position and facing with 16 live kills. It activated the secret pushwall on input 444, the same input as DOSBox. The selected test build restores the player’s pose at 249 of 1,055 input boundaries, including spawn, and also restores aim when the engine resolves a shot or knife attack. Enemy logic, collision checks, door and pushwall activation, target selection and damage all run in the game.

| Version | Completed inputs | Live kills | First secret input | Outcome |
|---|---:|---:|---:|---|
| Stock DOSBox, two matching traces | 1,055 | 16 | 444 | Player died |
| Four-tic movement only | 292 | 2 | — | Early death |
| Every seventh input plus actions | 912 | 12 | 444 | Early death |
| Every fourth input plus actions | 912 | 12 | 444 | Early death |
| Every second or third input plus actions, tested separately | 802 each | 7 | 444 | Early death |
| Every input plus attack resolution | 1,055 | 16 | 444 | 24 HP |
| Calibrated schedules, 730, 251 or 249 input boundaries | 1,055 each | 16 each | 444 | 24 HP each |

The first moving input originally overshot by 6,301 fixed-point units. Applying four original tics of movement per input reduced that error to one unit (1/65,536 tile). This also required correcting strafe direction, turn accumulation and multiplication of four-tic travel distances above 32,767. An initial trial exposed the signed-width error and was superseded.

The 249-boundary schedule keeps every seventh input and new Use/Fire presses. It adds boundaries wherever the every-input trial had a heading error or more than 1/64 tile of position error before the next input. This schedule was fitted to E1L1. The game executable carries the reference poses. At playback it reads a flag for each input and applies the selected corrections. Additional attack-resolution corrections use stock's post-movement pose. Across the 248 later input checkpoints, the 95th-percentile positional adjustment was 0.225 tile and the largest was 0.686 tile, on input 1,045. A visible jump there is plausible.

In the selected arm the first guard died on input 72 versus 79 in stock. The test ends attract playback at the stock endpoint even if the player survives. The matching position (662959, 1667988), heading 278, kill count and pushwall activation are useful checks, but final health and the first kill show that the battle still differs. The secret count measures activation and does not establish identical loot collection.

## Evidence and scope

The trace executable and playable executable use the same patched game and pose table. The trace entry loads the real level and runs the simulation without rendering, recording one row per completed input. The playable build retains the normal game entry. The experimental multiplier hook is shared by movement calls. Qualification covers demo 0. This is an opt-in candidate.

[Scored arms](results/scores.json) · [Runtime hashes](results/runtime.sha256) · [Stock trace and capture method](../RESULT.md) · [Frozen plan](../CHECKPOINT-PLAN.md)

The selected [test executable](results/wolf3d-e1l1.bin.gz) is gzip-compressed. Its unpacked SHA-256 is recorded as sdcard/wolf3d/wolf3d.bin in the runtime manifest. Use it with the WOLF-PROD-002 regular game assets. The Oryx profile is in /home/smith/Agon/mystuff/Wolf3dOrig/.emulator/checkpoint-e1l1-98SkBTMz.

To rebuild, generate assembler includes with build.py OUT, assemble overlay.asm with its listing in OUT, and run build.py OUT bind. spacing.py OUT 1 generates the all-input calibration binary. anchors.py OUT reads its dense-result.bin and produces the three schedules. score.py reads the retained trace binaries against the stock capture.

## Full-game playback

On Oryx the normal executable ran from sign-on through the title, credits and high scores, played E1L1, displayed high scores again and returned to the title. The [frame sequence](results/attract.png) shows these transitions in capture order. The two high-score frames at capture indices 060 and 165 were byte-identical. The MOS-to-VDP stream contained a completed pushwall. The harness's older exact title-image hash did not recognize the returned title; this finding comes from inspection of the actual captured frames. This check covers the attract cycle and pushwall, not frame pacing on Olimex.

# WOLF-WEAPON-001 — Investigate pre-scaling the weapon and hand

The current `draw_view_weapon` scales the active first-person weapon and hand
frame directly into the back buffer on each draw. Prepare each needed animation
frame once at the active viewport size and reuse it across frames. Try an
ordinary 1:1 bitmap plot into the back buffer first. Compare that with selecting
the prepared frames for one VDP hardware sprite in mode 136. Use the existing
combined weapon and hand artwork where a frame contains both.
[Current draw path](../../../vdplet/production/wolf3d_renderer.cpp)

## Source review


- WOLF-WEAPON-001-01 [x] Inventory the stock ready, attack, and firing frames, including the knife
   and hand. Match the current sampling, placement, clipping, and transparency.
   Check the supported ordinary bitmap plot for transparency and draw-page
   ordering on the pinned firmware. Estimate scaled bitmap memory, preparation
   time, and frame-selection cost. Compare keeping all frames resident with
   preparing only the active weapon’s set. Couple the cached dimensions to the
   active viewport so a later resize cannot reuse stale frames.

- WOLF-WEAPON-001-02 [ ] Use the [Demo sprite trial](../WOLF-DEMO-001/PLAN.md) to inform setup,
   layering, and scanline load for the hardware-sprite path. The weapon may
   cover a different screen area. Check the VDP compositor’s bitmap format,
   clipping, and per-line work. Establish whether transparent areas still cost
   scanline work.

- WOLF-WEAPON-001-03 [ ] Check how animation changes would stay in sync with the displayed page.
   Preserve the Demo label above the weapon and keep the weapon inside the 3D
   viewport. Account for palette fades and damage flashes, and for hiding the
   sprite on transitions out of gameplay or attract playback.

## Ordinary plot correctness on Alexe

Use one headless backend-only run on Oryx with the pinned VDPlet release and
the existing Wolf wire driver. For each of the 20 cropped frames, clear the
draw page, upload and plot the RGBA2222 bitmap with the ordinary VDU command,
check the full visible page before C3, and compare every pixel after C3.
Alternate two backgrounds so transparency and page changes are observable.
Keep the worker bounded at 120 seconds, stop at the first failure, and release
Oryx after joining the worker. This check covers plotting and page ordering.

## Native trial if selected

Use matched scenes and animation sequences in mode 136. Compare the current
per-frame scaling with ordinary plotting of the pre-scaled bitmaps first. Then
compare ordinary plotting with the hardware sprite using the same scaled
frames. Compare each weapon path with the Demo overlay off and on to measure
the effect of sharing scanlines. Include the widest weapon frame and the
largest per-line overlap with Demo. Record the number of scanlines touched,
pixels covered per line, and sprites sharing a line. Observe the entire output
for scanout errors and watch for delayed animation or frame-selection glitches
during page flips.
Use the [firmware pins](../../../../FIRMWARE.md) and the [Olimex bench
guide](/Agon/mystuff/agon-extender/docs/operations/olimex-bench/README.md).

Measure one-time preparation separately from renderer time with drawing
included and uncapped presentation cadence with frame intervals. Compare
ordinary plotting with the current path to measure the effect of removing
per-frame scaling. Then compare the hardware sprite with ordinary plotting to
see whether scanout composition saves more time or slows other rendering.
Report memory cost and any visible scanout failure alongside the timings.
Recommend which path is worth pursuing and document the tested scanline load.

The ordinary bitmap and sprite trials are investigation candidates. Production
adoption and the physical scanout comparison are separate decisions.

- WOLF-WEAPON-001-04 [x] Qualified ordinary plotting of the prepared crops against full-frame references on Alexe. See [results](RESULT.md).

- WOLF-WEAPON-001-05 [x] Completed the uncapped Olimex comparison with blocking presentation in both arms. Ordinary cropped plotting improved completed presentation from 21.32 to 24.63 FPS. [Olimex result](../VDPL-063/WOLF-OLIMEX.md#olimex-results)

## Full-game nonblocking presentation

Smith asked to try nonblocking presentation in the full-game weapon
fixture. Wolf owns the guest, scoring and Olimex test. Use the same E1L1
demo input, collision-bypass timing setup, 30 Hz simulation, uncapped
render admission, weapon assets and renderer modules as the completed
weapon test. Run fresh blocking controls alongside the nonblocking
variants so firmware, guest instrumentation and test conditions match.
Cover both the per-frame scaler and the pre-scaled ordinary bitmap plot.
The 600-pose rotating-room result remains the separate scripted reference.
[Completed full-game and room runs](../VDPL-063/WOLF-OLIMEX.md#olimex-results)

- WOLF-WEAPON-001-06 [x] Prepare the fixture-only presentation change.
  Keep C3 plus the ordered fence in the controls. In the nonblocking
  variant, acquire a writable page before normal gameplay drawing,
  submit it after draw completion and lease release, and service the
  ordinary input, simulation and audio loop while the old display page
  retires. Use the existing two-page, one-pending contract.
  [Presentation wire contract](/Agon/mystuff/agon-vdplet/docs/tasks/VDPL-063/NONBLOCKING-PRESENT.md)

- WOLF-WEAPON-001-07 [x] Qualify the assembled guests offline. Test pending
  retirement, writable-page refusal, repeated polls, final drain and MOS
  exit. Check ownership at any startup, special effect, or mode change
  that performs its own drawing or flip. Preserve those transitions and
  use matching rules in both arms. Keep successful completion at 1,152
  demo records and 1,975 simulation steps with the same final pose and
  kills. Record any difference before interpreting FPS.

- WOLF-WEAPON-001-08 [x] Freeze the matched Olimex packets and run the
  four full-game combinations. Use the current approved shared firmware
  in every arm and record the actual manifest through guarded preflight.
  Reuse Wolf's staged inputs. Measure completed gameplay frames, common
  latch intervals, page waits and maximum input-service gap. Report
  whole-run and logging-excluded rates with their boundaries. Verify
  restore and handback, check in and publish the results.
  [Shared target](/Agon/mystuff/agon-vdplet/docs/DEV-TARGET.md)
  [Olimex bench guide](/Agon/mystuff/agon-extender/docs/operations/olimex-bench/README.md)

### Four-arm fixture preparation

Execution contract `665ceabdfc5a146a1f8d554bc41d0f229bb227dd`. The
[fixture overlay](nonblocking/prepare.py) produces one common guest from
the retained blocking test source. It keeps the original path for initial
draw, death effects, respawn and teardown. All four arms use the same
direct SFX transport so a buffered audio procedure cannot invalidate a
pending display session. Ordinary nonblocking frames retain their render
owner through retirement. Both presentation paths sample the same
row-zero latch observer. The added tagged traffic contributes to the
measured timing, so the earlier two-arm FPS is a separate reference.

Compiler lease 1466 assembled the guest and verified the linked request
bytes, package and record storage, and reserved RAM bound. Guest SHA-256
`15eee3468ca251da17f62800ffc3152c435c0675f3cdf91cc42d6fb48756ec4c`.
Six retained offline presentation tests passed, including busy admission,
delayed retirement and the final displayed frame in the model. The
[decoder](nonblocking/score.py) joined synthetic latches to both retained
full-game profiles and rejected truncated or stale reports. The physical run exercised the assembled guest.

All four contract 1 packets passed current commissioned preflight and
the shared target guard. Their host evidence is under
`agonport/build/weapon-present-r01/wolf-weapon-nbp-r02`. Each independent
preview reused 73 of 76 staged files. Actual staging reuses the common
guest after the first arm. The run order is scaled/blocking,
cropped/blocking, cropped/nonblocking, scaled/nonblocking.

### Full-game results on Olimex

All four arms completed on December 3, 2026, on shared VDPlet app
`5cd90c56`. They consumed 1,152 demo inputs and 1,975 simulation steps
and ended at the reference pose and kill count. Each returned to MOS.
Production VDPlet v0.1.4-alpha was restored and verified on app0.
The CLI responded, the listener and transfer worker were idle, and
serial handles were free. The scheduler released the slot.
[Scores, report hashes and handback](NONBLOCKING-RESULT.json)

| Weapon | Present | Completed FPS, full window | Completed FPS, logging excluded | Latch FPS, logging excluded | Latch median / p95, logging excluded | Max input-service gap, including logging |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Per-frame scale | Blocking | 17.44 | 17.81 | 19.27 | 49.91 / 66.54 ms | 169 ms |
| Per-frame scale | Nonblocking | 17.73 | 18.13 | 19.64 | 49.91 / 49.91 ms | 152 ms |
| Pre-scaled crop | Blocking | 19.05 | 19.50 | 21.14 | 49.91 / 66.54 ms | 172 ms |
| Pre-scaled crop | Nonblocking | 19.08 | 19.53 | 21.18 | 49.91 / 49.91 ms | 159 ms |

Nonblocking presentation changed full-window throughput by +1.7% with
per-frame scaling and +0.12% with pre-scaled crops. Its clearest effect
was on cadence. In the crop pair, the share of consecutive,
logging-excluded latches separated by four or more refresh periods fell
from 8.0% to 2.5%. In the scale pair it fell from 11.0% to 3.4%.
The nonblocking arms spent a median 1 ms acquiring a page and 16 ms
(scale) or 17 ms (crop) from submission attempt through observed
retirement, during which the loop could service gameplay work.

Completed FPS uses the guest's prepare-to-fence window. The filtered
fence rate excludes logging intervals. Latch FPS uses adjacent hardware
page changes during ordinary gameplay, omitting logging cues and
discontinuities, including the separate death transitions. The maximum
input-service gap includes SD writes and other main-loop work. There was
one run per combination. Both arms carry the new latch instrumentation
and direct sound transport, so the earlier 21.32 to 24.63 FPS result is
a separate measurement. The fixture uses the controlled E1L1 replay
with wall and door collision bypass enabled.

Machine receipts show incremental fixture uploads of 396,091, 22,480,
20 and 21,872 bytes in run order. All arms after the first reused the
guest and resident SD assets. The first arm separately staged the
1,171,664-byte candidate firmware.

The hardware-sprite investigation remains open under WOLF-WEAPON-001-02
and WOLF-WEAPON-001-03.

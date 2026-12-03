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

- WOLF-WEAPON-001-08 [ ] Freeze the matched Olimex packets and run the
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
full-game profiles and rejected truncated or stale reports. Full-game
execution with this guest remains part of the physical run.

All four contract 1 packets passed current commissioned preflight and
the shared target guard. Their host evidence is under
`agonport/build/weapon-present-r01/wolf-weapon-nbp-r02`. Each independent
preview reused 73 of 76 staged files. Actual staging reuses the common
guest after the first arm. The run order is scaled/blocking,
cropped/blocking, cropped/nonblocking, scaled/nonblocking.

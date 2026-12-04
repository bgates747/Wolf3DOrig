# WOLF-PIPE-001 — Independent simulation and newest-pose rendering

## Immutable subtasks

- WOLF-PIPE-001-01 [x] — Consult Fsim and verify its exact current Agon source:
  producer/input/physics scheduling, pose staging/commit, render worker, output
  buffer ownership and VGA presentation. Distinguish bespoke, VDPlet and host
  implementations, and supported behavior from a proposed design.

- WOLF-PIPE-001-02 [ ] — Review Wolf unit by unit against the target runtime
  before coding. Record supported methods and explicit incompatibilities; do
  not silently replace unsupported services or threading with workarounds.

- WOLF-PIPE-001-03 [ ] — Freeze the consumer/owner design, state ownership,
  presentation modes, elapsed-time semantics, finite qualification and resource
  requirements before implementation. Identify any required VDPlet-owner work.

- WOLF-PIPE-001-04 [ ] — Implement and qualify the selected independently
  scheduled input/physics producer and newest-state publication path, once the
  pre-code support gate is resolved. Preserve gameplay speed and ordered events.

- WOLF-PIPE-001-05 [ ] — Implement and qualify supported VDP receipt/staging,
  coherent snapshot selection and rendering/presentation overlap. Retain the
  fastest measured renderer as the drawing reference; report buffering costs.

- WOLF-PIPE-001-06 [ ] — Qualify uncapped and optional paced presentation with
  input service independent in both. Measure completed draws, actual buffer
  changes/cadence, pose age and input service gaps separately, including overload.

- WOLF-PIPE-001-07 [ ] — Publish matched results and a usable rotating-room
  review fixture, with exact identities, resource bounds and honest visibility
  limits. Any physical work requires its own frozen finite suite, current owner
  bindings, actual checkout, exact restoration and clean handback.

## Required behavior and design questions

Service input promptly even while drawing or waiting for presentation. Advance
movement, collisions and game time using defined elapsed-time/fixed-step
semantics, not one arbitrary movement increment per maximum-speed loop. Preserve
the original gameplay time scale; report any overload/backlog policy explicitly.

Publish only complete coherent snapshots. When a draw can begin, take the
newest available complete pose rather than replaying every obsolete queued pose.
Freeze that draw's state until completion while receipt can stage newer state.
If the supported protocol only allows one immutable RUN buffer, or blocks the
parser during rendering, record the incompatibility and owner dependency.
Latest-pose coalescing must not discard ordered gameplay events, world/map
changes, resource lifetime transitions or unacknowledged delta baselines. Specify
which state is replaceable and how nonreplaceable updates are committed.

Support maximum safe drawing/presentation throughput without a software FPS
cap. Optional 30 Hz presentation is a separate policy, not a simulation throttle.
Do not promise a rate above 30 from asynchronous poses alone: buffer ownership,
copy bandwidth, swap timing and scanout determine what can actually be shown.

Record sequence/time joins for produced, admitted, selected-for-render,
render-complete and displayed frames. An ordered query or swap acknowledgement
is not a timestamp of a complete physical raster. Report frame-interval
distribution and repeated scanout images where observable, rather than relying
on average FPS or calling draw capacity visible FPS.

## Consultation record

Smith directly requested consultation with the Fsim agent. The maintained Pi
sender accepted delivery `wolf-fsim-pipeline-consult-20261107-one` to Fsim thread
`01a11ddb-2f53-7700-b39f-eecc801e14b0`, turn
`01a1b786-01d8-7103-a337-b606b083e2cd`, at 2026-11-07T19:39:35Z.
Fsim returned substantive mail
`2026-11-07_14-43-02_fsim-pingo_wolf-independent-physics-newest-pose-source-one`.
Independent source reading and all five supplied SHA-256 pins match. See
[FSIM-SOURCE.md](FSIM-SOURCE.md) for the verified ownership/scheduling precedent
and explicit VDPlet gaps. Wolf's own unit-by-unit target-support review remains
pending; Fsim's bespoke worker is not a drop-in generic VDPlet service.

For all Olimex bench procedures, use the sole authoritative [bench guide](/Agon/mystuff/agon-extender/docs/operations/olimex-bench/README.md).

## Uncapped rendering and responsive physics

**Status.** Smith requested this plan on December 3, 2026. Wolf owns the
fixture, pipeline and physics experiments. This is the proposed execution
order for the open subtasks above. Review and freeze it before implementation.
Actual firmware changes and hardware execution follow their existing approvals
and ownership. The separate optimization goal remains paused.

**Outcome.** Establish how fast the complete renderer draws on Olimex, how
much of that capacity reaches the display, and which work must get faster to
raise visible FPS. Then test whether the game can start the next draw sooner
by preparing it while presentation is pending. Evaluate faster physics
independently so its effect on input response and render throughput is visible.

### What the current runs established

- The production gameplay source consumes four ticks of the nominal 120 Hz
  MOS clock per physics step, **30 Hz**, and normally admits new renders
  when the world is dirty and the simulation is caught up. The prior uncapped
  weapon fixture bypassed the dirty-world render gate and kept the 30 Hz
  simulation. It still serialized the next draw behind completion and
  presentation of the current one. Keep these limits distinct when binding
  the baseline. [Simulation](/Agon/mystuff/Wolf3dOrig/src/asm/wolf3d/src/wolf3d_motion.inc#L30)
  · [Gameplay loop](/Agon/mystuff/Wolf3dOrig/src/asm/wolf3d/src/wolf3d.asm#L1259)
  · [Existing uncapped fixture](../WOLF-WEAPON-001/fullgame.py)
- With cropped weapons and blocking presentation, the earlier run completed
  24.63 FPS. The four-arm follow-up completed 19.05 FPS with the same module
  and timed the changed-page observer through four synchronous requests in
  the frame loop. On ordinary frames excluding log cues, mean prepare through
  render completion stayed near 28 ms, while completion through the fence
  grew from 8.6 to 19.8 ms. That interval includes waiting for latching and
  reading the observer. It cannot attribute the added time to one of those
  operations. Remove the observer from the critical path before using FPS to
  rank rendering changes. [Matched results](../WOLF-WEAPON-001/PLAN.md#full-game-results-on-olimex)
- Keep the deterministic measurement lineage in [WOLF-PERF-001](../WOLF-PERF-001/PLAN.md)
  and the [600-pose room fixture](../VDPL-063/present/README.md). A room cadence
  result and a full-game result answer different questions.

### Measure rendering, delivery and input separately

| Measurement | Timing boundary and workload |
| --- | --- |
| Complete renderer draw time | On the VDP, bracket the production render call through completion of all writes, including background, ray walk, walls, sprites, weapon, HUD and palette. Use real page row layout, memory types and resident assets. If measuring resident batches with presentation disabled, retain the same draw work and page access costs, document any unavoidable differences, and verify pixels. Report draws per elapsed second and median/p95/max draw time. Record RUN/transport separately. |
| Delivered game FPS | On Olimex, count actual changed display pages from the provider's first-visible-row DMA witness over one uninterrupted window. Capture timestamps and refresh counts in VDP RAM and read after final drain. Use a host-side or passive display witness if the active provider cannot record the sequence without guest round trips. Keep submitted, completed and latched frame counts separate. Report the fraction of one-, two- and longer-refresh gaps, median/p95/max and missed deadlines, including any repeated refresh. |
| Responsiveness | Sample guest input service, completed physics tick and the tick represented by each displayed pose. Report input-service gaps, tick lateness/backlog, input-to-simulation latency and pose age at display. Calibrate or bound the guest/VDP clock relationship for cross-clock latency; otherwise report each interval on its own clock. |

Use a fixed ordered pose list for draw comparisons. For live rendering use a
fixed input replay on a fixed simulation clock, with the same ending tick and
work validation. Begin with the retained room rotation and a representative
actor-rich E1L1 segment that exercises doors, sprites, active weapons, HUD and
sound. Keep resolution, assets, selected renderer, sound and firmware matched
within each pair. Pick a finite, repeatable replay window with a known end and
check its controls and state. Keep the earlier collision-bypass replay
labelled wherever it is reused for a historical comparison. Include stock
collision behavior in the representative game workload.

After warm-up, run a bounded uninterrupted measurement window, targeting at
least 10 seconds per arm. Use RAM counters or a preallocated trace with
explicit overflow detection and no allocation, SD writes, visual log cue or
measurement-only UART request in that window. Use a normal drain and then
retrieve records and save to disk. Compare minimal-counter and trace-enabled
runs of the same control in alternating order. If the extra trace changes the
rate or cadence beyond matched control variation, use the minimal run for
headline FPS and the trace for diagnosis. Report which counters are nested.
Use repeated matched pairs in both orders, retain raw evidence and reject a
speedup obtained by dropping required drawing or changing the workload.

### Uncap first, then move useful work ahead of the flip

1. Build the current blocking reference and the same path with ordinary
   rendering admitted whenever the renderer and page are ready. Retain 30 Hz
   physics for this pair. An unchanged world state can supply another draw
   for capacity testing; count repeated poses separately and never treat them
   as extra physics updates. Remove software presentation pacing in the
   experimental gameplay path, keep safe scanout synchronization, and leave a
   separately selectable 30 Hz presentation mode for later comparison. Show
   that a sufficiently light fixture can deliver above 30 FPS and classify
   any lower rate in the full-game workload using the timing boundaries above.
2. Try the smallest Rally-style change on the uncapped path. During a pending
   latch/retirement, keep input and simulation running. In eZ80-owned memory,
   assemble the next coherent camera/world snapshot and encode as much of the
   update packet as possible. If the provider separately grants input storage,
   transfer it while the previous frame is pending. Start drawing as soon as
   the new page is writable. Count how much prep and transfer actually moved
   off the wait path and how long the writable page sits idle before drawing.
   If the active service only grants pages, start with local prep and check
   whether an input credit or async readiness signal is needed. No timestamp
   reads are required to run the pipeline.
3. Test VDP-side prep as a separate single change if the phase breakdown
   justifies it. Wolf already keeps wall heights, texture coordinates and
   sprite candidates in workspace. Evaluate view setup, ray results and
   sprite projection from an immutable snapshot before acquiring a writable
   page. Background fill, rasterization, weapon/HUD drawing and palette
   writes require page ownership. Check row/asset lifetimes, workspace and
   CPU contention with scanout before adopting any split. If measured
   pixel-writing work alone routinely takes more than one refresh interval,
   prioritize the measured draw bottleneck. Pipeline overlap by itself cannot
   make that workload fit a refresh.

Keep one pending page flip and one independently owned next-input slot for
the first implementation. Pin the state and sequence used by each draw until
completion. Allow replacement of a waiting camera pose by a newer one before
publication. Preserve ordered actions and world changes and the accepted
delta baseline. Wolf's current serializer owns one frozen generation through
native completion and may retry the exact same bytes. Start with local prep
that leaves that buffer alone. Commit staged deltas only after their parent
generation is accepted. On busy/refused submission, retain the acquired page
or staged input as the actual contract requires. Verify latch and retirement
separately, and drain or reset stale work at death, respawn, mode changes and
exit. Qualify page ownership with delayed retirement, refusal, sequence wrap,
run failure and final drain. Compare complete controlled frame pixels and
required gameplay event order outside the timing window.

### Rally precedent and provider check

Rally supplied its staged FRAME implementation. After submitting pose N,
it grants early credit for **input storage**. The guest can assemble and
send the latest completed 132-byte pose N+1 while N is pending. The VDP
checks the tuple and waits for actual DMA retirement and a writable page
before starting projection and drawing. That implementation overlaps
eZ80 prep and UART with presentation. Moving Wolf's VDP-side projection
ahead of retirement is a further experiment. Rally's guest advances
physics on each nominal 120 Hz MOS tick and coalesces older render poses.
It reads timing records from RAM after drain, with no guest status poll
per frame. [FRAME implementation](/Agon/mystuff/AgonArcade/docs/tasks/RALLY-29/one-off-vdpl/staged/frame.inc#L28)
· [Guest scheduling](/Agon/mystuff/AgonArcade/docs/tasks/RALLY-29/fixture/main.cpp#L85)

Rally reported 53.15 displayed poses/s for staged bitmap, 58.25 for staged
sprite and 57.57 for the accepted corrected-traffic replay, with 324 of 339
latch intervals at one refresh and 0 of 720 measured physics steps late in
the last replay. The report also records 315 poses staged before the previous
pose became visible and a 9.86 ms median VDP RUN. These are results for
the roughly six-second measured window of the staged replay. Later Fuji
timing recorded 59.70 poses/s at one refresh on 433 of 436 ordinary intervals. Use those as reference
implementations and evidence, with Wolf's clock and workload measured on
their own terms. [Accepted staged report](/Agon/mystuff/AgonArcade/build/olimex/deployments/rally29-traffic-olimex-r01/sprite-profile.json)
· [Later Fuji result](/Agon/mystuff/AgonArcade/docs/tasks/RALLY-31/TASK.md#scanline-timing-and-olimex-handback)

The early-credit FRAME route was a Rally one-off. Under WOLF-PIPE-001-02,
verify which pieces the current shared VDPlet target actually supports,
including stopped readout and the latest safe page and input ownership
signals. Pin the shared manifest through the usual fixture guard. Keep
working on fixture measurement and supported eZ80 prep if a shared
provider change is needed. Give VDPlet the specific missing behavior for
review before depending on it. [Firmware and shared-target rules](../../../../FIRMWARE.md)

### Trial 60 Hz and 120 Hz physics separately

Keep uncapped presentation fixed for this comparison. Test the current
four-MOS-tick step, a two-tick step at 60 Hz, then a one-tick step at 120 Hz.
Buffer or sample input on every MOS tick during all waits. Physical input
service, movement integration and gameplay timers must keep their intended
meaning on the new cadence. At 120 Hz physics can accept an update every
8.3 ms; a 60 Hz display shows the latest completed state roughly every other
tick. Measure actual input latency and deadline misses rather than inferring
them from those nominal rates.

Inventory per-step assumptions first. Preserve movement and turn speed,
collision distances, door and pushwall travel, fire cadence, actor/AI timers,
random draws, damage, pickups, death and sound ordering. Use fractional
accumulators where integer steps would change elapsed behavior. One usable
first control keeps legacy AI, combat and demo timing on their current
gameplay clock while testing finer input and player motion. Replay stock
demos on their existing rules until a faster scheduler passes a separate
demo correctness comparison. Validate travel, turn and door times against
elapsed time, and event ordering under stalls and catch-up. Compare 30/60/120
Hz on the same timed input script with independent output checks. Publish
achieved update rate, late ticks, simulation debt, input-service and
input-to-simulation latency, and delivered FPS for each. Leave the
production physics rate for a decision after that evidence.

### First execution tranche and stop

After review and freeze, complete WOLF-PIPE-001-02 and -03, then qualify the
low-overhead draw and display controls first. The first physical packet
should establish the uncapped baseline and whether RAM tracing changes it,
with matched runs, finite timeouts, the exact input and firmware pins, and
verified bench restoration. Use that result to pick the first overlap
candidate for -04 and -05. Keep faster physics as a separate comparison in
-06. Publish timings and correctness with -07, including which stage limits
the full-game result and which change actually improved it. Stop for review
before changing a production default.

### First Olimex baseline packet

Smith approved the plan and asked to run the uncapped baseline with 30 Hz
physics before changing the pipeline. Freeze
`f3bfc139c348ab45b32b6be6c9e72498a10a30da` is pushed. The first
packet uses the stock blocking C3 path and its normal VDP draw completion,
with uncapped admission and ordinary collisions. It runs a light C3
calibration at one flip request per two MOS ticks, followed by two
opposite-order trace-off/trace-on pairs of the opening E1L1 demo. Startup
warms through physics step 60 and the fixture stops at step 420. The
scene retains normal render, weapon, HUD, palette and audio work. The
separate room replay and pipeline comparisons remain open.

The active shared provider already stores a changed-page serial and the
most recent first-visible-row DMA timestamp. The guest reads a coherent
pair outside each end of the window. The difference yields an aggregate
visible rate independent of guest timing, without per-frame queries.
This provider's stock C3 path does not expose the full sequence through
that observer, so the baseline gives aggregate visible FPS and the raw
endpoint pair. It does not claim a per-frame scanout cadence distribution.
The instrumented module stores complete direct renderer CCOUNT spans in
RAM and exports only after drain. Trace-off uses the same linked module,
with its recorder disabled. The conversion uses the firmware's configured
240 MHz CPU clock; raw cycles are retained.

All five contract 1 packets passed the current shared manifest guard and
commissioned offline preflight. Compiler generation 1468 completed the
same guest/module build and linked packet/storage checks. The [decoder](baseline/score.py)
passed test records for both clock/serial wrap, tag and extent checks.
The guest SHA-256 is
`67f9b7e31ed67960e46f1f0c19f2f4d8f67de993928eda8b9c9d1c38b2581742`
and module SHA-256 is
`2820e25732fa3a4d52f64d8a6e3a4c1f113336be1008c555637304ee43c45512`.
Packet and eventual evidence are under
`agonport/build/pipe-baseline-dec03/wolf-pipe-baseline-r01`.

### Light calibration failure and attribution

The first packet completed the light guest and returned to MOS. It recorded
600 C3 submissions and 600 row-zero page changes over 46.112015 seconds
(13.0118/s). Dispatch through the host's post-run witness took 47.275 seconds,
which independently corroborates the long elapsed time. The acceptance check
for more than 30 changes/s failed and the series stopped before gameplay.
Smith authorized recovery and attribution before a fresh baseline. The
original evidence is retained. Production app0 was restored and verified;
the scheduler released the original slot after a clean handback.

The original probe used the MOS clock to issue C3 every two units. The
installed EMOS clock adds two units in its VBlank IRQ; the onboard RST 18
route returns after UART byte submission, which can wait for CTS/TX. On the
VDP, C3 queues the stock Canvas swap and waits for executor notification.
Neither endpoint in the original record independently timestamps those
boundaries. The focused follow-up on the same provider and light workload
records MOS and nominal 1 ms PRT0 around each send and through the final fence
and DMA snapshot. Readout is outside the loop. Its decoder accepts a slow
cadence with valid counts so the diagnostic survives the original anomaly.
The follow-up packet lives in
`agonport/build/pipe-baseline-dec03/wolf-pipe-light-attribution-r01`.
No gameplay or production source changes are selected by this diagnostic.

The focused follow-up resolved the 46-second result. The first report's
start serial was **0**, with timestamp 24,872,645 µs. The scanout ISR stores
a timestamp on the initial page and increments the serial only for a later
page change. The first fixture's two warm C3s did not establish an observed
page change at its start capture. The endpoint clock stayed anchored to
initial scanout through setup. Its final serial was 600 at 70,984,660 µs.
The new calibration started at serial 2 and 60,737,073 µs, and reached
serial 602 at 70,784,569 µs. It observed all 600 changes at **59.7164/s**.
Total host dispatch to post-run witness was 47.275 and 47.475 seconds,
respectively. The same overall runtime and almost identical final VDP
uptime support an old start timestamp, accounting for roughly 36 extra
seconds in the first displayed interval. The evidence does not identify
why the first warm commands failed to establish a page-change anchor.

The two clocks in the corrected window recorded 1,200 MOS units over
9,979 nominal PRT ms. C3 sender time summed to 16 ms across the 600
calls, with a 1 ms maximum at timer resolution, and the post-loop drain
and observation took 52 ms. Production app0 and CLI handback passed
and the scheduler released the diagnostic slot.

Require a nonzero start display serial in the gameplay scorer. Its
ordinary warm-up reaches step 60 before taking the baseline, with multiple
rendered pages. Use the exact original 30 Hz guest and renderer module
for the four trace-off/on arms, with the successful light check retained
as separate evidence. Reuse the managed root and stage the four-arm
retry under a fresh receipt series. The gameplay pipeline is unchanged.

### READ16 correction and fresh draw timing run

In the first gameplay series, the trace-off arm recorded 313 displayed
page changes over 15.487116 seconds, or 20.2103 visible FPS, and completed
255 native renders. That window includes the death effect. The following
timing arm reported `VDPL ERROR op=5 status=1` and returned to MOS before
creating a timing report. The original failure and successful control are
retained under `agonport/build/pipe-baseline-dec03/wolf-pipe-baseline-r02`.
Smith authorized recovery, the READ16 correction and another timing run.
The original lease recovered production app0, passed the normal handback
and was released.

The guest sent the loaded module handle in the D8 request's flags and
reserved bytes. Handle 2 fails the shared provider's argument check.
READ16 addresses a buffer ID and byte offset. It has no module handle.
The [fixture readout](baseline/bench.inc) now sets flags 1 and reserved 0
and leaves all updates to the tag and offset fields. Compiler generation
1470 verified the linked 17-byte request, header rejection of the old
handle-2 request, and guest RAM storage. This changes only the post-drain
readout. The same module, 30 Hz simulation and C3 path apply throughout
the four-arm retry. All packets passed offline preflight and use the
managed Wolf root with fresh evidence under
`agonport/build/pipe-baseline-dec03/wolf-pipe-baseline-r03`.

### Verified uncapped gameplay baseline

The corrected READ16 request returned all native measurements. All four
Olimex arms ran through physics step 420 and reached the same final
player pose and kill count. The first three warm-up boundaries were 60,
61 and 60 steps, with the final control also starting at 60. Simulation
was 30 Hz, render admission was uncapped, and the stock C3 path stayed
in use. The benchmark exercises gameplay with normal collision rules.
Each run lasted about 15.5 seconds between DMA endpoint stamps.
[Scores and evidence pins](baseline/RESULT.json)

| Arm | Visible page changes | Visible FPS | VDP draw mean / median / p95 / max |
| --- | ---: | ---: | ---: |
| Trace off 1 | 313 | 20.17 | — |
| Trace on 1 | 304 | 19.61 | 38.06 / 32.34 / 86.87 / 92.18 ms |
| Trace on 2 | 302 | 19.44 | 38.27 / 32.48 / 86.97 / 92.12 ms |
| Trace off 2 | 307 | 19.93 | — |

The trace-on arms delivered about 3% fewer changes per second than
the trace-off controls. Use trace-off for headline visible FPS. No
measurement-only wire requests or file writes ran inside any timed window.
The visible count includes the death-fizzle page changes. These endpoints
provide aggregate FPS, with no per-refresh distribution or presentation
cutoff margin.

The VDP brackets the direct renderer from background fill through the
final palette write. These are elapsed CCOUNT values on the same core,
converted at the firmware's nominal 240 MHz. They include synchronous
renderer resource calls and any preemption within the bracket. They
exclude guest work, page setup that precedes the render call, and the
flip. Combined, the 492 draw samples had a 32.36 ms median and 38.17 ms
mean. Of those, 184 exceeded the 33.27 ms two-refresh budget and 60
exceeded 50 ms. The trace includes 26 special whole-scene draws, so at
least 34 ordinary draws also exceeded 50 ms. These data show that the
slow draw cost itself must come down for steadier 30 Hz on this workload.
The aggregate recorder cannot attribute that cost to a particular scene
or renderer pass.

The four fixture uploads were 314,845, 20, 20 and 20 bytes. Production
VDPlet app0 was restored, verified and booted to MOS. The scheduler
released the reservation after confirming handback. This completes the
requested baseline tranche. Pipeline overlap and faster physics remain
open for review.

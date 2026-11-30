# WOLF-PERF-003 — Matched bespoke VDP and VDPlet frame benchmark

Measure the cost of rendering the same Wolf3D pose through the bespoke VDP
and the production direct-row VDPlet. Answer how long each VDP takes to draw
it, how much submission/completion adds, and how many completed frames each
path sustains. Smith authorized this task, a commit/push of its plan, and
implementation on 2026-11-05. Freeze the plan before implementation.

## Tracking and preservation

Root TODO.md owns immutable IDs WOLF-PERF-003-01 through -08. This document
specifies their requirements without a second actionable checklist. Record
completion or other disposition with evidence in the dated development log;
never renumber or reuse IDs.

## Matched fixture

Use canonical Episode 1 floor 1, zero-based tile (34,36), centered at
(34.5,36.5), x=0x228000/y=0x248000 in 16.16. Start east, rotate counterclockwise
720 degrees over 600 nominal 30 Hz quanta (20 seconds), without translation.
For indices n=1..600 use floor(720*n/600) modulo 360. Pose zero is warm-up;
pose 600 is the timed closing pose. Report revolutions 1..300 and 301..600
separately as well as pooled; retain the first revolution in the evidence.

Suppress all enemy spawns and assert zero active enemies. Pin original map,
closed doors, statics, RNG seed, view/HUD/weapon/palette settings and asset
hashes identically across both backends. Match 320x240 double-buffered mode
and the actual 256x160 world viewport. Disable music, SFX and speech during
measurement. Retain equivalent startup/asset allocation history, warm both
pages with two untimed frames, and reset diagnostic counters after warm-up.
Reuse PERF-001's canonical package transformation and verify identical pose
and world-state sequences. Do not modify production maps.

## Backends and comparison controls

A is the maintained standalone bespoke Wolf renderer selected by the normal
standalone eZ80 backend. B is the production VDPlet direct-row renderer.
Inventory exact source commits, dirty-source hashes, generated tables,
compiler versions/flags, framebuffer layout, firmware features and runtime
identities before choosing build inputs. Build both clients from the same
frozen production source; select only the backend and required transport.
Use the same assets, MOS, emulator frontend/backend and clocks where compatible.
Report differing command bytes, completion protocols and resident allocations.

Use quiet task-owned diagnostic variants: bounded RAM records and readout only
after timing, with no per-call RX/TX printing or SD traffic in timed intervals.
Freeze optimization, ESP32 clock/core, PSRAM placement and services explicitly.
Record necessary platform differences rather than attributing every difference
to VDPlet dispatch. The older noisy r2 hardware results are historical context,
not the matched B arm. Re-run B alongside A. No performance optimization is
part of the first comparison.

If render math or pixel output differs, identify that before interpreting speed.
Compare canonical geometry and low-six-bit pixels at useful separated headings
on both paths, including doors/statics/HUD. Preserve screenshots and digests;
show that both turns actually produce changing displayed views. If exact pixel
parity is not attainable, document the concrete difference and qualify the
comparison; do not silently call different scenes equivalent.

## Measurement arms and timing boundaries

| Arm | Required behavior |
| --- | --- |
| CPU capacity | Generate all 600 poses and prepare each backend's real state/serialization without per-pose UART or render backpressure. Separate shared pose work from backend-specific packing. This is an enemy-free fixture, not full populated-game CPU capacity. |
| Completed-frame capacity | Submit and complete every indexed hidden render, without intentional CPU pacing or per-frame C3. Count only completed frames; include final drain in elapsed time. Present once outside timing. This measures hidden-frame capacity, not display FPS. |
| Paced presentation | Run the same 20 nominal second timeline with one render in flight, latest-pose coalescing, normal C3 and an ordered completion fence. Record submitted/completed/presented IDs, skipped quanta and presentation intervals. The endpoint must close both turns. |

The primary VDP number is **time to draw the pose**: bracket the real renderer
entry immediately before drawing through completion of all its synchronous
framebuffer writes. State whether HUD/weapon drawing is in that call and match
it. Retain a second bracket from dispatch of the fully received frame command
through finished drawing, before reply serialization, plus any actual async
worker completion if relevant. Record core ID and raw CCOUNT; reject migration,
invalid wrap, missing/duplicate IDs and failed renders. Keep parsing, logging,
UART response and presentation waits distinguishable from drawing. Do not label
command-queue acceptance as completed rendering.

On eZ80 reuse Rally-derived PRT1 instrumentation and independent MOS ticks from
PERF-001. Record pose generation, packing, synchronous submission (including
CTS stalls), completion wait and presentation fence. Record wire byte counts.
Do not add nested or overlapping intervals. Show a simple draw-time result
first, then submission/completion and completed throughput separately.

Use finite RAM capacity, explicit overflow checks and guest-created raw output
only after measurement. Keep raw timer values and clock assumptions. Compare
PRT, MOS and independent elapsed observations; unresolved disagreement blocks
unqualified hardware milliseconds/FPS. CCOUNT-to-ms needs a verified ESP32 clock
and includes elapsed preemption. Empty/control overhead is reported without
automatic subtraction. Report mean, median, p95, maximum, complete-batch elapsed
and per-revolution values; keep observed presentation count separate from
optical refresh and ordinary-game performance.

## Qualification and finite execution

First validate source bindings, deterministic assets, backend selectors,
frame/state identity, recorder bounds, schema rejection and timer/vector cleanup
on the host. Test actual production paths and meaningful failures. Avoid tests
that merely repeat constants without checking the generated inputs or outputs.

Use canonical Pi serial-build FIFO for compilation and normal Oryx FIFO for
headless emulator execution. Follow canonical guidance in agon-dev-env/codex/
(emulator.md, bespoke-vdp-emulator.md and environment.md); do not duplicate
network recipes here. Create stopped, separate task profiles with explicit
frozen frontend/backend/MOS/module inputs and fail-closed loaders. No GUI.

Initial emulator qualification is one run per backend/arm plus one bounded
cleanup control per backend: eight invocations, each at most 300 seconds.
After all pass, the comparison cohort is A then B then B then A for each of
three arms: twelve invocations at the same bound. Freeze exact inputs and
schedule before starting each cohort. Stop on the first unexpected failure;
retain it and make a new identified revision for a necessary fix. Require
normal guest teardown, restored timer/vector, actual MOS return, ordinary host
Quit and zero backend faults. Retrieve/hash results, prove whole-host idle,
release Oryx and notify its actual successor before extended analysis.

## Deliverable and acceptance

Deliver reproducible task-owned preparation, source/artifact manifests, matched
raw records and a concise report: bespoke draw time versus VDPlet draw time,
ratio/delta, eZ80 preparation and submission costs, completed throughput, paced
regularity, scene parity, overhead and concrete confounders. Distinguish hardware
from emulator and capacity from paced presentation. Retain failures and unknowns.
Do not infer a universal VDPlet penalty from this one Wolf workload. Record
Smith's acceptance/disposition by immutable ID. This task-plan publication does
not promote unreviewed runtime binaries, profiles or later implementation.

For all Olimex bench procedures, use the sole authoritative [bench guide](/Agon/mystuff/agon-extender/docs/operations/olimex-bench/README.md).

## Indexed subtasks

- WOLF-PERF-003-10 [x] — Run Smith-requested Fab asset-loading comparison on
  reserved Oryx; same guest/assets reach fixture entry in24.846s.
  [Result](FAB-LOADING-RESULT.md); one pass,
  host and VDP implementation both differ; original stall unresolved.

- WOLF-PERF-003-11 [x] — Add visible fixture-loading breadcrumbs using the
  game's existing loading-progress mechanism. Per-asset or per transmitted
  data-chunk progress is acceptable; make ongoing loading apparent before the
  rotation starts. Keep breadcrumbs outside measured benchmark intervals and
  identify the transition into the animated fixture. r07 reconstructs stage
  text and decimal completed count on both pages from one state; Fab flip
  captures match exactly and actual total matches all470container records.
  [Result](R07-RESULT.md); old evidence preserved.

- WOLF-PERF-003-12 [x] — Resolve Smith's human-review scene/location mismatch.
  A warmup omitted INIT_LEVEL/map binding, causing the solid-wall fallback.
  r06 binds the map, passes Fab room/rotation visuals, and invalidates old A
  comparison timings. [Result](R06-RESULT.md).

- WOLF-PERF-003-13 [x] — Build the fourth combination: task-owned Fab native
  production-VDPlet source bridge, explicitly distinct from Xtensa execution.
  Exact package checked; contract checks and full600-pose/two-warmup run pass,
  with clean load/unload, zero errors/residual leases and captured room output.

- WOLF-PERF-003-14 [x] — Test all four combinations headlessly. Per Flexe
  backend: if first run passes, run at least five trials; if first run fails,
  retry it and retain both results. Report results to Smith for an interactive
  comparison if the issue persists; do not launch a GUI on his behalf.
  All12pass: Fab1/1 each, Flexe5/5 each;338retrieval hashes and actual timed
  wire/pose checks pass. [Result](FOUR-WAY-RESULT.md).

- WOLF-PERF-003-15 [x] — At the end of this arc, remind Smith: if emulator
  issues persist, hand them to Flexe and move Wolf to other useful work.
  Hardware is the game's primary target; emulator debugging must not become
  an indefinite diversion. This reminder does not itself select new Flexe work.

- WOLF-PERF-003-16 [ ] — Resolve the physical breadcrumb-fence setup abort.
  Hardware01 preserved HUD28/total409, callback-abort14 and loading-error1;
  no timing ran. Preserve ordering on both pages, instrument bounded waits for
  the same pending setup reply, qualify a changed candidate and recognize early
  setup returns in the runner. [Failure](HARDWARE-R01-RESULT.md).
  Hardware03 reproduces HUD37/418: ten timeout returns across294MOS ticks,
  phase1 afterC3; stray0x86 in serial, saved170086query intact. Root layer open.
  [New evidence](HARDWARE-R03-RESULT.md).
  [Diagnostic design](LOADING-DIAGNOSTIC-DESIGN.md)
  led to [loading04](HARDWARE-LOADING-R04.md):
  assembly/layout and five host checks pass; FIFOc5c0fb2067e2 PREPARING, actual
  incoming native/tail bound after actual MechAgon43 release; diagnostic8270
  private map/source reconciliation passes. Actual44 four loading-only passes,
  zero timeouts; restored/released, but prior render-bearing failure unproven.
  [Loading-only result](HARDWARE-LOADING-R04-RESULT.md).
  Hardware09 retains this observer across actual matched render history:
  all14loads470records/952fences/zero timeouts or recoveries pass under actual54.
  Prior intermittent cause remains unresolved; successful loads are not a repair.

- WOLF-PERF-003-17 [x] — Localize the missing FIRST native A warmup completion
  before selecting another hardware cohort. Hardware02 fourth guest completed
  loading470/timeout0 but captured no render completion, then held after its
  existing240-MOS-tick timeout. No paced sample or B result. Preserve phase/
  transport evidence; do not blindly replay or change measured wait semantics.
  Source identifies retained recorder pointer/count after buffer deletion;
  Exact native-control sanitizer regression reproduces refusal and passes six
  corrected lifecycles; hardware03 A CPU/unpaced pass after fresh admission.
  Subsequent loading abort originally prevented full600-to-next-warmup evidence;
  actual54 now passes that physical transition twice in the complete cohort.
  [Partial result](HARDWARE-R02-RESULT.md).

- WOLF-PERF-003-18 [ ] — Investigate bespoke wall-column scratch allocation,
  texture-copy and completion-call costs. Source confirms up to256 allocation
  lifecycles/frame; double-buffer drawing is synchronous and explicit flush is
  not a vsync wait. VDPlet already uses direct rows. Preserve the matched baseline;
  profile before attributing cost, then qualify separately identified candidates.
  [Source findings and staged proposal](WALL-RENDER-INVESTIGATION.md).

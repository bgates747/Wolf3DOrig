# Wolf nonblocking presentation fixture

## Active firmware for both arms

Bind both 600-pose arms to
`/Agon/mystuff/agon-vdplet/build/dev-target/firmware.bin`, SHA-256
`5cd90c56d2daf95c990b2f9a26ccdc7b59d7f6f7ddca711ae3d780755329fe8e`.
The sealed configuration enables nonblocking presentation and the shared
presentation implementation. Both arms use stock plotting. The joined
Wolf host check passed on the previous pin. The successor retained the
presentation implementation and passed VDPlet's host regression.
[Provisional target](../../../../../FIRMWARE.md) · [Earlier result](RESULT.md)

## Shared target preflight

The saved [fixture manifest](vdpl-manifest.json) is the exact reviewed
`8e1424c69c0039ff40646e63396cc855bda9862e9af6ead9a1381ffc7ac4c311`
snapshot. The fixture uses the retained foreground renderer module and
ordinary weapon plotting. Both arms require INFO 29 and common changed-page
timestamps. Arm A uses C3 and its ordered fence. Arm B requires the tagged
D8 operation 11 acquire, submit, poll, timestamp and close sequence.
[VDPlet preflight contract](/Agon/mystuff/agon-vdplet/docs/tasks/VDPL-063/DEV-TARGET-PREFLIGHT.md)

Use the guarded entry point for commissioning the template, offline preflight,
staging, and each queued forward phase. Supply the recorded template checksum
for `prepare-job` and the checksum returned by that phase for later calls.
Put the wrapper itself inside any queued batch so each dispatch checks the
live target when it starts. `PHASE` is the commissioned phase selected
for that call, such as `stage`, `install-mainboard`, or `run-a`.

```bash
FIXTURE=/Agon/mystuff/Wolf3dOrig/agonport/doc/tasks/VDPL-063/present
PIN="$FIXTURE/vdpl-manifest.json"
bash "$FIXTURE/run_job.sh" "$PIN" "$TEMPLATE" "$TEMPLATE_SHA256" prepare-job "$JOB"
bash "$FIXTURE/run_job.sh" "$PIN" "$JOB" "$JOB_SHA256" preflight "$CONFIG"
bash "$FIXTURE/run_job.sh" "$PIN" "$JOB" "$JOB_SHA256" "$PHASE" "$CONFIG" "$EVIDENCE" "$OPERATOR"
```

The wrapper runs the shared checker before the commissioned command using
`&&`. It gets the app digest and local app path from the frozen job's
`firmware.mainboard.candidate_app`. Installed-image reuse carries that
same candidate digest. The commissioned runner verifies actual reuse
evidence and custody. A failed check holds the forward phase. Compare the
reported provider and SDK changes against the fixture. Alert Smith and
keep the job stopped if a dependency changed or equivalence is uncertain.
Record compatibility evidence before replacing the saved pin and checking
again. Use the commissioned procedure for any necessary restore and handback.
The complete series uses one shared firmware snapshot and the managed
Wolf root. [Current Olimex comparison](../WOLF-OLIMEX.md)

### Host verification

The guarded preparation and offline preflight passed with a test-only job
using the current app. An incorrect digest and a wrong local app each
blocked preparation. A synthetic SDK pin change blocked a queued launch
before the runner read its config. The frozen digest alone passed the
shared checker in the installed-image reuse simulation.

On December 3, the commissioned runner at `1bb46ec6` accepted offline
preflight for a draft using both actual presentation BINs, the matched room
assets and shared app `19074207`. The operator readiness check passed on
the same checkout. The retained guests still need a commissioned exit
path. Set `run_mirror: off` only with guests that close their render
session and restore VDU 2 before the terminal line. The retained harness
prints its success line before game shutdown and waits indefinitely on
failure. The draft is for offline preflight. Its initial placement would
stage 24 fixture files totaling 5,536,396 bytes, plus the firmware image
if absent from the commissioned SD inventory.
[Bench authoring guide](/Agon/mystuff/agon-extender/docs/operations/olimex-bench/AUTHORING.md#printer-mirror-during-automated-run)

Run `.venv/bin/python -m pytest -q agonport/doc/tasks/VDPL-063/present/test_fixture.py` from the repository root. Both loops consume the recorded 600 sequence/angle pairs from actual95's fourth run. Each issues one draw per pose. The transport adapter supplies the common renderer with stock weapon plotting and releases drawing leases before submitting. The B loop encodes the tagged D8 operation 11 payload from VDPlet revision 0fb3ebf. Each request services input and simulation independently of drawable-page availability.

The synthetic display delays latch and retirement, refuses an initial submission and tests page acquisition backpressure. The checks cover all 600 ordered frame identities, the final displayed pose, input service gaps, acceptance-to-retirement waits and latch intervals in model ticks. The model represents each displayed frame by sequence and heading. Pixel equality, timing on the display clock and actual maximum input gaps require a linked guest and the shared provider.

## Timestamp integration

The guest overlay generator takes arm `a` or `b` and a fresh output filename. It transforms the exact actual95 combined guest's bench.inc. Both guests check INFO29, take a four-word coherent baseline and capture a changed serial/time per pose with actions 8–11. A retains C3 and its ordered fence. B acquires before drawing, submits after the native render reply, polls through retirement and reads the same submission's immutable timestamp using actions 6–7. Each action services the shell keyboard outside the native call. Each service pass produces one more scripted heading, up to 600. Rendering consumes these buffered headings in order, so waiting for retirement can advance the scripted simulation without dropping a pose. Independent live gameplay physics remains outside this scripted workload.

The separate latches.bin has an eight-byte baseline and 600 rows. A row starts with the LE32 serial and LE32 DMA timestamp. B also writes the submission's LE32 timestamp and two LE24 PRT tick counts (ACQUIRE through grant and accepted submission through observed retirement). The file ends with the maximum interval between serviced keyboard samples in guest PRT ticks. The decoder rejects incomplete files, skipped serials and mismatched latch observations. It handles 32-bit wrap and excludes the initial setup-to-first-frame interval. Recording all these foreground replies adds work to the measured loop in both arms. Each observation refers to row-zero DMA completion.

Six offline tests pass. The pixel test replays all 46,080,000 bytes of the PERF-021 combined renderer's retained 600-frame correctness corpus through two modeled draw/display pages for each arm. Every latched page matches the source bytes, including the final page. That corpus cycles renderer test scenes at the actual95 headings. Rendering E1L1 through the two assembled guests and the integrated provider remains a separate check.

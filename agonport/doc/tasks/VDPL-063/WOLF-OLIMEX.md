# Wolf shared-target Olimex comparisons

Smith released preparation and Olimex execution for the three Wolf
comparisons on December 3. Use the single shared provisional firmware
with the bitmap compatibility ABI and nonblocking presentation. Wolf owns
preparation, staging, scoring and handback. VDPlet owns the provider pin.
[Commissioned Olimex procedure](/Agon/mystuff/agon-extender/docs/operations/olimex-bench/README.md)
[Shared target](/Agon/mystuff/agon-vdplet/docs/DEV-TARGET.md)

- VDPL-063-WOLF-OLIMEX-01 [x] Ask VDPlet to publish a shared successor
  with the ABI 1.10 bitmap callback, capability `0x2000` and INFO 28
  capacity 16. Retain INFO 29 and tagged D8 presentation with latch
  timestamps. The request was accepted by the chat transport.

- VDPL-063-WOLF-OLIMEX-02 [x] Adapt the retained guests to the current
  runner and verify linked call order and package storage. Both
  presentation guests assembled, and the common weapon guest has the
  checked 22,461-byte input buffer. The last byte is available for
  detecting overlong input. Compiler generation 1462 was released.

- VDPL-063-WOLF-OLIMEX-03 [x] Rebound and preflighted all eight arms on
  manifest `8e1424c6` and app `5cd90c56`. The compared provider source
  retained the runtime dispatcher and SDK headers. Its additions enable
  the bitmap path. VDPlet verified the two exact retained plot modules and
  the presentation regression. The operator readiness check passed.

- VDPL-063-WOLF-OLIMEX-04 [x] Run the guarded series under the granted
  slot. Score each arm before starting the next. Preserve the first
  failure and follow the commissioned stop procedure. Restore production,
  verify handback, check in and publish the comparison. Completed. See the results below.

## Work and measurements

Run `present-a` and `present-b` on the same 600-pose room and module.
Check all 600 changed-page serials, latch timestamps, B's matching submitted
timestamps and common final display ordering. Report the latch rate,
latch intervals, maximum input gap and B's acquire and retirement waits.
The host pixel test covers the retained reference corpus. Physical timings
come from the guest's display timestamps.

Then compare the ordinary renderer with the pre-scaled crop module
(`weapon-baseline`, `weapon-crop`). Follow with stock VDU and the direct
bitmap API in A/B/B/A order. The six weapon runs use the same full-game
timing guest and cropped asset set. The previously qualified E1L1
wall/door-bypass timing input remains active for both comparisons.
Require the 1,152 demo records, 1,975 simulation steps, matched final
pose and kills, clean profile and matching per-invocation seal. Measure
completed ordered presentation rate and interval distribution, including
the logging-excluded values.

Stage a single named arm at a time in `/test/wolf3dorig`. Carry the existing
67 baseline inputs into each packet and use test-specific names for the
room states, crop asset, executable and module. Use one shared card
receipt and a fresh evidence directory for each arm. The installed app
reuse path is checked under the same lease. The last arm performs
production restoration and handback. The guests suppress persistence of
their test configuration. Reports use the commissioned numbered retention.

The first stage previews 1,045,352 fixture bytes across eight uploads.
The seven later stages preview 768,109 additional bytes altogether.
The first install also stages the 1,171,664-byte provisional app if
needed. The preview retains every existing path in the 67-file receipt.

## December 3 startup pin recovery

The first attempt stopped before payload staging because its copied
`/autoexec.txt` hash was stale. The operator exited the retained listener
and completed the commissioned recovery under the same grant. Packet
generation now reads `components.startup_sha256` from the inventory named
by the bench config. The guard compares the job's value to that record
before preflight, staging and dispatch. The withdrawn packet failed the
new offline check, and all eight regenerated packets passed with the
current shared record. The original failure and recovery remain in the
first attempt's evidence directory.

## Olimex results

All eight arms completed on December 3 on shared app `5cd90c56`.
The bench returned to production VDPlet v0.1.4-alpha on app0.
MOS responded, the listener and transfer worker were idle, and serial
handles were free. The scheduler released Wolf's reservation.
[Scores, report hashes and transfer receipts](WOLF-OLIMEX-RESULT.json)

| Test | Baseline | Candidate | Result |
| --- | ---: | ---: | --- |
| Blocking C3 vs. nonblocking presentation | 30.05724 latch FPS | 30.05724 latch FPS | Both presented 600 ordered pages. Median and p95 latch intervals were 33.270 ms. Maximum input-service gap went from 29 to 26 ms. |
| Per-frame weapon scaling vs. pre-scaled ordinary plotting | 21.32 completed FPS | 24.63 completed FPS | +15.5% across the measured window. Excluding SD logging, 21.86 to 25.34 FPS (+15.9%). |
| Stock VDU vs. direct bitmap API, forward pair | 18.00 completed FPS | 18.06 completed FPS | +0.33% across the window. |
| Stock VDU vs. direct bitmap API, reverse pair | 18.16 completed FPS | 18.20 completed FPS | +0.22% across the window. |

Weapon and bitmap run scores measure completed render fences. The
presentation pair measures hardware latch timestamps. The six weapon
runs consumed the same 1,152 inputs and 1,975 simulation steps and
ended at the same pose and kill count. The direct bitmap comparison
kept the 50 ms median and 51 ms p95 in all four runs after excluding
logging. Its small pair differences are below the drift between the
two stock controls. The cropped-weapon win is from one matched
full-game pair on the controlled wall/door-bypass replay.

The second staging attempt's zero-byte `ROOM.CFG` write completed
using four UART control records. The commissioned runner rejected
the `empty-control` receipt. Before the completed series, the
operator verified the file metadata and original terminal proof,
reconciled the shared staging receipt, exited the listener, and
verified the recovery handback. The completed series reused
`ROOM.CFG` and preserved Wolf's 67 baseline files. It uploaded
1,790,889 fixture bytes and 1,171,664 firmware bytes. The second
typed arm reused the executable, assets and module and uploaded
only a new 20-byte run tag.

The follow-up full-game 2×2 completed all four arms and verified production
handback. With cropped weapons, nonblocking presentation changed whole-window
throughput from 19.05 to 19.08 FPS and reduced logging-excluded p95 latch
interval from 66.54 to 49.91 ms.
[Full-game results](../WOLF-WEAPON-001/PLAN.md#full-game-results-on-olimex)

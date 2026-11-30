# WOLF-DEMO-002 · Capture the stock E1L1 attract-demo player path

**Stock reference completed.** Produce a repeatable stock reference that can identify the first demo input where the Agon player’s position or facing diverges. Start with the first built-in shareware demo. Smith observed that the original lines up shots, kills guards and enters the secret pushwall room. [Original observations](../WOLF-PROD-002/RESULT.md)


- WOLF-DEMO-002-01 [x] Use Oryx Manager’s existing stock DOSBox reference and the ordinary Oryx checkout for headless execution. Pin the DOS executable, WL1 data, embedded demo stream, DOSBox version and configuration. Run from a disposable copy with known clean settings. Software installation belongs to Oryx Manager.

- WOLF-DEMO-002-02 [x] Inspect the original input reader and player movement code to locate demo-record consumption and the end of player movement. Verify their addresses and coordinate widths against the installed DOS executable. Prefer an external debugger or emulator trace that reads game state while leaving the stock executable intact. If the installed setup cannot expose those values, document the missing capability before choosing an instrumented reference.

- WOLF-DEMO-002-03 [x] Capture the spawn pose before the first input. For each player update, log the demo record index and byte offset, raw controls, elapsed game tics, and X, Y and angle before and after movement. Preserve raw integers, units, angle convention and the mapping between input records and movement updates. Mark door use, shots, kills and the secret pushwall where verifiable. Send trace output to the host outside the guest simulation clock.

- WOLF-DEMO-002-04 [x] Run the same demo twice headless. Require matching ordered traces, an independently checked input count and an explicit playback-end reason. Check at least one recognizable gameplay event against stock playback. Retain the launch command, capture method, input hashes, trace schema, both raw traces and a compact checkpoint report. Record any first mismatch before using the trace as a reference.

- WOLF-DEMO-002-05 [x] Define the Agon comparison by consumed input and cumulative original demo tics. The port may apply one recorded input across several physics steps. Compare spawn first, then positions and headings at shared input boundaries. Use the regular collision-enabled port for diagnosis. If movement first differs at contact, inspect requested versus accepted displacement there. If player poses agree through a missed shot, inspect guard position and firing time. Adding Agon per-step instrumentation is a follow-on decision.

The completed Olimex collision-bypass fixture consumed 1,152 records in 1,975 port steps on all four runs. Each ended at raw X 1640295, Y 3776708, angle 166°, with zero kills. Those values provide a repeatable port checkpoint. Stock capture will establish its own path and endpoint. [Olimex results](/Agon/mystuff/agon-vdplet/build/vdpl063/wolf-olimex-r02/comparison.json)

## Approved follow-on · find the first divergence

Compare the ordinary collision-enabled E1L1 demo against the two matching stock traces before choosing a replay design. Observe the existing Agon player update, keeping its input cadence, movement, collision and action handling intact. Capture spawn and an ordered prefix of original input bytes, consumed record numbers, elapsed simulation steps/tics, and raw X/Y/heading before and after movement. Align by input and time separately. Report the earliest difference and whether it survives alignment at the end of the same input. Preserve fixed-point precision. Inspect the responsible movement path if the first difference is spatial, or the first shot and guard state if player poses remain aligned that far. Prefer a bounded offline execution of the actual Agon instructions. Identify fixture substitutions and limits explicitly. Production changes and a recorded-pose replay decision are outside this comparison.

## Checkpoint and event comparison

- WOLF-DEMO-002-06 [x] Compared the collision-enabled player path and qualified the periodic checkpoint experiment. See [Agon results](AGON-RESULT.md) and [checkpoint contract](CHECKPOINT-PLAN.md).

- WOLF-DEMO-002-07 [x] Captured the two stock clock settings and playable Alexe events. See the [event comparison](events/RESULTS.md).

- WOLF-DEMO-002-08 [ ] Collect the Olimex event trace and compare target selection, damage and game over against stock. The packet passed offline preflight and the scheduler acknowledged the reservation.

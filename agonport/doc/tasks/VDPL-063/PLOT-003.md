# Wolf resident bitmap timing fixture

The next stock-versus-typed test uses shared provider `5cd90c56`.
Wolf's typed arm requires the ABI 1.10 foreground bitmap callback,
capability `0x2000`, and INFO 28 reporting a capacity of 16 ordered
10-byte records. Both arms use the same provider.
[Current Olimex comparison](WOLF-OLIMEX.md) · [Provisional target](../../../../FIRMWARE.md)

The historical handoff below pins the original four-slot Olimex fixture.
Stock VDU plotting runs first and last. Typed bitmap plotting runs in the
middle two slots. Both paths use the same full-game eZ80 binary, all 20
prepared weapon crops, the first E1L1 attract recording and the same firmware.
[Frozen measurement plan](/Agon/mystuff/agon-vdplet/docs/tasks/VDPL-063/BITMAP-OLIMEX.md) · [Earlier pixel and loader checks](PLOT-002.md) · [Recorded result](PLOT-004.md)

## Handoff

| Item | Frozen value |
|---|---|
| Schema 3 UART fixture rows | [fixture-rows.json](/Agon/mystuff/Wolf3dOrig/agonport/build/vdpl063-weapon-physical01/packet/fixture-rows.json), SHA-256 `eb475219774cf817442503f7172e0bec3d512512ad8e77a54919ec9d98b8258d` |
| Disk directories | One per arm under `/test/vdpl063-bitmap-r01/` in the order `wolf-a1`, `wolf-b1`, `wolf-b2`, `wolf-a2` |
| Guest | `wolf.bin`, 320,742 bytes at `040000`, SHA-256 `80f787e95186a5f81b0cfaaabbd77d2450ffd7b7fcb6c08df5766cf438fd963d` |
| Stock and typed packages | Stock 21,196 bytes, typed 21,168 bytes. Both hash-identical to the offline pixel and admission tests. [Package identities](PLOT-002.md) |
| Required provider | Experimental bitmap provider `be38d68`, image SHA-256 `0b8246278340500e4f42ef7140d1ce6619c3c5e065f681e38e63a1a2f643b31b`. The typed arm requires its ABI 1.10 bitmap callback. |
| Guest watchdog and terminal markers | 300 seconds per RUN. `WOLFPLOT PASS` or `WOLFPLOT FAIL`, followed by the working directory's MOS prompt. |
| Evidence per run | Downloaded `WOLFPROF.BIN` and `WOLFEND.BIN`, plus the runner's passive `vdp-usb.bin` transcript in `run-<id>/results/`. |

The first guest output instruction sends VDU 3 at `0884D2` before profiler initialization or native work. Both arms send VDU 2 at `0883A6` after game and profiler teardown, before either marker. The linked-byte checks cover both switches and the call order around the measured game. VDPlet owns scheduling and physical execution. [Linked binary and crop checks](/Agon/mystuff/Wolf3dOrig/agonport/build/vdpl063-weapon-physical01/packet/proof.json) · [Wolf row preflight](/Agon/mystuff/Wolf3dOrig/agonport/build/vdpl063-weapon-physical01/preflight01.log)

## Work and measurement

Each run loads a fresh 20-byte tag containing a 16-byte nonce, expected package length and run ordinal. The common guest measures the actual package read, checks it against the tag and VDPL header, then uses the same byte count for upload and LOAD. Each fixture has its own working directory so config and output files are isolated. Both arms draw uncapped as the game consumes the 1,152 original three-byte input records. Completing the demo requires 1,975 fixed simulation steps. The guest checks the final input cursor, renderer return, profiler close, dropped frames and mode restoration. It writes a 48-byte terminal record containing the tag, package length, work counts, final pose and kill count.

Each counted frame ends after the C3 swap and its ordered MODE reply. The eZ80 PRT records nominal milliseconds. The decoder reports three measures.

- Whole-window FPS divides completed frames by elapsed time from the first preparation to the last completed fence. It includes intervening log writes.
- All consecutive fence intervals describe the cadence across that window, including SD pauses.
- Logging-excluded FPS, median and p95 use consecutive fence intervals within a profile block whose endpoints were free of the write cue. Summing their elapsed time weights slow frames correctly. The terminal flush and teardown happen after the last frame. VGA scanout timing would require a separate observation.

The terminal record must agree with the first block's nonce, the expected module size, frame IDs and block count. A compared pair must agree on guest identity, simulation steps, final position, angle and kills. Presentation counts may differ. A missing arm can be reported separately. The detached decoder accepts a runner evidence directory, with an optional selection such as `--arms wolf-a1 wolf-b1`. [Detached decoder](/Agon/mystuff/Wolf3dOrig/agonport/build/vdpl063-weapon-physical01/packet/score_weapon.py) · [Run identities](/Agon/mystuff/Wolf3dOrig/agonport/build/vdpl063-weapon-physical01/packet/cases.json)

The decoder's generated controls exercised different frame rates, disk gaps, both orders, stale outputs, truncated blocks, incomplete work, a missing prompt and an explicit failure. The Wolf rows passed the commissioned runner's offline preflight. Only hardware collection can establish either arm's FPS. [Decoder checks](/Agon/mystuff/Wolf3dOrig/agonport/build/vdpl063-weapon-physical01/scorer01.log)

# E1L1 combat and game-clock comparison

The original DOS executable consumed 1,055 demo inputs, killed 16 enemies, opened the secret on input 444 and died on input 1,055. The two headless DOSBox timer runs on Oryx at 12,000 and 24,000 fixed cycles produced identical pose traces and sampled actor, health and ammunition states. Each update applied four stock simulation tics. This measures the simulation clock at demo boundaries. The debugger changes elapsed host time.

The playable checkpoint guest on Alexe recorded 2,113 events with no overflow. It spent its first three rounds on the same inputs as DOS. On input 65 the DOS guard spawned at (39,61) was visible at screen x=143, exactly 24 pixels from center 119. The original requires a distance strictly below 24. It acquired no target. The port accepted the guard and reduced its health from 25 to 11. On input 72 stock selected the guard but its health remained 25. The port killed it. On input 79 stock killed the guard and the port acquired no target.

The guard spawned at (29,30) is the first of the original's 16 kills missing from the port's kill log. DOS killed that guard on input 316. Across the port's whole run there were 39 shots, 15 actor damage calls and nine kills. The player took fatal hits on inputs 804, 926, 968 and 1,023, exhausting the remaining lives on the last one. The recorded exit reason was game over. A pose-only simulation does not reproduce these playable death and restart paths.

These observations establish divergence in target eligibility even on a shared firing input. The clock difference alone does not explain the first miss. They do not isolate the contributions of projection, guard motion, prior input integration, or random draws to later misses. Alexe wall time is excluded from the hardware comparison.

The stock event files retain the debugger observations, including the original timer and raw actor data. The derived timeline uses one-based input numbers. Its elapsed_tics field labels the end of the four-tic update. Events detected by comparing snapshots occurred between observations. The guest stores the zero-based input cursor, simulation step, and MOS tick alongside each event. The opt-in instrumented guest SHA-256 is 1f8612917f4163548652b722ea551a6fbd9502b277aacbaf1070a732b98bab6f.

The two independent gun-probe runs produced byte-identical event streams at both DOSBox speeds. At inputs 308 and 316 stock selected and damaged the (29,30) guard on both shots. Alexe fired on both inputs and returned the no-target sentinel on each. The separate stock world-event run reproduced the same 1,055 poses, with 103 full-vector movement rejections (first on input 7) and 22 pickup awards (first on input 91).

## Olimex result

The same instrumented guest produced 2,113 complete events on production Extender v0.4.0. Compared record by record against Alexe, every event ID, outcome, input cursor, simulation step, pose, target, damage, HP and RNG index matched. Three fields differed somewhere in the trace: MOS tick and two projection scratch values (nx and left product). The first-to-last hardware event interval was 8,476 MOS ticks, versus 8,110 on Alexe. This interval includes playable simulation and rendering; it is not a frame-rate measurement.

Olimex damaged the first guard on input 65 and killed him on 72. It fired on both 308 and 316 without acquiring the guard at (29,30). Game over occurred during input 1,023 after nine kills. The event log was retrieved before handback. The supervisor joined its children, verified responsive MOS, neutral input, offline listener, idle transfer and free serial handles. Scheduler check-in delivery was accepted.

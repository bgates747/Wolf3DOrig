# Stock E1L1 reference

The two headless stock runs on Oryx matched byte for byte. Each trace contains the before/after pose and input for 1,055 consecutive player updates, covering 4,220 original game tics. Every after-pose matches the next before-pose. The full input stream has 1,152 records. Stock reached player death (`ex_died`, value 2) with 97 inputs still unread. Using exhaustion of the input stream as the only success criterion would misclassify this playback.

| Event | Input (1-based) | After X | After Y | Facing | Kills |
|---|---:|---:|---:|---:|---:|
| Spawn / neutral first input | 1 | 1933312 | 3768320 | 0° | 0 |
| First kill | 79 | 2417963 | 3979565 | 346° | 1 |
| Use button activates secret pushwall | 444 | 2066860 | 1468274 | 182° | 7 |
| Player dies | 1055 | 662959 | 1667988 | 278° | 16 |

The treasure counter remained zero. The trace verifies the pushwall activation and does not identify which ordinary supplies the player collected. The modified Agon run finished all 1,152 inputs with zero kills. To locate the first movement error, compare a collision-enabled Agon trace to this stock trace from spawn, aligning on consumed input and elapsed demo tics. These two runs establish the stock side only.

The first observer expected the stream to run out. After it recorded the death state and stopped receiving E1L1 updates, the operator stopped that process and retained its complete E1L1 trace. For run B the observer also stopped automatically on death. The sampling positions, input checks, pose fields and game files were identical. An earlier setup attempt ended before the demo began when a host memory mapping disappeared during discovery.

Both uncompressed JSONL files have SHA-256 `d30bce2e07f8cc5545ece46b5f3ce5a7b2e22a9cf4a4b4e37ded0160fe4ea78f`. [Run A](results/stock-a.jsonl.gz) · [Run B](results/stock-b.jsonl.gz) · [Input hashes](results/inputs.txt) · [Capture procedure and fields](stock/README.md)

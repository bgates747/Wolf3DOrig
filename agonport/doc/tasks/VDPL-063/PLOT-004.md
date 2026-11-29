# Olimex weapon plotting results

The first stock and typed runs both returned to MOS with WOLFPLOT FAIL. Both plotted the same prepared weapon crops. The captured timing favors typed plotting slightly, but the missing terminal records prevent acceptance of the matched workload.

| Captured measurement | Stock VDU | Typed plot |
|---|---:|---:|
| Completed profiled frames | 1,165 | 1,174 |
| First preparation to last fence | 65.884 s | 65.984 s |
| FPS across that window | 17.68 | 17.79 |
| FPS excluding logging intervals | 17.95 | 18.03 |
| Median / p95 interval excluding logging | 50 / 99 ms | 50 / 100 ms |

Both files passed strict WPF1 decoding with the expected run nonce, 13 complete blocks, continuous frame IDs and zero recorded discarded attempts. Each UART trace shows successful module unload. These rates count game render fences. The death effect issues additional display swaps outside that counter. Each arm had three approximately 2.5-second gaps between the death-target synchronization frame and the respawn frame. [Collected timing](/Agon/mystuff/agon-vdplet/build/vdpl063/bitmap-olimex-r01/wolf-profile-comparison.json)

Both traces show four dead-face frames, four death-target synchronization frames and three respawns. Their last profiled pose matches exactly at X 2057771, Y 3744926, facing 313 degrees during the fourth death. Wolf starts with three spare lives and allows the player to play the zero-life attempt. The next death normally returns GAME_OVER (2). The fixture requires DEMO_DONE (6) before setting its completion flag. An early return leaves that flag clear, causing FAIL before the call that creates WOLFEND.BIN. Death handling also consumes simulation time while the demo input cursor is paused, so elapsed time alone cannot establish that the recording finished. [Death handling](/Agon/mystuff/Wolf3dOrig/src/asm/wolf3d/src/wolf3d_death.inc:750) · [Fixture completion check](physical_weapon.inc#L16)

Game over is the best-supported explanation. The guest only printed a generic failure, so its actual return code, input cursor, final step count and kill count remain unknown. The observed 0.11 FPS difference comes from one failed forward pair. A future fixture should record the gameplay result and progress even on failure while preserving the full-stream pass criterion.

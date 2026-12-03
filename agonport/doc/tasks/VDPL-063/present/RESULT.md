# Offline presentation result

## Shared provisional provider

Both joined host arms passed against the sealed `19074207` source export.
Each checked 600 changed pages in order, all 46,080,000 pixel bytes, the
latch timestamps and the final display. The guest BINs and their action
envelopes matched the retained identities. The host harness drove simulated
DMA events through the provider's dispatch and graphics code. Full guest
execution and physical scanout timing remain pending. Compiler generation
1436 was released after both arms exited.
[Active firmware pin](README.md#active-firmware-for-both-arms)

## Earlier presentation provider

Both actual95 guest overlays assembled with the existing eZ80 assembler under Pi compiler checkout 1367. The linked D8 envelopes and calls in the timed loops were verified against the listings and binary bytes. A retains C3 and the ordered ingress fence. B acquires a page, draws, submits, waits for retirement, captures the latch and closes after frame 600. Both use the same 22,572-byte combined renderer module, SHA-256 `8d3d19bb74e1f2ea862b2154c038dfd23de2fd741fd1831d1880d849b5ad838b`. [Guest identities and linked calls](guests.json)

The joined test passed for both arms through the real D8 dispatcher and generated graphics path from the shared provider. The test fed the 16-byte envelope taken from each assembled guest, populated its tagged action fields, drove controlled DMA events and compared every displayed page byte with the prepared input. Each arm displayed 600 pages in order, totaling 46,080,000 checked bytes, and preserved its final page. The common changed-page serial advanced once per frame across counter wrap in the host tests. B’s submitted latch time agreed with its common timestamp. Six Python fixture tests passed, including delayed stock observations, BUSY, bad timestamp and missing-serial checks.

The linked provider BIN, ELF and map were independently hashed and matched the published identities. The firmware BIN is `88d5471eddd23b750323a32869b156c71b214198b7bab9432ba290bdcbd03456`, ELF `4f99df6ce6eb0f68866906011f5715e68b5004560e05104c85355b2324ddf5e9`, map `be04653cf7d494a45df56d9ed5bd8491abb70bb2b78ac13239ab3a75e231b5ed`.

The check runs host-compiled provider sources and injects row-completion events. Its 320×240 pixel inputs come from the retained renderer correctness corpus. Full E1L1 guest execution, live input gaps and physical scanout cadence remain unmeasured. The joined test does not execute either guest binary or the Xtensa ELF. The two builds share the same renderer and stock plotting behavior. Reproduction uses `guest.py`, `check_guest.inspect` and `build_join.py`. Set WOLF_ARM to a or b, WOLF_WIRE to the guest's 16-byte action payload and WOLF_PIXELS to the PERF-021 candidate's host-results/frames600.bin. Use a fresh scratch directory and run the joined binary once per arm.

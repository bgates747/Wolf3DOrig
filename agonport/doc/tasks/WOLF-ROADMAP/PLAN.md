# Wolf game roadmap

The original roadmap item numbers remain the subtask IDs. Scope and release conditions are carried forward from the project index.

- 12 [ ] Complete `WL_INTER.C::LevelCompleted` behavior atop the accepted
nonblocking transition lifecycle: visible time/ratio count-up, skip-to-final,
500-point par seconds, 10,000-point 100% awards, the secret-floor 15,000-point
award, original tally sounds, final score/life effects, and persistent
per-floor `LevelRatios`. Escape must retain priority while destination loading
and presentation overlap. Implementation and the 135-check intermission plus
32-case score regressions pass on the direct target. The original non-digitized
`LEVELDONE`, count tick, stage-complete, zero-ratio, and perfect-ratio sounds
are rendered offline from their authentic PC-speaker streams; the production
audio target passes 287 checks. Remaining close gate:
accept staged ordinary
count-up/skip/next-floor and secret-floor score presentation.
The residual source-order audit also corrects the completed-floor HUD: both
keys are cleared before `LevelCompleted` composes its status bar, rather than
remaining visible until destination seeding. The direct intermission target
passes 155/155 checks; this visual correction folds into the existing gate.

- 13 [ ] Replace the generic Episode 1 victory acknowledgment with the original
shareware path: in-world victory/BJ sequence, total time and eight-floor ratio
averages, Episode 1 ending/shareware text, acknowledgment, high-score handoff,
and shell return. Paid-episode death cameras/endings are out of scope. The BJ
state graph, totals arithmetic, shareware-text handoff, and target regression
are complete. The three-letter total-time verification code is intentionally
absent: it is inside `#ifndef UPLOAD` and therefore not part of the WL1
shareware configuration. Remaining close gate: staged visual acceptance of
the complete E1L9 sequence and return to the shell. The prior 40-column
ENDART1 approximation has now been replaced by an exact offline rendering of
VGAGRAPH.WL1 chunk 155: original frame art, proportional font, embedded BJ
picture, wrapping, colors, `pg N of 2` footer, and ShowArticle navigation are
carried in a reclaimable two-page `end.agnb`. The project's explicit global
Escape-to-MOS policy remains the one intentional navigation difference.

- 14 [ ] Restore the original in-game control-panel and pause flow in place of
temporary gameplay-Escape-to-MOS behavior. Support resume, end game, and an
explicit clean Quit to MOS while preserving the common asynchronous Escape,
mode-restoration, and VDPlet-teardown guarantees. The in-game panel, source
row substitutions, resume, confirmed End Game, New Game, and clean Quit paths
pass their direct shell fixture. The residual `WL_PLAY.C::CheckKeys` /
`WL_MENU.C::CP_CheckQuick` routes are now implemented for F1 help, F2/F3
save/load, F4 sound, F5 view, F6 controls, F7 end game, F8/F9 remembered-slot
quick save/load, and F10 quit. The callback-only FabGL Pause key now reproduces
the separate `WL_PLAY.C` gameplay-Pause path: authentic PAUSED art over the
drained gameplay frame, frozen IMF cursor/timing, source-correct OPL key-off silence, fresh-key
acknowledgment, continuation from the same sequencer position, and an
authoritative buffer rebuild. The residual `WL_MENU.C::CheckPause` behavior is
also implemented: while a control-panel menu owns input, Pause toggles the live
music sequencer without changing the saved Music preference or restarting its
IMF stream. F7-F10 and the two shipped message chords also
restore the source's stopped-gameplay backdrop and exact floor/menu-music
ownership rather than opening on a cleared shell surface. Direct production
evidence passes 492/492 physical-keymap/player-combat and 228/228
callback/death checks.
The menu-level Pause addition assembles in both backends. Oryx generation 236
passes all 745/745 direct production-shell checks and 236/236 callback/death
checks; the maintained host suite passes 427 tests and 10,344 subtests. Remaining close
gate: one batched visual pause/resume/page/save/load/end-game/
quit review, including callback-time F keys and F8/F9 reuse of the selected
slot. Remembered-slot F8/F9 now also reproduce the original transient
`Saving...` and named `Load Game called` surfaces; Oryx generation 177 passes
595/595 shell checks.

- 15 [ ] Implement the ten-slot save/load menu and a versioned Agon save format
which reconstructs VDP state from complete authoritative eZ80 simulation state
and rejects truncated/incompatible files safely. The transactional state image,
exact-length ten-slot MOS wrapper, 32-byte descriptions, control-panel flow,
deferred canonical-level restore, and direct eZ80 corruption/round-trip fixture
are implemented. The image also preserves the original level-entry score
checkpoint used by death/restart, and rejects checksum-consistent tile maps
whose door references could escape the staged door table. All ten transactional
direct-target save-image cases pass. The round trip now seeds active weapon
timing, a moving door/timer, a mutable static, a fractional pushwall/history,
floor ratios/secrets, and the death score checkpoint, then requires the entire
decoded/re-encoded image to remain byte-identical; Oryx generation 195 passes.
Remaining close gate: staged visual acceptance of the ten-slot menu,
overwrite/cancel/file flow, and one resumed gameplay frame.

- 16 [ ] Complete the original-facing control-panel pages: Sound, Control,
Change View, Read This/help, View Scores/End Game state, and Back to Game.
Translate or visibly disable DOS-only choices rather than misrepresent them.
The exact ten-row source order, startup/in-game substitutions, local Escape,
in-game New Game, persistent SFX toggle, real key guide, fixed-view disclosure,
and ordinary control pages are implemented. A residual archive/source audit
corrected the stale claim that the concise resident Read This page was enough:
production now renders all 41 canonical `HELPART` pages from VGAGRAPH chunk
150 with the original font, frame art, embedded graphics, wrapping, colors,
and page numbers. `ShowArticle` navigation, CORNER music, local Escape, damaged
container fallback, and complete on-exit VDP-buffer reclamation are integrated;
the 2.6 MiB page container loads only while the article is open. Host contracts
pass and both application backends assemble. The expanded production-shell
fixture passes 764/764 on Oryx generation 248. Remaining close gate: visually
review the complete article plus the other control-panel pages in the next
batched Oryx lease.

- 17 [ ] Implement the original attract loop—15-second title, 10-second
credits, 10-second high scores, and four deterministic Episode 1 demos—with
input entering the control panel and no persistent-state mutation. The three
source-timed pages, authentic credits art, input handoff, and live Back to Demo
row are implemented with direct-fixture coverage. Archive audit corrected the
stale loose-file assumption: the four canonical streams are Huffman-compressed
VGAGRAPH chunks 151-154, for maps 0/2/4/6. Deterministic extraction, generated
assembly assets, exact four-original-tic record cadence, button/weapon mapping,
local input abort, shell/gameplay lifecycle, magnitude-preserving analog motion,
and direct-target state fixtures are implemented and qualified. Remaining
close gate: a staged visual pass through all four demos, including local input
abort and return to the control panel.
Residual startup audit corrected two lifecycle errors: the attract high-score
page now leaves `INTROSONG` running instead of selecting post-game
`ROSTER_MUS`, and local demo input now enters the control panel while only
natural stream exhaustion restarts the title cycle. Oryx r21 passes 51/51
direct recorded-demo checks and 764/764 production-shell checks with the
corrections. The complete eleven-profile VDPlet-direct cohort also assembles
with them and folds into the existing visual gate.
Victory and game-over high-score completion now also rejoin that attract cycle
instead of opening the main menu directly, matching `WL_MAIN.C::DemoLoop`.

- 6 [ ] Implement music playback as a separate subsystem from the accepted
sound-effects implementation, preserving original Episode 1 title/menu,
floor, intermission, victory, and high-score assignments without coupling
simulation to playback. The canonical WL1 IMF streams are now extracted
deterministically, retimed cumulatively from 700 Hz to MOS's 120 Hz clock, and
played by a nonblocking nine-voice sequencer on VDP channels 3-11 while SFX
retain channels 0-2. Original title, menu, Read This, score, ten-floor,
intermission, victory, game-over, and return assignments are integrated;
Sound independently controls SFX and music preferences. The residual source
audit found that this persistence was process-local despite
`WL_MAIN.C::ReadConfig/WriteConfig`; item 18 now supplies durable cross-launch
persistence for the two meaningful Agon preferences.
The direct sequencer and integrated production-shell fixtures cover track
assignment, pause continuity, quick-key ownership, and first-use F8/F9
promotion on real eZ80 emulation. Remaining close gate: one
audible emulator/hardware review of representative gameplay, menu,
intermission, and victory transitions, including timbre/mix and both toggles.
The residual `WL_GAME.C::GameLoop` audit also restores the source death
boundary: floor music stops before the death turn/fizzle and restarts only
after a surviving attempt has been reseeded. The expanded direct death target
passes 248/248 checks; audible acceptance remains part of the same close gate.
The SFX provenance sweep has also replaced all nineteen generic test-pack
substitutions with their authentic AUDIOT.WL1 PC-speaker streams rendered
offline at 7 kHz. The production container now has zero generic fallback
records and 259,674 resident PCM bytes; audible hardware acceptance remains
part of this gate.

- 3b [ ] Add the reserved Agon-specific splash and presentation hook without
changing the accepted original-facing startup flow.

- 19 [ ] Present application and compatible renderer identities, educational/
noncommercial and third-party-rights disclaimers, the Author's no-rights and
no-liability statement, and accurate project/handwritten-assembly/LLM credits.

- 20 [ ] Replace the five disabled paid-episode menu slots with `YOUR EPISODE
HERE`; define and validate a versioned custom-episode manifest and durable
map/asset build-install path; ship one minimal example while leaving original
Episode 1 immutable.

- 8 [ ] Replace the requirement for a dedicated Wolf3D VDP firmware with a
loadable Wolf3D VDPlet running on the shared VDPlet runtime. The completed
feasibility study is a conditional go. Under GOLEM-057, implement and qualify
only the released bounded proof: one real freestanding module, compact mirror,
representative static DDA/sprite scene, application-owned full-frame workspace,
generic pixel publication, requested completion, and orderly teardown. Preserve
the standalone renderer as the exact oracle and rollback path. The bounded
host, pinned Oryx target proof, full-MOS headless rehearsals, bounded
error/recovery matrices, and human visual/keyboard reviews passed on
2026-10-30 for both the copied-pixel proof and the optional ABI 1.6
direct-colour-row proof. Both returned cleanly to MOS and accepted `dir` after
unload. The direct-row proof preserves exact pixels while reducing caller
workspace by 80,608 bytes (87.47%), at a measured cost of about 32.93% more
modeled RENDER transaction cycles in the bounded scene. This emulator evidence
does not imply physical acceptance or establish a production winner. The full
eZ80 production-client lifecycle also passed generation 35 with exact scene,
teardown and MOS-return evidence. Its readable Author review passed on
2026-10-31: the oracle scene rendered correctly, Enter requested orderly
unload, MOS returned to a live prompt, `dir` worked, and the exact result hash
matched. Gameplay integration, update batching, and production fizzle
migration are now implemented under item 8e; default cutover and physical
qualification remain gated work. See
`agonport/doc/wolf3d-vdplet-migration.md`.

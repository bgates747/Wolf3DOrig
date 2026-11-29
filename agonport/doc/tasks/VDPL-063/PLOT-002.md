# Wolf resident weapon plots · offline result

All 20 weapon crops matched the regular Wolf renderer pixel for pixel. An ordinary bitmap draw issued immediately afterward used the expected weapon and clip in every case. This qualifies the Wolf application adapter for a timed comparison. Uncapped FPS and display timing remain unmeasured.

## What changed

Both test modules render the same world into borrowed color rows. For an unshifted weapon, both end the color frame, release the map and workspace, check and release the read view of the prepared crop, and submit one plot. They mark the world presented after successful submission. The caller retains the resident bitmap and its pixels through the existing drawing fence. Hidden weapons and shifted palettes retain their existing rendering paths.

Arm A selects the bitmap and plots it with one stock VDU submission. Arm B passes one ten-byte little-endian record to the ABI 1.10 callback. Its two zero extents select the whole crop. The eZ80 uses the existing RUN command in both arms. [Adapter](../WOLF-WEAPON-001/prepared_weapon.inc)

| Xtensa package | ABI | Required capabilities | File bytes | Resident text | Resident data |
|---|---:|---:|---:|---:|---:|
| A · stock plot | 1.6 | 0x0105 | 21,196 | 14,140 | 11,236 |
| B · typed plot | 1.10 | 0x2105 | 21,168 | 14,112 | 11,236 |

Both use the published builder at `c96787a`, its standard `-Os` policy and the PSRAM workaround. The historical cropped control used Wolf's `-O2` builder. A timing comparison should run these two matched packages together. A SHA-256 is `0f1172c8248c308231a000ba7e45e8bc0ed850e157db7b017cd5baf799a4c1c9`. B SHA-256 is `072b8ceb9ec1a2f7b15f3f3d690983efc83f23255500804948de81b5cea35524`. A second build reproduced both byte for byte.

## What passed

- All 20 retained crops, covering shapes 416 through 435, reproduced from the original RGBA2222 weapon art. Their combined backing occupies 75,010 bytes.
- Native builds of the full Wolf module ran INIT, CONFIG, APPLY/RENDER and FINI. Against the regular renderer, both arms matched all 76,800 pixels for each of the 20 shapes with the full clip. With a clip of (155,118) through (202,171), both matched the expected weapon inside the clip and the original room outside. Every crop submission observed one completed color frame and zero outstanding leases.
- An ordinary command 3 at (151,111), issued without reselecting the weapon, changed the image and matched the expected page for all 40 shape/clip pairs. A typed batch with a malformed final extent returned ARGUMENT and left the pending list and selected bitmap intact before that follow-up.
- Both arms matched the regular renderer with the weapon hidden, with the pistol damage shift, and with the chaingun bonus shift. The shifted cases had no prepared bitmap installed. An absent required unshifted crop returned BUFFER in both arms and queued zero plots.
- The candidate provider's actual loader admitted both unmodified Xtensa packages with its linked capability mask of 0x211f. With only the bitmap capability removed, it admitted A and returned ABI for B.

The native test ran the candidate provider's actual bitmap processor method and record decoder against a host Canvas with a queued draw and explicit fence. The stock parser models the two bitmap commands Wolf uses. The test compares every completed host page to an independent oracle. Actual firmware execution, VGA scanout and timing are outside this result. Both later arms use the same provider from VDPlet revision `be38d68`, with verified BIN SHA-256 `0b8246278340500e4f42ef7140d1ce6619c3c5e065f681e38e63a1a2f643b31b` and ELF SHA-256 `2c989d05d811e03566c7345566fcc645c90b55c84586de5ac3ab98a5a4fc8148`. [Provider receipt](/Agon/mystuff/agon-vdplet/build/vdpl063/bitmap-r01/verified.json)

## Reproduction

Run the following from the Wolf checkout under an ordinary compiler lease, using a new output directory. The existing WOLF-WEAPON-001 build supplies the original art and all 20 prepared bitmaps. The driver freezes the SDK from Git and records the exact provider header and method hashes.

```sh
.venv/bin/python agonport/doc/tasks/VDPL-063/weapon_plots.py \
  agonport/build/wolf-weapon-olimex.W63pyGPD/build \
  agonport/build/wolf-plot002-repro \
  --sdk /Agon/mystuff/agon-vdplet \
  --provider-source /Agon/mystuff/agon-vdplet/build/vdpl063/bitmap-r01/candidate/firmware-src/video
```

[Evidence and package hashes](/Agon/mystuff/Wolf3dOrig/agonport/build/vdpl063-plots.uW8pLJXT/final/evidence.json) · [Stock module](/Agon/mystuff/Wolf3dOrig/agonport/build/vdpl063-plots.uW8pLJXT/final/stock/wolf_weapon.vdpl) · [Typed module](/Agon/mystuff/Wolf3dOrig/agonport/build/vdpl063-plots.uW8pLJXT/final/typed/wolf_weapon.vdpl)

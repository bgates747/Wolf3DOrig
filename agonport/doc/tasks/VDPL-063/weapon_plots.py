"""Build the matched crop modules and verify native RUN, pixels and loader admission offline."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "WOLF-WEAPON-001"))
from fullgame import PRODUCTION, prepare_module_source, prepared_image

SDK_COMMIT = "c96787aedfcc26d3f22a70aa68990b003b5e882d"
FRAME_SHA = "be4807719b88cab270207bb1adda420dce09042fc06640ae6ebf0699f09755f0"


def run(*args):
    subprocess.run(list(map(str, args)), check=True)


def digest(content):
    return hashlib.sha256(content).hexdigest()


def sdk_snapshot(repo, provider, dest):
    inputs = ["tools/build_module.py", "tools/module.exports", "src/vdplet_policy.h"]
    inputs += subprocess.check_output(["git", "-C", repo, "ls-tree", "-r", "--name-only",
                                       SDK_COMMIT, "include"], text=True).splitlines()
    for name in inputs:
        path = dest / name
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(subprocess.check_output(["git", "-C", repo, "show", f"{SDK_COMMIT}:{name}"]))
    for name in ("vdplet_bitmap_plots.h", "vdplet_image.h"):
        shutil.copyfile(provider / name, dest / "src" / name)
    runtime = (provider / "vdplet_runtime.h").read_text()
    signature = "int32_t VDUStreamProcessor::vdpletBitmapPlots("
    assert runtime.count(signature) == 1
    start = runtime.index(signature)
    end = runtime.index("\n}\n", start) + 2
    (dest / "src/provider_draw.inc").write_text(runtime[start:end] + "\n")
    return {p.relative_to(dest).as_posix(): digest(p.read_bytes()) for p in dest.rglob("*") if p.is_file()}


def prepare_crops(data):
    raw = (data / "weapons.raw").read_bytes()
    assert len(raw) == 20 * 4096 and digest(raw) == FRAME_SHA
    rectangles = []
    for i in range(20):
        x, y, w, h, pixels = prepared_image(raw[4096*i:4096*(i+1)])
        assert pixels == (data / f"weapon-{416+i}.rgba2222").read_bytes()
        rectangles.append((x, y, w, h))
    return rectangles


def package(compiler, sdk, wrapper, arm, cap):
    run(sys.executable, sdk / "tools/build_module.py", wrapper, "--output", arm,
        "--compiler", compiler, "--name", "wolf_weapon", "--capabilities", hex(cap),
        "--text-limit", 65536, "--data-limit", 16384, "--stack-limit", 2048,
        "--image-limit", 131072, "--build-id", "0x20261129")
    meta = json.loads((arm / "wolf_weapon.json").read_text())["module"]
    payload = (arm / "wolf_weapon.vdpl").read_bytes()
    minor = 10 if cap & 0x2000 else 6
    assert struct.unpack_from("<HHI", payload, 16) == (1, minor, cap)
    assert meta["compiler_target"]["psram_cache_workaround"]
    assert meta["sha256"] == digest(payload) and meta["package_bytes"] == len(payload)
    return {k: meta[k] for k in ("abi_minor", "capabilities", "package_bytes", "sha256",
                                  "resident_text_bytes", "resident_data_bytes", "relative_relocations")}


def check_frames(work, data, rectangles):
    reference = work / "reference/frames"
    empty = (reference / "-1-0-full").read_bytes()
    assert len(empty) == 320*240
    following_changed = 0
    for i, (x, y, w, h) in enumerate(rectangles):
        shape = 416 + i
        pixels = (data / f"weapon-{shape}.rgba2222").read_bytes()
        expected_full = (reference / f"{shape}-0-full").read_bytes()
        assert expected_full != empty
        for clipped in (False, True):
            tag = f"{shape}-0-" + ("clip" if clipped else "full")
            left, top, right, bottom = (155, 118, 202, 171) if clipped else (0, 0, 319, 239)
            expected = bytearray(empty)
            for row in range(top, bottom+1):
                start = 320*row + left
                stop = 320*row + right+1
                expected[start:stop] = expected_full[start:stop]
            for arm in ("stock", "typed"):
                assert (work / arm / "frames" / tag).read_bytes() == expected, (arm, tag)
            before = bytes(expected)
            for row in range(h):
                for col in range(w):
                    sx, sy = 151 + col, 111 + row
                    p = pixels[row*w + col]
                    if left <= sx <= right and top <= sy <= bottom and p & 0xc0:
                        expected[320*sy + sx] = p & 63
            following_changed += before != expected
            for arm in ("stock", "typed"):
                assert (work / arm / "frames" / (tag+"-next")).read_bytes() == expected, (arm, tag, "next")
    assert following_changed == 40, following_changed
    for tag in ("-1-0-full", "421-3-full", "433-131-full"):
        for arm in ("stock", "typed"):
            assert (work / arm / "frames" / tag).read_bytes() == (reference / tag).read_bytes(), (arm, tag)
    return {"crops": 20, "full_and_clipped_frames": 40, "changed_subsequent_draws": following_changed,
            "hidden_or_shifted_controls": 3}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path, help="existing WOLF-WEAPON-001 build with weapons.raw and the 20 crops")
    parser.add_argument("work", type=Path, help="new output directory")
    parser.add_argument("--sdk", type=Path, required=True, help="VDPlet git checkout")
    parser.add_argument("--provider-source", type=Path, required=True, help="provider directory containing plot and loader headers")
    parser.add_argument("--compiler", type=Path, default=Path.home()/".platformio/packages/toolchain-xtensa-esp32/bin/xtensa-esp32-elf-gcc")
    args = parser.parse_args()
    work, data = args.work.resolve(), args.data.resolve()
    work.mkdir()
    sdk = work / "sdk"
    pins = sdk_snapshot(args.sdk, args.provider_source, sdk)
    rectangles = prepare_crops(data)
    src = work / "source"
    src.mkdir()
    wrapper = prepare_module_source(src, rectangles)
    shim = PRODUCTION.parent / "qualification"
    (src / "qualification").symlink_to(shim, target_is_directory=True)
    flags = ["c++", "-std=c++17", "-O1", "-DWOLF3D_HOST_TEST", "-I", shim, "-I", sdk/"include",
             "-I", sdk/"src", "-I", PRODUCTION, "-I", wrapper.parent, "-include", HERE/"native_plot_host.h"]
    accessors = work / "accessors.o"
    run("cc", "-std=c11", "-I", sdk/"include", "-c", HERE/"native_accessors.c", "-o", accessors)
    fixture = work / "fixture.o"
    run(*flags, "-c", HERE/"plot_fixture.cpp", "-o", fixture)
    modules = {}
    for arm in ("reference", "stock", "typed"):
        dest = work / arm
        dest.mkdir()
        (dest / "frames").mkdir()
        module = PRODUCTION / "wolf3d_module.cpp" if arm == "reference" else wrapper
        if arm == "typed":
            module = wrapper.parent / "typed.cpp"
            module.write_text('#define WOLF_TYPED_BITMAP_PLOTS 1\n#include "wolf3d_module.cpp"\n')
        if arm != "reference":
            modules[arm] = package(args.compiler, sdk, module, dest, 0x2105 if arm == "typed" else 0x105)
        run(*flags, module, fixture, accessors, "-o", dest/"check")
        run(dest/"check", data, dest/"frames", arm)
    run("c++", "-std=c++17", "-DVDPL_BITMAP_PLOTS=1", "-I", sdk/"src", "-I", sdk/"include",
        HERE/"plot_load.cpp", "-o", work/"loader")
    run(work/"loader", work/"stock/wolf_weapon.vdpl", work/"typed/wolf_weapon.vdpl")
    checks = check_frames(work, data, rectangles)
    report = dict(sdk_commit=SDK_COMMIT, sdk_files=pins, frames_sha256=FRAME_SHA, modules=modules, checks=checks)
    (work/"evidence.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(checks), flush=True)


if __name__ == "__main__":
    main()

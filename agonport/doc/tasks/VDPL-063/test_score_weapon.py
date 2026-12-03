"""Check the detached scorer with generated records, including cleanly truncated runs."""
from pathlib import Path
import struct
import tempfile
import unittest
from score_weapon import ORDER, compare, score_arm


def little24(value):
    return value.to_bytes(3, "little")


def example(directory, label):
    index = ORDER.index(label)
    size = (21196, 21168, 21168, 21196)[index]
    tag = bytes([index+1])*16 + little24(size) + bytes([index+1])
    case = dict(tag=tag.hex(), cwd="/test/wolf/"+label, guest="guest", module=dict(bytes=size,sha256=label[5]))
    folder = directory / ("run-"+label) / "results"
    folder.mkdir(parents=True)
    prompt = (case["cwd"] + " *").encode()
    (folder/"vdp-usb.bin").write_bytes(prompt + b"RUN &040000\r\n\r\nWOLFPLOT PASS\r\n" + prompt + b"CD /\r\n/ *")
    profile = bytearray()
    interval = 10 if label[5] == "a" else 8
    for block in range(2):
        header = b"WPF1" + bytes((1,1,1,0)) + struct.pack("<HHI",4,64,block)
        profile.extend(header + (tag[:16] if not block else struct.pack("<IIII",41,62,43,60)))
        for slot in range(4):
            i = 4*block + slot
            fence = (i+1)*interval + 30*block
            rec = bytearray(64)
            rec[:3] = little24(i+1)
            for j in range(6):
                rec[3+j*3:6+j*3] = little24(fence-5+j)
            rec[42] = 0x1c + (32 if i==0 else 0) + (1 if i==3 else 0)
            rec[44] = 1
            rec[59] = slot
            profile.extend(rec)
    (folder/"WOLFPROF.BIN").write_bytes(profile)
    seal = b"WPE1" + tag + b"".join(little24(n) for n in (size,1975,8,2)) + struct.pack("<iiHH",2048,4096,35,1)
    (folder/"WOLFEND.BIN").write_bytes(seal)
    return folder, case


class WeaponScores(unittest.TestCase):
    def test_mirror_off_dispatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder, case = example(Path(tmp), ORDER[0])
            transcript = folder / "vdp-usb.bin"
            transcript.write_bytes(transcript.read_bytes().replace(b"RUN &040000", b""))
            (folder.parent / "dispatch-run.json").write_text('{"command":"RUN &040000"}')
            witness = folder.parent / "dispatch-run-mirror-witness.json"
            with self.assertRaisesRegex(ValueError, "post-RUN MOS witness"):
                score_arm(folder, case, mirror_off=True)
            witness.write_text('{"command":"VDU 65 13 10"}')
            self.assertEqual(score_arm(folder, case, mirror_off=True)["completed_presentations"], 8)

    def test_rates_and_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            arms = {name:score_arm(*example(Path(tmp), name)) for name in ORDER}
            a = arms[ORDER[0]]
            self.assertEqual(a["all_fence_intervals"]["total_ms"],100)
            self.assertEqual(a["logging_excluded_intervals"]["fps"],100)
            self.assertEqual(a["logging_excluded_intervals"]["median"],10)
            self.assertEqual(a["logging_excluded_intervals"]["p95"],10)
            self.assertEqual(a["excluded_intervals"],2)
            self.assertAlmostEqual(a["whole_measured_window_fps"],8000/105)
            self.assertEqual([p["order"] for p in compare(arms)], [list(ORDER[:2]), list(ORDER[2:])])
            self.assertEqual(compare(arms)[0]["logging_excluded_B_vs_A_percent"],25)
            arms[ORDER[1]]["work"]["kills"] = 0
            with self.assertRaisesRegex(ValueError,"Terminal simulation"):
                compare(arms)

    def test_negative_controls(self):
        changes = [
            ("WOLFPROF.BIN",lambda b: b[:16]+bytes(16)+b[32:],"another run"),
            ("WOLFPROF.BIN",lambda b: b[:-288],"counts disagree"),
            ("WOLFPROF.BIN",lambda b: b[:-1],"truncated"),
            ("WOLFPROF.BIN",lambda b: b[:88]+bytes([1])+b[89:],"Incomplete render"),
            ("WOLFEND.BIN",lambda b: b[:4]+bytes(20)+b[24:],"terminal work record"),
            ("WOLFEND.BIN",lambda b: b[:27]+little24(1974)+b[30:],"simulation work"),
            ("vdp-usb.bin",lambda b: b.split(b"PASS")[0]+b"PASS\r\n","Missing MOS"),
            ("vdp-usb.bin",lambda b: b.replace(b"PASS", b"FAIL"),"reported FAIL"),
            ("vdp-usb.bin",lambda b: b.replace(b"RUN &040000", b"RUN &080000"),"RUN"),
        ]
        for name, change, message in changes:
            with self.subTest(failure=message), tempfile.TemporaryDirectory() as tmp:
                folder, case = example(Path(tmp), ORDER[0])
                path = folder/name
                path.write_bytes(change(path.read_bytes()))
                with self.assertRaisesRegex(ValueError, message):
                    score_arm(folder,case)


if __name__ == "__main__":
    unittest.main()

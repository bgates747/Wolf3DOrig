"""Check the shared VDPlet app selected by a frozen Wolf bench job."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys


VDPLET = Path("/Agon/mystuff/agon-vdplet")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pinned-manifest", required=True, type=Path)
    parser.add_argument("--job", required=True, type=Path)
    parser.add_argument("--sha256", required=True, help="SHA-256 of the job or template")
    parser.add_argument("--config", type=Path, help="Commissioned bench config")
    args = parser.parse_args()

    try:
        raw = args.job.read_bytes()
        if hashlib.sha256(raw).hexdigest() != args.sha256:
            raise ValueError("Job differs from the supplied SHA-256")
        job = json.loads(raw)
        if args.config:
            inventory = Path(json.loads(args.config.read_text())["inventory"])
            startup = json.loads(inventory.read_text())["components"]["startup_sha256"]
            if job["preserve"]["/autoexec.txt"] != startup:
                raise ValueError("Frozen /autoexec.txt hash differs from the commissioned inventory")
        selection = job["firmware"]["mainboard"]
        if selection["method"] != "agon-flash":
            raise ValueError("Expected the commissioned Agon FLASH app selection")
        app = selection["candidate_app"]
        digest = app["sha256"]
        if not isinstance(digest, str):
            raise ValueError("Expected the frozen candidate_app.sha256 string")
        argv = [
            VDPLET / ".venv/bin/python",
            VDPLET / "tools/check_dev_target.py",
            "--pinned-manifest",
            args.pinned_manifest,
            "--job-app-sha256",
            digest,
        ]
        if "path" in app:
            if not isinstance(app["path"], str) or not app["path"]:
                raise ValueError("Expected a nonempty candidate_app.path")
            argv.extend(["--app", app["path"]])
        return subprocess.run(argv, check=False).returncode
    except (KeyError, OSError, TypeError, ValueError) as exc:
        print(f"STOP — Wolf VDPL job preflight failed. {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

"""Reuse the provider's own host qualification recipe with Wolf's application driver."""

from pathlib import Path
import argparse
import shutil
import importlib.util

HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("provider", type=Path)
parser.add_argument("export", type=Path)
parser.add_argument("scratch", type=Path)
args = parser.parse_args()
root = args.provider.resolve()
spec = importlib.util.spec_from_file_location(
    "provider_wire", root / "tests/present/check_present_wire.py"
)
provider = importlib.util.module_from_spec(spec)
spec.loader.exec_module(provider)
scratch = args.scratch.resolve()
scratch.mkdir(parents=True)
suite = scratch / "tests"
shutil.copytree(root / "tests/present", suite)
driver = suite / "check_present_wire.cpp"
helpers, entry = driver.read_text().split("int main() {", 1)
assert "static uint16_t answer(" in helpers and "check_legacy_readback();" in entry
(suite / "wire_helpers.h").write_text(
    helpers.replace("../test_readback.cpp", str(root / "tests/test_readback.cpp"))
)
shutil.copyfile(HERE / "joined.cpp", driver)
provider.TESTS = suite
provider.qualify(args.export.resolve(), True, scratch)

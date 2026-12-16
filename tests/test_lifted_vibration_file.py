"""The lift leaves the SDK's vibration file reader as lifted code (builder/crates/build-driver/src/kirby.rs LIFTED, which
hle.rs's stubbed imports leave out).

nn::hid::ParseVibrationFile and nn::hid::RetrieveVibrationValue are free functions of an OS-facing namespace, so a
game that imports them got a stub for each: the first left the file's info zeroed and the second wrote no value, and
the game played none of its .bnvib files (issue #2: no rumble in the game). Both only read the bytes they are given
and reach no system service, so they run as the SDK has them. A function of the same namespace that the runtime does
not have and that does reach the system (nn::hid::EnableVibrationNxCompatibleMode) is still stubbed, and one the
runtime has (nn::hid::SendVibrationValue) is still its HLE's.

Read from the source: the two in LIFTED, the other two not, SendVibrationValue an HLE of host/, and hle.rs's filter
reading LIFTED. What the lift then does with fake modules is build-driver's own test
(kirby::tests::the_lift_leaves_them_lifted_and_stubs_the_rest, cargo test).

    python -I -B tests/test_lifted_vibration_file.py
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PARSE = "_ZN2nn3hid18ParseVibrationFileEPNS0_17VibrationFileInfoEPNS0_26VibrationFileParserContextEPKvm"
RETRIEVE = "_ZN2nn3hid22RetrieveVibrationValueEPNS0_14VibrationValueEiPNS0_26VibrationFileParserContextE"
NX_MODE = "_ZN2nn3hid31EnableVibrationNxCompatibleModeEv"
SEND = "_ZN2nn3hid18SendVibrationValueERKNS0_21VibrationDeviceHandleERKNS0_14VibrationValueE"


def lifted():
    """build-driver's LIFTED, the imports the lift leaves as the SDK's code"""
    text = (ROOT / "builder/crates/build-driver/src/kirby.rs").read_text(encoding="utf-8")
    m = re.search(r"pub const LIFTED: \[&str; \d+\] = \[(.*?)\];", text, re.S)
    return set(re.findall(r'"([^"]+)"', m.group(1))) if m else set()


def host_hle():
    """The HLE functions host/ defines, by symbol"""
    return {m for f in sorted((ROOT / "host").glob("*.c")) for m in re.findall(r"^HLE\((\w+)\)", f.read_text(encoding="utf-8"), re.M)}


def check(what, ok):
    if not ok:
        raise SystemExit("FAIL: " + what)


def main():
    keep, hle = lifted(), host_hle()
    check("build-driver's LIFTED read", len(keep) >= 2)
    check("nn::hid::ParseVibrationFile is kept lifted", PARSE in keep and PARSE not in hle)
    check("nn::hid::RetrieveVibrationValue is kept lifted", RETRIEVE in keep and RETRIEVE not in hle)
    check("a function the runtime lacks that reaches the system is still stubbed", NX_MODE not in keep and NX_MODE not in hle)
    check("a function the runtime has is its HLE's", SEND in hle and SEND not in keep)
    rs = (ROOT / "builder/crates/build-driver/src/hle.rs").read_text(encoding="utf-8")
    check("hle.rs's stubbed imports leave LIFTED out", "!crate::kirby::LIFTED.contains(" in rs)
    print("ok: the vibration file reader stays lifted (build-driver's LIFTED, %d names)" % len(keep))


if __name__ == "__main__":
    main()

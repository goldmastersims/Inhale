"""The builder window's parser of inhale-builder's `--output json` events (packaging/gui/protocol.py): each event it
shows becomes the right one, a line of another event, another version or no JSON is a log line, and the events it reads
are ones docs/dev/reference/build-events.md lists, so an event upstream renames fails here instead of showing as a log
line in the window.

    python -I -B tests/test_packaging_protocol.py
"""
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "packaging" / "gui"))
import protocol  # noqa: E402

UNIT = '{"v":1,"type":"unit","name":"lifted_7101a2c0.ll","seconds":41.2,"result":"compiled"}'
CASES = [
    ('{"v":1,"type":"stage","stage":"compile","text":"Compiling the game"}', ("stage", ("compile", "Compiling the game"))),
    ('{"v":1,"type":"progress","stage":"compile","fraction":0.5,"overall":0.565}', ("progress", 0.565)),
    ('{"v":1,"type":"progress","stage":"shaders","fraction":0.5,"overall":1.7}', ("progress", 1.0)),
    ('{"v":1,"type":"build_progress","fraction":0.4,"seconds":610}', ("eta", 610.0)),
    ('{"v":1,"type":"build_progress","fraction":0.1,"seconds":0}', ("eta", 0.0)),
    ('{"v":1,"type":"eta","seconds":90.5}', ("eta", 90.5)),
    ('{"v":1,"type":"check","ok":true,"build":"395fc326","text":"supported (build 395fc326)"}',
     ("check", (True, "supported (build 395fc326)"))),
    ('{"v":1,"type":"check","ok":false,"build":"e0000000","text":"This is build e0000000."}',
     ("check", (False, "This is build e0000000."))),
    ('{"v":1,"type":"warning","code":"slow_disk","text":"The disk is slow."}', ("warning", "The disk is slow.")),
    ('{"v":1,"type":"error","code":"disk_full","text":"The disk is full."}\n', ("error", "The disk is full.")),
    ('{"v":1,"type":"done","folder":"/v/builds/default","seconds":812.0,"compile_seconds":530.4,"previous_seconds":null}',
     ("done", "/v/builds/default")),
    ('{"v":1,"type":"log","text":"compiling 3 of 40","level":"info"}', ("log", "compiling 3 of 40")),
    (UNIT, ("log", UNIT)),
    ('{"v":2,"type":"done","folder":"/x"}', ("log", '{"v":2,"type":"done","folder":"/x"}')),
    ('{"v":1,"type":"check","ok":"yes","text":"t"}', ("check", (False, "t"))),
    ("compiling 3 of 40", ("log", "compiling 3 of 40")),
    ("[1, 2]", ("log", "[1, 2]")),
]


def main():
    failures = []
    for line, want in CASES:
        got = protocol.parse(line)
        if got != want:
            failures.append("parse(%r) = %r, expected %r" % (line, got, want))
    doc = (ROOT / "docs" / "dev" / "reference" / "build-events.md").read_text(encoding="utf-8")
    listed = set(re.findall(r"^\| `(\w+)` \|", doc, re.M))
    missing = [k for k in protocol.KINDS if k not in listed]
    if missing:
        failures.append("build-events.md lists no %s: teach packaging/gui/protocol.py the change" % missing)
    if not re.search(r'Every event has `"v"` \(the format\'s version, now `%d`\)' % protocol.VERSION, doc):
        failures.append("build-events.md's version is not protocol.VERSION %d" % protocol.VERSION)
    for f in failures:
        print("FAIL:", f)
    print("%d cases, %d failures" % (len(CASES), len(failures)))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())

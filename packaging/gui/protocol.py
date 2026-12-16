"""One line of inhale-builder's `--output json` stdout as an event for the builder's window: the events of
docs/dev/reference/build-events.md that the window shows. Anything else is a log line. Pure: no window, no process.

    parse('{"v":1,"type":"progress","stage":"lift","fraction":0.5,"overall":0.2}') -> ("progress", 0.2)
"""
import json

# (the events the window reads, of build-events.md's table: tests/test_packaging_protocol.py checks each is there)
KINDS = ("stage", "progress", "build_progress", "eta", "check", "warning", "log", "error", "done")
VERSION = 1   # (the events' "v" the window knows: a line of another is a log line)


def _num(value, default=0.0):
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else default


def parse(line):
    """(kind, value) for one line, without its line end:

    stage       (id, text)                 progress  the whole build's fraction 0..1
    eta         seconds left, 0 unknown    check     (ok, text)
    warning     text                       error     text
    done        folder                     log       the line's text (any other event, or a line that is none)
    """
    line = line.rstrip("\r\n")
    try:
        e = json.loads(line)
    except ValueError:
        return ("log", line)
    if not isinstance(e, dict) or e.get("v") != VERSION or not isinstance(e.get("type"), str):
        return ("log", line)
    kind = e["type"]
    text = e.get("text") if isinstance(e.get("text"), str) else ""
    if kind == "stage":
        return ("stage", (str(e.get("stage", "")), text))
    if kind == "progress":
        return ("progress", min(1.0, max(0.0, _num(e.get("overall")))))
    if kind in ("build_progress", "eta"):   # (0: not known yet)
        return ("eta", _num(e.get("seconds")))
    if kind == "check":
        return ("check", (e.get("ok") is True, text))
    if kind == "warning":
        return ("warning", text)
    if kind == "error":
        return ("error", text)
    if kind == "done":
        return ("done", str(e.get("folder", "")))
    if kind == "log":
        return ("log", text)
    return ("log", line)


def eta_text(seconds):
    """A short "about N minutes left" for the window"""
    seconds = int(seconds)
    if seconds < 60:
        return "less than a minute left"
    minutes = (seconds + 30) // 60
    if minutes < 90:
        return "about %d minute%s left" % (minutes, "" if minutes == 1 else "s")
    return "about %.1f hours left" % (minutes / 60)

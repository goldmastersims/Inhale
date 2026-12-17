"""Game-free check of this game's rows' translations: every text a player sees of the kirby mod's settings
(game/mods/kirby/mod.toml: labels, help, choices, hints, lockedWhen texts) has its translation in each of the 13
languages the game ships, in the mod's own strings/ (game/mods/kirby/strings/<lang>.json, keyed by the English, as the
menu system mod keys its own), and each file holds only texts a row shows, with its placeholders kept. They are the
mod's and not the menu system mod's (game/mods/menu/strings), so that file stays upstream's: a row added there conflicts
with every one upstream adds. tests/test_i18n_complete.py checks the other mods' rows in the menu's.

    python -I -B tests/test_kirby_strings.py
"""
import json
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "game/mods/kirby"
LANGS = ("de", "es", "es-419", "fr", "it", "ja", "ko", "nl", "pl", "pt-BR", "ru", "zh-Hans", "zh-Hant")


def row_texts():
    """The texts with words of the mod's settings, in their order"""
    texts = []
    for s in tomllib.loads((MOD / "mod.toml").read_text(encoding="utf-8"))["settings"]:
        texts += [s[f] for f in ("label", "help") if isinstance(s.get(f), str)]
        for f in ("options", "hints"):
            texts += [v for v in s.get(f) or [] if isinstance(v, str)]
        texts += [e["text"] for e in s.get("lockedWhen") or []]
    return [t for t in dict.fromkeys(texts) if re.search(r"[A-Za-z]{2}", t)]


def marks(s):
    return sorted(re.findall(r"\{[!\w|]*\}|%[-+#0]*\d*(?:\.\d+)?[lhz]*[sducxgf%]", s))


def main():
    texts = row_texts()
    bad = []
    if len(texts) < 30:
        bad.append("read only %d texts from the mod's settings" % len(texts))
    files = sorted(p.stem for p in (MOD / "strings").glob("*.json"))
    if files != sorted(LANGS):
        bad.append("strings/ holds %s, not the 13 languages %s" % (files, sorted(LANGS)))
    for lang in LANGS:
        path = MOD / "strings" / (lang + ".json")
        table = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
        missing = [t for t in texts if not table.get(t)]
        if missing:
            bad.append("%s: no translation of %s" % (lang, ["%.60s" % t for t in missing]))
        stale = [t for t in table if t not in texts]
        if stale:
            bad.append("%s: texts no row shows: %s" % (lang, ["%.60s" % t for t in stale]))
        bad += ["%s: %.60r keeps not its placeholders" % (lang, t) for t, v in table.items() if marks(t) != marks(v)]
    if bad:
        raise SystemExit("FAIL:\n  " + "\n  ".join(bad))
    print("PASS: %d texts of the kirby mod's rows, each in %d languages" % (len(texts), len(LANGS)))


if __name__ == "__main__":
    sys.exit(main())

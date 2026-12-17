"""Game-free checks of packaging/recomplauncher.json, RecompLauncher's manifest (adapted from upstream's
tests/test_recomplauncher_json.py): every settings key is a setting this game shows, and its steps are inhale-builder's,
as upstream's are since its 8cc807971: the release's one program, Inhale.exe or Inhale, builds the version folder's
game folder builds/default for the profile {config}/Inhale and is what players start; the copy is this game's build; the
saves are the save folders, the profile's and where this fork's earlier packages kept them. That inhale-builder takes the
step's command line is builder/crates/inhale-builder's recomplauncher_s_build_step_is_a_command_line_it_takes.

Run with: python -I -B tests/test_recomplauncher_inhale.py
"""
import json
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))   # (python -I leaves the check's own folder off the path)
from srccut import block

MANIFEST = ROOT / "packaging" / "recomplauncher.json"


def manifest():
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def read(*parts):
    return (ROOT.joinpath(*parts)).read_text(encoding="utf-8")


def menu_keys():
    """{settings key: hidden for this game} for each setting a mod declares (game/mods/<name>/mod.toml [[settings]], since
    upstream's mod API). A mod with hook sites of its own is held back on this game's build, which they have no place in
    (game/crates/site-table/src/tables.rs, "(inhale)"): its rows never show here. The kirby mod's sites are this game's"""
    import tomllib
    keys = {}
    for path in sorted((ROOT / "game" / "mods").glob("*/mod.toml")):
        hidden = (path.parent / "sites.toml").is_file() and path.parent.name != "kirby"
        for row in tomllib.loads(path.read_text(encoding="utf-8")).get("settings", []):
            keys[row["id"]] = hidden
    return keys


class RecompLauncherInhaleTests(unittest.TestCase):
    def test_settings_are_rows_this_game_shows(self):
        m = manifest()
        self.assertEqual(m["format"], 1)
        rows = menu_keys()
        self.assertIn("frame_generation", rows)
        self.assertTrue(rows["text_speed"], "game/mods/text no longer read: Text speed is a hidden row")
        self.assertFalse(rows["depth_of_field"], "game/mods/kirby no longer read: Depth of field is shown")
        keys = {key for setting in m["settings"] for choice in setting["choices"] for key in choice["set"]}
        self.assertTrue(keys)
        self.assertEqual(keys - set(rows), set())
        # (a row hidden for this game is one its code never reads: docs/design.md, "The in-game menu")
        self.assertEqual({k for k in keys if rows.get(k)}, set())
        for setting in m["settings"]:
            for key, value in setting["defaults"].items():
                self.assertIn({key: value}, [c["set"] for c in setting["choices"]], setting["id"])

    def test_frame_generation_offers_no_fixed_multiplier(self):
        # (README, Project status: a fixed 2x and up can freeze the game for a few seconds; Auto works)
        (fg,) = [s for s in manifest()["settings"] if "frame_generation" in s["defaults"]]
        self.assertEqual(sorted(c["set"]["frame_generation"] for c in fg["choices"]), ["0", "1"])

    def test_builds_into_the_launchers_version_folder(self):
        # (RecompLauncher issue 215: the build goes to the drive the player installed to. The install folder is the version
        # folder (build_driver::play): the program, and beside it the game folder builds/default it plays. The profile is
        # {config}/Inhale: the game keeps its saves in its saves/ and its settings in settings/settings.toml, the
        # launcher's rows in settings/launcher.ini, read over it when they change (INHALE_PROFILE))
        m = manifest()
        prepare = m["prepare"]["args"]
        self.assertEqual(prepare[:1], ["build"])
        self.assertEqual(prepare[prepare.index("--game") + 1], "{input:game}")
        self.assertEqual(prepare[prepare.index("--profile") + 1], "{config}/Inhale")
        self.assertEqual(prepare[prepare.index("--output") + 1], "recomplauncher")
        self.assertNotIn("--out", prepare)
        out, profile = "{install}/builds/default", "{config}/Inhale"
        play = read("builder", "crates", "game-files", "src", "code_mods.rs")   # (build_driver::play's, since upstream's mod API)
        for const in ('BUILDS: &str = "builds"', 'DEFAULT_BUILD: &str = "default"'):
            self.assertIn(const, play)
        crate = read("builder", "crates", "launcher-profile", "src", "lib.rs")
        for const in ('SAVES: &str = "saves"', 'SETTINGS_DIR: &str = "settings"', 'SETTINGS_LAUNCHER: &str = "launcher.ini"'):
            self.assertIn(const, crate)
        self.assertEqual(m["start"]["program"], ["Inhale.exe", "Inhale"])
        self.assertEqual(m["start"]["program"], m["prepare"]["program"])
        self.assertEqual(m["start"]["args"], ["--profile", profile])
        self.assertEqual(m["prepare"]["done"], [out + "/inhale_build.json"])
        self.assertEqual(m["folders"]["game"], [{"path": out}])
        self.assertEqual(m["config"][0]["file"][0]["path"], profile + "/settings/launcher.ini")
        # (Compile shaders: Most in the step's own line, All an option after it, as upstream's manifest has them)
        self.assertEqual(prepare[-2:], ["--compile-shaders", "most"])
        self.assertEqual([o["args"] for o in m["prepare"]["options"]], [["--compile-shaders", "all"]])
        self.assertNotIn("{home}/Games", json.dumps(m))

    def test_saves_are_the_save_folders_old_and_new(self):
        # (RecompLauncher's backups copy what "saves" names: the profile's saves/save, and the save folders where this
        # fork's packages before 4 kept them, {install}/Inhale/user and the per-user place, which inhale-builder's play
        # copies into an empty profile once (build_driver::play::earlier_saves): never a whole folder)
        m = manifest()
        old = ["{install}/Inhale/user/save", "{local}/inhale/save"]
        self.assertEqual(m["saves"], ["{config}/Inhale/saves/save"] + old)
        earlier = block(read("builder", "crates", "build-driver", "src", "play.rs"), "pub fn earlier_saves(")
        self.assertIn('["Inhale", "game", "builds/default"]', earlier)
        self.assertIn('d.join("inhale")', earlier)
        self.assertEqual([f["path"] for f in m["folders"]["saves"]], ["{config}/Inhale/saves/save"] + old + ["{config}/Inhale/saves"])

    def test_build_id_is_the_builders(self):
        bid = re.search(r'^pub const BUILD: &str = "([0-9a-f]+)";', read("builder", "crates", "game-files", "src", "kirby.rs"), re.M).group(1)
        self.assertIn("SUPPORTED_BUILD: &str = crate::kirby::BUILD;", read("builder", "crates", "game-files", "src", "checks.rs"))
        # (the copy is the input game, as upstream's #2260 has it: the top-level game goes before RecompLauncher 1.0)
        m = manifest()
        self.assertNotIn("game", m)
        (game,) = m["inputs"]
        self.assertEqual((game["id"], game["role"]), ("game", "game"))
        self.assertEqual(game["formats"], [{"type": "file"}, {"type": "folder"}])
        self.assertEqual(game["check"]["nup_build_id"], bid)
        self.assertIn(bid, game["label"])
        # (no dumps: Redump and No-Intro list no .nup, and nup_build_id already refuses any other build; #33)
        self.assertNotIn("dumps", game)

    def test_exit_codes_are_plays(self):
        m = manifest()
        play = read("builder", "crates", "inhale-builder", "src", "play.rs")
        for name in ("NOT_BUILT", "FAILED"):
            code = re.search(r"pub const %s: i32 = (\d+);" % name, play).group(1)
            self.assertIn(code, m["exit_codes"])
        self.assertIn('pub const LOG: &str = "logs/inhale_update.log";', play)
        self.assertIn("builds/default/logs/inhale_update.log", m["exit_codes"]["121"])
        self.assertIn("pub const IN_USE: i32 = 123;", read("builder", "crates", "inhale-builder", "src", "single.rs"))
        self.assertIn("already running", m["exit_codes"]["123"])

    def test_prepare_has_no_version_or_timeout(self):
        # (RecompLauncher's schema refuses both since 0.90 Beta 68, which builds the game again by itself when the release
        # it installed changes: upstream's #2260. The packages carry the file as it is)
        self.assertEqual(set(manifest()["prepare"]) & {"version", "timeout"}, set())
        self.assertFalse((ROOT / "packaging" / "stamp_manifest.py").exists())

    def test_logs_folder_is_where_the_game_writes(self):
        # (RecompLauncher's guide: folders.logs is the game's log folder, opened by an action; the game writes
        # inhale_log.txt into the game folder's logs/, diagnostics/logs/ in a folder with data/: inhale-game's layout.rs)
        m = manifest()
        self.assertEqual(m["folders"]["logs"], [{"path": "{install}/builds/default/logs"}])
        self.assertIn({"id": "logs", "label": "Logs", "open": "logs"},
                      [{k: a[k] for k in ("id", "label", "open")} for a in m["actions"]])
        self.assertIn('let logs = if organized { game.join("diagnostics").join("logs") } else { game.join("logs") };',
                      read("game", "crates", "inhale-game", "src", "layout.rs"))


if __name__ == "__main__":
    unittest.main()

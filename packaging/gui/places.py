"""Where the builder's window finds inhale-builder, the profile it builds and plays, and the environments it starts
them in. inhale-builder carries its compiler and every other tool (tools.lock), so nothing else is looked for.

The program, the release's inhale-builder in a version folder (build_driver::play: the game folder builds/default and
the cache/ beside it), is:
  INHALE_BUILDER_PROGRAM    when set: the AppImage's AppRun names its copy in ~/.local/share/inhale/Inhale so
  Windows install           <install>/Inhale.exe, the gui/ folder beside it
  a source checkout         target/release/inhale-builder (cargo build --release --locked -p inhale-builder)
The profile is RecompLauncher's ({config}/Inhale, packaging/recomplauncher.json): %APPDATA%\\Inhale on Windows,
$XDG_CONFIG_HOME/Inhale (~/.config/Inhale) on Linux. A game built here and one built by the launcher are the same
profile's, with the same saves and settings.
"""
import os

GUI = os.path.dirname(os.path.abspath(__file__))
# (gui/ beside Inhale.exe in the Windows install; packaging/gui in a checkout and in the AppImage)
ROOT = os.path.dirname(GUI) if os.path.isfile(os.path.join(os.path.dirname(GUI), "Inhale.exe")) else \
    os.path.dirname(os.path.dirname(GUI))
NAMES = ("Inhale.exe", "Inhale.x86_64")   # (build_driver::play::NAMES: by these names it plays)

# (what the AppImage's runtime and its Python set, which neither the builder nor the game should take)
DROP = ("PYTHON", "APPDIR", "APPIMAGE", "ARGV0", "OWD", "TCL_LIBRARY", "TK_LIBRARY", "INHALE_BUILDER_PROGRAM")


def program(environ=None, root=ROOT, windows=None):
    """inhale-builder's path, or None when there is none"""
    environ = os.environ if environ is None else environ
    windows = os.name == "nt" if windows is None else windows
    given = environ.get("INHALE_BUILDER_PROGRAM")
    if given:
        return given if os.path.isfile(given) else None
    for p in (os.path.join(root, NAMES[0] if windows else NAMES[1]),
              os.path.join(root, "target", "release", "inhale-builder.exe" if windows else "inhale-builder")):
        if os.path.isfile(p):
            return p
    return None


def profile(environ=None, windows=None):
    """The profile folder: RecompLauncher's {config}/Inhale"""
    environ = os.environ if environ is None else environ
    windows = os.name == "nt" if windows is None else windows
    if windows:
        base = environ.get("APPDATA") or os.path.join(environ.get("USERPROFILE") or os.path.expanduser("~"), "AppData", "Roaming")
    else:
        base = environ.get("XDG_CONFIG_HOME")
        if not base or not os.path.isabs(base):
            base = os.path.join(environ.get("HOME") or os.path.expanduser("~"), ".config")
    return os.path.join(base, "Inhale")


def env(environ=None):
    """The environment inhale-builder starts in, and through it the game: as the player's own double click would give it"""
    out = {k: v for k, v in (os.environ if environ is None else environ).items() if not k.startswith(DROP)}
    out.pop("LD_LIBRARY_PATH", None)
    return out

# build-tools

Everything that builds Inhale and its builder: `tools.lock` read, its tools downloaded, checked and unpacked, a
commit's source unpacked, and the commit's `inhale-builder` compiled with what the commit pins. One copy of it for
`inhale-builder from-source`, the Inhale Launcher (which holds a copy of this folder, checked against this one) and
developers (`mise run tools`, the `build-tools` program). It downloads and runs nothing by itself: its caller does.
The format and the steps are in [releases.md](../../../docs/dev/reference/releases.md#toolslock).

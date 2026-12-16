#!/bin/bash
# The release packages built in a container (packaging/linux/Dockerfile: Ubuntu 22.04), on any distribution. Adapted from
# upstream's scripts/linux/docker.sh (9af4808f).
#
#   packaging/linux/docker.sh            deps.sh, packaging/release.sh linux, then appimage.sh -> work/pkg/dist/:
#                                        inhale-builder-<v>-linux-x64, its RecompLauncher zip, Inhale-x86_64.AppImage
#   packaging/linux/docker.sh windows    packaging/release.sh windows, then packaging/windows/build.sh -> work/pkg/dist/:
#                                        inhale-builder-<v>-windows-x64.exe, its RecompLauncher zip,
#                                        Inhale-Setup-x64.exe, Inhale-Windows-x64.zip
#   packaging/linux/docker.sh shell      a shell in the build environment
#   packaging/linux/docker.sh <command>  any other command, run in the checkout
#
# The checkout is mounted at /src and the build runs as your user, so work/pkg belongs to you. DOCKER=podman uses Podman.
# INHALE_VERSION and JOBS are passed through when set. INHALE_IMAGE names the image; one in a registry (a name with a /,
# as the release workflow gives: .github/workflows/pkg-image.yml pushes it) is pulled, and built here only when the pull
# fails.
set -euo pipefail
cd "$(dirname "$0")/../.."
DOCKER=${DOCKER:-docker}
IMAGE=${INHALE_IMAGE:-inhale-pkg-build}

if [[ $IMAGE == */* ]] && "$DOCKER" pull "$IMAGE"; then
    :
else
    [[ $IMAGE == */* ]] && echo "docker.sh: no $IMAGE to pull, building it from packaging/linux/Dockerfile" >&2
    "$DOCKER" build -t "$IMAGE" -f packaging/linux/Dockerfile packaging/linux
fi

case "${1:-}" in
    "")      CMD=(bash -c 'packaging/linux/deps.sh && packaging/release.sh linux && packaging/linux/appimage.sh') ;;
    windows) CMD=(bash -c 'packaging/release.sh windows && packaging/windows/build.sh') ;;
    shell)   CMD=(bash) ;;
    *)       CMD=("$@") ;;
esac

RUN=(run --rm --init -v "$PWD:/src" -w /src)
# (Podman keeps your user with keep-id. Rootless Docker maps the container's root to you; Docker with a root daemon needs
# your user named)
if "$DOCKER" --version 2>/dev/null | grep -qi podman; then
    RUN+=(--userns=keep-id)
elif "$DOCKER" info --format '{{.SecurityOptions}}' 2>/dev/null | grep -q rootless; then
    :
else
    RUN+=(--user "$(id -u):$(id -g)")
fi
# (SELinux enforcing: label=disable lifts the label check for this container alone)
if [ "$(cat /sys/fs/selinux/enforce 2>/dev/null)" = 1 ]; then
    RUN+=(--security-opt label=disable)
fi
[ -t 0 ] && RUN+=(-it)
for v in INHALE_VERSION JOBS; do
    [ -n "${!v:-}" ] && RUN+=(-e "$v")
done

exec "$DOCKER" "${RUN[@]}" "$IMAGE" "${CMD[@]}"

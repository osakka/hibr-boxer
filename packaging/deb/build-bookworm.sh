#!/bin/sh
# Build the hibr-retro Debian package in Debian 12 (packaging/deb/Containerfile.bookworm), rootless, from a clean copy of this
# tree: the module (against HIBR's include/, default ../hibr) and DOSBox Pure from the pinned source (a bare copy of the clone
# already in build/corework is its mirror, so nothing is fetched), then packaging/deb/build-deb.sh. Like hibr's own
# build-bookworm.sh, the image and the build are build steps with chroot isolation.
#
#   HR_HIBR_MIN=0.99.430 packaging/deb/build-bookworm.sh [outdir]      default: build/deb
set -eu
SRC=$(cd "$(dirname "$0")/../.." && pwd)
OUT=${1:-$SRC/build/deb}
HIBR=${HIBR:-$SRC/../hibr}
IMG=hibr-retro-build-bookworm
[ -d "$SRC/build/corework/dosbox_pure/.git" ] || { echo "build-bookworm: no pinned clone in build/corework (run make core once)" >&2; exit 1; }
podman image exists "$IMG" ||
	podman build --isolation chroot -q -t "$IMG" -f "$SRC/packaging/deb/Containerfile.bookworm" "$SRC/packaging/deb" > /dev/null
CTX=$(mktemp -d)
trap 'rm -rf "$CTX"' EXIT
mkdir -p "$CTX/src" "$CTX/hibr"
git -C "$SRC" archive HEAD | tar -x -C "$CTX/src"
cp -r "$HIBR/include" "$CTX/hibr/include"
git clone -q --bare "$SRC/build/corework/dosbox_pure" "$CTX/dbp.git"
cat > "$CTX/Containerfile" <<CF
FROM localhost/$IMG
COPY src /src
COPY hibr /hibr
COPY dbp.git /dbp.git
WORKDIR /src
RUN CORES_URL_dosbox_pure=file:///dbp.git make core \
 && set -- \$(grep '^dosbox_pure ' cores/PINS) && U=\${2%%,*} \
 && sed -i "s|^source: file:///dbp.git|source: \$U|" build/cores/dosbox_pure_libretro.so.build \
 && HIBR=/hibr HR_HIBR_MIN=${HR_HIBR_MIN:-} packaging/deb/build-deb.sh build/cores /out
FROM scratch
COPY --from=0 /out /
CF
mkdir -p "$OUT"
podman build --isolation chroot -q -f "$CTX/Containerfile" -o "type=local,dest=$OUT" "$CTX" > /dev/null
ls "$OUT"/*.deb

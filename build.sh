#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SOURCE="$ROOT/source"
DIST="$ROOT/dist"
BUILD="${PLOXOS_BUILD_DIR:-$ROOT/.build}"
ORIGINAL_USER="${SUDO_USER:-$(id -un)}"

if [[ ${EUID:-$(id -u)} -ne 0 ]]; then
  exec sudo -E "$0" "$@"
fi

for tool in lb xorriso mksquashfs; do
  command -v "$tool" >/dev/null || { printf 'Missing build tool: %s\n' "$tool" >&2; exit 1; }
done

mkdir -p "$BUILD" "$DIST"
cd "$BUILD"
lb clean --purge >/dev/null 2>&1 || true

lb config \
  --mode debian \
  --distribution bookworm \
  --architectures amd64 \
  --binary-images iso-hybrid \
  --debian-installer none \
  --bootloaders 'syslinux grub-efi' \
  --mirror-bootstrap 'https://deb.debian.org/debian/' \
  --mirror-chroot 'https://deb.debian.org/debian/' \
  --mirror-chroot-security 'https://security.debian.org/debian-security/' \
  --mirror-binary 'https://deb.debian.org/debian/' \
  --mirror-binary-security 'https://security.debian.org/debian-security/' \
  --archive-areas 'main contrib non-free non-free-firmware' \
  --apt-source-archives false \
  --apt-indices false \
  --linux-flavours amd64 \
  --image-name ploxOS-v1-amd64 \
  --iso-application 'ploxOS v1 Aurora' \
  --iso-publisher 'ploxOS Project' \
  --iso-volume 'PLOXOS_V1' \
  --memtest none \
  --bootappend-live 'boot=live components username=nova hostname=novaos console=tty0 console=ttyS0,115200n8'

cp -a "$SOURCE/config/." "$BUILD/config/"
chmod 0755 "$BUILD/config/hooks/normal/"*.hook.chroot
chmod 0755 "$BUILD/config/includes.chroot/usr/bin/nova-session"

lb build

isos=("$BUILD"/*.iso)
[[ -f "${isos[0]}" ]] || { printf 'Build completed without an ISO.\n' >&2; exit 1; }
install -m 0644 "${isos[0]}" "$DIST/ploxOS-v1-amd64.iso"
(cd "$DIST" && sha256sum ploxOS-v1-amd64.iso > SHA256SUMS)
chown -R "$ORIGINAL_USER:$ORIGINAL_USER" "$DIST"
printf '\nploxOS ISO: %s\n' "$DIST/ploxOS-v1-amd64.iso"
ls -lh "$DIST/ploxOS-v1-amd64.iso"

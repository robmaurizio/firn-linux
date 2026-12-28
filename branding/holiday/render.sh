#!/usr/bin/env bash
# Renders the holiday wallpapers into system_files. Needs python3 + numpy and rsvg-convert.
# Usage: branding/holiday/render.sh   (from the repo root)
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../.." && pwd)
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
declare -A PKG=([strohsterne]=FirnStrohsterne [lichterkette]=FirnLichterkette)   # Päckchen is now an illustration, see paeckchen-source-16x9.png and -21x9.jpg
for name in "${!PKG[@]}"; do
  out="$root/system_files/usr/share/wallpapers/${PKG[$name]}/contents"
  mkdir -p "$out/images"
  for size in 1920x1080 2560x1440 3440x1440 3840x2160; do
    python3 "$here/$name.py" "$tmp/$name.svg" "${size%x*}" "${size#*x}"
    rsvg-convert "$tmp/$name.svg" -o "$out/images/$size.png"
  done
  python3 "$here/$name.py" "$tmp/$name.svg" 400 225
  rsvg-convert "$tmp/$name.svg" -o "$out/screenshot.png"
done

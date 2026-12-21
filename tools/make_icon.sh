#!/bin/sh
# Makes macos/Lur.icns, the app's icon, from the drawing macos/icon.svg. The .icns is kept in the repository, so
# building the app needs none of this; run it after changing the drawing. Needs rsvg-convert, and iconutil of macOS.
#
#   tools/make_icon.sh
set -e
ROOT=$(cd "$(dirname "$0")/.." && pwd)
WORK=$(mktemp -d)
SET="$WORK/Lur.iconset"
mkdir -p "$SET"
# The sizes macOS asks an icon for, each also at twice the pixels.
for size in 16 32 128 256 512; do
  rsvg-convert -w "$size" -h "$size" -o "$SET/icon_${size}x${size}.png" "$ROOT/macos/icon.svg"
  rsvg-convert -w $((size * 2)) -h $((size * 2)) -o "$SET/icon_${size}x${size}@2x.png" "$ROOT/macos/icon.svg"
done
iconutil -c icns -o "$ROOT/macos/Lur.icns" "$SET"
rm -rf "$WORK"
echo "$ROOT/macos/Lur.icns"

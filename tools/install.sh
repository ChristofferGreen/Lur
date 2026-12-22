#!/bin/sh
# Builds Lur for macOS and installs it: PrimeStruct's compiler and backend libraries (only what changed), Lur itself,
# the app bundle with its icon, and a copy of the bundle in ~/Applications (or the folder given), in place of the one
# that was there. Run it when a feature is finished, so the installed app is the current one.
#
#   tools/install.sh [FOLDER]            (PRIMESTRUCT=path/to/PrimeStruct to use another checkout)
set -e
ROOT=$(cd "$(dirname "$0")/.." && pwd)
PRIMESTRUCT=${PRIMESTRUCT:-$ROOT/external/PrimeStruct}
BUILD=${PRIMESTRUCT_BUILD:-$PRIMESTRUCT/build-release}
DEST=${1:-$HOME/Applications}
cd "$ROOT"
[ -f "$BUILD/build.ninja" ] || cmake -S "$PRIMESTRUCT" -B "$BUILD" -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build "$BUILD" --target primec primec_ui_appkit_lib primec_ui_highlight_lib
# Build the macOS backend explicitly to out/appkit/lur (separate from headless out/headless/lur).
"$BUILD/primec" build . --option backend=appkit --option primestruct="$PRIMESTRUCT" --option build_dir="$BUILD"
tools/bundle.sh > /dev/null

# The new bundle is copied next to the old one and then takes its place, so a copy that fails leaves the old one.
mkdir -p "$DEST"
rm -rf "$DEST/.Lur.app.new"
ditto "$ROOT/out/Lur.app" "$DEST/.Lur.app.new"
rm -rf "$DEST/Lur.app"
mv "$DEST/.Lur.app.new" "$DEST/Lur.app"
# Tell macOS of the app as it is now (its icon, for one), so the Finder and Spotlight need no time to notice.
touch "$DEST/Lur.app"
REGISTER=/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister
[ -x "$REGISTER" ] && "$REGISTER" -f "$DEST/Lur.app" 2>/dev/null || true
echo "installed $DEST/Lur.app"
if pgrep -f "$DEST/Lur.app/Contents/MacOS/lur" > /dev/null 2>&1; then
  echo "Lur is running: quit it and open it again to use this build."
fi

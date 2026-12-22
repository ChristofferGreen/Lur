#!/bin/sh
# Wraps out/appkit/lur in out/Lur.app with macos/Info.plist and the icon macos/Lur.icns, so macOS treats it as an app (menu
# bar name, icon, local network access for Plex and Jellyfin over http). tools/install.sh builds, bundles and
# installs in one step.
#
#   external/PrimeStruct/build-release/primec build . && tools/bundle.sh && open out/Lur.app
set -e
ROOT=$(cd "$(dirname "$0")/.." && pwd)
APP="$ROOT/out/Lur.app"
rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"
cp "$ROOT/out/appkit/lur" "$APP/Contents/MacOS/lur"
cp "$ROOT/macos/Info.plist" "$APP/Contents/Info.plist"
cp "$ROOT/macos/Lur.icns" "$APP/Contents/Resources/Lur.icns"
codesign --force --sign - "$APP" 2>/dev/null || true
echo "$APP"

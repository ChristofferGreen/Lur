#!/bin/sh
# Builds Lur against PrimeStruct's headless backend and plays a scripted session over the demo library, writing each
# snapshot as SVG and PNG to out/renders (docs: external/PrimeStruct/docs/architecture/NativeUiPlan.md section 20).
#
#   tools/render.sh                      (PRIMESTRUCT=path/to/PrimeStruct to use another checkout)
set -e
ROOT=$(cd "$(dirname "$0")/.." && pwd)
PRIMESTRUCT=${PRIMESTRUCT:-$ROOT/external/PrimeStruct}
BUILD=${PRIMESTRUCT_BUILD:-$PRIMESTRUCT/build-release}
CXX_FLAG=${LUR_CXX_FLAG:-}
cd "$ROOT"
"$BUILD/primec" build . --option backend=headless --option primestruct="$PRIMESTRUCT" --option build_dir="$BUILD" \
  --option cxx_flag="$CXX_FLAG"
[ -d test/library ] || python3 tools/make_demo_library.py test/library
rm -rf out/render-data out/renders
python3 tools/make_demo_state.py out/render-data test/library
python3 tools/make_demo_servers.py out/fixtures test/library

# Rows of the playlist start at y 428 and are 36 points high; the art is at (12, 38), 160 square.
PLAY_THIRD="down:300:518:1;up:300:518:1;down:300:518:2;up:300:518:2"
NEXT_VIZ="down:153:179;up:153:179"
PREFS="pref:sourcePlex=1;pref:sourceJellyfin=1;plist:shownPlaylist=plex-900"
PREFS="$PREFS;plist:plexUrl=http://plex.demo:32400;plist:plexToken=demo"
PREFS="$PREFS;plist:jellyfinUrl=http://jellyfin.demo:8096;plist:jellyfinKey=demo"
# Signed in to Last.fm as the demo listener, with the demo API account of serve_demo_servers.py.
PREFS="$PREFS;plist:lastfmKey=0123456789abcdef0123456789abcdef;plist:lastfmSecret=fedcba9876543210fedcba9876543210"
PREFS="$PREFS;plist:lastfmSession=demo-session-key;plist:lastfmUser=demo-listener"
SCRIPT="$PREFS;tick:2;snap:00-start;$PLAY_THIRD;tick:45;snap:01-playing"
SCRIPT="$SCRIPT;move:90:110;tick:8;snap:02-art-hover"
SCRIPT="$SCRIPT;$NEXT_VIZ;tick:20;snap:03-art-spectrum;$NEXT_VIZ;tick:20;snap:04-art-halo"
SCRIPT="$SCRIPT;$NEXT_VIZ;tick:20;snap:05-oscilloscope;$NEXT_VIZ;tick:20;snap:06-analyser;$NEXT_VIZ"
SCRIPT="$SCRIPT;move:400:150;move:300:228;tick:4;snap:07-seek-hover;move:400:150"
SCRIPT="$SCRIPT;down:275:314;up:275:314;tick:2;snap:08-picker;down:20:880;up:20:880"
SCRIPT="$SCRIPT;down:521:347;up:521:347;tick:2;snap:09-menu;down:20:880;up:20:880"
SCRIPT="$SCRIPT;down:100:792;up:100:792;tick:2;snap:10-albums"
SCRIPT="$SCRIPT;down:504:275;up:504:275;tick:2;snap:11-collapsed"
# The Sources window (Settings…, command 1) is the second canvas; its second field is the Plex address.
SCRIPT="$SCRIPT;command:1;canvas:2;focus:2;tick:2;snap:12-sources"
# Forget the Plex server (its button is a row lower while the card lists the server's two music libraries) and sign
# in to Plex instead: the demo account has three servers to choose from.
SCRIPT="$SCRIPT;down:340:304;up:340:304;tick:2;down:420:276;up:420:276;tick:60;move:200:192;tick:1;snap:13-plex-servers"
SCRIPT="$SCRIPT;quit"

mkdir -p out/renders
# The music folder is named from here (the script runs in $ROOT), so the Sources window shows no path of this machine.
PS_UI_HTTP_FIXTURES="$ROOT/out/fixtures" PS_UI_DATA_DIR="$ROOT/out/render-data" PS_UI_MUSIC_DIR="test/library" PS_UI_CANVAS_SNAPSHOTS="$ROOT/out/renders" \
  PS_UI_CANVAS_SCRIPT="$SCRIPT" ./out/lur
for svg in out/renders/*.svg; do
  rsvg-convert --zoom 2 -o "${svg%.svg}.png" "$svg"
done
ls out/renders

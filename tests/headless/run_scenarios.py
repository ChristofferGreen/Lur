#!/usr/bin/env python3
"""Automated headless scenario and SVG-assertion suite for Lur.

Uses only the Python standard library. Splits the monolithic render script into
independent, isolated scenarios so state or coordinate failures in one view
cannot cascade into others.

Environment variables:
    PRIMESTRUCT        Path to PrimeStruct checkout (default: external/PrimeStruct)
    PRIMESTRUCT_BUILD  Path to PrimeStruct build directory (default: $PRIMESTRUCT/build-release)
    LUR_CXX_FLAG       Optional extra C++ flag passed to primec build

Usage:
    python3 tests/headless/run_scenarios.py [--no-build]
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BINARY = ROOT / "out" / "headless" / "lur"
LIBRARY_DIR = ROOT / "fixtures" / "library"
DATA_DIR = ROOT / "out" / "render-data"
FIXTURES_DIR = ROOT / "out" / "fixtures"

# Shared initial preferences and interaction macros matching tools/render.sh.
# Rows of the playlist start at y 428 and are 36 points high; the art is at (12, 38), 160 square.
PREFS = (
    "pref:sourcePlex=1;pref:sourceJellyfin=1;plist:shownPlaylist=plex-900;"
    "plist:plexUrl=http://plex.demo:32400;plist:plexToken=demo;"
    "plist:jellyfinUrl=http://jellyfin.demo:8096;plist:jellyfinKey=demo"
)
PLAY_THIRD = "down:300:518:1;up:300:518:1;down:300:518:2;up:300:518:2"
NEXT_VIZ = "down:153:179;up:153:179"

TIME_RE = re.compile(r"^\d{2}:\d{2}$")


class AssertionFailure(Exception):
    pass


def assert_true(cond, message):
    if not cond:
        raise AssertionFailure(message)


def parse_svg_texts(svg_path):
    assert_true(svg_path.is_file(), f"missing snapshot: {svg_path.name}")
    tree = ET.parse(svg_path)
    texts = []
    for elem in tree.getroot().iter():
        if elem.tag.split("}")[-1] == "text":
            text = "".join(elem.itertext()).strip()
            if text:
                texts.append(text)
    return texts


def read_svg(svg_path):
    assert_true(svg_path.is_file(), f"missing snapshot: {svg_path.name}")
    raw = svg_path.read_bytes()
    assert_true(len(raw) > 0, f"empty snapshot: {svg_path.name}")
    return raw


def assert_contains_all(texts, expected, label):
    joined = "\n".join(texts)
    missing = [item for item in expected if item not in joined]
    assert_true(not missing, f"{label}: missing expected text(s): {missing}")


def assert_contains_none(texts, forbidden, label):
    joined = "\n".join(texts)
    present = [item for item in forbidden if item in joined]
    assert_true(not present, f"{label}: unexpected text(s) still present: {present}")


def run_script(snap_dir, data_dir, script):
    env = os.environ.copy()
    env["PS_UI_HTTP_FIXTURES"] = str(FIXTURES_DIR)
    env["PS_UI_DATA_DIR"] = str(data_dir)
    env["PS_UI_MUSIC_DIR"] = "fixtures/library"
    env["PS_UI_CANVAS_SNAPSHOTS"] = str(snap_dir)
    env["PS_UI_CANVAS_SCRIPT"] = f"{script};quit"
    proc = subprocess.run(
        [str(BINARY)],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert_true(
        proc.returncode == 0,
        f"headless binary exited {proc.returncode}: {(proc.stderr or proc.stdout).strip()}",
    )


def scenario_start_and_playback(snap_dir, data_dir):
    script = f"{PREFS};tick:2;snap:00-start;{PLAY_THIRD};tick:45;snap:01-playing"
    run_script(snap_dir, data_dir, script)

    start_texts = parse_svg_texts(snap_dir / "00-start.svg")
    assert_contains_all(
        start_texts,
        ["No track", "Pick a track to play", "Deep Focus", "11 tracks · 52:12", "Living Room NAS"],
        "00-start",
    )

    playing_texts = parse_svg_texts(snap_dir / "01-playing.svg")
    assert_contains_all(
        playing_texts,
        [
            "Weightless, Mostly",
            "Mira Sundqvist — Low Orbit Lullabies",
            "2024",
            "FLAC",
            "Ambient Pop",
            "03/11",
            "Direct Play",
            "05:18",
            "Playing · 11 tracks · 52:12",
        ],
        "01-playing",
    )
    times = [t for t in playing_texts if TIME_RE.match(t)]
    assert_true(len(times) >= 2, f"01-playing: expected elapsed and duration times, got {times}")
    assert_true("00:01" in times or any(t != "05:18" for t in times), f"01-playing: missing elapsed time in {times}")


def scenario_visualisers(snap_dir, data_dir):
    script = (
        f"{PREFS};tick:2;{PLAY_THIRD};tick:45;"
        f"move:90:110;tick:8;snap:02-art-hover;"
        f"{NEXT_VIZ};tick:20;snap:03-art-spectrum;"
        f"{NEXT_VIZ};tick:20;snap:04-art-halo;"
        f"{NEXT_VIZ};tick:20;snap:05-oscilloscope;"
        f"{NEXT_VIZ};tick:20;snap:06-analyser"
    )
    run_script(snap_dir, data_dir, script)

    expected = [
        ("02-art-hover.svg", "ALBUM ART"),
        ("03-art-spectrum.svg", "ART + SPECTRUM"),
        ("04-art-halo.svg", "ART + HALO"),
        ("05-oscilloscope.svg", "OSCILLOSCOPE"),
        ("06-analyser.svg", "SPECTRUM ANALYSER"),
    ]
    payloads = {}
    for filename, label in expected:
        path = snap_dir / filename
        raw = read_svg(path)
        texts = parse_svg_texts(path)
        assert_contains_all(texts, [label], filename)
        payloads[filename] = raw

    unique_count = len(set(payloads.values()))
    assert_true(
        unique_count == len(expected),
        f"expected {len(expected)} distinct visualiser SVGs, got {unique_count}",
    )


def scenario_seek_hover(snap_dir, data_dir):
    script = (
        f"{PREFS};tick:2;{PLAY_THIRD};tick:45;"
        f"move:400:150;tick:2;snap:base;"
        f"move:300:228;tick:4;snap:07-seek-hover"
    )
    run_script(snap_dir, data_dir, script)

    base_texts = parse_svg_texts(snap_dir / "base.svg")
    hover_texts = parse_svg_texts(snap_dir / "07-seek-hover.svg")
    base_raw = read_svg(snap_dir / "base.svg")
    hover_raw = read_svg(snap_dir / "07-seek-hover.svg")

    assert_true(hover_raw != base_raw, "seek hover SVG did not change from baseline")
    added = [t for t in hover_texts if t not in base_texts]
    time_tooltips = [t for t in added if TIME_RE.match(t)]
    assert_true(
        bool(time_tooltips),
        f"07-seek-hover: expected a MM:SS seek tooltip to appear, added texts={added}",
    )


def scenario_playlist_picker_and_menu(snap_dir, data_dir):
    script = (
        f"{PREFS};tick:2;{PLAY_THIRD};tick:45;"
        f"down:275:314;up:275:314;tick:2;snap:08-picker;"
        f"down:20:880;up:20:880;tick:1;"
        f"down:521:347;up:521:347;tick:2;snap:09-menu"
    )
    run_script(snap_dir, data_dir, script)

    picker_texts = parse_svg_texts(snap_dir / "08-picker.svg")
    assert_contains_all(
        picker_texts,
        [
            "Living Room NAS · 1",
            "PLAYING",
            "Deep Focus",
            "Media PC · 1",
            "Late Night",
            "On this Mac · 3",
            "Sunday Mor",
            "Road Trip",
            "Kitchen Rad",
        ],
        "08-picker",
    )

    menu_texts = parse_svg_texts(snap_dir / "09-menu.svg")
    assert_contains_all(
        menu_texts,
        ["New Playlist", "Rename…", "Duplicate", "Delete Playlist"],
        "09-menu",
    )


def scenario_sources_panel_and_collapse(snap_dir, data_dir):
    script = (
        f"{PREFS};tick:2;{PLAY_THIRD};tick:45;snap:base;"
        f"down:100:792;up:100:792;tick:2;snap:10-albums;"
        f"down:504:275;up:504:275;tick:2;snap:11-collapsed"
    )
    run_script(snap_dir, data_dir, script)

    base_texts = parse_svg_texts(snap_dir / "base.svg")
    albums_texts = parse_svg_texts(snap_dir / "10-albums.svg")
    collapsed_texts = parse_svg_texts(snap_dir / "11-collapsed.svg")

    assert_contains_all(
        albums_texts,
        ["The Fennel Collective", "Juno Halvorsen", "Kodiak Drift", "2 albums"],
        "10-albums",
    )
    assert_true(
        len(read_svg(snap_dir / "10-albums.svg")) > len(read_svg(snap_dir / "base.svg")),
        "10-albums: expected SVG to grow when albums tree is expanded",
    )
    assert_contains_all(base_texts, ["SOURCES", "Deep Focus"], "base")

    assert_contains_none(
        collapsed_texts,
        ["SOURCES", "Deep Focus", "Living Room NAS", "The Fennel Collective"],
        "11-collapsed",
    )
    assert_true(
        len(collapsed_texts) < len(base_texts) // 2,
        f"11-collapsed: expected far fewer text elements after collapse ({len(collapsed_texts)} vs {len(base_texts)})",
    )


def scenario_settings_and_plex_servers(snap_dir, data_dir):
    script = (
        f"{PREFS};tick:2;"
        f"command:1;canvas:2;focus:2;tick:2;snap:12-sources;"
        f"down:340:304;up:340:304;tick:2;down:420:276;up:420:276;tick:60;move:200:192;tick:1;snap:13-plex-servers"
    )
    run_script(snap_dir, data_dir, script)

    sources_texts = parse_svg_texts(snap_dir / "12-sources.svg")
    assert_contains_all(
        sources_texts,
        [
            "Local files",
            "Plex",
            "Jellyfin",
            "Living Room NAS",
            "Media PC",
            "Music",
            "Electronic",
            "FORGET",
            "Playback",
            "Play on double-click",
            "Start playing when double-clicking items in Sources to add them to a playlist.",
        ],
        "12-sources",
    )

    plex_texts = parse_svg_texts(snap_dir / "13-plex-servers.svg")
    assert_contains_all(
        plex_texts,
        [
            "3 servers on your Plex account",
            "Living Room NAS",
            "Studio Mac mini",
            "Cabin",
            "Shared by Ann",
            "Yours · offline",
        ],
        "13-plex-servers",
    )


def scenario_sources_double_click_album_and_track(snap_dir, data_dir):
    album_data = snap_dir.parent / "data-album"
    track_data = snap_dir.parent / "data-track"
    shutil.copytree(data_dir, album_data)
    shutil.copytree(data_dir, track_data)

    # Case 1: Default playOnDoubleClick (true) + double-click album -> adds collapsible album entry and plays.
    album_script = (
        f"{PREFS};tick:2;"
        f"down:100:768;up:100:768;tick:2;"
        f"down:200:792:1;up:200:792:1;down:200:792:2;up:200:792:2;tick:30;"
        f"snap:dbl-album"
    )
    run_script(snap_dir, album_data, album_script)

    album_texts = parse_svg_texts(snap_dir / "dbl-album.svg")
    assert_contains_all(
        album_texts,
        ["Album · Juno Halvorsen", "Shipping Forecast", "Server playlists are read-only; added"],
        "dbl-album",
    )
    assert_contains_none(album_texts, ["No track"], "dbl-album")

    # Case 2: playOnDoubleClick=0 + double-click individual track -> adds single track entry and does NOT play.
    track_script = (
        f"{PREFS};pref:playOnDoubleClick=0;tick:2;"
        f"down:100:768;up:100:768;tick:2;"
        f"down:58:792;up:58:792;tick:2;"
        f"down:200:813:1;up:200:813:1;down:200:813:2;up:200:813:2;tick:10;"
        f"snap:dbl-track"
    )
    run_script(snap_dir, track_data, track_script)

    track_texts = parse_svg_texts(snap_dir / "dbl-track.svg")
    assert_contains_all(
        track_texts,
        ["No track", "Shipping Forecast", "Juno Halvorsen · Coastline Radio", "Server playlists are read-only; added"],
        "dbl-track",
    )
    assert_contains_none(track_texts, ["Album · Juno Halvorsen"], "dbl-track")


SCENARIOS = [
    ("start_and_playback", scenario_start_and_playback),
    ("visualisers", scenario_visualisers),
    ("seek_hover", scenario_seek_hover),
    ("playlist_picker_and_menu", scenario_playlist_picker_and_menu),
    ("sources_panel_and_collapse", scenario_sources_panel_and_collapse),
    ("settings_and_plex_servers", scenario_settings_and_plex_servers),
    ("sources_double_click_album_and_track", scenario_sources_double_click_album_and_track),
]


def build_headless(primestruct, build_dir, cxx_flag):
    cmd = [
        str(build_dir / "primec"),
        "build",
        ".",
        "--option",
        "backend=headless",
        "--option",
        f"primestruct={primestruct}",
        "--option",
        f"build_dir={build_dir}",
        "--option",
        f"cxx_flag={cxx_flag}",
    ]
    subprocess.run(cmd, cwd=ROOT, check=True)


def prepare_fixtures():
    if not LIBRARY_DIR.is_dir():
        subprocess.run(
            [sys.executable, str(ROOT / "tools" / "make_demo_library.py"), "fixtures/library"],
            cwd=ROOT,
            check=True,
        )
    shutil.rmtree(DATA_DIR, ignore_errors=True)
    subprocess.run(
        [sys.executable, str(ROOT / "tools" / "make_demo_state.py"), "out/render-data", "fixtures/library"],
        cwd=ROOT,
        check=True,
    )
    subprocess.run(
        [sys.executable, str(ROOT / "tools" / "make_demo_servers.py"), "out/fixtures", "fixtures/library"],
        cwd=ROOT,
        check=True,
    )


def main():
    parser = argparse.ArgumentParser(description="Run Lur headless SVG assertion scenarios.")
    parser.add_argument("--no-build", action="store_true", help="Skip building out/headless/lur")
    args = parser.parse_args()

    primestruct = Path(os.environ.get("PRIMESTRUCT", str(ROOT / "external" / "PrimeStruct")))
    build_dir = Path(os.environ.get("PRIMESTRUCT_BUILD", str(primestruct / "build-release")))
    cxx_flag = os.environ.get("LUR_CXX_FLAG", "")

    if not args.no_build:
        build_headless(primestruct, build_dir, cxx_flag)
    elif not BINARY.is_file():
        print(f"FAIL: --no-build passed but {BINARY} does not exist", file=sys.stderr)
        return 1

    prepare_fixtures()

    failed = 0
    for name, fn in SCENARIOS:
        with tempfile.TemporaryDirectory(prefix=f"lur-headless-{name}-") as tmp:
            tmp_path = Path(tmp)
            data_dir = tmp_path / "data"
            snap_dir = tmp_path / "snaps"
            shutil.copytree(DATA_DIR, data_dir)
            snap_dir.mkdir(parents=True, exist_ok=True)
            try:
                fn(snap_dir, data_dir)
                print(f"PASS {name}")
            except Exception as exc:  # noqa: BLE001
                failed += 1
                print(f"FAIL {name}: {exc}")

    passed = len(SCENARIOS) - failed
    print(f"\n{passed}/{len(SCENARIOS)} headless scenarios passed.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

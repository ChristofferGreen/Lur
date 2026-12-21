#!/usr/bin/env python3
"""Writes the data folder of a headless demo session: playlists.tsv with the design's local playlists (Sunday Morning, Road Trip 2025, Kitchen Radio) over the demo library made by make_demo_library.py.

    python3 tools/make_demo_state.py DATA_DIR LIBRARY_DIR
"""

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from make_demo_library import ALBUMS, EXTENSIONS, safe  # noqa: E402

PLAYLISTS = [
    ("local-2", "Sunday Morning", [[4, 1], [1, 1], [9, 1], [5, 2], [4, 3], [11, 3], [1, 5], [9, 4], [5, 0]]),
    ("local-3", "Road Trip 2025", [[8, 0], [8, 3], [1, 0], [4, 0], [8, 5], [3, 2], [11, 0], [1, 4], [8, 6]]),
    ("local-4", "Kitchen Radio", [[9, 0], [4, 4], {"album": 7}, [11, 2], [9, 2], [4, 2]]),
]


def track_key(library, album, track):
    title, artist, _, _, fmt, _, _, _, tracks = ALBUMS[album]
    name = tracks[track][0]
    path = os.path.join(library, safe(artist), safe(title), "%02d - %s.%s" % (track + 1, safe(name), EXTENSIONS[fmt]))
    return "0:" + path


def album_key(album):
    title, artist = ALBUMS[album][0], ALBUMS[album][1]
    return "0:" + artist.lower() + "/" + title.lower()


def main():
    # The library is named as it was given, since a track's key is its path as Lur finds it under its music folder.
    data, library = sys.argv[1], sys.argv[2]
    os.makedirs(data, exist_ok=True)
    lines = []
    for pid, name, _ in PLAYLISTS:
        lines.append("P\t%s\t%s" % (pid, name))
    for pid, _, refs in PLAYLISTS:
        for ref in refs:
            if isinstance(ref, dict):
                lines.append("E\t%s\tA\t%s" % (pid, album_key(ref["album"])))
            else:
                lines.append("E\t%s\tT\t%s" % (pid, track_key(library, ref[0], ref[1])))
    with open(os.path.join(data, "playlists.tsv"), "w") as out:
        out.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()

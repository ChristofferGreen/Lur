#!/usr/bin/env python3
"""Writes HTTP fixtures that stand in for a Plex and a Jellyfin server in headless demo sessions, over the albums of
make_demo_library.py: Plex ("Living Room NAS") holds every album, in two music libraries (Music and Electronic, beside
a library of films, which is none of Lur's business), and the playlist Deep Focus; Jellyfin ("Media PC") holds five
albums and the playlist Late Night Drive. A list is written whole: Lur asks for it a page at a time, a fixture answers
every page with all of it, and serve_demo_servers.py cuts the pages out. They also stand in for plex.tv signing the demo account in and
listing its servers, and for Last.fm signing the demo listener in, counting the plays of every track of the demo
library and taking what it is sent (see serve_demo_servers.py). PrimeStruct's headless backend answers a request with the file at
the URL's path, or the file for its path and query (docs/architecture/NativeUiPlan.md section 20).

    python3 tools/make_demo_servers.py FIXTURES_DIR LIBRARY_DIR
"""

import json
import os
import shutil
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(__file__))
from make_demo_library import ALBUMS, safe  # noqa: E402
from serve_demo_servers import (LASTFM_KEY, LASTFM_SECRET, LASTFM_SESSION, LASTFM_TOKEN, LASTFM_USER,  # noqa: E402
                                lastfm_answer, lastfm_new, lastfm_signature, PIN_ID, plex_pin, plex_resources)

JELLYFIN_ALBUMS = [0, 2, 5, 6, 7]
# The albums of the Plex server's second music library; the others are in the first.
ELECTRONIC = [3, 6]
DEEP_FOCUS = [[6, 0], [6, 2], [0, 2], [2, 1], [5, 3], [6, 5], [0, 7], [2, 0], [2, 3], [11, 1], [5, 1]]
LATE_NIGHT = [[6, 2], [7, 0], [2, 6], [0, 3], [6, 5], [5, 4]]
# What the Plex account thinks of some tracks, (album, track): half stars, as Plex counts a rating to 10.
PLEX_RATED = {(6, 0): 8, (6, 2): 10, (0, 2): 9, (2, 1): 6, (5, 3): 7, (0, 7): 5}


def write(root, path, data):
    full = os.path.join(root, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w") as out:
        if isinstance(data, str):
            out.write(data)
        else:
            json.dump(data, out, indent=1)


def lastfm_fixture(root, call, signed, state):
    """The fixture that answers a GET of the stand-in for Last.fm: `call` is the parameters as Lur sends them, in its
    order (the method, what it asks, then the key, the signature and the format). The file is named for the query
    without the key, so a signature that came out wrong finds no file."""
    params = dict(call, api_key=LASTFM_KEY)
    query = list(call)
    if signed:
        params["api_sig"] = lastfm_signature(params, LASTFM_SECRET)
        query.append(("api_sig", params["api_sig"]))
    query.append(("format", "json"))
    name = "".join("_" + "".join(ch if ch.isascii() and ch.isalnum() else "_"
                                 for ch in key + "=" + urllib.parse.quote(value, safe="-._~"))
                   for key, value in query)
    write(root, "2.0/index_" + name, lastfm_answer(params, state)[1])


def plex_track(album, track):
    title, artist, year, genre, fmt, rate, kbps, accent, tracks = ALBUMS[album]
    item = {
        "ratingKey": str(1000 + album * 100 + track), "title": tracks[track][0], "grandparentTitle": artist,
        "parentTitle": title, "parentRatingKey": str(100 + album), "index": track + 1, "parentIndex": 1,
        "parentYear": year, "duration": tracks[track][1] * 1000, "parentThumb": "/library/metadata/%d/thumb" % (100 + album),
        "Media": [{"audioCodec": fmt.lower(), "bitrate": kbps,
                   "Part": [{"key": "/library/parts/%d/file.%s" % (1000 + album * 100 + track, fmt.lower())}]}],
    }
    if (album, track) in PLEX_RATED:
        item["userRating"] = float(PLEX_RATED[(album, track)])
    return item


def jellyfin_track(album, track):
    title, artist, year, genre, fmt, rate, kbps, accent, tracks = ALBUMS[album]
    return {
        "Id": "j%d_%d" % (album, track), "Name": tracks[track][0], "Album": title, "AlbumId": "a%d" % album,
        "AlbumArtist": artist, "Artists": [artist], "IndexNumber": track + 1, "ParentIndexNumber": 1,
        "ProductionYear": year, "RunTimeTicks": tracks[track][1] * 10000000, "Genres": [genre],
        "MediaSources": [{"Container": fmt.lower(), "Bitrate": kbps * 1000,
                          "MediaStreams": [{"Type": "Audio", "SampleRate": rate}]}],
    }


def main():
    root, library = sys.argv[1], sys.argv[2]
    shutil.rmtree(root, ignore_errors=True)
    # Plex.
    write(root, "index", {"MediaContainer": {"friendlyName": "Living Room NAS"}})
    write(root, "library/sections/index", {"MediaContainer": {"Directory": [
        {"key": "1", "type": "artist", "title": "Music", "uuid": "demo-music"},
        {"key": "2", "type": "movie", "title": "Films", "uuid": "demo-films"},
        {"key": "3", "type": "artist", "title": "Electronic", "uuid": "demo-electronic"}]}})
    write(root, "library/sections/1/all",
          {"MediaContainer": {"Metadata": [plex_track(a, t) for a in range(len(ALBUMS)) if a not in ELECTRONIC
                                           for t in range(len(ALBUMS[a][8]))]}})
    write(root, "library/sections/3/all",
          {"MediaContainer": {"Metadata": [plex_track(a, t) for a in ELECTRONIC for t in range(len(ALBUMS[a][8]))]}})
    # A rating sent to the server (PUT /:/rate) is taken.
    write(root, ":/rate", {})
    write(root, "playlists/index", {"MediaContainer": {"Metadata": [
        {"ratingKey": "900", "title": "Deep Focus", "leafCount": len(DEEP_FOCUS)}]}})
    write(root, "playlists/900/items",
          {"MediaContainer": {"Metadata": [plex_track(a, t) for a, t in DEEP_FOCUS]}})
    for album, (title, artist, *_rest) in enumerate(ALBUMS):
        cover = os.path.join(library, safe(artist), safe(title), "cover.png")
        target = os.path.join(root, "library/metadata/%d/thumb" % (100 + album))
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.copy(cover, target)
        shutil.copy(cover + ".accent", target + ".accent")
        jelly = os.path.join(root, "Items/a%d/Images/Primary" % album)
        os.makedirs(os.path.dirname(jelly), exist_ok=True)
        shutil.copy(cover, jelly)
        shutil.copy(cover + ".accent", jelly + ".accent")
    # plex.tv, for "Sign in with Plex": the code, the demo account signed in with it, and its servers, which all
    # answer here (a fixture answers for every host).
    write(root, "identity", {"MediaContainer": {"machineIdentifier": "demo", "version": "1.40"}})
    write(root, "api/v2/pins/index", plex_pin(False))
    write(root, "api/v2/pins/%d" % PIN_ID, plex_pin(True))
    write(root, "api/v2/resources", plex_resources("http://plex.demo:32400", "http://away.demo:32400"))
    # Last.fm: the sign-in (already allowed, since no browser comes by), the listener, every track's plays, and a
    # yes to whatever is sent (a POST is answered with the file of its address).
    state = lastfm_new()
    lastfm_fixture(root, [("method", "auth.getToken")], True, state)
    state["allowed"] = True
    lastfm_fixture(root, [("method", "auth.getSession"), ("token", LASTFM_TOKEN)], True, state)
    lastfm_fixture(root, [("method", "user.getInfo"), ("user", LASTFM_USER)], False, state)
    for title, artist, year, genre, fmt, rate, kbps, accent, tracks in ALBUMS:
        for track in tracks:
            lastfm_fixture(root, [("method", "track.getInfo"), ("artist", artist), ("track", track[0]),
                                  ("username", LASTFM_USER), ("autocorrect", "1")], False, state)
    write(root, "2.0/index", {"scrobbles": {"@attr": {"accepted": 1, "ignored": 0}}})
    # Jellyfin.
    write(root, "System/Info/Public", {"ServerName": "Media PC"})
    write(root, "Users/Me", {"Id": "u1", "Name": "demo"})
    # The tracks answer every question about the user's items but the one a file of its own answers (the playlists).
    write(root, "Users/u1/Items",
          {"Items": [jellyfin_track(a, t) for a in JELLYFIN_ALBUMS for t in range(len(ALBUMS[a][8]))]})
    write(root, "Users/u1/Items__IncludeItemTypes_Playlist_Recursive_true",
          {"Items": [{"Id": "p1", "Name": "Late Night Drive", "MediaType": "Audio"}]})
    write(root, "Playlists/p1/Items", {"Items": [jellyfin_track(a, t) for a, t in LATE_NIGHT]})


if __name__ == "__main__":
    main()

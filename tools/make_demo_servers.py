#!/usr/bin/env python3
"""Writes HTTP fixtures that stand in for a Plex and a Jellyfin server in headless demo sessions, over the albums of
make_demo_library.py: Plex ("Living Room NAS") holds every album, in two music libraries (Music and Electronic, beside
a library of films, which is none of Lur's business), and the playlist Deep Focus; Jellyfin ("Media PC") holds five
albums and the playlist Late Night Drive. A list is written whole: Lur asks for it a page at a time, a fixture answers
every page with all of it, and serve_demo_servers.py cuts the pages out. They also stand in for plex.tv signing the demo account in and
listing its servers (see serve_demo_servers.py). PrimeStruct's headless backend answers a request with the file at
the URL's path, or the file for its path and query (docs/architecture/NativeUiPlan.md section 20).

    python3 tools/make_demo_servers.py FIXTURES_DIR LIBRARY_DIR
"""

import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(__file__))
from make_demo_library import ALBUMS, safe  # noqa: E402
from serve_demo_servers import PIN_ID, plex_pin, plex_resources  # noqa: E402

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


# A Plex server keeps genres with albums and artists, not with tracks. These albums name two; one names none and
# has its artist's; one has none at all, and neither has its artist.
PLEX_SECOND_GENRE = {6: "Ambient", 0: "Dream Pop"}
PLEX_NO_ALBUM_GENRE = [11, 10]
PLEX_NO_ARTIST_GENRE = ["Selma Aho"]
PAGE = "__type_%d_X_Plex_Container_Start_0_X_Plex_Container_Size_100"


def plex_artist_key(artist):
    return str(10 + sorted({entry[1] for entry in ALBUMS}).index(artist))


def plex_genres(names):
    return [{"tag": name} for name in names]


def plex_album(album):
    title, artist, year, genre = ALBUMS[album][:4]
    item = {"ratingKey": str(100 + album), "type": "album", "title": title, "parentTitle": artist,
            "parentRatingKey": plex_artist_key(artist), "year": year}
    if album not in PLEX_NO_ALBUM_GENRE:
        item["Genre"] = plex_genres([genre] + ([PLEX_SECOND_GENRE[album]] if album in PLEX_SECOND_GENRE else []))
    return item


def plex_artists(albums):
    """The artists of these albums, each with the genre of the first album of theirs."""
    found = []
    for album in albums:
        artist, genre = ALBUMS[album][1], ALBUMS[album][3]
        if artist not in [item["title"] for item in found]:
            item = {"ratingKey": plex_artist_key(artist), "type": "artist", "title": artist}
            if artist not in PLEX_NO_ARTIST_GENRE:
                item["Genre"] = plex_genres([genre])
            found.append(item)
    return found


def plex_track(album, track):
    title, artist, year, genre, fmt, rate, kbps, accent, tracks = ALBUMS[album]
    item = {
        "ratingKey": str(1000 + album * 100 + track), "title": tracks[track][0], "grandparentTitle": artist,
        "parentTitle": title, "parentRatingKey": str(100 + album), "grandparentRatingKey": plex_artist_key(artist),
        "index": track + 1, "parentIndex": 1,
        "parentYear": year, "duration": tracks[track][1] * 1000, "parentThumb": "/library/metadata/%d/thumb" % (100 + album),
        "Media": [{"audioCodec": fmt.lower(), "bitrate": kbps,
                   "Part": [{"key": "/library/parts/%d/file.%s" % (1000 + album * 100 + track, fmt.lower())}]}],
    }
    if (album, track) in PLEX_RATED:
        item["userRating"] = float(PLEX_RATED[(album, track)])
    # How often the account has played it; a track never played names no count, as on a real server.
    plays = (album * 31 + track * 17) % 60 if (album + track) % 4 else 0
    if plays:
        item["viewCount"] = plays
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
    # The albums and the artists of each library, which is where the genres are.
    for section, albums in ((1, [a for a in range(len(ALBUMS)) if a not in ELECTRONIC]), (3, ELECTRONIC)):
        write(root, "library/sections/%d/all" % section + PAGE % 9,
              {"MediaContainer": {"Metadata": [plex_album(a) for a in albums]}})
        write(root, "library/sections/%d/all" % section + PAGE % 8, {"MediaContainer": {"Metadata": plex_artists(albums)}})
    # A rating sent to the server (PUT /:/rate) is taken.
    write(root, ":/rate", {})
    # So is a report of what plays (POST /:/timeline). Asked about one track afterwards (/library/metadata/KEY), the
    # fixtures say what a server would that counted one more play of it.
    write(root, ":/timeline", {"MediaContainer": {"size": 0}})
    for album in range(len(ALBUMS)):
        for track in range(len(ALBUMS[album][8])):
            item = plex_track(album, track)
            item["viewCount"] = item.get("viewCount", 0) + 1
            write(root, "library/metadata/%s" % item["ratingKey"], {"MediaContainer": {"size": 1, "Metadata": [item]}})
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

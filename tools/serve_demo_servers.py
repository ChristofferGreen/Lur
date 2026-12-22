#!/usr/bin/env python3
"""Serves the fixtures of make_demo_servers.py over real HTTP, so the macOS app can be tried against a stand-in Plex
and Jellyfin server (both on the one address). A request is answered with the fixture file the headless backend of
PrimeStruct would pick for its URL, and a request for a page of a list (X-Plex-Container-Start and -Size of Plex,
StartIndex and Limit of Jellyfin) with that part of the list and how long the whole is; a rating sent to the Plex
stand-in (PUT /:/rate) is remembered until the script ends and shows in its lists; so is what a player reports of
its playback (POST /:/timeline, printed line by line): a track reported past its half counts as played once more,
which is the stand-in's own rule and not a real server's, and /library/metadata/KEY names the count; a request for a track's audio (`/library/parts/...` of Plex, `/Audio/.../stream`
of Jellyfin) is answered with one of the audio files under AUDIO_DIR, byte ranges included, since the fixtures hold
no sound.

    python3 tools/make_demo_servers.py out/fixtures fixtures/library
    python3 tools/serve_demo_servers.py out/fixtures AUDIO_DIR [PORT]

Then, in Lur's settings: Plex server http://127.0.0.1:PORT with any token, Jellyfin server http://127.0.0.1:PORT with
any API key.

It also stands in for plex.tv, so that "Sign in with Plex" can be tried without an account: it hands out a sign-in
code, its /auth page signs the demo account in when the browser opens it, and it lists three servers, of which the
first is this one (with an address that never answers listed before the one that does) and the other two do not
answer. Lur asks it instead of plex.tv while its preference
plexTvLocalPort names the port:

    defaults write com.christoffergreen.lur plexTvLocalPort -int PORT
    defaults delete com.christoffergreen.lur plexTvLocalPort
"""

import http.server
import json
import os
import re
import sys
import urllib.parse

# The demo account's sign-in at the stand-in for plex.tv.
PIN_ID = 4242
PIN_CODE = "demosigninpagecode"
ACCOUNT_TOKEN = "demo-account"
AUTH_PAGE = b"""<!doctype html><meta charset="utf-8"><title>Sign in (demo)</title>
<body style="font: 16px -apple-system, sans-serif; margin: 4em auto; max-width: 28em">
<h1>Signed in to the demo account</h1><p id="note">Telling Lur...</p>
<script>fetch("/auth/claim").then(function () {
  document.getElementById("note").textContent = "This is the stand-in for Plex's sign-in page. Go back to Lur.";
});</script>"""


def plex_pin(signed_in):
    """What plex.tv answers about a sign-in code: the account's token once the user has signed in with it."""
    return {"id": PIN_ID, "code": PIN_CODE, "product": "Lur", "expiresIn": 1800,
            "authToken": ACCOUNT_TOKEN if signed_in else None}


def plex_resources(here, away, silent=None):
    """What plex.tv lists for the demo account: a server of its own at the address `here` (after `silent`, if
    given: an address on its home network that never answers, as a server lists one of a network the player is not on), one that is
    shared with it and one that is off (both at `away`), and a player, which is no server."""
    def connection(address, local):
        parts = urllib.parse.urlsplit(address)
        return {"protocol": parts.scheme, "address": parts.hostname, "port": parts.port, "uri": address,
                "local": local, "relay": False, "IPv6": False}

    def server(name, owned, owner, present, address, local):
        return {"name": name, "product": "Plex Media Server", "provides": "server", "owned": owned,
                "sourceTitle": owner, "presence": present, "accessToken": "demo",
                "connections": [connection(address, local)]}

    home = server("Living Room NAS", True, None, True, here, False)
    if silent:
        home["connections"].insert(0, connection(silent, True))

    return [
        {"name": "Kitchen speaker", "product": "Plexamp", "provides": "client,player", "owned": True,
         "sourceTitle": None, "presence": True, "accessToken": "demo", "connections": []},
        home,
        server("Studio Mac mini", False, "Ann", True, away, False),
        server("Cabin", True, None, False, away, False),
    ]

AUDIO_TYPES = {".flac": "audio/flac", ".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".aac": "audio/aac",
               ".wav": "audio/wav"}
SECRETS = ("api_key=", "X-Plex-Token=")
# The parameters that ask for a page of a list: where it starts, and how long it is.
PAGING = {"X-Plex-Container-Start": "start", "X-Plex-Container-Size": "size", "StartIndex": "start", "Limit": "size"}
# Fixtures that were cut into pages, parsed once: a library can be large.
LISTS = {}
# The ratings sent to the Plex stand-in since it started, by a track's ratingKey: what it then says of that track.
RATINGS = {}
# What players reported of playback: plays counted since the script began, by ratingKey; the tracks whose current
# playback has been counted already; and whether reports are refused (/plex-demo/away, until /plex-demo/back).
PLAYS = {}
COUNTED = set()
STATE = {"away": False}


def paging_of(target):
    """A request target without its paging parameters, and the page it asks for: (target, start, size), start and
    size None when it asks for none."""
    path, mark, query = target.partition("?")
    asked, kept = {}, []
    for part in query.split("&"):
        name, _, value = part.partition("=")
        if name in PAGING and value.isdigit():
            asked[PAGING[name]] = int(value)
        elif part:
            kept.append(part)
    return path + ("?" + "&".join(kept) if kept else ""), asked.get("start"), asked.get("size")


def rated(item):
    """A Plex track as the stand-in says it now: with the rating sent for it since, if one was, and with the plays
    counted since."""
    rating = RATINGS.get(item.get("ratingKey"))
    plays = PLAYS.get(item.get("ratingKey"), 0)
    if rating is None and not plays:
        return item
    item = dict(item)
    if rating is not None:
        item.pop("userRating", None)
        if rating >= 0:
            item["userRating"] = rating
    if plays:
        item["viewCount"] = item.get("viewCount", 0) + plays
    return item


def plex_tracks(root):
    """Every Plex track of the fixtures' lists, by ratingKey."""
    found = {}
    for base, _dirs, names in os.walk(os.path.join(root, "library", "sections")):
        for name in names:
            try:
                with open(os.path.join(base, name)) as source:
                    items = json.load(source)["MediaContainer"]["Metadata"]
            except (ValueError, KeyError, TypeError, UnicodeDecodeError):
                continue
            for item in items:
                if isinstance(item, dict) and "Media" in item and "ratingKey" in item:
                    found[item["ratingKey"]] = item
    return found


def page_of(file, start, size):
    """The fixture `file` (a list in Plex's or Jellyfin's shape) cut down to the page asked for, as bytes; None when
    it holds no list."""
    if file not in LISTS:
        try:
            with open(file) as source:
                LISTS[file] = json.load(source)
        except ValueError:
            LISTS[file] = None
    whole = LISTS[file]
    start = start or 0
    if isinstance(whole, dict) and isinstance(whole.get("MediaContainer", {}).get("Metadata"), list):
        items = whole["MediaContainer"]["Metadata"]
        part = items[start:start + size] if size is not None else items[start:]
        part = [rated(item) for item in part]
        container = dict(whole["MediaContainer"], size=len(part), totalSize=len(items), offset=start, Metadata=part)
        return json.dumps({"MediaContainer": container}).encode()
    if isinstance(whole, dict) and isinstance(whole.get("Items"), list):
        items = whole["Items"]
        part = items[start:start + size] if size is not None else items[start:]
        return json.dumps(dict(whole, Items=part, TotalRecordCount=len(items), StartIndex=start)).encode()
    return None


def fixture_for(root, target):
    """The fixture file for a request target, as fixtureFor of NativeUiHeadlessCanvas.cpp picks it; None for none."""
    path, _, query = target.partition("?")
    file = os.path.join(root, urllib.parse.unquote(path).lstrip("/"))
    if os.path.isdir(file):
        file = os.path.join(file, "index")
    keyed = ""
    for part in query.split("&"):
        if part and not part.startswith(SECRETS):
            keyed += "_" + re.sub(r"[^A-Za-z0-9]", "_", part)
    if keyed and os.path.isfile(file + "_" + keyed):
        return file + "_" + keyed
    return file if os.path.isfile(file) else None


def audio_files(folder):
    found = []
    for base, _dirs, names in os.walk(folder):
        found += [os.path.join(base, name) for name in names if os.path.splitext(name)[1].lower() in AUDIO_TYPES]
    return sorted(found)


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    root = ""
    audio = []
    port = 0
    signed_in = False
    tracks = None

    def do_HEAD(self):
        self.answer(False)

    def do_GET(self):
        self.answer(True)

    def do_PUT(self):
        """Plex's way to rate: PUT /:/rate?key=RATINGKEY&identifier=com.plexapp.plugins.library&rating=0..10, -1
        for no rating. The stand-in remembers it, and says so on its output."""
        self.rfile.read(int(self.headers.get("Content-Length") or 0))
        path, _, query = self.path.partition("?")
        asked = urllib.parse.parse_qs(query)
        try:
            key, rating = asked["key"][0], float(asked["rating"][0])
        except (KeyError, ValueError):
            return self.send_error(400)
        if path != "/:/rate" or not (rating == -1 or 0 <= rating <= 10):
            return self.send_error(400)
        if not asked.get("X-Plex-Token") and not self.headers.get("X-Plex-Token"):
            return self.send_error(401)
        RATINGS[key] = rating
        print("rated %s %g" % (key, rating), flush=True)
        self.send_bytes(200, "text/html", b"", True)

    def timeline(self):
        """What a player reports of its playback: POST /:/timeline?ratingKey=..&state=..&time=MS&duration=MS, with
        the token and X-Plex-Client-Identifier in the headers. A track reported past its half is counted as played,
        once until it is reported stopped."""
        asked = urllib.parse.parse_qs(self.path.partition("?")[2])
        try:
            key, state = asked["ratingKey"][0], asked["state"][0]
            at, length = int(asked["time"][0]), int(asked.get("duration", ["0"])[0])
        except (KeyError, ValueError):
            return self.send_error(400)
        if state not in ("playing", "paused", "buffering", "stopped") or not self.headers.get("X-Plex-Client-Identifier"):
            return self.send_error(400)
        if not self.headers.get("X-Plex-Token"):
            return self.send_error(401)
        if STATE["away"]:
            return self.send_error(503)
        said = "timeline %s %s %d/%d" % (key, state, at, length)
        if asked.get("continuing") == ["1"]:
            said += " continuing"
        if length > 0 and at * 2 >= length and key not in COUNTED:
            COUNTED.add(key)
            PLAYS[key] = PLAYS.get(key, 0) + 1
            said += " -> played (%d since start)" % PLAYS[key]
        if state == "stopped":
            COUNTED.discard(key)
        print(said, flush=True)
        self.send_bytes(200, "application/json", b'{"MediaContainer": {"size": 0}}', True)

    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if self.path.partition("?")[0] == "/:/timeline":
            return self.timeline()
        if self.path.partition("?")[0] != "/api/v2/pins":
            return self.send_error(404)
        # A new code: nobody has signed in with it yet.
        Handler.signed_in = False
        self.send_bytes(201, "application/json", json.dumps(plex_pin(False)).encode(), True)

    def send_bytes(self, status, kind, data, body):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if body:
            self.wfile.write(data)

    def plex_tv(self, path, body):
        """Answers as plex.tv would; False for a path that is not plex.tv's."""
        if path == "/auth":
            self.send_bytes(200, "text/html", AUTH_PAGE, body)
        elif path == "/auth/claim":
            Handler.signed_in = True
            self.send_bytes(200, "application/json", b"{}", body)
        elif path == "/api/v2/pins/%d" % PIN_ID:
            self.send_bytes(200, "application/json", json.dumps(plex_pin(Handler.signed_in)).encode(), body)
        elif path.startswith("/api/v2/pins/"):
            self.send_error(404)
        elif path == "/api/v2/resources":
            if self.headers.get("X-Plex-Token") != ACCOUNT_TOKEN:
                self.send_error(401)
                return True
            # Port 9 is where nothing listens: the two servers that are away refuse at once. 10.255.255.1 is an
            # address nothing answers at, so asking it only ends when Lur gives up on it.
            servers = plex_resources("http://127.0.0.1:%d" % self.port, "http://127.0.0.1:9",
                                     "http://10.255.255.1:32400")
            self.send_bytes(200, "application/json", json.dumps(servers).encode(), body)
        else:
            return False
        return True

    def answer(self, body):
        path = self.path.partition("?")[0]
        if self.plex_tv(path, body):
            return
        if path in ("/plex-demo/away", "/plex-demo/back"):
            STATE["away"] = path.endswith("away")
            return self.send_bytes(200, "text/plain", b"ok\n", body)
        if re.fullmatch(r"/library/metadata/\d+", path):
            # One track, as the server has it now.
            if Handler.tracks is None:
                Handler.tracks = plex_tracks(self.root)
            item = Handler.tracks.get(path.rpartition("/")[2])
            if item is not None:
                found = {"MediaContainer": {"size": 1, "Metadata": [rated(item)]}}
                return self.send_bytes(200, "application/json", json.dumps(found).encode(), body)
        if path.startswith("/library/parts/") or (path.startswith("/Audio/") and path.endswith("/stream")):
            if not self.audio:
                return self.send_error(404)
            # The same track always gets the same file; a Plex part of a format gets a file of that format if any.
            wanted = [file for file in self.audio if file.endswith(os.path.splitext(path)[1])] or self.audio
            file = wanted[sum(path.encode()) % len(wanted)]
            return self.send_file(file, AUDIO_TYPES[os.path.splitext(file)[1].lower()], body)
        # A fixture of the very page asked for wins; else the page is cut out of the whole list's.
        plain, start, size = paging_of(self.path)
        file = fixture_for(self.root, self.path) if os.path.isfile(fixture_for(self.root, self.path) or "") else None
        exact = file is not None and file != fixture_for(self.root, plain)
        if file is None:
            file = fixture_for(self.root, plain)
        if file is None:
            return self.send_error(404)
        if not exact and (start is not None or size is not None):
            page = page_of(file, start, size)
            if page is not None:
                return self.send_bytes(200, "application/json", page, body)
        with open(file, "rb") as source:
            start = source.read(8)
        kind = "image/png" if start.startswith(b"\x89PNG") else "application/json"
        self.send_file(file, kind, body)

    def send_file(self, file, kind, body):
        size = os.path.getsize(file)
        first, last = 0, size - 1
        ranged = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
        if ranged and (ranged.group(1) or ranged.group(2)):
            if ranged.group(1):
                first = int(ranged.group(1))
                last = min(last, int(ranged.group(2))) if ranged.group(2) else last
            else:
                first = max(0, size - int(ranged.group(2)))
            if first > last:
                self.send_response(416)
                self.send_header("Content-Range", "bytes */%d" % size)
                self.send_header("Content-Length", "0")
                return self.end_headers()
            self.send_response(206)
            self.send_header("Content-Range", "bytes %d-%d/%d" % (first, last, size))
        else:
            self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(last - first + 1))
        self.end_headers()
        if body:
            with open(file, "rb") as source:
                source.seek(first)
                try:
                    self.wfile.write(source.read(last - first + 1))
                except (BrokenPipeError, ConnectionResetError):
                    pass


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    Handler.root = sys.argv[1]
    Handler.audio = audio_files(sys.argv[2])
    port = int(sys.argv[3]) if len(sys.argv) > 3 else 32400
    Handler.port = port
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print("serving %s and %d audio files on http://127.0.0.1:%d" % (Handler.root, len(Handler.audio), port), flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()

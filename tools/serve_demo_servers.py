#!/usr/bin/env python3
"""Serves the fixtures of make_demo_servers.py over real HTTP, so the macOS app can be tried against a stand-in Plex
and Jellyfin server (both on the one address). A request is answered with the fixture file the headless backend of
PrimeStruct would pick for its URL; a request for a track's audio (`/library/parts/...` of Plex, `/Audio/.../stream`
of Jellyfin) is answered with one of the audio files under AUDIO_DIR, byte ranges included, since the fixtures hold
no sound.

    python3 tools/make_demo_servers.py out/fixtures test/library
    python3 tools/serve_demo_servers.py out/fixtures AUDIO_DIR [PORT]

Then, in Lur's settings: Plex server http://127.0.0.1:PORT with any token, Jellyfin server http://127.0.0.1:PORT with
any API key.
"""

import http.server
import os
import re
import sys
import urllib.parse

AUDIO_TYPES = {".flac": "audio/flac", ".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".aac": "audio/aac",
               ".wav": "audio/wav"}
SECRETS = ("api_key=", "X-Plex-Token=")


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

    def do_HEAD(self):
        self.answer(False)

    def do_GET(self):
        self.answer(True)

    def answer(self, body):
        path = self.path.partition("?")[0]
        if path.startswith("/library/parts/") or (path.startswith("/Audio/") and path.endswith("/stream")):
            if not self.audio:
                return self.send_error(404)
            # The same track always gets the same file; a Plex part of a format gets a file of that format if any.
            wanted = [file for file in self.audio if file.endswith(os.path.splitext(path)[1])] or self.audio
            file = wanted[sum(path.encode()) % len(wanted)]
            return self.send_file(file, AUDIO_TYPES[os.path.splitext(file)[1].lower()], body)
        file = fixture_for(self.root, self.path)
        if file is None:
            return self.send_error(404)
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
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print("serving %s and %d audio files on http://127.0.0.1:%d" % (Handler.root, len(Handler.audio), port), flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()

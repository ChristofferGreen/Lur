"""Automated HTTP integration tests for tools/serve_demo_servers.py.

Uses only Python stdlib modules. Generates fresh demo fixtures inside a
temporary directory, starts serve_demo_servers.py on an ephemeral localhost
port, exercises Plex, Jellyfin, error/retry, and plex.tv sign-in stand-in
endpoints, and always tears the server subprocess down.
"""

import http.client
import importlib.util
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import types
import unittest

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
TOOLS_DIR = os.path.join(REPO_ROOT, "tools")
SERVE_SCRIPT = os.path.join(TOOLS_DIR, "serve_demo_servers.py")

if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)


def _import_make_demo_servers():
    """Import make_demo_servers without requiring cairocffi to be installed."""
    if importlib.util.find_spec("cairocffi") is None and "cairocffi" not in sys.modules:
        sys.modules["cairocffi"] = types.ModuleType("cairocffi")
    import make_demo_library
    import make_demo_servers

    return make_demo_library, make_demo_servers


def _free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _build_fixtures(root):
    """Build demo server fixtures and a dummy audio directory under `root`."""
    make_demo_library, make_demo_servers = _import_make_demo_servers()

    library_dir = os.path.join(root, "library")
    fixtures_dir = os.path.join(root, "fixtures")
    audio_dir = os.path.join(root, "audio")
    os.makedirs(audio_dir, exist_ok=True)

    # Minimal valid PNG header and accent file per album so make_demo_servers.main() can copy them.
    png_stub = b"\x89PNG\r\n\x1a\n"
    for title, artist, _year, _genre, _fmt, _rate, _kbps, accent, _tracks in make_demo_library.ALBUMS:
        album_dir = os.path.join(library_dir, make_demo_library.safe(artist), make_demo_library.safe(title))
        os.makedirs(album_dir, exist_ok=True)
        cover_path = os.path.join(album_dir, "cover.png")
        with open(cover_path, "wb") as cover_file:
            cover_file.write(png_stub)
        with open(cover_path + ".accent", "w", encoding="utf-8") as accent_file:
            accent_file.write(accent)

    # Dummy audio payload for byte-range streaming checks.
    with open(os.path.join(audio_dir, "sample.flac"), "wb") as audio_file:
        audio_file.write(b"fLaC" + bytes(range(256)))

    old_argv = sys.argv
    try:
        sys.argv = ["make_demo_servers.py", fixtures_dir, library_dir]
        make_demo_servers.main()
    finally:
        sys.argv = old_argv

    return fixtures_dir, audio_dir, make_demo_servers


class DemoServersIntegrationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmpdir = tempfile.mkdtemp(prefix="lur-it-")
        cls.fixtures_dir, cls.audio_dir, cls.make_demo_servers = _build_fixtures(cls.tmpdir)
        cls.port = _free_port()
        cls.proc = subprocess.Popen(
            [sys.executable, SERVE_SCRIPT, cls.fixtures_dir, cls.audio_dir, str(cls.port)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        cls._wait_until_ready()

    @classmethod
    def _wait_until_ready(cls, timeout=5.0):
        deadline = time.monotonic() + timeout
        last_error = None
        while time.monotonic() < deadline:
            if cls.proc.poll() is not None:
                stdout, stderr = cls.proc.communicate()
                raise RuntimeError(
                    f"serve_demo_servers.py exited early ({cls.proc.returncode}):\n"
                    f"stdout: {stdout}\nstderr: {stderr}"
                )
            try:
                conn = http.client.HTTPConnection("127.0.0.1", cls.port, timeout=0.5)
                conn.request("GET", "/identity")
                resp = conn.getresponse()
                resp.read()
                conn.close()
                if resp.status == 200:
                    return
            except OSError as exc:
                last_error = exc
                time.sleep(0.05)
        raise RuntimeError(f"serve_demo_servers.py did not become ready on port {cls.port}: {last_error}")

    @classmethod
    def tearDownClass(cls):
        if getattr(cls, "proc", None) is not None and cls.proc.poll() is None:
            cls.proc.terminate()
            try:
                cls.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                cls.proc.kill()
                cls.proc.wait(timeout=5)
        if getattr(cls, "proc", None) is not None:
            if cls.proc.stdout:
                cls.proc.stdout.close()
            if cls.proc.stderr:
                cls.proc.stderr.close()
        if getattr(cls, "tmpdir", None):
            shutil.rmtree(cls.tmpdir, ignore_errors=True)

    def _request(self, method, path, headers=None, body=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            conn.request(method, path, body=body, headers=headers or {})
            resp = conn.getresponse()
            data = resp.read()
            return resp.status, dict(resp.getheaders()), data
        finally:
            conn.close()

    def _get_json(self, path, headers=None):
        status, resp_headers, data = self._request("GET", path, headers=headers)
        self.assertEqual(status, 200, f"GET {path} returned {status}: {data!r}")
        return json.loads(data.decode("utf-8")), resp_headers

    # ------------------------------------------------------------------
    # Plex endpoints
    # ------------------------------------------------------------------

    def test_plex_identity(self):
        payload, _ = self._get_json("/identity")
        container = payload["MediaContainer"]
        self.assertEqual(container["machineIdentifier"], "demo")
        self.assertEqual(container["version"], "1.40")

    def test_plex_library_sections(self):
        payload, _ = self._get_json("/library/sections")
        directories = payload["MediaContainer"]["Directory"]
        titles = {d["key"]: (d["type"], d["title"]) for d in directories}
        self.assertEqual(
            titles,
            {
                "1": ("artist", "Music"),
                "2": ("movie", "Films"),
                "3": ("artist", "Electronic"),
            },
        )

    def test_plex_paginated_library_tracks(self):
        whole, _ = self._get_json("/library/sections/1/all")
        all_tracks = whole["MediaContainer"]["Metadata"]
        self.assertGreater(len(all_tracks), 10)

        page1, _ = self._get_json(
            "/library/sections/1/all?X-Plex-Container-Start=0&X-Plex-Container-Size=5"
        )
        mc1 = page1["MediaContainer"]
        self.assertEqual(mc1["offset"], 0)
        self.assertEqual(mc1["size"], 5)
        self.assertEqual(mc1["totalSize"], len(all_tracks))
        self.assertEqual(
            [t["ratingKey"] for t in mc1["Metadata"]],
            [t["ratingKey"] for t in all_tracks[0:5]],
        )

        page2, _ = self._get_json(
            "/library/sections/1/all?X-Plex-Container-Start=5&X-Plex-Container-Size=5"
        )
        mc2 = page2["MediaContainer"]
        self.assertEqual(mc2["offset"], 5)
        self.assertEqual(mc2["size"], 5)
        self.assertEqual(mc2["totalSize"], len(all_tracks))
        self.assertEqual(
            [t["ratingKey"] for t in mc2["Metadata"]],
            [t["ratingKey"] for t in all_tracks[5:10]],
        )

    def test_plex_playlists(self):
        playlists, _ = self._get_json("/playlists")
        items = playlists["MediaContainer"]["Metadata"]
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["ratingKey"], "900")
        self.assertEqual(items[0]["title"], "Deep Focus")

        tracks_payload, _ = self._get_json("/playlists/900/items")
        tracks = tracks_payload["MediaContainer"]["Metadata"]
        self.assertEqual(len(tracks), len(self.make_demo_servers.DEEP_FOCUS))
        self.assertEqual(items[0]["leafCount"], len(tracks))

    def test_plex_ratings(self):
        # Track 1003 (album 0, track 3) is unrated in the initial fixture.
        key = "1003"
        auth = {"X-Plex-Token": "test-token"}

        # Missing token -> 401
        status, _, _ = self._request("PUT", f"/:/rate?key={key}&rating=8")
        self.assertEqual(status, 401)

        # Out-of-range rating -> 400
        status, _, _ = self._request("PUT", f"/:/rate?key={key}&rating=11", headers=auth)
        self.assertEqual(status, 400)

        # Set rating -> reflected in metadata and paginated list
        status, _, _ = self._request("PUT", f"/:/rate?key={key}&rating=8", headers=auth)
        self.assertEqual(status, 200)

        meta, _ = self._get_json(f"/library/metadata/{key}")
        self.assertEqual(meta["MediaContainer"]["Metadata"][0]["userRating"], 8.0)

        page, _ = self._get_json(
            "/library/sections/1/all?X-Plex-Container-Start=0&X-Plex-Container-Size=20"
        )
        matched = [t for t in page["MediaContainer"]["Metadata"] if t["ratingKey"] == key]
        self.assertEqual(len(matched), 1)
        self.assertEqual(matched[0]["userRating"], 8.0)

        # Clear rating with -1 -> userRating omitted
        status, _, _ = self._request("PUT", f"/:/rate?key={key}&rating=-1", headers=auth)
        self.assertEqual(status, 200)
        meta, _ = self._get_json(f"/library/metadata/{key}")
        self.assertNotIn("userRating", meta["MediaContainer"]["Metadata"][0])

    def test_plex_timeline_play_reporting(self):
        # Use track 1004 (album 0, track 4) exclusively for this test.
        key = "1004"
        base_meta, _ = self._get_json(f"/library/metadata/{key}")
        base_item = base_meta["MediaContainer"]["Metadata"][0]
        duration_ms = base_item["duration"]
        initial_plays = base_item.get("viewCount", 0)

        headers = {
            "X-Plex-Token": "test-token",
            "X-Plex-Client-Identifier": "lur-test-client",
        }

        # Missing token -> 401
        status, _, _ = self._request(
            "POST",
            f"/:/timeline?ratingKey={key}&state=playing&time=1000&duration={duration_ms}",
            headers={"X-Plex-Client-Identifier": "lur-test-client"},
        )
        self.assertEqual(status, 401)

        # Missing client identifier -> 400
        status, _, _ = self._request(
            "POST",
            f"/:/timeline?ratingKey={key}&state=playing&time=1000&duration={duration_ms}",
            headers={"X-Plex-Token": "test-token"},
        )
        self.assertEqual(status, 400)

        # Invalid state -> 400
        status, _, _ = self._request(
            "POST",
            f"/:/timeline?ratingKey={key}&state=invalid&time=1000&duration={duration_ms}",
            headers=headers,
        )
        self.assertEqual(status, 400)

        # Before half duration -> play count unchanged
        before_half = duration_ms // 2 - 1
        status, _, _ = self._request(
            "POST",
            f"/:/timeline?ratingKey={key}&state=playing&time={before_half}&duration={duration_ms}",
            headers=headers,
        )
        self.assertEqual(status, 200)
        meta, _ = self._get_json(f"/library/metadata/{key}")
        self.assertEqual(meta["MediaContainer"]["Metadata"][0].get("viewCount", 0), initial_plays)

        # Past half duration -> play count increments by 1
        past_half = duration_ms // 2 + 1000
        status, _, _ = self._request(
            "POST",
            f"/:/timeline?ratingKey={key}&state=playing&time={past_half}&duration={duration_ms}",
            headers=headers,
        )
        self.assertEqual(status, 200)
        meta, _ = self._get_json(f"/library/metadata/{key}")
        self.assertEqual(meta["MediaContainer"]["Metadata"][0]["viewCount"], initial_plays + 1)

        # Reported again while still playing -> does not double-count
        status, _, _ = self._request(
            "POST",
            f"/:/timeline?ratingKey={key}&state=playing&time={past_half + 2000}&duration={duration_ms}",
            headers=headers,
        )
        self.assertEqual(status, 200)
        meta, _ = self._get_json(f"/library/metadata/{key}")
        self.assertEqual(meta["MediaContainer"]["Metadata"][0]["viewCount"], initial_plays + 1)

        # Stopping resets counted state; a subsequent play past half increments again
        status, _, _ = self._request(
            "POST",
            f"/:/timeline?ratingKey={key}&state=stopped&time={duration_ms}&duration={duration_ms}",
            headers=headers,
        )
        self.assertEqual(status, 200)
        status, _, _ = self._request(
            "POST",
            f"/:/timeline?ratingKey={key}&state=playing&time={past_half}&duration={duration_ms}",
            headers=headers,
        )
        self.assertEqual(status, 200)
        meta, _ = self._get_json(f"/library/metadata/{key}")
        self.assertEqual(meta["MediaContainer"]["Metadata"][0]["viewCount"], initial_plays + 2)

    def test_plex_away_and_back_error_retry(self):
        key = "1005"
        headers = {
            "X-Plex-Token": "test-token",
            "X-Plex-Client-Identifier": "lur-test-client",
        }
        timeline_path = f"/:/timeline?ratingKey={key}&state=playing&time=1000&duration=180000"

        status, _, _ = self._request("GET", "/plex-demo/away")
        self.assertEqual(status, 200)
        try:
            status, _, _ = self._request("POST", timeline_path, headers=headers)
            self.assertEqual(status, 503)
        finally:
            back_status, _, _ = self._request("GET", "/plex-demo/back")
            self.assertEqual(back_status, 200)

        status, _, _ = self._request("POST", timeline_path, headers=headers)
        self.assertEqual(status, 200)

    # ------------------------------------------------------------------
    # Jellyfin endpoints
    # ------------------------------------------------------------------

    def test_jellyfin_system_info_public(self):
        payload, _ = self._get_json("/System/Info/Public")
        self.assertEqual(payload["ServerName"], "Media PC")

    def test_jellyfin_users(self):
        payload, _ = self._get_json("/Users/Me")
        self.assertEqual(payload["Id"], "u1")
        self.assertEqual(payload["Name"], "demo")

    def test_jellyfin_paginated_items(self):
        whole, _ = self._get_json("/Users/u1/Items")
        all_items = whole["Items"]
        self.assertGreater(len(all_items), 10)

        page1, _ = self._get_json("/Users/u1/Items?StartIndex=0&Limit=4")
        self.assertEqual(page1["StartIndex"], 0)
        self.assertEqual(page1["TotalRecordCount"], len(all_items))
        self.assertEqual(len(page1["Items"]), 4)
        self.assertEqual([i["Id"] for i in page1["Items"]], [i["Id"] for i in all_items[0:4]])

        page2, _ = self._get_json("/Users/u1/Items?StartIndex=4&Limit=4")
        self.assertEqual(page2["StartIndex"], 4)
        self.assertEqual(page2["TotalRecordCount"], len(all_items))
        self.assertEqual(len(page2["Items"]), 4)
        self.assertEqual([i["Id"] for i in page2["Items"]], [i["Id"] for i in all_items[4:8]])

    def test_jellyfin_playlists(self):
        playlists, _ = self._get_json("/Users/u1/Items?IncludeItemTypes=Playlist&Recursive=true")
        self.assertEqual(len(playlists["Items"]), 1)
        self.assertEqual(playlists["Items"][0]["Id"], "p1")
        self.assertEqual(playlists["Items"][0]["Name"], "Late Night Drive")

        items, _ = self._get_json("/Playlists/p1/Items")
        self.assertEqual(len(items["Items"]), len(self.make_demo_servers.LATE_NIGHT))

    # ------------------------------------------------------------------
    # plex.tv sign-in stand-in endpoints
    # ------------------------------------------------------------------

    def test_plex_signin_flow(self):
        # 1. Create a PIN -> 201, unsigned.
        status, _, data = self._request("POST", "/api/v2/pins")
        self.assertEqual(status, 201)
        pin = json.loads(data.decode("utf-8"))
        pin_id = pin["id"]
        self.assertIsNotNone(pin["code"])
        self.assertIsNone(pin["authToken"])

        # 2. Poll before claim -> still unsigned.
        polled, _ = self._get_json(f"/api/v2/pins/{pin_id}")
        self.assertIsNone(polled["authToken"])

        # Unknown PIN -> 404.
        status, _, _ = self._request("GET", "/api/v2/pins/999999")
        self.assertEqual(status, 404)

        # 3. Sign-in page and claim.
        status, resp_headers, html = self._request("GET", "/auth")
        self.assertEqual(status, 200)
        self.assertIn("text/html", resp_headers.get("Content-Type", ""))
        self.assertIn(b"/auth/claim", html)

        status, _, _ = self._request("GET", "/auth/claim")
        self.assertEqual(status, 200)

        # 4. Poll after claim -> signed in with account token.
        polled, _ = self._get_json(f"/api/v2/pins/{pin_id}")
        token = polled["authToken"]
        self.assertEqual(token, "demo-account")

        # 5. Resources require valid account token and list the live server.
        status, _, _ = self._request("GET", "/api/v2/resources")
        self.assertEqual(status, 401)
        status, _, _ = self._request("GET", "/api/v2/resources", headers={"X-Plex-Token": "wrong"})
        self.assertEqual(status, 401)

        resources, _ = self._get_json("/api/v2/resources", headers={"X-Plex-Token": token})
        servers = [r for r in resources if r["provides"] == "server"]
        self.assertEqual(len(servers), 3)
        home = next(s for s in servers if s["name"] == "Living Room NAS")
        self.assertTrue(any(c["uri"] == f"http://127.0.0.1:{self.port}" for c in home["connections"]))

        # 6. Creating a new PIN resets signed-in state.
        status, _, data = self._request("POST", "/api/v2/pins")
        self.assertEqual(status, 201)
        self.assertIsNone(json.loads(data.decode("utf-8"))["authToken"])

    # ------------------------------------------------------------------
    # Audio byte-range streaming
    # ------------------------------------------------------------------

    def test_audio_byte_range_streaming(self):
        status, resp_headers, data = self._request(
            "GET", "/library/parts/1000/file.flac", headers={"Range": "bytes=0-3"}
        )
        self.assertEqual(status, 206)
        self.assertEqual(data, b"fLaC")
        self.assertEqual(resp_headers.get("Content-Range"), "bytes 0-3/260")

        status, _, _ = self._request(
            "GET", "/library/parts/1000/file.flac", headers={"Range": "bytes=9999-10000"}
        )
        self.assertEqual(status, 416)


if __name__ == "__main__":
    unittest.main()

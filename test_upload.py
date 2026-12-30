"""Runs upload.py against a stand-in for Google on this computer: python3 test_upload.py"""
import http.server, json, shutil, tempfile, threading, unittest, urllib.parse, urllib.request
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest import mock
import upload


class Google(http.server.BaseHTTPRequestHandler):
    def reply(self, code, body=None, **headers):
        self.send_response(code)
        data = json.dumps(body or {}).encode()
        for k, v in {**headers, "Content-Length": str(len(data))}.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def body(self):
        return self.rfile.read(int(self.headers.get("Content-Length") or 0))

    def do_POST(self):
        s, data = self.server, self.body()
        if self.path == "/revoke":
            s.revoked = dict(urllib.parse.parse_qsl(data.decode()))
            return self.reply(200)
        if self.path == "/token":
            s.tokens.append(dict(urllib.parse.parse_qsl(data.decode())))
            return self.reply(200, {"access_token": "A", "refresh_token": "R"})
        s.meta = json.loads(data)
        self.reply(200, Location=f"http://127.0.0.1:{s.server_port}/put")

    def do_PUT(self):
        s, data = self.server, self.body()
        span, size = self.headers["Content-Range"][6:].split("/")
        if s.fail and data and s.got:  # lose one answer after half of the chunk arrived
            s.fail = False
            s.got += data[:len(data) // 2]
            return self.reply(503)
        if data:
            assert int(span.split("-")[0]) == len(s.got), "chunk sent from the wrong place"
            s.got += data
        if len(s.got) == int(size):
            return self.reply(200, {"id": "VID"})
        self.reply(308, **({"Range": f"bytes=0-{len(s.got) - 1}"} if s.got else {}))

    def do_GET(self):
        s = self.server
        if "/channels" in self.path:
            return self.reply(200, {"items": [{"snippet": {"customUrl": s.handle}}]})
        status = dict(s.meta["status"])
        if s.locked:
            status = {"privacyStatus": "private"}
        self.reply(200, {"items": [{"status": status}]})

    def log_message(self, *_):
        pass


class UploadTest(unittest.TestCase):
    def setUp(self):
        self.answer = "yes"
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir)
        (self.dir / "videos").mkdir()
        self.data = bytes(range(256)) * 1000
        (self.dir / "videos/a.mp4").write_bytes(self.data)
        (self.dir / "videos/a.txt").write_text("Title\nTags: x, y\n\nLine 1\n\nLine 2\n")
        upload.save_private(self.dir / "keys/client_secret.json", {"installed": {"client_id": "i", "client_secret": "s"}})
        self.g = g = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Google)
        g.tokens, g.got, g.fail, g.locked, g.handle, g.meta = [], b"", False, False, "@stillrollingcinema", None
        threading.Thread(target=g.serve_forever, daemon=True).start()
        self.addCleanup(g.server_close)
        self.addCleanup(g.shutdown)
        base = f"http://127.0.0.1:{g.server_port}"
        for k, v in dict(TOKEN=base + "/token", REVOKE=base + "/revoke", API=base, KEYS=self.dir / "keys", VIDEOS=self.dir / "videos",
                         DONE=self.dir / "uploaded.json", CHUNK=100_000, RETRY=0).items():
            patch = mock.patch.object(upload, k, v)
            patch.start()
            self.addCleanup(patch.stop)

    def browser(self, url):
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(url).query))
        threading.Thread(target=lambda: urllib.request.urlopen(f"{q['redirect_uri']}/?code=C&state={q['state']}")).start()

    def run_it(self, *args):
        out = StringIO()
        with mock.patch("sys.argv", ["upload.py", *args]), mock.patch("webbrowser.open", self.browser), \
                mock.patch("builtins.input", lambda _: self.answer), redirect_stdout(out):
            upload.main()
        return out.getvalue()

    def test_signs_in_uploads_and_remembers(self):
        out = self.run_it("next")
        self.assertIn("shorts/VID is public", out)
        self.assertEqual(self.g.got, self.data)
        self.assertEqual(self.g.meta["snippet"], {"title": "Title", "description": "Line 1\n\nLine 2", "tags": ["x", "y"], "categoryId": "24"})
        self.assertIn("code_verifier", self.g.tokens[0])
        self.assertEqual((self.dir / "keys/token.json").stat().st_mode & 0o777, 0o600)
        self.g.got = b""
        self.assertIn("already on YouTube", self.run_it("a"))
        self.assertEqual(self.g.got, b"")

    def test_resumes_after_a_failure(self):
        self.g.fail = True
        self.run_it("a")
        self.assertFalse(self.g.fail)
        self.assertEqual(self.g.got, self.data)

    def test_refuses_another_channel(self):
        self.g.handle = "@someoneelse"
        with self.assertRaisesRegex(SystemExit, "Nothing was uploaded"):
            self.run_it("a")
        self.assertIsNone(self.g.meta)
        self.assertFalse((self.dir / "keys/token.json").exists())

    def test_says_when_youtube_keeps_it_private(self):
        self.g.locked = True
        self.assertIn("did not apply", self.run_it("a"))

    def test_needs_agreement_before_any_access(self):
        self.answer = "no"
        with self.assertRaisesRegex(SystemExit, "Nothing was uploaded"):
            self.run_it("a")
        self.assertEqual(self.g.tokens, [])

    def test_sign_out_revokes_and_deletes(self):
        self.assertIn("complies with the YouTube Terms of Service", self.run_it("a"))
        self.run_it("--sign-out")
        self.assertEqual(self.g.revoked, {"token": "R"})
        self.assertEqual([p.name for p in (self.dir / "keys").iterdir()], ["client_secret.json"])

    def test_cloud_uses_the_secrets_without_asking(self):
        shutil.rmtree(self.dir / "keys")
        self.answer = "no"
        with mock.patch.dict("os.environ", YT_CLIENT_ID="ci", YT_CLIENT_SECRET="cs", YT_REFRESH_TOKEN="rt\n"):
            out = self.run_it("a", "--unlisted")
        self.assertIn("is unlisted", out)
        self.assertEqual(self.g.tokens, [{"client_id": "ci", "client_secret": "cs", "grant_type": "refresh_token", "refresh_token": "rt"}])
        self.assertFalse((self.dir / "keys").exists())

    def test_schedules(self):
        self.assertIn("publishing at", self.run_it("a", "--at", "2099-01-05 18:30"))
        self.assertEqual(self.g.meta["status"]["privacyStatus"], "private")
        (self.dir / "uploaded.json").unlink()
        with self.assertRaisesRegex(SystemExit, "future"):
            self.run_it("a", "--at", "2020-01-05 18:30")


if __name__ == "__main__":
    unittest.main()

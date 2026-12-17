"""projects shots: real store images and a real site capture from a fixture, refused addresses, no second download"""
import json
import re
import struct
import sys
import tempfile
import threading
import unittest
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "pro-linkedin" / "scripts"))
from linkedin_ops import projects_shots  # noqa: E402

HITS = []


def png(width: int, height: int) -> bytes:
    """A real PNG of the given size (grey rows)"""
    def chunk(kind: bytes, body: bytes) -> bytes:
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
    rows = b"".join(b"\x00" + b"\x80" * width for _ in range(height))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b"")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        HITS.append(self.path)
        base = f"http://127.0.0.1:{self.server.server_port}"
        if self.path.startswith("/lookup"):
            body, kind = json.dumps({"results": [{"screenshotUrls": [f"{base}/img/a.png", f"{base}/img/b.png"], "ipadScreenshotUrls": []}]}).encode(), "application/json"
        elif self.path.startswith("/img/"):
            body, kind = png(90, 160), "image/png"
        elif self.path.startswith("/play"):
            body, kind = f'<img src="{base}/img/icon-aaaaaaaaaaaaaaaaaaaa=s64-rw"><img src="{base}/img/shot-bbbbbbbbbbbbbbbbbbbb=w526-h296-rw">'.encode(), "text/html"
        elif self.path.startswith("/img-play/"):
            body, kind = png(60, 100), "image/png"
        else:
            body, kind = b"<html><body style='background:#2a6;font:40px sans-serif'>Fixture site</body></html>", "text/html"
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.end_headers()
        self.wfile.write(body)


class ProjectsShotsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.addClassCleanup(cls.server.shutdown)
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    def run_shots(self, folder: Path, projects: list, **more) -> dict:
        scan = folder / "scan.json"
        scan.write_text(json.dumps({"projects": projects}), encoding="utf-8")
        with mock.patch.object(projects_shots, "IS_LOCAL_ALLOWED", True), \
                mock.patch.object(projects_shots, "APPLE_LOOKUP_URL", self.base + "/lookup"), \
                mock.patch.object(projects_shots, "PLAY_IMAGE_PATTERN", re.compile(r"(http://127\.0\.0\.1:\d+/img/[A-Za-z0-9\-]{20,})=w(\d+)-h(\d+)")), \
                mock.patch.object(projects_shots, "APPLE_ORIGINAL_SIZE", "orig.png"):
            return projects_shots.shots(str(scan), str(folder / "out"), **more)

    def projects(self):
        link = lambda url, store: {"url": url, "is_live": True, "is_store": store}  # noqa: E731
        return [{"name": "shop", "full_name": "maker/shop", "needs_ok": False,
                 "links": [link(self.base + "/site", False), link(self.base + "/store/apps.apple.com/kr/app/shop/id123", True),
                           link(self.base + "/play/store/apps/details?id=x.play.google.com", True)]},
                {"name": "secret", "full_name": "club/secret", "needs_ok": True, "links": [link(self.base + "/site", False)]}]

    def test_real_files_with_sources_and_no_second_download(self):
        with tempfile.TemporaryDirectory() as home:
            folder = Path(home)
            first = self.run_shots(folder, self.projects())
            items = json.loads((folder / "out" / "shots.json").read_text(encoding="utf-8"))["items"]
            kinds = sorted(item["kind"] for item in items)
            self.assertEqual(kinds, ["site", "site", "store_apple", "store_apple", "store_play"], first)
            apple = next(item for item in items if item["kind"] == "store_apple")
            self.assertEqual((apple["width"], apple["height"]), (90, 160))
            self.assertTrue(apple["source_url"].startswith(self.base))
            phone = next(item for item in items if item["file"].endswith("site_phone.png"))
            self.assertEqual((phone["width"], phone["height"]), (780, 1688))  # 390x844 at 2x: a real capture
            self.assertEqual(first["skipped_private"], 1)
            HITS.clear()
            self.run_shots(folder, self.projects())
            self.assertFalse([hit for hit in HITS if hit.startswith("/img")], HITS)  # no picture downloaded again (only the small lists are asked)

    def test_a_square_picture_is_not_kept_as_a_screenshot(self):
        with tempfile.TemporaryDirectory() as home, mock.patch(f"{__name__}.png", side_effect=lambda w, h, real=png: real(64, 64)):
            done = self.run_shots(Path(home), [{**self.projects()[0], "links": self.projects()[0]["links"][1:2]}])
            self.assertEqual((done["pictures"], done["refused"]), (0, 2), done)

    def test_private_network_addresses_are_refused(self):
        for url in ("http://127.0.0.1/x", "http://192.168.1.5/", "http://10.0.0.2/", "http://169.254.169.254/latest", "file:///etc/passwd", "ftp://example.com"):
            self.assertIsNotNone(projects_shots.refusal_reason(url), url)

    def test_a_failed_page_is_listed_and_the_rest_goes_on(self):
        with tempfile.TemporaryDirectory() as home:
            projects = self.projects()
            projects[0]["links"].insert(0, {"url": "http://127.0.0.1:1/dead", "is_live": True, "is_store": False})
            done = self.run_shots(Path(home), projects)
            self.assertEqual(done["refused"], 1)
            self.assertEqual(done["pictures"], 5)


if __name__ == "__main__":
    unittest.main()

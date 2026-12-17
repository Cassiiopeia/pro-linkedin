"""A small GitHub: one user with two organizations and 60 repositories, plus the sites their links point to"""
import base64
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(sys.argv[1])
BASE = f"http://127.0.0.1:{PORT}"
OWNERS = {"maker": "User", "club-one": "Organization", "club-two": "Organization", "friend-team": "Organization"}


def repo(owner, name, **more):
    return {"name": name, "full_name": f"{owner}/{name}", "html_url": f"https://example.test/{owner}/{name}", "private": False,
            "fork": False, "size": 10, "description": "", "topics": [], "homepage": "", "archived": False, "default_branch": "main",
            "created_at": "2025-01-01T00:00:00Z", "pushed_at": "2026-11-01T00:00:00Z", "stargazers_count": 0,
            "owner": {"type": OWNERS[owner], "login": owner}, **more}


# 특징이 있는 저장소 몇 개와 나머지는 평범한 것
REPOS = [repo("maker", "shipped-app", homepage=BASE + "/site/shipped"), repo("club-one", "prize-winner"),
         repo("club-two", "secret-work", private=True), repo("maker", "forked-thing", fork=True), repo("maker", "java-homework"),
         repo("maker", "nothing-inside", size=0), repo("club-one", "not-mine"), repo("maker", "maker")]
REPOS += [repo("maker", f"plain-{n}", pushed_at="2025-03-01T00:00:00Z") for n in range(52)]
OUTSIDE = [repo("friend-team", "shared-tool"), repo("friend-team", "told-by-user")]  # in no list of the user
FILES = {"shipped-app": {"build.gradle": "plugins { id 'org.springframework.boot' }", "Dockerfile": "FROM x",
                         ".github/workflows/ci.yml": "on: push", "test/app_test.py": "x"},
         "prize-winner": {"package.json": '{"dependencies": {"react": "1"}}'}}
README = {"shipped-app": f"# Shipped\nGet it: {BASE}/site/store/apps.apple.com\n![screen](docs/screen.png)\n![badge](https://img.shields.io/x.svg)\n",
          "prize-winner": "# Prize\n2026 해커톤 대상 수상\n"}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, data, status=200, kind="application/json"):
        body = data.encode() if isinstance(data, str) else json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path, _, query = self.path.partition("?")
        parts = path.strip("/").split("/")
        if path.startswith("/site/"):
            return self._send('<meta property="og:image" content="/share.png">', kind="text/html")
        if any(part.startswith("page=") and part != "page=1" for part in query.split("&")):
            return self._send([])
        if parts[0] == "users" and parts[-1] == "orgs":
            return self._send([{"login": "club-one"}, {"login": "club-two"}])
        if parts[0] in ("users", "orgs") and parts[-1] == "repos":
            return self._send([r for r in REPOS if r["full_name"].startswith(parts[1] + "/") and not r["private"]])
        if path == "/search/commits":
            return self._send({"items": [{"repository": {"full_name": "friend-team/shared-tool", "fork": False}}]})
        if parts[0] == "repos" and len(parts) == 3:
            found = [r for r in REPOS + OUTSIDE if r["full_name"] == "/".join(parts[1:])]
            return self._send(found[0]) if found else self._send({}, 404)
        name = parts[2] if parts[0] == "repos" and len(parts) > 2 else ""
        rest = "/".join(parts[3:])
        if rest == "contributors":
            mine = 0 if name == "not-mine" else 40 if name == "shipped-app" else 6
            return self._send([{"login": "maker", "contributions": mine}, {"login": "friend", "contributions": 10}])
        if rest == "languages":
            return self._send({"Java": 100} if name == "shipped-app" else {"Python": 100})
        if rest == "readme":
            return self._send({"content": base64.b64encode(README[name].encode()).decode()}) if name in README else self._send({}, 404)
        if rest.startswith("git/trees"):
            return self._send({"tree": [{"path": p, "type": "blob"} for p in FILES.get(name, {})]})
        if rest == "releases":
            return self._send([{"tag_name": "v1.0.0"}] if name == "shipped-app" else [])
        if rest.startswith("contents/"):
            content = FILES.get(name, {}).get(rest.removeprefix("contents/"))
            return self._send({"content": base64.b64encode(content.encode()).decode()}) if content else self._send({}, 404)
        return self._send({}, 404)


class Server(ThreadingHTTPServer):
    request_queue_size = 128  # the scan opens many connections at once


Server(("127.0.0.1", PORT), Handler).serve_forever()

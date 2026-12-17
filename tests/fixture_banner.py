"""Throwaway profile page with a cover photo editor. Modes: ko, two_step (Apply, then Save), hidden_input (the picker opens from a
button and the file field is outside the window), shadow (window inside a shadow root), refuse, no_banner, odd_labels, stuck, member_other"""
import base64
import json
import sys
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from png_fixture import write_plain_png

STATE, MODE = [], set()
with tempfile.TemporaryDirectory() as folder:
    write_plain_png(Path(folder) / "old.png", 1584, 396, (44, 62, 80))
    PICTURES = {"old": (Path(folder) / "old.png").read_bytes()}
TEXTS = {"en": {"edit": "Edit background photo", "view": "View background photo", "title": "Cover photo", "change": "Change photo", "upload": "Upload photo",
                "delete": "Delete photo", "apply": "Apply", "save": "Save changes", "refused": "This image could not be processed"},
         "ko": {"edit": "배경 사진 수정", "view": "배경 사진 보기", "title": "배경 사진", "change": "사진 변경", "upload": "사진 업로드",
                "delete": "사진 삭제", "apply": "적용", "save": "변경 사항 저장", "refused": "이미지를 처리할 수 없습니다"}}


def profile() -> str:
    t = dict(TEXTS["ko" if "ko" in MODE else "en"])
    if "odd_labels" in MODE:
        t.update(change="Swap it", upload="From this computer")
    current = list(PICTURES)[-1]
    banner = "" if "no_banner" in MODE and current == "old" else \
        f'<img id=banner src="/dms/image/v2/{current}/cover/0/{len(STATE)}?e=1&t={len(STATE)}" style="width:100%;height:220px;object-fit:cover;display:block" alt="">'
    window = f"""<div role=dialog id=editor style="position:fixed;inset:60px 160px;background:#fff;border:1px solid #999;border-radius:12px;padding:24px">
<h2>{t['title']}</h2><div id=host></div><p id=wrong role=alert></p>
<button id=remove>{t['delete']}</button> <button id=change>{t['change']}</button>
<span id=picker hidden>{"" if "hidden_input" in MODE else "<input type=file id=file hidden>"}<button id=upload>{t['upload']}</button></span>
<button id=apply hidden>{t['apply']}</button> <button id=save hidden>{t['save']}</button></div>"""
    return f"""<!doctype html><meta charset=utf-8><title>profile</title><body style="margin:0;font-family:sans-serif;background:#f4f2ee">
<header><nav><button>{t['upload']}</button></nav></header><input type=file id=stray hidden>
<main style="width:1100px;margin:auto;background:#fff"><section style="position:relative">{banner}
<button aria-label="{t['view']}">o</button><button aria-label="{t['edit']}" id=pencil style="position:absolute;right:16px;top:16px">✎</button>
<h1 style="padding:0 24px">Robin Example</h1><p style="padding:0 24px 24px">Builds small tools</p></section></main>
<script>
const MODE = {json.dumps(sorted(MODE))}, has = name => MODE.includes(name);
pencil.onclick = () => {{
  const holder = document.createElement('div');
  document.body.append(holder);
  const root = has('shadow') ? holder.attachShadow({{mode: 'open'}}) : holder;
  root.innerHTML = {json.dumps(window)};
  const $ = id => root.querySelector('#' + id);
  let data = null;
  const take = input => {{ const reader = new FileReader(); reader.onload = () => {{ data = reader.result;
      $('host').innerHTML = '<img style="width:100%" src="' + URL.createObjectURL(input.files[0]) + '">';
      $('apply').hidden = !has('two_step'); $('save').hidden = has('two_step'); }}; reader.readAsDataURL(input.files[0]); }};
  $('remove').onclick = () => fetch('/__save', {{method: 'POST', body: JSON.stringify({{kind: 'banner-delete'}})}});
  $('change').onclick = () => $('picker').hidden = false;
  const input = has('hidden_input') ? document.querySelector('#stray') : $('file');
  input.onchange = () => take(input);
  $('upload').onclick = () => input.click();
  $('apply').onclick = () => setTimeout(() => {{ $('apply').hidden = true; $('save').hidden = false; }}, 1500);
  $('save').onclick = () => {{
    if (has('refuse')) {{ $('wrong').textContent = {json.dumps(t['refused'])}; return; }}
    fetch('/__save', {{method: 'POST', body: JSON.stringify({{kind: 'banner', data}})}}).then(() => {{ if (!has('stuck')) holder.remove(); }});
  }};
}};
</script>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, body, kind="text/html; charset=utf-8", status=200):
        data = body if isinstance(body, bytes) else body.encode()
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        entry = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if entry["kind"] == "banner":
            name = f"new{len(STATE) + 1}"
            PICTURES[name] = base64.b64decode(entry.pop("data").split(",")[1])
            entry["bytes"] = len(PICTURES[name])
        if "stuck" not in MODE:
            STATE.append(entry)
        else:
            PICTURES.popitem()
        self._send("{}", "application/json")

    def do_GET(self):
        path, _, query = self.path.partition("?")
        if path == "/__mode":
            MODE.clear()
            MODE.update(filter(None, query.split("&")))
            return self._send("{}", "application/json")
        if path == "/__state":
            return self._send(json.dumps(STATE), "application/json")
        if path == "/in/me/":
            self.send_response(302)
            self.send_header("Location", f"/in/{'other-member' if 'member_other' in MODE else 'fixture-member'}/")
            self.end_headers()
            return None
        if path.startswith("/dms/image/"):
            return self._send(PICTURES[path.split("/")[4]], "image/png")
        return self._send(profile() if path.startswith("/in/") else "<main>feed</main>")


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), Handler).serve_forever()

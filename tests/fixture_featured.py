"""Throwaway profile with a Featured section as the real site shows it: its address answers with the profile, the pencil leads to the
list, a link goes in through +, Add a link, the address, Add, then title and description; a toast says Saving.
Modes: ko, oldest_first, address (the list has its own address), refuse, lost (saved, but the list never shows it), slow, odd_labels, member_other"""
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

CARDS, STATE, MODE = [], [], set()
TEXTS = {"en": {"pencil": "Edit featured", "plus": "Add featured", "section": "Featured", "addsection": "Add profile section", "group": "Recommended",
                "link": "Add a link", "post": "Add a post", "url": "Paste or type a link to an article, file or video.", "add": "Add", "title": "Title",
                "description": "Description", "picture": "Edit thumbnail", "apply": "Apply", "save": "Save", "saving": "Saving", "delete": "Delete", "ask": "Delete this item?",
                "edit": "Edit", "refused": "Please enter a valid title", "notify": "Share this update with your network", "search": ""},
         "ko": {"pencil": "추천 항목 수정", "plus": "추천 항목 추가", "section": "추천", "addsection": "프로필 섹션 추가", "group": "추천 항목",
                "link": "링크 추가", "post": "게시물 추가", "url": "글, 파일 또는 동영상의 링크를 붙여 넣거나 입력하세요.", "add": "추가", "title": "제목",
                "description": "설명", "picture": "썸네일 이미지 수정", "apply": "적용", "save": "저장", "saving": "저장 중", "delete": "삭제", "ask": "이 항목을 삭제할까요?",
                "edit": "수정", "refused": "올바른 제목을 입력하세요", "notify": "인맥에게 이 소식을 알리기", "search": ""}}

PAGE = """<!doctype html><meta charset=utf-8><title>profile</title><body style="margin:0;font-family:sans-serif;background:#f4f2ee">
<header><nav><button>Home</button></nav></header><main id=main style="width:1100px;margin:auto;background:#fff;padding:16px"></main>
<footer><div role=textbox contenteditable=true id=search style="border:1px solid;min-height:20px"></div></footer>
<script>
const ME = location.pathname.split('/').slice(0, 3).join('/') + '/';
const T = @@T@@, MODE = @@MODE@@, IS_LIST = @@LIST@@, has = name => MODE.includes(name);
let cards = @@CARDS@@;
const send = data => fetch('/__save', {method: 'POST', body: JSON.stringify(data)}).then(r => r.json()).then(all => cards = all);
const el = html => { const box = document.createElement('div'); box.innerHTML = html; return box.firstElementChild; };
const card = (c, buttons) => `<li style="display:inline-block;width:240px;vertical-align:top;margin:8px;border:1px solid #ccc">
  ${c.picture ? `<img src="${c.picture}" width=240 height=126>` : ''}<h3>${c.title}</h3><p>${c.description || ''}</p>
  ${buttons ? `<button aria-label="${T.edit} ${c.title}" onclick="form(${c.id})">e</button><button onclick="drop(${c.id})">${T.delete}</button>` : ''}</li>`;
function profile() {
  history.replaceState({}, '', ME);
  main.innerHTML = `<section><h1>Robin Example</h1><button onclick="sections()">${T.addsection}</button></section><section><h2>About</h2><button aria-label="Edit about">e</button></section>`
    + (cards.length ? `<section><h2>${T.section}</h2><button aria-label="${T.plus}" onclick="menu()">+</button>
       <button aria-label="${T.pencil}" onclick="list()">e</button><ul>${cards.map(c => card(c, false)).join('')}</ul></section>` : '');
}
function list() {
  history.pushState({}, '', ME + 'details/featured/');
  main.innerHTML = `<section><h2>${T.section}</h2><button aria-label="${T.plus}" onclick="menu()">+</button><ul>${cards.map(c => card(c, true)).join('')}</ul></section>`;
}
const isList = () => location.pathname.includes('/details/');
const redraw = () => isList() ? list() : profile();
function dialog(html) { const d = el(`<div role=dialog style="position:fixed;inset:80px 200px auto;background:#fff;border:1px solid;padding:24px">${html}</div>`); document.body.append(d); return d; }
function sections() { const d = dialog(`<h2>${T.addsection}</h2><button id=g>${T.group}</button><div id=more hidden><button id=f>${T.plus}</button></div>`);
  d.querySelector('#g').onclick = () => d.querySelector('#more').hidden = false;
  d.querySelector('#f').onclick = () => { d.remove(); menu(); }; }
function menu() { const m = el(`<div role=menu><button role=menuitem>${T.post}</button><button role=menuitem id=l>${T.link}</button></div>`);
  main.prepend(m); m.querySelector('#l').onclick = () => { m.remove(); link(); }; }
function link() {
  const d = dialog(`<h2>${T.link}</h2><input aria-label="${has('odd_labels') ? 'Where is it?' : T.url}"><button id=a disabled>${T.add}</button>`);
  const box = d.querySelector('input'), add = d.querySelector('#a');
  box.oninput = () => add.disabled = !box.value.startsWith('http');
  add.onclick = () => setTimeout(() => { d.remove(); form(null, box.value); }, has('slow') ? 4000 : 800);
}
function form(id, url) {
  const old = cards.find(c => c.id === id) || {title: 'Title from the page', description: 'Text from the page', url};
  const name = has('odd_labels') ? 'What is it called' : T.title;
  const d = dialog(`<h2>${T.section}</h2><img src="/__old.png" width=200 height=80 alt=""><button id=pic>${T.picture}</button>
    <label>${name}* <input id=t maxlength=100></label><label>${T.description} <textarea id=x maxlength=500></textarea></label>
    <label><input type=checkbox id=n checked> ${T.notify}</label><p role=alert id=bad></p><button id=s>${T.save}</button>`);
  const $ = q => d.querySelector(q); let picture = old.picture || '';
  $('#t').value = old.title; $('#x').value = old.description;
  $('#pic').onclick = () => { const file = document.createElement('input'); file.type = 'file';
    file.onchange = () => { const r = new FileReader(); r.onload = () => { const crop = dialog(`<h2>Crop</h2><img src="${r.result}" width=300><button>${T.apply}</button>`);
      crop.querySelector('button').onclick = () => { picture = r.result; $('img').src = r.result; crop.remove(); }; }; r.readAsDataURL(file.files[0]); }; file.click(); };
  $('#s').onclick = () => {
    if (has('refuse')) { $('#bad').textContent = T.refused; return; }
    const toast = el(`<div role=status>${T.saving}</div>`); document.body.append(toast);
    send({kind: id === null ? 'add' : 'change', id, url: old.url, title: $('#t').value, description: $('#x').value, notify: $('#n').checked, picture})
      .then(() => setTimeout(() => { toast.remove(); d.remove(); redraw(); }, has('slow') ? 3000 : 500));
  };
}
function drop(id) { const d = dialog(`<h2>${T.ask}</h2><button>${T.delete}</button>`);
  d.querySelector('button').onclick = () => send({kind: 'delete', id}).then(() => { d.remove(); redraw(); }); }
IS_LIST ? list() : profile();
</script>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, body, kind="text/html; charset=utf-8"):
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.end_headers()
        self.wfile.write(body.encode())

    def do_POST(self):
        entry = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        STATE.append({**entry, "picture": len(entry.get("picture") or "")})
        if entry["kind"] == "add" and "lost" not in MODE:
            new = {**entry, "id": len(STATE)}
            CARDS.append(new) if "oldest_first" in MODE else CARDS.insert(0, new)
        elif entry["kind"] == "delete":
            CARDS[:] = [card for card in CARDS if card["id"] != entry["id"]]
        self._send(json.dumps(CARDS), "application/json")

    def do_GET(self):
        path, _, query = self.path.partition("?")
        if path == "/__mode":
            MODE.clear()
            MODE.update(filter(None, query.split("&")))
            if "empty" in MODE:
                CARDS.clear()
                STATE.clear()
            return self._send("{}", "application/json")
        if path in ("/__state", "/__cards"):
            return self._send(json.dumps(STATE if path == "/__state" else [{k: v for k, v in c.items() if k != "picture"} for c in CARDS]), "application/json")
        if path == "/in/me/" or path.startswith("/in/me/details/") and "address" not in MODE:
            self.send_response(302)
            self.send_header("Location", f"/in/{'other-member' if 'member_other' in MODE else 'fixture-member'}/")
            self.end_headers()
            return None
        is_list = "/details/featured/" in path and "address" in MODE
        values = {"T": TEXTS["ko" if "ko" in MODE else "en"], "MODE": sorted(MODE), "LIST": is_list, "CARDS": CARDS}
        page = PAGE
        for name, value in values.items():
            page = page.replace(f"@@{name}@@", json.dumps(value))
        return self._send(page if path.startswith("/in/") else "<main>feed</main>")


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), Handler).serve_forever()

"""Throwaway profile with a Featured section as the real site shows it: the list answers only under the member's own name (/in/me/... goes
back to the profile), its overflow menu offers Add a link, one window takes the address, Add, then title and description; a toast says Saving.
Modes: ko, oldest_first, by_dialog (the list is reached only through Add to profile > Featured), pencil (older page: pencil and + on the
profile), refuse, lost (saved, but the list never shows it), slow, odd_labels, late_preview (the page replaces the typed title once), late_list (the cards come a second after the page, the first press
of the menu is lost, and a list scrolled too early has no buttons on its cards), member_other,
no_preview (a link whose page cannot be loaded: Try again never helps), preview_second (Try again helps the first time),
broken (Card 3 is refused twice), broken_once (Card 3 is refused the first time), stay (the list changes only after loading it again)"""
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

CARDS, STATE, MODE = [], [], set()
TEXTS = {"en": {"menu": "Featured overflow menu", "dismiss": "Dismiss", "back": "Back", "article": "Add an article", "image": "Add an image", "document": "Add a document", "empty": "Nothing to see for now", "other": ["Get started", "Position", "Education", "About", "Skills"],
                "pencil": "Edit featured", "plus": "Add featured", "section": "Featured", "addsection": "Add profile section", "group": "Recommended",
                "link": "Add a link", "post": "Add a post", "url": "Paste or type a link to an article, file or video.", "add": "Add", "title": "Title",
                "description": "Description", "picture": "Choose thumbnail image", "apply": "Apply", "save": "Save", "saving": "Saving", "again": "Try again", "unloaded": "We couldn't load a preview for this link.", "delete": "Delete", "ask": "Delete this item?",
                "edit": "Edit", "refused": "Please enter a valid title", "notify": "Share this update with your network", "search": ""},
         "ko": {"menu": "추천 항목 더보기 메뉴", "dismiss": "닫기", "back": "뒤로", "article": "글 추가", "image": "이미지 추가", "document": "문서 추가", "empty": "아직 항목이 없습니다", "other": ["시작하기", "경력", "학력", "소개", "보유기술"],
                "pencil": "추천 항목 수정", "plus": "추천 항목 추가", "section": "추천", "addsection": "프로필 섹션 추가", "group": "추천 항목",
                "link": "링크 추가", "post": "게시물 추가", "url": "글, 파일 또는 동영상의 링크를 붙여 넣거나 입력하세요.", "add": "추가", "title": "제목",
                "description": "설명", "picture": "썸네일 이미지 선택", "apply": "적용", "save": "저장", "saving": "저장 중", "again": "다시 시도", "unloaded": "링크 미리보기를 불러올 수 없습니다.", "delete": "삭제", "ask": "이 항목을 삭제할까요?",
                "edit": "수정", "refused": "올바른 제목을 입력하세요", "notify": "인맥에게 이 소식을 알리기", "search": ""}}

PAGE = """<!doctype html><meta charset=utf-8><title>profile</title><body style="margin:0;min-height:2600px;font-family:sans-serif;background:#f4f2ee">
<header><nav><button>Home</button></nav></header><main id=main style="width:1100px;margin:auto;background:#fff;padding:16px"></main>
<footer><select aria-label="Select language"><option>English (English)</option></select><div role=textbox contenteditable=true id=search style="border:1px solid;min-height:20px"></div></footer>
<script>
const ME = location.pathname.split('/').slice(0, 3).join('/') + '/';
const T = @@T@@, MODE = @@MODE@@, IS_LIST = @@LIST@@, has = name => MODE.includes(name);
let cards = @@CARDS@@;
const send = data => fetch('/__save', {method: 'POST', body: JSON.stringify(data)}).then(r => r.json()).then(all => cards = all);
const el = html => { const box = document.createElement('div'); box.innerHTML = html; return box.firstElementChild; };
const named = (verb, title) => has('ko') ? `${title} ${verb}` : `${verb} ${title}`;
const card = (c, buttons) => `<li style="display:inline-block;width:240px;vertical-align:top;margin:8px;border:1px solid #ccc">
  ${c.picture ? `<img src="${c.picture}" width=240 height=126>` : ''}<h3>${c.title}</h3><p>${c.description || ''}</p>
  ${!buttons ? '' : has('pencil') ? `<button aria-label="${T.edit} ${c.title}" onclick="window.form(${c.id})">e</button><button onclick="drop(${c.id})">${T.delete}</button>`
    : `<a href="${c.url}" aria-label="Link ${c.title} ${c.description}">o</a><button aria-label="${named(T.edit, c.title)}" onclick="window.form(${c.id})">e</button><button aria-label="${named(T.delete, c.title)}" onclick="drop(${c.id})">d</button>`}</li>`;
function profile() {
  history.replaceState({}, '', ME);
  main.innerHTML = `<section><h1>Robin Example</h1><button onclick="sections()">${T.addsection}</button></section><section><h2>About</h2><button aria-label="Edit about">e</button></section>`
    + (cards.length && !has('pencil') ? `<section><h2>${T.section}</h2><ul>${cards.map(c => card(c, false)).join('')}</ul></section>` : '')
    + (cards.length && has('pencil') ? `<section><h2>${T.section}</h2><button aria-label="${T.plus}" onclick="menu()">+</button>
       <button aria-label="${T.pencil}" onclick="list()">e</button><ul>${cards.map(c => card(c, false)).join('')}</ul></section>` : '');
}
let isFirst = true, isScrolled = false;
function list() {
  if (has('late_list') && isFirst) { isFirst = false; history.pushState({}, '', ME + 'details/featured/');
    main.innerHTML = `<section><h2>${T.section}</h2><button aria-label="${T.menu}">+</button></section>`;
    setTimeout(() => { isScrolled = scrollY > 0; scrollTo(0, 0); list(); }, 2500); setTimeout(() => { const b = main.querySelector('button'); b.onclick = () => b.onclick = menu; }, 2550); return; }
  history.pushState({}, '', ME + 'details/featured/');
  main.innerHTML = `<section><h2>${T.section}</h2><button aria-label="${has('pencil') ? T.plus : T.menu}" onclick="menu()">+</button>
    <ul>${cards.map(c => card(c, !isScrolled)).join('')}</ul><p style="height:1800px">${cards.length ? 'Text below the list' : T.empty}</p></section>`;
}
const isList = () => location.pathname.includes('/details/');
const redraw = () => isList() ? list() : profile();
function dialog(html) { const d = el(`<div role=dialog style="position:fixed;inset:80px 200px auto;background:#fff;border:1px solid;padding:24px">${html}</div>`); document.body.append(d); return d; }
function sections() {
  if (!has('pencil')) { const d = dialog(`<h2>${T.addsection}</h2>${T.other.concat(T.section).map(name => `<button>${name}</button>`).join('')}`);
    d.querySelector('button:last-child').onclick = () => { d.remove(); list(); }; return; }
  const d = dialog(`<h2>${T.addsection}</h2><button id=g>${T.group}</button><div id=more hidden><button id=f>${T.plus}</button></div>`);
  d.querySelector('#g').onclick = () => d.querySelector('#more').hidden = false;
  d.querySelector('#f').onclick = () => { d.remove(); menu(); }; }
function menu() { const m = el(`<div role=menu><button role=menuitem>${T.post}</button><button role=menuitem>${T.article}</button>
    <button role=menuitem id=l>${T.link}</button><button role=menuitem>${T.image}</button><button role=menuitem>${T.document}</button></div>`);
  main.prepend(m); m.querySelector('#l').onclick = () => { m.remove(); link(); }; }
function link() {
  const d = dialog(`<h2>${T.link}</h2><input aria-label="${has('odd_labels') ? 'Where is it?' : T.url}"><button id=a disabled>${T.add}</button>
    <button>${T.dismiss}</button><button>${T.back}</button><button disabled>${T.save}</button>`);
  const box = d.querySelector('input'), add = d.querySelector('#a');
  box.oninput = () => add.disabled = !box.value.startsWith('http');
  const go = () => { d.remove(); form(null, box.value); };
  const fail = isLast => { add.disabled = true; const p = el(`<div><p>${T.unloaded}</p><button>${T.again}</button></div>`); d.append(p);
    p.querySelector('button').onclick = () => { p.remove(); setTimeout(() => isLast ? go() : fail(false), 700); }; };
  add.onclick = () => setTimeout(() => has('no_preview') || has('preview_second') ? fail(has('preview_second')) : go(), has('slow') ? 4000 : 800);
}
function form(id, url) {
  const old = cards.find(c => c.id === id) || {title: 'Title from the page', description: 'Text from the page', url};
  const name = has('odd_labels') ? 'What is it called' : T.title;
  const d = dialog(`<h2>${T.section}</h2><img src="/__old.png" width=200 height=80 alt=""><button id=pic>${T.picture}</button>
    <label>${name}* <input id=t maxlength=100></label><label>${T.description} <textarea id=x maxlength=500></textarea></label>
    <label><input type=checkbox id=n checked> ${T.notify}</label><p role=alert id=bad></p><button id=s>${T.save}</button>`);
  const $ = q => d.querySelector(q); let picture = old.picture || '';
  if (has('late_preview') && id === null) setTimeout(() => $('#t').value = 'Title from the page', 1500);
  $('#t').value = old.title; $('#x').value = old.description;
  $('#pic').onclick = () => { const file = document.createElement('input'); file.type = 'file';
    file.onchange = () => { const r = new FileReader(); r.onload = () => { const crop = dialog(`<h2>Crop</h2><img src="${r.result}" width=300><button>${T.apply}</button>`);
      crop.querySelector('button').onclick = () => { picture = r.result; $('img').src = r.result; crop.remove(); }; }; r.readAsDataURL(file.files[0]); }; file.click(); };
  $('#s').onclick = () => {
    if (has('refuse') || $('#t').value === 'Card 3' && (has('broken') || has('broken_once') && !sessionStorage.refused)) { sessionStorage.refused = 1; $('#bad').textContent = T.refused; return; }
    const toast = el(`<div role=status>${T.saving}</div>`); document.body.append(toast);
    send({kind: id === null ? 'add' : 'change', id, url: old.url, title: $('#t').value, description: $('#x').value, notify: $('#n').checked, picture})
      .then(() => setTimeout(() => { toast.remove(); d.remove(); if (!has('stay')) redraw(); }, has('slow') ? 3000 : 500));
  };
}
function drop(id) { const d = dialog(`<h2>${T.ask}</h2><button>${T.back}</button><button id=yes>${T.delete}</button>`);
  d.querySelector('#yes').onclick = () => send({kind: 'delete', id}).then(() => { d.remove(); redraw(); }); }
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
        elif entry["kind"] == "change":
            CARDS[:] = [{**card, **{k: v for k, v in entry.items() if k != "kind"}} if card["id"] == entry["id"] else card for card in CARDS]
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
        if path == "/in/me/" or path.startswith("/in/me/") or "/details/" in path and MODE & {"by_dialog", "pencil"}:
            self.send_response(302)
            self.send_header("Location", f"/in/{'other-member' if 'member_other' in MODE else 'fixture-member'}/")
            self.end_headers()
            return None
        is_list = path.startswith("/in/fixture-member/details/featured/")
        values = {"T": TEXTS["ko" if "ko" in MODE else "en"], "MODE": sorted(MODE), "LIST": is_list, "CARDS": CARDS}
        page = PAGE
        for name, value in values.items():
            page = page.replace(f"@@{name}@@", json.dumps(value))
        return self._send(page if path.startswith("/in/") else "<main>feed</main>")


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), Handler).serve_forever()

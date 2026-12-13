"""Throwaway LinkedIn-shaped fixture site. Every accepted change is appended to STATE and listed at /__state"""
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

STATE = []
MODE = set()

COMMON = """<script>
const send = (kind, data) => fetch('/__save', {method:'POST', body: JSON.stringify({kind, ...data})})
  .then(r => { if (!r.ok) throw new Error('rejected'); });
const preview = (input, host) => { if (!MODE.includes('noimage') && input.files.length)
  host.insertAdjacentHTML('beforeend', '<img width=20 height=20 src="' + URL.createObjectURL(input.files[0]) + '">'); };
</script>"""

FEED = """<button onclick="d.showModal()">Start a post</button>
<dialog id=d>
  <div role=textbox contenteditable=true aria-placeholder="Share your thoughts ..." style="border:1px solid;min-height:60px"></div>
  <button onclick="f.hidden=false">Add media</button>
  <input type=file id=f hidden onchange="n.hidden=false;preview(f,d)">
  <button id=n hidden onclick="this.hidden=true">Next</button>
  <button onclick="send('post',{text:d.querySelector('[role=textbox]').innerText, file:f.files.length}).then(()=>{const b=d.querySelector('[role=textbox]');const p=document.createElement('div');p.innerText=b.innerText;document.body.append(p);b.innerText='';d.close()})">Post</button>
</dialog>"""

FORM = """<div role=dialog style="border:2px solid;padding:8px">
  <label>Title* <input id=t></label><label>Issuer <input id=i></label>
  <label>Month <select id=m><option value="">Month</option><option value="1">January</option><option value="12">December</option></select></label>
  <label>Year <select id=y><option value="">Year</option><option value="2025">2025</option><option value="2026">2026</option></select></label>
  <label>Description <textarea id=desc></textarea></label>
  <button onclick="menu.hidden=false">Add media</button><input type=file id=stray hidden onchange="preview(stray,sheet)">
  <div id=menu hidden role=menu><button role=menuitem onclick="menu.hidden=true;if(MODE.includes('nomedia')){stray.hidden=false;return}stray.remove();media.hidden=false">Add an image</button></div>
  <button id=save onclick="send(window.EDIT?'award-edit':'award',{id:window.EDIT,title:t.value,issuer:i.value,month:m.value,year:y.value,description:desc.value,media:window.mt||''}).then(()=>sheet.remove())">Save</button>
</div>
<div role=dialog id=media hidden style="border:2px solid red;padding:8px">
  <input type=file id=f onchange="preview(f,media)"><label>Title <input id=mtitle></label>
  <button onclick="window.mt=mtitle.value+':'+f.files.length;media.hidden=true">Save</button>
</div>
<script>const sheet=document.querySelector('[role=dialog]');
if (window.ROW) { t.value=ROW.title; i.value=ROW.issuer; m.value=ROW.month; y.value=ROW.year; desc.value=ROW.description; }</script>"""

CERT = """<div role=dialog><label>Name* <input id=n></label><label>Issuing organization* <input id=o></label>
  <fieldset>Issue <label>Month <select id=m1><option value="">Month</option><option value="3">March</option></select></label>
  <label>Year <select id=y1><option value="">Year</option><option>2026</option></select></label></fieldset>
  <fieldset>Expiry <label>Month <select id=m2><option value="">Month</option><option value="3">March</option></select></label>
  <label>Year <select id=y2><option value="">Year</option><option>2029</option></select></label></fieldset>
  <label>Credential ID <input id=cid></label><label>Credential URL <input id=curl></label>
  <button onclick="send('cert',{name:n.value,org:o.value,month:m1.value,year:y1.value,em:m2.value,ey:y2.value,cid:cid.value,url:curl.value}).then(()=>location.href='/in/me/details/certifications/')">Save</button></div>"""

POST = """<article id=post><p>A post</p>
  <button onclick="document.querySelector('#top [role=textbox]').focus()">Comment</button>
  <div id=top><div role=textbox contenteditable=true aria-label="Text editor for creating comment" style="border:1px solid"></div>
  <button onclick="add(this,'comment')">Comment</button></div>
  <div id=comments>
    <article class="comments-comment-entity" data-who="Alex Kim"><b>Alex Kim</b><p>Great work on this</p><button onclick="reply(this)">Reply</button><div class=slot></div>
      <article class="comments-comment-entity" data-who="Sam Lee"><b>Sam Lee</b><p>Agreed, very nice</p><button onclick="reply(this)">Reply</button><div class=slot></div></article>
    </article>
    <div componentkey="x:li:comment:(ugcPost:1,3)"><div componentkey="y:li:comment:(ugcPost:1,3)" data-who="Alex Kim"><b>Alex Kim</b><p>Second thought</p><button onclick="reply(this)">Reply</button><div class=slot></div></div></div>
  </div></article>
<script>
function add(button, kind, who) {
  const box = button.parentElement.querySelector('[role=textbox]');
  send(kind, {text: box.innerText, to: who || ''}).then(() => {
    comments.insertAdjacentHTML('beforeend', '<article class="comments-comment-entity"><b>Me</b><p></p></article>');
    comments.lastElementChild.querySelector('p').innerText = box.innerText;
    box.innerText = '';
  });
}
function reply(button) {
  const host = button.parentElement, slot = host.querySelector(':scope > .slot');
  slot.innerHTML = '<div><div role=textbox contenteditable=true aria-label="Text editor for creating comment" style="border:1px solid"></div><button>Reply</button></div>';
  slot.querySelector('button').onclick = (e) => add(e.target, 'reply', host.dataset.who + ': ' + host.querySelector('p').innerText);
}
</script>"""

PHOTO = """<main><a href="#" aria-label="Profile photo" onclick="a.showModal();return false">me</a></main>
<dialog id=a><a tabindex=0 onclick="c.hidden=false">Update</a>
<div id=c hidden><button onclick="f.hidden=false">Upload photo</button></div>
<input type=file id=f hidden onchange="preview(f,a);s.hidden=false">
<button id=s hidden onclick="send('photo',{file:f.files.length}).then(()=>a.close())">Save changes</button></dialog>"""


def honors_list():
    rows = [s for s in STATE if s["kind"] == "award"]
    return "<ul>" + "".join(
        f'<li><span style="display:block">{r["title"]}</span> <a href="/in/me/details/honors/edit/forms/{100 + n}/">edit</a></li>'
        for n, r in enumerate(rows)) + "</ul>"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, body, kind="text/html"):
        data = body.encode()
        self.send_response(200)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        entry = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if "reject" in MODE:
            self.send_response(400)
            self.end_headers()
            return
        if entry["kind"] == "award-edit":
            rows = [s for s in STATE if s["kind"] == "award"]
            rows[int(entry["id"]) - 100].update({k: v for k, v in entry.items() if k not in ("kind", "id", "media")})
        STATE.append(entry)
        self._send("{}", "application/json")

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/__mode":
            MODE.clear()
            MODE.update(filter(None, self.path.partition("?")[2].split("&")))
            return self._send("{}", "application/json")
        if path == "/__state":
            return self._send(json.dumps(STATE), "application/json")
        pages = {"/feed/": FEED, "/in/me/": PHOTO, "/in/me/details/honors/": honors_list(),
                 "/in/me/details/certifications/": "<ul>" + "".join(
                     f'<li>{s["name"]}</li>' for s in STATE if s["kind"] == "cert") + "</ul>"}
        if path.startswith("/in/me/details/honors/edit/forms/"):
            body = FORM
            number = path.rstrip("/").rsplit("/", 1)[1]
            rows = [s for s in STATE if s["kind"] == "award"]
            if number.isdigit() and int(number) - 100 < len(rows):
                body = f"<script>window.EDIT='{number}';window.ROW={json.dumps(rows[int(number) - 100])}</script>" + FORM
        elif path.startswith("/in/me/details/certifications/edit/forms/"):
            body = CERT
        elif path.startswith("/feed/update/"):
            body = POST
        else:
            body = pages.get(path, "not found")
        self._send("<!doctype html><meta charset=utf-8>" + f"<script>const MODE={json.dumps(sorted(MODE))};</script>" + COMMON + body)


ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), Handler).serve_forever()

"""Throwaway LinkedIn-shaped fixture site. Every accepted change is appended to STATE and listed at /__state"""
import html
import json
import re
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import base64

PHOTO_PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")  # 1x1 png
STATE = []
AUDIENCE = {"vis": "Anyone", "com": "Anyone"}  # the composer remembers the last audience, as the real site does
MODE = set()

COMMON = """<script>
const send = (kind, data) => fetch('/__save', {method:'POST', body: JSON.stringify({kind, ...data})})
  .then(r => { if (!r.ok) throw new Error('rejected'); });
document.addEventListener('DOMContentLoaded', () => document.body.insertAdjacentHTML('beforeend',
  '<div class="msg-overlay-container"><div role=dialog style="border:1px solid"><button>Close your conversation</button></div></div>'));
const preview = (input, host) => { if (!MODE.includes('noimage') && input.files.length)
  { let files = [...input.files]; if (MODE.includes('reversed')) files.reverse();
    const more = MODE.includes('grid') ? files.length - 4 : 0; if (more > 0) { files = files.slice(0, 4); host.insertAdjacentHTML('beforeend', '<b>+' + more + '</b>'); }
    for (const file of files) host.insertAdjacentHTML('beforeend', '<img width=20 height=20 src="' + URL.createObjectURL(file) + '">'); } };
</script>"""

FEED = """<button onclick="d.showModal()">Start a post</button>
<dialog id=d>
  <button id=vis onclick="vp.showModal()">Post to Anyone</button><button id=com onclick="cp.showModal()">Comments: Anyone</button>
  <dialog id=vp><div role=button onclick="vis.innerText='Post to Anyone';send('audience',{vis:'Anyone'});vp.close()"><p>Anyone</p><p>On and off the site</p></div>
    <div role=button onclick="vis.innerText='Post to Connections only';send('audience',{vis:'Connections only'});vp.close()"><p>Connections only</p></div></dialog>
  <dialog id=cp><div><p>Anyone</p><input type=radio name=c checked onclick="pick('Anyone')"></div>
    <div><p>Connections only</p><input type=radio name=c onclick="pick('Connections only')"></div>
    <div><p>Off</p><input type=radio name=c onclick="pick('Off')"></div></dialog>
  <div role=textbox contenteditable=true aria-placeholder="Share your thoughts ..." style="border:1px solid;min-height:60px"></div>
  <button onclick="f.hidden=false">Add media</button>
  <input type=file multiple id=f hidden onchange="n.hidden=false;preview(f,d)">
  <button id=n hidden onclick="this.hidden=true">Next</button>
  <button onclick="send('post',{text:d.querySelector('[role=textbox]').innerText, file:f.files.length, visibility:vis.innerText, comments:com.innerText}).then(()=>{if(MODE.includes('silent_post'))return;const b=d.querySelector('[role=textbox]');const p=document.createElement('div');p.innerText=b.innerText;document.body.append(p);b.innerText='';d.close()})">Post</button>
</dialog>
<script>// modes: stale_label keeps the old label (failed choice), lying_label shows the choice but checks 'Anyone' (label and radio disagree)
function pick(label) { if (MODE.includes('stale_label')) return cp.close();
  com.innerText = 'Comments: ' + label; send('audience', {com: label}); if (MODE.includes('lying_label')) cp.querySelector('input').checked = true; cp.close(); }
if (MODE.includes('drift')) document.querySelector('button').innerText = 'Write something';</script>"""

FORM = """<div role=dialog style="border:2px solid;padding:8px">
  <label>Title* <input id=t></label><label>Issuer <input id=i></label>
  <label>Month <select id=m><option value="">Month</option><option value="1">January</option><option value="2">February</option><option value="3">March</option><option value="4">April</option><option value="5">May</option><option value="6">June</option><option value="7">July</option><option value="8">August</option><option value="9">September</option><option value="10">October</option><option value="11">November</option><option value="12">December</option></select></label>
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
  <button onclick="send('cert',{name:n.value,org:o.value,month:m1.value,year:y1.value,em:m2.value,ey:y2.value,cid:cid.value,url:curl.value}).then(()=>location.href='/in/me/details/certifications/')">Save</button></div>
<script>if (window.ROW) { n.value=ROW.name; o.value=ROW.org; }</script>"""

EDUCATION = """<div role=dialog><label><input type=checkbox id=notify checked> Notify network</label><label>School* <input id=sc></label><label>Degree <input id=dg></label><label>Field of study <input id=fs></label>
  <fieldset>Start <label>Month <select id=m1><option value="">Month</option><option value="9">September</option></select></label>
  <label>Year <select id=y1><option value="">Year</option><option>2018</option></select></label></fieldset>
  <fieldset>End <label>Month <select id=m2><option value="">Month</option><option value="6">June</option></select></label>
  <label>Year <select id=y2><option value="">Year</option><option>2022</option></select></label></fieldset>
  <label>Description <textarea id=desc></textarea></label>
  <button onclick="send(window.EDIT?'education-edit':'education',{id:window.EDIT,notify:notify.checked,school:sc.value,degree:dg.value,field_of_study:fs.value,sm:m1.value,sy:y1.value,em:m2.value,ey:y2.value,description:desc.value}).then(()=>location.href='/in/me/details/education/')">Save</button></div>
<script>if (window.ROW) { sc.value=ROW.school; dg.value=ROW.degree; fs.value=ROW.field_of_study; m1.value=ROW.sm; y1.value=ROW.sy; m2.value=ROW.em; y2.value=ROW.ey; desc.value=ROW.description || ''; }</script>"""

FEATURED = """<div role=dialog><label>Link <input id=u></label><label>Title <input id=t></label><label>Description <textarea id=desc></textarea></label>
  <button onclick="send('featured',{title:t.value,url:u.value,description:desc.value}).then(()=>location.href='/in/me/details/featured/')">Save</button></div>"""


def delete_controls(kind: str, list_path: str, label: str) -> str:
    """Edit form of the real site: the delete button sits inside the form window; it opens a confirmation window"""
    confirm = (f'<dialog id=ask><p>Delete this entry?</p><button onclick="send(\'{kind}-delete\',{{id:window.EDIT}})'
               f'.then(()=>location.href=\'{list_path}\')">Delete</button></dialog>')
    return ("<script>document.querySelector('[role=dialog]').insertAdjacentHTML('beforeend', "
            + json.dumps(f'<button onclick="ask.showModal()">{label}</button>') + ");document.body.insertAdjacentHTML('beforeend', "
            + json.dumps(confirm) + ");</script>")


# Korean screen texts as on the real forms: longest first, so a long label is not cut by a shorter one
KOREAN = [("Delete certification", "자격증/수료증 삭제"), ("Delete education", "학력 삭제"), ("Delete honor", "수상 경력 삭제"),
          ("Notify network", "입사기념일 등 프로필 변경 사항을 인맥들에게 알리려면 설정하세요."),
          ("Issuing organization", "발행기관"), ("Credential URL", "관련 URL"), ("Credential ID", "식별번호"),
          ("Field of study", "전공"), ("Issuer", "발행 기관"), ("School", "학교"), ("Degree", "학위"), ("Title", "제목"),
          ("Name", "이름"), ("Month", "월"), ("Year", "연도"), ("Description", "설명, 최대 1,000자"), (">Delete<", ">삭제<"),
          (">Save<", ">저장<")]


def localized(body: str) -> str:
    """Form texts only: the stored entry (the script that sets window.ROW) stays as the user typed it"""
    if body.startswith("<script>window.EDIT"):
        data, _, form = body.partition("</script>")
        return data + "</script>" + localized(form)
    for english, korean in KOREAN:
        body = body.replace(english, korean)
    return body


POST = """<article id=post><p>A post</p>
  <button onclick="document.querySelector('#top [role=textbox]').focus()">Comment</button>
  <div id=top><div role=textbox contenteditable=true aria-label="Text editor for creating comment" style="border:1px solid"></div>
  <button onclick="add(this,'comment')">Comment</button></div>
  <div id=comments>
    <article class="comments-comment-entity" data-who="Alex Kim"><b>Alex Kim</b><p>Great work on this</p><button onclick="reply(this)">Reply</button><button aria-label="View more options" onclick="options(this)">...</button><div class=slot></div>
      <article class="comments-comment-entity" data-who="Sam Lee"><b>Sam Lee</b><p>Agreed, very nice</p><button onclick="reply(this)">Reply</button><button aria-label="View more options" onclick="options(this)">...</button><div class=slot></div></article>
    </article>
    <div componentkey="x:li:comment:(ugcPost:1,3)"><div componentkey="y:li:comment:(ugcPost:1,3)" data-who="Alex Kim"><b>Alex Kim</b><p>Second thought</p><button onclick="reply(this)">Reply</button><div class=slot></div></div></div>
  </div></article>
<div role=menu id=cm hidden><button role=menuitem onclick="cm.hidden=true;ask.showModal()">Delete</button></div>
<dialog id=ask><p>Delete this comment?</p><button onclick="drop()">Delete</button><button onclick="ask.close()">Cancel</button></dialog>
<script>
let target;
function options(button) { target = button.parentElement; cm.hidden = false; }
function drop() { send('comment-delete', {who: target.dataset.who}).then(() => { target.remove(); ask.close(); }); }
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

PROFILE_SECTIONS = {"About": "About text", "Experience": "Example Corp", "Analytics": "viewers 12"}


def late_carousel() -> str:
    """추천 칸: 카드 줄이 따로 감싼 section 이고, 늦게 두 장만 뜬 뒤 다음을 눌러야 나머지가 옴"""
    cards = [f"<li><p>Link</p><p>Made-up product {n}</p></li>" for n in range(1, 7)]
    return ("<section><h2>Featured</h2><section data-testid=carousel><ul id=row></ul></section>"
            "<button aria-label=Next onclick='more()'>&gt;</button></section>"
            f"<script>const cards={json.dumps(cards)};let shown=0;function more(){{if(shown<cards.length)row.insertAdjacentHTML('beforeend',cards[shown++])}}"
            "setTimeout(()=>{more();more()},1500);</script>")


def profile_sections():
    """As on the real page: one section wraps the rest and moves by itself, the last one loads only on scroll.
    'profile_changed' changes a section, 'late_changed' the lazy one, 'counters_moved' only numbers of others"""
    moved = "counters_moved" in MODE
    PROFILE_SECTIONS["Analytics"] = f"viewers {99 if moved else 12}"
    inner = "".join(f"<section><h2>{n}</h2><p>{t + (' edited' if n == 'About' and 'profile_changed' in MODE else '')}</p></section>"
                    for n, t in PROFILE_SECTIONS.items())
    # sections with more than the first page shows, as the real page marks them
    inner += "".join(f"<section><h2>{n}</h2><a href='#'>Show all {n.lower()}</a></section>" for n in ("Education", "Licenses &amp; certifications"))
    followers = 1200 if moved else 900
    impressions, age = (340, "1h \u2022 ") if moved else (334, "2mo \u2022 ")
    lazy = "<section><h2>Honors &amp; awards</h2><p>Best paper" + (" edited" if "late_changed" in MODE else "") + "</p></section>"
    inner += (late_carousel() if "carousel" in MODE else
              f"<section><h2>Featured</h2><ul><li><p>{age}</p><p>My pinned words</p><p>{impressions} impressions</p><p>{impressions % 97}</p></li></ul></section>")
    return (f"<section><h2>Me</h2><p>{followers} followers</p>{inner}<div style='height:900px'></div></section>"
            + "<script>const main = document.querySelector('main');"
            + "main.addEventListener('scroll', () => { if (main.dataset.loaded) return; main.dataset.loaded = 1;"
            + f"setTimeout(() => main.insertAdjacentHTML('beforeend', {json.dumps(lazy)}), 300); }});</script>")


# 연락처 창: 저장하면 안 되는 값과 웹 링크가 함께 있음
CONTACT_INFO = """<main>x</main><div role=dialog><a href="mailto:secret.person@example.com">secret.person@example.com</a>
<span>010-0000-9999</span><span>March 7</span><span>12 Hidden Street</span><a href="tel:01000009999">call</a>
<a href="https://maps.example.com/12-hidden-street">12 Hidden Street</a><a href="https://site.example.com/me">site</a></div>"""
PHOTO = """<nav><a href="/in/me/edit/forms/intro/new/">Edit intro</a><a href="/in/me/edit/forms/summary/new/">Edit about</a><a href="/in/me/details/featured/">Featured</a></nav><main style="height:600px;overflow:auto"><a href="#" aria-label="Profile photo" onclick="a.showModal();return false"><img src="/__photo.png" width=40 height=40 alt="me"></a>@@SECTIONS@@</main>
<dialog id=a><a tabindex=0 onclick="c.hidden=false">Update</a>
<div id=c hidden><button onclick="f.hidden=false">Upload photo</button></div>
<input type=file id=f hidden onchange="preview(f,a);s.hidden=false">
<button id=s hidden onclick="send('photo',{file:f.files.length}).then(()=>a.close())">Save changes</button></dialog>"""


# Google sign-in screens with invented account data, English and Korean: /google/<screen>?lang=en|ko
GOOGLE_TEXT = {
    "en": {"passkey": "Use your passkey to confirm it's you", "other": "Try another way", "list_title": "Choose how you want to sign in", "options_title": "Try another way to sign in",
           "enter_password": "Enter your password", "tap_yes": "Tap Yes on your phone or tablet", "phone": "Check your phone",
           "phone_body": "Google sent a notification to your phone. Tap Yes", "next": "Next"},
    "ko": {"passkey": "패스키를 사용하여 본인 인증", "other": "다른 방법 시도", "list_title": "로그인 방법을 선택하세요", "options_title": "다른 방법으로 로그인",
           "enter_password": "비밀번호 입력", "tap_yes": "휴대전화 또는 태블릿에서 '예' 탭", "phone": "휴대전화를 확인하세요",
           "phone_body": "휴대전화로 알림을 보냈습니다", "next": "다음"}}


def google_screen(name, lang):
    t = GOOGLE_TEXT.get(lang, GOOGLE_TEXT["en"])

    def go(target):
        return f"onclick=\"location.href='/google/{target}?lang={lang}'\""

    closer = "<script>setTimeout(window.close, 2500)</script>" if "approve" in MODE else ""
    pages = {
        "passkey": f"<h1>{t['passkey']}</h1><p>sam.example@example.invalid</p><button {go('options')}>{t['other']}</button>",
        "options": f"<h1>{t['options_title']}</h1><div role=link tabindex=0 {go('password')}>{t['enter_password']}</div>",
        # first step, nothing typed yet: the chooser already offers the password
        "first": f"<h1>{t['list_title']}</h1><div role=link tabindex=0 {go('password')}>{t['enter_password']}</div><div role=link tabindex=0>{t['other']}</div>",
        "password": f"<input type=password><button {go('second')}>{t['next']}</button>",
        "second": f"<h1>{t['list_title']}</h1><div role=link tabindex=0 {go('phone')}>{t['tap_yes']}</div>",
        "phone": f"<h1>{t['phone']}</h1><p>{t['phone_body']}</p>{closer}",
    }
    return pages.get(name, "not found")


LINKEDIN_APP_PROMPT = """<h1>Check your LinkedIn app</h1><p>We sent a notification to your phone. Approve the sign-in to continue.</p>
<script>if (MODE.includes('app_approved')) setTimeout(() => location.href = '/feed/', 2500)</script>"""


def feed_page():
    """The composer opens with the audience of the last choice or post; 'draft' holds unsent words"""
    page = FEED.replace("Post to Anyone</button>", f"Post to {AUDIENCE['vis']}</button>", 1)
    page = page.replace("Comments: Anyone</button>", f"Comments: {AUDIENCE['com']}</button>", 1)
    page = page.replace("name=c checked onclick", "name=c onclick")
    if "draft" in MODE:
        page = page.replace('min-height:60px"></div>', 'min-height:60px">unsent words</div>')
    checked = "Anyone" if "lying_label" in MODE else AUDIENCE["com"]  # lying_label: the label and the checked radio differ
    return page.replace(f"onclick=\"pick('{checked}')\"", f"checked onclick=\"pick('{checked}')\"", 1)


def head(extra=""):
    return "<!doctype html><meta charset=utf-8>" + f"<script>const MODE={json.dumps(sorted(MODE))};</script>" + extra


def posts_page():
    gone = {s["id"] for s in STATE if s["kind"] == "post-delete"}
    posts = [(str(1000000 + n), THUMB * (s.get("file") or 0) + s["text"]) for n, s in enumerate(x for x in STATE if x["kind"] == "post")][::-1]
    old, far = ("999999", "An older post stays"), [("999998", "The oldest post")]

    def item(i, t):
        return (f'<div role=listitem><button aria-label="Open control menu for post by Me" onclick="target=\'{i}\';pm.hidden=false">m</button>'
                f'<div data-testid="expandable-text-box">{t}</div><a href="/analytics/post-summary/urn:li:activity:{i}/">numbers</a></div>')
    fresh = "".join(item(i, t) for i, t in [*posts, old] if i not in gone)
    older = "".join(item(i, t) for i, t in far if i not in gone)
    return f"""<main style="height:600px;overflow:auto">{fresh}<div style="height:900px"></div>
<button id=more hidden onclick="this.remove();document.querySelector('main').insertAdjacentHTML('beforeend', {html.escape(json.dumps(older))})">Show more</button></main>
<script>const box = document.querySelector('main'); box.addEventListener('scroll', () => {{ if (window.more) more.hidden = false; }});</script>""" + """<div role=menu id=pm hidden><button role=menuitem onclick="pm.hidden=true;ask.showModal()">Delete post</button></div>
<dialog id=ask><p>Delete post?</p><button onclick="send('post-delete',{id:target}).then(()=>location.reload())">Delete</button></dialog>"""


ANALYTICS_HEAD = """<main><p>Reactions</p><p>9</p><p>Comments</p><p>1</p><p>Reposts</p><p>0</p>"""
DISCOVERY = """<p>Discovery</p><p>296</p><p>Impressions</p><p>In-network (followers and connections)</p><p>55%</p>
<p>Out-of-network</p><p>45%</p><p>112</p><p>Members reached</p>"""


def analytics_page():
    """Discovery arrives after a delay in mode 'late_discovery' and never in 'no_discovery' (as on the real page)"""
    if "no_discovery" in MODE:
        return ANALYTICS_HEAD + "</main>"
    if "late_discovery" in MODE:
        return ANALYTICS_HEAD + "</main><script>setTimeout(() => document.querySelector('main').insertAdjacentHTML('beforeend', " + json.dumps(DISCOVERY) + "), 6000)</script>"
    return ANALYTICS_HEAD + DISCOVERY + "</main>"


VIEWERS = """<main><p>Past 90 days</p><p>66</p><p>Profile viewers in the past 90 days</p>
<a href="/in/someone/"><p>Jamie Park</p><p>• 2nd</p><p>Viewed 1w ago</p></a><p>Someone at Example University</p>
<p>Unlock all your profile viewers with Premium</p></main>"""

NOTIFICATIONS = """<main><div><div><p>Jamie Park reacted to your post</p><span>2h</span></div></div>
<div><div><p>Your post was viewed 10 times</p><span>1d</span><a href="/feed/">open</a></div></div></main>"""


THUMB = '<img src="/__photo.png" width=200 height=100 alt="">'  # 첨부한 사진의 목록 미리보기


def honors_list():
    rows = [s for s in STATE if s["kind"] == "award"]
    return "<ul>" + "".join(
        f'<li>{THUMB if r.get("media") else ""}<span style="display:block">{r["title"]}</span> <a href="/in/me/details/honors/edit/forms/{100 + n}/">edit</a></li>'
        for n, r in enumerate(rows)) + "</ul>"


def featured_list():
    rows = [s for s in STATE if s["kind"] == "featured"]
    return "<ul>" + "".join(
        f'<li><span style="display:block">{r["title"]}</span> <a href="/in/me/details/featured/edit/forms/{100 + n}/">edit</a></li>'
        for n, r in enumerate(rows)) + "</ul>"


def education_list():
    rows = [s for s in STATE if s["kind"] == "education"]
    return "<ul>" + "".join(
        f'<li><span style="display:block">{r["school"]}</span> <a href="/in/me/details/education/edit/forms/{100 + n}/">edit</a></li>'
        for n, r in enumerate(rows)) + "</ul>"


TEXTS = {"headline": "Student", "about": ""}


def text_form(name):
    """저장하면 닫히고, 다시 열면 저장된 글이 채워진 폼"""
    label = "Headline" if name == "headline" else "About"
    if "renamed_boxes" in MODE:  # 배운 적 없는 라벨
        label = "Text field"
    twin = "<textarea id=twin></textarea>" if "twin_boxes" in MODE else ""
    limit = 220 if name == "headline" else 2600
    return (f"<div role=dialog id=f><label>{label} <textarea id=box maxlength={limit}></textarea></label>{twin}"
            f"<button onclick=\"send('{name}-edit',{{value:box.value}}).then(()=>f.remove())\">Save</button></div>"
            f"<script>box.value={json.dumps(TEXTS[name])};if(window.twin)twin.value=box.value</script>")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, body, kind="text/html"):
        data = body.encode()
        self.send_response(200)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Set-Cookie", "li_at=fixture-session; Path=/")
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        entry = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if "reject" in MODE:
            self.send_response(400)
            self.end_headers()
            return
        if entry["kind"] == "audience":
            AUDIENCE.update({k: v for k, v in entry.items() if k != "kind"})
            return self._send("{}", "application/json")
        if entry["kind"] == "post":
            AUDIENCE.update(vis=entry["visibility"].replace("Post to ", ""), com=entry["comments"].replace("Comments: ", ""))
        if entry["kind"] in ("award-delete", "education-delete", "cert-delete"):  # post-delete is handled with the post list
            rows = [s for s in STATE if s["kind"] == entry["kind"].removesuffix("-delete")]
            STATE.remove(rows[int(entry["id"]) - 100])
            return self._send("{}", "application/json")
        if entry["kind"] == "award-edit":
            rows = [s for s in STATE if s["kind"] == "award"]
            rows[int(entry["id"]) - 100].update({k: v for k, v in entry.items() if k not in ("kind", "id", "media")})
        if entry["kind"] == "education-edit":
            rows = [s for s in STATE if s["kind"] == "education"]
            rows[int(entry["id"]) - 100].update({k: v for k, v in entry.items() if k not in ("kind", "id")})
        if entry["kind"] in ("headline-edit", "about-edit"):
            TEXTS[entry["kind"].removesuffix("-edit")] = entry["value"]
        if "hang_before_save" in MODE:  # 저장되기 전에 끊긴 상태
            time.sleep(60)
            return
        STATE.append(entry)
        if "hang_after_save" in MODE:  # 저장은 됐는데 화면에 답이 안 오는 상태 (누른 직후 끊김 재현)
            time.sleep(60)
        self._send("{}", "application/json")

    def do_GET(self):
        path = self.path.split("?")[0]
        # like the real site: /in/me/ answers with the member's own address; modes: member_other, member_hidden
        if path == "/in/me/" and "member_hidden" not in MODE:
            self.send_response(302)
            self.send_header("Location", "/in/" + ("other-member" if "member_other" in MODE else "fixture-member") + "/")
            self.end_headers()
            return
        slug_match = re.match(r"^/in/(?!me/)[^/]+/(.*)$", path)
        if slug_match:
            path = "/in/me/" + slug_match.group(1)
        if path == "/__mode":
            MODE.clear()
            MODE.update(filter(None, self.path.partition("?")[2].split("&")))
            return self._send("{}", "application/json")
        if path == "/feed/" and "protection" in MODE:
            self.send_response(302)
            self.send_header("Location", "/checkpoint/challenge/")
            self.end_headers()
            return
        if "carousel" in MODE and "featured_list" not in MODE and path == "/in/me/details/featured/":
            self.send_response(302)  # 실제 사이트처럼 프로필로 되돌아감
            self.send_header("Location", "/in/me/")
            self.end_headers()
            return
        if "moved_form" in MODE and path.endswith(("/forms/intro/new/", "/forms/summary/new/")):
            self.send_response(302)
            self.send_header("Location", path.replace("/new/", "/100/"))
            self.end_headers()
            return
        if "captcha_in_place" in MODE and path.startswith(("/feed/", "/in/me/edit/forms/")):
            return self._send('<form id="captcha-challenge"><h1>Security check</h1></form>')
        if path.startswith("/checkpoint/challenge"):
            return self._send("<h1>Let's do a quick security check</h1>")
        if path == "/feed/" and "signed_out" in MODE:
            self.send_response(302)
            self.send_header("Location", "/login/")
            self.end_headers()
            return
        if path == "/login/" and "signs_in" in MODE:  # the person finishes on the sign-in screen
            return self._send('<meta http-equiv="refresh" content="2;url=/feed/">')
        if path == "/__photo.png":
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.end_headers()
            self.wfile.write(PHOTO_PNG)
            return
        if path == "/__state":
            return self._send(json.dumps(STATE), "application/json")
        pages = {"/in/me/overlay/contact-info/": CONTACT_INFO, "/feed/": feed_page(), "/in/me/": PHOTO.replace("@@SECTIONS@@", profile_sections()), "/in/me/details/honors/": honors_list(), "/in/me/details/education/": education_list(),
                 "/in/me/details/certifications/": "<ul>" + "".join(
                     f'<li><span style="display:block">{s["name"]}</span> <a href="/in/me/details/certifications/edit/forms/{100 + n}/">edit</a></li>'
                     for n, s in enumerate(x for x in STATE if x["kind"] == "cert")) + "</ul>",
                 "/in/me/details/featured/": featured_list()}
        if path == "/analytics/profile-views/" and "premium" in MODE:
            self.send_response(302)
            self.send_header("Location", "/premium/products/")
            self.end_headers()
            return
        pages.update({"/in/me/recent-activity/all/": posts_page(), "/analytics/profile-views/": VIEWERS,
                      "/notifications/": NOTIFICATIONS, "/premium/products/": "Premium"})
        if path.startswith("/google/"):
            return self._send(head() + google_screen(path.split("/")[2], "ko" if "lang=ko" in self.path else "en"))
        if path == "/login/app-approval/":
            return self._send(head() + LINKEDIN_APP_PROMPT)
        if path.startswith("/analytics/post-summary/"):
            body = analytics_page()
        elif path.startswith("/in/me/details/honors/edit/forms/"):
            body = FORM
            number = path.rstrip("/").rsplit("/", 1)[1]
            rows = [s for s in STATE if s["kind"] == "award"]
            if number.isdigit() and int(number) - 100 < len(rows):
                body = (f"<script>window.EDIT='{number}';window.ROW={json.dumps(rows[int(number) - 100])}</script>" + FORM
                        + delete_controls("award", "/in/me/details/honors/", "Delete honor"))
        elif path.startswith("/in/me/details/education/edit/forms/"):
            body = EDUCATION
            number = path.rstrip("/").rsplit("/", 1)[1]
            rows = [s for s in STATE if s["kind"] == "education"]
            if number.isdigit() and int(number) - 100 < len(rows):
                body = (f"<script>window.EDIT='{number}';window.ROW={json.dumps(rows[int(number) - 100])}</script>" + EDUCATION
                        + delete_controls("education", "/in/me/details/education/", "Delete education"))
        elif path.startswith("/in/me/details/certifications/edit/forms/"):
            body = CERT
            number = path.rstrip("/").rsplit("/", 1)[1]
            rows = [s for s in STATE if s["kind"] == "cert"]
            if number.isdigit() and int(number) - 100 < len(rows):
                body = (f"<script>window.EDIT='{number}';window.ROW={json.dumps(rows[int(number) - 100])}</script>" + CERT
                        + delete_controls("cert", "/in/me/details/certifications/", "Delete certification"))
        elif path.startswith("/in/me/details/featured/edit/forms/"):
            body = FEATURED
        elif path.startswith(("/in/me/edit/forms/intro/", "/in/me/edit/forms/summary/")):
            body = text_form("headline" if "/intro/" in path else "about")
        elif path.startswith("/in/me/edit/forms/"):
            body = "<div role=dialog><label>Headline <textarea maxlength=220></textarea></label><button>Save</button></div>"
        elif path.startswith("/feed/update/"):
            body = POST
        else:
            body = pages.get(path, "not found")
        self._send("<!doctype html><meta charset=utf-8>" + f"<script>const MODE={json.dumps(sorted(MODE))};</script>" + COMMON
                   + (localized(body) if "ko" in MODE and "/edit/forms/" in path else body))


ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), Handler).serve_forever()

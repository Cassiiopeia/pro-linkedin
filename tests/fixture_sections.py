"""Throwaway profile with the forms of skills, experience, projects, education, certificates and awards as the real site shows them: lists under
the member's own name, twin Month and Year selects, type-ahead boxes, a switch that tells the network, a menu before the experience form.
Modes: ko, no_buttons (only the form addresses work), no_addresses (only the buttons work), slow_fields (the window comes before its fields),
next_window (after saving LinkedIn asks in the same window), refuse_two (the second entry of every list is refused)"""
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

STATE, MODE = [], set()
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
# 섹션: 목록 주소, 추가 버튼(en, ko), 폼 주소, 칸 [이름, 종류, en, ko]
SECTIONS = {
    "skills": ["skills", "Add a skill", "보유기술 추가", "details/skills/edit/forms/new/", [["name", "suggest", "Skill", "보유기술"], ["use1", "check", "Databases", "데이터베이스"]]],
    "experience": ["experience", "Add a position or career break", "경력 또는 경력 공백 추가", "details/experience/edit/forms/new/", [
        ["notify", "switch", "Turn on to notify your network of key profile changes.", "프로필 변경 사항을 인맥에게 알리기"], ["title", "suggest", "Job title", "직함"],
        ["company", "suggest", "Organization", "회사 또는 단체"], ["location", "suggest", "Location", "지역"], ["location_type", "select", "Location type", "근무 유형"],
        ["employment_type", "select", "Employment type", "고용 형태"], ["is_current", "current", "I currently work here", "현재 이 직책으로 근무 중"],
        ["start_month", "month", "Start month", "시작 월"], ["start_year", "year", "Start year", "시작 연도"], ["end_month", "month", "End month", "종료 월"],
        ["end_year", "year", "End year", "종료 연도"], ["ends", "check", "End current position as of now - Example", "현재 직책 종료 - 예시"],
        ["description", "long", "Highlights, maximum 2,000 characters", "설명, 최대 2,000자"]]],
    "projects": ["projects", "Add a new project", "새 프로젝트 추가", "edit/forms/project/new/", [
        ["name", "text", "Project name", "프로젝트 이름"], ["description", "long", "Description, maximum 2,000 characters", "설명, 최대 2,000자"],
        ["is_current", "current", "I am currently working on this project", "현재 진행 중인 프로젝트"], ["start_month", "month", "Month", "월"], ["start_year", "year", "Year", "연도"],
        ["end_month", "month", "Month", "월"], ["end_year", "year", "Year", "연도"], ["associated_with", "select", "Associated with", "관련 경력"]]],
    "education": ["education", "Add a new education", "학력 추가", "details/education/edit/forms/new/", [
        ["notify", "switch", "Turn on to notify your network of key profile changes.", "프로필 변경 사항을 인맥에게 알리기"], ["school", "suggest", "School", "학교"],
        ["degree", "suggest", "Degree", "학위"], ["field_of_study", "suggest", "Field of study", "전공"], ["start_month", "month", "Month", "월"],
        ["start_year", "year", "Year", "연도"], ["end_month", "month", "Month", "월"], ["end_year", "year", "Year", "연도"],
        ["grade", "text", "Grade, maximum 80 characters", "학점, 최대 80자"], ["activities", "long", "Activities and societies, maximum 500 characters", "활동 및 동아리, 최대 500자"],
        ["description", "long", "Description, maximum 1,000 characters", "설명, 최대 1,000자"]]],
    "certificates": ["certifications", "Add a license or certification", "자격증 추가", "details/certifications/edit/forms/new/", [
        ["name", "suggest", "Name", "이름"], ["organization", "suggest", "Issuing organization", "발급 기관"], ["month", "month", "Month", "월"], ["year", "year", "Year", "연도"],
        ["expiry_month", "month", "Month", "월"], ["expiry_year", "year", "Year", "연도"], ["credential_id", "text", "Credential ID", "자격증 ID"], ["url", "text", "Credential URL", "자격증 URL"]]],
    "awards": ["honors", "Add an honor or award", "수상 경력 추가", "details/honors/edit/forms/new/", [
        ["title", "text", "Title", "제목"], ["associated_with", "select", "Associated with", "관련 경력"], ["issuer", "text", "Issuer", "수여 기관"],
        ["month", "month", "Month", "월"], ["year", "year", "Year", "연도"], ["description", "long", "Description", "설명"]]]}
TEXTS = {"en": {"save": "Save", "dismiss": "Dismiss", "role": "Add role", "pause": "Add career break", "edit": "Edit", "refused": "Please check this entry", "more": "Add another?", "later": "Not now", "empty": "Nothing to see for now"},
         "ko": {"save": "저장", "dismiss": "닫기", "role": "직책 추가", "pause": "경력 공백 추가", "edit": "수정", "refused": "항목을 확인하세요", "more": "더 추가할까요?", "later": "나중에", "empty": "아직 항목이 없습니다"}}
PAGE = """<!doctype html><meta charset=utf-8><title>profile</title><body style="margin:0;font-family:sans-serif;background:#f4f2ee;min-height:2200px">
<main id=main style="width:1000px;margin:auto;background:#fff;padding:16px"></main><footer><select aria-label="Select language"><option>English</option></select></footer>
<script>
const T = @@T@@, MODE = @@MODE@@, SECTION = @@SECTION@@, NAME = @@NAME@@, IS_FORM = @@FORM@@, MONTHS = @@MONTHS@@, K = MODE.includes('ko') ? 3 : 2, has = name => MODE.includes(name);
const ME = '/in/fixture-member/', FOLLOW = ['Databases', 'Git'];
let entries = @@ENTRIES@@;
const el = html => { const box = document.createElement('div'); box.innerHTML = html; return box.firstElementChild; };
const span = e => [e.start_year && `${e.start_month || ''} ${e.start_year}`, e.end_year && `${e.end_month || ''} ${e.end_year}`].filter(Boolean).join(' - ');
function list() {
  if (!SECTION) { main.innerHTML = '<section><h1>Robin Example</h1></section>'; return; }
  const main_role = SECTION[4].find(f => f[0] !== 'notify')[0];
  main.innerHTML = `<section><h2>${NAME}</h2>${has('no_buttons') ? '' : `<button id=add>${SECTION[K - 1]}</button>`}<ul>${entries.map((e, n) => `<li><p>${e[main_role]}</p>
    <p>${[e.company, e.degree, e.field_of_study, e.organization, e.issuer].filter(Boolean).join(' · ')}</p><p>${span(e)}</p>
    <a aria-label="${T.edit} ${e[main_role]}" href="${ME}details/${SECTION[0]}/edit/forms/${100 + n}/">e</a></li>`).join('')}</ul>${entries.length ? '' : `<p>${T.empty}</p>`}</section>`;
  if (!has('no_buttons')) add.onclick = NAME === 'experience' ? menu : form;
}
function menu() { const m = el(`<div role=menu><button role=menuitem id=r>${T.role}</button><button role=menuitem>${T.pause}</button></div>`); main.prepend(m);
  m.querySelector('#r').onclick = () => { m.remove(); form(); }; }
const years = [...Array(60).keys()].map(n => 2030 - n);
function field([role, kind, en, ko]) {
  const label = K === 3 ? ko : en, options = list => '<option value=""></option>' + list.map(o => `<option>${o}</option>`).join('');
  if (kind === 'month') return `<label>${label} <select data-role=${role}>${options(MONTHS)}</select></label>`;
  if (kind === 'year') return `<label>${label} <select data-role=${role}>${options(years)}</select></label>`;
  if (kind === 'select') return `<label>${label} <select data-role=${role}>${options(['Full-time', 'Part-time', 'On-site', 'Remote', 'Example Works'])}</select></label>`;
  if (kind === 'long') return `<label>${label} <textarea data-role=${role}></textarea></label>`;
  if (kind === 'switch') return `<label>${label} <input type=checkbox role=switch data-role=${role} checked></label>`;
  if (kind === 'check' || kind === 'current') return `<label>${label} <input type=checkbox data-role=${role} ${kind === 'current' && NAME === 'experience' ? 'checked' : ''}></label>`;
  return `<label>${label} <input data-role=${role} ${kind === 'suggest' ? 'role=combobox aria-autocomplete=list' : ''}></label>`;
}
function form() {
  const d = el(`<div role=dialog style="position:fixed;inset:20px 160px;overflow:auto;background:#fff;border:1px solid;padding:24px"><h2>${SECTION[K - 1]}</h2><div id=fields style="display:grid;gap:6px"></div><p role=alert id=bad></p>
    <button>${T.dismiss}</button><button id=s>${T.save}</button></div>`);
  document.body.append(d);
  const draw = () => { d.querySelector('#fields').innerHTML = SECTION[4].map(field).join(''); wire(d); };
  has('slow_fields') ? setTimeout(draw, 900) : draw();
  d.querySelector('#s').onclick = () => {
    const values = Object.fromEntries([...d.querySelectorAll('[data-role]')].filter(e => e.closest('label').style.display !== 'none').map(e => [e.dataset.role, e.type === 'checkbox' ? e.checked : e.value]));
    if (has('refuse_two') && entries.length === 1) { d.querySelector('#bad').textContent = T.refused; return; }
    fetch('/__save', {method: 'POST', body: JSON.stringify({section: NAME, ...values})}).then(r => r.json()).then(all => setTimeout(() => {
      entries = all;
      if (IS_FORM) history.replaceState({}, '', `${ME}details/${SECTION[0]}/`);
      if (has('next_window')) d.innerHTML = `<h2>${T.more}</h2><button>${T.later}</button>`; else d.remove();
      list(); }, 400));
  };
}
function wire(d) {
  const current = d.querySelector('[data-role=is_current]');
  const toggle = () => d.querySelectorAll('[data-role^=end_]').forEach(e => e.closest('label').style.display = current.checked ? 'none' : '');
  if (current) { current.onchange = toggle; toggle(); }
  d.querySelectorAll('[role=combobox]').forEach(box => { box.oninput = () => { d.querySelectorAll('[role=listbox]').forEach(l => l.remove());
    if (!box.value) return; const l = el(`<ul role=listbox>${[box.value + ' Group', box.value].map(o => `<li role=option>${o}</li>`).join('')}</ul>`);
    l.querySelectorAll('li').forEach(li => li.onclick = () => { box.value = li.textContent; l.remove(); }); box.after(l); };
    box.onblur = () => setTimeout(() => d.querySelectorAll('[role=listbox]').forEach(l => l.remove()), 150); });
}
list(); if (IS_FORM) form();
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
        STATE.append(entry)
        self._send(json.dumps([row for row in STATE if row["section"] == entry["section"]][::-1]), "application/json")

    def do_GET(self):
        path, _, query = self.path.partition("?")
        if path == "/__mode":
            MODE.clear()
            MODE.update(filter(None, query.split("&")))
            if "empty" in MODE:
                STATE.clear()
            return self._send("{}", "application/json")
        if path == "/__state":
            return self._send(json.dumps(STATE), "application/json")
        if path.startswith("/in/me/"):
            self.send_response(302)
            self.send_header("Location", "/in/fixture-member/")
            self.end_headers()
            return None
        own = path.removeprefix("/in/fixture-member/")
        name = next((key for key, row in SECTIONS.items() if own == f"details/{row[0]}/" or own == row[3]), None)
        is_form = name is not None and own == SECTIONS[name][3] and "no_addresses" not in MODE
        values = {"T": TEXTS["ko" if "ko" in MODE else "en"], "MODE": sorted(MODE), "SECTION": SECTIONS.get(name), "NAME": name, "FORM": is_form,
                  "MONTHS": [f"{n}월" for n in range(1, 13)] if "ko" in MODE else MONTHS, "ENTRIES": [row for row in STATE if row["section"] == name][::-1]}
        page = PAGE
        for key, value in values.items():
            page = page.replace(f"@@{key}@@", json.dumps(value))
        return self._send(page if path.startswith("/in/") else "<main>feed</main>")


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), Handler).serve_forever()

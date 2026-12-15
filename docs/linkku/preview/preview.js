// 가상 인물 3명(레벨별). 실제 사용에서는 `profile read` 결과와 사용자의 답으로 바뀌는 단일 입력
const people = {
  adlike: {
    initials: "XX", name: "Alex Rivera (made up, ad-like example: AVOID)",
    headline: "Helping 10,000+ people 10X their career | #1 mentor | Free masterclass, DM me 'START'",
    place: "Everywhere  ·  Coach, speaker, thought leader",
    tags: ["DM me", "Link in bio", "Free guide"],
    banner: { kicker: "// WARNING: ad-like", title: "10X your career now", words: ["10X.", "DM ME."], sub: "free masterclass · limited seats" },
    about: ["Most people will never be successful. I changed that for 10,000+ people (no source shown).",
            "Agree? Comment YES below and I will send you my course link. DM me today."],
    featured: [{ icon: "BUY", title: "Buy my course", sub: "Link · sales page" }, { icon: "BUY", title: "Book a consulting call", sub: "Link · sales page" }, { icon: "BUY", title: "Join the paid community", sub: "Link · sales page" }],
    experience: [{ logo: "??", title: "Founder & Visionary", sub: "Self-employed", bullets: ["Passionate results-driven thought leader", "Nothing checkable: no work, no link, no number with a source"] }],
    skills: ["Leadership", "Success", "Mindset"]
  },
  beginner: {
    initials: "JP", name: "Jiwoo Park (made up)",
    headline: "CS student | Flutter, Java | Building a study-group app | Looking for a summer 2027 internship",
    place: "Busan, South Korea  ·  Example University, 3rd year",
    tags: ["Open to internships", "Flutter", "Java"],
    banner: { kicker: "// CS student", title: "Learning in public", words: ["LEARN.", "BUILD."], sub: "Flutter · Java · study projects" },
    about: ["Third-year CS student. I am building a study-group app with two classmates and want to learn how a real backend team works.",
            "Next: a summer 2027 internship in mobile or backend."],
    featured: [{ icon: "APP", title: "Study-group app", sub: "Link · Flutter + Firebase, 3 people" },
               { icon: "HK", title: "Campus hackathon 2026", sub: "Participant · built a timetable bot (example)" }],
    education: [{ logo: "EU", title: "Example University", sub: "B.S. Computer Science · 2024 - 2028", bullets: ["Data structures, databases, operating systems"] }],
    skills: ["Flutter", "Java", "Git", "SQL", "Firebase"],
    awards: [{ logo: "HK", title: "Campus hackathon participation", sub: "Example Club · Nov 2026" }]
  },
  junior: {
    initials: "MH", name: "Minji Han (made up)",
    headline: "Backend developer | Java, Spring, PostgreSQL | Cut a core query from 1.8 s to 0.2 s (example)",
    place: "Seoul, South Korea  ·  Example Studio, 2 years",
    tags: ["Backend", "Spring", "PostgreSQL", "Docker"],
    banner: { kicker: "// backend developer", title: "Spring · PostgreSQL", words: ["BACKEND.", "SHIPPED."], sub: "ship small, test honestly" },
    about: ["I build small backend services that people actually use. My campus-bus app answers 3,200 students a day (example).",
            "I like clear APIs, honest tests and short release notes."],
    featured: [{ icon: "BUS", title: "Campus bus app", sub: "Link · Spring + PostgreSQL" },
               { icon: "PDF", title: "Hackathon write-up", sub: "Document · 2nd place (example)" },
               { icon: "GH", title: "Open-source patch", sub: "Link · merged pull request" }],
    experience: [{ logo: "ES", title: "Backend developer", sub: "Example Studio · Jan 2025 - now", bullets: ["Cut the order list query from 1.8 s to 0.2 s (example)", "Wrote integration tests for the order flow; failed deploys fell (example)"] },
                 { logo: "EL", title: "Backend intern", sub: "Example Labs · Jul - Dec 2024", bullets: ["Built the admin export used by the support team"] }],
    certs: [{ logo: "SQ", title: "Example SQL Certificate", sub: "Example Institute · Issued Mar 2026" }],
    skills: ["Java", "Spring Boot", "PostgreSQL", "Docker", "Git", "REST APIs", "Testing"]
  },
  senior: {
    initials: "DO", name: "Daniel Oh (made up)",
    headline: "Staff engineer, payments platform | Reliability and migrations | Led 40-service move to Kubernetes (example) | Speaker",
    place: "Seoul, South Korea  ·  Example Pay, 11 years in total",
    tags: ["Staff engineer", "Reliability", "Mentoring"],
    banner: { kicker: "// payments · reliability", title: "Calm systems, clear teams", words: ["SCALE.", "CALMLY."], sub: "payments platform · migrations · mentoring" },
    about: ["I lead the payments platform team: reliability first, small steps, clear ownership.",
            "Recently: moved 40 services to Kubernetes with no customer-facing outage (example). I mentor engineers and speak about incident reviews."],
    featured: [{ icon: "TALK", title: "Talk: Blameless incident reviews", sub: "Link · Example Conf 2026" },
               { icon: "OSS", title: "Maintainer: example-retry", sub: "Link · open source library" },
               { icon: "ART", title: "Article: Migrating without downtime", sub: "Link · engineering blog" }],
    experience: [{ logo: "EP", title: "Staff engineer, payments platform", sub: "Example Pay · 2021 - now", bullets: ["Led a team of 9; moved 40 services to Kubernetes (example)", "Halved payment incident minutes per quarter (example)"] },
                 { logo: "EC", title: "Senior engineer", sub: "Example Commerce · 2016 - 2021", bullets: ["Designed the checkout service used across 3 regions (example)"] }],
    earlier: "Earlier: engineer at two companies, 2015 - 2016 (details on request)",
    skills: ["Distributed systems", "Reliability", "Kubernetes", "Payments", "Mentoring"]
  }
};

// 스타일별 배너 SVG (1584x396). 글자는 가운데 안전 영역(x 340-1250, y 60-300) 안에만 둔다
const banners = {
  1: (b) => `<svg viewBox="0 0 1584 396" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="banner style 1">
    <rect width="1584" height="396" fill="#0b1d2e"/>
    <g stroke="#14384f" stroke-width="2">${Array.from({length: 20}, (_, i) => `<line x1="${i * 90}" y1="0" x2="${i * 90}" y2="396"/>`).join("")}</g>
    <g font-family="Menlo, Consolas, monospace">
      <text x="380" y="135" font-size="34" fill="#5fd6c9">${esc(b.kicker)}</text>
      <text x="380" y="215" font-size="${b.title.length > 20 ? 52 : 62}" font-weight="700" fill="#ffffff">${esc(b.title)}</text>
      <text x="380" y="285" font-size="34" fill="#bff5ee">${esc(b.sub)}</text></g>
    <rect x="1290" y="60" width="150" height="8" fill="#0fb5a6"/><rect x="1330" y="80" width="110" height="8" fill="#14384f"/></svg>`,
  2: (b) => `<svg viewBox="0 0 1584 396" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="banner style 2">
    <rect width="1584" height="396" fill="#fdf1e6"/>
    <circle cx="1350" cy="90" r="150" fill="#fbd9c4"/><circle cx="1480" cy="330" r="110" fill="#e0674a" opacity=".85"/><circle cx="260" cy="60" r="70" fill="#f6c9a7"/>
    <g font-family="Georgia, serif" fill="#3a2318">
      <text x="420" y="140" font-size="38" font-style="italic">${esc(b.kicker.replace("// ", "hello · "))}</text>
      <text x="420" y="225" font-size="${b.title.length > 20 ? 54 : 64}" font-weight="700">${esc(b.title)}</text>
      <text x="420" y="290" font-size="34" fill="#8a4a30">${esc(b.sub)}</text></g></svg>`,
  3: (b) => `<svg viewBox="0 0 1584 396" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="banner style 3">
    <rect width="1584" height="396" fill="#ffd400"/>
    <rect x="1130" y="0" width="454" height="396" fill="#111"/><polygon points="1130,0 1250,0 1130,396" fill="#ffd400"/>
    <g font-family="Arial Black, Impact, sans-serif" fill="#111">
      <text x="380" y="165" font-size="84">${esc(b.words[0])}</text>
      <text x="380" y="255" font-size="84">${esc(b.words[1])}</text>
      <text x="382" y="305" font-size="31" font-family="Arial, sans-serif" font-weight="700">${esc(b.sub)}</text></g>
    <g fill="#ffd400"><rect x="1330" y="60" width="160" height="24"/><rect x="1330" y="110" width="110" height="24"/></g></svg>`
};

function esc(s) { return s.replace(/[&<>]/g, (c) => ({"&": "&amp;", "<": "&lt;", ">": "&gt;"}[c])); }
const rowHtml = (r) => `<div class="row"><div class="logo">${r.logo}</div><div><b>${esc(r.title)}</b><span>${esc(r.sub)}</span>${r.bullets ? `<ul>${r.bullets.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>` : ""}</div></div>`;
const card = (title, body, extra = "") => `<article class="card section ${extra}"><h2>${title}</h2>${body}</article>`;

// 섹션 종류별 그리기: 순서와 생략은 level-rules.json 의 section_order 가 정한다
const sectionRenderers = {
  about: (p) => card("About", `<div class="fold">First lines are shown before "see more": the pitch goes here.</div>${p.about.map((a) => `<p>${esc(a)}</p>`).join("")}`, "about"),
  featured: (p) => card("Featured", `<div class="featured">${p.featured.map((f) => `<div class="feat"><div class="thumb">${f.icon}</div><b>${esc(f.title)}</b><span>${esc(f.sub)}</span></div>`).join("")}</div>`),
  experience: (p) => card("Experience", p.experience.map(rowHtml).join("") + (p.earlier ? `<div class="earlier">${esc(p.earlier)}</div>` : "")),
  education: (p) => card("Education", p.education.map(rowHtml).join("")),
  certs: (p) => card("Licenses &amp; certifications", p.certs.map(rowHtml).join("")),
  awards: (p) => card("Honors &amp; awards", p.awards.map(rowHtml).join("")),
  skills: (p) => card("Skills", `<div class="skills">${p.skills.map((s, i) => `<span class="chip${i < 3 ? " top" : ""}">${esc(s)}</span>`).join("")}</div><div class="hint">Outlined = the top three, shown without "see all".</div>`)
};

function renderProfile(person, styleId, sectionOrder) {
  const top = `<article class="card profile-top">
    <div class="banner">${banners[styleId](person.banner)}
      <div class="safe-overlay"><div class="crop-l"></div><div class="crop-r"></div><div class="photo-zone"></div></div>
      <div class="photo" aria-label="profile photo placeholder">${person.initials}</div></div>
    <div class="info"><h1>${esc(person.name)}</h1><p class="headline">${esc(person.headline)}</p>
      <div class="meta">${esc(person.place)}</div>
      <div class="tags">${person.tags.map((t) => `<span class="chip">${esc(t)}</span>`).join("")}</div></div></article>`;
  return top + sectionOrder.filter((s) => person[s]).map((s) => sectionRenderers[s](person)).join("");
}

const styleNames = {1: "1 · Clean dev", 2: "2 · Warm", 3: "3 · Bold"};
const levelNames = {beginner: "Beginner", junior: "Junior", senior: "Senior", adlike: "Ad-like (avoid)"};
const state = { level: "junior", style: "1", rules: null };

function showCurrent() {
  document.body.dataset.style = state.style;
  document.body.dataset.level = state.level;
  document.getElementById("stage").innerHTML = renderProfile(people[state.level], state.style, (state.rules.levels[state.level] || state.rules.levels.junior).section_order);
  for (const [nav, key] of [["#style-tabs", "style"], ["#level-tabs", "level"]])
    document.querySelectorAll(`${nav} button`).forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.id === state[key])));
  const safe = document.body.classList.contains("show-safe") ? "&safe=1" : "";
  history.replaceState(null, "", `?level=${state.level}&style=${state.style}${safe}`);
}

async function start() {
  state.rules = await (await fetch("../level-rules.json")).json(); // 단일 원본: 레벨 규칙 파일
  const params = new URLSearchParams(location.search);
  state.level = params.get("level") || state.level;
  state.style = params.get("style") || state.style;
  const tabs = (obj) => Object.entries(obj).map(([id, n]) => `<button data-id="${id}" aria-pressed="false">${n}</button>`).join("");
  document.getElementById("style-tabs").innerHTML = tabs(styleNames);
  document.getElementById("level-tabs").innerHTML = tabs(levelNames);
  document.getElementById("style-tabs").addEventListener("click", (e) => { if (e.target.dataset.id) { state.style = e.target.dataset.id; showCurrent(); } });
  document.getElementById("level-tabs").addEventListener("click", (e) => { if (e.target.dataset.id) { state.level = e.target.dataset.id; showCurrent(); } });
  document.getElementById("safe-toggle").addEventListener("change", (e) => { document.body.classList.toggle("show-safe", e.target.checked); showCurrent(); });
  if (params.get("safe")) { document.body.classList.add("show-safe"); document.getElementById("safe-toggle").checked = true; }
  showCurrent();
}
start();

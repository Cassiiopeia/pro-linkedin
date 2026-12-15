// LinkedIn 풍 프로필 그리기: 레이아웃·글꼴·흰 카드는 고정, 사용자가 바꿀 수 있는 것만 데이터로 달라짐
let LANG = "ko";
const t = (o) => (typeof o === "string" ? o : o[LANG]);
const esc = (s) => String(s).replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));

// 수정 전 배너: LinkedIn 기본 단색 배너
const defaultBannerHtml = () => `<div class="banner banner-default"></div>`;

function bannerHtml(p, style) {
  const text = t(p.bannerText[style]);
  const dark = style === "topic";
  return `<div class="banner"><div class="banner-art">${artHtml(p.key, style, "banner", 0, "banner-img")}</div><div class="banner-text ${dark ? "on-dark" : ""}">${esc(text).replace(/\|/g, "<br>")}</div></div>`;
}

function introHtml(p, mode, style) {
  const isBefore = mode === "before";
  return `<section class="card intro"><div class="banner-wrap">${isBefore ? defaultBannerHtml() : bannerHtml(p, style)}<div class="photo">${portraitHtml(p, isBefore, style)}</div></div>
    <div class="intro-body"><h1>${esc(t(p.name))}</h1><p class="headline">${esc(t(isBefore ? p.headlineBefore : p.headline))}</p><p class="place">${esc(t(p.place))}</p></div></section>`;
}

const card = (title, inner) => `<section class="card"><h2>${esc(t(UI[title]))}</h2>${inner}</section>`;
const rowHtml = (r, mediaStyle, p) => `<div class="row"><div class="logo">${esc(r.logo || "")}</div><div class="row-text"><b>${esc(t(r.title))}</b><span>${esc(t(r.sub))}</span>${r.lines ? `<ul>${t(r.lines).map((l) => `<li>${esc(l)}</li>`).join("")}</ul>` : ""}${r.media && mediaStyle ? `<div class="row-media">${artHtml(p.key, mediaStyle, "thumb", 2, "thumb-img")}</div>` : ""}</div></div>`;

// 추천: 수준에 따라 카드 크기가 다름 (입문 = 만든 것 앞에, 주니어 = 3칸, 시니어 = 적고 큰 것)
function featuredHtml(p, style) {
  const big = p.level === "senior";
  return card("featured", `<div class="featured ${big ? "featured-big" : ""}" style="--feat-count:${p.featured.length}">${p.featured.map((f, i) => `<a class="feat">${artHtml(p.key, style, "thumb", i, "thumb-img")}<div class="feat-text"><b>${esc(t(f.title))}</b><span>${esc(t(f.sub))}</span></div></a>`).join("")}</div>`);
}

const SECTION_BUILDERS = {
  about: (p) => card("about", `<p class="about">${esc(t(p.about))}</p>`),
  featured: (p, s) => featuredHtml(p, s),
  experience: (p, s) => card("experience", p.experience.map((r) => rowHtml(r, s, p)).join("") + (p.earlier ? `<p class="earlier">${esc(t(p.earlier))}</p>` : "")),
  education: (p) => card("education", p.education.map((r) => rowHtml(r)).join("")),
  certs: (p) => card("certs", p.certs.map((r) => rowHtml(r)).join("")),
  awards: (p) => card("awards", p.awards.map((r) => rowHtml(r)).join("")),
  projects: (p) => card("projects", p.projects.map((r) => rowHtml(r)).join("")),
  skills: (p) => card("skills", p.skills.map((s, i) => `<div class="skill ${i < 3 ? "skill-top" : ""}">${esc(s)}</div>`).join(""))
};

function activityHtml(p, style) {
  return card("activity", `<div class="post"><p>${esc(t(p.post.text))}</p><div class="post-image">${artHtml(p.key, style, "post", 0, "post-img")}<div class="post-card-text ${style === "topic" ? "on-dark" : ""}">${esc(t(p.post.card))}</div></div></div>`);
}

// 수정 전: 헤드라인 한 줄, 기본 배너, 간단한 경력/학력만. 소개·추천·활동 없음
function beforeSections(p) {
  const plain = p.level === "beginner" ? card("education", p.education.map((r) => rowHtml(r)).join("")) : card("experience", p.experience.map((r) => rowHtml({ ...r, lines: null, media: false })).join(""));
  return plain;
}

function renderProfile(pid, style, mode) {
  const p = { ...PEOPLE[pid], key: pid };
  const head = introHtml(p, mode, style);
  if (mode === "before") return head + beforeSections(p);
  const body = p.order.map((k) => SECTION_BUILDERS[k](p, style)).join("");
  return head + body + activityHtml(p, style);
}

// 글자 색: 그림 위 글자 자리의 평균 밝기로 정함 (어두우면 흰 글자). 그림이 없는 대체 SVG는 건드리지 않음
document.addEventListener("load", (event) => {
  const img = event.target;
  if (!(img instanceof HTMLImageElement) || !img.src.includes("/art/")) return;
  const holder = img.closest(".banner, .post-image");
  const label = holder && holder.querySelector(".banner-text, .post-card-text");
  if (!label) return;
  const canvas = document.createElement("canvas"); canvas.width = 120; canvas.height = 60;
  const context = canvas.getContext("2d"); context.drawImage(img, 0, 0, 120, 60);
  const pixels = context.getImageData(25, 8, 35, 30).data; let sum = 0;
  for (let i = 0; i < pixels.length; i += 4) sum += (0.2126 * pixels[i] + 0.7152 * pixels[i + 1] + 0.0722 * pixels[i + 2]) / 255;
  label.classList.toggle("on-dark", sum / (pixels.length / 4) < 0.5);
}, true);

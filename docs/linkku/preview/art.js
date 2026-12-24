// 대체 그림: Codex 그림(art/ 폴더)이 없을 때만 쓰는 글자 없는 SVG. 같은 이름의 PNG가 있으면 그것이 우선
const ARTIST_FILE_EXISTS = {}; // 파일 존재 확인 결과 캐시

// 사람마다 다른 색 (배너·썸네일·게시물 카드가 한 세트가 되도록 같은 색을 공유)
const SET_COLORS = {
  jiwoo: { proof: ["#f3f6f4", "#2f7d6d"], person: ["#e9eeea", "#b9c9bd"], topic: ["#173c34", "#8fd1bf"] },
  minji: { proof: ["#f6f3f1", "#c2593b"], person: ["#efe6df", "#d8b9a6"], topic: ["#3a1d14", "#f0a58b"] },
  donghyun: { proof: ["#f1f4f7", "#27506f"], person: ["#e6eaee", "#b4c1cd"], topic: ["#10263a", "#7fb2d9"] }
};

const phoneFrame = (x, y, w, h, c) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="22" fill="#fff" stroke="#c9ced3" stroke-width="3"/><rect x="${x + 14}" y="${y + 36}" width="${w - 28}" height="26" rx="6" fill="${c}"/><rect x="${x + 14}" y="${y + 76}" width="${w - 28}" height="18" rx="5" fill="#e3e6e9"/><rect x="${x + 14}" y="${y + 104}" width="${w - 60}" height="18" rx="5" fill="#e3e6e9"/><rect x="${x + 14}" y="${y + 138}" width="${w - 28}" height="${h - 180}" rx="8" fill="${c}" opacity=".22"/>`;

// 증거형: 개인별 실제 작업물의 한 부분
function proofShapes(pid, c, v) {
  const o = (v || 0) * 70;
  if (pid === "jiwoo") return phoneFrame(900 - o, 40, 130, 300, c) + phoneFrame(1060 - o, 60, 130, 300, c) + phoneFrame(1220 - o, 40, 130, 300, c);
  if (pid === "minji") return `<g transform="translate(${-o},0)"><line x1="900" y1="330" x2="1340" y2="330" stroke="#c9ced3" stroke-width="3"/><rect x="930" y="80" width="90" height="250" rx="6" fill="#c9ced3"/><rect x="1140" y="290" width="90" height="40" rx="6" fill="${c}"/><path d="M1040 120 C1090 140 1100 250 1140 280" stroke="${c}" stroke-width="5" fill="none"/><rect x="1260" y="60" width="86" height="12" rx="6" fill="#dfe3e6"/><rect x="1260" y="86" width="60" height="12" rx="6" fill="#dfe3e6"/></g>`;
  const boxes = [[900, 60], [1060, 60], [1220, 60], [980, 210], [1140, 210]].map(([x, y]) => `<rect x="${x - o}" y="${y}" width="110" height="64" rx="10" fill="#fff" stroke="${c}" stroke-width="3"/>`).join("");
  return boxes + `<path d="M${1010 - o} 92 H${1060 - o} M${1170 - o} 92 H${1220 - o} M${955 - o} 124 V210 M${1115 - o} 124 V210 M${1275 - o} 124 L${1195 - o} 210" stroke="${c}" stroke-width="3" fill="none"/>`;
}

// 주제형: 개인 주제를 그린 모티프
function topicShapes(pid, c, v) {
  const o = (v || 0) * 80;
  if (pid === "jiwoo") return Array.from({ length: 8 }, (_, i) => `<circle cx="${1100 - o + 130 * Math.cos(i * Math.PI / 4)}" cy="${200 + 130 * Math.sin(i * Math.PI / 4)}" r="18" fill="${c}"/>`).join("") + `<rect x="${1068 - o}" y="170" width="64" height="60" rx="8" fill="${c}" opacity=".5"/>`;
  if (pid === "minji") return `<path d="M${880 - o} 300 C1000 300 1000 120 1120 120 S1240 280 1350 160" stroke="${c}" stroke-width="10" fill="none" stroke-linecap="round"/>` + [[880, 300], [1120, 120], [1350, 160]].map(([x, y]) => `<circle cx="${x - o}" cy="${y}" r="16" fill="${c}"/>`).join("");
  return `<path d="M${860 - o} 210 H1360" stroke="${c}" stroke-width="10" stroke-linecap="round"/>` + [960, 1090, 1220].map((x) => `<path d="M${x - o} 130 h60 v70 q0 40 -30 56 q-30 -16 -30 -56 z" fill="none" stroke="${c}" stroke-width="8"/>`).join("");
}

// 사람형: 초상 색에서 뽑은 부드러운 바탕과 큰 도형
function personShapes(c, v) {
  const o = (v || 0) * 90;
  return `<circle cx="${1250 - o}" cy="90" r="190" fill="${c}" opacity=".55"/><circle cx="${900 - o}" cy="380" r="150" fill="${c}" opacity=".35"/><rect x="${1100 - o}" y="250" width="320" height="200" rx="100" fill="${c}" opacity=".4"/>`;
}

// 그림 하나(배너·썸네일·게시물 카드)를 SVG 문자열로: kind 별로 크기와 구도만 다름
function artSvg(pid, style, kind, variant) {
  const [bg, ac] = SET_COLORS[pid][style];
  const dims = { banner: [1584, 396], thumb: [1200, 628], post: [1200, 627] }[kind];
  const sceneStyle = kind === "thumb" ? ["proof", "topic", "person"][((variant || 0) + ["proof", "topic", "person"].indexOf(style)) % 3] : style;
  const body = sceneStyle === "proof" ? proofShapes(pid, ac, 0) : sceneStyle === "topic" ? topicShapes(pid, ac, 0) : personShapes(ac, 0);
  const view = kind === "banner" ? "0 0 1584 396" : kind === "thumb" ? "820 0 640 335" : "700 0 700 366";
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${view}" preserveAspectRatio="xMidYMid slice"><rect x="0" y="0" width="1584" height="460" fill="${bg}"/>${kind === "banner" ? "" : ""}${body}</svg>`;
}

// 초상: 그린 가상 인물(머리와 어깨). 파일이 오면 교체
function portraitSvg(p, isBefore, style) {
  const bg = isBefore ? "#b9b4a8" : SET_COLORS[p.key][style][1];
  const off = isBefore ? 22 : 0;
  const extra = isBefore ? `<rect x="0" y="0" width="40" height="100" fill="#8a8579"/><rect x="62" y="0" width="38" height="60" fill="#a39d90"/>` : "";
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" preserveAspectRatio="xMidYMid slice"><rect width="100" height="100" fill="${bg}"/>${extra}<path d="M${14 + off} 100 C${14 + off} 70 ${30 + off} 64 ${50 + off} 64 S${86 + off} 70 ${86 + off} 100 z" fill="${p.accent}"/><circle cx="${50 + off}" cy="${isBefore ? 52 : 42}" r="${isBefore ? 12 : 19}" fill="${p.skin}"/><path d="M${30 + off} ${isBefore ? 50 : 40} a${isBefore ? 12 : 20} ${isBefore ? 12 : 20} 0 0 1 ${isBefore ? 24 : 40} 0 q-${isBefore ? 12 : 20} ${isBefore ? -6 : -10} -${isBefore ? 24 : 40} 0z" fill="${p.hair}"/></svg>`;
}

// 파일 우선, 없으면 대체 SVG: <img> 가 오류 나면 SVG 로 바꾼다
function artHtml(pid, style, kind, variant, cssClass) {
  const file = `../art/${pid}-${kind === "banner" ? "banner-" + style : kind === "post" ? "post-" + style : "thumb-" + (style === "topic" ? "proof" : style) + "-" + ((variant || 0) + 1)}.webp`;
  const svg = artSvg(pid, style, kind, variant);
  // 주제형 게시물 그림이 없으면 증거형 그림을 그대로 쓰고, 그것도 없으면 대체 SVG
  const reuse = kind === "post" && style === "topic" ? `this.src='../art/${pid}-post-proof.webp';this.onerror=function(){this.onerror=null;this.src='data:image/svg+xml;utf8,${encodeURIComponent(svg)}'};` : `this.src='data:image/svg+xml;utf8,${encodeURIComponent(svg)}'`;
  return `<img class="${cssClass}" src="${file}" alt="" onerror="this.onerror=null;${reuse}">`;
}
function portraitHtml(p, isBefore, style) {
  // 수정 전 사진: 같은 초상을 어둡고 어긋나게 잘라 비교가 공정하도록
  const file = `../art/${p.key}-portrait.webp`;
  const svg = portraitSvg(p, isBefore, style);
  return `<img class="photo-img ${isBefore ? "photo-bad" : ""}" src="${file}" alt="" onerror="this.onerror=null;this.src='data:image/svg+xml;utf8,${encodeURIComponent(svg)}'">`;
}

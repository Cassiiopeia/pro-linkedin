"""next: the one most valuable thing to add now, with what was already found for it; answers are remembered"""
from __future__ import annotations

import copy
import datetime as dt
import json
import sys
from pathlib import Path

from linkedin_ops import local_projects, profile_check, projects_scan, store

RULES_PATH = Path(__file__).with_name("next_rules.json")
ANSWERS_FILE = "next-answers.json"
ANSWERS = ("skip", "later", "none", "done", "never", "open")
DEMOTED = ("skip", "none", "later")  # 거절이 아니라 메모: 뒤로 밀 뿐
# 칸 이름 > 스냅샷의 개수 필드
COUNT_FIELDS = {"certs": "certification_count", "education": "education_count", "posts": "post_count",
                "recommendations": "recommendation_count", "featured": "featured_count"}
EXTRA_SECTIONS = ("projects", "awards")  # 점수에는 없지만 찾은 것이 있으면 권하는 칸


def load_rules() -> dict:
    return json.loads(RULES_PATH.read_text(encoding="utf-8"))


def _score(profile: dict, level: str) -> int:
    score = profile_check.check_profile(profile, given_level=level)["score"]
    return score if isinstance(score, int) else 0


def _canonical(name: str, aliases: dict) -> str:
    """별칭과 대소문자를 합친 비교용 이름 (스프링 프레임워크 = Spring Boot)"""
    return aliases.get(name.strip().lower(), name.strip()).lower()


def _names(entries: list) -> str:
    """이미 프로필에 있는 항목들의 글자 전체 (중복 제안 방지)"""
    return json.dumps(entries, ensure_ascii=False).lower()


class Items:
    """후보 만들기: 칸마다 > {id, section, found, source, suggestion, question, change}"""

    def __init__(self, profile: dict, facts: dict | None, level: str, language: str):
        self.profile, self.level, self.language = profile, level, language
        self.facts = facts or {}
        self.rules = load_rules()
        self.projects = [p for p in self.facts.get("ranked", []) if not p.get("needs_ok")]  # 비공개는 제안하지 않음
        self.items: list[dict] = []

    def text(self, group: str, key: str, **values) -> str:
        return self.rules[group][key][self.language].format(**values)

    def add(self, item_id: str, section: str, change, found="", source="", suggestion="", question="") -> None:
        example = self.rules["example"].get(section, {}).get(self.level, {}).get(self.language, "")
        self.items.append({"id": item_id, "section": section, "why": self.text("why", section), "found": found, "source": source,
                           "suggestion": suggestion, "question": question or self.text("ask", "add"),
                           "example": "" if suggestion else example, "change": change})

    def skills(self) -> None:
        aliases = {k.lower(): v for k, v in projects_scan.load_rules()["skills"]["aliases"].items()}
        have: dict[str, str] = {}
        for name in self.profile.get("skills", []):
            key = _canonical(name, aliases)
            if key in have:
                self.add(f"remove-skill:{name.lower()}", "skills", lambda p, n=name: p["skills"].remove(n),
                         found=self.text("found", "remove", skill=name, reason=self.text("found", "doubled", other=have[key])),
                         suggestion=name, question=self.text("ask", "remove"))
            have.setdefault(key, name)
        skills = local_projects.with_local_skills(self.facts.get("skills", {}))
        self.facts = {**self.facts, "skills": skills}
        for row in skills.get("suggested", []):
            if _canonical(row["skill"], aliases) not in have:
                self.add(f"skill:{row['skill'].lower()}", "skills", lambda p, n=row["skill"]: p.setdefault("skills", []).append(n),
                         found=self.text("found", "skill", skill=row["skill"], count=len(row["projects"]), last=row["last_used"]),
                         source=", ".join(row["projects"][:5]), suggestion=row["skill"])
        for name in skills.get("weak", []):
            if _canonical(name, aliases) in have and name not in [r["skill"] for r in skills.get("suggested", [])]:
                shown = have[_canonical(name, aliases)]
                self.add(f"remove-skill:{shown.lower()}", "skills", lambda p, n=shown: p["skills"].remove(n),
                         found=self.text("found", "remove", skill=shown, reason=self.text("found", "weak")),
                         suggestion=shown, question=self.text("ask", "remove"))

    def work(self, section: str, change) -> None:
        """잘 만든 프로젝트 > 추천(featured)·프로젝트 칸 후보 (이미 있는 이름은 제외)"""
        known = _names(self.profile.get("projects", []) + self.profile.get("featured", []))
        for project in [p for p in self.projects if p["name"].lower() not in known][:3]:
            live = [link["url"] for link in project.get("links") or [] if link["is_live"]]
            if section == "featured" and not live and not project.get("url"):
                continue
            self.add(f"{section}:{project['name'].lower()}", section, change,
                     found=self.text("found", "project", name=project["name"], reasons=", ".join(project["reasons"][:3])),
                     source=project.get("url", ""), suggestion=(live or [project.get("url", "")])[0])

    def awards(self) -> None:
        known = _names(self.profile.get("awards", []))
        for project in self.projects:
            if project.get("awards") and project["name"].lower() not in known:
                line = project["awards"][0]
                self.add(f"award:{project['name'].lower()}", "awards", lambda p, t=line: p.setdefault("awards", []).append({"title": t}),
                         found=self.text("found", "award", name=project["name"], line=line), source=project.get("url", ""),
                         suggestion=line)

    def headline(self) -> None:
        top = [row["skill"] for row in self.facts.get("skills", {}).get("suggested", [])[:self.rules["headline_skills"]]]
        draft = ", ".join(top)
        self.add("headline", "headline", None, suggestion=draft, question=self.text("ask", "headline" if draft else "about"),
                 found=self.text("found", "skill", skill=top[0], count=len(self.facts["skills"]["suggested"][0]["projects"]),
                                 last=self.facts["skills"]["suggested"][0]["last_used"]) if top else "")

    def build(self) -> list[dict]:
        check = profile_check.check_profile(self.profile, self.language, self.level)
        missing = {gap["section"] for gap in check["gaps"]}
        self.skills()
        self.awards()
        if "featured" in missing:
            self.work("featured", lambda p: p.update(featured_count=p.get("featured_count", 0) + 1))
        if not self.profile.get("projects") and self.level != "senior":
            self.work("projects", lambda p: p.setdefault("projects", []).append({}))
        if "headline" in missing:
            self.headline()
        # 찾은 것이 없는 빈 칸: 예시를 붙인 열린 질문
        covered = {item["section"] for item in self.items}
        for section in missing - covered - {"headline"}:
            self.add(section, section, None, question=self.text("ask", section))
        return [item for item in self.items if item["section"] not in self.profile.get("not_read", [])]


def _after(profile: dict, level: str, item: dict) -> int:
    """제안을 반영한 사본의 점수; 글로 채우는 칸은 그 칸의 남은 점수 전부"""
    if item["change"]:
        changed = copy.deepcopy(profile)
        item["change"](changed)
        return _score(changed, level)
    gaps = profile_check.check_profile(profile, given_level=level)["gaps"]
    return _score(profile, level) + round(sum(g["points_missing"] for g in gaps if g["section"] == item["section"]))


def _is_closed(answer: dict | None, later_days: int) -> bool:
    if not answer:
        return False
    if answer["answer"] in ("done", "never"):
        return True
    # skip, none, later 는 메모: 기간 동안만 뒤로 빠지고 다시 나옴
    return (dt.date.today() - dt.date.fromisoformat(answer["date"])).days < later_days


def next_gap(profile: dict, facts: dict | None, language: str = "en", given_level: str | None = None) -> dict:
    """후보 생성 > 답한 것 제외 > 점수 상승 순 > 하나만"""
    level = given_level or profile_check.detect_level(profile, profile_check.load_rules())
    answers = store.read_json(store.work_folder() / ANSWERS_FILE, {})
    later_days = load_rules()["later_days"]
    now = _score(profile, level)
    open_items = [i for i in Items(profile, facts, level, language).build() if not _is_closed(answers.get(i["id"]), later_days)]
    order = profile_check.load_rules()["levels"][level]["section_order"]
    for item in open_items:
        item["score_after"] = _after(profile, level, item)
        if item["id"] in answers:
            item["note"] = answers[item["id"]]
    # 점수 상승 > 찾은 것이 있는 항목 > 수준별 칸 순서 (같으면 만든 순서 = 강한 것 먼저)
    open_items.sort(key=lambda i: (i.get("note", {}).get("answer") in DEMOTED, -(i["score_after"] - now), not i["found"], order.index(i["section"]) if i["section"] in order else len(order)))
    noted = [{"id": key, **row} for key, row in answers.items() if row["answer"] in DEMOTED]
    shown = profile_check.check_profile(profile, language, level)["score"]
    result = {"ok": True, "level": level, "score_now": shown, "left": len(open_items), **({"noted": noted} if noted else {})}
    if not open_items:
        return {**result, "item": None, "summary": f"score {shown}; nothing useful left to ask"}
    item = {k: v for k, v in open_items[0].items() if k != "change"}
    return {**result, "item": item, "summary": f"score {shown} > {item['score_after']} with this ({item['section']})",
            "next": f"ask the user this one thing in plain words; then `next --answer done|skip|later|none --id \"{item['id']}\"`"}


def remember(item_id: str, answer: str, words: str = "") -> dict:
    path = store.work_folder() / ANSWERS_FILE
    answers = store.read_json(path, {})
    if answer == "open":
        answers.pop(item_id, None)
    else:
        answers[item_id] = {"answer": answer, "date": dt.date.today().isoformat(), **({"words": words} if words else {})}
    store.write_json(path, answers)
    return {"ok": True, "id": item_id, "answer": answer, "summary": "remembered", "next": "next"}


def next_command(args) -> dict:
    if args.answer:
        if not args.id:
            return {"ok": False, "code": "bad_args", "error": "next --answer needs --id"}
        return remember(args.id, args.answer, args.words or "")
    raw = sys.stdin.read() if args.input == "-" else Path(args.input).expanduser().read_text(encoding="utf-8")
    facts = json.loads(Path(args.facts).expanduser().read_text(encoding="utf-8")) if args.facts else None
    data = json.loads(raw)
    return next_gap(data.get("snapshot", data), facts, args.lang, args.level)

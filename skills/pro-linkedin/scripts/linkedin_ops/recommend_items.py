"""Proposals for the whole profile from the read profile and proven work, in fixed tiers, never from an unread section
Tiers: 0 dead link > 1 empty headline/About > 2 doubled skill > 3 weak headline/About > 4 proven work not shown"""
from __future__ import annotations

import json
import re
from pathlib import Path

from linkedin_ops import links_check, local_projects, profile_check, projects_scan, recommend_facts

RULES_PATH = Path(__file__).with_name("recommend_rules.json")
WEAK_TEXT_SCORE = 0.7  # 이 점수 미만만 약한 글 (숫자가 없는 정도는 고치라고 하지 않음)
URL_PATTERN = re.compile(r"https?://[^\s|)\"'<>]+")
# 추천 칸 > 읽기 화면 이름 (없는 칸은 첫 화면에서 읽음)
READ_NAMES = {"skills": "skills", "awards": "honors", "projects": "projects", "featured": "featured", "experience": "experience", "links": "contact"}


def load_rules() -> dict:
    return json.loads(RULES_PATH.read_text(encoding="utf-8"))


class Proposals:
    def __init__(self, profile: dict, facts: dict | None, language: str, unread: list[str], level: str):
        self.profile, self.facts, self.language, self.level = profile, facts or {}, language, level
        self.unread, self.rules, self.items = set(unread), load_rules(), []
        if "contact_links" not in profile:
            self.unread.add("contact")  # 연락처를 읽지 않았으면 링크 추천 없음
        self.shown_text = json.dumps(profile, ensure_ascii=False).lower()
        user = self.facts.get("user", "")
        self.user = user
        # 비공개, 지분이 작은 저장소는 묻지도 않음
        self.projects = [p for p in self.facts.get("ranked", [])
                         if not p.get("needs_ok") and p.get("own_share", 0) >= self.rules["minimum_share"]]
        self.reasons = {p["name"]: recommend_facts.reason_to_show(p, self.rules, language) for p in self.projects}
        self.left_out = [p["name"] for p in self.projects if not self.reasons[p["name"]]]
        self.projects = [p for p in self.projects if self.reasons[p["name"]]]

    def add(self, item_id: str, tier: int, section: str, op: str, text: str, before="", after="", kind="", facts=(), **values) -> None:
        if READ_NAMES.get(section) in self.unread:
            return
        what, why = (part.format(**values) for part in self.rules["texts"][text][self.language])
        self.items.append({"id": item_id, "tier": tier, "section": section, "op": op, "what": what, "why": why,
                           "before": before, "after": after, "facts": list(facts),
                           "kind": kind or ("remove" if op == "remove" else "text")})

    def dead_links(self) -> None:
        for section in ("featured", "projects"):
            for entry in self.profile.get(section, []):
                line = entry.get("name", "") if isinstance(entry, dict) else str(entry)
                for url in URL_PATTERN.findall(line):
                    if links_check.check(url)["state"] == "dead":
                        self.add(f"dead:{url}", 0, section, "remove", "dead_link", before=url, url=url)

    def doubled_skills(self) -> None:
        aliases = {k.lower(): v for k, v in projects_scan.load_rules()["skills"]["aliases"].items()}
        seen: dict[str, str] = {}
        for name in self.profile.get("skills", []):
            key = aliases.get(name.strip().lower(), name.strip()).lower()
            if key in seen:
                self.add(f"double:{name.lower()}", 2, "skills", "remove", "double_skill", before=name, skill=name, other=seen[key])
            seen.setdefault(key, name)

    def texts(self) -> None:
        """Headline and About: empty before weak; with nothing to write from, one question about direction"""
        rules = profile_check.load_rules()
        empty = [s for s in ("headline", "about") if not self.profile.get(s, "").strip()]
        if len(empty) == 2 and not self.facts.get("skills", {}).get("suggested") and not self.projects:
            self.add("direction", 1, "about", "add", "direction", kind="question")
            return
        material = recommend_facts.profile_facts(self.profile, self.facts, self.projects[0] if self.projects else None)
        if empty and not material:
            self.add("direction", 1, "about", "add", "direction", kind="question")
            return
        for section, scorer in (("headline", profile_check.score_headline), ("about", profile_check.score_about)):
            if section in empty:
                self.add(section, 1, section, "add", f"{section}_empty", facts=material)
            elif scorer(self.profile, self.level, rules) < WEAK_TEXT_SCORE:
                self.add(section, 3, section, "replace", f"{section}_weak", before=self.profile[section], facts=material)

    def links(self) -> None:
        """Contact info (GitHub and live apps or sites) and Featured; only pages that open and are not on the profile yet"""
        live = [(p, link["url"]) for p in self.projects for link in p.get("links") or [] if link.get("is_live") and not link.get("needs_confirm")]
        first_per_project = list({p.get("full_name", p["name"]): url for p, url in reversed(live)}.values())[::-1]
        contact = ([f"https://github.com/{self.user}"] if self.user else []) + first_per_project
        for section, urls, limit, text in (("links", contact, self.rules["maximum_contact_links"], "contact_link"),
                                           ("featured", first_per_project, self.rules["maximum_featured_links"], "featured_link")):
            count = 0
            for url in urls:
                if count >= limit or url.lower() in self.shown_text:
                    continue
                opened = links_check.check(url)
                if opened["state"] == "ok":
                    self.add(f"{section}:{opened['url']}", 4, section, "add", text, after=opened["url"], url=opened["url"], title=opened["title"])
                    count += 1

    def work(self) -> None:
        known = json.dumps([self.profile.get("projects", []), self.profile.get("featured", [])], ensure_ascii=False).lower()
        for project in self.projects:
            if project["name"].lower() in known:
                continue
            key = project.get("full_name", project["name"])
            is_shared = project["own_share"] < self.rules["asks_role_below_share"]
            title = recommend_facts.human_title(project)
            text = ("project_role" if is_shared else "project") if title else "project_untitled"
            self.add(f"project:{key.lower()}", 4, "projects", "add", text,
                     kind="question" if is_shared or not title else "text", facts=recommend_facts.project_facts(project),
                     name=project["name"], title=title, reason=self.reasons[project["name"]])

    def awards(self) -> None:
        """A proven award not shown; a took-part title is asked about, not called an error"""
        known = json.dumps(self.profile.get("awards", []), ensure_ascii=False).lower()
        for project in self.projects:
            if project.get("awards") and project["name"].lower() not in known:
                line = project["awards"][0]
                self.add(f"award:{project.get('full_name', project['name']).lower()}", 4, "awards", "add", "award",
                         kind="award", facts=recommend_facts.project_facts(project), name=project["name"], line=line)
        for title in profile_check.find_participation_awards(self.profile, profile_check.load_rules()):
            self.add(f"took-part:{title.lower()}", 4, "awards", "remove", "took_part", before=title, title=title)

    def skills_and_experience(self) -> None:
        have = {name.lower() for name in self.profile.get("skills", [])}
        for row in local_projects.with_local_skills(self.facts.get("skills", {})).get("suggested", []):
            is_main_tool = any(recommend_facts.main_language(p) == row["skill"] for p in self.projects)
            if row["skill"].lower() not in have and (len(row["projects"]) >= self.rules["minimum_projects_for_skill"] or is_main_tool):
                self.add(f"skill:{row['skill'].lower()}", 5, "skills", "add", "skill", after=row["skill"],
                         skill=row["skill"], count=len(row["projects"]), last=row["last_used"])
        if self.profile.get("experience") and profile_check.score_experience(self.profile, self.level, profile_check.load_rules()) < 1.0:
            self.add("experience", 5, "experience", "replace", "experience", kind="question",
                     facts=recommend_facts.profile_facts(self.profile, {}, None))

    def build(self) -> list[dict]:
        self.dead_links()
        self.texts()
        self.doubled_skills()
        self.work()  # 4층 순서: 프로젝트, 링크, 수상, 기술
        self.links()
        self.awards()
        self.skills_and_experience()
        return sorted(self.items, key=lambda item: item["tier"])  # 안정 정렬: 같은 층은 만든 순서


def next_round(items: list[dict], size: int) -> list[dict]:
    """The next few to talk through: one per section, best tier first"""
    chosen: list[dict] = []
    for item in items:
        if len(chosen) < size and item["section"] not in {c["section"] for c in chosen}:
            chosen.append(item)
    return chosen

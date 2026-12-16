"""Which found work is worth showing, and the facts (value + source) a new text is written from"""
from __future__ import annotations

import re

from linkedin_ops import projects_scan

HACKATHON_PATTERN = r"(?i)해커톤|hackathon"
MAXIMUM_SKILL_FACTS = 6
MAXIMUM_EXPERIENCE_FACTS = 3


def fact(name: str, value: str, source: str, where: str = "") -> dict:
    return {"fact": name, "value": value, "source": source, **({"where": where} if where else {})}


def live_link(project: dict) -> str:
    return next((l["url"] for l in project.get("links") or [] if l.get("is_live") and not l.get("needs_confirm")), "")


def human_title(project: dict) -> str:
    """사람이 부르는 이름: 앱 표시 이름, README 제목 순. 저장소 이름 그대로면 빈 문자열 (물어봄)"""
    repository = re.sub(r"[\W_]", "", project["name"]).lower()
    for title in [*project.get("app_names", []), project.get("readme_title", "")]:
        if title and (not title.isascii() or " " in title) and re.sub(r"[\W_]", "", title).lower() != repository:
            return title
    return ""


def main_language(project: dict) -> str:
    languages = project.get("languages") or {}
    return max(languages, key=languages.get) if languages else ""


def reason_to_show(project: dict, rules: dict, language: str) -> str:
    """보는 사람이 관심 가질 이유 한 문장; 없으면 빈 문자열 (커밋 지분은 이유가 아님)"""
    coursework = projects_scan.load_rules()["coursework"]
    words = f"{project['name']} {project.get('description', '')}"
    url = live_link(project)
    is_store = any(l.get("is_store") and l.get("is_live") and not l.get("needs_confirm") for l in project.get("links") or [])
    found = [("store", is_store), ("award", bool(project.get("awards"))), ("live", bool(url))]
    # 노트, dotfiles, 과제, 템플릿은 스토어나 수상 기록이 있을 때만 보여 줌
    if re.search(rules["leave_out_names"], project["name"]) or re.search(coursework, words):
        found = found[:2]
    else:
        found += [("users", bool(re.search(rules["usage_line"], project.get("readme_summary", "")))),
                  ("stars", project.get("stars", 0) >= rules["minimum_stars"]),
                  ("use", bool(project.get("readme_summary")))]
    key = next((name for name, is_true in found if is_true), "")
    return rules["reasons"][key][language].format(stars=project.get("stars", 0)) if key else ""


def project_facts(project: dict) -> list[dict]:
    source = project.get("full_name", project["name"])
    is_hackathon = any(re.search(HACKATHON_PATTERN, line) for line in project.get("awards", []))
    # 회사 일과 섞이지 않게 종류를 적어 줌
    rows = [fact("hackathon project" if is_hackathon else "own project", project["name"], f"GitHub {source}")]
    said = project.get("readme_summary") or project.get("description")
    if said:
        rows.append(fact("what it does", said, f"README of {source}"))
    if live_link(project):
        rows.append(fact("link", live_link(project), live_link(project)))
    if project.get("last_activity"):
        rows.append(fact("last commit", project["last_activity"], f"GitHub {source}"))
    rows += [fact("award line", line, f"README of {source}") for line in project.get("awards", [])[:1]]
    kind = "hackathon" if is_hackathon else "own"
    title = human_title(project)
    rows += [fact("title", title, f"README of {source}")] if title else []
    return [{**row, "where": kind} for row in rows]


def profile_facts(profile: dict, facts: dict, best_project: dict | None) -> list[dict]:
    """헤드라인과 소개글 재료: 학력, 기술, 경력, 대표 프로젝트"""
    rows = [fact("school", school, "profile education", "school") for school in profile.get("education", [])[:1]]
    skills = profile.get("skills", [])[:MAXIMUM_SKILL_FACTS]
    if skills:
        rows.append(fact("skills", ", ".join(skills), "profile skills", "skills"))
    else:
        found = [row["skill"] for row in facts.get("skills", {}).get("suggested", [])][:MAXIMUM_SKILL_FACTS]
        rows += [fact("skills", ", ".join(found), "GitHub repositories", "skills")] if found else []
    rows += [fact("company work", " / ".join(entry["lines"][:3]), "profile experience", "company")
             for entry in profile.get("experience", [])[:MAXIMUM_EXPERIENCE_FACTS]]
    return rows + (project_facts(best_project) if best_project else [])

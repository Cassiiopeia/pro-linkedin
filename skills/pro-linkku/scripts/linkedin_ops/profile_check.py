"""Profile check: level from the read profile, score against that level only, gaps in plain words; no browser, no model"""
import json
import re
from pathlib import Path

from linkedin_ops import profile_sections

RULES_PATH = Path(__file__).with_name("level_rules.json")
HEADLINE_SEPARATORS = ("|", "·", "—", "•")
PROOF_PATTERN = re.compile(r"\d|→|->")
MONTH_WORD = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sept?|oct|nov|dec)[a-z]*\.?"
# 결과 숫자가 아닌 것: 날짜(월+연도, 연-월, 한글 날짜, 홀로 선 연도), 버전(v1, 1.2.3)
DATE_OR_VERSION_PATTERN = re.compile(
    rf"\b{MONTH_WORD}\s*(?:\d{{1,2}},\s*)?(?:19|20)\d\d\b"
    r"|\b(?:19|20)\d\d[-./](?:0?[1-9]|1[0-2])(?:[-./]\d{1,2})?\b"
    r"|(?:(?:19|20)\d\d\s*년\s*)?\d{1,2}\s*월(?:\s*\d{1,2}\s*일)?|(?:19|20)\d\d\s*년"
    r"|\b(?:19|20)\d\d\b(?!\s*(?:명|건|개|원|회|users|people|requests|%))"
    r"|\bv\d+(?:\.\d+)*\b|\b\d+\.\d+\.\d+\b", re.IGNORECASE)


def load_rules() -> dict:
    return json.loads(RULES_PATH.read_text(encoding="utf-8"))


def has_result_number(text: str, rules: dict) -> bool:
    """날짜와 버전 번호를 지운 뒤에도 숫자나 화살표가 남는지"""
    names = "|".join(re.escape(name) for name in sorted(rules["versioned_names"], key=len, reverse=True))
    without_versions = re.sub(rf"\b(?:{names})\s*\d+(?:\.\d+)*\b", " ", text, flags=re.IGNORECASE)
    return bool(PROOF_PATTERN.search(DATE_OR_VERSION_PATTERN.sub(" ", without_versions)))


def detect_level(profile: dict, rules: dict) -> str:
    """experience entries and years of work > beginner | junior | senior"""
    limits = rules["detect"]
    entry_count = len(profile.get("experience", []))
    years = profile.get("years_of_work", 0)
    if entry_count >= limits["senior_if_experience_entries_at_least"] or years >= limits["senior_if_years_at_least"]:
        return "senior"
    if entry_count <= limits["beginner_if_experience_entries_at_most"] and years < limits["beginner_if_years_below"]:
        return "beginner"
    return "junior"


def score_headline(profile: dict, level: str, rules: dict) -> float:
    headline = profile.get("headline", "").strip()
    if len(headline) < rules["limits"]["headline_min_characters"]:
        return 0.0 if not headline else 0.3
    has_separator = any(separator in headline for separator in HEADLINE_SEPARATORS)
    has_proof = has_result_number(headline, rules)
    return 1.0 if has_separator and has_proof else 0.7 if has_separator else 0.5


def score_about(profile: dict, level: str, rules: dict) -> float:
    about = profile.get("about", "").strip()
    limits = rules["limits"]
    if not about:
        return 0.0
    if any(about.lower().startswith(opener) for opener in rules["weak_about_openers"]):
        return 0.5
    if len(about) < limits["about_min_characters"]:
        return 0.6
    # 시니어는 고르고 줄이는 것이 과제: 너무 긴 소개는 감점
    return 0.7 if level == "senior" and len(about) > limits["senior_about_max_characters"] else 1.0


def score_featured(profile: dict, level: str, rules: dict) -> float:
    count = profile.get("featured_count", 0)
    if count == 0:
        return 0.0
    if count < rules["levels"][level]["featured_min_count"]:
        return 0.5
    return 0.7 if level == "senior" and count > rules["limits"]["senior_featured_max_count"] else 1.0


def score_experience(profile: dict, level: str, rules: dict) -> float:
    entries = profile.get("experience", [])
    if not entries:
        return 0.0
    # 결과(숫자가 있는 줄)가 하나라도 있어야 만점
    has_result = any(has_result_number(line, rules) for entry in entries for line in entry.get("lines", []))
    return 1.0 if has_result else 0.5


def score_skills(profile: dict, level: str, rules: dict) -> float:
    count = len(profile.get("skills", []))
    limits = rules["limits"]
    if count == 0:
        return 0.0
    if count < limits["skills_min_count"]:
        return 0.5
    return 0.7 if count > limits["skills_max_count"] else 1.0


def has_at_least_one(field: str):
    return lambda profile, level, rules: 1.0 if profile.get(field, 0) >= 1 else 0.0


SECTION_SCORERS = {
    "headline": score_headline, "about": score_about, "featured": score_featured, "experience": score_experience,
    "skills": score_skills, "education": has_at_least_one("education_count"), "certs": has_at_least_one("certification_count"),
    "posts": has_at_least_one("post_count"), "recommendations": has_at_least_one("recommendation_count"),
    "photo": lambda profile, level, rules: 1.0 if profile.get("has_custom_photo") else 0.0,
    "banner": lambda profile, level, rules: 1.0 if profile.get("has_custom_banner") else 0.0,
}


def find_reused_pictures(profile: dict) -> dict[str, list[str]]:
    """pictures: [{entry, image_id}] > image_id used by more than one entry"""
    users: dict[str, list[str]] = {}
    for picture in profile.get("pictures", []):
        users.setdefault(str(picture.get("image_id", "")), []).append(str(picture.get("entry", "")))
    return {image_id: entries for image_id, entries in users.items() if image_id and len(entries) > 1}


def find_participation_awards(profile: dict, rules: dict) -> list[str]:
    """awards titles that only say 'took part' (no prize or rank word) > titles"""
    award_rules, found = rules["award_rules"], []
    for award in profile.get("awards", []):
        title = str(award.get("title", "") if isinstance(award, dict) else award)
        lowered = title.lower()
        words = award_rules["participation_words"]["ko"] + award_rules["participation_words"]["en"]
        if any(word in lowered for word in words) and not any(word in lowered for word in award_rules["prize_words"]):
            found.append(title)
    return found


# sections `profile read` takes from their own pages; the others come from the first screen
READABLE_SECTIONS = tuple(section.check_name for section in profile_sections.TABLE.values() if section.is_scored_when_read)


def check_profile(profile: dict, language: str = "en", given_level: str | None = None) -> dict:
    """profile snapshot > level (given or detected) > points per section > gaps (largest first) in plain words"""
    rules = load_rules()
    level = given_level or detect_level(profile, rules)
    weights = rules["levels"][level]["weights"]
    # 못 읽은 칸은 빈칸이 아님: 점수와 할 일에서 뺌
    read_weights = {section: weight for section, weight in weights.items() if section not in profile.get("not_read", [])}
    earned, gaps = 0.0, []
    for section, weight in read_weights.items():
        fraction = SECTION_SCORERS[section](profile, level, rules)
        earned += weight * fraction
        if fraction < 1.0:
            gaps.append({"section": section, "points_missing": round(weight * (1 - fraction), 1),
                         "message": rules["messages"][section][language]})
    gaps.sort(key=lambda gap: -gap["points_missing"])
    # 같은 그림 두 번 사용 (점수와 별개로 알림)
    picture_problems = [{"image_id": image_id, "entries": entries, "message": rules["picture_rules"]["messages"]["reused"][language].format(entries=", ".join(entries))}
                        for image_id, entries in find_reused_pictures(profile).items()]
    award_problems = [{"title": title, "message": rules["award_rules"]["messages"]["participation_is_not_an_award"][language].format(title=title)}
                      for title in find_participation_awards(profile, rules)]
    score = earned * sum(weights.values()) / (sum(read_weights.values()) or 1)
    # 읽는 칸을 하나도 못 읽었으면 점수를 말하지 않음
    is_unread = all(section in profile.get("not_read", []) for section in weights if section in READABLE_SECTIONS)
    shown = {"en": "not read", "ko": "읽지 못함"}[language] if is_unread else round(score)
    return {"level": level, "level_source": "given" if given_level else "detected", "score": shown,
            "gaps": gaps, "section_order": rules["levels"][level]["section_order"],
            "questions": rules["levels"][level]["questions"][language], "picture_problems": picture_problems, "award_problems": award_problems}

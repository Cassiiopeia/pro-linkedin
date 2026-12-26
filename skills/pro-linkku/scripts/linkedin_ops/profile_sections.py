"""Profile sections `profile read` opens, in one table; a new readable section is one row here"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ProfileSection:
    page: str  # last part of the section's own address (/in/<name>/details/<page>/)
    headings: tuple[str, ...]  # its title on the first screen (en, ko)
    check_name: str  # the section name of `profile check` and `next`
    is_scored_when_read: bool = True  # false: `profile check` does not treat an unread page as unknown


# 순서 = profile read 가 페이지를 여는 순서
TABLE = {section.page: section for section in (
    ProfileSection("experience", ("experience", "경력"), "experience"),
    ProfileSection("skills", ("skills", "보유 기술", "기술"), "skills"),
    ProfileSection("honors", ("honors & awards", "수상 경력", "수상"), "awards", is_scored_when_read=False),
    ProfileSection("projects", ("projects", "프로젝트"), "projects", is_scored_when_read=False),
    ProfileSection("featured", ("featured", "추천"), "featured"),
    ProfileSection("education", ("education", "학력"), "education"),
    ProfileSection("certifications", ("licenses & certifications", "자격증 및 수료증", "자격증"), "certs"),
)}

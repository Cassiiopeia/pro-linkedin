"""Writing direction: the user's own tone and rules, plus a check that flags a draft before it is shown"""
from __future__ import annotations

import re

from linkedin_ops import natural, paths, settings_table, store

# Phrases that read as machine-written or as advertising, in the two supported languages
STOCK_PHRASES = ["delve", "game-changer", "game changer", "unlock", "leverage", "seamless", "cutting-edge",
                 "revolutionize", "excited to announce", "thrilled to", "in today's fast-paced", "stay tuned",
                 "혁신적인", "획기적인", "게임 체인저", "놀라운", "압도적", "완벽한 솔루션", "다양한 기능을 제공",
                 "을 소개합니다", "주목해 주세요"]
AI_MENTION = r"(?i)\b(built|made|written|created)\s+(with|by)\s+(claude|ai|chatgpt|gpt|copilot)|(claude|AI|챗GPT)로 (만든|만들|작성)"


def voice() -> dict:
    config = store.read_json(paths.config_file(), {})
    merged = config.get("voice") or {}
    return {name: merged.get(name, [] if setting.is_list else "") for name, setting in settings_table.VOICE.items()}


def change_voice(key: str, value: str, is_removal: bool = False) -> dict:
    """tone and language are replaced; rules and banned are lists"""
    path = paths.config_file()
    config = store.read_json(path, {})
    section = config.setdefault("voice", {})
    setting = settings_table.VOICE.get(key)
    if setting and not setting.is_list:
        section[key] = "" if is_removal else value
    elif setting:
        current = [item for item in section.get(key, []) if item != value]
        section[key] = current if is_removal else [*current, value]
    else:
        *names, last_name = sorted(settings_table.VOICE, key=lambda name: settings_table.VOICE[name].words.order)
        raise store.SettingError(f"key must be {', '.join(names)} or {last_name}")
    store.save_config(config)
    return voice()


def check(text: str, banned: list[str] | None = None, said: str = "") -> list[dict]:
    banned = voice()["banned"] if banned is None else banned
    lines = [line for line in text.splitlines() if line.strip()]
    bullets = sum(bool(re.match(r"\s*([-•·▶✅✔]|\d+\.)\s", line)) for line in lines)
    flags = [("stock_phrase", word) for word in STOCK_PHRASES if word.lower() in text.lower()]
    flags += [("banned_by_user", word) for word in banned if word.lower() in text.lower()]
    if re.search(AI_MENTION, text):
        flags.append(("mentions_ai_tool", "keep only if the user asked for it"))
    if bullets >= 4 and bullets > len(lines) / 2:
        flags.append(("feature_list", "mostly bullet lines; tell what happened and why it mattered"))
    if len(re.findall("[\U0001F300-\U0001FAFF✀-➿]", text)) > 6:
        flags.append(("many_emoji", "more than six"))
    if len(re.findall(r"#\w+", text)) > 10:
        flags.append(("many_hashtags", "keep ten or fewer"))
    if len(text) > 2600:
        flags.append(("long", f"{len(text)} characters"))
    first = lines[0] if lines else ""
    if len(first) > 150:
        flags.append(("slow_hook", "the first line is cut at 'see more'"))
    flags += [(problem["check"], problem["detail"]) for problem in natural.check(text, said, "comment")]
    return [{"rule": rule, "found": found} for rule, found in flags]

"""A change the user is asked to approve: validated values, a frozen copy of the image and a confirmation code"""
from __future__ import annotations

import hashlib
import re
import secrets
import shutil
import time
from pathlib import Path

from linkedin_ops import picture_file, post_edit, recipes, store, video_file
from linkedin_ops.confirm_code import code_of

KEEP_DAYS = 30


class DraftError(ValueError):
    pass


def _folder() -> Path:
    folder = store.work_folder() / "drafts"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def _file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def confirm_code(draft: dict) -> str:
    """Changes whenever the action, a value, the target page or the image changes"""
    content = {key: draft[key] for key in ("id", "action", "values", "url", "image_hash")}
    if draft.get("image_hashes"):
        content["image_hashes"] = draft["image_hashes"]  # 그림마다의 내용과 순서
    return code_of(content)


def _check_value(name: str, spec: dict, value):
    kind = spec.get("type", "text")
    if isinstance(value, int) and kind in ("month", "year"):
        value = str(value)
    if value == "" and spec.get("is_clearable"):  # 원래 빈 칸이던 값으로 되돌릴 때
        return value
    if not isinstance(value, str) or not value.strip():
        raise DraftError(f"{name} must be non-empty text")
    value = value.replace("\r\n", "\n").strip()
    if kind == "choice" and value not in spec["choices"]:
        raise DraftError(f"{name} must be one of {', '.join(spec['choices'])}")
    if kind == "activity_id":
        found = re.search(r"activity[:-](\d+)", value) or re.fullmatch(r"(\d+)", value)
        if not found:
            raise DraftError(f"{name} must be the post's number or address (see `read posts`)")
        return found.group(1)
    if kind == "month" and not (value.isdigit() and 1 <= int(value) <= 12):
        raise DraftError(f"{name} must be 1-12")
    if kind == "year" and not (value.isdigit() and 1900 <= int(value) <= 2100):
        raise DraftError(f"{name} must be a four-digit year")
    if kind == "text" and not spec.get("is_multiline") and "\n" in value:
        raise DraftError(f"{name} must be one line")
    if spec.get("max") and len(value) > spec["max"]:
        raise DraftError(f"{name} is {len(value)} characters; the limit is {spec['max']}")
    return str(int(value)) if kind == "month" else value


def _picture(name: str, value) -> Path:
    path = Path(str(value)).expanduser()
    if not path.is_file():
        raise DraftError(f"{name}: no such file: {path.name}")
    return path


def _stored_picture(source: Path, name: str, action: str) -> tuple[Path, list[str]]:
    try:
        return picture_file.store_copy(source, _folder(), name, is_for_feed=action == "post")
    except picture_file.PictureError as error:
        raise DraftError(str(error)) from error


def _stored_video(source: Path, draft: dict) -> None:
    """동영상 사본, 길이와 크기, 첫 장면 > 초안 (image, image_hash: 첨부가 있는 글의 단계와 확인이 그대로 쓰는 값)"""
    copy, frame = _folder() / f"{draft['id']}{source.suffix.lower()}", _folder() / f"{draft['id']}-first-frame.jpg"
    try:
        draft["video"] = video_file.read_facts(source, frame)
    except video_file.VideoError as error:
        raise DraftError(str(error)) from error
    shutil.copyfile(source, copy)
    draft.update(image=str(copy), image_hash=_file_hash(copy), image_name=source.name, first_frame=str(frame))


def build(action: str, raw: dict) -> dict:
    recipe = recipes.load(action)
    params = recipe["params"]
    unknown = sorted(set(raw) - set(params))
    if unknown:
        raise DraftError(f"unknown field(s) {', '.join(unknown)}; fields: {', '.join(params)}")
    settings = store.settings()
    raw = {**{name: settings[spec["default_setting"]] for name, spec in params.items() if spec.get("default_setting")}, **raw}
    missing = [name for name, spec in params.items() if spec.get("is_required") and name not in raw]
    if missing:
        raise DraftError(f"missing field(s): {', '.join(missing)}")
    if recipe.get("needs_one_of") and not set(recipe["needs_one_of"]) & set(raw):
        raise DraftError(f"give at least one of: {', '.join(recipe['needs_one_of'])}")
    draft = {"id": secrets.token_hex(4), "action": action, "values": {}, "image_hash": None, "image": None,
             "status": "prepared", "created": time.time()}
    url = recipe["url"]
    image_source, video_source, several = None, None, []
    if len({"image", "images", "video"} & set(raw)) > 1:
        raise DraftError("give one of image, images or video")
    for name, value in raw.items():
        spec = params[name]
        kind = spec.get("type", "text")
        if kind == "file":
            image_source = _picture(name, value)
        elif kind == "video":
            video_source = _picture(name, value)
        elif kind == "files":
            if not isinstance(value, list) or not 1 <= len(value) <= spec["max_items"]:
                raise DraftError(f"{name} must be a list of 1 to {spec['max_items']} pictures, in order")
            several = [_picture(f"{name} {number}", item) for number, item in enumerate(value, 1)]
        elif kind == "post_url":
            url = recipes.post_path(str(value))
        elif kind == "form_id":
            if not str(value).isdigit():
                raise DraftError(f"{name} must be the number from the edit address (see `read`)")
            url = url.replace("{id}", str(value))
        else:
            draft["values"][name] = _check_value(name, spec, value)
    draft["url"] = url
    for name, by_value in recipe.get("limits", {}).items():
        for other, allowed in by_value.get(draft["values"].get(name), {}).items():
            if draft["values"].get(other) not in allowed:
                note = recipe.get("limit_notes", {}).get(name)
                raise DraftError(f"with {name} = {draft['values'][name]}, {other} must be one of {', '.join(allowed)}"
                                 + (f" ({note})" if note else ""))
    if image_source:
        copy, notes = _stored_picture(image_source, draft["id"], action)
        draft["picture_notes"] = [notes]
        draft["image"], draft["image_hash"] = str(copy), _file_hash(copy)
        draft["image_name"] = image_source.name
    if video_source:
        _stored_video(video_source, draft)
    if several:
        stored = [_stored_picture(source, f"{draft['id']}-{number}", action) for number, source in enumerate(several, 1)]
        copies, draft["picture_notes"] = [copy for copy, _ in stored], [notes for _, notes in stored]
        draft["images"], draft["image_names"] = [str(c) for c in copies], [s.name for s in several]
        draft["image_hashes"] = [_file_hash(c) for c in copies]
        # image, image_hash: 그림이 있는 글의 단계와 확인이 그대로 쓰는 값
        draft["image"], draft["image_hash"] = str(copies[0]), hashlib.sha256("".join(draft["image_hashes"]).encode()).hexdigest()
    save(draft)
    return draft


def preview(draft: dict) -> str:
    """Exactly what will be entered — the agent shows this to the user as is"""
    lines = [f"Action: {draft['action']}", f"Page: {recipes.base_url()}{draft['url']}"]
    values = draft["values"]
    if draft["action"] == "post-edit":
        lines.append("changes:\n" + post_edit.changes(values["before"], values["text"]))
        values = {"activity": values["activity"]}
    for name, value in values.items():
        lines.append(f"{name}:\n{value}" if "\n" in value else f"{name}: {value}")
    if draft.get("images"):
        lines += [f"picture {number}: {name} ({Path(file).stat().st_size // 1024} KB)"
                  for number, (name, file) in enumerate(zip(draft["image_names"], draft["images"]), 1)]
    elif draft.get("video"):
        lines.append(f"video: {video_file.describe(draft['image_name'], draft['video'])}")
    elif draft.get("image"):
        size = Path(draft["image"]).stat().st_size
        lines.append(f"image: {draft['image_name']} ({size // 1024} KB)")
    many = len(draft.get("picture_notes") or []) > 1
    for number, notes in enumerate(draft.get("picture_notes") or [], 1):
        lines += [f"note{f' (picture {number})' if many else ''}: {note}" for note in notes]
    return "\n".join(lines)


def save(draft: dict) -> None:
    store.write_json(_folder() / f"{draft['id']}.json", draft)


def load(draft_id: str) -> dict:
    if not draft_id.isalnum():
        raise DraftError("draft id is letters and digits")
    draft = store.read_json(_folder() / f"{draft_id}.json", None)
    if draft is None:
        raise DraftError(f"no draft {draft_id!r}; list them with `drafts`")
    files = list(zip(draft.get("images") or [], draft.get("image_hashes") or [])) or ([(draft["image"], draft["image_hash"])] if draft.get("image") else [])
    if any(not Path(file).is_file() or _file_hash(Path(file)) != digest for file, digest in files):
        raise DraftError("the stored image changed; run prepare again")
    return draft


def discard(draft_id: str) -> None:
    draft = load(draft_id)
    for file in draft.get("images") or ([draft["image"]] if draft.get("image") else []):
        Path(file).unlink(missing_ok=True)
    if draft.get("first_frame"):
        Path(draft["first_frame"]).unlink(missing_ok=True)
    (_folder() / f"{draft_id}.json").unlink(missing_ok=True)


def prune(now: float | None = None) -> None:
    now = time.time() if now is None else now
    for path in _folder().iterdir():
        if now - path.stat().st_mtime > KEEP_DAYS * 86400:
            path.unlink(missing_ok=True)


def summaries() -> list[dict]:
    rows = [store.read_json(path, {}) for path in sorted(_folder().glob("*.json"))]
    return [{"id": d["id"], "action": d["action"], "status": d["status"],
             "created": time.strftime("%Y-%m-%d %H:%M", time.localtime(d["created"]))} for d in rows if d]

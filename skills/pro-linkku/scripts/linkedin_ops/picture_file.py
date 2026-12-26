"""Picture for LinkedIn: check type, size and shape before the upload > convert or shrink a copy when needed > say what was done"""
from __future__ import annotations

import shutil
from pathlib import Path

from linkedin_ops import system


# 링크드인 도움말 a527229, a564109 (2026-12-24 확인)
UPLOAD_MAXIMUM_BYTES = 5 * 1024 * 1024
IMAGE_MAXIMUM_PIXELS = 36_000_000
GIF_MAXIMUM_PIXELS = 36_152_320
GIF_MAXIMUM_FRAMES = 500
RECOMMENDED_MINIMUM_SIZE = (552, 276)  # 너비, 높이
WIDEST_RATIO, TALLEST_RATIO = 3 / 1, 4 / 5  # 너비 / 높이, 벗어나면 가운데만 남고 잘림
SUFFIX_BY_FORMAT = {"JPEG": ".jpg", "PNG": ".png", "GIF": ".gif", "WEBP": ".webp"}  # PC 웹에서 그대로 올라가는 형식
MOVING_FORMATS = ("GIF", "WEBP")
EXIF_ORIENTATION = 0x0112  # 5 이상: 옆으로 누워 저장된 사진
HEIC_SUFFIXES = (".heic", ".heif")
SHRINK_STEPS = ((None, 92), (4096, 90), (2560, 88), (1920, 85), (1280, 80))  # 긴 변 픽셀, JPEG 품질


class PictureError(ValueError):
    pass


def _readable(source: Path, folder: Path) -> Path:
    """HEIC > JPEG without location or other camera data, upright; every other type is read as it is"""
    if source.suffix.lower() not in HEIC_SUFFIXES:
        return source
    from PIL import Image, ImageOps
    decoded, converted = folder / f"{source.stem}-decoded.jpg", folder / f"{source.stem}-from-heic.jpg"
    try:
        if not system.heic_to_jpeg(source, decoded):
            raise PictureError(f"{source.name}: LinkedIn on a computer does not take HEIC photos and this computer cannot "
                               "convert them; send the photo as JPG")
        with Image.open(decoded) as image:
            # 변환기가 무엇이든 같은 결과: 방향을 픽셀에 반영하고 촬영 정보(위치 포함)는 버림 (색 정보만 남김)
            upright = ImageOps.exif_transpose(image).convert("RGB")
            upright.info.clear()
            upright.save(converted, "JPEG", quality=95, icc_profile=image.info.get("icc_profile"))
    except OSError as error:
        raise PictureError(f"{source.name}: the HEIC photo could not be converted; send it as JPG") from error
    finally:
        decoded.unlink(missing_ok=True)
    return converted


def _shrunk(image, target: Path) -> None:
    """Best quality that fits the size limit, transparent parts on white"""
    from PIL import Image, ImageOps
    image = ImageOps.exif_transpose(image).convert("RGBA")
    flat = Image.new("RGB", image.size, "white")
    flat.paste(image, mask=image.getchannel("A"))
    for longest_side, quality in SHRINK_STEPS:
        copy = flat.copy()
        if longest_side:
            copy.thumbnail((longest_side, longest_side))
        if copy.width * copy.height > IMAGE_MAXIMUM_PIXELS:
            continue
        copy.save(target, "JPEG", quality=quality)
        if target.stat().st_size <= UPLOAD_MAXIMUM_BYTES:
            return
    raise PictureError(f"{target.name}: still larger than 5 MB after shrinking")


def _shape_notes(size: tuple[int, int]) -> list[str]:
    width, height = size
    notes = []
    if not TALLEST_RATIO <= width / height <= WIDEST_RATIO:
        notes.append("LinkedIn shows only the middle of this shape in the feed (allowed: 3:1 wide to 4:5 tall)")
    if width < RECOMMENDED_MINIMUM_SIZE[0] or height < RECOMMENDED_MINIMUM_SIZE[1]:
        notes.append("small picture, may look blurry (LinkedIn asks for 552x276 or more)")
    return notes


def store_copy(source: Path, folder: Path, name: str, is_for_feed: bool) -> tuple[Path, list[str]]:
    """Original > copy that LinkedIn takes, plus notes for the preview; a picture that already fits is copied byte for byte"""
    from PIL import Image, UnidentifiedImageError
    readable = _readable(source, folder)
    try:
        with Image.open(readable) as image:
            # 휴대폰 JPG(MPO)도 장면이 여럿이라 움직이는 형식만 셈, 크기는 화면에 보이는 방향으로
            frames = getattr(image, "n_frames", 1) if image.format in MOVING_FORMATS else 1
            is_on_its_side = image.getexif().get(EXIF_ORIENTATION, 1) >= 5
            size, pixels = image.size[::-1] if is_on_its_side else image.size, image.width * image.height
            bytes_before = source.stat().st_size
            is_moving = frames > 1
            if is_moving and (pixels > GIF_MAXIMUM_PIXELS or frames > GIF_MAXIMUM_FRAMES or readable.stat().st_size > UPLOAD_MAXIMUM_BYTES):
                raise PictureError(f"{source.name}: moving picture over LinkedIn's limit (5 MB, {GIF_MAXIMUM_FRAMES} frames); "
                                   "make it shorter or smaller, or use one still picture")
            is_accepted = image.format in SUFFIX_BY_FORMAT and pixels <= IMAGE_MAXIMUM_PIXELS and readable.stat().st_size <= UPLOAD_MAXIMUM_BYTES
            notes = []
            if is_accepted:
                target = folder / f"{name}{SUFFIX_BY_FORMAT[image.format]}"
                shutil.copyfile(readable, target)
            else:
                target = folder / f"{name}.jpg"
                _shrunk(image, target)
            if not is_accepted or readable != source:
                with Image.open(target) as stored:
                    size = stored.size
                notes.append(f"converted for LinkedIn: {source.suffix.lstrip('.').upper()} {bytes_before // 1024} KB > "
                             f"JPG {target.stat().st_size // 1024} KB, {size[0]}x{size[1]}")
            return target, notes + (_shape_notes(size) if is_for_feed else [])
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError) as error:
        raise PictureError(f"{source.name} cannot be read as a picture; use JPG, PNG, GIF, WEBP or HEIC (video is not supported yet)") from error
    finally:
        if readable != source:
            readable.unlink(missing_ok=True)

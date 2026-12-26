"""What differs between operating systems, in one place: HTTPS certificates, HEIC photos and the extra packages.
Every package here is pinned with the hashes of its files on the package index"""
from __future__ import annotations

import shutil
import subprocess
import sys
from importlib.util import find_spec
from pathlib import Path

CONVERT_TIMEOUT_SECONDS = 60  # HEIC 변환 상한
IS_WINDOWS = sys.platform == "win32"

# truststore 0.10.5 (MIT): 윈도우가 아직 받아 두지 않은 루트 인증서도 운영체제 검증으로 확인
CERTIFICATE_REQUIREMENT = ("truststore==0.10.5", ("9aaaedaefaf06d8b206278cf8b5012bc897f485a874503501e12d776df78951c",))
# pillow-heif 1.9.0 (BSD-3, 함께 든 x265 때문에 설치 파일은 GPLv2): cp311~cp315 의 win_amd64, win_arm64
HEIC_REQUIREMENT = ("pillow-heif==1.9.0", (
    "af12d3ac1f22c57878ad1f12283f4319b9d961a444fd896bdf23be2fa4bbb33a", "8800395233d23d23819d4b4464ae548ff24cc5860b3b1aababb9af690e3b4d24",
    "a5386db4c006163f8b8b1196de9ff0ee7665745cd2c4e195ae23b5b003513f5d", "35261801da03db744220cbd0999cc7b39de6d526b77b1ec573963cbfdecd3dc0",
    "82ac7e36788841a933b63ce5621d6cb20631b3e6d82df8a7f934f5271f3a1610", "0b8325f97fefcf78af7557e3a127382e8f68d931562e5aa005a8037804fb81f0",
    "d662256ccc7648909d6240b7b399c9f3e64cb44bc717045cbd39114577299e36", "3b6b128085bd9a660957ace9e3990d13a3454628a84414d5929941ff9ba9147f",
    "1caba2d6530d604ba11f4b2f39940048ee2bfc0f0375330790d13c2e289024ae", "eb01bd5ed8dd2e793ac20ca7a9e0cca58e99060855f7653e682391e68e0abe5d"))
HEIC_PILLOW = "Pillow>=13"  # 위 버전이 요구하는 Pillow
HEIC_MINIMUM_PYTHON = (3, 11)
HEIC_SIZE = "4 to 7 MB to download, about 29 MB installed"


class HeicSupportMissing(Exception):
    """This computer can convert HEIC photos after one more install, which needs the person's yes"""


def use_system_certificates() -> None:
    """HTTPS 확인을 운영체제에 맡김 (확인을 끄지 않음). 윈도우 밖과 설치 전에는 파이썬 기본 확인"""
    if not IS_WINDOWS:
        return
    try:
        import truststore
    except ImportError:
        return
    truststore.inject_into_ssl()


def base_extras() -> list[tuple[str, tuple[str, ...]]]:
    """Packages `setup` adds on this system, beyond the ones every system gets"""
    return [CERTIFICATE_REQUIREMENT] if IS_WINDOWS and sys.version_info >= (3, 10) else []


def base_extra_modules() -> list[str]:
    return ["truststore"] if base_extras() else []


def can_install_heic() -> bool:
    return IS_WINDOWS and sys.version_info >= HEIC_MINIMUM_PYTHON


def has_heic_module() -> bool:
    return find_spec("pillow_heif") is not None


def heic_to_jpeg(source: Path, target: Path) -> bool:
    """macOS converter, else pillow-heif. False when this computer has no way; raises when one install is missing"""
    if shutil.which("sips"):
        done = subprocess.run(["sips", "-s", "format", "jpeg", str(source), "--out", str(target)],
                              capture_output=True, timeout=CONVERT_TIMEOUT_SECONDS)
        if done.returncode or not target.is_file():
            raise OSError("sips could not convert the file")
        return True
    if not can_install_heic():
        return False
    if not has_heic_module():
        raise HeicSupportMissing(source.name)
    from PIL import Image
    from pillow_heif import register_heif_opener
    register_heif_opener()
    with Image.open(source) as image:
        image.convert("RGB").save(target, "JPEG", quality=95, exif=image.getexif(), icc_profile=image.info.get("icc_profile"))
    return True

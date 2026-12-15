"""Test helper: a small solid PNG made with the standard library"""
import struct
import zlib
from pathlib import Path


def write_plain_png(path: Path, width: int = 64, height: int = 40, rgb=(30, 40, 90)) -> None:
    """Small solid PNG made with the standard library (stands in for a screenshot or a ground picture)"""
    rows = b"".join(b"\x00" + bytes(rgb) * width for _ in range(height))

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))

#!/usr/bin/env python3
"""Генерация простой иконки приложения (PNG + ICO)."""
from __future__ import annotations

import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent / "assets"
OUT.mkdir(parents=True, exist_ok=True)

SIZE = 256
BG = (139, 122, 58)  # золотой фон темы
FG = (255, 255, 255)


def _make_png() -> bytes:
    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    raw = bytearray()
    cx, cy = SIZE // 2, SIZE // 2
    r = SIZE // 3
    for y in range(SIZE):
        raw.append(0)
        for x in range(SIZE):
            dx, dy = x - cx, y - cy
            if dx * dx + dy * dy <= r * r:
                raw.extend(FG)
            else:
                raw.extend(BG)

    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 6, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + chunk(b"IEND", b"")
    )


def _make_ico(png_bytes: bytes) -> bytes:
    # Минимальный ICO с одним PNG-кадром 256x256
    header = struct.pack("<HHH", 0, 1, 1)
    entry = struct.pack(
        "<BBBBHHII",
        0,
        0,
        0,
        0,
        1,
        32,
        len(png_bytes),
        6 + 16,
    )
    return header + entry + png_bytes


def main() -> None:
    png = _make_png()
    (OUT / "app.png").write_bytes(png)
    (OUT / "app.ico").write_bytes(_make_ico(png))
    print(f"Создано: {OUT / 'app.png'}")
    print(f"Создано: {OUT / 'app.ico'}")


if __name__ == "__main__":
    main()

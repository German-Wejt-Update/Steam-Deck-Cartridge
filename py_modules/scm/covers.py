"""0.4.0 вкладка «Обложки» (решение владельца 13.12.2026, CORE_LOGIC §7 «Ручная обложка»).

Картинка пользователя: PNG, JPG, WebP (и анимированные WebP, APNG), до 50 МБ; видео (webm) — нет.
Размер и анимация — по заголовку файла, без внешних библиотек и без распаковки картинки.
"""
import os
import struct

MAX_USER_ART = 50 * 1024 * 1024
KINDS = ("grid_p", "grid", "hero", "logo")                         # вертикальная, горизонтальная, фон, логотип
WANT = {"grid_p": (600, 900), "grid": (920, 430), "hero": (3840, 1240), "logo": (1280, 720)}
ASPECT_TOLERANCE = 0.15                                            # «сильно не совпадают» — больше 15 %


def _png(head):
    if head[:8] != b"\x89PNG\r\n\x1a\n" or head[12:16] != b"IHDR":
        return None
    w, h = struct.unpack(">II", head[16:24])
    anim = False
    pos = 8
    while pos + 8 <= len(head):                                    # acTL — до первого IDAT
        ln, typ = struct.unpack(">I4s", head[pos:pos + 8])
        if typ == b"acTL":
            anim = True
            break
        if typ == b"IDAT":
            break
        pos += 12 + ln
    return {"type": "png", "w": w, "h": h, "anim": anim}


def _jpg(head):
    if head[:2] != b"\xff\xd8":
        return None
    pos = 2
    while pos + 9 < len(head):
        if head[pos] != 0xFF:
            pos += 1
            continue
        marker = head[pos + 1]
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            pos += 2
            continue
        ln = struct.unpack(">H", head[pos + 2:pos + 4])[0]
        if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
            h, w = struct.unpack(">HH", head[pos + 5:pos + 9])
            return {"type": "jpg", "w": w, "h": h, "anim": False}
        pos += 2 + ln
    return {"type": "jpg", "w": 0, "h": 0, "anim": False}


def _webp(head):
    if head[:4] != b"RIFF" or head[8:12] != b"WEBP":
        return None
    chunk = head[12:16]
    if chunk == b"VP8X":
        flags = head[20]
        w = 1 + int.from_bytes(head[24:27], "little")
        h = 1 + int.from_bytes(head[27:30], "little")
        return {"type": "webp", "w": w, "h": h, "anim": bool(flags & 0x02)}
    if chunk == b"VP8 ":
        w, h = struct.unpack("<HH", head[26:30])
        return {"type": "webp", "w": w & 0x3FFF, "h": h & 0x3FFF, "anim": False}
    if chunk == b"VP8L":
        b = head[21:25]
        bits = int.from_bytes(b, "little")
        return {"type": "webp", "w": (bits & 0x3FFF) + 1, "h": ((bits >> 14) & 0x3FFF) + 1, "anim": False}
    return {"type": "webp", "w": 0, "h": 0, "anim": False}


def probe(path):
    """→ {type, w, h, anim, size} или ValueError: notimage / big:<МБ> / notfile."""
    if os.path.islink(path) or not os.path.isfile(path):
        raise ValueError("notfile")
    size = os.path.getsize(path)
    if size > MAX_USER_ART:
        raise ValueError("big:%d" % ((size + 1024 * 1024 - 1) // (1024 * 1024)))
    with open(path, "rb") as f:
        head = f.read(256 * 1024)
    info = _png(head) or _jpg(head) or _webp(head)
    if not info:
        raise ValueError("notimage")
    info["size"] = size
    return info


def aspect_off(kind, w, h):
    """Пропорции сильно не те → (рекомендуемые W, H), иначе None. Неизвестный размер — не спрашиваем."""
    W, H = WANT[kind]
    if not w or not h:
        return None
    r, R = w / h, W / H
    return (W, H) if abs(r - R) / R > ASPECT_TOLERANCE else None


def ext_of(info):
    return {"png": "png", "jpg": "jpg", "webp": "webp"}[info["type"]]

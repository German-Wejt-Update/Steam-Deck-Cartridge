"""Этап 4: shortcuts.vdf → AppID. ТОЛЬКО чтение.

Формат (проверено на Деке 28.11.2026): двоичный VDF, ключи в нижнем регистре
appid(int32, отрицательный) · appname · exe (в кавычках) · StartDir · LaunchOptions · IsHidden · tags.
SRM кладёт путь к ROM в LaunchOptions, в exe — эмулятор. AppID вычислять НЕЛЬЗЯ (формула SRM совпала 12/28) — только читать.
"""
import re
import struct

MAX_FILE = 16 * 1024 * 1024
MAX_DEPTH = 8
# Двоичный VDF Valve: 0x02 int32, 0x03 float32, 0x04 pointer(int32), 0x06 color(int32), 0x07 uint64, 0x0A int64.
_FIXED = {0x02: "<i", 0x03: "<f", 0x04: "<i", 0x06: "<i", 0x07: "<Q", 0x0A: "<q"}


class VdfError(ValueError):
    pass


def parse_binary_vdf(data: bytes) -> dict:
    if len(data) > MAX_FILE:
        raise VdfError("file too large")

    def node(i, depth):
        if depth > MAX_DEPTH:
            raise VdfError("too deep")
        out = {}
        while i < len(data):
            t = data[i]
            i += 1
            if t == 0x08:
                return out, i
            j = data.find(b"\x00", i)
            if j < 0:
                raise VdfError("unterminated key")
            key = data[i:j].decode("utf-8", "replace")
            i = j + 1
            if t == 0x00:
                out[key], i = node(i, depth + 1)
            elif t == 0x01:
                j = data.find(b"\x00", i)
                if j < 0:
                    raise VdfError("unterminated string")
                out[key] = data[i:j].decode("utf-8", "replace")
                i = j + 1
            elif t in _FIXED:
                fmt = _FIXED[t]
                n = struct.calcsize(fmt)
                if i + n > len(data):
                    raise VdfError("truncated value")
                out[key] = struct.unpack(fmt, data[i:i + n])[0]
                i += n
            elif t == 0x05:                                   # строка UTF-16LE до двойного нуля
                j = i
                while j + 1 < len(data) and data[j:j + 2] != b"\x00\x00":
                    j += 2
                if j + 1 >= len(data):
                    raise VdfError("unterminated wide string")
                out[key] = data[i:j].decode("utf-16-le", "replace")
                i = j + 2
            else:
                raise VdfError("unknown type %d" % t)         # длина неизвестна — пропустить нельзя
        return out, i

    root, _ = node(0, 0)
    return root


def normalize_appid(v) -> int:
    """Раздел 31: AppID ярлыка — беззнаковое 32-битное (как в интерфейсе Steam)."""
    if isinstance(v, bool):
        raise ValueError("bad appid")
    n = int(v)
    if not -2**31 <= n < 2**32:
        raise ValueError("appid out of range")
    return n & 0xFFFFFFFF


_QUOTED = re.compile(r'"([^"]+)"|\'([^\']+)\'')


def _candidates(text: str):
    for m in _QUOTED.finditer(text or ""):
        yield m.group(1) or m.group(2)
    for tok in (text or "").split():                       # путь без кавычек (без пробелов)
        yield tok.strip("\"'")


def field(sc: dict, name: str, default=""):
    """Сборка 1: поле ярлыка без учёта регистра имени. Живой Дек 02.12: у одного аккаунта Steam пишет appname/exe,
    у другого — AppName/Exe (плагин читал только appname → имя пустое у второго аккаунта)."""
    if name in sc:
        return sc[name]
    low = name.lower()
    for k, v in sc.items():
        if isinstance(k, str) and k.lower() == low:
            return v
    return default


def rom_path(sc: dict, roots=("/run/media/",)) -> str:
    """Путь ROM: сначала из LaunchOptions, иначе из exe; в кавычках и без. Только пути внутри roots."""
    for name in ("LaunchOptions", "exe"):
        for c in _candidates(field(sc, name, "")):
            if any(c.startswith(r) for r in roots):
                return c
    return ""


def read_shortcuts(path: str, roots=("/run/media/",), alias=None) -> list:
    """[{appid, name, exe, launch_options, rom, rom_raw}] — appid уже нормализован.
    Сборка 1: alias(rom) → путь на карте (исправленная копия .cue в папке данных → её оригинал на карте);
    rom_raw — путь как записан в ярлыке."""
    with open(path, "rb") as f:
        root = parse_binary_vdf(f.read())
    items = root.get("shortcuts", root)
    out = []
    for sc in items.values() if isinstance(items, dict) else []:
        if not isinstance(sc, dict) or field(sc, "appid", None) is None:
            continue
        try:
            aid = normalize_appid(field(sc, "appid"))
        except (ValueError, TypeError):
            continue
        raw = rom_path(sc, roots)
        out.append({"appid": aid, "name": field(sc, "appname"), "exe": field(sc, "exe"),
                    "launch_options": field(sc, "LaunchOptions"), "start_dir": field(sc, "StartDir"),
                    "rom": alias(raw) if alias and raw else raw, "rom_raw": raw})
    return out

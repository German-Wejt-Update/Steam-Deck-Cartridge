"""Сборка 1 (02.12.2026), п. 1: регистр имён в .cue — ЗАПАСНОЙ вариант.

Случай с Дека: SLUS_007.07.cue пишет FILE "SLUS_007.07.bin", а на карте (ext4, регистр важен) лежит SLUS_007.07.BIN
→ DuckStation: errno 2 (ENOENT). Правило:
  - все файлы из .cue находятся КАК ЕСТЬ → ярлык ведёт на оригинал на карте, ничего не создаётся;
  - какие-то файлы находятся ТОЛЬКО без учёта регистра → исправленная копия .cue в папке данных плагина
    <data_dir>/cue/<uuid карты>/<путь на карте>, в ней FILE — полные пути к настоящим файлам на карте;
  - какой-то файл не найден совсем → оригинал (честно: эмулятор скажет, чего нет; угадывать не будем).
Карта не меняется никогда. Копия переписывается только если содержимое изменилось (путь монтирования другой)."""
import os
import re

CUE_SUBDIR = "cue"
MAX_CUE = 64 * 1024
_FILE = re.compile(r'^(\s*FILE\s+)(?:"([^"]*)"|(\S+))(.*)$', re.I)
UNSAFE = set('"\n\r\x00')


def copy_root(data_dir: str) -> str:
    return os.path.join(data_dir, CUE_SUBDIR)


def copy_path(data_dir: str, uuid: str, rel: str) -> str:
    return os.path.join(copy_root(data_dir), uuid, rel)


def _find_ci(base: str, name: str):
    """Файл name относительно base: (путь как есть, точное совпадение?) или (None, False)."""
    exact = os.path.join(base, name)
    if os.path.isfile(exact):
        return exact, True
    cur = base
    for part in name.replace("\\", "/").split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            return None, False
        try:
            hits = [e for e in os.listdir(cur) if e.lower() == part.lower()]
        except OSError:
            return None, False
        if len(hits) != 1:                              # нет или неоднозначно (bin и BIN рядом) — не угадываем
            return None, False
        cur = os.path.join(cur, hits[0])
    return (cur, False) if os.path.isfile(cur) else (None, False)


def fixed_text(cue_abs: str):
    """Текст исправленной копии или None (копия не нужна / не поможет). Только чтение карты."""
    try:
        if os.path.getsize(cue_abs) > MAX_CUE:
            return None
        with open(cue_abs, "rb") as f:
            raw = f.read()
    except OSError:
        return None
    text = raw.decode("utf-8", "replace")
    base = os.path.dirname(cue_abs)
    out, need = [], False
    for line in text.splitlines(keepends=True):
        body = line.rstrip("\r\n")
        m = _FILE.match(body)
        if not m:
            out.append(line)
            continue
        name = m.group(2) if m.group(2) is not None else m.group(3)
        path, exact = _find_ci(base, name)
        if path is None:
            return None                                 # файла нет совсем — копия не поможет
        if exact:
            out.append(line)
            continue
        if UNSAFE & set(path):
            return None
        need = True
        out.append('%s"%s"%s%s' % (m.group(1), path, m.group(4), line[len(body):]))
    return "".join(out) if need else None


def effective_rom(data_dir: str, uuid: str, mount: str, rel: str, write: bool = True) -> str:
    """Путь, который пойдёт в ярлык: оригинал на карте или исправленная копия (создаётся/обновляется здесь)."""
    orig = os.path.join(mount, rel)
    if not rel.lower().endswith(".cue") or not data_dir or not _safe(rel) or not _safe(uuid) or "/" in uuid:
        return orig
    txt = fixed_text(orig)
    if txt is None:
        return orig
    dst = copy_path(data_dir, uuid, rel)
    if write:
        _write_if_changed(dst, txt)
    return dst if os.path.isfile(dst) else orig


def _safe(rel: str) -> bool:
    """Относительный путь без выхода наружу (копия пишется ТОЛЬКО внутри <data_dir>/cue/)."""
    if not rel or rel.startswith("/") or "\x00" in rel:
        return False
    return ".." not in os.path.normpath(rel).split("/")


def _write_if_changed(dst: str, txt: str):
    data = txt.encode("utf-8")
    try:
        with open(dst, "rb") as f:
            if f.read() == data:
                return
    except OSError:
        pass
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    tmp = dst + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, dst)


def card_path(rom: str, data_dir: str, mount_of) -> str:
    """Путь из ярлыка → путь на карте. Копия <data_dir>/cue/<uuid>/<rel> → <точка монтирования>/<rel>
    (mount_of(uuid): смонтирована — где сейчас, иначе последняя известная). Остальное — как есть."""
    root = copy_root(data_dir).rstrip("/") + "/" if data_dir else None
    if not rom or not root or not rom.startswith(root):
        return rom
    parts = os.path.normpath(rom)[len(root):].split("/", 1)
    if len(parts) != 2 or ".." in parts[1].split("/"):
        return ""
    m = mount_of(parts[0])
    return os.path.join(m, parts[1]) if m else ""


def refresh(data_dir: str, cards: list):
    """После каждой сверки: копии для СМОНТИРОВАННЫХ карт пересобираются, если изменился путь монтирования.
    Только свои файлы в папке данных; карту не трогаем. Лишние копии не удаляются (их немного, удаление — нет)."""
    root = copy_root(data_dir)
    for c in cards:
        d = os.path.join(root, c["uuid"])
        if not os.path.isdir(d):
            continue
        for dp, _dn, fn in os.walk(d):
            for n in fn:
                if not n.lower().endswith(".cue"):
                    continue
                rel = os.path.relpath(os.path.join(dp, n), d)
                txt = fixed_text(os.path.join(c["mount"], rel))
                if txt is not None:
                    _write_if_changed(os.path.join(dp, n), txt)

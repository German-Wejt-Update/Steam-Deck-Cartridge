"""0.3.24 «Менеджер игр» (решение пользователя 08.12.2026): какие файлы принадлежат игре на накопителе. Только чтение.

Игра — то, что нашёл сканер игр (folders.scan): только Emulation/roms и Proton/PC/Games.
  - ПК-игра — вся папка Proton/PC/Games/<Игра>/ и её обложки Proton/PC/Covers/<Игра>/ (если есть);
  - PS3 — папка игры Emulation/roms/ps3/<Игра>/;
  - игра эмулятора в своей подпапке, где ровно одна игра, — вся подпапка;
  - иначе — сам файл, файлы диска с тем же именем (.cue/.bin/.img/.ecm…) и файлы, перечисленные в .cue/.gdi/.m3u,
    только из той же папки.
Что-то неоднозначно (ссылка, файл нужен другой игре, перечисленный файл вне папки или его нет) — игра недоступна,
с причиной (код ошибки). Ссылки не открываются.
"""
import os
import re

from . import folders
from . import manifest as mf

DISC_EXTS = {".cue", ".bin", ".img", ".iso", ".ecm", ".sub", ".ccd", ".mds", ".mdf", ".gdi", ".raw", ".m3u", ".chd",
             ".cdi", ".pbp"}
LIST_EXTS = (".cue", ".gdi", ".m3u")
MAX_FILES = 20000


class Unclear(Exception):
    """Нельзя однозначно сказать, какие файлы — этой игры."""


def _abs(mount, rel):
    return os.path.join(mount, rel)


def _check_no_links(mount, rel):
    p = mount
    for part in rel.split("/"):
        p = os.path.join(p, part)
        if os.path.islink(p):
            raise Unclear("link")


def _walk(mount, top):
    """Все файлы папки top (относительно накопителя). Ссылка внутри → Unclear."""
    out = []
    for d, dirs, files in os.walk(_abs(mount, top)):
        for n in dirs + files:
            if os.path.islink(os.path.join(d, n)):
                raise Unclear("link")
        for n in files:
            out.append(os.path.relpath(os.path.join(d, n), mount).replace(os.sep, "/"))
            if len(out) > MAX_FILES:
                raise Unclear("too_many")
    return out


def _listed(path):
    """Имена файлов, перечисленных в .cue/.gdi/.m3u (как записаны)."""
    try:
        with open(path, "rb") as f:
            text = f.read(256 * 1024).decode("utf-8", "replace")
    except OSError:
        raise Unclear("read")
    ext = os.path.splitext(path)[1].lower()
    names = []
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if ext == ".cue":
            m = re.match(r'(?i)FILE\s+(?:"([^"]+)"|(\S+))', s)
            if m:
                names.append(m.group(1) or m.group(2))
        elif ext == ".gdi":
            parts = re.findall(r'"[^"]*"|\S+', s)
            if len(parts) >= 5:
                names.append(parts[4].strip('"'))
        else:
            names.append(s)
    return names


def _file_set(mount, rel):
    d = os.path.dirname(rel)
    stem = os.path.splitext(os.path.basename(rel))[0].lower()
    try:
        here = {n: n for n in os.listdir(_abs(mount, d))}
    except OSError:
        raise Unclear("read")
    lower = {n.lower(): n for n in here}
    files = {rel}
    for n in here:
        if os.path.splitext(n)[0].lower() == stem and os.path.splitext(n)[1].lower() in DISC_EXTS:
            files.add(d + "/" + n)
    todo = [f for f in files if f.lower().endswith(LIST_EXTS)]
    seen = set()
    while todo:
        f = todo.pop()
        if f in seen:
            continue
        seen.add(f)
        for name in _listed(_abs(mount, f)):
            if "/" in name or "\\" in name or name in (".", ".."):
                raise Unclear("outside")
            real = lower.get(name.lower())
            if real is None:
                raise Unclear("missing")
            r = d + "/" + real
            files.add(r)
            if r.lower().endswith(LIST_EXTS):
                todo.append(r)
    for f in files:
        full = _abs(mount, f)
        if os.path.islink(full) or not os.path.isfile(full):
            raise Unclear("link")
    return sorted(files)


def unit(mount, rel, games):
    """→ {"tops": [пути целиком: папки или файлы], "files": [все файлы], "dirs": [папки из tops], "size": байт}.
    games — список игр накопителя (folders.scan). Неоднозначно → Unclear(код)."""
    rel = mf.safe_rel(rel)
    if not rel or not os.path.isfile(_abs(mount, rel)) or not mf._inside(mount, _abs(mount, rel)):
        raise Unclear("missing")
    _check_no_links(mount, rel)
    parts = rel.split("/")
    others = {g["rom"] for g in games if g["rom"] != rel}
    if folders.is_pc(rel):
        top = "/".join(parts[:4])
        tops = [top]
        cov = folders.PC_COVERS + "/" + parts[3]
        if os.path.lexists(_abs(mount, cov)):
            _check_no_links(mount, cov)
            if os.path.isdir(_abs(mount, cov)):
                tops.append(cov)
    elif rel.startswith(folders.ROMS + "/") and len(parts) >= 5 and (
            parts[2] == "ps3" or sum(1 for o in others if o.startswith("/".join(parts[:4]) + "/")) == 0):
        tops = ["/".join(parts[:4])]                         # своя подпапка (или папка PS3), где одна эта игра
    elif rel.startswith(folders.ROMS + "/"):
        tops = _file_set(mount, rel)
    else:
        raise Unclear("where")
    files, dirs = [], []
    for t in tops:
        if os.path.isdir(_abs(mount, t)):
            dirs.append(t)
            files += _walk(mount, t)
        else:
            files.append(t)
    if set(files) & others:
        raise Unclear("shared")
    size = 0
    for f in files:
        size += os.lstat(_abs(mount, f)).st_size
    return {"tops": tops, "files": sorted(files), "dirs": dirs, "size": size}

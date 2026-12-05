"""Шаг 5 (0.3.0): распознавание игр по папкам EmuDeck <карта>/Emulation/roms/<система>/ — без манифеста и без SRM.

Только чтение. Карта может быть чужой → недоверенные данные:
- папка системы → система только по белому списку (emulators.ROM_DIRS), расширение — по emulators.EXTS;
  неизвестная папка или расширение → пропуск;
- ссылки (файлы и папки) не открываются; путь ROM проходит manifest.safe_rel (без «..», кавычек, $ и т. п.);
- лимиты: глубина, число просмотренных записей, число игр, время.
Название — из имени файла без расширения и меток вида (USA), [v1.2]. PS3 — папка игры с PS3_GAME/USRDIR/EBOOT.BIN.
"""
import os
import re
import time

from . import emulators as em
from . import manifest as mf

ROMS = "Emulation/roms"
MAX_DEPTH = 3                  # внутри папки системы: <Игра>/<диск>.cue — ок; глубже — не ищем (кроме PS3)
MAX_ENTRIES = 20000            # всего просмотренных записей каталога
MAX_GAMES = mf.MAX_GAMES
MAX_SECONDS = 3.0
SKIP_DIRS = {"media", "images", "videos", "manuals", "downloaded_media", "screenshots", "covers", "bios",
             "saves", "states", "homebrew", "updates", "update", "dlc"}
SKIP_WORDS = re.compile(r"[\[(](dlc|upd|update)[\])]|\[v[1-9]\d*\]", re.I)    # обновления/DLC Switch — не игры
_TAGS = re.compile(r"\s*[\[(][^\])]*[\])]")
_MULTI_EXT = (".nkit.iso", ".nkit.gcz", ".bin.ecm")


def clean_name(filename: str) -> str:
    """«Game Name (USA) (Disc 1) [v1.2].iso» → «Game Name»."""
    n = filename
    low = n.lower()
    for ext in _MULTI_EXT:
        if low.endswith(ext):
            n = n[:-len(ext)]
            break
    else:
        n = os.path.splitext(n)[0]
    if n.lower().endswith(".ps3"):
        n = n[:-4]
    c = re.sub(r"\s+", " ", _TAGS.sub("", n).replace("_", " ")).strip(" .-")
    return (c or n.strip())[:mf.MAX_NAME]


def _ext_ok(name, exts):
    low = name.lower()
    return any(low.endswith(e) for e in exts)


def _stem(name):
    low = name.lower()
    for ext in _MULTI_EXT:
        if low.endswith(ext):
            return low[:-len(ext)]
    return os.path.splitext(low)[0]


# Файлы образа диска одной игры: Game.cue + Game.bin + Game.bin.ecm (+ .m3u/.gdi/.ccd/.img/.chd/.iso) — одна игра.
DISC_EXTS = {".cue", ".m3u", ".gdi", ".ccd", ".bin", ".img", ".iso", ".chd", ".mds", ".mdf", ".sub", ".pbp"}


def game_key(rel: str) -> str:
    """Ключ ИГРЫ (не файла) для ROM относительно карты: файлы образа диска с одним именем в одной папке → один
    ключ (папка/имя без расширения, без учёта регистра; «.ecm» снимается). Остальное (nsp, xci, EBOOT.BIN PS3…) —
    сам путь. Нужен, чтобы .cue и .bin.ecm одной игры не стали двумя ярлыками."""
    rel = str(rel or "")
    d, n = os.path.split(rel)
    low = n.lower()
    base = low[:-4] if low.endswith(".ecm") else low
    stem, ext = os.path.splitext(base)
    if ext in DISC_EXTS and stem:
        return "disc:" + d.lower() + "/" + stem
    return rel


def _m3u_items(path):
    """Имена файлов, перечисленных в .m3u (≤ 64 КБ): они — диски одной игры и отдельно не добавляются."""
    try:
        with open(path, "rb") as f:
            data = f.read(64 * 1024)
    except OSError:
        return set()
    return {os.path.basename(x.strip()).lower() for x in data.decode("utf-8", "replace").splitlines()
            if x.strip() and not x.startswith("#")}


class _Budget:
    def __init__(self, clock):
        self.clock, self.start, self.entries, self.cut = clock, clock(), 0, False

    def tick(self):
        self.entries += 1
        if self.entries > MAX_ENTRIES or self.clock() - self.start > MAX_SECONDS:
            self.cut = True
        return not self.cut


def _listdir(path, budget):
    """[(name, is_dir, is_file)] без перехода по ссылкам."""
    out = []
    try:
        with os.scandir(path) as it:
            for e in it:
                if not budget.tick():
                    break
                if e.name.startswith(".") or e.is_symlink():
                    continue
                out.append((e.name, e.is_dir(follow_symlinks=False), e.is_file(follow_symlinks=False)))
    except OSError:
        pass
    return sorted(out)


def _ps3_games(sysdir, mount, budget):
    """<ps3>/<Игра>[.ps3]/PS3_GAME/USRDIR/EBOOT.BIN (как парсер EmuDeck для RPCS3)."""
    out = []
    for name, is_dir, _ in _listdir(sysdir, budget):
        if not is_dir:
            continue
        for sub in ("PS3_GAME/USRDIR/EBOOT.BIN", "PS3_GAME/USRDIR/eboot.bin"):
            p = os.path.join(sysdir, name, sub)
            if not budget.tick():
                return out
            if os.path.isfile(p) and not any(os.path.islink(os.path.join(sysdir, name, *sub.split("/")[:i]))
                                             for i in range(0, 4)):
                out.append((clean_name(name), p))
                break
    return out


def _files(sysdir, exts, budget, depth=0):
    """Файлы ROM в папке системы (рекурсивно до MAX_DEPTH), без дублей дисков (cue/m3u/gdi + bin/img)."""
    entries = _listdir(sysdir, budget)
    names = {n.lower() for n, _, f in entries if f}
    covered = set()
    for n, _, f in entries:
        low = n.lower()
        if f and low.endswith(".m3u"):
            covered |= _m3u_items(os.path.join(sysdir, n))
    leaders = {_stem(n) for n in names if n.endswith((".cue", ".m3u", ".gdi", ".ccd")) and _ext_ok(n, exts)}
    out = []
    for n, is_dir, is_file in entries:
        if budget.cut:
            break
        low = n.lower()
        if is_dir:
            if depth + 1 < MAX_DEPTH and low not in SKIP_DIRS:
                out += _files(os.path.join(sysdir, n), exts, budget, depth + 1)
            continue
        if not is_file or not _ext_ok(n, exts) or SKIP_WORDS.search(n):
            continue
        if low in covered:
            continue                                                  # диск из .m3u
        if not low.endswith((".cue", ".m3u", ".gdi", ".ccd")) and _stem(n) in leaders:
            continue                                                  # .bin/.img к своему .cue
        out.append((clean_name(n), os.path.join(sysdir, n)))
    return out


def scan(mount, clock=time.monotonic):
    """→ {"games": [{name, system, rom}], "truncated": bool, "skipped_dirs": [...]}. rom — относительно карты."""
    budget = _Budget(clock)
    root = os.path.join(mount, ROMS)
    games, skipped = [], []
    if os.path.islink(os.path.join(mount, "Emulation")) or os.path.islink(root) or not os.path.isdir(root) \
            or not mf._inside(mount, root):
        return {"games": [], "truncated": False, "skipped_dirs": []}
    for name, is_dir, _ in _listdir(root, budget):
        system = em.ROM_DIRS.get(name.lower())
        if not is_dir:
            continue
        if not system:
            skipped.append(name[:40])
            continue
        sysdir = os.path.join(root, name)
        found = _ps3_games(sysdir, mount, budget) if system == "ps3" else _files(sysdir, em.EXTS.get(system, []), budget)
        for gname, path in found:
            rel = mf.safe_rel(os.path.relpath(path, mount))
            if not rel or not gname or not mf._inside(mount, path):
                continue
            games.append({"name": gname, "system": system, "rom": rel})
            if len(games) >= MAX_GAMES:
                budget.cut = True
                break
        if budget.cut:
            break
    return {"games": games, "truncated": budget.cut, "skipped_dirs": skipped[:50]}


# 0.3.6: большой USB-SSD — не пересканировать папки на каждой сверке. Кэш на накопитель; сбрасывается, если
# изменилась папка Emulation/roms или любая папка системы (mtime: файл/папка добавлены или удалены) или прошло
# SCAN_TTL. Ищем по-прежнему ТОЛЬКО в <накопитель>/Emulation/roms/<система>/ (не по всему диску), с лимитами scan().
SCAN_TTL = 120.0
_cache = {}
_CACHE_MAX = 16


def _signature(mount):
    root = os.path.join(mount, ROMS)
    try:
        st = os.stat(root)
    except OSError:
        return None
    sig = [(st.st_dev, st.st_ino, st.st_mtime_ns)]
    budget = _Budget(time.monotonic)
    for name, is_dir, _ in _listdir(root, budget):
        if is_dir:
            try:
                sig.append((name, os.stat(os.path.join(root, name)).st_mtime_ns))
            except OSError:
                pass
    return tuple(sig)


def scan_cached(mount, clock=time.monotonic):
    sig = _signature(mount)
    now = clock()
    hit = _cache.get(mount)
    if hit and sig is not None and hit[0] == sig and now - hit[1] < SCAN_TTL:
        return hit[2]
    res = scan(mount, clock)
    if sig is not None:
        if len(_cache) >= _CACHE_MAX:
            _cache.clear()
        _cache[mount] = (sig, now, res)
    return res

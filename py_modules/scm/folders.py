"""Шаг 5 (0.3.0): распознавание игр по папкам EmuDeck <карта>/Emulation/roms/<система>/ — без манифеста и без SRM.

Только чтение. Карта может быть чужой → недоверенные данные:
- папка системы → система только по белому списку (emulators.ROM_DIRS), расширение — по emulators.EXTS;
  неизвестная папка или расширение → пропуск;
- ссылки (файлы и папки) не открываются; путь ROM проходит manifest.safe_rel (без «..», кавычек, $ и т. п.);
- лимиты: глубина, число просмотренных записей, число игр, время.
Название — из имени файла без расширения и меток вида (USA), [v1.2]. PS3 — папка игры с PS3_GAME/USRDIR/EBOOT.BIN.
0.3.24: ПК-игры — <накопитель>/Proton/PC/Games/<Название>/ (папка игры целиком), см. scan_pc().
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
        self.errors = 0                                  # 0.3.26 (§7): ошибки чтения — сверка «не прошла», не убираем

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
    except FileNotFoundError:
        pass
    except OSError:
        budget.errors += 1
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


# 0.3.24 (решение пользователя 08.12.2026): ПК-игры. <накопитель>/Proton/PC/Games/<Название игры>/ — папка игры
# целиком. Смотрим ТОЛЬКО в корень папки игры (без подпапок). Служебные .exe пропускаем по открытому списку (по началу
# имени, без учёта регистра). Остался ровно один .exe — это игра (имя — имя папки); два и больше — не гадаем, игра
# в «непонятно, что запускать»; ни одного — папку молча пропускаем. Обложки — Proton/PC/Covers/<Название>/<вид>.png|jpg
# (виды как в .cartridge/art: grid_p, grid, hero, logo). Только чтение, ссылки не открываются.
PC_ROOT = "Proton"
PC_GAMES = "Proton/PC/Games"
PC_COVERS = "Proton/PC/Covers"
PC_SKIP_EXE = ("unitycrashhandler", "unins", "setup", "redist", "vcredist", "dxsetup",
               # 0.3.24 (решение владельца 11.12.2026): то, что никогда не бывает самой игрой. «steam.» — только
               # steam.exe (заглушка Proton, её копировал в папку игры старый распаковщик)
               "steam.", "steamerrorreporter", "vc_redist", "dxwebsetup", "oalinst", "ue4prereqsetup",
               "ueprereqsetup", "crashreportclient", "crashpad_handler", "dotnetfx", "physx")
PC_ART_KINDS = ("grid_p", "grid", "hero", "logo")


def pc_service_exe(name: str) -> bool:
    return name.lower().startswith(PC_SKIP_EXE)


def _no_links(mount, rel):
    """Ни одна часть пути rel внутри накопителя не ссылка."""
    p = mount
    for part in rel.split("/"):
        p = os.path.join(p, part)
        if os.path.islink(p):
            return False
    return True


def pc_art(mount, name):
    """{вид: путь относительно накопителя} — обложки ПК-игры из Proton/PC/Covers/<name>/ (только png/jpg)."""
    out = {}
    d = PC_COVERS + "/" + name
    if not _no_links(mount, d) or not os.path.isdir(os.path.join(mount, d)):
        return out
    for kind in PC_ART_KINDS:
        for ext in ("png", "jpg", "jpeg", "PNG", "JPG", "JPEG", "webp", "WEBP"):   # 0.4.0: и WebP (ручные обложки)
            rel = "%s/%s.%s" % (d, kind, ext)
            full = os.path.join(mount, rel)
            if mf.safe_rel(rel) and os.path.isfile(full) and not os.path.islink(full) and mf._inside(mount, full):
                out[kind] = rel
                break
    return out


def scan_pc(mount, budget=None):
    """→ {"games": [{name, system: "pc", rom, art}], "unclear": [{name, folder, exes}]}. rom — путь .exe относительно
    накопителя. Только корень папки каждой игры."""
    budget = budget or _Budget(time.monotonic)
    games, unclear = [], []
    if not _no_links(mount, PC_GAMES):
        return {"games": [], "unclear": []}
    root = os.path.join(mount, PC_GAMES)
    if not os.path.isdir(root) or not mf._inside(mount, root):
        return {"games": [], "unclear": []}
    for name, is_dir, _ in _listdir(root, budget):
        if budget.cut:
            break
        if not is_dir:
            continue
        folder = PC_GAMES + "/" + name
        exes = [n for n, d, f in _listdir(os.path.join(root, name), budget)
                if f and n.lower().endswith(".exe") and not pc_service_exe(n)]
        if not exes:
            continue                                                  # нет .exe — молча пропускаем
        if len(exes) > 1:
            unclear.append({"name": name[:mf.MAX_NAME], "folder": folder, "exes": len(exes)})
            continue
        rel = mf.safe_rel(folder + "/" + exes[0])
        if not rel or not mf._inside(mount, os.path.join(mount, rel)):
            continue
        games.append({"name": name[:mf.MAX_NAME], "system": "pc", "rom": rel, "art": pc_art(mount, name)})
        if len(games) >= MAX_GAMES:
            budget.cut = True
    return {"games": games, "unclear": unclear}


def is_pc(rel) -> bool:
    return str(rel or "").startswith(PC_GAMES + "/")


def pc_folder(rel):
    """Proton/PC/Games/<папка>/…/<x>.exe → <папка>; иначе None. .exe может лежать и в подпапке (выбор плитки)."""
    rel = mf.safe_rel(rel)
    if not rel or not is_pc(rel) or not rel.lower().endswith(".exe"):
        return None
    parts = rel.split("/")
    return parts[3] if len(parts) >= 5 and parts[3] else None


def _pc_file_ok(mount, rel):
    full = os.path.join(mount, rel)
    return _no_links(mount, rel) and os.path.isfile(full) and mf._inside(mount, full)


def pc_choices(mount, manifest_games, db_games):
    """0.3.24, CORE_LOGIC §5 (решение владельца 11.12.2026): какой .exe запускать в папке ПК-игры, если это уже
    выбрано — записью картриджа или рабочей (не удалённой) плиткой любого аккаунта. Без догадок: .exe реально лежит
    внутри папки игры (в т.ч. в подпапке). Разные .exe одной папки → не угадываем (конфликт).
    → ({папка: rel}, {папка: [rel, …]} — конфликты)."""
    picks = {}
    for g in manifest_games or []:
        if g.get("system") == "pc":
            f = pc_folder(g.get("rom"))
            if f and _pc_file_ok(mount, g["rom"]):
                picks.setdefault(f, set()).add(g["rom"])
    for rel, g in (db_games or {}).items():
        f = pc_folder(rel)
        if not f:
            continue
        live = any(isinstance(e, dict) and e.get("appid") and not e.get("removed")
                   for e in (g.get("accounts") or {}).values())
        if live and _pc_file_ok(mount, rel):
            picks.setdefault(f, set()).add(rel)
    choices = {f: next(iter(r)) for f, r in picks.items() if len(r) == 1}
    conflicts = {f: sorted(r) for f, r in picks.items() if len(r) > 1}
    return choices, conflicts


def scan(mount, clock=time.monotonic):
    """→ {"games": [{name, system, rom}], "truncated": bool, "skipped_dirs": [...], "pc_unclear": [...]}.
    rom — относительно карты. 0.3.24: + ПК-игры (scan_pc) — в том же списке games, system "pc"."""
    budget = _Budget(clock)
    games, skipped = [], []
    _scan_roms(mount, budget, games, skipped)
    pc = scan_pc(mount, budget) if not budget.cut else {"games": [], "unclear": []}
    for g in pc["games"]:
        if len(games) >= MAX_GAMES:
            budget.cut = True
            break
        games.append(g)
    return {"games": games, "truncated": budget.cut, "skipped_dirs": skipped[:50], "pc_unclear": pc["unclear"],
            "read_errors": budget.errors}


def _scan_roms(mount, budget, games, skipped):
    """Игры эмуляторов: Emulation/roms/<система>/ (как до 0.3.24)."""
    root = os.path.join(mount, ROMS)
    if os.path.islink(os.path.join(mount, "Emulation")) or os.path.islink(root) or not os.path.isdir(root) \
            or not mf._inside(mount, root):
        return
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


# 0.3.6: большой USB-SSD — не пересканировать папки на каждой сверке. Кэш на накопитель; сбрасывается, если
# изменилась папка Emulation/roms или любая папка системы (mtime: файл/папка добавлены или удалены) или прошло
# SCAN_TTL. Ищем по-прежнему ТОЛЬКО в <накопитель>/Emulation/roms/<система>/ (не по всему диску), с лимитами scan().
SCAN_TTL = 120.0
_cache = {}
_CACHE_MAX = 16


def _dir_sig(root, budget):
    """mtime папки и её подпапок (файл/папка добавлены или удалены) или None, если папки нет."""
    try:
        st = os.stat(root)
    except OSError:
        return None
    sig = [(st.st_dev, st.st_ino, st.st_mtime_ns)]
    for name, is_dir, _ in _listdir(root, budget):
        if is_dir:
            try:
                sig.append((name, os.stat(os.path.join(root, name)).st_mtime_ns))
            except OSError:
                pass
    return tuple(sig)


def _signature(mount):
    """0.3.24: + папки ПК-игр и их обложек (новая игра / .exe / обложка → кэш сбрасывается сразу)."""
    budget = _Budget(time.monotonic)
    parts = [_dir_sig(os.path.join(mount, ROMS), budget), _dir_sig(os.path.join(mount, PC_GAMES), budget),
             _dir_sig(os.path.join(mount, PC_COVERS), budget)]
    if all(p is None for p in parts):
        return None
    return tuple(parts)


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

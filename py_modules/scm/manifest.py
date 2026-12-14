"""Манифест карты-картриджа: /.cartridge/manifest.json (+ обложки в /.cartridge/art/).

Пишем (функция «Сделать картридж») — только в папку .cartridge на карте, атомарно; ROM не трогаем.
Читаем чужую карту — это НЕДОВЕРЕННЫЕ данные: берём только данные (название, система, путь ROM, обложки),
никаких команд/exe/аргументов; путь ROM только внутри карты; лимиты размеров; обложки — только картинки.
"""
import hashlib
import json
import os
import re
import tempfile


DIR = ".cartridge"
ART = DIR + "/art"
VERSION = 1
MAX_MANIFEST = 1024 * 1024
MAX_GAMES = 2000
MAX_NAME = 200
MAX_ART = 8 * 1024 * 1024
MAX_COVER = 50 * 1024 * 1024    # 0.4.0: файл обложки (в т.ч. ручной, анимированной) — до 50 МБ; SteamGridDB — по-прежнему MAX_ART
ART_KINDS = {"grid_p": "p", "grid": "", "hero": "_hero", "logo": "_logo", "icon": "_icon"}   # как в userdata/grid
from . import db as db_mod                             # noqa: E402  (0.3.26: имя ПК-игры)
from . import emulators as emu_mod                     # noqa: E402  (белый список систем и эмуляторов — в одном месте)

SYSTEMS = set(emu_mod.SYSTEMS) | {"other", "pc"}       # 0.3.24 (В, §5): ПК-игры тоже в картридже
# 0.3.24 (В, §5, §7): ПК-игры в картридже — название и .exe; обложки — не в .cartridge/art, а в папку обложек игры,
# только недостающие файлы видов (существующие не заменяются никогда). Пути — как в folders (без циклического импорта).
PC_GAMES = "Proton/PC/Games"
PC_COVERS = "Proton/PC/Covers"
PC_KINDS = ("grid_p", "grid", "hero", "logo")


def pc_folder_of(rel):
    parts = (rel or "").split("/")
    return parts[3] if (rel or "").startswith(PC_GAMES + "/") and len(parts) >= 5 and parts[3] else None


def pc_cover_kinds(mount, folder):
    """Виды обложек, файл которых уже есть в Proton/PC/Covers/<папка>/ (любое расширение — «есть»)."""
    d = os.path.join(mount, PC_COVERS, folder)
    try:
        names = os.listdir(d) if os.path.isdir(d) and not os.path.islink(d) else []
    except OSError:
        names = []
    return {os.path.splitext(n)[0] for n in names if os.path.splitext(n)[0] in PC_KINDS}


def _pc_cover_dst(dst):
    """Proton/PC/Covers/<папка>/<вид>.<png|jpg> — единственный вид пути обложки ПК вне .cartridge."""
    parts = dst.split("/")
    return dst.startswith(PC_COVERS + "/") and len(parts) == 5 and bool(parts[3]) \
        and os.path.splitext(parts[4])[0] in PC_KINDS and os.path.splitext(parts[4])[1] in (".png", ".jpg")
_ALIASES = dict(emu_mod.ROM_DIRS, vita="psvita")
_SIG = {b"\x89PNG\r\n\x1a\n": "png", b"\xff\xd8\xff": "jpg"}


def image_type(data: bytes):
    for sig, ext in _SIG.items():
        if data.startswith(sig):
            return ext
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


def system_of(rel: str) -> str:
    """Emulation/roms/<система>/… → система (абстрактно). Иначе 'other'."""
    if pc_folder_of(rel) and rel.lower().endswith(".exe"):
        return "pc"                                      # 0.3.24 (В)
    parts = [p.lower() for p in rel.split("/")]
    if "roms" in parts and parts.index("roms") + 1 < len(parts) - 1:
        s = parts[parts.index("roms") + 1]
        s = _ALIASES.get(s, s)
        return s if s in SYSTEMS else "other"
    return "other"


def _inside(base, path):
    b = os.path.realpath(base).rstrip("/") + "/"
    return os.path.realpath(path).startswith(b)


UNSAFE_CHARS = set('"$`\\;&|<>\n\r\t\x00')        # путь уйдёт в параметры запуска ярлыка Steam


def safe_rel(rel) -> str:
    if not isinstance(rel, str) or not rel or len(rel) > 1024 or rel.startswith("/") or UNSAFE_CHARS & set(rel):
        return ""
    norm = os.path.normpath(rel)
    if norm.startswith("..") or "/../" in "/" + norm + "/" or norm != rel.rstrip("/"):
        return ""
    return norm


# ------------------------------------------------------------------ «Сделать картридж»
def find_art(steam_root, account, appid):
    """Обложки пользователя из userdata/<id>/config/grid (только чтение): {kind: path}."""
    grid = os.path.join(steam_root, "userdata", str(account), "config", "grid")
    out = {}
    for kind, suf in ART_KINDS.items():
        for ext in ("png", "jpg", "jpeg", "webp"):
            p = os.path.join(grid, "%d%s.%s" % (appid, suf, ext))
            if os.path.isfile(p) and os.path.getsize(p) <= MAX_COVER:
                out[kind] = p
                break
    return out


def card_games(db, uuid, account, mount, shortcuts=None):
    """Игры ТЕКУЩЕГО аккаунта, чьи ROM реально лежат на этой карте (вариант А).
    shortcuts — {appid: ярлык из shortcuts.vdf}: по нему определяется id эмулятора (шаг 4). Ярлык есть, но
    эмулятор не из белого списка → emulator=None, unsupported=<имя exe>. Ярлыка в vdf ещё нет (только что создан
    плагином) → эмулятор не указывается, получатель выберет по системе."""
    games = []
    for rel, g in sorted(db["cards"].get(uuid, {}).get("games", {}).items()):
        a = g["accounts"].get(str(account))
        full = os.path.join(mount, rel)
        if a and not a.get("removed") and _inside(mount, full) and os.path.isfile(full):
            system, emulator, unsupported = system_of(rel), None, ""
            sc = (shortcuts or {}).get(a["appid"])
            if system == "pc":
                pass                                     # 0.3.24 (В): ПК-игра — Proton, эмулятор не нужен
            elif sc:
                emulator = emu_mod.identify(sc, system)
                if emulator:
                    system = emu_mod.system_for(emulator, system)
                else:
                    unsupported = emu_mod.exe_name(sc)
            elif system == "other":
                unsupported = "?"
            name = g["name"] or os.path.basename(rel)
            if system == "pc":                                 # 0.3.26 (§5): имя ПК-игры — папка, если имя дал Steam по .exe
                name = db_mod.pc_default_name(rel, g["name"])
            games.append({"rel": rel, "name": name, "system": system,
                          "emulator": emulator, "unsupported": unsupported, "appid": a["appid"]})
    return games


def build(db, uuid, account, mount, steam_root, deck_id, rels=None, with_art=True, shortcuts=None):
    """→ (manifest, {путь_на_карте: исходный_файл}) для выбранных игр. Неподдерживаемые эмуляторы — не попадают.
    В манифест — только абстрактные поля: system, emulator (id), rom (относительно карты). Строки запуска — нет."""
    games, files = [], {}
    for g in card_games(db, uuid, account, mount, shortcuts):
        if rels is not None and g["rel"] not in rels or g["unsupported"]:
            continue
        entry = {"name": g["name"][:MAX_NAME], "system": g["system"], "rom": g["rel"], "art": {}}
        if g["emulator"]:
            entry["emulator"] = g["emulator"]
        if with_art and g["system"] == "pc":           # 0.3.24 (В, §7): обложки ПК — только недостающие файлы
            folder = pc_folder_of(g["rel"])
            have = pc_cover_kinds(mount, folder)
            for kind, src in find_art(steam_root, account, g["appid"]).items():
                if kind in have or kind not in PC_KINDS:
                    continue
                with open(src, "rb") as f:
                    ext = image_type(f.read(16))
                if ext:
                    files["%s/%s/%s.%s" % (PC_COVERS, folder, kind, ext)] = src
        elif with_art:
            key = hashlib.sha1(g["rel"].encode()).hexdigest()[:16]
            for kind, src in find_art(steam_root, account, g["appid"]).items():
                with open(src, "rb") as f:
                    ext = image_type(f.read(16))
                if ext:
                    dst = "%s/%s_%s.%s" % (ART, key, kind, ext)
                    entry["art"][kind] = dst
                    files[dst] = src
        games.append(entry)
    return {"version": VERSION, "deck_id": deck_id, "card_uuid": uuid, "games": games}, files


def _fsync_dir(path):
    """Зафиксировать на карте саму запись в папке (создание/переименование файла), не только данные."""
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _same(path, data):
    """Файл на карте уже точно такой же → не переписываем (запись короче, меньше риска при извлечении)."""
    try:
        if os.path.islink(path) or os.path.getsize(path) != len(data):
            return False
        with open(path, "rb") as f:
            return f.read(len(data) + 1) == data
    except OSError:
        return False


def _atomic_copy_bytes(data, dst):
    """→ True, если файл записан; False, если на карте уже такой же. Данные — fsync, затем rename, затем fsync папки."""
    if _same(dst, data):
        return False
    fd, tmp = tempfile.mkstemp(prefix=".tmp-", dir=os.path.dirname(dst))
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, dst)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise
    _fsync_dir(os.path.dirname(dst))
    return True


def write(mount, manifest, files):
    """Запись ТОЛЬКО в <карта>/.cartridge/ (папка не может быть ссылкой). ROM и остальное не трогаем.
    Вызывается только по явной команде пользователя («Сделать картридж»). Сначала всё проверяется и читается
    в память, потом — короткая запись: только изменившиеся файлы, каждый с fsync, манифест последним.
    → число реально записанных файлов."""
    base = os.path.join(mount, DIR)
    blobs = []
    pc_dirs = set()
    for dst, src in files.items():                                   # проверка и чтение ДО первой записи на карту
        if not safe_rel(dst) or not (dst.startswith(ART + "/") or _pc_cover_dst(dst)):
            raise ValueError("bad art path")
        if _pc_cover_dst(dst):                                        # 0.3.24 (§7): файл вида уже есть — не трогаем
            folder = dst.split("/")[3]
            if os.path.splitext(dst.split("/")[4])[0] in pc_cover_kinds(mount, folder):
                continue
            pc_dirs.add(os.path.dirname(dst))
        if isinstance(src, bytes):                                   # уже в памяти (SteamGridDB, шаг 8)
            data = src[:MAX_COVER + 1]
        else:
            with open(src, "rb") as f:
                data = f.read(MAX_COVER + 1)
        if len(data) > MAX_COVER or not image_type(data):
            raise ValueError("not an image")
        blobs.append((os.path.join(mount, dst), data))
    text = json.dumps(manifest, ensure_ascii=False, indent=1).encode()
    for d in (base, os.path.join(mount, ART)):
        if os.path.islink(d):
            raise ValueError(".cartridge must not be a symlink")
        if not os.path.isdir(d):
            os.makedirs(d, exist_ok=True)
            _fsync_dir(os.path.dirname(d))
        if not _inside(mount, d):
            raise ValueError("outside card")
    for rd in sorted(pc_dirs):                                        # Proton/PC/Covers/<папка> — без ссылок, внутри
        p = mount
        for part in rd.split("/"):
            p = os.path.join(p, part)
            if os.path.islink(p):
                raise ValueError("covers path must not be a symlink")
        full = os.path.join(mount, rd)
        if not os.path.isdir(full):
            os.makedirs(full, exist_ok=True)
            _fsync_dir(os.path.dirname(full))
        if not _inside(mount, full):
            raise ValueError("outside card")
    n = sum(_atomic_copy_bytes(data, path) for path, data in blobs)
    n += _atomic_copy_bytes(text, os.path.join(base, "manifest.json"))
    return n


# ------------------------------------------------------------------ чтение (возможно, чужой) карты
def read(mount):
    """→ (manifest_без_мусора | None, [ошибки]). Игры, чьих ROM нет на карте, отбрасываются (вариант А)."""
    p = os.path.join(mount, DIR, "manifest.json")
    errors = []
    if os.path.islink(os.path.join(mount, DIR)) or not os.path.isfile(p) or not _inside(mount, p):
        return None, errors
    if os.path.getsize(p) > MAX_MANIFEST:
        return None, ["manifest too large"]
    try:
        with open(p, encoding="utf-8") as f:
            raw = json.load(f)
    except (OSError, ValueError):
        return None, ["manifest not JSON"]
    if not isinstance(raw, dict) or raw.get("version") != VERSION or not isinstance(raw.get("games"), list):
        return None, ["bad manifest"]
    deck_id = raw.get("deck_id") if isinstance(raw.get("deck_id"), str) and len(raw["deck_id"]) <= 64 else ""
    games = []
    for e in raw["games"][:MAX_GAMES]:
        if not isinstance(e, dict):
            continue
        rel = safe_rel(e.get("rom"))
        name = e.get("name") if isinstance(e.get("name"), str) else ""
        name = re.sub(r"[\x00-\x1f]", "", name)[:MAX_NAME]
        system = e.get("system") if e.get("system") in SYSTEMS else "other"
        if not rel or not name or not _inside(mount, os.path.join(mount, rel)) \
                or not os.path.isfile(os.path.join(mount, rel)):
            errors.append("skip: %s" % (rel or "?"))
            continue
        art = {}
        for kind, ap in (e.get("art") or {}).items() if isinstance(e.get("art"), dict) else []:
            ap = safe_rel(ap)
            full = os.path.join(mount, ap) if ap else ""
            if kind in ART_KINDS and ap.startswith(ART + "/") and _inside(mount, full) and os.path.isfile(full) \
                    and os.path.getsize(full) <= MAX_COVER:
                with open(full, "rb") as f:
                    if image_type(f.read(16)):
                        art[kind] = ap
        emulator = e.get("emulator")                     # только id из своего белого списка и для этой системы
        if not (isinstance(emulator, str) and emulator in emu_mod.EMULATORS
                and system in emu_mod.EMULATORS[emulator]["systems"]):
            emulator = None
        games.append({"name": name, "system": system, "rom": rel, "art": art, "emulator": emulator})
    return {"deck_id": deck_id, "games": games}, errors


def is_foreign(manifest, my_deck_id) -> bool:
    return bool(manifest) and manifest.get("deck_id") != my_deck_id


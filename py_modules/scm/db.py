"""Общая база (раздел 43). Пишется ТОЛЬКО в свою папку данных, атомарно.

{
  "version": 1,
  "cards": {
    "<UUID>": {
      "label": "EMUDECK_SD", "last_mount": "/run/media/deck/EMUDECK_SD", "last_seen": <epoch>,
      "games": {
        "<relative>": {"name": "...", "accounts": {"<account_id>": {"appid": 123, "seen": true}}, "last_seen": <epoch>}
      }
    }
  }
}
Аккаунты НАКАПЛИВАЮТ соответствия (разделы 21, 24). Ничего не удаляется автоматически (раздел 6).
"plugin_hidden": {"<account_id>": [appid, ...]} — что скрыл сам плагин (SHOW только для них).

Запись аккаунта (0.3.0, учёт игр):
  appid   — номер ярлыка у этого аккаунта (выдал Steam);
  seen    — ярлык с этим AppID хоть раз был виден в shortcuts.vdf аккаунта;
  added   — время, когда плагин сам создал ярлык (AddShortcut) и записал AppID сразу, ещё до записи Steam в vdf;
  removed — ярлык был в shortcuts.vdf и пропал: пользователь удалил его сам → «не возвращать» (раздел PLAN
            «Удалено пользователем»). Вернуть — только явно (forget_removed).
  dups    — (0.3.2) другие ярлыки ЭТОГО ЖЕ аккаунта на тот же ROM (лишние копии), по shortcuts.vdf на каждой
            сверке. Скрываются/показываются вместе с основным; убрать их можно функцией «лишние копии».
Старые записи без seen/added получены только из shortcuts.vdf → считаются seen.
"""
import json
import os
import tempfile

VERSION = 1


def empty() -> dict:
    return {"version": VERSION, "cards": {}}


def load(path: str) -> dict:
    try:
        with open(path) as f:
            db = json.load(f)
    except (OSError, ValueError):
        return empty()
    if not isinstance(db, dict) or db.get("version") != VERSION or not isinstance(db.get("cards"), dict):
        return empty()
    return db


def save(path: str, db: dict):
    d = os.path.dirname(path)
    os.makedirs(d, mode=0o700, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".db-", dir=d)
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(db, f, ensure_ascii=False, indent=1, sort_keys=True)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def card(db: dict, uuid: str) -> dict:
    return db["cards"].setdefault(uuid, {"label": "", "last_mount": "", "last_seen": 0, "games": {}})


def game(db: dict, uuid: str, rel: str) -> dict:
    return card(db, uuid)["games"].setdefault(rel, {"name": "", "accounts": {}, "last_seen": 0})


def set_appid(db: dict, uuid: str, rel: str, account: str, appid: int, name: str = "", seen: bool = False,
              added: int = None):
    """seen=True — AppID прочитан из shortcuts.vdf; added — плагин сам создал ярлык (время)."""
    g = game(db, uuid, rel)
    cur = g["accounts"].get(str(account))
    if not isinstance(cur, dict) or cur.get("appid") != int(appid):
        cur = {"appid": int(appid)}                     # новый AppID (SRM пересоздал ярлык) — старые отметки не нужны
        g["accounts"][str(account)] = cur
    if seen:
        cur["seen"] = True
        cur.pop("removed", None)
    if added is not None:
        cur["added"] = int(added)
    if name and not g["name"]:
        g["name"] = name


# 0.3.26 (владелец 13.12.2026, CORE_LOGIC §5): имя ПК-игры. По умолчанию — имя папки Proton/PC/Games/<папка>/.
# Имя, совпадающее с именем её .exe (с «.exe» или без, без учёта регистра), дал Steam — его заменяет имя папки.
# Имя, которое пользователь сам дал плитке в Steam (не папка и не .exe), главнее: сверка читает его (только чтение)
# у плитки ТЕКУЩЕГО аккаунта и пишет в базу — оттуда оно идёт в окно, «Менеджер» и картридж. В Steam не пишем.
PC_GAMES = "Proton/PC/Games"
MAX_NAME = 200


def pc_folder(rel):
    parts = (rel or "").split("/")
    return parts[3] if (rel or "").startswith(PC_GAMES + "/") and len(parts) >= 5 and parts[3] else None


def steam_exe_name(name, rel) -> bool:
    """Имя дал Steam по файлу: совпадает с именем .exe (с расширением или без), без учёта регистра и пробелов по краям."""
    n = (name or "").strip().lower()
    exe = os.path.basename(rel or "").lower()
    return bool(n) and n in (exe, os.path.splitext(exe)[0])


def pc_default_name(rel, name):
    """Имя ПК-игры для показа: пусто или имя .exe → имя папки; иначе как есть. Не ПК-путь → как есть."""
    f = pc_folder(rel)
    if f is None:
        return name or ""
    return f[:MAX_NAME] if not (name or "").strip() or steam_exe_name(name, rel) else name


def pc_tile_name(db: dict, uuid: str, rel: str, tile_name, user_tile: bool) -> bool:
    """Сверка: обновить имя ПК-игры в базе. user_tile — плитка текущего аккаунта (её имя может быть ручным).
    → True, если имя в базе изменилось."""
    if pc_folder(rel) is None:
        return False
    g = db["cards"].get(uuid, {}).get("games", {}).get(rel)
    if g is None:
        return False
    t = (tile_name or "").strip()[:MAX_NAME]
    new = t if user_tile and t and not steam_exe_name(t, rel) else pc_default_name(rel, g.get("name"))
    if new and g.get("name") != new:
        g["name"] = new
        return True
    return False


# 0.4.0 «Обложки» (CORE_LOGIC §7 «Ручная обложка»): art_src {аккаунт: {appid: {вид: источник}}} — кто поставил обложку
# плитке (user — вкладка «Обложки»; sgdb / card / family — сам плагин). art_user {uuid: {rel: [вид]}} — ручные
# обложки на накопителе: другим аккаунтам этого Дека они ставятся при входе и заменяют пустой вид или обложку из
# SteamGridDB (art_src = sgdb). Ручные обложки, поставленные на другом аккаунте, не трогаются никогда.
def art_src(db, account, appid):
    return dict(db.get("art_src", {}).get(str(account), {}).get(str(int(appid)), {}))


def set_art_src(db, account, appid, kind, src):
    m = db.setdefault("art_src", {}).setdefault(str(account), {}).setdefault(str(int(appid)), {})
    if src:
        m[kind] = src
    else:
        m.pop(kind, None)


def art_user(db, uuid, rel):
    return set(db.get("art_user", {}).get(uuid, {}).get(rel, []))


def set_art_user(db, uuid, rel, kind, on):
    m = db.setdefault("art_user", {}).setdefault(uuid, {})
    cur = set(m.get(rel, []))
    cur = cur | {kind} if on else cur - {kind}
    if cur:
        m[rel] = sorted(cur)
    else:
        m.pop(rel, None)


def live_appids(a) -> list:
    """Все живые ярлыки аккаунта на этот ROM: основной + лишние копии (dups, из shortcuts.vdf). Удалённый → []."""
    if not isinstance(a, dict) or a.get("removed") or "appid" not in a:
        return []
    return [a["appid"]] + [int(x) for x in a.get("dups", []) if int(x) != a["appid"]]


def entry(db: dict, uuid: str, rel: str, account: str):
    g = db["cards"].get(uuid, {}).get("games", {}).get(rel)
    a = (g or {}).get("accounts", {}).get(str(account))
    return a if isinstance(a, dict) else None


def appid_for(db: dict, uuid: str, rel: str, account: str):
    """AppID ярлыка аккаунта; удалённый пользователем ярлык → None."""
    a = entry(db, uuid, rel, account)
    return a["appid"] if a and not a.get("removed") else None


def is_removed(db: dict, uuid: str, rel: str, account: str) -> bool:
    a = entry(db, uuid, rel, account)
    return bool(a and a.get("removed"))


def was_seen(a: dict) -> bool:
    return bool(a.get("seen")) or "added" not in a


def mark_removed(db: dict, account: str, present_appids: set) -> int:
    """Ярлык был виден в shortcuts.vdf, а теперь его там нет → «удалено вручную». Ярлык, который плагин только что
    создал и Steam ещё не записал в vdf (added без seen), НЕ считается удалённым. → сколько отмечено сейчас."""
    n = 0
    for c in db["cards"].values():
        for g in c["games"].values():
            a = g["accounts"].get(str(account))
            if isinstance(a, dict) and not a.get("removed") and was_seen(a) and a.get("appid") not in present_appids:
                a["removed"] = True
                n += 1
    return n


def forget_removed(db: dict, uuid: str, rel: str, account: str) -> bool:
    """Явное «Добавить снова»: убрать запись аккаунта (и отметку «удалено»), чтобы ярлык создался заново."""
    g = db["cards"].get(uuid, {}).get("games", {}).get(rel)
    if g and str(account) in g["accounts"] and g["accounts"][str(account)].get("removed"):
        del g["accounts"][str(account)]
        return True
    return False


def removed_list(db: dict, account: str) -> list:
    return [{"uuid": u, "rel": r, "name": g["name"]} for u, c in sorted(db["cards"].items())
            for r, g in sorted(c["games"].items())
            if isinstance(g["accounts"].get(str(account)), dict) and g["accounts"][str(account)].get("removed")]


def cards_with_appid(db: dict, account: str, appid: int) -> set:
    """UUID карт, где у аккаунта уже записан этот AppID."""
    a, n = str(account), int(appid)
    return {u for u, c in db["cards"].items() for g in c["games"].values()
            if g["accounts"].get(a, {}).get("appid") == n and not g["accounts"][a].get("removed")}


def plugin_hidden(db: dict, account: str) -> set:
    """AppID, которые скрыл САМ плагин для этого аккаунта. Ручное скрытие пользователя сюда не попадает
    и плагином никогда не отменяется."""
    return {int(x) for x in db.setdefault("plugin_hidden", {}).get(str(account), [])}


def record_applied(db: dict, account: str, hidden=(), shown=()):
    """Отчёт адаптера ПОСЛЕ применения: hidden — что он реально перевёл из «видима» в «скрыта»
    (было видимо по BIsHidden); shown — что он реально показал. Уже скрытое вручную в hidden не передаётся."""
    cur = plugin_hidden(db, account)
    cur |= {int(x) for x in hidden}
    cur -= {int(x) for x in shown}
    db["plugin_hidden"][str(account)] = sorted(cur)


def uuid_by_last_mount(db: dict, mount: str):
    """Карта, которая последней была смонтирована в mount, — только если такая ОДНА (метки могут совпадать)."""
    hits = [u for u, c in db["cards"].items() if c.get("last_mount", "").rstrip("/") == mount.rstrip("/")]
    return hits[0] if len(hits) == 1 else None


# Сборка 1, план №2 — слияние дублей. created: AppID, которые плагин сам создал (AddShortcut), — по аккаунтам;
# merging: AppID лишних копий, которые плагин убирает при слиянии (пока Steam не убрал — не привязывать снова,
# а после — НЕ считать «удалено вручную»).
MAX_LIST = 5000


def _acc_list(db: dict, key: str, account: str) -> list:
    return db.setdefault(key, {}).setdefault(str(account), [])


def mark_created(db: dict, account: str, appid: int):
    lst = _acc_list(db, "created", account)
    if int(appid) not in lst:
        lst.append(int(appid))
        del lst[:-MAX_LIST]


def created(db: dict, account: str) -> set:
    return {int(x) for x in db.get("created", {}).get(str(account), [])}


def merging(db: dict, account: str) -> set:
    return {int(x) for x in db.get("merging", {}).get(str(account), [])}


def add_merging(db: dict, account: str, appid: int):
    lst = _acc_list(db, "merging", account)
    if int(appid) not in lst:
        lst.append(int(appid))


def drop_merging(db: dict, account: str, still_present: set):
    """Steam уже убрал копию (её нет в shortcuts.vdf) — из списка слияния её можно забыть."""
    lst = db.get("merging", {}).get(str(account))
    if lst:
        lst[:] = [x for x in lst if int(x) in still_present]

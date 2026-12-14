"""0.3.26 (решение владельца 13.12.2026, CORE_LOGIC §1, §7): игры, которых больше нет на накопителе.

Истина — накопитель. Игры нет на вставленном накопителе, прочитанном без единой ошибки, — значит, её нет:
  - (а) «Удалить» в «Менеджере игр» — явная команда: убираются запись в базе, запись и свои обложки в .cartridge,
        плитки ВСЕХ аккаунтов (и своя, и чужая) — текущего сразу, других — при их входе;
  - (б) игра пропала сама (удалили вручную): то же, но плитки — только СВОИ (созданные плагином); чужие остаются
        скрытыми (правило 4 §7). Папку Proton/PC/Covers/<папка> не трогаем никогда (папка пользователя);
  - (в) «прочитан без ошибок»: сканирование без единой ошибки чтения и не обрезано; файл «пропал» — только ответ
        ENOENT (любая другая ошибка — ничего не удаляем); накопитель смонтирован до и после проверки. Пропали ВСЕ
        игры одной папки (Emulation/roms/<система>, Proton/PC/Games) — ничего не удаляем, спрашиваем окном.
Игра жива в другом месте (alive_elsewhere: она есть в базе на другом накопителе / её файл на другом вставленном) —
плитка остаётся, и запись этой копии тоже: она несёт привязку плитки (время игры) и отметку «удалено вручную», по ней
сверка передаёт плитку живой копии. Такие игры не считаются и в «пропали все игры папки» (перенос в «Менеджере»).
Плитку убирает фронтенд функцией Steam, бэкенд перед этим проверяет заново: накопитель вставлен, файла нет,
AppID ни к одной игре аккаунта не привязан. Перед уборкой — копия базы (db.before-gone-*.json).
"""
import errno
import json
import os
import shutil

from . import db as db_mod
from . import folders
from . import manifest as mf

ROMS = "Emulation/roms"
PC_GAMES = "Proton/PC/Games"
QUEUE = "tiles_remove"
ISMOUNT = os.path.ismount                              # точка монтирования (тесты подменяют: у них обычная папка)
MAX_QUEUE = 2000


def folder_of(rel):
    """Папка-страховка игры: Emulation/roms/<система> или Proton/PC/Games. Иначе — сам каталог файла."""
    p = (rel or "").split("/")
    if rel.startswith(ROMS + "/") and len(p) >= 4:
        return "/".join(p[:3])
    if rel.startswith(PC_GAMES + "/"):
        return PC_GAMES
    return os.path.dirname(rel)


def absent(mount, rel):
    """True — файла нет (ENOENT/ENOTDIR по пути); False — файл есть; None — ошибка чтения (ничего не решаем)."""
    full = os.path.join(mount, rel)
    if not mf.safe_rel(rel) or not mf._inside(mount, full):
        return None
    try:
        os.lstat(full)
        return False
    except OSError as e:
        return True if e.errno in (errno.ENOENT, errno.ENOTDIR) else None


def alive_elsewhere(db, uuid, rel, cards):
    """Игра жива в другом месте: та же игра (ключ игры) на другом накопителе в базе / её файл на другом вставленном /
    другой файл той же игры здесь. Тогда запись этой копии НЕ убирается: она несёт привязку плитки (время игры) и
    отметку «удалено вручную» — по ней сверка передаёт плитку живой копии (перенос / копирование в «Менеджере»)."""
    key = folders.game_key(rel)
    mounted = {c["uuid"]: c["mount"] for c in cards}
    for u, c in db["cards"].items():
        for r, g in c["games"].items():
            if (u, r) == (uuid, rel) or folders.game_key(r) != key:
                continue
            if u in mounted and absent(mounted[u], r) is False:
                return True
            if u != uuid and u not in mounted and g.get("last_seen"):
                return True
    for u, m in mounted.items():
        if u != uuid and absent(m, rel) is False:
            return True
    return False


def read_ok(scan):
    return bool(scan) and not scan.get("truncated") and not scan.get("read_errors")


def find(db, card, scan, all_cards, ismount=None):
    """Пропавшие игры одного вставленного накопителя → {"ok", "silent": [rel], "ask": {папка: [rel]}}.
    ok=False — накопитель прочитан с ошибками / не смонтирован: ничего не удаляем."""
    out = {"ok": False, "silent": [], "ask": {}}
    ismount = ismount or ISMOUNT
    mount, uuid = card["mount"], card["uuid"]
    if not ismount(mount) or not read_ok(scan):
        return out
    games = db["cards"].get(uuid, {}).get("games", {})
    by_folder, gone = {}, []
    for rel, g in sorted(games.items()):
        if not g.get("last_seen"):
            continue                                   # файла ни разу не видели — не «пропал» (этап 11 purge)
        by_folder.setdefault(folder_of(rel), []).append(rel)
        a = absent(mount, rel)
        if a is None:
            return out                                 # ошибка чтения — сверка не прошла, ничего не удаляем
        if a and not alive_elsewhere(db, uuid, rel, all_cards):
            gone.append(rel)
        elif a:
            by_folder[folder_of(rel)].remove(rel)      # жива в другом месте — не считается ни здесь, ни в папке
    if not ismount(mount):
        return out
    gone_set = set(gone)
    for folder, rels in by_folder.items():
        lost = [r for r in rels if r in gone_set]
        if not lost:
            continue
        if len(lost) == len(rels):
            out["ask"][folder] = lost                  # пропали все игры папки — только с подтверждения
        else:
            out["silent"] += lost
    out["ok"] = True
    return out


def _elsewhere(db, uuid, rel, account, appid, gone_keys, cards):
    """Игра жива в другом месте → плитку не трогаем."""
    key = folders.game_key(rel)
    for u, c in db["cards"].items():
        for r, g in c["games"].items():
            if (u, r) == (uuid, rel) or (u, r) in gone_keys:
                continue
            e = g["accounts"].get(str(account))
            if isinstance(e, dict) and not e.get("removed") and appid in db_mod.live_appids(e):
                return True                            # плитка привязана к другой записи
            if u != uuid and folders.game_key(r) == key and g.get("last_seen"):
                return True                            # та же игра в базе на другом накопителе
    for c in cards:
        if c["uuid"] != uuid and absent(c["mount"], rel) is False:
            return True                                # файл лежит на другом вставленном накопителе
    return False


def forget(db, uuid, rels, explicit, cards):
    """Убрать записи игр (uuid, rel) из базы и поставить их плитки в очередь на удаление.
    explicit — «Удалить» в «Менеджере» (и чужие плитки); иначе — только свои. → [(account, appid)] в очереди."""
    gone_keys = {(uuid, r) for r in rels}
    queued = []
    games = db["cards"].get(uuid, {}).get("games", {})
    for rel in rels:
        g = games.get(rel)
        if g is None or alive_elsewhere(db, uuid, rel, cards):
            continue
        for acc, e in g["accounts"].items():
            if not isinstance(e, dict) or e.get("removed"):
                continue
            own = db_mod.created(db, acc)
            for appid in db_mod.live_appids(e):
                if _elsewhere(db, uuid, rel, acc, appid, gone_keys, cards):
                    continue
                if explicit or appid in own or (appid == e.get("appid") and e.get("added")):
                    q = db.setdefault(QUEUE, {}).setdefault(str(acc), [])
                    if not any(x["appid"] == appid for x in q):
                        q.append({"appid": int(appid), "uuid": uuid, "rel": rel})
                        del q[:-MAX_QUEUE]
                        queued.append((acc, int(appid)))
        del games[rel]
    return queued


def due(db, account, cards):
    """Плитки аккаунта, которые можно убрать СЕЙЧАС: их накопитель вставлен, файла на нём нет (ENOENT),
    AppID ни к одной игре этого аккаунта не привязан. Остальные ждут."""
    mounted = {c["uuid"]: c["mount"] for c in cards}
    bound = set()
    for c in db["cards"].values():
        for g in c["games"].values():
            bound.update(db_mod.live_appids(g["accounts"].get(str(account))))
    out = []
    for x in db.get(QUEUE, {}).get(str(account), []):
        if x["appid"] in bound:
            continue
        if x.get("reset"):                             # 0.4.0 «Забыть накопитель» / «Добавить заново»: сразу, если не привязана
            out.append(x["appid"])
            continue
        m = mounted.get(x["uuid"])
        if m and absent(m, x["rel"]) is True:
            out.append(x["appid"])
    return out


RESET_GONE = "tiles_reset_gone"


def ignored(db, account):
    """0.4.0 «Забыть накопитель» / «Добавить заново»: плитки, которые плагин снимает (в очереди с reset) или уже снял, а Steam ещё
    не переписал shortcuts.vdf. Сверка к карте их не привязывает, окно новых игр их не учитывает."""
    acc = str(account)
    out = {int(x["appid"]) for x in db.get(QUEUE, {}).get(acc, []) if x.get("reset")}
    return out | {int(a) for a in db.get(RESET_GONE, {}).get(acc, [])}


def forget_drive(db, uuid):
    """0.4.0 «Забыть накопитель» / «Добавить заново» (решение владельца 13.12.2026, эскизы 6–9; CORE_LOGIC §7): вставленный
    или нет. Стирает всё, что база знает о накопителе: его запись (игры, «удалена вами», имена), ожидания очереди,
    отметки «ручная обложка». Свои плитки его игр (созданные / добавленные плагином) всех аккаунтов — в очередь
    (текущий сразу, другие при входе); в очереди номера накопителя нет. Чужие плитки не трогаем (правило 4). Игра жива
    на другом накопителе — её плитку не трогаем. Файлы на накопителе не трогаются.
    → (queued [(account, appid)], {account: {appid, …}} — все AppID его игр, для «скрыта вручную» и источников обложек)"""
    if uuid not in db["cards"]:
        raise ValueError("unknown")
    games = db["cards"][uuid]["games"]
    keys_elsewhere = {folders.game_key(r) for u, c in db["cards"].items() if u != uuid for r in c["games"]}
    queued, ids = [], {}
    for rel, g in sorted(games.items()):
        alive = folders.game_key(rel) in keys_elsewhere
        for acc, e in g["accounts"].items():
            if not isinstance(e, dict):
                continue
            mine = set(db_mod.live_appids(e)) | ({e["appid"]} if isinstance(e.get("appid"), int) else set())
            if not alive:
                ids.setdefault(str(acc), set()).update(mine)
            if alive or e.get("removed"):
                continue
            own = db_mod.created(db, acc)
            for appid in db_mod.live_appids(e):
                if appid in own or (appid == e.get("appid") and e.get("added")):
                    q = db.setdefault(QUEUE, {}).setdefault(str(acc), [])
                    if not any(x["appid"] == appid for x in q):
                        q.append({"appid": int(appid), "reset": True})
                        del q[:-MAX_QUEUE]
                        queued.append((str(acc), int(appid)))
    for q in db.get(QUEUE, {}).values():               # прежние ожидания этого накопителя — тоже забыты
        q[:] = [x for x in q if x.get("uuid") != uuid]
    del db["cards"][uuid]
    db.get("art_user", {}).pop(uuid, None)
    for acc, s_ids in ids.items():
        src = db.get("art_src", {}).get(acc)
        for a in s_ids if src else ():
            src.pop(str(a), None)
    return queued, ids


def prune(db, account, present):
    """0.4.0 (живая проверка 0.3.26, шаг 7а): плитки аккаунта, которых уже нет в Steam (нет в его shortcuts.vdf), —
    из очереди. Только по успешно прочитанному НЕпустому vdf (пустой — Steam мог писать файл). → сколько выброшено."""
    if not present:
        return 0
    rg = db.get(RESET_GONE, {}).get(str(account))
    if rg:
        ids0 = {int(a) for a in present}
        rg[:] = [a for a in rg if int(a) in ids0]      # Steam переписал vdf — помнить больше не нужно
    q = db.get(QUEUE, {}).get(str(account))
    if not q:
        return 0
    ids = {int(a) for a in present}
    before = len(q)
    q[:] = [x for x in q if x["appid"] in ids]
    return before - len(q)


def done(db, account, appids):
    """Steam убрал плитки → из очереди и из «скрыто плагином»."""
    ids = {int(a) for a in appids}
    q = db.get(QUEUE, {}).get(str(account))
    if q is not None:
        reset = [x["appid"] for x in q if x["appid"] in ids and x.get("reset")]
        if reset:                                      # до перезаписи vdf Steam'ом — не привязывать снова
            rg = db.setdefault(RESET_GONE, {}).setdefault(str(account), [])
            rg.extend(a for a in reset if a not in rg)
            del rg[:-MAX_QUEUE]
        q[:] = [x for x in q if x["appid"] not in ids]
    ph = db.get("plugin_hidden", {}).get(str(account))
    if ph is not None:
        ph[:] = [a for a in ph if int(a) not in ids]


def drop_from_cartridge(mount, rels, deck_id):
    """Записи игр и их обложки в .cartridge/art — только свои файлы плагина. Proton/PC/Covers не трогаем.
    Картридж другой Деки (deck_id не наш) — не трогаем. → число убранных записей."""
    path = os.path.join(mount, mf.DIR, "manifest.json")
    base = os.path.join(mount, mf.DIR)
    if os.path.islink(base) or not os.path.isfile(path) or os.path.islink(path) or not mf._inside(mount, path):
        return 0
    try:
        with open(path, "rb") as f:
            raw = json.loads(f.read(mf.MAX_MANIFEST + 1))
    except (OSError, ValueError):
        return 0
    if not isinstance(raw, dict) or not isinstance(raw.get("games"), list) or not deck_id \
            or raw.get("deck_id") != deck_id:
        return 0
    drop = set(rels)
    keep = [g for g in raw["games"] if not (isinstance(g, dict) and g.get("rom") in drop)]
    gone = [g for g in raw["games"] if isinstance(g, dict) and g.get("rom") in drop]
    if not gone:
        return 0
    still = {a for g in keep for a in (g.get("art") or {}).values() if isinstance(a, str)}
    raw["games"] = keep
    mf._atomic_copy_bytes(json.dumps(raw, ensure_ascii=False, indent=1).encode(), path)
    for g in gone:
        for ap in (g.get("art") or {}).values():
            if not isinstance(ap, str) or ap in still or not ap.startswith(mf.ART + "/") or not mf.safe_rel(ap):
                continue
            full = os.path.join(mount, ap)
            if mf._inside(mount, full) and os.path.isfile(full) and not os.path.islink(full):
                try:
                    os.remove(full)
                except OSError:
                    pass
    return len(gone)


def _settings(env):
    try:
        with open(os.path.join(env.data_dir, "settings.json")) as f:
            raw = json.load(f)
        return raw if isinstance(raw, dict) else {}
    except (OSError, ValueError):
        return {}


def tidy(env, db, cards, now, scan=None):
    """Шаг сверки (б, в): по каждому вставленному накопителю — пропавшие игры. Тихо — пропало не всё в папке;
    пропали все игры папки — в ответ ask (окно), если человек не сказал «Нет» в эту вставку.
    «Наблюдение» — ничего не убираем и не спрашиваем. → {"removed": [...], "ask": [...], "tiles": n}"""
    out = {"removed": [], "ask": [], "tiles": 0}
    st = _settings(env)
    if st.get("observe") is True:
        return out
    scan = scan or folders.scan_cached
    backed = False
    for c in cards:
        try:
            res = find(db, c, scan(c["mount"]), cards)
        except OSError:
            continue
        if not res["ok"]:
            continue
        meta = db["cards"].get(c["uuid"], {})
        no = set(meta.get("gone_no") or [])
        for folder, rels in sorted(res["ask"].items()):
            if folder not in no:
                out["ask"].append({"uuid": c["uuid"], "label": c.get("label", ""), "folder": folder, "n": len(rels),
                                   "since": meta.get("mounted_since", 0)})
        if not res["silent"]:
            continue
        if not backed:
            backup_db(env, now)
            backed = True
        out["tiles"] += len(forget(db, c["uuid"], res["silent"], False, cards))
        try:
            drop_from_cartridge(c["mount"], res["silent"], st.get("deck_id"))
        except (OSError, ValueError):
            pass
        out["removed"] += [{"uuid": c["uuid"], "rel": r} for r in res["silent"]]
    return out


def backup_db(env, now):
    if os.path.isfile(env.db_path):
        shutil.copy2(env.db_path, os.path.join(env.data_dir, "db.before-gone-%d.json" % int(now)))

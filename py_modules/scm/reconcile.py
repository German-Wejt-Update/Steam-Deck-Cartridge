"""Этапы 1–4: первичная проверка (разделы 13–15, 38) — без udev, без вызовов Steam, только чтение + своя база.

primary_check():
  аккаунты (userdata) + текущий (connection_log)
  → смонтированные карты (mountinfo + by-uuid)
  → shortcuts.vdf ВСЕХ аккаунтов → (UUID карты, относительный путь) → AppID в общую базу (накапливаем)
  → вариант А: для известных игр смонтированных карт проверяем, что ROM реально существует
  → сохраняем базу → отчёт.
Показ/скрытие (этапы 7–8) — не здесь.
"""
import os
import re
import shutil
import time
from dataclasses import dataclass

from . import accounts as acc_mod
from . import cards as cards_mod
from . import db as db_mod
from . import cuefix
from . import folders
from .shortcuts import read_shortcuts, VdfError


@dataclass
class Env:
    steam_root: str = os.path.expanduser("~/.local/share/Steam")
    data_dir: str = os.path.expanduser("~/.local/share/steam-cartridge")
    mountinfo: str = "/proc/self/mountinfo"
    by_uuid: str = "/dev/disk/by-uuid"
    media_root: str = cards_mod.MEDIA_ROOT
    sys_block: str = "/sys/block"
    udev_data: str = "/run/udev/data"
    now: float = None                    # None → текущее время на КАЖДОЙ сверке (число — только для тестов)

    @property
    def db_path(self):
        return os.path.join(self.data_dir, "db.json")


def _inside(base: str, path: str) -> bool:
    """path (после realpath) не выходит за пределы base — защита от ссылок наружу."""
    b = os.path.realpath(base).rstrip("/") + "/"
    return os.path.realpath(path).startswith(b)


def rom_exists(mount: str, rel: str) -> bool:
    full = os.path.join(mount, rel)
    return _inside(mount, full) and os.path.isfile(full)


def _locate(rom: str, cards: list, db: dict, media_root: str):
    """ROM-путь из ярлыка → (uuid, rel). Карта смонтирована — по ней; нет — по last_mount из базы (если однозначно)."""
    uuid, rel = cards_mod.split_card_path(rom, cards, media_root)
    if uuid:
        return uuid, rel
    p = os.path.normpath(rom)
    if not p.startswith(media_root):
        return None, None
    parts = p[len(media_root):].split("/")
    if parts[0] == "deck":                            # /run/media/deck/<МЕТКА>/…  или ссылка /run/media/<МЕТКА>/…
        parts = parts[1:]
    if len(parts) < 2 or ".." in parts:
        return None, None
    u = db_mod.uuid_by_last_mount(db, media_root + "deck/" + parts[0])
    return (u, "/".join(parts[1:])) if u else (None, None)


REINSERT_GAP = 60                       # с: накопитель пропал и вернулся быстрее — та же вставка (сон, USB)

UNSAFE = set('"$`\\;&|<>\n\r\t\x00')        # путь уходит в строку запуска ярлыка Steam


def path_fixes(db: dict, account: str, items: list, cards: list, media_root: str) -> list:
    """Шаг 2 (0.3.0): карта смонтировалась под другим путём (другая метка, или её путь занят картой с той же
    меткой) → в ярлыке аккаунта старый путь. Ярлык чинится, только если однозначно: его AppID привязан в базе
    к ОДНОЙ смонтированной карте, где этот ROM реально лежит, а путь в ярлыке на неё не указывает.
    → [{appid, uuid, rel, set: {exe?, start_dir?, launch_options?}}] — только изменившиеся поля.
    Применяет фронтенд через функции Steam (файлы Steam не пишем)."""
    mounted = {c["uuid"]: c for c in cards}
    out = []
    for sc in items:
        rom = sc.get("rom")
        if not rom:
            continue
        targets = []
        for u, c in mounted.items():
            for rel, g in db["cards"].get(u, {}).get("games", {}).items():
                e = g["accounts"].get(str(account))
                if isinstance(e, dict) and e.get("appid") == sc["appid"] and not e.get("removed") \
                        and rom_exists(c["mount"], rel):
                    targets.append((u, rel))
        if len(targets) != 1:
            continue
        uuid, rel = targets[0]
        if cards_mod.split_card_path(rom, cards, media_root) == (uuid, rel):
            continue                                  # ярлык уже указывает на эту карту
        norm = os.path.normpath(rom)
        if not norm.endswith("/" + rel):
            continue
        old = norm[:-len(rel)]                        # «/run/media/deck/СТАРАЯ_МЕТКА/»
        new = mounted[uuid]["mount"].rstrip("/") + "/"
        if UNSAFE & set(new) or old == new or not old.startswith(media_root):
            continue
        changed, was = {}, {}
        for key, field in (("exe", "exe"), ("start_dir", "start_dir"), ("launch_options", "launch_options")):
            v = sc.get(field) or ""
            if old in v:
                changed[key] = v.replace(old, new)
                was[key] = v                          # 0.3.13: «было» — для журнала (было → стало → проверено)
        if changed:
            out.append({"appid": sc["appid"], "uuid": uuid, "rel": rel, "set": changed, "was": was,
                        "name": sc.get("name", "")})
    return out


def mount_of_fn(db: dict, cards: list):
    """uuid → где карта сейчас (смонтирована) или где была последний раз (база)."""
    mounted = {c["uuid"]: c["mount"] for c in cards}
    return lambda u: mounted.get(u) or db["cards"].get(u, {}).get("last_mount", "")


def read_items(env, path: str, db: dict, cards: list) -> list:
    """Сборка 1: ярлыки аккаунта; путь на исправленную копию .cue считается путём на её карту."""
    return read_shortcuts(path, (env.media_root, cuefix.copy_root(env.data_dir) + "/"),
                          alias=lambda r: cuefix.card_path(r, env.data_dir, mount_of_fn(db, cards)))


def cue_fixes(env, db: dict, account: str, items: list, cards: list, skip=()) -> list:
    """Сборка 1, п. 1: ярлык .cue должен вести на оригинал, если все файлы находятся как есть, иначе — на
    исправленную копию. Только смонтированные карты, только ярлыки, привязанные к ЭТОЙ игре в базе.
    → [{appid, uuid, rel, set}] — тот же вид, что path_fixes (применяет фронтенд функциями Steam)."""
    out = []
    for sc in items:
        rom, raw = sc.get("rom"), sc.get("rom_raw")
        if not rom or not raw or sc["appid"] in skip or not rom.lower().endswith(".cue"):
            continue
        uuid, rel = cards_mod.split_card_path(rom, cards, env.media_root)
        c = next((x for x in cards if x["uuid"] == uuid), None)
        if not c or not rom_exists(c["mount"], rel) \
                or sc["appid"] not in db_mod.live_appids(db_mod.entry(db, uuid, rel, account)):
            continue                                  # ярлык не наш / не этой игры — не трогаем
        want = cuefix.effective_rom(env.data_dir, uuid, c["mount"], rel)
        if want == raw or UNSAFE & set(want):
            continue
        changed = {k: (sc.get(k) or "").replace(raw, want) for k in ("launch_options", "exe")
                   if raw in (sc.get(k) or "")}
        if changed:
            out.append({"appid": sc["appid"], "uuid": uuid, "rel": rel, "set": changed})
    return out


def card_rels(mount: str, scan=None) -> list:
    """Игры накопителя: картридж (манифест) + распознавание по папкам (кэш folders.scan_cached). Только чтение."""
    from . import manifest as mf
    rels = []
    m, _ = mf.read(mount)
    for g in (m or {}).get("games", []):
        rels.append(g["rom"])
    for g in (scan or folders.scan_cached)(mount)["games"]:
        rels.append(g["rom"])
    return rels


def shortcut_index(db: dict, account: str) -> dict:
    """Ключ игры → [(uuid, rel, запись аккаунта, запись игры)] — все записи аккаунта с AppID (живые и удалённые)
    на всех накопителях, вставленных или нет. Строится один раз на проход (не на каждую игру)."""
    idx = {}
    for u, meta in db["cards"].items():
        for r, g in meta["games"].items():
            e = g["accounts"].get(str(account))
            if isinstance(e, dict) and e.get("appid"):
                idx.setdefault(folders.game_key(r), []).append((u, r, e, g))
    return idx


def game_shortcut(db: dict, account: str, uuid: str, rel: str, idx: dict = None) -> dict:
    """Этап 11 (CORE_LOGIC §2, §5, §7): ЕДИНСТВЕННОЕ правило «есть ли у аккаунта ярлык на эту ИГРУ» — на любом
    накопителе, вставленном или нет. Та же игра = тот же ключ (folders.game_key: .cue и .bin.ecm одного диска —
    одна игра); на ДРУГОМ накопителе при том же относительном пути ещё и тот же размер файла (если оба известны).
    Размер не совпал — не угадываем: ambiguous (решает пользователь). «Удалено вручную» относится к игре:
    живого ярлыка нет, а удалённый есть на любом накопителе → removed.
    → {appid, name, removed, ambiguous}; appid — сначала этот файл, потом этот накопитель, потом другие."""
    idx = shortcut_index(db, account) if idx is None else idx
    size = db["cards"].get(uuid, {}).get("games", {}).get(rel, {}).get("size")
    live, removed, ambiguous = [], False, False
    for u, r, e, g in idx.get(folders.game_key(rel), []):
        if u != uuid and r == rel and size is not None and g.get("size") not in (None, size):
            ambiguous = ambiguous or not e.get("removed")
            continue
        if e.get("removed"):
            removed = True
        else:
            live.append((u != uuid, r != rel, u, r, e["appid"], g.get("name", "")))
    if live:
        best = min(live)
        return {"appid": best[4], "name": best[5], "removed": False, "ambiguous": False}
    return {"appid": None, "name": "", "removed": removed, "ambiguous": ambiguous}


def link_same_games(db: dict, accounts: list, cards: list, scan=None) -> int:
    """Сборка 1, план №2: у аккаунта уже есть ярлык на эту игру с ДРУГОГО накопителя (game_shortcut) → на
    вставленном накопителе новый ярлык НЕ создаётся: тот же AppID привязывается к игре здесь. Дальше обычная правка
    пути (path_fixes) переводит ярлык на вставленный накопитель; имя и обложки — те же (тот же ярлык).
    Игру, чей ярлык пользователь удалил (на любом накопителе), не возвращаем. Только база плагина, Steam не трогаем.
    → сколько привязок добавлено."""
    n = 0
    for c in cards:
        rels = [r for r in card_rels(c["mount"], scan) if rom_exists(c["mount"], r)]
        if not rels:
            continue
        for a in accounts:
            idx = shortcut_index(db, a)
            here = db["cards"].get(c["uuid"], {}).get("games", {})
            have = {folders.game_key(r) for r, g in here.items() if str(a) in g["accounts"]}
            for rel in rels:
                k = folders.game_key(rel)
                if k in have:
                    continue                          # своя запись есть (в т.ч. «удалено вручную») — не трогаем
                gs = game_shortcut(db, a, c["uuid"], rel, idx)
                if gs["appid"] is None:
                    continue
                db_mod.set_appid(db, c["uuid"], rel, a, gs["appid"], gs["name"], seen=True)
                have.add(k)
                n += 1
    return n


# Серийный номер диска вместо названия (PS1/PS2 и т. п.): «SLUS 007.07», «SCES-00344», «SLUS 00708».
SERIAL_NAME = re.compile(r"^[A-Z]{4}[ _-]?\d{3}[ ._]?\d{2}$")


def auto_name(rel: str) -> str:
    """Имя, которое плагин даёт игре из папки сам (по имени файла: «SLUS_007.07.cue» → «SLUS 007.07»)."""
    return folders.clean_name(os.path.basename(rel))


def merge_dups(db: dict, account: str, items: list) -> list:
    """Сборка 1, план №2 + этап 11: у аккаунта ДВА живых ярлыка на одну игру (тот же ключ игры).
    Оставляем один — созданный не плагином / с нормальным именем; лишнюю копию, СОЗДАННУЮ ПЛАГИНОМ (или с именем,
    которое плагин даёт сам по имени файла), фронтенд убирает функцией Steam. Это НЕ «удалено вручную»: записи
    игры сразу переводятся на оставленный ярлык, копия — в списке merging. Чужие ярлыки (не плагина, со своим
    именем) не трогаем никогда. → [{remove, keep, name_keep, name_remove}]."""
    names = {sc["appid"]: sc.get("name") or "" for sc in items}
    made = db_mod.created(db, account)
    by_key = {}
    for u, meta in db["cards"].items():
        for rel, g in meta["games"].items():
            e = g["accounts"].get(str(account))
            if isinstance(e, dict) and e.get("appid") in names and not e.get("removed"):
                by_key.setdefault(folders.game_key(rel), []).append((u, rel, e))
    out = []
    for key, lst in sorted(by_key.items()):
        ids = sorted({e["appid"] for _u, _r, e in lst})
        if len(ids) < 2:
            continue
        autos = {auto_name(r) for _u, r, _e in lst}

        def ours(aid):
            # созданный плагином (запись при AddShortcut / added), либо старый ярлык плагина без отметки: имя —
            # серийный номер, который плагин сам дал по имени файла. Ярлык с обычным названием — чужой, не трогаем.
            n = names.get(aid, "")
            return aid in made or any(e["appid"] == aid and e.get("added") for _u, _r, e in lst) \
                or (n in autos and bool(SERIAL_NAME.match(n)))

        def rank(aid):                                # меньше — лучше: нормальное имя, потом не плагина, потом AppID
            n = names.get(aid, "")
            return (not n or bool(SERIAL_NAME.match(n)) or n in autos,
                    aid in made or any(e["appid"] == aid and e.get("added") for _u, _r, e in lst), aid)
        def made_by_plugin(aid):                      # строго: отметка плагина (created / added), без догадок по имени
            return aid in made or any(e["appid"] == aid and e.get("added") for _u, _r, e in lst)

        keep = min(ids, key=rank)
        keep_cards = {u for u, _r, e in lst if e["appid"] == keep}
        for aid in ids:
            if aid == keep or not ours(aid):
                continue
            same_card = keep_cards & {u for u, _r, e in lst if e["appid"] == aid}
            # этап 11: копия на ТОМ ЖЕ накопителе (другой файл той же игры: .cue рядом с .bin.ecm) убирается, только
            # если её точно создал плагин. Оставленный ярлык и его файл (launch_file) не меняются; ярлыки
            # пользователя / SRM (без отметки плагина) не трогаются никогда.
            if same_card and not made_by_plugin(aid):
                continue
            for u, rel, e in lst:
                if e["appid"] != aid:
                    continue
                if u in keep_cards:                   # на этом накопителе игра уже у оставленного ярлыка (свой файл)
                    del db["cards"][u]["games"][rel]["accounts"][str(account)]
                else:
                    db_mod.set_appid(db, u, rel, account, keep, names.get(keep, ""), seen=True)
            db_mod.add_merging(db, account, aid)
            hidden = db.setdefault("plugin_hidden", {}).get(str(account))
            if hidden and aid in hidden:
                hidden.remove(aid)
            out.append({"remove": aid, "keep": keep, "name_keep": names.get(keep, ""),
                        "name_remove": names.get(aid, "")})
    # копии, слияние которых уже решено, а Steam их ещё не убрал, — отдать фронтенду снова (повтор безопасен)
    for aid in sorted(db_mod.merging(db, account)):
        if aid in names and not any(x["remove"] == aid for x in out):
            out.append({"remove": aid, "keep": None, "name_keep": "", "name_remove": names.get(aid, "")})
    return out


def primary_check(env: Env = None, save: bool = True) -> dict:
    env = env or Env()
    now = int(env.now if env.now is not None else time.time())
    db = db_mod.load(env.db_path)
    accounts = acc_mod.list_accounts(env.steam_root)
    current = acc_mod.current_account(env.steam_root)
    cards = cards_mod.env_cards(env)

    for c in cards:                                   # этап 2: карта по UUID, точка монтирования — только «где сейчас»
        meta = db_mod.card(db, c["uuid"])
        # 0.3.6: mounted_since — с какого момента накопитель вставлен (кто вставлен раньше, тот и «главный» для
        # игры, которая есть на двух накопителях). Отсутствие короче REINSERT_GAP (сон, переподключение USB) —
        # не новая вставка.
        gone = meta.pop("gone_at", None)
        if not meta.get("mounted_since") or (gone is not None and now - gone > REINSERT_GAP):
            meta["mounted_since"] = now
            meta.pop("gone_no", None)                 # 0.3.26: «Нет» в окне «пропали все игры» — до новой вставки
        meta.update(label=c["label"], last_mount=c["mount"], last_seen=now)
        for k in ("serial", "bus"):
            if c.get(k):
                meta[k] = c[k]
    mounted_ids = {c["uuid"] for c in cards}
    for u, meta in db["cards"].items():
        if u not in mounted_ids and meta.get("mounted_since") and "gone_at" not in meta:
            meta["gone_at"] = now

    # этап 3 (CORE_LOGIC §1, §5): ФАЙЛЫ → БАЗА. Игры вставленных накопителей (картридж + папки Emulation/roms) —
    # только реально лежащие файлы. Имя не трогаем (его дают ярлык пользователя или плагин при добавлении).
    for c in cards:
        for rel in card_rels(c["mount"]):
            if rom_exists(c["mount"], rel):
                g = db_mod.game(db, c["uuid"], rel)
                try:                                  # этап 11 (§2): размер — для «та же игра на другом накопителе»
                    size = os.path.getsize(os.path.join(c["mount"], rel))
                except OSError:
                    continue
                if g.get("size") != size:
                    g["size"] = size

    # этап 11, перестройка базы (решение пользователя 02.12.2026): запись игры, чей файл НИ РАЗУ не видели
    # (last_seen 0 — старые сборки писали «игру» по пути ярлыка), убирается из базы. Только когда её накопитель
    # вставлен и файла на нём нет — накопитель единственная истина. Только база плагина: ярлыки и файлы не трогаются;
    # ярлык после этого — пустая плитка (скрыта). Перед записью базы — копия прежней базы (db.before-purge-*.json).
    purged = []
    for c in cards:
        games_here = db["cards"].get(c["uuid"], {}).get("games", {})
        for rel in sorted(games_here):
            if not games_here[rel].get("last_seen") and not rom_exists(c["mount"], rel):
                purged.append({"uuid": c["uuid"], "label": c["label"], "rel": rel,
                               "name": games_here[rel].get("name", "")})
                del games_here[rel]

    # 0.3.26 (§7, решение владельца 13.12.2026): игры нет на вставленном и прочитанном без ошибок накопителе —
    # её нет: запись в базе и на картридже убирается, свои плитки — в очередь на удаление (gone.py).
    from . import gone as gone_mod
    gone_rep = gone_mod.tidy(env, db, cards, now) if save else {"removed": [], "ask": [], "tiles": 0}

    unresolved, skipped_same_path, errors, removed_now = 0, 0, [], 0
    current_items = []
    orphan_cand = set()                               # этап 3, вариант (б): ярлык текущего аккаунта ведёт на
    #   известный накопитель, а игры там нет (вставлен — файла нет; не вставлен — игры нет в истории). Это НЕ игра:
    #   в базу игр не пишется, только скрывается; файл появится → станет игрой при сканировании → покажется.
    for a in accounts:                                # этап 4: shortcuts всех аккаунтов → AppID (только чтение)
        path = acc_mod.shortcuts_path(env.steam_root, a)
        if not os.path.isfile(path):
            continue
        try:
            items = read_items(env, path, db, cards)
        except (OSError, VdfError) as e:
            errors.append("shortcuts %s: %s" % (a, type(e).__name__))
            continue
        if a == current:
            current_items = items
        groups = {}                                   # (uuid, rel) → [(appid, name)] в порядке vdf
        skip_ids = db_mod.merging(db, a)              # сборка 1: копии, которые плагин убирает при слиянии
        skip_ids = set(skip_ids) | gone_mod.ignored(db, a)   # 0.4.0: «Забыть и добавить заново» — снимаемые плитки
        for sc in items:
            if not sc["rom"] or sc["appid"] in skip_ids:
                continue
            uuid, rel = _locate(sc["rom"], cards, db, env.media_root)
            if not uuid:
                unresolved += 1
                continue
            # 0.2.1: чужая карта с ТОЙ ЖЕ меткой монтируется в тот же путь. ROM на ней нет, а игра уже известна
            # на другой карте → это не её ярлык, к её UUID не привязываем.
            c = next((x for x in cards if x["uuid"] == uuid), None)
            if c and not rom_exists(c["mount"], rel) and db_mod.cards_with_appid(db, a, sc["appid"]) - {uuid}:
                skipped_same_path += 1
                continue
            # этап 3 (CORE_LOGIC §1, §7): ярлык — справочник AppID, не каталог игр. AppID привязывается только к
            # игре, которую знает база (скан / история) или чей файл реально лежит на вставленном накопителе.
            known = rel in db["cards"].get(uuid, {}).get("games", {})
            if not known and not (c and rom_exists(c["mount"], rel)):
                if a == current:
                    orphan_cand.add(sc["appid"])
                continue
            groups.setdefault((uuid, rel), []).append((sc["appid"], sc["name"]))
        if items:                                     # 0.3.2: лишние копии считаются заново на каждой сверке
            for cm in db["cards"].values():
                for g in cm["games"].values():
                    e = g["accounts"].get(a)
                    if isinstance(e, dict):
                        e.pop("dups", None)
        for (uuid, rel), scs in groups.items():
            # 0.3.2: несколько ярлыков аккаунта на один ROM — основной остаётся прежним (если он ещё есть),
            # остальные — dups. Основной пропал, а копия осталась → копия становится основной (не «удалено»).
            ids = [x[0] for x in scs]
            cur = db_mod.entry(db, uuid, rel, a)
            if cur and cur.get("appid") in ids:
                primary = cur["appid"]
            elif cur and not cur.get("removed") and not db_mod.was_seen(cur):
                primary = cur["appid"]                # плагин только что создал, Steam ещё не записал vdf
            else:
                primary = ids[0]
            name = next((n for i, n in scs if i == primary), scs[0][1])
            if primary in ids:
                db_mod.set_appid(db, uuid, rel, a, primary, name, seen=True)
                db_mod.pc_tile_name(db, uuid, rel, name, a == current)   # 0.3.26 (§5): имя ПК-игры, только чтение Steam
            dups = sorted({i for i in ids if i != primary})
            if dups:
                db_mod.entry(db, uuid, rel, a)["dups"] = dups
        # 0.3.0: ярлык был в vdf и пропал → пользователь удалил его сам. Пустой vdf — не повод (Steam мог писать файл).
        if items:
            removed_now += db_mod.mark_removed(db, a, {sc["appid"] for sc in items})
            gone_mod.prune(db, a, {sc["appid"] for sc in items})   # 0.4.0: уже убранные плитки — из очереди
        if os.path.isfile(path):
            db_mod.drop_merging(db, a, {sc["appid"] for sc in items})

    linked = link_same_games(db, accounts, cards)    # сборка 1, план №2: одна игра — один ярлык на аккаунт
    merge = merge_dups(db, current, current_items) if current else []
    orphans = sorted(a for a in orphan_cand if not db_mod.cards_with_appid(db, current, a))   # AppID игры — не сирота

    games = []                                        # этап 3, вариант А: существование известных игр
    mounted = {c["uuid"]: c for c in cards}
    for uuid, meta in sorted(db["cards"].items()):
        c = mounted.get(uuid)
        for rel, g in sorted(meta["games"].items()):
            present = bool(c) and rom_exists(c["mount"], rel)
            if present:
                g["last_seen"] = now
            games.append({"uuid": uuid, "rel": rel, "name": g["name"], "card_mounted": bool(c), "present": present,
                          "key": folders.game_key(rel), "since": meta.get("mounted_since", 0) if c else 0,
                          "appid_current": db_mod.appid_for(db, uuid, rel, current) if current else None,
                          "appids_current": db_mod.live_appids(db_mod.entry(db, uuid, rel, current)) if current else [],
                          "removed": bool(current) and db_mod.is_removed(db, uuid, rel, current),
                          "accounts": sorted(a for a, e in g["accounts"].items() if not e.get("removed"))})
    fixes = path_fixes(db, current, current_items, cards, env.media_root) if current else []
    try:                                              # сборка 1: копии .cue — свои файлы в папке данных
        cuefix.refresh(env.data_dir, cards)
        mounted_now = {c["uuid"]: c["mount"] for c in cards}
        for f in fixes:                               # путь переводится на .cue, которому нужна копия, — сразу на неё
            m = mounted_now.get(f["uuid"])
            if m and f["rel"].lower().endswith(".cue"):
                orig = os.path.join(m, f["rel"])
                eff = cuefix.effective_rom(env.data_dir, f["uuid"], m, f["rel"])
                if eff != orig and not (UNSAFE & set(eff)):
                    f["set"] = {k: v.replace(orig, eff) for k, v in f["set"].items()}
        if current:
            fixes += cue_fixes(env, db, current, current_items, cards, skip={f["appid"] for f in fixes})
    except OSError as e:
        errors.append("cue: %s" % type(e).__name__)
    if save:
        if purged and os.path.isfile(env.db_path):  # этап 11: копия базы до уборки (только своя папка данных)
            shutil.copy2(env.db_path, os.path.join(env.data_dir, "db.before-purge-%d.json" % int(now)))
        db_mod.save(env.db_path, db)
    return {"current_account": current, "accounts": accounts, "cards": cards, "games": games,
            "plugin_hidden": sorted(db_mod.plugin_hidden(db, current)) if current else [],
            "created_current": sorted(db_mod.created(db, current)) if current else [],   # 0.3.24: окно «Скрытые игры»
            "unresolved_shortcuts": unresolved, "skipped_same_path": skipped_same_path, "errors": errors,
            "removed_now": removed_now, "path_fixes": fixes, "linked_same_game": linked, "merge": merge,
            "orphans": orphans, "purged": purged,
            "gone": gone_rep["removed"], "gone_ask": gone_rep["ask"],
            "tiles_remove": gone_mod.due(db, current, cards) if current else []}

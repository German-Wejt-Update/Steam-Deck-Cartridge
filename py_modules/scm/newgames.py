"""Шаг 6 (0.3.0): «Найдены новые игры» — что предложить и когда спрашивать. Только расчёт, без вызовов Steam.

Источники новых игр на вставленной карте: манифест (картридж) + распознавание по папкам (folders.scan).
Новая = ROM реально на карте, у ТЕКУЩЕГО аккаунта нет ярлыка на этот ROM (ни своего, ни SRM),
пользователь не удалял её ярлык сам и не отказывался от неё («снятые галочки» при «Добавить»).

Режим для карты (mode):
  none — «Больше не спрашивать для этой карты» (ответ "no" для карта+аккаунт);
  auto — добавить без вопроса: ответ "yes" для карты, или семейный режим ВКЛ (своя карта;
         чужая — только если ещё и «Спрашивать про чужие карты» ВЫКЛ);
  ask  — показать окно (в игре — только уведомление; окно — после выхода из игры / из меню плагина).
Своя карта: без чужого манифеста И в базе есть ярлыки этого Дека на её ROM. Иначе — чужая (недоверенная).
«Не сейчас» без «больше не спрашивать» = отложить до следующей вставки этой карты (snooze, только в памяти).
"""
from . import accounts as acc_mod
from . import cards as cards_mod
from . import cuefix
from . import db as db_mod
from . import emulators
from . import emupick
from . import folders
from . import manifest as mf
from . import reconcile

MAX_DECLINED = 5000


def is_own(manifest, db, uuid, deck_id) -> bool:
    """Своя карта: картридж этой Деки (deck_id), уже известный базе. 0.4.0 (владелец 13.12.2026, замечание тестера):
    и картридж этой Деки, которого в базе нет (карту переформатировали — номер новый, манифест вернули из резервной
    копии, card_uuid в нём старый), — тоже своя, без лишних вопросов. Номер карты в манифесте для этого не важен."""
    if mf.is_foreign(manifest, deck_id):
        return False
    known = any(any(not e.get("removed") for e in g["accounts"].values())
                for g in db["cards"].get(uuid, {}).get("games", {}).values())
    return known or bool(manifest)


def candidates(backend, card, account, db=None, scan=None, cards=None, with_removed=False):
    """Все игры карты, которые можно предложить текущему аккаунту (уже отфильтрованные), с эмулятором/причинами.
    0.3.26 (владелец 13.12.2026): игры, чью плитку пользователь удалил сам (removed), — отдельно: removed_count всегда,
    в games — только при with_removed (окно «Найден картридж»: без галочки, «удалена вами»). В offers и
    автодобавление они не попадают никогда — вернуть можно только явной галочкой в окне."""
    db = db if db is not None else db_mod.load(backend.env.db_path)
    mount, uuid = card["mount"], card["uuid"]
    m, _errors = mf.read(mount)
    own = is_own(m, db, uuid, backend.settings.data["deck_id"])
    # 0.3.2: одна игра = один ключ (folders.game_key): .cue из папки и .bin.ecm из картриджа — одна игра.
    # Картридж важнее (его файл реально запускал владелец), из папок — только игры, которых в картридже нет.
    by_key = {}
    for g in (m or {}).get("games", []):                       # картридж: имя/эмулятор/обложки владельца
        by_key.setdefault(folders.game_key(g["rom"]), dict(g, source="manifest"))
    sc = (scan or folders.scan_cached)(mount)
    for g in sc["games"]:
        # 0.3.24: ПК-игра — обложки с накопителя (Proton/PC/Covers/<игра>/), как у картриджа; у остальных папок их нет
        by_key.setdefault(folders.game_key(g["rom"]), dict(g, art=g.get("art") or {} if g.get("system") == "pc" else {},
                                                         emulator=None, source="folder"))
    # 0.3.24, CORE_LOGIC §5 (А): в папке ПК-игры запускаем .exe, уже выбранный картриджем или рабочей плиткой любого
    # аккаунта (и в подпапке, и в папке с 2+ .exe). Разные выборы в одной папке — не угадываем (строка в панели).
    pc_ch, pc_conf = folders.pc_choices(mount, (m or {}).get("games", []), db["cards"].get(uuid, {}).get("games", {}))
    for k in [k for k, g in by_key.items() if g.get("system") == "pc"]:
        f = folders.pc_folder(by_key[k]["rom"])
        if f is None or f in pc_conf or (f in pc_ch and pc_ch[f] != by_key[k]["rom"]):
            del by_key[k]
        elif by_key[k]["source"] == "manifest":
            by_key[k] = dict(by_key[k], art=folders.pc_art(mount, f), emulator=None)   # обложки ПК — Proton/PC/Covers
    for f, rel in sorted(pc_ch.items()):
        if folders.game_key(rel) not in by_key:
            by_key[folders.game_key(rel)] = {"name": f[:mf.MAX_NAME], "system": "pc", "rom": rel,
                                             "art": folders.pc_art(mount, f), "emulator": None, "source": "folder"}
    found = {g["rom"]: g for g in by_key.values()}
    declined = {folders.game_key(r) for r in backend.settings.declined(uuid, account)}
    kw = backend._emu_kw()
    cards = cards_mod.env_cards(backend.env) if cards is None else cards
    items = backend._vdf_items(account)                         # 0.3.6: один раз, а не на каждую игру
    if account:                                                 # 0.4.0: снятые «Забыть и добавить заново» — их нет
        from . import gone as gone_mod
        skip = gone_mod.ignored(db, account)
        items = [sc for sc in items if sc.get("appid") not in skip] if skip else items
    # этап 11 (CORE_LOGIC §5): «у аккаунта уже есть ярлык на эту игру» — одно правило reconcile.game_shortcut, на
    # любом накопителе (вставленном или нет); бывший elsewhere_keys (только вставленные) в него вошёл.
    idx = reconcile.shortcut_index(db, account)
    out, removed = [], []
    for rom, g in sorted(found.items()):
        if folders.game_key(rom) in declined:
            continue
        gone = backend.game_removed(account, uuid, rom, db, idx)
        if backend.existing_shortcut(account, uuid, rom, db, items, cards, idx) is not None:
            continue
        if gone and not with_removed:
            removed.append(rom)
            continue
        ambiguous = reconcile.game_shortcut(db, account, uuid, rom, idx)["ambiguous"]
        known = db["cards"].get(uuid, {}).get("games", {}).get(rom)
        if known and known.get("name") and (g["source"] == "folder" or g.get("system") == "pc"):
            g["name"] = known["name"]                          # имя, которое дал другой аккаунт / SRM / пользователь (ПК)
        if g.get("system") == "pc":                            # 0.3.26 (§5): имя, данное Steam по .exe, → имя папки
            g["name"] = db_mod.pc_default_name(rom, g.get("name"))
        others = sorted(a for a, e in (known or {}).get("accounts", {}).items()
                        if a != str(account) and not e.get("removed"))
        shortcut = emulators.shortcut_for(g, mount, rom_abs=cuefix.effective_rom(backend.env.data_dir, uuid, mount, rom),
                                          **kw)
        why = emulators.explain(g, **kw)
        out.append({"name": g["name"], "system": g["system"], "rom": rom, "art": g.get("art") or {},
                    "source": g["source"], "known_by_other_account": bool(others), "shortcut": shortcut,
                    "needs_emulator": shortcut is None, "emulator": why["emulator"], "missing": why["missing"],
                    "install_only": why["install_only"], "existing_appid": None, "removed": bool(gone),
                    "ambiguous": ambiguous})   # тот же путь на другом накопителе, другой размер — спросить
        if gone:
            removed.append(rom)
    return {"uuid": uuid, "label": card["label"], "foreign": not own, "manifest": bool(m), "games": out,
            "removed_count": len(removed),
            "truncated": sc["truncated"],
            "needs": emulators.summary([{"name": x["emulator"] and emulators.EMULATORS[x["emulator"]]["name"] or "?",
                                         "missing": x["missing"]} for x in out])}


def forgot_pending(settings, uuid, account) -> bool:
    """0.4.0: накопитель забыт («Забыть накопитель»), а на этом аккаунте игры с него ещё не добавлены снова."""
    f = settings.data.get("forgotten", {})
    return uuid in f and str(account) not in f[uuid]


def forgot_done(settings, uuid, account) -> bool:
    """0.4.0 (решение владельца 14.12.2026, CORE_LOGIC §7): пометку «забыт» для аккаунта снимает ТОЛЬКО окно «Найден
    картридж», когда оно полностью закончило и что-то добавило (api.forgot_done). Не по первой появившейся плитке:
    пока окно открыто и добавляет, семейный режим этот накопитель не трогает (иначе — гонка «уже в библиотеке»)."""
    f = settings.data.get("forgotten", {})
    if uuid not in f or str(account) in f[uuid]:
        return False
    f[uuid].append(str(account))
    settings.save()
    return True


def mode(settings, uuid, account, foreign) -> str:
    ans = settings.answer(uuid, account)
    if ans == "no":
        return "none"
    if ans == "yes":
        return "auto"
    fam = settings.data["family"]
    if foreign:
        return "auto" if fam and not settings.data["ask_foreign"] else "ask"
    return "auto" if fam else "ask"


# 0.3.21 (решение пользователя 05.12.2026): «не сейчас» — своё у каждого аккаунта Steam; до следующей вставки.
def snooze_key(uuid, account):
    return "%s\n%s" % (uuid, account or "")


def snooze_uuid(key):
    return key.split("\n", 1)[0]


def offers(backend, scan=None):
    """Для состояния фронтенда: по каждой вставленной карте — сколько новых игр можно добавить и режим.
    [{uuid, label, foreign, mode, count, needs}] — только карты, где есть что предложить или чего не хватает."""
    acc = acc_mod.current_account(backend.env.steam_root)
    if not acc:
        return []
    cards = cards_mod.env_cards(backend.env)
    now = {c["uuid"]: c.get("mount_id", "") for c in cards}
    for k in [k for k, mid in backend.snoozed.items() if now.get(snooze_uuid(k)) != mid]:
        del backend.snoozed[k]                                 # вынули / вставили заново → «не сейчас» не действует
    later_all = getattr(backend, "later", {})
    for k in [k for k, (mid, _keys) in later_all.items() if now.get(snooze_uuid(k)) != mid]:
        del later_all[k]                                       # 0.3.19: то же для снятых галочек
    snoozed = {snooze_uuid(k) for k in backend.snoozed if k == snooze_key(snooze_uuid(k), acc)}   # 0.3.21: этого аккаунта
    quiet = getattr(backend, "quiet", {})                      # 0.4.0 «Забыть накопитель» вставленного: до следующей вставки
    for u in [u for u, mid in quiet.items() if now.get(u) != mid]:
        del quiet[u]
    cards = [c for c in cards if c["uuid"] not in quiet]       # ни окна, ни автодобавления, ни «Новые игры»
    db = db_mod.load(backend.env.db_path)
    out = []
    backend.last_removed = {}                                  # 0.3.26: «Удалённые вами: N → вернуть» в панели
    for c in cards:
        r = candidates(backend, c, acc, db, scan, cards)
        if r["removed_count"]:
            backend.last_removed[c["uuid"]] = r["removed_count"]
        if not r["games"]:
            continue
        # 0.3.3: игры, которые ждали эмулятор («нет эмулятора»), когда он появился, — только с подтверждения:
        # отдельное предложение mode "ask" (emu_ready), даже в семейном режиме. Остальное — как раньше.
        was_waiting = emupick.waiting(backend.settings, c["uuid"], acc)
        emupick.update_waiting(backend.settings, c["uuid"], acc, r["games"], folders.game_key)
        # этап 11 (§2): «та же игра или другая?» не угадываем — такие игры только с подтверждения (обычное окно)
        # 0.3.19 (решение пользователя 04.12.2026): снятая в окне игра — «не сейчас» до следующей вставки ЭТОГО
        # накопителя при ЛЮБОМ режиме: и семейный режим (auto) её в эту вставку не добавляет. Она остаётся в панели
        # («Новые игры: N → Добавить», режим snoozed), автодобавление и окно её не трогают.
        held_keys = later_all.get(snooze_key(c["uuid"], acc), ("", set()))[1]
        held = [g for g in r["games"] if g["shortcut"] and folders.game_key(g["rom"]) in held_keys]
        games_now = [g for g in r["games"] if folders.game_key(g["rom"]) not in held_keys]
        unsure = [g for g in games_now if g["shortcut"] and g["ambiguous"]]
        sure = [g for g in games_now if not g["ambiguous"]]
        addable = [g for g in sure if g["shortcut"] and folders.game_key(g["rom"]) not in was_waiting]
        ready = [g for g in sure if g["shortcut"] and folders.game_key(g["rom"]) in was_waiting]
        md = mode(backend.settings, c["uuid"], acc, r["foreign"])
        # 0.4.0 (тестер 0.4.0, п. 7): забытый накопитель — при следующей вставке окно «Найден картридж», и в семейном
        # режиме (автодобавление по тому же набору игр фронтенд в этом сеансе уже делал и повторно не запускал)
        if forgot_pending(backend.settings, c["uuid"], acc) and md == "auto":
            md = "ask"
        if md == "ask" and c["uuid"] in snoozed:              # только эта же вставка и этот аккаунт (см. выше)
            md = "snoozed"
        asked = emupick.asked(backend.settings, c["uuid"], acc)
        out.append({"uuid": c["uuid"], "label": c["label"], "foreign": r["foreign"], "mode": md,
                    "mount_id": c.get("mount_id", ""),   # 0.3.8: новая вставка → окно «Найдены новые игры» снова
                    "count": len(addable), "roms": [g["rom"] for g in addable][:mf.MAX_GAMES], "needs": r["needs"],
                    "emu_prompt": emupick.prompt_needed(r["games"], asked, folders.game_key),
                    "waiting": emupick.waiting_list(r["games"])[:mf.MAX_GAMES]})
        if ready:
            md2 = md if md in ("none", "snoozed") else ("snoozed" if c["uuid"] in snoozed else "ask")
            out.append({"uuid": c["uuid"], "label": c["label"], "foreign": r["foreign"], "mode": md2,
                        "mount_id": c.get("mount_id", ""), "count": len(ready), "roms": [g["rom"] for g in ready][:mf.MAX_GAMES], "needs": [],
                        "emu_ready": True, "emu_prompt": [], "waiting": []})
        if unsure:
            md3 = md if md in ("none", "snoozed") else ("snoozed" if c["uuid"] in snoozed else "ask")
            out.append({"uuid": c["uuid"], "label": c["label"], "foreign": r["foreign"], "mode": md3,
                        "mount_id": c.get("mount_id", ""), "count": len(unsure),
                        "roms": [g["rom"] for g in unsure][:mf.MAX_GAMES], "needs": [],
                        "ambiguous": True, "emu_prompt": [], "waiting": []})
        if held:
            out.append({"uuid": c["uuid"], "label": c["label"], "foreign": r["foreign"],
                        "mode": "none" if md == "none" else "snoozed",
                        "mount_id": c.get("mount_id", ""), "count": len(held),
                        "roms": [g["rom"] for g in held][:mf.MAX_GAMES], "needs": [],
                        "held": True, "emu_prompt": [], "waiting": []})
    return out

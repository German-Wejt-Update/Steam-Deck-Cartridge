"""Методы для экранов плагина (без Decky, чтобы тестировать). main.py лишь пробрасывает их фронтенду.

Make    — «Сделать картридж»: предпросмотр и запись манифеста + обложек на СВОЮ вставленную карту.
Prompt  — «Чужая карта»: игры из манифеста (только с ROM на карте) + чем запускать на ЭТОМ Деке; ответ запоминается.
Migrate — «Первый запуск»: какие уже скрытые в Steam игры — с карт (их можно доверить плагину), остальные не трогаем.
"""
import collections
import json
import os
import threading
import time

from . import accounts as acc_mod
from . import cards as cards_mod
from . import covers
from . import cuefix
from . import db as db_mod
from . import drives
from . import gamefiles
from . import mover
from . import emulators
from . import emupick
from . import folders
from . import manifest as mf
from . import newgames
from . import reconcile
from . import sgdb
from .settings import Settings
from .shortcuts import read_shortcuts, VdfError


SLOT_GRACE = 60          # с: столько ждём, пока SteamOS проверит (e2fsck) и смонтирует карту
NO_PART_GRACE = 8        # с: диск без разделов дольше этого — ядро карту не прочитало


class Backend:
    def __init__(self, env, settings: Settings = None, emu_kw=None):
        self.env = env
        self.settings = settings or Settings(env.data_dir)
        self.emu_kw = emu_kw or {}
        self.writing = False                     # идёт запись на карту (make_write)
        self._write_lock = threading.Lock()
        self._slot_seen = {}                     # dev → когда впервые замечена несмонтированной (monotonic)
        # «Не сейчас» / «Назад»: {карта: ID монтирования} — не спрашивать только в ЭТУ вставку (0.3.8: по номеру
        # вставки, а не по наличию карты — быстрое вынуть/вставить между сверками тоже сбрасывает)
        # 0.3.21 (решение пользователя 05.12.2026): «не сейчас» и снятые галочки — СВОИ у каждого аккаунта,
        # ключ snooze_key(карта, аккаунт); действуют до следующей вставки (ID монтирования), как раньше.
        self.snoozed = {}                        # {snooze_key: ID монтирования}
        self.quiet = {}                          # 0.4.0: {uuid: ID монтирования} — «Забыть» вставленного: в эту вставку не предлагать
        self.later = {}                          # 0.3.19: {snooze_key: (ID монтирования, {ключи игр})} — снятые галочки
        self.last_offers = None                  # последний расчёт «Найдены новые игры» (на каждой сверке)
        self.last_pc_unclear = {}                # 0.3.24: ПК-игры «непонятно, что запускать» (на каждой сверке)
        self.last_removed = {}                   # 0.3.26: {uuid: игр «удалена вами»} — кнопка в панели
        self.move_job = None                     # 0.3.24: идущий / последний перенос «Менеджера игр»
        self.delete_plans = {}                   # 0.3.24: токен → план удаления (двухшаговое удаление)
        self.clock = time.monotonic
        self._claims = {}                        # 0.3.2: (аккаунт, карта, ключ игры) → (token, время): «создаю ярлык»
        self._claim_lock = threading.Lock()
        self._claim_seq = 0
        self.art_tried = {}                      # 0.3.2: (аккаунт, appid, вид, источник) → время попытки (обложки)

    def slots_pending(self):
        """Вставленные, но не смонтированные карты (наблюдение 29.11.2026: e2fsck SteamOS ~11 с; vfat SteamOS
        не монтирует; карта, которую ядро не прочитало). Состояния:
          checking     — ждём SteamOS (fsck + монтирование), до SLOT_GRACE с;
          not_mounted  — раздел есть, но SteamOS его так и не смонтировал (fstype — для подсказки);
          unreadable   — диск без разделов дольше NO_PART_GRACE с: переставить карту."""
        now = self.clock()
        cur = cards_mod.unmounted_slots(self.env.sys_block, self.env.mountinfo, self.env.udev_data)
        self._slot_seen = {s["dev"]: self._slot_seen.get(s["dev"], now) for s in cur}
        out = []
        for s in cur:
            age = now - self._slot_seen[s["dev"]]
            if s["kind"] == "system":
                state = "system"                         # 0.3.9: загрузочный носитель ОС — сразу, без ожидания
            elif s["kind"] == "no_partition":
                state = "unreadable" if age >= NO_PART_GRACE else "checking"
            else:
                state = "not_mounted" if age >= SLOT_GRACE else "checking"
            out.append({"dev": s["dev"], "state": state, "fstype": s["fstype"], "label": s["label"],
                        "seconds": int(age), "reason": s.get("reason", ""), "bus": s.get("bus", "")})
        return out

    # --- общее
    def _card(self, uuid):
        for c in cards_mod.env_cards(self.env):
            if c["uuid"] == uuid:
                return c
        raise ValueError("card not mounted")

    def _account(self):
        acc = acc_mod.current_account(self.env.steam_root)
        if not acc:
            raise ValueError("no account")
        return acc

    def cards_info(self):
        """Для главного экрана: карты + своя/чужая + нужно ли спросить."""
        acc = acc_mod.current_account(self.env.steam_root)
        out = []
        for c in cards_mod.env_cards(self.env):
            m, _ = mf.read(c["mount"])
            foreign = mf.is_foreign(m, self.settings.data["deck_id"])
            new_count = 0
            if self.last_offers is not None:         # 0.3.0: по расчёту «новых игр» (манифест + папки)
                # 0.3.8: панель — «Новые игры: N → Добавить» (в т.ч. после «Назад»/«Не сейчас» в окне)
                new_count = sum(o["count"] for o in self.last_offers
                                if o["uuid"] == c["uuid"] and o["mode"] in ("ask", "snoozed"))
                ask = new_count > 0
            else:
                ask = bool(m) and foreign and acc is not None and self.settings.answer(c["uuid"], acc) is None \
                    and self.settings.data["ask_foreign"]
            out.append({"uuid": c["uuid"], "label": c["label"], "manifest": bool(m), "foreign": foreign,
                        "games_on_card": len(m["games"]) if m else 0, "ask": ask, "new_count": new_count,
                        # 0.3.26 (владелец 13.12.2026): «Удалённые вами: N → вернуть» — окно открывается только кнопкой
                        "removed_count": getattr(self, "last_removed", {}).get(c["uuid"], 0),
                        "bus": c.get("bus", ""), "approved": True,
                        "pc_unclear": self.last_pc_unclear.get(c["uuid"], []),
                        **disk_usage(c["mount"])})
        for d in self.drives_pending():              # 0.3.18: внешний без согласия — в панели, но не картридж
            out.append({"uuid": d["uuid"], "label": d["label"], "manifest": False, "foreign": False,
                        "games_on_card": 0, "ask": False, "new_count": 0, "bus": "usb", "approved": False,
                        "total": d["total"], "used": d["used"]})
        return out

    # --- 0.3.18: внешние накопители — согласие (CORE_LOGIC §3 «решения Деки», §4 «накопитель одобрен»)
    def drives_pending(self):
        """Вставленные внешние накопители без согласия: [{uuid, label, mount_id, games, total, used}].
        Только чтение (статистика ФС + список игр из кэша сканирования); на накопитель ничего не пишется."""
        _, waiting = drives.split(cards_mod.env_cards(self.env, approved_only=False), self.env.data_dir)
        out = []
        for c in waiting:
            try:
                n = sum(self._card_systems(c).values())
            except OSError:
                n = 0
            out.append({"uuid": c["uuid"], "label": c["label"], "mount_id": c.get("mount_id", ""), "games": n,
                        **disk_usage(c["mount"])})
        return out

    def drive_approve(self, uuid):
        """«Использовать как картридж»: согласие на ЭТОТ накопитель — навсегда, для всех аккаунтов.
        Эта вставка — «не сейчас» для автодобавления: окно «Найден картридж» фронтенд открывает сам, сразу."""
        c = next((x for x in cards_mod.env_cards(self.env, approved_only=False) if x["uuid"] == uuid), None)
        if c is None:
            raise ValueError("card not mounted")
        if not drives.is_external(c):
            return {"ok": True, "new": False}
        new = drives.approve(self.env.data_dir, uuid)
        self.snoozed[newgames.snooze_key(uuid, acc_mod.current_account(self.env.steam_root))] = c.get("mount_id", "")
        return {"ok": True, "new": new}

    # --- «Сделать картридж»
    def make_preview(self, uuid):
        c, acc = self._card(uuid), self._account()
        db = db_mod.load(self.env.db_path)
        allg = mf.card_games(db, uuid, acc, c["mount"], self._shortcuts(acc))
        # шаг 4: «эмулятор не поддерживается: <имя exe>» — такие игры в картридж не попадают
        unsupported = [{"name": g["name"], "exe": g["unsupported"]} for g in allg if g["unsupported"]]
        games = [g for g in allg if not g["unsupported"]]
        for g in games:
            g["art"] = sorted(mf.find_art(self.env.steam_root, acc, g["appid"]))
            del g["appid"], g["unsupported"]
        return {"label": c["label"], "games": games, "with_art": sum(1 for g in games if g["art"]),
                "systems": sorted({g["system"] for g in games}), "unsupported": unsupported,
                "external": drives.is_external(c)}          # 0.3.20: подписи «накопитель», а не «карта»

    def _shortcuts(self, account):
        """{appid: ярлык} аккаунта из shortcuts.vdf (только чтение). Ошибка чтения → {} (эмулятор не определён)."""
        path = acc_mod.shortcuts_path(self.env.steam_root, account)
        try:
            items = reconcile.read_items(self.env, path, db_mod.load(self.env.db_path), cards_mod.env_cards(self.env)) if os.path.isfile(path) else []
        except (OSError, VdfError):
            return {}
        return {sc["appid"]: sc for sc in items}

    def make_write(self, uuid, rels, with_art=True, sgdb_missing=False):
        """Единственная запись на карту — только по кнопке. Пока идёт — writing=True (панель: «не вынимай»)."""
        with self._write_lock:
            if self.writing or self.moving():
                raise ValueError("busy")
            self.writing = True
        try:
            c, acc = self._card(uuid), self._account()
            db = db_mod.load(self.env.db_path)
            manifest, files = mf.build(db, uuid, acc, c["mount"], self.env.steam_root, self.settings.data["deck_id"],
                                       set(rels), with_art, self._shortcuts(acc))
            if with_art and sgdb_missing:                # «Недостающие — найти на SteamGridDB»: скачать ДО записи
                self._sgdb_fill(manifest, files, c["mount"])
            written = mf.write(c["mount"], manifest, files)
            return {"games": len(manifest["games"]), "art": len(files), "written": written,
                    "external": drives.is_external(c)}             # 0.3.21: журнал панели — «drive»
        finally:
            self.writing = False

    # --- 0.3.24 «Менеджер игр» (CORE_LOGIC §7): файлы игр — ТОЛЬКО по команде пользователя в этом окне
    def moving(self):
        j = self.move_job
        return bool(j and j["state"] in ("copy", "install"))

    def _approved(self, uuid):
        c = self._card(uuid)                         # только одобренные (картриджи); внутренний диск сюда не попадает
        return c

    def _running(self, uuid, u, running_appid):
        """Игра запущена: Steam сообщил её AppID (любая плитка любого аккаунта на этот путь) или её файлы открыты."""
        rid = int(running_appid or 0)
        if rid:
            games = db_mod.load(self.env.db_path)["cards"].get(uuid, {}).get("games", {})
            for rel in u["files"]:
                for a in (games.get(rel) or {}).get("accounts", {}).values():
                    if isinstance(a, dict) and (a.get("appid") == rid or rid in a.get("dups", [])):
                        return True
        c = self._card(uuid)
        return mover.open_by_process([os.path.join(c["mount"], t) for t in u["tops"]])

    def _manager_games(self, c):
        """0.3.24 (владелец 12.12.2026): игры накопителя для «Менеджера» — по тому же правилу, что и сверка
        (CORE_LOGIC §5): ПК-игра с .exe, выбранным плиткой любого аккаунта или картриджем (в подпапке, в папке с 2+
        .exe), — тоже игра; разные выборы в одной папке — не угадываем, такой папки в списке нет."""
        games = folders.scan(c["mount"])["games"]
        m, _ = mf.read(c["mount"])
        ch, conf = folders.pc_choices(c["mount"], (m or {}).get("games", []),
                                      db_mod.load(self.env.db_path)["cards"].get(c["uuid"], {}).get("games", {}))
        out = []
        for g in games:
            f = folders.pc_folder(g["rom"]) if g.get("system") == "pc" else None
            if f is not None and (f in conf or (f in ch and ch[f] != g["rom"])):
                continue
            out.append(g)
        have = {g["rom"] for g in out}
        for f, rel in sorted(ch.items()):
            if rel not in have:                                   # выборы и конфликты не пересекаются
                out.append({"name": f[:mf.MAX_NAME], "system": "pc", "rom": rel, "art": folders.pc_art(c["mount"], f)})
        return out

    def manager_list(self, uuid):
        """Игры накопителя (только Emulation/roms и Proton/PC/Games) с размером; недоступные — с причиной.
        Открытие окна убирает остатки прерванных переносов в .cartridge/moving/ (ответ 7) — если перенос не идёт."""
        c = self._approved(uuid)
        cleaned = 0 if self.moving() else mover.cleanup_all(c["mount"])
        games_found = self._manager_games(c)
        known = db_mod.load(self.env.db_path)["cards"].get(uuid, {}).get("games", {})
        others = [x for x in cards_mod.env_cards(self.env) if x["uuid"] != uuid]
        out = []
        for g in games_found:
            e = {"rel": g["rom"], "name": (known.get(g["rom"]) or {}).get("name") or g["name"], "system": g["system"]}
            if g["system"] == "pc":                          # 0.3.26 (§5): имя ПК-игры — папка, если имя дал Steam по .exe
                e["name"] = db_mod.pc_default_name(g["rom"], e["name"])
            try:
                u = gamefiles.unit(c["mount"], g["rom"], games_found)
                e.update(size=u["size"], files=len(u["files"]))
                # 0.3.24 (владелец 12.12.2026): игра уже есть на том накопителе — туда ни перенос, ни копия (поверх — никогда)
                e["exists_on"] = [x["uuid"] for x in others if any(mover.taken(x["mount"], t) for t in u["tops"])]
            except gamefiles.Unclear as x:
                e["unclear"] = str(x)
            except OSError:
                e["unclear"] = "read"
            out.append(e)
        out.sort(key=lambda e: e["name"].lower())
        targets = [{"uuid": x["uuid"], "label": x["label"], "free": mover.free_bytes(x["mount"]),
                    "external": drives.is_external(x)}
                   for x in others]
        return {"uuid": uuid, "label": c["label"], "external": drives.is_external(c), "games": out,
                "used": sum(e.get("size", 0) for e in out),
                "targets": targets, "observe": bool(self.settings.data["observe"]), "cleaned": cleaned,
                "busy": self.writing or self.moving()}

    def manager_copy(self, uuid, rels, dst_uuid, running_appid=0):
        """0.3.24 «Копировать» (эскиз владельца 12.12.2026): как «Перенести» — копия во временную папку → сверка
        sha256 → на место, записи картриджа дописываются на КУДА, — но исходник НЕ удаляется."""
        return self.manager_move(uuid, rels, dst_uuid, running_appid, copy=True)

    def manager_move(self, uuid, rels, dst_uuid, running_appid=0, copy=False):
        """«Перенести» выбранные игры: все проверки — сразу (место — на все вместе), копирование — в фоне,
        по одной игре (manager_status). Сбой — текущая игра цела на ОТКУДА, следующие не начинаются."""
        if self.settings.data["observe"]:
            raise ValueError("observe")
        rels = [rels] if isinstance(rels, str) else list(rels)
        if not rels:
            raise ValueError("empty")
        with self._write_lock:
            if self.writing or self.moving():
                raise ValueError("busy")
            src, dst = self._approved(uuid), self._approved(dst_uuid)
            if src["uuid"] == dst["uuid"]:
                raise ValueError("same")
            games_found = self._manager_games(src)
            units = []
            for rel in rels:
                try:
                    u = gamefiles.unit(src["mount"], rel, games_found)
                except gamefiles.Unclear as x:
                    raise ValueError("unclear:" + str(x))
                if self._running(uuid, u, running_appid):
                    raise ValueError("running")
                units.append(u)
            together = {"tops": [t for u in units for t in u["tops"]], "size": sum(u["size"] for u in units)}
            try:
                mover.check(dst["mount"], together)
            except mover.MoveError as x:
                raise ValueError(str(x))
            job = {"id": os.urandom(6).hex(), "state": "copy", "done": 0, "total": together["size"], "error": "",
                   "rels": rels, "moved": 0, "from": uuid, "to": dst_uuid, "cancel": False,
                   "mode": "copy" if copy else "move"}
            self.move_job = job
        threading.Thread(target=self._move_run, args=(job, src, dst, units), daemon=True).start()
        return {"ok": True, "id": job["id"], "total": together["size"]}

    def _move_run(self, job, src, dst, units):
        stage = None
        base = 0
        try:
            for i, u in enumerate(units):
                stage = mover.stage_dir(dst["mount"], "%s-%d" % (job["id"], i))
                mover.copy_verify(src["mount"], stage, u, lambda: job["cancel"],
                                  lambda n, b=base: job.__setitem__("done", b + n))
                if job["cancel"]:
                    raise mover.MoveError("cancelled")
                job["state"] = "install"
                mover.install(dst["mount"], stage, u)
                job["installed"] = True
                try:
                    self._move_manifest(src, dst, set(u["files"]))
                except (OSError, ValueError):
                    job["manifest_error"] = True         # игра перенесена; записи картриджа не перенеслись
                if job.get("mode") != "copy":                # «Копировать» — исходник остаётся
                    mover.remove_files(src["mount"], u["files"], u["dirs"])
                mover.cleanup_stage(dst["mount"], stage)
                stage = None
                job["moved"] += 1
                base += u["size"]
                job["state"] = "copy"
            job["state"] = "done"
        except mover.MoveError as x:
            job["state"], job["error"] = ("cancelled" if str(x) == "cancelled" else "failed"), str(x)
        except OSError as x:
            job["state"], job["error"] = "failed", type(x).__name__
        finally:
            if stage:
                try:
                    mover.cleanup_stage(dst["mount"], stage)
                except OSError:
                    pass
            if job["state"] in ("copy", "install"):
                job["state"] = "failed"
            folders._cache.clear()
            cb = getattr(self, "on_files_changed", None)
            if cb:
                cb(job)

    def _move_manifest(self, src, dst, files):
        """Записи и обложки перенесённых игр из .cartridge ОТКУДА → .cartridge КУДА (ответ 5: создаём .cartridge
        на КУДА только ради них). КУДА — картридж другой Деки → не трогаем."""
        sm, _ = mf.read(src["mount"])
        moved = [g for g in (sm or {}).get("games", []) if g["rom"] in files] if sm else []
        if not moved:
            return 0
        if mf.is_foreign(sm, self.settings.data["deck_id"]):
            return 0
        dm, _ = mf.read(dst["mount"])
        if dm and mf.is_foreign(dm, self.settings.data["deck_id"]):
            return 0
        games = {g["rom"]: g for g in (dm or {}).get("games", [])}
        arts = {}
        for g in moved:
            for kind, ap in g["art"].items():
                arts[ap] = os.path.join(src["mount"], ap)
            games[g["rom"]] = g
        out = []
        for g in games.values():
            e = {"name": g["name"], "system": g["system"], "rom": g["rom"], "art": g["art"]}
            if g.get("emulator"):
                e["emulator"] = g["emulator"]
            out.append(e)
        manifest = {"version": mf.VERSION, "deck_id": self.settings.data["deck_id"], "card_uuid": dst["uuid"],
                    "games": out}
        return mf.write(dst["mount"], manifest, arts)

    def _forget_deleted(self, c, rels):
        """0.3.26 (§7, а): «Удалить» в «Менеджере» — явная команда. Игры, чьих файлов больше нет (ENOENT), уходят
        из базы и с картриджа; их плитки всех аккаунтов (и чужие) — в очередь. Остальные не трогаем."""
        from . import gone as gone_mod
        cards = cards_mod.env_cards(self.env)
        gone_rels = [r for r in rels if gone_mod.absent(c["mount"], r) is True]
        if not gone_rels:
            return 0
        d = db_mod.load(self.env.db_path)
        gone_mod.backup_db(self.env, time.time())
        q = gone_mod.forget(d, c["uuid"], gone_rels, True, cards)
        db_mod.save(self.env.db_path, d)
        try:
            gone_mod.drop_from_cartridge(c["mount"], gone_rels, self.settings.data["deck_id"])
        except (OSError, ValueError):
            pass
        return len(q)

    # --- 0.4.0 вкладка «Обложки» (CORE_LOGIC §7 «Ручная обложка»)
    COVER_PREVIEW_MAX = 16 * 1024 * 1024               # превью в карточке — файл до 16 МБ (больше — только «есть»)

    def _drive_art(self, c, rel, m=None):
        """{вид: путь на накопителе} — обложки игры на накопителе: ПК — Proton/PC/Covers/<папка>, остальные — свой картридж."""
        if folders.is_pc(rel):
            return folders.pc_art(c["mount"], rel.split("/")[3])
        m = m if m is not None else mf.read(c["mount"])[0]
        for g in (m or {}).get("games", []):
            if g["rom"] == rel:
                return dict(g.get("art") or {})
        return {}

    def _cover_state(self, d, acc, c, rel, m=None):
        e = d["cards"].get(c["uuid"], {}).get("games", {}).get(rel) or {"accounts": {}}
        ent = e["accounts"].get(str(acc)) if acc else None
        removed = bool(isinstance(ent, dict) and ent.get("removed"))
        ids = db_mod.live_appids(ent) if ent and not removed else []
        appid = ids[0] if ids else None
        have = mf.find_art(self.env.steam_root, acc, appid) if appid else {}
        drive = self._drive_art(c, rel, m)
        src = db_mod.art_src(d, acc, appid) if appid else {}
        kinds = {}
        for k in covers.KINDS:
            if k in have:
                kinds[k] = "sgdb" if src.get(k) == "sgdb" else "user"
            elif k in drive:
                kinds[k] = "drive"
        return appid, removed, have, drive, kinds

    def covers_list(self, uuid):
        """Все игры вставленного накопителя: имя, система, какие из 4 видов обложек есть (в Steam текущего аккаунта
        или, если плитки нет, на накопителе). Только чтение."""
        c = self._approved(uuid)
        d = db_mod.load(self.env.db_path)
        acc = acc_mod.current_account(self.env.steam_root)
        m, _ = mf.read(c["mount"])
        known = d["cards"].get(uuid, {}).get("games", {})
        out = []
        for g in self._manager_games(c):
            rel = g["rom"]
            name = (known.get(rel) or {}).get("name") or g["name"]
            if g["system"] == "pc":
                name = db_mod.pc_default_name(rel, name)
            appid, removed, _h, _d, kinds = self._cover_state(d, acc, c, rel, m)
            out.append({"rel": rel, "name": name, "system": g["system"], "appid": appid, "removed": removed,
                        "kinds": kinds})
        out.sort(key=lambda e: (e["system"] == "pc", e["name"].lower()))
        return {"uuid": uuid, "label": c["label"], "external": drives.is_external(c), "games": out}

    def cover_card(self, uuid, rel):
        """Карточка игры: по каждому виду — источник и превью (base64, до COVER_PREVIEW_MAX), анимация, размер."""
        import base64
        c = self._approved(uuid)
        rel = mf.safe_rel(rel)
        d = db_mod.load(self.env.db_path)
        acc = acc_mod.current_account(self.env.steam_root)
        appid, removed, have, drive, kinds = self._cover_state(d, acc, c, rel)
        out = {}
        for k in covers.KINDS:
            path = have.get(k) or (os.path.join(c["mount"], drive[k]) if k in drive else None)
            item = {"src": kinds.get(k, "none")}
            if path:
                try:
                    info = covers.probe(path)
                    item.update(w=info["w"], h=info["h"], anim=info["anim"], size=info["size"])
                    if info["size"] <= self.COVER_PREVIEW_MAX:
                        with open(path, "rb") as f:
                            item["b64"] = base64.b64encode(f.read()).decode()
                        item["mime"] = {"png": "image/png", "jpg": "image/jpeg", "webp": "image/webp"}[info["type"]]
                except (OSError, ValueError):
                    pass
            out[k] = item
        return {"rel": rel, "appid": appid, "removed": removed, "kinds": out, "pc": folders.is_pc(rel),
                "foreign": bool((mf.read(c["mount"])[0] or {}).get("deck_id") not in (None, self.settings.data["deck_id"]))}

    def _cover_write_drive(self, c, rel, kind, data, ext):
        """Запись ручной обложки на накопитель (по команде пользователя во вкладке «Обложки», §7).
        ПК — Proton/PC/Covers/<папка>/<вид>.<ext> (другие файлы этого вида — заменяются); остальные — свой картридж
        (.cartridge/art + запись в манифест этой Деки; картридж другой Деки — не трогаем → ""). → путь файла на накопителе."""
        import hashlib
        mount = c["mount"]
        if folders.is_pc(rel):
            folder = rel.split("/")[3]
            d = mf.PC_COVERS + "/" + folder
            p = mount
            for part in d.split("/"):
                p = os.path.join(p, part)
                if os.path.islink(p):
                    raise ValueError("link")
            full = os.path.join(mount, d)
            os.makedirs(full, exist_ok=True)
            if not mf._inside(mount, full):
                raise ValueError("outside")
            mf._atomic_copy_bytes(data, os.path.join(full, "%s.%s" % (kind, ext)))
            for n in os.listdir(full):
                stem, e2 = os.path.splitext(n)
                if stem == kind and e2.lower().lstrip(".") != ext and os.path.isfile(os.path.join(full, n)) \
                        and not os.path.islink(os.path.join(full, n)):
                    os.remove(os.path.join(full, n))
            return "%s/%s.%s" % (d, kind, ext)
        m, _ = mf.read(mount)
        if m and mf.is_foreign(m, self.settings.data["deck_id"]):
            return ""
        games = [dict(g) for g in (m or {}).get("games", [])]
        entry = next((g for g in games if g["rom"] == rel), None)
        if entry is None:
            g0 = db_mod.load(self.env.db_path)["cards"].get(c["uuid"], {}).get("games", {}).get(rel) or {}
            entry = {"name": (g0.get("name") or os.path.basename(rel))[:mf.MAX_NAME], "system": mf.system_of(rel),
                     "rom": rel, "art": {}}
            games.append(entry)
        dst = "%s/%s_%s.%s" % (mf.ART, hashlib.sha1(rel.encode()).hexdigest()[:16], kind, ext)
        old = (entry.get("art") or {}).get(kind)
        entry["art"] = dict(entry.get("art") or {}, **{kind: dst})
        out = []
        for g in games:
            e = {"name": g["name"], "system": g["system"], "rom": g["rom"], "art": g.get("art") or {}}
            if g.get("emulator"):
                e["emulator"] = g["emulator"]
            out.append(e)
        manifest = {"version": mf.VERSION, "deck_id": self.settings.data["deck_id"], "card_uuid": c["uuid"], "games": out}
        mf.write(mount, manifest, {dst: data})
        if old and old != dst and mf.safe_rel(old) and old.startswith(mf.ART + "/"):
            full = os.path.join(mount, old)
            if mf._inside(mount, full) and os.path.isfile(full) and not os.path.islink(full):
                os.remove(full)
        return dst

    def cover_set(self, uuid, rel, kind, path, force=False):
        """«Выбрать файл»: проверка (картинка PNG/JPG/WebP/APNG, до 50 МБ, пропорции), запись на накопитель,
        отметка «ручная» (art_user). → для фронтенда: base64 и ext для Steam (WebP — как png), appid (нет плитки —
        None: только накопитель). Пропорции сильно не те и не force → {"ask": [w, h], "want": [W, H]}."""
        import base64
        if kind not in covers.KINDS:
            raise ValueError("kind")
        c = self._approved(uuid)
        rel = mf.safe_rel(rel)
        if not rel:
            raise ValueError("rel")
        info = covers.probe(str(path))
        folder = os.path.dirname(os.path.realpath(str(path)))
        if folder.startswith(os.path.expanduser("~")) and self.settings.data.get("cover_dir") != folder:
            self.settings.data["cover_dir"] = folder                  # «запоминать последнюю папку» (только своя)
            self.settings.save()
        want = covers.aspect_off(kind, info["w"], info["h"])
        if want and not force:
            return {"ask": [info["w"], info["h"]], "want": list(want)}
        with open(path, "rb") as f:
            data = f.read(covers.MAX_USER_ART + 1)
        if len(data) > covers.MAX_USER_ART or not mf.image_type(data):
            raise ValueError("notimage")
        ext = covers.ext_of(info)
        with self._write_lock:
            if self.writing or self.moving():
                raise ValueError("busy")
            self.writing = True
        try:
            on_drive = self._cover_write_drive(c, rel, kind, data, ext)
        finally:
            self.writing = False
        d = db_mod.load(self.env.db_path)
        if on_drive:
            db_mod.set_art_user(d, uuid, rel, kind, True)
        acc = acc_mod.current_account(self.env.steam_root)
        appid, removed, _h, _dr, _k = self._cover_state(d, acc, c, rel)
        db_mod.save(self.env.db_path, d)
        src = self._user_token(c["mount"], on_drive) if on_drive else "user:steam|%d" % len(data)
        return {"ok": True, "appid": appid, "removed": removed, "drive": bool(on_drive), "src": src, "anim": info["anim"],
                "w": info["w"], "h": info["h"], "b64": base64.b64encode(data).decode(),
                "ext": "png" if ext == "webp" else ext,
                "mime": {"png": "image/png", "jpg": "image/jpeg", "webp": "image/webp"}[info["type"]]}

    def cover_remove(self, uuid, rel, kind):
        """«Убрать»: файл вида с накопителя (ПК — Proton/PC/Covers/<папка>/<вид>.*; остальные — свой картридж),
        отметка «ручная». Обложку в Steam текущего аккаунта снимает фронтенд. → appid."""
        if kind not in covers.KINDS:
            raise ValueError("kind")
        c = self._approved(uuid)
        rel = mf.safe_rel(rel)
        mount = c["mount"]
        if folders.is_pc(rel):
            full = os.path.join(mount, mf.PC_COVERS, rel.split("/")[3])
            if os.path.isdir(full) and not os.path.islink(full) and mf._inside(mount, full):
                for n in os.listdir(full):
                    p = os.path.join(full, n)
                    if os.path.splitext(n)[0] == kind and os.path.isfile(p) and not os.path.islink(p):
                        os.remove(p)
        else:
            m, _ = mf.read(mount)
            if m and not mf.is_foreign(m, self.settings.data["deck_id"]):
                games = []
                drop = None
                for g in m["games"]:
                    art = dict(g.get("art") or {})
                    if g["rom"] == rel and kind in art:
                        drop = art.pop(kind)
                    e = {"name": g["name"], "system": g["system"], "rom": g["rom"], "art": art}
                    if g.get("emulator"):
                        e["emulator"] = g["emulator"]
                    games.append(e)
                if drop:
                    mf.write(mount, {"version": mf.VERSION, "deck_id": self.settings.data["deck_id"],
                                     "card_uuid": c["uuid"], "games": games}, {})
                    full = os.path.join(mount, drop)
                    if mf.safe_rel(drop) and drop.startswith(mf.ART + "/") and mf._inside(mount, full) \
                            and os.path.isfile(full) and not os.path.islink(full):
                        os.remove(full)
        d = db_mod.load(self.env.db_path)
        db_mod.set_art_user(d, uuid, rel, kind, False)
        acc = acc_mod.current_account(self.env.steam_root)
        appid = self._cover_state(d, acc, c, rel)[0]
        if appid and acc:
            db_mod.set_art_src(d, acc, appid, kind, "")
        db_mod.save(self.env.db_path, d)
        return {"ok": True, "appid": appid}

    COVER_STUDIO = "https://github.com/German-Wejt-Update/CoverStudio"

    def cover_info(self):
        """QR на Cover Studio и папка, с которой открывать выбор файла: последняя (если есть) → ~/Pictures → ~/Downloads."""
        from . import qr
        home = os.path.expanduser("~")
        start = self.settings.data.get("cover_dir") or ""
        if not (start and os.path.isdir(start) and os.path.realpath(start).startswith(home)):
            start = next((p for p in (os.path.join(home, "Pictures"), os.path.join(home, "Downloads")) if os.path.isdir(p)), home)
        return {"qr": ["".join(map(str, row)) for row in qr.encode(self.COVER_STUDIO)[0]], "url": self.COVER_STUDIO,
                "start": start}

    def art_applied(self, items):
        """Фронтенд поставил обложки в Steam текущего аккаунта: кто поставил (user / sgdb / card / family)."""
        acc = self._account()
        d = db_mod.load(self.env.db_path)
        n = 0
        for it in items or []:
            if isinstance(it, dict) and isinstance(it.get("appid"), int) and it.get("kind") in covers.KINDS \
                    and isinstance(it.get("src"), str) and (it["src"] in ("sgdb", "card", "family")
                                                             or it["src"].startswith("user:") and len(it["src"]) <= 2200):
                db_mod.set_art_src(d, acc, it["appid"], it["kind"], it["src"])
                n += 1
        db_mod.save(self.env.db_path, d)
        return n

    # --- 0.4.0 вкладка «Накопители»
    def drives_list(self):
        """Все накопители, которые знает плагин: вставлен ли, когда был последний раз, его игры (имя, система)."""
        d = db_mod.load(self.env.db_path)
        mounted = {c["uuid"]: c for c in cards_mod.env_cards(self.env)}
        out = []
        for u, meta in d["cards"].items():
            c = mounted.get(u)
            games, seen = [], set()
            # 0.4.0 (владелец, п. 6): считать, как «Менеджер», — одна игра = одна строка: Game.cue и Game.bin.ecm одной игры
            # (в базе могут быть обе записи с прежних версий) — одна игра (folders.game_key, CORE_LOGIC §5)
            for rel, g in sorted(meta["games"].items(), key=lambda x: (x[0].lower().endswith(".ecm"), x[0])):
                k = folders.game_key(rel)
                if k in seen:
                    continue
                # 0.4.0 (живая проверка 14.12): вставлен — только то, что на нём лежит, как в «Менеджере» (запись базы о
                # перенесённой / удалённой вручную игре не считается). Только чтение: одна проверка пути на игру.
                if c and not os.path.exists(os.path.join(c["mount"], rel)):
                    continue
                seen.add(k)
                pc = folders.is_pc(rel)
                name = db_mod.pc_default_name(rel, g.get("name")) if pc else (g.get("name") or os.path.basename(rel))
                games.append({"name": name[:mf.MAX_NAME], "system": "pc" if pc else mf.system_of(rel)})
            games.sort(key=lambda x: x["name"].lower())
            m = mf.read(c["mount"])[0] if c else None
            out.append({"uuid": u, "label": meta.get("label", ""), "mounted": bool(c),
                        "foreign": bool(m) and mf.is_foreign(m, self.settings.data["deck_id"]), "cartridge": bool(m),
                        "external": drives.is_external(c) if c else meta.get("bus") == "usb",
                        "last_seen": int(meta.get("last_seen") or 0), "count": len(games), "games": games[:200]})
        out.sort(key=lambda x: (not x["mounted"], x["label"].lower(), x["uuid"]))
        return out

    def drive_forget(self, uuid, again=False):
        """0.4.0 «Забыть накопитель» (вставленный или нет) и «Добавить заново» (again, только вставленный) — решение
        владельца 13.12.2026, эскизы 6–9, CORE_LOGIC §7. Стирает всё, что плагин знает о накопителе: база (gone.forget_drive),
        ответы окна, снятые галочки, «не сейчас», «скрыта вручную» его игр, источники обложек. Свои плитки — в очередь.
        Перед этим — копия базы. Файлы на накопителе не трогаются.
        «Забыть» вставленного — в эту вставку ничего не предлагаем (при следующей он новый); «Добавить заново» —
        предлагаем сразу («Найден картридж» открывает фронтенд)."""
        from . import gone as gone_mod
        uuid = str(uuid)
        mounted = {c["uuid"]: c for c in cards_mod.env_cards(self.env)}
        if again and uuid not in mounted:
            raise ValueError("unmounted")
        d = db_mod.load(self.env.db_path)
        gone_mod.backup_db(self.env, time.time())
        q, ids = gone_mod.forget_drive(d, uuid)
        db_mod.save(self.env.db_path, d)
        for k in ("answers", "declined"):
            self.settings.data.get(k, {}).pop(uuid, None)
        fg = self.settings.data.setdefault("forgotten", {})     # 0.4.0: следующая вставка — окно «Найден картридж»
        fg[uuid] = []
        while len(fg) > 200:
            fg.pop(next(iter(fg)))
        self.settings.save()
        for acc, s_ids in ids.items():
            self.settings.unkeep_hidden(acc, sorted(s_ids))
        for mem in (self.snoozed, self.later):
            for k in [k for k in mem if newgames.snooze_uuid(k) == uuid]:
                del mem[k]
        self.quiet.pop(uuid, None)
        if uuid in mounted and not again:
            self.quiet[uuid] = mounted[uuid].get("mount_id", "")
        if not again:                                   # согласие на внешний — тоже забыть (вставлен — когда вынут)
            if uuid in mounted:
                lst = self.settings.data.setdefault("revoke_later", [])
                if uuid not in lst:
                    lst.append(uuid)
                    self.settings.save()
            else:
                drives.revoke(self.env.data_dir, uuid)
        acc = acc_mod.current_account(self.env.steam_root)
        return {"ok": True, "tiles": len(q), "now": sorted(a for x, a in q if str(x) == str(acc))}

    def drive_reset(self, uuid):
        """«Добавить заново» — только вставленный: то же, что «Забыть», и сразу «Найден картридж»."""
        return self.drive_forget(uuid, again=True)

    def gone_answer(self, uuid, folder, remove):
        """0.3.26 (§7, в): окно «С накопителя пропали все игры (N)». «Нет» — до новой вставки не спрашиваем.
        «Убрать» — заново проверяем (вставлен, прочитан без ошибок, файлов нет) и убираем, как при тихой уборке."""
        from . import gone as gone_mod
        d = db_mod.load(self.env.db_path)
        cards = cards_mod.env_cards(self.env)
        c = next((x for x in cards if x["uuid"] == uuid), None)
        if not c or uuid not in d["cards"]:
            raise ValueError("unknown")
        folder = str(folder)
        meta = d["cards"][uuid]
        if not remove:
            no = meta.setdefault("gone_no", [])
            if folder not in no:
                no.append(folder)
            db_mod.save(self.env.db_path, d)
            return {"ok": True, "removed": 0}
        folders._cache.clear()
        res = gone_mod.find(d, c, folders.scan_cached(c["mount"]), cards)
        rels = res["ask"].get(folder, []) if res["ok"] else []
        if not rels:
            return {"ok": False, "removed": 0}
        gone_mod.backup_db(self.env, time.time())
        q = gone_mod.forget(d, uuid, rels, False, cards)
        db_mod.save(self.env.db_path, d)
        try:
            gone_mod.drop_from_cartridge(c["mount"], rels, self.settings.data["deck_id"])
        except (OSError, ValueError):
            pass
        return {"ok": True, "removed": len(rels), "tiles": len(q)}

    def gone_tiles_done(self, account, removed):
        """Фронтенд убрал плитки из очереди функцией Steam → из очереди и «скрыто плагином»."""
        from . import gone as gone_mod
        d = db_mod.load(self.env.db_path)
        gone_mod.done(d, str(account), [int(a) for a in removed or [] if isinstance(a, int)])
        db_mod.save(self.env.db_path, d)
        return True

    def manager_status(self):
        d = getattr(self, "delete_prog", None)
        if d:                                              # 0.3.24: идёт удаление — только для окна хода
            return {"state": d["state"], "rels": list(d["rels"]), "moved": d["moved"]}
        j = self.move_job
        if not j:
            return {"state": "none"}
        return dict({k: j[k] for k in ("id", "state", "done", "total", "error", "rels", "moved", "from", "to")},
                    mode=j.get("mode", "move"))

    def manager_cancel(self):
        j = self.move_job
        if j and j["state"] == "copy":
            j["cancel"] = True
        return {"ok": True}

    def manager_plan_delete(self, uuid, rels, running_appid=0):
        """Шаг 1 удаления: точный список файлов + токен. Удаляется только по этому токену и только этот список."""
        c = self._approved(uuid)
        games_found = self._manager_games(c)
        files, dirs, tops, size, units = [], [], [], 0, []
        for rel in rels:
            try:
                u = gamefiles.unit(c["mount"], rel, games_found)
            except gamefiles.Unclear as x:
                raise ValueError("unclear:" + str(x))
            if self._running(uuid, u, running_appid):
                raise ValueError("running")
            files += u["files"]
            dirs += u["dirs"]
            tops += u["tops"]
            size += u["size"]
            units.append((list(u["files"]), list(u["dirs"])))
        token = os.urandom(8).hex()
        self.delete_plans = {token: {"uuid": uuid, "mount_id": c.get("mount_id", ""), "rels": list(rels),
                                     "files": files, "dirs": dirs, "tops": tops, "units": units, "at": time.monotonic()}}
        return {"token": token, "files": len(files), "size": size, "tops": tops[:50], "games": len(rels)}

    def manager_delete(self, token, running_appid=0):
        """Шаг 2: только по токену шага 1 (5 мин, та же вставка накопителя), только его список файлов."""
        p = self.delete_plans.pop(str(token), None)
        self.delete_plans = {}
        if not p or time.monotonic() - p["at"] > 300:
            raise ValueError("token")
        with self._write_lock:
            if self.writing or self.moving():
                raise ValueError("busy")
            self.writing = True
        try:
            c = self._approved(p["uuid"])
            if c.get("mount_id", "") != p["mount_id"]:
                raise ValueError("token")
            u = {"files": p["files"], "tops": p["tops"]}
            if self._running(p["uuid"], u, running_appid):
                raise ValueError("running")
            # 0.3.24 окно хода удаления: те же файлы того же плана, по одной игре подряд → «N из M» (manager_status)
            prog = {"state": "delete", "rels": list(p["rels"]), "moved": 0}
            self.delete_prog = prog
            for f, d in p["units"]:
                mover.remove_files(c["mount"], f, d)
                prog["moved"] += 1
            folders._cache.clear()
            tiles = self._forget_deleted(c, p["rels"])
            return {"ok": True, "games": len(p["rels"]), "files": len(p["files"]), "tiles": tiles}
        finally:
            self.delete_prog = None
            self.writing = False

    # --- «Чужая карта»
    def foreign_games(self, uuid):
        c = self._card(uuid)
        m, errors = mf.read(c["mount"])
        if not m:
            return {"games": [], "errors": errors}
        acc = acc_mod.current_account(self.env.steam_root)
        d = db_mod.load(self.env.db_path)
        games = []
        kw = self._emu_kw()
        explained = []
        for g in m["games"]:
            sc = emulators.shortcut_for(g, c["mount"], rom_abs=cuefix.effective_rom(self.env.data_dir, uuid, c["mount"], g["rom"])
                                        if mf.safe_rel(g.get("rom")) else None, **kw)
            why = emulators.explain(g, **kw)
            explained.append(why)
            games.append({"name": g["name"], "system": g["system"], "rom": g["rom"], "shortcut": sc,
                          "needs_emulator": sc is None, "art": g["art"], "emulator": why["emulator"],
                          "missing": why["missing"], "install_only": why["install_only"],
                          "existing_appid": self.existing_shortcut(acc, uuid, g["rom"], d) if acc else None,
                          "removed": bool(acc) and self.game_removed(acc, uuid, g["rom"], d)})
        return {"label": c["label"], "games": games, "errors": errors[:20], "needs": emulators.summary(explained)}

    def _emu_kw(self):
        """Параметры поиска эмуляторов + СВОИ карты (лаунчеры EmuDeck — скрипты: с чужой карты не берём).
        Своя карта: смонтирована, нет чужого манифеста и в базе есть ярлыки этого Дека на её ROM."""
        man = emupick.manual(self.settings)                 # 0.3.3: ручной путь (только этот Дек) важнее автопоиска
        if "trusted_mounts" in self.emu_kw:
            return dict(self.emu_kw, manual=man)
        d = db_mod.load(self.env.db_path)
        own = []
        for c in cards_mod.env_cards(self.env):
            m, _ = mf.read(c["mount"])
            if newgames.is_own(m, d, c["uuid"], self.settings.data["deck_id"]):
                own.append(c["mount"])
        return dict(self.emu_kw, trusted_mounts=tuple(own), manual=man)

    # --- учёт игр (0.3.0): без дублей, AppID сразу в базу, «удалено вручную — не возвращать»
    # 0.3.2: «та же игра» = тот же ключ игры (folders.game_key): .cue и .bin.ecm одной игры — одна игра.
    def _vdf_items(self, account):
        path = acc_mod.shortcuts_path(self.env.steam_root, account)
        try:
            return reconcile.read_items(self.env, path, db_mod.load(self.env.db_path), cards_mod.env_cards(self.env)) if os.path.isfile(path) else []
        except (OSError, VdfError):
            return []

    def existing_shortcut(self, account, uuid, rel, db=None, items=None, cards=None, idx=None):
        """Уже есть ярлык этого аккаунта на эту игру (тот же ROM или другой файл той же игры; свой, от SRM, любой)?
        → AppID или None. Этап 11: база — через reconcile.game_shortcut (игра на ЛЮБОМ накопителе, вставленном или
        нет); затем shortcuts.vdf аккаунта (SRM мог только что записать)."""
        db = db if db is not None else db_mod.load(self.env.db_path)
        key = folders.game_key(rel)
        aid = reconcile.game_shortcut(db, account, uuid, rel, idx)["appid"]
        if aid is not None:
            return aid
        items = self._vdf_items(account) if items is None else items     # 0.3.6: candidates читает vdf один раз
        if not items:
            return None
        from . import gone as gone_mod
        skip = gone_mod.ignored(db, account)              # 0.4.0: снимаемые «Забыть и добавить заново» — их уже нет
        if skip:
            items = [sc for sc in items if sc.get("appid") not in skip]
        cards = cards_mod.env_cards(self.env) if cards is None else cards
        for sc in items:
            if not sc["rom"]:
                continue
            u2, r2 = cards_mod.split_card_path(sc["rom"], cards, self.env.media_root)
            if u2 == uuid and r2 and folders.game_key(r2) == key:
                return sc["appid"]
        return None

    def game_removed(self, account, uuid, rel, db, idx=None):
        """Пользователь сам удалил ярлык этой ИГРЫ (этап 11: на любом накопителе) и живого ярлыка на неё нет."""
        return reconcile.game_shortcut(db, account, uuid, rel, idx)["removed"]

    CLAIM_TTL = 120                              # с: столько живёт резерв «создаю ярлык» (AddShortcut + register)

    def claim_add(self, uuid, rel):
        """0.3.2: ОБЯЗАТЕЛЬНЫЙ шаг перед AddShortcut. Один живой ярлык на игру на аккаунт:
          ярлык уже есть (база / shortcuts.vdf, этот файл или другой файл той же игры) → {"existing": appid};
          игру сейчас уже добавляют (другое окно, автодобавление, двойное нажатие) → ошибка "busy";
          иначе — резерв {"token": …}: до register_shortcut/release_claim вторую копию создать нельзя."""
        acc = self._account()
        rel = mf.safe_rel(rel)
        if not rel:
            raise ValueError("bad shortcut")
        c = self._card(uuid)
        if not reconcile.rom_exists(c["mount"], rel):
            raise ValueError("rom not on card")
        d = db_mod.load(self.env.db_path)
        if self.game_removed(acc, uuid, rel, d):
            raise ValueError("removed by user")
        ex = self.existing_shortcut(acc, uuid, rel, d)
        if ex is not None:
            return {"existing": ex}
        key = (acc, uuid, folders.game_key(rel))
        now = self.clock()
        with self._claim_lock:
            self._claims = {k: v for k, v in self._claims.items() if now - v[1] < self.CLAIM_TTL}
            if key in self._claims:
                raise ValueError("busy")
            self._claim_seq += 1
            token = "%d-%x" % (self._claim_seq, int(now * 1000) & 0xffffffff)
            self._claims[key] = (token, now)
        return {"token": token}

    def release_claim(self, token):
        """AddShortcut не удался → снять резерв (иначе он сам истечёт через CLAIM_TTL)."""
        with self._claim_lock:
            self._claims = {k: v for k, v in self._claims.items() if v[0] != token}
        return True

    def mark_created(self, appid, account=None):
        """Сборка 1: фронтенд создал ярлык (AddShortcut вернул AppID) — запомнить ДО привязки к игре: если привязка
        сорвётся (накопитель вынули), этот ярлык всё равно известен как созданный плагином (слияние дублей)."""
        acc = self._account()
        if account is not None and str(account) != acc:
            raise ValueError("account mismatch")
        if not isinstance(appid, int) or isinstance(appid, bool) or not 0 < appid < 2**32:
            raise ValueError("bad shortcut")
        d = db_mod.load(self.env.db_path)
        db_mod.mark_created(d, acc, appid)
        db_mod.save(self.env.db_path, d)
        return True

    def register_shortcut(self, uuid, rel, appid, account=None, name="", token=None):
        """Steam выдал AppID (AddShortcut) или нашёлся существующий ярлык → сразу в базу (до записи vdf Steam'ом).
        0.3.2: у аккаунта уже есть ДРУГОЙ живой ярлык на эту игру → ошибка "duplicate" (фронтенд убирает только что
        созданную копию). Игру резервирует ДРУГОЙ вызов (чужой token) → тоже "duplicate"."""
        acc = self._account()
        if account is not None and str(account) != acc:
            raise ValueError("account mismatch")
        rel = mf.safe_rel(rel)
        if not rel or not isinstance(appid, int) or isinstance(appid, bool) or not 0 < appid < 2**32:
            raise ValueError("bad shortcut")
        c = self._card(uuid)
        if not reconcile.rom_exists(c["mount"], rel):
            raise ValueError("rom not on card")
        d = db_mod.load(self.env.db_path)
        old = db_mod.entry(d, uuid, rel, acc)
        if old and old.get("removed"):
            raise ValueError("removed by user")              # вернуть можно только через forget_removed
        key = (acc, uuid, folders.game_key(rel))
        with self._claim_lock:
            held = self._claims.get(key)
            if held and held[0] != token and self.clock() - held[1] < self.CLAIM_TTL:
                raise ValueError("duplicate")
            ex = self.existing_shortcut(acc, uuid, rel, d)
            if ex is not None and ex != appid and appid not in db_mod.live_appids(old):
                raise ValueError("duplicate")
            self._claims.pop(key, None)
        if old and appid in db_mod.live_appids(old) and appid != old.get("appid"):
            return appid                                     # уже известная копия — основной не меняем
        if old is None and ex == appid and db_mod.appid_for(d, uuid, rel, acc) is None:
            for r2 in d["cards"].get(uuid, {}).get("games", {}):
                if folders.game_key(r2) == key[2] and db_mod.appid_for(d, uuid, r2, acc) == appid:
                    return appid                             # ярлык другого файла той же игры — уже учтён
            if appid not in db_mod.created(d, acc):
                # этап 11: привязка УЖЕ существующего ярлыка (с другого накопителя / SRM / пользователя) — это не
                # ярлык плагина: без отметки added, иначе уборка дублей могла бы счесть его своим и убрать.
                db_mod.set_appid(d, uuid, rel, acc, appid, str(name or "")[:mf.MAX_NAME], seen=True)
                db_mod.save(self.env.db_path, d)
                return appid
        seen = bool(old and old.get("appid") == appid and old.get("seen"))
        db_mod.set_appid(d, uuid, rel, acc, appid, str(name or "")[:mf.MAX_NAME], seen=seen,
                         added=None if seen else int(time.time()))
        db_mod.save(self.env.db_path, d)
        return appid

    def duplicates(self):
        """0.3.2: лишние копии ярлыков ТЕКУЩЕГО аккаунта (любого) на игры с карт. Только расчёт, ничего не удаляет.
        → [{uuid, rel, name, keep, remove: [appid…], kind}], kind:
             same_rom  — несколько ярлыков на один и тот же файл ROM (keep — тот, что в базе);
             same_game — ярлыки на разные файлы одной игры (.cue и .bin.ecm): keep — ярлык, привязанный к файлу
                         из картриджа/основного файла; без уверенности keep=None (решает пользователь)."""
        acc = self._account()
        d = db_mod.load(self.env.db_path)
        out = []
        for uuid, c in sorted(d["cards"].items()):
            by_key = {}
            for rel, g in sorted(c["games"].items()):
                e = g["accounts"].get(acc)
                ids = db_mod.live_appids(e)
                if not ids:
                    continue
                if len(ids) > 1:
                    out.append({"uuid": uuid, "rel": rel, "name": g["name"], "keep": ids[0],
                                "remove": sorted(ids[1:]), "kind": "same_rom"})
                by_key.setdefault(folders.game_key(rel), []).append((rel, ids[0], g["name"]))
            for key, lst in sorted(by_key.items()):
                prim = sorted({x[1] for x in lst})
                if len(prim) < 2:
                    continue
                out.append({"uuid": uuid, "rel": lst[0][0], "name": next((x[2] for x in lst if x[2]), ""),
                            "keep": None, "remove": [], "candidates": [{"rel": r, "appid": a} for r, a, _ in lst],
                            "kind": "same_game"})
        return out

    def plan_remove_duplicates(self, appids):
        """Перед удалением по нажатию пользователя: оставить из appids ТОЛЬКО лишние копии текущего аккаунта.
        Основной ярлык (keep) и всё, чего нет в списке копий, — отбрасывается. Для same_game нельзя убрать все
        ярлыки игры: хотя бы один остаётся. → [appid…] (удаляет фронтенд функцией Steam, файлы Steam не пишем)."""
        want = set()
        for x in appids or []:
            if isinstance(x, int) and not isinstance(x, bool) and 0 < x < 2**32:
                want.add(x)
        ok = set()
        groups = self.duplicates()
        protected = {g["keep"] for g in groups if g["kind"] == "same_rom"}      # основной ярлык ROM — никогда
        for grp in groups:
            if grp["kind"] == "same_rom":
                ok |= want & set(grp["remove"])
            else:
                ids = [x["appid"] for x in grp["candidates"]]
                chosen = [a for a in ids if a in want]
                if len(chosen) < len(ids):
                    ok |= set(chosen) - protected
        return sorted(ok)

    def forget_removed(self, uuid, rel):
        """Явное «Добавить снова» для игры, ярлык которой пользователь удалил сам."""
        acc = self._account()
        d = db_mod.load(self.env.db_path)
        ok = db_mod.forget_removed(d, uuid, rel, acc)
        if ok:
            db_mod.save(self.env.db_path, d)
        return ok

    def removed_games(self):
        return db_mod.removed_list(db_mod.load(self.env.db_path), self._account())

    # --- обложки SteamGridDB (шаг 8)
    # --- 0.3.7: «на SteamGridDB нет статичной картинки этого вида» — помним (файл в папке данных), слот остаётся
    # пустым, повторно не спрашиваем (раньше — каждые ART_RETRY = 10 мин). Ошибка сети — это НЕ «нет»: повтор как раньше.
    SGDB_NONE_TTL = 30 * 24 * 3600               # с: через месяц спросим снова (на SGDB могли добавить картинку)
    SGDB_NONE_MAX = 5000

    def _sgdb_none_path(self):
        return os.path.join(self.env.data_dir, "sgdb_none.json")

    def _sgdb_none(self):
        try:
            with open(self._sgdb_none_path()) as f:
                d = json.load(f)
            return d if isinstance(d, dict) else {}
        except (OSError, ValueError):
            return {}

    @staticmethod
    def _sgdb_name(name):
        return " ".join(str(name or "").lower().split())[:mf.MAX_NAME]

    def sgdb_skip(self, name, kinds):
        """Виды, про которые SGDB уже ответил «нет статичной картинки» (и срок не вышел)."""
        now = time.time()
        e = self._sgdb_none().get(self._sgdb_name(name), {})
        return {k for k in kinds if isinstance(e.get(k), (int, float)) and now - e[k] < self.SGDB_NONE_TTL}

    def sgdb_mark_none(self, name, kinds):
        if not kinds:
            return
        d = self._sgdb_none()
        e = d.setdefault(self._sgdb_name(name), {})
        now = int(time.time())
        for k in kinds:
            e[k] = now
        if len(d) > self.SGDB_NONE_MAX:
            d = dict(sorted(d.items(), key=lambda kv: -max(kv[1].values() or [0]))[:self.SGDB_NONE_MAX])
        os.makedirs(self.env.data_dir, exist_ok=True)
        tmp = self._sgdb_none_path() + ".tmp"
        with open(tmp, "w") as f:
            json.dump(d, f)
        os.replace(tmp, self._sgdb_none_path())

    def sgdb_art(self, name, kinds, opener=None):
        """Недостающие обложки для игры по названию. Только если настройка ВКЛ и ключ есть. → {kind: {b64, ext}}."""
        if not self.settings.data["sgdb"]:
            raise ValueError("sgdb_off")
        key = sgdb.read_key(self.settings.key_path)
        if not key:
            raise ValueError("sgdb_no_key")
        kinds = [k for k in kinds if k in sgdb.KINDS][:5]
        skip = self.sgdb_skip(name, kinds)
        kinds = [k for k in kinds if k not in skip]
        if not kinds:
            return {}
        got, status = self._sgdb_fetch(key, name, kinds, opener or self.sgdb_opener)
        errs = [v for v in status.values() if v not in sgdb.NONE_CODES and v != "ok"]
        if not got and errs:
            raise ValueError("sgdb_" + errs[0])
        return got

    # 0.3.15: строки журнала «sgdb art: <имя> grid_p=ok … logo=http:400» (main.py пишет и очищает). Без ключа и адресов.
    def _sgdb_fetch(self, key, name, kinds, opener):
        """Один запрос игры к SGDB: картинки + итог по видам; «нет картинки» (в т.ч. 400/404 на вид) — в память,
        чтобы не спрашивать каждые 10 мин. Ошибка ключа/поиска → ValueError("sgdb_<код>")."""
        name = str(name or "")
        try:
            got, status = sgdb.fetch_art_report(key, name, kinds, opener)
        except sgdb.SgdbError as e:
            self._art_note(name, {k: str(e) for k in kinds})
            raise ValueError("sgdb_" + str(e)) from None
        self.sgdb_mark_none(name, [k for k, v in status.items() if v in sgdb.NONE_CODES])
        self._art_note(name, status)
        return got, status

    def _art_note(self, name, status):
        if not hasattr(self, "art_log"):
            self.art_log = []
        if len(self.art_log) < 50:
            self.art_log.append("sgdb art: %s %s" % (name[:80], " ".join("%s=%s" % kv for kv in sorted(status.items()))))

    sgdb_opener = None                           # тесты подставляют поддельную сеть
    # 0.3.8: ключ SteamGridDB. Фронтенду — только 4 последних символа и итог проверки; ключ целиком — никогда
    # (ни в ответах, ни в журнале, ни в тексте ошибок).
    key_home = os.path.expanduser("~")          # main.py подставляет домашнюю папку Decky (DECKY_USER_HOME)
    KEY_FILE_MAX = 4096
    # 0.3.9: журнал 01.12 — «key_file_missing» ×12, а файл лежал в ~/Desktop (Dolphin «Рабочий стол» = ~/Desktop;
    # имя верное, не .txt.txt). Ищем в домашней папке, на рабочем столе, в Загрузках и Документах; имя — и с
    # лишним «.txt» (Dolphin мог добавить расширение сам). Файл только читается — удаляет пользователь.
    KEY_FILE_DIRS = ("", "Desktop", "Рабочий стол", "Downloads", "Загрузки", "Documents", "Документы")
    KEY_FILE_NAMES = ("cartridge_key.txt", "cartridge_key.txt.txt", "cartridge_key")

    def key_files(self):
        return [os.path.join(self.key_home, d, n) for d in self.KEY_FILE_DIRS for n in self.KEY_FILE_NAMES]

    def _key_result(self, check=True):
        key = sgdb.read_key(self.settings.key_path)
        r = {"tail": self.settings.key_tail() if key else "", "check": "none" if not key else "skip"}
        if key and check:
            r["check"], why = sgdb.check_key_why(key, self.sgdb_opener)
            if why:
                r["why"] = why                       # тип ошибки (net:SSLCertVerificationError…), без ключа и адреса
        return r

    def sgdb_key_set(self, raw):
        """Из поля / буфера / телефона: только 32 hex (обрезка пробелов и \n), сохранить (0600), проверить запросом."""
        self.settings.set_sgdb_key(sgdb.clean_key(raw))
        return self._key_result()

    def sgdb_key_from_file(self):
        """Первый найденный cartridge_key.txt (см. KEY_FILE_DIRS). Файл только читается — удаляет пользователь."""
        path = next((p for p in self.key_files() if os.path.lexists(p)), None)
        if path is None:
            raise ValueError("key_file_missing")
        try:
            st = os.stat(path)
            if not os.path.isfile(path) or st.st_size > self.KEY_FILE_MAX:
                raise ValueError("key_file_bad")
            with open(path, encoding="utf-8", errors="replace") as f:
                raw = f.read(self.KEY_FILE_MAX)
        except OSError:
            raise ValueError("key_file_bad") from None
        r = self.sgdb_key_set(raw)
        r["file"] = path
        return r

    # 0.3.9: «Ввести ключ с телефона» — QR + одноразовый сервер в локальной сети (scm/keyserver.py).
    key_server_ip = None                         # тесты подставляют 127.0.0.1

    def key_phone_start(self, texts=None):
        from . import keyserver, qr
        ks = getattr(self, "_keyserver", None)
        if ks is None:
            ks = self._keyserver = keyserver.KeyServer(self.sgdb_key_set, ip=self.key_server_ip)
        r = ks.start(texts)                      # texts — страница телефона на языке плагина (от фронтенда)
        if r.get("url"):
            r["qr"] = ["".join(map(str, row)) for row in qr.encode(r["url"])[0]]
        return r

    def key_phone_status(self):
        ks = getattr(self, "_keyserver", None)
        return ks.status() if ks else {"state": "off", "left": 0}

    def key_phone_stop(self):
        ks = getattr(self, "_keyserver", None)
        if ks:
            ks.stop()
        return self.key_phone_status()

    def sgdb_key_check(self):
        return self._key_result()

    def sgdb_key_clear(self):
        self.settings.set_sgdb_key("")
        r = self._key_result(check=False)
        r["check"] = "skip"
        return r
    SGDB_MAX_GAMES = 100

    def _sgdb_fill(self, manifest, files, mount=None):
        """Для «Сделать картридж»: недостающие виды обложек из SteamGridDB → в files как байты (на карту — в
        .cartridge/art, как обычные). Ошибка сети — игра остаётся без обложки, запись не прерывается."""
        import base64
        import hashlib
        n = 0
        for e in manifest["games"]:
            pcf = mf.pc_folder_of(e["rom"]) if e.get("system") == "pc" and mount else None
            if pcf:                                      # 0.3.24 (В, §7): ПК — недостающие файлы в Proton/PC/Covers/<папка>/
                have = mf.pc_cover_kinds(mount, pcf) | {f.split("/")[4].rsplit(".", 1)[0] for f in files
                                                         if f.startswith("%s/%s/" % (mf.PC_COVERS, pcf))}
                missing = [k for k in mf.PC_KINDS if k not in have]
            else:
                missing = [k for k in ("grid_p", "grid", "hero", "logo") if k not in e["art"]]
            if not missing or n >= self.SGDB_MAX_GAMES:
                continue
            n += 1
            try:
                got = self.sgdb_art(e["name"], missing)
            except ValueError as err:
                if str(err) in ("sgdb_off", "sgdb_no_key"):
                    return
                continue
            key = hashlib.sha1(e["rom"].encode()).hexdigest()[:16]
            for kind, img in got.items():
                if pcf:
                    if kind in missing and img["ext"] in ("png", "jpg"):
                        files["%s/%s/%s.%s" % (mf.PC_COVERS, pcf, kind, img["ext"])] = base64.b64decode(img["b64"])
                    continue
                dst = "%s/%s_%s.%s" % (mf.ART, key, kind, img["ext"])
                files[dst] = base64.b64decode(img["b64"])
                e["art"][kind] = dst

    # --- 0.3.2: обложки для УЖЕ добавленных ярлыков (любого аккаунта) — автоматически, только где их нет
    ART_BATCH = 12                               # картинок за один проход (остальное — на следующей сверке)
    ART_BATCH_BYTES = 24 * 1024 * 1024
    ART_SGDB_GAMES = 2                           # игр за проход, для которых идём в SteamGridDB (сеть)
    ART_RETRY = 600                              # с: тот же вид из того же источника раньше не пробуем снова
    # 0.3.3: что Steam реально принимает в SetCustomArtworkForApp. По коду Steam (steamui: типы 0–3 — capsule,
    # hero, logo, wide; выбор файла — только jpg/png) и по стенду 01.12.2026 (сохранено 96 обложек: ни одной
    # .webp и ни одной _icon). Иконку ярлыка Steam ставит другой функцией (SetShortcutIcon, путь к файлу) —
    # плагин её не ставит. Остальное Steam отвергает → не отправляем вообще (раньше — каждые 600 с впустую).
    STEAM_ART_KINDS = ("grid_p", "grid", "hero", "logo")
    STEAM_ART_EXT = ("png", "jpg")

    def _art_file_b64(self, path):
        import base64
        try:
            if os.path.islink(path) or os.path.getsize(path) > mf.MAX_COVER:
                return None
            with open(path, "rb") as f:
                data = f.read(mf.MAX_COVER + 1)
        except OSError:
            return None
        ext = mf.image_type(data)
        return {"b64": base64.b64encode(data).decode(), "ext": ext} if ext and len(data) <= mf.MAX_COVER else None

    @staticmethod
    def _user_token(mount, crel):
        """0.4.0: версия ручной обложки на накопителе — «user:<путь>|<размер>|<время изменения>» (отметка источника)."""
        try:
            stt = os.stat(os.path.join(mount, crel))
        except (OSError, ValueError):
            return ""
        return "user:%s|%d|%d" % (crel, stt.st_size, int(stt.st_mtime))

    def _user_img(self, img):
        """0.4.0: ручная обложка — и WebP (в т.ч. анимированный): Steam принимает его с расширением png."""
        if isinstance(img, dict) and img.get("ext") == "webp":
            return dict(img, ext="png")
        return self._steam_ok(img)

    def _steam_ok(self, img):
        """Картинка, которую Steam примет (png/jpg); иначе None — берём следующий источник."""
        return img if isinstance(img, dict) and img.get("ext") in self.STEAM_ART_EXT else None

    def art_todo(self):
        """Какие обложки поставить ярлыкам ТЕКУЩЕГО аккаунта на игры вставленных карт. Только виды, которых у
        ярлыка нет (userdata/<аккаунт>/config/grid). Источники по порядку:
          1) картридж на карте (настройка «Обложки с карты»);
          2) семейный режим: та же игра у другого аккаунта ЭТОГО Дека (его обложки, только чтение);
          3) SteamGridDB (настройка ВКЛ + ключ).
        → [{appid, kind, b64, ext, src}]. Ставит фронтенд (SetCustomArtworkForApp). «Наблюдение» → []."""
        st = self.settings.data
        acc = acc_mod.current_account(self.env.steam_root)
        if not acc or st["observe"]:
            return []
        d = db_mod.load(self.env.db_path)
        now = self.clock()
        out, size, sgdb_games = [], 0, 0
        sgdb_key = sgdb.read_key(self.settings.key_path) if st["sgdb"] else None

        def fresh(appid, kind, src):
            k = (acc, appid, kind, src)
            t = self.art_tried.get(k)
            if t is not None and now - t < self.ART_RETRY:
                return False
            self.art_tried[k] = now
            return True

        for c in cards_mod.env_cards(self.env):
            games = d["cards"].get(c["uuid"], {}).get("games", {})
            m, _ = mf.read(c["mount"]) if st["art_card"] else (None, [])
            man = {}
            for g in (m or {}).get("games", []):
                man.setdefault(folders.game_key(g["rom"]), g)
            for rel, g in sorted(games.items()):
                ids = db_mod.live_appids(g["accounts"].get(acc))
                if not ids or not reconcile.rom_exists(c["mount"], rel):
                    continue
                key = folders.game_key(rel)
                # 0.3.24: ПК-игра — обложки с накопителя из Proton/PC/Covers/<папка игры>/ (как картридж: «Обложки с карты»)
                pc_art = folders.pc_art(c["mount"], rel.split("/")[3]) if st["art_card"] and folders.is_pc(rel) else {}
                others = []                                  # (аккаунт, appid) той же игры на этом Деке
                if st["family"]:
                    for r2, g2 in sorted(games.items()):
                        if folders.game_key(r2) != key:
                            continue
                        for a2, e2 in sorted(g2["accounts"].items()):
                            if a2 != acc and db_mod.live_appids(e2):
                                others.append((a2, e2["appid"]))
                user_k = db_mod.art_user(d, c["uuid"], rel)  # 0.4.0: ручные обложки этой игры на накопителе
                for appid in ids:
                    have = mf.find_art(self.env.steam_root, acc, appid)
                    srcmap = db_mod.art_src(d, acc, appid)
                    need_sgdb = []
                    for kind in self.STEAM_ART_KINDS:
                        # 0.4.0 (§7 «Ручная обложка», владелец 13.12.2026): ручная с накопителя заменяет пустой вид или
                        # ЛЮБУЮ обложку, которую поставил плагин (есть отметка источника); обложку без отметки (ручную
                        # этого аккаунта) не трогаем никогда. Та же версия ручной уже стоит — не шлём снова.
                        crel = (man.get(key) or {}).get("art", {}).get(kind) or pc_art.get(kind)
                        utok = self._user_token(c["mount"], crel) if crel and kind in user_k else ""
                        replace = kind in have and bool(utok) and bool(srcmap.get(kind)) and srcmap.get(kind) != utok
                        if (kind in have and not replace) or len(out) >= self.ART_BATCH or size >= self.ART_BATCH_BYTES:
                            continue
                        img, src = None, ""
                        if utok and fresh(appid, kind, "user"):
                            img, src = self._user_img(read_art_b64(c["mount"], crel)), utok
                        if replace:
                            if img:
                                out.append({"appid": appid, "kind": kind, "b64": img["b64"], "ext": img["ext"], "src": src})
                                size += len(img["b64"])
                            continue
                        if not img and crel and fresh(appid, kind, "card"):
                            img, src = self._steam_ok(read_art_b64(c["mount"], crel)), "card"
                        for a2, ap2 in others:
                            if img:
                                break
                            p = mf.find_art(self.env.steam_root, a2, ap2).get(kind)
                            if p and fresh(appid, kind, "family:" + a2):
                                img, src = self._steam_ok(self._art_file_b64(p)), "family"
                        if img:
                            out.append({"appid": appid, "kind": kind, "b64": img["b64"], "ext": img["ext"], "src": src})
                            size += len(img["b64"])
                        elif kind in sgdb.KINDS:
                            need_sgdb.append(kind)
                    if need_sgdb and sgdb_key and sgdb_games < self.ART_SGDB_GAMES and len(out) < self.ART_BATCH:
                        sname = g["name"] or os.path.basename(rel)
                        skip = self.sgdb_skip(sname, need_sgdb)
                        kinds = [k for k in need_sgdb if k not in skip and fresh(appid, k, "sgdb")]
                        if kinds:
                            sgdb_games += 1
                            try:
                                got, _ = self._sgdb_fetch(sgdb_key, sname, kinds, self.sgdb_opener)
                            except ValueError:
                                got = {}                     # сеть/ключ/поиск — повтор через ART_RETRY, как раньше
                            for kind, img in sorted(got.items()):
                                if kind in kinds and len(out) < self.ART_BATCH and self._steam_ok(img):
                                    out.append({"appid": appid, "kind": kind, "b64": img["b64"], "ext": img["ext"],
                                                "src": "sgdb"})
                                    size += len(img["b64"])
        return out

    # --- «Найдены новые игры» (шаг 6)
    def new_games(self, uuid):
        """Для окна (экран «Чужая карта»): новые игры карты для текущего аккаунта — манифест + папки."""
        c = self._card(uuid)
        r = newgames.candidates(self, c, self._account(), with_removed=True)   # 0.3.26: и «удалена вами» (без галочки)
        # 0.3.18: подписи окна по правде — «с другого Дека» только при манифесте ДРУГОГО Дека; SD / USB;
        # «обложки с карты» — только если на накопителе они есть.
        m, _ = mf.read(c["mount"])
        r["other_deck"] = mf.is_foreign(m, self.settings.data["deck_id"])
        r["external"] = drives.is_external(c)
        r["card_art"] = any(g.get("art") for g in r["games"])
        return r

    def revoke_pending(self):
        """0.4.0: согласие «Забытого» вставленным внешнего накопителя снимается, когда его вынули."""
        lst = self.settings.data.get("revoke_later") or []
        if not lst:
            return
        here = {c["uuid"] for c in cards_mod.env_cards(self.env, approved_only=False)}
        gone = [u for u in lst if u not in here]
        for u in gone:
            drives.revoke(self.env.data_dir, u)
        if gone:
            self.settings.data["revoke_later"] = [u for u in lst if u in here]
            self.settings.save()

    def offers(self):
        self.revoke_pending()
        self.last_offers = newgames.offers(self)
        self.last_pc_unclear = self.pc_unclear()
        return self.last_offers

    def pc_unclear(self):
        """0.3.24: ПК-игры, где в корне папки два .exe и больше: {uuid: [название папки]} для строки в панели
        «<игра>: непонятно, что запускать…». Не показываем, если у текущего аккаунта уже есть плитка в эту папку
        (ПК-порт, добавленный вручную, работает как раньше). Считается на сверке (кэш сканирования), не на опросе."""
        acc = acc_mod.current_account(self.env.steam_root)
        cards = cards_mod.env_cards(self.env)
        out, items, db = {}, None, None
        for c in cards:
            unclear = folders.scan_cached(c["mount"]).get("pc_unclear") or []
            # 0.3.24 (А, §5): выбор .exe плиткой любого аккаунта / картриджем снимает «непонятно»; разные выборы в одной
            # папке — наоборот, «непонятно» (не угадываем)
            db = db if db is not None else db_mod.load(self.env.db_path)
            m, _ = mf.read(c["mount"])
            ch, conf = folders.pc_choices(c["mount"], (m or {}).get("games", []),
                                          db["cards"].get(c["uuid"], {}).get("games", {}))
            unclear = [x for x in unclear if x["folder"].rsplit("/", 1)[1] not in ch and x["folder"].rsplit("/", 1)[1] not in conf] + \
                      [{"name": f[:mf.MAX_NAME], "folder": folders.PC_GAMES + "/" + f} for f in sorted(conf)]
            if not unclear:
                continue
            if items is None:
                items = self._vdf_items(acc) if acc else []
            mine = set()
            for sc in items:
                u, rel = cards_mod.split_card_path(sc.get("rom") or "", cards, self.env.media_root) if sc.get("rom") else (None, None)
                if u == c["uuid"] and rel:
                    mine.add(rel)
            names = [x["name"] for x in unclear if not any(r.startswith(x["folder"] + "/") for r in mine)]
            if names:
                out[c["uuid"]] = names[:20]
        return out

    def repair_keep(self, appids):
        """0.3.24 окно «Скрытые игры»: «Оставить скрытыми» / снятые галочки — как скрытые вручную, больше не
        спрашиваем. Только AppID игр с накопителей этого аккаунта (по базе)."""
        acc = self._account()
        ok = sorted({int(x) for x in appids} & self.known_appids(acc))
        if ok:
            self.settings.keep_hidden(acc, ok)
        return len(ok)

    def kept_shown(self, appids):
        """0.4.0 (§7 СКРЫТО ПЛАГИНОМ): игра из «Оставить скрытыми» видна в Steam — пользователь сам её показал.
        Отметка снимается: дальше она как обычная игра (скрывается при извлечении накопителя, показывается при вставке)."""
        return self.settings.unkeep_hidden(self._account(), [int(x) for x in appids if isinstance(x, int)])

    def decline(self, uuid, rels):
        """«Добавить» со снятыми галочками: снятые больше не предлагать для этой карты и аккаунта."""
        self.settings.decline(uuid, self._account(), [mf.safe_rel(r) for r in rels if mf.safe_rel(r)])

    def forgot_done(self, uuid, unpicked=None):
        """0.4.0 (решение владельца 14.12.2026, CORE_LOGIC §7): окно «Найден картридж» забытого накопителя полностью
        закончило и добавило хотя бы одну игру → пометка «забыт» для этого аккаунта снимается. Игры, с которых в окне
        сняли галочки, семейный режим потом сам не добавляет: выбор в окне главнее (как «Добавить» со снятыми — decline).
        «Не сейчас» / закрыли, ничего не добавив, — фронтенд сюда не приходит, пометка остаётся."""
        acc = self._account()
        uuid = str(uuid)
        if not newgames.forgot_pending(self.settings, uuid, acc):
            return False
        rels = [mf.safe_rel(r) for r in (unpicked or []) if isinstance(r, str)]
        if rels:
            self.settings.decline(uuid, acc, [r for r in rels if r])
        return newgames.forgot_done(self.settings, uuid, acc)

    def snooze(self, uuid, rels=None):
        """«Не сейчас»: не спрашивать про эту карту до следующей вставки (в памяти).
        0.3.19: rels — игры, с которых сняли галочку при «Добавить»: до следующей вставки их не добавляет никто,
        и семейный режим тоже (newgames.offers). Только в памяти, навсегда ничего не запоминается."""
        c = self._card(uuid)
        mid = c.get("mount_id", "")
        sk = newgames.snooze_key(uuid, self._account())        # 0.3.21: только этот аккаунт
        self.snoozed[sk] = mid
        keys = {folders.game_key(r) for r in (rels or []) if isinstance(r, str) and mf.safe_rel(r)}
        if keys:
            old = self.later.get(sk)
            prev = old[1] if old and old[0] == mid else set()
            self.later[sk] = (mid, prev | keys)

    def remember(self, uuid, answer):
        self.settings.remember(uuid, self._account(), answer)

    # --- 0.3.3: ручной выбор эмулятора (окно при переносе + раздел «Эмуляторы»; общий код — emupick.py)
    def _card_systems(self, c):
        """Все платформы игр карты (картридж + папки) → {система: число игр}."""
        m, _ = mf.read(c["mount"])
        by_key = {}
        for g in (m or {}).get("games", []):
            by_key.setdefault(folders.game_key(g["rom"]), g["system"])
        for g in folders.scan_cached(c["mount"])["games"]:
            by_key.setdefault(folders.game_key(g["rom"]), g["system"])
        out = {}
        for s in by_key.values():
            out[s] = out.get(s, 0) + 1
        return out

    def emu_missing(self, uuid):
        """Окно при переносе: только платформы новых игр карты, для которых эмулятор не найден.
        → {platforms: [{system, name, count}]} (пусто → окно не показывать)."""
        r = self.new_games(uuid)
        return {"uuid": uuid, "label": r["label"], "platforms": emupick.missing_platforms(r["games"]),
                "external": bool(r.get("external"))}      # 0.3.21: флешка — значок флешки и «drive»

    def emu_prompt_done(self, uuid):
        """ОК / Пропустить в окне: для показанных игр без эмулятора окно само больше не всплывает (пока не
        появятся новые такие игры). Игры без эмулятора остаются «нет эмулятора»; кнопка в панели — всегда."""
        r = self.new_games(uuid)
        emupick.mark_asked(self.settings, uuid, self._account(),
                           [folders.game_key(g["rom"]) for g in r["games"] if emupick.no_emulator(g)])
        return True

    def emu_check(self, system, path):
        """Окно: проверить выбранный файл, НЕ сохраняя (сохраняется только по «ОК»)."""
        return emupick.validate(system, path)

    def emu_platforms(self):
        """Раздел «Эмуляторы»: все платформы игр на вставленных картах → [строка emupick.row]."""
        acc = acc_mod.current_account(self.env.steam_root)
        kw = self._emu_kw()
        systems, wait = {}, {}
        for c in cards_mod.env_cards(self.env):
            for s, n in self._card_systems(c).items():
                systems[s] = systems.get(s, 0) + n
            if acc:
                for g in self.new_games(c["uuid"])["games"]:
                    if emupick.no_emulator(g):
                        wait[g["system"]] = wait.get(g["system"], 0) + 1
        for s in emupick.manual(self.settings):                 # ручной путь платформы без карты — тоже видно
            systems.setdefault(s, 0)
        return [emupick.row(s, n, wait.get(s, 0), **kw) for s, n in sorted(systems.items()) if s in emulators.TABLE]

    def emu_set(self, system, path, force=False):
        """«Указать»: проверка файла (имя/тип/права) → сохранить на этом Деке. Предупреждения → нужен force."""
        return emupick.set_manual(self.settings, system, path, bool(force))

    def emu_reset(self, system):
        return emupick.reset(self.settings, system)

    def emu_rescan(self):
        """«Найти заново»: автопоиск считается заново (ручные пути не трогаются)."""
        return self.emu_platforms()

    def waiting_games(self):
        """Игры с пометкой «нет эмулятора» на вставленных картах (для списка в плагине)."""
        acc = acc_mod.current_account(self.env.steam_root)
        out = []
        if not acc:
            return out
        for c in cards_mod.env_cards(self.env):
            for g in self.new_games(c["uuid"])["games"]:
                if emupick.no_emulator(g):
                    out.append({"uuid": c["uuid"], "rom": g["rom"], "name": g["name"], "system": g["system"],
                                "platform": emupick.name_of(g["system"])})
        return out

    # --- «Первый запуск»
    def known_appids(self, account):
        db = db_mod.load(self.env.db_path)
        return {g["accounts"][account]["appid"] for c in db["cards"].values() for g in c["games"].values()
                if account in g["accounts"] and not g["accounts"][account].get("removed")}

    def _card_appids(self, account):
        """Этап 3 (б): ярлыки, которыми управляет плагин: игры с накопителей + ярлыки-сироты (ведут на известный
        накопитель, игры там нет). Сироты — не игры, в базу не пишутся: берутся из сверки без сохранения."""
        orphans = set(reconcile.primary_check(self.env, save=False)["orphans"]) \
            if account == acc_mod.current_account(self.env.steam_root) else set()
        return self.known_appids(account) | orphans

    def migrate_info(self, hidden_now):
        """hidden_now — все скрытые сейчас AppID (фронтенд берёт из Steam). → A/B/C для экрана."""
        acc = self._account()
        hidden = {int(x) for x in hidden_now}
        cards = sorted(hidden & self._card_appids(acc))
        return {"total": len(hidden), "from_cards": cards, "others": len(hidden) - len(cards)}

    def migrate_trust(self, appids):
        """«Доверить»: отмеченные (и только игры с карт) считаются скрытыми плагином."""
        acc = self._account()
        ok = sorted({int(x) for x in appids} & self._card_appids(acc))
        d = db_mod.load(self.env.db_path)
        db_mod.record_applied(d, acc, hidden=ok)
        db_mod.save(self.env.db_path, d)
        self.settings.set("migrated", True)
        return len(ok)

    def migrate_skip(self):
        self.settings.set("migrated", True)


def disk_usage(mount):
    """Заполненность карты для полоски на карточке (только statvfs, без записи). Ошибка → нули."""
    try:
        st = os.statvfs(mount)
    except OSError:
        return {"total": 0, "used": 0}
    total = st.f_blocks * st.f_frsize
    return {"total": total, "used": max(0, total - st.f_bfree * st.f_frsize)}


# Журнал для консоли внизу панели: только коды (тексты переводит фронтенд), в памяти, без путей и имён.
REASON_CODES = {"BOOT": "boot", "SD_ADD": "sd_add", "SD_REMOVE": "sd_remove", "ROM_CHANGED": "rom",
                "LIBRARY_CHANGED": "library", "ACCOUNT_CHANGED": "account", "RESUME": "resume"}
LOG_CODES = set(REASON_CODES.values()) | {"shown", "hidden", "write", "error",
                                          "observe_on", "observe_off", "art", "dup_blocked",
                                          "drive_add", "drive_remove", "write_drive"}   # 0.3.21: флешка — «drive»


class EventLog:
    def __init__(self, size=20, clock=time.time):
        self.items, self.clock, self.seq = collections.deque(maxlen=size), clock, 0
        self._lock = threading.Lock()

    def add(self, code, n=None):
        if code not in LOG_CODES:
            raise ValueError("bad log code")
        with self._lock:
            self.seq += 1
            self.items.append({"id": self.seq, "t": int(self.clock()), "code": code,
                               "n": int(n) if n is not None else None})

    def reconcile(self, rep):
        # 0.3.21 (решение пользователя 05.12.2026): вставили / вынули ТОЛЬКО внешний накопитель → «DRIVE …»,
        # иначе (SD-карта, или вместе с SD) — как было («CARD …»). По разнице накопителей между сверками.
        cur = {c["uuid"]: drives.is_external(c) for c in rep.get("cards", [])}
        prev, self._cards = getattr(self, "_cards", {}), cur
        for r in sorted(rep.get("reasons", [])):
            if r in REASON_CODES:
                code = REASON_CODES[r]
                if r == "SD_ADD":
                    new = [cur[u] for u in cur if u not in prev]
                    code = "drive_add" if new and all(new) else code
                elif r == "SD_REMOVE":
                    gone = [prev[u] for u in prev if u not in cur]
                    code = "drive_remove" if gone and all(gone) else code
                self.add(code)
        if rep.get("errors"):
            self.add("error", len(rep["errors"]))

    def list(self):
        with self._lock:
            return list(self.items)


class PathFixWatch:
    """0.3.13: правка пути ярлыка — было → стало → проверено. Проверка — ЧТЕНИЕМ shortcuts.vdf на следующей сверке:
    правки нет среди path_fixes этого аккаунта → Steam записал новый путь (проверено). Правка осталась → Steam её не
    принял или перезаписал старым путём: фронтенд повторит её на следующей сверке (не чаще раза на сверку, ≤ TRIES).
    Только журнал: ничего не пишет и Steam не трогает."""
    TRIES = 5

    def __init__(self):
        self.sent = {}                                # (account, appid) → {"to": новый путь, "name", "tries"}

    @staticmethod
    def _rom(d: dict) -> str:
        return d.get("launch_options") or d.get("exe") or d.get("start_dir") or ""

    def on_sent(self, account, rep, appids):
        """Фронтенд вызвал функции Steam для appids. → строки журнала «было → стало (попытка n)»."""
        lines, fixes = [], {f["appid"]: f for f in (rep or {}).get("path_fixes") or []}
        for a in appids:
            f = fixes.get(a)
            if not f:
                continue
            k = (str(account), a)
            n = self.sent.get(k, {}).get("tries", 0) + 1
            self.sent[k] = {"to": self._rom(f["set"]), "name": f.get("name", ""), "tries": n}
            lines.append("path fix sent (try %d/%d): %s %s | was: %s | now: %s"
                         % (n, self.TRIES, a, f.get("name", ""), self._rom(f.get("was", {})), self._rom(f["set"])))
        return lines

    def on_reconcile(self, rep):
        """Новая сверка (shortcuts.vdf прочитан заново). → строки журнала «проверено» / «ещё не применилось»."""
        acc = str(rep.get("current_account"))
        pending = {f["appid"] for f in rep.get("path_fixes") or []}
        lines = []
        for (a, appid), s in list(self.sent.items()):
            if a != acc:
                continue
            if appid not in pending:
                lines.append("path fix verified (shortcuts.vdf): %s %s | %s" % (appid, s["name"], s["to"]))
                del self.sent[(a, appid)]
            elif s["tries"] >= self.TRIES:
                lines.append("path fix NOT applied after %d tries: %s %s | still old in shortcuts.vdf"
                             % (s["tries"], appid, s["name"]))
                del self.sent[(a, appid)]
            else:
                lines.append("path fix not yet in shortcuts.vdf (will retry): %s %s" % (appid, s["name"]))
        return lines


STATE_KEYS = ("current_account", "cards", "changes", "reasons", "unresolved_shortcuts", "errors", "seq")


def frontend_state(rep, settings: Settings, offers=None, drives_waiting=None):
    """Что получает фронтенд. В режиме «Наблюдение» desired ПУСТОЙ (применять нечего),
    а настоящее желаемое — только в preview (для показа «скрыл бы / показал бы»)."""
    st = {k: rep.get(k) for k in STATE_KEYS}
    st["games_total"] = len(rep.get("games", []))
    st["observe"] = bool(settings.data["observe"])
    st["preview"] = rep["desired"]
    st["desired"] = {"show": [], "hide": []} if st["observe"] else rep["desired"]
    fixes = rep.get("path_fixes") or []
    st["preview_path_fixes"] = len(fixes)
    st["path_fixes"] = [] if st["observe"] else [{"appid": f["appid"], "set": f["set"]} for f in fixes]
    # сборка 1, план №2: лишние копии, СОЗДАННЫЕ ПЛАГИНОМ, — убрать (при «Наблюдении» — ничего не убираем)
    st["merge_remove"] = [] if st["observe"] else [m["remove"] for m in rep.get("merge") or []]
    # 0.3.26 (§7): плитки игр, которых больше нет на накопителе (очередь gone.py), и окно «пропали все игры папки»
    st["tiles_remove"] = [] if st["observe"] else list(rep.get("tiles_remove") or [])
    st["gone_ask"] = [] if st["observe"] else list(rep.get("gone_ask") or [])
    st["shelf_refresh"] = bool(settings.data.get("shelf_refresh", True))
    st["kept"] = sorted(settings.kept_hidden(acc0)) if (acc0 := rep.get("current_account")) else []   # 0.4.0
    # шаг 6: «Найдены новые игры». «Наблюдение» → только спрашивать, ничего не добавлять само (auto → ask).
    st["offers"] = [dict(o, mode="ask" if st["observe"] and o["mode"] == "auto" else o["mode"])
                    for o in (offers or []) if o["mode"] != "none"]
    # 0.3.18: внешние накопители без согласия — окно-предупреждение (всегда, при любых настройках и «Наблюдении»)
    st["drives"] = [{"uuid": d["uuid"], "label": d["label"], "mount_id": d["mount_id"]} for d in (drives_waiting or [])]
    # 0.3.24 окно «Скрытые игры» (разовая починка причины Б). При «Наблюдении» — не спрашиваем (в Steam ничего не меняем).
    from . import daemon
    acc = rep.get("current_account")
    st["repair"] = [] if st["observe"] or not acc else daemon.repair_groups(rep, settings.kept_hidden(acc))
    return st


def restore_all(backend: "Backend"):
    """«Вернуть всё»: отдать список того, что скрыл сам плагин для текущего аккаунта, и включить «Наблюдение»
    (иначе следующая сверка сразу скроет игры вынутых карт снова). 0.3.2: НЕ молча — в ответе observe_was /
    observe_changed: main.py пишет смену режима в журнал и консоль панели, панель сообщает об этом пользователю.
    Показывает фронтенд; после показа record_applied(shown=…) уберёт их из plugin_hidden."""
    acc = backend._account()
    was = bool(backend.settings.data["observe"])
    if not was:
        backend.settings.set("observe", True)
    ids = sorted(db_mod.plugin_hidden(db_mod.load(backend.env.db_path), acc))
    return {"ids": ids, "observe_was": was, "observe_changed": not was}


def read_art_b64(mount, rel):
    """Обложка с карты для SetCustomArtworkForApp: только проверенная картинка из .cartridge/art.
    0.3.24: и из Proton/PC/Covers/ (обложки ПК-игр), так же — только картинка, только внутри накопителя, без ссылок."""
    import base64
    ap = mf.safe_rel(rel)
    full = os.path.join(mount, ap) if ap else ""
    if not (ap.startswith(mf.ART + "/") or ap.startswith(folders.PC_COVERS + "/")) or not mf._inside(mount, full) \
            or not os.path.isfile(full) or os.path.islink(full):
        return None
    with open(full, "rb") as f:
        data = f.read(mf.MAX_COVER + 1)
    ext = mf.image_type(data)
    if len(data) > mf.MAX_COVER or not ext:
        return None
    return {"b64": base64.b64encode(data).decode(), "ext": ext}

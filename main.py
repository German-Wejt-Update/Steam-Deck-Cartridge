"""Бэкенд плагина Cartridge (Decky api_version 2, БЕЗ root).

Мозг — пакет scm (py_modules/scm): события, база, reconcile_state(). Здесь только мост:
  - _main: запускает daemon.run() в отдельном потоке; каждое новое desired кладёт в self.state
    и (если есть) шлёт фронтенду событием "cartridge_state".
  - get_state(): фронтенд забирает текущее состояние (запасной путь, если emit недоступен).
  - record_applied(): фронтенд сообщает, что РЕАЛЬНО скрыл/показал (идемпотентно, сверка с BIsHidden).
Файлы Steam не пишутся никогда. На карту — только make_write по кнопке (флаг writing → «не вынимай»).
Журнал: ~/homebrew/logs/Cartridge/ — старт, каждая сверка, настройки, запись на карту, ошибки демона.
"""
import asyncio
import os
import sys
import threading

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "py_modules"))

try:
    import decky  # Decky 3.x
except ImportError:  # тесты / запуск вне Decky
    decky = None

from scm import api, daemon, helpinfo, qr, reconcile, sgdb  # noqa: E402


def _log(level, msg, *a):
    lg = getattr(decky, "logger", None) if decky else None
    if lg:
        getattr(lg, level)(msg, *a)


def _data_dir():
    d = getattr(decky, "DECKY_PLUGIN_RUNTIME_DIR", None) if decky else None
    return d or os.path.expanduser("~/.local/share/steam-cartridge")


class Plugin:
    async def _main(self):
        self.loop = asyncio.get_running_loop()
        self.env = reconcile.Env(data_dir=_data_dir())
        self.backend = api.Backend(self.env)
        home = getattr(decky, "DECKY_USER_HOME", None) if decky else None
        if home:
            self.backend.key_home = home
        self.state = None
        self.log = api.EventLog()
        self.path_watch = api.PathFixWatch()
        _log("info", "start: observe=%s python=%s", self.backend.settings.data["observe"], sys.version.split()[0])
        self.wake = daemon.Wake()                      # 0.3.6: событие Steam «вышел из сна» → в цикл демона
        self.backend.on_files_changed = self._files_changed   # 0.3.24: «Менеджер игр» закончил перенос
        self.thread = threading.Thread(target=self._run, name="cartridge-daemon", daemon=True)
        self.thread.start()

    def _daemon_error(self, m):
        _log("error", "daemon: %s", m)
        self.log.add("error", 1)

    def _run(self):
        try:
            daemon.run(self.env, on_result=self._on_result, on_error=self._daemon_error, wake=self.wake)
        except Exception as e:  # демон не должен ронять Decky
            _log("error", "cartridge daemon stopped: %s", type(e).__name__)

    def _on_result(self, rep):
        self.seq = getattr(self, "seq", 0) + 1                   # 0.3.13: номер сверки — фронтенд повторяет правку
        rep["seq"] = self.seq                                    # пути не чаще раза на сверку
        self.last_rep = rep
        self.log.reconcile(rep)
        for line in self.path_watch.on_reconcile(rep):           # 0.3.13: проверка правок пути по shortcuts.vdf
            _log("info", "%s", line)
        d = rep["desired"]
        _log("info", "reconcile %s: cards=%d [%s] games=%d observe=%s hide=%d show=%d errors=%d%s",
             ",".join(rep.get("reasons", [])), len(rep.get("cards", [])),
             " ".join("%s%s:%s@%s%s" % (c["uuid"][:8], c["uuid"][c["uuid"].find("~"):] if "~" in c["uuid"] else "",
                                         c["label"], c["mount"], "/" + c["bus"] if c.get("bus") else "")
                      for c in rep.get("cards", [])),
             len(rep.get("games", [])), self.backend.settings.data["observe"], len(d["hide"]), len(d["show"]),
             len(rep.get("errors", [])),
             (" udev->reconcile=%.2fs" % rep["udev_to_reconcile"] if "udev_to_reconcile" in rep else "")
             + (" held_after_resume=%s" % ",".join(u[:8] for u in rep["held"]) if rep.get("held") else ""))
        if rep.get("resume"):
            r = rep["resume"]
            _log("info", "resume check: via=%s %.2fs%s", r["source"], r["seconds"], " TIMEOUT" if r["timeout"] else "")
        if rep.get("path_fixes"):
            _log("info", "path fixes pending: %d (new mount path)", len(rep["path_fixes"]))
        if rep.get("linked_same_game"):
            _log("info", "same game on another drive: %d linked (one shortcut per game)", rep["linked_same_game"])
        for p in rep.get("purged", []):                          # этап 11: запись «файл ни разу не видели» убрана
            _log("info", "db purge (file never seen, tile untouched): %s | %s | %s", p["name"], p["label"], p["rel"])
        if rep.get("gone"):                                      # 0.3.26 (§7): игр больше нет на накопителе
            _log("info", "gone from drive: %d games (db + cartridge); tiles queued: %d",
                 len(rep["gone"]), len(rep.get("tiles_remove") or []))
        if rep.get("gone_ask"):
            _log("info", "gone ask: %s", " ".join("%s:%s=%d" % (a["uuid"][:8], a["folder"], a["n"])
                                                  for a in rep["gone_ask"]))
        if rep.get("removed_now"):
            _log("info", "shortcuts removed by user: %d (will not be re-added)", rep["removed_now"])
        if rep.get("skipped_same_path"):
            _log("warning", "same-path card: %d shortcuts not bound (ROM absent, game known on another card)",
                 rep["skipped_same_path"])
        for e in rep.get("errors", [])[:5]:
            _log("warning", "reconcile error: %s", e)
        try:                                                     # шаг 6: «Найдены новые игры» (манифест + папки)
            offers = self.backend.offers()
            if offers:
                _log("info", "offers: %s", " ".join("%s:%s=%d" % (o["uuid"][:8], o["mode"], o["count"]) for o in offers))
        except Exception as e:  # расчёт предложений не должен ломать сверку
            _log("error", "offers: %s", type(e).__name__)
        self._publish()

    def _publish(self):
        rep = getattr(self, "last_rep", None)
        if rep is None:
            return
        try:                                                     # 0.3.18: внешние без согласия
            waiting = self.backend.drives_pending()
        except Exception as e:  # не должно ломать публикацию состояния
            _log("error", "drives: %s", type(e).__name__)
            waiting = []
        self.state = api.frontend_state(rep, self.backend.settings, self.backend.last_offers,
                                        waiting)                 # «Наблюдение» → desired пустой
        emit = getattr(decky, "emit", None) if decky else None
        if emit:
            asyncio.run_coroutine_threadsafe(emit("cartridge_state", self.state), self.loop)

    async def get_state(self):
        return self.state

    async def system_resumed(self):
        """0.3.6: фронтенд получил событие Steam о выходе из сна → одна проверка накопителей (daemon.begin_resume)."""
        w = getattr(self, "wake", None)
        if w is not None:
            w.notify_resume()
        return True

    async def resync(self, why=""):
        """Сборка 1: фронтенд — Steam готов после старта плагина / сменился аккаунт → одна полная сверка
        (все вставленные накопители + предложения + автодобавление в фронтенде по её итогу)."""
        _log("info", "resync requested: %s", str(why)[:20])
        w = getattr(self, "wake", None)
        if w is not None:
            w.notify_resync()
        return True

    async def get_log(self):
        return self.log.list()

    async def slots_pending(self):
        """Вставленные, но не смонтированные карты (fsck SteamOS / не смонтировал / не читается)."""
        r = await self._safe(self.backend.slots_pending)
        if isinstance(r, list):
            key = tuple(sorted((x["dev"], x["state"], x["fstype"], x.get("reason", "")) for x in r))
            if key != getattr(self, "_slots_key", ()):
                self._slots_key = key
                _log("info", "slots: %s", " ".join("%s=%s(%s:%s)" % k for k in key) or "all mounted")
        return r

    async def is_writing(self):
        return bool(self.backend.writing)

    # --- 0.3.24 «Менеджер игр»: файлы игр — только по команде пользователя в этом окне (CORE_LOGIC §7)
    async def is_moving(self):
        return self.backend.moving()

    def _files_changed(self, job):
        _log("info", "manager move %s: %s %s", job.get("id"), job.get("state"), job.get("error") or "")
        w = getattr(self, "wake", None)
        if w is not None and job.get("installed"):
            w.notify_resync()                          # одна сверка: та же игра на новом накопителе → тот же AppID

    async def manager_list(self, uuid):
        return await self._safe(self.backend.manager_list, uuid)

    async def manager_move(self, uuid, rels, dst_uuid, running_appid=0):
        r = await self._safe(self.backend.manager_move, uuid, list(rels), dst_uuid, running_appid)
        _log("info", "manager move start: %s", r)
        return r

    async def manager_copy(self, uuid, rels, dst_uuid, running_appid=0):
        r = await self._safe(self.backend.manager_copy, uuid, list(rels), dst_uuid, running_appid)
        _log("info", "manager copy start: %s", r)
        return r

    async def manager_status(self):
        return self.backend.manager_status()

    async def manager_cancel(self):
        return self.backend.manager_cancel()

    async def manager_plan_delete(self, uuid, rels, running_appid=0):
        return await self._safe(self.backend.manager_plan_delete, uuid, list(rels), running_appid)

    async def manager_delete(self, token, running_appid=0):
        r = await self._safe(self.backend.manager_delete, token, running_appid)
        _log("info", "manager delete: %s", r)
        if isinstance(r, dict) and r.get("ok"):
            w = getattr(self, "wake", None)
            if w is not None:
                w.notify_resync()
        return r

    async def record_applied(self, account, hidden, shown, via=""):
        # via: event (decky.emit дошёл) / poll (запасной опрос 10 с) / button / restore — для диагностики задержек
        _log("info", "applied: hidden=%d shown=%d via=%s", len(hidden), len(shown), via or "?")
        if hidden:
            self.log.add("hidden", len(hidden))
        if shown:
            self.log.add("shown", len(shown))
        daemon.record_applied(self.env, str(account), [int(x) for x in hidden], [int(x) for x in shown])
        return True

    async def record_path_fixed(self, ok, failed, via="", appids=None):
        """Шаг 2: фронтенд вызвал функции Steam для правки пути (новый путь монтирования карты).
        0.3.13: + какие AppID → журнал «было → стало»; «проверено» — на следующей сверке по shortcuts.vdf."""
        _log("info", "path fixed: ok=%d failed=%d via=%s", int(ok), int(failed), via or "?")
        rep = getattr(self, "last_rep", None)
        ids = [int(a) for a in (appids or []) if isinstance(a, (int, float))]
        for line in self.path_watch.on_sent((rep or {}).get("current_account"), rep, ids):
            _log("info", "%s", line)
        return True

    async def record_auto_added(self, created, linked, failed, art=0, shown=0, ms_add=0, ms_art=0):
        """Шаг 7: фронтенд сам добавил игры с карты (семейный режим / «запомнить: да»). Только числа.
        0.3.3: ярлыки одним проходом (скрытыми) → обложки → показ одним вызовом; время шагов — в журнал."""
        _log("info", "auto added: created=%d linked=%d failed=%d art=%d shown=%d add=%dms art=%dms", int(created),
             int(linked), int(failed), int(art), int(shown), int(ms_add), int(ms_art))
        await asyncio.to_thread(self._publish_offers)
        return True

    # --- экраны (ошибки → {"error": код}, без подробностей путей)
    async def _safe(self, fn, *a):
        try:
            return await asyncio.to_thread(fn, *a)
        except ValueError as e:
            _log("warning", "%s: %s", getattr(fn, "__name__", "call"), e)
            return {"error": str(e)}
        except OSError as e:
            _log("error", "%s: %s", getattr(fn, "__name__", "call"), type(e).__name__)
            return {"error": type(e).__name__}

    async def get_settings(self):
        return self.backend.settings.public()

    def _mode_changed(self, was, now, via):
        """0.3.2: любая смена «Наблюдения» — в журнал и в консоль панели (с причиной)."""
        if bool(was) == bool(now):
            return
        _log("info", "mode: observe %s->%s via %s", "on" if was else "off", "on" if now else "off", via)
        self.log.add("observe_on" if now else "observe_off")

    async def set_setting(self, key, value):
        was = self.backend.settings.data.get("observe")
        r = await self._safe(self.backend.settings.set, key, value)
        _log("info", "set_setting %s=%r -> %s", key, value, "error" if isinstance(r, dict) and "error" in r else "ok")
        if key == "observe" and not (isinstance(r, dict) and "error" in r):
            self._mode_changed(was, self.backend.settings.data["observe"], "setting")
            self._publish()                                      # сразу пересчитать, что отдавать фронтенду
        elif key == "shelf_refresh":
            self._publish()
        return r

    async def restore_all(self):
        r = await self._safe(api.restore_all, self.backend)
        if isinstance(r, dict) and "ids" in r:
            _log("info", "restore_all: plugin_hidden=%d", len(r["ids"]))
            if r["observe_changed"]:
                self._mode_changed(False, True, "restore")
        self._publish()
        return r

    # --- 0.3.2: один живой ярлык на игру на аккаунт; лишние копии; обложки уже добавленных
    async def claim_add(self, uuid, rel):
        r = await self._safe(self.backend.claim_add, uuid, rel)
        if isinstance(r, dict) and r.get("error") == "busy":
            self.log.add("dup_blocked", 1)
        return r

    async def release_claim(self, token):
        return await self._safe(self.backend.release_claim, str(token))

    async def duplicates(self):
        r = await self._safe(self.backend.duplicates)
        if isinstance(r, list):
            _log("info", "duplicates: groups=%d extra=%d", len(r), sum(len(g["remove"]) for g in r))
        return r

    async def plan_remove_duplicates(self, appids):
        r = await self._safe(self.backend.plan_remove_duplicates, [int(x) for x in appids or []])
        _log("info", "plan_remove_duplicates: asked=%d allowed=%s", len(appids or []),
             len(r) if isinstance(r, list) else r)
        return r

    async def art_todo(self):
        r = await self._safe(self.backend.art_todo)
        self._art_log_flush()
        return r

    def _art_log_flush(self):
        """0.3.15: итог SGDB по видам — строкой на игру (без ключа и адресов)."""
        lines = getattr(self.backend, "art_log", None)
        while lines:
            _log("info", "%s", lines.pop(0))

    # 0.3.21: решения фронтенда по окнам (открыл / ждёт / ответ / окно пропало) — строкой в журнал плагина.
    # Только слова из белых списков: никаких имён, путей и номеров аккаунтов.
    _WIN_EVENTS = ("open", "hold", "answered", "closed", "gone", "cap", "lost")
    _WIN_KINDS = ("drive", "prompt", "emu", "-")
    _WIN_WHY = ("try1", "try2", "try3", "user", "user_left", "max_opens", "no_answer", "menu", "login",
                "window_on_screen")

    async def record_window(self, event, kind, why):
        ev, kd, wy = str(event), str(kind), str(why)
        if ev in self._WIN_EVENTS and kd in self._WIN_KINDS and wy in self._WIN_WHY:
            _log("info", "window: %s %s %s", ev, kd, wy)
        return True

    async def record_art(self, ok, failed):
        """Фронтенд поставил обложки уже добавленным ярлыкам. Только числа."""
        _log("info", "art applied: ok=%d failed=%d", int(ok), int(failed))
        if int(ok):
            self.log.add("art", int(ok))
        return True

    # 0.3.8: ключ SteamGridDB — в ответ только 4 последних символа и итог проверки; в журнал — только итог.
    async def sgdb_key_set(self, key):
        return self._key_log("field", await self._safe(self.backend.sgdb_key_set, key))

    async def sgdb_key_from_file(self):
        return self._key_log("file", await self._safe(self.backend.sgdb_key_from_file))

    async def sgdb_key_check(self):
        return self._key_log("check", await self._safe(self.backend.sgdb_key_check))

    async def sgdb_key_clear(self):
        return self._key_log("clear", await self._safe(self.backend.sgdb_key_clear))

    # 0.3.9: ключ с телефона. В журнал — только состояние и итог проверки; адрес, токен и ключ — никогда.
    async def key_phone_start(self, texts=None):
        r = await self._safe(self.backend.key_phone_start, texts if isinstance(texts, dict) else None)
        _log("info", "key phone: start state=%s", r.get("state") if isinstance(r, dict) else "?")
        self._phone_state = None
        return r

    async def key_phone_status(self):
        r = await self._safe(self.backend.key_phone_status)
        st = r.get("state") if isinstance(r, dict) else None
        if st != getattr(self, "_phone_state", None):
            self._phone_state = st
            if st == "done":
                self._key_log("phone", r)
            elif st in ("closed", "expired", "locked", "no_lan"):
                _log("info", "key phone: %s", st)
        return r

    async def key_phone_stop(self):
        return await self._safe(self.backend.key_phone_stop)

    def _key_log(self, via, r):
        if isinstance(r, dict) and "check" in r:
            _log("info", "sgdb key: via=%s check=%s%s", via, r["check"], (" why=" + r["why"]) if r.get("why") else "")
        return r

    async def cards_info(self):
        return await self._safe(self.backend.cards_info)

    async def make_preview(self, uuid):
        return await self._safe(self.backend.make_preview, uuid)

    async def make_write(self, uuid, rels, with_art, sgdb_missing=False):
        _log("info", "card write start: games=%d art=%s sgdb=%s", len(rels), bool(with_art), bool(sgdb_missing))
        r = await self._safe(self.backend.make_write, uuid, list(rels), bool(with_art), bool(sgdb_missing))
        self._art_log_flush()
        _log("info", "card write end: %s", r)
        if isinstance(r, dict) and "games" in r:
            self.log.add("write_drive" if r.get("external") else "write", r["games"])   # 0.3.21
        return r

    async def foreign_games(self, uuid):
        return await self._safe(self.backend.foreign_games, uuid)

    async def card_art(self, uuid, rel):
        return await self._safe(lambda: api.read_art_b64(self.backend._card(uuid)["mount"], rel))

    async def mark_created(self, appid, account=None):
        return await self._safe(self.backend.mark_created, int(appid), account)

    async def gone_answer(self, uuid, folder, remove):
        """0.3.26: окно «С накопителя пропали все игры (N)» — «Нет» / «Убрать»."""
        r = await self._safe(self.backend.gone_answer, uuid, folder, bool(remove))
        _log("info", "gone answer: %s %s -> %s", str(uuid)[:8], "remove" if remove else "no", r)
        w = getattr(self, "wake", None)
        if w is not None:
            w.notify_resync()
        return r

    # 0.4.0 вкладка «Обложки»
    async def covers_list(self, uuid):
        return await self._safe(self.backend.covers_list, uuid)

    async def cover_card(self, uuid, rel):
        return await self._safe(self.backend.cover_card, uuid, rel)

    async def cover_set(self, uuid, rel, kind, path, force=False):
        r = await self._safe(self.backend.cover_set, uuid, rel, kind, path, bool(force))
        short = {k: v for k, v in r.items() if k not in ("b64",)} if isinstance(r, dict) else r
        _log("info", "cover set %s: %s", kind, short)                      # без пути и имени игры
        return r

    async def cover_remove(self, uuid, rel, kind):
        r = await self._safe(self.backend.cover_remove, uuid, rel, kind)
        _log("info", "cover remove %s: %s", kind, r)
        return r

    async def cover_info(self):
        return await self._safe(self.backend.cover_info)

    async def art_applied(self, items):
        return await self._safe(self.backend.art_applied, list(items or []))

    async def drives_list(self):
        return await self._safe(self.backend.drives_list)

    async def drive_reset(self, uuid):
        """0.4.0 «Забыть и добавить заново» — только вставленный."""
        r = await self._safe(self.backend.drive_reset, uuid)
        _log("info", "drive reset: %s -> %s", str(uuid)[:8], r)
        w = getattr(self, "wake", None)
        if w is not None:
            w.notify_resync()
        return r

    async def drive_forget(self, uuid):
        """0.4.0 «Забыть накопитель» — только невставленный."""
        r = await self._safe(self.backend.drive_forget, uuid)
        _log("info", "drive forget: %s -> %s", str(uuid)[:8], r)
        w = getattr(self, "wake", None)
        if w is not None:
            w.notify_resync()
        return r

    async def gone_tiles_done(self, account, removed, failed):
        """0.3.26: фронтенд убрал плитки игр, которых нет на накопителе (функцией Steam)."""
        _log("info", "gone tiles: removed=%d failed=%d", len(removed or []), len(failed or []))
        return await self._safe(self.backend.gone_tiles_done, account, removed)

    async def shelf_refreshed(self, how, why):
        """0.3.26: полка на главной обновлена после смены набора игр — одна строка в журнал."""
        _log("info", "shelf refresh: %s (%s)", str(how)[:24], str(why)[:24])
        return True

    async def record_merged(self, removed, failed):
        """Сборка 1, план №2: фронтенд убрал лишние копии ярлыков (созданные плагином) — только журнал."""
        _log("info", "merge: removed=%d failed=%d (plugin-made duplicates, not 'removed by user')",
             len(removed or []), len(failed or []))
        if removed:
            self.log.add("merged", len(removed))
        return True

    async def register_shortcut(self, uuid, rel, appid, account=None, name="", token=None):
        r = await self._safe(self.backend.register_shortcut, uuid, rel, int(appid), account, name, token)
        _log("info", "register_shortcut: %s", r["error"] if isinstance(r, dict) else "ok")
        if isinstance(r, dict) and r.get("error") == "duplicate":
            self.log.add("dup_blocked", 1)
        return r

    async def forget_removed(self, uuid, rel):
        return await self._safe(self.backend.forget_removed, uuid, rel)

    async def removed_games(self):
        return await self._safe(self.backend.removed_games)

    async def sgdb_art(self, name, kinds):
        """Шаг 8: недостающие обложки из SteamGridDB (ключ остаётся в бэкенде, в журнал — только код ошибки)."""
        r = await self._safe(self.backend.sgdb_art, name, list(kinds))
        self._art_log_flush()
        _log("info", "sgdb: %s", r["error"] if isinstance(r, dict) and "error" in r else "ok:%d" % len(r or {}))
        return r

    async def new_games(self, uuid):
        return await self._safe(self.backend.new_games, uuid)

    async def kept_shown(self, appids):
        """0.4.0: пользователь сам показал в Steam игру из «Оставить скрытыми» → отметка снимается."""
        r = await self._safe(self.backend.kept_shown, list(appids or []))
        _log("info", "kept shown by user: %s", r)
        return r

    async def repair_keep(self, appids):
        """0.3.24 окно «Скрытые игры»: «Оставить скрытыми» / снятые галочки."""
        r = await self._safe(self.backend.repair_keep, list(appids))
        _log("info", "repair: keep=%s", r)
        return r

    async def repair_shown(self, n):
        _log("info", "repair: shown=%d", int(n))
        return True

    async def decline(self, uuid, rels):
        return await self._safe(self.backend.decline, uuid, list(rels))

    async def forgot_done(self, uuid, unpicked=None):
        # 0.4.0 (CORE_LOGIC §7): окно забытого накопителя закончило — дальше как обычно (и семейный режим)
        r = await self._safe(self.backend.forgot_done, uuid, list(unpicked or [])[:5000])
        await asyncio.to_thread(self._publish_offers)
        return r

    async def snooze(self, uuid, rels=None):
        r = await self._safe(self.backend.snooze, uuid, list(rels or [])[:5000])
        await asyncio.to_thread(self._publish_offers)
        return r

    def _publish_offers(self):
        try:
            self.backend.offers()
        except Exception as e:
            _log("error", "offers: %s", type(e).__name__)
        self._publish()

    async def drive_approve(self, uuid):
        """0.3.18: «Использовать как картридж» — согласие на этот внешний накопитель (навсегда, для всех аккаунтов),
        затем одна полная сверка (как при вставке). Окно «Найден картридж» фронтенд открывает сам."""
        r = await self._safe(self.backend.drive_approve, uuid)
        if isinstance(r, dict) and r.get("ok"):
            _log("info", "drive approved: %s%s", str(uuid)[:8], "" if r.get("new") else " (already)")
            w = getattr(self, "wake", None)
            if w is not None:
                w.notify_resync()
        return r

    async def drives_pending(self):
        return await self._safe(self.backend.drives_pending)

    async def remember(self, uuid, answer):
        r = await self._safe(self.backend.remember, uuid, answer)
        await asyncio.to_thread(self._publish_offers)
        return r

    # --- 0.3.3: ручной выбор эмулятора (окно при переносе + раздел «Эмуляторы»), путь — только на этом Деке
    async def emu_missing(self, uuid):
        return await self._safe(self.backend.emu_missing, uuid)

    async def emu_prompt_done(self, uuid, answer=""):
        r = await self._safe(self.backend.emu_prompt_done, uuid)
        _log("info", "emu prompt done: %s", str(answer)[:10] or "-")
        await asyncio.to_thread(self._publish_offers)
        return r

    async def emu_check(self, system, path):
        return await self._safe(self.backend.emu_check, str(system), str(path))

    async def emu_platforms(self):
        return await self._safe(self.backend.emu_platforms)

    async def emu_set(self, system, path, force=False):
        r = await self._safe(self.backend.emu_set, str(system), str(path), bool(force))
        _log("info", "emu set %s: %s", system, r.get("error") if isinstance(r, dict) and "error" in r
             else ("saved" if isinstance(r, dict) and r.get("saved") else "warn:%s" % ",".join(r.get("warnings", []))))
        if isinstance(r, dict) and r.get("saved"):
            await asyncio.to_thread(self._publish_offers)        # эмулятор появился → игры спросить заново
        return r

    async def emu_reset(self, system):
        r = await self._safe(self.backend.emu_reset, str(system))
        _log("info", "emu reset %s", system)
        await asyncio.to_thread(self._publish_offers)
        return r

    async def emu_rescan(self):
        r = await self._safe(self.backend.emu_rescan)
        await asyncio.to_thread(self._publish_offers)
        return r

    async def waiting_games(self):
        return await self._safe(self.backend.waiting_games)

    async def migrate_info(self, hidden_now):
        return await self._safe(self.backend.migrate_info, list(hidden_now))

    async def migrate_trust(self, appids):
        return await self._safe(self.backend.migrate_trust, list(appids))

    async def migrate_skip(self):
        return await self._safe(self.backend.migrate_skip)

    # 0.3.16: раздел «Помощь» (scm/helpinfo.py). Отдельно от сверки: базы, ярлыки, слоты, обложки не трогает.
    def _help_paths(self):
        home = (getattr(decky, "DECKY_USER_HOME", None) if decky else None) or os.path.expanduser("~")
        here = os.path.dirname(os.path.abspath(__file__))
        return {"plugin": (getattr(decky, "DECKY_PLUGIN_DIR", None) if decky else None) or here,
                "homebrew": (getattr(decky, "DECKY_HOME", None) if decky else None) or os.path.join(home, "homebrew"),
                "logs": (getattr(decky, "DECKY_PLUGIN_LOG_DIR", None) if decky else None)
                        or os.path.join(home, "homebrew", "logs", "Cartridge"),
                "downloads": os.path.join(home, "Downloads")}

    def _help_info(self):
        p = self._help_paths()
        return {"url": helpinfo.REPORT_URL,
                "qr": ["".join(map(str, row)) for row in qr.encode(helpinfo.REPORT_URL)[0]],
                "versions": helpinfo.read_versions(p["plugin"], p["homebrew"], decky)}

    async def help_info(self):
        return await self._safe(self._help_info)

    def _help_save_log(self, persona, account):
        p = self._help_paths()
        accs = helpinfo.account_ids(self.env.steam_root)
        names = {str(persona): str(account)} if persona and account else {}
        return helpinfo.save_log(p["downloads"], p["logs"], helpinfo.read_versions(p["plugin"], p["homebrew"], decky),
                                 key=sgdb.read_key(self.backend.settings.key_path) or "", accounts=accs, names=names)

    async def help_save_log(self, persona="", account=""):
        r = await self._safe(self._help_save_log, str(persona or "")[:64], str(account or "")[:20])
        if isinstance(r, dict) and "file" in r:
            _log("info", "help: log saved to Downloads (%s)", r["name"])
            return {"file": "~/Downloads/" + r["name"], "name": r["name"]}
        _log("info", "help: log not saved (%s)", r.get("error") if isinstance(r, dict) else "?")
        return r

    async def _unload(self):
        # поток-демон завершится вместе с процессом плагина; сервер ключа (0.3.9) закрываем явно
        try:
            self.backend.key_phone_stop()
        except Exception:
            pass

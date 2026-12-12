"""Координатор: все события → ОДИН reconcile_state() (разделы 39–41).

- Цикл не блокируется: источники опрашиваются по своим интервалам, событие только ставит причину в очередь.
- Склейка: причины, пришедшие в окне DEBOUNCE с.момента первой, обрабатываются одной сверкой
  (двойные udev «диск + раздел», несколько записей shortcuts.vdf от SRM и т. п.).
- После udev-подсказки источник монтирования проверяется сразу и ещё несколько раз (UDEV_RECHECK) —
  отдельными короткими задачами, без ожидания в цикле (раздел 17).
- Ошибка сверки не останавливает демона: записывается, следующее событие вызовет сверку снова.
Вызовов Steam здесь нет: результат — desired (show/hide) для адаптера (этапы 7–8).
"""
import os
import select
import subprocess
import time

from . import db as db_mod
from . import events as ev
from . import reconcile

DEBOUNCE = 1.5
IMMEDIATE = {ev.BOOT, ev.SD_ADD, ev.FRONTEND}            # без окна склейки: карта вставлена → игры показать сразу.
                                            # SD_REMOVE / LIBRARY_CHANGED / прочие — через DEBOUNCE.
MOUNT_POLL = 1.0                            # с: опрос /proc/self/mountinfo — ТОЛЬКО если события недоступны
MOUNT_EVENT_IDLE = 3600.0                   # 0.3.6: есть события mountinfo (MountWatch) → секундного опроса нет
UDEV_RECHECK = (0.5, 2, 5, 10, 20, 40)     # с после udev-подсказки: automount + fsck на SteamOS занимает ~3–10 с
                                            # (29.11.2026 на Деке: e2fsck 1,5 ТБ после выдёргивания — ~11 с)
RESUME_GRACE = 20.0                         # с: ПРЕДЕЛ ожидания после пробуждения (если события не пришли)
SETTLE_CMD = ["udevadm", "settle", "--timeout=%d" % int(RESUME_GRACE)]   # без root: ждёт пустую очередь udev
UDEV_TIMING_MAX = 120                       # с: дольше — это не та вставка, время в журнал не пишем


def desired_visibility(report: dict) -> dict:
    """Раздел 44 + «не отменять ручное скрытие»:
    eligible = ROM есть + AppID текущего аккаунта известен + карта подключена;
    hide     = всё остальное с известным AppID текущего аккаунта (разделы 5, 6, 9, 11, 12, 42);
    show     = eligible ∩ «скрыто плагином» — игру, скрытую пользователем вручную, плагин НЕ показывает.
    0.3.6: одна игра на ДВУХ вставленных накопителях (тот же ключ игры, folders.game_key) — видна одна: с накопителя,
               вставленного раньше (since), при равенстве — по UUID. Остальные копии скрыты; вынули главный —
               сразу видна копия с другого."""
    eligible, hide = eligible_hide(report)
    hide |= set(report.get("orphans", []))          # этап 3 (б): ярлык на известный накопитель без игры — скрыт
    hide -= eligible                                # один AppID на двух путях: присутствует хоть где-то → не скрывать
    show = eligible & set(report.get("plugin_hidden", []))
    return {"show": sorted(show), "hide": sorted(hide)}


def eligible_hide(report: dict):
    """(eligible, hide) по играм сверки — общая часть desired_visibility и окна «Скрытые игры» (0.3.24)."""
    eligible, hide = set(), set()
    best = {}                                        # ключ игры → (since, uuid) главного накопителя
    for g in report["games"]:
        if g["present"] and g["card_mounted"] and g.get("key"):
            cand = (g.get("since", 0), g["uuid"])
            if g["key"] not in best or cand < best[g["key"]]:
                best[g["key"]] = cand
    for g in report["games"]:
        ids = g.get("appids_current")             # 0.3.2: основной ярлык + лишние копии на тот же ROM
        if ids is None:
            ids = [g["appid_current"]] if g["appid_current"] is not None else []
        ok = g["present"] and g["card_mounted"]
        if ok and g.get("key") in best and best[g["key"]][1] != g["uuid"]:
            ok = False                               # та же игра видна с другого накопителя
        for aid in ids:
            (eligible if ok else hide).add(aid)
    return eligible, hide


# 0.3.24, причина Б — разовая починка (решение владельца 11.12.2026, вариант (б)): плитки игр со вставленного
# накопителя, которые плагин показал бы, но их нет в записи «скрыто плагином» (застряли из-за старой ошибки — или
# скрыты пользователем руками) и нет в «Оставить скрытыми» этого аккаунта. Скрыта ли плитка в Steam, знает только
# фронтенд (BIsHidden) — он и решает, есть ли что спрашивать. Сами такие плитки плагин НЕ показывает никогда — только
# по «Показать отмеченные» в окне. → [{uuid, label, mount_id, games: [{appid, name, kind: emu|pc|foreign}]}].
def repair_groups(report: dict, kept=()) -> list:
    eligible, _hide = eligible_hide(report)
    skip = set(report.get("plugin_hidden", [])) | {int(x) for x in kept}
    made = set(report.get("created_current", []))
    cards = {c["uuid"]: c for c in report.get("cards", [])}
    out, seen = {}, set()
    for g in report.get("games", []):
        if not (g.get("present") and g.get("card_mounted")) or g["uuid"] not in cards:
            continue
        for aid in g.get("appids_current") or []:
            if aid not in eligible or aid in skip or aid in seen:
                continue
            seen.add(aid)
            kind = "foreign" if aid not in made else ("pc" if str(g["rel"]).startswith("Proton/PC/Games/") else "emu")
            c = cards[g["uuid"]]
            grp = out.setdefault(g["uuid"], {"uuid": g["uuid"], "label": c.get("label", ""),
                                             "mount_id": c.get("mount_id", ""), "games": []})
            grp["games"].append({"appid": aid, "name": g.get("name") or os.path.basename(g["rel"]), "kind": kind})
    for grp in out.values():
        grp["games"].sort(key=lambda x: (x["name"].lower(), x["appid"]))
    return [out[u] for u in sorted(out, key=lambda u: (cards[u].get("label", ""), u))]


def reconcile_state(env, reasons, prev=None) -> dict:
    """Единая сверка для BOOT / SD_ADD / SD_REMOVE / ROM_CHANGED / LIBRARY_CHANGED / ACCOUNT_CHANGED / RESUME.
    desired — ПОЛНОЕ желаемое состояние: адаптер применяет его идемпотентно (сверка с BIsHidden) и сообщает
    обратно record_applied(). changes — только для журнала (разница с прошлой сверкой)."""
    rep = reconcile.primary_check(env)
    rep["reasons"] = sorted(reasons)
    rep["desired"] = desired_visibility(rep)
    same = prev is not None and prev.get("current_account") == rep["current_account"]
    ps = set(prev["desired"]["show"]) if same else set()
    ph = set(prev["desired"]["hide"]) if same else set()
    rep["changes"] = {"show": sorted(set(rep["desired"]["show"]) - ps),
                      "hide": sorted(set(rep["desired"]["hide"]) - ph)}
    return rep


def record_applied(env, account, hidden=(), shown=()):
    """Вызывает адаптер после применения desired: hidden — реально скрытые им (были видимы),
    shown — реально показанные. Только так AppID попадает в «скрыто плагином»."""
    d = db_mod.load(env.db_path)
    db_mod.record_applied(d, account, hidden, shown)
    db_mod.save(env.db_path, d)


def rom_paths(report: dict) -> list:
    mounts = {c["uuid"]: c["mount"] for c in report["cards"]}
    return [os.path.join(mounts[g["uuid"]], g["rel"]) for g in report["games"] if g["uuid"] in mounts]


class Coordinator:
    def __init__(self, env, sources, clock=time.monotonic, on_result=None, on_error=None, settle_spawn=None):
        self.env, self.clock, self.on_result, self.on_error = env, clock, on_result, on_error
        self.settle_spawn = settle_spawn                # None → не ждём udev (тесты); боевой — _spawn_settle
        self.resume_log = None
        self.sched = {s.name: ev.Scheduled(s, iv) for s, iv in sources}
        self.pending, self.deadline = set(), None
        self.last, self.errors, self.runs = None, [], 0
        self.last_udev_add = None                       # monotonic последней udev-подсказки «add» (для журнала)
        self.resume = None                              # 0.3.6: идёт проверка после сна (см. begin_resume)
        self.resume_done_at = None

    # --- очередь
    def _queue(self, e, now):
        self.pending.add(e.kind)
        due = now if e.kind in IMMEDIATE else now + DEBOUNCE
        self.deadline = due if self.deadline is None else min(self.deadline, due)

    def start(self):
        now = self.clock()
        for s in self.sched.values():                  # снимки «как сейчас», без ложных событий
            s.source.poll(now)
            s.due = now + s.interval
        self._queue(ev.Event(ev.BOOT), now)             # первичная проверка не ждёт udev (разделы 13–15)

    def request(self, kind):
        """Сборка 1: полная сверка по просьбе фронтенда (как BOOT: все вставленные накопители, предложения,
        автодобавление). Склеивается с другими причинами; после сна — уходит в ту же одну сверку."""
        self._queue(ev.Event(kind), self.clock())

    def feed_udev(self, lines):
        u = self.sched.get("udev")
        if u:
            u.source.feed(lines)
            u.due = self.clock()

    # --- один шаг цикла (быстрый)
    def step(self):
        now = self.clock()
        for name, s in self.sched.items():
            due = min([s.due] + s.hints)
            if now < due:
                continue
            s.hints = [h for h in s.hints if h > now]
            s.due = now + s.interval
            try:
                got = s.source.poll(now)
            except Exception as e:                      # источник сломался — цикл живёт
                self._error("%s: %s" % (name, type(e).__name__))
                continue
            for e in got:
                if e.kind == ev.RESUME:                    # во сне CLOCK_MONOTONIC стоял → проверить всё сейчас,
                    for other in self.sched.values():      # события склеятся в ту же сверку
                        if other is not s:
                            other.due = now
                    self.begin_resume("clock")             # 0.3.6: запасной путь, если событие Steam не пришло
                    continue
                if e.kind == ev.UDEV_HINT:
                    if e.detail.startswith("add ") and (self.last_udev_add is None or now - self.last_udev_add > 5):
                        self.last_udev_add = now                 # первая подсказка вставки (диск+раздел склеиваются)
                    m = self.sched.get("mount")
                    if m:
                        m.hints = sorted(set(m.hints) | {now + d for d in UDEV_RECHECK})
                    continue
                self._queue(e, now)
        if self.resume is not None:
            self._resume_step(now)
        if self.pending and now >= self.deadline and self.resume is None:   # после сна — одна сверка в конце
            reasons, self.pending, self.deadline = self.pending, set(), None
            try:
                self.last = reconcile_state(self.env, reasons, self.last)
                self.runs += 1
                if self.resume_log is not None and ev.RESUME in reasons:
                    self.last["resume"], self.resume_log = self.resume_log, None
                if ev.SD_ADD in reasons and self.last_udev_add is not None and now - self.last_udev_add < UDEV_TIMING_MAX:
                    self.last["udev_to_reconcile"] = round(now - self.last_udev_add, 2)   # вставка → сверка, с
                    self.last_udev_add = None
                r = self.sched.get("rom")
                if r:
                    r.source.set_paths(rom_paths(self.last))
                if self.on_result:
                    self.on_result(self.last)
            except Exception as e:
                self._error("reconcile: %s" % type(e).__name__)
        return self.last

    # --- 0.3.6: после сна — события системы и ОДНА сверка, без опросов и без лишнего ожидания:
    #   1) пробуждение: событие Steam (фронтенд → notify_resume) или, запасной путь, часы (ResumeSource);
    #   2) `udevadm settle` (без root) — ждём, пока udev закончит подключение устройств (процесс завершился →
    #      его stdout закрылся → select просыпается);
    #   3) накопители, бывшие до сна: смонтирован → ок; устройство есть (/dev/disk/by-uuid), но ещё не смонтировано →
    #      ждём изменения таблицы монтирования (POLLPRI на /proc/self/mountinfo, select); устройства нет → вынут;
    #   4) одна сверка: на месте — ничего не меняется, нет — игры скрываются как обычно.
    #   Пока идёт проверка, сверки не выполняются (причины копятся и уйдут в ту же одну сверку).
    #   RESUME_GRACE — только предел, если ожидание не завершилось.
    def begin_resume(self, source):
        now = self.clock()
        if self.resume is not None:
            return False
        if self.resume_done_at is not None and now - self.resume_done_at < RESUME_GRACE:
            return False                                # то же пробуждение пришло вторым путём (Steam + часы)
        cards = [c["uuid"] for c in (self.last or {}).get("cards", [])]
        proc = None
        if self.settle_spawn is not None:
            try:
                proc = self.settle_spawn()
            except (OSError, ValueError):
                proc = None                             # нет udevadm — сразу к проверке накопителей
        mfd = None
        try:
            mfd = open(self.env.mountinfo, "rb")        # POLLPRI при любом mount/umount
            mfd.read()
        except OSError:
            mfd = None
        self.resume = {"until": now + RESUME_GRACE, "proc": proc, "cards": cards, "source": source,
                       "mfd": mfd, "start": now}
        self._resume_step(now)
        return True

    def _settled(self, r):
        p = r["proc"]
        if p is None:
            return True
        if p.poll() is None:
            return False
        try:
            if p.stdout:
                p.stdout.close()
        except Exception:
            pass
        r["proc"] = None
        return True

    def _resume_waiting(self, r):
        """Накопители до сна, у которых устройство уже есть, а монтирования ещё нет (SteamOS вот-вот смонтирует)."""
        from . import cards as cards_mod
        mounted = {c["uuid"] for c in cards_mod.env_cards(self.env)}
        out = []
        for u in r["cards"]:
            if u in mounted:
                continue
            if os.path.exists(os.path.join(self.env.by_uuid, u.split("~")[0])):
                out.append(u)                           # ссылка ведёт на живое устройство
        return out

    def _resume_step(self, now):
        r = self.resume
        if r["mfd"] is not None:
            try:
                r["mfd"].seek(0)
                r["mfd"].read()                         # сбросить флаг изменения таблицы монтирования
            except OSError:
                pass
        timeout = now >= r["until"]
        if not timeout:
            if not self._settled(r):
                return
            if self._resume_waiting(r):
                return
        if r["proc"] is not None:
            try:
                r["proc"].terminate()
            except Exception:
                pass
        if r["mfd"] is not None:
            r["mfd"].close()
        self.resume, self.resume_done_at = None, now
        m = self.sched.get("mount")                     # что изменилось в монтировании — в ту же одну сверку
        if m:
            try:
                for e in m.source.poll(now):
                    self.pending.add(e.kind)
            except Exception as e:
                self._error("mount: %s" % type(e).__name__)
            m.due = now + m.interval
        self.resume_log = {"source": r["source"], "seconds": round(now - r["start"], 2), "timeout": timeout}
        self.pending.add(ev.RESUME)
        self.deadline = now                             # одна сверка — сразу

    def mount_changed(self):
        """0.3.6: ядро сообщило об изменении таблицы монтирования (POLLPRI) → проверить источник монтирования сейчас."""
        m = self.sched.get("mount")
        if m:
            m.due = self.clock()

    def wait_fds(self):
        """Для select: (чтение, исключительные) — процесс settle и таблица монтирования, только пока идёт проверка."""
        r = self.resume
        if r is None:
            return [], []
        rd = []
        p = r["proc"]
        if p is not None and getattr(p, "stdout", None) is not None:
            try:
                rd.append(p.stdout.fileno())
            except (OSError, ValueError):
                pass
        return rd, ([r["mfd"].fileno()] if r["mfd"] is not None else [])

    def _error(self, msg):
        """Ошибка не останавливает цикл: в список (последние 100) и в журнал плагина, если он подключён."""
        self.errors = (self.errors + [msg])[-100:]
        if self.on_error:
            try:
                self.on_error(msg)
            except Exception:
                pass

    def next_wakeup(self):
        times = [min([s.due] + s.hints) for s in self.sched.values()]
        if self.deadline is not None and self.resume is None:     # пока идёт проверка после сна — сверки ждут
            times.append(self.deadline)
        if self.resume is not None:
            times.append(self.resume["until"])
        return max(0.0, min(times) - self.clock()) if times else 1.0


def default_sources(env, mount_interval=MOUNT_POLL):
    return [(ev.MountSource(env.mountinfo, env.by_uuid, env.media_root, getattr(env, "udev_data", None)), mount_interval),
            (ev.UdevSource(), 3600.0),
            (ev.LibrarySource(env.steam_root), 3.0),
            (ev.AccountSource(env.steam_root), 3.0),
            (ev.RomSource(), 30.0),
            (ev.ResumeSource(), 5.0)]


UDEV_CMD = ["udevadm", "monitor", "--udev", "--property", "--subsystem-match=block"]
UDEV_BACKOFF = (5, 10, 30, 60, 300)
UDEV_MAX_BUF = 1024 * 1024
MIN_WAIT = 0.05                                      # нижняя граница ожидания цикла — никогда не крутимся без паузы


def _spawn_udev():
    return subprocess.Popen(UDEV_CMD, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)


class UdevReader:
    """udevadm monitor как необязательная подсказка. Чтение — os.read байтами в свой буфер, режем по \\n.
    EOF / смерть процесса / нет udevadm → процесс закрывается, перезапуск через паузу (UDEV_BACKOFF);
    пока его нет, демон работает по опросу mountinfo (MountSource)."""

    def __init__(self, spawn=_spawn_udev, clock=time.monotonic, backoff=UDEV_BACKOFF):
        self.spawn, self.clock, self.backoff = spawn, clock, backoff
        self.proc, self.fd, self.buf = None, None, b""
        self.failures, self.restart_at, self.deaths = 0, 0.0, 0

    def start(self):
        try:
            self.proc = self.spawn()
            self.fd = self.proc.stdout.fileno()
            os.set_blocking(self.fd, False)
        except (OSError, ValueError):
            self._die()

    def fileno(self):
        return self.fd

    def _die(self):
        if self.proc is not None:
            try:
                self.proc.terminate()
                self.proc.wait(timeout=2)
            except Exception:
                pass
            try:
                self.proc.stdout.close()
            except Exception:
                pass
        self.proc, self.fd, self.buf = None, None, b""
        self.deaths += 1
        self.restart_at = self.clock() + self.backoff[min(self.failures, len(self.backoff) - 1)]
        self.failures += 1

    def read_lines(self):
        """Всё доступное сейчас (без блокировки) → список полных строк. Неполная строка остаётся в буфере."""
        if self.fd is None:
            return []
        eof = False
        while True:
            try:
                chunk = os.read(self.fd, 65536)
            except BlockingIOError:
                break
            except OSError:
                eof = True
                break
            if not chunk:
                eof = True
                break
            self.buf += chunk
            if len(self.buf) > UDEV_MAX_BUF:                 # мусор без переводов строк — сбросить
                self.buf = b""
        *lines, self.buf = self.buf.split(b"\n")
        out = [ln.decode("utf-8", "replace") for ln in lines]
        if eof or (self.proc is not None and self.proc.poll() is not None):
            if self.buf:
                out.append(self.buf.decode("utf-8", "replace"))
            out.append("")                                  # закрыть последний блок
            self._die()
        elif out:
            self.failures = 0                                # живой и шлёт данные — сбросить паузы
        return out

    def maybe_restart(self):
        if self.fd is None and self.clock() >= self.restart_at:
            self.start()

    def wakeup_in(self):
        return 3600.0 if self.fd is not None else max(0.0, self.restart_at - self.clock())


class MountWatch:
    """0.3.6: события таблицы монтирования без опроса и без root: /proc/self/mountinfo при каждом mount/umount
    сообщает POLLPRI (в select — «исключительное состояние»). Ядро сбрасывает флаг само при опросе."""

    def __init__(self, path="/proc/self/mountinfo"):
        self.f = open(path, "rb")
        self.f.read()

    def fileno(self):
        return self.f.fileno()

    def close(self):
        self.f.close()


class Wake:
    """0.3.6: сигнал в цикл демона из другого потока (событие Steam «вышел из сна» → notify). Без опроса: pipe в select."""

    def __init__(self):
        self.r, self.w = os.pipe()
        os.set_blocking(self.r, False)
        os.set_blocking(self.w, False)
        self.resume = False
        self.resync = False

    def notify_resync(self):
        """Сборка 1: фронтенд — Steam готов (старт плагина) или сменился аккаунт → одна полная сверка."""
        self.resync = True
        try:
            os.write(self.w, b"s")
        except OSError:
            pass

    def take_resync(self):
        got, self.resync = self.resync, False
        return got

    def notify_resume(self):
        self.resume = True
        try:
            os.write(self.w, b"r")
        except OSError:
            pass

    def drain(self):
        try:
            while os.read(self.r, 4096):
                pass
        except (BlockingIOError, OSError):
            pass
        got, self.resume = self.resume, False
        return got


def _spawn_settle():
    return subprocess.Popen(SETTLE_CMD, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)


def loop_once(c, udev, select_fn=select.select, wake=None, mwatch=None):
    """Один проход боевого цикла (вынесен для тестов)."""
    udev.maybe_restart()
    fds = [udev.fileno()] if udev.fileno() is not None else []
    rx, xx = c.wait_fds() if hasattr(c, "wait_fds") else ([], [])
    if wake is not None:
        rx = rx + [wake.r]
    if mwatch is not None:
        xx = xx + [mwatch.fileno()]
    timeout = max(MIN_WAIT, min(c.next_wakeup(), udev.wakeup_in(), 5.0))
    r, _, x = select_fn(fds + rx, [], xx, timeout)
    if mwatch is not None and mwatch.fileno() in x:
        c.mount_changed()
    if udev.fileno() is not None and udev.fileno() in r:
        lines = udev.read_lines()
        if lines:
            c.feed_udev(lines)
    if wake is not None and wake.r in r:
        if wake.drain():
            c.begin_resume("steam")
        if wake.take_resync():
            c.request(ev.FRONTEND)
    c.step()
    return timeout


def run(env=None, on_result=None, on_error=None, wake=None):  # pragma: no cover — живой цикл, в тестах не запускается
    """Боевой цикл (для бэкенда плагина). udevadm monitor / settle — только чтение событий, без root."""
    env = env or reconcile.Env()
    try:
        mwatch = MountWatch(env.mountinfo)               # 0.3.6: монтирование — по событиям ядра
    except OSError:
        mwatch = None                                    # нет событий — запасной путь: опрос раз в MOUNT_POLL
    c = Coordinator(env, default_sources(env, MOUNT_EVENT_IDLE if mwatch else MOUNT_POLL),
                    on_result=on_result, on_error=on_error, settle_spawn=_spawn_settle)
    udev = UdevReader()
    udev.start()
    c.start()
    try:
        while True:
            loop_once(c, udev, wake=wake, mwatch=mwatch)
    finally:
        if udev.proc is not None:
            udev.proc.terminate()

"""Этапы 5, 6, 9, 10 + сон: источники событий. Ни один источник не блокирует цикл (раздел 17):
каждый вызывается координатором коротко и только возвращает список событий.

SD_ADD / SD_REMOVE  — MountSource: разница множества карт (UUID) по /proc/self/mountinfo. Это и есть
                      «дождаться automount»: событие возникает, когда карта реально смонтирована/исчезла.
                      UdevSource: строки `udevadm monitor --udev --property -s block` → подсказка «проверь
                      монтирование сейчас и ещё несколько раз» (диск+раздел склеиваются координатором).
ROM_CHANGED         — RomSource: дешёвая проверка stat известных ROM на смонтированных картах (удаление/появление).
LIBRARY_CHANGED     — StatSource на shortcuts.vdf всех аккаунтов (SRM пишет несколько раз → окно склейки).
ACCOUNT_CHANGED     — AccountSource: новая строка [Logged On] с другим аккаунтом в connection_log.
RESUME              — ResumeSource: рост (CLOCK_BOOTTIME − CLOCK_MONOTONIC) = время, проведённое во сне. Без D-Bus.
"""
import os
import re
import time
from dataclasses import dataclass, field

from . import accounts as acc_mod
from . import cards as cards_mod

BOOT, SD_ADD, SD_REMOVE, ROM_CHANGED, LIBRARY_CHANGED, ACCOUNT_CHANGED, RESUME, UDEV_HINT = (
    "BOOT", "SD_ADD", "SD_REMOVE", "ROM_CHANGED", "LIBRARY_CHANGED", "ACCOUNT_CHANGED", "RESUME", "UDEV_HINT")
# Сборка 1: фронтенд просит полную сверку — Steam готов после старта / сменился аккаунт в интерфейсе Steam.
FRONTEND = "FRONTEND"

_BLOCK_DEV = re.compile(r"^/dev/(mmcblk\d+|sd[a-z]+)(p?\d+)?$")


@dataclass(frozen=True)
class Event:
    kind: str
    detail: str = ""


# ------------------------------------------------------------------ udev (подсказка)
def parse_udev_blocks(lines):
    """Строки `udevadm monitor --udev --property` → [dict свойств] (блоки разделены пустой строкой)."""
    out, cur = [], {}
    for line in lines:
        line = line.rstrip("\n")
        if not line:
            if cur:
                out.append(cur)
            cur = {}
            continue
        if "=" in line and not line.startswith(("UDEV ", "KERNEL[", "monitor ")):
            k, v = line.split("=", 1)
            cur[k] = v
    if cur:
        out.append(cur)
    return out


def udev_to_event(props: dict):
    """Блок свойств udev → Event(UDEV_HINT, '<add|remove> <диск>') или None. Диск = mmcblk0 / sda (без раздела)."""
    if props.get("SUBSYSTEM") != "block" or props.get("ACTION") not in ("add", "remove", "change"):
        return None
    m = _BLOCK_DEV.match(props.get("DEVNAME", ""))
    if not m:
        return None
    return Event(UDEV_HINT, "%s %s" % (props["ACTION"], m.group(1)))


class UdevSource:
    """Читает уже прочитанные строки (их кладёт цикл из неблокирующего канала udevadm). Здесь — только разбор."""
    name = "udev"

    def __init__(self):
        self._buf = []

    def feed(self, lines):
        self._buf.extend(lines)

    def poll(self, now):
        """Разбирает только ЗАВЕРШЁННЫЕ блоки (до последней пустой строки); остаток ждёт следующего вызова."""
        cut = 0
        for i in range(len(self._buf) - 1, -1, -1):
            if not self._buf[i].strip():
                cut = i + 1
                break
        done, self._buf = self._buf[:cut], self._buf[cut:]
        return [e for e in (udev_to_event(b) for b in parse_udev_blocks(done)) if e]


# ------------------------------------------------------------------ монтирование карт
class MountSource:
    name = "mount"

    def __init__(self, mountinfo, by_uuid, media_root, udev_data=None):
        self.mountinfo, self.by_uuid, self.media_root, self.udev_data = mountinfo, by_uuid, media_root, udev_data
        self.known = None                                    # {uuid: mount}

    def snapshot(self):
        return {c["uuid"]: c["mount"] for c in cards_mod.current_cards(self.mountinfo, self.by_uuid, self.media_root,
                                                                      self.udev_data)}

    def poll(self, now):
        cur = self.snapshot()
        if self.known is None:                               # первый вызов — без событий (это делает BOOT)
            self.known = cur
            return []
        ev = [Event(SD_ADD, u) for u in sorted(set(cur) - set(self.known))]
        ev += [Event(SD_REMOVE, u) for u in sorted(set(self.known) - set(cur))]
        ev += [Event(SD_ADD, u) for u in sorted(set(cur) & set(self.known)) if cur[u] != self.known[u]]
        self.known = cur
        return ev


# ------------------------------------------------------------------ файлы: shortcuts.vdf, connection_log, ROM
def _stat_key(path):
    try:
        st = os.stat(path)
        return (st.st_ino, st.st_size, st.st_mtime_ns)
    except OSError:
        return None


class LibrarySource:
    """shortcuts.vdf всех аккаунтов (новые аккаунты подхватываются).
    SRM/Steam пишут файл несколько раз подряд → событие только когда файл ПЕРЕСТАЛ меняться
    (изменение замечено, а на следующем опросе он тот же)."""
    name = "library"

    def __init__(self, steam_root):
        self.steam_root, self.known, self.settling = steam_root, None, None

    def _snap(self):
        return {a: _stat_key(acc_mod.shortcuts_path(self.steam_root, a)) for a in acc_mod.list_accounts(self.steam_root)}

    def poll(self, now):
        cur = self._snap()
        if self.known is None:
            self.known = cur
            return []
        if cur != self.known:                                # ещё пишется — ждём тишины
            changed = {a for a in set(cur) | set(self.known) if cur.get(a) != self.known.get(a)}
            self.settling = (self.settling or set()) | changed
            self.known = cur
            return []
        if self.settling:
            changed, self.settling = sorted(self.settling), None
            return [Event(LIBRARY_CHANGED, ",".join(changed))]
        return []


class AccountSource:
    name = "account"

    def __init__(self, steam_root):
        self.steam_root = steam_root
        self.log = os.path.join(steam_root, "logs", "connection_log.txt")
        self.stat, self.account = None, None

    def poll(self, now):
        st = _stat_key(self.log)
        if st == self.stat and self.stat is not None:
            return []
        first = self.stat is None
        self.stat = st
        acc = acc_mod.current_account(self.steam_root)
        changed = acc is not None and acc != self.account
        prev, self.account = self.account, acc if acc is not None else self.account
        if first or not changed:
            return []
        return [Event(ACCOUNT_CHANGED, "%s->%s" % (prev or "?", acc))]


class RomSource:
    """Раздел 42: ROM удалили/вернули — без событий файловой системы. Проверяет stat известных ROM (список
    даёт координатор после каждой сверки), на смонтированных картах. Дёшево: только os.stat."""
    name = "rom"

    def __init__(self):
        self.paths, self.known = [], {}

    def set_paths(self, paths):
        self.paths = sorted(set(paths))
        self.known = {p: os.path.isfile(p) for p in self.paths}

    def poll(self, now):
        ev = []
        for p in self.paths:
            ex = os.path.isfile(p)
            if ex != self.known.get(p):
                self.known[p] = ex
                ev.append(Event(ROM_CHANGED, p))
        return ev[:1] if ev else []                          # одной причины достаточно — сверка полная


# ------------------------------------------------------------------ сон
def _sleep_offset():
    return time.clock_gettime(time.CLOCK_BOOTTIME) - time.clock_gettime(time.CLOCK_MONOTONIC)


class ResumeSource:
    """CLOCK_BOOTTIME идёт во сне, CLOCK_MONOTONIC — нет: рост разницы = Дек спал."""
    name = "resume"

    def __init__(self, offset=_sleep_offset, threshold=2.0):
        self.offset, self.threshold, self.last = offset, threshold, None

    def poll(self, now):
        cur = self.offset()
        if self.last is None:
            self.last = cur
            return []
        slept = cur - self.last
        self.last = cur
        return [Event(RESUME, "%.0fs" % slept)] if slept > self.threshold else []


@dataclass
class Scheduled:
    source: object
    interval: float
    due: float = 0.0
    hints: list = field(default_factory=list)              # дополнительные моменты проверки (после udev)

"""0.3.18: внешние накопители — согласие пользователя (CORE_LOGIC §3 «решения Деки», §4 «накопитель одобрен»).

  - ВНЕШНИЙ накопитель = всё на шине USB (флешка, SSD, HDD, кардридер в доке). SD-карта в слоте Деки (mmcblk) —
    одобрена всегда, без предупреждения. Нет данных udev о шине — решаем по устройству: не mmcblk → внешний
    (на Деке sd* — только USB), т. е. в сомнении — спросить, а не показать.
  - Согласие — на КАЖДЫЙ накопитель отдельно, по UUID; одно на Деку (для всех аккаунтов Steam), навсегда.
    Хранится в своей папке данных плагина (drives.json), не на накопителе и не в файлах Steam.
  - «Не сейчас» здесь не хранится вовсе (только память фронтенда до следующей вставки).
Модуль ничего не пишет на накопитель и ничего не удаляет.
"""
import json
import os
import re
import tempfile
import time

FILE = "drives.json"
VERSION = 1
MAX_DRIVES = 1000
_SD_SLOT = re.compile(r"^mmcblk\d+")


def is_external(card) -> bool:
    if card.get("bus") == "usb":
        return True
    dev = os.path.basename(card.get("device") or "")
    return not _SD_SLOT.match(dev)


def _path(data_dir):
    return os.path.join(data_dir, FILE)


def approved(data_dir) -> dict:
    """{UUID накопителя: время согласия}. Нет/битый файл → пусто (значит, всё внешнее — не одобрено)."""
    try:
        with open(_path(data_dir)) as f:
            d = json.load(f)
    except (OSError, ValueError):
        return {}
    ok = d.get("external_ok") if isinstance(d, dict) and d.get("version") == VERSION else None
    if not isinstance(ok, dict):
        return {}
    return {u: t for u, t in ok.items() if isinstance(u, str) and isinstance(t, (int, float))}


def is_approved(card, ok: dict) -> bool:
    return not is_external(card) or card.get("uuid") in ok


def approve(data_dir, uuid, now=None) -> bool:
    """Согласие на ЭТОТ накопитель (по UUID) — навсегда, для всех аккаунтов. → True, если записано впервые."""
    if not isinstance(uuid, str) or not uuid or "/" in uuid or len(uuid) > 128:
        raise ValueError("bad drive")
    ok = approved(data_dir)
    if uuid in ok:
        return False
    if len(ok) >= MAX_DRIVES:
        raise ValueError("too many drives")
    ok[uuid] = int(time.time() if now is None else now)
    _write(data_dir, ok)
    return True


def revoke(data_dir, uuid) -> bool:
    """0.4.0 «Забыть накопитель» (решение владельца 13.12.2026): согласие на этот накопитель снимается — при следующей
    вставке спросим заново, как у нового. → True, если было."""
    ok = approved(data_dir)
    if uuid not in ok:
        return False
    del ok[uuid]
    _write(data_dir, ok)
    return True


def _write(data_dir, ok):
    os.makedirs(data_dir, mode=0o700, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".drives-", dir=data_dir)       # только своя папка данных
    try:
        with os.fdopen(fd, "w") as f:
            json.dump({"version": VERSION, "external_ok": ok}, f, indent=1, sort_keys=True)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, _path(data_dir))
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)                                             # свой недописанный файл в своей папке
        raise


def split(cards, data_dir):
    """→ (одобренные, внешние без согласия). Загрузочный носитель ОС сюда не попадает вовсе (cards его исключает)."""
    ok = approved(data_dir)
    yes, no = [], []
    for c in cards:
        (yes if is_approved(c, ok) else no).append(c)
    return yes, no

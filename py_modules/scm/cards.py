"""Этап 2: надёжное определение карт. Без root, только чтение.

Источник правды о монтировании — /proc/self/mountinfo; UUID — /dev/disk/by-uuid (ссылки на устройства).
SteamOS монтирует карту через udisks в /run/media/deck/<МЕТКА> и делает ссылку /run/media/<МЕТКА>.
Метки у карт EmuDeck могут совпадать → идентификатор карты ТОЛЬКО UUID; путь сравнивается как mount + "/".
0.3.6: «карта» = любой съёмный накопитель, который SteamOS смонтировала сама: SD-карта (mmcblk*) и USB/док (sd*).
Плагин ничего не монтирует и не форматирует.
"""
import os
import re
import threading

MEDIA_ROOT = "/run/media/"
REMOVABLE_DEV = re.compile(r"^/dev/(mmcblk\d+p\d+|mmcblk\d+|sd[a-z]+\d*)$")


def _unescape(s: str) -> str:
    return re.sub(r"\\([0-7]{3})", lambda m: chr(int(m.group(1), 8)), s)


def parse_mountinfo(text: str) -> list:
    """[{source, mount, fstype}] из формата /proc/self/mountinfo."""
    out = []
    for line in text.splitlines():
        parts = line.split(" - ", 1)
        if len(parts) != 2:
            continue
        left, right = parts[0].split(), parts[1].split()
        if len(left) < 5 or len(right) < 2:
            continue
        out.append({"mount": _unescape(left[4]), "fstype": right[0], "source": _unescape(right[1]), "majmin": left[2],
                    "mid": left[0]})                          # 0.3.8: ID монтирования — новый при каждой вставке
    return out


def uuid_map(by_uuid_dir: str = "/dev/disk/by-uuid") -> dict:
    """{realpath устройства: uuid}."""
    out = {}
    try:
        names = os.listdir(by_uuid_dir)
    except OSError:
        return out
    for name in names:
        link = os.path.join(by_uuid_dir, name)
        try:
            target = os.path.realpath(link)
        except OSError:
            continue
        out[target] = name
    return out


# Сборка 1 (02.12.2026): ВНУТРЕННИЙ диск Дека — тот, на котором смонтированы /, /home, /var. Определяем по факту
# монтирования, а НЕ по имени устройства (на Деке 64 ГБ внутренний eMMC может называться mmcblk, как SD-карта).
# Внутренний диск исключён всегда: ни карточки, ни строки «не смонтирован», ни записи. Только чтение.
SYSTEM_MOUNTS = ("/", "/home", "/var")
SYS_DEV_BLOCK = "/sys/dev/block"


def _rdev(path: str) -> str:
    """major:minor устройства-источника (у btrfs в mountinfo номер виртуальный 0:N — берём по самому устройству)."""
    try:
        st = os.stat(path)
    except OSError:
        return ""
    if not st.st_rdev:
        return ""
    return "%d:%d" % (os.major(st.st_rdev), os.minor(st.st_rdev))


def disk_of(majmin: str, sys_dev: str = SYS_DEV_BLOCK) -> str:
    """major:minor раздела → major:minor его диска (сам диск → он же). Не нашли в sysfs → "" ."""
    if not majmin or majmin.startswith("0:"):
        return ""
    p = os.path.realpath(os.path.join(sys_dev, majmin))
    if not os.path.isdir(p):
        return ""
    if os.path.isfile(os.path.join(p, "partition")):
        p = os.path.dirname(p)
    return _read(os.path.join(p, "dev")).strip()


def internal_disks(mountinfo_text: str, sys_dev: str = SYS_DEV_BLOCK, rdev=_rdev) -> set:
    """Диски (major:minor), на которых смонтированы /, /home, /var."""
    out = set()
    for m in parse_mountinfo(mountinfo_text):
        if m["mount"] not in SYSTEM_MOUNTS:
            continue
        for mm in (m["majmin"], rdev(m["source"]) if m["source"].startswith("/dev/") else ""):
            d = disk_of(mm, sys_dev)
            if d:
                out.add(d)
    return out


def _serial(props: dict) -> str:
    """Серийный номер устройства (USB-накопитель / SD-карта) из udev — не зависит от порта и пути монтирования."""
    return props.get("ID_SERIAL_SHORT") or props.get("ID_SERIAL") or ""


def detect_cards(mountinfo_text: str, uuids: dict, media_root: str = MEDIA_ROOT, udev_data: str = None,
                 sys_dev: str = SYS_DEV_BLOCK) -> list:
    """Смонтированные съёмные накопители (SD-карта, USB-флешка, USB-SSD, док-станция):
    [{uuid, mount, label, device, fs_uuid, serial, bus}]. Узнаём по UUID файловой системы, а НЕ по пути.
    0.3.6: UUID — из /dev/disk/by-uuid, а если ссылки нет (у двух накопителей одинаковый UUID — ссылка одна) —
    из udev (ID_FS_UUID). Два накопителя с ОДИНАКОВЫМ UUID (клон) не путаем: первый по серийному номеру получает
    UUID, остальные — «UUID~серийник». Порядок — по серийнику, не по порту/времени вставки → после сна тот же.
    Накопитель без UUID пропускается."""
    found = []
    boot = None
    internal = internal_disks(mountinfo_text, sys_dev)
    for m in parse_mountinfo(mountinfo_text):
        mount = m["mount"].rstrip("/")
        if not (mount + "/").startswith(media_root) or not REMOVABLE_DEV.match(m["source"]):
            continue
        if internal and disk_of(m["majmin"], sys_dev) in internal:
            continue                                    # внутренний диск Дека — никогда не картридж
        dev = os.path.realpath(m["source"]) if os.path.exists(m["source"]) else m["source"]
        props = _udev_props(udev_data, m["majmin"]) if udev_data else {}
        if boot is None:
            boot = boot_disks(udev_data)
        # 0.3.8: системный раздел (esp/efi/rootfs/var, любой раздел загрузочного носителя ОС) — не картридж
        if is_system(props, boot) or SYSTEM_NAME.match(os.path.basename(mount)):
            continue
        uuid = uuids.get(dev) or uuids.get(m["source"]) or props.get("ID_FS_UUID", "")
        if not uuid or "/" in uuid or "~" in uuid:
            continue
        if any(f["mount"] == mount for f in found):
            continue                                    # bind-монтирование того же накопителя
        found.append({"uuid": uuid, "mount": mount, "label": os.path.basename(mount), "device": m["source"],
                      "fs_uuid": uuid, "serial": _serial(props), "bus": props.get("ID_BUS", ""),
                      "mount_id": m["mid"]})
    cards, by_uuid = [], {}
    for c in found:
        by_uuid.setdefault(c["uuid"], []).append(c)
    for c in found:
        same = by_uuid[c["uuid"]]
        if len(same) > 1:
            if len({x["serial"] for x in same}) < len(same):
                if c is not same[-1]:
                    continue                            # не различить даже по серийнику — берём один: смонтированный
                                                        # последним (после сна старая точка может ещё висеть)
            else:
                same = sorted(same, key=lambda x: x["serial"])
                if c is not same[0]:
                    c = dict(c, uuid="%s~%s" % (c["fs_uuid"], re.sub(r"[^0-9A-Za-z_.-]", "_", c["serial"])[:40]))
        cards.append(c)
    return cards


def current_cards(mountinfo_path: str = "/proc/self/mountinfo", by_uuid_dir: str = "/dev/disk/by-uuid",
                  media_root: str = MEDIA_ROOT, udev_data: str = "/run/udev/data") -> list:
    try:
        with open(mountinfo_path) as f:
            text = f.read()
    except OSError:
        return []
    return detect_cards(text, uuid_map(by_uuid_dir), media_root, udev_data)


# 0.3.22 (решение пользователя 05.12.2026): НОМЕР ВСТАВКИ. ID монтирования ядро выдаёт повторно (живая проверка:
# флешку вынули и вставили — снова 310), и «до следующей вставки» не срабатывало: окно не открывалось, «Не сейчас»
# не сбрасывался. Теперь плагин сам считает вставки: накопителя не было в прошлом списке (или сменился ID) → +1.
# Только память процесса, ничего не пишется; mount_id = "<ID ядра>#<номер>" — все ключи «вставки» работают как раньше.
_ins_lock = threading.Lock()


def stamp_insertions(env, cards: list) -> list:
    with _ins_lock:
        st = env.__dict__.setdefault("_insertions", {"seen": {}, "n": {}})
        seen, now = st["seen"], {}
        for c in cards:
            u, mid = c["uuid"], c.get("mount_id", "")
            if seen.get(u) != mid:
                st["n"][u] = st["n"].get(u, 0) + 1
            now[u] = mid
        st["seen"] = now
        return [dict(c, mount_id="%s#%d" % (c.get("mount_id", ""), st["n"][c["uuid"]])) for c in cards]


def env_cards(env, approved_only: bool = True) -> list:
    """current_cards по путям Env (один вход для всех модулей).
    0.3.18 (CORE_LOGIC §4): по умолчанию — только ОДОБРЕННЫЕ накопители: SD в слоте + внешние с согласием.
    Внешний накопитель без согласия для сверки, предложений, «Сделать картридж» и обложек — как не вставлен.
    approved_only=False — все (только для окна согласия и панели)."""
    cards = stamp_insertions(env, current_cards(env.mountinfo, env.by_uuid, env.media_root,
                                                getattr(env, "udev_data", None)))
    if not approved_only:
        return cards
    from . import drives
    return drives.split(cards, env.data_dir)[0]


_SLOT_DISK = re.compile(r"^(mmcblk\d+|sd[a-z]+)$")


def _read(path, default=""):
    try:
        with open(path) as f:
            return f.read()
    except OSError:
        return default


def _udev_props(udev_data: str, majmin: str) -> dict:
    """/run/udev/data/b<major>:<minor> (читается без root) → {ID_FS_TYPE, ID_FS_LABEL, ID_FS_UUID, ID_SERIAL,
    ID_BUS, ID_PART_ENTRY_TYPE, …}."""
    out = {}
    if not udev_data or not majmin:
        return out
    for line in _read(os.path.join(udev_data, "b" + majmin)).splitlines():
        if line.startswith("E:ID_") and "=" in line:
            k, v = line[2:].split("=", 1)
            out[k] = v
    return out


# Служебные разделы, а не данные (EFI, «зарезервировано Microsoft», BIOS boot) — про них не пишем.
SERVICE_PARTS = {"c12a7328-f81f-11d2-ba4b-00a0c93ec93b", "e3c9e316-0b5c-4db8-817d-f92df00215ae",
                 "21686148-6449-6e6f-744e-656564454649"}

# 0.3.8: СИСТЕМНЫЕ разделы — никогда не картридж (ни карточки, ни «Сделать картридж», ни записи).
# Общее правило, не под конкретный накопитель:
#  1) сам раздел системный: тип GPT (ESP, корень/usr/var Linux, swap, служебные) или имя раздела/метка ФС
#     esp, efi, efi-A/B, rootfs, rootfs-A/B, var, var-A/B;
#  2) накопитель — загрузочный носитель ОС (на нём есть корень Linux / usr / var: SteamOS, флешка восстановления,
#     любой установленный Linux) → ВСЕ его разделы системные, включая home.
#  Один раздел ESP загрузочным носитель не делает (у дисков, размеченных macOS/Windows, он тоже есть).
LINUX_ROOT_PARTS = {"4f68bce3-e8cd-4db1-96e7-fbcaf984b709",   # корень x86-64 (SteamOS rootfs-A/B)
                    "44479540-f297-41b2-9af7-d131d5f0458a",   # корень x86
                    "b921b045-1df0-41c3-af44-4c6f280d3fae",   # корень arm64
                    "8484680c-9521-48c6-9c11-b0720656f69e",   # /usr x86-64
                    "4d21b016-b534-45c2-a9fb-5c16e091fd2d"}   # /var (SteamOS var-A/B)
SYSTEM_PARTS = SERVICE_PARTS | LINUX_ROOT_PARTS | {"0657fd6d-a4ab-43c4-84e5-0933c84b4f4f"}   # + swap
SYSTEM_NAME = re.compile(r"^(esp|efi|efi-[ab]|rootfs|rootfs-[ab]|var|var-[ab])$", re.I)
BOOT_MARK_NAME = re.compile(r"^(rootfs|rootfs-[ab]|var-[ab]|efi-[ab])$", re.I)


def is_system_part(props: dict) -> bool:
    """Раздел системный сам по себе (свойства udev раздела)."""
    if props.get("ID_PART_ENTRY_TYPE", "").lower() in SYSTEM_PARTS or props.get("ID_FS_TYPE") == "swap":
        return True
    return any(SYSTEM_NAME.match(props.get(k, "")) for k in ("ID_PART_ENTRY_NAME", "ID_FS_LABEL"))


def _boot_mark(props: dict) -> bool:
    return (props.get("ID_PART_ENTRY_TYPE", "").lower() in LINUX_ROOT_PARTS
            or bool(BOOT_MARK_NAME.match(props.get("ID_PART_ENTRY_NAME", ""))))


def boot_disks(udev_data: str) -> set:
    """Диски (major:minor), на которых стоит ОС: хотя бы один раздел — корень/usr/var Linux или rootfs*/var-*/efi-*.
    Только чтение /run/udev/data (ID_PART_ENTRY_DISK у каждого раздела)."""
    out = set()
    try:
        names = os.listdir(udev_data) if udev_data else []
    except OSError:
        return out
    for n in names:
        if not n.startswith("b"):
            continue
        props = _udev_props(udev_data, n[1:])
        if props.get("ID_PART_ENTRY_DISK") and _boot_mark(props):
            out.add(props["ID_PART_ENTRY_DISK"])
    return out


def is_system(props: dict, boot: set) -> bool:
    """Раздел — системный (сам или лежит на загрузочном носителе ОС)."""
    return is_system_part(props) or (props.get("ID_PART_ENTRY_DISK", "") in boot and bool(boot))
ENCRYPTED_FS = {"crypto_luks", "bitlocker"}


def why_not_mounted(fstype: str) -> str:
    """0.3.6: почему SteamOS не смонтировала раздел (плагин сам НЕ монтирует и НЕ форматирует):
      no_fs     — файловой системы нет (пустой / неразмеченный накопитель);
      encrypted — зашифрован (LUKS, BitLocker);
      not_data  — часть RAID/LVM, не обычная файловая система;
      fs        — файловая система есть (fstype), но SteamOS её не смонтировала сама."""
    f = (fstype or "").lower()
    if not f:
        return "no_fs"
    if f in ENCRYPTED_FS:
        return "encrypted"
    if f in ("lvm2_member", "linux_raid_member", "zfs_member", "ddf_raid_member", "isw_raid_member"):
        return "not_data"
    return "fs"


def unmounted_slots(sys_block: str = "/sys/block", mountinfo_path: str = "/proc/self/mountinfo",
                    udev_data: str = "/run/udev/data", sys_dev: str = SYS_DEV_BLOCK) -> list:
    """Накопители, которые ВСТАВЛЕНЫ (ядро их видит), но НЕ смонтированы — только чтение sysfs/udev/mountinfo.
    SD-карта (mmcblk*) и USB/док (sd*); внутренний NVMe сюда не попадает.
    [{dev, kind, fstype, label, uuid, reason, bus}]:
      kind="partition"  — раздел есть, но не смонтирован (SteamOS ещё проверяет fsck / отказалась монтировать);
      kind="no_partition" — диск есть, разделов нет (ядро не смогло прочитать таблицу разделов / пустая карта)."""
    mi = _read(mountinfo_path)
    mounted = {os.path.basename(m["source"]) for m in parse_mountinfo(mi)}
    boot = boot_disks(udev_data)
    internal = internal_disks(mi, sys_dev)
    try:
        disks = sorted(d for d in os.listdir(sys_block) if _SLOT_DISK.match(d))
    except OSError:
        return []
    out = []
    for d in disks:
        base = os.path.join(sys_block, d)
        if _read(os.path.join(base, "size"), "0").strip() in ("", "0"):
            continue                                          # пустой кардридер / USB без носителя
        try:
            parts = sorted(p for p in os.listdir(base) if p.startswith(d) and os.path.isfile(os.path.join(base, p, "partition")))
        except OSError:
            parts = []
        dmm = _read(os.path.join(base, "dev")).strip()
        if dmm and dmm in internal:
            continue                                          # внутренний диск Дека — никогда, ни в каком виде
        dprops = _udev_props(udev_data, dmm)
        if dmm and dmm in boot:
            # 0.3.9: загрузочный носитель ОС (флешка восстановления SteamOS) — не картридж и не пишем, но панель
            # говорит почему (раньше молчала). Проверка ДО «уже смонтирован»: home флешки SteamOS может смонтировать.
            bus = dprops.get("ID_BUS", "") or next((b for b in (_udev_props(udev_data, _read(os.path.join(
                base, p, "dev")).strip()).get("ID_BUS", "") for p in parts) if b), "")
            out.append({"dev": d, "kind": "system", "fstype": "", "label": dprops.get("ID_FS_LABEL", ""),
                        "uuid": "", "bus": bus, "reason": "boot_media"})
            continue
        if any(p in mounted for p in parts):
            continue                                          # накопитель уже смонтирован (лишние разделы не трогаем)
        if not parts:
            if d in mounted:                                  # файловая система прямо на диске, без разделов
                continue
            out.append({"dev": d, "kind": "partition" if dprops.get("ID_FS_TYPE") else "no_partition",
                        "fstype": dprops.get("ID_FS_TYPE", ""), "label": dprops.get("ID_FS_LABEL", ""),
                        "uuid": dprops.get("ID_FS_UUID", ""), "bus": dprops.get("ID_BUS", ""),
                        "reason": why_not_mounted(dprops.get("ID_FS_TYPE", ""))})
            continue
        for p in parts:
            props = _udev_props(udev_data, _read(os.path.join(base, p, "dev")).strip())
            if is_system_part(props):
                continue                                      # EFI / системный / подкачка — не накопитель с играми
            out.append({"dev": p, "kind": "partition", "fstype": props.get("ID_FS_TYPE", ""),
                        "label": props.get("ID_FS_LABEL", ""), "uuid": props.get("ID_FS_UUID", ""),
                        "bus": props.get("ID_BUS", "") or dprops.get("ID_BUS", ""),
                        "reason": why_not_mounted(props.get("ID_FS_TYPE", ""))})
    return out


def split_card_path(path: str, cards: list, media_root: str = MEDIA_ROOT):
    """Абсолютный путь → (uuid, relative), если он внутри одной из смонтированных карт; иначе (None, None).
    Понимает и точку монтирования, и ссылку SteamOS /run/media/<МЕТКА>/."""
    p = os.path.normpath(path)
    for c in cards:
        prefix = c["mount"].rstrip("/") + "/"
        for alias in (prefix, media_root + c["label"] + "/"):
            if p.startswith(alias):
                rel = p[len(alias):]
                if rel and ".." not in rel.split("/"):
                    return c["uuid"], rel
    return None, None

"""0.3.16: раздел «Помощь» — страница «Сообщить об ошибке» (эскиз одобрен пользователем 04.12.2026).

ОТДЕЛЬНЫЙ модуль: базы игр, ярлыки, сверку, слоты и обложки не трогает и не импортирует.
  - REPORT_URL — ссылка на формы GitHub. ЕДИНСТВЕННОЕ место в коде (фронтенд получает её отсюда).
    QR рисуется из неё статично — никакой сервер не запускается (не путать с QR ключа).
  - read_versions() — версии Cartridge / SteamOS / Decky Loader, только чтение.
  - save_log() — журнал плагина в ~/Downloads/cartridge_log_<дата-время>.txt. Это ЕДИНСТВЕННАЯ запись модуля:
    новый файл (режим "x", ничего не перезаписывает), папку не создаёт.
Журнал уйдёт в интернет, поэтому перед записью (scrub):
  - ключ SteamGridDB — никогда: ни целиком, ни хвостом «••••xxxx», ни любой строкой из 32 hex;
  - номера аккаунтов Steam (32 бит и SteamID64) и имя в Steam → «account 1», «account 2», …;
  - домашняя папка /home/<имя> → «~».
После чистки — проверка (leaks); нашлось хоть что-то — файл НЕ пишется (ошибка scrub_failed).
"""
import json
import os
import re
import time

REPORT_URL = "https://github.com/German-Wejt-Update/Steam-Deck-Cartridge-Script/issues/new/choose"
STEAMID64_BASE = 76561197960265728
MAX_LOG = 1_000_000                       # байт журнала в файл (самые свежие)
OS_RELEASE = "/etc/os-release"
KEY_WORD = "[key]"
HEX32 = re.compile(r"(?<![0-9A-Fa-f])[0-9A-Fa-f]{32}(?![0-9A-Fa-f])")
BULLETS = re.compile(r"[•●*]{3,}\S{0,8}")
STEAMID64 = re.compile(r"(?<!\d)7656119\d{10}(?!\d)")
HOME = re.compile(r"/home/[^/\s'\"]+")


def _read(path, limit=4096):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read(limit)
    except OSError:
        return ""


def read_versions(plugin_dir, homebrew_dir, decky_mod=None, os_release=OS_RELEASE):
    """→ {"cartridge", "steamos", "decky"}; неизвестно — "?". Только чтение."""
    try:
        cart = str(json.loads(_read(os.path.join(plugin_dir, "package.json"), 65536)).get("version") or "?")
    except ValueError:
        cart = "?"
    decky = str(getattr(decky_mod, "DECKY_VERSION", "") or "").strip() if decky_mod else ""
    if not decky:
        decky = _read(os.path.join(homebrew_dir, "services", ".loader.version"), 64).strip()
    kv = {}
    for line in _read(os_release).splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            kv[k.strip()] = v.strip().strip('"')
    steamos = kv.get("VERSION_ID", "")
    if steamos and kv.get("BUILD_ID"):
        steamos += " (" + kv["BUILD_ID"] + ")"
    clean = lambda s: re.sub(r"[^\w.\-() ]", "", s)[:40] or "?"   # noqa: E731
    return {"cartridge": clean(cart), "steamos": clean(steamos), "decky": clean(decky)}


def account_ids(steam_root):
    """Аккаунты этого Дека — только ИМЕНА папок userdata/<число> (файлы не читаются)."""
    try:
        return sorted(d for d in os.listdir(os.path.join(steam_root, "userdata")) if d.isdigit() and d != "0")
    except OSError:
        return []


def _labels(accounts):
    return {a: "account %d" % (i + 1) for i, a in enumerate(sorted({str(a) for a in accounts if str(a).isdigit()}))}


def scrub(text, key="", accounts=(), names=None):
    """Убрать из текста ключ SteamGridDB, номера аккаунтов, имена в Steam и имя пользователя системы.
    names — {имя в Steam: номер аккаунта} (имя заменяется меткой этого аккаунта)."""
    labels = _labels(accounts)
    key = (key or "").strip()
    if key:
        text = re.sub(re.escape(key), KEY_WORD, text, flags=re.I)
    text = BULLETS.sub(KEY_WORD, text)                                   # маска «••••xxxx»
    text = HEX32.sub("[hex32]", text)                                    # любой ключ-подобный текст
    if len(key) >= 4:
        text = re.sub(r"(?<![0-9A-Za-z])" + re.escape(key[-4:]) + r"(?![0-9A-Za-z])", KEY_WORD, text, flags=re.I)
    for name, acc in sorted((names or {}).items(), key=lambda kv: -len(kv[0])):
        if name and len(name.strip()) >= 2:
            text = text.replace(name, labels.get(str(acc), "account ?"))
    for a, lab in sorted(labels.items(), key=lambda kv: -len(kv[0])):
        text = re.sub(r"(?<!\d)%d(?!\d)" % (int(a) + STEAMID64_BASE), lab, text)
        text = re.sub(r"(?<!\d)%s(?!\d)" % re.escape(a), lab, text)
    text = STEAMID64.sub("[steamid]", text)
    return HOME.sub("~", text)


def leaks(text, key="", accounts=(), names=None):
    """Что осталось личного (для проверки ПОСЛЕ scrub) → список причин; пусто — чисто."""
    out = []
    key = (key or "").strip()
    low = text.lower()
    if key and key.lower() in low:
        out.append("key")
    if BULLETS.search(text) or HEX32.search(text):
        out.append("key_like")
    if len(key) >= 4 and re.search(r"(?<![0-9A-Za-z])" + re.escape(key[-4:]) + r"(?![0-9A-Za-z])", text, re.I):
        out.append("key_tail")
    for a in accounts:
        if re.search(r"(?<!\d)%s(?!\d)" % re.escape(str(a)), text):
            out.append("account")
            break
    if STEAMID64.search(text):
        out.append("steamid")
    for name in (names or {}):
        if name and len(name.strip()) >= 2 and name in text:
            out.append("name")
            break
    if HOME.search(text):
        out.append("home")
    return out


def collect_logs(log_dir, limit=MAX_LOG):
    """Журналы плагина (только чтение): самые свежие файлы, всего не больше limit байт, старые — первыми."""
    try:
        files = sorted(f for f in os.listdir(log_dir) if f.endswith(".log") and os.path.isfile(os.path.join(log_dir, f)))
    except OSError:
        return ""
    parts, size = [], 0
    for f in reversed(files):
        body = _read(os.path.join(log_dir, f), limit)
        if size and size + len(body) > limit:
            break
        parts.append("===== %s =====\n%s" % (f, body[-(limit - size):]))
        size += len(body)
    return "\n".join(reversed(parts))


def report_text(versions, logs, now):
    head = ["Cartridge log for a bug report",
            "saved: " + time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now)),
            "Cartridge: " + versions.get("cartridge", "?"),
            "SteamOS: " + versions.get("steamos", "?"),
            "Decky Loader: " + versions.get("decky", "?"),
            "SteamGridDB key, Steam account numbers and names are removed from this file.",
            ""]
    return "\n".join(head) + "\n" + (logs or "(log is empty)") + "\n"


def save_log(downloads, log_dir, versions, key="", accounts=(), names=None, now=None):
    """Записать очищенный журнал в downloads → {"file": путь, "name": имя файла}.
    Папки нет → ValueError("no_downloads"); после чистки что-то осталось → ValueError("scrub_failed") — не пишем."""
    now = time.time() if now is None else now
    if not os.path.isdir(downloads) or os.path.islink(downloads):
        raise ValueError("no_downloads")
    text = scrub(report_text(versions, collect_logs(log_dir), now), key, accounts, names)
    if leaks(text, key, accounts, names):
        raise ValueError("scrub_failed")
    base = "cartridge_log_" + time.strftime("%Y-%m-%d_%H-%M-%S", time.localtime(now))
    for i in range(100):
        name = base + ("" if i == 0 else "-%d" % (i + 1)) + ".txt"
        path = os.path.join(downloads, name)
        try:
            with open(path, "x", encoding="utf-8") as f:
                f.write(text)
        except FileExistsError:
            continue
        return {"file": path, "name": name}
    raise ValueError("exists")

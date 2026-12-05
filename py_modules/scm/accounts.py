"""Аккаунты Steam на Деке. ТОЛЬКО чтение; loginusers.vdf, config/, ssfn* НЕ трогаем.

Список — папки userdata/<account_id>. Текущий — последняя строка «[Logged On] ... [U:1:<id>]» в
logs/connection_log.txt (проверено на Деке 28.11.2026; ActiveUser в registry.vdf на SteamOS нет).
Во фронтенде (позже) текущий аккаунт берётся из интерфейса Steam — это основной источник.
"""
import os
import re

_LOGGED_ON = re.compile(r"\[Logged On[^\]]*\]\s*\[U:1:(\d+)\]")
TAIL_BYTES = 256 * 1024


def list_accounts(steam_root: str) -> list:
    ud = os.path.join(steam_root, "userdata")
    try:
        return sorted(d for d in os.listdir(ud) if d.isdigit() and d != "0")
    except OSError:
        return []


def shortcuts_path(steam_root: str, account: str) -> str:
    return os.path.join(steam_root, "userdata", account, "config", "shortcuts.vdf")


def current_account(steam_root: str):
    """account_id последнего входа из connection_log (только хвост файла), если он есть в userdata."""
    log = os.path.join(steam_root, "logs", "connection_log.txt")
    try:
        with open(log, "rb") as f:
            f.seek(0, 2)
            size = f.tell()
            f.seek(max(0, size - TAIL_BYTES))
            tail = f.read().decode("utf-8", "replace")
    except OSError:
        return None
    found = _LOGGED_ON.findall(tail)
    if not found:
        return None
    acc = found[-1]
    return acc if acc in list_accounts(steam_root) else None

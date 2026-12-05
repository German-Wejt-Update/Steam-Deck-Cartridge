"""0.3.3: ручной выбор эмулятора — общая логика окна «Нет эмулятора» (при переносе) и раздела «Эмуляторы»
в настройках. Одни данные, один код.

Данные (только на ЭТОМ Деке, в settings.json плагина; на карту не пишется никогда):
  emu_manual: {система: {"path": абсолютный путь, "emulator": id из emulators.EMULATORS}}
  emu_wait:   {uuid карты: {аккаунт: [ключ игры, …]}} — игры, которые ждали эмулятор («нет эмулятора»).
              Когда эмулятор появился, они НЕ добавляются молча (даже в семейном режиме) — только после
              подтверждения пользователя (offer с mode "ask", emu_ready=True).
  emu_asked:  {uuid карты: {аккаунт: [ключ игры, …]}} — какие игры без эмулятора окно уже показывало (ОК /
              Пропустить). Окно всплывает само (вне игры) один раз на набор игр: снова — только если появились
              НОВЫЕ игры без эмулятора (решение пользователя 01.12.2026). Кнопка в панели — всегда.
Источник пути: "manual" (указан вручную) / "auto" (найден сам) / "none" (не найден).
«Сбросить» = убрать ручной путь → платформа снова на автопоиске. Автопоиск ручной путь не трогает.
Проверка выбранного файла — только по имени, типу и правам (файл не запускается и не читается).
"""
import os

from . import emulators

# Название платформы для окна и настроек (имена собственные — не переводятся).
PLATFORM_NAMES = {
    "ps1": "PlayStation", "ps2": "PlayStation 2", "ps3": "PlayStation 3", "ps4": "PlayStation 4",
    "psp": "PSP", "psvita": "PS Vita", "switch": "Nintendo Switch", "gc": "GameCube", "wii": "Wii",
    "wiiu": "Wii U", "3ds": "Nintendo 3DS", "nds": "Nintendo DS", "gba": "Game Boy Advance", "gb": "Game Boy",
    "gbc": "Game Boy Color", "snes": "SNES", "nes": "NES", "n64": "Nintendo 64", "genesis": "Mega Drive",
    "mastersystem": "Master System", "gamegear": "Game Gear", "dreamcast": "Dreamcast", "xbox": "Xbox",
}

# По какому слову в имени файла узнаём эмулятор (без учёта регистра). Лаунчер EmuDeck, AppImage, Flatpak-экспорт.
MATCH = {
    "duckstation": ["duckstation"], "pcsx2": ["pcsx2"], "ppsspp": ["ppsspp"], "rpcs3": ["rpcs3"],
    "citron": ["citron"], "eden": ["eden"], "ryujinx": ["ryujinx"], "dolphin": ["dolphin"], "azahar": ["azahar"],
    "cemu": ["cemu"], "xemu": ["xemu"], "vita3k": ["vita3k"], "shadps4": ["shadps4"],
}
for _id in emulators.EMULATORS:
    if _id.startswith("ra_"):
        MATCH[_id] = ["retroarch"]

MAX_PATH = 1024


def name_of(system):
    return PLATFORM_NAMES.get(system, system)


def emulators_by_name(path):
    """Какие эмуляторы из белого списка подходят по имени файла → [id…] (порядок как в EMULATORS)."""
    base = os.path.basename(str(path or "")).lower()
    return [i for i, words in MATCH.items() if any(w in base for w in words)]


def validate(system, path):
    """Подходит ли файл как эмулятор платформы system.
    → {"error": код|None, "emulator": id|None, "warnings": [код…]}
    error (сохранить нельзя): no_platform / bad_path / not_file.
    warnings (сохранить можно, но только после подтверждения): not_executable / other_platform / unknown."""
    out = {"error": None, "emulator": None, "warnings": []}
    if system not in emulators.TABLE:
        out["error"] = "no_platform"
        return out
    if not isinstance(path, str) or not path or len(path) > MAX_PATH or not os.path.isabs(path) \
            or emulators.UNSAFE_CHARS & set(path):
        out["error"] = "bad_path"
        return out
    if not os.path.isfile(path):
        out["error"] = "not_file"
        return out
    if not os.access(path, os.X_OK):
        out["warnings"].append("not_executable")
    ids = emulators_by_name(path)
    mine = [i for i in ids if system in emulators.EMULATORS[i]["systems"]]
    if mine:
        out["emulator"] = mine[0]
    else:
        out["emulator"] = emulators.TABLE[system][0]           # строка запуска — по шаблону основного эмулятора
        out["warnings"].append("other_platform" if ids else "unknown")
    return out


def manual(settings):
    """{система: {path, emulator}} — только корректные записи."""
    raw = settings.data.get("emu_manual") or {}
    return {s: m for s, m in raw.items()
            if s in emulators.TABLE and isinstance(m, dict) and isinstance(m.get("path"), str)
            and m.get("emulator") in emulators.EMULATORS}


def set_manual(settings, system, path, force=False):
    """Сохранить ручной путь. Ошибка → ValueError(код). Есть предупреждения и не force → не сохраняем,
    возвращаем их (интерфейс спрашивает «всё равно использовать?»)."""
    v = validate(system, path)
    if v["error"]:
        raise ValueError(v["error"])
    if v["warnings"] and not force:
        return {"saved": False, "emulator": v["emulator"], "warnings": v["warnings"]}
    settings.data.setdefault("emu_manual", {})[system] = {"path": path, "emulator": v["emulator"]}
    settings.save()
    return {"saved": True, "emulator": v["emulator"], "warnings": v["warnings"]}


def reset(settings, system):
    """«Сбросить»: платформа снова на автопоиске."""
    cur = settings.data.get("emu_manual") or {}
    if system in cur:
        del cur[system]
        settings.save()
        return True
    return False


def auto_status(system, **kw):
    """Автопоиск (без ручного пути): (check-результат установленного эмулятора | None)."""
    kw = {k: v for k, v in kw.items() if k != "manual"}
    _, results = emulators.pick(system, **kw)
    return next((r for r in results if "emulator" not in r["missing"]), None)


def row(system, games=0, waiting=0, **kw):
    """Строка списка (окно и настройки): {system, name, games, waiting, source, path, emulator, missing}."""
    m = (kw.get("manual") or {}).get(system)
    r = None
    if m:
        r = emulators.check_manual(system, m, **{k: v for k, v in kw.items() if k != "manual"})
    if r is not None:
        source, path = "manual", m["path"]
    else:
        r = auto_status(system, **kw)
        source = "auto" if r else "none"
        path = (r["how"][1] if r and r.get("how") else "") or ""
    return {"system": system, "name": name_of(system), "games": games, "waiting": waiting, "source": source,
            "path": path, "emulator": r["id"] if r else None,
            "missing": [x for x in (r["missing"] if r else ["emulator"])]}


def no_emulator(game):
    """Игра ждёт именно эмулятор (не BIOS/ключи, не «требует установки», не неизвестная система)."""
    return bool(game.get("needs_emulator")) and "emulator" in (game.get("missing") or []) \
        and not game.get("install_only") and game.get("system") in emulators.TABLE


def missing_platforms(games):
    """Для окна при переносе: только платформы, для которых эмулятор не найден → [{system, name, count}]."""
    cnt = {}
    for g in games:
        if no_emulator(g):
            cnt[g["system"]] = cnt.get(g["system"], 0) + 1
    return [{"system": s, "name": name_of(s), "count": n} for s, n in sorted(cnt.items())]


def asked(settings, uuid, account):
    v = (settings.data.get("emu_asked") or {}).get(uuid, {}).get(str(account), [])
    return set(x for x in v if isinstance(x, str)) if isinstance(v, list) else set()


def mark_asked(settings, uuid, account, keys, limit=5000):
    """Окно показано и закрыто (ОК / Пропустить) для этих игр (ключи folders.game_key)."""
    cur = asked(settings, uuid, account) | {k for k in keys if isinstance(k, str)}
    settings.data.setdefault("emu_asked", {}).setdefault(uuid, {})[str(account)] = sorted(cur)[:limit]
    settings.save()


def prompt_needed(games, asked_keys, key):
    """Окно нужно, если есть игра без эмулятора, которую окно ещё не показывало → платформы (все без эмулятора)."""
    if any(no_emulator(g) and key(g["rom"]) not in asked_keys for g in games):
        return missing_platforms(games)
    return []


def waiting_list(games):
    """Игры с пометкой «нет эмулятора» (для панели) → [{rom, name, system, platform}]."""
    return [{"rom": g["rom"], "name": g["name"], "system": g["system"], "platform": name_of(g["system"])}
            for g in games if no_emulator(g)]


def waiting(settings, uuid, account):
    v = (settings.data.get("emu_wait") or {}).get(uuid, {}).get(str(account), [])
    return set(x for x in v if isinstance(x, str)) if isinstance(v, list) else set()


def update_waiting(settings, uuid, account, games, key, limit=5000):
    """На каждой сверке по карте: игры «нет эмулятора» → в список ожидания; игры, которых больше нет среди
    новых (добавлены, отклонены, удалены с карты), — из списка убираются. Пишем только при изменении."""
    cur = waiting(settings, uuid, account)
    present = {key(g["rom"]) for g in games}
    new = (cur & present) | {key(g["rom"]) for g in games if no_emulator(g)}
    if new != cur:
        settings.data.setdefault("emu_wait", {}).setdefault(uuid, {})[str(account)] = sorted(new)[:limit]
        settings.save()
    return new

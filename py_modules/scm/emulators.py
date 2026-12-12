"""Эмуляторы на ЭТОМ Деке — белый список и единственная таблица «id → как найти → шаблон запуска» (шаг 3, 0.3.0).

Только чтение файловой системы, ничего не запускается. Для игр с чужой карты эмулятор и строка запуска берутся
только отсюда, никогда с карты. Ярлык создаёт сам Steam (AddShortcut).

Шаблоны запуска — как в парсерах EmuDeck для Steam ROM Manager (сверено с userConfigurations.json на Деке
30.11.2026) и в ярлыках SRM этого Дека (citron -f -g, pcsx2/duckstation -batch -fullscreen -nogui, rpcs3 --no-gui).
{rom} — путь ROM в кавычках, {core} — ядро RetroArch в кавычках.

Как найти (по порядку): лаунчер EmuDeck (как у SRM) → AppImage в ~/Applications → Flatpak.
Лаунчер EmuDeck — это скрипт, поэтому берётся ТОЛЬКО из доверенных мест: папка EmuDeck этого Дека
(emulationPath из ~/.config/EmuDeck/settings.sh, ~/Emulation) и СВОИ карты (trusted_mounts). С чужой карты — никогда.

Классы: path — запуск по прямому пути к ROM (добавляется автоматически при наличии всего нужного);
install — игру надо сначала установить в эмулятор (Vita3K, PS3 из PKG, shadPS4): автоматически НЕ добавляется.
Требования (BIOS / ключи / прошивка / ядро) проверяются ТОЛЬКО по наличию файлов (имя, размер), содержимое не читается.
BIOS и ключи — только свои (папки этого Дека), с карты не берутся.
"""
import os
import re

HOME = os.path.expanduser("~")
FLATPAK_DIRS = (os.path.join(HOME, ".local/share/flatpak/app"), "/var/lib/flatpak/app")
FLATPAK_BIN = "/usr/bin/flatpak"
RA_FLATPAK = "org.libretro.RetroArch"

# id → описание. launcher — имя лаунчера EmuDeck; appimage — начало имени файла *.AppImage в ~/Applications;
# flatpak — id; files — признаки установки (относительно $HOME); args — шаблон параметров; needs — требования.
EMULATORS = {
    "duckstation": {"name": "DuckStation", "systems": ["ps1"], "class": "path", "launcher": "duckstation.sh",
                    "appimage": "DuckStation", "flatpak": "org.duckstation.DuckStation",
                    "args": "-batch -fullscreen -nogui {rom}", "needs": ["bios:ps1"]},
    "pcsx2": {"name": "PCSX2", "systems": ["ps2"], "class": "path", "launcher": "pcsx2-qt.sh",
              "appimage": "pcsx2-Qt", "flatpak": "net.pcsx2.PCSX2",
              "args": "-batch -fullscreen -nogui {rom}", "needs": ["bios:ps2"]},
    "ppsspp": {"name": "PPSSPP", "systems": ["psp"], "class": "path", "launcher": "ppsspp.sh",
               "appimage": "PPSSPP", "flatpak": "org.ppsspp.PPSSPP", "args": "-f -g {rom}", "needs": []},
    "rpcs3": {"name": "RPCS3", "systems": ["ps3"], "class": "path", "launcher": "rpcs3.sh",
              "appimage": "rpcs3", "flatpak": "net.rpcs3.RPCS3", "args": "--no-gui {rom}", "needs": ["fw:rpcs3"]},
    "citron": {"name": "Citron", "systems": ["switch"], "class": "path", "launcher": "citron.sh",
               "appimage": "citron", "args": "vblank_mode=0 %command% -f -g {rom}",
               "needs": ["keys:citron", "fw:citron"]},
    "eden": {"name": "Eden", "systems": ["switch"], "class": "path", "launcher": "eden.sh",
             "appimage": "Eden", "args": "vblank_mode=0 %command% -f -g {rom}", "needs": ["keys:eden", "fw:eden"]},
    "ryujinx": {"name": "Ryujinx", "systems": ["switch"], "class": "path", "launcher": "ryujinx.sh",
                "flatpak": "io.github.ryubing.Ryujinx", "files": ["Applications/publish/Ryujinx.sh"],
                "args": "--fullscreen {rom}", "needs": ["keys:ryujinx", "fw:ryujinx"]},
    "dolphin": {"name": "Dolphin", "systems": ["gc", "wii"], "class": "path", "launcher": "dolphin-emu.sh",
                "flatpak": "org.DolphinEmu.dolphin-emu", "args": "vblank_mode=0 %command% -b -e {rom}", "needs": []},
    "azahar": {"name": "Azahar", "systems": ["3ds"], "class": "path", "launcher": "azahar.sh",
               "appimage": "azahar", "flatpak": "org.azahar_emu.Azahar", "args": "{rom}", "needs": []},
    "cemu": {"name": "Cemu", "systems": ["wiiu"], "class": "path", "launcher": "cemu.sh", "appimage": "Cemu",
             "flatpak": "info.cemu.Cemu", "args": "vblank_mode=0 %command% -f -g {rom}", "needs": []},
    "xemu": {"name": "xemu", "systems": ["xbox"], "class": "path", "launcher": "xemu-emu.sh",
             "flatpak": "app.xemu.xemu", "args": "-full-screen -dvd_path {rom}", "needs": ["bios:xbox"]},
    "vita3k": {"name": "Vita3K", "systems": ["psvita"], "class": "install", "launcher": "vita3k.sh",
               "files": ["Applications/Vita3K/Vita3K"], "args": "", "needs": []},
    "shadps4": {"name": "shadPS4", "systems": ["ps4"], "class": "install", "launcher": "shadps4.sh",
                "appimage": "Shadps4", "args": "", "needs": []},
}
# RetroArch: одно ядро на систему (как в парсерах EmuDeck).
RA_CORES = {"nds": "melondsds", "gba": "mgba", "gb": "gambatte", "gbc": "gambatte", "snes": "snes9x",
            "nes": "mesen", "n64": "mupen64plus_next", "genesis": "genesis_plus_gx",
            "mastersystem": "genesis_plus_gx", "gamegear": "genesis_plus_gx", "dreamcast": "flycast"}
for _sys, _core in RA_CORES.items():
    EMULATORS["ra_" + _sys] = {"name": "RetroArch (%s)" % _core, "systems": [_sys], "class": "path",
                               "launcher": "retroarch.sh", "flatpak": RA_FLATPAK, "core": _core,
                               "args": "-L {core} {rom}", "needs": ["core:" + _core]}

# Система → эмуляторы по порядку предпочтения.
TABLE = {}
for _id, _e in EMULATORS.items():
    for _s in _e["systems"]:
        TABLE.setdefault(_s, []).append(_id)
TABLE["switch"] = ["citron", "eden", "ryujinx"]
SYSTEMS = set(TABLE)

# Папка Emulation/roms/<папка> → система (имена папок EmuDeck). Неизвестная папка → пропуск.
ROM_DIRS = {"psx": "ps1", "ps1": "ps1", "ps2": "ps2", "psp": "psp", "ps3": "ps3", "ps4": "ps4", "psvita": "psvita",
            "switch": "switch", "gc": "gc", "gamecube": "gc", "wii": "wii", "wiiu": "wiiu", "n3ds": "3ds",
            "3ds": "3ds", "nds": "nds", "gba": "gba", "gb": "gb", "gbc": "gbc", "snes": "snes", "sfc": "snes",
            "nes": "nes", "famicom": "nes", "n64": "n64", "genesis": "genesis", "megadrive": "genesis",
            "mastersystem": "mastersystem", "gamegear": "gamegear", "dreamcast": "dreamcast", "xbox": "xbox"}
# Расширения ROM по системам (из парсеров EmuDeck, без архивов .zip/.7z для дисковых систем).
EXTS = {
    "ps1": [".cue", ".chd", ".m3u", ".pbp", ".iso", ".img", ".ecm", ".mds"],
    "ps2": [".iso", ".chd", ".cso", ".zso", ".gz", ".bin", ".img", ".mdf", ".nrg"],
    "psp": [".iso", ".cso", ".chd", ".pbp"],
    "ps3": [],                                                  # папка игры: …/PS3_GAME/USRDIR/EBOOT.BIN
    "switch": [".nsp", ".xci", ".nsz"],
    "gc": [".iso", ".rvz", ".gcz", ".ciso", ".gcm", ".wia", ".m3u"],
    "wii": [".iso", ".rvz", ".wbfs", ".wia", ".gcz", ".ciso", ".m3u"],
    "wiiu": [".wua", ".wud", ".wux"],
    "3ds": [".3ds", ".cci", ".cxi", ".3dsx"],
    "xbox": [".iso"],
    "nds": [".nds", ".zip", ".7z"], "gba": [".gba", ".zip", ".7z"], "gb": [".gb", ".zip", ".7z"],
    "gbc": [".gbc", ".gb", ".zip", ".7z"], "snes": [".sfc", ".smc", ".zip", ".7z"], "nes": [".nes", ".zip", ".7z"],
    "n64": [".z64", ".n64", ".v64", ".zip", ".7z"], "genesis": [".md", ".gen", ".bin", ".smd", ".zip", ".7z"],
    "mastersystem": [".sms", ".zip", ".7z"], "gamegear": [".gg", ".zip", ".7z"],
    "dreamcast": [".chd", ".cdi", ".gdi", ".m3u"],
}

PS1_BIOS_SIZE = 512 * 1024
PS2_BIOS_SIZE = 4 * 1024 * 1024
UNSAFE_CHARS = set('"$`\\;&|<>\n\r\t\x00')        # путь уходит в строку запуска ярлыка Steam


# ------------------------------------------------------------------ где искать
def emudeck_path(home=HOME):
    """emulationPath из ~/.config/EmuDeck/settings.sh (свой файл этого Дека). Подставляется только $HOME."""
    p = os.path.join(home, ".config/EmuDeck/settings.sh")
    try:
        with open(p, encoding="utf-8", errors="replace") as f:
            text = f.read(256 * 1024)
    except OSError:
        return None
    m = re.search(r'^emulationPath=(.*)$', text, re.M)
    if not m:
        return None
    v = m.group(1).strip().replace('"$HOME"', home).replace("${HOME}", home).replace("$HOME", home).strip('"\'')
    return v if v.startswith("/") and "$" not in v else None


def emulation_dirs(home=HOME, trusted_mounts=()):
    """Доверенные папки Emulation: EmuDeck этого Дека, ~/Emulation, свои карты."""
    out = []
    for d in [emudeck_path(home), os.path.join(home, "Emulation")] + \
             [os.path.join(m, "Emulation") for m in trusted_mounts]:
        if d and os.path.isdir(d) and os.path.realpath(d) not in [os.path.realpath(x) for x in out]:
            out.append(d)
    return out


def launchers_dirs(home=HOME, trusted_mounts=()):
    return [p for p in (os.path.join(d, "tools/launchers") for d in emulation_dirs(home, trusted_mounts))
            if os.path.isdir(p)]


def bios_dirs(home=HOME):
    """BIOS — только свои: папки EmuDeck этого Дека (карты сюда не входят, кроме той, где стоит сам EmuDeck)."""
    return [p for p in (os.path.join(d, "bios") for d in emulation_dirs(home)) if os.path.isdir(p)]


def _appimage(home, prefix):
    apps = os.path.join(home, "Applications")
    try:
        names = sorted(os.listdir(apps))
    except OSError:
        return None
    for n in names:
        if n.lower().startswith(prefix.lower()) and n.lower().endswith(".appimage") \
                and os.path.isfile(os.path.join(apps, n)):
            return os.path.join(apps, n)
    return None


def _flatpak(app_id, flatpak_dirs):
    return any(os.path.isdir(os.path.join(d, app_id)) for d in flatpak_dirs)


def installed(emu_id, home=HOME, flatpak_dirs=FLATPAK_DIRS):
    """Как установлен эмулятор: ("appimage", путь) / ("flatpak", id) / ("file", путь) / None."""
    e = EMULATORS[emu_id]
    if e.get("appimage"):
        p = _appimage(home, e["appimage"])
        if p:
            return "appimage", p
    for rel in e.get("files", []):
        if os.path.isfile(os.path.join(home, rel)):
            return "file", os.path.join(home, rel)
    if e.get("flatpak") and _flatpak(e["flatpak"], flatpak_dirs):
        return "flatpak", e["flatpak"]
    return None


# ------------------------------------------------------------------ требования (только наличие файлов)
def _nonempty_dir(p):
    try:
        if not os.path.isdir(p):
            return False
        with os.scandir(p) as it:
            return any(True for _ in it)
    except OSError:
        return False


def _any_file(paths):
    return any(os.path.isfile(p) for p in paths)


def _bios_by_size(home, size):
    for d in bios_dirs(home):
        try:
            for n in os.listdir(d):
                p = os.path.join(d, n)
                if n.lower().endswith(".bin") and os.path.isfile(p) and os.path.getsize(p) == size:
                    return True
        except OSError:
            pass
    return False


def _ra_core(home, core):
    return os.path.join(home, ".var/app", RA_FLATPAK, "config/retroarch/cores", core + "_libretro.so")


def has_requirement(req, home=HOME):
    kind, what = req.split(":", 1)
    cfg, share, var = os.path.join(home, ".config"), os.path.join(home, ".local/share"), os.path.join(home, ".var/app")
    if req == "bios:ps1":
        return _bios_by_size(home, PS1_BIOS_SIZE)
    if req == "bios:ps2":
        return _bios_by_size(home, PS2_BIOS_SIZE)
    if req == "bios:xbox":
        return _any_file([os.path.join(d, "mcpx_1.0.bin") for d in bios_dirs(home)])
    if kind == "keys" and what in ("citron", "eden"):
        return _any_file([os.path.join(share, what, "keys/prod.keys")])
    if kind == "fw" and what in ("citron", "eden"):
        return _nonempty_dir(os.path.join(share, what, "nand/system/Contents/registered"))
    ryu = [os.path.join(cfg, "Ryujinx"), os.path.join(var, "io.github.ryubing.Ryujinx/config/Ryujinx")]
    if req == "keys:ryujinx":
        return _any_file([os.path.join(r, "system/prod.keys") for r in ryu])
    if req == "fw:ryujinx":
        return any(_nonempty_dir(os.path.join(r, "bis/system/Contents/registered")) for r in ryu)
    if req == "fw:rpcs3":
        return _any_file([os.path.join(cfg, "rpcs3/dev_flash/vsh/module/vsh.self"),
                          os.path.join(var, "net.rpcs3.RPCS3/config/rpcs3/dev_flash/vsh/module/vsh.self")])
    if kind == "core":
        return os.path.isfile(_ra_core(home, what))
    return False


# ------------------------------------------------------------------ проверка и сборка строки запуска
def check(emu_id, home=HOME, flatpak_dirs=FLATPAK_DIRS, trusted_mounts=(), **_):
    """→ {id, name, class, ok, how, missing:[…]}; how = ("launcher"|"appimage"|"flatpak"|"file", путь/id)."""
    e = EMULATORS[emu_id]
    inst = installed(emu_id, home, flatpak_dirs)
    missing = []
    how = None
    if not inst:
        missing.append("emulator")
    else:
        for d in launchers_dirs(home, trusted_mounts) if e.get("launcher") else []:
            p = os.path.join(d, e["launcher"])
            if os.path.isfile(p):
                how = ("launcher", p)
                break
        if how is None:
            how = inst
    missing += [r for r in e["needs"] if not has_requirement(r, home)]
    if e["class"] == "install":
        missing.append("install")
    return {"id": emu_id, "name": e["name"], "class": e["class"], "ok": not missing, "how": how, "missing": missing}


def check_manual(system, m, home=HOME, **_):
    """0.3.3: эмулятор платформы, указанный пользователем вручную (хранится только на этом Деке).
    m = {"path", "emulator"}. Файла больше нет / не исполняемый → missing ["emulator"]. Требования — как у автопоиска."""
    emu_id = m.get("emulator") if isinstance(m, dict) else None
    path = m.get("path") if isinstance(m, dict) else None
    if emu_id not in EMULATORS or system not in EMULATORS[emu_id]["systems"] or not isinstance(path, str):
        return None
    e = EMULATORS[emu_id]
    missing = []
    if not (os.path.isabs(path) and os.path.isfile(path) and os.access(path, os.X_OK)) or UNSAFE_CHARS & set(path):
        missing.append("emulator")
    missing += [r for r in e["needs"] if not has_requirement(r, home)]
    if e["class"] == "install":
        missing.append("install")
    return {"id": emu_id, "name": e["name"], "class": e["class"], "ok": not missing, "how": ("manual", path),
            "missing": missing, "manual": True}


def pick(system, prefer=None, manual=None, **kw):
    """Лучший доступный эмулятор для системы (сначала prefer — эмулятор владельца из манифеста).
    0.3.3: указан вручную (manual[system]) → только он; автопоиск ручной путь не перезаписывает.
    → (check-результат первого готового | None, [check-результаты всех кандидатов])."""
    m = (manual or {}).get(system)
    if m:
        r = check_manual(system, m, **kw)
        if r is not None:
            return (r if r["ok"] else None), [r]
    ids = list(TABLE.get(system, []))
    if prefer in EMULATORS and system in EMULATORS[prefer]["systems"]:
        ids = [prefer] + [i for i in ids if i != prefer]
    results = [check(i, **kw) for i in ids]
    ready = next((r for r in results if r["ok"]), None)
    return ready, results


def _q(s):
    return '"%s"' % s


def launch_line(emu_id, how, rom_abs, home=HOME):
    """Строка запуска собирается ЗДЕСЬ, из своей таблицы; с карты — только путь ROM (уже проверенный)."""
    e = EMULATORS[emu_id]
    args = e["args"].replace("{rom}", _q(rom_abs))
    if "{core}" in args:
        args = args.replace("{core}", _q(_ra_core(home, e["core"])))
    kind, val = how
    if kind == "flatpak":
        run = "run %s" % val
        args = args.replace("%command%", "%command% " + run) if "%command%" in args else run + " " + args
        return {"exe": _q(FLATPAK_BIN), "start_dir": _q(os.path.dirname(FLATPAK_BIN)), "launch_options": args}
    return {"exe": _q(val), "start_dir": _q(os.path.dirname(val)), "launch_options": args}


# 0.3.24 (решение пользователя 08.12.2026): ПК-игра — сторонняя игра Steam (.exe с накопителя) с Proton. Proton
# назначает сам Steam по просьбе плагина (SteamClient.Apps.SpecifyCompatTool) — только СВОЕЙ, только что созданной
# плитке; по умолчанию Proton Experimental, пользователь меняет в свойствах игры в Steam. Префикс создаёт Steam.
PC_SYSTEM = "pc"
PC_COMPAT_TOOL = "proton_experimental"
PC_NAME = "Proton"


def _pc_shortcut(game, mount):
    from .folders import pc_folder
    rom = game.get("rom") or ""
    if not pc_folder(rom):            # Proton/PC/Games/<игра>/…/<x>.exe (0.3.24: подпапка — если так выбрала плитка)
        return None
    exe = os.path.join(mount, rom)
    if UNSAFE_CHARS & set(exe):
        return None
    return {"name": game["name"], "emulator": None, "exe": _q(exe), "start_dir": _q(os.path.dirname(exe)),
            "launch_options": "", "compat_tool": PC_COMPAT_TOOL}


def shortcut_for(game, mount, rom_abs=None, **kw):
    """Данные для SteamClient.Apps.AddShortcut. Только наш эмулятор и путь ROM ВНУТРИ карты; с карты ничего не исполняем.
    game: {name, system, rom, emulator?}. Нет готового эмулятора → None (причины — explain()).
    0.3.24: ПК-игра (system "pc") — сам .exe игры с накопителя + compat_tool (Proton)."""
    from .manifest import safe_rel
    if not safe_rel(game.get("rom")) or UNSAFE_CHARS & set(mount) or UNSAFE_CHARS & set(game.get("name", "")):
        return None
    if game.get("system") == PC_SYSTEM:
        return _pc_shortcut(game, mount)
    ready, _ = pick(game.get("system"), game.get("emulator"), **kw)
    if not ready:
        return None
    if rom_abs and UNSAFE_CHARS & set(rom_abs):
        rom_abs = None
    # сборка 1: rom_abs — исправленная копия .cue в папке данных плагина (cuefix), иначе путь на карте
    sc = launch_line(ready["id"], ready["how"], rom_abs or os.path.join(mount, game["rom"]), kw.get("home", HOME))
    return {"name": game["name"], "emulator": ready["id"], **sc}


def explain(game, **kw):
    """Почему игру нельзя добавить: {emulator: id|None, name, missing:[…], install_only: bool}. Готово → missing=[]."""
    if game.get("system") == PC_SYSTEM:                       # 0.3.24: Proton — часть Steam, ничего не нужно
        return {"emulator": None, "name": PC_NAME, "missing": [], "install_only": False}
    ready, results = pick(game.get("system"), game.get("emulator"), **kw)
    if ready:
        return {"emulator": ready["id"], "name": ready["name"], "missing": [], "install_only": False}
    if not results:
        return {"emulator": None, "name": "", "missing": ["unsupported"], "install_only": False}
    # ближайший к готовности: эмулятор установлен → показываем, чего ему не хватает (BIOS, ключи…)
    best = min(results, key=lambda r: (("emulator" in r["missing"]), len(r["missing"])))
    return {"emulator": best["id"], "name": best["name"], "missing": best["missing"],
            "install_only": best["class"] == "install"}


def summary(explained):
    """Сводка для окна вставки и панели: «Для 3 игр нужен PCSX2 и BIOS PS2» → [{name, missing, count}]."""
    groups = {}
    for x in explained:
        if x["missing"]:
            k = (x["name"], tuple(x["missing"]))
            groups[k] = groups.get(k, 0) + 1
    return [{"name": n, "missing": list(m), "count": c} for (n, m), c in sorted(groups.items())]


# ------------------------------------------------------------------ шаг 4: эмулятор по ярлыку владельца
_TOKEN = re.compile(r'"([^"]*)"|(\S+)')
_CORE = re.compile(r"([A-Za-z0-9_+-]+)_libretro\.so")
_FLATPAK_RUN = re.compile(r"\brun\s+([A-Za-z0-9_.-]+)")


def unquote(s):
    """0.3.3: путь в ярлыке может быть в двойных кавычках ""…"" (так писал Cartridge ≤0.3.2) или в обычных "…".
    Читаем оба формата: внешние кавычки снимаются, сколько бы их ни было."""
    s = str(s or "").strip()
    while len(s) >= 2 and s.startswith('"') and s.endswith('"'):
        s = s[1:-1].strip()
    return s


def _first_token(s):
    s = str(s or "").strip()
    if s.startswith('""'):                                       # ""/путь/x.sh"" (≤0.3.2) → "/путь/x.sh"
        u = unquote(s)
        s = '"%s"' % u if '"' not in u else s
    m = _TOKEN.search(s or "")
    return (m.group(1) if m and m.group(1) is not None else (m.group(2) if m else "")) or ""


def exe_name(sc):
    """Имя исполняемого файла ярлыка (для отчёта «не поддерживается: <имя>»). Без пути."""
    return os.path.basename(_first_token(sc.get("exe", "")))[:80] or "?"


def identify(sc, system=None):
    """Ярлык владельца (exe + параметры, ТОЛЬКО чтение) → id эмулятора из белого списка или None.
    Нужен лишь чтобы записать в манифест абстрактный id; сама строка запуска на карту не пишется никогда."""
    exe = os.path.basename(_first_token(sc.get("exe", ""))).lower()
    text = "%s %s" % (sc.get("exe", ""), sc.get("launch_options", ""))
    if exe == "flatpak":
        m = _FLATPAK_RUN.search(text)
        fid = m.group(1) if m else ""
        cands = [i for i, e in EMULATORS.items() if e.get("flatpak") == fid]
    else:
        cands = [i for i, e in EMULATORS.items()
                 if exe and (exe == e.get("launcher", "").lower()
                             or (e.get("appimage") and exe.startswith(e["appimage"].lower()) and exe.endswith(".appimage"))
                             or any(exe == os.path.basename(f).lower() for f in e.get("files", [])))]
    if any(i.startswith("ra_") for i in cands):                       # RetroArch: по ядру и системе
        m = _CORE.search(text)
        core = m.group(1) if m else ""
        cands = [i for i in cands if EMULATORS[i].get("core") == core]
        if system:
            cands = [i for i in cands if system in EMULATORS[i]["systems"]] or cands
    if len(cands) > 1 and system:
        cands = [i for i in cands if system in EMULATORS[i]["systems"]] or cands
    return cands[0] if cands else None


def system_for(emu_id, folder_system):
    """Система игры: по папке, если эмулятор её поддерживает; иначе первая система эмулятора."""
    e = EMULATORS.get(emu_id)
    if not e:
        return folder_system
    return folder_system if folder_system in e["systems"] else e["systems"][0]

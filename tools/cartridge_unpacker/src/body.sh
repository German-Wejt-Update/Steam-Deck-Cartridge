#!/bin/bash
# =================================================================
# PROJECT: Cartridge Unpacker (v.1.6)
# Optional helper for the Cartridge plugin (Steam Deck, Desktop Mode, Dolphin).
#
#   * "Make file system": creates the folders Cartridge reads on an external drive:
#         Proton/PC/Games, Proton/PC/Covers, Emulation/roms/<system>
#     It only creates folders. It never formats anything.
#   * "Unpack": turns a PC game installer or archive into a ready game folder
#     and puts it into Proton/PC/Games/<Game>/ on the drive.
#       - zip / 7z / rar / tar  -> bsdtar (comes with SteamOS)
#       - GOG installers, NSIS, MSI -> silent install through Proton
#         in a throw-away sandbox (Steam itself is not involved, nothing is
#         added to the Steam library)
#       - other Inno Setup (repacks etc.) -> its window opens with the path filled in
#       - any other installer   -> its own window opens in the same sandbox
#   * A result without the game's .exe never goes into Games (v1.1).
#   * Tidying: extra nesting is removed, Proton's "Steam" stub is never copied,
#     uninstallers / redist go to ~/Downloads/PC/<Game>/.
#
# Everything lives in $HOME. Nothing is installed into the system, no sudo.
# The only things this script deletes are its own temporary sandbox and its
# own unfinished unpack folder.
# =================================================================

export DISPLAY="${DISPLAY:-:0}"
export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
[[ $(locale charmap 2>/dev/null) == "UTF-8" ]] || export LC_ALL=C.UTF-8

VERSION="1.6"
SELF=$(realpath "${BASH_SOURCE[0]}")
CFG="$HOME/.config/cartridge_unpacker.conf"
CACHE="$HOME/.cache/cartridge_unpacker"
MENU_DIR="$HOME/.local/share/kio/servicemenus"
MENU_FILE="$MENU_DIR/cartridge_unpacker.desktop"
MENU_FS="$MENU_DIR/cartridge_unpacker_fs.desktop"
MENU_REV="1"

# >>> STRINGS
T_SUBMENU="Cartridge Unpacker"
T_ACT_UNPACK="Распаковать"
T_ACT_UNPACK_TO="Распаковать в..."
T_ACT_MAKEFS="Сделать файловую систему"
T_INSTALLED="Cartridge Unpacker v.$VERSION установлен.

Правый клик по установщику или архиву ПК-игры → Cartridge Unpacker.
Правый клик по накопителю → Сделать файловую систему."
T_NOT_FOUND="Файл не найден:"
T_BAD_FORMAT="Это не установщик и не архив ПК-игры (.exe / .msi / .zip / .7z / .rar / .tar):"
T_RUNNING="Этот файл уже распаковывается."
T_LOOKS_READY="Похоже, это уже готовая игра, а не установщик: рядом лежат её файлы.
«Распаковать» запустит этот .exe в песочнице. Всё равно продолжить?"
T_NO_DRIVES="Не найдено ни одного внешнего накопителя.
Вставьте SD-карту или флешку и попробуйте ещё раз."
T_FS_TITLE="Сделать файловую систему"
T_FS_PICK="Выберите накопитель. На нём будут созданы только папки, ничего не форматируется и не удаляется:"
T_FS_SYSTEMS="Какие папки создать?"
T_FS_PC="ПК-игры (Proton/PC/Games и Covers)"
T_FS_NOT_EXT4="Накопитель отформатирован не Стимом (файловая система: %s).
ПК-игры через Proton на нём могут работать плохо. Всё равно продолжить?"
T_FS_NO_WRITE="Нет прав на запись в корень накопителя:"
T_FS_DONE="Готово. Созданы папки на накопителе %s:"
T_FS_EXISTS="(уже были)"
T_NO_FS_DRIVE="Ни на одном подключённом накопителе нет файловой системы Cartridge (Proton/PC/Games).
Сделать её сейчас?"
T_PICK_DRIVE="На какой накопитель распаковать игру?"
T_PICK_DIR="Куда распаковать игру?"
T_NAME_TITLE="Название игры"
T_NAME_ASK="Название папки игры:"
T_NAME_TAKEN="Папка с таким названием уже есть. Введите другое название:"
T_NO_PROTON="Proton не найден.
Установите в Steam «Proton Experimental» (Библиотека → Инструменты) и попробуйте снова."
T_NO_BSDTAR="Не найдена программа bsdtar для распаковки архивов."
T_NO_SPACE="Мало места на накопителе: свободно %s, нужно примерно %s.
Всё равно продолжить?"
T_STAGES=("" "Определение" "Распаковка" "Порядок в папке" "Финализация")
T_STAGE="ЭТАП"
T_TARGET="ИГРА:"
T_FROM="ИЗ:"
T_PATH="ПУТЬ:"
T_SPEED="Скорость"
T_DONE_OF="Готово"
T_LEFT="Осталось"
T_STAGE_T="Этап"
T_KIND_ARCHIVE="Формат: архив — распаковываю напрямую"
T_KIND_GOG="Формат: установщик GOG — тихая установка в песочнице"
T_KIND_INNO="Формат: Inno Setup — откроется окно установщика, путь уже вписан"
T_INNO_HINT="В окне установщика нажимайте «Далее» / «Установить». Если путь не вписан сам — выберите G:\\app или папку Proton/PC/Games на накопителе"
T_KIND_NSIS="Формат: NSIS — тихая установка в песочнице"
T_KIND_MSI="Формат: MSI — извлечение файлов в песочнице"
T_KIND_EXE="Формат: незнакомый установщик — откроется его окно"
T_EXE_HINT="В окне установщика укажите путь G:\\app (или оставьте как есть)"
T_PROTON="Движок:"
T_SPACE_OK="Место: свободно %s, нужно ≈ %s"
T_SANDBOX="Песочница готова, Steam не участвует"
T_INSTALLER_DONE="Установщик завершён (код %s)"
T_WAIT_USER="Жду, пока вы закончите установку в окне установщика..."
T_WAIT_WINDOW="Окно установщика открыто — жду, пока оно закроется:"
T_ASK_DONE="Установка в окне установщика закончилась?

Если окно установщика ещё открыто — дождитесь конца установки и закройте его, потом нажмите «Установка закончена»."
T_BTN_DONE="Установка закончена"
T_BTN_CANCEL="Отменить"
T_CANCELLED="Распаковка отменена"
T_WAIT_INSTALLER="Установщик ещё работает (перезапустил себя) — жду, пока закончит..."
T_FROM_PREFIX="Установщик выбрал свой путь, забираю из песочницы:"
T_ALSO_PREFIX="Ещё одна новая папка в песочнице, не беру:"
T_EXTRACT_ERR="Распаковка завершилась с ошибкой (код %s)"
T_EMPTY="Игра не появилась ни в G:\\app, ни в Games (установка отменена или выбран другой путь)"
T_FROM_GAMES="Установщик поставил игру прямо в Games, забираю на проверку:"
T_INSTALLER_FAIL="Установщик не доустановил игру (код %s): нет ни одного .exe игры. В Games ничего не положено"
T_RC_WARN="Установщик вернул код %s, но игра на месте — проверьте её запуск"
T_NO_GAME_ARCHIVE="В архиве нет .exe игры. Всё распакованное → Загрузки/PC/%s"
T_FLAT="Убрана лишняя вложенность:"
T_JUNK="Служебное → Загрузки/PC/%s:"
T_LEFTOVER="Прочее из папки распаковки → Загрузки/PC/%s:"
T_EXE_ONE="Запуск игры: %s — в корне один, Cartridge подхватит сам"
T_EXE_MANY="В корне несколько .exe: %s — Cartridge не угадывает. Оставьте в корне один или добавьте игру в Steam вручную"
T_EXE_DEEP="Запускающий .exe в подпапке: %s — добавьте игру в Steam вручную один раз"
T_EXE_NONE="Не найден ни один .exe игры"
T_INNER_SETUP="Внутри архива установщик: %s — распакуйте его тем же меню"
T_MOVED="Игра на месте:"
T_SUCCESS="Статус: игра готова!"
T_FAIL="Статус: распаковка не удалась"
T_TIME="Время:"
T_AUTOCLOSE="[Автозакрытие]: через %d сек... (Enter — закрыть сейчас)"
T_PRESS_ENTER="Нажмите Enter, чтобы закрыть окно."
T_SYS=("pc|ПК-игры (Proton/PC)" "psx|PlayStation" "ps2|PlayStation 2" "psp|PSP" "ps3|PlayStation 3" "psvita|PS Vita"
       "switch|Nintendo Switch" "gc|GameCube" "wii|Wii" "wiiu|Wii U" "n3ds|Nintendo 3DS" "nds|Nintendo DS"
       "gba|Game Boy Advance" "gb|Game Boy" "gbc|Game Boy Color" "snes|SNES" "nes|NES" "n64|Nintendo 64"
       "genesis|Sega Genesis / Mega Drive" "mastersystem|Sega Master System" "gamegear|Sega Game Gear"
       "dreamcast|Sega Dreamcast" "xbox|Xbox")
# <<< STRINGS

msg_error() { kdialog --title "Cartridge Unpacker" --error "$1" 2>/dev/null; }
msg_info()  { kdialog --title "Cartridge Unpacker" --msgbox "$1" 2>/dev/null; }

# =================================================================
# DOLPHIN MENU (run the script once without arguments = install)
# =================================================================
write_menu() {
    mkdir -p "$MENU_DIR"
    cat > "$MENU_FILE" <<EOF
# menu-rev: ${MENU_REV}
[Desktop Entry]
Type=Service
ServiceTypes=KonqPopupMenu/Plugin
MimeType=application/x-ms-dos-executable;application/x-msdownload;application/vnd.microsoft.portable-executable;application/x-dosexec;application/x-msi;application/x-ole-storage;application/zip;application/x-7z-compressed;application/vnd.rar;application/x-rar;application/x-rar-compressed;application/x-tar;application/x-compressed-tar;application/x-xz-compressed-tar;application/x-bzip-compressed-tar;application/x-zstd-compressed-tar;
Actions=cuUnpack;cuUnpackTo;cuMakeFs;
X-KDE-Submenu=${T_SUBMENU}
X-KDE-Priority=TopLevel
Icon=media-floppy

[Desktop Action cuUnpack]
Name=${T_ACT_UNPACK}
Icon=archive-extract
Exec=konsole -e "${SELF}" %u --unpack

[Desktop Action cuUnpackTo]
Name=${T_ACT_UNPACK_TO}
Icon=document-export
Exec=konsole -e "${SELF}" %u --unpack-to

[Desktop Action cuMakeFs]
Name=${T_ACT_MAKEFS}
Icon=folder-new
Exec="${SELF}" %u --makefs
EOF
    cat > "$MENU_FS" <<EOF
# menu-rev: ${MENU_REV}
[Desktop Entry]
Type=Service
ServiceTypes=KonqPopupMenu/Plugin
MimeType=inode/directory;
Actions=cuMakeFs;
X-KDE-Submenu=${T_SUBMENU}
X-KDE-Priority=TopLevel
Icon=media-floppy

[Desktop Action cuMakeFs]
Name=${T_ACT_MAKEFS}
Icon=folder-new
Exec="${SELF}" %u --makefs
EOF
    chmod +x "$MENU_FILE" "$MENU_FS" 2>/dev/null
}
ensure_menu() {
    for f in "$MENU_FILE" "$MENU_FS"; do
        [ -f "$f" ] && grep -qF "\"$SELF\"" "$f" && grep -qF "menu-rev: ${MENU_REV}" "$f" || { write_menu; return; }
    done
}

# =================================================================
# HELPERS
# =================================================================
url_to_path() { local p="${1#file://}"; printf '%b' "${p//%/\\x}"; }
human() { numfmt --to=iec-i --suffix=B "${1:-0}" 2>/dev/null || echo "$1"; }
fx() { printf '%b' "$1"; }                       # findmnt escapes (\x20 -> space)

cfg_get() { grep "^$1=" "$CFG" 2>/dev/null | tail -n 1 | cut -d'=' -f2-; }
cfg_set() { mkdir -p "$(dirname "$CFG")"; touch "$CFG"; sed -i "/^$1=/d" "$CFG"; echo "$1=$2" >> "$CFG"; }

# external drives: "mount<TAB>fstype<TAB>size<TAB>label"
list_drives() {
    findmnt -rn -o TARGET,FSTYPE,SIZE,LABEL 2>/dev/null | while read -r t f s l; do
        t=$(fx "$t"); l=$(fx "$l")
        [[ "$t" == /run/media/* ]] || continue
        printf '%s\t%s\t%s\t%s\n' "$t" "$f" "$s" "${l:-$(basename "$t")}"
    done
}
drive_of() { findmnt -n -o TARGET -T "$1" 2>/dev/null; }

# names Cartridge can put into a Steam shortcut (no quotes, $, `, \ ; & | < >)
clean_name() {
    local n="$1"
    n=$(printf '%s' "$n" | tr -d '"$`\\;&|<>*?:/\000-\037')
    n=$(printf '%s' "$n" | sed -r 's/[[:space:]]+/ /g; s/^[ .]+|[ .]+$//g')
    printf '%s' "$n"
}

guess_name() {
    local f b n
    f=$(basename "$1"); b="${f%.*}"
    [[ "$b" == *.tar ]] && b="${b%.tar}"
    if [[ "${b,,}" =~ ^setup_(.+)$ ]]; then                       # GOG: setup_game_name_1.2.3_(12345)
        n="${BASH_REMATCH[1]}"
        n=$(printf '%s' "$n" | sed -r 's/_\(.*$//; s/_v?[0-9][0-9.a-z-]*$//I')
        n="${n//_/ }"
        n=$(printf '%s' "$n" | sed -r 's/\b(.)/\u\1/g')
    else
        n=$(printf '%s' "$b" | sed -r 's/[._ -]*(setup|install(er)?|repack|portable|win64|win32|x64|x86|gog|v?[0-9]+(\.[0-9]+)+[a-z]?)([._ -]|$)/ /Ig; s/[._]+/ /g')
    fi
    n=$(clean_name "$n")
    [ -z "$n" ] && n=$(clean_name "$(basename "$(dirname "$1")")")
    [ -z "$n" ] && n="Game_$(date +%H%M)"
    printf '%s' "$n"
}

detect_kind() {
    local s="${1,,}"
    case "$s" in
        *.zip|*.7z|*.rar|*.tar|*.tar.gz|*.tgz|*.tar.xz|*.txz|*.tar.bz2|*.tbz2|*.tar.zst) echo archive; return ;;
        *.msi) echo msi; return ;;
        *.exe) ;;
        *) echo none; return ;;
    esac
    if head -c 33554432 "$1" 2>/dev/null | grep -a -q -m1 -e "Inno Setup"; then
        if head -c 33554432 "$1" 2>/dev/null | grep -a -q -m1 -i -e "gog.com" -e "GOG Galaxy" -e "GOG Ltd"; then echo gog; else echo inno; fi
    elif head -c 33554432 "$1" 2>/dev/null | grep -a -q -m1 -e "NullsoftInst" -e "Nullsoft Install System"; then echo nsis
    else echo exe; fi
}

# helper .exe that are never the game itself (same list as Cartridge + a few obvious ones)
is_helper_exe() {
    local n="${1,,}"
    [[ "$n" =~ ^(unitycrashhandler(32|64)?|unins[0-9]*|setup|.*redist.*|vc_?redist.*|dxsetup|dxwebsetup|crashpad_handler|.*crashreport.*|ue4prereqsetup.*|ueprereqsetup.*|dotnet.*|oalinst|physx.*|steam|7z.*)\.exe$ ]]
}
root_exes() { find "$1" -maxdepth 1 -type f -iname '*.exe' -printf '%f\n' 2>/dev/null | while read -r e; do is_helper_exe "$e" || echo "$e"; done; }

is_junk() {
    local n="${1,,}"
    [[ "$n" =~ ^(unins[0-9]*\.(exe|dat|msg)|.*\.url|.*\.lnk|_commonredist|__redist|redist|redistributables?|_redist|directx|vcredist)$ ]]
}

find_proton() {
    local roots=("$HOME/.local/share/Steam/steamapps/common" "$HOME/.steam/root/steamapps/common"
                 "$HOME/.local/share/Steam/compatibilitytools.d" "$HOME/.steam/root/compatibilitytools.d")
    local m r c
    for m in /run/media/*/*/steamapps/common /run/media/*/steamapps/common; do [ -d "$m" ] && roots+=("$m"); done
    for r in "${roots[@]}"; do
        [ -x "$r/Proton - Experimental/proton" ] && { PBIN="$r/Proton - Experimental/proton"; PNAME="Proton Experimental"; return 0; }
    done
    for r in "${roots[@]}"; do
        c=$(find "$r" -maxdepth 2 -name proton -type f -executable 2>/dev/null | sort -Vr | head -n 1)
        [ -n "$c" ] && { PBIN="$c"; PNAME=$(basename "$(dirname "$c")"); return 0; }
    done
    return 1
}
wineserver_bin() {
    local d; d=$(dirname "$PBIN")
    for w in "$d/files/bin/wineserver" "$d/dist/bin/wineserver"; do [ -x "$w" ] && { echo "$w"; return; }; done
    find "$d" -maxdepth 4 -name wineserver -type f -executable 2>/dev/null | head -n 1
}

# =================================================================
# MAKE FILE SYSTEM
# =================================================================
make_fs() {                                   # $1 = optional path to preselect its drive; prints the mount on success
    local pre="" lines=() args=() i=0 line t f s l sel D tags tag name made=() had=() k sysargs=()
    [ -n "$1" ] && pre=$(drive_of "$1")
    mapfile -t lines < <(list_drives)
    [ ${#lines[@]} -eq 0 ] && { msg_error "$T_NO_DRIVES"; return 1; }
    for line in "${lines[@]}"; do
        IFS=$'\t' read -r t f s l <<< "$line"
        args+=("$i" "$l — $s, $f   ($t)" "$([ "$t" == "$pre" ] || { [ -z "$pre" ] && [ $i -eq 0 ]; } && echo on || echo off)")
        i=$((i + 1))
    done
    sel=$(kdialog --title "$T_FS_TITLE" --radiolist "$T_FS_PICK" "${args[@]}" 2>/dev/null) || return 1
    IFS=$'\t' read -r D f s l <<< "${lines[$sel]}"
    if [ "$f" != "ext4" ]; then
        kdialog --title "$T_FS_TITLE" --warningcontinuecancel "$(printf "$T_FS_NOT_EXT4" "$f")" 2>/dev/null || return 1
    fi
    [ -w "$D" ] || { msg_error "$T_FS_NO_WRITE
$D"; return 1; }
    for k in "${T_SYS[@]}"; do
        tag="${k%%|*}"; name="${k#*|}"
        sysargs+=("$tag" "$name" "$([ "$tag" == pc ] && echo on || echo off)")
    done
    tags=$(kdialog --title "$T_FS_TITLE" --checklist "$T_FS_SYSTEMS" "${sysargs[@]}" 2>/dev/null) || return 1
    for tag in $(printf '%s' "$tags" | tr -d '"'); do
        [[ "$tag" =~ ^[a-z0-9]+$ ]] || continue
        if [ "$tag" == pc ]; then
            for k in Proton/PC/Games Proton/PC/Covers; do
                [ -d "$D/$k" ] && had+=("$k") || { mkdir -p "$D/$k" && made+=("$k"); }
            done
        else
            k="Emulation/roms/$tag"
            [ -d "$D/$k" ] && had+=("$k") || { mkdir -p "$D/$k" && made+=("$k"); }
        fi
    done
    local list=""
    for k in "${made[@]}"; do list+="
  • $k"; done
    for k in "${had[@]}"; do list+="
  • $k $T_FS_EXISTS"; done
    msg_info "$(printf "$T_FS_DONE" "$l")$list"
    printf '%s' "$D"
}

# =================================================================
# ENTRY
# =================================================================
[ "${CU_SOURCE_ONLY:-0}" = 1 ] && return 0 2>/dev/null

if [ -z "$1" ]; then
    write_menu
    msg_info "$T_INSTALLED"
    exit 0
fi
ensure_menu

ARG="$(url_to_path "$1")"
MODE="$2"

if [ "$MODE" == "--makefs" ]; then
    make_fs "$ARG" >/dev/null
    exit 0
fi

SRC="$ARG"
[ -f "$SRC" ] || { msg_error "$T_NOT_FOUND
$SRC"; exit 1; }
KIND=$(detect_kind "$SRC")
[ "$KIND" == none ] && { msg_error "$T_BAD_FORMAT
$(basename "$SRC")"; exit 1; }
if [ "$KIND" == exe ] && [ -n "$(find "$(dirname "$SRC")" -maxdepth 1 \( -iname '*.dll' -o -iname '*_Data' -o -iname 'Engine' \) -print -quit 2>/dev/null)" ]; then
    kdialog --title "Cartridge Unpacker" --warningcontinuecancel "$T_LOOKS_READY
$(basename "$SRC")" 2>/dev/null || exit 0
fi

mkdir -p "$CACHE"
if command -v flock >/dev/null; then
    exec 9>"$CACHE/lock_$(printf '%s' "$SRC" | md5sum | cut -c1-12)"
    flock -n 9 || { msg_error "$T_RUNNING"; exit 0; }
fi

# --- where the game goes ---
GAMES=""
if [ "$MODE" == "--unpack-to" ]; then
    start=$(cfg_get LAST_TO); [ -d "$start" ] || start=$(dirname "$SRC")
    GAMES=$(kdialog --title "$T_PICK_DIR" --getexistingdirectory "$start" 2>/dev/null) || exit 1
    [ -d "$GAMES" ] || exit 1
    cfg_set LAST_TO "$GAMES"
else
    while :; do
        mapfile -t FSD < <(list_drives | while IFS=$'\t' read -r t f s l; do [ -d "$t/Proton/PC/Games" ] && printf '%s\t%s\t%s\n' "$t" "$l" "$s"; done)
        if [ ${#FSD[@]} -eq 0 ]; then
            kdialog --title "Cartridge Unpacker" --yesno "$T_NO_FS_DRIVE" 2>/dev/null || exit 1
            make_fs >/dev/null || exit 1
            continue
        elif [ ${#FSD[@]} -eq 1 ]; then
            GAMES="${FSD[0]%%$'\t'*}/Proton/PC/Games"
        else
            last=$(cfg_get LAST_DRIVE); args=(); i=0
            for line in "${FSD[@]}"; do
                IFS=$'\t' read -r t l s <<< "$line"
                args+=("$i" "$l — $s   ($t)" "$([ "$t" == "$last" ] && echo on || echo off)"); i=$((i + 1))
            done
            sel=$(kdialog --title "Cartridge Unpacker" --radiolist "$T_PICK_DRIVE" "${args[@]}" 2>/dev/null) || exit 1
            GAMES="${FSD[$sel]%%$'\t'*}/Proton/PC/Games"
        fi
        cfg_set LAST_DRIVE "${GAMES%/Proton/PC/Games}"
        break
    done
fi

# --- game name ---
NAME=$(guess_name "$SRC")
NAME=$(kdialog --title "$T_NAME_TITLE" --inputbox "$T_NAME_ASK" "$NAME" 2>/dev/null) || exit 1
NAME=$(clean_name "$NAME")
while [ -z "$NAME" ] || [ -e "$GAMES/$NAME" ]; do
    NAME=$(kdialog --title "$T_NAME_TITLE" --inputbox "$T_NAME_TAKEN" "${NAME:-Game}" 2>/dev/null) || exit 1
    NAME=$(clean_name "$NAME")
done

# temporary unpack folder: next to Games (same drive, so the final move is instant),
# but outside it, so Cartridge never sees a half-unpacked game
PARENT=$(dirname "$GAMES")
[ -w "$PARENT" ] && STAGE_BASE="$PARENT/.cartridge_unpacking" || STAGE_BASE="$GAMES/.cartridge_unpacking"
STAGE="$STAGE_BASE/unpack.$$"
DL=$(xdg-user-dir DOWNLOAD 2>/dev/null); { [ -n "$DL" ] && [ "$DL" != "$HOME" ]; } || DL="$HOME/Downloads"
EXTRAS="$DL/PC/$NAME"
PFX=""; PBIN=""; PNAME=""
LOG="$CACHE/last.log"
[ -f "$CACHE/last.1.log" ] && mv -f "$CACHE/last.1.log" "$CACHE/last.2.log"     # keep the 3 latest runs
[ -f "$LOG" ] && mv -f "$LOG" "$CACHE/last.1.log"
: > "$LOG"
dlog() { printf '%(%H:%M:%S)T   · %s\n' -1 "$*" >> "$LOG"; }            # details for the log file only
dlog "v$VERSION src=$SRC kind=$KIND games=$GAMES name=$NAME stage=$STAGE"

# =================================================================
# STATE, CLEANUP
# =================================================================
STF=$(mktemp "$CACHE/state.XXXXXX")
TPID=""; CLN=0; DONE=0
safe_rm_own() {                               # deletes only this script's own temp folders
    local p="$1"
    case "$p" in
        "$CACHE"/pfx.*|*/.cartridge_unpacking/unpack.*) [ -d "$p" ] && { chmod -R u+rwX "$p" 2>/dev/null; rm -rf -- "$p"; } ;;
    esac
}
cleanup() {
    [ "$CLN" = 1 ] && return; CLN=1
    [ -n "$TPID" ] && kill "$TPID" 2>/dev/null
    printf '\033[0m\033[r\033[?25h'
    if [ -n "$PFX" ] && [ -n "$PBIN" ]; then
        WS=$(wineserver_bin); [ -n "$WS" ] && WINEPREFIX="$PFX/pfx" "$WS" -k 2>/dev/null
    fi
    safe_rm_own "$PFX"
    [ "$DONE" != 1 ] && safe_rm_own "$STAGE"
    rmdir "$STAGE_BASE" 2>/dev/null
    rm -f "$STF"
}
trap cleanup EXIT
trap 'echo; exit 130' INT TERM HUP

# =================================================================
# INTERFACE
# =================================================================
E=$'\033'; NC="${E}[0m"; BLD="${E}[1m"
DIM="${E}[38;5;244m"; W="${E}[38;5;231m"; G="${E}[38;5;78m"; Y="${E}[38;5;221m"; R="${E}[38;5;203m"; B="${E}[38;5;117m"
COLS=$(tput cols 2>/dev/null || echo 100); LNS=$(tput lines 2>/dev/null || echo 40)
FOOT=5

log() {
    printf '%s%(%H:%M:%S)T%s %s%s%s %s\n' "$DIM" -1 "$NC" "$1" "$2" "$NC" "$3"
    printf '%(%H:%M:%S)T %s %s\n' -1 "$2" "$3" | sed -r 's/\x1b\[[0-9;]*m//g' >> "$LOG"
}
stage() { printf '%s|%s|%s|%s|%s\n' "$1" "${T_STAGES[$1]}" "${2:-0}" "${3:-none}" "${4:-}" > "$STF"; }

# --- terminal abilities: picture header (sixel) or text header ---
term_query() {                                # $1 = query, $2 = end char; prints the answer
    local r=""
    printf '%s' "$1" > /dev/tty
    IFS= read -rs -t 0.4 -d "$2" r < /dev/tty
    printf '%s' "$r"
}
HDR_MODE=text; HDR_ROWS=4; HDR_BG="11;11;13"
IMG_W=542; IMG_H=145
if [ -t 1 ] && [ "${CU_NO_PICTURE:-0}" != 1 ]; then
    da=$(term_query $'\033[c' c)
    sixel=0
    [[ "$da" == *";4;"* || "$da" == *";4" ]] && sixel=1
    [ -n "$KONSOLE_VERSION" ] && [ "$KONSOLE_VERSION" -ge 220400 ] 2>/dev/null && sixel=1
    if [ "$sixel" = 1 ]; then
        cs=$(term_query $'\033[16t' t)                  # ESC[6;<cell h>;<cell w>
        IFS=';' read -r _ CH CW <<< "$cs"
        if ! [[ "$CH" =~ ^[0-9]+$ && "$CW" =~ ^[0-9]+$ ]] || [ "$CH" -lt 6 ]; then
            ws=$(term_query $'\033[14t' t)              # ESC[4;<height>;<width>
            IFS=';' read -r _ PH PW <<< "$ws"
            [[ "$PH" =~ ^[0-9]+$ && "$PW" =~ ^[0-9]+$ ]] && { CH=$((PH / LNS)); CW=$((PW / COLS)); }
        fi
        if [[ "$CH" =~ ^[0-9]+$ && "$CW" =~ ^[0-9]+$ ]] && [ "$CH" -ge 6 ] && [ $((COLS * CW)) -ge $((IMG_W + 4 * CW)) ]; then
            rows=$(( (IMG_H + CH - 1) / CH + 1 ))
            if [ $((LNS - rows)) -ge 22 ]; then HDR_MODE=sixel; HDR_ROWS=$rows; fi
        fi
        bg=$(term_query $'\033]11;?\007' $'\007')
        if [[ "$bg" =~ rgb:([0-9a-fA-F]+)/([0-9a-fA-F]+)/([0-9a-fA-F]+) ]]; then
            pc() { local h="$1"; h="${h:0:2}"; echo $(( 16#$h * 100 / 255 )); }
            HDR_BG="$(pc "${BASH_REMATCH[1]}");$(pc "${BASH_REMATCH[2]}");$(pc "${BASH_REMATCH[3]}")"
        fi
    fi
    while IFS= read -rs -t 0.05 -n 64 _junk < /dev/tty; do :; done   # swallow leftovers of the answers
fi

PYBIN=$(command -v python3 || command -v python)
IFS= read -r -d '' TICK_PY <<'TICK_PY_EOF'
# Cartridge Unpacker - animated header (pre-rendered sixel frames) + animated footer.
import sys, os, time, base64, lzma

def load_frames(script, bg):
    with open(script, "rb") as fh:
        data = fh.read()
    i = data.rfind(b"\n__CU_FRAMES__\n")
    if i < 0:
        return []
    blob = base64.b64decode(b"".join(data[i + 15:].split()))
    frames = lzma.decompress(blob).decode().split("\x00")
    return ["\033Pq" + f.replace("@BG@", bg) + "\033\\" for f in frames]

SPIN = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"
KEYS = ["", "W", "A", "S", "D"]
PAL = [24, 25, 31, 37, 38, 44, 45, 51, 87, 123]     # steel blue -> cyan
BLOCKS = " ▏▎▍▌▋▊▉"

def iec(n):
    n = float(n)
    for u in ("B", "KiB", "MiB", "GiB", "TiB"):
        if n < 1024 or u == "TiB":
            return ("%d%s" % (n, u)) if u == "B" else ("%.1f%s" % (n, u))
        n /= 1024

def dir_size(p):
    tot = 0
    for root, dirs, files in os.walk(p):
        for f in files:
            try:
                tot += os.lstat(os.path.join(root, f)).st_size
            except OSError:
                pass
    return tot

def text_header(cols, frame):
    E = "\033"
    title = "CARTRIDGE UNPACKER"
    steel = [255, 254, 253, 252, 250, 248, 246, 248, 250, 252, 254]
    s = ""
    sh = frame % (len(title) + 12)
    for i, ch in enumerate(title):
        c = 231 if abs(i - sh) < 2 else steel[(i + frame // 2) % len(steel)]
        s += "%s[1;38;5;%dm%s" % (E, c, ch)
    neon = [45, 39, 33, 63, 99, 135]
    s2 = "".join("%s[1;38;5;%dm%s" % (E, neon[(i + frame // 3) % len(neon)], ch) for i, ch in enumerate("PC GAMES"))
    return ["  " + s + E + "[0m", "  " + s2 + E + "[0m"]

class Sizer:
    def __init__(self):
        import threading
        self.path, self.size, self.speed = "", 0, 0.0
        threading.Thread(target=self.run, daemon=True).start()
    def run(self):
        last, last_t = None, time.time()
        while True:
            p = self.path
            if p:
                s = dir_size(p)
                now = time.time()
                if last is not None and now > last_t:
                    inst = max(0, s - last) / (now - last_t)
                    self.speed = inst if self.speed == 0 else (self.speed * 2 + inst) / 3
                self.size, last, last_t = s, s, now
            time.sleep(1.2)

def main(mode, cols, lines, hdr_rows, state_file, script, bg):
    E = "\033"
    T = os.environ
    t_stage, t_speed, t_done, t_left, t_st = (T.get(k, d) for k, d in (
        ("CU_STAGE", "STAGE"), ("CU_SPEED", "Speed"), ("CU_DONE", "Done"), ("CU_LEFT", "Left"), ("CU_STAGE_T", "Stage")))
    frames = load_frames(script, bg) if mode == "sixel" else []
    if mode == "sixel" and not frames:
        mode = "text"
    FOOT = 5
    top = lines - FOOT + 1
    barw = max(12, min(76, cols - 10))
    sep = "━" * cols
    frame, last_stage, t0 = 0, None, time.time()
    st = ["1", "", "0", "none", ""]
    sizer = Sizer()
    start, last_img = time.time(), -1
    once = T.get("CU_TICK_ONCE") == "1"
    while True:
        tick = time.time()
        try:
            with open(state_file) as fh:
                p = fh.read().strip().split("|")
            if len(p) >= 4 and p[3]:
                st = (p + [""])[:5]
        except OSError:
            pass
        stage_idx, stage_name, total, smode, spath = int(st[0] or 1), st[1], int(st[2] or 0), st[3], st[4]
        if stage_idx != last_stage:
            last_stage, t0 = stage_idx, time.time()
        sizer.path = spath if smode == "size" else ""
        size, speed = sizer.size, sizer.speed
        out = [E + "7" + E + "[?25l"]
        # header (pictures change at 8 fps, the footer at 10 fps)
        if mode == "sixel":
            idx = int((time.time() - start) * 8) % len(frames)
            if idx != last_img or once:
                last_img = idx
                out.append("%s[1;2H%s" % (E, frames[idx]))
        else:
            for i, l in enumerate(text_header(cols, frame)):
                out.append("%s[%d;1H%s[2K%s" % (E, 2 + i, E, l))
        # footer
        el = int(time.time() - t0)
        el_s = "%02d:%02d" % (el // 60, el % 60)
        have, pct = False, 0
        if smode == "done":
            have, pct = True, 100
        elif smode == "size" and total > 0:
            have, pct = True, min(99, size * 100 // total)
        keys = ""
        for i in range(1, 5):
            if i < stage_idx:
                keys += "%s[1;38;5;78m[%s]%s[0m " % (E, KEYS[i], E)
            elif i == stage_idx:
                keys += ("%s[1;38;5;16;48;5;221m %s %s[0m " % (E, KEYS[i], E)) if (frame // 4) % 2 else ("%s[1;38;5;221m[%s]%s[0m " % (E, KEYS[i], E))
            else:
                keys += "%s[38;5;244m[%s]%s[0m " % (E, KEYS[i], E)
        p = (frame * 3) % (cols + 12)
        if 6 <= p and p - 6 < cols:
            s0 = p - 6
            l1 = "%s[38;5;250m%s%s[38;5;231m%s%s[38;5;250m%s%s[0m" % (E, sep[:s0], E, sep[s0:s0 + 6], E, sep[s0 + 6:], E)
        else:
            l1 = "%s[38;5;250m%s%s[0m" % (E, sep, E)
        dots = ("", ".", "..", "...")[(frame // 3) % 4]
        l2 = " %s[38;5;117m%s%s[0m %s[1m%s %d/4%s[0m %s[38;5;244m▸%s[0m %s[38;5;231m%s%s[0m%-3s  %s" % (
            E, SPIN[frame % 10], E, E, t_stage, stage_idx, E, E, E, E, stage_name, E, dots, keys)
        bar = []
        if not have:
            span = barw - 8
            q = frame % (2 * span)
            if q > span:
                q = 2 * span - q
            for i in range(barw):
                if q <= i < q + 8:
                    bar.append("%s[38;5;%dm█" % (E, PAL[(i - q) * len(PAL) // 8]))
                else:
                    bar.append("%s[38;5;238m░" % E)
            pct_s = " ···"
        else:
            eighths = pct * barw * 8 // 100
            filled, frac = eighths // 8, eighths % 8
            sh = (frame * 2) % (filled + 10)
            for i in range(barw):
                c = PAL[i * len(PAL) // barw]
                if i < filled:
                    bar.append("%s[38;5;%dm█" % (E, 231 if abs(i - sh) < 2 else c))
                elif i == filled and frac:
                    bar.append("%s[38;5;%dm%s" % (E, c, BLOCKS[frac]))
                else:
                    bar.append("%s[38;5;238m░" % E)
            pct_s = "%3d%%" % pct
        l3 = " %s%s[0m %s[1;38;5;231m%s%s[0m" % ("".join(bar), E, E, pct_s, E)
        D = E + "[38;5;244m"; N = E + "[0m"
        if smode == "size":
            left = "--:--"
            if have and speed > 1 and total > size:
                s = int((total - size) / speed)
                left = "%02d:%02d" % (s // 60, s % 60)
            l4 = " %s%s%s %s/s  %s│%s  %s%s%s %s / ≈%s  %s│%s  %s%s%s %s  %s│%s  %s%s%s %s" % (
                D, t_speed, N, iec(speed), D, N, D, t_done, N, iec(size), iec(total), D, N, D, t_left, N, left, D, N, D, t_st, N, el_s)
        else:
            l4 = " %s%s:%s %s" % (D, t_st, N, el_s)
        l5 = "%s%s%s" % (D, sep, N)
        for i, l in enumerate((l1, l2, l3, l4, l5)):
            out.append("%s[%d;1H%s[2K%s" % (E, top + i, E, l))
        out.append(E + "8")
        try:
            os.write(1, "".join(out).encode("utf-8"))
        except OSError:
            return
        if once:
            return
        frame += 1
        time.sleep(max(0.0, 0.1 - (time.time() - tick)))

if __name__ == "__main__":
    a = sys.argv
    main(a[1], int(a[2]), int(a[3]), int(a[4]), a[5], a[6], a[7])
TICK_PY_EOF
IFS= read -r -d '' XWIN_PY <<'XWIN_PY_EOF'
# Cartridge Unpacker - lists the windows on the desktop (X11 / XWayland) through libX11, Python stdlib only.
# Output: one line per window "<id>\t<WM_CLASS name>\t<WM_CLASS class>\t<title>". Exit 2 = no display.
import ctypes, ctypes.util, sys

lib = ctypes.util.find_library("X11")
if not lib:
    sys.exit(2)
X = ctypes.cdll.LoadLibrary(lib)
c_ulong, c_int, c_uint, c_char_p, c_void_p = ctypes.c_ulong, ctypes.c_int, ctypes.c_uint, ctypes.c_char_p, ctypes.c_void_p

class XClassHint(ctypes.Structure):
    _fields_ = [("res_name", c_void_p), ("res_class", c_void_p)]

X.XOpenDisplay.restype = c_void_p; X.XOpenDisplay.argtypes = [c_char_p]
X.XDefaultRootWindow.restype = c_ulong; X.XDefaultRootWindow.argtypes = [c_void_p]
X.XInternAtom.restype = c_ulong; X.XInternAtom.argtypes = [c_void_p, c_char_p, c_int]
X.XGetWindowProperty.argtypes = [c_void_p, c_ulong, c_ulong, ctypes.c_long, ctypes.c_long, c_int, c_ulong,
                                 ctypes.POINTER(c_ulong), ctypes.POINTER(c_int), ctypes.POINTER(c_ulong),
                                 ctypes.POINTER(c_ulong), ctypes.POINTER(c_void_p)]
X.XQueryTree.argtypes = [c_void_p, c_ulong, ctypes.POINTER(c_ulong), ctypes.POINTER(c_ulong),
                         ctypes.POINTER(ctypes.POINTER(c_ulong)), ctypes.POINTER(c_uint)]
X.XGetClassHint.argtypes = [c_void_p, c_ulong, ctypes.POINTER(XClassHint)]
X.XFree.argtypes = [c_void_p]
X.XSetErrorHandler.argtypes = [c_void_p]

ERR = ctypes.CFUNCTYPE(c_int, c_void_p, c_void_p)(lambda d, e: 0)    # a window may vanish while we look: ignore
X.XSetErrorHandler(ctypes.cast(ERR, c_void_p))

d = X.XOpenDisplay(None)
if not d:
    sys.exit(2)
root = X.XDefaultRootWindow(d)

def prop(w, name, typ, fmt_bytes):
    atom = X.XInternAtom(d, name.encode(), 1)
    if not atom:
        return None
    t, f, n, after, data = c_ulong(), c_int(), c_ulong(), c_ulong(), c_void_p()
    if X.XGetWindowProperty(d, w, atom, 0, 1 << 16, 0, typ, ctypes.byref(t), ctypes.byref(f),
                            ctypes.byref(n), ctypes.byref(after), ctypes.byref(data)) != 0 or not data.value:
        return None
    try:
        if fmt_bytes:
            return ctypes.string_at(data.value, n.value)
        return [ctypes.cast(data, ctypes.POINTER(c_ulong))[i] for i in range(n.value)]
    finally:
        X.XFree(data)

def info(w):
    h = XClassHint()
    name = cls = ""
    if X.XGetClassHint(d, w, ctypes.byref(h)):
        if h.res_name:
            name = ctypes.string_at(h.res_name).decode("utf-8", "replace"); X.XFree(h.res_name)
        if h.res_class:
            cls = ctypes.string_at(h.res_class).decode("utf-8", "replace"); X.XFree(h.res_class)
    utf8 = X.XInternAtom(d, b"UTF8_STRING", 0)
    t = prop(w, "_NET_WM_NAME", utf8, True) or prop(w, "WM_NAME", 0, True) or b""
    return name, cls, t.decode("utf-8", "replace").replace("\t", " ").replace("\n", " ")

def children(w):
    r, p, ch, n = c_ulong(), c_ulong(), ctypes.POINTER(c_ulong)(), c_uint()
    if not X.XQueryTree(d, w, ctypes.byref(r), ctypes.byref(p), ctypes.byref(ch), ctypes.byref(n)):
        return []
    out = [ch[i] for i in range(n.value)]
    if ch:
        X.XFree(ch)
    return out

wins = prop(root, "_NET_CLIENT_LIST", 33, False)             # 33 = XA_WINDOW; set by the window manager (KWin)
if not wins:                                                  # no window manager list: walk the tree (3 levels)
    wins, todo = [], [(root, 0)]
    while todo:
        w, depth = todo.pop()
        for c in children(w):
            if info(c)[0] or info(c)[1]:
                wins.append(c)
            elif depth < 2:
                todo.append((c, depth + 1))
for w in wins:
    n, c, t = info(w)
    print("%d\t%s\t%s\t%s" % (w, n, c, t))
XWIN_PY_EOF

LINE=$(printf '%*s' "$COLS" '' | tr ' ' '━'); LW=$((COLS - 12))
clear
INFO=$((HDR_ROWS + 1))
printf '\033[%d;1H%s%s%s\n' "$INFO" "$B" "$LINE" "$NC"
printf '  %s%s%s %s%s%.*s%s\n' "$B" "$BLD" "$T_TARGET" "$NC" "$G$BLD" "$LW" "$NAME" "$NC"
case "$KIND" in archive) KL="zip/7z/rar/tar" ;; gog) KL="GOG (Inno Setup)" ;; inno) KL="Inno Setup" ;; nsis) KL="NSIS" ;; msi) KL="MSI" ;; *) KL="exe" ;; esac
printf '  %s%s%s%s   %.*s %s· %s%s\n' "$B" "$BLD" "$T_FROM" "$NC" "$LW" "$(basename "$SRC")" "$DIM" "$KL" "$NC"
printf '  %s%s%s%s %.*s\n' "$B" "$BLD" "$T_PATH" "$NC" "$LW" "$GAMES/$NAME"
printf '%s%s%s\n' "$B" "$LINE" "$NC"
HEAD=$((INFO + 4))
printf '\033[%d;%dr\033[%d;1H' "$((HEAD + 1))" "$((LNS - FOOT))" "$((HEAD + 1))"
stage 1
if [ -n "$PYBIN" ]; then
    CU_STAGE="$T_STAGE" CU_SPEED="$T_SPEED" CU_DONE="$T_DONE_OF" CU_LEFT="$T_LEFT" CU_STAGE_T="$T_STAGE_T" \
        "$PYBIN" -c "$TICK_PY" "$HDR_MODE" "$COLS" "$LNS" "$HDR_ROWS" "$STF" "$SELF" "$HDR_BG" &
    TPID=$!
fi

finish() {                                    # $1 = ok|fail
    local t0=$SECONDS
    sleep 0.3; [ -n "$TPID" ] && kill "$TPID" 2>/dev/null; TPID=""
    printf '\033[r\033[%d;1H\033[J' "$((LNS - FOOT + 1))"
    if [ "$1" == ok ]; then
        printf '%s%s%s %s%s\n' "$G" "$BLD" "$T_SUCCESS" "$NC" ""
        printf '%s%s%s %s\n' "$DIM" "$T_TIME" "$NC" "$(printf '%02d:%02d' $((SECONDS / 60)) $((SECONDS % 60)))"
        for ((s = 15; s > 0; s--)); do
            printf '\r%s'"$T_AUTOCLOSE"'%s' "$DIM" "$s" "$NC"
            IFS= read -rs -t 1 -n 1 _k && break
        done
        echo
    else
        printf '%s%s%s%s\n%s\n' "$R" "$BLD" "$T_FAIL" "$NC" "$T_PRESS_ENTER"
        IFS= read -rs _k
    fi
}
fail() {
    log "$R" "✖" "$1"
    dlog "stage: $(find "$STAGE" -mindepth 1 -maxdepth 2 2>/dev/null | head -n 15 | sed "s#^$STAGE/##" | tr '\n' '|')"
    dlog "games: $(find "$GAMES" -mindepth 1 -maxdepth 1 -printf '%f|' 2>/dev/null)"
    [ -n "$PFX" ] && [ -f "$PFX/before.txt" ] && dlog "sandbox new: $(snap 2>/dev/null | comm -13 "$PFX/before.txt" - | head -n 10 | sed "s#^$PFX/pfx/drive_c/##" | tr '\n' '|')"
    finish fail; exit 1
}

# =================================================================
# STAGE 1 - DETECT
# =================================================================
case "$KIND" in
    archive) log "$G" "✔" "$T_KIND_ARCHIVE" ;;
    gog)     log "$G" "✔" "$T_KIND_GOG" ;;
    inno)    log "$Y" "▲" "$T_KIND_INNO" ;;
    nsis)    log "$G" "✔" "$T_KIND_NSIS" ;;
    msi)     log "$G" "✔" "$T_KIND_MSI" ;;
    exe)     log "$Y" "▲" "$T_KIND_EXE" ;;
esac

# size estimate
EST=0
if [ "$KIND" == archive ]; then
    command -v bsdtar >/dev/null || fail "$T_NO_BSDTAR"
    EST=$(bsdtar -tvf "$SRC" 2>/dev/null | awk '{s+=$5} END{printf "%d", s}')
    [ "${EST:-0}" -gt 0 ] 2>/dev/null || EST=$(( $(stat -c %s "$SRC") * 2 ))
else
    find_proton || { msg_error "$T_NO_PROTON"; fail "$T_NO_PROTON"; }
    log "$G" "✔" "$T_PROTON ${W}${PNAME}${NC}"
    base=$(basename "${SRC%.*}")
    if [ "$(realpath "$(dirname "$SRC")")" != "$(realpath "$DL")" ] && [ "$(dirname "$SRC")" != "$HOME" ]; then
        PARTS=$(du -sb "$(dirname "$SRC")" 2>/dev/null | cut -f1)          # installer has its own folder (data files beside it)
    else
        PARTS=$(find "$(dirname "$SRC")" -maxdepth 1 -type f \( -name "$(basename "$SRC")" -o -iname "$base-*.bin" -o -iname "$base.bin" \) -printf '%s\n' 2>/dev/null | awk '{s+=$1} END{printf "%d", s}')
    fi
    EST=$(( ${PARTS:-0} * 22 / 10 ))
fi
FREE=$(df --output=avail -B1 "$GAMES" 2>/dev/null | tail -n 1 | tr -d ' ')
if [ -n "$FREE" ] && [ "$FREE" -lt "$EST" ] 2>/dev/null; then
    kdialog --title "Cartridge Unpacker" --warningcontinuecancel "$(printf "$T_NO_SPACE" "$(human "$FREE")" "$(human "$EST")")" 2>/dev/null || fail "$(printf "$T_NO_SPACE" "$(human "$FREE")" "$(human "$EST")" | head -n 1)"
else
    log "$G" "✔" "$(printf "$T_SPACE_OK" "$(human "$FREE")" "$(human "$EST")")"
fi
mkdir -p "$STAGE" || fail "$STAGE"

# =================================================================
# STAGE 2 - UNPACK
# =================================================================
stage 2 "$EST" size "$STAGE"
if [ "$KIND" == archive ]; then
    bsdtar -xf "$SRC" -C "$STAGE" 2>>"$LOG"; rc=$?
    [ $rc -ne 0 ] && fail "$(printf "$T_EXTRACT_ERR" "$rc")"
else
    PFX=$(mktemp -d "$CACHE/pfx.XXXXXX")
    SCIP="$HOME/.local/share/Steam"; [ -d "$SCIP" ] || SCIP="$HOME/.steam/root"
    # the sandbox variables go only to Proton, not to this script: that is how its processes are recognised below
    prun() { STEAM_COMPAT_DATA_PATH="$PFX" STEAM_COMPAT_CLIENT_INSTALL_PATH="$SCIP" WINEDLLOVERRIDES="winemenubuilder.exe=d" WINEDEBUG=-all "$PBIN" run "$@"; }
    sandbox_pids() {                          # every process of this sandbox (it carries the sandbox path in its environment)
        grep -l -a -F "STEAM_COMPAT_DATA_PATH=$PFX" /proc/[0-9]*/environ 2>/dev/null | cut -d/ -f3
        grep -l -F "$PFX/pfx" /proc/[0-9]*/maps 2>/dev/null | cut -d/ -f3
    }
    wait_sandbox() {                          # the installer may relaunch itself and return early: wait for all of it
        local first=1 n
        while :; do
            n=$(sandbox_pids | sort -u | grep -v -x -e "$$" -e "${TPID:-0}" | wc -l)
            [ "$n" -eq 0 ] && break
            [ $first = 1 ] && { log "$DIM" "·" "$T_WAIT_INSTALLER"; first=0; }
            sleep 1
        done
    }
    win_list() { [ -n "$PYBIN" ] || return 2; "$PYBIN" -c "$XWIN_PY" 2>/dev/null; }
    installer_windows() {                     # new Windows-program windows (installer, its dialogs) since the start
        win_list | awk -F'\t' 'FILENAME == ARGV[1] { old[$1]=1; next } !($1 in old) {
            n=tolower($2); c=tolower($3)
            if (n ~ /\.(exe|tmp|msi)$/ || c ~ /\.(exe|tmp|msi)$/ || c == "wine") print ($4 != "" ? $4 : $2) }' "$PFX/win_before.txt" -
    }
    wait_windows() {                          # wait while the installer shows any window
        local quiet=0 seen=0 w
        while :; do
            w=$(installer_windows)
            if [ -n "$w" ]; then
                [ $seen = 0 ] && log "$DIM" "·" "$T_WAIT_WINDOW ${W}$(head -n 1 <<< "$w")${NC}"
                seen=1; quiet=0
            else
                quiet=$((quiet + 1))                       # 5 s after it closed, 15 s if it never showed up
                { [ $seen = 1 ] && [ $quiet -ge 5 ]; } || [ $quiet -ge 15 ] && break
            fi
            sleep 1
        done
        dlog "installer windows: seen=$seen, all closed after $((SECONDS - T_RUN))s"
    }
    prun cmd /c exit >/dev/null 2>&1          # create the sandbox
    D_C="$PFX/pfx/drive_c"
    snap() { find "$D_C" -mindepth 1 -maxdepth 3 -type d -not -path "$D_C/windows*" -not -path "$D_C/users*" 2>/dev/null | sort; }
    snap > "$PFX/before.txt"
    mkdir -p "$PFX/pfx/dosdevices" && ln -sfn "$STAGE" "$PFX/pfx/dosdevices/g:"
    find "$GAMES" -mindepth 1 -maxdepth 1 -type d -printf '%f\n' 2>/dev/null | sort > "$PFX/games_before.txt"
    XWIN=0; win_list | cut -f1 > "$PFX/win_before.txt"; [ "${PIPESTATUS[0]}" = 0 ] && XWIN=1
    dlog "window watch: $([ $XWIN = 1 ] && echo on || echo off)"
    log "$G" "✔" "$T_SANDBOX"
    WSRC="Z:${SRC//\//\\}"
    T_RUN=$SECONDS
    case "$KIND" in
        gog)  prun "$SRC" /VERYSILENT /SUPPRESSMSGBOXES /NORESTART /SP- /NOICONS "/DIR=G:\\app" >/dev/null 2>&1; rc=$? ;;
        inno) log "$Y" "▲" "$T_INNO_HINT"
              prun "$SRC" /SP- /NOICONS /NORESTART "/DIR=G:\\app" >/dev/null 2>&1; rc=$? ;;
        nsis) prun "$SRC" /S "/D=G:\\app" >/dev/null 2>&1; rc=$? ;;
        msi)  prun msiexec /a "$WSRC" /qn "TARGETDIR=G:\\app" >/dev/null 2>&1; rc=$? ;;
        exe)  log "$Y" "▲" "$T_EXE_HINT"
              prun "$SRC" >/dev/null 2>&1; rc=$? ;;
    esac
    dlog "installer returned rc=$rc after $((SECONDS - T_RUN))s; proton=$PBIN"
    WS=$(wineserver_bin); dlog "wineserver=${WS:-none}"
    [ -n "$WS" ] && WINEPREFIX="$PFX/pfx" "$WS" -w 2>/dev/null
    wait_sandbox
    dlog "all sandbox processes ended after $((SECONDS - T_RUN))s; files in G:\\=$(find "$STAGE" -mindepth 1 2>/dev/null | wc -l)"
    # some installers hand over to a second process and return at once (Proton then reports e.g. 253),
    # and that process cannot always be seen from here. With a window installer the user knows best:
    # we wait until they say the installation is over, and only then look for the game.
    if [ "$XWIN" = 1 ]; then
        wait_windows                          # the installer's window is what we watch: no guessing
        wait_sandbox
    elif [ "$KIND" == inno ] || [ "$KIND" == exe ]; then     # no access to the desktop: ask the user
        log "$DIM" "·" "$T_WAIT_USER"
        kdialog --title "Cartridge Unpacker" --yes-label "$T_BTN_DONE" --no-label "$T_BTN_CANCEL" --yesno "$T_ASK_DONE" 2>/dev/null \
            || { dlog "user cancelled at the 'installation finished?' question"; fail "$T_CANCELLED"; }
        dlog "user confirmed the end of installation after $((SECONDS - T_RUN))s"
        wait_sandbox
    fi
    log "$G" "✔" "$(printf "$T_INSTALLER_DONE" "$rc")"
    rm -f "$PFX/pfx/dosdevices/g:"
    # the installer may have ignored G:\app and used its own path: take new folders from the sandbox
    if [ -z "$(find "$STAGE" -mindepth 1 -print -quit 2>/dev/null)" ]; then
        snap > "$PFX/after.txt"
        NEWD=(); while IFS= read -r d; do
            [ -z "$d" ] && continue
            parent_new=0; for x in "${NEWD[@]}"; do [[ "$d" == "$x"/* ]] && parent_new=1; done
            [ $parent_new = 0 ] && NEWD+=("$d")
        done < <(comm -13 "$PFX/before.txt" "$PFX/after.txt")
        best=""; bestsz=0
        for d in "${NEWD[@]}"; do
            sz=$(du -sb "$d" 2>/dev/null | cut -f1)
            [ "${sz:-0}" -gt "$bestsz" ] && { best="$d"; bestsz=$sz; }
        done
        if [ -n "$best" ]; then
            log "$Y" "▲" "$T_FROM_PREFIX ${W}${best#$D_C/}${NC}"
            stage 2 "$bestsz" size "$STAGE"
            cp -a "$best" "$STAGE/app" 2>>"$LOG"
            for d in "${NEWD[@]}"; do [ "$d" != "$best" ] && log "$DIM" "·" "$T_ALSO_PREFIX ${d#$D_C/}"; done
        fi
    fi
    # or the user pointed the installer straight into Games: take that new folder for tidying
    if [ -z "$(find "$STAGE" -mindepth 1 -print -quit 2>/dev/null)" ]; then
        best=""; bestsz=0
        while IFS= read -r d; do
            [ -z "$d" ] && continue
            sz=$(du -sb "$GAMES/$d" 2>/dev/null | cut -f1)
            [ "${sz:-0}" -gt "$bestsz" ] && { best="$d"; bestsz=$sz; }
        done < <(comm -13 "$PFX/games_before.txt" <(find "$GAMES" -mindepth 1 -maxdepth 1 -type d -printf '%f\n' 2>/dev/null | sort))
        if [ -n "$best" ]; then
            log "$Y" "▲" "$T_FROM_GAMES ${W}$best${NC}"
            dlog "games before: $(tr '\n' '|' < "$PFX/games_before.txt")"
            mv "$GAMES/$best" "$STAGE/app" 2>>"$LOG" || cp -a "$GAMES/$best" "$STAGE/app" 2>>"$LOG"
        fi
    fi
fi
[ -z "$(find "$STAGE" -mindepth 1 -print -quit 2>/dev/null)" ] && fail "$T_EMPTY"

# =================================================================
# STAGE 3 - TIDY
# =================================================================
stage 3
ROOT="$STAGE"
move_junk() {                                 # junk from $1 -> EXTRAS
    local j n moved=()
    while IFS= read -r -d '' j; do
        n=$(basename "$j")
        is_junk "$n" || continue
        mkdir -p "$EXTRAS"
        [ -e "$EXTRAS/$n" ] && n="$n.$$"
        mv -f "$j" "$EXTRAS/$n" 2>/dev/null && moved+=("$n")
    done < <(find "$1" -mindepth 1 -maxdepth 1 -print0 2>/dev/null)
    [ ${#moved[@]} -gt 0 ] && log "$G" "✔" "$(printf "$T_JUNK" "$NAME") ${W}$(IFS=,; echo "${moved[*]}" | sed 's/,/, /g')${NC}"
}
for _ in 1 2 3 4 5 6; do
    move_junk "$ROOT"
    mapfile -t ENT < <(find "$ROOT" -mindepth 1 -maxdepth 1 -printf '%f\n' 2>/dev/null)
    if [ ${#ENT[@]} -eq 1 ] && [ -d "$ROOT/${ENT[0]}" ] && [ -z "$(root_exes "$ROOT")" ]; then
        [ "$ROOT" != "$STAGE" ] || [ "${ENT[0]}" != app ] && log "$Y" "▲" "$T_FLAT ${W}${ENT[0]}${NC}"
        ROOT="$ROOT/${ENT[0]}"
    else
        break
    fi
done
mapfile -t EXES < <(root_exes "$ROOT")
if [ ${#EXES[@]} -eq 1 ]; then
    log "$G" "✔" "$(printf "$T_EXE_ONE" "${W}${EXES[0]}${NC}")"
elif [ ${#EXES[@]} -gt 1 ]; then
    log "$Y" "▲" "$(printf "$T_EXE_MANY" "${W}$(IFS=,; echo "${EXES[*]}" | sed 's/,/, /g')${NC}")"
else
    deep=$(find "$ROOT" -mindepth 2 -maxdepth 4 -type f -iname '*.exe' -printf '%P\n' 2>/dev/null | while read -r e; do is_helper_exe "$(basename "$e")" || echo "$e"; done | head -n 1)
    inner=$(find "$ROOT" -maxdepth 2 -type f \( -iname 'setup*.exe' -o -iname '*.msi' \) -printf '%P\n' 2>/dev/null | head -n 1)
    if [ -n "$inner" ] && [ "$KIND" == archive ]; then log "$Y" "▲" "$(printf "$T_INNER_SETUP" "${W}$inner${NC}")"
    elif [ -n "$deep" ]; then log "$Y" "▲" "$(printf "$T_EXE_DEEP" "${W}$deep${NC}")"
    else log "$Y" "▲" "$T_EXE_NONE"; fi
fi
HAVE_GAME=0
{ [ ${#EXES[@]} -gt 0 ] || [ -n "$deep" ]; } && HAVE_GAME=1
if [ "$HAVE_GAME" = 0 ]; then
    if [ "$KIND" == archive ]; then                 # keep what was unpacked, but not in Games
        mkdir -p "$EXTRAS"
        find "$ROOT" -mindepth 1 -maxdepth 1 -exec mv -f {} "$EXTRAS/" \; 2>/dev/null
        fail "$(printf "$T_NO_GAME_ARCHIVE" "$NAME")"
    fi
    fail "$(printf "$T_INSTALLER_FAIL" "${rc:-?}")"   # half-installed game: own unpack folder is removed
fi
if [ "$KIND" != archive ] && [ "${rc:-0}" != 0 ] && ! { [ "$KIND" == msi ] && [ "$rc" == 3010 ]; }; then
    log "$Y" "▲" "$(printf "$T_RC_WARN" "$rc")"
fi

# =================================================================
# STAGE 4 - FINISH
# =================================================================
stage 4
mkdir -p "$GAMES"
mv "$ROOT" "$GAMES/$NAME" 2>>"$LOG" || fail "mv → $GAMES/$NAME"
chmod -R u+rwX "$GAMES/$NAME" 2>/dev/null
DONE=1
# whatever is left in the unpack folder (beside the game) is not deleted: it goes to Downloads
if [ -d "$STAGE" ]; then
    find "$STAGE" -mindepth 1 -depth -type d -empty -exec rmdir {} + 2>/dev/null     # only empty folders
    left=$(find "$STAGE" -mindepth 1 -maxdepth 1 -printf '%f, ' 2>/dev/null); left="${left%, }"
    if [ -n "$left" ]; then
        mkdir -p "$EXTRAS"
        find "$STAGE" -mindepth 1 -maxdepth 1 -exec mv -f {} "$EXTRAS/" \; 2>/dev/null
        log "$DIM" "·" "$(printf "$T_LEFTOVER" "$NAME") $left"
    fi
    rmdir "$STAGE" 2>/dev/null
fi
sync
stage 4 100 done
log "$G" "✔" "$T_MOVED ${W}$GAMES/$NAME${NC}"
finish ok
exit 0

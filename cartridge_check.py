
import os
import subprocess
import time

# --- ПРАВКА 1: Автоопределение первой смонтированной карты памяти ---
MEDIA_DIR = "/run/media/deck/"
detected_sd = [os.path.join(MEDIA_DIR, d) for d in os.listdir(MEDIA_DIR) if os.path.ismount(os.path.join(MEDIA_DIR, d))] if os.path.exists(MEDIA_DIR) else []
SD_MOUNT = detected_sd[0] if detected_sd else "/run/media/deck/EMUDECK_SD"
# ------------------------------------------------------------------

# 2. Путь к папке, где Steam хранит конфиги пользователей
USERDATA_DIR = os.path.expanduser("~/.steam/steam/userdata")

# --- ПРАВКА 2: Поиск shortcuts.vdf для ВСЕХ аккаунтов ---
def get_shortcuts_path():
    """Ищет файлы shortcuts.vdf для всех профилей Steam на деке"""
    paths = []
    try:
        if os.path.exists(USERDATA_DIR):
            for d in os.listdir(USERDATA_DIR):
                p = os.path.join(USERDATA_DIR, d, "config/shortcuts.vdf")
                if os.path.exists(p) or os.path.exists(p + ".bak"):
                    paths.append(p)
    except:
        return None
    return paths

path = get_shortcuts_path()
# --------------------------------------------------------

last_state = os.path.ismount(SD_MOUNT)

while True:
    current_state = os.path.ismount(SD_MOUNT)
    if current_state != last_state:
        if path:
            if not current_state: # КАРТА ИЗВЛЕЧЕНА
                for p in path:
                    bak = p + ".bak"
                    if os.path.exists(p):
                        os.rename(p, bak)
                # Ваш оригинальный жесткий пинок системе
                subprocess.run(["killall", "-9", "steam"], capture_output=True)
            else: # КАРТА ВСТАВЛЕНА
                time.sleep(0.5) # Пауза 0.5 сек, чтобы система успела распознать объем карты
                for p in path:
                    bak = p + ".bak"
                    if os.path.exists(bak):
                        os.rename(bak, p)
                # Повторный пинок для подхвата игр
                subprocess.run(["killall", "-9", "steam"], capture_output=True)
        last_state = current_state
    time.sleep(0.1) # Проверка наличия карты 10 раз в секунду

                  

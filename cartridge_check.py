import os
import subprocess
import time

# 1. Путь к вашей MicroSD (проверьте в Dolphin, обычно он такой)
SD_MOUNT = "/run/media/deck/EMUDECK_SD"

# 2. Путь к папке, где Steam хранит конфиги пользователей
USERDATA_DIR = os.path.expanduser("~/.steam/steam/userdata")

def get_shortcuts_path():
    """Ищет файл shortcuts.vdf в папке вашего профиля Steam"""
    try:
        if os.path.exists(USERDATA_DIR):
            for d in os.listdir(USERDATA_DIR):
                p = os.path.join(USERDATA_DIR, d, "config/shortcuts.vdf")
                if os.path.exists(p) or os.path.exists(p + ".bak"):
                    return p
    except:
        return None
    return None

path = get_shortcuts_path()
last_state = os.path.ismount(SD_MOUNT)

while True:
    current_state = os.path.ismount(SD_MOUNT)
    if current_state != last_state:
        if path:
            bak = path + ".bak"
            if not current_state: # КАРТА ИЗВЛЕЧЕНА
                if os.path.exists(path):
                    os.rename(path, bak)
                    # Жесткая перезагрузка Steam для очистки кэша иконок
                    subprocess.run(["killall", "-9", "steam"], capture_output=True)
            else: # КАРТА ВСТАВЛЕНА
                # Пауза 0.5 сек, чтобы система успела распознать объем карты
                time.sleep(0.5)
                if os.path.exists(bak):
                    os.rename(bak, path)
                    # Перезагрузка Steam для подхвата игр
                    subprocess.run(["killall", "-9", "steam"], capture_output=True)
        last_state = current_state
    time.sleep(0.1) # Проверка наличия карты 10 раз в секунду
                  

import os
import subprocess
import time

# 1. Pfad zu Ihrer MicroSD (in Dolphin prüfen, normalerweise dieser)
SD_MOUNT = "/run/media/deck/EMUDECK_SD"

# 2. Pfad zum Steam-Userdata-Verzeichnis
USERDATA_DIR = os.path.expanduser("~/.steam/steam/userdata")

def get_shortcuts_path():
    """Sucht die Datei shortcuts.vdf in Ihrem Steam-Profilordner"""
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
            if not current_state: # KARTE ENTFERNT
                if os.path.exists(path):
                    os.rename(path, bak)
                    # Steam-Neustart erzwingen, um Icon-Cache zu leeren
                    subprocess.run(["killall", "-9", "steam"], capture_output=True)
            else: # KARTE EINGESETZT
                # 0,5 Sek. Pause, damit das System die Karte erkennen kann
                time.sleep(0.5)
                if os.path.exists(bak):
                    os.rename(bak, path)
                    # Steam neu starten, um Spiele zu laden
                    subprocess.run(["killall", "-9", "steam"], capture_output=True)
        last_state = current_state
    time.sleep(0.1) # Prüft 10 Mal pro Sekunde auf Karte

import os
import subprocess
import time

# --- ANPASSUNG 1: Automatische Erkennung der ersten gemounteten Speicherkarte ---
MEDIA_DIR = "/run/media/deck/"
detected_sd = [os.path.join(MEDIA_DIR, d) for d in os.listdir(MEDIA_DIR) if os.path.ismount(os.path.join(MEDIA_DIR, d))] if os.path.exists(MEDIA_DIR) else []
SD_MOUNT = detected_sd[0] if detected_sd else "/run/media/deck/EMUDECK_SD"
# ------------------------------------------------------------------

# 2. Pfad zum Ordner, in dem Steam Benutzerkonfigurationen speichert
USERDATA_DIR = os.path.expanduser("~/.steam/steam/userdata")

# --- ANPASSUNG 2: Suche nach shortcuts.vdf für ALLE Accounts ---
def get_shortcuts_path():
    """Sucht nach shortcuts.vdf-Dateien für alle Steam-Profile auf dem Deck"""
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
            if not current_state: # KARTE ENTFERNT
                for p in path:
                    bak = p + ".bak"
                    if os.path.exists(p):
                        os.rename(p, bak)
                # Ihr ursprünglicher harter System-Neustart (Kick)
                subprocess.run(["killall", "-9", "steam"], capture_output=True)
            else: # KARTE EINGESTECKT
                time.sleep(0.5) # 0.5 Sek. Pause, damit das System die Kartengröße erkennen kann
                for p in path:
                    bak = p + ".bak"
                    if os.path.exists(bak):
                        os.rename(bak, p)
                # Erneuter Kick zum Laden der Spiele
                subprocess.run(["killall", "-9", "steam"], capture_output=True)
        last_state = current_state
    time.sleep(0.1) # Überprüfung der Karte 10 Mal pro Sekunde

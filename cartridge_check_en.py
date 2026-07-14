import os
import subprocess
import time

# --- FIX 1: Automatic detection of the first mounted memory card ---
MEDIA_DIR = "/run/media/deck/"
detected_sd = [os.path.join(MEDIA_DIR, d) for d in os.listdir(MEDIA_DIR) if os.path.ismount(os.path.join(MEDIA_DIR, d))] if os.path.exists(MEDIA_DIR) else []
SD_MOUNT = detected_sd[0] if detected_sd else "/run/media/deck/EMUDECK_SD"
# ------------------------------------------------------------------

# 2. Path to the folder where Steam stores user configs
USERDATA_DIR = os.path.expanduser("~/.steam/steam/userdata")

# --- FIX 2: Search shortcuts.vdf for ALL accounts ---
def get_shortcuts_path():
    """Searches for shortcuts.vdf files for all Steam profiles on the deck"""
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
            if not current_state: # CARD REMOVED
                for p in path:
                    bak = p + ".bak"
                    if os.path.exists(p):
                        os.rename(p, bak)
                # Your original hard kick to the system
                subprocess.run(["killall", "-9", "steam"], capture_output=True)
            else: # CARD INSERTED
                time.sleep(0.5) # 0.5 sec pause so the system can recognize the card size
                for p in path:
                    bak = p + ".bak"
                    if os.path.exists(bak):
                        os.rename(bak, p)
                # Repeated kick to pick up games
                subprocess.run(["killall", "-9", "steam"], capture_output=True)
        last_state = current_state
    time.sleep(0.1) # Check card presence 10 times per second

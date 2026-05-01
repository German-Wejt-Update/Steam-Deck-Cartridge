import os
import subprocess
import time

# 1. Path to your MicroSD (Check in Dolphin, usually like this)
SD_MOUNT = "/run/media/deck/EMUDECK_SD"

# 2. Path to Steam userdata directory
USERDATA_DIR = os.path.expanduser("~/.steam/steam/userdata")

def get_shortcuts_path():
    """Searches for the shortcuts.vdf file in your Steam profile folder"""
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
            if not current_state: # CARD REMOVED
                if os.path.exists(path):
                    os.rename(path, bak)
                    # Force Steam restart to clear icon cache
                    subprocess.run(["killall", "-9", "steam"], capture_output=True)
            else: # CARD INSERTED
                # 0.5s pause to let the system recognize the card capacity
                time.sleep(0.5)
                if os.path.exists(bak):
                    os.rename(bak, path)
                    # Restart Steam to pick up the games
                    subprocess.run(["killall", "-9", "steam"], capture_output=True)
        last_state = current_state
    time.sleep(0.1) # Check for card presence 10 times per second

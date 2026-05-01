# Steam Deck MicroSD "Cartridge" Script

A Python script that hides non-Steam shortcuts when the MicroSD card is removed and restores them when it's re-inserted.

## 🔗 Project Home
Full guide and discussion on Reddit: [Link to your Reddit post]

## 🛠 Installation

1. Save `cartridge_check.py` to `/home/deck/Documents/`.
2. Ensure `SD_MOUNT` in the script matches your SD card name.
3. Create service: `nano ~/.config/systemd/user/cartridge.service`
4. Paste service config (see Reddit post).
5. Run:
   
   ```bash
   systemctl --user daemon-reload
   systemctl --user enable cartridge.service
   systemctl --user start cartridge.service

   ```

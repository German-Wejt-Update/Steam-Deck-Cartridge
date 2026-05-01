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

---
## 🇷🇺 Русская версия (Russian Version)

Этот скрипт решает проблему «игр-призраков» для эмуляторов при извлечении MicroSD карты на Steam Deck.

### 🛠 Как это работает:
1. **При извлечении:** Скрипт переименовывает файл `shortcuts.vdf` в `.bak`. Steam перестает видеть сторонние игры, и библиотека остается чистой.
2. **При вставке:** Скрипт возвращает файлу исходное имя, и игры снова появляются в меню.
3. **Безопасность:** Мы не удаляем файлы и не правим реестр, это простая автоматизация переименования.

### 🚀 Инструкция:
1. Сохраните файл `cartridge_check.py` в папку `/home/deck/Documents/`.
2. Убедитесь, что путь `SD_MOUNT` в коде совпадает с именем вашей флешки в Dolphin.
3. Создайте файл автозапуска: `nano ~/.config/systemd/user/cartridge.service`
4. Вставьте конфиг сервиса (см. описание выше или пост на Reddit).
5. Активируйте командами:
   ```bash
   systemctl --user daemon-reload
   systemctl --user enable cartridge.service
   systemctl --user start cartridge.service

   ```

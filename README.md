# Steam Deck MicroSD "Cartridge" Script

A Python script that hides non-Steam shortcuts when the MicroSD card is removed and restores them when it's re-inserted.

## 🔗 Project Home
Full guide and odiscussion on Reddit: [(https://www.reddit.com/r/SteamDeck/s/qici4fEK6W)]

🔗 Link to the YouTube video demonstrating how the script works [https://youtu.be/QmiJuS-9fUQ?is=EMI7-nsYyyKiGOqY]


## 🛠 Installation

1. Save `cartridge_check.py` to `/home/deck/Documents/`.
2. Ensure `SD_MOUNT` in the script matches your SD card name.
3. Create service: `nano ~/.config/systemd/user/cartridge.service`
4. Paste the service config (see the description above or the Reddit post: [https://www.reddit.com/r/SteamDeck/s/pUdQA3EGnk])
5. Run:
   
   ```bash
   systemctl --user daemon-reload
   systemctl --user enable cartridge.service
   systemctl --user start cartridge.service

   ```

---
## 🇷🇺 Русская версия (Russian Version)

Этот скрипт решает проблему «игр-призраков» для эмуляторов при извлечении MicroSD карты на Steam Deck.

🔗 Ссылка на гайд и дискусию на Reddit [https://www.reddit.com/r/SteamDeck/s/g2TiJ3f6Uz]

🔗 Ссылка на видео с демонстрацией работы даного скрипта [https://youtu.be/QmiJuS-9fUQ?is=fYrW_GHFs_qsnqLA]

### 🛠 Как это работает:
1. **При извлечении:** Скрипт переименовывает файл `shortcuts.vdf` в `.bak`. Steam перестает видеть сторонние игры, и библиотека остается чистой.
2. **При вставке:** Скрипт возвращает файлу исходное имя, и игры снова появляются в меню.
3. **Безопасность:** Мы не удаляем файлы и не правим реестр, это простая автоматизация переименования.

### 🚀 Инструкция:
1. Сохраните файл `cartridge_check.py` в папку `/home/deck/Documents/`.
2. Убедитесь, что путь `SD_MOUNT` в коде совпадает с именем вашей флешки в Dolphin.
3. Создайте файл автозапуска: `nano ~/.config/systemd/user/cartridge.service`
4. Вставьте конфиг сервиса (см. описание выше или пост на Reddit [https://www.reddit.com/r/SteamDeck/s/pUdQA3EGnk])
5. Активируйте командами:
   ```bash
   systemctl --user daemon-reload
   systemctl --user enable cartridge.service
   systemctl --user start cartridge.service

   ```

---
## 🇩🇪 Deutsche Version (German Version)

Dieses Skript löst das Problem der "Geisterspiele" für Emulatoren beim Entfernen der MicroSD-Karte auf dem Steam Deck.

🔗 Link zum vollständigen Guide und der Diskussion auf Reddit [https://www.reddit.com/r/SteamDeck/s/HEVe8SDjD5]

🔗 Link zum YouTube-Video, das die Funktionsweise des Skripts zeigt [https://youtu.be/QmiJuS-9fUQ?is=U8DomWr60-MhRMRD]

### 🛠 Wie es funktioniert:
1. **Beim Auswerfen:** Das Skript benennt die Datei `shortcuts.vdf` in `.bak` um. Steam erkennt die Drittanbieter-Spiele nicht mehr, und die Bibliothek bleibt sauber.
2. **Beim Einsetzen:** Das Skript stellt den ursprünglichen Dateinamen wieder her, und die Spiele erscheinen wieder im Menü.
3. **Sicherheit:** Es werden keine Dateien gelöscht und keine Registry-Einträge geändert. Es ist eine einfache Automatisierung der Dateiumbenennung.

### 🚀 Installationsanleitung:
1. Speichern Sie die Datei `cartridge_check.py` im Ordner `/home/deck/Documents/`.
2. Stellen Sie sicher, dass der Pfad `SD_MOUNT` im Code mit dem Namen Ihrer MicroSD-Karte in Dolphin übereinstimmt.
3. Erstellen Sie die Autostart-Datei: `nano ~/.config/systemd/user/cartridge.service`
4. Fügen Sie die Service-Konfiguration ein (siehe Beschreibung oben oder Reddit-Post [https://www.reddit.com/r/SteamDeck/s/pUdQA3EGnk]).
5. Aktivieren Sie das Skript mit diesen Befehlen:
   ```bash
   systemctl --user daemon-reload
   systemctl --user enable cartridge.service
   systemctl --user start cartridge.service
   ```
 

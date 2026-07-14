# Steam Deck MicroSD "Cartridge" Script

A Python script that hides non-Steam shortcuts when the MicroSD card is removed and restores them when it's re-inserted.

## 🔗 Project Home
Full guide and odiscussion on Reddit: [(https://www.reddit.com/r/SteamDeck/s/qici4fEK6W)]

🔗 Link to the YouTube video demonstrating how the script works [https://youtu.be/QmiJuS-9fUQ?is=EMI7-nsYyyKiGOqY]

## ⚙️ How it works:

1. **On Removal:** The script renames the `shortcuts.vdf` file to `.bak`. Steam stops seeing non-Steam games, keeping your library perfectly clean.
2. **On Insertion:** The script restores the file back to its original name, and the games reappear in the menu.
3. **Safety:** We do not delete files or modify the system registry. This is just a safe, automated file renaming process.
4. **Additional Information (SteamOS Specifics):** The script does not automatically transfer or copy non-Steam game shortcuts between accounts, which is the intended system behavior. According to Valve's design, the `shortcuts.vdf` database is isolated for each profile. The script carefully handles the existing files of each user separately, preventing data corruption and clutter in Gaming Mode.
5. **Multi-account Support & Auto-detection:** The script runs in the background and automatically detects any mounted user memory card on the fly, regardless of its volume label. Immediately after detection, it applies changes to all Steam accounts registered on the console, eliminating the need to configure each profile manually

## 🛠 Installation

1. Save `cartridge_check.py` to `/home/deck/Documents/`.
2. Create service: `nano ~/.config/systemd/user/cartridge.service`
3. Paste the service config (see the description above or the Reddit post: [https://www.reddit.com/r/SteamDeck/s/pUdQA3EGnk])
4. Run:
   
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
4. Дополнительные сведения (Специфика SteamOS): Скрипт не переносит и не копирует ярлыки сторонних игр между аккаунтами автоматически, и это является штатным поведением системы. По логике Valve, база данных shortcuts.vdf изолирована для каждого профиля. Скрипт бережно работает с существующими файлами каждого пользователя отдельно, предотвращая их повреждение и путаницу в игровом режиме.
5. Мультиаккаунт и автоопределение: Скрипт в фоновом режиме на лету распознаёт подключение любой карты памяти пользователя, независимо от её названия. Сразу после этого он автоматически применяет изменения для всех зарегистрированных на консоли учётных записей Steam, избавляя от необходимости настраивать каждый профиль вручную.

### 🚀 Инструкция:
1. Сохраните файл `cartridge_check.py` в папку `/home/deck/Documents/`.
2. Создайте файл автозапуска: `nano ~/.config/systemd/user/cartridge.service`
3. Вставьте конфиг сервиса (см. описание выше или пост на Reddit [https://www.reddit.com/r/SteamDeck/s/pUdQA3EGnk])
4. Активируйте командами:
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
4. Zusätzliche Informationen (SteamOS-Spezifikationen): Das Skript überträgt oder kopiert Non-Steam-Spielverknüpfungen nicht automatisch zwischen den Konten, was das beabsichtigte Systemverhalten ist. Nach dem Design von Valve ist die shortcuts.vdf-Datenbank für jedes Profil isoliert. Das Skript verarbeitet die vorhandenen Dateien jedes Benutzers separat, um Datenbeschädigungen und Unordnung im Gaming-Modus zu vermeiden.
5. Multi-Account-Unterstützung & Auto-Erkennung: Das Skript läuft im Hintergrund und erkennt jede gemountete Speicherkarte des Benutzers automatisch im laufenden Betrieb, unabhängig von deren Namen. Sofort nach der Erkennung wendet es die Änderungen auf alle auf der Konsole registrierten Steam-Konten an, sodass eine manuelle Konfiguration der einzelnen Profile überflüssig wird.

### 🚀 Installationsanleitung:
1. Speichern Sie die Datei `cartridge_check.py` im Ordner `/home/deck/Documents/`.
2. Erstellen Sie die Autostart-Datei: `nano ~/.config/systemd/user/cartridge.service`
3. Fügen Sie die Service-Konfiguration ein (siehe Beschreibung oben oder Reddit-Post [https://www.reddit.com/r/SteamDeck/s/pUdQA3EGnk]).
4. Aktivieren Sie das Skript mit diesen Befehlen:
   ```bash
   systemctl --user daemon-reload
   systemctl --user enable cartridge.service
   systemctl --user start cartridge.service
   ```
 

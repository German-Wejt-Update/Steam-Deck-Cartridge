<p align="center">
  <img src="docs/media/banner.png" alt="Cartridge — SD cards and USB drives as game cartridges for Steam Deck" width="100%">
</p>

<p align="center">
  <a href="https://github.com/German-Wejt-Update/Steam-Deck-Cartridge-Script/releases/latest"><img src="https://img.shields.io/github/v/release/German-Wejt-Update/Steam-Deck-Cartridge-Script?style=for-the-badge&color=ffb028&label=release" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/Decky%20Loader-plugin-8b5cf6?style=for-the-badge" alt="Decky Loader plugin">
  <img src="https://img.shields.io/badge/Steam%20Deck-SteamOS-1a9fff?style=for-the-badge&logo=steamdeck&logoColor=white" alt="Steam Deck">
  <img src="https://img.shields.io/badge/license-GPL--3.0-blue?style=for-the-badge" alt="GPL-3.0">
</p>

<p align="center">
  <a href="#english">English</a> · <a href="#russian">Русский</a> · <a href="#german">Deutsch</a>
</p>

---

<a id="english"></a>

## English

https://github.com/user-attachments/assets/c656b4c0-00d4-48b0-a347-bdc46e42e313

**Cartridge** is a Decky Loader plugin that turns microSD cards and USB drives into real game cartridges for non-Steam games. Insert a card — its games appear in your library. Pull it out — they're gone. Right in Game Mode, with no extra steps.

### What it does
- **Hot-swap:** pull the card out and its games hide; put it back and they return. No "eject" button — just take the card out.
- **SD cards and USB drives:** flash drives and SSDs work exactly like an SD card. Each new drive is approved once, so your own files on it stay safe.
- **Any non-Steam games:** emulator ROMs in the EmuDeck layout and PC game ports. No Steam ROM Manager needed — the plugin finds the games and launches them itself.
- **New games:** insert a card with new games and the plugin offers to add them. You pick which ones.
- **Make cartridge:** write the game list and covers onto a card, and it brings its games — with covers — to another Steam Deck.
- **Covers:** missing covers come from the card or from SteamGridDB. Covers you set yourself are never replaced.
- **13 languages** and full gamepad control.
- **Safe for SteamOS updates:** no root, doesn't touch the system core, never deletes, moves or renames your files.

### 👪 Family mode
One Deck, several Steam accounts? Turn on **Family mode**, and games from cards and drives show up for **every account on the Deck** — add them once, and the kids' account, yours and your partner's all see them while the card is in. When it's off (the default), each account adds games for itself.

### 👁 Observe mode — a safe preview, not surveillance
"Observe" means the plugin **observes your library, not you.** It's a dry run: Cartridge shows what it *would* do ("would hide 3, would show 29") **and changes nothing in Steam.** It's **on right after installation**, so you can check everything first. When you're happy, switch it off in the settings — from then on the plugin works for real.

> [!NOTE]
> **Cartridge collects nothing and sends nothing about you** — no analytics, no telemetry, no accounts. It goes online only to fetch covers from SteamGridDB, and only if you switch that on with your own key. The log stays on your Deck unless you save it yourself.

### Installation
1. Install [Decky Loader](https://decky.xyz) if you don't have it yet.
2. Download **`Cartridge.zip`** from the [latest release](https://github.com/German-Wejt-Update/Steam-Deck-Cartridge-Script/releases/latest) onto the Deck (for example, in Desktop Mode — it lands in Downloads). Don't unpack it.
3. In Game Mode open **…** → Decky (plug icon) → ⚙ settings → **General** → **Other** → turn on **Developer mode**.
4. Go to **Developer** → **Install Plugin from ZIP file** → **Browse** → pick `Downloads/Cartridge.zip` → install.
5. Open **Cartridge** in the Decky menu. **Observe mode is on** — look around, then switch it off in the settings.

No browser on the Deck? In step 4 use **Install Plugin From URL** instead and enter `https://github.com/German-Wejt-Update/Steam-Deck-Cartridge-Script/releases/latest/download/Cartridge.zip`.

To update, install the new `Cartridge.zip` the same way. Your settings and games stay.

### 📁 Where to put the games
Cartridge looks for games in the **same folders as EmuDeck**: `Emulation/roms/<system>/` in the root of the card or drive. An SD card prepared by EmuDeck already has them.

```text
<card or drive>/
└── Emulation/
    └── roms/
        ├── psx/      Game (USA).chd       Big Game.m3u + disc files
        ├── ps2/      Game (Europe).iso
        ├── psp/      Game.cso
        ├── ps3/      Game/PS3_GAME/USRDIR/EBOOT.BIN
        ├── switch/   Game.nsp
        ├── gba/      Game.gba
        └── …
```

- **System folders** (EmuDeck names): `psx` (or `ps1`), `ps2`, `psp`, `ps3`, `switch`, `gc`, `wii`, `wiiu`, `3ds` / `n3ds`, `nds`, `gba`, `gb`, `gbc`, `snes`, `nes`, `n64`, `genesis` / `megadrive`, `mastersystem`, `gamegear`, `dreamcast`, `xbox`. Other folders are skipped.
- A game can sit in its own subfolder (up to two levels deep). `Game.cue` + `Game.bin` is one game; for several discs use an `.m3u`. PS3 games are folders with `PS3_GAME/USRDIR/EBOOT.BIN`.
- The game name comes from the file name; tags like `(USA)` or `[v1.2]` are dropped. Folders such as `media`, `bios`, `saves` and Switch updates/DLC are ignored.
- **Emulators and BIOS stay on the Deck** (for example, installed with EmuDeck) — only the games go on the card.
- **PC ports:** add the game's launcher from the card to Steam as a non-Steam game ("Add a Non-Steam Game" in Desktop Mode). Cartridge then hides and shows it together with the card.

**Adding games to a USB drive:**
1. Format the drive in Steam (**Settings → Storage**). SteamOS formats it as ext4 — Windows can't open it, so copy the games on the Deck itself.
2. In Desktop Mode, open the drive in the Dolphin file manager, create `Emulation/roms/<system>` and copy the games there.
3. Back in Game Mode, insert the drive: approve it once (**USE AS CARTRIDGE**), then choose the games in **Cartridge found**. If the drive is already in, the plugin notices new files by itself — or press **Check now**.

### 📖 How to use — every screen explained
<p align="center"><a href="docs/GUIDE.md"><img src="docs/media/guide/01_panel.png" alt="Cartridge panel" width="80%"></a></p>

**[→ Full illustrated guide](docs/GUIDE.md)**: the panel, a new USB drive, "Cartridge found", choosing an emulator, the SteamGridDB key, reporting a bug.

### Good to know
> [!TIP]
> **You don't need to wait between pulling a card out and putting one in** — SteamOS releases a card in about 0.05 seconds. Measured on a real Steam Deck: after you pull a card, its games disappear in about 1.5 seconds.
> **After inserting, give it a moment.** If the card was pulled out while the Deck was on, SteamOS first checks and repairs the card's file system on the next insertion, and only then makes it available. On a 1.5 TB card this took 11–15 seconds, on a small 2 GB card under 1 second. This is SteamOS itself, not the plugin: Cartridge shows the games 1–2 seconds after the system has made the card available.
> If a card isn't detected at all, take it out and push it in again until it clicks.

> [!CAUTION]
> **Never pull out the SD card or an external drive while a game from it is running.** The game and the emulator read their files and write your saves to that drive right now. Pulling it out will crash the game, and the save or even the card's file system can be damaged. This is how every storage device works (the same goes for any PC or console), not a limit of Cartridge. Close the game first, then swap the card — in Game Mode, without any extra steps.

> [!IMPORTANT]
> Drives must be ones SteamOS mounts by itself — format them in Steam (**Settings → Storage**). Cartridge never mounts, formats or repairs drives. It works only with games you own; it doesn't download games or ROMs.

---

<a id="russian"></a>

## Русский

https://github.com/user-attachments/assets/c4ad2f6b-9c74-46a3-b4cf-0d88c115de17

**Cartridge** — плагин для Decky Loader, который превращает microSD-карты и USB-накопители в настоящие игровые картриджи для сторонних (non-Steam) игр. Вставил карту — её игры появились в библиотеке. Вынул — исчезли. Прямо в игровом режиме, без лишних шагов.

### Что умеет
- **Горячая замена:** вынимаете карту — её игры скрываются; вставляете — возвращаются. Никаких кнопок «извлечь», просто достаёте карту.
- **SD-карты и USB-накопители:** флешки и SSD работают точно так же, как SD-карта. Каждый новый накопитель разрешается один раз, поэтому ваши файлы на нём в безопасности.
- **Любые сторонние игры:** ROM-ы эмуляторов в структуре EmuDeck и порты игр для ПК. Steam ROM Manager не нужен — плагин сам находит игры и запускает их.
- **Новые игры:** вставили карту с новыми играми — плагин предложит их добавить. Какие именно — выбираете вы.
- **Сделать картридж:** записывает на карту список игр и обложки, и карта приносит свои игры вместе с обложками на другой Steam Deck.
- **Обложки:** недостающие берутся с карты или со SteamGridDB. Обложки, которые вы поставили сами, никогда не заменяются.
- **13 языков** и полное управление с геймпада.
- **Не боится обновлений SteamOS:** без root, не трогает ядро системы, никогда не удаляет, не перемещает и не переименовывает ваши файлы.

### 👪 Семейный режим
Один Дек, несколько аккаунтов Steam? Включите **семейный режим** — и игры с карт и накопителей появятся **у всех аккаунтов на Деке**: добавили один раз, и аккаунт детей, ваш и второй половинки видят их, пока карта вставлена. Когда он выключен (по умолчанию), каждый аккаунт добавляет игры сам.

### 👁 «Наблюдение» — безопасный пробный режим, а не слежка
«Наблюдение» значит, что плагин **наблюдает за вашей библиотекой, а не за вами.** Это пробный прогон: Cartridge показывает, что *сделал бы* («скрыл бы 3, показал бы 29»), **и ничего не меняет в Steam.** Оно **включено сразу после установки**, чтобы вы сначала всё проверили. Когда всё устраивает — выключите его в настройках, и плагин заработает по-настоящему.

> [!NOTE]
> **Cartridge ничего о вас не собирает и никуда не отправляет** — ни аналитики, ни телеметрии, ни регистрации. В интернет он выходит только за обложками на SteamGridDB, и только если вы сами это включили и ввели свой ключ. Журнал остаётся на вашем Деке, пока вы сами его не сохраните.

### Установка
1. Установите [Decky Loader](https://decky.xyz), если его ещё нет.
2. Скачайте **`Cartridge.zip`** из [последнего релиза](https://github.com/German-Wejt-Update/Steam-Deck-Cartridge-Script/releases/latest) на Дек (например, в режиме рабочего стола — файл попадёт в «Загрузки»). Распаковывать не нужно.
3. В игровом режиме: **…** → Decky (значок вилки) → ⚙ настройки → **General** → **Other** → включите **Developer mode**.
4. **Developer** → **Install Plugin from ZIP file** → **Browse** → выберите `Downloads/Cartridge.zip` → установите.
5. Откройте **Cartridge** в меню Decky. **«Наблюдение» включено** — осмотритесь и выключите его в настройках.

Без браузера: в шаге 4 выберите **Install Plugin From URL** и введите `https://github.com/German-Wejt-Update/Steam-Deck-Cartridge-Script/releases/latest/download/Cartridge.zip`.

Обновление — так же, новым `Cartridge.zip`. Настройки и игры сохраняются.

### 📁 Куда класть игры
Cartridge ищет игры **в тех же папках, что и EmuDeck**: `Emulation/roms/<система>/` в корне карты или накопителя. На SD-карте, подготовленной EmuDeck, они уже есть.

```text
<карта или накопитель>/
└── Emulation/
    └── roms/
        ├── psx/      Game (USA).chd       Big Game.m3u + disc files
        ├── ps2/      Game (Europe).iso
        ├── psp/      Game.cso
        ├── ps3/      Game/PS3_GAME/USRDIR/EBOOT.BIN
        ├── switch/   Game.nsp
        ├── gba/      Game.gba
        └── …
```

- **Папки систем** (имена EmuDeck): `psx` (или `ps1`), `ps2`, `psp`, `ps3`, `switch`, `gc`, `wii`, `wiiu`, `3ds` / `n3ds`, `nds`, `gba`, `gb`, `gbc`, `snes`, `nes`, `n64`, `genesis` / `megadrive`, `mastersystem`, `gamegear`, `dreamcast`, `xbox`. Другие папки пропускаются.
- Игра может лежать в своей подпапке (до двух уровней вглубь). `Игра.cue` + `Игра.bin` — одна игра; для нескольких дисков используйте `.m3u`. Игры PS3 — это папки с `PS3_GAME/USRDIR/EBOOT.BIN`.
- Название берётся из имени файла; метки вида `(USA)` или `[v1.2]` убираются. Папки `media`, `bios`, `saves` и обновления/DLC для Switch пропускаются.
- **Эмуляторы и BIOS остаются на Деке** (например, установленные через EmuDeck) — на карту кладутся только игры.
- **Порты игр для ПК:** добавьте запускающий файл игры с карты в Steam как стороннюю игру («Добавить стороннюю игру» в режиме рабочего стола). Дальше Cartridge скрывает и показывает её вместе с картой.

**Как добавить игры на USB-накопитель:**
1. Отформатируйте накопитель в Steam (**Настройки → Хранилище**). SteamOS делает его ext4 — Windows такой не открывает, поэтому копируйте игры на самом Деке.
2. В режиме рабочего стола откройте накопитель в файловом менеджере Dolphin, создайте `Emulation/roms/<система>` и скопируйте туда игры.
3. Вернитесь в игровой режим и вставьте накопитель: один раз разрешите его (**ИСПОЛЬЗОВАТЬ КАК КАРТРИДЖ**), затем выберите игры в окне **«Найден картридж»**. Если накопитель уже вставлен, плагин сам заметит новые файлы — или нажмите **«Сверить сейчас»**.

### 📖 Как пользоваться — разбор каждого экрана
<p align="center"><a href="docs/GUIDE_RU.md"><img src="docs/media/guide/01_panel.png" alt="Панель Cartridge" width="80%"></a></p>

**[→ Подробная инструкция со скриншотами](docs/GUIDE_RU.md)**: панель, новый USB-накопитель, «Найден картридж», выбор эмулятора, ключ SteamGridDB, сообщение об ошибке.

### Полезно знать
> [!TIP]
> **Между извлечением и вставкой карты ждать не нужно** — SteamOS отпускает карту примерно за 0,05 секунды. Замерено на настоящем Steam Deck: после извлечения игры с карты скрываются примерно за 1,5 секунды.
> **После вставки дайте системе немного времени.** Если карту вынули при включённом Деке, при следующей вставке SteamOS сначала проверяет и восстанавливает файловую систему карты и только потом подключает её. На карте 1,5 ТБ это заняло 11–15 секунд, на маленькой карте 2 ГБ — меньше секунды. Это работа самой SteamOS, а не плагина: Cartridge показывает игры через 1–2 секунды после того, как система подключила карту.
> Если карта вообще не определилась — выньте её и вставьте снова до щелчка.

> [!CAUTION]
> **Никогда не вынимайте SD-карту или внешний накопитель, пока с него запущена игра.** Игра и эмулятор прямо сейчас читают с этого накопителя свои файлы и пишут на него ваши сохранения. Если его выдернуть, игра вылетит, а сохранение или даже файловая система карты могут повредиться. Так устроен любой накопитель — то же самое будет на любом ПК или консоли, — это не ограничение Cartridge. Сначала закройте игру, потом меняйте карту — прямо в игровом режиме, без лишних шагов.

> [!IMPORTANT]
> Накопитель должен быть таким, который SteamOS подключает сама, — отформатируйте его в Steam (**Настройки → Хранилище**). Cartridge никогда не монтирует, не форматирует и не чинит накопители. Он работает только с вашими играми и ничего не скачивает — ни игр, ни ROM.

---

<a id="german"></a>

## Deutsch

https://github.com/user-attachments/assets/c656b4c0-00d4-48b0-a347-bdc46e42e313

**Cartridge** ist ein Decky-Loader-Plugin, das microSD-Karten und USB-Laufwerke zu echten Spielmodulen für Nicht-Steam-Spiele macht. Karte rein — ihre Spiele erscheinen in der Bibliothek. Karte raus — sie verschwinden. Direkt im Spielmodus, ohne zusätzliche Schritte.

### Funktionen
- **Hot-Swap:** Karte herausziehen — ihre Spiele werden ausgeblendet; wieder einstecken — sie kehren zurück. Keine „Auswerfen“-Taste, einfach die Karte herausnehmen.
- **SD-Karten und USB-Laufwerke:** USB-Sticks und SSDs funktionieren genau wie eine SD-Karte. Jedes neue Laufwerk wird einmal freigegeben, deine eigenen Dateien darauf bleiben sicher.
- **Alle Nicht-Steam-Spiele:** Emulator-ROMs im EmuDeck-Aufbau und PC-Spiele-Ports. Kein Steam ROM Manager nötig — das Plugin findet und startet die Spiele selbst.
- **Neue Spiele:** Steckst du eine Karte mit neuen Spielen ein, bietet das Plugin an, sie hinzuzufügen. Welche, entscheidest du.
- **Cartridge erstellen:** Spieleliste und Cover auf die Karte schreiben — und sie bringt ihre Spiele samt Covern auf ein anderes Steam Deck.
- **Cover:** fehlende kommen von der Karte oder von SteamGridDB. Selbst gesetzte Cover werden nie ersetzt.
- **13 Sprachen** und volle Gamepad-Steuerung.
- **Sicher bei SteamOS-Updates:** ohne root, greift nicht in den Systemkern ein, löscht, verschiebt oder benennt deine Dateien nie um.

### 👪 Familienmodus
Ein Deck, mehrere Steam-Konten? Schalte den **Familienmodus** ein, und Spiele von Karten und Laufwerken erscheinen bei **allen Konten auf dem Deck** — einmal hinzufügen, und das Konto der Kinder, deines und das deines Partners sehen sie, solange die Karte steckt. Ist er aus (Standard), fügt jedes Konto Spiele selbst hinzu.

### 👁 Beobachtungsmodus — sichere Vorschau, keine Überwachung
„Beobachten“ heißt: Das Plugin **beobachtet deine Bibliothek, nicht dich.** Es ist ein Probelauf: Cartridge zeigt, was es *tun würde* („würde 3 ausblenden, 29 anzeigen“), **und ändert nichts in Steam.** Er ist **direkt nach der Installation an**, damit du zuerst alles prüfen kannst. Wenn alles passt, schalte ihn in den Einstellungen aus — ab dann arbeitet das Plugin wirklich.

> [!NOTE]
> **Cartridge sammelt nichts über dich und sendet nichts** — keine Analyse, keine Telemetrie, kein Konto. Online geht es nur für Cover von SteamGridDB, und nur, wenn du das mit deinem eigenen Schlüssel einschaltest. Das Protokoll bleibt auf deinem Deck, solange du es nicht selbst speicherst.

### Installation
1. Installiere [Decky Loader](https://decky.xyz), falls noch nicht vorhanden.
2. Lade **`Cartridge.zip`** aus dem [neuesten Release](https://github.com/German-Wejt-Update/Steam-Deck-Cartridge-Script/releases/latest) auf das Deck (z. B. im Desktop-Modus — die Datei landet in Downloads). Nicht entpacken.
3. Im Spielmodus: **…** → Decky (Stecker-Symbol) → ⚙ Einstellungen → **General** → **Other** → **Developer mode** einschalten.
4. **Developer** → **Install Plugin from ZIP file** → **Browse** → `Downloads/Cartridge.zip` wählen → installieren.
5. **Cartridge** im Decky-Menü öffnen. **Der Beobachtungsmodus ist an** — sieh dich um und schalte ihn dann in den Einstellungen aus.

Ohne Browser: In Schritt 4 stattdessen **Install Plugin From URL** wählen und `https://github.com/German-Wejt-Update/Steam-Deck-Cartridge-Script/releases/latest/download/Cartridge.zip` eingeben.

Aktualisieren genauso mit der neuen `Cartridge.zip`. Einstellungen und Spiele bleiben erhalten.

### 📁 Wohin mit den Spielen
Cartridge sucht Spiele **in denselben Ordnern wie EmuDeck**: `Emulation/roms/<System>/` im Hauptverzeichnis der Karte oder des Laufwerks. Eine von EmuDeck vorbereitete SD-Karte hat sie bereits.

```text
<Karte oder Laufwerk>/
└── Emulation/
    └── roms/
        ├── psx/      Game (USA).chd       Big Game.m3u + disc files
        ├── ps2/      Game (Europe).iso
        ├── psp/      Game.cso
        ├── ps3/      Game/PS3_GAME/USRDIR/EBOOT.BIN
        ├── switch/   Game.nsp
        ├── gba/      Game.gba
        └── …
```

- **System-Ordner** (EmuDeck-Namen): `psx` (oder `ps1`), `ps2`, `psp`, `ps3`, `switch`, `gc`, `wii`, `wiiu`, `3ds` / `n3ds`, `nds`, `gba`, `gb`, `gbc`, `snes`, `nes`, `n64`, `genesis` / `megadrive`, `mastersystem`, `gamegear`, `dreamcast`, `xbox`. Andere Ordner werden übersprungen.
- Ein Spiel darf in einem eigenen Unterordner liegen (bis zu zwei Ebenen tief). `Spiel.cue` + `Spiel.bin` ist ein Spiel; für mehrere Discs eine `.m3u` verwenden. PS3-Spiele sind Ordner mit `PS3_GAME/USRDIR/EBOOT.BIN`.
- Der Spielname kommt aus dem Dateinamen; Kennungen wie `(USA)` oder `[v1.2]` fallen weg. Ordner wie `media`, `bios`, `saves` und Switch-Updates/DLC werden ignoriert.
- **Emulatoren und BIOS bleiben auf dem Deck** (z. B. über EmuDeck installiert) — auf die Karte kommen nur die Spiele.
- **PC-Ports:** füge die Startdatei des Spiels von der Karte als Nicht-Steam-Spiel zu Steam hinzu („Ein Nicht-Steam-Spiel hinzufügen“ im Desktop-Modus). Danach blendet Cartridge es zusammen mit der Karte ein und aus.

**Spiele auf ein USB-Laufwerk bringen:**
1. Formatiere das Laufwerk in Steam (**Einstellungen → Speicher**). SteamOS formatiert es als ext4 — Windows kann das nicht öffnen, kopiere die Spiele also auf dem Deck selbst.
2. Im Desktop-Modus das Laufwerk im Dateimanager Dolphin öffnen, `Emulation/roms/<System>` anlegen und die Spiele hineinkopieren.
3. Zurück im Spielmodus das Laufwerk einstecken: einmal freigeben (**ALS CARTRIDGE NUTZEN**), dann die Spiele in **„Cartridge gefunden“** auswählen. Steckt das Laufwerk schon, bemerkt das Plugin neue Dateien selbst — oder drücke **Jetzt prüfen**.

### 📖 Anleitung — jeder Bildschirm erklärt
<p align="center"><a href="docs/GUIDE_DE.md"><img src="docs/media/guide/01_panel.png" alt="Cartridge-Panel" width="80%"></a></p>

**[→ Ausführliche Anleitung mit Screenshots](docs/GUIDE_DE.md)**: das Panel, ein neues USB-Laufwerk, „Cartridge gefunden“, Emulator wählen, SteamGridDB-Schlüssel, Fehler melden.

### Gut zu wissen
> [!TIP]
> **Zwischen Herausziehen und Einstecken musst du nicht warten** — SteamOS gibt eine Karte in etwa 0,05 Sekunden frei. Gemessen auf einem echten Steam Deck: nach dem Herausziehen verschwinden ihre Spiele in etwa 1,5 Sekunden.
> **Nach dem Einstecken einen Moment Geduld.** Wurde die Karte bei eingeschaltetem Deck herausgezogen, prüft und repariert SteamOS beim nächsten Einstecken zuerst ihr Dateisystem und bindet sie erst danach ein. Bei einer 1,5-TB-Karte dauerte das 11–15 Sekunden, bei einer kleinen 2-GB-Karte unter 1 Sekunde. Das macht SteamOS selbst, nicht das Plugin: Cartridge zeigt die Spiele 1–2 Sekunden, nachdem das System die Karte eingebunden hat.
> Wird eine Karte gar nicht erkannt, nimm sie heraus und stecke sie erneut ein, bis sie einrastet.

> [!CAUTION]
> **Ziehe die SD-Karte oder ein externes Laufwerk niemals heraus, während ein Spiel davon läuft.** Spiel und Emulator lesen gerade ihre Dateien von diesem Laufwerk und schreiben deine Spielstände darauf. Wird es herausgezogen, stürzt das Spiel ab, und der Spielstand oder sogar das Dateisystem der Karte können beschädigt werden. So funktioniert jedes Speichermedium (genauso an jedem PC oder jeder Konsole) — das ist keine Einschränkung von Cartridge. Erst das Spiel schließen, dann die Karte wechseln — direkt im Spielmodus, ohne Zusatzschritte.

> [!IMPORTANT]
> Laufwerke müssen von SteamOS selbst eingebunden werden — formatiere sie in Steam (**Einstellungen → Speicher**). Cartridge bindet keine Laufwerke ein, formatiert und repariert sie nie. Es arbeitet nur mit deinen eigenen Spielen und lädt nichts herunter — weder Spiele noch ROMs.

---

### 🐞 Found a bug? · Нашли ошибку? · Fehler gefunden?
In the plugin: **HELP → Report a bug** (QR code + log). Or here: **[Issues → New issue](https://github.com/German-Wejt-Update/Steam-Deck-Cartridge-Script/issues/new/choose)** — a short form asks for everything needed. One problem per report.
В плагине: **ПОМОЩЬ → Сообщить об ошибке** (QR-код + журнал). Или здесь: **[Issues → New issue](https://github.com/German-Wejt-Update/Steam-Deck-Cartridge-Script/issues/new/choose)** — короткая форма спросит всё нужное. Одна проблема — одно сообщение.
Im Plugin: **HILFE → Fehler melden** (QR-Code + Protokoll). Oder hier: **[Issues → New issue](https://github.com/German-Wejt-Update/Steam-Deck-Cartridge-Script/issues/new/choose)**. Ein Problem pro Meldung.

### Disclaimer
Cartridge is an independent fan project. It is not affiliated with or endorsed by Valve, Steam, EmuDeck, SteamGridDB or Decky Loader. It works only with games and ROMs you legally own and contains no games, ROMs, BIOS files or links to them. Use at your own risk and keep backups of important files.
Cartridge — независимый фанатский проект, не связан с Valve, Steam, EmuDeck, SteamGridDB и Decky Loader. Работает только с играми и ROM, которыми вы владеете законно; не содержит игр, ROM, BIOS и ссылок на них. Используйте на свой риск и делайте резервные копии важных файлов.
Cartridge ist ein unabhängiges Fanprojekt ohne Verbindung zu Valve, Steam, EmuDeck, SteamGridDB oder Decky Loader. Es arbeitet nur mit legal erworbenen Spielen und ROMs und enthält keine Spiele, ROMs, BIOS-Dateien oder Links darauf. Nutzung auf eigenes Risiko — sichere wichtige Dateien.

### Legacy script
The original Python script (2026, frozen) is kept in [`legacy/`](legacy/) for history, under its own MIT license. It is no longer developed and is replaced by the plugin.

### License
The plugin is licensed under [GPL-3.0](LICENSE). Fonts: IBM Plex Mono and Press Start 2P (SIL Open Font License).

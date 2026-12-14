<p align="center">
  <img src="docs/media/banner.png" alt="Cartridge — SD cards and USB drives as game cartridges for Steam Deck" width="100%">
</p>

<p align="center">
  <a href="https://github.com/German-Wejt-Update/Steam-Deck-Cartridge/releases/latest"><img src="https://img.shields.io/github/v/release/German-Wejt-Update/Steam-Deck-Cartridge?style=for-the-badge&color=ffb028&label=release" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/Decky%20Loader-plugin-8b5cf6?style=for-the-badge" alt="Decky Loader plugin">
  <img src="https://img.shields.io/badge/Steam%20Deck-SteamOS-1a9fff?style=for-the-badge&logo=steamdeck&logoColor=white" alt="Steam Deck">
  <img src="https://img.shields.io/badge/license-GPL--3.0-blue?style=for-the-badge" alt="GPL-3.0">
</p>

<p align="center">
  <a href="#english"><img src="https://img.shields.io/badge/English-2b3a33?style=for-the-badge" alt="English"></a>
  <a href="#russian"><img src="https://img.shields.io/badge/%D0%A0%D1%83%D1%81%D1%81%D0%BA%D0%B8%D0%B9-2b3a33?style=for-the-badge" alt="Русский"></a>
  <a href="#german"><img src="https://img.shields.io/badge/Deutsch-2b3a33?style=for-the-badge" alt="Deutsch"></a>
</p>

---

<a id="english"></a>

## English

https://github.com/user-attachments/assets/023c2435-4460-4bf1-abe2-7ca336cf34d5

<details>
<summary><b>What's new in the update — a 2-minute video</b></summary>

https://github.com/user-attachments/assets/df57d87e-69f1-437a-86d2-f191102b227b

</details>

**Cartridge** is a Decky Loader plugin that turns microSD cards and USB drives into real game cartridges for non-Steam games. Insert a card — its games appear in your library. Pull it out — they're gone. Right in Game Mode, with no extra steps.

> [!TIP]
> **The main things**
> - **Hot-swap of non-Steam games:** pull the card out — its games hide; put it back — they return.
> - **No Steam ROM Manager:** emulator games show up by themselves and start right away.
> - **Family mode:** one copy of the games — for every Steam account on the Deck.
> - **PC games too:** drop a ready game folder into `Proton/PC/Games` — it hides and shows with the card like any other game.
> - **Game Manager:** move, copy and delete games between cards and drives right in Game Mode.
> - **Easy to share a card:** on another Deck with Cartridge its games appear by themselves, with covers.

### What it does
- **Hot-swap:** pull the card out and its games hide; put it back and they return. No "eject" button — just take the card out.
- **SD cards and USB drives:** flash drives and SSDs work exactly like an SD card. Each new drive is approved once, so your own files on it stay safe.
- **Any non-Steam games:** emulator games in the EmuDeck folder layout are found automatically and launched without Steam ROM Manager. **PC games** too: put each ready game into its own folder in `Proton/PC/Games/` — the plugin finds it, adds it with Proton Experimental and hides and shows it with the card.
- **Game Manager:** move games between a card and a USB drive, copy them (for example onto a friend's flash drive) or delete them — with checksum verification and a progress window.
- **New games:** insert a card with new games and the plugin offers to add them. You pick which ones.
- **Make cartridge:** write the game list and covers onto a card, and it brings its games — emulator and PC — with covers to another Steam Deck.
- **Covers:** missing covers come from the card or from SteamGridDB. Covers you set yourself are never replaced.
- **13 languages** and full gamepad control.
- **Safe for SteamOS updates:** no root, doesn't touch the system core. Your game files are touched **only when you ask for it in Game Manager** (move, copy, delete) — never on its own.

### 👪 Family mode
One Deck, several Steam accounts? Turn on **Family mode**, and games from cards and drives show up for **every account on the Deck** — add them once, and the kids' account, yours and your partner's all see them while the card is in. When it's off (the default), each account adds games for itself.

### 👁 Observe mode — switch it off once
Cartridge starts with **Observe mode on**, and **while it's on, hot-swap does not work**: the plugin only shows what it would do ("would hide 3, would show 29") and changes nothing in Steam. **Switch it off once** in the settings — after that the plugin just works, you don't need to touch it again.

Observe mode is mainly a tool for me as the developer, for safe testing. "Observe" here means looking at what would happen to your library — **not watching you.** **RESTORE ALL** turns it back on (so the restored games don't get hidden again); if you keep using the plugin, switch it off again afterwards.

> [!NOTE]
> **Cartridge collects nothing and sends nothing about you** — no analytics, no telemetry, no accounts. It goes online only to fetch covers from SteamGridDB, and only if you switch that on with your own key. The log stays on your Deck unless you save it yourself.

### Installation
> [!NOTE]
> **Cartridge is installed as a third-party plugin** — it's not in the Decky store. You load the ZIP file yourself in Decky Loader: **Developer** section → **Install Plugin from ZIP file**. It takes about a minute.

1. Install [Decky Loader](https://decky.xyz) if you don't have it yet.
2. Download **`Cartridge.zip`** from the [latest release](https://github.com/German-Wejt-Update/Steam-Deck-Cartridge/releases/latest) onto the Deck (for example, in Desktop Mode — it lands in Downloads). Don't unpack it.
3. In Game Mode open **…** → Decky (plug icon) → ⚙ settings → **General** → **Other** → turn on **Developer mode**.
4. Go to **Developer** → **Install Plugin from ZIP file** → **Browse** → pick `Downloads/Cartridge.zip` → install.
5. Open **Cartridge** in the Decky menu and **switch off Observe mode** in the settings — once. Until you do, hot-swap doesn't work.

No browser on the Deck? In step 4 use **Install Plugin From URL** instead and enter `https://github.com/German-Wejt-Update/Steam-Deck-Cartridge/releases/latest/download/Cartridge.zip`.

To update, install the new `Cartridge.zip` the same way. Your settings and games stay.

### 📁 Where to put the games
Cartridge looks for emulator games in the **same folders as EmuDeck**: `Emulation/roms/<system>/` in the root of the card or drive. An SD card prepared by EmuDeck already has them. PC games have their own folder — see [PC games](#-pc-games) below.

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

> [!NOTE]
> Don't add emulator game files to Steam by hand as non-Steam games — Steam would try to run the file itself instead of the emulator. Just copy them into `Emulation/roms/<system>/` and Cartridge will offer to add them.

### 🖥 PC games
Ready PC games (already installed, not installers) go into their own folders on the same card or drive:

```text
<card or drive>/
└── Proton/
    └── PC/
        ├── Games/
        │   └── My Game/      My Game.exe + the game's files
        └── Covers/
            └── My Game/      grid_p.png  grid.png  hero.png  logo.png
```

- One folder per game. Leave **exactly one launching `.exe`** in the root of the game folder — Cartridge finds it, adds the game with **Proton Experimental** and hides and shows it with the card, in family mode too.
- Helper programs (uninstallers, crash handlers, redistributables, Proton's `steam.exe`) are recognised and never taken for the game. If the root holds two or more real `.exe`, the plugin doesn't guess — the panel shows **unclear what to launch**.
- The game's `.exe` sits in a subfolder? Add it to Steam once as a non-Steam game ("Add a Non-Steam Game" in Desktop Mode). Cartridge remembers that choice, gives it to the other accounts and writes it into the cartridge.
- Covers: put your own into `Proton/PC/Covers/<game folder>/`; missing ones come from SteamGridDB. **Make cartridge** saves PC games and their covers too.
- Need a ready folder from an installer? See [Cartridge Unpacker](#-optional-helper-cartridge-unpacker).

<details>
<summary><b>Why exactly one .exe in the root</b></summary>

An emulator game has a "player" — the emulator, and Cartridge knows which one opens PS2, GBA and other files. A PC game is its own player: it starts from its own `.exe` through Proton, and a game folder often also holds an uninstaller, a launcher and other tools. Instead of guessing and cluttering your library with junk shortcuts, the plugin follows a simple rule: one launching `.exe` in the root — or you show Steam once which file to launch. The same rule runs through the whole plugin: do by itself only what it's sure about.

</details>

### 🗂 Game Manager
**Game Manager** (the button under **Make cartridge**, always there — even with no drive inserted) has three tabs, switched with **L1 / R1**: **GAME MANAGEMENT**, **COVERS** and **DRIVES**.

**GAME MANAGEMENT** moves games between a card and a USB drive, copies them — for example onto a friend's flash drive — and deletes them.
- Choose **From** and **To**, tick the games (emulator games and PC games are listed separately), then **Move** · **Copy** · **Cancel** · **Delete**.
- Every file is copied and checked by its checksum (sha256) first; on **Move** the source is removed only after that. **Copy** keeps the source and adds only the copied games to the cartridge on the target drive. Missing folders are created by themselves.
- A game that's already on the target drive is marked **already on the drive** — nothing is ever written over it.
- **Delete** asks once more (**Delete forever?**), with **No** selected.
- A small window with a Steam Deck shows the progress. Don't pull the drives out while it runs.
- This is the only place where Cartridge touches your game files — and only when you press the button.

**COVERS** — your own picture for any game, emulator or PC. Pick a drive and a game; small squares show which covers it has (vertical · horizontal · hero · logo). In the game's card press **CHOOSE FILE** for any of the four kinds, or **REMOVE**. PNG, JPG and WebP work, animated WebP and APNG too, up to 50 MB. The cover is saved to Steam and to the drive at once (other accounts get it when they sign in), and **Make cartridge** carries it to another Deck. Your cover comes first: the plugin never replaces it. **CHEAT SHEET ▸** lists the sizes and has a QR code for [Cover Studio](https://github.com/German-Wejt-Update/CoverStudio) — your own covers in a couple of minutes.

**DRIVES** — every card and drive the plugin knows, inserted or not, with their games.
- **FORGET DRIVE** — for a lost or broken drive: the plugin forgets it and removes the shortcuts of its games (play time too) on all accounts. Files on the drive are not touched. When you insert it again, it's treated as new and **Cartridge found** opens.
- **ADD AGAIN** — the same, and **Cartridge found** opens right away. Inserted drives only.
- Both ask first, with **No** selected.

**Adding games to a USB drive:**
1. Format the drive in Steam (**Settings → Storage**). SteamOS formats it as ext4 — Windows can't open it, so copy the games on the Deck itself.
2. In Desktop Mode, open the drive in the Dolphin file manager, create `Emulation/roms/<system>` (or `Proton/PC/Games` for PC games) and copy the games there. Or move them from the SD card in **Game Manager**.
3. Back in Game Mode, insert the drive: approve it once (**USE AS CARTRIDGE**), then choose the games in **Cartridge found**. If the drive is already in, the plugin notices new files by itself — or press **Check now**.

### 💾 Saves
Cartridge doesn't touch saves — the emulator and Proton handle them exactly as usual.

> [!TIP]
> **Want your saves to travel with the card?** Most emulators (RetroArch, PCSX2, DuckStation, PPSSPP, Dolphin and others) let you choose the save folder in their settings. Point it once to a folder on the card or drive — for example `Emulation/saves` — and your saves are stored right on the card. On another Deck, point that emulator to the same folder once. Cartridge never mistakes save files or `saves`/`states` folders for games, so keeping saves on the card is safe. Just remember: with saves on the card it's even more important not to pull it out during a game.

<details>
<summary><b>Why the plugin doesn't move saves itself</b></summary>

The way Cartridge shows and hides games is a self-regulating structure: it constantly checks what's really on the inserted drive and keeps the library in sync. Saves don't fit into that — every user can have their save folders configured in different places, and guessing them would mean either mistakes or forcing everyone into one storage model. Saves are also the most valuable files on a Deck, and the plugin's main rule is to never touch your files. Since you copy games onto the drive in Desktop Mode anyway, you can grab a save file there yourself if you want to share it.

</details>

### 📖 How to use — every screen explained

<details>
<summary><b>Show all screens with screenshots</b></summary>

Open Cartridge from the Quick Access menu (**…** button → Decky plug icon → **Cartridge**). The numbers below match the numbers on the screenshots.

> [!NOTE]
> The screenshots come from test builds with the English interface, so a few labels differ slightly from the release (for example, "card" where a USB drive now says "drive"). The buttons and how they work are the same. Account names are hidden.

#### 1. The panel

<p align="center"><img src="docs/media/guide/01_panel.png" alt="Cartridge panel: status, slot, buttons and settings" width="100%"></p>

1. **Status.** A green light means the plugin is connected to Steam. Your account name is shown next to it.
2. **Slot.** The inserted SD card or USB drive: its name, used space and how many games are on it. **MINE** — a card used on this Deck. **FROM ANOTHER DECK** — a cartridge made on someone else's Deck.
3. **MAKE CARTRIDGE.** Writes the list of games and their artwork onto the card, so another Steam Deck with Cartridge picks them up with covers. Writes **only** into the `/.cartridge/` folder; ROMs and your other files are not touched.
4. **Check now.** Runs a check right away. Normally you never need it: the plugin checks by itself when a card is inserted or removed.
5. **RESTORE ALL.** Shows every game the plugin has hidden — for example, before uninstalling. It also turns on Observe mode, so the games are not hidden again.
6. **Observe mode.** **On after installation — switch it off once**, otherwise hot-swap doesn't work (details above).
7. **Language.** Opens its own page: 13 languages, or "Same as Steam".
8. **Family mode.** Games from cards and drives for every account on this Deck (details above).
9. **Ask about foreign cards and drives.** Asks before adding games from a cartridge made on another Deck.

Right under **MAKE CARTRIDGE** there is the **Game Manager** button (section 8).

<p align="center"><img src="docs/media/guide/02_panel_more.png" alt="Cartridge panel: artwork, key, emulators, log and a USB drive" width="100%"></p>

10. **Artwork from card or drive.** Takes covers from a cartridge. Only missing covers are filled in — covers you set yourself are never replaced.
11. **Artwork from SteamGridDB.** Downloads covers that neither the card nor you have. Needs a free SteamGridDB key (12).
12. **Enter key…** Opens the key page (see [section 5](#5-steamgriddb-key)).
13. **EMULATORS.** The emulator found for each platform: **FOUND** (by itself), **SET MANUALLY** or **NOT FOUND**. You can set one by hand.
14. **SEARCH AGAIN.** Looks for emulators again — use it after installing a new one.
15. **Log.** Recent events: card inserted or removed, games shown or hidden, errors.
16. **A USB drive in the slot.** Marked **USB**. **NEW** means it hasn't been approved as a cartridge yet.
17. **NEW GAMES: n → ADD.** There are new games on the inserted card or drive. Opens the "Cartridge found" window (section 3).
18. **MAKE CARTRIDGE** — the same as (3), for the drive.

At the bottom of the panel, **HELP → Report a bug** opens a page with a QR code to the bug form on GitHub, the versions to write in it, and **Save log to Downloads** for the log file to attach. The SteamGridDB key is never written to the log.

#### 2. A new USB drive

<p align="center"><img src="docs/media/guide/03_external_drive.png" alt="External drive warning" width="100%"></p>

A USB flash drive or SSD may hold your own files, so Cartridge asks **once for each new drive** before using it. SD cards in the card slot don't get this question.

1. The drive: name, size, how many games were found.
2. **USE AS CARTRIDGE.** From now on this drive works exactly like an SD card: insert — games appear, pull out — they hide.
3. **Not now.** Nothing happens; you'll be asked again the next time you insert it. The focus starts here, so an accidental press of A changes nothing.

> [!IMPORTANT]
> The drive must be one that SteamOS mounts by itself — format it in Steam (**Settings → Storage**). Cartridge never mounts, formats or repairs drives.
> **SteamOS boot drives are left alone:** a USB drive or card that SteamOS boots from — for example, a recovery image — is recognised and never used as a cartridge. The panel marks it "SteamOS boot USB drive — not used as a cartridge".

#### 3. Cartridge found

<p align="center"><img src="docs/media/guide/04_cartridge_found.png" alt="Cartridge found window" width="100%"></p>

Opens when you insert a card or drive with games that aren't in your library yet (also right after you log in to Steam, once the login has finished).

1. What was inserted and how many games are on it.
2. **All / none** — tick or untick every game at once. The focus starts here, so an accidental A only toggles the ticks.
3. One tick per game. Untick the games you don't want. A game marked "needs emulator" waits until an emulator is set (section 4).

Further down: **From now on add all games from this card without asking**, and the buttons **ADD SELECTED** and **Not now**. "Not now" lasts until the next insertion and applies only to the current Steam account.

#### 4. No emulator

If games need an emulator that Cartridge can't find, it shows a "NO EMULATOR" window: one row per platform, **CHOOSE** an emulator file, then **OK** or **SKIP**. The other games are added right away; games without an emulator wait in the plugin. The path is remembered only on this Deck, nothing is written to the card.

#### 5. SteamGridDB key

<p align="center"><img src="docs/media/guide/05_key.png" alt="SteamGridDB key page" width="100%"></p>

Get a free API key at [steamgriddb.com](https://www.steamgriddb.com/profile/preferences/api) (profile → Preferences → API). There are three ways to put it in:

- **① Type it in** — 32 characters with the Deck keyboard, then **Save key**.
- **② From your phone** — **Show QR code**, scan it with a phone on the **same Wi-Fi**, paste the key on the page that opens. The page closes by itself once the key arrives.
- **③ From a file** — put `cartridge_key.txt` with the key into your home folder, Desktop, Downloads or Documents. After reading it the plugin reminds you to delete the file, because it holds the key in plain text.

The key is stored only on your Deck and never goes to the log or onto a card.

#### 6. First run with the old script

If Cartridge finds games hidden earlier (for example, by the old Cartridge script), it shows **FIRST RUN · PLAYER 1 READY**: **TRUST ALL CARD GAMES**, **Choose one by one**, or **Keep as is**. Other hidden games are left untouched.

#### 7. Hidden games

Older versions could leave a game hidden although its drive is inserted. Cartridge finds such games once and shows **HIDDEN GAMES**: tick the ones to show → **SHOW CHECKED**, or **Keep hidden** for games you hid yourself. The answer is remembered — it doesn't ask again.

#### 8. Game Manager

<p align="center"><img src="docs/media/guide/06_manager.png" alt="Game Manager: From and To, emulator games and PC games, Move, Copy, Cancel, Delete" width="100%"></p>

The first tab, **GAME MANAGEMENT** (the screenshot shows 0.3.24, before the tabs). On the left — **From** and **To** (**⇅ swap** turns them around), with the number of games and free space. On the right — the games of the **From** drive, emulator games and PC games separately; tick the ones you need. At the bottom — how much is selected and whether it fits, then **Move** · **Copy** · **Cancel** · **Delete**. While the files are being copied or deleted, a small window shows the progress:

<p align="center"><img src="docs/media/guide/07_progress.png" alt="Progress window: a Steam Deck, COPYING.., 2 of 5" width="60%"> <img src="docs/media/guide/08_delete.png" alt="Delete forever? Yes, delete / No" width="60%"></p>

**Delete** always asks once more — **Delete forever?** — and removes the files of the chosen games, their covers and their Steam shortcuts (play time too). If the same game is also on another drive, its shortcut and play time stay.

The drive is the only source of truth: if a game is no longer on an inserted drive (for example, you deleted it in Desktop Mode), Cartridge removes its shortcut by itself. Shortcuts you added to Steam by hand are only hidden. If all games of one folder are gone at once, or the drive reads with errors, Cartridge removes nothing and asks first.

Removed a game's shortcut in Steam yourself? The panel shows **REMOVED BY YOU: N → BRING BACK** — tick the game and it returns to the library.

</details>

### 🧰 Optional helper: Cartridge Unpacker
A separate script for Desktop Mode, not part of the plugin. Right-click in Dolphin:
- **Make file system** on a drive — creates `Proton/PC/Games`, `Proton/PC/Covers` and the `Emulation/roms/<system>` folders you tick. Only folders; nothing is formatted.
- **Unpack** on a PC game installer or archive — installs it in a throw-away Proton sandbox (Steam isn't involved, nothing is added to the library) and puts the ready game folder into `Proton/PC/Games/<Game>/`, tidied up: one launching `.exe` in the root, uninstallers and redistributables moved to `Downloads/PC/<Game>/`.
- Tested with Inno Setup installers; GOG installers (silent install), NSIS, MSI and zip / 7z / rar archives are supported.
- Install: put `cartridge_unpacker.sh` (English: `cartridge_unpacker_en.sh`, German: `cartridge_unpacker_de.sh`) into `/home/deck/.local/bin` and double-click it. Download: [tools/cartridge_unpacker](tools/cartridge_unpacker).

### Good to know
> [!TIP]
> **You don't need to wait between pulling a card out and putting one in** — SteamOS releases a card in about 0.05 seconds. Measured on a real Steam Deck: after you pull a card, its games disappear in about 1.5 seconds.
> **After inserting, give it a moment.** If the card was pulled out while the Deck was on, SteamOS first checks and repairs the card's file system on the next insertion, and only then makes it available. On a 1.5 TB card this took 11–15 seconds, on a small 2 GB card under 1 second. This is SteamOS itself, not the plugin: Cartridge shows the games 1–2 seconds after the system has made the card available.
> If a card isn't detected at all, take it out and push it in again until it clicks.

> [!CAUTION]
> **Never pull out the SD card or an external drive while a game from it is running.** The game and the emulator read their files and write your saves to that drive right now. Pulling it out will crash the game, and the save or even the card's file system can be damaged. This is how every storage device works (the same goes for any PC or console), not a limit of Cartridge. Close the game first, then swap the card — in Game Mode, without any extra steps.

> [!IMPORTANT]
> Drives must be ones SteamOS mounts by itself — format them in Steam (**Settings → Storage**). Cartridge never mounts, formats or repairs drives. It works only with games you own; it doesn't download games or ROMs.
> **SteamOS boot drives are left alone:** a USB drive or card that SteamOS boots from — for example, a recovery image — is recognised and never used as a cartridge. The panel marks it "SteamOS boot USB drive — not used as a cartridge".

---

<a id="russian"></a>

## Русский

https://github.com/user-attachments/assets/78976e35-ebb2-4fe9-94f7-2d81d781aefa

<details>
<summary><b>Что нового в обновлении — видео на 2 минуты</b></summary>

https://github.com/user-attachments/assets/a4d5ccf1-7e60-4cc5-9096-236a31a39139

</details>

**Cartridge** — плагин для Decky Loader, который превращает microSD-карты и USB-накопители в настоящие игровые картриджи для сторонних (non-Steam) игр. Вставил карту — её игры появились в библиотеке. Вынул — исчезли. Прямо в игровом режиме, без лишних шагов.

> [!TIP]
> **Главное**
> - **Горячая замена сторонних игр (не Steam-игр):** вынул карту — игры скрылись, вставил — вернулись.
> - **Без Steam ROM Manager:** игры эмуляторов появляются сами и сразу запускаются.
> - **Семейный режим:** одна копия игр — для всех аккаунтов Steam на Деке.
> - **И игры для ПК:** положите готовую папку игры в `Proton/PC/Games` — она скрывается и появляется вместе с картой, как любая другая игра.
> - **Менеджер игр:** переносите, копируйте и удаляйте игры между картами и накопителями прямо в игровом режиме.
> - **Картой легко поделиться:** на другом Деке с Cartridge игры появятся сами, с обложками.

### Что умеет
- **Горячая замена:** вынимаете карту — её игры скрываются; вставляете — возвращаются. Никаких кнопок «извлечь», просто достаёте карту.
- **SD-карты и USB-накопители:** флешки и SSD работают точно так же, как SD-карта. Каждый новый накопитель разрешается один раз, поэтому ваши файлы на нём в безопасности.
- **Любые сторонние игры:** игры эмуляторов в папках EmuDeck плагин находит сам и запускает без Steam ROM Manager. **Игры для ПК** тоже: положите каждую готовую игру в свою папку в `Proton/PC/Games/` — плагин найдёт её, добавит с Proton Experimental и будет скрывать и показывать вместе с картой.
- **Менеджер игр:** переносите игры между SD-картой и USB-накопителем, копируйте их (например, на флешку друга) или удаляйте — со сверкой контрольных сумм и окном хода.
- **Новые игры:** вставили карту с новыми играми — плагин предложит их добавить. Какие именно — выбираете вы.
- **Сделать картридж:** записывает на карту список игр и обложки, и карта приносит свои игры — и эмуляторов, и для ПК — вместе с обложками на другой Steam Deck.
- **Обложки:** недостающие берутся с карты или со SteamGridDB. Обложки, которые вы поставили сами, никогда не заменяются.
- **13 языков** и полное управление с геймпада.
- **Не боится обновлений SteamOS:** без root, не трогает ядро системы. Файлы игр плагин трогает **только по вашей команде в «Менеджере игр»** (перенос, копирование, удаление) — и никогда сам.

### 👪 Семейный режим
Один Дек, несколько аккаунтов Steam? Включите **семейный режим** — и игры с карт и накопителей появятся **у всех аккаунтов на Деке**: добавили один раз, и аккаунт детей, ваш и второй половинки видят их, пока карта вставлена. Когда он выключен (по умолчанию), каждый аккаунт добавляет игры сам.

### 👁 «Наблюдение» — выключите один раз
Cartridge запускается с **включённым «Наблюдением»**, и **пока оно включено, горячая замена не работает**: плагин только показывает, что сделал бы («скрыл бы 3, показал бы 29»), и ничего не меняет в Steam. **Выключите его один раз** в настройках — дальше плагин просто работает, трогать его больше не нужно.

«Наблюдение» — в основном инструмент для меня как разработчика, для безопасных проверок. Здесь оно значит «посмотреть, что произошло бы с библиотекой», — **а не наблюдение за вами.** Кнопка **ВЕРНУТЬ ВСЁ** включает его снова (чтобы возвращённые игры не скрылись); если продолжаете пользоваться плагином, после неё выключите «Наблюдение» ещё раз.

> [!NOTE]
> **Cartridge ничего о вас не собирает и никуда не отправляет** — ни аналитики, ни телеметрии, ни регистрации. В интернет он выходит только за обложками на SteamGridDB, и только если вы сами это включили и ввели свой ключ. Журнал остаётся на вашем Деке, пока вы сами его не сохраните.

### Установка
> [!NOTE]
> **Cartridge ставится как сторонний плагин** — в магазине Decky его нет. ZIP-файл загружается вручную через Decky Loader: раздел **Developer** («Разработчик») → **Install Plugin from ZIP file**. Это займёт около минуты.

1. Установите [Decky Loader](https://decky.xyz), если его ещё нет.
2. Скачайте **`Cartridge.zip`** из [последнего релиза](https://github.com/German-Wejt-Update/Steam-Deck-Cartridge/releases/latest) на Дек (например, в режиме рабочего стола — файл попадёт в «Загрузки»). Распаковывать не нужно.
3. В игровом режиме: **…** → Decky (значок вилки) → ⚙ настройки → **General** → **Other** → включите **Developer mode**.
4. **Developer** → **Install Plugin from ZIP file** → **Browse** → выберите `Downloads/Cartridge.zip` → установите.
5. Откройте **Cartridge** в меню Decky и **выключите «Наблюдение»** в настройках — один раз. Пока оно включено, горячая замена не работает.

Без браузера: в шаге 4 выберите **Install Plugin From URL** и введите `https://github.com/German-Wejt-Update/Steam-Deck-Cartridge/releases/latest/download/Cartridge.zip`.

Обновление — так же, новым `Cartridge.zip`. Настройки и игры сохраняются.

### 📁 Куда класть игры
Cartridge ищет игры эмуляторов **в тех же папках, что и EmuDeck**: `Emulation/roms/<система>/` в корне карты или накопителя. На SD-карте, подготовленной EmuDeck, они уже есть. У игр для ПК своя папка — см. [Игры для ПК](#-игры-для-пк) ниже.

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

> [!NOTE]
> Не добавляйте файлы эмуляторных игр в Steam вручную как сторонние игры — Steam попытается запустить сам файл, а не эмулятор. Просто скопируйте их в `Emulation/roms/<система>/`, и Cartridge сам предложит их добавить.

### 🖥 Игры для ПК
Готовые игры для ПК (уже установленные, а не установщики) лежат в своих папках на той же карте или накопителе:

```text
<карта или накопитель>/
└── Proton/
    └── PC/
        ├── Games/
        │   └── My Game/      My Game.exe + файлы игры
        └── Covers/
            └── My Game/      grid_p.png  grid.png  hero.png  logo.png
```

- Одна папка — одна игра. Оставьте в корне папки игры **ровно один запускающий `.exe`** — Cartridge найдёт его, добавит игру с **Proton Experimental** и будет скрывать и показывать её вместе с картой, в семейном режиме тоже.
- Служебные программы (деинсталляторы, обработчики сбоев, установщики библиотек, `steam.exe` от Proton) плагин узнаёт и никогда не принимает за игру. Если в корне два настоящих `.exe` или больше, плагин не угадывает — в панели будет строка **«непонятно, что запускать»**.
- `.exe` игры лежит в подпапке? Один раз добавьте его в Steam как стороннюю игру («Добавить стороннюю игру» в режиме рабочего стола). Cartridge запомнит этот выбор, передаст его другим аккаунтам и запишет в картридж.
- Обложки: свои кладите в `Proton/PC/Covers/<папка игры>/`, недостающие придут со SteamGridDB. **«Сделать картридж»** сохраняет и игры для ПК, и их обложки.
- Нужна готовая папка из установщика? См. [Cartridge Unpacker](#-необязательный-помощник-cartridge-unpacker).

<details>
<summary><b>Почему в корне ровно один .exe</b></summary>

У эмуляторной игры есть «проигрыватель» — эмулятор, и Cartridge знает, какой из них открывает файлы PS2, GBA и других систем. ПК-игра сама себе проигрыватель: она запускается своим `.exe` через Proton, а в папке игры часто лежат ещё деинсталлятор, лаунчер и другие программы. Вместо того чтобы гадать и засорять библиотеку мусорными ярлыками, плагин следует простому правилу: один запускающий `.exe` в корне — или вы один раз показываете Steam, какой файл запускать. Это общее правило всего плагина: сам он делает только то, в чём уверен.

</details>

### 🗂 Менеджер игр
**«Менеджер игр»** (кнопка под **«Сделать картридж»**, есть всегда — даже когда ничего не вставлено) состоит из трёх вкладок, они переключаются кнопками **L1 / R1**: **МЕНЕДЖМЕНТ ИГР**, **ОБЛОЖКИ** и **НАКОПИТЕЛИ**.

**МЕНЕДЖМЕНТ ИГР** переносит игры между SD-картой и USB-накопителем, копирует их — например, на флешку друга — и удаляет.
- Выберите **«Откуда»** и **«Куда»**, отметьте игры (игры эмуляторов и игры для ПК — в отдельных списках), затем **Перенести** · **Копировать** · **Отмена** · **Удалить**.
- Каждый файл сначала копируется и сверяется по контрольной сумме (sha256); при **переносе** исходник удаляется только после этого. **Копирование** оставляет исходник и дописывает в картридж на целевом накопителе только скопированные игры. Недостающие папки создаются сами.
- Игра, которая уже есть на целевом накопителе, помечена **«уже есть на накопителе»** — поверх неё ничего не записывается.
- **Удаление** спрашивает ещё раз (**«Удалить навсегда?»**), по умолчанию выбрано **«Нет»**.
- Ход работы показывает небольшое окно со Steam Deck. Пока оно открыто, не вынимайте накопители.
- Это единственное место, где Cartridge трогает файлы ваших игр, — и только когда вы нажали кнопку.

**ОБЛОЖКИ** — своя картинка для любой игры, эмулятора или ПК. Выберите накопитель и игру; квадратики показывают, какие обложки у неё есть (вертикальная · горизонтальная · фон · логотип). В карточке игры нажмите **ВЫБРАТЬ ФАЙЛ** для любого из четырёх видов или **УБРАТЬ**. Подходят PNG, JPG и WebP, анимированные WebP и APNG тоже, до 50 МБ. Обложка сразу сохраняется в Steam и на накопитель (на других аккаунтах — при их входе), а **«Сделать картридж»** перенесёт её на другой Дек. Ваша обложка главнее: плагин её не заменит. В **ПАМЯТКЕ ▸** — размеры и QR-код [Cover Studio](https://github.com/German-Wejt-Update/CoverStudio): свои обложки за пару минут.

**НАКОПИТЕЛИ** — все карты и накопители, которые знает плагин, вставленные и нет, с их играми.
- **ЗАБЫТЬ НАКОПИТЕЛЬ** — для потерянного или сломанного накопителя: плагин забудет его и уберёт ярлыки его игр (вместе с временем игры) на всех аккаунтах. Файлы на накопителе не трогаются. При следующей вставке он будет как новый, откроется окно **«Найден картридж»**.
- **ДОБАВИТЬ ЗАНОВО** — то же самое, и окно **«Найден картридж»** откроется сразу. Только для вставленного накопителя.
- Оба действия сначала спрашивают, по умолчанию выбрано **«Нет»**.

**Как добавить игры на USB-накопитель:**
1. Отформатируйте накопитель в Steam (**Настройки → Хранилище**). SteamOS делает его ext4 — Windows такой не открывает, поэтому копируйте игры на самом Деке.
2. В режиме рабочего стола откройте накопитель в файловом менеджере Dolphin, создайте `Emulation/roms/<система>` (или `Proton/PC/Games` для игр для ПК) и скопируйте туда игры. Или перенесите их с SD-карты в **«Менеджере игр»**.
3. Вернитесь в игровой режим и вставьте накопитель: один раз разрешите его (**ИСПОЛЬЗОВАТЬ КАК КАРТРИДЖ**), затем выберите игры в окне **«Найден картридж»**. Если накопитель уже вставлен, плагин сам заметит новые файлы — или нажмите **«Сверить сейчас»**.

### 💾 Сохранения
Cartridge не трогает сохранения — ими, как обычно, занимаются эмулятор и Proton.

> [!TIP]
> **Хотите, чтобы сохранения ездили вместе с картой?** Большинство эмуляторов (RetroArch, PCSX2, DuckStation, PPSSPP, Dolphin и другие) позволяют выбрать папку сохранений в своих настройках. Один раз направьте её в папку на карте или накопителе — например, `Emulation/saves`, — и сохранения будут храниться прямо на карте. На другом Деке так же один раз укажите эмулятору эту папку. Cartridge никогда не принимает файлы сохранений и папки `saves`/`states` за игры, так что хранить сохранения на карте безопасно. Только помните: когда сохранения на карте, тем более нельзя вынимать её во время игры.

<details>
<summary><b>Почему плагин не переносит сохранения сам</b></summary>

Отображение игр в Cartridge — саморегулирующаяся структура: она постоянно сверяется с тем, что действительно лежит на вставленном накопителе, и держит библиотеку в порядке. Сохранения в это не вписываются: у каждого пользователя папки сохранений могут быть настроены в разных местах, и угадывать их — значит либо ошибаться, либо заставлять всех хранить сохранения по единой модели. К тому же сохранения — самые ценные файлы на Деке, а главное правило плагина — никогда не трогать ваши файлы. Игры на накопитель вы всё равно копируете в режиме рабочего стола — там же при желании можно взять файл сохранения и поделиться им.

</details>

### 📖 Как пользоваться — разбор каждого экрана

<details>
<summary><b>Показать все экраны со скриншотами</b></summary>

Cartridge открывается из меню быстрого доступа: кнопка **…** → значок вилки Decky → **Cartridge**. Цифры ниже совпадают с цифрами на скриншотах.

> [!NOTE]
> Скриншоты сделаны на тестовых сборках и с английским интерфейсом, поэтому пара надписей немного отличается от релиза (например, «card» там, где у флешки теперь «drive»). Кнопки и их работа те же. Имена аккаунтов скрыты.

#### 1. Панель

<p align="center"><img src="docs/media/guide/01_panel.png" alt="Панель Cartridge: статус, слот, кнопки и настройки" width="100%"></p>

1. **Статус.** Зелёный огонёк — плагин подключён к Steam. Рядом написан ваш аккаунт.
2. **Слот.** Вставленная SD-карта или USB-накопитель: название, занятое место и сколько на нём игр. **СВОЯ** — карта, которой пользуются на этом Деке. **С ДРУГОГО ДЕКА** — картридж, сделанный на чужом Деке.
3. **СДЕЛАТЬ КАРТРИДЖ.** Записывает на карту список игр и их обложки, чтобы другой Steam Deck с Cartridge подхватил их вместе с обложками. Пишет **только** в папку `/.cartridge/`; ROM и остальные файлы не трогаются.
4. **Сверить сейчас.** Проверка прямо сейчас. Обычно не нужна: плагин сам проверяет, когда карту вставили или вынули.
5. **ВЕРНУТЬ ВСЁ.** Показывает все игры, которые скрыл плагин, — например, перед удалением плагина. Заодно включает «Наблюдение», чтобы игры не скрылись снова.
6. **Наблюдение.** **После установки включено — выключите один раз**, иначе горячая замена не работает (подробно — выше).
7. **Язык.** Открывает свою страницу: 13 языков или «Как в Steam».
8. **Семейный режим.** Игры с карт и накопителей — всем аккаунтам этого Дека (подробно — выше).
9. **Спрашивать про чужие карты и накопители.** Спросит, прежде чем добавить игры с картриджа, сделанного на другом Деке.

Сразу под **СДЕЛАТЬ КАРТРИДЖ** — кнопка **«Менеджер игр»** (раздел 8).

<p align="center"><img src="docs/media/guide/02_panel_more.png" alt="Панель Cartridge: обложки, ключ, эмуляторы, журнал и USB-накопитель" width="100%"></p>

10. **Обложки с карты или накопителя.** Берёт обложки с картриджа. Только недостающие — обложки, которые вы поставили сами, никогда не заменяются.
11. **Обложки из SteamGridDB.** Скачивает обложки, которых нет ни на карте, ни у вас. Нужен бесплатный ключ SteamGridDB (12).
12. **Ввести ключ…** Открывает страницу ключа ([раздел 5](#5-ключ-steamgriddb)).
13. **ЭМУЛЯТОРЫ.** Эмулятор для каждой платформы: **НАЙДЕН САМ**, **УКАЗАН ВРУЧНУЮ** или **НЕ НАЙДЕН**. Можно указать вручную.
14. **НАЙТИ ЗАНОВО.** Ищет эмуляторы ещё раз — нажмите после установки нового.
15. **Журнал.** Последние события: карту вставили или вынули, игры показаны или скрыты, ошибки.
16. **USB-накопитель в слоте.** С пометкой **USB**. **НОВЫЙ** — его ещё не разрешили как картридж.
17. **НОВЫЕ ИГРЫ: n → ДОБАВИТЬ.** На вставленной карте или накопителе есть новые игры. Открывает окно «Найден картридж» (раздел 3).
18. **СДЕЛАТЬ КАРТРИДЖ** — то же, что (3), для накопителя.

Внизу панели **ПОМОЩЬ → Сообщить об ошибке** открывает страницу с QR-кодом на форму ошибки на GitHub, версиями, которые нужно в неё вписать, и кнопкой **Сохранить журнал в Загрузки** — этот файл можно приложить. Ключ SteamGridDB в журнал не пишется.

#### 2. Новый USB-накопитель

<p align="center"><img src="docs/media/guide/03_external_drive.png" alt="Предупреждение о внешнем накопителе" width="100%"></p>

На флешке или SSD могут быть ваши файлы, поэтому Cartridge спрашивает **один раз для каждого нового накопителя**, прежде чем им пользоваться. Для SD-карт в слоте этого вопроса нет.

1. Накопитель: название, размер, сколько игр найдено.
2. **ИСПОЛЬЗОВАТЬ КАК КАРТРИДЖ.** Дальше накопитель работает точно как SD-карта: вставили — игры появились, вынули — скрылись.
3. **Не сейчас.** Ничего не происходит; спросит снова при следующей вставке. Фокус стоит здесь, так что случайное нажатие A ничего не изменит.

> [!IMPORTANT]
> Накопитель должен быть таким, который SteamOS подключает сама, — отформатируйте его в Steam (**Настройки → Хранилище**). Cartridge никогда не монтирует, не форматирует и не чинит накопители.
> **Загрузочные накопители SteamOS плагин не трогает:** флешку или карту, с которой загружается SteamOS (например, с образом восстановления), он распознаёт и не использует как картридж. В панели она помечена «Загрузочная флешка SteamOS — как картридж не используется».

#### 3. Найден картридж

<p align="center"><img src="docs/media/guide/04_cartridge_found.png" alt="Окно «Найден картридж»" width="100%"></p>

Открывается, когда вы вставили карту или накопитель с играми, которых ещё нет в библиотеке (и сразу после входа в аккаунт Steam — когда вход полностью закончился).

1. Что вставлено и сколько на нём игр.
2. **Все / ничего** — поставить или снять все галочки сразу. Фокус стоит здесь, так что случайное A только переключит галочки.
3. Галочка у каждой игры. Снимите с тех, что не нужны. Игра с пометкой «нужен эмулятор» подождёт, пока эмулятор не укажут (раздел 4).

Ниже — **Дальше добавлять все игры с этого накопителя без вопроса** и кнопки **ДОБАВИТЬ ВЫБРАННЫЕ** и **Не сейчас**. «Не сейчас» действует до следующей вставки и только для текущего аккаунта Steam.

#### 4. Нет эмулятора

Если играм нужен эмулятор, которого Cartridge не нашёл, появится окно «НЕТ ЭМУЛЯТОРА»: по строке на платформу, **УКАЗАТЬ** файл эмулятора, затем **ОК** или **ПРОПУСТИТЬ**. Остальные игры добавятся сразу, а игры без эмулятора подождут в плагине. Путь запоминается только на этом Деке, на карту ничего не пишется.

#### 5. Ключ SteamGridDB

<p align="center"><img src="docs/media/guide/05_key.png" alt="Страница ключа SteamGridDB" width="100%"></p>

Бесплатный ключ берётся на [steamgriddb.com](https://www.steamgriddb.com/profile/preferences/api) (профиль → Preferences → API). Ввести его можно тремя способами:

- **① Ввести вручную** — 32 символа с клавиатуры Дека, затем **Save key**.
- **② С телефона** — **Show QR code**, отсканируйте телефоном в **той же сети Wi-Fi**, вставьте ключ на открывшейся странице. Она закроется сама, как только ключ придёт.
- **③ Из файла** — положите `cartridge_key.txt` с ключом в домашнюю папку, «Рабочий стол», «Загрузки» или «Документы». Прочитав его, плагин напомнит удалить файл: в нём ключ лежит открытым текстом.

Ключ хранится только на вашем Деке и никогда не попадает ни в журнал, ни на карту.

#### 6. Первый запуск после старого скрипта

Если Cartridge найдёт игры, скрытые раньше (например, старым скриптом Cartridge), он покажет **ПЕРВЫЙ ЗАПУСК · PLAYER 1 READY**: **ДОВЕРИТЬ ВСЕ ИГРЫ С КАРТ**, **Выбрать по одной** или **Оставить как есть**. Остальные скрытые игры он не трогает.

#### 7. Скрытые игры

Прошлые версии могли оставить игру скрытой, хотя её накопитель вставлен. Cartridge один раз находит такие игры и показывает окно **СКРЫТЫЕ ИГРЫ**: отметьте те, что нужно показать, → **ПОКАЗАТЬ ОТМЕЧЕННЫЕ**, или **Оставить скрытыми** — для игр, которые вы скрыли сами. Ответ запоминается, больше не спросит.

#### 8. Менеджер игр

<p align="center"><img src="docs/media/guide/06_manager.png" alt="Менеджер игр: Откуда и Куда, игры эмуляторов и игры для ПК, кнопки" width="100%"></p>

Первая вкладка, **МЕНЕДЖМЕНТ ИГР** (на скриншоте — 0.3.24, ещё без вкладок). Слева — **«Откуда»** и **«Куда»** (**«⇅ поменять»** меняет их местами), с числом игр и свободным местом. Справа — игры накопителя **«Откуда»**, игры эмуляторов и игры для ПК отдельно; отметьте нужные. Внизу — сколько выбрано и поместится ли, затем **Перенести** · **Копировать** · **Отмена** · **Удалить**. Пока файлы копируются или удаляются, ход показывает небольшое окно:

<p align="center"><img src="docs/media/guide/07_progress.png" alt="Окно хода: Steam Deck, копирование, 2 из 5" width="60%"> <img src="docs/media/guide/08_delete.png" alt="Удалить навсегда? Да, удалить / Нет" width="60%"></p>

**Удаление** всегда спрашивает ещё раз — **«Удалить навсегда?»** — и удаляет файлы выбранных игр, их обложки и ярлыки в Steam (вместе с временем игры). Если та же игра есть ещё на другом накопителе, её ярлык и время игры остаются. (Скриншоты — английская версия плагина.)

Истина — только накопитель: если игры больше нет на вставленном накопителе (например, вы удалили её в режиме рабочего стола), Cartridge сам уберёт её ярлык. Ярлыки, которые вы добавили в Steam вручную, он только скрывает. Если пропали сразу все игры одной папки или накопитель читается с ошибками, Cartridge ничего не удаляет и сначала спрашивает.

Сами удалили ярлык игры в Steam? В панели появится **УДАЛЁННЫЕ ВАМИ: N → ВЕРНУТЬ** — отметьте игру, и она вернётся в библиотеку.

</details>

### 🧰 Необязательный помощник: Cartridge Unpacker
Отдельный скрипт для режима рабочего стола, не часть плагина. Правый клик в Dolphin:
- **«Сделать файловую систему»** на накопителе — создаёт `Proton/PC/Games`, `Proton/PC/Covers` и отмеченные папки `Emulation/roms/<система>`. Только папки, ничего не форматируется.
- **«Распаковать»** на установщике или архиве игры для ПК — ставит игру в одноразовой песочнице Proton (Steam не участвует, в библиотеку ничего не добавляется) и кладёт готовую папку в `Proton/PC/Games/<Игра>/` с наведённым порядком: один запускающий `.exe` в корне, деинсталляторы и установщики библиотек вынесены в `Загрузки/PC/<Игра>/`.
- Проверено на установщиках Inno Setup; поддерживаются установщики GOG (тихая установка), NSIS, MSI и архивы zip / 7z / rar.
- Установка: положите `cartridge_unpacker.sh` в `/home/deck/.local/bin` и дважды нажмите на него. Скачать: [tools/cartridge_unpacker](tools/cartridge_unpacker).

### Полезно знать
> [!TIP]
> **Между извлечением и вставкой карты ждать не нужно** — SteamOS отпускает карту примерно за 0,05 секунды. Замерено на настоящем Steam Deck: после извлечения игры с карты скрываются примерно за 1,5 секунды.
> **После вставки дайте системе немного времени.** Если карту вынули при включённом Деке, при следующей вставке SteamOS сначала проверяет и восстанавливает файловую систему карты и только потом подключает её. На карте 1,5 ТБ это заняло 11–15 секунд, на маленькой карте 2 ГБ — меньше секунды. Это работа самой SteamOS, а не плагина: Cartridge показывает игры через 1–2 секунды после того, как система подключила карту.
> Если карта вообще не определилась — выньте её и вставьте снова до щелчка.

> [!CAUTION]
> **Никогда не вынимайте SD-карту или внешний накопитель, пока с него запущена игра.** Игра и эмулятор прямо сейчас читают с этого накопителя свои файлы и пишут на него ваши сохранения. Если его выдернуть, игра вылетит, а сохранение или даже файловая система карты могут повредиться. Так устроен любой накопитель — то же самое будет на любом ПК или консоли, — это не ограничение Cartridge. Сначала закройте игру, потом меняйте карту — прямо в игровом режиме, без лишних шагов.

> [!IMPORTANT]
> Накопитель должен быть таким, который SteamOS подключает сама, — отформатируйте его в Steam (**Настройки → Хранилище**). Cartridge никогда не монтирует, не форматирует и не чинит накопители. Он работает только с вашими играми и ничего не скачивает — ни игр, ни ROM.
> **Загрузочные накопители SteamOS плагин не трогает:** флешку или карту, с которой загружается SteamOS (например, с образом восстановления), он распознаёт и не использует как картридж. В панели она помечена «Загрузочная флешка SteamOS — как картридж не используется».

---

<a id="german"></a>

## Deutsch

https://github.com/user-attachments/assets/fd0a495d-5876-44c2-9ece-a8d70e56fa91

<details>
<summary><b>Was ist neu im Update — Video, 2 Minuten</b></summary>

https://github.com/user-attachments/assets/78ba58b4-c813-4b93-a5c7-2a394cefcb74

</details>

**Cartridge** ist ein Decky-Loader-Plugin, das microSD-Karten und USB-Laufwerke zu echten Spielmodulen für Nicht-Steam-Spiele macht. Karte rein — ihre Spiele erscheinen in der Bibliothek. Karte raus — sie verschwinden. Direkt im Spielmodus, ohne zusätzliche Schritte.

> [!TIP]
> **Das Wichtigste**
> - **Hot-Swap von Nicht-Steam-Spielen:** Karte raus — ihre Spiele verschwinden, Karte rein — sie sind wieder da.
> - **Ohne Steam ROM Manager:** Emulatorspiele erscheinen von selbst und starten sofort.
> - **Familienmodus:** eine Kopie der Spiele — für alle Steam-Konten auf dem Deck.
> - **Auch PC-Spiele:** einen fertigen Spielordner nach `Proton/PC/Games` legen — er wird mit der Karte ein- und ausgeblendet wie jedes andere Spiel.
> - **Spielemanager:** Spiele zwischen Karten und Laufwerken verschieben, kopieren und löschen — direkt im Spielmodus.
> - **Karte einfach teilen:** auf einem anderen Deck mit Cartridge erscheinen ihre Spiele von selbst, mit Covern.

### Funktionen
- **Hot-Swap:** Karte herausziehen — ihre Spiele werden ausgeblendet; wieder einstecken — sie kehren zurück. Keine „Auswerfen“-Taste, einfach die Karte herausnehmen.
- **SD-Karten und USB-Laufwerke:** USB-Sticks und SSDs funktionieren genau wie eine SD-Karte. Jedes neue Laufwerk wird einmal freigegeben, deine eigenen Dateien darauf bleiben sicher.
- **Alle Nicht-Steam-Spiele:** Emulatorspiele im EmuDeck-Ordneraufbau findet das Plugin selbst und startet sie ohne Steam ROM Manager. **PC-Spiele** auch: jedes fertige Spiel in einen eigenen Ordner in `Proton/PC/Games/` legen — das Plugin findet es, fügt es mit Proton Experimental hinzu und blendet es mit der Karte ein und aus.
- **Spielemanager:** Spiele zwischen SD-Karte und USB-Laufwerk verschieben, kopieren (z. B. auf den USB-Stick eines Freundes) oder löschen — mit Prüfsummen-Kontrolle und Fortschrittsfenster.
- **Neue Spiele:** Steckst du eine Karte mit neuen Spielen ein, bietet das Plugin an, sie hinzuzufügen. Welche, entscheidest du.
- **Cartridge erstellen:** Spieleliste und Cover auf die Karte schreiben — und sie bringt ihre Spiele, Emulator- wie PC-Spiele, samt Covern auf ein anderes Steam Deck.
- **Cover:** fehlende kommen von der Karte oder von SteamGridDB. Selbst gesetzte Cover werden nie ersetzt.
- **13 Sprachen** und volle Gamepad-Steuerung.
- **Sicher bei SteamOS-Updates:** ohne root, greift nicht in den Systemkern ein. Deine Spieldateien fasst das Plugin **nur auf deinen Befehl im Spielemanager** an (verschieben, kopieren, löschen) — nie von selbst.

### 👪 Familienmodus
Ein Deck, mehrere Steam-Konten? Schalte den **Familienmodus** ein, und Spiele von Karten und Laufwerken erscheinen bei **allen Konten auf dem Deck** — einmal hinzufügen, und das Konto der Kinder, deines und das deines Partners sehen sie, solange die Karte steckt. Ist er aus (Standard), fügt jedes Konto Spiele selbst hinzu.

### 👁 Beobachtungsmodus — einmal ausschalten
Cartridge startet mit **eingeschaltetem Beobachtungsmodus**, und **solange er an ist, funktioniert Hot-Swap nicht**: Das Plugin zeigt nur, was es tun würde („würde 3 ausblenden, 29 anzeigen“), und ändert nichts in Steam. **Schalte ihn einmal aus** in den Einstellungen — danach läuft das Plugin einfach, du musst ihn nie wieder anfassen.

Der Beobachtungsmodus ist vor allem ein Werkzeug für mich als Entwickler, für sichere Tests. „Beobachten“ heißt hier: schauen, was mit deiner Bibliothek passieren würde — **nicht dich beobachten.** **ALLES ZURÜCK** schaltet ihn wieder ein (damit zurückgeholte Spiele nicht erneut ausgeblendet werden); nutzt du das Plugin weiter, schalte ihn danach wieder aus.

> [!NOTE]
> **Cartridge sammelt nichts über dich und sendet nichts** — keine Analyse, keine Telemetrie, kein Konto. Online geht es nur für Cover von SteamGridDB, und nur, wenn du das mit deinem eigenen Schlüssel einschaltest. Das Protokoll bleibt auf deinem Deck, solange du es nicht selbst speicherst.

### Installation
> [!NOTE]
> **Cartridge wird als Drittanbieter-Plugin installiert** — es ist nicht im Decky-Store. Die ZIP-Datei lädst du selbst in Decky Loader: Bereich **Developer** → **Install Plugin from ZIP file**. Das dauert etwa eine Minute.

1. Installiere [Decky Loader](https://decky.xyz), falls noch nicht vorhanden.
2. Lade **`Cartridge.zip`** aus dem [neuesten Release](https://github.com/German-Wejt-Update/Steam-Deck-Cartridge/releases/latest) auf das Deck (z. B. im Desktop-Modus — die Datei landet in Downloads). Nicht entpacken.
3. Im Spielmodus: **…** → Decky (Stecker-Symbol) → ⚙ Einstellungen → **General** → **Other** → **Developer mode** einschalten.
4. **Developer** → **Install Plugin from ZIP file** → **Browse** → `Downloads/Cartridge.zip` wählen → installieren.
5. **Cartridge** im Decky-Menü öffnen und den **Beobachtungsmodus** in den Einstellungen **ausschalten** — einmal. Solange er an ist, funktioniert Hot-Swap nicht.

Ohne Browser: In Schritt 4 stattdessen **Install Plugin From URL** wählen und `https://github.com/German-Wejt-Update/Steam-Deck-Cartridge/releases/latest/download/Cartridge.zip` eingeben.

Aktualisieren genauso mit der neuen `Cartridge.zip`. Einstellungen und Spiele bleiben erhalten.

### 📁 Wohin mit den Spielen
Cartridge sucht Emulatorspiele **in denselben Ordnern wie EmuDeck**: `Emulation/roms/<System>/` im Hauptverzeichnis der Karte oder des Laufwerks. Eine von EmuDeck vorbereitete SD-Karte hat sie bereits. PC-Spiele haben einen eigenen Ordner — siehe [PC-Spiele](#-pc-spiele) unten.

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

> [!NOTE]
> Füge Dateien von Emulatorspielen nicht von Hand als Nicht-Steam-Spiele zu Steam hinzu — Steam würde versuchen, die Datei selbst zu starten statt des Emulators. Kopiere sie einfach nach `Emulation/roms/<System>/`, und Cartridge bietet an, sie hinzuzufügen.

### 🖥 PC-Spiele
Fertige PC-Spiele (schon installiert, keine Installer) liegen in eigenen Ordnern auf derselben Karte oder demselben Laufwerk:

```text
<Karte oder Laufwerk>/
└── Proton/
    └── PC/
        ├── Games/
        │   └── My Game/      My Game.exe + die Dateien des Spiels
        └── Covers/
            └── My Game/      grid_p.png  grid.png  hero.png  logo.png
```

- Ein Ordner pro Spiel. Lass **genau eine Start-`.exe`** im Hauptordner des Spiels — Cartridge findet sie, fügt das Spiel mit **Proton Experimental** hinzu und blendet es mit der Karte ein und aus, auch im Familienmodus.
- Hilfsprogramme (Deinstallationsprogramme, Absturz-Handler, Laufzeit-Installer, Protons `steam.exe`) werden erkannt und nie für das Spiel gehalten. Liegen im Hauptordner zwei oder mehr echte `.exe`, rät das Plugin nicht — das Panel zeigt **„unklar, was gestartet werden soll“**.
- Die `.exe` des Spiels liegt in einem Unterordner? Füge sie einmal als Nicht-Steam-Spiel zu Steam hinzu („Ein Nicht-Steam-Spiel hinzufügen“ im Desktop-Modus). Cartridge merkt sich diese Wahl, gibt sie an die anderen Konten weiter und schreibt sie in die Cartridge.
- Cover: eigene nach `Proton/PC/Covers/<Spielordner>/` legen, fehlende kommen von SteamGridDB. **Cartridge erstellen** speichert auch PC-Spiele und ihre Cover.
- Fertigen Ordner aus einem Installer gebraucht? Siehe [Cartridge Unpacker](#-optionaler-helfer-cartridge-unpacker).

<details>
<summary><b>Warum genau eine .exe im Hauptordner</b></summary>

Ein Emulatorspiel hat einen „Abspieler“ — den Emulator, und Cartridge weiß, welcher PS2-, GBA- und andere Dateien öffnet. Ein PC-Spiel ist sein eigener Abspieler: Es startet über seine eigene `.exe` mit Proton, und im Spielordner liegen oft noch ein Deinstallationsprogramm, ein Launcher und andere Programme. Statt zu raten und deine Bibliothek mit Müll-Verknüpfungen zu füllen, folgt das Plugin einer einfachen Regel: eine Start-`.exe` im Hauptordner — oder du zeigst Steam einmal, welche Datei gestartet wird. Diese Regel zieht sich durch das ganze Plugin: Es macht selbst nur das, worüber es sich sicher ist.

</details>

### 🗂 Spielemanager
Der **Spielemanager** (die Taste unter **Cartridge erstellen**, immer da — auch ohne eingestecktes Laufwerk) hat drei Tabs, gewechselt mit **L1 / R1**: **SPIELVERWALTUNG**, **COVER** und **DATENTRÄGER**.

**SPIELVERWALTUNG** verschiebt Spiele zwischen SD-Karte und USB-Laufwerk, kopiert sie — z. B. auf den USB-Stick eines Freundes — und löscht sie.
- **Von** und **Nach** wählen, Spiele ankreuzen (Emulator- und PC-Spiele in getrennten Listen), dann **Verschieben** · **Kopieren** · **Abbrechen** · **Löschen**.
- Jede Datei wird zuerst kopiert und per Prüfsumme (sha256) kontrolliert; beim **Verschieben** wird die Quelle erst danach entfernt. **Kopieren** behält die Quelle und trägt nur die kopierten Spiele in die Cartridge auf dem Ziellaufwerk ein. Fehlende Ordner werden selbst angelegt.
- Ein Spiel, das schon auf dem Ziellaufwerk liegt, ist mit **„bereits auf dem Laufwerk“** markiert — darüber wird nie etwas geschrieben.
- **Löschen** fragt noch einmal nach (**„Endgültig löschen?“**), **Nein** ist vorausgewählt.
- Ein kleines Fenster mit einem Steam Deck zeigt den Fortschritt. Solange es läuft, die Laufwerke nicht herausziehen.
- Das ist die einzige Stelle, an der Cartridge deine Spieldateien anfasst — und nur, wenn du die Taste drückst.

**COVER** — dein eigenes Bild für jedes Spiel, Emulator oder PC. Laufwerk und Spiel wählen; kleine Quadrate zeigen, welche Cover es hat (vertikal · horizontal · Hero · Logo). In der Karte des Spiels **DATEI WÄHLEN** für eine der vier Arten drücken, oder **ENTFERNEN**. PNG, JPG und WebP gehen, animiertes WebP und APNG auch, bis 50 MB. Das Cover landet sofort in Steam und auf dem Laufwerk (andere Konten erhalten es bei ihrer Anmeldung), und **Cartridge erstellen** nimmt es auf ein anderes Deck mit. Dein Cover hat Vorrang: das Plugin ersetzt es nie. Der **MERKZETTEL ▸** zeigt die Größen und einen QR-Code zu [Cover Studio](https://github.com/German-Wejt-Update/CoverStudio) — eigene Cover in wenigen Minuten.

**DATENTRÄGER** — alle Karten und Laufwerke, die das Plugin kennt, eingesteckt oder nicht, mit ihren Spielen.
- **DATENTRÄGER VERGESSEN** — für ein verlorenes oder kaputtes Laufwerk: das Plugin vergisst es und entfernt die Verknüpfungen seiner Spiele (samt Spielzeit) auf allen Konten. Dateien auf dem Laufwerk bleiben unberührt. Beim nächsten Einstecken gilt es als neu, und **„Cartridge gefunden“** öffnet sich.
- **NEU HINZUFÜGEN** — dasselbe, und **„Cartridge gefunden“** öffnet sich sofort. Nur für eingesteckte Laufwerke.
- Beide fragen zuerst, **Nein** ist vorausgewählt.

**Spiele auf ein USB-Laufwerk bringen:**
1. Formatiere das Laufwerk in Steam (**Einstellungen → Speicher**). SteamOS formatiert es als ext4 — Windows kann das nicht öffnen, kopiere die Spiele also auf dem Deck selbst.
2. Im Desktop-Modus das Laufwerk im Dateimanager Dolphin öffnen, `Emulation/roms/<System>` (oder `Proton/PC/Games` für PC-Spiele) anlegen und die Spiele hineinkopieren. Oder sie im **Spielemanager** von der SD-Karte verschieben.
3. Zurück im Spielmodus das Laufwerk einstecken: einmal freigeben (**ALS CARTRIDGE NUTZEN**), dann die Spiele in **„Cartridge gefunden“** auswählen. Steckt das Laufwerk schon, bemerkt das Plugin neue Dateien selbst — oder drücke **Jetzt prüfen**.

### 💾 Spielstände
Cartridge fasst Spielstände nicht an — darum kümmern sich wie gewohnt der Emulator und Proton.

> [!TIP]
> **Sollen deine Spielstände mit der Karte reisen?** Die meisten Emulatoren (RetroArch, PCSX2, DuckStation, PPSSPP, Dolphin und andere) lassen dich den Speicherordner in ihren Einstellungen wählen. Stelle ihn einmal auf einen Ordner auf der Karte oder dem Laufwerk — z. B. `Emulation/saves` —, dann liegen die Spielstände direkt auf der Karte. Auf einem anderen Deck stellst du den Emulator einmal auf denselben Ordner. Cartridge hält Spielstanddateien und `saves`/`states`-Ordner nie für Spiele, Spielstände auf der Karte sind also sicher. Denk nur daran: Mit Spielständen auf der Karte darfst du sie erst recht nicht während des Spiels herausziehen.

<details>
<summary><b>Warum das Plugin Spielstände nicht selbst überträgt</b></summary>

Wie Cartridge Spiele ein- und ausblendet, ist eine selbstregulierende Struktur: Sie prüft ständig, was wirklich auf dem eingesteckten Laufwerk liegt, und hält die Bibliothek synchron. Spielstände passen da nicht hinein — jeder kann seine Speicherordner an anderen Orten eingestellt haben, und sie zu erraten hieße entweder Fehler oder alle in ein einheitliches Speichermodell zu zwingen. Außerdem sind Spielstände die wertvollsten Dateien auf einem Deck, und die wichtigste Regel des Plugins lautet, deine Dateien nie anzufassen. Die Spiele kopierst du ohnehin im Desktop-Modus aufs Laufwerk — dort kannst du bei Bedarf auch eine Spielstanddatei nehmen und teilen.

</details>

### 📖 Anleitung — jeder Bildschirm erklärt

<details>
<summary><b>Alle Bildschirme mit Screenshots anzeigen</b></summary>

Cartridge öffnest du über das Schnellzugriffsmenü: Taste **…** → Decky-Stecker-Symbol → **Cartridge**. Die Nummern unten entsprechen den Nummern auf den Screenshots.

> [!NOTE]
> Die Screenshots stammen aus Testversionen mit englischer Oberfläche, daher weichen ein paar Beschriftungen leicht ab (z. B. „card“, wo bei einem USB-Stick jetzt „drive“ steht). Die Tasten und ihre Funktion sind gleich. Kontonamen sind ausgeblendet.

#### 1. Das Panel

<p align="center"><img src="docs/media/guide/01_panel.png" alt="Cartridge-Panel: Status, Slot, Tasten und Einstellungen" width="100%"></p>

1. **Status.** Grünes Licht — das Plugin ist mit Steam verbunden. Daneben steht dein Konto.
2. **Slot.** Die eingesteckte SD-Karte oder das USB-Laufwerk: Name, belegter Platz, Anzahl der Spiele. **MEINE** — eine Karte, die auf diesem Deck benutzt wird. **VON ANDEREM DECK** — eine Cartridge, die auf einem anderen Deck erstellt wurde.
3. **CARTRIDGE ERSTELLEN.** Schreibt die Spieleliste und ihre Cover auf die Karte, damit ein anderes Steam Deck mit Cartridge sie samt Covern übernimmt. Schreibt **nur** in den Ordner `/.cartridge/`; ROMs und deine anderen Dateien bleiben unberührt.
4. **Jetzt prüfen.** Prüft sofort. Normalerweise nicht nötig: Das Plugin prüft selbst, wenn eine Karte eingesteckt oder entfernt wird.
5. **ALLES ZURÜCK.** Zeigt alle Spiele, die das Plugin ausgeblendet hat — z. B. vor dem Deinstallieren. Schaltet dabei den Beobachtungsmodus ein.
6. **Beobachtungsmodus.** **Nach der Installation an — einmal ausschalten**, sonst funktioniert Hot-Swap nicht (Details oben).
7. **Sprache.** Öffnet eine eigene Seite: 13 Sprachen oder „Wie in Steam“.
8. **Familienmodus.** Spiele von Karten und Laufwerken für alle Konten dieses Decks (Details oben).
9. **Bei fremden Karten und Laufwerken fragen.** Fragt, bevor Spiele von einer Cartridge eines anderen Decks hinzugefügt werden.

Direkt unter **CARTRIDGE ERSTELLEN** liegt die Taste **Spielemanager** (Abschnitt 8).

<p align="center"><img src="docs/media/guide/02_panel_more.png" alt="Cartridge-Panel: Grafiken, Schlüssel, Emulatoren, Protokoll und ein USB-Laufwerk" width="100%"></p>

10. **Grafiken von Karte oder Laufwerk.** Übernimmt Cover von einer Cartridge. Nur fehlende — selbst gesetzte Cover werden nie ersetzt.
11. **Grafiken von SteamGridDB.** Lädt Cover, die weder die Karte noch du hast. Braucht einen kostenlosen SteamGridDB-Schlüssel (12).
12. **Schlüssel eingeben…** Öffnet die Schlüsselseite ([Abschnitt 5](#5-steamgriddb-schlüssel)).
13. **EMULATOREN.** Der Emulator je Plattform: **AUTOMATISCH GEFUNDEN**, **MANUELL GESETZT** oder **NICHT GEFUNDEN**. Lässt sich von Hand setzen.
14. **ERNEUT SUCHEN.** Sucht erneut nach Emulatoren — nach der Installation eines neuen.
15. **Protokoll.** Letzte Ereignisse: Karte eingesteckt oder entfernt, Spiele ein- oder ausgeblendet, Fehler.
16. **Ein USB-Laufwerk im Slot.** Mit **USB** markiert. **NEU** — noch nicht als Cartridge freigegeben.
17. **NEUE SPIELE: n → HINZUFÜGEN.** Auf der Karte oder dem Laufwerk gibt es neue Spiele. Öffnet das Fenster „Cartridge gefunden“ (Abschnitt 3).
18. **CARTRIDGE ERSTELLEN** — wie (3), für das Laufwerk.

Unten im Panel öffnet **HILFE → Fehler melden** eine Seite mit QR-Code zum Fehlerformular auf GitHub, den Versionen zum Eintragen und **Protokoll in Downloads speichern** für die Datei zum Anhängen. Der SteamGridDB-Schlüssel steht nie im Protokoll.

#### 2. Ein neues USB-Laufwerk

<p align="center"><img src="docs/media/guide/03_external_drive.png" alt="Hinweis zum externen Laufwerk" width="100%"></p>

Auf einem USB-Stick oder einer SSD können deine eigenen Dateien liegen, daher fragt Cartridge **einmal pro neuem Laufwerk**, bevor es benutzt wird. SD-Karten im Kartenschacht bekommen diese Frage nicht.

1. Das Laufwerk: Name, Größe, gefundene Spiele.
2. **ALS CARTRIDGE NUTZEN.** Ab jetzt funktioniert das Laufwerk genau wie eine SD-Karte: rein — Spiele erscheinen, raus — sie verschwinden.
3. **Nicht jetzt.** Nichts passiert; beim nächsten Einstecken wird erneut gefragt. Der Fokus startet hier, ein versehentliches A ändert also nichts.

> [!IMPORTANT]
> Das Laufwerk muss eines sein, das SteamOS selbst einbindet — formatiere es in Steam (**Einstellungen → Speicher**). Cartridge bindet keine Laufwerke ein, formatiert und repariert sie nie.
> **SteamOS-Bootlaufwerke bleiben unberührt:** Ein USB-Stick oder eine Karte, von der SteamOS bootet — z. B. ein Recovery-Image —, wird erkannt und nie als Cartridge benutzt. Das Panel markiert sie als „SteamOS-Boot-USB-Stick — wird nicht als Cartridge verwendet“.

#### 3. Cartridge gefunden

<p align="center"><img src="docs/media/guide/04_cartridge_found.png" alt="Fenster „Cartridge gefunden“" width="100%"></p>

Öffnet sich, wenn du eine Karte oder ein Laufwerk mit Spielen einsteckst, die noch nicht in deiner Bibliothek sind (auch direkt nach der Anmeldung bei Steam, sobald sie abgeschlossen ist).

1. Was eingesteckt wurde und wie viele Spiele darauf sind.
2. **Alle / keine** — alle Häkchen auf einmal setzen oder entfernen. Der Fokus startet hier, ein versehentliches A schaltet nur die Häkchen um.
3. Ein Häkchen pro Spiel. Entferne es bei Spielen, die du nicht willst. Ein Spiel mit „braucht Emulator“ wartet, bis ein Emulator gesetzt ist (Abschnitt 4).

Weiter unten: **Ab jetzt alle Spiele ohne Nachfrage hinzufügen** und die Tasten **AUSGEWÄHLTE HINZUFÜGEN** und **Nicht jetzt**. „Nicht jetzt“ gilt bis zum nächsten Einstecken und nur für das aktuelle Steam-Konto.

#### 4. Kein Emulator

Brauchen Spiele einen Emulator, den Cartridge nicht findet, erscheint „KEIN EMULATOR“: eine Zeile pro Plattform, Emulator-Datei **WÄHLEN**, dann **OK** oder **ÜBERSPRINGEN**. Die anderen Spiele werden sofort hinzugefügt; Spiele ohne Emulator warten im Plugin. Der Pfad wird nur auf diesem Deck gespeichert, auf die Karte wird nichts geschrieben.

#### 5. SteamGridDB-Schlüssel

<p align="center"><img src="docs/media/guide/05_key.png" alt="Seite für den SteamGridDB-Schlüssel" width="100%"></p>

Einen kostenlosen Schlüssel gibt es auf [steamgriddb.com](https://www.steamgriddb.com/profile/preferences/api) (Profil → Preferences → API). Drei Wege, ihn einzutragen:

- **① Von Hand eingeben** — 32 Zeichen mit der Deck-Tastatur, dann **Save key**.
- **② Vom Handy** — **Show QR code**, mit einem Handy im **selben WLAN** scannen, den Schlüssel auf der geöffneten Seite einfügen. Sie schließt sich, sobald der Schlüssel ankommt.
- **③ Aus Datei** — `cartridge_key.txt` mit dem Schlüssel in den Home-Ordner, Desktop, Downloads oder Dokumente legen. Danach erinnert dich das Plugin, die Datei zu löschen, weil der Schlüssel darin im Klartext steht.

Der Schlüssel bleibt nur auf deinem Deck und landet nie im Protokoll oder auf einer Karte.

#### 6. Erster Start nach dem alten Skript

Findet Cartridge früher ausgeblendete Spiele (z. B. vom alten Cartridge-Skript), zeigt es **ERSTER START · PLAYER 1 READY**: **ALLE KARTENSPIELE ANVERTRAUEN**, **Einzeln auswählen** oder **So lassen**. Andere ausgeblendete Spiele bleiben unberührt.

#### 7. Versteckte Spiele

Ältere Versionen konnten ein Spiel ausgeblendet lassen, obwohl sein Laufwerk steckt. Cartridge findet solche Spiele einmal und zeigt **VERSTECKTE SPIELE**: die anzuzeigenden ankreuzen → **MARKIERTE ZEIGEN**, oder **Versteckt lassen** für Spiele, die du selbst ausgeblendet hast. Die Antwort wird gemerkt, es fragt nicht wieder.

#### 8. Spielemanager

<p align="center"><img src="docs/media/guide/06_manager.png" alt="Spielemanager: Von und Nach, Emulatorspiele und PC-Spiele, Tasten" width="100%"></p>

Der erste Tab, **SPIELVERWALTUNG** (der Screenshot zeigt 0.3.24, noch ohne Tabs). Links — **Von** und **Nach** (**⇅ tauschen** dreht sie um), mit Anzahl der Spiele und freiem Platz. Rechts — die Spiele des Laufwerks **Von**, Emulator- und PC-Spiele getrennt; die gewünschten ankreuzen. Unten — wie viel ausgewählt ist und ob es passt, dann **Verschieben** · **Kopieren** · **Abbrechen** · **Löschen**. Während Dateien kopiert oder gelöscht werden, zeigt ein kleines Fenster den Fortschritt:

<p align="center"><img src="docs/media/guide/07_progress.png" alt="Fortschrittsfenster: Steam Deck, Kopieren, 2 von 5" width="60%"> <img src="docs/media/guide/08_delete.png" alt="Endgültig löschen? Ja, löschen / Nein" width="60%"></p>

**Löschen** fragt immer noch einmal nach — **„Endgültig löschen?“** — und entfernt die Dateien der gewählten Spiele, ihre Cover und ihre Steam-Verknüpfungen (samt Spielzeit). Liegt dasselbe Spiel noch auf einem anderen Laufwerk, bleiben Verknüpfung und Spielzeit erhalten. (Screenshots: englische Version des Plugins.)

Die einzige Wahrheit ist das Laufwerk: Ist ein Spiel auf einem eingesteckten Laufwerk nicht mehr da (zum Beispiel im Desktop-Modus gelöscht), entfernt Cartridge seine Verknüpfung selbst. Von Hand in Steam hinzugefügte Verknüpfungen werden nur ausgeblendet. Sind alle Spiele eines Ordners auf einmal weg oder liest sich das Laufwerk mit Fehlern, entfernt Cartridge nichts und fragt zuerst.

Verknüpfung in Steam selbst entfernt? Im Panel erscheint **VON DIR ENTFERNT: N → ZURÜCKHOLEN** — Spiel ankreuzen, und es kehrt in die Bibliothek zurück.

</details>

### 🧰 Optionaler Helfer: Cartridge Unpacker
Ein eigenes Skript für den Desktop-Modus, nicht Teil des Plugins. Rechtsklick in Dolphin:
- **Dateisystem anlegen** auf einem Laufwerk — legt `Proton/PC/Games`, `Proton/PC/Covers` und die angekreuzten Ordner `Emulation/roms/<System>` an. Nur Ordner, nichts wird formatiert.
- **Entpacken** auf einem Installer oder Archiv eines PC-Spiels — installiert es in einer Wegwerf-Sandbox von Proton (Steam ist nicht beteiligt, nichts kommt in die Bibliothek) und legt den fertigen Spielordner aufgeräumt nach `Proton/PC/Games/<Spiel>/`: eine Start-`.exe` im Hauptordner, Deinstallationsprogramme und Laufzeit-Installer nach `Downloads/PC/<Spiel>/`.
- Getestet mit Inno-Setup-Installern; GOG-Installer (stille Installation), NSIS, MSI und zip- / 7z- / rar-Archive werden unterstützt.
- Installation: `cartridge_unpacker_de.sh` nach `/home/deck/.local/bin` legen und doppelt anklicken. Download: [tools/cartridge_unpacker](tools/cartridge_unpacker).

### Gut zu wissen
> [!TIP]
> **Zwischen Herausziehen und Einstecken musst du nicht warten** — SteamOS gibt eine Karte in etwa 0,05 Sekunden frei. Gemessen auf einem echten Steam Deck: nach dem Herausziehen verschwinden ihre Spiele in etwa 1,5 Sekunden.
> **Nach dem Einstecken einen Moment Geduld.** Wurde die Karte bei eingeschaltetem Deck herausgezogen, prüft und repariert SteamOS beim nächsten Einstecken zuerst ihr Dateisystem und bindet sie erst danach ein. Bei einer 1,5-TB-Karte dauerte das 11–15 Sekunden, bei einer kleinen 2-GB-Karte unter 1 Sekunde. Das macht SteamOS selbst, nicht das Plugin: Cartridge zeigt die Spiele 1–2 Sekunden, nachdem das System die Karte eingebunden hat.
> Wird eine Karte gar nicht erkannt, nimm sie heraus und stecke sie erneut ein, bis sie einrastet.

> [!CAUTION]
> **Ziehe die SD-Karte oder ein externes Laufwerk niemals heraus, während ein Spiel davon läuft.** Spiel und Emulator lesen gerade ihre Dateien von diesem Laufwerk und schreiben deine Spielstände darauf. Wird es herausgezogen, stürzt das Spiel ab, und der Spielstand oder sogar das Dateisystem der Karte können beschädigt werden. So funktioniert jedes Speichermedium (genauso an jedem PC oder jeder Konsole) — das ist keine Einschränkung von Cartridge. Erst das Spiel schließen, dann die Karte wechseln — direkt im Spielmodus, ohne Zusatzschritte.

> [!IMPORTANT]
> Laufwerke müssen von SteamOS selbst eingebunden werden — formatiere sie in Steam (**Einstellungen → Speicher**). Cartridge bindet keine Laufwerke ein, formatiert und repariert sie nie. Es arbeitet nur mit deinen eigenen Spielen und lädt nichts herunter — weder Spiele noch ROMs.
> **SteamOS-Bootlaufwerke bleiben unberührt:** Ein USB-Stick oder eine Karte, von der SteamOS bootet — z. B. ein Recovery-Image —, wird erkannt und nie als Cartridge benutzt. Das Panel markiert sie als „SteamOS-Boot-USB-Stick — wird nicht als Cartridge verwendet“.

---

### 🐞 Found a bug? · Нашли ошибку? · Fehler gefunden?
In the plugin: **HELP → Report a bug** (QR code + log). Or here: **[Issues → New issue](https://github.com/German-Wejt-Update/Steam-Deck-Cartridge/issues/new/choose)** — a short form asks for everything needed. One problem per report.
В плагине: **ПОМОЩЬ → Сообщить об ошибке** (QR-код + журнал). Или здесь: **[Issues → New issue](https://github.com/German-Wejt-Update/Steam-Deck-Cartridge/issues/new/choose)** — короткая форма спросит всё нужное. Одна проблема — одно сообщение.
Im Plugin: **HILFE → Fehler melden** (QR-Code + Protokoll). Oder hier: **[Issues → New issue](https://github.com/German-Wejt-Update/Steam-Deck-Cartridge/issues/new/choose)**. Ein Problem pro Meldung.

### Disclaimer
Cartridge is an independent fan project. It is not affiliated with or endorsed by Valve, Steam, EmuDeck, SteamGridDB or Decky Loader. It works only with games and ROMs you legally own and contains no games, ROMs, BIOS files or links to them. Use at your own risk and keep backups of important files.
Cartridge — независимый фанатский проект, не связан с Valve, Steam, EmuDeck, SteamGridDB и Decky Loader. Работает только с играми и ROM, которыми вы владеете законно; не содержит игр, ROM, BIOS и ссылок на них. Используйте на свой риск и делайте резервные копии важных файлов.
Cartridge ist ein unabhängiges Fanprojekt ohne Verbindung zu Valve, Steam, EmuDeck, SteamGridDB oder Decky Loader. Es arbeitet nur mit legal erworbenen Spielen und ROMs und enthält keine Spiele, ROMs, BIOS-Dateien oder Links darauf. Nutzung auf eigenes Risiko — sichere wichtige Dateien.

### 🛠 Build from source · Сборка из исходников · Aus dem Quellcode bauen
The full plugin source is in this repository (`src/` — interface, `main.py` + `py_modules/` — backend). A build from it is byte-for-byte identical to the files in the release `Cartridge.zip`.

Needs Node.js 24 and npm:
```bash
npm ci
npm run build                      # rollup -c → dist/index.js
mkdir -p out/Cartridge/dist
cp -a LICENSE main.py package.json plugin.json assets py_modules out/Cartridge/
cp dist/index.js out/Cartridge/dist/
cd out && zip -r -X Cartridge.zip Cartridge
```
Install the resulting `Cartridge.zip` the same way: Decky → Developer → Install Plugin from ZIP file. The automated test suite is kept with the development copy and isn't published yet.

Полный исходный код плагина лежит в этом репозитории; сборка из него совпадает с файлами в `Cartridge.zip` из релиза байт в байт. Команды — выше.
Der vollständige Quellcode liegt in diesem Repository; ein Build daraus ist byte-genau identisch mit den Dateien in der Release-`Cartridge.zip`. Befehle siehe oben.

### Legacy script
The original Python script (2026, frozen) is kept in [`legacy/`](legacy/) for history, under its own MIT license. It is no longer developed and is replaced by the plugin.

### License
The plugin is licensed under [GPL-3.0](LICENSE). Fonts: IBM Plex Mono and Press Start 2P (SIL Open Font License).

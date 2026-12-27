<p align="center">
  <img src="docs/media/banner.png" alt="Cartridge — SD cards and USB drives as game cartridges for Steam Deck" width="100%">
</p>

<p align="center">
  <a href="https://github.com/German-Wejt-Update/Steam-Deck-Cartridge/releases/latest"><img src="https://img.shields.io/github/v/release/German-Wejt-Update/Steam-Deck-Cartridge?style=for-the-badge&color=ffb028&label=release" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/Decky%20Loader-plugin-8b5cf6?style=for-the-badge" alt="Decky Loader plugin">
  <img src="https://img.shields.io/badge/Steam%20Deck-SteamOS-1a9fff?style=for-the-badge&logo=steamdeck&logoColor=white" alt="Steam Deck">
  <img src="https://img.shields.io/badge/license-GPL--3.0-blue?style=for-the-badge" alt="GPL-3.0">
  <a href="https://github.com/German-Wejt-Update/Steam-Deck-Cartridge/actions/workflows/check.yml"><img src="https://img.shields.io/github/actions/workflow/status/German-Wejt-Update/Steam-Deck-Cartridge/check.yml?branch=main&style=for-the-badge&label=check" alt="Check"></a>
</p>

<p align="center">
  <a href="#english"><img src="https://img.shields.io/badge/English-2b3a33?style=for-the-badge" alt="English"></a>
  <a href="https://github.com/German-Wejt-Update/Steam-Deck-Cartridge-RU"><img src="https://img.shields.io/badge/%D0%A0%D1%83%D1%81%D1%81%D0%BA%D0%B8%D0%B9-2b3a33?style=for-the-badge" alt="Русский"></a>
  <a href="#german"><img src="https://img.shields.io/badge/Deutsch-2b3a33?style=for-the-badge" alt="Deutsch"></a>
</p>

---

<a id="english"></a>

## English

https://github.com/user-attachments/assets/c3b95975-9d35-4a4e-ab6f-45afb3b51a06

<details>
<summary><b>What's new in the update — a 2-minute video</b></summary>

https://github.com/user-attachments/assets/ff0ea087-ef67-4f9f-9d76-c7bc05d55d26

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

The first tab, **GAME MANAGEMENT** (the screenshot shows the previous version, before the tabs). On the left — **From** and **To** (**⇅ swap** turns them around), with the number of games and free space. On the right — the games of the **From** drive, emulator games and PC games separately; tick the ones you need. At the bottom — how much is selected and whether it fits, then **Move** · **Copy** · **Cancel** · **Delete**. While the files are being copied or deleted, a small window shows the progress:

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
- Install: put `cartridge_unpacker_en.sh` (German: `cartridge_unpacker_de.sh`) into `/home/deck/.local/bin` and double-click it. Download: [tools/cartridge_unpacker](tools/cartridge_unpacker).

### Good to know
> [!TIP]
> **You don't need to wait between pulling a card out and putting one in** — SteamOS releases a card in about 0.05 seconds. Measured on a real Steam Deck: after you pull a card, its games disappear in about 1.5 seconds.
> **After inserting, give it a moment.** If the card was pulled out while the Deck was on, SteamOS first checks and repairs the card's file system on the next insertion, and only then makes it available. On a 1.5 TB card this took 11–15 seconds, on a small 2 GB card under 1 second. This is SteamOS itself, not the plugin: Cartridge shows the games 1–2 seconds after the system has made the card available.
> If a card isn't detected at all, take it out and push it in again until it clicks.

> [!TIP]
> **For big games, use a fast USB drive.** The speed on the package is an "up to" figure, and usually for reading. Cheap drives write much slower: a 64 GB USB 3.2 stick in our test wrote only about 7 MB/s, so copying a 12.7 GB Switch game took about half an hour. Choose a drive that writes 100 MB/s or more in independent reviews — then the same game copies in 2–3 minutes. The Steam Deck's USB-C port is not the limit: it runs at 5 Gbit/s.

> [!CAUTION]
> **Never pull out the SD card or an external drive while a game from it is running.** The game and the emulator read their files and write your saves to that drive right now. Pulling it out will crash the game, and the save or even the card's file system can be damaged. This is how every storage device works (the same goes for any PC or console), not a limit of Cartridge. Close the game first, then swap the card — in Game Mode, without any extra steps.

> [!IMPORTANT]
> Drives must be ones SteamOS mounts by itself — format them in Steam (**Settings → Storage**). Cartridge never mounts, formats or repairs drives. It works only with games you own; it doesn't download games or ROMs.
> **SteamOS boot drives are left alone:** a USB drive or card that SteamOS boots from — for example, a recovery image — is recognised and never used as a cartridge. The panel marks it "SteamOS boot USB drive — not used as a cartridge".

---

<a id="german"></a>

## Deutsch

https://github.com/user-attachments/assets/ed32b586-f1d3-4d04-85f9-280d97ea12c1

<details>
<summary><b>Was ist neu im Update — Video, 2 Minuten</b></summary>

https://github.com/user-attachments/assets/759a22a0-3133-46b5-a09c-71e00bb22f58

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

Der erste Tab, **SPIELVERWALTUNG** (der Screenshot zeigt die vorige Version, noch ohne Tabs). Links — **Von** und **Nach** (**⇅ tauschen** dreht sie um), mit Anzahl der Spiele und freiem Platz. Rechts — die Spiele des Laufwerks **Von**, Emulator- und PC-Spiele getrennt; die gewünschten ankreuzen. Unten — wie viel ausgewählt ist und ob es passt, dann **Verschieben** · **Kopieren** · **Abbrechen** · **Löschen**. Während Dateien kopiert oder gelöscht werden, zeigt ein kleines Fenster den Fortschritt:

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

> [!TIP]
> **Für große Spiele einen schnellen USB-Stick nehmen.** Die Geschwindigkeit auf der Verpackung ist ein „bis zu“-Wert und gilt meist fürs Lesen. Günstige Sticks schreiben viel langsamer: Ein 64-GB-Stick mit USB 3.2 schrieb in unserem Test nur etwa 7 MB/s, ein 12,7-GB-Switch-Spiel zu kopieren dauerte so etwa eine halbe Stunde. Nimm einen Stick, der in unabhängigen Tests 100 MB/s oder mehr schreibt — dann ist dasselbe Spiel in 2–3 Minuten kopiert. Der USB-C-Anschluss des Steam Deck bremst nicht: Er läuft mit 5 Gbit/s.

> [!CAUTION]
> **Ziehe die SD-Karte oder ein externes Laufwerk niemals heraus, während ein Spiel davon läuft.** Spiel und Emulator lesen gerade ihre Dateien von diesem Laufwerk und schreiben deine Spielstände darauf. Wird es herausgezogen, stürzt das Spiel ab, und der Spielstand oder sogar das Dateisystem der Karte können beschädigt werden. So funktioniert jedes Speichermedium (genauso an jedem PC oder jeder Konsole) — das ist keine Einschränkung von Cartridge. Erst das Spiel schließen, dann die Karte wechseln — direkt im Spielmodus, ohne Zusatzschritte.

> [!IMPORTANT]
> Laufwerke müssen von SteamOS selbst eingebunden werden — formatiere sie in Steam (**Einstellungen → Speicher**). Cartridge bindet keine Laufwerke ein, formatiert und repariert sie nie. Es arbeitet nur mit deinen eigenen Spielen und lädt nichts herunter — weder Spiele noch ROMs.
> **SteamOS-Bootlaufwerke bleiben unberührt:** Ein USB-Stick oder eine Karte, von der SteamOS bootet — z. B. ein Recovery-Image —, wird erkannt und nie als Cartridge benutzt. Das Panel markiert sie als „SteamOS-Boot-USB-Stick — wird nicht als Cartridge verwendet“.

---

### 🧪 Testing · Tests
**[Sivel](https://github.com/Sivel0302)** — official tester of Cartridge. Checks every build on Steam Deck, Steam Machine and a Linux PC before release.
**[Sivel](https://github.com/Sivel0302)** — offizieller Tester von Cartridge. Prüft jeden Build vor der Veröffentlichung auf Steam Deck, Steam Machine und Linux-PC.

### 🐞 Found a bug? · Fehler gefunden?
In the plugin: **HELP → Report a bug** (QR code + log). Or here: **[Issues → New issue](https://github.com/German-Wejt-Update/Steam-Deck-Cartridge/issues/new/choose)** — a short form asks for everything needed. One problem per report.
Im Plugin: **HILFE → Fehler melden** (QR-Code + Protokoll). Oder hier: **[Issues → New issue](https://github.com/German-Wejt-Update/Steam-Deck-Cartridge/issues/new/choose)**. Ein Problem pro Meldung.

### Disclaimer
Cartridge is an independent fan project. It is not affiliated with or endorsed by Valve, Steam, EmuDeck, SteamGridDB or Decky Loader. It works only with games and ROMs you legally own and contains no games, ROMs, BIOS files or links to them. Use at your own risk and keep backups of important files.
Cartridge ist ein unabhängiges Fanprojekt ohne Verbindung zu Valve, Steam, EmuDeck, SteamGridDB oder Decky Loader. Es arbeitet nur mit legal erworbenen Spielen und ROMs und enthält keine Spiele, ROMs, BIOS-Dateien oder Links darauf. Nutzung auf eigenes Risiko — sichere wichtige Dateien.

### 🛠 Build from source · Aus dem Quellcode bauen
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

Der vollständige Quellcode liegt in diesem Repository; ein Build daraus ist byte-genau identisch mit den Dateien in der Release-`Cartridge.zip`. Befehle siehe oben.

### Legacy script
The original Python script (2026, frozen) is kept in [`legacy/`](legacy/) for history, under its own MIT license. It is no longer developed and is replaced by the plugin.

### License
The plugin is licensed under [GPL-3.0](LICENSE). Fonts: IBM Plex Mono and Press Start 2P (SIL Open Font License).

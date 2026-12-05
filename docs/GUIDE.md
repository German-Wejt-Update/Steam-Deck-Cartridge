# Cartridge — how to use

**English** · [Русский](GUIDE_RU.md) · [Deutsch](GUIDE_DE.md) · [← README](../README.md)

Open Cartridge from the Quick Access menu (**…** button → Decky plug icon → **Cartridge**). The numbers below match the numbers on the screenshots.

## Two things to know first

### 👁 Observe mode — a safe preview, not surveillance

"Observe" means **the plugin observes your library, not you.** It is a dry run: Cartridge looks at the inserted cards and your Steam library and shows what it *would* do — "would hide 3, would show 29" — **without changing anything in Steam.**

- **It's on right after installation**, and the panel says **OBSERVE MODE IS ON**. This lets you check, before anything is touched, that the plugin understands your library correctly.
- **When you're happy, switch it off** in the settings (item 6 below). From then on, Cartridge really shows and hides games.
- **RESTORE ALL** switches it back on by itself, so games you just brought back are not hidden again.

> [!NOTE]
> **Cartridge collects nothing and sends nothing about you.** No analytics, no telemetry, no accounts. The only time it goes online is to download covers from SteamGridDB — and only if you switch that on and enter your own key; then it sends the game name to find its cover. The log stays on your Deck: it lands in Downloads only when you press **Save log**, and you decide whether to attach it to a bug report. The SteamGridDB key is never written to the log.

### 👪 Family mode — one Deck, several Steam accounts

- **On:** games from cards and drives are shown to **every Steam account on this Deck.** Add them once — the kids' account, your partner's and yours all see them while the card is in.
- **Off (default):** each account decides for itself. New games appear on an account only after someone on that account presses **ADD SELECTED**.
- Hot-swap works the same either way: pull the card out — its games hide on every account; put it back — they return.

> [!NOTE]
> The screenshots come from test builds with the English interface, so a few labels differ slightly from the release (for example, "card" where a USB drive now says "drive"). The buttons and how they work are the same. Account names are hidden.

## 1. The panel

<p align="center"><img src="media/guide/01_panel.png" alt="Cartridge panel: status, slot, buttons and settings" width="100%"></p>

1. **Status.** A green light means the plugin is connected to Steam. Your account name is shown next to it.
2. **Slot.** The inserted SD card or USB drive: its name, used space and how many games are on it. **MINE** — a card used on this Deck. **FROM ANOTHER DECK** — a cartridge made on someone else's Deck.
3. **MAKE CARTRIDGE.** Writes the list of games and their artwork onto the card, so another Steam Deck with Cartridge picks them up with covers. Writes **only** into the `/.cartridge/` folder; ROMs and your other files are not touched.
4. **Check now.** Runs a check right away. Normally you never need it: the plugin checks by itself when a card is inserted or removed.
5. **RESTORE ALL.** Shows every game the plugin has hidden — for example, before uninstalling. It also turns on Observe mode, so the games are not hidden again.
6. **Observe mode.** **On after installation.** The plugin only shows what it would do and changes nothing in Steam (details above). Switch it off when you're ready.
7. **Language.** 13 languages, or "Same as Steam".
8. **Family mode.** Games from cards and drives for every account on this Deck (details above).
9. **Ask about foreign cards and drives.** Asks before adding games from a cartridge made on another Deck.

<p align="center"><img src="media/guide/02_panel_more.png" alt="Cartridge panel: artwork, key, emulators, log and a USB drive" width="100%"></p>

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

## 2. A new USB drive

<p align="center"><img src="media/guide/03_external_drive.png" alt="External drive warning" width="100%"></p>

A USB flash drive or SSD may hold your own files, so Cartridge asks **once for each new drive** before using it. SD cards in the card slot don't get this question.

1. The drive: name, size, how many games were found.
2. **USE AS CARTRIDGE.** From now on this drive works exactly like an SD card: insert — games appear, pull out — they hide.
3. **Not now.** Nothing happens; you'll be asked again the next time you insert it. The focus starts here, so an accidental press of A changes nothing.

> [!IMPORTANT]
> The drive must be one that SteamOS mounts by itself — format it in Steam (**Settings → Storage**). Cartridge never mounts, formats or repairs drives.

## 3. Cartridge found

<p align="center"><img src="media/guide/04_cartridge_found.png" alt="Cartridge found window" width="100%"></p>

Opens when you insert a card or drive with games that aren't in your library yet (also right after you log in to Steam, once the login has finished).

1. What was inserted and how many games are on it.
2. **All / none** — tick or untick every game at once. The focus starts here, so an accidental A only toggles the ticks.
3. One tick per game. Untick the games you don't want. A game marked "needs emulator" waits until an emulator is set (section 4).

Further down: **From now on add all games from this card without asking**, and the buttons **ADD SELECTED** and **Not now**. "Not now" lasts until the next insertion and applies only to the current Steam account.

## 4. No emulator

If games need an emulator that Cartridge can't find, it shows a "NO EMULATOR" window: one row per platform, **CHOOSE** an emulator file, then **OK** or **SKIP**. The other games are added right away; games without an emulator wait in the plugin. The path is remembered only on this Deck, nothing is written to the card.

## 5. SteamGridDB key

<p align="center"><img src="media/guide/05_key.png" alt="SteamGridDB key page" width="100%"></p>

Get a free API key at [steamgriddb.com](https://www.steamgriddb.com/profile/preferences/api) (profile → Preferences → API). There are three ways to put it in:

- **① Type it in** — 32 characters with the Deck keyboard, then **Save key**.
- **② From your phone** — **Show QR code**, scan it with a phone on the **same Wi-Fi**, paste the key on the page that opens. The page closes by itself once the key arrives.
- **③ From a file** — put `cartridge_key.txt` with the key into your home folder, Desktop, Downloads or Documents. After reading it the plugin reminds you to delete the file, because it holds the key in plain text.

The key is stored only on your Deck and never goes to the log or onto a card.

## 6. First run with the old script

If Cartridge finds games hidden earlier (for example, by the old Cartridge script), it shows **FIRST RUN · PLAYER 1 READY**: **TRUST ALL CARD GAMES**, **Choose one by one**, or **Keep as is**. Other hidden games are left untouched.

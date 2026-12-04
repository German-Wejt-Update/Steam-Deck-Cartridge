<p align="center">
  <img src="docs/media/banner.png" alt="Cartridge — coming soon" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/status-coming%20soon-ffb028?style=for-the-badge" alt="Coming soon">
  <img src="https://img.shields.io/badge/Decky%20Loader-plugin-8b5cf6?style=for-the-badge" alt="Decky Loader plugin">
  <img src="https://img.shields.io/badge/Steam%20Deck-SteamOS-1a9fff?style=for-the-badge&logo=steamdeck&logoColor=white" alt="Steam Deck">
  <img src="https://img.shields.io/badge/license-MIT-blue?style=for-the-badge" alt="MIT">
</p>

<p align="center">
  <a href="#english">English</a> · <a href="#russian">Русский</a> · <a href="#german">Deutsch</a>
</p>

> [!NOTE]
> **Cartridge is now a Decky Loader plugin and is being tested on a real Steam Deck.** The code will be published here after thorough testing — no buggy releases. The old script is archived in [`legacy/`](legacy/).
> **Cartridge теперь плагин для Decky Loader и проходит тесты на настоящем Steam Deck.** Код появится здесь после тщательной проверки. Старый скрипт — в архиве [`legacy/`](legacy/).
> **Cartridge ist jetzt ein Decky-Loader-Plugin und wird auf einem echten Steam Deck getestet.** Der Code erscheint hier nach gründlichen Tests. Das alte Skript liegt im Archiv [`legacy/`](legacy/).

---

<a id="english"></a>

## English — coming soon

**Cartridge** turns microSD cards into real game cartridges for non-Steam games. Insert a card and its games appear in your library. Pull it out and they are gone. Right in Game Mode, with no extra steps.

### What it does
- **Hot-swap:** pull the card out and its games hide at once; put it back and they return. No "eject" button, just take the card out.
- **Any non-Steam games on the card:** emulator ROMs (EmuDeck) and PC game ports.
- **No Steam ROM Manager needed:** the plugin finds the games and launches them by itself.
- **New cards:** when a card with new games is inserted, the plugin offers to add them.
- **Covers:** missing covers are fetched from SteamGridDB. Covers you set yourself are never overwritten.
- **Family mode (optional):** games from the card are shown to every Steam account on the Deck. When it's off, new games appear only after you confirm.
- **Safe for SteamOS updates:** the plugin doesn't touch the system core.

### In progress
- External drives (USB flash drives, SSDs) working exactly like an SD card.
- "Make a cartridge": a card brings its games — with covers — to another person's Deck.
- Manual emulator choice when the plugin can't find one by itself.

### Good to know
> [!TIP]
> **After pulling a card out, wait a few seconds before putting it (or another one) back in.** This is only a recommendation, not a requirement — Cartridge also works with an instant swap. The reason is SteamOS itself, not the plugin: the system needs a moment to release the old card, and mounting a new one can take up to 10–15 seconds, especially on large cards. Cartridge simply waits until the system is done, then shows the games.

> [!CAUTION]
> **Never pull out the SD card or an external drive while a game from it is running.** The game and the emulator read their files and write your saves to that drive right now. Pulling it out will crash the game, and the save or even the card's file system can be damaged. This is how every storage device works (the same goes for any PC or console), not a limit of Cartridge. Close the game first, then swap the card — in Game Mode, without any extra steps.

### Status: coming soon
Being tested on a real Steam Deck. The repository will get the plugin, install guide and releases once everything is checked.

---

<a id="russian"></a>

## Русский — скоро

**Cartridge** превращает microSD-карты в настоящие игровые картриджи для сторонних (non-Steam) игр. Вставил карту — её игры появились в библиотеке. Вынул — исчезли. Прямо в игровом режиме, без лишних шагов.

### Что умеет
- **Горячая замена:** вынимаете карту — её игры сразу скрываются; вставляете — возвращаются. Никаких кнопок «извлечь», просто достаёте карту.
- **Любые сторонние игры на карте:** ROM-ы эмуляторов (EmuDeck) и порты игр для ПК.
- **Без Steam ROM Manager:** плагин сам находит игры и запускает их.
- **Новые карты:** если вставить карту с новыми играми, плагин предложит их добавить.
- **Обложки:** недостающие обложки подтягиваются со SteamGridDB. Обложки, которые вы поставили сами, никогда не перезаписываются.
- **Семейный режим (по желанию):** игры с карты видны всем аккаунтам Steam на Деке. Если он выключен, новые игры появляются только после вашего подтверждения.
- **Не боится обновлений SteamOS:** плагин не трогает ядро системы.

### В работе
- Внешние накопители (флешки, SSD) — работают так же, как SD-карта.
- «Сделать картридж»: карта приносит свои игры вместе с обложками на чужой Дек.
- Ручной выбор эмулятора, если плагин не нашёл его сам.

### Полезно знать
> [!TIP]
> **Вынув карту, подождите несколько секунд, прежде чем вставлять её же или другую.** Это лишь рекомендация, а не обязательное правило: Cartridge работает и при мгновенной замене. Причина в самой SteamOS, а не в плагине: системе нужно мгновение, чтобы отпустить старую карту, а подключение новой может занять до 10–15 секунд, особенно на больших картах. Cartridge просто дожидается, пока система закончит, и показывает игры.

> [!CAUTION]
> **Никогда не вынимайте SD-карту или внешний накопитель, пока с него запущена игра.** Игра и эмулятор прямо сейчас читают с этого накопителя свои файлы и пишут на него ваши сохранения. Если его выдернуть, игра вылетит, а сохранение или даже файловая система карты могут повредиться. Так устроен любой накопитель — то же самое будет на любом ПК или консоли, — это не ограничение Cartridge. Сначала закройте игру, потом меняйте карту — прямо в игровом режиме, без лишних шагов.

### Статус: скоро
Тестируется на настоящем Steam Deck. Плагин, инструкция по установке и релизы появятся здесь, когда всё будет проверено.

---

<a id="german"></a>

## Deutsch — demnächst

**Cartridge** macht microSD-Karten zu echten Spielmodulen für Nicht-Steam-Spiele. Karte rein — ihre Spiele erscheinen in der Bibliothek. Karte raus — sie verschwinden. Direkt im Spielmodus, ohne zusätzliche Schritte.

### Funktionen
- **Hot-Swap:** Karte herausziehen — ihre Spiele werden sofort ausgeblendet; wieder einstecken — sie kehren zurück. Keine „Auswerfen“-Taste, einfach die Karte herausnehmen.
- **Alle Nicht-Steam-Spiele auf der Karte:** Emulator-ROMs (EmuDeck) und PC-Spiele-Ports.
- **Ohne Steam ROM Manager:** das Plugin findet die Spiele selbst und startet sie.
- **Neue Karten:** wird eine Karte mit neuen Spielen eingesteckt, bietet das Plugin an, sie hinzuzufügen.
- **Cover:** fehlende Cover werden von SteamGridDB geholt. Selbst gesetzte Cover werden nie überschrieben.
- **Familienmodus (optional):** Spiele von der Karte sind für alle Steam-Konten auf dem Deck sichtbar. Ist er aus, erscheinen neue Spiele erst nach deiner Bestätigung.
- **Sicher bei SteamOS-Updates:** das Plugin greift nicht in den Systemkern ein.

### In Arbeit
- Externe Laufwerke (USB-Sticks, SSDs), die genau wie eine SD-Karte funktionieren.
- „Cartridge erstellen“: eine Karte bringt ihre Spiele samt Covern auf das Deck einer anderen Person.
- Manuelle Emulatorwahl, wenn das Plugin keinen findet.

### Gut zu wissen
> [!TIP]
> **Nach dem Herausziehen einer Karte ein paar Sekunden warten, bevor du sie (oder eine andere) wieder einsteckst.** Das ist nur eine Empfehlung, keine Pflicht — Cartridge funktioniert auch bei sofortigem Wechsel. Der Grund liegt in SteamOS selbst, nicht im Plugin: das System braucht einen Moment, um die alte Karte freizugeben, und das Einbinden einer neuen kann bis zu 10–15 Sekunden dauern, vor allem bei großen Karten. Cartridge wartet einfach, bis das System fertig ist, und zeigt dann die Spiele.

> [!CAUTION]
> **Ziehe die SD-Karte oder ein externes Laufwerk niemals heraus, während ein Spiel davon läuft.** Spiel und Emulator lesen gerade ihre Dateien von diesem Laufwerk und schreiben deine Spielstände darauf. Wird es herausgezogen, stürzt das Spiel ab, und der Spielstand oder sogar das Dateisystem der Karte können beschädigt werden. So funktioniert jedes Speichermedium (genauso an jedem PC oder jeder Konsole) — das ist keine Einschränkung von Cartridge. Erst das Spiel schließen, dann die Karte wechseln — direkt im Spielmodus, ohne Zusatzschritte.

### Status: demnächst
Wird auf einem echten Steam Deck getestet. Plugin, Installationsanleitung und Releases erscheinen hier, sobald alles geprüft ist.

---

### 🐞 Found a bug? · Нашли ошибку? · Fehler gefunden?
Please report it here: **[Issues → New issue](https://github.com/German-Wejt-Update/Steam-Deck-Cartridge-Script/issues/new/choose)** — a short form asks for everything needed (plugin and SteamOS version, what you did, what happened, screenshots, log). One problem per report.
Пожалуйста, сообщите здесь: **[Issues → New issue](https://github.com/German-Wejt-Update/Steam-Deck-Cartridge-Script/issues/new/choose)** — короткая форма спросит всё нужное (версии плагина и SteamOS, что делали, что произошло, скриншоты, журнал). Одна проблема — одно сообщение.
Bitte hier melden: **[Issues → New issue](https://github.com/German-Wejt-Update/Steam-Deck-Cartridge-Script/issues/new/choose)** — ein kurzes Formular fragt alles Nötige ab. Ein Problem pro Meldung.

### Legacy script
The original Python script (2026, frozen) is kept in [`legacy/`](legacy/) for history. It is no longer developed and is replaced by the plugin.

### License
[MIT](LICENSE)

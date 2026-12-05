# Cartridge — Anleitung

[English](GUIDE.md) · [Русский](GUIDE_RU.md) · **Deutsch** · [← README](../README.md#german)

Cartridge öffnest du über das Schnellzugriffsmenü: Taste **…** → Decky-Stecker-Symbol → **Cartridge**. Die Nummern unten entsprechen den Nummern auf den Screenshots.

## Zuerst zwei wichtige Dinge

### 👁 Beobachtungsmodus — eine sichere Vorschau, keine Überwachung

„Beobachten“ heißt: **Das Plugin beobachtet deine Bibliothek, nicht dich.** Es ist ein Probelauf: Cartridge schaut sich die eingesteckten Karten und deine Steam-Bibliothek an und zeigt, was es *tun würde* — „würde 3 ausblenden, 29 anzeigen“ — **ohne irgendetwas in Steam zu ändern.**

- **Direkt nach der Installation ist er an**, und im Panel steht **BEOBACHTUNGSMODUS AKTIV**. So kannst du prüfen, ob das Plugin deine Bibliothek richtig versteht, bevor es etwas anfasst.
- **Wenn alles passt, schalte ihn aus** (Punkt 6 unten). Ab dann blendet Cartridge Spiele wirklich ein und aus.
- **ALLES ZURÜCK** schaltet ihn von selbst wieder ein, damit gerade zurückgeholte Spiele nicht erneut ausgeblendet werden.

> [!NOTE]
> **Cartridge sammelt nichts über dich und sendet nichts.** Keine Analyse, keine Telemetrie, kein Konto. Online geht es nur, um Cover von SteamGridDB zu laden — und nur, wenn du das einschaltest und deinen eigenen Schlüssel einträgst; dann sendet es den Spielnamen, um das Cover zu finden. Das Protokoll bleibt auf deinem Deck: In Downloads landet es nur, wenn du **Protokoll speichern** drückst, und ob du es an eine Fehlermeldung hängst, entscheidest du. Der SteamGridDB-Schlüssel steht nie im Protokoll.

### 👪 Familienmodus — ein Deck, mehrere Steam-Konten

- **An:** Spiele von Karten und Laufwerken sind für **alle Steam-Konten auf diesem Deck** sichtbar. Einmal hinzufügen — und das Konto der Kinder, deines und das deines Partners sehen sie, solange die Karte steckt.
- **Aus (Standard):** Jedes Konto entscheidet selbst. Neue Spiele erscheinen bei einem Konto erst, wenn dort **AUSGEWÄHLTE HINZUFÜGEN** gedrückt wird.
- Hot-Swap funktioniert in beiden Fällen gleich: Karte raus — ihre Spiele verschwinden bei allen Konten; Karte rein — sie sind zurück.

> [!NOTE]
> Die Screenshots stammen aus Testversionen mit englischer Oberfläche, daher weichen ein paar Beschriftungen leicht ab (z. B. „card“, wo bei einem USB-Stick jetzt „drive“ steht). Die Tasten und ihre Funktion sind gleich. Kontonamen sind ausgeblendet.

## 1. Das Panel

<p align="center"><img src="media/guide/01_panel.png" alt="Cartridge-Panel: Status, Slot, Tasten und Einstellungen" width="100%"></p>

1. **Status.** Grünes Licht — das Plugin ist mit Steam verbunden. Daneben steht dein Konto.
2. **Slot.** Die eingesteckte SD-Karte oder das USB-Laufwerk: Name, belegter Platz, Anzahl der Spiele. **MEINE** — eine Karte, die auf diesem Deck benutzt wird. **VON ANDEREM DECK** — eine Cartridge, die auf einem anderen Deck erstellt wurde.
3. **CARTRIDGE ERSTELLEN.** Schreibt die Spieleliste und ihre Cover auf die Karte, damit ein anderes Steam Deck mit Cartridge sie samt Covern übernimmt. Schreibt **nur** in den Ordner `/.cartridge/`; ROMs und deine anderen Dateien bleiben unberührt.
4. **Jetzt prüfen.** Prüft sofort. Normalerweise nicht nötig: Das Plugin prüft selbst, wenn eine Karte eingesteckt oder entfernt wird.
5. **ALLES ZURÜCK.** Zeigt alle Spiele, die das Plugin ausgeblendet hat — z. B. vor dem Deinstallieren. Schaltet dabei den Beobachtungsmodus ein.
6. **Beobachtungsmodus.** **Nach der Installation an.** Das Plugin zeigt nur, was es tun würde, und ändert nichts in Steam (Details oben). Ausschalten, wenn du bereit bist.
7. **Sprache.** 13 Sprachen oder „Wie in Steam“.
8. **Familienmodus.** Spiele von Karten und Laufwerken für alle Konten dieses Decks (Details oben).
9. **Bei fremden Karten und Laufwerken fragen.** Fragt, bevor Spiele von einer Cartridge eines anderen Decks hinzugefügt werden.

<p align="center"><img src="media/guide/02_panel_more.png" alt="Cartridge-Panel: Grafiken, Schlüssel, Emulatoren, Protokoll und ein USB-Laufwerk" width="100%"></p>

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

## 2. Ein neues USB-Laufwerk

<p align="center"><img src="media/guide/03_external_drive.png" alt="Hinweis zum externen Laufwerk" width="100%"></p>

Auf einem USB-Stick oder einer SSD können deine eigenen Dateien liegen, daher fragt Cartridge **einmal pro neuem Laufwerk**, bevor es benutzt wird. SD-Karten im Kartenschacht bekommen diese Frage nicht.

1. Das Laufwerk: Name, Größe, gefundene Spiele.
2. **ALS CARTRIDGE NUTZEN.** Ab jetzt funktioniert das Laufwerk genau wie eine SD-Karte: rein — Spiele erscheinen, raus — sie verschwinden.
3. **Nicht jetzt.** Nichts passiert; beim nächsten Einstecken wird erneut gefragt. Der Fokus startet hier, ein versehentliches A ändert also nichts.

> [!IMPORTANT]
> Das Laufwerk muss eines sein, das SteamOS selbst einbindet — formatiere es in Steam (**Einstellungen → Speicher**). Cartridge bindet keine Laufwerke ein, formatiert und repariert sie nie.

## 3. Cartridge gefunden

<p align="center"><img src="media/guide/04_cartridge_found.png" alt="Fenster „Cartridge gefunden“" width="100%"></p>

Öffnet sich, wenn du eine Karte oder ein Laufwerk mit Spielen einsteckst, die noch nicht in deiner Bibliothek sind (auch direkt nach der Anmeldung bei Steam, sobald sie abgeschlossen ist).

1. Was eingesteckt wurde und wie viele Spiele darauf sind.
2. **Alle / keine** — alle Häkchen auf einmal setzen oder entfernen. Der Fokus startet hier, ein versehentliches A schaltet nur die Häkchen um.
3. Ein Häkchen pro Spiel. Entferne es bei Spielen, die du nicht willst. Ein Spiel mit „braucht Emulator“ wartet, bis ein Emulator gesetzt ist (Abschnitt 4).

Weiter unten: **Ab jetzt alle Spiele ohne Nachfrage hinzufügen** und die Tasten **AUSGEWÄHLTE HINZUFÜGEN** und **Nicht jetzt**. „Nicht jetzt“ gilt bis zum nächsten Einstecken und nur für das aktuelle Steam-Konto.

## 4. Kein Emulator

Brauchen Spiele einen Emulator, den Cartridge nicht findet, erscheint „KEIN EMULATOR“: eine Zeile pro Plattform, Emulator-Datei **WÄHLEN**, dann **OK** oder **ÜBERSPRINGEN**. Die anderen Spiele werden sofort hinzugefügt; Spiele ohne Emulator warten im Plugin. Der Pfad wird nur auf diesem Deck gespeichert, auf die Karte wird nichts geschrieben.

## 5. SteamGridDB-Schlüssel

<p align="center"><img src="media/guide/05_key.png" alt="Seite für den SteamGridDB-Schlüssel" width="100%"></p>

Einen kostenlosen Schlüssel gibt es auf [steamgriddb.com](https://www.steamgriddb.com/profile/preferences/api) (Profil → Preferences → API). Drei Wege, ihn einzutragen:

- **① Von Hand eingeben** — 32 Zeichen mit der Deck-Tastatur, dann **Save key**.
- **② Vom Handy** — **Show QR code**, mit einem Handy im **selben WLAN** scannen, den Schlüssel auf der geöffneten Seite einfügen. Sie schließt sich, sobald der Schlüssel ankommt.
- **③ Aus Datei** — `cartridge_key.txt` mit dem Schlüssel in den Home-Ordner, Desktop, Downloads oder Dokumente legen. Danach erinnert dich das Plugin, die Datei zu löschen, weil der Schlüssel darin im Klartext steht.

Der Schlüssel bleibt nur auf deinem Deck und landet nie im Protokoll oder auf einer Karte.

## 6. Erster Start nach dem alten Skript

Findet Cartridge früher ausgeblendete Spiele (z. B. vom alten Cartridge-Skript), zeigt es **ERSTER START · PLAYER 1 READY**: **ALLE KARTENSPIELE ANVERTRAUEN**, **Einzeln auswählen** oder **So lassen**. Andere ausgeblendete Spiele bleiben unberührt.

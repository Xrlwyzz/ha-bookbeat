# BookBeat für Home Assistant

[English documentation](README.en.md)

[![Validierung](https://github.com/Xrlwyzz/ha-bookbeat/actions/workflows/validate.yml/badge.svg)](https://github.com/Xrlwyzz/ha-bookbeat/actions/workflows/validate.yml)
[![Release](https://img.shields.io/github/v/release/Xrlwyzz/ha-bookbeat)](https://github.com/Xrlwyzz/ha-bookbeat/releases/latest)

Inoffizielle Integration für [BookBeat](https://www.bookbeat.com/market). Sie liest das gemeinsame Konto und alle Profile. Sie löst keine Benachrichtigungen aus und ändert weder Vertrag noch Wiedergabe. Änderungen an der Website können Anpassungen erfordern.

## Kontoland ab Version 1.3

Wähle bei der Anmeldung das Land aus, in dem das BookBeat-Konto registriert wurde. Die Systemeinstellung von Home Assistant dient nur als Vorschlag. Sprache und Kontoland sind unabhängig voneinander. Pro HA-Installation lässt sich ein Konto mit allen zugehörigen Profilen einrichten.

Alle 30 Länder der [BookBeat-Länderauswahl](https://www.bookbeat.com/market) stehen zur Verfügung. Die Integration zeigt den von BookBeat gemeldeten Betrag in der Währung des gewählten Marktes an. Sie rechnet keine Preise um.

| Währung | Land des Kontos |
| --- | --- |
| EUR | Belgien, Bulgarien, Deutschland, Estland, Finnland, Frankreich, Griechenland, Irland, Italien, Kroatien, Lettland, Litauen, Luxemburg, Malta, Niederlande, Österreich, Portugal, Rumänien, Slowakei, Slowenien, Spanien, Ungarn, Zypern |
| CHF | Schweiz |
| CZK | Tschechien |
| DKK | Dänemark |
| GBP | Vereinigtes Königreich |
| NOK | Norwegen |
| PLN | Polen |
| SEK | Schweden |

**Bestehende Einträge** verwenden weiterhin Deutschland, auch wenn Home Assistant auf ein anderes Land eingestellt ist. Bei einer erneuten Anmeldung ist das zuletzt verwendete Kontoland vorausgewählt. Entitäts-IDs und Statistiken bleiben erhalten.

Die öffentlichen Anmeldeseiten wurden für alle 30 Länder geprüft. Die vollständige Abfrage wurde mit einem deutschen Konto geprüft. Für die übrigen Länder wurden die Anfragen mit simulierten Antworten getestet. Abweichende Tarife oder Anmeldeverfahren können einzelne Funktionen einschränken.

## Sprachen und Update von Version 1.1

Anmeldung, Fehlermeldungen, Sensornamen, Attribute und Statusmeldungen sind in 18 Sprachen verfügbar. Deutsch, Englisch, Französisch, Spanisch, Italienisch, Niederländisch, Portugiesisch (Portugal und Brasilien), Schwedisch, Dänisch, Norwegisch (Bokmål), Finnisch, Polnisch, Tschechisch, Türkisch, Russisch, Ukrainisch, vereinfachtes Chinesisch und Japanisch sind enthalten. Home Assistant verwendet für gemeinsam genutzte Namen die Systemsprache. BookBeat liefert Tarifnamen, Profilnamen und Buchtitel im Original.

Bestehende Entitäts-IDs und Attributschlüssel bleiben erhalten. Wer Rohwerte in Automationen oder Vorlagen vergleicht, sollte die Bedingungen anpassen.

| Bisher | Ab 1.2 |
| --- | --- |
| Aktiv / Keine Verlängerung | `active` / `not_renewing` |
| Aufgebraucht / Bis Periodenende | `exhausted` / `through_period` |
| Reichweite als Datum | `JJJJ-MM-TT` |

Für die lokalisierte Anzeige von Statuswerten in Vorlagen eignet sich `state_translated(entity_id)`. Die beiden Dashboard-Beispiele enthalten ihre eigenen Beschriftungen.

## Installation über Marketplace oder HACS

[![BookBeat in Home Assistant öffnen](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Xrlwyzz&repository=ha-bookbeat&category=integration)

Voraussetzungen sind Home Assistant ab 2026.3 und ein BookBeat-Konto aus einem der oben genannten Länder mit E-Mail-Adresse und Passwort. Getestet mit Home Assistant Core 2026.12.4. Die Integration benötigt eine Internetverbindung.

Öffne den Installationslink oben oder füge das Repository selbst hinzu.

1. **Ab Home Assistant 2026.11** unter **Einstellungen → Marketplace → Über Link hinzufügen** die URL `https://github.com/Xrlwyzz/ha-bookbeat` eintragen. Falls nötig, zuerst GitHub verbinden.
2. **Mit HACS bis Home Assistant 2026.10** stattdessen [BookBeat in HACS öffnen](https://my.home-assistant.io/redirect/hacs_repository/?owner=Xrlwyzz&repository=ha-bookbeat&category=integration) oder unter **HACS → ⋮ → Benutzerdefinierte Repositories** dieselbe URL eintragen und **Integration** auswählen.
3. **BookBeat** öffnen, die neueste stabile Version installieren und Home Assistant Core neu starten.
4. [BookBeat einrichten](https://my.home-assistant.io/redirect/config_flow_start/?domain=bookbeat) oder unter **Einstellungen → Geräte & Dienste → Integration hinzufügen** nach **BookBeat** suchen. Kontoland prüfen und einmal mit dem gemeinsamen Konto anmelden. Die Profile erscheinen automatisch.

**Updates** erscheinen nach der Installation über Marketplace oder HACS in Home Assistant. Die angebotene Version installieren und Core neu starten. Wer zuvor manuell installiert hat, sollte zuerst eine Sicherung anlegen und den bestehenden BookBeat-Konfigurationseintrag behalten. Lokale Änderungen am Integrationsordner können beim Wechsel überschrieben werden.

## Manuelle Installation

1. Den Ordner `custom_components/bookbeat` ins Konfigurationsverzeichnis kopieren, sodass `custom_components/bookbeat/manifest.json` dort liegt.
2. Die Konfiguration prüfen und Home Assistant Core neu starten.
3. Bei der Ersteinrichtung unter **Einstellungen → Geräte & Dienste → Integration hinzufügen** nach **BookBeat** suchen und mit E-Mail-Adresse und Passwort über eine vertrauenswürdige HA-Verbindung anmelden. Eine von BookBeat verlangte interaktive Prüfung kann die Einrichtung verhindern.

Beim Update bleiben die IDs der bisherigen Restzeitsensoren und ihre Attribute erhalten. Die Integration speichert Sitzungsdaten und Profil-IDs. Behandle auch die HA-Sicherungen vertraulich. Bei abgelaufener Sitzung kann eine erneute Anmeldung erforderlich sein.

## Daten pro Profil

- Restzeit, Verbrauch und Kontingent in Stunden. Der Restzeitsensor hat unter anderem die Attribute `restzeit`, `restminuten`, `verbraucht_minuten`, `kontingent_stunden`, `bezahlt_bis` und `periodenbeginn`. Die Differenz fällt nie unter null. Der Verbrauch zeigt auch eine Überziehung. Auslastung ist auf 100 % begrenzt.
- Bezahltes Periodenende, verbleibende Kalendertage und Verlängerungsstatus. Das Tagesbudget teilt die Restminuten durch die Resttage einschließlich heute, ohne den neuen Abrechnungstag. Der Tagesdurchschnitt berücksichtigt alle Kalendertage seit Beginn einschließlich heute. Fehlt der passende Beginn, setzt die Berechnung die regulären 30 Tage an.
- Reichweite als einfache Hochrechnung mit dem bisherigen Durchschnitt ab morgen, begrenzt auf den laufenden Zeitraum. Ohne Verbrauch gibt es keine Hochrechnung.
- Die Anzahl der im Zeitraum gehörten Hörbücher zählt auch angefangene Titel. Das Live-Attribut `titel` des Hörbuchsensors enthält je Eintrag `name` und `dauer`. E-Books werden bei dieser Liste ausgelassen. Der Gesamtverbrauch umfasst alle von BookBeat angerechneten Formate. Titel sind für HA-Nutzer mit Zugriff auf diese Entitäten sichtbar. Der Recorder zeichnet die Titelliste nicht auf.

## Gemeinsames Konto und Verlauf

Tarif, Abo-Verlängerungsstatus, nächste Zahlung und Gesamtbetrag in der jeweiligen Abrechnungswährung werden einmal je Konto angezeigt. Das Ende des bezahlten Zeitraums ist kein Zahlungsnachweis. Ein fehlender Betrag wird nicht als null ausgegeben.

Die Stunden werden alle 15 Minuten aktualisiert. Die Vertragsdaten werden bis zu zwei Stunden zwischengespeichert, die Buchtitel für den laufenden Zeitraum. Bei einem Ausfall der Zusatzabfragen bleiben die Restzeiten nutzbar. Fehlende Buchmetadaten erhalten einen nummerierten Platzhalter.

Der Verbrauchssensor verwendet die HA-Langzeitstatistik mit dem Periodenbeginn als Rücksetzzeitpunkt. Die Aufzeichnung startet bei der Einrichtung. Frühere Tageswerte werden nicht rekonstruiert. Die Diagramme verwenden die Änderungen des Verbrauchs, nicht die Summe der über den Tag erfassten Zählerstände.

## Medienansicht

[Das deutsche Beispiel](medien.example.json) oder [die englische Variante](media.example.json) enthält eine einzelne Sections-Ansicht für ein bestehendes Dashboard. Die Beispielnamen und Entitäts-IDs (auch in Markdown) durch die tatsächlichen IDs der beiden Profile ersetzen. Die Ansicht zeigt die gemeinsame Rechnung einmal, die einzelnen Profilwerte und die Langzeitstatistik je Tag und je Kalendermonat. Titel werden nach Dauer sortiert. Die Ansicht benötigt keine externen Karten.

## Tests

Mit Python 3.12 oder neuer und installiertem `aiohttp` im Projektverzeichnis ausführen.

```sh
python -m unittest discover -s tests -v
```

Die Tests verwenden Beispieldaten und keine echte Anmeldung.

## Deinstallation

BookBeat-Karten entfernen und den Eintrag unter Geräte & Dienste löschen. Anschließend die Integration über Marketplace oder HACS deinstallieren. Bei einer manuellen Installation stattdessen den Ordner `custom_components/bookbeat` entfernen. Zum Abschluss Core neu starten.

## Support und Lizenz

Fehler können über [GitHub Issues](https://github.com/Xrlwyzz/ha-bookbeat/issues) gemeldet werden. Keine Passwörter, Sitzungscookies, privaten Profildaten oder unbereinigten Protokolle veröffentlichen.

Dieses unabhängige Community-Projekt steht unter der [MIT-Lizenz](LICENSE). Es wird weder von BookBeat betrieben noch von BookBeat unterstützt.

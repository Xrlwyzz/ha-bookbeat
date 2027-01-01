# BookBeat für Home Assistant

Inoffizielle Integration für die deutsche [BookBeat-Kontoseite](https://www.bookbeat.com/de/account/consumption). Sie liest das gemeinsame Konto und alle Profile. Sie löst keine Benachrichtigungen aus und ändert weder Vertrag noch Wiedergabe. Änderungen an der Website können Anpassungen erfordern.

## Einrichtung und Update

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

Tarif, Abo-Verlängerungsstatus, nächste Zahlung und Gesamtbetrag in EUR werden einmal je Konto angezeigt. Das Ende des bezahlten Zeitraums ist kein Zahlungsnachweis. Ein fehlender Betrag wird nicht als null ausgegeben.

Die Stunden werden alle 15 Minuten aktualisiert. Die Vertragsdaten werden bis zu zwei Stunden zwischengespeichert, die Buchtitel für den laufenden Zeitraum. Bei einem Ausfall der Zusatzabfragen bleiben die Restzeiten nutzbar. Fehlende Buchmetadaten erhalten einen nummerierten Platzhalter.

Der Verbrauchssensor verwendet die HA-Langzeitstatistik mit dem Periodenbeginn als Rücksetzzeitpunkt. Die Aufzeichnung startet bei der Einrichtung. Frühere Tageswerte werden nicht rekonstruiert. Die Diagramme verwenden die Änderungen des Verbrauchs, nicht die Summe der über den Tag erfassten Zählerstände.

## Medienansicht

`medien.example.json` enthält eine einzelne Sections-Ansicht für ein bestehendes Dashboard. Die Beispielnamen und Entitäts-IDs (auch in Markdown) durch die tatsächlichen IDs der beiden Profile ersetzen. Die Ansicht zeigt die gemeinsame Rechnung einmal, die einzelnen Profilwerte und die Langzeitstatistik je Tag und je Kalendermonat. Titel werden nach Dauer sortiert. Die Ansicht benötigt keine externen Karten.

## Tests

Mit Python 3.12 oder neuer und installiertem `aiohttp` im Projektverzeichnis ausführen.

```sh
python -m unittest discover -s tests -v
```

Die Tests verwenden Beispieldaten und keine echte Anmeldung.

## Deinstallation

BookBeat-Karten entfernen, den Eintrag unter Geräte & Dienste löschen, den Ordner `custom_components/bookbeat` entfernen und Core neu starten.

# BookBeat für Home Assistant

Inoffizielle Integration für die deutsche BookBeat-Kontoseite. Für jedes Profil wird ein eigener Sensor „Verbleibende Hörzeit“ angelegt. Die Daten stammen aus [Meine Stunden](https://www.bookbeat.com/de/account/consumption). Änderungen am Webzugang von BookBeat können eine Anpassung erfordern.

## Einrichtung

1. Den Ordner `custom_components/bookbeat` in den gleichnamigen Unterordner im Home-Assistant-Konfigurationsverzeichnis kopieren. Home Assistant Core neu starten.
2. Unter **Einstellungen → Geräte & Dienste → Integration hinzufügen** nach **BookBeat** suchen.
3. Das gemeinsame BookBeat-Konto einmal mit E-Mail-Adresse und Passwort anmelden. Dazu eine vertrauenswürdige HA-Verbindung verwenden, vorzugsweise über HTTPS.

Die Integration unterstützt ein Konto mit mehreren Profilen. Sie speichert in Home Assistant die Sitzungsdaten und Profil-IDs. Zugangsdaten nur im HA-Dialog eingeben. Die Sitzung und Sicherungen von Home Assistant vertraulich behandeln. Wenn BookBeat die Sitzung nicht mehr erneuert, fordert Home Assistant zur erneuten Anmeldung auf. Eine von BookBeat verlangte interaktive Prüfung kann die Einrichtung verhindern.

## Sensorwerte

Alle 15 Minuten ruft die Integration das Kontingent sowie die verbrauchten Stunden und Minuten ab. Die Restzeit entspricht der Differenz, mindestens null. Die Einheiten und Zeiträume stammen von BookBeat. Eine feste Monatsgrenze wird nicht angenommen. Die Zuordnung erfolgt nach Profil-ID, auch bei gleicher Namensanzeige.

Der Sensorwert ist eine Dezimalzahl in Stunden. Das Attribut `restzeit` zeigt beispielsweise `7 h 05 min`. Weitere Attribute sind `profil`, `restminuten`, `kontingent_stunden`, `verbraucht_minuten` und `bezahlt_bis`. Bei einem Abruffehler wird der Sensor nicht verfügbar. Buchtitel und Hörverläufe werden weder als Attribute bereitgestellt noch in der Integration gespeichert.

## Tests

Mit Python 3.12 oder neuer und installiertem `aiohttp` im Projektverzeichnis ausführen.

```sh
python -m unittest discover -s tests -v
```

Die Tests verwenden Beispieldaten und keine echte Anmeldung.

## Deinstallation

Den BookBeat-Eintrag unter Geräte & Dienste entfernen, den Ordner `custom_components/bookbeat` entfernen und Core neu starten.

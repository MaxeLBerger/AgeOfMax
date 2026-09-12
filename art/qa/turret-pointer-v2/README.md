# Turm- und Aufklärungsregressionen · 12. September 2026

Der vollständige Root-Lauf fand sechs Bedienungsfehler im vorherigen nativen UI-Pfad. Dieser Folgebericht erhält die vorherigen grünen Teilbelege unverändert und dokumentiert Korrektur sowie zusätzliche Prüfung auf dem bestehenden WebP-QA-Client `http://127.0.0.1:5194/`.

## Korrektur

Der zentrierte native Turmdialog verdeckte den vorhandenen Canvas-Dialog beim Bauplatz. Die Desktop-Controls lesen jetzt die tatsächlichen `getBounds()` des bestehenden Menüs und seiner Ausbau-/Verkauf-/Schließen-Tasten. Sie liegen über den sichtbaren Canvas-Tasten, verwenden dieselben Aktionsereignisse/Preise und erhalten dessen Statistikdarstellung. Im kleinen Querformat bleibt der große native Touchdialog bestehen. Reale Größenänderungen werden mit dem aktuellen Canvas-Rechteck verrechnet.

Aufklärung ist wieder eine begleitende, nichtmodale Anzeige. Die Canvas-Anzeige samt bisherigem Schließen-Knopf bleibt benutzbar. Der native Befehlsbereich enthält denselben Aufklärungstext und einen expliziten Auf-/Zu-Button; er sperrt weder andere Controls noch hält er den Fokus fest. Gewöhnliche Hotkeys aus dem nativen Bereich laufen genau einmal durch UIScene. Escape hebt zuerst eine Bauauswahl auf und schließt danach die Aufklärung.

Beim Schließen eines nativen Dialogs wird dessen noch fokussierter Knopf sofort verlassen und gültiger vorheriger Fokus wiederhergestellt. Dadurch erreicht ein sofortiges Escape→Space auch vor dem nächsten Browser-Layout die Pausefunktion. Ein neu geschriebener Test hatte zunächst zu wenig technische XP bereitgestellt; er liest jetzt den echten Schwellenwert aus dem laufenden Spiel.

## Prüfung

Alle sechs vorher fehlgeschlagenen Fälle bestehen:

- `battle-controls.spec.ts`: Ausbau bis Stufe 3, Verkauf und Rückerstattung; ein bei zu wenig Gold geöffnetes Menü wird durch echtes Einkommen bezahlbar.
- `progression-results.spec.ts`: alle fünf Epochen, zwanzig Truppentypen und Bau/Verkauf aller fünfzehn Turmtypen.
- `wave-tactics.spec.ts`: nichtmodale Aufklärung mit Befehlen und Escape-Prioritäten; Entwicklung bei gepinnter Aufklärung; alle fünf Aufklärungskarten bei 900 px samt Canvas-Schließen.

Zusätzlich bestehen Keyboard-Bauen aller drei Plätze, natives Touchbauen auf 568×320, tatsächliche Pointerausrichtung nach Resize auf 900×680 und anschließende Pause, sowie native Hotkeys/Rekrutierung/Entwicklung/Schließen bei gepinnter Aufklärung.

Der letzte Lauf mit 10 Fällen war **9 bestanden / 1 Lade-Timeout vor MenuScene**, siehe `final-targeted-results.json`. Dieser erste Fall zeigte nach 30000 ms noch den leeren App-Hintergrund (`boot-timeout-before-retry.png`). Er bestand anschließend in 4,0 s mit unveränderten Quellen (`keyboard-confirmation.json`). Es wurden keine Warte- oder Akzeptanzschwellen erhöht. Somit sind alle zehn Zielverhalten über beide Läufe belegt; ein durchgehend grüner Zehnerlauf wird hier nicht behauptet. Die anschließende komplette Root-Suite steht separat aus.

Quell-TypeScript, gezieltes ESLint und TypeScript für beide neuen E2E-Dateien bestehen. `summary.json` enthält Laufzahlen und Quell-Hashes. Geänderte Produktdateien: `UIScene.ts`, `BattleAccessView.ts`, `battleAccess.ts`, `index.html`. Neue Tests: `scout-accessibility.spec.ts`, `turret-pointer-alignment.spec.ts`. Battle-, Boot- und Art-Dateien wurden nicht geändert.

## Sichtbelege

`desktop-tower-pointer.png` und `resized-tower-pointer.png` zeigen die native Fokusmarkierung auf dem tatsächlich sichtbaren Canvas-Ausbauknopf. `intel-future-900.png` stammt aus dem wieder funktionierenden realen Aufklärungspfad. Zu den drei Originalen liegen kompakte `-review.jpg` vor. Die Desktop-Turmaufnahme und der leere Ladefehler wurden selbst visuell angesehen.

Gold, XP und Wellen werden in diesen ausdrücklich technischen Prüfungen vorbereitet. Dies sind keine erspielten Partien und keine AAA-Abnahme.

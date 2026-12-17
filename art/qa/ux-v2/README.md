# UX v2 – geprüfte Fehlerkorrekturen

Stand: 12. September 2026, nach lokaler Übernahme von PR #43 (Basis `a7b707c`).

- Die Fortschrittsleiste verwendet nach einem Epochenwechsel die tatsächlich übrigen EP. Neue EP beenden einen älteren Balken-Tween; Pause, Ergebnis und Szenenwechsel räumen Banner, Timer und Tweens auf.
- Der Hochformat-Hinweis pausiert eine laufende Schlacht. Im verdeckten Zustand können Tastatureingaben weder fortsetzen noch Befehle kaufen. Zurückdrehen setzt weder eine vorher laufende noch eine bewusst pausierte Partie automatisch fort; der Spieler wählt „Weiterspielen“ oder nutzt Space/Escape.
- Serien nennen den für diesen Abschuss tatsächlich ausgezahlten Goldbonus. Die kalibrierten Auszahlungen einschließlich beider Rundungsschritte bleiben erhalten.
- Der Einstiegshinweis endet erst nach dem ersten erfolgreichen Kauf einer Truppe oder eines Turms. Eine Ablehnung beendet ihn nicht; vorübergehende Fehlermeldungen geben den Platz anschließend wieder frei.
- Wiederholte belegte Spawnplätze geben einen Hinweis auf Türme und Fähigkeiten. Das Armeelimit behält seine eigene Meldung und zählt nicht als Ausgangsstau.
- Niederlagentipps berücksichtigen erfolgreiche Rekrutierungen, belegte Ausgänge in den letzten 45 Spielsekunden, verbleibendes Gold und den Zustand der gegnerischen Festung. Der nachgestellte späte Stau mit hohem Restgold empfiehlt deshalb keine weitere Ansparphase.

## Prüfung

- **172/172 Jest-Prüfungen**, neun Suites. Die neuen Auszahlungsprüfungen durchlaufen den echten BattleScene-Belohnungsweg mit allen 20 Einheitentypen, allen drei Schwierigkeiten und Serien bis zehn sowie Ablauf/Reset. Sie gleichen sowohl Goldbestand als auch sichtbare Zusatzbeträge ab.
- **31/31 Playwright-Prüfungen**, finaler Gesamtlauf 2,1 Minuten in installiertem Chrome; darunter acht neue UX-Fälle.
- Quellcode-TypeScript, E2E-TypeScript, ESLint und Diff-Whitespace-Prüfung bestanden.
- Browserfälle decken EP-Restwerte 0/137, während der Animation hinzukommende EP, Pause/Ergebnis/Neustart, tatsächliches Hoch-/Querformat, Eingabesperre, vorher bewusst gesetzte Pause, Szenenneustart und einen nach 16 Sekunden weiterhin sichtbaren Einstiegshinweis ab.
- Die automatische Browser-Fehlerprüfung meldete in allen Fällen keine Laufzeitfehler oder fehlgeschlagenen Asset-Antworten.

`validation.json` enthält die Hashes des geprüften Quellstands. Zu diesem Zeitpunkt nutzte das Spiel weiterhin acht Spriteframes pro Einheit; die getrennte 16-Frame-Migration ist kein Bestandteil dieses Nachweises.

## Bildschirmbelege

- [Hochformat mit pausierter Partie](portrait-paused.png)
- [Niederlagentipp für einen blockierten Ausgang](defeat-congested-front.png)

Die Hochformatprüfung beginnt mit einer normalen Partie und echten Tastenbefehlen. Der Niederlagenbeleg verwendet ausdrücklich gesetzte technische Zähler und einen ausgelösten Endzustand; er ist ein Layout-/Regressionsbeleg, keine regulär ausgespielte Partie. Die PNGs sind die unveränderten Browseraufnahmen; die JPGs dienen als kompakte Vorschau. Beide Ansichten wurden visuell auf Lesbarkeit und abgeschnittene Inhalte geprüft.

Es wurden keine Kampf-, Spawn- oder Wellenregeln geändert und keine Kaufwarteschlange eingeführt.

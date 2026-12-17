Die Reservekorrektur für belagerte Festungen ist umgesetzt und gezielt geprüft. Nur `BattleScene.findFormationSpawn` wurde im Produktcode geändert.

Standardausgänge bleiben bei 150/140/130 beziehungsweise 1130/1140/1150. Blockiert ein Angreifer den Platz körperlich, wird nur der neue Spawnanker so weit wie nötig ins Festungsinnere versetzt. Die Körperfronten bestimmen den Abstand; Körperheck und Bildschirmkante begrenzen den Rückraum. Ein bereits vorhandener Verteidiger reserviert den gesamten Korridor seiner Reihe, bis er den Ausgang verlassen hat. Es entstehen keine zusätzlichen Sofortkäufe oder nachträglichen Wellen.

Beim nachgestellten Dino-Angriff auf 193 beziehungsweise 1087 liegen die drei Verteidigeranker auf 105 beziehungsweise 1175. Die 88 px Ankerabstand ergeben sich aus 43 + 43 + 2 Körperpixeln. Kein vorhandener Angreifer wurde durch Rekrutierung bewegt.

- 61 Jestprüfungen in 3 Suiten bestanden, einschließlich320 Körperkombinationen (20 Verteidiger × 8 Nahkämpfer × 2 Seiten).
- Root-TypeScript, QA-TypeScript und abschließendes ESLint: Exit 0.
- Zwei echte Chrome-E2E bei 1×/4× bestanden: jeweils beide Seiten, dreimal erfolgreich/viertens blockiert,345 Gold für drei Spieler-Dinos, keine Warteschlange, positive Schäden auf beiden Seiten und keine negative Colliderlücke.
- Die vier technischen Szenen setzen nur Startgold und Angreiferposition. Sie sind keine eigene regulär erspielte Partie.

Die sichtbaren Aufnahmen `visible/player-4x.png` und `visible/enemy-4x.png` wurden persönlich geprüft. Verteidiger erscheinen innerhalb der Festung und kämpfen gegen den davorstehenden Angreifer. Die dicht liegenden drei eigenen Grundreihen bleiben erhalten; dieser begrenzte Schritt gestaltet die Formationsdarstellung nicht neu. Die zunächst verdunkelten Pausenaufnahmen bleiben separat erhalten.

Alle tatsächlichen Befehle, Exitcodes, Messwerte und SHA-256 stehen in [validation.json](validation.json). Die alten sechs Botpartien unter `art/qa/fix-all-20260912` wurden nicht verändert. Neue Botläufe und die globale Abschlussprüfung stehen nach gemeinsamer Quellenfreigabe aus.

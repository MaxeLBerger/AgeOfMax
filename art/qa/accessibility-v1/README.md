# Bedienung und Geräteprüfung · 12. September 2026

Der lokale WebP-Client auf `http://127.0.0.1:5194/` wurde in einer eigenen Chrome-Instanz geprüft. Alle **18 Browserfälle** bestehen: acht neue gezielte Bedienfälle sowie zehn bisherige Menü-/Asset-/Overlay-Fälle. Vollständiger Lauf: `browser-results.json`; kompakter Befund und Quell-Hashes: `summary.json`. Source-TypeScript, beide neuen E2E-Dateien und ESLint für die acht bearbeiteten TypeScript-Dateien bestehen.

## Geprüfte Bedienung

- Alle drei Bauplätze mit A/S/D und 4/5/6; Ausbau, Verkauf und Schließen über echte Keyboard- und native Touchaktionen, gemeinsame Battle-Aktionspfade und Preise.
- Native Rekrutierung per Leertaste und Tap genau einmal. Ereignisse werden vor den globalen Phaser-Maus-/Touch-Listenern konsumiert. Fokus bleibt bei Gold- und Cooldown-Änderungen erhalten.
- Pfeiltasten und native Inspektion erreichen lebende Einheiten beider Teams. Pool-Reuse löscht die alte Identität; Pause löscht die Auswahl.
- Pause, Menürückkehr und Ergebnis-Neustart behalten vorhandene Tastaturverträge. Im Hochformat sind native Controls verborgen/inert; verdeckte Eingaben können weder fortsetzen noch kaufen. Querformat setzt erst nach bewusster Aktion fort.
- Hauptmenü, Handbuch, Schwierigkeitswahl und Einstellungen haben beschriftete DOM-Controls. Das Handbuch hat Dialogsemantik, Textinhalt und Fokusrückkehr. Auswahl und Bewegungseinstellung melden ihren gedrückten Zustand.
- Musik- und Effektregler ändern den tatsächlich gespeicherten Wert per Pfeiltasten, Home/End und nativen Eingaben. Die vorhandene Reihenfolge der sechs Settings-Tasten bleibt erhalten, danach folgen die Regler. Canvas-Slider-Klicks, Liveaudio, Resize und blockierter Gerätespeicher bestehen weiterhin.
- 568×320: dauerhaft sichtbare Schlachtbedienung und separater Menüzugang mit mindestens 44 Pixel hohen Tasten. Die kompakte Menüansicht scrollt; Regler haben sichtbare Beschriftungen.

## Sichtprüfung

`landscape-568-touch-inspection.png` zeigt das komplette tatsächliche Feld zwischen Welt-Y82 und Y552 oberhalb der nativen Befehlsleiste. Die beiden alten Canvas-HUD-Bänder werden in diesem kleinen Modus durch native Bedienung ersetzt. Vor Phaser-`refresh()` wird die neue Parent-Größe eingelesen; die Regression prüft die tatsächliche obere Feldkante auf ±1 CSS-Pixel und die unverdeckte untere Feldkante. Beim Verlassen werden Größe und Zentrierung wiederhergestellt.

`landscape-568-native-settings.png` zeigt die gescrollte native Settings-Ansicht mit beiden beschrifteten Reglern. Beide Original-PNGs haben kompakte `-review.jpg`-Ansichten. Die Bilder wurden selbst angesehen: Schlachtfüße bleiben sichtbar, das zuvor angeschnittene Kopfzeilenfragment ist beseitigt.

## Abgrenzung und Wiederholung

Gold, Wellen, Pool-Reuse, Ergebniszustand und kurze Cooldown-Wartezeit werden in ausdrücklich technischen Fällen vorbereitet. Dies ist keine erspielte Partie und keine AAA-Abnahme. DOM-Semantik, echte Tastatur-/Touchaktionen und Fokus wurden in Chrome geprüft; eine reale NVDA-/VoiceOver-Sitzung fand nicht statt.

Die Review-Konfiguration startet und stoppt keinen Server. Der QA-Client auf Port 5194 muss bereits laufen:

```powershell
node node_modules/@playwright/test/cli.js test e2e/accessibility-controls.spec.ts e2e/menu-accessibility.spec.ts e2e/overlay-keyboard.spec.ts e2e/menus-assets.spec.ts --config art/qa/accessibility-v1/playwright.review.config.ts
```

Im anschließenden begrenzten Reaktions-/Audio-Code-Review wurde ein Konflikt zwischen nativen Controls und bisherigem Audio-Unlock in der Window-Bubble-Phase konkret an Root gemeldet. Root besitzt Korrektur und zusätzliche Integrationsprüfung. Reaktionsquellen, Audio und historische Stage-Artefakte wurden in diesem Abschlussreview nicht geändert.

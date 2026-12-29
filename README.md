# Age of Max: The Long Dawn

Ein Strategiespiel über fünf Zeitalter: Rekrutiere Truppen, halte die Front, baue Verteidigungen und entwickle dein Reich von der Steinzeit bis in die Zukunft. Zerstöre die gegnerische Basis rechts, bevor deine Basis links fällt.

Die Neufassung verbindet eine eigenständig gebaute Blender-Produktion mit einer überarbeiteten Phaser-Simulation. Der Maßstab ist ein deutlich hochwertigeres Erscheinungsbild und ein verlässlicher, taktischer Spielablauf. **AAA-Qualität ist ein offenes Qualitätsziel; ein erfolgreicher Build oder grüne Tests belegen sie nicht.**

**Stand 29. Dezember 2026:** Alle Figuren, Festungen, Türme und Schlachtfelder sind im Stil „Tusche-Bilderbuch“ neu gebaut. Das Schlachtfeld ist 2400 Pixel lang, mit stufenlosem Zoom, Übersichtsleiste und Mittelfahne. 190 Jest-Tests und 76 Browserprüfungen bestehen; die [Neuabstimmung](docs/QA_REBUILD.md) beschreibt die Balance.

**Stand 12. September 2026:** Der aktuelle Quellenstand ergänzt die 16-Frame-Animationen um eigene Treffer-/Todesposen, passende Körperabstände, Rekrutierung bei belagerten Ausgängen, native Tastatur-/Touchbedienung und korrigiertes Audio. **187/187 Jest-Tests und 76/76 Browserprüfungen**, beide TypeScript-Prüfungen und Lint sind grün. Die eigene Normal-Partie endete mit einem **Sieg bei angezeigten 09:31 Minuten, 143 Kills und fünf verdienten Epochen**; Neustart und Produktionsübernahme sind geprüft. Die neue Fassung läuft lokal auf Port 5191. Der [aktuelle Korrekturbericht](docs/FIXES_2026-09-12.md) führt den Abschlussstand der vollständigen Browserprüfung, alle Belege und deren Grenzen.

## Lokal spielen

Benötigt werden Node.js ab Version 18 und npm. Die Laufzeit benötigt weder Blender noch einen externen Dienst.

```powershell
npm install
npm run dev
```

Öffne die vom Terminal ausgegebene lokale Adresse. Vite verwendet normalerweise Port 5173 und wählt bei einem belegten Port eine andere Nummer. Wähle **Neue Schlacht**, einen Schwierigkeitsgrad und **Schlacht beginnen**. Das Feldhandbuch im Hauptmenü erklärt die Grundlagen.

```powershell
# Produktionspaket erstellen und lokal ansehen
npm run build
npm run preview
```

Das fertige Paket liegt in `dist/` und verwendet den bestehenden Auslieferungspfad `/AgeOfMax/`. Blender-Zwischenbilder und alte Grafiken werden nicht mitkopiert. Die Grafikproduktion unter `public/assets/reborn/` muss vor dem Build vollständig sein. Die Befehle oben bauen den übernommenen Hauptquellenstand. Den erhaltenen isolierten 16-Frame-Prüfstand beschreiben die [separaten Integrationsbefehle](docs/ANIMATION_INTEGRATION_2026-09-12.md#isoliert-reproduzieren).

Die lokale Adresse [127.0.0.1:5191/AgeOfMax/](http://127.0.0.1:5191/AgeOfMax/) liefert die **neue Fassung mit Treffer-/Todesanimationen und den aktuellen Korrekturen**. Das geprüfte Paket unter `.cache/fix-all-20260912/package-final` enthält **116 Dateien / 24.687.255 Bytes**. Es lädt 110 verlustfreie WebP und drei JSON-Metadaten, insgesamt 113 Runtime-Assets, ohne Entwicklungsbrücke. [Produktionsstart](art/qa/fix-all-20260912/production/production-smoke.json) und [bytegenauer HTTP-Abgleich aller 116 Dateien](art/qa/fix-all-20260912/production/http-5191.json) sind bestanden. Ein bereits geöffnetes Spiel bitte neu laden. Die lokale Vorschau ist an die laufende Sitzung gebunden.

**Historischer Animation-v3-Stand vom 12. September, kein Nachweis der neuen Korrekturen:** 74 Dateien / 26.623.369 Bytes, 72 Runtime-Assets, 172 Jest-Tests und 47 Browserfälle; Hauptquellen-, Stage- und HTTP-Dateien wurden bytegenau verglichen. Die damalige eigene Normal-Partie endete nach 19:21,837 Minuten mit einer Niederlage, 316 Kills, fünf verdienten Zeitaltern und bestandenem Neustart. [Release-Gesamtbeleg](art/qa/releases/animation-v3/release-validation.json) und [historische Einordnung](docs/ANIMATION_INTEGRATION_2026-09-12.md#eigene-partie-und-releasezustand).

**Historischer Stand vom 9. September, kein Nachweis der neuen Integration:** Das damalige Paket um 05:21 (Europe/Berlin) enthielt 73 Dateien / 20.987.732 Bytes und bestand 23 Browser- sowie 120 Jest-Tests. Der damalige selbst gespielte Sieg dauerte 8:26 Minuten mit 122 Kills und fünf verdienten Epochen. Diese Partie gehört zu den damaligen Kampfregeln; inzwischen wurden auch Balance und Oberfläche weiterentwickelt. Paket und Vorgänger bleiben unter `art/qa/releases/stone-v2/` und `art/qa/releases/wave-tactics-v1/` archiviert.

Frühere Spieltests und Balance-Matrizen stehen mit ihren jeweiligen Versions- und Stichprobengrenzen in [QA_REBUILD.md](docs/QA_REBUILD.md). Die [GitHub-Bestandsaufnahme vom 12. September](docs/STATUS_2026-09-12.md) beschreibt den Ausgangspunkt vor dieser Fortsetzung. Der [aktuelle Korrekturbericht](docs/FIXES_2026-09-12.md) beschreibt die anschließende Fortsetzung; der [Animation-v3-Bericht](docs/ANIMATION_INTEGRATION_2026-09-12.md) bleibt ihr historischer Ausgangspunkt.

## Steuerung

Alle Hauptbefehle sind über die Oberfläche erreichbar. Tastaturbefehle gelten im aktiven Spiel:

| Taste | Aktion |
|---|---|
| Q / W / E / R | Eine der vier Einheiten des aktuellen Zeitalters rekrutieren |
| A / S / D | Eine der drei Verteidigungen auswählen |
| 4 / 5 / 6 | Den zugehörigen Bauplatz aktivieren oder dessen Turmmenü öffnen |
| + / - oder Mausrad | Schlachtfeld stufenlos heran- oder herausholen |
| Y / X oder Shift + Pfeiltasten | Kamera nach links / rechts bewegen; Ziehen mit Maus oder Finger geht ebenso |
| O | Ganzes Schlachtfeld zeigen, noch einmal drücken führt zurück |
| Pos1 | Zur eigenen Festung |
| 0 | Kamera folgt wieder der Front |
| B | Native Befehlsleiste am Desktop ein- oder ausblenden |
| Pfeil links / rechts | Lebende Einheiten zur Inspektion durchgehen |
| Tab / Shift+Tab | Nächste / vorherige native Aktion; Enter bestätigt |
| U | Ins nächste Zeitalter aufsteigen, sobald genügend Erfahrung vorhanden ist |
| F | Meteorschauer einsetzen |
| G | Artillerieschlag einsetzen, ab Renaissance |
| I | Aufklärung der angekündigten Welle ein- oder ausblenden |
| 1 / 2 / 3 | Spieltempo 1× / 2× / 4× |
| Leertaste | Pause ein- oder ausschalten; auf einer fokussierten nativen Schaltfläche stattdessen diese einmal aktivieren |
| Escape | Zuerst Bauauswahl abbrechen, dann Turmmenü, Aufklärung oder Inspektion schließen; sonst Pause öffnen/schließen |

Klicke einen gebauten Turm an oder öffne ihn mit 4/5/6, um ihn aufzuwerten oder zu verkaufen. Türme besitzen drei Ausbaustufen. Ein Klick daneben, Escape oder das ✕ schließen das Turmmenü. Klicke eine Einheit an oder nutze die Pfeiltasten beziehungsweise die native Einheitenliste, um ihre Werte zu sehen. In Menüs navigieren Tab und Pfeiltasten; Enter bestätigt die Auswahl. Das gilt auch für Pause und Ergebnisansicht. Die Einstellungen bieten beschriftete Regler für Musik und Effekte.

Auf kleinen Querformatansichten steht eine native Leiste mit mindestens 44 Pixel hohen Aktionen unter dem Schlachtfeldausschnitt bereit. „Menü bedienen“ öffnet die größeren Menüaktionen. Hochformat pausiert die Schlacht; nach dem Zurückdrehen wird sie bewusst fortgesetzt. Die Aufklärung bleibt eine nichtmodale Anzeige: Käufe und Aufstieg funktionieren bei geöffneter Karte weiter.

## Spielablauf

- Das Schlachtfeld ist fast doppelt so breit wie der Bildschirm. Die Kamera folgt der Front, bis du sie selbst bewegst. Die Übersichtsleiste oben zeigt beide Armeen als Punkte; ein Klick darauf springt an die Stelle.
- In der Mitte steht eine Fahne. Wer dort drei Sekunden lang allein steht, erobert sie. Solange sie dir gehört, bringt sie je nach Zeitalter 2 bis 12 Gold pro Sekunde zusätzlich.
- Gold fließt regelmäßig und durch besiegte Gegner. Rekrutierung und Verteidigungen nutzen denselben Vorrat.
- Vorbereitungs-, Angriffs- und Erholungsphasen geben gegnerischen Wellen einen Rhythmus. Die nächste Welle und ihr Countdown stehen im HUD. Bewege die Maus über die Wellenanzeige oder öffne sie mit Klick bzw. I: Die Aufklärung zeigt gegnerische Epoche, Truppenmengen und einen Taktikhinweis. Das Spiel läuft dabei weiter.
- Mischformationen, Durchbrüche, Schützen und Belagerungen verlangen unterschiedliche Antworten. Eine angekündigte Formation bleibt bis zum Angriff fest; sie reagiert nicht heimlich auf deine Käufe oder deinen Aufstieg.
- Unterschiedliche Rollen ergänzen sich: Frontkämpfer, Fernkampf, schnelle Durchbrüche und Belagerung. Eine Armee ist auf 24 aktive Einheiten begrenzt.
- Erfahrung ermöglicht einen bewussten Aufstieg. Jeder der fünf Epochen gehören vier Einheiten und drei Turmtypen.
- Die Gegner entwickeln sich ebenfalls weiter. Leicht, Normal und Schwer unterscheiden sich bei Startgold, Kopfgeld, Gegnerstärke, Wellengröße, Entwicklungstempo des Gegners, Festung, Festungsgeschütz und Spätverstärkung. Alle Werte stehen gebündelt in `DIFFICULTY` in `src/game/combatRules.ts`.
- Die gegnerische Festung verteidigt sich mit einem Geschütz gegen Angreifer vor ihrer Mauer; unter einem Viertel ihrer Lebenspunkte verstummt es. Einzeln nachrückende Truppen reiben sich an Geschütz und frischen Wellen auf. Sammle Gold und greife mit einer geschlossenen Gruppe an.
- Sobald der Gegner in der Zukunft kämpft, rückt jede weitere Welle etwas stärker an. Die Aufklärung zeigt den Zuschlag als „Stärke +X %“. So läuft keine Schlacht endlos fest.
- Sieg und Niederlage führen zur Ergebnisansicht. Von dort sind eine neue Partie und der Rückweg ins Hauptmenü möglich.

Musik, Effekte und reduzierte Bewegung lassen sich unter **Einstellungen** ändern. Diese Einstellungen werden lokal im Browser gespeichert. Musik und Geräusche entstehen zur Laufzeit über Web Audio und beginnen nach der ersten Bedienung.

## Blender-Produktion

Die Blender-Modelle, Materialien, Kameras und Animationen wurden eigenständig in Blender gebaut. Die gespeicherten .blend-Szenen sind die erhaltenen editierbaren Quellen. Blender rendert orthografische PNG-Master; Entwicklung und Produktion laden daraus verlustfreie WebP. Es ist keine dreidimensionale Blender-Laufzeit.

| Inhalt | Aktueller Laufzeitvertrag |
|---|---|
| 20 Einheitentypen pro Fraktion | 16 Frames à 256 × 256; 4096 × 256 pro Sheet, 40 Sheets insgesamt |
| Gang und Angriff | Gang 0–7 nach tatsächlich zurückgelegtem Weg; Angriff 8–15 mit 40 ms je Frame |
| Sichtbarer Kontakt | Frame 12 nach 160 ms Spielzeit; Angriff insgesamt 320 ms |
| Treffer und Tod, alle 20 Typen / beide Fraktionen | 40 zusätzliche Sheets à 3072 × 256; vier Treffer- und acht Todesframes |
| 5 Schlachtfelder | 1600 × 900 |
| 5 Basen pro Fraktion | 512 × 512 |
| 15 Verteidigungsanlagen | 256 × 256 |
| Waffenmarker und Gangdaten | 20 × 16 projizierte Positionen und 20 vollständige Gangdatensätze |

Die kanonischen editierbaren Szenen liegen in `art/blender/`, Haupt-Laufzeitbilder in `public/assets/reborn/`. Der geprüfte Integrationsstand bleibt unter `art/blender/candidates/animation-v3/runtime-stage/` erhalten; seine 40 Exportquellen liegen unter `complete-reexport/sources/`. Die lokale Übernahme ersetzte die 40 zugehörigen Einheitenszenen innerhalb des weiterhin 85 Szenen umfassenden kanonischen Bestands. Spieler und Gegner erhalten getrennte Materialvarianten. Fußanker, Gangdaten und Projektionsdaten für Waffen werden gemeinsam geprüft. Die 40 zusätzlichen Reaktionsquellen liegen separat unter `art/blender/candidates/reactions-v1/sources/`; sie ergeben 480 weitere Frames. Der [Reaktionsbericht](art/blender/candidates/reactions-v1/README.md) enthält Werkzeuge und Herkunft.

Der ursprüngliche prozedurale Modellgenerator wurde bei einer unterbrochenen Dateischreiboperation beschädigt. Alle 85 gespeicherten .blend-Szenen sind erhalten und wurden in Blender überprüft. Der neue Exporter export_scenes.py rendert diese editierbaren Quellen einschließlich Fraktionsmaterialien, Animation und Waffenmarkern erneut. Eine vollständige Neuerzeugung sämtlicher Geometrie aus einer leeren Szene allein aus dem aktuellen Python-Quelltext wird nicht versprochen.

Produziert wurde mit Blender 4.5.13 LTS. Für die erneute Produktion werden eine Blender-Installation und Python mit Pillow benötigt; die lokale Umgebung nutzt `.conda/python.exe`. Details, konkrete Exportbefehle und die Grenzen der aktuellen Grafikqualität stehen in [BLENDER_ART.md](docs/BLENDER_ART.md).

```powershell
# Die lokale portable Blender-Runtime wird automatisch gesucht.
./tools/blender/render.ps1 -Kind all -Epoch all -Faction both

# Alternativ einen installierten Blender explizit angeben.
./tools/blender/render.ps1 -Kind all -Epoch all -Faction both -BlenderPath 'C:/Program Files/Blender Foundation/Blender 4.5/blender.exe'

# Exportierte Bilder prüfen.
./.conda/python.exe tools/blender/verify_art.py

# Nach fertigem PNG-Export die verlustfreien Laufzeitbilder aktualisieren.
./.conda/python.exe tools/blender/encode_runtime_images.py
```

Ein vollständiger Neurender ist eine GPU-Produktion und dauert deutlich länger als ein Spielbuild. Das heruntergeladene Blender-Programm gehört nicht in Git.

## Entwicklung und Prüfung

```powershell
# TypeScript und isolierte Gameplay-Regeln
npx tsc --noEmit
npm run test:unit -- --runInBand

# Browser-Integration
npm test

# Auslieferungsbuild
npm run build
```

Die Playwright-Prüfung benötigt alle fertigen Laufzeitbilder und Metadaten. Der Vorabtest prüft Vollständigkeit, Bildabmessungen, getrennte Fraktionsbilder und Quell-/WebP-Hashes sowie vollständige Gang-, Waffen- und Reaktionsmetadaten mit den tatsächlichen Laufzeitvalidatoren. Danach folgen echte Canvas-Eingaben für Menüs, Einstellungen, Rekrutierung, Pause, Tempo, Bauplätze, Fähigkeiten, Epochen und Ergebnisfluss. Technisch eingerichtete Animationsfälle prüfen zusätzlich Wegbezug, Kontaktzeit, Projektilursprung und Objektwiederverwendung. Sie ersetzen keine reguläre Partie.

Playwright nutzt lokal installiertes Chrome unter Windows, sonst sein Chromium. Über `QA_BROWSER_PATH` kann eine andere lokale Browserdatei gewählt werden. Falls kein Browser installiert ist, stellt `npx playwright install chromium` den Testbrowser bereit. Die Suite betreibt einen eigenen lokalen Vite-Server auf **127.0.0.1:5190**, ohne HMR und ohne automatisch geöffnete Fenster.

Bildschirmfotos der Browserprüfung schreibt ein normaler `npm test` nur in den ignorierten Ordner `test-results/`, je Test in einen eigenen Unterordner. Die aufgezeichneten Nachweisbilder in `art/qa/` bleiben dabei unverändert: die drei Dialogbilder `pause-keyboard-focus.png`, `victory-keyboard-focus.png` und `defeat-keyboard-focus.png` sowie die fünf Aufklärungskarten `wave-tactics-v1/intel-{epoch}-900.png` für `stone`, `castle`, `renaissance`, `modern` und `future`. Nur ein ausdrücklich angeforderter Nachweislauf überschreibt diese acht Dateien. Sieh dir die neuen Bilder danach an und übernimm sie nur bewusst in einen Commit.

```powershell
# Nachweisbilder in art/qa/ bewusst neu aufnehmen
$env:QA_CAPTURE_EVIDENCE = '1'
npm test
# Sonst gilt die Variable für jeden weiteren Lauf dieser PowerShell-Sitzung
Remove-Item Env:QA_CAPTURE_EVIDENCE
```

`tools/combat-playthrough.mjs` ist eine zusätzliche technische Simulation mit automatisierten Kaufentscheidungen und beschleunigter interner Zeitschleife. Sie ersetzt keine tatsächlich über die Oberfläche gespielte Partie. Mit `QA_SEED` kontrolliert sie Startzeit, Zufallsfolgen und eine getrennte Testuhr; jede Ausführung schreibt neue Berichte statt alte Nachweise zu überschreiben. `node tools/run-seeded-balance.mjs` vergleicht drei Strategien/Schwierigkeiten mit drei Seeds. Ergebnisse, überprüfte Grenzen und echte Spielnachweise werden in [QA_REBUILD.md](docs/QA_REBUILD.md) getrennt dokumentiert.

`node tools/balance-matrix.mjs` kalibriert die Schwierigkeitsgrade: Es spielt komplette Partien mit acht Spielertypen vom Anfänger bis zum Experten, jeweils mit gesetzter „Tagesform“ pro Seed, auf der internen Spieluhr ohne Darstellung. Es benötigt den QA-Server (Standard 127.0.0.1:5190, sonst `QA_BASE_URL`) und schreibt JSONL-Rohdaten sowie eine Markdown-Übersicht nach `art/qa/<Gruppe>/` (`QA_REPORT_GROUP`). `QA_DIFFICULTIES`, `QA_STRATEGIES`, `QA_SEEDS`, `QA_SPEED` (1, 2 oder 4), `QA_PARALLEL`, `QA_MAX_MINUTES` (Zeitgrenze, Standard 20) und `QA_VARIANTS` (JSON-Datei mit Balance-Varianten) steuern den Lauf. Bot-Ergebnisse ersetzen keine menschlichen Partien; die Kalibrierung und ihre Grenzen stehen in [QA_REBUILD.md](docs/QA_REBUILD.md).

## Orientierung im Projekt

| Pfad | Inhalt |
|---|---|
| `src/scenes/` | Laden, Menüs, Schlacht und HUD |
| `src/game/` | Kampfregeln und begrenzte visuelle Effekte |
| `src/audio/` und `src/utils/` | Audio und unterstützende Systeme |
| `src/ui/` | Gestaltung, deutsche Bezeichnungen und Rollen |
| `data/` | Einheiten, Epochen, Turmdaten und Spielbalance |
| `tools/blender/` | Modellierung, Rendern, Montage und Grafikprüfung |
| `e2e/` | Browserprüfungen und eigener QA-Server |
| `art/qa/` | Screenshots, Messungen und Spielprotokolle |
| `docs/REBUILD_PLAN.md` | Eigenständiger Entwurf und Qualitätskriterien |

Die bestehende Spiellogik wurde überarbeitet; die Umsetzung bleibt ein kompaktes seitliches Strategiespiel. Breite Inhalte einer großen Studioproduktion, umfangreiche Figurenanimationen und professionell produzierte Musik sind noch keine erreichten Eigenschaften dieses Stands.

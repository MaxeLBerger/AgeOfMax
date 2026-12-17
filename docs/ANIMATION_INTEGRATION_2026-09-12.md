# Animation v3: Integrationsstand vom 12. September 2026

**Status: Animation v3 vollständig integriert, geprüft, selbst gespielt und lokal auf Port 5191 ausgeliefert.** Alle 20 Einheitentypen sind für beide Fraktionen freigegeben. 40 erhaltene Blender-Quellen wurden regulär zu 40 Sheets aus 640 Frames neu exportiert und in einen isolierten Spielstand eingebunden. Dieser Stand besteht 172 Jest-Tests, 47 Browserprüfungen, beide TypeScript-Prüfungen, Lint und Produktionsbau.

Die eigene Normal-Partie endete nach **19 Minuten 21,837 Sekunden Spielzeit** mit einer regulären Niederlage; 316 Gegner wurden besiegt und alle fünf Zeitalter verdient. Der echte Ergebnis-Neustart bestand. Am 12. September um 16:24:55 (Europe/Berlin) wurden 139 Dateien einschließlich Hauptcode, Einheitenszenen und Assets lokal übernommen. **Port 5191 liefert seit dem geprüften Releasewechsel die neue 16-Frame-Version.** Die abgeschlossene Integration belegt kein erreichtes AAA-Niveau.

Der [abschließende Release-Gesamtbeleg](../art/qa/releases/animation-v3/release-validation.json) vom **12. September 2026, 16:30 (Europe/Berlin)** bestätigt 172 Hauptquellen-Jest-Tests, 47 Stage-Browserfälle, die vollständige Partie samt Neustart, 139 übernommene Dateien sowie die byteidentische lokale Auslieferung. Er führt die einzelnen Nachweise mit ihren SHA-256-Prüfsummen zusammen und hält `aaaAchieved: false` ausdrücklich fest.

## Ausgangspunkt und Umfang der Fortsetzung

Die [Bestandsaufnahme](STATUS_2026-09-12.md) wurde nach frischem GitHub-Abruf gegen `3db6b8bbbf93d19d32aa00d8792668dc8b9a893c` erstellt. Sie beschreibt den damaligen Ausgangspunkt. Danach wurde PR #43 lokal in die Fortsetzung übernommen; außerdem wurden die fehlenden Animationsfamilien fertiggestellt, ihre Quellen-/Bildverträge geprüft und die 16-Frame-Integration auf den aktuellen Spielcode aufgebaut. Das ist keine Behauptung eines GitHub-Merges oder Deployments.

| Bereich | Tatsächlich erreicht | Noch offen |
|---|---|---|
| Familienfreigabe | 20/20 Typen, 40 gespeicherte Fraktionsquellen | Kein offener Figurenbatch für den vereinbarten Gang-/Angriffsvertrag |
| Reguläre Produktion | 640 echte Frames, 40 Sheets, 48 Samples | Weitere Künstlerrevisionen über diese Gang-/Angriffsclips hinaus |
| Unabhängiger Pixelvergleich | 40/40 Sheets, 640/640 Frames bestanden | Kein allgemeines Qualitätsurteil allein aus Pixelgrenzen |
| Integration | 72 Runtime-Assets; Weganimation, Kontakt, Marker, Metadaten und Neustart geprüft; natürliche vollständige Partie abgeschlossen | Weitere Qualitätsarbeit und unabhängige Partien |
| Statische und Browser-QA | 172/172 Jest und 47/47 Browserfälle bestanden | Breitere unabhängige Spiel-, Audio- und Geräteprüfungen |
| Lokale Übernahme und Release | 139 Dateien übernommen; 74-Dateien-Paket auf Port 5191 bytegenau geprüft, Vorgänger erhalten | Kein GitHub-Push oder öffentliches Deployment in diesem Auftragsschritt |

Frühere Siege, die 120 Jest-Tests vom 9. September und damalige 73-Dateien-Builds bleiben gültige historische Belege für ihre jeweilige Version. Sie werden nicht als Ergebnis dieser Integration wiederverwendet. [Historisches Prüfprotokoll](QA_REBUILD.md).

## Verbindlicher Animationsvertrag

| Eigenschaft | Wert |
|---|---|
| Typen und Fraktionen | 20 Typen × 2 Fraktionen = 40 Sheets |
| Einzelbild und Sheet | 256 × 256; 16 horizontale RGBA-Frames ergeben 4096 × 256 |
| Gang | Nullbasierte Frames 0–7, Phase aus real zurückgelegter Strecke |
| Angriff | Nullbasierte Frames 8–15, 40 ms pro Pose |
| Kontakt | Frame 12 ab 160 ms Spielzeit |
| Gesamter Angriffsclip | 320 ms Spielzeit |
| Waffenmarker | 20 IDs mit je 16 projizierten `[x,y]`-Paaren |
| Gangmetadaten | 20 vollständige Datensätze, `animationLayoutVersion: 3` |
| Fußanker | `(0.5, 0.92)`, bei 256 Pixeln also y = 235,52 |

40 ms bezeichnet die Zeit einer **Angriffspose**. Die Gangposen besitzen keinen pauschalen 40-ms-Takt. Bei 4× läuft die Spielzeit schneller; bei Pause stehen Physik und Darstellung still. Physik und Rendern sind diskret: Der tatsächliche Callback wird im ersten passenden Simulationsschritt beobachtet, nicht mit einer Garantie auf exakt 160 ms Wanduhrzeit.

Die Darstellung wird nach dem Physikschritt aus der aktuellen Spriteposition aktualisiert. Die Phase wächst um `abs(Delta-X) / skalierteZyklusstrecke`, ohne einen zweiten Geschwindigkeits- oder Zeitfaktor. Die Metadaten speichern die Zyklusstrecke bereits in Spielpixeln bei Referenzskalierung; eine andere Skalierung wird genau einmal berücksichtigt. Gemessene Stützphasen und Rad-/Kettengeometrie stammen aus der Blender-Produktion. Der echte TypeScript-Validator kontrolliert IDs, Layout, Wertebereiche und die Übereinstimmung von Zyklusstrecke, nominaler Dauer und Einheitengeschwindigkeit.

Humanoide, Reittiere und der Mech wechseln beim Stillstand auf eine gespeicherte Stützpose. Räder und Ketten behalten ihren Winkel. Dieser diskrete Stützwechsel kann eine kleine sichtbare Fußbewegung verursachen; er ist noch keine fließende Übergangsanimation. Beim Fortsetzen wird von der beibehaltenen Phase weitergerechnet. Wiederverwendete Einheitenobjekte bekommen einen neuen Bewegungszustand.

Nahkampfschaden wird am verzögerten Kontakt ausgelöst. Fernkämpfer geben ihr Projektil am Kontaktmarker 12 frei; der Schaden folgt beim tatsächlichen Projektiltreffer. Entfernte oder wiederverwendete Ziele dürfen vor dem Kontakt keine veraltete Freigabe mehr erhalten. Der Abgleich eindeutiger Laufzeit-UIDs schützt diese Wiederverwendung.

Quellen: [Stage-Animationshelfer](../art/blender/candidates/animation-v3/runtime-stage/src/game/unitAnimation.ts), [Stage-BattleScene](../art/blender/candidates/animation-v3/runtime-stage/src/scenes/BattleScene.ts), [Gangdaten](../art/blender/candidates/animation-v3/runtime-stage/public/assets/reborn/gait-metadata.json), [Waffenmarker](../art/blender/candidates/animation-v3/runtime-stage/public/assets/reborn/weapon-sockets.json).

## Quellen und Produktionsnachweise

Die [Familienliste](../art/blender/candidates/animation-v3/accepted-families.json) enthält alle 20 Typen und SHA-256-Prüfsummen der 40 freigegebenen Blender-Quellen. Die 40 korrekt benannten Exportkopien liegen unter [complete-reexport/sources](../art/blender/candidates/animation-v3/complete-reexport/sources/). Sie sind erhaltene editierbare Quellen, keine aus den PNGs rückgerechneten Modelle.

Es gibt weiterhin **85 kanonische Szenen**: 40 Einheiten, zehn Basen, 30 produzierte Türme und fünf Schlachtfelder. Die lokale Übernahme ersetzte genau die 40 betreffenden Einheitenszenen; Kandidaten und Sicherungskopien zählen nicht als zusätzlicher Spielinhalt. Die Laufzeit benötigt davon nur die 15 Spielertürme. Während der isolierten Abnahme blieben die kanonischen 85 Szenen unverändert; die anschließende Übernahme ist separat protokolliert.

[reexport_animation_migration.py](../tools/blender/reexport_animation_migration.py) nutzte den regulären [export_scenes.py](../tools/blender/export_scenes.py) mit Blender 4.5.13 LTS, Cycles/OptiX und **48 Samples je Frame**. Der komplette Lauf renderte **640 Frames**. Die gespeicherten Quellen, Kameras und Bildgrößen stimmen mit der Familienfreigabe überein. Die 40 Sheets enthalten jeweils acht unterschiedliche Gang- und acht unterschiedliche Angriffsbilder.

| Nachweis | Belegt |
|---|---|
| [Preflight](../art/blender/candidates/animation-v3/complete-reexport/preflight.json) | Alle Typen, Quellen, gespeicherten Gangdaten und 20 × 16 projizierte Marker vor dem vollständigen Render |
| [Regulärer Renderbericht](../art/blender/candidates/animation-v3/complete-reexport/render-validation.json) | 640 Frames, 40 Sheets, 48 Samples, vollständige Gänge/Marker und unveränderte beobachtete Quellen |
| [Unabhängiger Pixelvergleich](../art/blender/candidates/animation-v3/complete-reexport/pixel-validation.json) | Alle 40 Sheets/640 Frames gegen freigegebene Referenzen: Alpha exakt, RGB maximal eine Stufe, korrekte Maße, keine leeren/geclippten Frames |
| [Familien-Exportaudits](../art/blender/candidates/animation-v3/exporter-audits/) | Regulärer Export der verfassten Familien, echte Marker und Quellenverträge |
| [Runtime-Assetmanifest](../art/blender/candidates/animation-v3/runtime-stage/runtime-assets-manifest.json) | Herkunft und Hash jedes Assets sowie Source/Data/E2E-/Konfigurationsdateien des geprüften Spielstands |

Der Pixelvergleich verwendet vier feste Grenzen: `rgbMaxDelta: 1`, `alphaMaxDelta: 0`, `clipAlphaThreshold: 12` und `edgeMarginPixels: 2`. Auch RGB-Werte unter vollständig transparenten Pixeln werden verglichen. Er behauptet keine byteidentische unabhängige Cycles-Ausgabe. Die danach in Stage kopierten 40 regulären Sheets sind dagegen byteidentisch mit diesen tatsächlichen Reexport-Dateien.

## Isolierter Spielstand und technische Abnahme

[stage-animation-runtime.mjs](../tools/stage-animation-runtime.mjs) bereitet die Codeintegration mit 14 gegen aktuelle Hauptquellen abgesicherten Transformationen vor. [prepare-animation-runtime-assets.mjs](../tools/prepare-animation-runtime-assets.mjs) prüft danach Quell-, Code-, Render- und Pixelverträge vor seinen ersten Schreibzugriffen. Es verwendet den echten strikten TypeScript-Validator für Gangdaten und erhält vorhandene Stage-Tests.

Der Aufbau enthält **30 unveränderte statische Bilder + 40 reguläre Einheitensheets + zwei Metadatendateien = 72 Runtime-Assets**. `node_modules` wird nicht kopiert; Stage verwendet die lokale Installation des Repositories. Die Installation arbeitet mit gesicherten einzelnen Dateiersetzungen und Rückstelljournal. Sie ist keine atomare Mehrdatei-Transaktion; das fertige Manifest wird zuletzt installiert. Root-`public`, kanonische Quellen und bisheriges `dist` werden dabei nicht beschrieben. [Aufbauvertrag und Grenzen](../art/blender/candidates/animation-v3/RUNTIME_ASSETS_PREPARATION.md).

| Prüfung vom 12. September | Ergebnis |
|---|---|
| Jest gegen Stage-`src` mit explizitem `--rootDir` | **172/172**, neun Suiten, exit 0 |
| TypeScript Spiel / gesamte QA | Beide exit 0 |
| ESLint | exit 0, maximal null Warnungen |
| Produktionsbau mit Stage als Arbeitsverzeichnis | exit 0; **74 Dateien / 26.623.369 Bytes** |
| Paketinhalt | 72 Runtime-Assets plus HTML und ein JS-Bundle; alle 72 Assethashes identisch |
| Browser-Suite auf eigenem Stage-Port 5193 | **47/47**, davon 16 Animationsfälle und 31 weitere Fälle, exit 0 |
| Hashbindung | Alle 150 gebundenen Stage-Dateien über statische QA unverändert; Browsernachweis ebenfalls unverändert |

Der [Gesamtabnahmenachweis](../art/blender/candidates/animation-v3/runtime-stage/qa-validation.json) bindet zusätzlich den Produktionsstart ohne Entwicklungsbrücke, die persönliche Sichtabnahme und die vollständige eigene Partie an denselben Runtime-Manifesthash.

[Statische QA mit genauen Befehlen, Logs und Hashes](../art/blender/candidates/animation-v3/runtime-stage/art/qa/animation-integration-20260912/static-qa.json), [Browserbericht](../art/blender/candidates/animation-v3/runtime-stage/art/qa/animation-integration-20260912/browser-qa.json), [Browserlog](../art/blender/candidates/animation-v3/runtime-stage/art/qa/animation-integration-20260912/browser-tests-attempt-02.log).

Der gebundene Runtime-Manifesthash lautet `723a98c116c37043627c82f91b550d74ec295e2c5084580b5abc85ff10623226`. Der statische Bericht hat SHA-256 `64cffc04ac75ab903e8a9b1f4cb1b1536e45c4f4885b166c46d9258cae8c5ae6`. Nachträgliche Code-/Assetänderungen würden diese konkrete Abnahmebindung aufheben.

Die 16 Animationsfälle prüfen unter anderem den tatsächlich dargestellten Weg nach Physik, beide Fraktionen bei 1×/4×, Stoppen/Fortsetzen, Kontaktframe und reale Projektilmarker, Räder/Ketten, Reittier und Mech, fehlende Gangmetadaten, Objektwiederverwendung, Zielverlust vor Kontakt und korrekt entfernte Listener beim Szenenwechsel. Mehrere Fälle richten Einheiten und Spielwerte gezielt ein. Das sind funktionale Proben und kein vollständiger erspielter Sieg.

Der erste statische Versuch hatte 171/172 Tests: Einem Testfixture fehlte der echte Scene-Emitter für das neue Shutdown-Cleanup. Der erste Browserstart führte wegen eines Node-22-JSON-Importfehlers im QA-Global-Setup keine Tests aus. Beide QA-Probleme wurden im Stage-Builder korrigiert, die Stage neu aufgebaut und sämtliche oben genannten Prüfungen danach erneut bestanden. [Erster statischer Versuch](../art/blender/candidates/animation-v3/runtime-stage/art/qa/animation-integration-20260912/attempt-01/static-qa.json) und Browserlogs bleiben erhalten.

Vite meldet ein JavaScript-Bundle von etwa **1,62 MB unkomprimiert / 385 kB gzip** sowie gemischte statische/dynamische Imports zweier Szenen. Der erfolgreiche Build ist kein Leistungsbenchmark.

## Gesamtsicht der integrierten Animation

Die tatsächlichen Bilder aller 20 Typen beider Fraktionen und die fünf vollständigen HUDs wurden persönlich angesehen und für den vereinbarten Integrationsstand abgenommen. Die technische Laufzeitsequenz beobachtete bei allen 40 Varianten Gang 0–7 und Angriff 8–15, 28 Projektilabgaben mit anschließend sichtbarem Kontaktframe 12 und 46 Schadensereignisse. Es traten keine Page-, Konsolen- oder HTTP-Fehler auf. Die zusätzliche Sichtprüfung fand keine fehlenden Texturen, falschen Teamfarben, benachbarten Sheetstreifen oder fehlenden Porträts.

Die Szene wurde ausdrücklich technisch eingerichtet; diese Sichtabnahme ist keine erspielte Partie. Die Abgabezeitwerte aus dem Timer-Callback allein sind außerdem kein genauer 160-ms-Nachweis. Dafür gelten die getrennten Browserfälle mit Präsentationsbeobachtung nach dem Physikschritt. [Gesamter Sichtbericht mit Originalbildern und tatsächlichen Canvas-Videos](../art/blender/candidates/animation-v3/runtime-stage/art/qa/animation-integration-20260912/visual-review/README.md), [Messwerte aller 40 Varianten](../art/blender/candidates/animation-v3/runtime-stage/art/qa/animation-integration-20260912/visual-review/summary.json).

**Konkrete verbleibende Qualitätslücke:** Große Nahkämpfer überlappen im direkten Angriff deutlich. Gemessene Ankerabstände: Dinosaurierreiter 32,2 px, Ritter 35 px, Kavallerie 37,4 px und Titan 43,1 px. Besonders die Reittierkörper verschmelzen dabei sichtbar. Diese Beobachtung wird nicht als neu durch v3 verursachter Fehler behauptet. [Dinosaurierreiter im echten Kontaktbild](../art/blender/candidates/animation-v3/runtime-stage/art/qa/animation-integration-20260912/visual-review/stone-dino-rider-combat-review.jpg), [Titan im echten Kontaktbild](../art/blender/candidates/animation-v3/runtime-stage/art/qa/animation-integration-20260912/visual-review/future-super-heavy-combat-review.jpg). Die abgenommene Integration erhält deshalb ausdrücklich kein AAA-Qualitätsurteil.

Die lesende Ursachenprüfung fand für jeden Typ denselben 28 × 44 Weltpixel-Collider. Zielwahl, Bewegungsstopp und die Prüfung beim 160-ms-Nahkampfkontakt verwenden Ankerreichweiten von 34/36/38/44 Pixeln; eigene Formationen arbeiten mit Abständen von 24/36 Pixeln. Die Körperbreite des Gegenübers geht darin nicht ein. Diese Regeln sind in GitHub-Ausgangsstand, aktuellem Hauptcode und 16-Frame-Stage gleich. Die gemessenen Kontaktabstände entsprechen bereits der bisherigen Annäherung bei 60 Hz. Damit ist keine neue Abstandsregression durch die Migration belegt; veränderte Posen können die sichtbare Überdeckung trotzdem verstärken. [Geprüfte Kampflogik](../art/blender/candidates/animation-v3/runtime-stage/src/scenes/BattleScene.ts).

**Nächster Qualitätsschritt, P1:** Verbindliche Körperbreiten je Typ ohne Waffen und transparente Bildränder einführen und gemeinsam für Collider, Formationsabstand, gegnerischen Mindestabstand sowie Nahkampf-Zielwahl, Stopp und Trefferprüfung verwenden. Nur den Collider zu verbreitern könnte unverwundbare Blockaden erzeugen. Gemischte Größenpaare und die Balance müssen anschließend erneut geprüft werden. Diese Analyse verändert noch keine Kampfregel.

## Eigene Partie und Releasezustand

**Eigene vollständige Normal-Partie: reguläre Niederlage nach 19 Minuten 21,837 Sekunden Spielzeit, 316 besiegte Gegner und Welle 27.** Alle fünf Zeitalter wurden durch verdiente Erfahrung erreicht. Das Eingabeprotokoll enthält 332 Tastenbefehle und 47 Klicks sowie 93 Warte- und 19 Aufnahmeaktionen, insgesamt 491 protokollierte Aktionen; Tempo 1×/4× und Pause wurden über die Oberfläche bedient. Spielwerte wurden zur Protokollierung nur gelesen. Es gab weder injiziertes Gold/EP noch interne Zeitsprünge oder automatisierte Kaufentscheidungen. Die Fehlerliste ist leer. Die unveränderliche Clientkopie stimmt mit dem endgültigen Stage-Spielstand überein.

Am Ende waren die eigene Basis zerstört und 5.480 gegnerische Basis-HP übrig. Drei tatsächlich gebaute und ausgebaute Verteidigungen standen auf Stufe drei. Die Ergebnisansicht zeigte die reguläre Niederlage; der anschließende echte Neustart setzte Epoche, Erfahrung, Kills, Welle, Türme und Tempo zurück. Danach wurden ein Keulenkämpfer bezahlt rekrutiert und die Pause bedient. Der erfasste Neustart hat 198 Gold nach Kauf und erstem Einkommen, Epoche 0, 0 EP/Kills und Tempo 1×.

[Ergebnis- und Neustartwerte](../art/blender/candidates/animation-v3/runtime-stage/art/qa/animation-integration-20260912/manual-final/manual-result.json), [Eingaben, Warte-/Aufnahmeaktionen und gelesene Zustände](../art/blender/candidates/animation-v3/runtime-stage/art/qa/animation-integration-20260912/manual-final/manual-playthrough.jsonl), [echtes Ergebnisbild](../art/blender/candidates/animation-v3/runtime-stage/art/qa/animation-integration-20260912/manual-final/18-late-result.jpg), [echter Neustart](../art/blender/candidates/animation-v3/runtime-stage/art/qa/animation-integration-20260912/manual-final/19-restart.jpg), [persönliche Sichtfreigabe](../art/blender/candidates/animation-v3/runtime-stage/art/qa/animation-integration-20260912/root-visual-review.json).

Das ist eine einzelne Normal-Partie ohne vorgegebenen Zufalls-Seed. Sie belegt einen vollständigen funktionierenden Spiel-/Ergebnisfluss, keine allgemeine Siegquote oder langfristig gute Balance. Die angezeigte Bildrate eines einzelnen Rechners wird nicht als Gerätebenchmark verwendet.

Ein früherer begonnener Lauf wurde nach einem Neuaufbau der Stage durch einen Vite-Neustart unterbrochen. Das bleibt als QA-Umgebungsabbruch protokolliert und wird weder als Spielfehler noch als vollständige Partie gezählt. Der abgeschlossene Wiederholungslauf nutzte deshalb eine unveränderliche Clientkopie. [Abbruchprotokoll](../art/blender/candidates/animation-v3/runtime-stage/art/qa/animation-integration-20260912/interrupted-manual-attempt.json).

**Lokale Übernahme abgeschlossen:** Nach bestandener vollständiger Abnahme und Dry-Run wurden am 12. September 2026 um **16:24:55 (Europe/Berlin)** 139 Dateien übernommen. Das [Übernahmeprotokoll](../art/blender/candidates/animation-v3/promotion.json) enthält vorherige und neue SHA-256-Prüfsummen, den Sicherungs-/Transaktionspfad und die Bindung an `qa-validation.json` und das Runtime-Manifest. Es umfasst Hauptcode, Metadaten, die 40 kanonischen Einheitenszenen, Laufzeitbilder und zugehörige abgeleitete Dateien. Export-CLI, PowerShell-Einstieg, Packer und Verifier verwenden jetzt standardmäßig 16 Frames. Der logische Quellenbestand bleibt 85 Szenen.

**Lokaler Releasewechsel abgeschlossen:** Die Vorschau [127.0.0.1:5191/AgeOfMax/](http://127.0.0.1:5191/AgeOfMax/) liefert das neue Paket unter `.cache/continuation-20260912/package/`. Am 12. September um **16:26:41 (Europe/Berlin)** waren alle **74 ausgelieferten HTTP-Dateien / 26.623.369 Bytes** byteidentisch zum Paket; der Hauptquellen-Build war zuvor byteidentisch zum geprüften Stage-Build. Ein bereits geöffnetes Spiel muss neu geladen werden. Die lokale Vorschau hängt an der laufenden Sitzung.

Der Produktionsbrowser lud alle **72 Runtime-Assets** ohne Laufzeit-/Assetfehler und ohne Entwicklungsbrücke. Neue Schlacht, Normal-Auswahl und drei reguläre Rekrutierungen funktionierten. Menü und tatsächliches Produktions-Schlachtbild wurden persönlich angesehen. Dieser kurze Produktionslauf ergänzt die davor abgeschlossene volle Partie des identischen Clients. [Hauptbuild gegen Stage](../art/qa/releases/animation-v3/root-build-comparison.json), [74 HTTP-Dateien mit Hashvergleich](../art/qa/releases/animation-v3/production-manifest.json), [Produktionsstart](../art/qa/releases/animation-v3/production-smoke.json), [Menübild](../art/qa/releases/animation-v3/production-menu.jpg), [Schlachtbild](../art/qa/releases/animation-v3/production-battle.jpg).

Die kanonische [Grafikprüfung](../art/blender/verification.json) besteht mit **85/85 Bildern, 85/85 Quellen, 20 Waffenmarkerreihen und 20 Gangdatensätzen** bei 16 Frames. Der unabhängige [Nachtest der übernommenen Hauptquellen](../art/qa/releases/animation-v3/root-checks.json) besteht erneut mit **172/172 Jest-Tests**, TypeScript, QA-TypeScript und ESLint; alle Exitcodes sind null. Seine Herkunftsprüfung bestätigt die unveränderte Bindung an den Übernahmestand. Die 47 Browserfälle wurden gegen Stage ausgeführt; Hauptbuild- und HTTP-Hashvergleich belegen die identische Auslieferung.

Die Vorgängerdateien sind im `previous/`-Verzeichnis der protokollierten Übernahmetransaktion gesichert; die bisherige Produktionsvorschau bleibt als älteres Paket erhalten. GitHub-Push und öffentliches Deployment wurden durch diesen lokalen Releasewechsel nicht ausgeführt.

## Isoliert reproduzieren

Die regulären Prüfungen des inzwischen übernommenen Hauptquellenstands laufen aus dem Repository-Verzeichnis:

```powershell
npx tsc --noEmit
npm run test:unit -- --runInBand
npm test
npm run build
./.conda/python.exe tools/blender/verify_art.py
```

Die folgende **historische Aufbaufolge vor der Übernahme** dokumentiert den tatsächlich verwendeten isolierten Produktionsweg. Die abgesicherten Stage-Transformationen erwarten den damaligen 8-Frame-Quellstand; der Asset-Assembler verlangt außerdem die damaligen Root-Vorherhashes. Nach der Übernahme werden beide Werkzeuge beim bereits migrierten Hauptcode erwartbar abgelehnt. Ein erneuter Aufbau benötigt einen getrennten Checkout des protokollierten Ausgangsstands einschließlich der gesicherten Vorherdateien und passenden lokalen Änderungen; dies ist keine allgemeine erneut ausführbare Migrationsanleitung für den aktuellen Rootstand. Ein kompletter Reexport benötigt die lokalen 40 freigegebenen Quellen, Blender und GPU-Zeit. Render-/Stage-Aufbau überschreiben ihre jeweiligen Prüfausgaben; laufende Abnahmepartien und aufgezeichnete Belege benötigen ihren unveränderten Client.

```powershell
# Vollständiger regulärer Reexport aller 40 freigegebenen Quellen.
& ./downloads/blender-runtime/blender-4.5.13-windows-x64/blender.exe `
  --disable-autoexec -b --python-exit-code 1 `
  --python tools/blender/reexport_animation_migration.py -- --samples 48
./.conda/python.exe tools/blender/compare_animation_reexport.py

# Codeaufbau und anschließend Assetaufbau, jeweils isoliert.
node tools/stage-animation-runtime.mjs
node tools/prepare-animation-runtime-assets.mjs --check-only
node tools/prepare-animation-runtime-assets.mjs

# Tatsächliche Stage-QA; der Runner protokolliert neue Versuche getrennt.
node art/blender/candidates/animation-v3/runtime-stage/art/qa/animation-integration-20260912/run-static-qa.mjs
node node_modules/@playwright/test/cli.js test --config art/blender/candidates/animation-v3/runtime-stage/playwright.animation.config.ts
```

Die statische QA setzt das Arbeitsverzeichnis und Jest-`--rootDir` ausdrücklich auf Stage. Der genaue ausführbare Node-Pfad, die Argumente, Exitcodes, Testdateien und Buildhashes stehen im Bericht. Ein einfaches `npm test` oder `npm run build` im Repository prüft den inzwischen übernommenen Hauptquellenstand; die vorstehenden 172/47-Ergebnisse bleiben als konkrete Stage-Nachweise erhalten.

## Was zum AAA-Ziel weiterhin fehlt

- **Kampfinszenierung:** Die im [Gesamtsichtbericht](../art/blender/candidates/animation-v3/runtime-stage/art/qa/animation-integration-20260912/visual-review/README.md) beobachtete starke Überlappung großer Nahkämpfer bleibt offen. Eigenständige Treffer-/Sterbeclips, flüssige Zustandsübergänge und abwechslungsreichere Reaktionen fehlen. Acht Gang- und acht Angriffsbilder beseitigen nicht alle Sprünge zwischen Posen.
- **Visuelle Tiefe:** Gesichter, Hände, Kleidungs-/Materialdetails und belebte Umgebungen bleiben stilisiert und vergleichsweise einfach. Die vorhandenen statischen Kulissen besitzen noch keine breitere dynamische Inszenierung.
- **Audio:** Prozedurale Musik/Effekte sind vorhanden; eine künstlerische Abnahme nach Gehör und ein ausgearbeitetes Audioangebot sind nicht durch Browser- oder Buildtests belegt.
- **Spielspaß und Balance:** Eigene Partien und Bots ersetzen keine unabhängigen Anfänger-/Fortgeschrittenentests. Verständlichkeit des Spätspiels, sinnvolle Gegenstrategien, Frustpunkte und Wiederspielreiz müssen anhand mehrerer Menschen bewertet werden.
- **Geräte und Zugänglichkeit:** Kein vollständiges Touchlayout, keine umfassende semantische Canvas-Bedienung und keine lückenlose Tastaturbedienung sämtlicher Bau-/Inspektionsaktionen. Ladezeit, Bildrate und Speicherverbrauch brauchen Messungen auf festgelegten Zielgeräten.

**AAA-Aussehen und AAA-Spielspaß bleiben offene Qualitätsziele.** Der belegte Fortschritt ist eine vollständige, reproduzierbar exportierte und technisch integrierte Animation für alle vorhandenen Einheitentypen.

# Isolierte Runtime mit allen 40 Animationssheets vorbereiten

`tools/prepare-animation-runtime-assets.mjs` baut ausschließlich den Prüfstand
`art/blender/candidates/animation-v3/runtime-stage/` auf. Es ersetzt keine
Produktionsdateien, keine kanonische Blenderquelle und keinen Root-Build.
Vorhandene Stage-Quellen und lokale E2E-Tests werden weder gelöscht noch kopiert.
Die tatsächliche Produktionsübernahme bleibt eine Entscheidung des Hauptagenten.

## Voraussetzungen

Vor **jedem ersten Schreibzugriff** prüft das Werkzeug:

- Alle 20 Typen/40 Quellen sind in `accepted-families.json` freigegeben. Die
  Kandidatenquellen und die 40 Kopien unter `complete-reexport/sources/` haben
  exakt ihre freigegebenen SHA-256-Prüfsummen.
- `runtime-stage/manifest.json` stammt aus `stage-animation-runtime.mjs`. Alle
  `beforeSha256` passen zum aktuellen Root-Code, alle `stagedSha256` zu den
  vorbereiteten Änderungen. Auch unveränderte `src/`, `data/` und `e2e/`-Kopien
  werden gegen Root geprüft. Zusätzliche Stage-Tests bleiben erhalten und
  erhalten eine eigene Prüfsumme; `e2e/unit-animation.spec.ts` muss existieren.
- `complete-reexport/preflight.json` und `render-validation.json` belegen den
  vollständigen regulären Export: 40 Quellen, 40 Sheets, 640 echte Frame-Renders,
  mindestens 48 Samples, 20 Gangwerte und 20×16 Waffenmarker.
- `complete-reexport/pixel-validation.json` gehört zu genau diesem Renderbericht
  und dieser Abnahmeliste. Alle 40 Sheets/640 Frames müssen bestanden haben:
  identisches Alpha, maximal eine RGB-Stufe Unterschied zur freigegebenen
  Referenz, acht verschiedene Gang-/Angriffsframes und passende Quellenhashes.
- Der echte, hashgeprüfte TypeScript-Helfer `parseGaitMetadata` aus Stage wird
  mit dem lokal installierten TypeScript transpiliert und ausgeführt. Die
  Gangdaten müssen mit den freigegebenen Familien und dem Preflight übereinstimmen.
  Die Waffenmarker werden gegen die realen Familienmarker abgeglichen.
- Alle PNGs werden auf Dimensionen, RGB/RGBA-Vertrag, vollständige Chunkstruktur,
  sämtliche CRCs und vollständig dekomprimierbare Pixeldaten geprüft. Einheitensheets
  müssen RGBA und 4096×256 sein. Beide Fraktionen müssen sich unterscheiden.
- Alle von Blender protokollierten Quell-/Produktionshashes stimmen weiterhin.
  Root-Public, die 85 kanonischen Blenderquellen und ein vorhandenes Root-`dist/`
  erhalten eigene unveränderte Hashlisten. Vor und nach dem Aufbau werden die
  verwendeten Eingaben nochmals auf Änderungen geprüft.

## Aufruf

Aus dem Repository-Verzeichnis:

```powershell
# Nur vollständige Eingaben prüfen; keinerlei Stage-Dateien schreiben.
node tools/prepare-animation-runtime-assets.mjs --check-only

# Nach bestandenen Voraussetzungen den isolierten Prüfstand aufbauen.
node tools/prepare-animation-runtime-assets.mjs

# Neue isolierte TypeScript-/Browserprüfung.
node node_modules/typescript/bin/tsc -p art/blender/candidates/animation-v3/runtime-stage/tsconfig.qa.json --noEmit
node node_modules/@playwright/test/cli.js test --config art/blender/candidates/animation-v3/runtime-stage/playwright.animation.config.ts

# Vite muss für den isolierten Produktionsbuild mit Stage als Arbeitsverzeichnis laufen.
$taskRepository = (Get-Location).Path
Push-Location -LiteralPath art/blender/candidates/animation-v3/runtime-stage
try { node (Join-Path $taskRepository 'node_modules/vite/bin/vite.js') build --config vite.config.ts }
finally { Pop-Location }
```

Ein fehlender oder unvollständiger Render-/Pixelbericht ist ein absichtlicher
Abbruch. Ein syntaktisch gültiges Werkzeug oder bestandene Einzelprüfungen
behaupten noch keinen vollständigen Runtime-Aufbau.

## Ergebnis und Sicherheit der Stage

Stage erhält ausschließlich 30 unveränderte statische Runtime-PNGs, 40 regulär
neu exportierte Einheitensheets und die zwei Metadatendateien unter
`public/assets/reborn/`: insgesamt **72 Runtime-Assets**. Die kanonischen
85 Blenderdateien bleiben unverändert. `node_modules` wird nicht kopiert;
Auflösung und CLI-Laufzeit verwenden die bestehende Installation im Repository.

`index.html` und `package.json` stammen vom aktuellen Root-Stand. Unter
`qa-snapshots/` liegen zusätzlich die unveränderten Produktindex-, Paket-,
TypeScript- und QA-Konfigurationen als Referenz. Die eigene Browserkonfiguration
verwendet **127.0.0.1:5193**, Stage als Arbeitsverzeichnis und den vorbereiteten
Stage-Assetcheck als Global Setup. Ein bereits belegter Port wird nicht benutzt.
Testausgaben bleiben dadurch innerhalb der Stage.

`runtime-assets-manifest.json` enthält alle Asset-/Quellenprüfsummen,
Source/Data/E2E-Dateihashes, Konfigurations-/Indexsnapshots, Root-Produktionshashes
und die Referenz auf den unabhängigen Pixelvergleich. Sein Status lautet
`prepared_not_promoted`: tatsächliche Browserprüfung, Bewegungssichtung,
Leistungskontrolle und gespielte Partien sind damit noch nicht abgeschlossen.

Der Aufbau entsteht zuerst unter `.runtime-assets-transactions/`. Danach werden
die einzelnen Stage-Assets und die vom Werkzeug erzeugten Entry-/Konfigurationsdateien
atomar ersetzt. Ein Dateijournal ermöglicht die Rückstellung jedes bereits
ersetzten Ziels; dies vermeidet den auf Windows fehlschlagenden Node-Verzeichnis-Move. Vorherige Stage-Dateien bleiben als Backups erhalten; bei einem Fehler
während des Umschaltens werden sie zurückgestellt. Das ist keine atomare
Mehrdatei-Transaktion. Der endgültige Stage-Nachweis wird zuletzt installiert;
Root-Public und alte Releases werden zu keinem Zeitpunkt beschrieben.
Unbekannte oder nachträglich veränderte Dateien in einer bereits bestehenden
Stage-Public-Ausgabe werden nicht stillschweigend überschrieben.

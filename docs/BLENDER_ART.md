# AgeOfMax: The Long Dawn / Blender Art

Die Art Direction wurde eigenständig für AgeOfMax geplant. Es wurden keine vorgefertigten Skills, heruntergeladenen Modelle, fremden Texturen oder Bildgenerierungsdienste verwendet. Die Laufzeitbilder stammen aus eigenen, editierbaren Blender-Szenen.

**Stand 12. September 2026:** Zu den übernommenen 40 Gang-/Angriffssheets mit je 16 Frames kommen 40 separate Treffer-/Todessheets aus 480 neuen Blender-Frames. Die 40 zusätzlichen editierbaren Quellen bewahren den bisherigen Gang-/Angriffsbestand. Entwicklung und Produktion laden 110 verlustfreie WebP; die PNG-Master bleiben erhalten. Alle zehn Reaktions-HUDs wurden persönlich betrachtet; eine neue Normal-Partie endete mit Sieg bei angezeigten 09:31 Minuten, 143 Kills und fünf verdienten Epochen. Neustart und Produktionsübernahme sind geprüft. Port 5191 liefert die neue Fassung. Der [aktuelle Korrekturbericht](FIXES_2026-09-12.md) dokumentiert die Belege und den Abschlussstand der vollständigen Browserprüfung.

## Gestaltung und Umfang

Ein wiedererkennbares Tal verbindet fünf Epochen: Megalithen, Burg, Republik, industrielle Stadt und Aether-Zitadelle. Bronze, Kalkstein, Petrol und Elfenbein verbinden Figuren und Architektur. Spieler tragen Petrol; Gegner karminrote Stoffe, Schilde und lackierte Flächen. Haut, Leder, Holz und Metall behalten ihre Materialidentität. Zukunftseinheiten besitzen zusätzliche Lichtfarben. Balliste und Kanone tragen in Blender gebaute Fraktionswimpel.

Die Figuren besitzen modellierte Kleidung, Waffen und Rüstungen. Animation v3 umfasst vollständige Körperposen, gebundene Hände und Waffen, artikulierte Reittiere, gemessene Rad-/Kettenbewegung und einen eigenen mechanischen Gang für den Mech. Die sichtbaren Familien wurden anhand der tatsächlichen Frames, bewegten Vergleiche und vollständiger Spiel-HUDs abgenommen. Mehr Posen belegen für sich weder glaubwürdige Bewegung noch AAA-Qualität.

| Ausgabe | Anzahl | Aktueller Quellen- und Ausgabeumfang |
|---|---:|---|
| Spieler-Einheiten | 20 | `units/{id}.png`, 4096 × 256 RGBA, 16 Frames |
| Gegner-Einheiten | 20 | `units-enemy/{id}.png`, gleiches Layout, eigene Fraktionsmaterialien |
| Treffer-/Todessheets | 40 | `reactions/{id}.png` und `reactions-enemy/{id}.png`, 3072 × 256 RGBA, 4 + 8 Frames |
| Basen | 10 | `bases/{epoch}.png` und `bases-enemy/{epoch}.png`, 512 × 512 RGBA |
| Verteidigungsanlagen | 30 produziert, 15 in der Laufzeit | `towers/{epoch}-{1..3}.png` und zusätzliche Gegnerquellen, 256 × 256 RGBA |
| Schlachtfelder | 5 | `backgrounds/{epoch}.png`, 1600 × 900 |
| Kanonische editierbare Szenen | 85 | `art/blender/*.blend`; 40 Einheitenszenen nach Abnahme aktualisiert |
| Neue gespeicherte Einheitenquellen | 40 | `art/blender/candidates/animation-v3/complete-reexport/sources/` |
| Zusätzliche editierbare Reaktionsquellen | 40 | `art/blender/candidates/reactions-v1/sources/`, getrennt von den 85 kanonischen Szenen |
| Waffenmarker | 20 × 16 | `weapon-sockets.json`, projizierte Punkte aus animierter Geometrie |
| Gangdatensätze | 20 | `gait-metadata.json`, Layout, Strecke, Geschwindigkeit, Skalierung und Stützphasen |

Bildpfade in der Tabelle gelten relativ zu `public/assets/reborn/`. Sie bezeichnen die erhaltenen PNG-Master; die Laufzeit verwendet die gleichnamigen `.webp`-Dateien. 110 Bilder und drei JSON-Dateien bilden 113 geladene Runtime-Assets. Die historische 72-Dateien-Ausgabe bleibt unter `art/blender/candidates/animation-v3/runtime-stage/public/assets/reborn/` erhalten. Deren 40 Einheitenquellen ersetzten die entsprechenden 40 der 85 kanonischen Szenen; die neuen Reaktionsquellen ergänzen diesen Bestand separat. Archiv- und Baselinekopien erhöhen nicht den logischen Spielumfang.

Epochen-IDs: `stone`, `castle`, `renaissance`, `modern`, `future`. Einheiten-IDs entsprechen exakt `data/units.json`. Alle Figuren schauen in den Quellen nach rechts. Einzelbildgröße: **256 × 256**, Fußanker **(0.5, 0.92)**. Laufzeitindizes **0–7** bilden den Gang, **8–15** den Angriff. Der Angriff zeigt alle **40 ms Spielzeit** die nächste Pose, erreicht Kontaktframe **12 nach 160 ms** und endet nach **320 ms**. Diese Indizes sind nullbasiert.

## Gang nach tatsächlich zurückgelegtem Weg

Die Laufzeit liest die X-Position nach dem abgeschlossenen Physikschritt. Pro Schritt wächst die Gangphase um `abs(neuesX − vorherigesX) / skalierteZyklusstrecke`. Kein zusätzlicher Zeit-, Geschwindigkeits- oder Tempo-Faktor wird darauf multipliziert. Spiegelung kehrt die Blickrichtung um; die positive Weglänge bleibt erhalten. Bei abweichender Darstellungsgröße wird die gespeicherte Zyklusstrecke einmal mit `abs(scaleX) / referenceDisplayScale` angepasst.

Die Blender-Quellen enthalten die zu ihren Posen passenden Gangwerte. Beispiel: Der Keulenkämpfer legt bei 40 Pixeln/s in einem nominalen 520-ms-Zyklus **20,8 Spielpixel** bei Skalierung 0,43 zurück. Beim Mech sind es **17,68 Pixel** bei 34 Pixeln/s, 520 ms und Skalierung 0,57. Die Balliste nutzt einen eigenen gemessenen Radzyklus von etwa **3,551154 Pixeln / 131,524228 ms**, nicht denselben Takt wie ein Humanoid.

Bei Stillstand wählen Zweibeiner und Reittiere die nächste gespeicherte Stützpose. Das ist ein diskreter, kleiner Posewechsel und noch keine ausgearbeitete Übergangsanimation. Räder und Ketten behalten ihre aktuelle Phase. Bei Wiederverwendung eines Einheitenobjekts wird die alte Gang-/Angriffsphase zurückgesetzt. [Tatsächlicher Stage-Helfer](../art/blender/candidates/animation-v3/runtime-stage/src/game/unitAnimation.ts), [geprüfte Gangdaten](../art/blender/candidates/animation-v3/runtime-stage/public/assets/reborn/gait-metadata.json).

## Reproduzierbare Quellen und Export

**Die gespeicherten `.blend`-Szenen sind die verbindliche Geometriequelle.** Bei einer unterbrochenen Schreiboperation wurde die ursprüngliche 70.670 Byte große Datei `rebuild_art.py` mit Nullbytes beschädigt. Die 85 damaligen Blender-Szenen blieben erhalten und wurden erneut geöffnet. Prüfsumme und Befund stehen im [Quellrettungsbericht](../art/blender/source-recovery.json). Die alte Textquelle ließ sich daraus nicht vollständig rekonstruieren. Eine vollständige Neuerzeugung sämtlicher Geometrie aus einer leeren Szene allein aus dem ursprünglichen Python-Code wird weiterhin nicht versprochen.

Der [reguläre Exporter](../tools/blender/export_scenes.py) öffnet und exportiert die gespeicherten Szenen. Er erhält die ausdrücklich verfassten neueren Figuren-/Animationsrevisionen. Die einzelnen Familienwerkzeuge bauen und prüfen deren Pose-, Griff-, Fuß-, Rad- und Waffenverträge auf erhaltenen Ausgangsquellen. [Familienfreigaben einschließlich 40 Quellenhashes](../art/blender/candidates/animation-v3/accepted-families.json) und [unabhängige Exportaudits](../art/blender/candidates/animation-v3/exporter-audits/) halten diese Herkunft nachvollziehbar fest.

Die vollständige Animation-v3-Produktion verwendete **Blender 4.5.13 LTS, Cycles/OptiX, RTX 4070 Ti SUPER und 48 Samples je Frame**. `reexport_animation_migration.py` kopiert die 40 freigegebenen Quellen nach `complete-reexport/sources/` und rendert über die reguläre gespeicherte Szenenpipeline **640 tatsächliche Frames zu 40 Sheets**. Kamera und Bildgröße entsprechen den freigegebenen Quellen. Der anschließende unabhängige Pixelvergleich toleriert höchstens eine RGB-Stufe; Alpha muss exakt gleich sein. Das ist keine Behauptung byteidentischer unabhängiger Renderläufe.

`render-validation.json` bestätigt 640 Frames, 40 Sheets, 20 Gänge und 20 Markerreihen. `pixel-validation.json` bestätigt für alle 640 Frames korrekte Maße, acht verschiedene Gang- und acht verschiedene Angriffsbilder, keine leeren/geclippten Figuren sowie unveränderte Quellen- und Referenzhashes. Der Stage-Assembler übernimmt anschließend die tatsächlichen regulären Sheets byteidentisch; er validiert zusätzlich PNG-Struktur/CRCs, Metadaten mit dem echten TypeScript-Validator und sämtliche Quell-/Codehashes.

Die [isolierten Reproduktionsbefehle](ANIMATION_INTEGRATION_2026-09-12.md#isoliert-reproduzieren) dokumentieren die abgeschlossene 16-Frame-Abnahme. Die `render.ps1`-Befehle exportieren die inzwischen übernommenen **kanonischen** Quellen mit standardmäßig **16 Frames**; auch reguläre Export-CLI, Packer und Verifier wurden gemeinsam umgestellt:

```powershell
./tools/blender/render.ps1 -Kind all -Epoch all -Faction both
./tools/blender/render.ps1 -Kind units -Unit plasma-trooper
./tools/blender/render.ps1 -Kind backgrounds -Epoch stone
./.conda/python.exe tools/blender/verify_art.py
```

Ein kompletter Neurender ist GPU-Produktion, kein gewöhnlicher Spielbuild. Die portable Blender-Runtime unter `downloads/blender-runtime/` gehört nicht in Git. Pillow montiert die PNG-Frames verlustfrei; Zwischenbilder und Kontaktbögen bleiben außerhalb der ausgelieferten Website. Die v3-Zwischenbilder liegen unter `complete-reexport/sources/frames/{player,enemy}/{id}/{0..15}.png`; die früheren `art/blender/frames/{player,enemy}/{id}/{0..7}.png` gehören zum historischen 8-Frame-Vertrag.

## Reaktionen und WebP-Ausgabe

Die [Reaktionsproduktion](../art/blender/candidates/reactions-v1/README.md) enthält eigene Blender-Actions für alle 20 Einheitentypen und beide Fraktionen. `sources/unit-{id}[-enemy].blend` sind 40 separate editierbare Quellen; `render_reactions.py` rendert sie mit 48 Cycles-Samples zu 480 Einzelbildern. `audit_reactions.py` prüft die gespeicherten Posen, erhaltenen Ausgangsquellen, Kamera, Bindungen, Boden und Körpergrenzen. `review_reactions.py` montiert vier Treffer- und acht Todesframes verlustfrei und prüft Pixel, Ränder und Hashes. Alle Werkzeuge liegen im verlinkten Reaktionsordner und schreiben dorthin.

Die Zusatzsheets besitzen 3072 × 256 Pixel und denselben Fußanker `(0.5, 0.92)` wie die Hauptanimation. Trefferframes 0–3 dauern je 40 ms, Todesframes 4–11 je 80 ms Spielzeit. Neue Posen entstehen aus bewegten Gelenken, Körpern und Waffen in Blender. Die Hauptsheets mit Gang 0–7 und Angriff 8–15 bleiben unverändert. Die [Gesamtprovenienz](../art/blender/candidates/reactions-v1/export-validation.json) umfasst alle 40 Quellen und 480 Frames; die [Integrationsfreigabe](../art/qa/fix-all-20260912/reaction-integration.json) hält die fünf persönlich betrachteten Epochenübersichten und die übernommenen PNG-/Quellhashes fest.

Nach der Übernahme aller PNGs und `reaction-metadata.json` erzeugt der [Laufzeitencoder](../tools/blender/encode_runtime_images.py) die WebP-Dateien. Er prüft identische dekodierte RGBA-Werte und bindet Original-/Ausgabehashes im [Manifest](../public/assets/reborn/runtime-images.json). Die kanonischen PNGs werden nicht verändert.

```powershell
./.conda/python.exe tools/blender/encode_runtime_images.py
npm run build
```

Entwicklung und Produktion laden dieselben 110 verlustfreien Bilder: 40 Gang-/Angriffssheets, 40 Reaktionssheets, fünf Hintergründe, zehn Basen und 15 Türme. Waffen-, Gang- und Reaktionsmetadaten ergänzen sie zu 113 Runtime-Assets. Die Bildsumme sinkt von **35.364.252 auf 22.992.008 Bytes**, rund **35 % weniger**. Dies ist kein Größenwert für das gesamte Spielpaket. Der [Chrome-Vergleich](../art/qa/fix-all-20260912/browser-image-equivalence-110.json) bestätigt alle 110 Bilder; Alpha und deckende Pixel sind exakt, teilweise transparente zusammengesetzte Randpixel dürfen höchstens eine RGB-Stufe abweichen.

## Waffenmarker

Die neue `weapon-sockets.json` enthält exakt **16 endliche `[x, y]`-Paare je Einheiten-ID** in ungespiegelten 256-Pixel-Koordinaten. Die Punkte werden aus der ausgewerteten animierten Waffen-Geometrie projiziert. Jede Einheitsszene führt zusätzlich den animierten Empty `Weapon muzzle / runtime socket`. Spieler- und Gegnerquelle müssen passende geometrische Marker liefern; das Spiel spiegelt deren X-Offset zusammen mit dem Bild.

```text
Bildschirm-X = Einheit-X + (Marker-X − 128) × Skalierung × Blickrichtung
Bildschirm-Y = Einheit-Y + (Marker-Y − 235,52) × Skalierung
```

Die Blickrichtung beträgt rechts `1`, links `-1`. Die Freigabe des Projektils nutzt Marker **12** nach **160 ms Spielzeit**. Bei Fernkampf entsteht Schaden beim späteren tatsächlichen Projektiltreffer; bei Nahkampf am verzögerten Kontakt. Wird ein Zielobjekt davor entfernt und wiederverwendet, verhindert der Vergleich seiner Einheiten-ID die Ausführung des veralteten Angriffs. Mit „ID“ ist hier die eindeutige Laufzeit-UID gemeint, nicht der Einheitentyp.

## Nachweise und Grenzen

**Historische Animation-v3-Abnahme:** Der [Integrationsbericht](ANIMATION_INTEGRATION_2026-09-12.md) verbindet Freigaben, Quell-/Bildhashes, regulären Reexport, **172/172 Jest-Tests, 47/47 Browserfälle**, TypeScript, Lint und den Stage-Build mit **74 Dateien / 26.623.369 Bytes**. Die natürliche Normal-Partie endete nach 19 Minuten 21,837 Sekunden mit einer regulären Niederlage, 316 Kills, fünf verdienten Zeitaltern und bestandenem Neustart. Sie ist von technisch eingerichteten HUDs und Tests getrennt dokumentiert. Die anschließende [lokale Übernahme von 139 Dateien](../art/blender/candidates/animation-v3/promotion.json) erhält ihre Vorgänger als Sicherung; der anschließende [Release auf Port 5191](../art/qa/releases/animation-v3/release-validation.json) ist mit 74 bytegenau verglichenen HTTP-Dateien und einem fehlerfreien Produktionsstart geprüft.

Der erhaltene kanonische [verification.json](../art/blender/verification.json)-Nachweis bestand nach der damaligen Übernahme mit **16 Frames, 85/85 Bildern, 85/85 Quellen, 20 Waffenmarkerreihen und 20 Gängen**. Der ältere [Öffnungsbericht blend-validation.json](../art/blender/blend-validation.json) und frühere Kontaktbögen dokumentieren jeweils ihren damaligen Quellenstand. Gleiches gilt für die folgenden historischen Figurenrevisionen; deren vier Gang-/vier Angriffsframes wurden durch v3 ersetzt. Die anschließend beschriebenen Umgebungsrevisionen bleiben erhaltene Herkunftsnachweise.

**Das AAA-Ziel ist offen.** Die [historische Gesamtsicht im wirklichen HUD](../art/blender/candidates/animation-v3/runtime-stage/art/qa/animation-integration-20260912/visual-review/README.md) belegte alle 40 Varianten und deutliche Überschneidungen großer Nahkämpfer und Reittiere. Die aktuelle Fortsetzung adressiert dies mit aus Blender gemessenen Körperprofilen und ergänzt eigenständige Treffer-/Sterbeposen. Sie ist im [Korrekturbericht](FIXES_2026-09-12.md) mit ihrem eigenen Abnahmestand dokumentiert; die frühere Partie nimmt diese Änderungen nicht nachträglich ab.

Weichere Poseübergänge, tiefere Gesichts-/Materialgestaltung, stärker belebte Umgebungen, künstlerisch abgenommenes Audio und unabhängige Spieltests bleiben weitere Qualitätsarbeit. Die aktuelle Leistungsmessung mit RTX 4070 Ti SUPER und gedrosselter CPU ersetzt keine Prüfung auf physischen Zielgeräten. Die [eigene neue Partie](../art/qa/fix-all-20260912/manual/manual-validation.json), [persönliche Sichtabnahme aller zehn Reaktions-HUDs](../art/qa/fix-all-20260912/root-visual-review.json) und [lokale Produktionsübernahme](../art/qa/fix-all-20260912/production/http-5191.json) sind separat dokumentiert; eine einzelne Partie und technisch arrangierte HUDs belegen keine allgemeine AAA-Qualität.

## Historische Figurenrevision v2: Titan und Scharfschütze

Die kanonischen Einheiten `super-heavy` und `sniper` wurden nach einer getrennten Staging-Prüfung ersetzt. Der Titan besitzt nun einen breiten Rumpf, geschichtete Schulter- und Beinplatten, sichtbare Knieaktuatoren, große flache Stiefel und einen konstruierten Stahlhammer mit getrennten Schlagflächen. Er führt einen beidhändigen Überkopfschwung mit Körpereinsatz aus. Der Scharfschütze besitzt eine gefaltete Feldkapuze, einen ausgearbeiteten Mantel, einen neu gebauten Präzisionsverschluss samt Zielfernrohr und eine abgesenkte, abgestützte Schussstellung. Schulterstütze, Griffhand, Stützhand und Auge sind an den tatsächlichen Waffenpositionen ausgerichtet.

Die Gelenkposen wurden über berechnete Zwei-Segment-Ketten authored: Arme greifen die Waffen, während beide Fußsohlen während aller vier Angriffsframes dieselben Weltkoordinaten behalten. Die gemessene Sohlenbewegung liegt unter 0,000001 Modell-Einheiten. Beim Scharfschützen liegt das Okular vor dem Auge; die Höhenabweichung zwischen Auge und Okularzentrum beträgt etwa 0,003 Modell-Einheiten.

Diese Szenen tragen `authored_character_revision = 2` sowie `runtime_weapon_mesh`. Der reguläre Exporter bewahrt ihre Geometrie und vollständigen Körperanimationen und ersetzt sie nicht durch die älteren allgemeinen Posen. Zwei wiederholte Szenenexporte pro Figur wurden auf isolierten Kopien durchgeführt: Meshnamen, Bone-Listen und sämtliche acht Posematrizen blieben identisch; es entstanden keine doppelten Ausrüstungsteile.

Die archivierten Vorgänger, Autorenquellen, 32 gerenderten Frames, vier Sprite-Sheets, vier Blender-Szenen und Prüfergebnisse stehen unter `art/blender/candidates/heavy-sniper-v1/`. Die kompakten Vergleichsbilder heißen `super-heavy-comparison.png` und `sniper-comparison.png`; `*-before-after.png` zeigt jeweils alle acht Frames. `verification.json` prüft die Pixelverträge, `source-validation.json` die echten Fußsohlen und wiederholten Exporte, `promotion.json` dokumentiert die atomische Veröffentlichung. Bei der Veröffentlichung wurden nur die zwei zugehörigen Waffenmarker ersetzt; die anderen 18 Einträge blieben unverändert.

```powershell
# Die zwei bereits verbesserten kanonischen Figuren erneut rendern.
./tools/blender/render.ps1 -Kind units -Unit super-heavy
./tools/blender/render.ps1 -Kind units -Unit sniper

# Die Autorenstudie reproduzierbar aus ihren archivierten Vorgängern aufbauen.
& ./downloads/blender-runtime/blender-4.5.13-windows-x64/blender.exe `
  -b --python-exit-code 1 --python tools/blender/build_character_candidates.py -- --samples 64
./.conda/python.exe tools/blender/review_character_candidates.py
& ./downloads/blender-runtime/blender-4.5.13-windows-x64/blender.exe `
  -b --python-exit-code 1 --python tools/blender/audit_character_candidates.py
```
## Zweite Umgebungsrevision: Renaissance

Der Renaissance-Entwurf ersetzt den hohen, glatten Zylinder und zehn wiederholte
Spitzdächer durch sechs eigenständig modellierte Baugruppen: eine niedrige
Sternwarte mit oktogonalem Fenstertambour und gerippter Kupferkuppel, eine offene
Loggia, einen zweigeschossigen Palazzo mit zentralem Giebel und Sonnenuhr, eine
Werkstatt sowie zwei kleinere Osthäuser mit unterschiedlichen Dächern. Fenster
sind echte Öffnungen in den Fassaden; ihre Rückwände liegen zurückgesetzt im
Gebäude. Die Loggia ist durch beide Arkadenreihen offen. Dachziegelreihen,
Kupferrippen, Gesimse, Ecksteine, Fensterrahmen und Balustraden bestehen aus
Geometrie. Terrassensockel verwenden Raycasts auf das bestehende Gelände.

Der Entwurf liegt unter `art/blender/candidates/renaissance-v2/`. Die ursprüngliche
Blender-Szene und das ursprüngliche Laufzeitbild sind dort als
`original-background-renaissance.blend` und `original-background-renaissance.png`
archiviert. `tools/blender/refine_renaissance.py` baut die neue Architektur allein
mit bpy aus dieser Quelle; es benötigt den verlorenen Erstgenerator nicht.
Kamera, Geländevertices, Polygonindizes, Materialzuweisungen und Geländetransform
bleiben nachweislich identisch. Die Bildbegrenzung der Sternwarte beginnt im
1280×720-Spielraum bei y=156,86, unterhalb des oberen HUD bei y=82; die Kampfspur
bei y=500 bleibt frei.

Der Kandidat wurde im echten Spiel-HUD verglichen:
`art/qa/renaissance-before-hud.jpg` und `renaissance-candidate-hud.jpg`.
`geometry-validation.json` belegt die tatsächlichen Fenster-/Arkadenöffnungen.
`publication-evidence.json` enthält Original-, Sicherungs- und Kandidatenhashes.
Der bisherige reguläre Exporter benötigt keine Änderung, um die neue Architektur
zu erhalten. Die unabhängige Prüfung mit `audit_renaissance_export.py` öffnet eine
isolierte, korrekt benannte Kopie und ruft dessen `export_static` auf. Sie bestätigte
unveränderte Geometrie, Kamera, Gelände und Szenenmetadaten bei 2680 Objekten.
Die zwei 1600×900-Ausgaben weichen nur an 236 von 1.440.000 Pixeln um maximal eine
RGB-Stufe ab; Alpha ist identisch. Das ist keine byteidentische Renderausgabe.

Nach erneuter regulärer Freigabeprüfung mit konkreten Sicherungs-, Export- und
Auftragsnachweisen wurden die zwei lokalen Renaissance-Spielassets atomar
übernommen. `promotion.json` dokumentiert die Übernahme und unveränderte Hashes
der anderen vier Hintergründe. Auch die neue kanonische Quelle wurde danach über
den regulären Exporter in einen isolierten Prüfpfad gerendert:
`canonical-export-validation/source-validation.json` bestätigt erneut die
unveränderte Architektur, Kamera, Geländegeometrie und Szenenmetadaten. Die
archivierten Vorgänger bleiben als reproduzierbare Ausgangsquelle erhalten.

Die vorbereitete Quelle trägt `authored_environment_revision = 2`,
`environment_id = renaissance`, `runtime_background = backgrounds/renaissance.png`,
`authoring_source = tools/blender/refine_renaissance.py` und den unveränderten
Layoutvertrag in `runtime_layout`. Der reguläre Exporter setzt den Zielpfad beim
Rendern ausdrücklich; die isolierte Prüfung kann deshalb keine öffentlichen
Dateien überschreiben.

```powershell
# Den geprüften Entwurf aus dem archivierten Original neu aufbauen und rendern.
& ./downloads/blender-runtime/blender-4.5.13-windows-x64/blender.exe `
  --disable-autoexec -b --python-exit-code 1 --python tools/blender/refine_renaissance.py -- `
  --source art/blender/candidates/renaissance-v2/original-background-renaissance.blend `
  --outdir art/blender/candidates/renaissance-v2 --render --samples 32

# Den normalen Exporter auf einer isolierten Kopie dieses Kandidaten prüfen.
& ./downloads/blender-runtime/blender-4.5.13-windows-x64/blender.exe `
  --disable-autoexec -b --python-exit-code 1 --python tools/blender/audit_renaissance_export.py -- `
  --source art/blender/candidates/renaissance-v2/candidate.blend --samples 32

# Nach erfolgter Übernahme dieselbe Prüfung aus der kanonischen Quelle ausführen.
# Auch dieser Nachweis schreibt nur in das isolierte Kandidatenverzeichnis.
& ./downloads/blender-runtime/blender-4.5.13-windows-x64/blender.exe `
  --disable-autoexec -b --python-exit-code 1 --python tools/blender/audit_renaissance_export.py -- `
  --source art/blender/background-renaissance.blend `
  --outdir art/blender/candidates/renaissance-v2/canonical-export-validation --samples 32
```

## Zweite Umgebungsrevision: Zukunft

Die Zukunftskulisse wurde nach Sichtprüfung im echten Spiel-HUD als terrassierte
Zitadelle übernommen. Ein vollständig sichtbares Ringtor mit zwölf separaten
Mantelsegmenten, Kompressionsverbindungen, Wartungskassetten, Diagonalträgern und
unterem Auflager ersetzt den oben abgeschnittenen Großring. Gestaffelte Wohntürme,
Kraftwerkstürme mit offenen mechanischen Kronen und verglaste Observatorien bilden
drei unterschiedliche Gebäudefamilien. Zurückgesetzte Hallenfenster, Radiatoren,
Versorgungsbrücken, massive Terrassengründungen und eine mittige Treppe verbinden
die Anlage räumlich. Die Architektur besteht aus bearbeitbarer Blender-Geometrie.

`tools/blender/refine_future.py` baut den Entwurf reproduzierbar aus der erhaltenen
Originalszene unter `art/blender/candidates/future-v2/baseline/` auf. Zwei Aufbauten
ergaben jeweils 326 neue Architekturteile; wiederholtes Ausführen erzeugt keine
Dubletten. Kamera, Terrain und alle 463 übrigen Umgebungsobjekte behalten ihre
Geometrie-/Transformhashes. Auch 14 vorhandene Umgebungsmaterialien und drei
Lichter bleiben nach erneutem Öffnen der Quelle unverändert. Das Ringtor beginnt
bei y=98,91 im 1280×720-Spielraum, unterhalb der HUD-Kante y=82. Die gesamte neue
Architektur endet spätestens bei y=407,40, oberhalb der Kampfbahn y=410–525.

`before-after.jpg` zeigt die Architekturänderung; die Prüfung im tatsächlichen HUD
liegt unter `art/qa/visual-future-current.jpg` und `visual-future-candidate.jpg`.
`source-check.json`, `reproduction-check.json` und `render-check.json` dokumentieren
die getrennte Kandidatenprüfung. `promotion.json` bestätigt die anschließende
Übernahme genau einer kanonischen Blender-Datei und ihres Laufzeit-PNGs nach
Original-/Backuphashprüfung. Die anderen vier Hintergrundpaare blieben dabei
unverändert. Jede Zieldatei wurde atomar ersetzt; die zwei Dateien bilden keine
Dateisystemtransaktion. Die ursprüngliche Quelle und das ursprüngliche Bild
bleiben archiviert.

Der normale `export_scenes.py` benötigt keine Änderung. Nach der Übernahme wurde
auch die veröffentlichte Quelle durch dessen regulären `export_static` in einen
isolierten Pfad gerendert. `canonical-export-validation/source-validation.json`
bestätigt unveränderte Architektur, Kamera, Gelände, Materialien und Lichter.
Der 1600×900-Reexport mit 64 Cycles-Samples unterscheidet sich vom veröffentlichten
PNG in 246 von 1.440.000 Pixeln um jeweils höchstens eine RGB-Stufe. Der
Kandidaten-Reexport davor unterschied sich in 237 Pixeln. Die Kampfbahngeometrie
ist identisch; geänderte Gebäudeschatten und separates Render-Sampling verursachen
im Kampfbildstreifen durchschnittliche RGB-Abweichungen von 0,96 / 0,99 / 0,81.

```powershell
# Architektur aus dem archivierten Original nur im Kandidatenverzeichnis aufbauen.
& ./downloads/blender-runtime/blender-4.5.13-windows-x64/blender.exe `
  --disable-autoexec -b --python-exit-code 1 --python tools/blender/refine_future.py -- --samples 64

# Regulären Export aus der veröffentlichten Quelle isoliert prüfen.
& ./downloads/blender-runtime/blender-4.5.13-windows-x64/blender.exe `
  --disable-autoexec -b --python-exit-code 1 --python tools/blender/audit_future.py -- --canonical
./.conda/python.exe tools/blender/review_future.py --canonical
```

Die bestehende Vegetation, das Gelände und die breite Lichtstimmung bleiben die
stilisierten Talquellen. Die Revision verbessert Konstruktion, Silhouette und
Komposition; sie ist kein Nachweis, dass das gesamte Spiel bereits AAA-Niveau hat.
## Zweite Umgebungsrevision: Moderne

Die Moderne wurde in Blender um drei unterschiedliche Industriebauten neu
entworfen: Ziegel-Maschinenhalle mit Sägezahndächern, gestaffelter Beton-Leitstand
mit tiefen Fensterrahmen und Verladehalle mit flachem Tonnendach. Echte Öffnungen,
Glas-/Stahlmaterialien, Rolltore und konstruktive Dachdetails ersetzen die alten
13 Quader und 91 aufgesetzten Fensterbänder. Nach dem ersten HUD-Vergleich wurden
die hohen Steinpodeste durch schlichte Betonstützwände ersetzt und alle drei
Gebäude über einen auf dem Gelände liegenden Betriebshof verbunden. Die rechte
Halle erhält eine durchgehende Laderampe. Kamera, Gelände und Kampfspur blieben
unverändert; der Betriebshof bleibt hinter der Kampflinie.

Nach dem zweiten echten Spiel-HUD-Vergleich wurden ausschließlich
`art/blender/background-modern.blend` und
`public/assets/reborn/backgrounds/modern.png` atomar übernommen. Exakte Vorgänger,
Vorherbilder, Quellen, Messwerte, Normalexport und Übernahmeprotokoll liegen unter
`art/blender/candidates/modern-v2/`. `promotion.json` bestätigt vorab identische
Original-/Sicherungshashes und unveränderte Dateien aller anderen vier
Hintergrundpaare. Der Reexport aus der endgültigen kanonischen Quelle hat denselben
Geometrie-Hash wie der abgenommene Kandidat; der Nachweis steht in
`canonical-export-validation/source-validation.json`.

`tools/blender/refine_modern.py` ist ein eigenständiges bpy-Autorenwerkzeug;
`audit_modern_export.py` ruft den bestehenden regulären Exporter ausschließlich
auf einer isolierten Kopie auf. Die Gestaltung, Materialwerte, Gelände-/Fenster-
Raycasts, Bildbegrenzungen und alle Wiederholungsbefehle dokumentiert
`docs/MODERN_ART_REVIEW.md`. Die ursprüngliche Blenderquelle ist im Kandidatenordner
archiviert, damit auch der Geometrieaufbau nach der Übernahme reproduzierbar bleibt.

```powershell
# Den fertigen Moderne-Hintergrund regulär aus der kanonischen Quelle exportieren.
./tools/blender/render.ps1 -Kind backgrounds -Epoch modern

# Kanonische Quelle lesen und den Export ausschließlich isoliert nachweisen.
& ./downloads/blender-runtime/blender-4.5.13-windows-x64/blender.exe `
  --disable-autoexec -b --python-exit-code 1 --python tools/blender/audit_modern_export.py -- `
  --source art/blender/background-modern.blend `
  --outdir art/blender/candidates/modern-v2/canonical-export-validation --samples 32
```


## Zweite Umgebungsrevision: Burg

Die Burgrevision unter `art/blender/candidates/castle-v2/` ersetzt die
gleichförmigen Kegeltürme durch eine kompakte Hangfestung: offene achteckige
Bastion, höherer rechteckiger Bergfried, runder Turm mit hölzernem Wehrgang,
innerer Fachwerksaal und tiefes, geometrisch offenes Bogentor. Sechs begehbare
Mauerabschnitte, zwei Steintreppen und eine abgestützte Holzbrücke verbinden die
Baukörper. Gemessene Wehrgangbreite: 0,72 Blender-Einheiten; Kamera und Gelände
bleiben unverändert. Die Architektur reicht im Spielbild von y=117,16 bis
y=407,67 und hält HUD sowie die ruhige Kampfzone y=410..525 frei.

Der vollständige HUD-Vergleich `art/qa/visual-castle-candidate.jpg` ist im
Hauptauftrag persönlich geprüft. Der reguläre Exporter erhielt sämtliche
Architektur, Kamera, Gelände und Metadaten; die isolierte 1600×900-Wiederholung
unterscheidet sich an 242 von 1.440.000 Pixeln um maximal eine RGB-Stufe.
`publication-evidence.json` enthält Quellen-/Sicherungshashes und Exportnachweis;
`docs/CASTLE_ART_REVIEW.md` dokumentiert Konstruktion und Wiederholungsbefehle.

Die erste automatische Ausführungsprüfung lehnte die Übernahme vor Prozessstart
ab. Nach unabhängigen zusätzlichen Hash-/Sicherungsnachweisen erlaubte eine
erneute reguläre Prüfung die eng begrenzte Ersetzung. Root integrierte genau
`art/blender/background-castle.blend` und
`public/assets/reborn/backgrounds/castle.png`; beide entsprechen bytegenau dem
geprüften Kandidaten. Die historischen Nachweise bleiben in
`integration-review.json`, das erfolgreiche Ergebnis steht in `promotion.json`.
Alle übrigen vier Hintergrundpaare und die archivierten Originale blieben
unverändert. Der nachfolgende isolierte Reexport aus der kanonischen Quelle
bestand sämtliche Geometrie-, Kamera-, Gelände-, Datei- und Metadatenprüfungen.
`canonical-export-validation/source-validation.json` enthält den gleichen
Geometrie-Hash wie der abgenommene Kandidat.

```powershell
# Burg über den normalen Exporter aus der integrierten Quelle rendern.
./tools/blender/render.ps1 -Kind backgrounds -Epoch castle

# Kanonische Quelle lesen und ausschließlich isoliert nachweisen.
& ./downloads/blender-runtime/blender-4.5.13-windows-x64/blender.exe `
  --disable-autoexec -b --python-exit-code 1 --python tools/blender/audit_castle_export.py -- `
  --source art/blender/background-castle.blend `
  --outdir art/blender/candidates/castle-v2/canonical-export-validation --samples 32
```

## Zweite Umgebungsrevision: Steinzeit

Die Steinzeitrevision wurde nach zwei persönlichen HUD-Prüfungen des Hauptagenten
als kleine Siedlung in das gemeinsame Tal integriert. Ein Dolmen mit drei
unterschiedlich erodierten Tragsteinen und unregelmäßig geformter Deckplatte
ersetzt die gleichförmigen hohen Steinpfeiler. Zwei Holz-/Lederunterkünfte besitzen
echten Durchhang zwischen den Dachrippen, gefaltete offene Eingangsseiten,
wenige plausible Nähte, eine kleine Flickstelle und Verschnürungen. Feuerstelle,
Arbeitsplatz, Trockenrahmen und Holzvorrat verbinden die Bauten zu einem genutzten
Ort. Niedrige Felsgruppen und 20 variierte Bäume lösen die Zackenreihe und
71 wiederholte Nadelbaumgruppen ab; die ursprünglichen vorderen Randbäume bleiben.

Kamera und kontinuierliches Talmesh sind exakt erhalten. Die gesamte neue
sichtbare Geometrie liegt im 1280×720-Spielraum zwischen y=104,45 und y=408,23,
oberhalb der Kampfzone y=410..525. 27 echte Kontaktmessungen über jeweils
neun Punkte pro Dolmenauflage ergeben Abstand 0; sechs unabhängige
Eingangsstrahlen bleiben frei. `tools/blender/refine_stone.py` baut die neue
Geometrie reproduzierbar aus der archivierten Originalszene; die Fokaliteration
und Nachweise stehen in `docs/STONE_ART_REVIEW.md`.

Root übernahm ausschließlich `art/blender/background-stone.blend` und
`public/assets/reborn/backgrounds/stone.png`. Beide entsprechen bytegenau
den persönlich betrachteten Kandidaten. `art/blender/candidates/stone-v2/promotion.json`
dokumentiert unabhängig bestätigte Vorher-/Nachher-/Kandidatenhashes und erhaltene
Originalbackups. `final-readiness.json` enthält den historischen Zustand vor
der Übernahme.

Der anschließende reguläre Export aus der tatsächlichen kanonischen Szene
schrieb ausschließlich in `canonical-export-validation/`. Alle acht
Geometrie-, Kamera-, Terrain-, Datei- und Metadatenprüfungen bestanden.
Der Geometrie-Hash stimmt mit dem abgenommenen Kandidaten überein.
Die 1600×900-Ausgabe weicht an 228 von 1.440.000 Pixeln um maximal eine RGB-Stufe
vom veröffentlichten Bild ab; Alpha ist identisch. Das ist keine byteidentische
Renderausgabe. Öffentliche Assets und Produktionsbuild wurden durch den
kanonischen Nachweis nicht verändert.

```powershell
# Integrierte Stone-Quelle regulär rendern.
./tools/blender/render.ps1 -Kind backgrounds -Epoch stone

# Dieselbe kanonische Quelle ausschließlich in einem isolierten Prüfpfad exportieren.
& ./downloads/blender-runtime/blender-4.5.13-windows-x64/blender.exe --disable-autoexec -b --python-exit-code 1 --python tools/blender/audit_stone_export.py -- --source art/blender/background-stone.blend --outdir art/blender/candidates/stone-v2/canonical-export-validation --samples 32
./.conda/python.exe tools/blender/record_stone_promotion.py
```

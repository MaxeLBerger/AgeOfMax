# Reiterfamilie: abgeschlossene Animation-v3-Kandidaten

Stand: 12. September 2026. Ritter, Kavallerie und Dinosaurierreiter liegen für Spieler und Gegner als sechs getrennte editierbare Blenderquellen, sechs 16-Frame-Sheets und sechs Bewegungsvideos vor. Die kanonischen Modelle und öffentlichen Spielassets wurden nicht ersetzt. Die gemeinsame Laufzeitintegration und die Root-Abnahme bleiben getrennte Schritte.

## Ausarbeitung in Blender

Die Pferde besitzen vier einzeln gelöste Beine aus Ober-/Unterschenkel, Knie und horizontal aufgesetztem Huf; diagonale Paare wechseln sich beim Gehen ab. Beim Dinosaurier wurden die beiden bisherigen vorderen Bein-Assemblies bewusst auf 48 Prozent verkleinert und als hochgezogene Vorderarme angeordnet. Zwei tragende Hinterbeine stehen um 0,30 Blender-Einheiten weiter unter dem Körper. Alle Original-Meshdaten und verwendeten Materialien sind erhalten.

Sattel, Becken und Stiefel folgen dem Körper; Oberkörper, Hände und Waffe besitzen eigene gespeicherte Aktionen. Der Ritter trägt den Schild an der gebundenen Gegenhand. Die Lanzen wurden entlang der tatsächlichen Zylinderachse um 1,50 Einheiten im Reiterrig verlängert, der Dinosaurierstab um 1,90. Nur der Schaft wurde längs gestreckt; Spitze, Fassung und Bindungen wurden starr versetzt und behalten ihre Form. Die geänderten Objekttransformationen sind in jedem `model-check.json` vollständig protokolliert. Originale Mesh-Topologie, lokale Vertices, Materialien, Kamera, Licht und ursprüngliche Bone-Restlagen sind unabhängig gegen die gesicherten Baselines geprüft.

Die Angriffe führen sichtbar über den eigenen Tierkopf hinaus. In Kontaktpose 12 liegen die physischen Waffenmarker im 256-Pixel-Sprite beim Ritter 47,24, bei der Kavallerie 48,26 und beim Dinosaurierreiter 18,97 Pixel vor der äußersten projizierten Kopfgeometrie. Der Root hat die neue Waffenreichweite und die bewusst geänderte Dino-Anatomie in der Vorschau vor dem Vollrender geprüft.

## Vertrag und Nachweise

- Acht Laufphasen bei nominal 520 ms, acht Angriffsphasen bei 320 ms; Kontaktframe 12 nach 160 ms. Die Gangdaten verlangen eine spätere Laufzeitphase aus tatsächlich zurückgelegter Strecke.
- Jede Aktion enthält mindestens 257 gespeicherte Zeitpunkte plus exakte Stützphasen. Die wieder geöffneten Quellen wurden mit 513 Zuständen je Clip geprüft. Gestützter Fußdrift bleibt unter 0,00000062 Blender-Einheiten, Griffabweichung unter 0,000874 und Markerabweichung zwischen den exportierten Phasen unter 0,000706. Die längere Dino-Waffe erforderte dichtere Keys; Prüftoleranzen wurden nicht gelockert.
- Beide Pferde haben vier tragende Füße; der Dino hat zwei tragende Füße und zwei erhöhte Vorderarme. Alle tragenden Füße stehen bei Laufphase 0 und 4 gleichzeitig auf. Die Dino-Vorderarme bleiben mindestens 0,8817 Einheiten über dem Szenenursprung.
- 96 reguläre Frames und zwölf separate Schleifen-/Recovery-Abschlüsse wurden mit 48 Samples gerendert. Pro Sheet sind acht unterschiedliche Lauf- und acht unterschiedliche Angriffsphasen vorhanden. Kein Alpha-Bildrand wird abgeschnitten. Die Abschlussbilder besitzen identische Alpha-Pixel zur Ruhepose; der größte Farbunterschied beträgt 1/255.
- Jeder Frame trägt im `frame-manifest.json` den Blenderquellen-Hash und seinen eigenen PNG-Hash. `render-check.json` verbindet die sechs Quellen mit den sechs 4096 × 256 Sheets.
- Der reguläre Exporter prüft beide Teams, alle 16 Marker und die gespeicherten Gangdaten. Alle Marker stimmen exakt mit den Kandidaten überein. Falsche Framezahl, fehlende/veraltete Gangdaten und manipulierte Speerspitzen-Topologie werden zurückgewiesen. Dieser unabhängige Exportaudit hat nicht erneut gerendert.
- Sechs WebM-Vergleiche enthalten je drei Gang- und Angriffszyklen, exakt 2,52 s bei 200 Bildern/s. Ein eigener Chrome hat alle sechs Videos tatsächlich decodiert und mindestens einen Schleifendurchlauf beobachtet; keine Seitenfehler. Die visuelle Beurteilung erfolgte anhand von Pose-/Kontaktbögen und echten HUD-Standbildern, nicht durch die Behauptung einer kontinuierlich selbst angesehenen Videoaufnahme.

## Dateien zur Prüfung

[Pose-Vorschau](pose-preview.jpg), [interaktive Videoseite](review.html), [Quellaudit](source-audit.json), [Erhaltungsprüfung](preservation-check.json), [Renderprüfung](render-check.json), [Browserwiedergabe](playback-check.json), [regulärer Exportaudit](../exporter-audits/mounted-family/validation.json) und [vollständiges Liefermanifest](delivery-check.json).

Die technischen HUD-Aufnahmen zeigen jeweils beide Fraktionen in Kontaktframe 12, mit Maßstab 0,51 und Fußanker `(0.5, 0.92)`: [Steinzeit](hud-stone-animations.jpg), [Mittelalter](hud-castle-animations.jpg), [Renaissance](hud-renaissance-animations.jpg). Die zugehörigen `hud-<epoch>.json` enthalten Textur, Frame, Position, Maßstab und Sheet-Hashes. Die Szenen wurden absichtlich eingerichtet und pausiert. Sie belegen Darstellung und Lesbarkeit, keine erspielten Epochen oder gewonnenen Partien. Der freigegebene QA-Server auf Port 5194 wurde dafür genutzt, nicht neu gestartet oder beendet.

## Reproduktion

Aus dem Repository-Stamm mit der vorhandenen Blender-Runtime:

```powershell
$blender = './downloads/blender-runtime/blender-4.5.13-windows-x64/blender.exe'
& $blender --background --factory-startup --python-exit-code 1 --python tools/blender/build_mounted_animation_study.py -- --unit all --faction both
& $blender --background --factory-startup --python-exit-code 1 --python tools/blender/audit_mounted_animation_study.py -- --faction both
& $blender --background --factory-startup --python-exit-code 1 --python tools/blender/check_mounted_preservation.py
& $blender --background --factory-startup --python-exit-code 1 --python tools/blender/render_mounted_animation_study.py -- --unit both --faction both --closures --samples 48
./.conda/python.exe tools/blender/review_mounted_animation_study.py
node tools/blender/check_mounted_playback.cjs
& $blender --background --factory-startup --python-exit-code 1 --python tools/blender/check_animation_family_export.py -- --family mounted-family
node tools/blender/capture_mounted_hud.mjs stone
node tools/blender/capture_mounted_hud.mjs castle
node tools/blender/capture_mounted_hud.mjs renaissance
./.conda/python.exe tools/blender/summarize_mounted_family.py
```

Acht diskrete Laufbilder behalten eine sichtbare zeitliche Abstufung. Der dichte Bodenkontakt-Audit der Blenderquellen verspricht keine kontinuierliche Skelettanimation im Browser. Auch sechs fertig geprüfte Reiterquellen sind noch kein Nachweis des gesamten AAA-Ziels.

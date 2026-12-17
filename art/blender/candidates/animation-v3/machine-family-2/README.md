# Balliste und Mech: abgeschlossene isolierte Animationskandidaten

Stand: 12. September 2026. Vier editierbare Blenderquellen und vier fertige
4096×256-RGBA-Sheets liegen vor. Der Hauptagent entscheidet über die visuelle
Abnahme; die Produktionsquellen, Public-Sheets und Spielverträge sind weiterhin
unverändert. Dies ist keine gespielte Partie und keine allgemeine AAA-Freigabe.

## Was tatsächlich erzeugt und geprüft wurde

| Typ | Fraktionen | Modell | Bewegung |
|---|---|---|---|
| `ballista` | Spieler/Gegner | 16 erhaltene Meshes, verbundene Bogen-/Sehnenmechanik, realer Bolzenanker | Gemessene 22,5° Raddrehung; 3,5511541572 Spielpixel in 131,524228045 ms bei 27 px/s und Skalierung 0,51. |
| `mech` | Spieler/Gegner | 44 erhaltene Meshes, Kniegelenke, horizontale Sohlen, getrennte Waffenbewegung | 17,68 Spielpixel in 520 ms bei 34 px/s und Skalierung 0,57; Standanteil 0,6 und gemeinsame Standposen 0/4. |

Beide Typen besitzen acht echte Gang-/Rollbilder und acht Angriffsframes. Angriff
8–15 dauert 320 ms; Kontakt/Freigabe auf Frame 12 nach 160 ms. Der Ballistenbolzen
und seine Spitze sind ab Frame 12 verborgen und kehren erst am unexportierten
Recovery-Abschluss zurück. Sein physischer Waffenanker bleibt aus der tatsächlichen
Geometrie ableitbar. Der Mech federt seine Waffen unabhängig vom abgestellten
Fahrwerk zurück.

Die 72 realen Cycles-Bilder (64 Spriteframes plus acht separate
Loop-/Recovery-Bilder) wurden am 9. September mit 48 Samples fertig gerendert.
Bei der Fortsetzung am 12. September wurden sämtliche Quellen- und Bildhashes
neu geprüft und daraus die bisher fehlenden Sheets gepackt. Es gab keinen
unnötigen Neurender und keine Übernahme alter Bilder unter neuen Quellhashes.

`render-provenance.json` enthält für jeden Frame die echte Blenderquelle mit
SHA-256, die PNG-Prüfsumme, Clip/Sampleindex, 48 Samples und Kamera. Alle 64
RGBA-Felder der vier Sheets stimmen **pixelgenau** mit ihren zugehörigen
Render-PNGs überein. Alle Frames sind 256×256 und ungeclippt; Gang und Angriff
haben jeweils acht unterschiedliche Bilder. Die vier ursprünglichen
`frame-manifest.json` bleiben als Einzelbildnachweise erhalten.

## Erhaltung und unabhängige Prüfungen

- `source-preservation.json`: Archiv und Kandidat separat in Blender geöffnet.
  Meshgeometrie, Materialien und Bindungen aller 16 beziehungsweise 44 Meshes,
  Kurventopologie, Kamera und Bildgrößen sind identisch. Beabsichtigt geändert
  sind Objekt-Actions, Rad-/Gelenk-/Waffenposen, physische Mündungsbindung und
  die von der Bolzennocke gesteuerten Bogen-/Sehnenpunkte.
- `source-audit.json`: 257 Zwischenzeiten pro Clip und Quelle. Sehnenenden und
  Bolzennocke bleiben verbunden; Bogen- und Sehnenlängen bleiben konstant.
  Mech-Knie, Beinlängen, Kolbenanschlüsse, horizontale Füße, Standphase und
  Angriffsunterstützung wurden geometrisch geprüft. Produktionshashes blieben
  unverändert.
- `../exporter-audits/machine-family-2/validation.json`: regulärer Exporter auf
  isolierten Quellenkopien, beide Fraktionen. Alle 16 Marker je Typ stimmen
  exakt mit den Kandidatendaten überein (maximaler Fehler 0,0 Pixel). Gespeicherte
  Gangdaten stimmen überein. Falsches 8-Frame-Layout, fehlende Gangmetadaten,
  falsche Geschwindigkeit und geänderte Mündungstopologie werden abgewiesen.
  Der Audit rendert keine Bilder und verändert keine Originaldateien.
- `playback-check.json`: reale Browserdarstellung aller vier Kandidaten,
  sämtliche acht Gangphasen, mehrere Schleifen, pixelstabile Pause, gezielter
  Kontaktframe 12 und gemessene 4×-Geschwindigkeit bestanden; Browserfehler: 0.
- `video-check.json` und `video-playback-check.json`: vier echte Videos mit je
  504 Frames bei 200 fps, 640×336 und 2,52 s. Alle vier wurden im Browser
  decodiert, abgespielt und mindestens einmal sichtbar präsentiert und
  geschleift. Kontakt wurde auf Videozeit 1,72 s angesteuert.

## Grenzen der Messergebnisse

Der unabhängige geometrische Mech-Audit rundet einmal eine Marker-Y-Koordinate
auf 169,447 statt 169,446. Die ungerundete Abweichung zwischen tatsächlicher
Geometrie und gespeichertem Marker beträgt höchstens 0,00003052 Pixel. Die
vereinbarte Prüfung gerundeter Daten toleriert daher 0,001001 Pixel; der
reguläre Exporter selbst liefert alle gespeicherten Werte exakt.

Die Ballistenräder schließen geometrisch nach einer symmetrischen 22,5°-Periode.
Prozedurale Materialdetails einzelner Radsegmente unterscheiden sich minimal:
maximal 0,824 RGB-Stufen im mittleren absoluten Unterschied auf sichtbaren
Pixeln; Alpha/Silhouette sind identisch. Mech-Loop und Angriffs-Recovery zeigen
nur minimale Render-Rundungsunterschiede. Die Video-Zeitbasis wird alle 5 ms
abgetastet: Die nicht ganzzahlige Ballistenperiode besitzt somit weniger als
5 ms Videoquantisierung. Die interaktive Ansicht nutzt die gemessene Zeit
unmittelbar. Diskrete Spritebilder bleiben diskrete Posen.

## Sichtprüfung und Übergabe

`review.html` zeigt beide Stände bei tatsächlicher Spielskalierung mit
Wegstrecke, Pause, Tempo, Einzelbildern und Waffenankern. `video-review.html`
zeigt die vier Vorher-/Nachher-Videos auf derselben Uhr: 1560 ms Bewegung,
danach 960 ms Angriff. Die Videoansicht vergrößert beide Seiten gleichermaßen;
sie verwendet den Quellmaßstab ×0,875, nicht die Spielskalierung.

`hud-castle-animations.jpg` und `hud-future-animations.jpg` wurden am aktuellen
Spielstand über den vom Hauptagenten betriebenen Port 5194 aufgenommen. Beide
Teams und Portraits wurden in echten Battle-Skalierungen angesehen. Die
technisch eingerichteten Szenen enthalten absichtlich gesetzte Epochen,
Einheiten und Ressourcen; sie belegen Lesbarkeit, keine erspielte Partie.
`hud-castle.json` und `hud-future.json` melden keine Browserfehler. Andere
Einheiten behalten in diesen Screenshots ihre bisherigen Produktionsbilder.

Die Familienbetreuung hat Kontaktansicht und beide HUD-Bilder persönlich
angesehen. Der Hauptagent prüft sie vor seiner Freigabe erneut.
`accepted-families.json` wurde hier nicht geändert. Die vollständige Migration
aller 40 Sheets, Gangmetadaten und Laufzeitverträge bleibt ein eigener Schritt.

## Reproduzieren

Aus dem Repository-Verzeichnis:

```powershell
& ./downloads/blender-runtime/blender-4.5.13-windows-x64/blender.exe -b --python-exit-code 1 --python tools/blender/audit_machine_family_two.py
& ./downloads/blender-runtime/blender-4.5.13-windows-x64/blender.exe -b --python-exit-code 1 --python tools/blender/preserve_machine_family_two.py
# Nur bei geänderten Quellen bzw. bewusstem Neurender:
& ./downloads/blender-runtime/blender-4.5.13-windows-x64/blender.exe -b --python-exit-code 1 --python tools/blender/render_machine_family_two.py -- --samples 48 --closures
./.conda/python.exe tools/blender/review_machine_family_two.py
node tools/blender/check_machine_family_two_playback.cjs
./.conda/python.exe tools/blender/video_machine_family_two.py
node tools/blender/check_machine_family_two_video.cjs
./.conda/python.exe tools/blender/summarize_machine_family_two.py
& ./downloads/blender-runtime/blender-4.5.13-windows-x64/blender.exe -b --python-exit-code 1 --python tools/blender/check_animation_family_export.py -- --family machine-family-2
```

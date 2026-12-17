# Eigenständige Treffer- und Todesclips

Diese Kandidaten ergänzen die vorhandenen acht Lauf- und acht Angriffsframes. Alle Posen werden aus separaten, gespeicherten Blender-Dateien gerendert. Die kanonischen 40 Einheitenquellen und die 16 bestehenden Lauf-/Angriffsframes bleiben erhalten. Die 40 neuen `.blend`-Reaktionsquellen sind separate Ergänzungen außerhalb der bestehenden 85 kanonischen Blender-Assets; Baselinekopien und Sicherungsversionen sind keine zusätzlichen Produktmodelle.

## Vertrag

- 20 Einheitentypen × Spieler/Gegner: 40 transparente RGBA-PNGs, jeweils 3072 × 256 Pixel.
- Treffer: Frames 0–3, jeweils 40 ms; gesamte Darstellung 160 ms.
- Tod: Frames 4–11, jeweils 80 ms; gesamte Darstellung 640 ms.
- Unveränderte Renderkameras, 256 × 256 Pixel je Einzelbild, 48 Cycles-Samples auf GPU.
- Anker `[0.5, 0.92]`; bestehende Skalierung `.43` / `.51` / `.57`.
- Exporte: `exports/reactions/{id}.png`, `exports/reactions-enemy/{id}.png`.
- Vollständige Laufzeitmetadaten entstehen erst nach bestandenem Quell- und Pixelaudit in `exports/reaction-metadata.json`.

Die Trefferreaktion ist rein visuell: Die Integration muss die Angriffs-/Kontaktpräsentation priorisieren. Tote Figuren haben eine separate Sprite-Lebensdauer und dürfen nach Pool-Wiederverwendung nicht auf eine neue Einheit zugreifen. Diese Integration und ihre Gameplaytests liegen beim Hauptagenten.

## Tatsächliche Bewegungen

Humanoide schützen den Oberkörper und knicken mit gelösten Knie-, Arm- und Kopfgelenken ein. Lange Waffen erhalten eigene Hand-/Griffrotationen, damit sie neben dem Körper liegen. Die primäre Hand bleibt mit ihrer Waffe verbunden; die Stützhand darf beim Tod loslassen.

Pferde und Dinosaurier erhalten gelöste tragende Beinketten und eine separate Reiterbewegung. Beim Dinosaurier bleiben die ursprünglichen vier Gruppen aus jeweils drei Zehen zusammen; die kleineren Vorderglieder sind keine zusätzlichen Standbeine.

Der Mech senkt Kopf und Armgruppen unabhängig, faltet die Beine und fährt die Schienpanzer ein. Seine Kolben folgen den tatsächlichen oberen und unteren Gelenkanschlüssen. Panzer, Kanone und Ballista senken ihre Baugruppen bei stehenbleibenden Rädern/Ketten. Es werden keine fertigen PNGs gekippt.

## Reproduzierbare Werkzeuge

Alle Werkzeuge schreiben ausschließlich in diesen Kandidatenordner:

- `inspect_sources.py`: lesender Bestandsbericht der erhaltenen Rigs.
- `build_reactions.py`: separate Baselinekopien und neue Blender-Actions, dichte gelöste Zwischenposen.
- `audit_reactions.py`: tatsächliche gespeicherte Posen; Quellhashes, Mesh-/Material-/Skinbindungen, Kameras, erhaltene Originalactions, Gelenkänderungen, Boden und Hit-Körpergrenzen.
- `render_reactions.py`: tatsächliche Frame-PNGs aus den gespeicherten neuen Quellen; 48 Samples werden geprüft.
- `review_reactions.py`: pixelidentische verlustfreie Zusammenfügung; Alpha-Ränder, 4+8 unterschiedliche Frames, Hashbindung an den bestandenen Quellaudit.
- `review_motion.mjs`: isolierte Wiedergabe echter Sheets bei den vereinbarten Zeiten; Browserfehler und besuchte Frames werden aufgezeichnet. Dies ist keine erspielte Partie.

## Vollständige Serie: Produktion und Prüfung abgeschlossen

Die komplette Serie umfasst 40 echte Sheets aus 480 einzeln gerenderten Frames. [Quellaudit](source-audit.json), [Pixelprüfung](pixel-review.json) und [Gesamte Exportprovenienz](export-validation.json) sind bestanden. Alle 40 kanonischen Quellen sind gegenüber ihren Baselinekopien hashgleich geblieben. Jeder neue Quellen-, Einzelbild-, Sheet- und Metadatenhash ist im Gesamtnachweis gebunden.

| Bestand | Dateien | Bytes |
| --- | ---: | ---: |
| Zusatzsheets PNG | 40 | 10.384.030 |
| Laufzeitmetadaten JSON | 1 | 10.947 |
| Neue gespeicherte Blenderquellen | 40 | 38.345.363 |
| Unveränderte Baseline-Blenderkopien | 40 | 28.004.826 |
| Tatsächlich gerenderte Einzelbilder | 480 | 19.795.249 |

Die Renderläufe A/B/C produzieren zusammen 20 + 14 + 6 Quellen. `last-render.json` bezeichnet lediglich den letzten Batch; der vollständige 40-Quellen-Nachweis ist `export-validation.json`.

[Steinzeit](review/overview-stone.jpg), [Burgzeitalter](review/overview-castle.jpg), [Renaissance](review/overview-renaissance.jpg), [Moderne](review/overview-modern.jpg) und [Zukunft](review/overview-future.jpg) zeigen alle 20 Typen in beiden Fraktionen. Je Variante liegen außerdem eine zwölfteilige Bildfolge und eine animierte PNG im Ordner `review`; deren letzter Todesframe wird für die Betrachtung länger gehalten.

Die fünf Serienübersichten wurden vom Art-Agenten persönlich angesehen. Der [Sichtprüfungsbericht](visual-review.json) beschreibt den genauen Umfang und die Grenzen. Die vier frühen Prototypen Clubman, Knight, Mech und Tank wurden zusätzlich vom Hauptagenten visuell akzeptiert. Der Hauptagent hat inzwischen ebenfalls alle fünf Serienübersichten persönlich geprüft, alle 40 Quellen-/PNG-Hashes unabhängig abgeglichen und die Serie für die Integration freigegeben: [Serienfreigabe](../../../qa/fix-all-20260912/reaction-integration.json). Die 40 Sheets sind durch ihn nach public kopiert. Boot lädt ihre Metadaten und Texturen; der produktive `UnitReactions`-Controller ist mit `damageUnit`, Angriffspriorität, separaten Leichensprites, Pause, begrenzter Leichenanzahl und Aufräumen verbunden. Die sechs Fälle aus `e2e/unit-reactions.spec.ts` sind im [aktuellen Root-Browserbericht](../../../qa/fix-all-20260912/browser-results.json) bestanden. Das ist eine Prüfung des Reaktionsumfangs und kein pauschales Urteil über sämtliche Spieltests.

Die korrigierten Archer-, Duelist-, Titan- und Plasma-Clips wurden im Browser mit echten Sheets und den vereinbarten 40/80 ms abgespielt. [Bewegungsprotokoll](review/final-series-motion-validation.json) und [Video](review/final-series-motion.webm) belegen alle zwölf besuchten Frames über drei Zyklen ohne Browserfehler. Diese isolierte Wiedergabe ist keine erspielte Partie.

## Reaktionen im tatsächlichen BattleScene-HUD

Zusätzlich wurden alle fünf Epochen und beide Fraktionen im echten BattleScene-/UIScene-HUD geprüft: [gebundener HUD-Nachweis](../../../qa/fix-all-20260912/reaction-hud/validation.json). Der Scratch-Helfer nutzt echte `damageUnit`-Treffer und -Tode; er setzt keine Texturen oder Frames direkt. Alle vier Hitframes und acht Todesframes wurden für jede der 40 Varianten tatsächlich beobachtet. Origin `(0.5, 0.92)`, vorhandene Skalierung, Gegner-Spiegelung, Fußanker und separate Leichensprites bestehen die Prüfung. 233 gebundene Eingabedateien blieben unverändert; Laufzeitfehler: keine.

| Epoche | Trefferansicht | Todesansicht |
| --- | --- | --- |
| Steinzeit | [HIT](../../../qa/fix-all-20260912/reaction-hud/stone-hit.jpg) | [TOD](../../../qa/fix-all-20260912/reaction-hud/stone-death.jpg) |
| Mittelalter | [HIT](../../../qa/fix-all-20260912/reaction-hud/castle-hit.jpg) | [TOD](../../../qa/fix-all-20260912/reaction-hud/castle-death.jpg) |
| Renaissance | [HIT](../../../qa/fix-all-20260912/reaction-hud/renaissance-hit.jpg) | [TOD](../../../qa/fix-all-20260912/reaction-hud/renaissance-death.jpg) |
| Moderne | [HIT](../../../qa/fix-all-20260912/reaction-hud/modern-hit.jpg) | [TOD](../../../qa/fix-all-20260912/reaction-hud/modern-death.jpg) |
| Zukunft | [HIT](../../../qa/fix-all-20260912/reaction-hud/future-hit.jpg) | [TOD](../../../qa/fix-all-20260912/reaction-hud/future-death.jpg) |

Die zehn JPGs wurden vom Art-Agenten persönlich angesehen. Sie zeigen ausdrücklich eine technische Aufstellung: Gold/XP, Zeitalter und Positionen sind gesetzt, Physik und fremde Angriffe gehalten. Der echte Renderloop wurde für die Standbilder angehalten; der Simulationszeitwert wurde nicht überschrieben. Diese Aufstellung ist weder eine erspielte Partie noch ein Balancebeleg. Die Root-Sichtabnahme der Galerie erfolgt separat.

Gesamtänderungen und der abschließende Root-Abnahmestand werden im [Gesamtbericht FIXES_2026-09-12](../../../../docs/FIXES_2026-09-12.md) zusammengeführt.

## Physische und visuelle Grenzen

Der Hit-Audit verwendet exakt die unveränderten Körpermesh-Auswahlen und Profilbreiten aus `../../../qa/melee-body-fix-20260912/body-projection.json`. Alle vier Hitframes müssen innerhalb der vorhandenen empfohlenen Front-/Rückseitenbreiten liegen; numerische Toleranz 0,001 Weltpixel. Die Baseline-SHA muss zur gemessenen Quelle passen. Tote Figuren werden nicht an die lebende Kollisionshülle gebunden.

Der geometrische Bodenaudit erlaubt höchstens 0,01 Blender-Einheiten unter Z=0; das tatsächlich gemessene Minimum der vollständigen Serie beträgt −0,000157. Das Pixelgate verlangt sichtbare Inhalte mit mindestens zwei Pixeln Rand bei Alpha > 12. Beide Prüfungen ersetzen keine persönliche Sichtprüfung der Gelenke, Waffenführung und Lesbarkeit.

Dies ist ein eigener, kompakter Reaktionsumfang. Er belegt keine AAA-Qualität. Die hier dokumentierte funktionierende Reaktionsintegration und die technische HUD-Aufstellung ersetzen keine vollständige Spiel- und Balanceabnahme.

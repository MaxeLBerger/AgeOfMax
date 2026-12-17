# Korrigierte Körperabstände — 12. September 2026

Der bestehende Nahkampf-Abstandsfehler ist im Root-Code korrigiert. Die frühere Acht-Frame-Fassung und die promovierte Sechzehn-Frame-Fassung verwendeten beide 28×44 Weltpixel für jeden Kollisionskörper und 34–44 Pixel Ankerreichweite für große Nahkämpfer. Der Fehler wurde nicht durch die Framezahl eingeführt.

`src/game/unitBody.ts` enthält konservative, asymmetrische Körperprofile aus den ausgewerteten Blender-Meshvertices aller 40 Quellen und aller 16 Posen. Waffen, Arme, Schilde, Umhänge, Fahnen und Federschmuck zählen nicht zum harten Körper. Körper, Kopf, Beine, feste Ausrüstung und Dinosaurierschwanz zählen dazu. Jeder maximale Körperwert erhält einen Pixel Rand und wird aufgerundet. Beide Fraktionen ergeben identische Profile. Messverfahren, Mesh-Auswahl, Quellenprüfsummen und Einzelposen: [body-projection.json](body-projection.json), lesbar in [body-profiles.md](body-profiles.md).

Die Runtime verwendet dieselben Profile für gespiegelte Collider, geordnete Abstände eigener Reihen, Spawnprüfung gegen eigene und gegnerische Körper, die gegnerische Annäherungsgrenze, die Nahkampf-Zielwahl und den verzögerten Treffer. Eigene Reihen benötigen Nachfolgerfront + Führerheck + 4 Pixel. Gegnerische Körper benötigen die beiden zueinander gerichteten Ausdehnungen + 2 Pixel. Angriffsreichweite berücksichtigt beide Körper und den bisherigen Waffenreichweitenunterschied; ein kleiner Angreifer kann deshalb auch einen großen Gegner treffen. Phaser trennt die Bodenfiguren ausschließlich horizontal. Fernkampfreichweiten und manuelle Projektiltreffer bleiben unverändert.

Keine Änderungen an Trefferpunkten, Schaden, Preisen, Angriffstakt, Einkommen oder Wellen. Größere Körper verändern dennoch Frontdichte und Kontaktzeit; Balance-Regressionsläufe und die persönliche Endpartie folgen nach der übrigen Root-Integration.

## Tatsächlich ausgeführte Prüfungen

- 58 gezielte Jest-Tests in drei Suites bestanden: gemischte Größen, beidseitiger Kontakt auch über äußere Reihen, 160-ms-Treffer, Abbruch außerhalb der Reichweite, Annäherung bei 1×/4×, Spawnblockade und Freigabe nach Tod, Formationen sowie Pause- und Turmzugangshooks.
- Root-TypeScript und gezieltes ESLint bestanden. Ein zusätzlicher QA-TypeScript-Lauf traf einen zwischenzeitlichen Fehler im parallel entstehenden `UnitReactions.ts`; Root hat diesen Guard nach eigener Meldung korrigiert. Dieser Lauf ist im Bericht als Exit 2 erhalten, seine erneute Gesamtprüfung folgt nach der Root-Integration.
- 24 unterschiedliche Paarungen bei 1× und dieselben 24 bei 4× bestanden mit echter Chrome-/Phaser-Simulation. Alle acht Nahkampftypen, große gegen kleine Gegner sowie Tank, Mech, Ballista und Kanone sind abgedeckt. Alle 48 Paarungen verursachten beidseitigen Schaden, blieben gegenseitig erreichbar und zeigten beim Nahkampftreffer Frame 12. Kleinster Collider-Spalt: 2,4 Pixel bei 1×, 0 Pixel bei 4×. Kein gemessenes Eindringen.
- Zwei dichte Formationen mit je 24 gemischten Einheiten bestanden. Kleinster Körperabstand eigener Reihen: 3,448 Pixel bei 1× und 2,407 Pixel bei 4×. Gegner: mindestens 5,333 beziehungsweise 2 Pixel. Vertikale Reihenabweichung: 0 Pixel.
- Alle 16 bisherigen Animations-E2E bestanden einschließlich Laufphase, Kontakt, Pause, Wiederverwendung, Ladefehler und Neustart. Nur die absichtliche Ausgangsaufstellung des Keulenkontakttests wurde an die gemessenen Körper angepasst; Zeit-, Frame- und Schadensanforderungen wurden nicht abgeschwächt.

Die 48 Kontaktfälle setzen ausdrücklich nichttödliche Test-Trefferpunkte, damit selbst Titan gegen Keulenkrieger beide Angriffe zeigen kann. Das ist keine erspielte Partie und kein Balancebeleg. Die vier zusätzlichen repräsentativen Aufnahmen verwenden die normalen Trefferpunkte, Schäden und Geschwindigkeiten; lediglich Epoche, Gold und Startaufstellung wurden gesetzt. Danach laufen Annäherung und Angriffe unverändert. Alle vier normalen Kontaktbilder wurden persönlich angesehen: Körper und Reittiere bleiben getrennt. Waffen und Arme dürfen in den freien Zwischenraum schwingen.

| Einheit | Alter gemessener Ankerabstand | Neuer normaler Kontakt | Vollständiges Spielbild |
|---|---:|---:|---|
| Dinosaurierreiter | 32,2 px | 91,733 px | [PNG](dino-rider-ordinary-contact.png) · [JPEG](dino-rider-ordinary-contact.jpg) |
| Ritter | 35,0 px | 82,667 px | [PNG](knight-ordinary-contact.png) · [JPEG](knight-ordinary-contact.jpg) |
| Kavallerie | 37,4 px | 83,867 px | [PNG](cavalry-ordinary-contact.png) · [JPEG](cavalry-ordinary-contact.jpg) |
| Titan | 43,1 px | 69,800 px | [PNG](super-heavy-ordinary-contact.png) · [JPEG](super-heavy-ordinary-contact.jpg) |

Die JPEGs sind lediglich Vorschauen der unveränderten Original-PNGs. Epochenbanner in einzelnen Bildern gehören zum echten Spiel. Die früheren `*-contact.png` verwenden den ausdrücklich technischen Kontaktversuchsaufbau; für repräsentative Spielbilder die `*-ordinary-contact.*` verwenden.

[validation.json](validation.json) protokolliert die tatsächlichen Befehle, Exitcodes, Prüfumfänge und SHA-256 der Belege. [contacts-1x.json](contacts-1x.json), [contacts-4x.json](contacts-4x.json), [formation-1x.json](formation-1x.json), [formation-4x.json](formation-4x.json) und [ordinary-contact.json](ordinary-contact.json) enthalten die Rohmessungen. Die abschließende Integration weiterer Trefferreaktionen, Audio- und Ladeänderungen durch Root liegt außerhalb dieses Teilpasses und wird gesondert geprüft. Dieser Bericht erklärt das Spiel nicht für AAA-fertig.

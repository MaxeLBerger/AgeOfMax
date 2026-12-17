# Eigenständige Nahkampf-Animationen

Fünf Typen und beide Teams: Keulenkrieger, Speerwächter, Schwertkämpfer, Duellant und Titan. Alle zehn Quellen behalten ihre eigentlichen Blender-Meshes, Materialzuweisungen und Kameras. Fehlende Hand-/Fußsteuerungen wurden ergänzt; der Titan verwendet sein eigenes v2-Rig mit 16 Knochen und erhaltenen Zweihandbindungen.

Jedes 4096×256-Sheet enthält acht echte Gang- und acht Angriffsposen. Die unterschiedlichen Waffen führen einen schweren Schlag, axialen Stoß, kontrollierten Hieb, kurzen Gegenstoß beziehungsweise gewichteten Zweihand-Hammerbogen aus. Angriffsdauer bleibt320ms, Kontaktbild12 nach160ms. Die Gänge verwenden520ms bei der bestehenden Nominalgeschwindigkeit,60% Standphase und die nachgewiesenen Standbilder0/4. Die sieben Gangfelder sind direkt in jeder .blend und in gait-metadata.partial.json gespeichert.

source-audit.json prüft257 Zeiten pro Clip, einschließlich Fußkontakt, Griff, Quellenmarker sowie geschlossene Gang-/Angriffsübergänge. Beim Titan ist der Handschuhkontakt zusätzlich durch tatsächliche Segment-/Dreiecksschnitte nachgewiesen; der frühere unzureichende Eckpunktbefund bleibt separat erhalten. source-preservation.json dokumentiert die unveränderten verwendeten Materialien samt Knotenverbindungen; vier alte unreferenzierte Titan-Materialblöcke bleiben im Originalarchiv.

render-check.json bestätigt16 unterschiedliche Exportbilder je Typ/Team, vollständige Alpha-Ränder und die genauen Quellhashes. Ein separater Browser hat alle zehn Videos erfolgreich dekodiert. Der Hauptauftrag hat die frühen Waffen-/Kontaktposen und die vollständigen Steinzeit-/Zukunfts-HUDs persönlich angesehen. Der unabhängige reguläre Exporter prüft beide Teams erneut: alle16 Marker sind exakt identisch zu den Kandidatenwerten, sämtliche Gangdaten stimmen.

Die Familie ist als Teil des vollständigen40-Sheet-Satzes freigegeben. Public, kanonische .blend-Dateien und die laufende Produktion sind noch nicht auf16Frames umgestellt. Acht Gangbilder bleiben diskrete Samples; allgemeine Stillstand-/Angriffstransitionen werden erst im vollständig integrierten Spiel bewertet.

# Age of Max im Portal NoGames32 einbetten

Stand 2026-12-17. Das Spiel läuft aus seiner eigenen Herkunft, das Portal bindet es per iframe ein.

## Adressen und Basis-Pfad

| Ziel | Befehl | Ergebnis |
| --- | --- | --- |
| GitHub Pages unter `/AgeOfMax/` (Standard) | `npm run build` | Assets unter `/AgeOfMax/assets/...` |
| Eigene Adresse an der Wurzel, z. B. `ageofmax.nogames32.com` | `VITE_BASE=/ npm run build` (PowerShell: `$env:VITE_BASE='/'; npm run build`) | Assets unter `/assets/...` |

`vite.config.ts` liest `VITE_BASE`. Ohne die Variable bleibt es bei `/AgeOfMax/` im Produktionsbuild und `/` im Dev-Server. Im Quellcode steht kein fester Pfad.

## iframe

```html
<iframe src="https://maximilianhaak.de/AgeOfMax/" allow="fullscreen; autoplay" style="width:100%;aspect-ratio:16/9;border:0"></iframe>
```

- GitHub Pages sendet keine `X-Frame-Options` und keine CSP: Einbetten funktioniert ohne Änderung.
- Wo sich Header setzen lassen (Cloudflare Pages, eigene Adresse): `Content-Security-Policy: frame-ancestors https://nogames32.com https://www.nogames32.com http://localhost:5320`.
- Das Spiel hat 1280x720 und skaliert per Phaser `FIT` in jeden Rahmen. Ab einer Rahmenhöhe von 540 px oder weniger (Querformat, Breite bis 1100 px) schaltet es in den kompakten Touch-Modus mit einer Bedienleiste am unteren Rand. Das Portal sollte den Rahmen auf dem Desktop höher als 540 px halten.
- Der Spielstand (Einstellungen) liegt in `localStorage` der Spiel-Herkunft, getrennt vom Portal.
- Das Spiel hat keinen eigenen Vollbild-Knopf; `allow="fullscreen"` erlaubt dem Portal, den iframe selbst in den Vollbildmodus zu setzen.

## Kachelbild

`docs/portal/age-of-max-tile.webp`, 1280x800 (16:10), Schlachtszene der Steinzeit, 84 KB.

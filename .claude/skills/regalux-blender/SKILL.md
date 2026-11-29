---
name: regalux-blender
description: Regale aus dem Regalux-Regalsystem "Heavy" (Bauhaus, Holz) in Blender modellieren und ändern - Felder, Bodenbreiten, Lattenhöhen, zusätzliche Böden, Eckböden ums Eck. Verwenden bei "bau ein Regal aus diesen Teilen", "mach die Böden breiter", "füge Böden hinzu", "ums Eck", "Seitenteile höher", wenn neue Regalux-Teile per Bauhaus-Link dazukommen oder die Blend-Datei neu erzeugt oder geöffnet werden soll.
---

# Regalux-Heavy-Regale in Blender

Das Modell entsteht vollständig aus `regal_heavy.py` im Projektordner. Nie die `.blend` von Hand ändern: Jeder Lauf baut die Szene neu auf und überschreibt `regal_heavy.blend` und `regal_heavy.png`.

## Ablauf bei jeder Änderung

1. Maße und Aufbau in `regal_heavy.py` ändern (Konstanten oben, Aufrufe in `main()`).
2. Neu erzeugen und rendern (ca. 12 s, Cycles auf CPU):
   ```
   cd /home/smile/Projects/c-cretariat && blender --background --python regal_heavy.py 2>&1 | grep -E "Error|Traceback|Saved|line |STUECK|  .*von"
   ```
3. `regal_heavy.png` mit Read ansehen und prüfen, ob die Änderung so aussieht wie gewollt. Bei Geometrie, die im Schrägbild verdeckt ist (Ecken, Gehrungen), zusätzlich eine orthografische Draufsicht in den Scratchpad rendern.
4. Dem Nutzer sagen, dass ein offenes Blender-Fenster den alten Stand zeigt und mit `File > Revert` neu lädt.

Blender mit Oberfläche öffnen (löst sich von der Shell):
```
cd /home/smile/Projects/c-cretariat && (setsid nohup blender regal_heavy.blend >/dev/null 2>&1 &)
```

## Produktdaten beschaffen

- Die Produktseiten `bauhaus.info`, `.at`, `.ch`, `.lu` antworten auf jeden automatischen Abruf mit 403. Nicht erneut versuchen.
- Maße kommen aus den Snippets einer Websuche nach Artikelnummer (z. B. "Regalux Heavy Regalboden 10960092") oder vom Nutzer.
- Produktbilder vom Bild-CDN lassen sich laden, wenn der Nutzer die Bild-URL liefert (`https://media.cdn.bauhaus/m/<id>/prod_large_square.webp?...`): mit `curl -A "Mozilla/5.0"` in einen eigenen leeren Scratchpad-Ordner, mit PIL nach PNG wandeln (`python3 -I`), dann mit Read ansehen.
- Was weder belegt noch vom Nutzer genannt ist, im Skript unter `ANNAHMEN` führen und in der Antwort als geschätzt kennzeichnen. Bei unklarer Bauform lieber einmal nachfragen als raten: Die ersten beiden Entwürfe (quadratische Pfosten, Böden mit umlaufendem Rahmen) waren falsch.

## Bauregeln des Systems

Vom Nutzer bestätigt oder aus Produktfotos:

- **Seitenteil** = einzelne flache Latte 18 x 90 mm, vorgebohrt, 2 Stück je Paket. Höhen 1100 mm und 1740 mm (es gibt auch 2130 mm). Kein Leiterrahmen, kein Pfosten.
- **Regalboden** 800 x 462 mm: fünf Längslatten auf zwei Querhölzern (18 mm hoch, 90 mm breit), die bündig an den kurzen Enden unter den Latten sitzen. Kein umlaufender Rahmen, keine Blenden.
- **Montage:** Die Latten stehen flach vor der Vorder- und Hinterkante (den langen Seiten) der Böden, deckungsgleich mit den Stirnenden der Querhölzer, und sind dort verschraubt. Außentiefe = 462 + 2 x 18 mm.
- **Felder nebeneinander:** Am Stoß sitzt vorn und hinten nur eine Latte mittig; sie überdeckt von jedem Querholz 45 mm und wird von beiden Böden geteilt.
- **Eckboden** 462 x 825 mm: Trapez mit 45°-Gehrung, lange Kante außen, Querholz am geraden Ende, schmale Leiste unter der Gehrung. Zwei Eckböden bilden die Ecke; die Außenspitze ist quer zur Gehrung gekappt.
- **Latten an der Ecke:** zwei um 45° gedrehte Latten an den Enden der Gehrung (Innen- und Außenecke), verschraubt in die Stirnenden der Gehrungsleisten. An der Innenecke stehen die Leisten dafür über.

Geschätzt (nachmessen lassen, wenn es darauf ankommt): Lattenbreite 85 mm und -stärke 18 mm der Böden, Bodenhöhen, Gehrungsleiste 35 mm, Kappung und Überstand an der Ecke, Schraubenpositionen. Der 1200-mm-Boden ist eine Nutzervorgabe, kein geprüftes Katalogmaß.

## Aufbau des Skripts

- Einheiten in Metern, Konstante `MM = 0.001`. Ursprung eines Regals: linke vordere Bodenecke, x = Breite, y = Tiefe (Rückwand bei y = D), z = Höhe.
- `board(...)`: Quader mit Faserrichtung entlang der lokalen X-Achse; `along="Y"`/`"Z"` dreht ihn. Das Holzmaterial hängt an Objektkoordinaten, deshalb Bretter drehen statt Maße vertauschen.
- `build_regal(name, n_bays, x0, w, mat, parent, post_h, extra_tops)`: gerade Regale mit beliebig vielen Feldern gleicher Breite. `post_h` setzt Lattenhöhen je Latte (`"L"`, `"M1"`, …, `"R"`), `extra_tops` zusätzliche Boden-Oberkanten je Feldindex.
- `build_corner_shelf(...)` und `prism(...)`: Eckboden aus Grundriss-Polygonen in (u, v): u ab dem geraden Ende, v ab der kurzen Kante. `mirror=True` erzeugt die spiegelbildliche Form für den zweiten Schenkel.
- `build_straight_shelf(...)`: gerader Boden in beliebiger Richtung (für Felder, die nicht entlang x laufen).
- `build_corner_regal(name, x0, mat, parent)`: Eckregal mit Ecke links hinten, Schenkel A entlang der Rückwand nach rechts, Schenkel B nach vorn. Die Aufteilung steht oben im Skript: `CORNER_TOPS` (Ebenen der Eckböden), `LEG_A_BAYS` und `LEG_B_BAYS` (je Feld die Boden-Oberkanten und die Lattenhöhe am Feldende), Höhenraster `LV`.
- `STOCK` hält den vorhandenen Bestand des Nutzers (Stand 2026-11-29: 10 Latten 1740, 6 Latten 1100, 10 Böden 1200 mm, je 3 linke und rechte Eckböden, keine 800er Böden). Jeder Lauf gibt eine Stückliste aus und bricht ab, wenn mehr verbaut wird als vorhanden. Nach jeder Änderung die Stückliste in der Antwort nennen.
- Jedes Regal ist eine eigene Collection mit Unter-Collections je Boden, für Seitenteile und für Schrauben.

Bei Änderungen an der Zahl der Felder oder Böden die Schrauben mitziehen: Eine geteilte Mittellatte bekommt je Boden nur eine Schraube pro Seite, und nur dort, wo auf dieser Seite ein Boden anschließt.

## Git

Remote ist `https://github.com/cmile/c-cretariat` und öffentlich. Nur committen und pushen, wenn der Nutzer es verlangt. `*.blend1` ist ignoriert. Force-Push wird von der Berechtigungsprüfung abgelehnt; dem Nutzer stattdessen den Befehl zum Selbstausführen geben.

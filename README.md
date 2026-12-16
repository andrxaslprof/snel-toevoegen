# Snel toevoegen

Een kleine webpagina om het nummer dat nu in Spotify speelt met één tik aan je playlists toe te voegen (of eruit te halen). Werkt op gsm (zet op je beginscherm) en op de computer (sneltoetsen 1–9, `/`, `R`).

Draait volledig in je browser: inloggen gaat via Spotify (PKCE), je Client ID en login blijven alleen op je eigen toestel.

## Apple Opdrachten (zonder dat de pagina open staat)

1. Op de pagina: **Sleutel voor Apple Opdrachten** → log in → `snel-toevoegen.json` wordt gedownload. Zet dat bestand in **iCloud Drive › Shortcuts**. (Bevat een Spotify-sleutel: niet delen.)
2. Download `Snel toevoegen.shortcut` uit deze repo en onderteken het op de Mac:
   `shortcuts sign --mode anyone --input "Snel toevoegen.shortcut" --output "Snel toevoegen (ondertekend).shortcut"`
3. Dubbelklik het ondertekende bestand om het te importeren. Het synchroniseert via iCloud naar je iPhone.
4. Zonder invoer vraagt de opdracht welke playlist; met een playlistnaam als invoer voegt ze meteen toe.

De opdracht wordt gemaakt door `tools/make_shortcut.py`.

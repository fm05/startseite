# Startseite – fm05.link

Homelab-Dashboard (ersetzt Glance). Wird vom Dockge-Stack `websites` (CT 101) jede Minute geholt und als fm05.link ausgeliefert.
Ändern: `index.html` bearbeiten und pushen.

- Dienste, Websites, Lesezeichen, Design, Wetter-Ort usw.: im Tab **Einstellungen**. Gespeichert über `/_api/settings` beim Helfer (`.helfer/helfer.py`, Datei `/data/settings.json`), dadurch auf allen Geräten gleich. Standardwerte: `STANDARD` oben im `<script>`.
- Helfer: kleiner Python-Server (nur Standardbibliothek) im Stack `websites`, nginx leitet `/_api/` dorthin. Startet nach einem Update von `helfer.py` von selbst neu. Test: `python3 .helfer/test_helfer.py` (legt selbst einen leeren Ordner an)
- Dienste: immer lokale Adresse (unterwegs Tailscale). Websites: Klick passend zur Adresse dieser Seite, beim Drüberfahren „Lokal“/„Cloudflare“ wählbar.
- Status: Uptime Kuma, Status-Seite `homelab`. Das nginx reicht sie unter `/_status/homelab` und `/_status/heartbeat/homelab` durch (nur lesen). Neuer Monitor in Kuma → auf der Status-Seite hinzufügen und hier bei `kuma:` den Namen eintragen.
- Websites-Status: `/_check/<ordner>` vom selben nginx
- Wetter: Open-Meteo (ohne Schlüssel)
- Tabs: Übersicht (von jedem Bereich das Wichtigste), Homelab, Zuhause, Gesundheit, Medien, Server, Einstellungen. Gemerkt und verlinkbar (`#zuhause`). Ab 1100 px Breite als Leiste links.
- Übersicht: 3 Spalten (Uhr, Kalender, Wetter | Dienste, Websites, YouTube | Twitch, Zuhause, Gesundheit, Server, Lesezeichen), Klick auf eine Überschrift öffnet den Bereich. Bereiche als Tabs oben.
- Bildschirme (Einstellungen → Bildschirme): je Monitor eine eigene Übersicht, `?bildschirm=2` usw. (ohne Parameter Bildschirm 1). Pro Widget Spalte 1–4 oder aus, wahlweise ohne Tab-Leiste. „Auf allen Monitoren öffnen“ legt die Fenster in Chrome/Edge auf die Monitore (Fensterverwaltungs-Erlaubnis, nur über https), sonst als Tabs. Gespeichert als `bildschirme` in den Settings.
- Designs (Einstellungen → Stil): Glance-Stil (Standard), Klar, Terminal, Nacht, Ruhig, Brutal, Glas, jedes hell und dunkel (Knopf oben rechts neben Einstellungen, `modus`). Variablen in `themes.css`, gemeinsam mit der Desktop-Seite (`data-theme` + `data-mode`). Liste der Designs und Umrechnung alter Namen (hell, dunkel, ruhig-dunkel): `designs.js`, ebenfalls gemeinsam. Darüber legt der Stil-Editor (Einstellungen → Stil) eigene Farben, Schrift, Größe, Ecken und Abstände (`stil` in den Settings, als Inline-Variablen auf `<html>`); eigene Stile speichert er als `presets`.
- Zuhause: Home Assistant über nginx `/_ha/states` (nur GET). Token `HA_TOKEN` in der Dockge-.env des Stacks `websites`, er bleibt auf dem Server.
- Server: Proxmox über nginx `/_pve/…` (nur GET, nur `cluster/resources` und `rrddata`). Token `PVE_TOKEN=root@pam!dashboard=…` (Rolle PVEAuditor, nur lesen) in derselben .env. Neue VMs/CTs erscheinen von selbst.
- Gesundheit: Garmin Connect über Home Assistant (`sensor.garmin_connect_*`). Heute-Werte aus `/_ha/states`, Verlauf aus der HA-Langzeit-Statistik über den Helfer (`/_api/ha/stats`, braucht `HA_TOKEN` im Service `helfer`). Hinweise sind einfache Faustregeln im Script (`hinweise()`).
- Medien: YouTube (RSS, ohne Shorts), und Twitch (live?) holt der Helfer (`/_api/medien/…`, mit Cache). Kanäle im Tab Einstellungen.
- Desktop-Hintergrund: `desktop/index.html`, für Wallpaper Engine per „Von URL öffnen“ `http://192.168.178.154:8080/desktop/` (lokal, ohne Login). Uhr, Datum, Kalenderwoche und Wetter (Open-Meteo, alle 30 Min.). Design, Vorhersage-Tage, Sonnenzeiten und Sekunden unter Einstellungen → Desktop (`desktop` in den Settings). Ohne Netz bleibt nur die Uhr. Zahnrad oben rechts: Mini-Einstellungen (Design, hell/dunkel, Vorhersage, Sonne, Sekunden), daneben ein Hell/Dunkel-Knopf, beides speichert sofort (in Wallpaper Engine muss Mausinteraktion an sein).

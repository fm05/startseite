# Startseite – fm05.link

Homelab-Dashboard (ersetzt Glance). Wird vom Dockge-Stack `websites` (CT 101) jede Minute geholt und als fm05.link ausgeliefert.
Ändern: `index.html` bearbeiten und pushen.

- Dienste, Websites, Lesezeichen: Listen ganz oben im `<script>` in `index.html`
- Schalter Lokal/Cloudflare: wird im Browser gemerkt. Ohne Wahl: über fm05.link → Cloudflare, sonst (IP/Tailscale) → Lokal. Admin-Dienste (Proxmox, Dockge, HA, Immich) gibt es seit 12.12. nur noch lokal/Tailscale.
- Status: Uptime Kuma, Status-Seite `homelab`. Das nginx reicht sie unter `/_status/homelab` und `/_status/heartbeat/homelab` durch (nur lesen). Neuer Monitor in Kuma → auf der Status-Seite hinzufügen und hier bei `kuma:` den Namen eintragen.
- Websites-Status: `/_check/<ordner>` vom selben nginx
- Wetter: Open-Meteo (ohne Schlüssel)

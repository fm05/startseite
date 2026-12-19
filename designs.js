// Designs (Variablen in themes.css), jedes gibt es hell und dunkel. Gemeinsam für index.html und desktop/.
const DESIGNS = {glance:"Glance-Stil (Monospace, Gold)", apple:"Klar (Systemschrift)", terminal:"Terminal (Monospace, ASCII-Akzente)", nacht:"Nacht (Sternenhimmel / Papier)", ruhig:"Ruhig (warm, Serifen)", brutal:"Brutal (dicke Rahmen, Orange)", glas:"Glas (Farbverlauf, durchscheinend)", navy:"Navy (tiefblau, leuchtend)", leitstand:"Leitstand (Schaltwarte, Meldeleuchten)"};
// Alte Namen (vor hell/dunkel) umrechnen. Ohne gespeicherten Modus: so, wie das Design früher aussah.
const ALT = {hell:["nacht","hell"], dunkel:["nacht","dunkel"], "ruhig-dunkel":["ruhig","dunkel"]};
const NATUR_HELL = ["ruhig", "brutal", "apple"];
function umrechnen(name, modus){
  if (!modus) modus = NATUR_HELL.includes(name) ? "hell" : "dunkel";
  return ALT[name] || [name, modus];
}
const designOptionen = (kurz = false) => Object.entries(DESIGNS).map(([k, t]) => `<option value="${k}">${kurz ? t.split(" (")[0] : t}</option>`).join("");
console.assert(umrechnen("ruhig-dunkel")[0] === "ruhig" && umrechnen("hell")[1] === "hell" && umrechnen("ruhig")[1] === "hell" && umrechnen("glas", "hell")[1] === "hell", "umrechnen");
// Hintergrund-Muster (themes.css, html[data-bg]), unabhängig vom Design
const HINTERGRUENDE = {"":"Schlicht", verlauf:"Verlauf (bewegt)", aurora:"Aurora (bewegt)", nebel:"Nebel (bewegt)", blobs:"Glas-Blobs (bewegt)",
  tageszeit:"Tageszeit (Farbe nach Uhrzeit)", wetter:"Wetter (nach echtem Wetter)", matrix:"Matrix-Regen", gluehwuermchen:"Glühwürmchen",
  punkte:"Punkte", raster:"Raster", bauplan:"Bauplan", hexagon:"Hexagon", hoehenlinien:"Höhenlinien", koernung:"Körnung", sterne:"Sterne", wellen:"Wellen"};
const hintergrundOptionen = () => Object.entries(HINTERGRUENDE).map(([k, t]) => `<option value="${k}">${t}</option>`).join("");
// Auswahl mit kleinen Vorschaubildern, nach Art gruppiert (Startseite + Desktop). el = <details>, pfad = Weg zu bg-vorschau.html,
// wahl(k) bei Klick. Die Vorschauen (iframes mit dem echten Hintergrund im aktuellen Design) laden erst beim Aufklappen.
const BG_GRUPPEN = [["Ruhig", ["", "verlauf", "aurora", "nebel", "blobs", "tageszeit", "wetter"]],
  ["Muster", ["punkte", "raster", "bauplan", "hexagon", "hoehenlinien", "wellen", "koernung"]], ["Lebendig", ["sterne", "gluehwuermchen", "matrix"]]];
console.assert(BG_GRUPPEN.flatMap(g => g[1]).sort().join() === Object.keys(HINTERGRUENDE).sort().join(), "BG_GRUPPEN");
function hintergrundWahl(el, pfad, wahl){
  const kurz = k => HINTERGRUENDE[k].split(" (")[0];
  el.classList.add("bg-wahl");
  el.innerHTML = "<summary></summary>" + BG_GRUPPEN.map(([g, ks]) => `<b>${g}</b><div class="bg-kacheln">${ks.map(k =>
    `<button type="button" data-k="${k}" title="${HINTERGRUENDE[k]}"><i><iframe tabindex="-1" aria-hidden="true"></iframe></i><span>${kurz(k)}</span></button>`).join("")}</div>`).join("");
  el.wert = k => {
    el.querySelector("summary").textContent = kurz(k in HINTERGRUENDE ? k : "");
    for (const b of el.querySelectorAll("[data-k]")) b.setAttribute("aria-pressed", b.dataset.k === (k || ""));
  };
  el.vorschau = () => {
    const h = document.documentElement;
    for (const f of el.querySelectorAll("iframe")) {
      const u = el.open ? `${pfad}?bg=${f.closest("[data-k]").dataset.k}&theme=${h.dataset.theme}&mode=${h.dataset.mode}` : "about:blank";
      if (f.getAttribute("src") !== u) f.setAttribute("src", u);
    }
  };
  el.ontoggle = el.vorschau;
  el.onclick = e => { const b = e.target.closest("[data-k]"); if (b) { el.wert(b.dataset.k); wahl(b.dataset.k); } };
}
const setzeHintergrund = bg => {
  const h = document.documentElement;
  if (HINTERGRUENDE[bg] && bg) h.dataset.bg = bg; else delete h.dataset.bg;
  tageszeit(); leinwand();
};
// Wetter-Code (WMO) → Art für den Hintergrund „Wetter“. Die Seiten rufen das nach dem Laden des Wetters auf.
const wetterArt = c => c <= 1 ? "sonne" : c <= 48 ? "wolken" : (c >= 71 && c <= 77) || c === 85 || c === 86 ? "schnee" : "regen";
const setzeWetter = c => { document.documentElement.dataset.wetter = wetterArt(c); leinwand(); };
console.assert(wetterArt(0) === "sonne" && wetterArt(3) === "wolken" && wetterArt(61) === "regen" && wetterArt(73) === "schnee" && wetterArt(95) === "regen", "wetterArt");

// Tageszeit: Farbe des Verlaufs nach Stunde (morgens warm, mittags hell, abends tiefblau)
const TAGESFARBEN = [[0, "#1B2A6B"], [5, "#3B2A6B"], [7, "#E8875A"], [10, "#F2C46B"], [14, "#7FB8FF"], [18, "#E06A5A"], [20, "#5B3A8A"], [22, "#1B2A6B"], [24, "#1B2A6B"]];
function tageszeit(){
  const h = new Date().getHours() + new Date().getMinutes() / 60;
  const i = TAGESFARBEN.findIndex(([s]) => s > h), [s0, c0] = TAGESFARBEN[i - 1], [s1, c1] = TAGESFARBEN[i];
  const t = Math.round((h - s0) / (s1 - s0) * 100);
  document.documentElement.style.setProperty("--tageszeit", `color-mix(in srgb,${c1} ${t}%,${c0})`);
}
setInterval(tageszeit, 300000);

// Bewegte Hintergründe auf einer Leinwand: Matrix-Regen, Glühwürmchen, Regen und Schnee (bei „Wetter“). Nur lokal, ~30 Bilder/s.
let lw, lwArt, lwTeile = [], lwZeit = 0;
function leinwand(){
  const h = document.documentElement, bg = h.dataset.bg;
  const art = bg === "matrix" || bg === "gluehwuermchen" ? bg : bg === "wetter" && ["regen", "schnee"].includes(h.dataset.wetter) ? h.dataset.wetter : "";
  if (art === lwArt) return;
  lwArt = art; lwTeile = [];
  if (!art) { lw?.remove(); lw = null; return; }
  if (!lw) {
    lw = document.createElement("canvas");
    lw.style.cssText = "position:fixed;inset:0;width:100%;height:100%;z-index:-1;pointer-events:none";
    (document.body ? Promise.resolve() : new Promise(r => addEventListener("DOMContentLoaded", r))).then(() => { document.body.prepend(lw); requestAnimationFrame(malen); });
  }
}
function malen(zeit){
  if (!lw) return;
  requestAnimationFrame(malen);
  const ruhig = matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (zeit - lwZeit < 33 || document.hidden || (ruhig && lwTeile.gemalt)) return;
  lwZeit = zeit;
  if (lw.width !== innerWidth || lw.height !== innerHeight) [lw.width, lw.height] = [innerWidth, innerHeight];
  const w = lw.width, hoehe = lw.height, g = lw.getContext("2d"), cs = getComputedStyle(document.documentElement);
  const farbe = n => cs.getPropertyValue(n).trim(), hell = document.documentElement.dataset.mode === "hell";
  g.clearRect(0, 0, w, hoehe);
  const T = lwTeile, zufall = (a, b) => a + Math.random() * (b - a);
  if (lwArt === "matrix") {
    const f = 16, spalten = Math.ceil(w / f);
    while (T.length < spalten) T.push(zufall(-hoehe / f, 0));
    g.font = `${f}px ui-monospace,monospace`; g.fillStyle = farbe("--accent"); g.globalAlpha = hell ? .14 : .22;
    for (let i = 0; i < spalten; i++) {
      for (let k = 0; k < 10; k++) { g.globalAlpha = (hell ? .14 : .22) * (1 - k / 10); g.fillText(String.fromCharCode(0x30A0 + (i * 7 + k * 13 + (T[i] | 0)) % 96), i * f, (T[i] - k) * f); }
      T[i] += .35; if ((T[i] - 10) * f > hoehe && Math.random() < .02) T[i] = 0;
    }
  } else if (lwArt === "gluehwuermchen") {
    while (T.length < 28) T.push({x: zufall(0, w), y: zufall(0, hoehe), a: zufall(0, 6.3), v: zufall(.2, .6), p: zufall(0, 6.3)});
    g.fillStyle = farbe("--accent");
    for (const t of T) {
      t.a += zufall(-.15, .15); t.p += .04; t.x = (t.x + Math.cos(t.a) * t.v + w) % w; t.y = (t.y + Math.sin(t.a) * t.v + hoehe) % hoehe;
      g.globalAlpha = (hell ? .35 : .6) * (.5 + .5 * Math.sin(t.p)); g.shadowColor = g.fillStyle; g.shadowBlur = 12;
      g.beginPath(); g.arc(t.x, t.y, 2.2, 0, 7); g.fill();
    }
  } else {
    const schnee = lwArt === "schnee", n = schnee ? 140 : 220;
    while (T.length < n) T.push({x: zufall(0, w), y: zufall(-hoehe, hoehe), v: schnee ? zufall(.5, 1.5) : zufall(9, 15), r: zufall(1, 2.6), p: zufall(0, 6.3)});
    g.strokeStyle = g.fillStyle = farbe(hell ? "--dim" : "--star"); g.globalAlpha = schnee ? .5 : .22; g.lineWidth = 1;
    g.beginPath();
    for (const t of T) {
      if (schnee) { t.p += .02; t.x += Math.sin(t.p) * .4; g.moveTo(t.x + t.r, t.y); g.arc(t.x, t.y, t.r, 0, 7); }
      else { g.moveTo(t.x, t.y); g.lineTo(t.x - 1.5, t.y + 14); }
      t.y += t.v; if (t.y > hoehe) { t.y = -20; t.x = zufall(0, w); }
    }
    schnee ? g.fill() : g.stroke();
  }
  T.gemalt = true;
}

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
const HINTERGRUENDE = {"":"Schlicht", verlauf:"Verlauf (bewegt)", aurora:"Aurora (bewegt)", nebel:"Nebel (bewegt)",
  tageszeit:"Tageszeit (Farbe nach Uhrzeit)", wetter:"Wetter (nach echtem Wetter)", matrix:"Matrix-Regen", gluehwuermchen:"Glühwürmchen",
  punkte:"Punkte", raster:"Raster", bauplan:"Bauplan", hexagon:"Hexagon", hoehenlinien:"Höhenlinien", koernung:"Körnung", sterne:"Sterne", wellen:"Wellen"};
// Auswahl mit kleinen Vorschaubildern, nach Art gruppiert (Startseite + Desktop). el = <details>, pfad = Weg zu bg-vorschau.html,
// wahl(k) bei Klick. Die Vorschauen (iframes mit dem echten Hintergrund im aktuellen Design) laden erst beim Aufklappen.
const BG_GRUPPEN = [["Ruhig", ["", "verlauf", "aurora", "nebel", "tageszeit", "wetter"]],
  ["Muster", ["punkte", "raster", "bauplan", "hexagon", "hoehenlinien", "wellen", "koernung"]], ["Lebendig", ["sterne", "gluehwuermchen", "matrix"]]];
console.assert(BG_GRUPPEN.flatMap(g => g[1]).sort().join() === Object.keys(HINTERGRUENDE).sort().join(), "BG_GRUPPEN");
// Einstellungen je Hintergrund: welche Regler er hat. Gespeichert als bgOpt[bg] = {groesse, dichte, tempo, staerke, farbe, zeichen}.
const BG_REGLER = {groesse: ["Größe", .4, 2.5], dichte: ["Dichte", .25, 3], tempo: ["Tempo", .2, 3], staerke: ["Stärke", .3, 3]};
const BG_OPT = {verlauf: "tempo staerke farbe", aurora: "tempo staerke farbe", nebel: "tempo staerke farbe", tageszeit: "staerke",
  wetter: "dichte tempo staerke", punkte: "groesse staerke farbe", raster: "groesse staerke farbe", bauplan: "groesse staerke farbe",
  hexagon: "groesse staerke farbe", hoehenlinien: "groesse dichte staerke farbe", wellen: "groesse staerke farbe", koernung: "groesse staerke",
  sterne: "dichte tempo staerke farbe", gluehwuermchen: "groesse dichte tempo staerke farbe", matrix: "zeichen groesse dichte tempo staerke farbe"};
const BG_FARBEN = ["#D9C38C", "#E8C9A0", "#FFB347", "#FF4A1C", "#E86A8A", "#B69CFF", "#5B8CFF", "#4CC9C0", "#7BD88F", "#ECE6D6"];
console.assert(Object.keys(BG_OPT).every(k => k in HINTERGRUENDE), "BG_OPT");
function hintergrundWahl(el, pfad, wahl, einstellen){
  const kurz = k => HINTERGRUENDE[k].split(" (")[0];
  el.classList.add("bg-wahl");
  el.innerHTML = "<summary></summary><div class=\"bg-regler\"></div>" + BG_GRUPPEN.map(([g, ks]) => `<b>${g}</b><div class="bg-kacheln">${ks.map(k =>
    `<button type="button" data-k="${k}" title="${HINTERGRUENDE[k]}"><i><iframe tabindex="-1" aria-hidden="true"></iframe></i><span>${kurz(k)}</span></button>`).join("")}</div>`).join("");
  const regler = el.querySelector(".bg-regler");
  el.wert = (k, o = {}) => {
    k = k in HINTERGRUENDE ? k : "";
    el.querySelector("summary").textContent = kurz(k);
    for (const b of el.querySelectorAll("[data-k]")) b.setAttribute("aria-pressed", b.dataset.k === k);
    const was = (BG_OPT[k] || "").split(" ").filter(Boolean);
    Object.assign(regler, {k, o: {...o}, hidden: !was.length || !einstellen});
    regler.innerHTML = `<b>Einstellungen: ${kurz(k)}</b>` + was.map(w => w === "farbe"
      ? `<div class="bg-farben" role="group" aria-label="Farbe"><button type="button" data-farbe="" aria-pressed="${!o.farbe}">Design</button>${BG_FARBEN.map(c => `<button type="button" data-farbe="${c}" style="background:${c}" aria-label="Farbe ${c}" aria-pressed="${o.farbe === c}"></button>`).join("")}</div>`
      : w === "zeichen" ? `<label>Zeichen <select name="zeichen">${[["", "Japanisch"], ["ascii", "ASCII"], ["binaer", "0 und 1"]].map(([v, t]) => `<option value="${v}"${(o.zeichen || "") === v ? " selected" : ""}>${t}</option>`).join("")}</select></label>`
      : `<label>${BG_REGLER[w][0]} <input type="range" name="${w}" min="${BG_REGLER[w][1]}" max="${BG_REGLER[w][2]}" step=".05" value="${o[w] || 1}"></label>`).join("")
      + `<button type="button" data-zurueck>Zurücksetzen</button>`;
  };
  // Regler: beim Ziehen sofort sehen, beim Loslassen speichern
  regler.oninput = e => { if (e.target.name) { regler.o[e.target.name] = e.target.type === "range" ? +e.target.value : e.target.value; setzeHintergrund(regler.k, regler.o); } };
  regler.onchange = () => einstellen(regler.k, regler.o);
  regler.onclick = e => {
    const f = e.target.closest("[data-farbe]");
    if (f) regler.o.farbe = f.dataset.farbe || undefined; else if (e.target.closest("[data-zurueck]")) regler.o = {}; else return;
    einstellen(regler.k, regler.o); el.wert(regler.k, regler.o);
  };
  el.vorschau = () => {
    const h = document.documentElement;
    for (const f of el.querySelectorAll("iframe")) {
      const u = el.open ? `${pfad}?bg=${f.closest("[data-k]").dataset.k}&theme=${h.dataset.theme}&mode=${h.dataset.mode}` : "about:blank";
      if (f.getAttribute("src") !== u) f.setAttribute("src", u);
    }
  };
  el.ontoggle = el.vorschau;
  el.onclick = e => { const b = e.target.closest("[data-k]"); if (b) wahl(b.dataset.k); };
}
let lwOpt = {};
const setzeHintergrund = (bg, o = {}) => {
  const h = document.documentElement;
  if (HINTERGRUENDE[bg] && bg) h.dataset.bg = bg; else delete h.dataset.bg;
  const v = {"--bg-z": o.groesse, "--bg-d": o.dichte, "--bg-t": o.tempo, "--bg-o": o.staerke, "--bg-c": o.farbe, "--bg-cb": o.farbe && `color-mix(in srgb,${o.farbe} 25%,transparent)`};
  for (const [k, x] of Object.entries(v)) if (x) h.style.setProperty(k, x); else h.style.removeProperty(k);
  lwOpt = o;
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

// Hintergründe auf einer Leinwand: Matrix-Regen, Glühwürmchen, Sternschnuppen, Höhenlinien, Regen und Schnee (bei „Wetter“).
// Nur lokal, ~30 Bilder/s; Höhenlinien nur einmal (stehen still). Einstellungen aus lwOpt (setzeHintergrund).
let lw, lwArt, lwSchl, lwTeile = [], lwZeit = 0;
function leinwand(){
  const h = document.documentElement, bg = h.dataset.bg;
  const art = ["matrix", "gluehwuermchen", "sterne", "hoehenlinien"].includes(bg) ? bg : bg === "wetter" && ["regen", "schnee"].includes(h.dataset.wetter) ? h.dataset.wetter : "";
  const schl = art + JSON.stringify(lwOpt) + h.dataset.theme + h.dataset.mode;
  if (schl === lwSchl) return;
  lwSchl = schl; lwArt = art; lwTeile = [];
  if (!art) { lw?.remove(); lw = null; return; }
  if (!lw) {
    lw = document.createElement("canvas");
    lw.style.cssText = "position:fixed;inset:0;width:100%;height:100%;z-index:-1;pointer-events:none";
    (document.body ? Promise.resolve() : new Promise(r => addEventListener("DOMContentLoaded", r))).then(() => { document.body.prepend(lw); requestAnimationFrame(malen); });
  }
}
// Glattes Rauschen (Werte-Rauschen, quintisch geglättet) für die Höhenlinien
function rauschen(x, y){
  const xi = Math.floor(x), yi = Math.floor(y), s = t => t * t * t * (t * (t * 6 - 15) + 10), u = s(x - xi), v = s(y - yi);
  const r = (a, b) => { const n = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return n - Math.floor(n); };
  return (r(xi, yi) * (1 - u) + r(xi + 1, yi) * u) * (1 - v) + (r(xi, yi + 1) * (1 - u) + r(xi + 1, yi + 1) * u) * v;
}
// Höhenlinien: Rauschfeld auf einem 6-px-Gitter, Linien per Marching Squares mit Interpolation (weich, keine Treppen)
function hoehenlinien(g, w, hoehe, o, alpha){
  const c = 6, nx = Math.ceil(w / c) + 1, ny = Math.ceil(hoehe / c) + 1, f = 1 / (220 * (o.groesse || 1)), F = new Float32Array(nx * ny);
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
    const x = i * c * f, y = j * c * f;
    F[j * nx + i] = rauschen(x, y) * .6 + rauschen(x * 2.1 + 17.3, y * 2.1 + 5.7) * .28 + rauschen(x * 4.3 + 3.1, y * 4.3 + 41.9) * .12;
  }
  const stufen = Math.round(14 * (o.dichte || 1));
  for (let s = 1; s < stufen; s++) {
    const t = .15 + .7 * s / stufen;
    g.globalAlpha = Math.min(1, (s % 5 ? .55 : 1) * alpha);
    g.beginPath();
    for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) {
      const a = F[j * nx + i], b = F[j * nx + i + 1], d = F[(j + 1) * nx + i], e = F[(j + 1) * nx + i + 1];
      const p = [];  // Schnittpunkte mit den Zellkanten (oben, rechts, unten, links)
      if ((a < t) !== (b < t)) p.push([i + (t - a) / (b - a), j]);
      if ((b < t) !== (e < t)) p.push([i + 1, j + (t - b) / (e - b)]);
      if ((d < t) !== (e < t)) p.push([i + (t - d) / (e - d), j + 1]);
      if ((a < t) !== (d < t)) p.push([i, j + (t - a) / (d - a)]);
      for (let k = 0; k + 1 < p.length; k += 2) { g.moveTo(p[k][0] * c, p[k][1] * c); g.lineTo(p[k + 1][0] * c, p[k + 1][1] * c); }
    }
    g.stroke();
  }
}
function malen(zeit){
  if (!lw) return;
  requestAnimationFrame(malen);
  const ruhig = matchMedia("(prefers-reduced-motion: reduce)").matches || lwArt === "hoehenlinien", gleich = lw.width === innerWidth && lw.height === innerHeight;
  if (zeit - lwZeit < 33 || document.hidden || (ruhig && lwTeile.gemalt && gleich)) return;
  lwZeit = zeit;
  if (!gleich) [lw.width, lw.height] = [innerWidth, innerHeight];
  const w = lw.width, hoehe = lw.height, g = lw.getContext("2d"), cs = getComputedStyle(document.documentElement);
  const farbe = n => cs.getPropertyValue(n).trim(), hell = document.documentElement.dataset.mode === "hell";
  const o = lwOpt, z = o.groesse || 1, dn = o.dichte || 1, tp = o.tempo || 1, st = o.staerke || 1, eigen = o.farbe;
  g.clearRect(0, 0, w, hoehe); g.shadowBlur = 0;
  const T = lwTeile, zufall = (a, b) => a + Math.random() * (b - a);
  if (lwArt === "matrix") {
    const f = Math.round(16 * z), spalten = Math.ceil(w / f), a0 = Math.min(1, (hell ? .14 : .22) * st);
    const zeichen = o.zeichen === "ascii" ? n => String.fromCharCode(33 + n % 94) : o.zeichen === "binaer" ? n => "01"[n % 2] : n => String.fromCharCode(0x30A0 + n % 96);
    while (T.length < spalten) T.push(zufall(-hoehe / f, 0));
    g.font = `${f}px ui-monospace,monospace`; g.fillStyle = eigen || farbe("--accent");
    for (let i = 0; i < spalten; i++) {
      if ((i * 0.618 % 1) >= dn) continue;  // Dichte unter 1: nur ein Teil der Spalten
      for (let k = 0; k < 10; k++) { g.globalAlpha = a0 * (1 - k / 10); g.fillText(zeichen(i * 7 + k * 13 + (T[i] | 0)), i * f, (T[i] - k) * f); }
      T[i] += .35 * tp; if ((T[i] - 10) * f > hoehe && Math.random() < .02 * tp) T[i] = 0;
    }
  } else if (lwArt === "gluehwuermchen") {
    while (T.length < Math.round(28 * dn)) T.push({x: zufall(0, w), y: zufall(0, hoehe), a: zufall(0, 6.3), v: zufall(.2, .6), p: zufall(0, 6.3)});
    g.fillStyle = eigen || farbe("--accent");
    for (const t of T) {
      t.a += zufall(-.15, .15); t.p += .04 * tp; t.x = (t.x + Math.cos(t.a) * t.v * tp + w) % w; t.y = (t.y + Math.sin(t.a) * t.v * tp + hoehe) % hoehe;
      g.globalAlpha = Math.min(1, (hell ? .35 : .6) * st) * (.5 + .5 * Math.sin(t.p)); g.shadowColor = g.fillStyle; g.shadowBlur = 12 * z;
      g.beginPath(); g.arc(t.x, t.y, 2.2 * z, 0, 7); g.fill();
    }
  } else if (lwArt === "sterne") {
    // Sternschnuppen: ab und zu eine (im Schnitt alle ~6 s, Tempo macht sie häufiger und schneller), schräg nach unten
    if (Math.random() < tp / 180) { const a = zufall(2.6, 2.9); T.push({x: zufall(w * .2, w * 1.05), y: zufall(-20, hoehe * .45), dx: Math.cos(a), dy: Math.sin(a), v: zufall(14, 22) * Math.sqrt(tp), l: zufall(90, 180), t: 0, n: zufall(28, 45)}); }
    g.lineCap = "round";
    for (const s of T) {
      s.t++; s.x += s.dx * s.v; s.y += s.dy * s.v;
      const k = s.t / s.n, a = Math.min(1, (hell ? .45 : .8) * st) * Math.sin(Math.PI * Math.min(1, k)), gr = g.createLinearGradient(s.x, s.y, s.x - s.dx * s.l, s.y - s.dy * s.l);
      gr.addColorStop(0, eigen || farbe(hell ? "--dim" : "--star")); gr.addColorStop(1, "transparent");
      g.globalAlpha = a; g.strokeStyle = gr; g.lineWidth = 1.6;
      g.beginPath(); g.moveTo(s.x, s.y); g.lineTo(s.x - s.dx * s.l, s.y - s.dy * s.l); g.stroke();
    }
    lwTeile = T.filter(s => s.t < s.n);
  } else if (lwArt === "hoehenlinien") {
    g.strokeStyle = eigen || farbe("--dim"); g.lineWidth = 1;
    hoehenlinien(g, w, hoehe, o, (hell ? .22 : .3) * st);
  } else {
    const schnee = lwArt === "schnee", n = Math.round((schnee ? 140 : 220) * dn);
    while (T.length < n) T.push({x: zufall(0, w), y: zufall(-hoehe, hoehe), v: schnee ? zufall(.5, 1.5) : zufall(9, 15), r: zufall(1, 2.6), p: zufall(0, 6.3)});
    g.strokeStyle = g.fillStyle = farbe(hell ? "--dim" : "--star"); g.globalAlpha = Math.min(1, (schnee ? .5 : .22) * st); g.lineWidth = 1;
    g.beginPath();
    for (const t of T) {
      if (schnee) { t.p += .02; t.x += Math.sin(t.p) * .4; g.moveTo(t.x + t.r, t.y); g.arc(t.x, t.y, t.r, 0, 7); }
      else { g.moveTo(t.x, t.y); g.lineTo(t.x - 1.5, t.y + 14); }
      t.y += t.v * tp; if (t.y > hoehe) { t.y = -20; t.x = zufall(0, w); }
    }
    schnee ? g.fill() : g.stroke();
  }
  lwTeile.gemalt = true;
}

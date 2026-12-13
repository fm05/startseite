// Designs (Variablen in themes.css), jedes gibt es hell und dunkel. Gemeinsam für index.html und desktop/.
const DESIGNS = {glance:"Glance-Stil (Monospace, Gold)", apple:"Klar (Systemschrift)", terminal:"Terminal (Monospace, ASCII-Akzente)", nacht:"Nacht (Sternenhimmel / Papier)", ruhig:"Ruhig (warm, Serifen)", brutal:"Brutal (dicke Rahmen, Orange)", glas:"Glas (Farbverlauf, durchscheinend)", navy:"Navy (tiefblau, leuchtend)"};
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
const HINTERGRUENDE = {"":"Schlicht", verlauf:"Verlauf (bewegt)", aurora:"Aurora (bewegt)", punkte:"Punkte", raster:"Raster", koernung:"Körnung", sterne:"Sterne", wellen:"Wellen"};
const hintergrundOptionen = () => Object.entries(HINTERGRUENDE).map(([k, t]) => `<option value="${k}">${t}</option>`).join("");
const setzeHintergrund = bg => { const h = document.documentElement; if (HINTERGRUENDE[bg] && bg) h.dataset.bg = bg; else delete h.dataset.bg; };

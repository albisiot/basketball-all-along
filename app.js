// Interfaccia dell'app (SPECIFICA, sezione 6): disegna e manda comandi. Tutte le regole stanno nel motore Python,
// che gira nel worker (worker.js → py/gioco.py): qui nessuna regola di gioco. Le viste sono template string inserite
// con innerHTML; i tocchi passano da un solo ascoltatore delegato sugli attributi data-*.
const $ = (sel, el = document) => el.querySelector(sel);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const num = (x, d = 1) => (x == null ? "–" : Number(x).toFixed(d).replace(".", ","));
const cr = (x) => (x == null ? "–" : String(Math.round(Number(x) * 100) / 100).replace(".", ","));
const crediti1 = (x) => `${cr(x)} ${cr(x) === "1" ? "credito" : "crediti"}`;
const numeroScritto = (x) => Number(String(x).trim().replace(",", "."));   // anche con la virgola; vuoto = 0
const segno = (x, d = 1) => (x > 0 ? "+" : x < 0 ? "−" : "") + num(Math.abs(x), d);
const stagioni = (n) => `${n} stagion${n === 1 ? "e" : "i"}`;
const partite1 = (n) => `${n} partit${n === 1 ? "a" : "e"}`;
const giornate1 = (n) => `${n} giornat${n === 1 ? "a" : "e"}`;
const punti1 = (n) => `${n} punt${n === 1 ? "o" : "i"}`;
const stimaPartite = ([da, a]) => (da === a ? partite1(a) : `da ${da} a ${a} partite`);   // quanto resta fuori un infortunato
// Una frase che finisce con «Jr.» o «Sr.» ha già il suo punto, anche se il nome sta in un bottone o in grassetto
const senzaDoppiPunti = (html) => String(html).replace(/([JS]r\.)((?:<\/\w+>)*)\.(?!\.)/g, "$1$2");
// DEC103, LEG236: contratti che ogni stagione salgono o scendono, in quota dello stipendio della prima
const stipendioAnno = (primo, v, i) => Math.round(primo * (1 + v * i) * 100) / 100;
const mediaContratto = (primo, n, v) => Math.round(primo * (1 + (v * (n - 1)) / 2) * 100) / 100;
const totaleContratto = (primo, n, v) => Array.from({ length: n }, (_, i) => stipendioAnno(primo, v, i)).reduce((a, b) => a + b, 0);
const primaStagione = (medio, n, v) => (v && n > 1 ? Math.ceil((medio / (1 + (v * (n - 1)) / 2)) * 100 - 1e-6) / 100 : medio);
const anniContratto = (primo, n, v) => Array.from({ length: n }, (_, i) => cr(stipendioAnno(primo, v, i))).join(" · ");
const testoVariazione = (v) => `${v > 0 ? "+" : "−"}${Math.round(Math.abs(v) * 100)}% a stagione`;
const freccia = (g) => (g.variazione ? ` ${g.variazione > 0 ? "↗" : "↘"}` : "");
const variazioniPossibili = (massima) => SC().variazioni.filter((v) => Math.abs(v) <= massima + 1e-9);
const nomeVariazione = (v) => (v ? `${v > 0 ? "sale" : "scende"} del${Math.abs(v) > 0.06 ? "l'" : " "}${Math.round(Math.abs(v) * 100)}%` : "resta uguale");
const aStagione = (medio, n, v) => (v && n > 1 ? `${cr(primaStagione(medio, n, v))}, poi ${testoVariazione(v)} (in media ${cr(medio)})` : `${cr(medio)} a stagione`);
// DEC131, LEG281: chi decide, l'estate prima, se si gioca l'ultima stagione di un contratto
const NOMI_ULTIMA = { "": "sicura", giocatore: "decide lui", squadra: "decidi tu" };
const testoUltima = (u, n, mio = true) => (u && n > 1 ? `, l'ultima ${u === "giocatore" ? "la decide lui" : mio ? "la decidi tu" : "la decide il club"}` : "");
const giocatori = (n) => `${n} giocator${n === 1 ? "e" : "i"}`;
// Articolo davanti a un ordinale: «il 5°», ma «l'8°» e «l'11°» (ottavo, undicesimo); «dal»/«dall'» allo stesso modo
const ilN = (n) => ([8, 11].includes(n) ? `l'${n}°` : `il ${n}°`);
const alN = (n) => ([8, 11].includes(n) ? `all'${n}°` : `al ${n}°`);
const dalN = (n) => ([8, 11].includes(n) ? `dall'${n}°` : `dal ${n}°`);
// lo stesso al femminile, per le scelte: «la 7ª», ma «l'8ª»; «dalla»/«dall'», «alla»/«all'»
const laN = (n) => ([8, 11].includes(n) ? `l'${n}ª` : `la ${n}ª`);
const dallaN = (n) => `da${laN(n).replace(/^la /, "lla ").replace(/^l'/, "ll'")}`;
const allaN = (n) => `a${laN(n).replace(/^la /, "lla ").replace(/^l'/, "ll'")}`;
const maiuscola = (s) => (s ? s[0].toUpperCase() + s.slice(1) : "");
const inFilaE = (voci) => (voci.length > 1 ? `${voci.slice(0, -1).join(", ")} e ${voci[voci.length - 1]}` : voci.join(""));   // «a, b e c»
const dataOra = (t) => new Date(t).toLocaleString("it-IT", { day: "numeric", month: "numeric", year: "numeric", hour: "2-digit", minute: "2-digit" });
const dataBreve = (t) => new Date(t).toLocaleDateString("it-IT");
const pausa = (ms) => new Promise((ok) => setTimeout(ok, ms));
// DEC46: le date del calendario arrivano dal motore come «AAAA-MM-GG» (LEG156); l'anno non si mostra
const MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"];
const SETTIMANA = ["domenica", "lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato"];
const giornoDi = (iso) => new Date(`${iso}T12:00:00`);
const dataLunga = (iso) => { const d = giornoDi(iso); return `${SETTIMANA[d.getDay()]} ${d.getDate()} ${MESI[d.getMonth()]}`; };
const dataCorta = (iso) => { const d = giornoDi(iso); return `${SETTIMANA[d.getDay()].slice(0, 3)} ${d.getDate()} ${MESI[d.getMonth()].slice(0, 3)}`; };

// ------------------------------------------------------------ iPhone: niente zoom e niente rimbalzo
// Safari ignora user-scalable=no: si bloccano a mano il pizzico (gesture*) e i movimenti a più dita.
for (const tipo of ["gesturestart", "gesturechange", "gestureend"]) {
  document.addEventListener(tipo, (ev) => ev.preventDefault(), { passive: false });
}
document.addEventListener("touchmove", (ev) => { if (ev.touches.length > 1) ev.preventDefault(); }, { passive: false });

// ------------------------------------------------------------ comunicazione con il worker
const worker = new Worker("worker.js", { type: "module" });
const attese = new Map();
let prossimoId = 1;
let suAvanzamento = null;   // DEC46: chi riceve l'avanzamento al posto della barra (il calendario, mentre si gioca)
let segnalaPronto;
const pronto = new Promise((ok) => (segnalaPronto = ok));

worker.onmessage = (ev) => {
  const m = ev.data;
  if (m.tipo === "avvio") return notaAvvio(m.testo);
  if (m.tipo === "errore_avvio") return notaAvvio(`Errore all'avvio: ${m.errore}. La prima volta serve la connessione.`, true);
  if (m.tipo === "pronto") return segnalaPronto(m);
  if (m.tipo === "avanzamento") {
    if (suAvanzamento) return suAvanzamento(m);
    segnaGiornata(m);
    return barra(m.n / m.tot, m.testo);
  }
  segnaSalvataggio(m.nonSalvata || null);
  const p = attese.get(m.id);
  if (!p) return;
  attese.delete(m.id);
  if (m.ok) p.ok(m.dati);
  else p.ko(new Error(m.errore));
  if (m.superata && stato) {   // DEC117: il motore ha già riaperto la carriera com'è nell'altra scheda
    calma = false;
    azione("stato", {}, null);
  }
};
worker.onerror = (ev) => notaAvvio(`Errore del motore: ${ev.message || "il worker non parte"}.`, true);

// Un comando al motore; con un messaggio mostra l'attesa finché non risponde
function chiama(cmd, args = {}, messaggio = null) {
  if (messaggio) attesa(messaggio);
  return new Promise((ok, ko) => {
    const id = prossimoId++;
    attese.set(id, { ok, ko });
    worker.postMessage({ id, cmd, args });
  }).finally(() => messaggio && fineAttesa());
}

// Un comando che cambia la carriera (o la apre): aggiorna lo stato e ridisegna. Senza messaggio, niente attesa.
async function azione(cmd, args = {}, messaggio = "Un momento…") {
  try {
    const prima = stato && stato.fase;
    const s = await chiama(cmd, args, messaggio);
    if (s && s.fase) stato = s;
    const nuova = !stato || stato.fase !== prima;
    if (nuova) nuovaFase();
    chiudiFoglio();
    disegna();
    if (nuova) inCima();
    mostraTrofei(s);
    if (s && s.tetto_nuovo) finestra(() => stato.fase === "rinnovi" && htmlTetto());   // DEC138
    return s;
  } catch (e) {
    avviso(e.message);
    return null;
  }
}

// Le scelte che valgono al tocco (schemi, gerarchie, situazioni, piano per l'avversario) si fanno una alla volta: ognuna
// riparte da quello che ha salvato quella prima, così tre tocchi di fila contano tutti e tre.
let filaScelte = Promise.resolve();
function inFila(f) {
  const k = attiva;
  filaScelte = filaScelte.then(() => (stato && attiva === k ? f() : null)).catch((e) => avviso(e.message));
  return filaScelte;
}

// Un bottone che vale per un tocco solo: resta spento finché la pagina si ridisegna (o l'azione non riesce)
async function unaVolta(el, f) {
  el.disabled = true;
  if (!(await f())) el.disabled = false;
}

// ------------------------------------------------------------ avvio, attesa, avvisi
function notaAvvio(testo, errore = false) {
  const nota = $("#avvio-nota");
  if (!nota) return errore ? avviso(testo) : null;
  nota.textContent = testo;
  nota.classList.toggle("errore", errore);
  if (errore) $("#avvio").classList.add("fermo");
}
function chiudiAvvio() {
  const el = $("#avvio");
  if (!el) return;
  el.classList.add("via");
  setTimeout(() => el.remove(), 400);
}

function attesa(testo) {
  $("#attesa").hidden = false;
  $("#attesa-testo").textContent = testo;
}
function barra(quota, testo) {
  attesa(testo || "Un momento…");
  $("#attesa-barra").hidden = false;
  document.body.classList.add("si-gioca");
  $("#attesa-barra div").style.width = Math.round(Math.max(0, Math.min(1, quota)) * 100) + "%";
}
function fineAttesa() {
  document.body.classList.remove("si-gioca");
  $("#attesa").hidden = true;
  $("#attesa-barra").hidden = true;
  $("#attesa-barra div").style.width = "0";
}

let timerAvviso;
function avviso(testo, ok = false) {
  const el = $("#avviso");
  el.textContent = senzaDoppiPunti(testo);
  el.className = "avviso" + (ok ? " ok" : "");
  el.hidden = false;
  clearTimeout(timerAvviso);
  timerAvviso = setTimeout(() => (el.hidden = true), 3500);
}

// ------------------------------------------------------------ stato dell'interfaccia
let opzioni = null;       // dal motore: scelte della nuova carriera e dell'utente, fasi, posizioni, nomi dei codici
let carriere = [];       // DEC42: le carriere salvate sul dispositivo, dalla più recente: {carriera, club, sigla, colori, stagione, fase, quando}
let attiva = null;       // la chiave della carriera aperta
let massimoCarriere = 10; // quante carriere tiene il dispositivo (lo dice il worker)
let stato = null;         // la carriera aperta (gioco.stato), null nella copertina
let scheda = "ufficio";   // scheda attiva in basso
let giro = 0;             // disegno in corso: le risposte di un disegno superato si scartano
let filtro = { pos: "", testo: "", ordine: "stima", stagione: "" };   // filtri dell'elenco di draft e svincolati
let ultimoElenco = "";    // l'ultimo elenco disegnato, tenuto finché arriva il nuovo (niente salti della pagina)
let durata = null;        // stagioni dei contratti di tecnico e staff che l'utente firma
let calma = false;        // «Avanza tutto con calma» in corso nel draft

const FASI_INIZIALI = ["tecnico_iniziale", "staff_iniziale", "draft_iniziale"];
const FASI_GIORNATA = ["stagione", "final_eight", "meta"];
const SC = () => opzioni.scelte;
// La coppa di metà stagione: Final Eight, o Final Four sotto le 16 squadre (DEC35)
const COPPA = () => (stato && stato.coppa) || "Final Eight";
const conCoppa = () => !stato || stato.con_coppa !== false;   // LEG256: la lega può toglierla
const nomePremio = (k) => (SC().premi[k] || k).replace("Final Eight", COPPA());
const nomeCodice = (tipo, k) => ((opzioni.nomi || {})[tipo] || {})[k] || k;

function nuovaFase() {
  filtro = { pos: "", testo: "", ordine: "stima", stagione: "" };
  ultimoElenco = "";
}

// Il pallone piatto che rimbalza mentre si carica Python (in rilievo c'è quello di DEC159; la copertina piatta usa l'icona)
const LOGO = `<svg viewBox="0 0 96 96" aria-hidden="true"><circle cx="48" cy="48" r="44" fill="#e8590c" stroke="#1a140f" stroke-width="3"/>
  <path d="M48 4v88M4 48h88M19 15c15 13 15 53 0 66M77 15c-15 13-15 53 0 66" fill="none" stroke="#1a140f" stroke-width="3"/></svg>`;

// Stemma tondo: i due colori in diagonale e la sigla (prime 3 lettere dell'ultima parola, dal motore)
function stemma(colori, sigla, classe = "") {
  const [a, b] = colori || ["#334155", "#f8fafc"];
  return `<div class="stemma ${classe}" style="background:linear-gradient(135deg, ${esc(a)} 0 50%, ${esc(b)} 50% 100%)"><span>${esc(sigla)}</span></div>`;
}
// DEC106: dove lo spazio è poco, di «Seattle Comets» basta «Comets»; un nome scelto dall'utente resta intero
function nomeBreve(nome) {
  const soprannome = ((opzioni && opzioni.soprannomi) || []).find((x) => String(nome).endsWith(` ${x}`));
  const altri = soprannome ? ((stato && stato.club_lega) || []).filter((c) => c.nome !== nome && c.nome.endsWith(` ${soprannome}`)) : [];
  return soprannome && !altri.length ? soprannome : nome;
}
const mini = (club) => (club ? stemma(club.colori, club.sigla, "mini") : "");
const posB = (pos) => `<span class="pos r-${esc(String((opzioni.ruoli || {})[pos] || "").toLowerCase())}">${esc(pos)}</span>`;
const fasciaB = (f) => (f ? `<span class="fascia f-${esc(f)}">${esc(f)}</span>` : "");
// DEC153: chi è al primo anno ha una R accanto al nome, dovunque compaia. Gli id arrivano con lo stato
let matricole = new Set(), matricoleDi = null;
function R(id) {
  const ora = (stato && stato.matricole) || null;
  if (ora !== matricoleDi) {
    matricoleDi = ora;
    matricole = new Set(ora || []);
  }
  return matricole.has(id) ? ' <span class="matricola" title="Rookie: è al primo anno">R</span>' : "";
}
const nomeG = (g) => esc(g.nome) + R(g.id);
// DEC156: gli overall colorati. Un colore per decina e due toni, il più forte dalla metà in su; da 49 in giù è grigio.
// v è il valore che decide il colore, testo quello che si legge; «stretto» quando sta in mezzo a una riga di testo.
// Il bordo tratteggiato dice che la stima è ancora incerta.
const tonoOv = (v) => (v < 50 ? 40 : Math.min(95, Math.floor(v / 5) * 5));
const INCERTA = 8;   // tra il minimo e il massimo
const ovB = (testo, v, classe = "") => `<span class="ov o${tonoOv(v)}${classe && ` ${classe}`}">${testo}</span>`;
const stimaB = (g, classe = "") => ovB(`${g.min}–${g.max}`, g.stima, `${g.max - g.min > INCERTA ? "incerta " : ""}${classe}`.trim());
const potenzialeB = (p, classe = "") => ovB(`${p.minimo}–${p.massimo}`, Math.round((p.minimo + p.massimo) / 2), classe);
const cifra = (nome, valore) => `<div class="cifra"><b>${valore}</b><span>${esc(nome)}</span></div>`;
const tettoT = (x) => (x == null ? "nessuno" : cr(x));

// ------------------------------------------------------------ colori del club (stile «Tabellone», DEC36)
// L'app prende le sfumature dai due colori del club dell'utente e le scrive come variabili CSS sulla radice.
// Il primo colore (o il secondo, se il primo è troppo chiaro) diventa l'accento, scurito finché lo scritto bianco
// sopra ha contrasto 4,5; il secondo fa il «lampo» della striscia e la pillola della barra, con il lime o il bianco
// di riserva quando non si vede. Ogni scritto resta leggibile: contrasto WCAG almeno 4,5 (3,2 per il campo).
const INCHIOSTRO = "#0b1220", BIANCO = "#ffffff", LIME = "#d4ff3a";
const rgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
const esa = (c) => "#" + c.map((v) => Math.round(Math.max(0, Math.min(255, v))).toString(16).padStart(2, "0")).join("");
const mescola = (a, b, t) => { const y = rgb(b); return esa(rgb(a).map((v, i) => v * (1 - t) + y[i] * t)); };
const luce = (h) => rgb(h).map((v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; })
  .reduce((s, v, i) => s + v * [0.2126, 0.7152, 0.0722][i], 0);
const contrasto = (a, b) => { const x = luce(a), y = luce(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
// Il primo colore tra h e meta (a passi del 4%) che ha almeno quel contrasto con «contro»
function verso(h, meta, contro, quanto) {
  for (let i = 0; i <= 25; i++) { const c = mescola(h, meta, i / 25); if (contrasto(c, contro) >= quanto) return c; }
  return meta;
}

function temaClub(uno, due) {
  let p = uno, s = due;
  if (contrasto(p, BIANCO) < 3 && contrasto(s, BIANCO) >= 3) [p, s] = [due, uno];
  const accento = verso(p, INCHIOSTRO, BIANCO, 4.5);
  let lampo = s;
  if (contrasto(lampo, accento) < 1.6) lampo = contrasto(LIME, accento) >= 1.6 ? LIME : BIANCO;
  const barra = mescola(p, INCHIOSTRO, 0.82), barraChiara = mescola(barra, BIANCO, 0.13);
  let pillola = s;
  if (contrasto(pillola, barra) < 3) pillola = contrasto(LIME, barra) >= 3 ? LIME : BIANCO;
  const sfondo = mescola("#eef1f6", p, 0.06), tenue = mescola(BIANCO, p, 0.1);
  const scuro = luce(sfondo) < luce(tenue) ? sfondo : tenue;
  // DEC133: il secondo colore dei grafici: arancione, o blu se quello del club è rosso, arancione o giallo
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(accento.slice(i, i + 2), 16));
  const altro = r > 1.25 * b && r >= g ? "#1d4ed8" : "#e8590c";
  return {
    "--altro": altro,
    "--accento": accento, "--accento-testo": verso(accento, INCHIOSTRO, scuro, 4.5), "--accento-tenue": tenue,
    "--evidenza": mescola(BIANCO, p, 0.3), "--lampo": lampo, "--lampo-testo": verso(lampo, BIANCO, accento, 3.2), "--campo": verso(p, INCHIOSTRO, BIANCO, 3.2),
    "--sfondo": sfondo, "--carta2": mescola("#f2f4f8", p, 0.04), "--bordo": mescola("#dde2ea", p, 0.08),
    "--barra-sfondo": barra, "--barra-testo": verso("#b9c0cc", BIANCO, barra, 4.5), "--pillola": pillola,
    "--pillola-icona": contrasto(pillola, INCHIOSTRO) >= contrasto(pillola, BIANCO) ? INCHIOSTRO : BIANCO,
    "--pillola-testo": verso(pillola, BIANCO, barra, 4.5),
    // DEC157: lo spessore di tasti e carte e la luce in cima a testata e barra
    "--accento-scuro": mescola(accento, "#000000", 0.4), "--accento-chiaro": mescola(accento, BIANCO, 0.34),
    "--spigolo": mescola("#b2bbcb", p, 0.14), "--barra-chiara": barraChiara, "--testata-tenue": verso("#b9c0cc", BIANCO, barraChiara, 4.5),
  };
}

// Scrive i colori del club sulla radice; senza colori validi (la copertina) tornano quelli di base di style.css
let temaScritto = "";
function applicaTema(colori) {
  const validi = Array.isArray(colori) && colori.length === 2 && colori.every((c) => /^#[0-9a-f]{6}$/i.test(String(c)));
  const chiave = validi ? colori.join("").toLowerCase() : "";
  if (chiave === temaScritto) return;
  temaScritto = chiave;
  const radice = document.documentElement.style;
  const tema = validi ? temaClub(colori[0].toLowerCase(), colori[1].toLowerCase()) : temaClub(BIANCO, BIANCO);
  for (const [nome, valore] of Object.entries(tema)) {
    if (validi) radice.setProperty(nome, valore); else radice.removeProperty(nome);
  }
}

// DEC157: la grafica in rilievo, accesa finché l'utente non sceglie quella piatta. La classe sta sulla radice, lo stile in
// style.css; la scelta resta sul dispositivo, come quella della guida
const CHIAVE_GRAFICA = "baa-grafica";
const inRilievo = () => document.documentElement.classList.contains("rilievo");
const testoGrafica = () => (inRilievo() ? "Grafica piatta" : "Grafica 3D");
const BOTTONE_GRAFICA = () => `<button class="bottone secondario piccolo" data-azione="grafica">${testoGrafica()}</button>`;
// La barra dello stato del telefono prende il colore della testata, che in rilievo è scura
function coloraCornice() {
  const scura = inRilievo() && !$("#testata").hidden;
  $('meta[name="theme-color"]').content = scura ? getComputedStyle(document.documentElement).getPropertyValue("--barra-chiara").trim() : BIANCO;
}
function leggiGrafica() {
  try { document.documentElement.classList.toggle("rilievo", localStorage.getItem(CHIAVE_GRAFICA) !== "piatta"); } catch (e) { /* resta in rilievo */ }
}
function cambiaGrafica() {
  const si = !inRilievo();
  document.documentElement.classList.toggle("rilievo", si);
  try { localStorage.setItem(CHIAVE_GRAFICA, si ? "rilievo" : "piatta"); } catch (e) { /* vale finché l'app è aperta */ }
  document.querySelectorAll('[data-azione="grafica"]').forEach((b) => { b.textContent = testoGrafica(); });
  coloraCornice();
  const palla = $("#pallone");
  if (si && palla) { palla.replaceWith(palla.cloneNode()); animaPallone(); }   // DEC159: da piatta non si era disegnato
}
leggiGrafica();
// Su iPhone un tasto si vede premuto solo se la pagina ascolta il tocco
document.addEventListener("touchstart", () => {}, { passive: true });

// ------------------------------------------------------------ testata e schede
function sottotitolo(s) {
  const parti = [];
  const p = s.playoff;
  if (s.fase === "playoff" && p && p.play_in) parti.push("Play-in");
  else if (s.fase === "playoff" && p && p.torneo) parti.push("Torneo per la prima scelta");
  else if (s.fase === "playoff" && p && p.scegli) parti.push("Playoff, scegli l'avversario");
  else if (s.fase === "playoff" && p && p.turno) {
    parti.push(p.turno);
    if (!p.finita) parti.push(`gara ${p.vinte + p.perse + 1}`);
    parti.push(`${p.vinte}–${p.perse}${p.fuori ? ", fuori" : ""}`);
  } else if (s.fase === "playoff" && p) {
    parti.push(p.attesa ? "Playoff, in attesa" : "Playoff, fuori");
  } else {
    parti.push(s.nome_fase);
    if (FASI_GIORNATA.includes(s.fase) && s.giornate) parti.push(`${s.giornata}/${s.giornate}`);
    if (s.fase === "summer" && s.summer.confermata) parti.push(`${s.summer.giocate}/${s.summer.totale}`);
  }
  // DEC121: accanto al record c'è meno posto: la stagione va in fondo, dove sui telefoni stretti si taglia
  return (s.record ? [...parti, `stagione ${s.stagione}`] : [`Stagione ${s.stagione}`, ...parti]).join(" · ");
}

// La proprietà dice l'obiettivo in pre-stagione: fino ad allora un dirigente appena arrivato non ne ha uno
const obiettivoDato = () => (stato.obiettivo && stato.obiettivo[1] <= stato.club_lega.length ? stato.obiettivo : []);

// DEC121: vinte e perse e il posto in classifica, in verde se va bene per l'obiettivo e in rosso se è sotto
function segnaRecord(b) {
  const el = $("#record");
  el.hidden = !b;
  if (!b) return;
  const ultimo = obiettivoDato()[1];
  const come = !b.posto || !ultimo ? "" : b.posto <= ultimo ? "dentro" : "fuori";
  el.innerHTML = `<b>${b.vinte}–${b.perse}</b>${b.posto ? `<span class="${come}">${b.posto}°</span>` : ""}`;
  el.title = `${b.vinte} vinte e ${b.perse} perse${b.posto ? `, ${b.posto}° posto in classifica` : ""}`;
}
// Mentre si giocano più giornate di fila la testata segue ogni giornata, prima che arrivi lo stato nuovo
function segnaGiornata(m) {
  if (!stato || !m.dati || !m.dati.record) return;
  stato = { ...stato, giornata: m.n, record: m.dati.record };
  segnaRecord(stato.record);
  $("#sottotitolo").textContent = sottotitolo({ ...stato, fase: "stagione", nome_fase: "Regular season" });   // anche partendo dalla pre-stagione
}

function testata() {
  const h = $("#testata");
  h.hidden = !stato;
  $("#schede").hidden = !stato;
  applicaTema(stato ? stato.club.colori : null);
  coloraCornice();
  if (!stato) return;
  $("#stemma").innerHTML = stemma(stato.club.colori, stato.club.sigla);
  $("#nome-club").textContent = stato.club.nome;
  $("#sottotitolo").textContent = sottotitolo(stato);
  const f = Math.max(0, Math.min(100, Number(stato.fiducia) || 0));
  const [alto, basso] = obiettivoDato();
  const ob = alto ? `${alto}°–${basso}°` : "fiducia";
  $("#fiducia").innerHTML = `<div class="anello" style="--f:${f}"><b>${f}</b></div><span>${ob}</span>`;
  segnaRecord(stato.record);
  $("#fiducia").title = alto ? `Fiducia della proprietà; obiettivo ${dalN(alto)} ${alN(basso)} posto` : "Fiducia della proprietà";
  document.querySelectorAll("#schede button").forEach((b) => b.classList.toggle("attiva", b.dataset.scheda === scheda));
}

function disegna() {
  testata();
  if (!stato) {
    strada = [];
    luoghi.clear();
    pagina = disegnata = punto = null;
    aggiornaIndietro();
    return vistaIniziale();
  }
  const mio = ++giro;
  segnaPagina();
  const vista = { ufficio: vistaUfficio, rosa: vistaRosa, mercato: vistaMercato, lega: vistaLega, notizie: vistaNotizie }[scheda];
  Promise.resolve(vista($("#vista"), mio))
    .then(() => { if (mio === giro) finePagina(); })   // gli elenchi che arrivano dopo la pagina ora ci sono
    .catch((e) => avviso(e.message));
}

document.querySelectorAll("#schede button").forEach((b) => b.addEventListener("click", () => {
  daScheda = scheda !== b.dataset.scheda;   // DEC104: una scheda si ritrova dov'era; toccata di nuovo, torna in cima
  scheda = b.dataset.scheda;
  if (scheda === "rosa") rosaClub = null;
  inCima();
  disegna();
}));

// ------------------------------------------------------------ DEC50: tornare indietro
// La pagina ricorda da dove si è arrivati: le pagine lasciate (scheda, sezione, club della rosa) e i fogli aperti
// uno sopra l'altro. La freccia ‹ (nella testata per le pagine, nel foglio per i fogli) e il tasto Indietro del
// telefono o del browser tornano alla schermata di prima: prima i fogli, dal più recente, poi le pagine, ognuna
// scorsa dov'era. La croce chiude tutti i fogli. Il browser tiene una sola voce in più finché c'è dove tornare.
// DEC104: una pagina si ritrova com'era: l'altezza, gli elenchi aperti con «Mostra altri», le parti aperte, le tabelle
// scorse di lato, i filtri e, se ci si era andati da un foglio, il foglio. Vale tornando indietro, cambiando scheda in
// basso e quando la stessa pagina si ridisegna dopo un'azione.
const PAGINE_RICORDATE = 30;
let strada = [];        // le pagine lasciate, dalla più vecchia: {pos, alto, quadro, scelte, fase, fogli}
const luoghi = new Map();   // posizione → l'ultima volta che si è lasciata, per le schede in basso
let fogliSotto = [];    // i fogli coperti da quello aperto, dal più vecchio: {nodi, alto, lati, memoria}
let pagina = null;      // la posizione della pagina disegnata
let disegnata = null;   // la posizione della pagina che si vede: finché il motore risponde è ancora quella di prima
let altoPagina = 0;     // quanto era scorsa la pagina, e con quali scelte, all'ultimo tocco
let sceltePagina = "";
let altoVisto = 0;      // quanto è scorsa adesso
let mossa = false;      // l'utente l'ha scorsa da quando è comparsa
let punto = null;       // {alto, quadro, fogli, torna}: dove riportare la pagina che si disegna; alto null = dov'è adesso
let ritorno = null;     // la pagina lasciata a cui torna il prossimo disegno
let daScheda = false;   // il prossimo disegno arriva da una scheda in basso
let fogliLasciati = null;   // {stato, elenco}: i fogli aperti quando si è andati a un'altra pagina
let saltaPop = false;   // il prossimo popstate l'ha chiesto la pagina, non l'utente

const posizione = () => JSON.stringify({ scheda, rosaClub, sezioneLega, sezioneMercato, vistaStoria,
  dentro: scheda !== "lega" ? null : sezioneLega === "albo" ? sezioneAlbo : sezioneLega === "calendario" ? calVista : null });
function vaiA(pos) {
  let dentro;
  ({ scheda, rosaClub, sezioneLega, sezioneMercato, vistaStoria, dentro } = JSON.parse(pos));
  if (dentro && sezioneLega === "albo") sezioneAlbo = dentro;
  if (dentro && sezioneLega === "calendario") calVista = dentro;
}
// Filtri e scelte dentro le pagine: non sono pagine a sé, ma tornando si ritrovano
const leggiScelte = () => JSON.stringify({ filtro, filtroMercato, ordineRosa, ordineClasse, filtroMovimenti, clubStipendi, sceltaAlbo, sceltaLeader, sceltaSquadre, sceltaGiocatori, giornataRisultati, clubRisultati, sceltaGrafici, stagionePremi, stagioneRitiri, calMese, livelloRosa });
function rimettiScelte(testo) {
  ({ filtro, filtroMercato, ordineRosa, ordineClasse, filtroMovimenti, clubStipendi, sceltaAlbo, sceltaLeader, sceltaSquadre, sceltaGiocatori, giornataRisultati, clubRisultati, sceltaGrafici, stagionePremi, stagioneRitiri, calMese, livelloRosa } = JSON.parse(testo));
}
// Ogni cambio di pagina parte da un tocco: scorrimento e scelte si leggono lì, prima che il tocco li cambi
for (const tipo of ["click", "change"]) {
  document.addEventListener(tipo, () => { altoPagina = window.scrollY; sceltePagina = leggiScelte(); }, true);
}
window.addEventListener("scroll", () => { altoVisto = window.scrollY; }, { passive: true });
for (const tipo of ["touchmove", "wheel"]) window.addEventListener(tipo, () => { mossa = true; }, { passive: true });
if ("scrollRestoration" in history) history.scrollRestoration = "manual";   // lo scorrimento lo rimette la pagina

// Gli elementi della pagina con un nome che resta lo stesso quando si ridisegna: il titolo della carta e il posto lì dentro
function conNome(selettore) {
  const visti = {};
  return [...$("#vista").querySelectorAll(selettore)].map((x) => {
    const carta = x.closest(".carta"), titolo = carta && carta.querySelector("h2, h3");
    const t = titolo ? titolo.textContent : "";
    visti[t] = (visti[t] || 0) + 1;
    return [`${t}|${visti[t]}`, x];
  });
}
// Che cosa è aperto nella pagina e quanto sono scorse di lato le tabelle
function leggiQuadro() {
  return { altri: conNome(".altri").filter(([, x]) => !x.hidden).map(([k]) => k),
    aperti: conNome("details:not(.tendina)").map(([k, x]) => [k, x.open]),
    lati: conNome(".scorre, .tabellone").filter(([, x]) => x.scrollLeft).map(([k, x]) => [k, x.scrollLeft]) };
}
function mostraAltri(x) {
  const b = (x.closest("table") || x).nextElementSibling;
  x.hidden = false;
  if (b && b.classList.contains("mostra-altri")) b.remove();
}
function rimettiQuadro(q, torna) {
  for (const [k, x] of conNome(".altri")) if (q.altri.includes(k)) mostraAltri(x);
  const aperti = Object.fromEntries(q.aperti), lati = Object.fromEntries(q.lati);
  for (const [k, x] of conNome("details:not(.tendina)")) if (k in aperti) x.open = aperti[k];
  // un tabellone ridisegnato dopo una gara si centra da solo: si rimette com'era solo tornando indietro
  for (const [k, x] of conNome(".scorre, .tabellone")) if (k in lati && (torna || !x.classList.contains("tabellone"))) x.scrollLeft = lati[k];
}

// DEC158: una pagina, un foglio o una parte che compare entra dal basso e le sue barre si riempiono (style.css, «entra»).
// Solo quando si arriva in un posto diverso: dopo un'azione la stessa pagina si ridisegna ferma
const TEMPO_ENTRATA = 900, entrate = new WeakMap();
function entra(el) {
  clearTimeout(entrate.get(el));
  el.classList.add("entra");
  entrate.set(el, setTimeout(() => el.classList.remove("entra"), TEMPO_ENTRATA));
}
// In un foglio le barre stanno quasi sempre più in basso: si riempiono quando ci si arriva scorrendo, una volta sola
const occhio = typeof IntersectionObserver === "undefined" ? null : new IntersectionObserver((viste) => viste.forEach((v) => {
  if (!v.isIntersecting) return;
  occhio.unobserve(v.target);
  entra(v.target);
}));

// La pagina nuova prende il posto di quella di prima, subito riportata dov'era (per quanto è già lunga)
function posa(v, html) {
  if (disegnata !== pagina) entra(v); else v.classList.remove("entra");
  v.innerHTML = senzaDoppiPunti(html);
  disegnata = pagina;
  mossa = false;
  if (!punto) return;
  if (punto.alto == null) punto.alto = altoVisto;
  rimettiPunto();
}
function rimettiPunto() {
  if (punto.quadro) rimettiQuadro(punto.quadro, punto.torna);
  if (Math.abs(window.scrollY - punto.alto) > 1) window.scrollTo(0, punto.alto);
}
// Quando ci sono anche gli elenchi che arrivano dopo; se intanto l'utente ha scorso, si resta dov'è
function finePagina() {
  if (!punto) return;
  if (!mossa) rimettiPunto();
  const { fogli } = punto;
  punto = null;
  if (fogli && fogli.stato === stato && !fogliAperti()) riapriFogli(fogli.elenco);   // se intanto non è cambiato niente
}
// Una pagina che cambia (una fase nuova, il mercato del giorno dopo) si guarda dall'inizio
function inCima() {
  punto = null;
  altoVisto = 0;
  window.scrollTo(0, 0);
}

// Ricorda la pagina lasciata e dice dove riportare quella che si disegna: dov'era, se la si ritrova
function segnaPagina() {
  const p = posizione();
  const lasciata = { pos: pagina, alto: ritorno ? window.scrollY : altoPagina, quadro: disegnata === pagina ? leggiQuadro() : null, scelte: sceltePagina, fase: stato.fase, fogli: fogliLasciati };
  // l'Ufficio di un'altra fase è un'altra pagina
  const comEra = (l) => (scheda === "ufficio" && l.fase !== stato.fase ? { alto: 0, torna: true } : { alto: l.alto, quadro: l.quadro, fogli: l.fogli, torna: true });
  if (pagina && p !== pagina) luoghi.set(pagina, { ...lasciata, fogli: null });
  if (ritorno) punto = comEra(ritorno);
  else if (p === pagina) punto = { alto: null, quadro: lasciata.quadro };
  else {
    if (pagina) strada.push(lasciata);
    if (strada.length > PAGINE_RICORDATE) strada.shift();
    punto = daScheda && luoghi.has(p) ? comEra(luoghi.get(p)) : null;
  }
  ritorno = fogliLasciati = null;
  daScheda = false;
  pagina = p;
  aggiornaIndietro();
}

const fogliAperti = () => !$("#foglio").hidden;
// Un foglio chiuso tiene il suo contenuto, nascosto: per sapere se una cosa si vede non basta trovarla
const nelFoglio = (cosa) => fogliAperti() && !!$(cosa);
const confermaAperta = () => !$("#conferma").hidden;
const puoTornare = () => confermaAperta() || (!!stato && (fogliAperti() || strada.length > 0));

function indietro() {
  if (confermaAperta()) rispondi(false);   // Indietro su una conferma vuol dire «Annulla»
  else if (fogliAperti()) {
    if (fogliSotto.length) rimettiFoglio(fogliSotto.pop());
    else if (rotazioneCambiata()) abbandonaRotazione().then((si) => si && chiudiFoglio());
    else chiudiFoglio();
  } else if (strada.length) {
    const lasciata = strada.pop();
    vaiA(lasciata.pos);
    if (lasciata.scelte) rimettiScelte(lasciata.scelte);
    ritorno = lasciata;
    disegna();
  }
  aggiornaIndietro();
}

// Le frecce si vedono quando servono; il browser ha una voce in più solo se c'è dove tornare
function aggiornaIndietro() {
  $("#indietro").hidden = !stato || !strada.length;
  $("#foglio-indietro").hidden = !fogliSotto.length;
  const voce = !!(history.state && history.state.baa);
  if (puoTornare() && !voce) history.pushState({ baa: true }, "");
  else if (!puoTornare() && voce && !saltaPop) {
    saltaPop = true;
    history.back();
  }
}

window.addEventListener("popstate", () => {
  if (saltaPop) {
    saltaPop = false;
    return aggiornaIndietro();
  }
  if (!$("#attesa").hidden) return aggiornaIndietro();   // mentre il motore lavora si resta dove si è
  if (puoTornare()) indietro();
});

// ------------------------------------------------------------ foglio che sale dal basso
// Un foglio aperto sopra un altro lo copre: quello sotto resta com'era (anche le scelte fatte) e la freccia ci torna.
// Con lui restano i dati su cui lavorano i suoi bottoni: chi li cambia prima di aprire il foglio nuovo passa la memoria
// di prima, sennò «Accetta» varrebbe per la domanda dopo
const memoriaFogli = () => ({ graficati, partitaAperta, confrontoDa, prezzo, ricerca, ruoloRicerca, rosaRicerca, offerteRicerca,
  scambio: { ...scambio, dai: [...scambio.dai], ricevi: [...scambio.ricevi] }, scambioRose, anteprimaScambio, rispostaScambio,
  partenzaScambio, latoScambio, ruoloScambio, tavolo });
function copriFoglio(memoria = memoriaFogli()) {
  const c = $("#foglio-contenuto"), nodi = document.createDocumentFragment(), alto = $(".foglio-corpo").scrollTop;
  const lati = [...c.querySelectorAll(".scorre, .tabellone")].map((x) => x.scrollLeft);   // staccati li perdono
  while (c.firstChild) nodi.appendChild(c.firstChild);
  fogliSotto.push({ nodi, alto, lati, memoria });
}
function apriFoglio(html, memoria) {
  const c = $("#foglio-contenuto");
  if (fogliAperti() && c.firstChild) copriFoglio(memoria);
  c.innerHTML = senzaDoppiPunti(html);
  entra($("#foglio"));
  if (occhio) c.querySelectorAll(".aree").forEach((x) => occhio.observe(x));
  mostraFoglio();
  scelti.delete(schermata());   // un foglio nuovo si guarda dall'inizio
  $(".foglio-corpo").scrollTop = 0;
  apertoAlle = performance.now();
  aggiornaIndietro();
}
// Il foglio è una finestra di dialogo: chi usa la tastiera o un lettore di schermo sta lì dentro finché non lo chiude,
// poi torna dov'era
let primaDelFoglio = null;   // l'elemento toccato per aprire il primo foglio
const SOTTO_IL_FOGLIO = ["#testata", "#vista", "#schede"];
function mostraFoglio() {
  if (!fogliAperti()) primaDelFoglio = document.activeElement;
  $("#foglio").hidden = false;
  document.body.classList.add("foglio-aperto");
  SOTTO_IL_FOGLIO.forEach((x) => { $(x).inert = true; });
  nominaFoglio();
}
function nominaFoglio() {
  const corpo = $(".foglio-corpo"), titolo = $("#foglio-contenuto").querySelector("h2");
  corpo.setAttribute("aria-label", titolo ? titolo.textContent.trim() : "Dettagli");
  corpo.focus({ preventScroll: true });
}
// Un foglio che aspetta una risposta del motore: lo stesso non si apre due volte con due tocchi veloci, e se intanto si è
// cambiata pagina, chiuso il foglio di partenza o chiesto altro la risposta arriva tardi e non si apre niente.
let foglioChiesto = null;
let apertoAlle = -1000;   // quando si è aperto l'ultimo foglio
async function chiediFoglio(chiave, leggi, apri) {
  if (foglioChiesto && foglioChiesto.chiave === chiave) return;
  const dove = () => `${stato ? attiva : ""}|${posizione()}|${fogliAperti() ? fogliSotto.length + 1 : 0}`;
  const mio = foglioChiesto = { chiave, dove: dove() };
  try {
    const dati = await leggi();
    if (foglioChiesto === mio && mio.dove === dove()) apri(dati);
  } catch (e) { avviso(e.message); }
  if (foglioChiesto === mio) foglioChiesto = null;
}
// Il secondo di due tocchi veloci cade sul foglio appena salito: non deve né chiuderlo né aprire altro (dalla tastiera sì)
const doppioTocco = (ev) => ev.detail > 0 && performance.now() - apertoAlle < 300 && !!ev.target.closest("#foglio");
function rimettiFoglio(f) {
  $("#foglio").classList.remove("entra");
  $("#foglio-contenuto").replaceChildren(f.nodi);
  ({ graficati, partitaAperta, confrontoDa, prezzo, ricerca, ruoloRicerca, rosaRicerca, offerteRicerca, scambio, scambioRose, anteprimaScambio,
    rispostaScambio, partenzaScambio, latoScambio, ruoloScambio, tavolo } = f.memoria);
  $("#foglio-contenuto").querySelectorAll(".scorre, .tabellone").forEach((x, i) => { x.scrollLeft = f.lati[i] || 0; });
  $("#foglio-indietro").hidden = !fogliSotto.length;   // sta sopra il testo: se sparisce dopo, lo sposta
  nominaFoglio();
  $(".foglio-corpo").scrollTop = f.alto;
}
// Da un foglio si va a un'altra pagina: tornando indietro si ritrova il foglio (la rotazione no: si chiude con chiudiFoglio)
function lasciaFogli() {
  if (fogliAperti() && !rot) {
    copriFoglio();
    fogliLasciati = { stato, elenco: fogliSotto };
  }
  chiudiFoglio();
}
function riapriFogli(elenco) {
  fogliSotto = elenco.slice();
  mostraFoglio();
  rimettiFoglio(fogliSotto.pop());
  aggiornaIndietro();
}
function chiudiFoglio() {
  rot = null;   // DEC75: la rotazione non salvata si lascia solo dopo la conferma
  $("#foglio").hidden = true;
  document.body.classList.remove("foglio-aperto");
  SOTTO_IL_FOGLIO.forEach((x) => { $(x).inert = false; });
  if (primaDelFoglio && primaDelFoglio.isConnected) primaDelFoglio.focus({ preventScroll: true });
  primaDelFoglio = null;
  fogliSotto = [];
  aggiornaIndietro();
  if (inAttesa.length) setTimeout(prossimaFinestra);
}
// DEC139: le finestre che si aprono da sole (trofei, tetto, richieste) stanno in fila: la seconda quando si chiude la prima.
// Ognuna restituisce il suo contenuto, o niente se intanto non serve più
let inAttesa = [];
function prossimaFinestra() {
  while (stato && inAttesa.length && !fogliAperti()) {
    const html = inAttesa.shift()();
    if (html) apriFoglio(html);
  }
}
function finestra(f) {
  inAttesa.push(f);
  prossimaFinestra();
}
$("#foglio").addEventListener("click", async (ev) => {
  if (doppioTocco(ev)) return;
  if (ev.target.closest("[data-chiudi]") && (!rotazioneCambiata() || await abbandonaRotazione())) chiudiFoglio();
});

// ------------------------------------------------------------ conferma nello stile dell'app
// Al posto della finestra del browser, che su iPhone ha lo stile di iOS e in cima l'indirizzo del sito.
// Promette true o false; «Annulla», lo sfondo, Esc e Indietro dicono di no. pericolo: il bottone del sì in rosso.
let rispostaConferma = null;
function conferma({ titolo, testo = "", si = "Conferma", pericolo = false }) {
  if (rispostaConferma) rispostaConferma(false);
  $("#conferma-titolo").textContent = titolo;
  $("#conferma-testo").textContent = senzaDoppiPunti(testo);
  $("#conferma-testo").hidden = !testo;
  $("#conferma-si").textContent = si;
  $("#conferma-si").classList.toggle("rosso", pericolo);
  $("#conferma").hidden = false;
  document.body.classList.add("conferma-aperta");
  aggiornaIndietro();
  // con un controller A si preme anche due volte di fila: dove non si torna indietro parte da «Annulla»
  $(pericolo && conTasti ? "#conferma-no" : "#conferma-si").focus({ preventScroll: true });
  return new Promise((ok) => { rispostaConferma = ok; });
}
function rispondi(si) {
  if (!rispostaConferma) return;
  const ok = rispostaConferma;
  rispostaConferma = null;
  $("#conferma").hidden = true;
  document.body.classList.remove("conferma-aperta");
  aggiornaIndietro();
  ok(si);
}
$("#conferma").addEventListener("click", (ev) => {
  const b = ev.target.closest("[data-risposta]");
  if (b) rispondi(b.dataset.risposta === "si");
});

// ------------------------------------------------------------ DEC148: tastiera e controller
// Si gioca anche senza toccare: la croce sposta una selezione, un tasto conferma, uno torna indietro. Un controller che fa
// da tastiera (l'8BitDo Micro in modalità tastiera) manda tasti qualunque: ognuno sceglie i suoi in «Tasti e controller»,
// e quelli di partenza valgono sempre, se non servono ad altro. Chi tocca lo schermo non vede cambiare niente.
const COMANDI = [   // nome, che cosa fa, dove sta su un controller, tasto di partenza
  ["su", "Su", "sposta la selezione", "croce in su", "ArrowUp"],
  ["giu", "Giù", "sposta la selezione", "croce in giù", "ArrowDown"],
  ["sinistra", "Sinistra", "sposta la selezione e cambia i menu", "croce a sinistra", "ArrowLeft"],
  ["destra", "Destra", "sposta la selezione e cambia i menu", "croce a destra", "ArrowRight"],
  ["conferma", "Conferma", "tocca quello che è selezionato", "A", "Enter"],
  ["indietro", "Indietro", "torna alla schermata di prima", "B", "Escape"],
  ["prima", "Scheda precedente", "per esempio da Rosa a Ufficio", "L", "KeyQ"],
  ["dopo", "Scheda successiva", "per esempio da Ufficio a Rosa", "R", "KeyW"],
  ["scorriSu", "Scorri in su", "per leggere senza muovere la selezione", "L2", "PageUp"],
  ["scorriGiu", "Scorri in giù", "per leggere senza muovere la selezione", "R2", "PageDown"],
];
const CHIAVE_TASTI = "baa-tasti";   // {comando: codice del tasto}: sul dispositivo, vale per tutte le carriere
function leggiTasti() {
  try {
    const t = JSON.parse(localStorage.getItem(CHIAVE_TASTI)) || {};
    return Object.fromEntries(COMANDI.map(([k]) => [k, t[k]]).filter(([, c]) => c && typeof c === "string"));
  } catch (e) { return {}; }
}
function salvaTasti(t) {
  tasti = t;
  try {
    if (Object.keys(t).length) localStorage.setItem(CHIAVE_TASTI, JSON.stringify(t));
    else localStorage.removeItem(CHIAVE_TASTI);
  } catch (e) { /* senza localStorage valgono finché l'app è aperta */ }
}
let tasti = leggiTasti();      // solo quelli scelti dall'utente
let attesaTasto = null;        // {fila, i, nuovi, nota}: «Premi il tasto per…» aspetta un tasto
let conTasti = false;          // l'ultimo comando è arrivato da un tasto: la selezione si vede
let scelto = null;             // l'elemento selezionato
let toccato = null;            // {el}: l'ultimo tocco sullo schermo, da dove ripartono i tasti
let colonna = null;            // scendendo e salendo si resta sulla stessa colonna
let cambioTasti = null;        // {el, timer}: un menu cambiato con i tasti che non l'ha ancora detto alla pagina
let guardiano = null;          // guarda la pagina che si ridisegna, per ritrovare la selezione
let saltoAlle = -1000;         // quando la selezione è finita da sola su un'altra cosa
const scelti = new Map();      // schermata → l'ultima selezione: {el, chiave, n, r, y: quanto era scorsa, via: poi si è scorso altrove}

const codiceTasto = (ev) => (ev.code && ev.code !== "Unidentified" ? ev.code : ev.key.length === 1 ? ev.key.toUpperCase() : ev.key);   // non tutti i telefoni dicono il codice
const NOMI_TASTI = { ArrowUp: "↑", ArrowDown: "↓", ArrowLeft: "←", ArrowRight: "→", Enter: "Invio", NumpadEnter: "Invio (numeri)", Escape: "Esc", Space: "Spazio",
  PageUp: "Pag ↑", PageDown: "Pag ↓", Home: "Inizio", End: "Fine", Delete: "Canc" };
const nomeTasto = (c) => (!c ? "–" : NOMI_TASTI[c] || c.replace(/^(Key|Digit)(?=.$)/, "").replace(/^Numpad/, "Num "));
function tastoDi(k) {   // vuoto se il suo tasto di partenza adesso fa altro
  const base = COMANDI.find(([x]) => x === k)[4];
  return tasti[k] || (Object.values(tasti).includes(base) ? "" : base);
}
function comandoDi(ev) {
  const c = codiceTasto(ev);
  const suo = COMANDI.find(([k]) => tasti[k] === c) || COMANDI.find((x) => x[4] === (c === "NumpadEnter" ? "Enter" : c));
  return suo ? suo[0] : null;
}

// ---- che cosa si può selezionare, e dove. Quello che resta fermo sullo schermo (testata, barre) sta in zone a parte:
// conta come se fosse prima o dopo tutto il resto, non dove si trova mentre la pagina scorre
const TOCCABILI = 'button, summary, select, input:not([type="file"]), tr[tabindex], [data-punto]';
const FERMI = ".cima, .schede, .aggiorna, .barra-scambio, .testa-ferma, .foglio-chiudi, .foglio-indietro";
const daScrivere = (el) => !!el && el.matches && el.matches('input:not([type="checkbox"]):not([type="range"]):not([type="color"])');
const regolabile = (el) => el.matches('select, input[type="range"]');
function siVede(el) {
  if (el.disabled || !el.getClientRects().length) return false;
  for (let d = el.closest("details"); d; d = d.parentElement.closest("details")) {
    if (!d.open && !(el.tagName === "SUMMARY" && el.parentElement === d)) return false;
  }
  return true;
}
function zoneTasti() {
  const trova = (...dove) => dove.flatMap((x) => [...document.querySelectorAll(x)]).flatMap((x) => (x.matches(TOCCABILI) ? [x] : [...x.querySelectorAll(TOCCABILI)])).filter(siVede);
  if (confermaAperta()) return { cima: [], corpo: trova(".conferma-box"), fondo: [] };
  if (!fogliAperti()) return { cima: trova(".cima", "#aggiorna"), corpo: trova("#vista"), fondo: trova("#schede") };
  return { cima: trova("#foglio-indietro", ".foglio-chiudi", "#foglio-contenuto .testa-ferma"), fondo: trova("#foglio-contenuto .barra-scambio"),
    corpo: trova("#foglio-contenuto").filter((x) => !x.closest(FERMI)) };
}
// La parte che si legge, tra le cose ferme, e chi scorre
function finestraTasti() {
  const r = (x) => $(x).getBoundingClientRect(), c = (x) => { const el = $(`#foglio-contenuto ${x}`); return el && el.getBoundingClientRect(); };
  if (confermaAperta()) return { alto: r(".conferma-box").top, basso: r(".conferma-box").bottom, box: $(".conferma-box") };
  if (!fogliAperti()) return { alto: r(".cima").bottom, basso: $("#schede").hidden ? window.innerHeight : r("#schede").top, box: document.scrollingElement };
  const corpo = r(".foglio-corpo"), testa = c(".testa-ferma"), barra = c(".barra-scambio");
  return { alto: Math.max(corpo.top + 44, testa ? testa.bottom : 0), basso: Math.min(corpo.bottom, barra ? barra.top : corpo.bottom), box: $(".foglio-corpo") };
}
const siLegge = (el, f) => { const r = el.getBoundingClientRect(); return r.bottom > f.alto + 4 && r.top < f.basso - 4; };

// ---- il più vicino in una direzione. Su e giù vanno alla prima riga che si incontra e, lì dentro, a chi è più vicino alla
// colonna x: così nessuna riga si salta e il resto della riga si raggiunge di lato. voci: [{el, r}], r come getBoundingClientRect
const SFIORA = 4;   // px: due righe che si toccano appena restano due righe
function piuVicino(da, voci, verso, x = da.left) {
  const min = (xs, f) => xs.reduce((m, v) => (m && f(m) <= f(v) ? m : v), null);
  const insieme = (a, b) => Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top), alta = (r) => r.bottom - r.top;
  if (verso === "su" || verso === "giu") {
    const giu = verso === "giu";
    const oltre = voci.filter(({ r }) => (giu ? r.top >= da.bottom - SFIORA && r.bottom > da.bottom : r.bottom <= da.top + SFIORA && r.top < da.top));
    const prima = min(oltre, ({ r }) => (giu ? r.top : -r.bottom));
    return prima && min(oltre.filter(({ r }) => r === prima.r || insieme(r, prima.r) > Math.min(alta(r), alta(prima.r)) / 2),
      ({ r }) => (x < r.left ? r.left - x : x > r.right ? x - r.right : 0));
  }
  const destra = verso === "destra", mezzo = (r) => (r.top + r.bottom) / 2;
  const accanto = voci.filter(({ r }) => (destra ? r.left >= da.right - SFIORA && r.right > da.right : r.right <= da.left + SFIORA && r.left < da.left)
    && insieme(r, da) > Math.min(alta(r), alta(da)) * 0.3);
  return min(accanto, ({ r }) => (destra ? r.left - da.right : da.left - r.right) + Math.abs(mezzo(r) - mezzo(da)) / 100);
}

// ---- la selezione. Dopo un'azione la pagina si ridisegna: si ritrova la stessa cosa, o la più vicina a dov'era
const schermata = () => (confermaAperta() ? "conferma" : fogliAperti() ? `foglio${fogliSotto.length}` : stato ? disegnata : "copertina");
function chiaveDi(el) {
  const nome = el.tagName === "SUMMARY" ? ($("h3", el) || el).textContent : el.id || Object.keys(el.dataset).length ? "" : el.textContent;
  return [el.tagName, el.id, JSON.stringify(el.dataset), nome.trim()].join("|");
}
const tutteLe = (z) => [...z.corpo, ...z.cima, ...z.fondo];
function scegli(el, { x = null, ferma = false } = {}) {
  if (scelto && scelto !== el) scelto.classList.remove("scelto");
  scelto = el;
  colonna = x;
  el.classList.add("scelto");
  // Su iPhone un menu o un campo che prende il focus apre il suo selettore o la tastiera: quelli si segnano soltanto
  if (el.matches("select") || daScrivere(el) || !el.focus) { if (document.activeElement) document.activeElement.blur(); }
  else el.focus({ preventScroll: true });
  if (!ferma) mostraScelto(el);
  const chiave = chiaveDi(el);
  if (!el.closest(".schede")) scelti.set(schermata(), {   // la barra è di tutte le pagine: ognuna ricorda solo cose sue
    el, chiave, n: tutteLe(zoneTasti()).filter((y) => chiaveDi(y) === chiave).indexOf(el), r: el.getBoundingClientRect(),
    y: finestraTasti().box.scrollTop });
  if (el.dataset.punto) mostraPunto({ target: el });
}
function mostraScelto(el) {
  const r = el.getBoundingClientRect(), f = finestraTasti(), aria = 40;
  if (!el.closest(FERMI)) {
    const alto = f.alto + aria, basso = f.basso - aria;
    const dy = r.top < alto || r.bottom - r.top > basso - alto ? r.top - alto : r.bottom > basso ? r.bottom - basso : 0;
    if (dy) scorriTasti(f, dy);
  }
  const largo = el.tagName !== "TR" && el.closest(".scorre");
  if (!largo) return;
  const l = largo.getBoundingClientRect(), ferma = $(".fisso", largo), da = l.left + (ferma ? ferma.offsetWidth : 0);
  if (r.left < da) largo.scrollLeft += r.left - da - 10;
  else if (r.right > l.right) largo.scrollLeft += r.right - l.right + 10;
}
function scorriTasti(f, dy, piano = false) {
  mossa = true;   // DEC104: chi ha scorso resta dov'è, anche se arrivano altri elenchi
  const p = scelti.get(schermata());
  if (p) p.via = true;
  f.box.scrollBy({ top: dy, behavior: piano ? "smooth" : "instant" });
}
function scegliPrimo(z = zoneTasti()) {
  const f = finestraTasti(), el = z.corpo.find((x) => siLegge(x, f)) || tutteLe(z)[0];
  if (el) scegli(el, { ferma: siLegge(el, f) });
}
// L'elemento su cui vale il prossimo comando: quello selezionato, o quello raggiunto con Tab o con un tocco. Chi ha toccato
// una scheda o la freccia vuole la pagina che si è aperta: si riparte da quello che si vede
function attuale(z) {
  const tutte = tutteLe(z), a = document.activeElement;
  if (confermaAperta() && tutte.includes(a)) return a;
  if (!conTasti && toccato) return [toccato.el, a].find((x) => tutte.includes(x) && !x.closest(FERMI)) || null;
  return [conTasti && scelto, a].find((x) => tutte.includes(x)) || null;
}
function ritrovaScelto() {
  if (!conTasti || !opzioni || !$("#attesa").hidden || daScrivere(document.activeElement)) return;
  if (attesaTasto && nelFoglio("#tasti")) return;   // il prossimo tasto è quello da scegliere: non c'è niente da premere
  const z = zoneTasti(), tutte = tutteLe(z), f = finestraTasti(), prima = scelti.get(schermata());
  if (!tutte.length || (tutte.includes(scelto) && !confermaAperta())) return;
  if (confermaAperta() && tutte.includes(document.activeElement)) {
    if (scelto === document.activeElement) return;
    saltoAlle = performance.now();
    return scegli(document.activeElement, { ferma: true });
  }
  const uguali = prima ? tutte.filter((x) => chiaveDi(x) === prima.chiave) : [], legge = (x) => x.closest(FERMI) || siLegge(x, f);
  const suoi = prima ? [prima.el, uguali[prima.n], uguali[0]].filter((x) => tutte.includes(x)) : [], suo = suoi.find(legge);
  if (suo) return scegli(suo, { ferma: true });
  const saltata = prima && prima.y > 5 && f.box.scrollTop <= 5;   // si riparte dall'alto: è cambiata la fase
  if (suoi.length && !saltata && (prima.el === scelto || !prima.via)) {   // «Gioca» resta «Gioca», anche se sopra è comparsa una proposta
    const { via } = prima;
    scegli(suoi[0], { ferma: via });
    if (via) scelti.get(schermata()).via = true;
    return;
  }
  saltoAlle = performance.now();
  const lontano = (x) => { const r = x.getBoundingClientRect(); return Math.abs(r.top - prima.r.top) * 2 + Math.abs(r.left - prima.r.left); };
  const vicino = prima && !saltata && z.corpo.filter(legge).reduce((m, x) => (m && lontano(m) <= lontano(x) ? m : x), null);
  if (vicino) scegli(vicino, { ferma: true });
  else scegliPrimo(z);
}
function usaTasti(si) {
  if (conTasti !== si) document.body.classList.toggle("tasti", si);
  conTasti = si;
  if (!si || guardiano) return;
  let presto = false;   // tanti cambi insieme, una ricerca sola
  guardiano = new MutationObserver(() => {
    if (presto || !conTasti) return;
    presto = true;
    setTimeout(() => { presto = false; ritrovaScelto(); }, 20);
  });
  guardiano.observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ["hidden", "open"] });
}

// ---- i comandi
const linea = (y, x) => ({ top: y, bottom: y, left: x, right: x });
function muovi(verso, el, z) {
  const f = finestraTasti(), dove = ["corpo", "cima", "fondo"].find((k) => z[k].includes(el));
  const voci = (k) => z[k].map((x) => ({ el: x, r: x.getBoundingClientRect() }));
  const r = el.getBoundingClientRect(), fuori = dove === "corpo" && !siLegge(el, f);
  const vicino = (lato) => piuVicino(r, voci(dove), lato);
  if (verso === "sinistra" || verso === "destra") {
    if (fuori) return scegliPrimo(z);
    const di = verso === "destra" ? 1 : -1;
    if (regolabile(el)) return regola(el, di);
    const v = vicino(verso);
    if (v) return scegli(v.el);
    const largo = el.closest(".scorre");
    if (largo) largo.scrollBy({ left: di * largo.clientWidth * 0.6, behavior: "smooth" });
    return;
  }
  const giu = verso === "giu", x = colonna ?? r.left + Math.min(20, (r.right - r.left) / 2);
  if (regolabile(el) && !fuori) {   // sinistra e destra lo cambiano: a chi gli sta accanto si va con su e giù
    const v = vicino(giu ? "destra" : "sinistra");
    if (v) return scegli(v.el);
  }
  // chi ha scorso altrove riparte da quello che vede
  const v = piuVicino(fuori ? linea(giu ? f.alto : f.basso, x) : r, voci(dove), verso, x), alta = f.basso - f.alto;
  if (dove === "corpo") {
    const resto = giu ? f.box.scrollHeight - f.box.clientHeight - f.box.scrollTop : f.box.scrollTop;
    const lontano = v && (giu ? v.r.top - f.basso : f.alto - v.r.bottom) > alta / 2;
    // un testo lungo in mezzo, o in fondo, si legge prima di saltare al prossimo bottone
    if ((lontano || !v) && resto > 60) return scorriTasti(f, (giu ? 1 : -1) * Math.min(resto, alta * 0.6));
    if (!v && resto > 0) scorriTasti(f, giu ? resto : -resto);
  }
  if (v) return scegli(v.el, { x });
  const ordine = ["cima", "corpo", "fondo"], dopo = giu ? ordine.slice(ordine.indexOf(dove) + 1) : ordine.slice(0, ordine.indexOf(dove)).reverse();
  const altra = dopo.find((k) => z[k].length);
  if (!altra) return;
  if (altra === "fondo" && !fogliAperti()) return scegli($("#schede .attiva"));
  const da = altra === "corpo" ? (giu ? f.alto : f.basso) : giu ? -1e6 : 1e6;
  const w = piuVicino(linea(da, x), voci(altra), verso, x);
  if (w) scegli(w.el, { x });
}
// Un menu mostra subito la scelta nuova; la pagina la viene a sapere quando ci si ferma, così per arrivare in fondo a un
// elenco di club non si aprono tutti
function regola(el, di) {
  if (el.matches("select")) {
    let i = el.selectedIndex + di;
    while (el.options[i] && el.options[i].disabled) i += di;
    if (!el.options[i]) return;
    el.selectedIndex = i;
  } else {
    const prima = el.value;
    el.value = Number(el.value) + di * (Number(el.step) || 1);
    if (el.value === prima) return;
    el.dispatchEvent(new Event("input", { bubbles: true }));
  }
  if (cambioTasti) clearTimeout(cambioTasti.timer);
  cambioTasti = { el, timer: setTimeout(consegnaCambio, 450) };
}
function consegnaCambio() {
  if (!cambioTasti) return;
  const { el, timer } = cambioTasti;
  clearTimeout(timer);
  cambioTasti = null;
  if (!el.isConnected) return;
  el.dispatchEvent(new Event("change", { bubbles: true }));
  ritrovaScelto();
}
function premi(el, ev) {
  if (daScrivere(el)) {   // con un controller che manda lettere non si potrebbe più uscire dal campo
    if (ev.key.length === 1) avviso("Per scrivere tocca il campo", true);
    else el.focus();
  } else if (regolabile(el)) avviso("Cambialo con sinistra e destra", true);
  else el.click();
}
function cambiaScheda(di) {
  if (!stato || fogliAperti() || confermaAperta()) return;
  const b = [...document.querySelectorAll("#schede button")], nuova = b[(b.findIndex((x) => x.dataset.scheda === scheda) + di + b.length) % b.length];
  if (b.includes(scelto)) scegli(nuova);
  nuova.click();
}
// Un tasto con un comando. Risponde false se il tasto deve fare quello che fa di solito
function esegui(c, ev) {
  if (!opzioni) return false;
  if (!$("#attesa").hidden) return true;   // mentre il motore lavora si resta dove si è
  if (daScrivere(document.activeElement)) {   // si sta scrivendo: dal campo si esce con su, giù o Esc
    if (ev.key.length === 1 || !["su", "giu", "indietro"].includes(c)) return false;
    usaTasti(true);
    scegli(document.activeElement, { ferma: true });
    if (c === "indietro") return true;
  }
  if (ev.repeat && ["conferma", "indietro", "prima", "dopo"].includes(c)) return true;   // tenuto premuto vale una volta
  if (cambioTasti && !(cambioTasti.el === scelto && ["sinistra", "destra"].includes(c))) consegnaCambio();
  const z = zoneTasti(), el = attuale(z), siVedeva = conTasti || el === document.activeElement;
  usaTasti(true);
  if (el && el !== scelto) scegli(el, { ferma: true });   // si riparte da qui anche se in quella direzione non c'è niente
  if (c === "indietro") indietro();
  else if (c === "prima" || c === "dopo") cambiaScheda(c === "dopo" ? 1 : -1);
  else if (c === "scorriSu" || c === "scorriGiu") {
    const f = finestraTasti();
    scorriTasti(f, (c === "scorriGiu" ? 0.7 : -0.7) * (f.basso - f.alto), !ev.repeat);
  } else if (!el) scegliPrimo(z);
  else if (c !== "conferma") muovi(c, el, z);
  // A premuto più volte di fila: se la selezione è passata da sola su un'altra cosa («Accetta», dov'era «Gioca»), ci vuole una pausa
  else if (performance.now() - saltoAlle < 500) saltoAlle = performance.now();
  // e non si preme mai qualcosa che non si vede: prima lo si mostra
  else if (siVedeva && (el.closest(FERMI) || siLegge(el, finestraTasti()))) premi(el, ev);
  else scegliPrimo(z);
  return true;
}
document.addEventListener("keydown", (ev) => {
  if (attesaTasto && nelFoglio("#tasti") && !confermaAperta()) return assegnaTasto(ev);
  attesaTasto = null;
  if (ev.defaultPrevented || ev.isComposing || ev.ctrlKey || ev.metaKey || ev.altKey) return;
  const c = comandoDi(ev);
  if (!c && ev.key === "Tab") return dimentica(null);
  if (c && esegui(c, ev)) ev.preventDefault();
  else if (!c && ev.key === " " && ev.target.matches && ev.target.matches("tr[tabindex]")) {   // lo spazio tocca anche le righe delle tabelle
    ev.preventDefault();
    ev.target.click();
  }
});
// Chi tocca, o si sposta con Tab, non vede la selezione
function dimentica(tocco) {
  usaTasti(false);
  if (scelto) scelto.classList.remove("scelto");
  scelto = null;
  toccato = tocco;
}
document.addEventListener("pointerdown", (ev) => dimentica({ el: ev.target.closest ? ev.target.closest(TOCCABILI) : null }), true);

// ---- «Tasti e controller»: quale tasto fa che cosa
function htmlTasti() {
  const a = attesaTasto, [, nome, , esempio] = a ? COMANDI.find(([k]) => k === a.fila[a.i]) : [];
  const attesa = a ? `<div class="carta in-evidenza"><h3>Premi il tasto per: ${nome}</h3>
    <p class="piccolo" role="status">Su un controller: ${esempio}.${a.fila.length > 1 ? ` Tasto ${a.i + 1} di ${a.fila.length}.` : ""}</p>${a.nota ? `<p class="piccolo t-rossa">${esc(a.nota)}</p>` : ""}
    <div class="bottoni">${a.fila.length > 1 ? '<button class="bottone secondario piccolo" data-azione="tasto-salta">Salta</button>' : ""}<button class="bottone secondario piccolo" data-azione="tasto-annulla">Annulla</button></div></div>`
    : `<div class="carta"><p class="piccolo">Puoi giocare con una tastiera, o con un controller che fa da tastiera, come l'8BitDo Micro: mettilo in modalità tastiera e collegalo con il Bluetooth.</p>
    <p class="piccolo">Tocca «Assegna tutti» e premi i tasti uno alla volta, o tocca una riga per cambiarne uno solo.</p>
    <div class="bottoni"><button class="bottone" data-azione="tasti-tutti">Assegna tutti</button>${Object.keys(tasti).length ? '<button class="bottone secondario" data-azione="tasti-partenza">Tasti di partenza</button>' : ""}</div></div>`;
  return `${attesa}<div class="carta"><h3>I tuoi tasti</h3><div class="lista">${COMANDI.map(([k, n, cosa]) =>
    `<button class="voce${a && a.fila[a.i] === k ? " mia" : ""}" data-azione="tasto-scegli" data-voce="${k}"><div class="corpo"><div class="nome">${n}</div><div class="dett">${cosa}</div></div>
      <kbd>${esc(nomeTasto((a && a.nuovi[k]) || tastoDi(k)))}</kbd></button>`).join("")}</div></div>
    <p class="tenue piccolo">I menu si cambiano con sinistra e destra. Per scrivere un nome o una cifra tocca il campo: con una tastiera o un controller collegati il telefono può nascondere la sua tastiera, quindi forse devi spegnerli. I tasti si ricordano su questo dispositivo; le frecce, Invio ed Esc funzionano sempre, se non li usi per altro.</p>`;
}
function ridisegnaTasti() {
  if (!nelFoglio("#tasti")) return;
  $("#tasti").innerHTML = htmlTasti();
  if (attesaTasto) $(".foglio-corpo").scrollTop = 0;
}
function apriTasti() {
  attesaTasto = null;
  apriFoglio(`<h2>Tasti e controller</h2><div id="tasti">${htmlTasti()}</div>`);
}
function aspettaTasto(fila) {
  attesaTasto = { fila, i: 0, nuovi: {}, nota: "" };
  ridisegnaTasti();
}
function prossimoTasto() {
  const a = attesaTasto;
  if (a.i < a.fila.length - 1) Object.assign(a, { i: a.i + 1, nota: "" });
  else {
    attesaTasto = null;
    if (Object.keys(a.nuovi).length) {
      salvaTasti(a.fila.length > 1 ? a.nuovi : { ...tasti, ...a.nuovi });
      avviso("Tasti salvati", true);
    }
  }
  ridisegnaTasti();
}
function assegnaTasto(ev) {
  ev.preventDefault();
  if (ev.repeat) return;
  if (["Shift", "Control", "Alt", "Meta", "AltGraph", "CapsLock", "Unidentified", "Dead"].includes(ev.key)) {
    attesaTasto.nota = "Questo tasto da solo non si può usare: premine un altro.";
    return ridisegnaTasti();
  }
  const a = attesaTasto, k = a.fila[a.i], c = codiceTasto(ev), altro = COMANDI.find(([x]) => x !== k && (a.fila.length > 1 ? a.nuovi[x] : tastoDi(x)) === c);
  if (altro && a.fila.length > 1) {
    a.nota = `${nomeTasto(c)} è già il tasto di «${altro[1]}»: premine un altro.`;
    return ridisegnaTasti();
  }
  if (altro) {   // uno solo: i due comandi si scambiano il tasto
    const { [altro[0]]: _, ...restano } = tasti, era = tastoDi(k);
    tasti = era ? { ...restano, [altro[0]]: era } : restano;
  }
  a.nuovi[k] = c;
  prossimoTasto();
}

// iPhone: con un foglio o una conferma aperti la pagina sotto non deve scorrere. Safari non sempre rispetta
// overflow: hidden sul body, e un trascinamento che parte dallo sfondo, o da un foglio troppo corto per scorrere,
// muove la pagina sotto: lì il trascinamento si ferma. Dentro un foglio lungo scorre il foglio; le tabelle larghe
// (.scorre) scorrono di lato.
document.addEventListener("touchmove", (ev) => {
  if (!fogliAperti() && !confermaAperta()) return;
  const corpo = !confermaAperta() && ev.target.closest(".foglio-corpo");
  const scorre = corpo && (corpo.scrollHeight > corpo.clientHeight + 1 || ev.target.closest(".scorre"));
  if (!scorre && ev.cancelable) ev.preventDefault();
}, { passive: false });

// ------------------------------------------------------------ salvataggio sul dispositivo
// DEC117: se un salvataggio non riesce si va avanti in memoria, e una striscia rossa lo dice finché uno riesce
let nonSalvata = null;   // perché le ultime scelte non sono salvate; null se lo sono
function segnaSalvataggio(motivo) {
  nonSalvata = motivo;
  $("#non-salvata").hidden = !motivo;
  if (motivo) $("#non-salvata-testo").textContent = `Le ultime scelte non sono salvate: ${motivo}. Se chiudi l'app si perdono.`;
}
async function riprovaSalvataggio() {
  try {
    carriere = await chiama("salva", {}, "Salvo la carriera…");
    if (!stato) rifaiCarriere();
    if (nonSalvata) avviso("Ancora non riesce: esporta una copia o elimina una carriera che non ti serve");
    else avviso("Carriera salvata", true);
  } catch (e) { avviso(e.message); }
}
// Prima di aprire un'altra carriera o ricaricare l'app: quello che non è salvato si perderebbe
const lasciaNonSalvata = async () => !nonSalvata || conferma({ titolo: "Lasciare la carriera aperta?", si: "Lascia", pericolo: true,
  testo: "Le ultime scelte non sono salvate e si perdono. Se vuoi tenerle, annulla e tocca prima «Esporta»." });
// Chi chiude la scheda: qui può chiedere solo il browser
window.addEventListener("beforeunload", (ev) => { if (nonSalvata) ev.preventDefault(); });
// Tornando all'app si controlla che la carriera non sia andata avanti in un'altra scheda
document.addEventListener("visibilitychange", () => {
  if (document.visibilityState === "visible" && stato) chiama("allinea").catch((e) => avviso(e.message));
});

let conservazioneChiesta = false;
// Al primo tocco chiede al browser di non cancellare i dati quando manca spazio
async function chiediConservazione() {
  if (conservazioneChiesta) return;
  conservazioneChiesta = true;
  try {
    if (navigator.storage && navigator.storage.persist && !(await navigator.storage.persisted())) await navigator.storage.persist();
  } catch (e) { /* non supportato: resta il salvataggio normale */ }
}

// iPhone o iPad con l'app aperta da Safari invece che dall'icona sulla schermata Home
function iosDaSafari() {
  const ios = /iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  return ios && !navigator.standalone && !matchMedia("(display-mode: standalone)").matches;
}

// L'ultima copia esportata di ogni carriera: {chiave: {quando, club, stagione}}. Prima di DEC42 c'era una sola carriera,
// con la chiave «carriera», e il valore era direttamente {quando, club, stagione}.
const CHIAVE_COPIA = "baa-ultima-copia";
function copie() {
  try {
    const c = JSON.parse(localStorage.getItem(CHIAVE_COPIA)) || {};
    return c.quando ? { carriera: c } : c;
  } catch (e) { return {}; }
}
function ricordaCopia(k, valore) {
  const c = copie();
  if (valore) c[k] = valore;
  else delete c[k];
  try { localStorage.setItem(CHIAVE_COPIA, JSON.stringify(c)); } catch (e) { /* senza localStorage non si ricorda la data */ }
}
function testoCopia(k = attiva) {
  const c = copie()[k];
  return c ? `Ultima copia esportata il ${dataBreve(c.quando)}.` : "Non hai ancora esportato una copia di questa carriera.";
}
const nuovaChiave = () => `c-${Date.now().toString(36)}`;

function giornoDiOggi() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

async function esporta(el) {
  const k = (el && el.dataset.id) || attiva;
  try {
    const dati = await chiama("esporta", { carriera: k }, "Preparo la copia…");
    const voce = carriere.find((c) => c.carriera === k);
    const chi = stato && k === attiva ? { club: stato.club.nome, stagione: stato.stagione } : voce;
    const nome = chi ? `${chi.club.normalize("NFD").replace(/[^A-Za-z0-9]+/g, "-").replace(/^-|-$/g, "").toLowerCase()}-` : "";
    const url = URL.createObjectURL(new Blob([dati], { type: "application/octet-stream" }));
    const a = Object.assign(document.createElement("a"), { href: url, download: `basketball-all-along-${nome}${giornoDiOggi()}.baa` });
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 5000);
    ricordaCopia(k, { quando: Date.now(), club: chi ? chi.club : "", stagione: chi ? chi.stagione : "" });
    document.querySelectorAll(".ultima-copia").forEach((x) => { if (x.dataset.id === k) x.innerHTML = testoCopia(k); });
    avviso("Copia esportata", true);
  } catch (e) { avviso(e.message); }
}

const FILE_MASSIMO = 64 * 1024 * 1024;   // una carriera esportata pesa pochi megabyte (DEC119)
// DEC42: un file importato diventa una carriera in più, accanto alle altre. Lo apre solo il lettore di salvataggio.py
async function importa() {
  if (nonSalvata && !(await lasciaNonSalvata())) return;   // senza attese inutili: Safari apre i file solo subito dopo il tocco
  const input = $("#file-importa");
  input.onchange = async () => {
    const file = input.files[0];
    input.value = "";
    if (!file) return;
    if (file.size > FILE_MASSIMO) return avviso("Questo file è troppo grande per essere una carriera");
    const dati = new Uint8Array(await file.arrayBuffer());
    if (await apriCarriera(nuovaChiave(), "importa", { dati }, "Importo la carriera…")) avviso("Carriera importata", true);
  };
  input.click();
}

async function continua(el) {
  const k = el.dataset.id;
  if (k !== attiva && !(await lasciaNonSalvata())) return;
  await apriCarriera(k, "carica", {}, "Carico la carriera…");
}

// Apre una carriera salvata, importata o nuova. La chiave cambia prima di disegnare: la usano le scelte ancora da
// confermare (rinunce, provini, voti…) e la data dell'ultima copia. Se non si apre torna quella di prima.
async function apriCarriera(k, cmd, args, messaggio) {
  const prima = attiva;
  scheda = "ufficio";
  if (k !== prima) azzeraPagina();
  attiva = k;
  const s = await azione(cmd, { ...args, carriera: k }, messaggio);
  if (!s) attiva = prima;
  return s;
}

// Filtri, bozze e ultime letture sono di una carriera sola: aprendone un'altra tornano com'erano all'avvio
function azzeraPagina() {
  filtro = { pos: "", testo: "", ordine: "stima", stagione: "" };
  ultimoElenco = "";
  durata = null;
  colloquio = null;
  espansioneAperta = null;
  rinnovo = null;
  ripresa = null;
  inAttesa = [];
  graficati = [];
  confrontoDa = null;
  partitaAperta = null;
  rosaClub = null;
  rosaMostrata = null;
  contromosse = null;
  sch = null;
  scambio = { club: null, dai: [], ricevi: [], crDai: "", crRicevi: "" };
  scambioRose = null;
  latoScambio = "ricevi";
  ruoloScambio = "";
  anteprimaScambio = null;
  rispostaScambio = null;
  partenzaScambio = null;
  ricerca = [];
  ruoloRicerca = "";
  rosaRicerca = null;
  offerteRicerca = null;
  prezzo = null;
  tavolo = null;
  sceltaSquadre = { voce: "netto", competizione: "regular" };
  sceltaGiocatori = PRIMI_GIOCATORI();
  giocatoriVisti = null;
  matricole = new Set();   // la R si rifà da sola con lo stato della carriera nuova
  matricoleDi = null;
  giornataRisultati = clubRisultati = null;
  sceltaGrafici = { vista: "squadra", rivale: null, voce: "punti" };
  sezioneLega = "classifica";
  vistaClassifica = "vittorie";
  vistaDraft = "giovani";
  vistaStelle = "partita";
  sceltaLeader = { statistica: "punti", competizione: "regular", ordine: "media" };
  stagionePremi = "";
  stagioneRitiri = "";
  pareri = {};
  sezioneAlbo = "record";
  sceltaAlbo = { tipo: "gara" };
  alboVisto = null;
  calMese = null;
  calScelta = null;
  calDati = null;
  calAppena = null;
  sezioneMercato = "cerca";
  filtroMercato = { ruolo: "", pos: "", eta_max: "", stima_min: "", club: "", prezzo_max: "", testo: "", ordine: "stima", stagione: "" };
  ordineRosa = { ordine: "posizione", stagione: "" };
  ordineClasse = { ordine: "stima", stagione: "" };
  filtroMovimenti = { club: "", stagione: "", tipo: "" };
  clubStipendi = "";
  vistaStoria = false;
}

async function elimina(el) {
  const v = carriere.find((c) => c.carriera === el.dataset.id);
  if (!v || !(await conferma({ titolo: `Eliminare la carriera di ${v.club}?`, si: "Elimina", pericolo: true,
    testo: `È alla stagione ${v.stagione}. Non si potrà più recuperare: se vuoi tenerla, annulla e tocca prima «Esporta».` }))) return;
  try {
    carriere = await chiama("cancella", { carriera: v.carriera }, "Elimino la carriera…");
    ricordaCopia(v.carriera, null);
    rifaiCarriere();
    avviso("Carriera eliminata", true);
  } catch (e) { avviso(e.message); }
}

async function menuIniziale() {
  calma = false;
  try { carriere = await chiama("info", {}, "Un momento…"); } catch (e) { avviso(e.message); }
  stato = null;
  chiudiFoglio();
  disegna();
  inCima();
}

// ------------------------------------------------------------ DEC159: il pallone in 3D
// Una sfera disegnata punto per punto, senza immagini né librerie. Per ogni punto luce, riflesso e profondità non cambiano
// mai: si calcolano una volta (fattezze) e a ogni giro si cerca soltanto dove cadono le cuciture e i puntini della pelle.
const ASSE = 0.2;      // quanto pende l'asse su cui gira
const PUNTINI = Float32Array.from({ length: 2048 }, (_, i) => Math.sin((i / 1023.5 - 1) * 120));
// Con «da» e «a» prepara soltanto quelle righe
function fattezze(lato, da = 0, a = lato) {
  const r = lato / 2, ca = Math.cos(ASSE), sa = Math.sin(ASSE), colonna = () => new Float32Array(lato * (a - da));
  const f = { lato, n: 0, img: new ImageData(lato, a - da), dove: new Int32Array(lato * (a - da)), x: colonna(), y: colonna(), z: colonna(), forte: colonna(), lucido: colonna() };
  for (let j = da; j < a; j += 1) for (let k = 0; k < lato; k += 1) {
    const x = (k + 0.5 - r) / (r - 0.5), y = (j + 0.5 - r) / (r - 0.5), q = x * x + y * y;
    if (q >= 1) continue;
    const z = Math.sqrt(1 - q), luce = Math.max(0, -0.45 * x - 0.62 * y + 0.64 * z), l4 = luce ** 4, n = f.n++;
    f.dove[n] = ((j - da) * lato + k) * 4;
    f.x[n] = x * ca - y * sa; f.y[n] = x * sa + y * ca; f.z[n] = z;
    f.forte[n] = 0.3 + 0.84 * luce + 0.12 * (1 - z);
    f.lucido[n] = 85 * l4 * l4 * l4 * l4 * l4;
    f.img.data[f.dove[n] + 3] = 255 * Math.min(1, (1 - Math.sqrt(q)) * r);   // il bordo sfuma
  }
  return f;
}
// gira è l'angolo intorno all'asse, alza quanto lo si guarda da sopra
function disegnaPallone(f, gira, alza) {
  const d = f.img.data, cg = Math.cos(gira), sg = Math.sin(gira), ca = Math.cos(alza), sa = Math.sin(alza);
  for (let n = 0; n < f.n; n += 1) {
    const x = f.x[n], y = f.y[n], z = f.z[n], forte = f.forte[n], i = f.dove[n];
    const b = y * ca - z * sa, z1 = y * sa + z * ca, a = x * cg + z1 * sg, c = z1 * cg - x * sg;
    // le cuciture: due cerchi massimi e due ovali ai lati; quanto è lontana la più vicina
    const cucitura = Math.min(Math.abs(a), Math.abs(b), Math.abs(Math.abs(a) - 0.56 - 0.42 * b * b));
    if (cucitura > 0.029) {
      const pelle = f.lucido[n] + 10 * PUNTINI[((a + 1) * 1023) | 0] * PUNTINI[((b + 1) * 1023) | 0] * PUNTINI[((c + 1) * 1023) | 0];
      d[i] = 236 * forte + pelle; d[i + 1] = 98 * forte + pelle; d[i + 2] = 24 * forte + pelle;
    } else {
      const nero = Math.min(1, (0.029 - cucitura) / 0.012);
      d[i] = (236 - 210 * nero) * forte; d[i + 1] = (98 - 78 * nero) * forte; d[i + 2] = (24 - 9 * nero) * forte;
    }
  }
}
const POSA = -0.55, VISTA = 0.3, STRISCE = 16;
const fitto = (tela, massimo) => Math.max(1, Math.min(massimo, Math.round((tela.clientWidth || 112) * (window.devicePixelRatio || 1))));
function stampa(tela, f, gira = POSA, alza = VISTA) {
  if (tela.width !== f.lato) tela.width = tela.height = f.lato;
  disegnaPallone(f, gira, alza);
  tela.getContext("2d").putImageData(f.img, 0, 0);
}
const prossimaImmagine = () => new Promise((ok) => requestAnimationFrame(ok));
// Il pallone fermo, nitido quanto lo schermo: si prepara a strisce, una per immagine, così la pagina non si blocca mai, e
// compare tutto insieme. Se intanto riparte («ancora» dice di no) si lascia perdere
async function ritrai(tela, gira = POSA, alza = VISTA, ancora = () => tela.isConnected) {
  const lato = fitto(tela, 400), foglio = document.createElement("canvas"), alta = Math.ceil(lato / STRISCE);
  foglio.width = foglio.height = lato;
  for (let da = 0; da < lato; da += alta) {
    if (da) await prossimaImmagine();
    if (!ancora()) return;
    const f = fattezze(lato, da, Math.min(lato, da + alta));
    disegnaPallone(f, gira, alza);
    foglio.getContext("2d").putImageData(f.img, 0, da);
  }
  tela.width = tela.height = lato;
  tela.getContext("2d").drawImage(foglio, 0, 0);
}
// Nella copertina arriva girando e si ferma; poi gira con il dito, e un tocco gli dà una spinta. Da fermo non costa niente:
// non c'è nessun disegno da rifare. Mentre gira è meno fitto: quanto, lo decide la velocità del telefono
const ATTRITO = 2.1, SPINTA = 10;        // al secondo; radianti al secondo
const PROVE = 8, TEMPO_DISEGNO = 4;      // dopo 8 disegni la finezza si adatta, per restare intorno a 4 millisecondi l'uno
function animaPallone() {
  const tela = $("#pallone");
  if (!tela || !inRilievo()) return;
  const calmo = matchMedia("(prefers-reduced-motion: reduce)").matches;
  let inMoto = fattezze(fitto(tela, 120)), disegni = 0, spesa = 0;
  let gira = POSA, alza = VISTA, corsa = 0, prima = 0, chiesto = 0, dito = null, giro = 0;
  const disegna = () => {
    const inizio = performance.now();
    stampa(tela, inMoto, gira, alza);
    spesa += performance.now() - inizio;
    disegni += 1;
    if (disegni === PROVE) inMoto = fattezze(fitto(tela, Math.round(Math.max(96, Math.min(260, inMoto.lato * Math.sqrt((TEMPO_DISEGNO * PROVE) / Math.max(spesa, 1)))))));
  };
  const passo = (ora) => {
    chiesto = 0;
    if (!tela.isConnected || !inRilievo()) return;
    // il conto è esatto: con poche immagini al secondo fa lo stesso giro e si ferma nello stesso punto
    const resta = Math.exp(-ATTRITO * Math.max(0, ora - prima) / 1000);
    prima = ora;
    if (!dito) { gira += (corsa * (1 - resta)) / ATTRITO; corsa *= resta; }
    disegna();
    if (dito) return;
    if (Math.abs(corsa) > 0.04) return avanti();
    corsa = 0;
    const mio = giro;
    ritrai(tela, gira, alza, () => tela.isConnected && mio === giro);
  };
  function avanti() {
    giro += 1;
    if (!chiesto) chiesto = requestAnimationFrame(passo);
  }
  const lancia = (v) => { corsa = Math.max(-16, Math.min(16, v)); prima = performance.now(); avanti(); };
  tela.addEventListener("pointerdown", (ev) => {
    dito = { x: ev.clientX, y: ev.clientY, quando: ev.timeStamp, v: 0, mosso: false };
    corsa = 0;
    giro += 1;
    try { tela.setPointerCapture(ev.pointerId); } catch (e) { /* il dito si è già alzato */ }
  });
  tela.addEventListener("pointermove", (ev) => {
    if (!dito) return;
    const raggio = tela.clientWidth / 2, dx = (ev.clientX - dito.x) / raggio, t = Math.max(1, ev.timeStamp - dito.quando) / 1000;
    if (Math.abs(ev.clientX - dito.x) + Math.abs(ev.clientY - dito.y) > 2) dito.mosso = true;
    gira -= dx;
    alza = Math.max(-1.1, Math.min(1.1, alza + (ev.clientY - dito.y) / raggio));
    dito = { ...dito, x: ev.clientX, y: ev.clientY, quando: ev.timeStamp, v: 0.6 * (-dx / t) + 0.4 * dito.v };
    avanti();
  });
  const lascia = (ev) => {
    if (!dito) return;
    const { v, mosso, quando } = dito;
    dito = null;
    if (calmo) return lancia(0);
    // un tocco senza muovere il dito lo fa girare; fermato e poi lasciato, resta dov'è
    lancia(ev.type === "pointerup" && !mosso ? -SPINTA : ev.timeStamp - quando > 80 ? 0 : v);
  };
  for (const tipo of ["pointerup", "pointercancel"]) tela.addEventListener(tipo, lascia);
  stampa(tela, inMoto);
  if (calmo) return void ritrai(tela);
  gira = POSA + SPINTA / ATTRITO;   // così si ferma proprio nella sua posa
  lancia(-SPINTA);
}

// ------------------------------------------------------------ copertina e nuova carriera
const AVVISO_IOS = `<div class="carta avvertenza"><h3>Aggiungi l'app alla schermata Home</h3>
  <p class="piccolo">Stai usando l'app da Safari: se non la apri per 7 giorni, l'iPhone può cancellare la carriera salvata.
  Tocca <b>Condividi</b> e poi <b>Aggiungi alla schermata Home</b>, e da lì in poi aprila dall'icona; ogni tanto esporta una copia.
  La carriera salvata in Safari non passa da sola all'icona: esportala qui e importala nell'app aperta dall'icona.</p></div>`;

// Testi delle scelte: le regole stanno nel motore, qui solo la spiegazione per chi sceglie
const TESTI_TETTO = {
  "NBA leggero": "Tetto morbido: lo si supera solo per rinnovare un proprio giocatore con i diritti Bird, firmare al minimo, firmare le proprie scelte del draft, completare la rosa e fare scambi entro il 125% degli stipendi ceduti (per 60 giorni chi è arrivato con uno scambio non si somma agli altri). Sopra la soglia si paga la tassa di lusso. Nessuno firma per più del 25, 30 o 35% del tetto, secondo l'età. Il tetto sale ogni estate di circa il 3%.",
  Stretto: "Tetto rigido, all'inizio pari al monte medio della lega; poi sale ogni estate. Nelle riunioni la lega può votare un'eccezione per gli svincolati e una tassa di lusso.",
  Normale: "Tetto rigido, all'inizio un po' sopra il monte medio della lega; poi sale ogni estate. Nelle riunioni la lega può votare un'eccezione per gli svincolati e una tassa di lusso.",
  Largo: "Tetto rigido, all'inizio ben sopra il monte medio della lega; poi sale ogni estate. Nelle riunioni la lega può votare un'eccezione per gli svincolati e una tassa di lusso.",
  Nessuno: "Senza limite agli stipendi: conta di più la forza del club.",
};
// DEC37, DEC62, DEC140: da dove vengono giocatori e tecnici
const TESTI_GIOCATORI = {
  veri: "I giocatori di tutte le epoche, dall'NBA all'Europa, con un'età a caso: i draft degli anni dopo pescano tra quelli rimasti fuori e, quando finiscono, tra giovani inventati.",
  oggi: "Chi gioca in NBA e in EuroLeague nella stagione 2026-27, con l'età vera e il valore di oggi, e i 30 allenatori NBA di oggi: gli stessi di «NBA di oggi», ma liberi, da dividere con il draft. I giovani dei draft degli anni dopo sono inventati.",
  nba: "Le 30 squadre NBA della stagione 2026-27, con le loro rose e i loro allenatori, divise tra Est e Ovest. Niente draft iniziale: ne scegli una e parti dalla pre-stagione. Chi non è in una squadra, compreso chi gioca in EuroLeague, è svincolato: scegli tu per primo, poi firmano anche le altre squadre. Gli stipendi li calcola il gioco; i giovani dei prossimi draft sono inventati.",
  inventati: "Gli inventati hanno le stesse fasce e gli stessi ruoli del catalogo vero, ma nessuno è un giocatore o un tecnico esistito.",
};
// DEC56, DEC61: i formati della lotteria del draft
const TESTI_LOTTERIA = {
  moderna: "Come la NBA dal 2019: le 14 peggiori fuori dai playoff, le tre ultime con il 14% di prima scelta; si estraggono le prime 4 scelte.",
  2027: "Come la NBA dal 2027: in lotteria anche il play-in, tranne chi vince la gara tra le prime due. 3 palline a chi è fuori, 2 alle tre peggiori e alle ultime due del play-in, 1 a chi perde quella gara; si estrae tutto l'ordine della lotteria.",
  1994: "Come la NBA dal 1994 al 2018: alla peggiore il 25% di prima scelta, poi sempre meno; si estraggono le prime 3 scelte.",
  1985: "Come la prima lotteria NBA: tutte le squadre fuori dai playoff hanno la stessa probabilità e si estrae tutto il loro ordine.",
  nessuna: "Senza lotteria: il primo giro va nell'ordine inverso della classifica.",
  torneo: "Niente palline: le squadre fuori dai playoff si giocano le prime 4 scelte in un torneo a gara secca, mentre gli altri fanno i playoff.",
};
// In un oggetto JavaScript le chiavi come «1994» vanno prima delle altre: l'ordine del menu è questo
const ORDINE_LOTTERIE = ["moderna", "2027", "1994", "1985", "torneo", "nessuna"];

// DEC42: le carriere salvate, dalla più recente, ognuna con Continua, Esporta ed Elimina
function cartaCarriere() {
  const voci = carriere.map((s, i) => `<div class="carriera-salvata${i ? "" : " prima"}">
    <div class="voce">${stemma(s.colori, s.sigla)}
      <div class="corpo"><div class="nome">${esc(s.club)}</div>
        <div class="dett">Stagione ${s.stagione} · ${esc(s.fase)}</div>
        <div class="dett">Salvata il ${dataOra(s.quando)}</div>
        <div class="dett tenue ultima-copia" data-id="${esc(s.carriera)}">${testoCopia(s.carriera)}</div></div></div>
    <div class="bottoni"><button class="bottone${i ? " secondario" : ""}" data-azione="continua" data-id="${esc(s.carriera)}">Continua</button>
      <button class="bottone secondario" data-azione="esporta" data-id="${esc(s.carriera)}">Esporta</button>
      <button class="bottone secondario pericolo" data-azione="elimina" data-id="${esc(s.carriera)}">Elimina</button></div></div>`).join("");
  return `<div id="carriere" class="carta in-evidenza"><h2>${carriere.length === 1 ? "La tua carriera" : `Le tue carriere (${carriere.length})`}</h2>${voci}</div>`;
}

// Nella copertina cambia solo l'elenco: quello che si è già scritto per una carriera nuova resta
function rifaiCarriere() {
  const c = $("#carriere");
  if (!c) return disegna();
  if (carriere.length) c.outerHTML = cartaCarriere();
  else c.remove();
}

function cartaSalvataggio() {
  return `<div class="carta"><h2>Salvataggio</h2>
    <p class="tenue piccolo">Ogni carriera si salva da sola sul dispositivo dopo ogni scelta; ne puoi tenere fino a ${massimoCarriere}.
      Una copia esportata (un file .baa) la protegge se i dati del browser si cancellano o se cambi telefono: con «Importa» la ritrovi
      accanto alle altre.</p>
    <div class="bottoni"><button class="bottone secondario" data-azione="importa">Importa da un file</button></div></div>`;
}

function opzioniPosizione(squadre, scelta) {
  return `<option value="">Sorteggio</option>` + Array.from({ length: squadre }, (_, i) => i + 1)
    .map((n) => `<option value="${n}" ${String(n) === String(scelta) ? "selected" : ""}>${n}ª scelta</option>`).join("");
}

// DEC39: i nomi degli altri club, facoltativi; i valori scritti restano se cambia il numero di squadre
function campiNomi(squadre, valori = []) {
  return Array.from({ length: squadre - 1 }, (_, i) =>
    `<input class="n-altro" maxlength="${opzioni.nome_massimo}" autocomplete="off" aria-label="Nome dell'altro club ${i + 1}"
      placeholder="${esc(nomiCaso[i + 1] || `${i + 1}° club: a caso`)}" value="${esc(valori[i] || "")}">`).join("");
}
// DEC106: città e soprannome a caso, nuovi a ogni carriera: si vedono in grigio nei campi, e valgono dove l'utente non scrive
let nomiCaso = [];
async function mescolaNomi() {
  try {
    nomiCaso = await chiama("nomi_club");
  } catch (e) { return avviso(e.message); }
  if (!$("#n-nome")) return;
  $("#n-nome").placeholder = nomiCaso[0];
  document.querySelectorAll(".n-altro").forEach((x, i) => { x.placeholder = nomiCaso[i + 1]; });
}
const nomeScelto = (x) => x.value.trim() || (nomiCaso.length ? x.placeholder : "");

// DEC140: nella carriera «NBA di oggi» si sceglie una delle 30 squadre; nomi, colori, conference e playoff sono quelli della NBA
const LOTTERIA_NBA = "2027";   // il primo draft di questa carriera è quello del 2027
const conNba = () => $("#n-inventati").value === "nba";
const squadraNba = () => opzioni.nba.find((q) => q.sigla === $("#n-squadra").value);
const quanteSquadre = () => (conNba() ? opzioni.nba.length : Number($("#n-squadre").value));
function opzioniNba() {
  return ["Est", "Ovest"].map((c) => `<optgroup label="${c}">${opzioni.nba.filter((q) => q.conference === c)
    .map((q) => `<option value="${esc(q.sigla)}">${esc(q.nome)}</option>`).join("")}</optgroup>`).join("");
}
function schedaNba(q) {
  return `<div class="voce">${stemma(q.colori, q.sigla)}<div class="corpo"><div class="nome">${esc(q.nome)}</div>
    <div class="dett">Allenatore: ${esc(q.tecnico)}</div><div class="dett">I migliori: ${q.migliori.map(esc).join(", ")}</div>
    <div class="dett tenue">Forza della rosa: ${q.posto}ª su ${opzioni.nba.length}</div></div></div>`;
}
function mostraSquadraNba() {
  const q = squadraNba();
  $("#n-squadra-scheda").innerHTML = schedaNba(q);
  applicaTema(q.colori);
}
// Cambia il tipo di carriera: restano solo le scelte che servono
function cambiaTipo() {
  const nba = conNba(), lotteria = $("#n-lotteria");
  $("#n-inventati-testo").textContent = TESTI_GIOCATORI[$("#n-inventati").value] || "";
  $("#n-lega").hidden = nba;
  $("#n-nba").hidden = !nba;
  if (nba) mostraSquadraNba();
  else applicaTema(null);
  const [da, a] = nba ? [opzioni.predefiniti.lotteria, LOTTERIA_NBA] : [LOTTERIA_NBA, opzioni.predefiniti.lotteria];
  if (lotteria.value === da) {
    lotteria.value = a;
    $("#n-lotteria-testo").textContent = TESTI_LOTTERIA[a];
  }
  $("#n-gironi-testo").textContent = testoGironi(quanteSquadre(), Number($("#n-gironi").value));
}

function moduloNuova() {
  const o = opzioni, p = o.predefiniti;
  const livelli = Object.entries(o.livelli).map(([nome, comp]) =>
    `<option value="${esc(nome)}" ${nome === p.livello ? "selected" : ""}>${esc(nome)} · direttori del computer con competenza ${comp}</option>`).join("");
  return `<div class="carta"><h2>Nuova carriera</h2>
    <p class="piccolo">Prima volta? <button class="link" data-azione="per-iniziare">Usa le scelte consigliate</button> <span class="tenue">(${PER_INIZIARE.squadre} squadre, difficoltà ${PER_INIZIARE.livello}, tetto ${PER_INIZIARE.tetto}, senza esonero)</span></p>
    <div class="campo"><label for="n-inventati">Giocatori e tecnici</label><select id="n-inventati">
        <option value="veri" ${p.inventati || p.oggi ? "" : "selected"}>Veri: i grandi di tutte le epoche</option>
        ${o.nba.length ? '<option value="nba">NBA di oggi: le 30 squadre</option>' : ""}
        ${o.oggi ? `<option value="oggi" ${p.oggi ? "selected" : ""}>Veri di oggi: 2026-27 con il draft</option>` : ""}
        <option value="inventati" ${p.inventati ? "selected" : ""}>Inventati: nomi e profili tutti nuovi</option></select>
      <div id="n-inventati-testo" class="tenue piccolo aiuto">${esc(TESTI_GIOCATORI[p.oggi ? "oggi" : p.inventati ? "inventati" : "veri"])}</div></div>
    ${o.nba.length ? `<div id="n-nba" hidden><div class="campo"><label for="n-squadra">La tua squadra</label>
      <select id="n-squadra">${opzioniNba()}</select></div><div id="n-squadra-scheda"></div></div>` : ""}
    <div id="n-lega">
    <div class="campo"><label for="n-nome">Nome del tuo club</label>
      <input id="n-nome" maxlength="${o.nome_massimo}" autocomplete="off" placeholder="${esc(nomiCaso[0] || "Vuoto: un nome a caso")}">
      <div class="tenue piccolo aiuto">Città e soprannome in grigio sono a caso: scrivi il tuo, oppure lasciali.</div>
      <button class="bottone secondario piccolo" data-azione="mescola-nomi">Altri nomi a caso</button></div>
    <div class="due">
      <div class="campo"><label for="n-c1">Primo colore</label><input id="n-c1" type="color" value="#1d4ed8"></div>
      <div class="campo"><label for="n-c2">Secondo colore</label><input id="n-c2" type="color" value="#d4ff3a"></div>
    </div>
    <div class="due">
      <div class="campo"><label for="n-squadre">Squadre</label><select id="n-squadre">${o.squadre.map((n) =>
        `<option ${n === p.squadre ? "selected" : ""}>${n}</option>`).join("")}</select></div>
      <div class="campo"><label for="n-posizione">Posizione nel draft iniziale</label>
        <select id="n-posizione">${opzioniPosizione(p.squadre, p.posizione)}</select></div>
    </div>
    <div class="due">
      <div class="campo"><label for="n-playoff">Squadre ai playoff</label>
        <select id="n-playoff">${opzioniPlayoff(p.squadre, p.play_in, p.playoff)}</select></div>
      <div class="campo"><label for="n-playin">Play-in</label><select id="n-playin">
        <option value="si" ${p.play_in ? "selected" : ""}>Sì, per gli ultimi due posti</option>
        <option value="no" ${p.play_in ? "" : "selected"}>No</option></select></div>
    </div>
    <div id="n-playoff-testo" class="tenue piccolo aiuto">${testoFormatoPlayoff(p.squadre, playoffScelti(p.squadre, p.play_in, p.playoff), p.play_in)}</div>
    <details class="nomi-altri"><summary>Nomi degli altri club</summary>
      <p class="tenue piccolo">Scrivi solo quelli che vuoi cambiare: gli altri restano quelli in grigio.</p>
      <div id="n-nomi" class="campo nomi-griglia">${campiNomi(p.squadre)}</div></details></div>
    <div class="campo"><label for="n-gironi">Incontri in regular season</label><select id="n-gironi">${(o.gironi || [2])
      .map((k) => `<option value="${k}" ${k === (p.gironi || 2) ? "selected" : ""}>${esc(NOMI_GIRONI[k] || `${k} volte`)}</option>`).join("")}</select>
      <div id="n-gironi-testo" class="tenue piccolo aiuto">${testoGironi(p.squadre, p.gironi || 2)}</div></div>
    <div class="campo"><label for="n-livello">Difficoltà</label><select id="n-livello">${livelli}</select></div>
    <div class="campo"><label for="n-tetto">Tetto ingaggi</label><select id="n-tetto">${o.tetti.map((t) =>
      `<option ${t === p.tetto ? "selected" : ""}>${esc(t)}</option>`).join("")}</select>
      <div id="n-tetto-testo" class="tenue piccolo aiuto">${esc(TESTI_TETTO[p.tetto] || "")}</div></div>
    <div class="campo"><label for="n-lotteria">Lotteria del draft</label><select id="n-lotteria">${Object.entries(o.lotterie)
      .sort(([a], [b]) => (ORDINE_LOTTERIE.indexOf(a) + 1 || 99) - (ORDINE_LOTTERIE.indexOf(b) + 1 || 99))
      .map(([k, nome]) => `<option value="${k}" ${k === p.lotteria ? "selected" : ""}>${esc(nome)}</option>`).join("")}</select>
      <div id="n-lotteria-testo" class="tenue piccolo aiuto">${esc(TESTI_LOTTERIA[p.lotteria] || "")}</div></div>
    <label class="spunta"><input type="checkbox" id="n-esonero" ${p.esonero ? "checked" : ""}> La proprietà può esonerarti</label>
    <div class="bottoni"><button class="bottone" data-azione="nuova">Crea la lega</button></div></div>`;
}

// DEC51: quante squadre ai playoff, tra quelle possibili con questo numero di squadre (almeno una resta fuori). Finché
// l'utente non sceglie vale quella predefinita; se la sua scelta non è più possibile, la più grande sotto di essa.
function playoffScelti(squadre, conPlayIn, scelta) {
  const o = opzioni.playoff[squadre];
  const possibili = o[conPlayIn ? "con" : "senza"];
  if (!scelta) return possibili.includes(o.base) ? o.base : possibili[possibili.length - 1];
  return [...possibili].reverse().find((k) => k <= Number(scelta)) || possibili[0];
}
function opzioniPlayoff(squadre, conPlayIn, scelta) {
  const n = playoffScelti(squadre, conPlayIn, scelta);
  return opzioni.playoff[squadre][conPlayIn ? "con" : "senza"]
    .map((k) => `<option value="${k}" ${k === n ? "selected" : ""}>${k} squadre</option>`).join("");
}
function testoFormatoPlayoff(squadre, n, conPlayIn) {
  const fuori = squadre - (conPlayIn ? n + 2 : n);
  const playoff = conPlayIn ? `Prime ${n - 2} dirette ai playoff, play-in tra ${n - 1}ª e ${n + 2}ª per gli ultimi due posti`
    : `Prime ${n} ai playoff`;
  return `${playoff}; ${fuori === 1 ? "resta fuori l'ultima" : `restano fuori le altre ${fuori}`}.${n === 16 ? " Si comincia dagli ottavi." : ""}
    La coppa di metà stagione resta ${squadre >= 16 ? "la Final Eight" : "la Final Four"}.`;
}
// DEC60: con 3 o 4 incontri la metà della regular season non è il girone d'andata
const fineAndata = () => (stato.gironi && stato.gironi !== 2 ? "Siamo a metà regular season" : "Finito il girone d'andata");
// DEC60: due club si incontrano 2, 3 (la terza in campo neutro) o 4 volte in regular season
const NOMI_GIRONI = { 2: "2 volte: andata e ritorno", 3: "3 volte: la terza in campo neutro", 4: "4 volte: doppia andata e ritorno" };
const testoGironi = (squadre, k) => `${k * (squadre - 1)} partite a squadra in regular season`
  + `${k === 3 ? `, di cui ${squadre - 1} in campo neutro` : ""}; la coppa di metà stagione si gioca dopo ${Math.floor(k * (squadre - (squadre % 2 ? 0 : 1)) / 2)} giornate.`;

function aggiornaPlayoff(scelta) {
  const sel = $("#n-playoff");
  if (scelta) sel.dataset.scelta = sel.value;
  const squadre = Number($("#n-squadre").value), conPlayIn = $("#n-playin").value === "si";
  const n = playoffScelti(squadre, conPlayIn, sel.dataset.scelta);
  $("#n-playoff").innerHTML = opzioniPlayoff(squadre, conPlayIn, n);
  $("#n-playoff-testo").textContent = testoFormatoPlayoff(squadre, n, conPlayIn);
}

function vistaIniziale() {
  $("#vista").innerHTML = `
    <section class="copertina"><div class="manifesto"><img class="solo-piatta" src="icons/icon-192.png" width="96" height="96" alt="">
      <div class="insegna"><h1>Basketball <span>All Along</span></h1>
        <p class="tenue">I giocatori di tutte le epoche, dall'NBA all'Europa, in una sola lega. Tu sei il general manager.</p></div>
      <canvas id="pallone" class="solo-3d" aria-hidden="true"></canvas></div>
      <div class="bottoni"><button class="bottone secondario piccolo" data-azione="guida">Come si gioca</button>
        <button class="bottone secondario piccolo" data-azione="tasti">Tasti e controller</button>${BOTTONE_GRAFICA()}</div></section>
    ${iosDaSafari() ? AVVISO_IOS : ""}
    ${carriere.length ? cartaCarriere() : ""}
    ${moduloNuova()}
    ${cartaSalvataggio()}`;
  entra($("#vista"));
  animaPallone();
  mescolaNomi();
}

async function nuovaCarriera() {
  if (!(await lasciaNonSalvata())) return;
  const comuni = { livello: $("#n-livello").value, tetto: $("#n-tetto").value, lotteria: $("#n-lotteria").value,
    esonero: $("#n-esonero").checked, gironi: Number($("#n-gironi").value) };
  if (conNba()) {
    return apriCarriera(nuovaChiave(), "nuova", { ...comuni, nba: squadraNba().sigla },
      "Preparo le 30 squadre NBA e invento i giovani dei prossimi draft…");
  }
  const posizione = $("#n-posizione").value;
  const args = {
    ...comuni, nome: nomeScelto($("#n-nome")), colori: [$("#n-c1").value, $("#n-c2").value], squadre: Number($("#n-squadre").value),
    posizione: posizione ? Number(posizione) : null,
    inventati: $("#n-inventati").value === "inventati", oggi: $("#n-inventati").value === "oggi",
    playoff: Number($("#n-playoff").value), play_in: $("#n-playin").value === "si",
    nomi: [...document.querySelectorAll(".n-altro")].map(nomeScelto),
  };
  const attesa = args.inventati ? "Invento giocatori e tecnici, poi creo la lega…"
    : args.oggi ? "Preparo la stagione 2026-27 e invento i giovani dei prossimi draft…" : "Creo la lega: giocatori, tecnici e club…";
  await apriCarriera(nuovaChiave(), "nuova", args, attesa);   // DEC42: una carriera in più
}

// ------------------------------------------------------------ pezzi comuni: voci, elenchi, carte
const PEZZO = 10, PEZZO_DOPO = 20;   // DEC123
// Le liste lunghe si aprono un pezzo alla volta con «Mostra altri (n)»; per due o tre righe in più il bottone non serve
function aPezzi(righe, n = PEZZO) {
  if (righe.length <= n + 2) return righe.join("");
  return righe.slice(0, n).join("") + `<div class="altri" hidden>${aPezzi(righe.slice(n), PEZZO_DOPO)}</div>`
    + `<button class="bottone secondario piccolo mostra-altri" data-azione="mostra-altri">Mostra altri (${righe.length - n})</button>`;
}

// DEC123: una carta che di solito non serve subito diventa una riga con il suo dato principale; un tocco la apre. Quelle
// aperte restano aperte anche cambiando pagina o fase, finché non si chiudono. «aperta»: com'è finché non la si tocca.
let tendine = {};   // chiave → aperta
function tendina(chiave, html, nota = "", { titolo = null, aperta = false, colore = "" } = {}) {
  const m = /^\s*<div class="carta[^"]*">\s*<h[23]>([\s\S]*?)<\/h[23]>([\s\S]*)<\/div>\s*$/.exec(html);
  if (!m) return html;
  return `<details class="carta tendina" data-tendina="${chiave}" ${tendine[chiave] ?? aperta ? "open" : ""}>
    <summary><h3>${titolo ?? m[1]}</h3><span class="nota ${colore}">${nota}</span></summary><div class="dentro">${m[2]}</div></details>`;
}
function gruppo(titolo, voci) {
  const righe = voci.filter(Boolean).join("");
  return righe && `<section class="gruppo">${titolo ? `<h2>${titolo}</h2>` : ""}<div class="tendine">${righe}</div></section>`;
}
document.addEventListener("toggle", (ev) => {
  const k = ev.target.dataset && ev.target.dataset.tendina;
  if (k && ev.target.isConnected) tendine[k] = ev.target.open;
}, true);
// Il tocco arriva prima che la tendina si apra: così il contenuto compare già in movimento
document.addEventListener("click", (ev) => {
  const s = ev.target.closest && ev.target.closest(".tendina > summary");
  if (s && !s.parentNode.open) entra(s.nextElementSibling);
});

// Una riga di un elenco in ordine (DEC124)
function voceInOrdine(r, g, nota = "") {
  const [destra, altro] = perOrdine(r, g);
  if (!destra) return voceGiocatore(g, null, nota);
  // la stima passa sotto il nome, al posto della conoscenza
  return voceGiocatore({ ...g, conoscenza: null, potenziale: g.potenziale && { ...g.potenziale, aDestra: r.ordine === "potenziale" } }, destra, altro + nota);
}

function voceGiocatore(g, destra = null, nota = "") {
  const etichette = [
    ...(g.segni || []).map(([colore, testo]) => `<span class="etichetta ${colore}">${esc(testo)}</span>`),
    g.figlio_di && `<span class="etichetta verde">figlio di ${esc(g.figlio_di)}</span>`,
    g.infortunio && `<span class="etichetta rossa">${esc(g.infortunio.descrizione)}</span>`,
    g.squalifica && `<span class="etichetta rossa">squalificato</span>`,
    g.piano && `<span class="etichetta">piano: ${esc((SC().piani[g.piano] || g.piano).toLowerCase())}</span>`,
    g.osservato && `<span class="etichetta">osservato${g.lavoro ? ` · ${g.lavoro}%` : ""}</span>`,
    g.provino && `<span class="etichetta verde">provino fatto</span>`,
    g.giovane && `<span class="etichetta">posto per i giovani</span>`,
    g.offerta != null && `<span class="etichetta verde">offerta ${cr(g.offerta)}${g.anni_offerta ? ` per ${stagioni(g.anni_offerta)}` : ""}</span>`,
    g.bird && `<span class="etichetta">diritti Bird</span>`,
    g.prelazione && `<span class="etichetta verde">hai la prelazione</span>`,
    g.restricted && (g.restricted.tuo ? `<span class="etichetta verde">restricted: puoi pareggiare</span>` : `<span class="etichetta gialla">restricted: ${esc(g.restricted.club)} può pareggiare</span>`),
    g.ex && `<span class="etichetta gialla">tuo ex</span>`,
    g.tagliato && `<span class="etichetta rossa">tagliato da te</span>`,
    g.cessione ? `<span class="etichetta rossa">chiede la cessione</span>` : g.umore != null && g.umore < 40 && `<span class="etichetta gialla">scontento</span>`,
    g.potenziale && `<span class="etichetta verde">BOOM ${g.potenziale.boom}%</span><span class="etichetta rossa">BUST ${g.potenziale.bust}%</span>`,
  ].filter(Boolean).join("");
  const dett = [`${g.eta} anni`, (g.sec || []).join(", "), g.nome_club && g.club !== stato.club.numero ? g.nome_club : "",
    g.conoscenza != null && `conoscenza ${g.conoscenza}`].filter(Boolean).map(esc).join(" · ");
  // Giocatori del draft (LEG028, LEG099): «Simile a» e il potenziale come lo vedi
  const prospetto = [g.simile && `simile a <b>${esc(g.simile.nome)}</b>`,
    g.potenziale && !g.potenziale.aDestra && `potenziale ${potenzialeB(g.potenziale, "stretto")}`].filter(Boolean).join(" · ");
  return `<button class="voce" data-giocatore="${esc(g.id)}">${posB(g.pos)}
    <div class="corpo"><div class="nome">${nomeG(g)} ${fasciaB(g.fascia)}</div>
      <div class="dett">${dett}${nota}</div>${prospetto ? `<div class="dett">${prospetto}</div>` : ""}${etichette ? `<div class="etichette">${etichette}</div>` : ""}</div>
    <div class="valore">${destra ?? `${stimaB(g)}<small>stima</small>`}</div></button>`;
}

const cassaNonBasta = (p) => (p.pagabile === false ? ' · <span class="t-rossa">la cassa non basta</span>' : "");

function voceTecnico(t) {
  return `<button class="voce" data-tecnico="${esc(t.id)}"><div class="corpo"><div class="nome">${esc(t.nome)} ${fasciaB(t.fascia)}</div>
      <div class="dett">${t.stipendio != null ? `${crediti1(t.stipendio)} a stagione` : ""}${cassaNonBasta(t)}</div></div>
    <div class="valore">${num(t.indice)}<small>indice</small></div></button>`;
}

function voceStaff(p, bottone = "") {
  const valori = Object.entries(p.valori || {}).map(([k, v]) => `${(SC().competenze_staff[k] || k).toLowerCase()} ${v}`).join(" · ");
  return `<div class="voce"><div class="corpo"><div class="nome">${esc(p.nome)}</div>
      <div class="dett">${p.eta} anni · ${esc(valori)}${p.specialita ? ` · ${esc(p.specialita)}` : ""}</div>
      <div class="dett">${p.stipendio != null ? `${crediti1(p.stipendio)} a stagione` : ""}${cassaNonBasta(p)}</div></div>
    <div class="valore">${num(p.indice)}<small>indice</small></div>${bottone}</div>`;
}

// Durata dei contratti di tecnico e staff: le stagioni possibili e quella predefinita vengono dal motore
function sceltaDurata() {
  if (durata == null) durata = SC().anni_predefiniti;
  return `<div class="campo"><label>Durata dei contratti che firmi</label><div class="chips">${SC().anni.map((n) =>
    `<button class="chip ${durata === n ? "attiva" : ""}" data-azione="durata" data-anni="${n}">${stagioni(n)}</button>`).join("")}</div></div>`;
}
function sceltaAnni(el) {
  durata = Number(el.dataset.anni);
  document.querySelectorAll('[data-azione="durata"]').forEach((b) => b.classList.toggle("attiva", Number(b.dataset.anni) === durata));
  document.querySelectorAll("[data-durata]").forEach((x) => (x.textContent = stagioni(durata)));
}

function cartaCassa() {
  const s = stato;
  const cassa = importo(s.cassa);
  if (FASI_INIZIALI.includes(s.fase)) {
    return `<div class="carta"><h3>Cassa</h3><div class="cifre">${cifra("in cassa", cassa)}${cifra("da spendere", cr(s.disponibile))}</div>
      <p class="tenue piccolo">Tecnico e staff si pagano dalla cassa del club a inizio stagione: «da spendere» è quello che resta.</p></div>`;
  }
  const k = s.conti || {};
  const avviso = k.rosso ? `<p class="piccolo t-rossa">Il club è in debito${k.mercato_fermo ? ": il mercato è bloccato finché la cassa non torna sopra zero" : ""}.</p>`
    : k.attesa != null && k.attesa < 0 ? `<p class="piccolo t-rossa">Attento: così ${k.aperta ? "chiudi la stagione" : "chiuderai la prossima stagione"} in rosso.</p>` : "";
  return `<div class="carta ${avviso ? "in-evidenza" : ""}"><h3>Cassa e tetto</h3><div class="cifre">${cifra("in cassa", cassa)}${cifra("da spendere", cr(s.disponibile))}
      ${k.attesa != null ? cifra(k.aperta ? "previsti a fine stagione" : "previsti tra un anno", importo(k.attesa)) : ""}
      ${cifra("monte ingaggi", cr(s.monte))}${cifra("tetto", tettoT(s.tetto))}${s.soglia_tassa != null ? cifra("soglia tassa", cr(s.soglia_tassa)) : ""}</div>${avviso}
    <p class="tenue piccolo">Durante l'anno la cassa paga tecnico, staff, tassa di lusso e crediti degli scambi. In estate entrano i guadagni ed escono
      gli stipendi dei giocatori.</p>
    <div class="bottoni"><button class="bottone secondario piccolo" data-azione="apri-bilancio">Apri il bilancio</button></div></div>`;
}

function cartaStaff() {
  const s = stato;
  const righe = [["Tecnico", s.tecnico, true], ...Object.entries(SC().ruoli_staff).map(([r, n]) => [n, s.staff[r], false, r === "osservatore"])];
  return `<div class="carta"><h3>Staff</h3><div class="lista">${righe.map(([ruolo, p, tecnico, osserva]) => {
    const nome = !p ? "nessuno" : tecnico ? `<button class="link" data-tecnico="${esc(p.id)}">${esc(p.nome)}</button>` : esc(p.nome);
    const k = p && p.contratto;
    return `<div class="voce"><div class="corpo"><div class="nome">${nome}</div>
      <div class="dett">${esc(ruolo)}${k ? ` · ${crediti1(k.stipendio)} · ${k.anni > 0 ? `ancora ${stagioni(k.anni)}` : "contratto scaduto"}` : ""}${osserva ? ` · <button class="link" data-azione="osservati">${s.incarichi.length ? `osserva ${giocatori(s.incarichi.length)}` : "chi osserva"}</button>` : ""}</div></div></div>`;
  }).join("")}</div></div>`;
}

function contaRuoli(ruoli = stato.ruoli, quanti = stato.rosa, titolo = "La tua rosa", massima = stato.rosa_massima) {
  const r = { ...opzioni.rosa, massima };   // DEC111: i posti li vota la lega
  return `<div class="carta"><h3>${titolo}: ${giocatori(quanti)}</h3><div class="cifre">${Object.entries(ruoli).map(([ruolo, n]) =>
    cifra(`${ruolo.toLowerCase()} (${r.minimi[ruolo]}–${r.massimi[ruolo]})`, n)).join("")}</div>
    <p class="tenue piccolo">Una rosa ha da ${r.minima} a ${r.massima} giocatori; tra parentesi il minimo e il massimo per ruolo.</p></div>`;
}

// LEG253: chi occupa i posti per i giovani, fuori dalla rosa
function cartaGiovani(giovani, posti, tuo = true) {
  if (!posti && !(giovani || []).length) return "";
  const nota = (g) => (g.restano != null ? ` · ${g.restano ? `può giocare ancora ${g.restano} ${g.restano === 1 ? "partita" : "partite"}` : "ha finito le sue partite"}` : "");
  return `<div class="carta"><h3>Posti per i giovani (${giovani.length} su ${posti})</h3>
    <p class="tenue piccolo">Fino a 23 anni, fuori dalla rosa e dal monte ingaggi: crescono nella squadra di sviluppo e giocano al massimo metà della regular season, mai i playoff.${tuo ? " Dalla sua scheda porti un giovane in rosa." : ""}</p>
    ${giovani.length ? `<div class="lista">${giovani.map((g) => voceGiocatore(g, null, nota(g))).join("")}</div>`
    : `<p class="tenue piccolo">Nessuno.${tuo ? " Cercali tra gli svincolati: devono chiedere il minimo." : ""}</p>`}</div>`;
}

// LEG089, LEG251: quello che resta nel monte dopo un taglio
const testoTaglio = (x) => (!x || !x.pieno ? "Metà del suo stipendio resta nel monte della stagione."
  : x.stagioni === 1 ? `Il suo stipendio, ${cr(x.subito)}, resta tutto nel monte della stagione.`
    : `Il suo stipendio resta tutto nel monte per ${stagioni(x.stagioni)}: in tutto ${cr(x.totale)}.`);
const taglioBreve = () => (stato.tagli_pieni ? "il suo stipendio resta tutto nel monte, per ogni stagione che gli restava" : "metà stipendio resta nel monte della stagione");

function cartaRosa(r, titolo = "La tua rosa", evidenza = false) {
  return `<div class="carta ${evidenza ? "in-evidenza" : ""}"><h3>${titolo} (${r.giocatori.length})</h3>
    <p class="tenue piccolo">Tocca un giocatore per la sua scheda.</p>
    <div class="lista">${aPezzi(r.giocatori.map((g) => voceGiocatore(g, null, costoGiocatore(g) && ` · ${costoGiocatore(g)}`)), 15)}</div></div>`;
}

function cartaCopia() {
  return `<div class="carta"><h3>Copia di sicurezza</h3>
    <p class="tenue piccolo">La carriera si salva da sola sul dispositivo. Una copia esportata la protegge se i dati si cancellano o se cambi telefono.
      <span class="ultima-copia" data-id="${esc(attiva || "")}">${testoCopia()}</span></p>
    <div class="bottoni"><button class="bottone secondario" data-azione="esporta">Esporta una copia</button>
      <button class="bottone secondario" data-azione="menu">Menu iniziale</button></div></div>`;
}

function cartaNotizie(n = 5) {
  if (!stato.notizie.length) return "";
  return `<div class="carta"><h3>Ultime notizie</h3>${righeNotizie(stato.notizie.slice(0, n))}
    <div class="bottoni"><button class="bottone secondario piccolo" data-azione="vai-notizie">Tutte le notizie</button></div></div>`;
}

function righeNotizie(elenco) {
  if (!elenco.length) return `<p class="tenue piccolo">Ancora nessuna notizia.</p>`;
  return `<div class="notizie">${elenco.map((n) =>
    `<div class="notizia ${n.k === "utente" ? "mia" : ""}"><span class="stagione">S${n.s}</span>${esc(n.t)}</div>`).join("")}</div>`;
}

// ------------------------------------------------------------ elenco di draft e svincolati, con i filtri
// DEC124: lo stesso menu in tutti gli elenchi: come lo vedi tu (stima, potenziale…) o una media di questa stagione o
// della scorsa. Le statistiche ci sono solo dove i giocatori possono averne (non per i giovani del draft).
const NOMI_ORDINI = { posizione: "Posizione", stima: "Stima", potenziale: "Potenziale", eta: "Età", pubblico: "Notorietà", nome: "Nome", stipendio: "Richiesta" };
const NOMI_MEDIE = { punti: "Punti", rimbalzi: "Rimbalzi", assist: "Assist", recuperi: "Recuperi", stoppate: "Stoppate", "3p": "Tiro da tre", valutazione: "Valutazione" };
let ordineRosa = { ordine: "posizione", stagione: "" }, ordineClasse = { ordine: "stima", stagione: "" };
const ELENCHI = { elenco: () => [filtro, caricaElenco], mercato: () => [filtroMercato, caricaMercato], rosa: () => [ordineRosa, disegna], classe: () => [ordineClasse, disegna] };

function menuOrdine(dove, ordini, { medie = true, stipendio = "Richiesta" } = {}) {
  const [scelta] = ELENCHI[dove]();
  const stagioniM = medie ? stato.stagioni_elenchi : [];
  const voci = stagioniM.length ? SC().statistiche_elenchi : [];
  if (![...ordini, ...voci].includes(scelta.ordine)) scelta.ordine = ordini[0];   // la fase è cambiata: non c'è più
  if (!stagioniM.includes(Number(scelta.stagione))) scelta.stagione = "";
  const opzione = (k, nome) => `<option value="${k}" ${scelta.ordine === k ? "selected" : ""}>${nome}</option>`;
  const prime = ordini.map((k) => opzione(k, k === "stipendio" ? stipendio : NOMI_ORDINI[k])).join("");
  return `<div class="ordina"><label for="ordine-${dove}">Ordina per</label><select id="ordine-${dove}" data-ordine="${dove}">${voci.length
    ? `<optgroup label="Giocatore">${prime}</optgroup><optgroup label="Medie a partita">${voci.map((k) => opzione(k, NOMI_MEDIE[k])).join("")}</optgroup>` : prime}</select>
    ${stagioniM.length > 1 ? `<select data-ordine-stagione="${dove}" aria-label="Stagione delle medie" ${voci.includes(scelta.ordine) ? "" : "hidden"}>${stagioniM.map((n) =>
    `<option value="${n}" ${Number(scelta.stagione) === n ? "selected" : ""}>S${n}</option>`).join("")}</select>` : ""}</div>`;
}

function cambiaOrdine(el) {
  const { ordine, ordineStagione } = el.dataset;
  const [scelta, rifai] = ELENCHI[ordine || ordineStagione]();
  scelta[ordine ? "ordine" : "stagione"] = el.value;
  const stagione = el.closest(".ordina").querySelector("[data-ordine-stagione]");
  if (stagione) stagione.hidden = !(scelta.ordine in NOMI_MEDIE);
  rifai();
}

// A destra della riga c'è quello per cui l'elenco è in ordine: di solito la stima, o il potenziale o la media
function perOrdine(r, g) {
  if (r.ordine === "potenziale" && g.potenziale) return [`${potenzialeB(g.potenziale)}<small>potenziale</small>`, ` · stima ${stimaB(g, "stretto")}`];
  if (!(r.ordine in NOMI_MEDIE) || !r.stagione) return [null, ""];
  const x = g.voce, nome = r.ordine === "3p" ? "da tre" : NOMI_MEDIE[r.ordine].toLowerCase();
  if (!x) return [`–<small>${nome}</small>`, ` · stima ${stimaB(g, "stretto")}`];
  return [`${num(x.valore)}${r.ordine === "3p" ? "%" : ""}<small>${nome}</small>`,
    ` · stima ${stimaB(g, "stretto")} · ${partite1(x.partite)}${x.tentati != null ? `, ${num(x.tentati)} tentati a gara` : ""}`];
}
const notaOrdine = (r) => (r.ordine in NOMI_MEDIE && r.stagione ? `<p class="tenue piccolo">Regular season della stagione ${r.stagione}. In fondo ${[
  r.minimo > 1 && `chi ha giocato meno di ${r.minimo} partite`, r.ordine === "3p" && "chi tenta meno di 2 tiri da tre a partita", "chi non ha statistiche"].filter(Boolean).join(", ").replace(/, ([^,]*)$/, " e $1")}.</p>`
  : r.ordine === "potenziale" ? '<p class="tenue piccolo">Prima chi può ancora crescere, dal potenziale massimo più alto secondo te.</p>' : "");

function filtriElenco(titolo = "") {
  const mercato = ["svincolati", "completamento"].includes(stato.fase);
  const menu = menuOrdine("elenco", SC().ordini.filter((o) => o !== "stipendio" || mercato), { medie: mercato || stato.fase === "summer" });
  return `<div class="carta">${titolo ? `<h3>${titolo}</h3>` : ""}<div class="chips">${["", ...opzioni.posizioni].map((p) =>
      `<button class="chip ${filtro.pos === p ? "attiva" : ""}" data-azione="filtro-pos" data-pos="${p}">${p || "Tutti"}</button>`).join("")}</div>
    <div class="cerca"><input id="cerca" type="search" placeholder="Cerca per nome" value="${esc(filtro.testo)}" autocomplete="off"></div>${menu}
    <div id="elenco" class="lista">${ultimoElenco || '<p class="tenue piccolo">Carico…</p>'}</div></div>`;
}

let richiestaElenco = 0;
// La ricerca scarta le risposte superate: conta solo l'ultima richiesta
async function caricaElenco() {
  const mia = ++richiestaElenco;
  // DEC87, DEC113: gli svincolati da invitare alla Summer League o i giovani da chiamare a un provino, con il loro bottone
  const [lettura, voce] = { summer: ["summer_liberi", (g, r) => voceConvocato(g, "invitati", r)], provini: ["provini_liberi", voceProvino] }[stato.fase] || ["elenco"];
  try {
    const richiesta = { pos: filtro.pos || null, testo: filtro.testo || null, ordine: filtro.ordine, ...(filtro.ordine in NOMI_MEDIE ? { stagione: filtro.stagione } : {}) };
    const r = await chiama(lettura, richiesta);
    const el = $("#elenco");
    if (mia !== richiestaElenco || !el) return;
    const svincolati = r.tipo === "svincolati";
    const righe = r.giocatori.map((g) => voce ? voce(g, r) : voceInOrdine(r, g, svincolati ? ` · chiede ${cr(g.richiesta)} per ${stagioni(g.durata)}${g.interesse != null ? `, ${quantiClub(g.interesse)}` : ""}` : ""));
    ultimoElenco = righe.length ? notaOrdine(r) + aPezzi(righe) + (r.totale > r.giocatori.length
      ? `<p class="tenue piccolo">I primi ${r.giocatori.length} di ${r.totale}: usa i filtri per gli altri.</p>` : "")
      : `<p class="tenue piccolo">Nessun giocatore.</p>`;
    el.innerHTML = ultimoElenco;
  } catch (e) { avviso(e.message); }
}

function filtraPosizione(el) {
  filtro.pos = el.dataset.pos;
  document.querySelectorAll('[data-azione="filtro-pos"]').forEach((b) => b.classList.toggle("attiva", b.dataset.pos === filtro.pos));
  caricaElenco();
}

let timerCerca, timerMercato, timerCrediti;
document.addEventListener("input", (ev) => {
  if (ev.target.id === "offerta") return aggiornaOfferta();
  if (ev.target.id === "cifra-rinnovo") return cambiaRinnovo({ cifra: ev.target.value });
  const k = ev.target.dataset.mf;
  if (k) {
    filtroMercato[k] = ev.target.value;
    clearTimeout(timerMercato);
    timerMercato = setTimeout(caricaMercato, 250);
    return;
  }
  const latoCrediti = ev.target.dataset.crediti;
  if (latoCrediti) {   // DEC78: i crediti contano mentre si scrivono; su iPhone un tocco altrove non chiude il campo
    impostaCrediti(latoCrediti, ev.target.value);
    clearTimeout(timerCrediti);
    timerCrediti = setTimeout(() => caricaScambio(true), 300);
    return;
  }
  if (ev.target.dataset.rotMinuti) {   // DEC75: mentre si trascina cambia solo il numero, al rilascio la rotazione
    const m = ev.target.closest(".voce-rotazione").querySelector(".passo output");
    m.textContent = `${ev.target.value}'`;
    m.className = "tuoi";
    return;
  }
  // nella nuova carriera l'app prova subito i colori scelti
  if (ev.target.id === "n-c1" || ev.target.id === "n-c2") return applicaTema([$("#n-c1").value, $("#n-c2").value]);
  if (ev.target.id === "cerca-confronto") {   // DEC44: il secondo giocatore del confronto
    clearTimeout(timerConfronto);
    const testo = ev.target.value.trim();
    timerConfronto = setTimeout(() => cercaConfronto(testo), 250);
    return;
  }
  if (ev.target.id !== "cerca") return;
  clearTimeout(timerCerca);
  const testo = ev.target.value;
  timerCerca = setTimeout(() => { filtro.testo = testo; caricaElenco(); }, 250);
});

document.addEventListener("change", (ev) => {
  const id = ev.target.id;
  if (ev.target.dataset.rotMinuti) {
    minutiRotazione(ev.target.dataset.rotMinuti, Number(ev.target.value));
    return provaRotazione();
  }
  if (ev.target.dataset.gerarchia) {
    const { value, dataset: { gerarchia } } = ev.target;
    return inFila(() => cambiaGerarchia(gerarchia, value));
  }
  if (ev.target.dataset.contro) return salvaContromosse(ev.target.dataset.contro, ev.target.value || null);
  if (id === "esp-quante") return void ($("#esp-dettagli").innerHTML = dettagliEspansione(Number(ev.target.value)));
  if (id === "grafico-rivale") { sceltaGrafici.rivale = Number(ev.target.value); return disegna(); }
  if (id === "n-squadre") {
    const sel = $("#n-posizione");
    const scelta = Number(sel.value) <= Number(ev.target.value) ? sel.value : "";
    sel.innerHTML = opzioniPosizione(Number(ev.target.value), scelta);
    $("#n-nomi").innerHTML = campiNomi(Number(ev.target.value), [...document.querySelectorAll(".n-altro")].map((x) => x.value));
  }
  if (id === "n-squadre" || id === "n-playin" || id === "n-playoff") aggiornaPlayoff(id === "n-playoff");
  if (id === "n-squadre" || id === "n-gironi") $("#n-gironi-testo").textContent = testoGironi(quanteSquadre(), Number($("#n-gironi").value));
  if (id === "n-squadra") mostraSquadraNba();
  if (id === "n-tetto") $("#n-tetto-testo").textContent = TESTI_TETTO[ev.target.value] || "";
  if (id === "n-inventati") cambiaTipo();
  if (id === "n-lotteria") $("#n-lotteria-testo").textContent = TESTI_LOTTERIA[ev.target.value] || "";
  if (ev.target.dataset.ordine || ev.target.dataset.ordineStagione) return cambiaOrdine(ev.target);
  if (["offerta-anni", "offerta-variazione", "offerta-ultima"].includes(id)) aggiornaOfferta();
  if (id === "piano-tipo" && $("#piano-pos")) $("#piano-pos").hidden = ev.target.value !== SC().piano_posizione;
  if (id === "p-tipo" && $("#p-pos")) $("#p-pos").disabled = ev.target.value !== SC().piano_posizione;
  if (id === "rosa-club") apriClub(Number(ev.target.value));
  if (id === "giocatori-club") { Object.assign(sceltaGiocatori, { club: ev.target.value === "" ? null : Number(ev.target.value), quanti: GIOCATORI_LEGA }); disegna(); }
  if (id === "risultati-giornata") { giornataRisultati = Number(ev.target.value); disegna(); }
  if (id === "risultati-club") { clubRisultati = Number(ev.target.value) || null; disegna(); }
  if (id === "leader-voce") { sceltaLeader.statistica = ev.target.value; disegna(); }
  if (id === "premi-stagione") { stagionePremi = ev.target.value; disegna(); }
  if (id === "ritiri-stagione") { stagioneRitiri = ev.target.value; disegna(); }
  if (id === "stipendi-club") { clubStipendi = ev.target.value; disegna(); }
  if (ev.target.dataset.tavoloClub) cambiaClubTavolo(Number(ev.target.dataset.tavoloClub), ev.target.value ? Number(ev.target.value) : null);
  if (ev.target.dataset.tavoloSoldi) impostaSoldi(ev.target.dataset.tavoloSoldi, Number(ev.target.value));
  if (id === "pz-club") cambiaClubPrezzo(ev.target.value ? Number(ev.target.value) : null);
  if (id === "sc-club") cambiaClubScambio(ev.target.value ? Number(ev.target.value) : null);
  if (ev.target.dataset.crediti) {   // DEC78: all'uscita il campo mostra i crediti che contano davvero
    const lato = ev.target.dataset.crediti;
    impostaCrediti(lato, ev.target.value);
    impostaCrediti(lato, testoCrediti(lato));
    ev.target.value = scambio[CAMPO_CREDITI[lato]];
    caricaScambio(true);
  }
  if (ev.target.dataset.mv) { filtroMovimenti[ev.target.dataset.mv] = ev.target.value; disegna(); }
});

// ------------------------------------------------------------ Ufficio: una vista per fase
const VISTE_UFFICIO = {
  tecnico_iniziale: ufficioTecnicoIniziale, staff_iniziale: ufficioStaff, draft_iniziale: ufficioDraft, draft: ufficioDraft,
  prestagione: ufficioStagione, stagione: ufficioStagione, final_eight: ufficioFinalEight, meta: ufficioMeta,
  playoff: ufficioPlayoff, fine_stagione: ufficioFineStagione, esonerato: ufficioEsonerato, fine_carriera: ufficioFineCarriera,
  tecnico: ufficioTecnico, rinnovi: ufficioRinnovi, lotteria: ufficioLotteria, scambi: ufficioScambi,
  svincolati: ufficioSvincolati, completamento: ufficioCompletamento, summer: ufficioSummer, riunione: ufficioRiunione, firme_draft: ufficioFirmeDraft,
  espansione: ufficioEspansione, provini: ufficioProvini,
};

async function vistaUfficio(v, mio) {
  await leggiPareri();
  if (mio !== giro) return;
  const html = await VISTE_UFFICIO[stato.fase]();
  if (mio !== giro) return;
  posa(v, cartaGuida() + html + RIGA_GUIDA);
  centraBracket(v);
  if ($("#elenco", v)) await caricaElenco();
}

// ---------------- DEC142, DEC143: il resoconto di fine stagione del tecnico e dell'analista e i consigli del tecnico
// Si leggono quando si disegna l'Ufficio d'estate; mentre il draft avanza con calma restano quelli di prima.
let pareri = {};   // {resoconto, consigli}
const FASI_CONSIGLI = ["lotteria", "provini", "draft", "firme_draft", "summer", "riunione", "scambi", "svincolati", "completamento"];
const FASI_RESOCONTO = ["fine_stagione", "tecnico", "rinnovi", "espansione", ...FASI_CONSIGLI];
async function leggiPareri() {
  if (!FASI_RESOCONTO.includes(stato.fase)) { pareri = {}; return; }
  if (calma && pareri.resoconto) return;
  const resoconto = await chiama("resoconto");
  pareri = { resoconto, consigli: FASI_CONSIGLI.includes(stato.fase) ? await chiama("consigli") : null };
}

const PERCHE_VOTO = { sorpresa: "ha reso più del previsto", delusione: "ha reso meno del previsto", impatto: "con lui in campo la squadra va meglio",
  protagonista: "cifre da protagonista", atteso: "ha fatto quello che ci si aspettava" };
const traI = (d) => `${d.posto}° su ${d.su} tra ${RUOLI_ARTICOLO[d.ruolo] || "i giocatori del suo ruolo"}`;

// Per chi è incedibile, in due parole: «per il tecnico», «per l'analista» o «per tecnico e analista»
const diChi = (d) => (d.tecnico && d.analista ? "per tecnico e analista" : d.tecnico ? "per il tecnico" : "per l'analista");
const incedibile = (id) => ((pareri.resoconto && pareri.resoconto.incedibili) || []).find((d) => d.id === id);
const etichettaIncedibile = (id) => { const d = incedibile(id); return d ? [["verde", `incedibile ${diChi(d)}`]] : []; };
// Prima di cederlo: che cosa ne pensano tecnico e analista
function notaIncedibili(giocatori) {
  const xs = giocatori.map((g) => incedibile(g.id)).filter(Boolean);
  return xs.length ? `<p class="piccolo t-rossa nota-incedibili">${xs.map((d) => `<b>${esc(d.nome)}</b> è incedibile ${diChi(d)}`).join("; ")}.</p>` : "";
}

function motivoIncedibile(d) {
  const t = { forza: "senza di lui la squadra perde troppo", leader: "è il leader dello spogliatoio e senza di lui la squadra perde troppo",
    futuro: "può crescere ancora tanto" }[d.tecnico];
  const costo = d.analista === "affare" ? ` e costa poco: ${cr(d.stipendio)}, oggi chiederebbe ${cr(d.mercato)}` : "";
  return [t && `<b>Tecnico:</b> ${t}.`, d.analista && `<b>Analista:</b> è ${traI(d)} per valutazione${costo}.`].filter(Boolean).join(" ");
}

function cartaResoconto() {
  const r = pareri.resoconto;
  if (!r) return "";
  if (!r.attivo) return `<div class="carta"><h3>Il resoconto della stagione</h3><p class="tenue piccolo">${esc(r.motivo)}.</p></div>`;
  const nomi = (chi) => r.migliori[chi].map((id) => esc(r.pagelle.find((d) => d.id === id).nome)).join(", ").replace(/, ([^,]*)$/, " e $1");
  const righe = r.pagelle.map((d) => voceGiocatore({ ...d, sec: [], segni: [d.tecnico != null && ["", `tecnico ${num(d.tecnico)}`], d.analista != null && ["", `analista ${num(d.analista)}`]].filter(Boolean) },
    `${num(d.valutazione)}<small>val. a partita</small>`,
    ` · ${num(d.punti)} PT · ${num(d.rimbalzi)} RIM · ${num(d.assist)} AST${d.ritirato ? " · si ritira" : d.club !== stato.club.numero ? " · non è più con te" : ""}<br>${traI(d)}${d.perche ? ` · ${PERCHE_VOTO[d.perche]}` : ""}`));
  const incedibili = r.incedibili.map((d) => `<div class="con-bottoni">${voceGiocatore({ ...d, segni: [["verde", diChi(d)], d.scade && ["gialla", "in scadenza"]].filter(Boolean) })}
      <p class="piccolo scadenza">${motivoIncedibile(d)}</p></div>`);
  return `<div class="carta"><h3>Il resoconto della stagione</h3>
      <p class="tenue piccolo">I voti a chi ha giocato abbastanza. ${r.analista ? `${esc(r.analista.nome)}, l'analista, guarda solo le cifre.` : "Con un analista avresti anche il giudizio delle statistiche."}
        ${r.cera ? `${esc(r.tecnico.nome)}, il tecnico, conta anche quanto ci si aspettava da ognuno.` : r.tecnico ? `${esc(r.tecnico.nome)} è appena arrivato: i voti non li dà.` : ""}</p>
      <h4>Chi ha reso meglio</h4>
      ${r.pagelle.length ? `<p class="piccolo">${[r.migliori.tecnico.length && `Per il tecnico <b>${nomi("tecnico")}</b>.`, r.migliori.analista.length && `Per l'analista <b>${nomi("analista")}</b>.`].filter(Boolean).join(" ")}</p>
        <div class="lista">${aPezzi(righe, 3)}</div>` : '<p class="tenue piccolo">Nessuno ha giocato abbastanza.</p>'}
      <h4>Gli incedibili</h4>
      ${incedibili.length ? `<div class="lista">${incedibili.join("")}</div>` : '<p class="tenue piccolo">Nessuno: per loro si può cedere chiunque, al prezzo giusto.</p>'}</div>`;
}

const UN_RUOLO = { PM: "un playmaker", GU: "una guardia", AP: "un'ala piccola", AG: "un'ala grande", CE: "un centro" };

function voceConsiglio(g, pos) {
  const nota = (g.pos !== pos ? ` · fa anche ${UN_RUOLO[pos].replace(/^un['a]? ?/, "")}` : "") + (g.strada === "draft" ? ` · previsto ${g.posto}°, tu scegli ${alN(g.scelta)}`
    : g.strada === "scambio" ? ` · ${cr(g.stipendio)} × ${stagioni(g.anni)}`
    : ` · ${stato.fase === "completamento" ? "firma al minimo" : `chiede circa ${cr(g.chiede)}`}${g.tuo ? ", era con te" : ""}`);
  const segni = [["gialla", { draft: "draft", scambio: "scambio", svincolato: "svincolato" }[g.strada]], !g.subito && ["", "per il futuro"], ...g.qualita.map((q) => ["", q])].filter(Boolean);
  const voce = voceGiocatore({ ...g, sec: [], conoscenza: null, segni }, null, nota);
  return g.strada === "scambio" && stato.scambi ? `<div class="con-bottoni">${voce}
    <div class="bottoni"><button class="bottone piccolo secondario" data-azione="che-cosa-volete" data-club="${g.club}" data-id="${esc(g.id)}">Che cosa volete per lui?</button></div></div>` : voce;
}

function cartaConsigli() {
  const c = pareri.consigli;
  if (!c || !c.attivo) return "";
  const bisogni = c.bisogni.map((b, i) => `<h4>${i + 1}. ${maiuscola(UN_RUOLO[b.pos])}${b.titolare ? " titolare" : " dalla panchina"}</h4>
      <p class="piccolo">Che ${b.doti.join(" e ")}. ${b.oggi ? `Nel quintetto di oggi c'è <b>${esc(b.oggi.nome)}</b>, stima ${ovB(b.oggi.stima, b.oggi.stima, "stretto")}.` : "Nel quintetto di oggi non ne hai uno."}</p>
      ${b.nomi.length ? `<div class="lista">${b.nomi.map((g) => voceConsiglio(g, b.pos)).join("")}</div>` : `<p class="tenue piccolo">Per questo ruolo non vede nessuno che puoi prendere adesso${c.al_tetto ? ": il tetto non ti lascia offrire abbastanza" : ""}.</p>`}`).join("");
  return `<div class="carta"><h3>I consigli del tecnico</h3>
      <p class="tenue piccolo">${esc(c.tecnico.nome)} gioca «${esc(c.attacco)}» e in difesa «${esc(c.difesa)}»${c.eta ? `, e preferisce ${c.eta === "giovani" ? "i giovani" : "gli esperti"}` : ""}. Sono consigli: decidi tu.</p>
      ${c.rosa_piena && ["svincolati", "completamento"].includes(stato.fase) ? '<p class="piccolo t-rossa">La rosa è piena: per firmare qualcuno devi prima liberare un posto.</p>' : ""}
      ${bisogni || '<p class="piccolo">Per lui la squadra va bene così: non chiede nessuno.</p>'}</div>`;
}

// I consigli sono aperti alla lotteria, quando arrivano, e agli scambi, dove servono di più; nelle altre fasi sono una riga che
// dice che ruoli cerca, per non allontanare l'elenco dei giocatori. Il resoconto, dopo la fine della stagione, è una riga chiusa.
function righePareri() {
  const c = pareri.consigli, r = pareri.resoconto, n = r && r.attivo ? r.incedibili.length : 0;
  return [c && c.attivo && tendina(`consigli-${stato.fase}`, cartaConsigli(), c.bisogni.length ? `cerca ${c.bisogni.map((b) => b.pos).join(", ")}` : "va bene così", { aperta: ["lotteria", "scambi"].includes(stato.fase) }),
    r && r.attivo && tendina("resoconto", cartaResoconto(), `${n || "nessun"} incedibil${n > 1 ? "i" : "e"}`, { titolo: "Resoconto e incedibili" })];
}

// Posizione dell'utente nel primo giro del draft iniziale (dall'ordine del tabellone)
function miaPosizione(tb) {
  return tb.ordine.findIndex((c) => c.numero === stato.club.numero) + 1;
}

// ---------------- tecnico e staff iniziali
async function ufficioTecnicoIniziale() {
  const [tecnici, tb] = await Promise.all([chiama("tecnici"), chiama("tabellone_draft")]);
  const n = tb.ordine.length, mia = miaPosizione(tb);
  return `<div class="carta in-evidenza"><h2>Scegli il tecnico</h2>
      <p>Nel draft iniziale sceglierai per <b>${mia}°</b> su ${n}. Tecnico e staff si scelgono prima, in ordine inverso: per il tecnico tocca a te per ${n - mia + 1}°.</p>
      <p class="tenue piccolo">Il tecnico decide quintetto, rotazione e compiti, e insegna ai giocatori. Si paga dalla cassa del club, come lo staff che sceglierai dopo.
        Tocca un tecnico per la sua scheda: da lì lo scegli.</p></div>
    <div class="carta">${sceltaDurata()}</div>${cartaCassa()}
    <div class="carta"><h3>Tecnici liberi (${tecnici.length})</h3><div class="lista">${aPezzi(tecnici.map(voceTecnico))}</div></div>`;
}

const TESTO_STAFF = `Il medico cura gli infortuni e ne stima la durata, il preparatore atletico li previene, il capo osservatore fa conoscere i giocatori
  (nel draft e a fine stagione) e rende di più nella sua area, l'analista fa conoscere chi gioca nella lega e in stagione scrive il suo rapporto.`;

async function ufficioStaff() {
  const liberi = await chiama("staff_liberi");
  const ruoli = SC().ruoli_staff;
  const attuali = Object.entries(ruoli).map(([r, nome]) => {
    const p = stato.staff[r];
    return `<div class="voce"><div class="corpo"><div class="nome">${esc(nome)}</div>
      <div class="dett">${p ? `${esc(p.nome)} · ${stagioni(p.contratto.anni)} a ${crediti1(p.contratto.stipendio)}` : "nessuno"}</div></div></div>`;
  }).join("");
  const elenchi = Object.entries(ruoli).map(([r, nome]) => {
    const righe = liberi.filter((p) => p.ruolo === r).map((p) => voceStaff(p,
      `<button class="bottone piccolo" data-azione="scegli-staff" data-id="${esc(p.id)}" ${p.pagabile ? "" : "disabled"}>Scegli</button>`));
    return `<div class="carta"><h3>${esc(nome)}: liberi (${righe.length})</h3><div class="lista">${aPezzi(righe, 6)}</div></div>`;
  }).join("");
  return `<div class="carta in-evidenza"><h2>Scegli lo staff</h2>
      <p class="tenue piccolo">${TESTO_STAFF} Un posto si può lasciare vuoto.</p>
      <div class="lista">${attuali}</div>
      <div class="bottoni"><button class="bottone" data-azione="conferma-staff">Conferma lo staff</button></div></div>
    <div class="carta">${sceltaDurata()}</div>${cartaCassa()}${elenchi}`;
}

// ---------------- draft iniziale e annuale
function cartaUltimeScelte(d) {
  return `<div class="carta"><h3>Ultime scelte</h3>${d.ultime.length ? d.ultime.slice().reverse().map((x) =>
    `<div class="riga-scelta ${x.club === stato.club.nome ? "mia" : ""}"><b>${x.numero}.</b> ${esc(x.club)} · ${x.giocatore ? esc(x.giocatore) : "passa"}</div>`).join("")
    : '<p class="tenue piccolo">Ancora nessuna.</p>'}
    <div class="bottoni"><button class="bottone secondario piccolo" data-azione="tabellone">Tutte le scelte</button></div></div>`;
}

async function ufficioDraft() {
  const d = stato.draft;
  const iniziale = stato.fase === "draft_iniziale";
  const titolo = iniziale ? "Draft iniziale" : "Draft";
  const lotteria = !iniziale && stato.lotteria && stato.lotteria.length
    ? `<p class="tenue piccolo">Lotteria: ${stato.lotteria.map((n, i) => `${i + 1}ª scelta a ${esc(n)}`).join(", ")}.</p>` : "";
  if (!d.avviato) {
    const tb = await chiama("tabellone_draft");
    return `<div class="carta in-evidenza"><h2>${titolo}</h2>
        <p>Giri a serpentina${tb.ordine ? `: nel primo scegli per <b>${miaPosizione(tb)}°</b>` : ""}, e l'ordine si rovescia a ogni giro.</p>
        <p class="tenue piccolo">Prima di cominciare puoi dare al capo osservatore fino a ${SC().incarichi} incarichi tra i giocatori del draft:
          tocca un giocatore e scegli «Osserva». Ogni incarico restringe la stima. Incarichi dati: ${stato.incarichi.length}.</p>
        <div class="bottoni"><button class="bottone" data-azione="avvia-draft">Comincia il draft</button></div></div>
      ${filtriElenco("Giocatori del draft")}`;
  }
  const mie = d.mie.length ? `Le tue prossime scelte: ${d.mie.slice(0, 5).join(", ")}${d.mie.length > 5 ? "…" : "."}` : "Non hai altre scelte.";
  const v = d.in_vendita;
  if (!d.tocca_a_te) {
    const comandi = calma ? `<button class="bottone" data-azione="pausa">Pausa</button>`
      : `<button class="bottone" data-azione="avanza-draft" data-modo="una">Prossima scelta</button>
        ${d.mie.length ? `<button class="bottone secondario" data-azione="avanza-draft" data-modo="fino_a_me">Fino alla mia scelta</button>` : ""}
        <button class="bottone secondario" data-azione="calma">Avanza tutto con calma</button>
        <button class="bottone secondario" data-azione="completa-draft">Completa il draft</button>
        ${v ? `<button class="bottone secondario" data-azione="che-cosa-volete" data-club="${v.club}" data-id="${esc(v.id)}">Che cosa volete per questa scelta?</button>` : ""}`;
    return `<div class="carta in-evidenza"><h2>${titolo}: sceglie ${esc(d.club)}</h2>
        <p>Scelta <b>${d.scelta}</b> di ${d.totale} · giro ${d.giro}. ${mie}</p>${lotteria}
        <div class="bottoni">${comandi}</div></div>
      ${scambiDraft()}${cartaUltimeScelte(d)}${contaRuoli()}`;
  }
  return `<div class="carta in-evidenza"><h2>${titolo}: tocca a te</h2>
      <p>Scelta <b>${d.scelta}</b> di ${d.totale} · giro ${d.giro}.</p>${lotteria}
      <p class="tenue piccolo">Ruoli che puoi prendere ora: ${d.ruoli_ammessi.map((r) => r.toLowerCase()).join(", ")}.
        Tocca un giocatore per la sua scheda e sceglilo da lì.</p>
      <div class="bottoni"><button class="bottone secondario" data-azione="scelta-auto">Scegli per me</button>
        <button class="bottone secondario" data-azione="completa-draft">Completa il draft</button>
        ${v ? `<button class="bottone secondario" data-azione="cerca-offerte" data-id="${esc(v.id)}">Cedi questa scelta</button>` : ""}</div></div>
    ${scambiDraft()}${contaRuoli()}${filtriElenco("Giocatori del draft")}${cartaUltimeScelte(d)}`;
}

// DEC100: a draft finito ogni giovane che hai scelto firma da esordiente o diventa svincolato. All'inizio firmano tutti;
// la scelta resta nella pagina finché non la confermi.
let rinunceDraft = null;   // {chiave, ids: [id]}

function bottoneFirma(id, firma) {
  const scelto = rinunceDraft.ids.includes(id) !== firma;
  return `<button class="bottone voto ${scelto ? "" : "secondario"}" data-azione="firme-scegli" data-id="${esc(id)}" data-firma="${firma ? "si" : "no"}" aria-pressed="${scelto}">${firma ? "Firma" : "Rinuncia"}</button>`;
}
const bottoniFirma = (id) => bottoneFirma(id, true) + bottoneFirma(id, false);

function riepilogoFirme() {
  const f = stato.firme_draft, via = f.scelte.filter((g) => rinunceDraft.ids.includes(g.id)), firmano = f.scelte.filter((g) => !via.includes(g));
  if (!f.scelte.length) return "";
  const rosa = f.rosa + firmano.length, monte = f.monte + firmano.reduce((s, g) => s + g.contratto.stipendio, 0);
  const nomi = (xs) => xs.map((g) => esc(g.nome)).join(", ");
  const punto = (via.length ? via : firmano).at(-1).nome.endsWith(".") ? "" : ".";   // «Jr.» ha già il suo
  return `<div class="cifre tre">${cifra("rosa", `${rosa} su ${f.massima}`)}${cifra("monte", cr(monte))}${cifra("tetto", tettoT(f.tetto))}</div>
    <p class="piccolo">${firmano.length ? `Firm${firmano.length === 1 ? "a" : "ano"} <b>${nomi(firmano)}</b>` : "Non firma nessuno"}${via.length ? `; divent${via.length === 1 ? "a svincolato" : "ano svincolati"} <b>${nomi(via)}</b>` : ""}${punto}</p>
    ${rosa > f.massima ? `<p class="piccolo t-rossa">Prima della stagione dovrai tagliare: la rosa arriva al massimo a ${f.massima} giocatori.</p>` : ""}`;
}

function ufficioFirmeDraft() {
  const f = stato.firme_draft, uno = f.scelte.length === 1, chiave = `${attiva}|${stato.stagione}`;
  if (!rinunceDraft || rinunceDraft.chiave !== chiave) rinunceDraft = { chiave, ids: [] };
  const voci = f.scelte.map((g) => {
    const k = g.contratto;
    return `<div class="con-bottoni">${voceGiocatore(g, null, ` · scelta ${g.numero}, giro ${g.giro}`)}
      <p class="piccolo">Contratto da esordiente: <b>${cr(k.stipendio)}</b> a stagione per ${stagioni(k.anni)}. Poi puoi tenerlo altre ${stagioni(k.opzione)} a <b>${cr(k.stipendio_opzione)}</b>.</p>
      <div class="bottoni" data-firme="${esc(g.id)}">${bottoniFirma(g.id)}</div></div>`;
  }).join("");
  if (!voci) {   // LEG296: li ha ceduti tutti
    return `<div class="carta in-evidenza"><h2>Nessun giovane da firmare</h2><p>Hai ceduto quelli che avevi scelto.</p>
      <div class="bottoni"><button class="bottone" data-azione="firme-conferma">Continua</button></div></div>${scambiDraft()}${contaRuoli()}`;
  }
  return `<div class="carta in-evidenza"><h2>${uno ? "Il giovane da firmare" : "I giovani da firmare"}</h2>
      <p>Decidi ${uno ? "se firma" : "chi firma"}. Se rinunci a un giovane diventa svincolato: non lo paghi, ma nel mercato lo può prendere chiunque.</p>
      <p class="tenue piccolo">Se invece firma e lo tagli dopo, ${stato.tagli_pieni ? "il suo stipendio resta nel monte per tutte le stagioni del contratto" : "metà del suo stipendio resta nel monte della stagione"}. Tocca un giovane per la sua scheda.</p>
      <div class="lista">${voci}</div></div>
    <div class="carta"><div id="riepilogo-firme">${riepilogoFirme()}</div>
      <div class="bottoni"><button class="bottone" data-azione="firme-conferma">Conferma</button></div></div>
    ${scambiDraft()}${contaRuoli()}`;
}

function scegliFirma(el) {
  const { id, firma } = el.dataset;
  rinunceDraft.ids = rinunceDraft.ids.filter((x) => x !== id);
  if (firma === "no") rinunceDraft.ids.push(id);
  document.querySelector(`[data-firme="${CSS.escape(id)}"]`).innerHTML = bottoniFirma(id);
  $("#riepilogo-firme").innerHTML = riepilogoFirme();
}

async function confermaFirme() {
  const via = stato.firme_draft.scelte.filter((g) => rinunceDraft.ids.includes(g.id));
  if (via.length && !(await conferma({ titolo: `Rinunciare a ${via.map((g) => g.nome).join(" e ")}?`,
    testo: `Divent${via.length === 1 ? "a svincolato" : "ano svincolati"}: dopo non si torna indietro.`, si: "Rinuncia" }))) return;
  await azione("firma_scelte", { rinunce: via.map((g) => g.id) }, "Si prepara la Summer League…");
}

// Una scelta ogni 900 ms finché non tocca all'utente; «Pausa» ferma
async function avanzaConCalma() {
  calma = true;
  disegna();
  try {
    while (calma && !trattativaAperta() && stato && ["draft", "draft_iniziale"].includes(stato.fase) && stato.draft.avviato && !stato.draft.tocca_a_te) {
      const prima = stato.fase;
      const s = await chiama("avanza_draft", { modo: "una" });
      if (s && s.fase) stato = s;
      if (stato.fase !== prima) { nuovaFase(); inCima(); break; }
      if (scheda === "ufficio") disegna(); else testata();
      await pausa(900);
    }
  } catch (e) { avviso(e.message); }
  calma = false;
  disegna();
}

function apriTabellone() {
  return chiediFoglio("tabellone", () => chiama("tabellone_draft"), (tb) => {
    if (!tb.avviato) {
      if (!tb.ordine) return avviso("Il tabellone arriva quando comincia il draft");
      return apriFoglio(`<h2>Ordine del draft iniziale</h2><div class="carta">${tb.ordine.map((c, i) =>
        `<div class="riga-scelta ${c.numero === stato.club.numero ? "mia" : ""}"><b>${i + 1}.</b> ${mini(c)} ${esc(c.nome)}</div>`).join("")}</div>`);
    }
    const giri = new Map();
    for (const r of tb.scelte) {
      if (!giri.has(r.giro)) giri.set(r.giro, []);
      giri.get(r.giro).push(r);
    }
    const riga = (r) => `<div class="riga-scelta ${r.club.numero === stato.club.numero ? "mia" : ""}"><b>${r.numero}.</b> ${esc(r.club.nome)}`
      + `${r.origine ? ` <span class="tenue">(da ${esc(r.origine.nome)})</span>` : ""}`
      + `${r.fatta ? ` · ${r.giocatore ? `<button class="link" data-giocatore="${esc(r.giocatore.id)}">${nomeG(r.giocatore)}</button> <span class="tenue">${esc(r.giocatore.pos)}, ${r.giocatore.eta} anni${r.rinuncia ? " · non firmato" : ""}</span>` : "passa"}` : ""}</div>`;
    apriFoglio(`<h2>Tabellone del draft${tb.iniziale ? " iniziale" : ` · stagione ${tb.stagione}`}</h2>
      ${[...giri].map(([g, righe]) => `<h3>Giro ${g}</h3><div class="carta">${righe.map(riga).join("")}</div>`).join("")}`);
  });
}

// ---------------- lotteria
// LEG165: nella 3-2-1 anche le retrocesse e chi non può riavere la prima scelta o una delle prime 5
const RISERVATA = { 2: "non può avere la 1ª: l'ha avuta l'anno scorso", 6: "non può avere le prime 5: le ha avute nei due draft prima" };
const pallineLotteria = (l, p) => (l.modo === "1994" ? `${p.peso} combinazioni su ${l.partecipanti.reduce((s, x) => s + x.peso, 0)}`
  : l.modo === "1985" ? "una busta come le altre"
  : l.modo === "2027" ? `${p.peso} pallin${p.peso === 1 ? "a" : "e"}${p.retrocessa ? ` · retrocessa, al massimo\u00a0${l.limite}ª` : ""}${p.riservata ? ` · ${RISERVATA[p.riservata]}` : ""}`
  : `${cr(p.peso)} palline`);
// quello che si estrae, in una frase, secondo il formato
const testoLotteria = (l) => (l.modo === "torneo"
  ? "Niente palline: le prime 4 scelte se le giocano in campo le squadre fuori dai playoff, mentre gli altri fanno i playoff. Le altre scelte del primo giro seguono la classifica al contrario."
  : l.modo === "1985"
  ? "Tutte le squadre fuori dai playoff hanno la stessa probabilità: si estrae tutto il loro ordine."
  : l.modo === "2027"
    ? `Si estrae tutto l'ordine della lotteria, una scelta alla volta dalla prima: più palline ha un club, più è probabile che esca presto.
        Le tre peggiori («retrocesse») hanno una pallina in meno ma non scendono oltre ${laN(l.limite)}. Le altre scelte del primo giro seguono la classifica al contrario;
        al secondo giro prima chi era in lotteria, al contrario di come è uscito.`
    : `Le peggiori fuori dai playoff si giocano le prime ${l.scelte} scelte: più ${l.modo === "1994" ? "combinazioni" : "palline"} ha un club, più è probabile che esca.
        Le altre scelte del primo giro seguono la classifica al contrario.`);

// LEG162-LEG163: accanto a ogni club, chi ha la sua scelta se non è più sua (protetta o in coppia)
const chiHa = (p) => (p.ha_scelta && p.ha_scelta.club !== p.club.numero ? ` · scelta di ${esc(p.ha_scelta.testo)}` : "");

function tabellaLotteria(l) {
  return `<div class="lista">${l.partecipanti.map((p) => `<div class="voce ${p.club.numero === stato.club.numero
    || (p.ha_scelta && p.ha_scelta.club === stato.club.numero) ? "mia" : ""}">${mini(p.club)}
      <div class="corpo"><div class="nome">${esc(p.club.nome)}</div><div class="dett">${pallineLotteria(l, p)}${chiHa(p)}</div></div>
      <div class="valore">${num(p.probabilita)}%<small>prima scelta</small></div></div>`).join("")}</div>`;
}

// Quanti posti ha guadagnato (freccia su) o perso (giù)
const frecciaSalto = (n) => (n > 0 ? `<span class="sale" title="${n === 1 ? "1 posto" : `${n} posti`} più su">▲ ${n}</span>`
  : n < 0 ? `<span class="scende" title="${n === -1 ? "1 posto" : `${-n} posti`} più giù">▼ ${-n}</span>` : "");
// Le graduatorie degli esperti: il salto dall'uscita prima; chi prima non c'era è nuovo
const saltoUscita = (r, primaUscita) => (primaUscita ? "" : r.prima == null ? '<span class="etichetta">nuovo</span>' : frecciaSalto(r.prima - r.posizione));

// DEC59: una posizione della lotteria svelata: numero, club, quanti posti ha guadagnato o perso, chi usa la scelta
function rigaRivelata(p) {
  const mia = p.club.numero === stato.club.numero || (p.usa && p.usa.numero === stato.club.numero);
  const salto = frecciaSalto(p.salto);
  const usa = p.usa && p.usa.numero !== p.club.numero ? ` · la usa <b>${esc(p.usa.nome)}</b>` : "";
  return `<div class="pallina-estratta ${mia ? "mia" : ""}"><span class="palla-numero">${p.numero}</span>${mini(p.club)}
    <div><b>${esc(p.club.nome)}</b> ${salto}<div class="tenue piccolo">prima della lotteria era ${p.prima}ª${usa}${p.esito ? ` · ${esc(p.esito)}` : ""}</div></div></div>`;
}

async function ufficioLotteria() {
  const l = await chiama("lotteria");
  return `<div class="carta in-evidenza"><h2>Lotteria del draft</h2><p class="tenue piccolo">Formato: ${esc(l.nome)}.</p>
      <p class="tenue piccolo">${testoLotteria(l)}</p>
      <div class="bottoni"><button class="bottone" data-azione="estrai">Estrai le palline</button></div></div>
    ${gruppo("", righePareri())}<div class="carta"><h3>Chi partecipa</h3>${tabellaLotteria(l)}</div>${cartaAnticipati()}`;
}

// DEC59: dopo l'estrazione le posizioni della lotteria si svelano una alla volta, dalla peggiore alla prima
let rivelazioneAperta = null;

async function estraiLotteria() {
  const s = await azione("estrai_lotteria", {}, "Estraggo le palline…");
  if (!s) return;
  try {
    const l = await chiama("lotteria");
    const posti = l.rivelazione || [];
    apriFoglio(`<h2>Lotteria del draft</h2>
      <p class="tenue piccolo">Si svelano le posizioni della lotteria ${dallaN(posti.length)} alla prima.</p>
      <div id="palline" class="palline"></div>
      <div class="bottoni"><button class="bottone secondario" data-azione="mostra_lotteria" id="mostra-lotteria">Mostra tutto</button></div>
      <p class="tenue piccolo">Le altre scelte del primo giro seguono la classifica al contrario${l.modo === "2027" ? ", tra chi non era in lotteria" : ""}.</p>`);
    const box = $("#palline");
    let fatte = 0;
    const svela = () => {
      if (!box.isConnected || fatte >= posti.length) return false;
      box.insertAdjacentHTML("beforeend", rigaRivelata(posti[fatte]));
      fatte += 1;
      if (fatte >= posti.length) { const b = $("#mostra-lotteria"); if (b) b.remove(); }
      return true;
    };
    const timer = setInterval(() => {
      if (!svela()) { clearInterval(timer); return; }
      box.lastElementChild.scrollIntoView({ block: "nearest", behavior: "smooth" });
    }, 1100);
    rivelazioneAperta = () => { clearInterval(timer); while (svela()); };
  } catch (e) { avviso(e.message); }
}

// ---------------- DEC113: provini prima del draft
// Prima si scelgono i giovani da invitare, poi si leggono i rapporti. La scelta resta nella pagina finché non si comincia.
let sceltaProvini = null;   // {chiave, ids: [id], nomi: {id: nome}, inviti}

const quantiProvini = (n) => (n === 1 ? "un provino" : `${n} provini`);
const bottoneProvino = (id, nome) => {
  const dentro = sceltaProvini.ids.includes(id);
  return `<button class="tocca-convocato ${dentro ? "dentro" : ""}" data-azione="provini-tocca" data-id="${esc(id)}" data-nome="${esc(nome)}" aria-pressed="${dentro}" aria-label="Invita ${esc(nome)} a un provino">${dentro ? "✓" : "+"}</button>`;
};
const voceProvino = (g, r) => `<div class="riga-convocato">${voceInOrdine(r, g, ` · previsto ${g.posto}°`)}${g.viene ? bottoneProvino(g.id, g.nome) : '<span class="tenue piccolo non-viene">non viene</span>'}</div>`;

function htmlSceltaProvini() {
  const x = sceltaProvini, liberi = x.inviti - x.ids.length;
  return `<div class="cifre">${cifra("invitati", `${x.ids.length} su ${x.inviti}`)}${cifra("li sceglie lo staff", liberi)}</div>
    ${x.ids.length ? `<p class="piccolo">I tuoi inviti: ${x.ids.map((id) => esc(x.nomi[id])).join(", ")}.</p>` : ""}`;
}

function aggiornaProvini() {
  $("#scelta-provini").innerHTML = htmlSceltaProvini();
  document.querySelectorAll('[data-azione="provini-tocca"]').forEach((b) => { b.outerHTML = bottoneProvino(b.dataset.id, b.dataset.nome); });
  if ($("#elenco")) ultimoElenco = $("#elenco").innerHTML;
}

function toccaProvino(el) {
  const { id, nome } = el.dataset, x = sceltaProvini;
  if (x.ids.includes(id)) x.ids = x.ids.filter((k) => k !== id);
  else if (x.ids.length >= x.inviti) return avviso(`Puoi invitarne ${x.inviti}: prima togline uno`);
  else { x.ids.push(id); x.nomi[id] = nome; }
  aggiornaProvini();
}

const GIUDIZI_PROVINO = { meglio: ["verde", "meglio di quanto pensavi"], conferma: ["", "conferma quello che sapevi"], meno: ["rossa", "meno di quanto pensavi"] };

// LEG264: che cosa cambia dopo il provino
function testoRapportoProvino(g, r) {
  const [colore, testo] = GIUDIZI_PROVINO[r.giudizio];
  const area = (a) => nomeCodice("aree", a).toLowerCase();
  const p = g.potenziale;
  const cambi = p && r.boom != null ? [["BOOM", r.boom, p.boom], ["BUST", r.bust, p.bust]].filter(([, a, b]) => a !== b).map(([k, a, b]) => `${k} da ${a}% a ${b}%`) : [];
  return `<div class="etichette"><span class="etichetta ${colore}">${testo}</span></div>
    <p class="piccolo">Stima: era ${r.min}–${r.max}, ora ${stimaB(g, "stretto")}.${cambi.length ? ` ${cambi.join(", ")}.` : ""}
      Punti forti: ${r.forti.map(area).join(" · ")}. Da migliorare: ${area(r.debole)}.${g.carattere ? ` Carattere: ${esc(g.carattere.toLowerCase())}.` : ""}
      ${r.altri ? `L'${r.altri === 1 ? "ha visto anche un altro club" : `hanno visto anche altri ${r.altri} club`}.` : "Non l'ha visto nessun altro."}</p>`;
}

async function ufficioProvini() {
  const d = await chiama("provini");
  const mie = d.mie.length ? `Scegli con ${d.mie.length === 1 ? "il numero" : "i numeri"} <b>${d.mie.slice(0, 6).join(", ")}</b> su ${d.scelte}.` : "Quest'anno non hai scelte, ma chi non viene scelto diventa svincolato.";
  const lotteria = stato.lotteria && stato.lotteria.length ? `<p class="tenue piccolo">Lotteria: ${stato.lotteria.map((n, i) => `${i + 1}ª scelta a ${esc(n)}`).join(", ")}.</p>` : "";
  if (d.fatti) {
    return `<div class="carta in-evidenza"><h2>Provini finiti</h2><p>${mie}</p>
        <p class="tenue piccolo">Dei giovani che hai visto ora hai una stima più precisa, e nella loro scheda trovi le capacità. Al draft li riconosci da «provino fatto».</p>
        <div class="bottoni"><button class="bottone" data-azione="provini-chiudi">Vai al draft</button></div></div>${scambiDraft()}
      <div class="carta"><h3>I tuoi rapporti</h3>${d.visti.length ? `<div class="lista">${d.visti.map((g) =>
    `<div class="con-bottoni">${voceGiocatore({ ...g, provino: false }, null, ` · previsto ${g.posto}°`)}${testoRapportoProvino(g, g.rapporto)}</div>`).join("")}</div>`
    : '<p class="tenue piccolo">Nessun giovane da vedere: li conosci già tutti.</p>'}</div>`;
  }
  const chiave = `${attiva}|${stato.stagione}`;
  if (!sceltaProvini || sceltaProvini.chiave !== chiave) sceltaProvini = { chiave, ids: [], nomi: {} };
  sceltaProvini.inviti = d.inviti;
  sceltaProvini.proposti = d.proposti;
  return `<div class="carta in-evidenza"><h2>Provini prima del draft</h2>
      <p>Invita fino a ${d.inviti} giovani e guardali da vicino: di ognuno ricevi un rapporto. ${mie}</p>
      <p class="tenue piccolo">${d.dal > 1 ? `Chi è previsto prima ${dalN(d.dal).replace(/^da/, "de")} posto non viene: si aspetta di essere scelto molto prima.` : "Con la tua posizione vengono tutti."}
        Il rapporto è più preciso con un buon capo osservatore. I posti che lasci liberi li riempie lui.</p>${lotteria}
      <div id="scelta-provini">${htmlSceltaProvini()}</div>
      <div class="bottoni"><button class="bottone" data-azione="provini-fai">Comincia i provini</button>
        ${d.proposti.length ? '<button class="bottone secondario" data-azione="provini-staff">Mostrami chi sceglierebbe lo staff</button>' : ""}</div></div>
    ${scambiDraft()}${filtriElenco("I giovani del draft")}`;
}

function proviniDelloStaff() {
  const x = sceltaProvini;
  x.ids = x.proposti.map((g) => g.id);
  x.proposti.forEach((g) => { x.nomi[g.id] = g.nome; });
  aggiornaProvini();
}

// ---------------- pre-stagione e regular season
const TESTI_PRIORITA = {
  massima: "Come una partita decisiva: rotazione corta, più minuti ai migliori, nessuno riposa.",
  normale: "Decide il tecnico, secondo quanto conta la partita.",
  riposo: "Come una partita poco importante: più spazio alle riserve, le stelle stanche restano fuori.",
};
const COLORI_IMPORTANZA = { importante: "gialla", decisiva: "rossa" };
const etichettaImportanza = (k) => `<span class="etichetta ${COLORI_IMPORTANZA[k] || ""}">${esc(SC().importanze[k].toLowerCase())}</span>`;

// DEC74: quanto conta la prossima gara per il tecnico, e perché
function rigaImportanza() {
  const i = stato.importanza;
  if (!i) return "";
  const cambia = i.livello !== i.giudizio ? `<br>Con la tua priorità vale come ${etichettaImportanza(i.livello)}` : "";
  return `<p class="piccolo importanza">Per il tecnico: ${etichettaImportanza(i.giudizio)}${i.motivo ? ` <span class="tenue">${esc(i.motivo)}</span>` : ""}${cambia}</p>`;
}

// DEC114: rivalità, scontri diretti ed ex
const etichettaRivali = (r) => (r.livello ? `<span class="etichetta ${r.livello === 2 ? "rossa" : "gialla"}">${esc(r.nome.toLowerCase())}</span>` : "");
const COME_EX = {
  ceduto: "l'ha ceduto", tagliato: "l'ha tagliato", scoperto: "non l'ha protetto nel draft di espansione", partito: "se n'è andato da svincolato",
};
function testoScontri(r) {
  const [v, p] = r.gare, [sv, sp] = r.serie;
  if (!v && !p) return "ancora nessuna partita";
  return `${v} ${v === 1 ? "vinta" : "vinte"} e ${p} ${p === 1 ? "persa" : "perse"}${sv || sp ? ` · serie dei playoff ${sv}-${sp}` : ""}`;
}

// la prossima gara vista dalla memoria dei club: niente se con l'avversario non c'è niente da raccontare
function rigaSfida() {
  const r = stato.sfida;
  if (!r) return "";
  const ex = r.ex.map((x) => `<button class="link" data-giocatore="${esc(x.id)}">${nomeG(x)}</button> <span class="tenue">(${x.tuo
    ? "tuo, ritrova la sua ex squadra" : x.come === "partito" ? "ti ha lasciato da svincolato" : "vuole dimostrare qualcosa"})</span>`).join(", ");
  return `<p class="piccolo importanza">${r.livello ? `${etichettaRivali(r)} ` : ""}<span class="tenue">Scontri diretti: ${testoScontri(r)}</span></p>
    ${ex ? `<p class="piccolo">Ex in campo: ${ex}.</p>` : ""}`;
}

// la carta della pagina di un club: i suoi rivali, dal più sentito, e i suoi scontri con te
function cartaRivali(r) {
  const righe = r.rivali.map((x) => `<button class="voce" data-rosa="${x.club.numero}">${mini(x.club)}<div class="corpo"><div class="nome">${esc(x.club.nome)}</div>
    <div class="dett">${x.sempre ? "rivali di sempre · " : ""}${testoScontri(x)}</div></div>${etichettaRivali(x)}</button>`).join("");
  const te = r.contro_di_te;
  return `<div class="carta"><h3>Rivali</h3>${te ? `<p class="piccolo">Contro di te: ${testoScontri({ gare: [te.gare[1], te.gare[0]], serie: [te.serie[1], te.serie[0]] })}.</p>` : ""}
    ${righe ? `<div class="lista">${righe}</div>` : '<p class="tenue piccolo">Nessuno, per ora.</p>'}
    <p class="tenue piccolo">Tra rivali le partite contano di più e muovono di più il morale. Le rivalità nascono nei playoff e nelle gare secche, o quando una stella passa dall'altra parte, e si raffreddano ogni estate.</p></div>`;
}

const rigaEx = (xs) => (xs || []).map((x) => `<p class="piccolo">Ex di <b>${esc(x.club.nome)}</b>: ${COME_EX[x.come]}. ${x.come === "partito"
  ? "In casa loro lo fischiano" : "Contro di loro vuole dimostrare qualcosa"}, fino alla stagione ${x.fino}.</p>`).join("");

// Un club in una riga dei risultati: stemma verso il bordo e nome breve, più piccolo se una parola lunga si spezzerebbe
function clubRiga(c, destra = false, vince = false) {
  const nome = nomeBreve(c.nome), lungo = nome.split(" ").some((p) => p.length > 9);
  const testo = `<span${lungo ? ' class="lungo"' : ""}>${esc(nome)}</span>`;
  return `<span class="squadra${destra ? " destra" : ""}${vince ? " vince" : ""}">${destra ? testo + mini(c) : mini(c) + testo}</span>`;
}

function rigaRisultato(r) {
  const mia = [r.casa.numero, r.ospite.numero].includes(stato.club.numero);
  const ts = r.supplementari ? ` <small>${r.supplementari > 1 ? `${r.supplementari} t.s.` : "d.t.s."}</small>` : "";
  const dentro = `${clubRiga(r.casa)}<b class="punteggio">${r.punti[0]}–${r.punti[1]}${ts}</b>${clubRiga(r.ospite, true)}`;
  const classe = mia ? "mio" : "";
  return r.dettaglio ? `<button class="risultato ${classe}" data-partita="${esc(r.chiave)}">${dentro}</button>`
    : `<div class="risultato ${classe}">${dentro}</div>`;
}

// DEC134: riposo e viaggio di una squadra prima di una partita, a parole
const diFila = (g) => Boolean(g.tu && g.tu.giorni === 1);
const testoRiposo = (r) => (r.giorni == null ? "riposo lungo" : r.giorni === 1 ? "in campo anche ieri" : r.giorni === 2 ? "1 giorno di riposo" : `${r.giorni - 1} giorni di riposo`);
const testoKm = (km) => (km ? `${intero(km)} km di viaggio` : "nessun viaggio");
function rigaRiposo(g) {
  if (!g.tu) return "";
  const peso = (r) => (r.giorni === 1 ? "t-rossa" : "");
  const riga = (nome, r) => `<div class="riga-riposo"><span class="tenue">${nome}</span><span><b class="${peso(r)}">${testoRiposo(r)}</b>, ${testoKm(r.km)}</span></div>`;
  return `<div class="riposi piccolo">${riga("La tua squadra", g.tu)}${riga(esc(g.avversario.nome), g.loro)}</div>`;
}

function cartaProssima(cal, cl) {
  const s = stato;
  // con un numero dispari di squadre una giornata a testa per girone è di riposo
  const riposo = cal.gare.find((x) => !x.giocata && x.riposo && x.giornata === cl.giornata + 1);
  const g = cal.gare.find((x) => !x.giocata && !x.riposo);
  const ultima = [...cal.gare].reverse().find((x) => x.giocata && !x.riposo);
  // DEC49: due modi di giocare, la prossima partita o fino a una data (dal calendario). Se prima della prossima
  // partita c'è un riposo, si gioca fino al suo giorno; se nel girone non ne restano, si gioca la giornata di riposo.
  const fine = cl.giornata < cl.meta ? cl.meta : cl.giornate;
  let prossima = "";
  if (g && g.giornata <= fine) {
    prossima = g.giornata === cl.giornata + 1
      ? '<button class="bottone" data-azione="gioca" data-fino="giornata">Gioca la prossima partita</button>'
      : `<button class="bottone" data-azione="gioca" data-data="${g.data}">Gioca la prossima partita</button>`;
  } else if (cl.giornata < cl.giornate) {
    prossima = '<button class="bottone" data-azione="gioca" data-fino="giornata">Gioca la giornata (riposi)</button>';
  }
  return `<div class="carta in-evidenza"><h3>${g ? `Prossima partita · giornata ${g.giornata} di ${cl.giornate}` : cl.giornata < cl.giornate ? "Ultima giornata: riposi" : "Regular season finita"}</h3>
    ${riposo ? `<p class="piccolo">Giornata ${riposo.giornata}, ${dataLunga(riposo.data)}: riposi, la tua squadra non gioca.</p>` : ""}
    ${g ? `<div class="voce">${mini(g.avversario)}<div class="corpo"><div class="nome">${g.in_casa ? "In casa" : "In trasferta"} contro ${esc(g.avversario.nome)}</div>
      <div class="dett">${maiuscola(dataLunga(g.data))}${g.coppa ? " · vale anche per la coppa" : ""}</div></div></div>${rigaRiposo(g)}${rigaImportanza()}${rigaSfida()}` : ""}
    ${ultima ? `<p class="tenue piccolo">Ultima: ${ultima.vinta ? "vinta" : "persa"} ${ultima.punti[0]}-${ultima.punti[1]} contro ${esc(ultima.avversario.nome)}.</p>` : ""}
    <div class="bottoni">${prossima}
      ${cal.simula ? '<button class="bottone secondario" data-azione="vai-calendario">Gioca fino a una data</button>' : ""}</div>
    <div class="campo"><label>Priorità delle prossime gare</label><div class="chips">${SC().priorita.map((p) =>
      `<button class="chip ${s.priorita === p ? "attiva" : ""}" data-azione="priorita" data-priorita="${p}">${maiuscola(p)}</button>`).join("")}</div>
      <div class="tenue piccolo">${TESTI_PRIORITA[s.priorita] || ""}</div></div>${rigaRotazioneBreve()}</div>`;
}

function cartaUltima(cl) {
  if (!cl.ultima.length) return "";
  return `<div class="carta"><h3>Giornata ${cl.giornata}</h3><div class="risultati">${cl.ultima.map(rigaRisultato).join("")}</div></div>`;
}

function cartaClassifica(tutta) {
  if (!tutta.righe.length || !tutta.giornata) return "";
  const mio = (r) => r.club.numero === stato.club.numero;
  const cl = { ...tutta, ...gruppiClassifica(tutta).find((g) => g.righe.some(mio)) };
  const i = cl.righe.findIndex(mio);
  const da = Math.max(0, Math.min(i - 3, cl.righe.length - 7));
  return `<div class="carta"><h3>Classifica${cl.nome ? ` · ${esc(cl.nome)}` : ""}${cl.finale ? "" : " provvisoria"}</h3><table class="tabella"><thead><tr><th></th><th class="sx">Club</th><th>V</th><th>P</th><th>%</th><th>Serie</th></tr></thead><tbody>
    ${cl.righe.slice(da, da + 7).map((r) => `<tr class="${r.club.numero === stato.club.numero ? "mia" : ""}"><td>${r.posizione}</td>
      <td class="sx"><span class="club-riga">${mini(r.club)}<span>${esc(r.club.nome)}</span></span></td><td>${r.vinte}</td><td>${r.perse}</td>
      <td>${num(r.percentuale * 100, 0)}</td><td>${esc(r.striscia)}</td></tr>`).join("")}</tbody></table>
    ${cl.nome ? `<p class="piccolo sotto">In tutta la lega sei ${tutta.righe.find(mio).posizione}° su ${tutta.righe.length}. <button class="link" data-azione="vai-totale">Classifica totale</button></p>` : ""}</div>`;
}

function cartaSquadra() {
  const s = stato;
  const discorso = s.puo_parlare ? `<div class="campo"><label>Discorso alla squadra</label><div class="chips">${Object.entries(SC().toni).map(([k, nome]) =>
    `<button class="chip" data-azione="discorso" data-tono="${k}">${esc(nome)}</button>`).join("")}</div>
    <div class="tenue piccolo">Un discorso per girone e uno prima dei playoff: scegli il tono secondo il momento.</div></div>` : "";
  return `<div class="carta"><h3>Squadra</h3><div class="cifre">${s.morale != null ? cifra("morale", num(s.morale, 0)) : ""}
      ${s.posizione ? cifra("posizione", `${s.posizione}°`) : ""}${cifra("fiducia", s.fiducia)}${cifra("obiettivo", `${s.obiettivo[0]}°–${s.obiettivo[1]}°`)}</div>${discorso}</div>`;
}

function testoEsito(e) {
  const voci = { quintetto: "quintetto", dimensione: "gioco", giovani: "giovani" };
  const parti = Object.entries(e || {}).map(([k, v]) => `${voci[k] || k}: ${v >= 1 ? "sì" : v <= 0 ? "no" : `in parte (${num(v * 100, 0)}%)`}`);
  return parti.length ? `<p class="piccolo"><b>Risposta del tecnico</b> · ${parti.join(" · ")}</p>` : "";
}

function cartaMandato(t) {
  const m = stato.mandato || {};
  const [dim, verso] = m.dimensione || [null, 1];
  return `<div class="carta"><h3>Mandato al tecnico</h3>
    ${t ? `<p class="tenue piccolo"><button class="link" data-tecnico="${esc(t.id)}">${esc(t.nome)}</button> gioca con il quintetto ${esc(String(t.quintetto).toLowerCase())}.
      Puoi chiedergli fino a tre cose: più ti allontani dalle sue idee, meno ti ascolta.</p>` : ""}
    <div class="campo"><label for="m-quintetto">Quintetto</label><select id="m-quintetto"><option value="">Lo sceglie il tecnico</option>
      ${SC().quintetti.map((q) => `<option ${m.quintetto === q ? "selected" : ""}>${esc(q)}</option>`).join("")}</select></div>
    <div class="due"><div class="campo"><label for="m-dimensione">Gioco</label><select id="m-dimensione"><option value="">Come vuole il tecnico</option>
        ${Object.entries(opzioni.nomi.dimensioni || {}).map(([k, nome]) => `<option value="${k}" ${dim === k ? "selected" : ""}>${esc(nome)}${t && t.dimensioni[k] != null ? ` (${t.dimensioni[k]})` : ""}</option>`).join("")}</select></div>
      <div class="campo"><label for="m-verso">Verso</label><select id="m-verso"><option value="1" ${verso === 1 ? "selected" : ""}>Di più</option>
        <option value="-1" ${verso === -1 ? "selected" : ""}>Di meno</option></select></div></div>
    <label class="spunta"><input type="checkbox" id="m-giovani" ${m.giovani ? "checked" : ""}> Più minuti ai giovani</label>
    ${stato.esito_mandato ? testoEsito(stato.esito_mandato) : ""}
    <div class="bottoni"><button class="bottone secondario" data-azione="mandato">Dai il mandato</button></div></div>`;
}

function cartaAllenamento() {
  const a = stato.allenamento, sc = SC();
  const piani = a.piani.length ? `<div class="lista">${a.piani.map((p) => `<div class="voce"><div class="corpo">
      <div class="nome"><button class="link" data-giocatore="${esc(p.id)}">${nomeG(p)}</button></div><div class="dett">${esc(sc.piani[p.tipo] || p.tipo)}</div></div>
      <button class="bottone piccolo secondario" data-azione="togli-piano" data-id="${esc(p.id)}">Togli</button></div>`).join("")}</div>`
    : '<p class="tenue piccolo">Nessun piano.</p>';
  const nuovo = a.piani.length < sc.posti_piani ? '<button class="bottone secondario piccolo" data-azione="piano">Dai un piano</button>' : "";
  return `<div class="carta"><h3>Allenamento</h3>
    <div class="campo"><label>Intensità</label><div class="chips">${sc.intensita.map((k) =>
      `<button class="chip ${a.intensita === k ? "attiva" : ""}" data-azione="intensita" data-intensita="${k}">${maiuscola(k)}</button>`).join("")}</div>
      <div class="tenue piccolo">Più intensa: intesa e piani crescono più in fretta, ma si recupera meno e ci si fa male più spesso in allenamento.</div></div>
    <div class="campo"><label>Piani individuali (${a.piani.length} di ${sc.posti_piani})</label>${piani}</div>
    <div class="bottoni">${nuovo}<button class="bottone secondario piccolo" data-azione="piani-auto">Li sceglie il tecnico</button></div></div>`;
}

function cartaRapporto(r) {
  if (!r) return "";
  if (!r.attivo) return `<div class="carta"><h3>Rapporto dell'analista</h3><p class="tenue piccolo">${esc(r.motivo)}.</p></div>`;
  return `<div class="carta"><h3>Rapporto dell'analista</h3>
    <p class="tenue piccolo">${esc(r.analista)} (analisi dei dati ${r.analisi}) segnala, tra i giocatori degli altri club che conosci meno, chi rende più di quanto lo stimi.
      Può essere un giocatore che sottovaluti o solo una buona stagione: per saperlo, fallo osservare.</p>
    ${r.giocatori.length ? `<div class="lista">${r.giocatori.map((g) => voceGiocatore(g, `${num(g.valutazione)}<small>val. a partita</small>`, ` · stima ${stimaB(g, "stretto")}`)).join("")}</div>`
      : '<p class="tenue piccolo">Per ora nessuno.</p>'}</div>`;
}

// DEC123: sotto quello che c'è da fare adesso, il resto dell'Ufficio a righe, in quattro gruppi. Mandato, allenamento e
// schemi ci sono quando si possono cambiare; scambi e presidente stanno in cima, aperti, quando aspettano una risposta.
const aspettaScambi = () => Boolean(stato.scambi && (stato.scambi.ricevute.length || stato.scambi.controproposte.length));
function gruppiUfficio({ cl = null, tecnico = null, rapporto = null, lavoro = false } = {}) {
  const s = stato, u = s.umore, sp = s.spogliatoio, p = s.presidenza, a = s.allenamento, k = s.conti || {};
  const mia = cl && cl.ultima.find((r) => [r.casa.numero, r.ospite.numero].includes(s.club.numero));
  const riga = cl && cl.righe.find((r) => r.club.numero === s.club.numero);
  const vinta = mia && (mia.casa.numero === s.club.numero) === (mia.punti[0] > mia.punti[1]);
  const mandati = Object.entries(s.mandato || {}).filter(([, v]) => (Array.isArray(v) ? v[0] : v)).length;
  const [scadono, anticipati] = !s.mercato_stagione ? [[], s.anticipati || []]
    : [(s.anticipati || []).filter((x) => x.anni === 1), (s.anticipati || []).filter((x) => x.anni > 1)];
  const rosso = k.rosso || (k.attesa != null && k.attesa < 0);
  return gruppo("Squadra", [
    tendina("squadra", cartaSquadra(), s.puo_parlare ? "puoi fare un discorso" : s.morale != null ? `morale ${num(s.morale, 0)}` : "", { titolo: "Morale e obiettivo", colore: s.puo_parlare ? "t-accento" : "" }),
    u && tendina("umore", cartaUmoreSquadra(), u.scontenti.length ? `${u.scontenti.length} ${u.scontenti.length === 1 ? "scontento" : "scontenti"}` : `media ${u.media}`, { colore: u.scontenti.length ? "t-rossa" : "" }),
    sp && tendina("spogliatoio", cartaSpogliatoio(), sp.conferenza === 0 ? "puoi parlare ai media" : `pressione ${sp.livello}`),
    lavoro && s.schemi && tendina("schemi", cartaSchemi(), `${esc(s.schemi.attacco.nome)} · ${esc(s.schemi.difesa.nome)}`),
    lavoro && tendina("mandato", cartaMandato(tecnico), mandati ? `${mandati} ${mandati === 1 ? "richiesta" : "richieste"}` : "decide lui"),
    lavoro && a && tendina("allenamento", cartaAllenamento(), `${esc(a.intensita)} · ${a.piani.length} ${a.piani.length === 1 ? "piano" : "piani"} su ${SC().posti_piani}`)])
  + gruppo("Mercato", [
    s.scambi && !aspettaScambi() && tendina("scambi", cartaFinestra(), testoFinestra() || "aperti", { titolo: "Scambi" }),
    tendina("svincolati", cartaMercatoStagione(), s.mercato_stagione ? `fino alla giornata ${s.mercato_stagione.fino_giornata}` : "", { titolo: "Svincolati" }),
    tendina("scadenza", cartaRinnovabili(scadono, true), giocatori(scadono.length)),
    tendina("anticipati", cartaRinnovabili(anticipati, false), giocatori(anticipati.length)),
    rapporto && tendina("rapporto", cartaRapporto(rapporto), !rapporto.attivo ? "fermo" : rapporto.giocatori.length ? `${rapporto.giocatori.length} ${rapporto.giocatori.length === 1 ? "segnalato" : "segnalati"}` : "nessuno")])
  + gruppo("Lega e club", [
    cl && tendina("giornata", cartaUltima(cl), mia ? `${vinta ? "vinta" : "persa"} ${mia.punti[0]}–${mia.punti[1]}` : "riposavi", { colore: mia ? (vinta ? "t-verde" : "t-rossa") : "" }),
    cl && riga && tendina("classifica", cartaClassifica(cl), `${riga.posizione}° · ${riga.vinte}–${riga.perse}`),
    p && !richiestaNuova() && tendina("presidenza", cartaPresidenza(), p.oggi ? "una richiesta in corso" : "nessuna richiesta"),
    tendina("cassa", cartaCassa(), rosso ? (k.rosso ? "in debito" : "chiuderai in rosso") : `${importo(s.cassa)} in cassa`, { colore: rosso ? "t-rossa" : "" }),
    tendina("staff", cartaStaff(), s.incarichi && s.incarichi.length ? `osserva ${giocatori(s.incarichi.length)}` : s.tecnico ? esc(s.tecnico.nome) : "senza tecnico"),
    tendina("notizie", cartaNotizie(), s.notizie.length ? esc(s.notizie[0].t) : "")]);
}

// Quello che aspetta una risposta: resta aperto e in cima
const daRispondere = () => (richiestaNuova() ? cartaPresidenza() : "") + (aspettaScambi() ? cartaFinestra() : "");

async function ufficioStagione() {
  const s = stato;
  const pre = s.fase === "prestagione";
  const [cal, cl, rap, tec] = await Promise.all([chiama("calendario"), chiama("classifica"), pre ? null : chiama("rapporto"),
    s.tecnico ? chiama("tecnico", { id: s.tecnico.id }) : null]);
  const obiettivo = pre ? `<div class="carta"><h2>Stagione ${s.stagione}</h2>
      <p>La proprietà chiede di chiudere tra ${ilN(s.obiettivo[0])} e ${ilN(s.obiettivo[1])} posto. Fiducia: ${s.fiducia}.</p>
      ${s.esperti ? `<p class="piccolo">Per gli esperti sei ${s.esperti}° su ${s.club_lega.length}: <button class="link" data-azione="vai-forza">classifica di forza</button>.</p>` : ""}
      <p class="tenue piccolo">Prima della prima giornata: dai il mandato al tecnico, scegli gli schemi e le gerarchie, l'intensità degli allenamenti e fino a ${SC().posti_piani} piani individuali.</p></div>` : "";
  return obiettivo + daRispondere() + cartaProssima(cal, cl) + gruppiUfficio({ cl, tecnico: tec, rapporto: rap, lavoro: true });
}

// LEG309: con le squadre NBA vere, prima che gli altri club guardino gli svincolati dell'inizio
const SCEGLI_PRIMA = "<b>Scegli per primo:</b> appena firmi uno svincolato, o quando giochi la prima partita, firmano anche le altre squadre.";
// DEC54: in stagione gli svincolati firmano subito, finché mancano almeno 10 giornate
function cartaMercatoStagione() {
  const m = stato.mercato_stagione;
  if (!m || !m.aperto) return "";
  const r = stato.rosa;
  return `<div class="carta"><h3>Svincolati · fino alla giornata ${m.fino_giornata}</h3>
    ${m.scegli_prima ? `<p class="piccolo">${SCEGLI_PRIMA}</p>` : ""}
    <p class="tenue piccolo">Se offri almeno quello che chiede e il tetto lo permette, firma subito; ogni offerta rifiutata lo rende un po' più esigente.
      Lo stipendio minimo di quest'anno è <b>${cr(stato.stipendio_minimo)}</b>.
      ${r >= stato.rosa_massima ? `La tua rosa è piena (${r}): per fare posto taglia qualcuno dalla sua scheda; ${taglioBreve()}.` : `In rosa hai ${r} giocatori su ${stato.rosa_massima}.`}${stato.posto_infortunio ? " Hai un posto in più per un infortunio lungo, fino a fine stagione." : ""}
      ${stato.posti_giovani ? `Posti per i giovani: ${stato.giovani.length} su ${stato.posti_giovani}.` : ""}</p>
    <div class="bottoni"><button class="bottone secondario piccolo" data-azione="vai-svincolati">Cerca uno svincolato</button></div></div>`;
}

// ---------------- Final Eight (o Four), metà stagione, playoff
function puntiAltaBassa(s, r) {
  return r.casa === s.alta.numero ? [r.punti[0], r.punti[1]] : [r.punti[1], r.punti[0]];
}

// Una serie (o gara secca) del tabellone: le serie dei playoff aprono il loro foglio, le gare secche la partita
function rigaSerie(s) {
  const serie = s.chiave.startsWith("p");
  const g = s.gare[0];
  const [a, b] = serie ? s.vittorie : g ? puntiAltaBassa(s, g) : ["", ""];
  const v = s.vincente && s.vincente.numero;
  const dentro = `${clubRiga(s.alta, false, v === s.alta.numero)}<b class="punteggio">${g || serie ? `${a}–${b}` : "–"}</b>`
    + clubRiga(s.bassa, true, v === s.bassa.numero);
  const classe = `risultato ${s.utente ? "mio" : ""}`;
  if (serie && s.gare.length) return `<button class="${classe}" data-serie="${esc(s.chiave)}">${dentro}</button>`;
  if (!serie && g && g.dettaglio) return `<button class="${classe}" data-partita="${esc(g.chiave)}">${dentro}</button>`;
  return `<div class="${classe}">${dentro}</div>`;
}

// DEC71: il tabellone disegnato: le due metà ai lati, la finale in mezzo. Scorre di lato dentro la sua carta e si apre
// (centraBracket) sulla serie dell'utente ancora in corsa, altrimenti sul turno in corso: dalle semifinali in poi al
// centro, dove si vedono tutte e due
const postoMio = (p) => p.club && p.club.numero === stato.club.numero;

function incontroBracket(x, turno, vuoto, segui) {
  const posti = x.posti.map((p) => `<span class="posto ${p.vince ? "vince" : x.finito ? "perde" : ""} ${postoMio(p) ? "mio" : ""}">
    <small>${p.testa ?? ""}</small>${p.club ? mini(p.club) : ""}<span class="nome">${p.club ? esc(nomeBreve(p.club.nome)) : turno ? "" : vuoto}</span><b>${p.punti ?? ""}</b></span>`).join("");
  const attributi = `class="incontro ${segui && x.utente ? "segui" : ""}" data-turno="${turno}"`;
  return `<div class="nodo">${x.chiave ? `<button ${attributi} data-${x.chiave[0] === "p" ? "serie" : "partita"}="${esc(x.chiave)}">${posti}</button>` : `<div ${attributi}>${posti}</div>`}</div>`;
}

function cartaBracket(b, vuoto = "dal play-in") {   // LEG258: chi manca può anche essere un avversario ancora da scegliere
  // il tabellone si ferma sul tuo incontro finché sei in corsa; poi dove si gioca
  const segui = !b.turni.flat().some((x) => x.utente && x.finito && !x.posti.some((p) => p.vince && postoMio(p)));
  const ultimo = b.turni.length - 1;
  const inCorso = b.turni.findIndex((t) => t.some((x) => !x.finito));
  const guarda = inCorso < 0 || inCorso >= ultimo - 1 ? "centro" : `sinistra-${inCorso}`;
  const colonna = (i, lato) => {
    const t = b.turni[i], meta = t.length / 2;
    const incontri = lato === "centro" ? t : lato === "sinistra" ? t.slice(0, meta) : t.slice(meta);
    const qui = guarda === lato || guarda === `${lato}-${i}` ? "guarda" : "";
    return `<div class="turno ${lato} ${i ? "dopo" : ""} ${qui}"><div class="titolo">${esc(b.nomi[i])}</div><div class="incontri">${incontri.map((x) => incontroBracket(x, i, vuoto, segui)).join("")}</div></div>`;
  };
  const prima = b.turni.slice(0, ultimo).map((_, i) => i);
  return `<div class="carta"><h3>Tabellone</h3><div class="scorre tabellone"><div class="bracket">${prima.map((i) => colonna(i, "sinistra")).join("")}${colonna(ultimo, "centro")}${prima.reverse().map((i) => colonna(i, "destra")).join("")}</div></div>
    <p class="tenue piccolo">${b.secche ? "Tocca una partita giocata per il tabellino." : "Tocca una serie cominciata per vederla gara per gara."}</p></div>`;
}

function centraBracket(v) {
  for (const box of v.querySelectorAll(".tabellone")) {
    const miei = [...box.querySelectorAll(".segui")].sort((x, y) => y.dataset.turno - x.dataset.turno);
    const el = miei[0] || box.querySelector(".guarda .incontro");
    const a = box.getBoundingClientRect(), b = el.getBoundingClientRect();
    box.scrollLeft += b.left + b.width / 2 - a.left - a.width / 2;
  }
}

// DEC76: l'All-Star Game nell'Ufficio: prima i convocati, poi (a metà stagione) il risultato
function cartaAllStar() {
  const a = stato.all_star;
  if (!a) return "";
  const miei = a.miei.length ? `<p class="piccolo">${a.miei.length === 1 ? "Convocato della tua squadra" : "Convocati della tua squadra"}: ${a.miei.map((g) =>
    `<button class="link" data-giocatore="${esc(g.id)}">${nomeG(g)}</button>${g.fuori ? ' <span class="t-rossa">(infortunato)</span>' : ""}`).join(", ")}.</p>`
    : '<p class="tenue piccolo">Nessuno dei tuoi è tra i convocati.</p>';
  const breve = { mvp_giovani: "MVP dei giovani", gara_tre: "tiro da tre", gara_schiacciate: "schiacciate", gara_abilita: "abilità" };
  const gare = (a.weekend || []).map((x) => `${breve[x.premio]} <button class="link" data-giocatore="${esc(x.premiato.id)}">${nomeG(x.premiato)}</button>`).join(", ");
  const corpo = a.gara ? `<div class="risultati">${rigaRisultato(a.gara)}</div><p class="piccolo">MVP: ${premiato(a.mvp)}</p>${gare ? `<p class="piccolo">Nel weekend: ${gare}.</p>` : ""}${miei}`
    : `${miei}<p class="tenue piccolo">Si gioca ${dataLunga(a.data)}, ${conCoppa() ? `dopo la ${esc(COPPA())}` : "a metà stagione"}. In testa ai voti ${a.capitani.map((g) => esc(g.nome)).join(" e ")}.</p>`;
  return `<div class="carta"><h3>${a.gara ? "All-Star Weekend" : "All-Star Game"}</h3>${corpo}
    <div class="bottoni"><button class="bottone secondario piccolo" data-azione="vai-all-star">${a.gara ? "Partite e gare" : "Vedi i convocati"}</button></div></div>`;
}

async function ufficioFinalEight() {
  const fe = await chiama("final_eight");
  const f = stato.final_eight;
  return `<div class="carta in-evidenza"><h2>${esc(COPPA())} · ${esc(f.turno)}</h2>
      <p>${f.in_gara ? "Sei in gara: gare secche, un turno alla volta." : "Non sei in gara: puoi guardarla fino alla fine."}</p>${rigaImportanza()}${rigaSfida()}
      <div class="bottoni"><button class="bottone" data-azione="final-eight">${f.in_gara ? `Gioca: ${esc(f.turno.toLowerCase())}` : `Gioca la ${esc(COPPA())}`}</button></div>${f.in_gara ? rigaRotazioneBreve() : ""}</div>
    ${daRispondere()}${cartaBracket(fe.bracket)}${turniTabellone(fe.nomi, fe.turni).slice(-1).join("")}${cartaAllStar()}${gruppiUfficio()}`;
}

// Quanto costa un giocatore, o con che numero è stato scelto chi non ha ancora firmato (LEG296)
const daFirmare = (g) => `scelto con la n° ${g.da_firmare}, non ha ancora firmato`;
const costoGiocatore = (g) => (g.stipendio != null ? `${cr(g.stipendio)} × ${g.anni}${freccia(g)}` : g.da_firmare ? daFirmare(g) : "");

function cartaProposta(p, bottoni, titolo) {
  const elementi = (xs) => (xs.length ? xs.map((x) => (x.tipo === "giocatore"
    ? `<div><button class="link" data-giocatore="${esc(x.id)}">${nomeG(x)}</button> <span class="tenue piccolo">${esc(x.pos)}, ${x.eta} anni, stima ${ovB(x.stima, x.stima, "stretto")}${costoGiocatore(x) && `, ${costoGiocatore(x)}`}</span></div>`
    : `<div>${nomeG(x)}${x.numero ? ` <span class="tenue piccolo">n° ${x.numero}</span>` : ""}</div>`)).join("") : '<div class="tenue">niente</div>');
  return `<div class="proposta"><div class="nome">${mini(p.club)} ${titolo}</div>
    <div class="due"><div><div class="tenue piccolo">Dai</div>${elementi(p.dai)}</div><div><div class="tenue piccolo">Ricevi</div>${elementi(p.ricevi)}</div></div>${notaIncedibili(p.dai)}
    <div class="bottoni">${bottoni}</div></div>`;
}

function testoFinestra() {
  const f = stato.scambi;
  if (!f || !f.stagione) return "";
  return f.dopo_meta || ["prestagione", "stagione"].includes(stato.fase) ? `fino alla giornata ${f.fino_giornata}` : "fino a metà stagione";
}

function cartaFinestra() {
  const f = stato.scambi;
  if (!f) return "";
  const ricevute = f.ricevute.map((p, i) => cartaProposta(p, `<button class="bottone piccolo" data-azione="accetta-proposta" data-indice="${i}">Accetta</button>
    <button class="bottone piccolo secondario" data-azione="controproponi" data-indice="${i}">Controproposta</button>
    <button class="bottone piccolo secondario" data-azione="rifiuta-proposta" data-club="${p.club.numero}">Rifiuta</button>`,
    `Proposta di ${esc(p.club.nome)}${p.scade ? ` <span class="tenue piccolo">· vale fino alla giornata ${p.scade}</span>` : ""}`)).join("");
  const contro = f.controproposte.map((p) => cartaProposta(p, bottoniContro(p), `Controproposta di ${esc(p.club.nome)}`)).join("");
  const fino = testoFinestra() ? ` · ${testoFinestra()}` : "";
  return `<div class="carta"><h3>Finestra degli scambi${fino}</h3>
    ${f.draft ? `<p class="piccolo">Oltre ai giocatori puoi cedere e chiedere ${stato.fase === "provini" || stato.fase === "draft" ? "le scelte di questo draft, con il numero che hanno, e " : ""}i giovani appena scelti.</p>` : ""}
    <p class="tenue piccolo">Scegli chi dai e chi chiedi: il club risponde secondo le sue stime. Proponi quanto vuoi, ma ogni no rende quel club un po' più esigente.
      Puoi partire anche dalla rosa di un club o da un giocatore cercato nel Mercato. Con «Cerca offerte» scegli chi metti sul mercato e i club interessati ti fanno un'offerta; con «Che cosa volete per lui?» scegli chi ti interessa e il suo club ti dice che cosa vorrebbe.</p>${avvisoBloccato("scambi")}
    <div class="bottoni"><button class="bottone secondario piccolo" data-azione="scambio">Proponi uno scambio</button>
      <button class="bottone secondario piccolo" data-azione="cerca-offerte">Cerca offerte</button>
      <button class="bottone secondario piccolo" data-azione="che-cosa-volete">Che cosa volete per lui?</button></div>
    ${ricevute || contro ? '<p class="piccolo nota-proposte">Con «Controproposta» parti da quello che ti chiedono e lo cambi: giocatori, scelte e crediti.</p>' + ricevute + contro : '<p class="tenue piccolo">Nessuna proposta da valutare.</p>'}</div>`;
}

// DEC137: dalla lotteria in poi gli scambi stanno in una riga sotto quello che c'è da fare, che dice se c'è una risposta da
// dare; con loro i consigli del tecnico e il resoconto (DEC142, DEC143)
function scambiDraft() {
  const f = stato.scambi;
  if (!f) return gruppo("", righePareri());
  const n = f.ricevute.length + f.controproposte.length;
  return gruppo("", [...righePareri(), tendina("scambi", cartaFinestra(), n ? `${n} ${n === 1 ? "proposta" : "proposte"} da valutare` : "aperti", { titolo: "Scambi", colore: n ? "t-accento" : "" })]);
}
const trattativaAperta = () => ["#scambio", "#ricerca", "#prezzo", "#tavolo"].some((x) => $(x));

async function ufficioMeta() {
  const s = stato;
  const [rap, tec, fe] = await Promise.all([chiama("rapporto"), s.tecnico ? chiama("tecnico", { id: s.tecnico.id }) : null,
    chiama("final_eight")]);
  return `<div class="carta in-evidenza"><h2>Metà stagione</h2>
      <p>${fineAndata()}${s.posizione ? `: sei ${s.posizione}°` : ""}. Prima del ritorno puoi cambiare tecnico, una volta sola; gli scambi ${s.scambi && s.scambi.dopo_meta ? `restano aperti fino alla giornata ${s.scambi.fino_giornata}` : "si chiudono quando riprendi la stagione"}.</p>
      ${fe.vincente ? `<p class="tenue piccolo">La ${esc(COPPA())} l'ha vinta ${esc(fe.vincente.nome)}${fe.mvp ? `; miglior giocatore ${esc(fe.mvp.nome)}` : ""}.</p>` : ""}
      <div class="bottoni"><button class="bottone" data-azione="continua-meta">Riprendi la stagione</button>
        ${s.cambio_tecnico ? `<button class="bottone secondario" data-azione="cambia-tecnico">Cambia tecnico</button>` : ""}</div>${rigaRotazioneBreve()}</div>
    ${daRispondere()}${cartaAllStar()}${gruppiUfficio({ tecnico: tec, rapporto: rap, lavoro: true })}`;
}

// LEG258: al primo turno chi sta più in alto sceglie contro chi giocare
function cartaScegliAvversario(p) {
  if (!p.scegli) return "";
  const voci = p.scegli.map((x) => `<button class="voce" data-azione="scegli-avversario" data-club="${x.club.numero}" data-nome="${esc(x.club.nome)}">${mini(x.club)}
    <div class="corpo"><div class="nome">${esc(x.club.nome)}</div><div class="dett">${x.posizione}° in classifica · ${x.vinte}–${x.perse} · tu contro di loro ${x.contro[0]}–${x.contro[1]}</div></div>
    <div class="valore">Sfidala</div></button>`).join("");
  return `<div class="carta in-evidenza"><h2>Scegli l'avversario</h2><p>Sei arrivato tra le migliori: decidi tu contro chi giocare il primo turno.</p>
    <p class="tenue piccolo">Tocca un club. Se vai avanti senza scegliere, il tecnico prende quello più debole.</p><div class="lista">${voci}</div></div>`;
}

// LEG261: il torneo per la prima scelta, turno per turno
function cartaTorneo(t) {
  if (!t) return "";
  const prossime = t.prossime.map((x) => rigaSerie({ chiave: "", gare: [], alta: x.casa, bassa: x.ospite, utente: x.utente })).join("");
  const turni = t.turni.map((x) => `<h4>${esc(x[0].turno)}</h4><div class="risultati">${x.map(rigaSerie).join("")}</div>`).reverse().join("");
  return `<div class="carta"><h3>${esc(t.nome)}</h3>
    ${t.scelte.length ? `<p class="piccolo">Prime scelte del draft: ${t.scelte.map((c, i) => `<b>${i + 1}ª</b> ${esc(c.nome)}`).join(", ")}.</p>`
    : `<p class="tenue piccolo">Gare secche, in casa di chi è arrivato più in basso. Chi vince ha la prima scelta, poi l'altra finalista, la terza e la quarta.</p>`}
    ${prossime ? `<h4>${esc(t.prossime[0].turno)}</h4><div class="risultati">${prossime}</div>` : ""}
    ${t.riposano.length ? `<p class="tenue piccolo">Passano il turno senza giocare: ${t.riposano.map((c) => esc(c.nome)).join(", ")}.</p>` : ""}${turni}</div>`;
}

function testoPlayoff(p) {
  if (p.scegli) return ["Comincia il primo turno", "Prima scegli il tuo avversario, qui sopra.", false];
  if (p.torneo) {
    const t = p.torneo;
    return t.avversario ? [`Torneo per la prima scelta: ${t.turno.toLowerCase()}`, `Giochi ${t.in_casa ? "in casa" : "in trasferta"} contro ${esc(t.avversario)}: gara secca.`, true]
      : ["Torneo per la prima scelta", "Passi il turno senza giocare: aspetti le altre.", false];
  }
  if (p.scelta_vinta) return [`Hai vinto ${laN(p.scelta_vinta)} scelta`, "Il torneo è finito. Puoi guardare i playoff fino alla fine.", false];
  if (p.play_in) return ["Play-in", "Ti giochi l'accesso ai playoff in gare secche.", true];
  if (p.attesa) return ["Playoff: sei già dentro", "Aspetti la fine del play-in per conoscere l'avversaria.", false];
  if (p.fuori && p.turno) return [`Eliminato: ${p.turno}`, `Fuori contro ${esc(p.avversario)}, ${p.vinte}–${p.perse}. Puoi guardare i playoff fino alla fine.`, false];
  if (p.torneo_poi) return ["Fuori dai playoff", "Finito il play-in, le squadre fuori si giocano le prime scelte del draft in un torneo.", false];
  if (p.fuori) return ["Fuori dai playoff", "Puoi guardare i playoff fino alla fine.", false];
  if (p.finita) return [`${p.turno}: passi il turno`, `Battuti ${esc(p.avversario)} ${p.vinte}–${p.perse}. Aspetti la fine delle altre serie.`, false];
  return [`${p.turno} contro ${esc(p.avversario)}`, `Serie ${p.vinte}–${p.perse}; la prossima è gara ${p.vinte + p.perse + 1}.`, true];
}

async function ufficioPlayoff() {
  const s = stato;
  const [po, cl] = await Promise.all([chiama("playoff"), chiama("classifica")]);
  const [titolo, testo, dentro] = testoPlayoff(s.playoff || {});
  const bottoni = [`<button class="bottone" data-azione="gioca-playoff" data-fino="gara">${dentro ? "Gioca la gara" : "Prossima giornata"}</button>`,
    dentro ? `<button class="bottone secondario" data-azione="gioca-playoff" data-fino="serie">${s.playoff.torneo ? "Fino alla fine del torneo" : "Fino alla fine della serie"}</button>` : "",
    `<button class="bottone secondario" data-azione="gioca-playoff" data-fino="turno">Fino alla fine del turno</button>`,
    `<button class="bottone secondario" data-azione="gioca-playoff" data-fino="tutto">Fino alla fine dei playoff</button>`].join("");
  const playIn = po.play_in.length ? `<div class="carta"><h3>Play-in</h3><div class="risultati">${po.play_in.map(rigaSerie).join("")}</div></div>` : "";
  const turno = turniTabellone(po.nomi, po.turni).slice(-1).join("");   // l'ultimo turno aperto; gli altri nel tabellone
  return `${cartaScegliAvversario(s.playoff || {})}<div class="carta in-evidenza"><h2>${titolo}</h2><p>${testo}</p>${rigaImportanza()}${rigaSfida()}<div class="bottoni">${bottoni}</div>${s.playoff && s.playoff.fuori ? "" : rigaRotazioneBreve()}</div>
    ${s.puo_parlare ? cartaSquadra() : ""}${s.playoff && s.playoff.torneo ? cartaTorneo(po.torneo) : ""}${turno}${cartaBracket(po.bracket, postoVuoto(po))}${playIn}${s.playoff && s.playoff.torneo ? "" : cartaTorneo(po.torneo)}${gruppiUfficio({ cl })}`;
}

// ---------------- fine stagione, esonero, fine carriera
function cartaRiepilogo(r, dopo = "") {
  if (!r) return "";
  const [a, b] = r.obiettivo;
  const giudizio = r.posizione < a ? "fatto meglio" : r.posizione <= b ? "centrato" : "mancato";
  const premi = Object.entries(r.premi || {}).map(([k, v]) => `<div class="voce"><div class="corpo"><div class="nome">${esc(nomePremio(k))}</div>
    <div class="dett">${righePremio(k, v)}</div></div></div>`).join("");
  const via = r.club && r.club !== stato.club.nome;   // dopo un esonero sei già in un altro club
  return `<div class="carta in-evidenza"><h2>Stagione ${r.stagione}${via ? ` con ${esc(r.club)}` : ""}: ${r.posizione}° posto</h2>
      <p>Obiettivo ${dalN(a)} ${alN(b)} posto: ${giudizio}. Fiducia della proprietà da ${r.fiducia_prima} a ${r.fiducia}.</p>
      <div class="cifre">${cifra("campione", esc(r.campione))}${r.final_eight ? cifra(COPPA(), esc(r.final_eight)) : ""}</div></div>${dopo}
    ${cartaAndamento(r.squadra, via ? r.club : "")}
    ${premi ? `<div class="carta"><h3>Premi</h3><div class="lista">${premi}</div></div>` : ""}`;
}

// DEC40: chi della tua rosa sale e chi scende a fine stagione (le stagioni finite prima non l'hanno)
function cartaAndamento(righe, club = "") {
  if (!righe || !righe.length) return "";
  const conta = (f) => righe.filter(f).length;
  const su = conta((g) => g.variazione > 0), giu = conta((g) => g.variazione < 0), via = conta((g) => g.ritirato);
  const sintesi = [su && `${su} ${su === 1 ? "sale" : "salgono"}`, giu && `${giu} ${giu === 1 ? "scende" : "scendono"}`,
    via && `${via} ${via === 1 ? "si ritira" : "si ritirano"}`].filter(Boolean).join(", ");
  const voci = righe.map((g) => {
    const v = g.variazione > 0 ? "t-verde" : g.variazione < 0 ? "t-rossa" : "tenue";
    const destra = g.ritirato ? `${g.prima}<small>si ritira</small>`
      : `${g.dopo} <span class="variazione ${v}">${g.variazione ? segno(g.variazione, 0) : "="}</span><small>era ${g.prima}</small>`;
    return voceGiocatore(g, destra, g.minutaggio ? ` · ${esc(g.minutaggio)}` : "");
  }).join("");
  return `<div class="carta"><h3>${club ? `La squadra che hai lasciato: ${esc(club)}` : "La tua squadra"}</h3>
      <p class="tenue piccolo">${sintesi ? `${esc(sintesi[0].toUpperCase() + sintesi.slice(1))}. ` : ""}Quanto è cresciuto o calato ognuno in questa stagione, con quello che il club sa oggi; accanto all'età quanto ha giocato.</p>
      <div class="lista">${voci}</div></div>`;
}

// DEC152, LEG316: chi ha smesso di giocare alla fine di una stagione, con la sua carriera nella lega
const unaVittoria = (k) => (k === "titoli" ? "Titolo" : k === "coppe" ? `Coppa (${COPPA()})` : nomeVittoria(k));
const elencoVittorie = (coppie) => coppie.filter(([, n]) => n).map(([k, n]) => (n > 1 ? `${nomeVittoria(k)} ×${n}` : unaVittoria(k))).join(", ");
// Con «corta» (nell'Ufficio) solo le medie di carriera e i premi più importanti; intera, anche la stagione migliore e i totali
function voceRitirato(r, corta = false) {
  const anni = (c) => (c.da === c.a ? c.da : `${c.da}–${c.a}`), m = r.medie, su = r.migliore;
  const segni = [r.hall && '<span class="etichetta verde">entra nella Hall of Fame</span>',
    r.mio ? '<span class="etichetta gialla">era con te</span>' : r.ex && '<span class="etichetta gialla">tuo ex</span>'].filter(Boolean).join("");
  const testa = (sotto) => `<button class="voce" data-giocatore="${esc(r.id)}">${posB(r.pos)}<div class="corpo"><div class="nome">${nomeG(r)} ${fasciaB(r.fascia)}</div>
      <div class="dett">${r.eta} anni · ${stagioni(r.stagioni)}, ${partite1(r.partite)}${r.playoff ? ` + ${r.playoff} nei playoff` : ""}</div>${sotto}
      ${segni ? `<div class="etichette">${segni}</div>` : ""}</div><div class="valore">${num(r.punteggio, 0)}<small>punti Hall</small></div></button>`;
  const primi = corta ? r.palmares.slice(0, 4) : r.palmares, altri = r.palmares.length - primi.length;
  const vinti = r.palmares.length ? `${esc(elencoVittorie(primi))}${altri ? ` e altri ${altri}` : ""}` : "";
  if (corta) {
    return testa(`<div class="dett"><b>${num(m.punti)} PT · ${num(m.rimbalzi)} RIM · ${num(m.assist)} AST</b> a partita</div>${vinti ? `<div class="dett">${vinti}</div>` : ""}`);
  }
  const riga = (nome, x, n) => `<tr><td class="sx">${nome}</td>${["punti", "rimbalzi", "assist", "valutazione"].map((k) => `<td>${x[k] == null ? "" : n(x[k])}</td>`).join("")}</tr>`;
  return `<div class="ritirato">${testa(`<div class="dett">${r.club.map((c) => `${esc(nomeBreve(c.nome))} (${anni(c)})`).join(", ")}</div>`)}
    <table class="tabella"><thead><tr><th class="sx">A partita</th><th>PT</th><th>RIM</th><th>AST</th><th>VAL</th></tr></thead><tbody>
      ${riga("<b>Carriera</b>", m, num)}${r.stagioni > 1 ? riga(`Stagione ${su.stagione}, la migliore`, su, num) : ""}${riga("Totali", r.totali, intero)}</tbody></table>
    ${vinti ? `<p class="piccolo"><b>Ha vinto:</b> ${vinti}</p>` : ""}</div>`;
}
function riassuntoRitiri(d) {
  const n = d.giocatori.length, tuoi = d.giocatori.filter((r) => r.mio).length;
  if (!n) return "Nessuno di chi ha giocato nella lega ha smesso.";
  return `${n === 1 ? "Smette un giocatore" : `Smettono ${n} giocatori`}${d.hall ? `: ${d.hall === 1 ? "uno entra" : `${d.hall} entrano`} nella Hall of Fame` : ", nessuno entra nella Hall of Fame"}${tuoi ? `. ${tuoi === 1 ? "Uno era" : `${tuoi} erano`} con te` : ""}.`;
}
// Nell'Ufficio, a fine stagione: chi entra nella Hall of Fame e chi era con te, o i due con la carriera più importante
function cartaRitiri(d) {
  if (!d.attiva) return "";
  const primi = d.giocatori.filter((r) => r.hall || r.mio);
  return `<div class="carta"><h3>I ritiri della stagione</h3><p class="piccolo">${riassuntoRitiri(d)}</p>
      ${d.giocatori.length ? `<div class="lista">${(primi.length ? primi : d.giocatori.slice(0, 2)).slice(0, 4).map((r) => voceRitirato(r, true)).join("")}</div>
      <div class="bottoni"><button class="bottone secondario" data-azione="vai-ritiri">Tutti i ritiri, con carriere e premi</button></div>` : ""}</div>`;
}

async function ufficioFineStagione() {
  const ritiri = await chiama("ritiri");
  return `${cartaRiepilogo(stato.riepilogo, cartaResoconto() + cartaRitiri(ritiri))}<div class="carta"><p class="tenue piccolo">In estate: tecnico e staff, rinnovi, draft, scambi, svincolati e completamento della rosa.</p>
    <div class="bottoni"><button class="bottone" data-azione="continua-estate">Passa all'estate</button></div></div>${cartaCopia()}`;
}

function ufficioEsonerato() {
  const off = stato.club_offerti || [];
  return `${cartaRiepilogo(stato.riepilogo)}<div class="carta in-evidenza"><h2>La proprietà ti ha esonerato</h2>
      <p>${off.length ? "Questi club ti offrono il posto da general manager:" : "Nessun club ti offre un posto."}</p>
      ${off.length ? `<div class="lista">${off.map((c) => `<button class="voce" data-azione="nuovo-club" data-club="${c.numero}" data-nome="${esc(c.nome)}">${mini(c)}
        <div class="corpo"><div class="nome">${esc(c.nome)}</div></div><div class="valore">Accetta</div></button>`).join("")}</div>` : ""}
      <div class="bottoni"><button class="bottone secondario" data-azione="fine-carriera">Chiudi la carriera</button></div></div>`;
}

function ufficioFineCarriera() {
  return `${cartaRiepilogo(stato.riepilogo)}<div class="carta in-evidenza"><h2>Fine della carriera</h2>
      <p>La tua carriera da general manager è finita: notizie e stagioni restano nella scheda Notizie.
        Dal menu iniziale puoi cominciarne un'altra.</p></div>${cartaCopia()}`;
}

// ---------------- estate: tecnico e staff, rinnovi, scambi, svincolati, completamento
function ufficioTecnico() {
  const s = stato;
  const persone = [["tecnico", "Tecnico", s.tecnico], ...Object.entries(SC().ruoli_staff).map(([r, n]) => [r, n, s.staff[r]])];
  const righe = persone.map(([chi, nome, p]) => {
    const k = p && p.contratto;
    const testo = !p ? "posto vuoto" : p.scaduto ? `<span class="t-rossa">contratto scaduto</span> · ${p.rifiuta ? "non vuole rinnovare: il rapporto con te si è rotto" : `il rinnovo costa ${crediti1(p.rinnovo)} a stagione`}`
      : `${crediti1(k.stipendio)} a stagione · ancora ${stagioni(k.anni)}`;
    const bottoni = [p && p.scaduto && !p.rifiuta ? `<button class="bottone piccolo" data-azione="rinnova-contratto" data-chi="${chi}">Rinnova per <span data-durata>${stagioni(durata ?? SC().anni_predefiniti)}</span></button>` : "",
      `<button class="bottone piccolo secondario" data-azione="${chi === "tecnico" ? "cambia-tecnico" : "cambia-staff"}" data-ruolo="${chi}">${p ? "Cambia" : "Assumi"}</button>`].join("");
    const nomeP = p ? (chi === "tecnico" ? `<button class="link" data-tecnico="${esc(p.id)}">${esc(p.nome)}</button>` : esc(p.nome)) : "nessuno";
    return `<div class="voce"><div class="corpo"><div class="nome">${esc(nome)}: ${nomeP}</div><div class="dett">${testo}</div><div class="bottoni">${bottoni}</div></div></div>`;
  }).join("");
  return `<div class="carta in-evidenza"><h2>Tecnico e staff</h2>
      <p class="tenue piccolo">Chi ha il contratto scaduto si rinnova allo stipendio di oggi o si sostituisce; se la cassa paga un tecnico, il tecnico serve.
        Chi non rinnovi se ne va quando confermi.</p>
      ${s.cassa < 0 ? '<p class="piccolo t-rossa">Sei in debito: non puoi rinnovare né assumere nessuno. Chi ha ancora un contratto resta; senza tecnico allena un traghettatore.</p>' : ""}
      ${sceltaDurata()}<div class="lista">${righe}</div>
      <div class="bottoni"><button class="bottone" data-azione="tieni-tecnico">Conferma e passa ai rinnovi</button></div></div>${gruppo("", righePareri())}${cartaCassa()}`;
}

function apriTecnici() {
  return chiediFoglio("tecnici", () => chiama("tecnici"), (tecnici) => {
    apriFoglio(`<h2>Tecnici liberi (${tecnici.length})</h2><p class="tenue piccolo">Tocca un tecnico per la sua scheda: da lì lo scegli.
      Se il tuo ha ancora un contratto, la sua uscita anticipata si paga dalla cassa.</p><div class="lista">${aPezzi(tecnici.map(voceTecnico))}</div>`);
  });
}

function apriStaff(ruolo) {
  return chiediFoglio(`staff|${ruolo}`, () => chiama("staff_liberi"), (tutti) => {
    const liberi = tutti.filter((p) => p.ruolo === ruolo);
    apriFoglio(`<h2>${esc(SC().ruoli_staff[ruolo])}: liberi (${liberi.length})</h2>${sceltaDurata()}
      <div class="lista">${aPezzi(liberi.map((p) => voceStaff(p, `<button class="bottone piccolo" data-azione="scegli-staff" data-id="${esc(p.id)}" ${p.pagabile ? "" : "disabled"}>Scegli</button>`)))}</div>`);
  });
}

// DEC53: per ogni giocatore in scadenza cosa succede se non fai niente e cosa costa tenerlo o rifirmarlo,
// secondo le tue stime; in alto gli stipendi già firmati per la prossima stagione e il tetto che si calcolerà
const TESTI_VINCOLO = { bird: "Hai i diritti Bird: per rifirmarlo puoi superare il tetto.",
  minimo: "Non hai i diritti Bird: per rifirmarlo lo stipendio deve entrare nel tetto, o essere il minimo.",
  restricted: "Non hai i diritti Bird: sopra il tetto puoi dargli al massimo quanto l'offerta qualificante, anche per più stagioni.",
  medio: "Non hai i diritti Bird, ma hai ancora l'eccezione: anche sopra il tetto puoi dargli uno stipendio medio.",
  medio_rigido: "Lo stipendio deve entrare nel tetto, ma hai ancora l'eccezione: anche sopra il tetto puoi dargli uno stipendio medio.",
  tetto: "Per rifirmarlo lo stipendio deve entrare nel tetto.", nessuno: "" };
const testoScontento = (x) => (x === "rifiuta" ? '<span class="t-rossa">È troppo scontento: non tornerà da te.</span>'
  : x === "freddo" ? "È scontento: conterà meno che eri il suo club." : "");

// DEC89: la trattativa prima che il mercato apra, a quello che il giocatore chiede per restare
const PERCHE_NO = { rifiuta: "È troppo scontento per restare.", mercato: "Vuole provare il mercato", tetto: "lo stipendio non entra nelle regole del tetto" };
const testoMotivi = (x) => (x.motivi && x.motivi.length ? `: ${x.motivi.map(esc).join(" e ")}` : "");
const testoInPiu = (x) => (x.in_piu > 0 ? ` Chiede il ${x.in_piu}% più del mercato${testoMotivi(x)}.` : "");

// LEG298: la cifra dell'accordo, o quella che il giocatore chiede
const testoAccordo = (g) => (g.variazione_scelta && g.tratta > 1 ? `${cr(g.trattativa.primo)}, poi ${testoVariazione(g.variazione_scelta)} (in media ${cr(g.trattativa.stipendio)})` : `${cr(g.trattativa.primo)} a stagione`);
const testoNo = (n) => (n ? ` Ti ha già detto no ${n === 1 ? "una volta" : `${n} volte`}.` : "");
function testoTrattativa(g) {
  const t = g.trattativa;
  if (!t) return "";   // ha già deciso di restare (LEG282)
  if (g.tratta != null) return `<b class="t-verde">Accordo fatto</b>: resta ${stagioni(g.tratta)} a ${testoAccordo(g)}${testoUltima(g.ultima_scelta, g.tratta)}.`;
  if (t.perche === "rifiuta") return "";
  if (t.perche === "mercato") return `<b>${PERCHE_NO.mercato}</b>${testoMotivi(t)}.${testoNo(g.rifiuti)}`;
  if (t.perche === "tetto") return `Per restare chiede ${cr(t.stipendio)} a stagione, ma ${PERCHE_NO.tetto}${["minimo", "restricted"].includes(g.mercato.vincolo) ? ": non hai i diritti Bird" : ""}. Puoi provare a offrirgli meno.${testoNo(g.rifiuti)}`;
  return `Per restare chiede <b>${cr(t.stipendio)} a stagione</b>, ${t.massimo > 1 ? `fino a ${stagioni(t.massimo)}` : "per una stagione"}, senza passare dal mercato.${testoInPiu(t)}${testoNo(g.rifiuti)}`;
}

// Si può trattare anche se quello che chiede non entra nel tetto: con meno potrebbe entrarci (LEG298)
const siTratta = (g) => g.tratta != null || !g.trattativa.perche || g.trattativa.perche === "tetto";
function datiTrattativa(g) {
  const t = g.trattativa, p = stato.prossima_stagione, accordo = g.tratta != null;
  return { id: g.id, nome: g.nome, oggi: g.stipendio, restano: 0, perde: g.tenibile === "opzione", trattativa: true, accordo, tetto: p.tetto,
    impegni: p.firmati + p.scelti - (accordo ? t.primo : g.tieni ? g[g.tenibile].stipendio : 0),
    stipendi: t.stipendi, ultima: accordo ? g.ultima_scelta : "", anni: g.tratta ?? t.anni, minimo: t.minimo, massimo: t.massimo, pieno: t.pieno, in_piu: t.in_piu, motivi: t.motivi,
    variazione: accordo ? g.variazione_scelta : 0, variazione_massima: g.variazione_massima, basso: p.stipendio_minimo, stipendio_massimo: t.stipendio_massimo,
    cifra: g.cifra_scelta != null ? cr(g.cifra_scelta) : accordo && g.variazione_scelta ? cr(t.primo) : null, firmate: [], rifiuti: g.rifiuti, fuori_tetto: t.perche === "tetto" };
}
function bottoneTrattativa(g) {
  if (!siTratta(g)) return "";
  rinnoviPossibili.set(g.id, datiTrattativa(g));
  return `<button class="bottone piccolo ${g.tratta != null || g.tieni ? "secondario" : ""}" data-azione="apri-rinnovo" data-id="${esc(g.id)}">${g.tratta != null ? "Cambia l'accordo" : "Tratta ora"}</button>`;
}

// DEC132, LEG284: l'offerta qualificante, che fa di chi va sul mercato un restricted
function testoRestricted(g) {
  const r = g.restricted_poi;
  if (!r) return "";
  return r.scelto ? ` <b>Sarà un restricted</b>: gli fai l'offerta qualificante, ${cr(r.offerta)} per una stagione, e se sceglie un altro club puoi pareggiare.`
    : ` Senza la tua offerta qualificante (${cr(r.offerta)} per una stagione) è unrestricted: può andare dove vuole.`;
}

const bottoneQualificante = (g) => (g.restricted_poi ? `<button class="bottone piccolo secondario" data-azione="rinnova" data-id="${esc(g.id)}" data-tipo="${g.restricted_poi.scelto ? "non_" : ""}qualificante">${
  g.restricted_poi.scelto ? "Togli l'offerta qualificante" : "Fai l'offerta qualificante"}</button>` : "");

function cartaScadenza(g) {
  const m = g.mercato, d = g.decide;
  const chiede = `secondo le tue stime chiederà circa ${cr(m.richiesta)} a stagione per ${stagioni(m.durata)}`;
  const svincolato = [`${TESTI_VINCOLO[m.vincolo]}`, testoScontento(m.scontento)].filter(Boolean).join(" ");
  const accordo = testoTrattativa(g);
  const uscito = d ? `<b>Lascia il contratto</b>: l'ultima stagione, a ${cr(d.stipendio)}, la decideva lui. ` : "";
  let testo, bottone = "";
  if (d && d.resta) {
    testo = `<b class="t-verde">Resta</b>: l'ultima stagione la decideva lui, e la gioca a ${cr(d.stipendio)}.`;
  } else if (g.tratta != null) {
    testo = accordo;
    bottone = `<div class="bottoni">${bottoneTrattativa(g)}<button class="bottone piccolo secondario" data-azione="rinnova" data-id="${esc(g.id)}" data-tipo="libera">Lascialo andare</button></div>`;
  } else if (g.tenibile) {
    const t = g[g.tenibile];
    const come = g.tenibile === "opzione" ? `con l'opzione resta ${stagioni(t.anni)} a ${cr(t.stipendio)}, il doppio di oggi`
      : `con la tua opzione gioca l'ultima stagione a ${cr(t.stipendio)}`;
    testo = g.tieni ? `<b class="t-verde">Resta</b>: ${come}.${g.tenibile === "squadra" ? ` Sul mercato, ${chiede.replace("chiederà", "chiederebbe")}.` : ""}`
      : `Puoi tenerlo: ${come}. ${accordo} Se lo lasci andare diventa svincolato e ${chiede}. ${svincolato}${testoRestricted(g)}`;
    bottone = `<div class="bottoni"><button class="bottone piccolo ${g.tieni ? "secondario" : ""}" data-azione="rinnova" data-id="${esc(g.id)}" data-tipo="${g.tieni ? "libera" : "tieni"}">${
      g.tieni ? "Lascialo andare" : "Tienilo con l'opzione"}</button>${g.tieni ? "" : bottoneTrattativa(g) + bottoneQualificante(g)}</div>`;
  } else {
    testo = uscito + (m.scontento === "rifiuta" ? `<b>Diventa svincolato.</b> ${testoScontento(m.scontento)}`
      : g.trattativa.perche ? `${accordo} Diventa svincolato: nel mercato potrai rifirmarlo, e ${chiede}. ${svincolato}`
      : `${accordo} Altrimenti diventa svincolato, e nel mercato ${chiede}.`) + testoRestricted(g);
    const tratta = bottoneTrattativa(g) + bottoneQualificante(g);
    bottone = tratta ? `<div class="bottoni">${tratta}</div>` : "";
  }
  return `<div class="con-bottoni">${voceGiocatore({ ...g, segni: etichettaIncedibile(g.id) }, null, g.stipendio != null ? ` · oggi ${cr(g.stipendio)}` : "")}
    <p class="piccolo scadenza">${testo}</p>${bottone}</div>`;
}

async function ufficioRinnovi() {
  const rosa = await chiama("rosa");
  const s = stato, p = s.prossima_stagione;
  const resta = (g) => g.tieni || g.tratta != null || (g.decide && g.decide.resta);
  const restano = s.in_scadenza.filter(resta), vanno = s.in_scadenza.filter((g) => !resta(g));
  const firmati = p.firmati + p.scelti;
  const nomi = (xs) => xs.map((g) => esc(g.nome)).join(", ");
  const esito = s.in_scadenza.length ? `<p class="piccolo">Quando confermi: ${restano.length ? `${restano.length === 1 ? "resta" : "restano"} <b>${nomi(restano)}</b>` : "non resta nessuno di loro"}${
    vanno.length ? `; ${vanno.length === 1 ? "diventa svincolato" : "diventano svincolati"} <b>${nomi(vanno)}</b>` : ""}.</p>` : "";
  const nuove = s.squadre_in_arrivo;
  return `${nuove ? `<div class="carta in-evidenza"><h3>${nuove === 1 ? "Arriva una squadra nuova" : `Arrivano ${nuove} squadre nuove`}</h3>
      <p class="piccolo">Dopo i rinnovi c'è il draft di espansione: tra chi ha un contratto proteggi 8 giocatori, e ${nuove === 1 ? "la squadra nuova può prenderti" : "ogni squadra nuova può prenderti"} uno degli altri.</p></div>` : ""}
    <div class="carta in-evidenza"><h2>Rinnovi</h2>
      <p class="tenue piccolo">Chi ha finito il contratto, e chi ha ancora una stagione che decide lui o decidi tu. Prima che il mercato apra puoi trattare solo tu: chi è contento, gioca titolare e
        crede nella squadra resta al prezzo di mercato, gli altri chiedono di più o vogliono provare il mercato. La cifra la scrivi tu, e il giocatore risponde subito.</p>
      <div class="cifre">${cifra("già firmati", cr(firmati))}${cifra("tetto", tettoT(p.tetto))}${cifra("spazio", p.tetto == null ? "–" : cr(Math.max(0, p.tetto - firmati)))}${cifra("minimo", cr(p.stipendio_minimo))}</div>
      <p class="tenue piccolo">Gli stipendi della prossima stagione di chi ha ancora un contratto${restano.length ? " e di chi tieni" : ""}${p.tetto != null ? `; il <button class="link" data-azione="avviso-tetto">tetto ${saleTetto(p)}</button>` : ""} e lo stipendio minimo diventa ${cr(p.stipendio_minimo)}. Potrai tagliare qualcuno dopo la conferma.</p>
      ${s.in_scadenza.length ? `<div class="lista">${s.in_scadenza.map(cartaScadenza).join("")}</div>` : '<p class="tenue piccolo">Nessun contratto in scadenza.</p>'}
      ${esito}
      <div class="bottoni"><button class="bottone" data-azione="conferma-rinnovi">Conferma i rinnovi</button></div></div>
    ${gruppo("", [...righePareri(), tendina("rosa", cartaRosa(rosa), `monte ${cr(s.monte)}`), tendina("cassa", cartaCassa(), `${importo(s.cassa)} in cassa`)])}`;
}

// ---------------- DEC86-DEC87: Summer League
// Prima si scelgono i convocati (i tuoi e la lista degli inviti, dal preferito), poi si gioca una giornata alla volta o
// tutto insieme. La scelta resta nella pagina finché non la si conferma.
let sceltaSummer = null;   // {chiave, propri: [id], invitati: [id], nomi: {id: nome}, convocati, massimi}

const numeroInvito = (id) => sceltaSummer.invitati.indexOf(id) + 1;
function bottoneConvocato(id, lato, nome) {
  const dentro = sceltaSummer[lato].includes(id);
  return `<button class="tocca-convocato ${dentro ? "dentro" : ""}" data-azione="summer-tocca" data-lato="${lato}" data-id="${esc(id)}" data-nome="${esc(nome)}"
    aria-pressed="${dentro}" aria-label="${lato === "propri" ? "Convoca" : "Invita"} ${esc(nome)}">${!dentro ? "+" : lato === "propri" ? "✓" : `${numeroInvito(id)}°`}</button>`;
}

function voceConvocato(g, lato, r = {}) {
  const nota = [g.scelto && "appena scelto al draft", g.partecipazioni && `${g.partecipazioni === 1 ? "una Summer League giocata" : `${g.partecipazioni} Summer League giocate`} su 3`]
    .filter(Boolean).map((x) => ` · ${x}`).join("");
  return `<div class="riga-convocato">${voceInOrdine(r, g, nota)}${bottoneConvocato(g.id, lato, g.nome)}</div>`;
}

function htmlSceltaSummer() {
  const x = sceltaSummer, posti = x.convocati - x.propri.length;
  const lista = x.invitati.map((id, i) => `${i + 1}. ${esc(x.nomi[id])}`).join(", ");
  return `<div class="cifre tre">${cifra("tuoi", x.propri.length)}${cifra("posti per invitati", posti)}${cifra("nella lista", x.invitati.length)}</div>
    <p class="piccolo">${!posti ? "Con 10 dei tuoi non resta posto per gli invitati."
    : lista ? `La tua lista: ${lista}.${x.invitati.length < posti ? " Gli altri posti li riempie lo staff." : ""}`
    : `Se non metti nessuno in lista, ${posti === 1 ? "il posto lo riempie" : `i ${posti} posti li riempie`} lo staff.`}</p>`;
}

function toccaConvocato(el) {
  const { id, lato, nome } = el.dataset, x = sceltaSummer;
  if (x[lato].includes(id)) x[lato] = x[lato].filter((k) => k !== id);
  else if (lato === "propri" && x.propri.length >= x.convocati) return avviso(`Puoi mandarne al massimo ${x.convocati}`);
  else if (lato === "invitati" && x.invitati.length >= x.massimi) return avviso(`Nella lista ne stanno al massimo ${x.massimi}`);
  else {
    x[lato].push(id);
    x.nomi[id] = nome;
  }
  $("#scelta-summer").innerHTML = htmlSceltaSummer();
  // i numeri della lista cambiano anche per gli altri: si ridisegnano solo i bottoni, la pagina non si muove
  document.querySelectorAll('[data-azione="summer-tocca"]').forEach((b) => { b.outerHTML = bottoneConvocato(b.dataset.id, b.dataset.lato, b.dataset.nome); });
  if ($("#elenco")) ultimoElenco = $("#elenco").innerHTML;
}

async function confermaConvocati() {
  const { propri, invitati } = sceltaSummer;
  if (!(await conferma({ titolo: "Confermare i convocati?", testo: "Partono gli inviti di tutti i club: dopo non si cambia più.", si: "Conferma" }))) return;
  await azione("convoca_summer", { propri, invitati }, "I club fanno gli inviti…");
}

function convocatiSummer(d) {
  const chiave = `${attiva}|${stato.stagione}`;
  if (!sceltaSummer || sceltaSummer.chiave !== chiave) {
    sceltaSummer = { chiave, propri: d.idonei.filter((g) => g.proposto).map((g) => g.id), invitati: [], nomi: {}, convocati: d.convocati, massimi: d.richiesti_massimi };
  }
  sceltaSummer.propri = sceltaSummer.propri.filter((id) => d.idonei.some((g) => g.id === id));   // LEG296: chi è stato ceduto intanto
  return `<div class="carta in-evidenza"><h2>Summer League: chi mandi?</h2>
      <p>Un torneo per i giovani e per chi vale poco: chi gioca meglio del suo livello può guadagnare qualche punto di valore o di potenziale.</p>
      <p class="tenue piccolo">Ne mandi ${d.convocati}. Dei tuoi vanno bene gli under 23, chi ha una stima pubblica sotto 70 e le scelte di questo draft, al massimo tre volte in carriera.
        Gli infortuni sono possibili, ma con metà del rischio di una partita normale.</p>
      <div id="scelta-summer">${htmlSceltaSummer()}</div>
      <div class="bottoni"><button class="bottone" data-azione="summer-conferma">Conferma i convocati</button></div></div>${scambiDraft()}
    <div class="carta"><h3>I tuoi (${d.idonei.length} possibili)</h3>
      <p class="tenue piccolo">Tocca + per convocare, ✓ per lasciare a casa.</p>
      ${d.idonei.length ? `<div class="lista">${aPezzi(d.idonei.map((g) => voceConvocato(g, "propri")))}</div>` : '<p class="tenue piccolo">Nessuno dei tuoi può giocarla: la squadra la fanno gli invitati.</p>'}</div>
    <div class="carta"><h3>Svincolati da invitare</h3>
      <p class="tenue piccolo">Mettili in lista dal preferito. I club invitano uno a testa, a giro: tu sei ${ilN(d.turno_inviti)} su ${d.club}. Al tuo turno prendi il primo della lista ancora libero,
        quindi conviene aggiungere qualche riserva. Accettano gli under 23 e chi ha una stima pubblica sotto 70: se i tuoi osservatori ne vedono di più, può essere un affare. Se poi uno ti piace, nel mercato degli svincolati hai la prelazione: ti basta offrirgli quanto il miglior club.</p></div>
    ${filtriElenco()}`;
}

const cifreSummer = (g) => (g.partite ? `${Math.round(g.minuti)} min · ${num(g.punti)} PT · ${num(g.rimbalzi)} RIM · ${num(g.assist)} AST · ${num(g.valutazione)} VAL · ${g.partite} ${g.partite === 1 ? "partita" : "partite"}` : "non ha giocato");
const TESTI_GIUDIZIO = { benissimo: ["verde", "benissimo per il suo livello"], bene: ["verde", "bene per il suo livello"], male: ["gialla", "sotto il suo livello"] };
const testoPremio = (p) => `+${p.punti} al ${p.tipo}`;

function voceSummer(g, conClub = false) {
  const etichette = [g.invitato && !conClub && '<span class="etichetta">invitato</span>',
    g.giudizio && TESTI_GIUDIZIO[g.giudizio] && `<span class="etichetta ${TESTI_GIUDIZIO[g.giudizio][0]}">${TESTI_GIUDIZIO[g.giudizio][1]}</span>`,
    g.premio && `<span class="etichetta verde">${testoPremio(g.premio)}</span>`,
    g.infortunio && `<span class="etichetta rossa">${esc(g.infortunio.descrizione)}</span>`].filter(Boolean).join("");
  return `<button class="voce ${conClub && g.squadra.numero === stato.club.numero ? "mia" : ""}" data-giocatore="${esc(g.id)}">${posB(g.pos)}
    <div class="corpo"><div class="nome">${nomeG(g)} ${fasciaB(g.fascia)}</div>
      <div class="dett">${conClub ? `${esc(g.squadra.nome)} · ` : ""}${g.eta} anni</div>${g.partite || stato.summer.giocate ? `<div class="dett">${cifreSummer(g)}</div>` : ""}${etichette ? `<div class="etichette">${etichette}</div>` : ""}</div>
    <div class="valore">${stimaB(g)}<small>stima</small></div></button>`;
}

const cartaSquadraSummer = (d) => `<div class="carta"><h3>La tua squadra</h3>
  <div class="lista">${d.squadra.map((g) => voceSummer(g)).join("")}</div></div>`;

// La propria partita in cima
const ordinaMia = (gare) => gare.slice().sort((a, b) => [b.casa.numero, b.ospite.numero].includes(stato.club.numero) - [a.casa.numero, a.ospite.numero].includes(stato.club.numero));
// Le carte del torneo a righe (DEC123): la nota è il posto della tua squadra, quello che ha segnato di più, i risultati
const miaNotaSummer = (d) => {
  const i = d.classifica.findIndex((r) => r.club.numero === stato.club.numero);
  return i < 0 ? "" : `${i + 1}° · ${d.classifica[i].vinte}–${d.classifica[i].perse}`;
};
const righeSummer = (d) => [tendina("su-classifica", cartaClassificaSummer(d), miaNotaSummer(d)),
  tendina("su-migliori", cartaMiglioriSummer(d), d.migliori.length ? esc(d.migliori[0].nome) : "")];
const cartaTurnoSummer = (t) => `<div class="carta"><h3>${esc(maiuscola(t.nome))}</h3><div class="risultati">${ordinaMia(t.gare).map(rigaRisultato).join("")}</div></div>`;

function cartaClassificaSummer(d) {
  if (!d.classifica.length) return "";
  const righe = d.classifica.map((r, i) => ({ ...r, posto: i + 1 }));
  return `<div class="carta"><h3>Classifica</h3><table class="tabella"><thead><tr><th></th><th class="sx">Club</th><th>V</th><th>P</th><th>+/−</th></tr></thead><tbody>
    ${righe.map((r) => `<tr class="${r.club.numero === stato.club.numero ? "mia" : ""} ${r.posto <= 4 ? "z-playoff" : ""}"><td>${r.posto}</td>
      <td class="sx"><span class="club-riga">${mini(r.club)}<span>${esc(r.club.nome)}</span></span></td><td>${r.vinte}</td><td>${r.perse}</td><td>${segno(r.differenza, 0)}</td></tr>`).join("")}</tbody></table>
    <p class="tenue piccolo">Le prime 4 vanno in semifinale.</p></div>`;
}

const cartaMiglioriSummer = (d) => (d.migliori.length ? `<div class="carta"><h3>I migliori del torneo</h3><p class="tenue piccolo">Per valutazione media.</p>
  <div class="lista">${d.migliori.map((g) => voceSummer(g, true)).join("")}</div></div>` : "");

function esitoSummer(d) {
  const miei = d.premi.filter((g) => g.squadra.numero === stato.club.numero), altri = d.premi.filter((g) => g.squadra.numero !== stato.club.numero);
  const fermi = d.infortuni.filter((x) => x.fuori);
  return `${d.campione ? `<p>Vince <b>${esc(d.campione.nome)}</b>${d.mvp ? `, MVP <button class="link" data-giocatore="${esc(d.mvp.id)}">${nomeG(d.mvp)}</button> <span class="tenue">(${cifreSummer(d.mvp)})</span>` : ""}.</p>` : ""}
    <h3>I tuoi premi</h3>${miei.length ? `<div class="lista">${miei.map((g) => voceSummer(g)).join("")}</div>` : '<p class="tenue piccolo">Stavolta nessuno: chi gioca bene ha più probabilità, mai la certezza.</p>'}
    ${altri.length ? `<h3>I premi grandi degli altri</h3><div class="lista">${altri.map((g) => voceSummer(g, true)).join("")}</div>` : ""}
    ${fermi.length ? `<p class="t-rossa piccolo">Si ${fermi.length === 1 ? "è fatto" : "sono fatti"} male: ${fermi.map((x) => `${esc(x.nome)} (${esc(x.descrizione)}, ${stimaPartite(x.stima)})`).join(", ")}.</p>` : ""}`;
}

async function ufficioSummer() {
  const d = await chiama("summer");
  if (!d.confermata) return convocatiSummer(d);
  const ultimo = d.turni[d.turni.length - 1];
  if (d.finita) {
    return `<div class="carta in-evidenza"><h2>Summer League finita</h2>${esitoSummer(d)}
        <p class="tenue piccolo">Sugli svincolati che hai invitato hai la prelazione: li trovi in cima al mercato, dopo la riunione di lega e gli scambi.</p>
        <div class="bottoni"><button class="bottone" data-azione="summer-chiudi">Vai alla riunione di lega</button></div></div>
      ${scambiDraft()}${cartaSquadraSummer(d)}${gruppo("", [tendina("su-turno", cartaTurnoSummer(ultimo), "ultimo turno"), ...righeSummer(d)])}`;
  }
  const p = d.prossimo, persi = d.persi.map((x) => `${esc(x.nome)} (${esc(x.club)})`).join(", ");
  return `<div class="carta in-evidenza"><h2>Summer League: ${esc(p.nome)}</h2>
      ${p.avversario ? `<div class="voce">${mini(p.avversario)}<div class="corpo"><div class="nome">Contro ${esc(p.avversario.nome)}</div><div class="dett">Campo neutro</div></div></div>`
    : `<p>La tua squadra ${d.giocate >= d.totale - 2 ? "è fuori" : "riposa"}: giocano le altre.</p>`}
      ${persi && !d.giocate ? `<p class="piccolo">Dalla tua lista sono andati ad altri club: ${persi}.</p>` : ""}
      <div class="bottoni"><button class="bottone" data-azione="summer-gioca" data-fino="giornata">Gioca ${p.avversario ? "la partita" : "il turno"}</button>
        <button class="bottone secondario" data-azione="summer-gioca" data-fino="tutto">Simula tutto</button>
        ${p.avversario || d.giocate < d.totale - 2 ? '<button class="bottone secondario" data-azione="rotazione" data-quale="summer">Chi gioca di più</button>' : ""}</div></div>
    ${scambiDraft()}${ultimo ? cartaTurnoSummer(ultimo) : ""}${gruppo("", [tendina("su-squadra", cartaSquadraSummer(d)), ...righeSummer(d)])}`;
}

// Nel mercato, i tuoi invitati ancora liberi: la prelazione vale solo se gli fai un'offerta
function cartaInvitatiSummer() {
  const xs = stato.invitati_summer || [];
  if (!xs.length) return "";
  return `<div class="carta in-evidenza"><h3>I tuoi invitati della Summer League</h3>
    <p class="tenue piccolo">Hai la prelazione: se la tua offerta è almeno pari a quella che sceglierebbero, firmano per te. Senza un'offerta non vale.</p>
    <div class="lista">${xs.map((g) => {
    const v = g.svincolato;
    return `<div class="con-bottoni">${voceSummer(g)}<p class="piccolo scadenza">Chiede circa ${cr(v.richiesta)} a stagione per ${stagioni(v.durata)}${v.interesse != null ? `, ${quantiClub(v.interesse)}` : ""}. ${testoOfferta(v)}</p>
      <div class="bottoni">${v.offerta != null ? bottoniOfferta(g)
    : `<button class="bottone piccolo" data-azione="offri-subito" data-id="${esc(g.id)}" data-stipendio="${cr(v.pronta)}" data-anni="${v.durata}">Offri ${cr(v.pronta)} per ${stagioni(v.durata)}</button>
        <button class="bottone piccolo secondario" data-giocatore="${esc(g.id)}">Altra offerta</button>`}</div></div>`;
  }).join("")}</div></div>`;
}

// ---------------- DEC93: riunioni di lega
// Le proposte dell'estate: un sì o un no a ciascuna, poi si contano i voti. La scelta resta nella pagina finché non voti.
// DEC98: prima del voto puoi presentare una proposta tua e parlare con qualche club per fargli cambiare idea.
let sceltaVoti = null;   // {chiave, voti: {tema: vero o falso}}
const CLIMA = { si: ["verde", "verso il sì"], no: ["rossa", "verso il no"], bilico: ["gialla", "in bilico"] };

const bottoneVoto = (tema, voto) => {
  const scelto = sceltaVoti.voti[tema] === voto;
  return `<button class="bottone voto ${scelto ? "" : "secondario"}" data-azione="riunione-scegli" data-tema="${esc(tema)}" data-voto="${voto ? "si" : "no"}" aria-pressed="${scelto}">${sceltaVoti.decido ? (voto ? "Approva" : "Respingi") : voto ? "Sì" : "No"}</button>`;
};

const cambioRegola = (p) => `<p class="cambio-regola"><span><small>Oggi</small>${esc(p.oggi)}</span><span class="freccia" aria-hidden="true">→</span><span><small>Proposta</small><b>${esc(p.dopo)}</b></span></p>`;

const siNo = (voto) => (voto ? "sì" : "no");
const testoPosizioni = (p) => `Gli altri club dicono: <b>${p.posizioni.si}</b> sì, <b>${p.posizioni.incerto}</b> ${p.posizioni.incerto === 1 ? "incerto" : "incerti"}, <b>${p.posizioni.no}</b> no.`;
const testoColloqui = (restano) => (restano ? `Ti ${restano === 1 ? "resta" : "restano"} <b>${restano}</b> ${restano === 1 ? "colloquio" : "colloqui"} per far cambiare idea agli altri club.` : "Hai finito i colloqui di quest'estate.");

function cartaRiforma(p) {
  const [colore, testo] = CLIMA[p.orientamento];
  return `<div class="carta proposta-lega"><h3>${esc(p.titolo)}</h3>
    <div class="etichette"><span class="etichetta ${colore}">${testo}</span>${p.tua ? '<span class="etichetta">la tua proposta</span>' : ""}</div>
    ${cambioRegola(p)}
    <p class="piccolo"><b>Chi ci guadagna:</b> ${esc(p.conviene)}.</p>
    <p class="piccolo"><b>Chi ci perde:</b> ${esc(p.non_conviene)}.</p>
    <p class="tenue piccolo">${esc(p.quando)}</p>
    <p class="piccolo">${testoPosizioni(p)}</p>
    ${p.impegno == null ? `<div class="bottoni" data-voti="${esc(p.tema)}">${bottoneVoto(p.tema, true)}${bottoneVoto(p.tema, false)}</div>`
    : `<p class="promessa-voto">${p.tua ? "Voti <b>sì</b>: è la tua proposta." : `Voti <b>${siNo(p.impegno)}</b>: l'hai promesso.`}</p>`}
    <div class="bottoni"><button class="bottone secondario" data-azione="riunione-club" data-tema="${esc(p.tema)}">Parla con gli altri club</button></div></div>`;
}

// Com'è andato il voto: i club si vedono aprendo l'elenco
function esitoProposta(p, aperta = false) {
  const club = (xs) => (xs.length ? xs.map((c) => `<span class="club-riga">${mini(c)}<span>${esc(c.nome)}</span></span>`).join("") : '<span class="tenue">nessuno</span>');
  return `<div class="esito-proposta"><p><b>${esc(p.titolo)}</b> <span class="etichetta ${p.approvata ? "verde" : "rossa"}">${p.approvata ? "approvata" : "respinta"}</span>${p.tua ? ' <span class="etichetta">la tua proposta</span>' : ""}</p>
    <p class="piccolo">${esc(p.oggi)} → ${esc(p.dopo)}</p>
    <p class="piccolo">${p.decisa_da_te ? `Hai deciso tu. La lega era ${p.favorevoli} sì e ${p.contrari} no` : `${p.favorevoli} sì e ${p.contrari} no${p.tuo == null ? "" : ` · tu hai votato ${p.tuo ? "sì" : "no"}`}`}.${p.approvata && aperta ? ` ${esc(p.quando)}` : ""}</p>
    ${p.superata ? `<p class="piccolo">I sì bastavano, ma non sta insieme a «${esc(p.superata)}», che è passata.</p>` : ""}
    <details><summary>Chi ha votato sì e chi no</summary><p class="piccolo"><b>Sì</b></p><div class="club-voti">${club(p.si)}</div>
      <p class="piccolo"><b>No</b></p><div class="club-voti">${club(p.no)}</div></details></div>`;
}

// DEC111: regole e temi divisi in soldi, rose e draft, stagione
const perGruppo = (xs) => [...new Set(xs.map((x) => x.gruppo))].map((nome) => [nome, xs.filter((x) => x.gruppo === nome)]);

const cartaRegoleLega = (d) => `<div class="carta"><h3>Le regole di oggi</h3>
  <p class="tenue piccolo">Quelle che la lega può cambiare con un voto, d'estate.</p>
  ${perGruppo(d.regole).map(([nome, xs]) => `<details class="gruppo-regole" ${xs.some((r) => r.dopo) ? "open" : ""}><summary>${esc(nome)}</summary><div class="lista">${xs.map((r) =>
    `<div class="voce"><div class="corpo"><div class="dett">${esc(r.nome)}</div><div class="nome">${esc(maiuscola(r.oggi))}</div>${r.dopo ? `<div class="dett">poi: <b>${esc(r.dopo)}</b></div>` : ""}</div></div>`).join("")}</div></details>`).join("")}</div>`;

async function ufficioRiunione() {
  const d = await chiama("riunioni"), r = d.oggi;
  if (r.votata) {
    return `<div class="carta in-evidenza"><h2>${r.proposte.some((p) => p.decisa_da_te) ? "Hai deciso tu" : "La lega ha votato"}</h2>
        ${r.proposte.map((p) => esitoProposta(p, true)).join("")}
        <div class="bottoni"><button class="bottone" data-azione="riunione-chiudi">Vai agli scambi</button></div></div>${scambiDraft()}${cartaRegoleLega(d)}`;
  }
  const chiave = `${attiva}|${stato.stagione}`;
  if (!sceltaVoti || sceltaVoti.chiave !== chiave) sceltaVoti = { chiave, voti: {}, decido: false };
  for (const p of r.proposte) if (p.impegno != null && sceltaVoti.voti[p.tema] == null) sceltaVoti.voti[p.tema] = p.impegno;
  if (sceltaVoti.decido) return riunioneDecisa(d);
  for (const p of r.proposte) if (p.impegno != null) sceltaVoti.voti[p.tema] = p.impegno;
  return `<div class="carta in-evidenza"><h2>Riunione di lega</h2>
      <p>I club votano ${r.proposte.length} proposte per cambiare le regole. Ogni club ha un voto: per approvarne una servono ${r.servono} sì su ${r.squadre}.</p>
      <p class="tenue piccolo">Gli altri hanno già deciso, guardando al loro interesse: l'etichetta dice che aria tira. Quando il voto è in bilico il tuo può bastare.</p>
      <p class="piccolo">${testoColloqui(r.colloqui.massimi - r.colloqui.fatti)}</p>
      <div class="bottoni"><button class="bottone secondario" data-azione="riunione-decido">Decido io</button></div>
      <p class="tenue piccolo">Con «Decido io» salti il voto: approvi o respingi ogni proposta e puoi aggiungerne altre.</p></div>${scambiDraft()}
    ${r.proposte.map(cartaRiforma).join("")}
    ${r.presentata ? "" : `<div class="carta"><h3>La tua proposta</h3>${r.da_presentare.length ? `<p class="piccolo">Puoi presentarne una a estate, su un tema che la lega non sta già votando${r.da_presentare.some((t) => t.tema === "espansione") ? ": anche un draft di espansione, con quante squadre vuoi" : ""}.</p>
      ${r.proposte.some((p) => p.tema === "espansione") ? '<p class="tenue piccolo">Un\'espansione è già al voto: con «Decido io» puoi cambiare quante squadre entrano.</p>' : ""}
      <div class="bottoni"><button class="bottone secondario" data-azione="riunione-presenta">Presenta una proposta</button></div>`
    : '<p class="tenue piccolo">Quest\'estate non c\'è un altro tema da proporre: sono già in discussione o sono stati decisi da poco.</p>'}</div>`}
    <div class="carta"><div class="bottoni"><button class="bottone" data-azione="riunione-vota">Conferma i voti</button></div></div>${cartaRegoleLega(d)}`;
}

function scegliVoto(el) {
  const { tema, voto } = el.dataset;
  sceltaVoti.voti[tema] = voto === "si";
  document.querySelector(`[data-voti="${CSS.escape(tema)}"]`).innerHTML = bottoneVoto(tema, true) + bottoneVoto(tema, false);
}

// DEC105: l'utente decide al posto della lega; i voti degli altri si vedono ma non contano
function riunioneDecisa(d) {
  const r = d.oggi;
  const carta = (p) => `<div class="carta proposta-lega"><h3>${esc(p.titolo)}</h3>${cambioRegola(p)}
    <p class="tenue piccolo">${esc(p.quando)} ${testoPosizioni(p)}</p>
    <div class="bottoni" data-voti="${esc(p.tema)}">${bottoneVoto(p.tema, true)}${bottoneVoto(p.tema, false)}</div>
    ${p.tema === "espansione" && r.da_decidere.some((t) => t.tema === p.tema) ? '<div class="bottoni"><button class="bottone secondario piccolo" data-azione="riunione-presenta">Cambia quante squadre</button></div>' : ""}</div>`;
  return `<div class="carta in-evidenza"><h2>Riunione di lega: decidi tu</h2>
      <p>Ogni proposta passa o non passa come dici tu: il voto degli altri club non conta, e nemmeno i voti che hai promesso.</p>
      <div class="bottoni"><button class="bottone secondario" data-azione="riunione-decido">Torna al voto della lega</button></div></div>
    ${r.proposte.map(carta).join("")}
    ${r.da_decidere.length ? `<div class="carta"><h3>Altre regole</h3><p class="piccolo">Puoi aggiungere tutte le proposte che vuoi.</p>
      <div class="bottoni"><button class="bottone secondario" data-azione="riunione-presenta">Aggiungi una proposta</button></div></div>` : ""}
    <div class="carta"><div class="bottoni"><button class="bottone" data-azione="riunione-vota">Conferma le decisioni</button></div></div>${cartaRegoleLega(d)}`;
}

// LEG310: il draft di espansione sta in cima, con la scelta di quante squadre nuove
let espansioneAperta = null;   // {tema, squadre, decido, giaDentro: a quante squadre porta la proposta già sul tavolo}
function cartaProponiEspansione() {
  const { tema: t, squadre, giaDentro } = espansioneAperta;
  const parti = t.opzioni.findIndex((o) => o.nuove === (squadre % 2 ? 1 : 2));   // di solito si resta pari
  return `<div class="carta"><h3>Draft di espansione</h3>
    <p class="piccolo">L'estate prossima entrano squadre nuove, che scelgono tra i giocatori non protetti degli altri club. Oggi la lega ha ${esc(t.oggi)}.${giaDentro ? ` La proposta sul tavolo porta la lega a ${esc(giaDentro)}: qui la cambi.` : ""}</p>
    <div class="campo"><label for="esp-quante">Quante squadre nuove</label><select id="esp-quante">${t.opzioni.map((o, i) =>
      `<option value="${i}" ${i === Math.max(0, parti) ? "selected" : ""}>${o.nuove} · si passa a ${esc(o.dopo)}</option>`).join("")}</select></div>
    <div id="esp-dettagli">${dettagliEspansione(Math.max(0, parti))}</div></div>`;
}

function dettagliEspansione(i) {
  const { tema: t, squadre, decido, giaDentro } = espansioneAperta, o = t.opzioni[i];
  return `<p class="piccolo">Ogni squadra giocherà ${o.partite} partite di regular season.${(squadre + o.nuove) % 2 ? " Con un numero dispari di squadre, a ogni giornata una riposa." : ""}</p>
    <p class="piccolo"><b>Chi ci guadagna:</b> ${esc(o.conviene)}.</p><p class="piccolo"><b>Chi ci perde:</b> ${esc(o.non_conviene)}.</p>
    ${decido ? "" : '<p class="tenue piccolo">Oltre le due squadre, più ne proponi e meno piace agli altri club.</p>'}
    <div class="bottoni"><button class="bottone secondario piccolo" data-azione="riunione-proponi" data-tema="${esc(t.tema)}" data-opzione="${i}" data-titolo="${esc(o.titolo)}" data-dopo="${esc(o.dopo)}">${giaDentro ? "Cambiala" : decido ? "Aggiungila" : "Presentala"}</button></div>`;
}

// La proposta tua: ogni tema con i valori possibili e a chi convengono
function apriPresenta() {
  return chiediFoglio("presenta", () => chiama("riunioni"), ({ oggi: r }) => {
    const { decido } = sceltaVoti, temi = decido ? r.da_decidere : r.da_presentare;
    const tema = temi.find((t) => t.tema === "espansione"), sulTavolo = r.proposte.find((p) => p.tema === "espansione");
    espansioneAperta = tema && { tema, squadre: r.squadre, decido, giaDentro: sulTavolo ? sulTavolo.dopo : "" };
    apriFoglio(`<h2>${decido ? "Aggiungi" : "Presenta"} una proposta</h2>
      <p class="tenue piccolo">${decido ? "Quante ne vuoi, una per tema: poi le approvi tu." : "Una sola a estate, e dopo non si ritira. Gli altri club decidono subito, guardando al loro interesse; il tuo voto è sì."}</p>
      ${tema ? cartaProponiEspansione() : ""}
      ${perGruppo(temi.filter((t) => t !== tema)).map(([nome, temi]) => `<details class="gruppo-regole temi"><summary>${esc(nome)} <span class="tenue">(${temi.length})</span></summary>${temi.map((t) => `<div class="carta"><h3>${esc(t.nome)}</h3><p class="tenue piccolo">Oggi: ${esc(t.oggi)}.</p>
        ${t.opzioni.map((o, i) => `<div class="opzione-lega"><p><b>${esc(maiuscola(o.dopo))}</b></p>
          <p class="piccolo"><b>Chi ci guadagna:</b> ${esc(o.conviene)}.</p><p class="piccolo"><b>Chi ci perde:</b> ${esc(o.non_conviene)}.</p>
          <div class="bottoni"><button class="bottone secondario piccolo" data-azione="riunione-proponi" data-tema="${esc(t.tema)}" data-opzione="${i}" data-titolo="${esc(o.titolo)}" data-dopo="${esc(o.dopo)}">${decido ? "Aggiungila" : "Presentala"}</button></div></div>`).join("")}</div>`).join("")}</details>`).join("")}`);
  });
}

async function presentaProposta(el) {
  const { tema, opzione, titolo, dopo } = el.dataset;
  if (sceltaVoti.decido) {
    sceltaVoti.voti[tema] = true;
    return azione("presenta", { tema, opzione: Number(opzione), decido: true }, "Aggiungo la proposta…");
  }
  if (!(await conferma({ titolo: "Presentare questa proposta?", testo: `${titolo}: ${dopo}. È una sola a estate e non si ritira.`, si: "Presentala" }))) return;
  if (await azione("presenta", { tema, opzione: Number(opzione) }, "I club la leggono…")) avviso("Proposta presentata: guarda che aria tira", true);
}

// I club davanti a una proposta: chiedi un sì o un no, parlando o promettendo il tuo voto su un'altra
let colloquio = null;   // {tema, verso, dati}
const POSIZIONI = { si: ["verde", "dice sì"], no: ["rossa", "dice no"], incerto: ["gialla", "incerto"] };
const ESITI_COLLOQUIO = { convinto: "Ha cambiato idea", fermo: "Resta della sua idea", "già con te": "Era già con te" };

function apriColloqui(tema) {
  return chiediFoglio(`colloqui|${tema}`, () => chiama("colloqui", { tema }), (dati) => {
    colloquio = { tema, dati, verso: dati.impegno ?? (sceltaVoti && sceltaVoti.voti[tema]) ?? true };
    apriFoglio(`<h2>Parla con gli altri club</h2><div id="colloqui">${htmlColloqui()}</div>`);
  });
}

function rigaColloquio(x) {
  const [colore, testo] = POSIZIONI[x.posizione], k = x.colloquio, d = colloquio.dati;
  const n = x.club.numero, parla = !k && d.restano > 0;
  const dett = k ? (k.qui ? ESITI_COLLOQUIO[k.esito] : `Gli hai già parlato di «${esc(k.su)}»`)
    : `Se gli parli: ${esc(x.possibilita)}${x.amico ? ", avete fatto uno scambio quest'anno" : ""}`;
  return `<div class="riga-colloquio"><div class="testa-colloquio">${mini(x.club)}<b>${esc(x.club.nome)}</b><span class="etichetta ${colore}">${testo}</span></div>
    <p class="tenue piccolo">${dett}.</p>
    ${parla && x.scambio ? `<p class="tenue piccolo">Se prometti ${siNo(x.scambio.voto)} a «${esc(x.scambio.titolo)}»: ${esc(x.scambio.possibilita)}.</p>` : ""}
    ${parla ? `<div class="bottoni"><button class="bottone secondario piccolo" data-azione="colloquio-parla" data-club="${n}">Parlagli</button>
      ${x.scambio ? `<button class="bottone secondario piccolo" data-azione="colloquio-parla" data-club="${n}" data-voto="1">Prometti il voto</button>` : ""}</div>` : ""}</div>`;
}

function htmlColloqui() {
  const { dati: d, verso } = colloquio, vuole = verso ? "si" : "no";
  const sentito = (x) => !!(x.colloquio && x.colloquio.qui);   // in cima: si vede subito com'è andata
  const daSentire = [...d.club.filter(sentito), ...d.club.filter((x) => !sentito(x) && x.posizione !== vuole)];
  const conTe = d.club.filter((x) => !sentito(x) && x.posizione === vuole);
  const scelta = (v) => `<button class="bottone voto ${verso === v ? "" : "secondario"}" data-azione="colloquio-verso" data-voto="${siNo(v)}" aria-pressed="${verso === v}">Chiedi un ${siNo(v)}</button>`;
  return `<div class="carta"><h3>${esc(d.titolo)}</h3><p class="piccolo">${esc(d.oggi)} → <b>${esc(d.dopo)}</b></p>
      <p class="piccolo">${testoPosizioni(d)} Per approvarla servono ${d.servono} sì su ${d.squadre}, contando il tuo voto.</p>
      ${d.impegno == null ? `<div class="bottoni">${scelta(true)}${scelta(false)}</div>` : `<p class="piccolo">Chiedi un <b>${siNo(d.impegno)}</b>, come il voto che devi dare.</p>`}</div>
    <div class="carta"><p class="piccolo">${testoColloqui(d.restano)}</p>
      <p class="tenue piccolo">Con ogni club parli una volta sola. Se era già con te il colloquio non si consuma. Se prometti un voto e lui accetta, poi devi mantenerlo.</p></div>
    <div class="carta"><h3>Da convincere</h3>${daSentire.length ? aPezzi(daSentire.map(rigaColloquio), 8) : '<p class="tenue piccolo">Sono tutti d\'accordo con te.</p>'}</div>
    ${conTe.length ? `<div class="carta"><h3>Già d'accordo con te</h3><div class="club-voti">${conTe.map((x) => `<span class="club-riga">${mini(x.club)}<span>${esc(x.club.nome)}</span></span>`).join("")}</div></div>` : ""}`;
}

function ridisegnaColloqui() {
  const box = $("#colloqui");
  if (!box || !colloquio) return;
  const tutti = box.querySelector(".altri:not([hidden])");   // «Mostra altri» già aperto: resta aperto
  box.innerHTML = htmlColloqui();
  if (tutti) box.querySelectorAll(".mostra-altri").forEach((x) => x.click());
}

async function parlaClub(el) {
  try {
    stato = await chiama("convinci", { tema: colloquio.tema, club: Number(el.dataset.club), verso: colloquio.verso, voto: !!el.dataset.voto });
    colloquio.dati = await chiama("colloqui", { tema: colloquio.tema });
    disegna();
    avviso(stato.colloquio.testo, stato.colloquio.esito !== "fermo");
  } catch (e) { avviso(e.message); }
  ridisegnaColloqui();
}

async function votaRiunione() {
  const { decido } = sceltaVoti;
  const mancano = [...document.querySelectorAll("[data-voti]")].filter((x) => sceltaVoti.voti[x.dataset.voti] == null).length;
  const che = decido ? ["la decisione su", "le decisioni su"] : ["il voto a", "i voti a"];
  if (mancano) return avviso(mancano === 1 ? `Manca ${che[0]} una proposta` : `Mancano ${che[1]} ${mancano} proposte`);
  if (decido && !(await conferma({ titolo: "Confermare le decisioni?", testo: "Valgono al posto del voto della lega: dopo non si cambiano più.", si: "Conferma" }))) return;
  if (await azione("vota", decido ? { voti: sceltaVoti.voti, decido } : { voti: sceltaVoti.voti }, "La lega conta i voti…")) inCima();
}

// ---------------- DEC94: draft di espansione
// Prima si sceglie chi proteggere (con la proposta già segnata), poi si vede chi hanno preso le squadre nuove.
let sceltaProtetti = null;   // {chiave, ids: [id], quanti}
const quantiGiocatori = (n) => (n === 1 ? "un giocatore" : `${n} giocatori`);
const notaContratto = (g) => (g.contratto ? ` · ${cr(g.contratto.stipendio)} per ${stagioni(g.contratto.anni)}` : "");
const elencoNuove = (xs) => xs.map((c) => `<div class="voce">${stemma(c.colori, c.sigla)}<div class="corpo"><div class="nome">${esc(c.nome)}</div><div class="dett">${c.tecnico ? `tecnico ${esc(c.tecnico)}` : "senza tecnico"}</div></div></div>`).join("");

const bottoneProtetto = (id, nome) => {
  const dentro = sceltaProtetti.ids.includes(id);
  return `<button class="tocca-convocato ${dentro ? "dentro" : ""}" data-azione="espansione-tocca" data-id="${esc(id)}" data-nome="${esc(nome)}" aria-pressed="${dentro}" aria-label="Proteggi ${esc(nome)}">${dentro ? "✓" : "+"}</button>`;
};
const cifreProtetti = (d) => `<div class="cifre tre">${cifra("protetti", `${sceltaProtetti.ids.length} su ${d.quanti}`)}${cifra("scoperti", d.totale - sceltaProtetti.ids.length)}${cifra("ne perdi al massimo", Math.min(d.nuove, d.totale - sceltaProtetti.ids.length))}</div>`;

async function ufficioEspansione() {
  const d = await chiama("espansione"), n = d.nuove.length;
  if (d.fatta) {
    return `<div class="carta in-evidenza"><h2>${n === 1 ? `Benvenuta, ${esc(d.nuove[0].nome)}` : "Benvenute nella lega"}</h2>
        <p>${d.persi.length ? `Perdi ${quantiGiocatori(d.persi.length)} e ricevi` : "Non perdi nessuno e ricevi"} <b>${crediti1(d.crediti)}</b>.</p>
        ${d.persi.length ? `<div class="lista">${d.persi.map((g) => voceGiocatore({ ...g, nome_club: "" }, null, ` · va a ${esc(g.a.nome)}`)).join("")}</div>` : ""}
        <div class="bottoni"><button class="bottone" data-azione="espansione-chiudi">Vai al draft</button></div></div>${carteEspansione(d)}`;
  }
  const chiave = `${attiva}|${stato.stagione}`;
  if (!sceltaProtetti || sceltaProtetti.chiave !== chiave) {
    sceltaProtetti = { chiave, ids: d.giocatori.filter((g) => g.proposto).map((g) => g.id) };
  }
  Object.assign(sceltaProtetti, { quanti: d.quanti, totale: d.giocatori.length, nuove: n });
  return `<div class="carta in-evidenza"><h2>Draft di espansione</h2>
      <p>${n === 1 ? "Entra una squadra nuova" : `Entrano ${n} squadre nuove`}. Proteggi ${quantiGiocatori(d.quanti)}: gli altri sono scoperti${n === 1 ? " e ne puoi perdere uno" : `, e ogni squadra nuova può prendertene uno`}.</p>
      <p class="tenue piccolo">Ricevi ${crediti1(d.quota)}, più ${cr(d.compenso)} per ogni giocatore che perdi. Chi parte porta con sé il suo contratto. Le squadre nuove scelgono al massimo ${d.scelte_massime} giocatori a testa, dentro il tetto.</p>
      <div class="lista">${elencoNuove(d.nuove)}</div>
      <div id="scelta-protetti">${cifreProtetti(sceltaProtetti)}</div>
      <div class="bottoni"><button class="bottone" data-azione="espansione-conferma">Conferma i protetti</button></div></div>
    <div class="carta"><h3>La tua rosa</h3><p class="tenue piccolo">Tocca ✓ per scoprire un giocatore, + per proteggerlo. Sono già segnati quelli che proteggerebbe il tuo staff, contando anche il contratto.</p>
      <div class="lista">${d.giocatori.map((g) => `<div class="riga-convocato">${voceGiocatore({ ...g, segni: etichettaIncedibile(g.id) }, null, notaContratto(g))}${bottoneProtetto(g.id, g.nome)}</div>`).join("")}</div></div>`;
}

const carteEspansione = (d) => d.scelte.map((x) => `<div class="carta"><h3>${esc(x.club.nome)}: ${quantiGiocatori(x.giocatori.length)}</h3>
  <div class="lista">${x.giocatori.map((g) => voceGiocatore({ ...g, nome_club: "" }, null, ` · da ${esc(g.da.nome)}${notaContratto(g)}`)).join("")}</div></div>`).join("");

function toccaProtetto(el) {
  const { id, nome } = el.dataset, x = sceltaProtetti;
  if (x.ids.includes(id)) x.ids = x.ids.filter((k) => k !== id);
  else if (x.ids.length >= x.quanti) return avviso(`Ne puoi proteggere ${x.quanti}: prima togline uno`);
  else x.ids.push(id);
  $("#scelta-protetti").innerHTML = cifreProtetti(x);
  el.outerHTML = bottoneProtetto(id, nome);
}

async function confermaProtetti() {
  const x = sceltaProtetti, mancano = x.quanti - x.ids.length;
  if (mancano) return avviso(`Puoi proteggerne ${mancano === 1 ? "ancora uno" : `ancora ${mancano}`}`);
  if (!(await conferma({ titolo: "Confermare i protetti?", testo: "Le squadre nuove scelgono subito: dopo non si cambia più.", si: "Conferma" }))) return;
  if (await azione("proteggi", { ids: x.ids }, "Le squadre nuove scelgono…")) inCima();
}

// DEC107: con i conti in rosso e il mercato bloccato, che cosa si può fare ancora
function avvisoBloccato(che) {
  if (!stato.conti || !stato.conti.mercato_fermo) return "";
  const testo = { offerte: `puoi offrire solo il minimo, ${cr(stato.stipendio_minimo)}`, scambi: "negli scambi non puoi prendere più stipendi di quanti ne cedi" }[che];
  return `<p class="piccolo t-rossa">Sei in debito e il mercato è bloccato: ${testo}.</p>`;
}

function ufficioScambi() {
  return `<div class="carta in-evidenza"><h2>Scambi d'estate</h2><p>Ora scambiano anche gli altri club tra loro. È l'ultima occasione prima del mercato degli svincolati.</p>
      <div class="bottoni"><button class="bottone" data-azione="chiudi-scambi">Chiudi gli scambi</button></div></div>${cartaFinestra()}${gruppo("", righePareri())}${cartaAnticipati()}${cartaNotizie()}${cartaCassa()}`;
}

// DEC90: il mercato dura 6 giornate; dopo ognuna chi ha una tua offerta firma, sceglie un altro club o ti risponde
const quantiClub = (n) => (n == null ? "" : n === 0 ? "nessun club lo cerca" : n === 1 ? "lo cerca un club" : `lo cercano ${n} club`);

const OSTACOLI = { rosa: "hai la rosa piena", tetto: "lo stipendio non entra nelle regole del tetto", conti: "con i conti in rosso puoi offrire solo il minimo" };

// LEG295: un'offerta al tuo restricted che vale meno della qualificante: lui può sempre prendere quella
const testoSotto = (qualificante) => `<span class="t-rossa">Vale meno della tua offerta qualificante: se resta con te firma quella, ${cr(qualificante)} per una stagione, e poi è libero di andare dove vuole.</span>`;

function testoOfferta(v) {
  if (v.offerta == null) return "";
  const r = v.risposta;
  const testo = r ? `<span class="${r.basta ? "t-verde" : r.ostacolo || r.vicino ? "t-rossa" : ""}">${esc(r.testo)}</span>`
    : v.ostacolo ? `<span class="t-rossa">Adesso non vale: ${OSTACOLI[v.ostacolo]}.</span>` : "Risponde alla fine della giornata.";
  const n = v.anni_offerta || v.durata, sale = n > 1 && v.variazione_offerta;
  return `La tua offerta: <b>${cr(v.offerta)} per ${stagioni(n)}</b>${sale ? `, poi ${testoVariazione(sale)}, in media ${cr(v.media_offerta)}` : ""}${testoUltima(v.ultima_offerta, n)}. ${testo}${v.sotto_qualificante ? ` ${testoSotto(v.qualificante)}` : ""}`;
}

function bottoniOfferta(g) {
  const v = g.svincolato, r = v.risposta;
  const rilancio = r && !v.ostacolo && !r.basta && !r.troppo && r.chiede != null && Math.abs(r.chiede - v.media_offerta) > 0.004;
  const n = v.anni_offerta || v.durata, sale = n > 1 ? v.variazione_offerta : 0;
  return `${rilancio ? `<button class="bottone piccolo" data-azione="offri-subito" data-id="${esc(g.id)}" data-stipendio="${cr(primaStagione(r.chiede, n, sale))}" data-anni="${n}" data-variazione="${sale}" data-ultima="${v.ultima_offerta || ""}">Offri ${cr(r.chiede)}${sale ? " in media" : ""}</button>` : ""}
    <button class="bottone piccolo secondario" data-giocatore="${esc(g.id)}">Cambia l'offerta</button>
    <button class="bottone piccolo secondario" data-azione="ritira-offerta" data-id="${esc(g.id)}">Ritira</button>`;
}

const listaOfferte = () => (stato.trattative.length ? `<div class="lista">${stato.trattative.map((g) => {
  const n = quantiClub(g.svincolato.interesse);
  return `<div class="con-bottoni">${voceGiocatore({ ...g, offerta: null }, null, n ? ` · ${n}` : "")}
    <p class="piccolo scadenza">${testoOfferta(g.svincolato)}</p><div class="bottoni">${bottoniOfferta(g)}</div></div>`;
}).join("")}</div>` : "");

function cartaFirmeGiornata() {
  const m = stato.mercato;
  if (!m || m.giorno < 2) return "";
  const righe = m.firme.map((f) => `<button class="voce ${f.club.numero === stato.club.numero ? "mia" : ""}" data-giocatore="${esc(f.id)}">${posB(f.pos)}<div class="corpo"><div class="nome">${nomeG(f)}</div>
    <div class="dett">${esc(f.club.nome)}${f.pareggiata ? ` · pareggia l'offerta di ${esc(f.pareggiata)}` : ""}</div></div><div class="valore">${cr(f.stipendio)}<small>× ${stagioni(f.anni)}${freccia(f)}</small></div></button>`).join("");
  return `<div class="carta"><h3>Firme della giornata ${m.giorno - 1}</h3><p class="tenue piccolo">${m.ieri === 0 ? "Nessuno ha firmato." : m.ieri === 1 ? "Ha firmato un giocatore."
    : `Hanno firmato ${m.ieri} giocatori${m.ieri > m.firme.length ? `: qui i ${m.firme.length} contratti più ricchi` : ""}.`} In tutto ${m.firmati}.</p>
    ${righe ? `<div class="lista">${righe}</div>` : ""}</div>`;
}

// DEC132, LEG285: i tuoi restricted che hanno scelto un altro club: o pareggi, con lo stesso contratto, o vanno via
function cartaPareggi() {
  const xs = stato.mercato.da_pareggiare;
  if (!xs.length) return "";
  const righe = xs.map((x) => `<div class="con-bottoni">${voceGiocatore({ ...x, restricted: null })}
      <p class="piccolo scadenza">Ha scelto <b>${esc(x.da.nome)}</b>: ${stagioni(x.anni)} a ${x.variazione && x.anni > 1 ? `${cr(x.stipendio)}, poi ${testoVariazione(x.variazione)} (in media ${cr(x.media)})` : `${cr(x.stipendio)} a stagione`}${testoUltima(x.ultima, x.anni)}.
        Secondo te vale circa ${cr(x.richiesta)}. Se pareggi il monte va a ${cr(x.monte_dopo)}, tetto ${tettoT(stato.tetto)}.${x.ostacolo ? ` <span class="t-rossa">${esc(x.ostacolo)}.</span>` : ""}</p>
      <div class="bottoni">${x.ostacolo ? "" : `<button class="bottone piccolo" data-azione="pareggia" data-id="${esc(x.id)}" data-si="1" data-nome="${esc(x.nome)}">Pareggia</button>`}
        <button class="bottone piccolo secondario" data-azione="pareggia" data-id="${esc(x.id)}" data-nome="${esc(x.nome)}">Lascialo andare</button></div></div>`);
  return `<div class="carta in-evidenza"><h2>${xs.length === 1 ? "Un'offerta da pareggiare" : `${xs.length} offerte da pareggiare`}</h2>
      <p class="tenue piccolo">${xs.length === 1 ? "È un tuo restricted" : "Sono tuoi restricted"}: con lo stesso contratto ${xs.length === 1 ? "resta" : "restano"} da te. Il mercato aspetta la tua risposta.</p>
      <div class="lista">${righe.join("")}</div></div>`;
}

function ufficioSvincolati() {
  const s = stato, m = s.mercato, aspetta = m.da_pareggiare.length > 0;
  const ultima = m.giorno === m.giorni;
  return `${cartaPareggi()}<div class="carta ${aspetta ? "" : "in-evidenza"}"><h2>Mercato degli svincolati</h2>
      <p>${m.finito ? "<b>Le giornate sono finite</b>: quando hai risposto il mercato si chiude." : `<b>Giornata ${m.giorno} di ${m.giorni}</b>${ultima ? ": è l'ultima, chi è ancora libero prende la migliore offerta che ha." : ""}`}</p>
      <p class="tenue piccolo">Alla fine di ogni giornata chi ha un'offerta che gli piace firma; gli altri aspettano e chiedono un po' meno il giorno dopo, ma intanto i club finiscono
        soldi e posti. Contano lo stipendio, il posto da titolare, il club di prima e la forza della squadra. Le tue offerte restano valide finché non le ritiri.</p>
      <div class="cifre">${cifra("monte ingaggi", cr(s.monte))}${cifra("tetto", tettoT(s.tetto))}${cifra("stipendio minimo", cr(s.stipendio_minimo))}${cifra("giocatori", s.rosa)}</div>
      ${s.medio ? `<p class="piccolo"><b>Eccezione per gli svincolati:</b> quest'estate puoi firmarne uno fino a ${cr(s.medio)} a stagione anche sopra il tetto.</p>` : ""}
      ${avvisoBloccato("offerte")}<h3>Le tue offerte</h3>${listaOfferte() || '<p class="tenue piccolo">Nessuna offerta.</p>'}
      ${aspetta ? "" : `<div class="bottoni"><button class="bottone" data-azione="giornata-mercato">${ultima ? "Gioca l'ultima giornata" : "Fine della giornata"}</button>
        ${ultima ? "" : '<button class="bottone secondario" data-azione="chiudi-mercato">Simula tutto</button>'}</div>`}</div>
    ${gruppo("", [...righePareri(), tendina("firme", cartaFirmeGiornata(), m.ieri === 1 ? "una firma" : `${m.ieri} firme`),
    tendina("scaduti", cartaTuoiScaduti(), giocatori((s.tuoi_scaduti || []).length), { aperta: true }),
    tendina("invitati", cartaInvitatiSummer(), giocatori((s.invitati_summer || []).length), { titolo: "Invitati della Summer League" }),
    tendina("anticipati", cartaAnticipati(), giocatori((s.anticipati || []).length)),
    tendina("notizie", cartaNotizie(), s.notizie.length ? esc(s.notizie[0].t) : "")])}${filtriElenco("Svincolati")}`;
}

// DEC53: chi ha appena finito il contratto con te, con l'offerta pronta a quello che chiede secondo le tue stime
function cartaTuoiScaduti() {
  const xs = stato.tuoi_scaduti || [];
  if (!xs.length) return "";
  const righe = xs.map((g) => {
    const v = g.svincolato;
    const testo = [`Chiede circa ${cr(v.richiesta)} a stagione per ${stagioni(v.durata)}${v.interesse != null ? `, ${quantiClub(v.interesse)}` : ""}.`, TESTI_VINCOLO[v.vincolo], testoScontento(v.scontento),
      g.restricted && `Ha la tua offerta qualificante, ${cr(g.restricted.offerta)} per una stagione: se sceglie un altro club puoi pareggiare.`,
      testoOfferta(v)].filter(Boolean).join(" ");
    const bottoni = v.scontento === "rifiuta" ? ""
      : v.offerta != null ? bottoniOfferta(g)
      : `<button class="bottone piccolo" data-azione="offri-subito" data-id="${esc(g.id)}" data-stipendio="${cr(v.pronta)}" data-anni="${v.durata}">Offri ${cr(v.pronta)} per ${stagioni(v.durata)}</button>
          <button class="bottone piccolo secondario" data-giocatore="${esc(g.id)}">Altra offerta</button>`;
    return `<div class="con-bottoni">${voceGiocatore(g)}<p class="piccolo scadenza">${testo}</p>${bottoni ? `<div class="bottoni">${bottoni}</div>` : ""}</div>`;
  });
  return `<div class="carta in-evidenza"><h3>I tuoi in scadenza</h3>
      <p class="tenue piccolo">Hanno appena finito il contratto con te: come loro club di prima hai un vantaggio. Con «Offri» gli offri quello che chiedono secondo le tue stime, a un restricted quanto permettono le regole; con «Altra offerta» scegli tu stipendio, durata e se sale o scende ogni anno.</p>
      <div class="lista">${aPezzi(righe, 3)}</div></div>`;
}

async function ufficioCompletamento() {
  const s = stato, r = { ...opzioni.rosa, massima: stato.rosa_massima };
  const rosa = await chiama("rosa");
  const manca = Object.entries(s.mancanti).filter(([, n]) => n > 0);
  const troppi = s.rosa - r.massima;
  return `<div class="carta in-evidenza"><h2>Completa la rosa</h2>
      <p>${s.rosa} giocatori (da ${r.minima} a ${r.massima}).${manca.length ? ` Mancano: ${manca.map(([ruolo, n]) => `${n} ${n === 1 ? ruolo.toLowerCase() : RUOLI_PLURALI[ruolo] || ruolo.toLowerCase()}`).join(", ")}.` : ""}
        ${troppi > 0 ? `Sono ${troppi} di troppo: tagliane ${troppi} dalla tua rosa qui sotto.` : ""}</p>
      <p class="tenue piccolo">Puoi firmare svincolati per una stagione allo stipendio minimo, quest'anno <b>${cr(s.stipendio_minimo)}</b>. Se mancano giocatori, all'inizio della stagione la rosa si completa da sola al minimo.</p>
      <div class="bottoni"><button class="bottone" data-azione="inizia-stagione">Inizia la stagione ${s.stagione + 1}</button>
        ${manca.length ? `<button class="bottone secondario" data-azione="completa-minimi">Completa al minimo</button>` : ""}</div></div>
    ${gruppo("", [...righePareri(), tendina("rosa", cartaRosa(rosa), `da ${r.minima} a ${r.massima}`, { aperta: troppi > 0 }),
    tendina("giovani", cartaGiovani(rosa.giovani, rosa.posti_giovani), "", {}),
    tendina("anticipati", cartaAnticipati(), giocatori((s.anticipati || []).length)),
    tendina("notizie", cartaNotizie(8), s.notizie.length ? esc(s.notizie[0].t) : "")])}${filtriElenco("Svincolati da firmare al minimo")}`;
}

// ------------------------------------------------------------ intesa e mezzo campo
// Adesione al tecnico (LEG067): punti in ogni partita, da −4 a +0,5. Intesa tra compagni: da 0 a 100.
const giudizioIntesa = (x) => (x >= 0.25 ? "ottima" : x >= -0.5 ? "buona" : x >= -1.5 ? "discreta" : "scarsa");
const giudizioCompagni = (x) => (x >= 70 ? "affiatati" : x >= 50 ? "buona" : x >= 35 ? "in crescita" : "appena formati");
const pallinoG = (giudizio) => `<span class="intesa ${giudizio}" title="intesa ${giudizio}"></span>`;
const pallino = (x) => (x == null ? "" : pallinoG(giudizioIntesa(x)));
const LEGENDA_INTESA = `<p class="tenue piccolo legenda">Intesa con il tecnico: ${["ottima", "buona", "discreta", "scarsa"].map((k) => `${pallinoG(k)} ${k}`).join(" · ")}</p>`;

// Mezzo campo con il canestro in basso, coordinate su 100×64: quintetto in Rosa e posizione nella scheda del giocatore
const PUNTI_CAMPO = { PM: [50, 12], GU: [84, 26], AP: [16, 26], AG: [68, 47], CE: [32, 47] };
// DEC158: gli stessi cinque sul campo in prospettiva, dove stanno in piedi sopra il loro punto: chi è lontano ha meno spazio
// ai lati, quindi le guardie vanno verso le linee e i lunghi più vicini al canestro
const PUNTI_PROSPETTIVA = { PM: [50, 8], GU: [91, 24], AP: [9, 24], AG: [69, 54], CE: [31, 54] };
// Il campo sdraiato, calcolato e non girato dallo stile: resta nitido, non costa niente e cresce con lo schermo. Un punto
// (x, y) del campo 100×64 va su un disegno 100×ALTO_PROSPETTIVA; il fondo (y = 0) è grande tre quarti del davanti
const ALTO_PROSPETTIVA = 74, LONTANO = 0.34, ORIZZONTE = 205, DAVANTI = 68;
function inProspettiva([x, y]) {
  const grande = 1 / (1 + LONTANO * (1 - y / 64));
  return [50 + (x - 50) * 0.96 * grande, DAVANTI - ORIZZONTE * (1 - grande)];
}
// I cinque titolari nei cinque punti, dal playmaker al centro: se due hanno la stessa posizione (quintetto piccolo o
// senza ruoli) il secondo prende il punto accanto, così nessuno ne copre un altro
function puntiQuintetto(posti, dove = PUNTI_CAMPO) {
  const ordine = Object.keys(dove), punti = [];
  posti.map((p, i) => [ordine.indexOf(p), i]).sort((a, b) => a[0] - b[0] || a[1] - b[1])
    .forEach(([, i], k) => { punti[i] = dove[ordine[k]]; });
  return punti;
}
const LINEE_CAMPO = `<g fill="none" stroke="currentColor" stroke-width="0.9"><rect x="2" y="2" width="96" height="60" rx="1"/>
  <path d="M35 62V38h30v24M10 62v-6a40 40 0 0 1 80 0v6M44 2a6 6 0 0 0 12 0M46 59h8"/><circle cx="50" cy="38" r="6"/><circle cx="50" cy="56.5" r="1.8"/></g>`;
// Le stesse linee in prospettiva, sul parquet del colore del club con le doghe, il bordo di legno e la luce davanti
function campoSdraiato(id) {
  const linea = (punti, chiusa = false) => `M${punti.map((p) => inProspettiva(p).map((v) => v.toFixed(2)).join(" ")).join("L")}${chiusa ? "Z" : ""}`;
  const arco = (cx, cy, r, da, a) => Array.from({ length: 25 }, (_, i) => { const t = Math.PI * (da + ((a - da) * i) / 24); return [cx + r * Math.cos(t), cy + r * Math.sin(t)]; });
  const fascia = (x1, x2, y1, y2) => linea([[x1, y1], [x2, y1], [x2, y2], [x1, y2]], true);
  const doghe = Array.from({ length: 10 }, (_, i) => fascia(i * 10, i * 10 + 5, 0, 64)).join("");
  const [sinistra, sotto] = inProspettiva([0, 64]), [destra] = inProspettiva([100, 64]);
  const righe = [linea([[2, 2], [98, 2], [98, 62], [2, 62]], true), linea([[35, 62], [35, 38], [65, 38], [65, 62]]),
    linea([[10, 62], ...arco(50, 56, 40, 1, 2), [90, 62]]), linea(arco(50, 2, 6, 1, 0)), linea([[46, 59], [54, 59]]),
    linea(arco(50, 38, 6, 0, 2), true), linea(arco(50, 56.5, 1.8, 0, 2), true)].join("");
  return `<linearGradient id="${id}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-opacity="0.5"/><stop offset="1" stop-opacity="0"/></linearGradient>
    <path class="legno" d="M${sinistra.toFixed(2)} ${sotto.toFixed(2)}H${destra.toFixed(2)}v3.2H${sinistra.toFixed(2)}Z"/><path class="parquet" d="${fascia(0, 100, 0, 64)}"/>
    <path d="${doghe}" fill="#fff" fill-opacity="0.06"/><path d="${fascia(35, 65, 38, 62)}" fill-opacity="0.2"/><path d="${fascia(0, 100, 0, 64)}" fill="url(#${id})"/>
    <path d="${righe}" fill="none" stroke="currentColor" stroke-width="0.8" stroke-linejoin="round"/>`;
}

function campoPosizione(pos, sec) {
  const punto = (p, pieno) => {
    const x = PUNTI_CAMPO[p];
    return x ? `<circle cx="${x[0]}" cy="${x[1]}" r="${pieno ? 5 : 4}" class="${pieno ? "pieno" : "vuoto"}"/>` : "";
  };
  // in prospettiva una pedina appoggiata sul parquet
  const pedina = (p, piena) => {
    if (!PUNTI_CAMPO[p]) return "";
    const [x, y] = inProspettiva(PUNTI_CAMPO[p]), disco = (giu, classe, rx = 6.4) => `<ellipse cx="${x.toFixed(1)}" cy="${(y + giu).toFixed(1)}" rx="${rx}" ry="${(rx * 0.56).toFixed(1)}" class="${classe}"/>`;
    return piena ? disco(2.4, "ombra", 7.6) + disco(0, "pieno") + disco(0, "costa") + disco(-3, "pieno") : disco(0, "vuoto", 5);
  };
  const titolo = `Posizione ${pos}${sec.length ? `, anche ${sec.join(", ")}` : ""}`;
  return `<svg class="campo-mini" viewBox="0 0 100 64" role="img" aria-label="${esc(titolo)}"><title>${esc(titolo)}</title>
    <g class="solo-piatta">${LINEE_CAMPO}${sec.map((p) => punto(p, false)).join("")}${punto(pos, true)}</g>
    <g class="solo-3d" transform="translate(0 -9)">${campoSdraiato("luce-mini")}${sec.map((p) => pedina(p, false)).join("")}${pedina(pos, true)}</g></svg>`;
}

// DEC110: la canotta della scheda, vista da dietro, con i colori del club, il cognome e il numero (LEG245). Chi non ha un
// club ne ha una grigia. Le scritte sono del secondo colore se si legge sul primo, altrimenti bianche o scure.
const CANOTTA_NEUTRA = ["#d8dee8", "#334155"];
const SAGOMA_CANOTTA = "M34 6 49 4Q60 16 71 4L86 6Q84 38 104 52V122Q60 129 16 122V52Q36 38 34 6Z";
const LARGHEZZA_COGNOME = 66;
// DEC158: in rilievo sta su un piedistallo e ha uno spessore, cinque sagome più scure dietro che si spostano quando si gira
const GIRO_CANOTTA = 32;   // gradi, da una parte e dall'altra
function canotta(x) {
  const [tinta, bordo] = x.club ? x.club.colori : CANOTTA_NEUTRA;
  const chiaro = contrasto(tinta, BIANCO) >= contrasto(tinta, INCHIOSTRO) ? BIANCO : INCHIOSTRO;
  const scritta = contrasto(tinta, bordo) >= 3 ? bordo : chiaro, rifinitura = contrasto(tinta, bordo) >= 1.3 ? bordo : chiaro;
  const nome = x.cognome.toUpperCase(), corpo = nome.length > 13 ? 10 : nome.length > 10 ? 11.5 : 13;
  const stretto = nome.length * corpo * 0.72 > LARGHEZZA_COGNOME ? ` textLength="${LARGHEZZA_COGNOME}" lengthAdjust="spacingAndGlyphs"` : "";
  const titolo = `Canotta numero ${x.numero}, ${x.cognome}${x.club ? `, ${x.club.nome}` : ""}`;
  return `<div class="teca"><svg class="canotta" viewBox="10 0 100 130" role="img" aria-label="${esc(titolo)}"><title>${esc(titolo)}</title>
    <g class="solo-3d spessore" fill="${mescola(tinta, "#000000", 0.45)}">${[5, 4, 3, 2, 1].map((i) => `<path style="--strato:${i}" d="${SAGOMA_CANOTTA}"/>`).join("")}</g>
    <clipPath id="sagoma-canotta"><path d="${SAGOMA_CANOTTA}"/></clipPath>
    <g clip-path="url(#sagoma-canotta)"><rect x="10" width="100" height="130" fill="${esc(tinta)}"/>
      <path d="M16 52V130M104 52V130" stroke="${esc(rifinitura)}" stroke-width="9"/>
      <path d="M34 6Q36 38 16 52M86 6Q84 38 104 52M49 4Q60 16 71 4" fill="none" stroke="${esc(rifinitura)}" stroke-width="6"/></g>
    <path d="${SAGOMA_CANOTTA}" fill="none" stroke="rgba(11, 18, 32, 0.35)" stroke-width="1.2"/>
    <text x="60" y="56" font-size="${corpo}"${stretto} fill="${esc(scritta)}">${esc(nome)}</text>
    <text x="60" y="105" font-size="52" fill="${esc(scritta)}">${esc(x.numero)}</text>
    <g class="solo-3d"><linearGradient id="luce-canotta"><stop offset="0" stop-color="#fff" stop-opacity="0.24"/><stop offset="0.3" stop-color="#fff" stop-opacity="0"/><stop offset="0.66" stop-opacity="0"/><stop offset="1" stop-opacity="0.24"/></linearGradient>
      <path d="${SAGOMA_CANOTTA}" fill="url(#luce-canotta)"/></g></svg></div>`;
}
// La canotta si gira un poco seguendo il dito o il mouse, poi torna com'era. Di lato il dito gira, in su e in giù scorre
function giraCanotta(ev) {
  const teca = ev.target.closest && ev.target.closest(".teca");
  if (!teca || (ev.type === "pointerout" && teca.contains(ev.relatedTarget))) return;
  if (ev.type !== "pointermove") return void teca.style.removeProperty("--gira");
  const r = teca.getBoundingClientRect(), dove = (ev.clientX - r.left) / r.width - 0.5;
  teca.style.setProperty("--gira", String(Math.round(Math.max(-1, Math.min(1, dove * 2)) * GIRO_CANOTTA)));
}
for (const tipo of ["pointermove", "pointerup", "pointercancel", "pointerout"]) document.addEventListener(tipo, giraCanotta, { passive: true });

// ------------------------------------------------------------ fogli di dettaglio
// Dove gioca, o perché non ha un club: solo lo svincolato si può firmare
const SENZA_CLUB = { draft: "candidato al draft", riserva: "non ancora nella lega" };
const clubGiocatore = (g) => (g.nome_club ? esc(g.nome_club) : g.ritirato ? "ritirato" : SENZA_CLUB[g.senza_club] || "svincolato");

function barraValore(nome, v, media = null) {
  const entro = (x) => Math.max(0, Math.min(100, x));
  const segno = media == null ? "" : `<i class="segno-media" style="left:${entro(media)}%"></i>`;
  return `<div class="area"><span>${esc(nome)}</span><div class="barra-area ${segno ? "con-media" : ""}"><div style="width:${entro(v)}%"></div>${segno}</div><b>${v}</b></div>`;
}

// L'offerta che stai scrivendo: quanto prende ogni stagione, partendo dalla cifra (DEC141), e la media (LEG236)
function riassuntoOfferta(primo, n, v, minimo, ultima = "", qualificante = 0) {
  if (!(primo > 0)) return "";
  if (primo < minimo - 1e-9) return `<span class="t-rossa">È sotto lo stipendio minimo di quest'anno, ${cr(minimo)}.</span>`;
  if (mediaContratto(primo, n, v) < qualificante - 1e-9) return testoSotto(qualificante);
  if (n < 2) return `Prende ${cr(primo)} per una stagione.`;
  return `Prende <b>${v ? anniContratto(primo, n, v) : `${cr(primo)} ogni stagione`}</b>, in tutto ${cr(totaleContratto(primo, n, v))}.${v ? ` Lui guarda la media: ${cr(mediaContratto(primo, n, v))}.` : ""}${ultima && primo > minimo + 1e-9 ? ` Con l'ultima stagione che ${NOMI_ULTIMA[ultima]}, per lui vale come ${cr(mediaContratto(primo, n, v) * SC().peso_ultima[ultima])} in media.`
    : ultima ? ' <span class="t-rossa">Al minimo l\'ultima stagione è sempre sicura.</span>' : ""}`;
}

function aggiornaOfferta() {
  const p = $("#offerta-riassunto");
  if (p) p.innerHTML = riassuntoOfferta(numeroScritto($("#offerta").value), Number($("#offerta-anni").value), Number($("#offerta-variazione").value), Number(p.dataset.minimo), $("#offerta-ultima").value, Number(p.dataset.qualificante));
}

// Quello che si può fare con un giocatore: in cima alla scheda quello che lo porta (o lo segue) da te, nella parte dei
// valori il piano di allenamento, in quella del contratto rinnovo, scambio e taglio (DEC123)
function azioniGiocatore(g) {
  const a = g.azioni || [];
  const parti = [], piano = [], contratto = [];
  if (a.includes("scegli")) {
    const motivo = g.draft && g.draft.motivo;
    parti.push(motivo ? `<p class="t-rossa piccolo">${esc(motivo)}</p>` : `<button class="bottone" data-azione="scegli-giocatore" data-id="${esc(g.id)}">Sceglilo</button>`);
  }
  if (a.includes("offri") && g.svincolato) {
    const v = g.svincolato;
    // DEC41: la durata la scegli tu, fino al massimo per la sua età
    const anniOfferta = Math.max(v.minimo, v.anni_offerta ?? v.durata);
    const pronta = v.offerta ?? (stato.conti && stato.conti.mercato_fermo ? v.stipendio_minimo : v.pronta);
    parti.push(`${avvisoBloccato("offerte")}<div class="due"><div class="campo"><label for="offerta">Stipendio della prima stagione</label>
        <input id="offerta" inputmode="decimal" autocomplete="off" value="${cr(pronta)}"></div>
      <div class="campo"><label for="offerta-anni">Durata</label><select id="offerta-anni">${Array.from({ length: v.massimo - v.minimo + 1 }, (_, i) => i + v.minimo)
        .map((n) => `<option value="${n}" ${n === anniOfferta ? "selected" : ""}>${stagioni(n)}</option>`).join("")}</select></div></div>
      <div class="due"><div class="campo"><label for="offerta-variazione">Ogni stagione poi</label><select id="offerta-variazione">${variazioniPossibili(v.variazione_massima)
        .map((x) => `<option value="${x}" ${x === (v.variazione_offerta || 0) ? "selected" : ""}>${nomeVariazione(x)}</option>`).join("")}</select></div>
      <div class="campo"><label for="offerta-ultima">L'ultima stagione</label><select id="offerta-ultima">${Object.entries(NOMI_ULTIMA)
        .map(([k, nome]) => `<option value="${k}" ${k === (v.ultima_offerta || "") ? "selected" : ""}>${nome}</option>`).join("")}</select></div></div>
      <p class="piccolo" id="offerta-riassunto" data-minimo="${v.stipendio_minimo}" data-qualificante="${v.qualificante || 0}">${riassuntoOfferta(pronta, anniOfferta, v.variazione_offerta || 0, v.stipendio_minimo, v.ultima_offerta, v.qualificante || 0)}</p>
      ${v.offerta != null && !v.stagione ? `<p class="piccolo">${testoOfferta(v)}</p>` : ""}
      <p class="tenue piccolo">Secondo te chiede circa ${cr(v.richiesta)} a stagione per ${stagioni(v.durata)}${v.interesse != null ? ` (${quantiClub(v.interesse)})` : ""}: guarda la media delle stagioni.
        <b>Stipendio minimo di quest'anno: ${cr(v.stipendio_minimo)}</b>; alla sua età puoi offrire fino a ${v.stipendio_massimo != null ? `${cr(v.stipendio_massimo)} e ` : ""}${stagioni(v.massimo)}. Lo stipendio può cambiare ogni anno al massimo ${v.variazione_massima > 0.06 ? "dell'8%, perché era già tuo" : "del 5%: l'8% vale solo con chi era già tuo"}.
        L'ultima stagione si può lasciare a scelta, l'estate prima: se decide lui si accontenta di meno, se decidi tu ne vuole di più.
        ${v.medio ? `<b>Eccezione per gli svincolati:</b> una volta per estate, anche sopra il tetto, puoi dare fino a ${cr(v.medio)}.` : ""}
        ${v.vincolo === "restricted" ? `<b>È un tuo restricted:</b> anche sopra il tetto puoi dargli fino a ${cr(v.qualificante)}, per tutte le stagioni che vuoi.` : ""}
        ${v.stagione ? "Al minimo firma al massimo per 2 stagioni." : v.minimo > 1 ? `È il restricted di un altro club: devi offrirgli almeno ${stagioni(v.minimo)} e l'85% di quello che chiede, e il suo club può pareggiare. Al minimo firma al massimo per 2.`
    : "Sotto l'85% di quello che chiede firma per una stagione sola (e gli aumenti non contano), al minimo al massimo per 2."}
        ${v.stagione ? `In stagione risponde subito: se l'offerta basta firma, altrimenti dice no e diventa un po' più esigente${v.rifiuti ? ` (ti ha già detto no ${v.rifiuti === 1 ? "una volta" : `${v.rifiuti} volte`})` : ""}. Il contratto comincia da questa stagione.` : ""}</p>
      <div class="bottoni"><button class="bottone" data-azione="offri" data-id="${esc(g.id)}">${v.stagione ? "Offri" : v.offerta != null ? "Cambia l'offerta" : "Fai l'offerta"}</button>
      ${v.offerta != null ? `<button class="bottone secondario" data-azione="ritira-offerta" data-id="${esc(g.id)}">Ritira l'offerta</button>` : ""}</div>`);
  }
  if (a.includes("firma_minimo")) parti.push(`<button class="bottone" data-azione="firma-minimo" data-id="${esc(g.id)}">Firma al minimo (${cr(stato.stipendio_minimo)}) per una stagione</button>`);
  const pg = g.posto_giovane;   // LEG253
  if (a.includes("firma_giovane")) parti.push(`<button class="bottone secondario" data-azione="firma-giovane" data-id="${esc(g.id)}">Dagli un posto per i giovani (${cr(pg.paga)})</button>
    <p class="tenue piccolo">Resta fuori dalla rosa e dal monte, cresce nella squadra di sviluppo e può giocare ${pg.partite ? `al massimo ${pg.partite} partite` : "al massimo metà della regular season"}. Vale fino a fine stagione.</p>`);
  else if (pg && pg.motivo && !(g.svincolato && g.svincolato.tagliato)) parti.push(`<p class="tenue piccolo">Posto per i giovani: ${esc(pg.motivo.charAt(0).toLowerCase() + pg.motivo.slice(1))}.</p>`);
  if (a.includes("promuovi")) parti.push(`<button class="bottone" data-azione="promuovi" data-id="${esc(g.id)}" data-nome="${esc(g.nome)}">Portalo in rosa al minimo (${cr(stato.stipendio_minimo)})</button>`);
  if (a.includes("osserva")) {
    parti.push(`<button class="bottone secondario" data-azione="osserva" data-id="${esc(g.id)}">${g.osservato ? "Togli dagli osservati" : "Osserva"}</button>
      <button class="link piccolo" data-azione="osservati">Osservati: ${stato.incarichi.length} di ${SC().incarichi}</button>`);
  }
  if (a.includes("piano")) {
    const tipi = SC().piani;
    piano.push(`<div class="campo"><label for="piano-tipo">Piano individuale${g.piano ? ` (ora: ${esc(tipi[g.piano].toLowerCase())})` : ""}</label>
      <div class="due"><select id="piano-tipo">${Object.entries(tipi).map(([k, n]) => `<option value="${k}" ${g.piano === k ? "selected" : ""}>${esc(n)}</option>`).join("")}</select>
      <select id="piano-pos" aria-label="Nuova posizione" ${g.piano === SC().piano_posizione ? "" : "hidden"}>${opzioni.posizioni.filter((p) => p !== g.pos).map((p) => `<option>${p}</option>`).join("")}</select></div></div>
      <div class="bottoni"><button class="bottone secondario" data-azione="assegna-piano" data-id="${esc(g.id)}">Dai il piano</button>
      ${a.includes("togli_piano") ? `<button class="bottone secondario" data-azione="togli-piano" data-id="${esc(g.id)}">Togli il piano</button>` : ""}</div>`);
  }
  if (a.includes("rinnova_anticipato") && g.contratto && g.contratto.anticipato) {
    const x = g.contratto.anticipato;
    const k = g.contratto;
    contratto.push(x.stipendio != null ? bottoneAnticipato(g.id, g.nome, { stipendio: k.stipendio, anni: k.anni, perde: k.esordiente && k.opzione }, x)
      : `<p class="tenue piccolo">Rinnovo anticipato: ${esc(x.motivo)}</p>`);
  }
  // DEC65: con la finestra degli scambi aperta, un tuo giocatore si mette sul mercato dalla sua scheda
  if (stato.scambi && g.club === stato.club.numero && (g.contratto || g.da_firmare) && !g.giovane) {
    contratto.push(`<button class="bottone secondario" data-azione="cerca-offerte" data-id="${esc(g.id)}">Cerca offerte</button>`);
  }
  // DEC129: di un giocatore di un altro club si chiede che cosa vorrebbero, o si prepara subito una proposta
  if (stato.scambi && g.club != null && g.club !== stato.club.numero && (g.contratto || g.da_firmare) && !g.giovane) {
    contratto.push(`<button class="bottone secondario" data-azione="che-cosa-volete" data-club="${g.club}" data-id="${esc(g.id)}">Che cosa volete per lui?</button>
      <button class="bottone secondario" data-azione="tratta" data-club="${g.club}" data-id="${esc(g.id)}">Proponi uno scambio</button>`);
  }
  if (a.includes("taglia")) contratto.push(`<button class="bottone secondario pericolo" data-azione="taglia" data-id="${esc(g.id)}" data-nome="${esc(g.nome)}" data-resta="${esc(`${g.giovane ? "Lascia il posto per i giovani e torna svincolato." : testoTaglio(g.taglio)} Non potrai riprenderlo fino alla prossima estate.`)}">${g.giovane ? "Libera il posto" : "Taglia"}</button>`);
  const blocco = (xs) => (xs.length ? `<div class="azioni-scheda">${xs.join("")}</div>` : "");
  return { sopra: blocco(parti), piano: blocco(piano), contratto: blocco(contratto) };
}

// LEG087, DEC41, DEC53: il rinnovo anticipato si sceglie in un foglio (durata a bottoni, stipendio, monte e tetto);
// il bottone porta i dati del rinnovo possibile, letti quando si disegna la pagina
const rinnoviPossibili = new Map();
// il rinnovo aperto nel foglio: {id, nome, oggi, restano, perde, stipendi, ultima, anni, minimo, massimo, pieno, firmate, cifra…};
// cifra è lo stipendio scritto per la prima stagione (LEG298), null finché resta quello che il giocatore chiede; firmate gli
// stipendi delle stagioni che ha già firmato
let rinnovo = null;
const datiAnticipato = (id, nome, oggi, x) => ({ id, nome, oggi: oggi.stipendio, restano: oggi.anni, perde: !!oggi.perde, variazione: 0, ultima: "", cifra: null, basso: stato.stipendio_minimo, ...x });
function bottoneAnticipato(id, nome, oggi, x, classe = "", testo = "Rinnova in anticipo…") {
  rinnoviPossibili.set(id, datiAnticipato(id, nome, oggi, x));
  return `<button class="bottone secondario ${classe}" data-azione="apri-rinnovo" data-id="${esc(id)}">${esc(testo)}</button>`;
}

// L'ultima stagione di un contratto di n stagioni: durante la stagione conta anche quella in corso
const ultimaStagione = (n) => stato.stagione + n - (stato.mercato_stagione ? 1 : 0);

const ULTIMA_IN_BREVE = { "": "Il contratto vale fino in fondo. Se lasci a lui la scelta sull'ultima stagione chiede meno, se la tieni tu di più.",
  giocatore: "Chiede meno, ma l'estate prima può andarsene se sul mercato prenderebbe di più.",
  squadra: "Chiede di più, ma l'estate prima puoi lasciarlo andare senza pagargliela." };
const STAGIONI_AL_MINIMO = 2;   // LEG181: al minimo si firma al massimo per 2 stagioni
// LEG302: una stagione già firmata non scende: se succederebbe, il contratto nuovo comincia quando finisce quello di oggi
const inCoda = (r, primo, anni, v) => r.firmate.slice(0, anni).some((x, j) => stipendioAnno(primo, v, j) < x - 0.005);
// Quello che viene fuori dalle scelte del foglio. DEC141: lo stipendio sale o scende partendo dalla cifra, che non si muove.
// LEG281: quanto chiede dipende da chi decide l'ultima stagione; al minimo o per una stagione sola è sempre sicura. LEG236: per
// una stagione sola lo stipendio non cambia; se cambia, il primo anno sta sopra il minimo e l'ultimo non ci va sotto. nuove:
// le stagioni del contratto nuovo, che con LEG302 possono essere meno di quelle da adesso (anni).
function contiRinnovo() {
  const r = rinnovo, scritta = r.cifra == null ? null : numeroScritto(r.cifra), buona = scritta == null || scritta > 0;
  const massimo = scritta == null || !buona ? r.massimo : scritta > r.basso + 0.004 ? r.pieno : Math.min(r.pieno, STAGIONI_AL_MINIMO);
  const anni = Math.min(r.anni, Math.max(r.minimo, massimo));
  const cifraCon = (u) => (scritta != null && buona ? scritta : r.stipendi[u]);
  const nuoveCon = (p, v) => (inCoda(r, p, anni, v) ? anni - r.firmate.length : anni);
  const p = cifraCon(r.ultima);
  const forme = variazioniPossibili(r.variazione_massima).filter((x) => {
    const n = nuoveCon(p, x);
    return !x || (n > 1 && p > r.basso + 0.004 && p * (1 + x * (n - 1)) > r.basso - 0.001);
  });
  const v = forme.includes(r.variazione) ? r.variazione : 0;
  const ultime = Object.keys(NOMI_ULTIMA).filter((u) => !u || (nuoveCon(cifraCon(u), v) > 1 && cifraCon(u) > r.basso + 0.004));
  const ultima = ultime.includes(r.ultima) ? r.ultima : "";
  const primo = scritta == null ? cifraCon(ultima) : scritta, nuove = nuoveCon(cifraCon(ultima), v);
  return { massimo, anni, nuove, coda: nuove < anni, ultime, ultima, forme, v, primo, media: mediaContratto(primo, nuove, v), chiede: r.stipendi[ultima] };
}

// La prima stagione con cui, salendo o scendendo così, in media prende quello che chiede: può essere oltre il massimo
function primaChiesta(c) {
  const r = rinnovo, da = (n) => Math.max(r.basso, primaStagione(c.chiede, n, c.v)), subito = da(c.anni);
  return inCoda(r, subito, c.anni, c.v) ? da(c.anni - r.firmate.length) : subito;
}

// Se la cifra va bene, e se è quella che vuole lui: chi offre meno rischia un no
function giudizioCifra(c) {
  const r = rinnovo, rosso = (t) => `<span class="t-rossa">${t}</span>`;
  if (!(c.primo > 0)) return rosso("Scrivi quanto gli dai nella prima stagione.");
  if (c.primo < r.basso - 0.004) return rosso(`È sotto lo stipendio minimo, ${cr(r.basso)}.`);
  if (r.stipendio_massimo != null && c.primo > r.stipendio_massimo + 0.004) return rosso(`Alla sua età lo stipendio massimo è ${cr(r.stipendio_massimo)}.`);
  const conta = c.v ? `Lui guarda la media, ${cr(c.media)},` : "È";
  if (r.cifra != null && c.media < c.chiede - 0.005) {
    const meno = `${conta} meno di quello che chiede`, da = primaChiesta(c), limite = r.stipendio_massimo;
    const arriva = !c.v ? "" : limite != null && da > limite + 0.004 ? ` Così non ci arrivi: la prima stagione può essere al massimo di ${cr(limite)}.` : ` Per arrivarci parti da ${cr(da)}.`;
    return r.accordo ? `${meno}.${arriva}` : rosso(`${meno}: può dire di no, e ogni no gli fa chiedere il 5% in più.${arriva}`);
  }
  if (r.fuori_tetto && !c.coda) return rosso("Per il tetto è troppo: puoi provare con meno.");
  return `<span class="t-verde">${conta} ${r.cifra != null && c.media > c.chiede + 0.005 ? "più di quello" : "quello"} che chiede: accetta.</span>`;
}

function restoRinnovo() {
  const r = rinnovo, c = contiRinnovo(), buona = c.primo > 0, primo = buona ? c.primo : 0;
  const durate = Array.from({ length: Math.max(1, c.massimo - r.minimo + 1) }, (_, i) => r.minimo + i);
  const monte = r.trattativa ? r.impegni : stato.monte, tetto = r.trattativa ? r.tetto : stato.tetto;
  const dopo = monte + (r.trattativa ? primo : c.coda ? 0 : primo - r.oggi);
  const sopra = tetto != null && dopo > tetto + 1e-9 && (r.trattativa || !c.coda && primo > r.oggi + 0.005);
  const prima = c.coda ? `Prima finisce il contratto di oggi (${r.firmate.map(cr).join(" · ")}), poi prende` : "Prende";
  const prende = !buona ? "" : c.nuove < 2 ? `${prima} <b>${cr(primo)}</b> per una stagione.`
    : `${prima} <b>${c.v ? anniContratto(primo, c.nuove, c.v) : `${cr(primo)} ogni stagione`}</b>, in tutto ${cr(totaleContratto(primo, c.nuove, c.v))}.`;
  const chiede = c.ultima ? ` Con l'ultima stagione che ${NOMI_ULTIMA[c.ultima]} chiede ${cr(c.chiede)}.` : "";
  return `<div class="carta"><p class="piccolo">${prende}${chiede} ${giudizioCifra(c)}</p>
      ${durate.length > 1 ? `<div class="campo"><label>Quante stagioni?</label><div class="chips">${durate.map((n) =>
        `<button class="chip ${n === c.anni ? "attiva" : ""}" data-azione="anni-rinnovo" data-anni="${n}">${stagioni(n)}</button>`).join("")}</div></div>` : ""}
      ${c.forme.length > 1 ? `<div class="campo"><label>Ogni stagione lo stipendio…</label><div class="chips">${c.forme.map((x) =>
        `<button class="chip ${x === c.v ? "attiva" : ""}" data-azione="variazione-rinnovo" data-variazione="${x}">${nomeVariazione(x)}</button>`).join("")}</div></div>` : ""}
      ${c.ultime.length > 1 ? `<div class="campo"><label>L'ultima stagione…</label><div class="chips">${c.ultime.map((u) =>
        `<button class="chip ${u === c.ultima ? "attiva" : ""}" data-azione="ultima-rinnovo" data-ultima="${u}">${NOMI_ULTIMA[u]}</button>`).join("")}</div>
        <p class="tenue piccolo">${ULTIMA_IN_BREVE[c.ultima]}</p></div>` : ""}
      <div class="effetti">
        <span>Scade</span><b>stagione ${ultimaStagione(r.restano)} → ${ultimaStagione(c.anni)}</b><small class="tenue">${stagioni(c.anni)} ${r.trattativa ? "nuove" : "da ora"}</small>
        <span>Monte</span><b>${cr(monte)} → <span class="${sopra ? "t-rossa" : ""}">${cr(dopo)}</span></b><small class="tenue">tetto ${tettoT(tetto)}</small>
      </div>
      ${r.perde ? '<p class="t-rossa piccolo">È un esordiente: con il rinnovo perde l\'opzione.</p>' : ""}</div>
    <div class="bottoni"><button class="bottone" data-azione="offri-rinnovo">Offri ${cr(primo)} per ${!c.coda ? stagioni(c.anni) : c.nuove > 1 ? `altre ${stagioni(c.nuove)}` : "un'altra stagione"}</button>
      <button class="bottone secondario" data-azione="indietro">Annulla</button></div>`;
}

function htmlRinnovo() {
  const r = rinnovo;
  return `<div class="carta">${r.risposta ? `<p class="t-rossa"><b>${esc(r.risposta)}.</b></p>` : ""}
      <p><b>${esc(r.nome)}</b>: ${r.trattativa ? `ha finito un contratto da ${cr(r.oggi)} a stagione` : `oggi ${cr(r.oggi)} a stagione, ancora ${stagioni(r.restano)}`}. ${r.trattativa ? "Il nuovo contratto comincia dalla prossima stagione." : ""}</p>
      <p>Chiede <b>${cr(r.stipendi[""])} a stagione</b>, per ogni durata.${testoInPiu(r)}${r.fuori_tetto ? ' <span class="t-rossa">Non entra nelle regole del tetto: con meno potrebbe.</span>' : ""}</p>
      ${r.accordo ? '<p class="piccolo">Vi siete già accordati: puoi cambiare durata e forma o dargli di più, ma per meno non cambia idea.</p>' : testoNo(r.rifiuti) && !r.risposta ? `<p class="piccolo">${testoNo(r.rifiuti).trim()}</p>` : ""}
      <div class="campo"><label for="cifra-rinnovo">Stipendio della prima stagione</label><div class="cifra-libera"><input id="cifra-rinnovo" inputmode="decimal" autocomplete="off" value="${cr(contiRinnovo().primo)}">
        <button class="bottone secondario piccolo" data-azione="cifra-chiesta">Quello che chiede</button></div></div>
      <p class="tenue piccolo">Puoi scrivere la cifra che vuoi, da ${cr(r.basso)}${r.stipendio_massimo != null ? ` fino a ${cr(r.stipendio_massimo)}` : " in su"}. Chi sta bene da voi a volte si accontenta di un po' meno.${r.trattativa ? "" : " Se è meno di oggi, le stagioni già firmate non cambiano e il contratto nuovo comincia dopo; altrimenti vale da subito."}</p></div>
    <div id="rinnovo-resto">${restoRinnovo()}</div>`;
}

// Mentre si scrive cambia tutto meno il campo; finché vale «quello che chiede», il campo segue chi decide l'ultima stagione
function cambiaRinnovo(x) {
  Object.assign(rinnovo, x);
  $("#rinnovo-resto").innerHTML = restoRinnovo();
  if (rinnovo.cifra == null) $("#cifra-rinnovo").value = cr(contiRinnovo().primo);
}

// DEC141: scelto quanto sale o scende, la cifra del campo resta quella e le altre stagioni partono da lì
const scegliVariazione = (v) => cambiaRinnovo({ variazione: v, cifra: rinnovo.cifra ?? cr(contiRinnovo().primo) });
function cifraChiesta() {
  const c = contiRinnovo(), cifra = c.v ? cr(Math.min(primaChiesta(c), rinnovo.stipendio_massimo ?? Infinity)) : null;
  if (cifra != null) $("#cifra-rinnovo").value = cifra;
  cambiaRinnovo({ cifra });
}

const titoloRinnovo = () => `<h2>${rinnovo.trattativa ? "Trattativa" : "Rinnovo anticipato"}</h2>`;
// LEG298: il giocatore risponde subito. Se dice di no il foglio si riapre, con quello che chiede adesso
async function offriRinnovo() {
  const r = rinnovo, c = contiRinnovo();
  if (!(c.primo > 0)) return avviso("Scrivi quanto gli dai nella prima stagione");
  const s = await azione(r.trattativa ? "rinnova" : "rinnova_anticipato", { id: r.id, ...(r.trattativa ? { tipo: "tratta" } : {}), anni: c.anni, variazione: c.v, ultima: c.ultima, stipendio: r.cifra == null ? null : c.primo });
  const x = s && s.risposta_rinnovo;
  if (!x) return;
  if (x.accetta) return avviso(`${x.testo}${r.trattativa ? ". Vale quando confermi i rinnovi" : ""}`, true);
  const dopo = r.trattativa ? s.in_scadenza.find((g) => g.id === r.id && siTratta(g)) : (s.anticipati || []).find((g) => g.id === r.id);
  if (!dopo) return avviso(x.testo);   // ora vuole provare il mercato
  rinnovo = { ...(r.trattativa ? datiTrattativa(dopo) : datiAnticipato(dopo.id, dopo.nome, dopo, dopo.nuovo)), anni: c.anni, variazione: c.v, ultima: c.ultima, cifra: cr(c.primo), risposta: x.testo };
  apriFoglio(titoloRinnovo() + htmlRinnovo());
}

function apriRinnovo(el) {
  const r = rinnoviPossibili.get(el.dataset.id);
  if (!r) return;
  rinnovo = { ...r };
  apriFoglio(titoloRinnovo() + htmlRinnovo());
}

// DEC53: nell'Ufficio, quando si può rinnovare in anticipo, chi si può rinnovare (prima chi ha meno stagioni)
// Durante la stagione chi è in scadenza ha una carta sua (LEG205); gli altri si rinnovano a metà stagione e d'estate
function cartaAnticipati() {
  const xs = stato.anticipati || [];
  if (!stato.mercato_stagione) return cartaRinnovabili(xs, false);
  return cartaRinnovabili(xs.filter((x) => x.anni === 1), true) + cartaRinnovabili(xs.filter((x) => x.anni > 1), false);
}

function cartaRinnovabili(xs, inStagione) {
  if (!xs.length) return "";
  const righe = xs.slice(0, 3).map((x) => `<div class="voce">${posB(x.pos)}<div class="corpo"><div class="nome">${esc(x.nome)}</div>
      <div class="dett">${inStagione ? "in scadenza, oggi" : `ancora ${stagioni(x.anni)} a`} ${cr(x.stipendio)} · per rinnovare chiede ${cr(x.nuovo.stipendio)}</div></div>
      ${bottoneAnticipato(x.id, x.nome, x, x.nuovo, "piccolo", "Rinnova…")}</div>`).join("");
  return `<div class="carta"><h3>${inStagione ? "Contratti in scadenza" : "Rinnovi anticipati"}</h3>
      <p class="tenue piccolo">${inStagione ? "Il loro contratto finisce quest'estate. Puoi rinnovarli già ora, o parlarne a fine stagione prima che il mercato apra."
    : `Ora puoi rinnovare in anticipo ${xs.length === 1 ? "un giocatore" : `${xs.length} giocatori`}. Prima chi ha meno stagioni di contratto.`}</p>
      <div class="lista">${righe}</div>
      <div class="bottoni"><button class="bottone secondario piccolo" data-azione="vai-contratti">${xs.length > 3 ? `Tutti e ${xs.length} in Contratti` : "Vai ai contratti"}</button></div></div>`;
}

const etichetteContratto = (k) => [k.esordiente && "esordiente", k.opzione && "con opzione", k.qualificante && "offerta qualificante",
  k.ultima && k.anni > 1 && `ultima stagione: decide ${k.ultima === "giocatore" ? "lui" : "il club"}`, k.restricted && "poi può essere restricted",
  k.minimo && "al minimo", k.bird && "firmato con i diritti Bird", k.diritti_bird && "diritti Bird"].filter(Boolean)
  .map((t) => `<span class="etichetta">${t}</span>`).join("");

function cartaContratto(g) {
  const k = g.contratto, v = g.svincolato;
  if (k && g.giovane) {
    return `<div class="carta"><h3>Contratto</h3><p class="piccolo">Occupa un posto per i giovani: ${crediti1(k.stipendio)} per questa stagione, pagati dalla cassa e fuori dal monte ingaggi. In estate torna svincolato.</p></div>`;
  }
  if (k) {
    const et = etichetteContratto(k);
    return `<div class="carta"><h3>Contratto</h3><p class="piccolo">${crediti1(k.stipendio)} ${k.variazione || k.in_coda ? "in questa stagione di contratto" : "a stagione"} · firmato per ${stagioni(k.durata)}, ancora ${stagioni(k.anni)}</p>${k.in_coda ? `
      <p class="piccolo">Stagione per stagione: ${k.prossimi.map(cr).join(" · ")}. Ha già rinnovato: il contratto nuovo comincia tra ${stagioni(k.in_coda)}.</p>` : k.variazione && k.anni > 1 ? `
      <p class="piccolo">${testoVariazione(k.variazione)}: ${k.prossimi.map(cr).join(" · ")}.</p>` : ""}${g.somma ? `
      <p class="tenue piccolo">Arrivato da poco con uno scambio: si può scambiare, ma il suo stipendio si somma a quello di altri giocatori solo ${esc(g.somma)}.</p>` : ""}
      ${et ? `<div class="etichette">${et}</div>` : ""}</div>`;
  }
  if (v) {
    return `<div class="carta"><h3>Svincolato</h3><p class="piccolo">Secondo te chiede circa ${crediti1(v.richiesta)} a stagione per ${stagioni(v.durata)}.
      ${v.offerta != null ? ` La tua offerta: <b>${cr(v.offerta)}</b>${v.anni_offerta ? ` per ${stagioni(v.anni_offerta)}` : ""}${v.anni_offerta > 1 && v.variazione_offerta ? `, poi ${testoVariazione(v.variazione_offerta)}` : ""}.` : ""}
      Lo stipendio minimo di quest'anno è ${cr(v.stipendio_minimo)}.</p>
      ${stato.fase === "svincolati" ? `<p class="piccolo">${g.restricted ? `<b>Restricted</b>: ha l'offerta qualificante di ${g.restricted.tuo ? "te" : esc(g.restricted.club)}, ${cr(g.restricted.offerta)} per una stagione. Se sceglie un altro club, ${
    g.restricted.tuo ? "puoi pareggiare e tenerlo" : "il suo può pareggiare e tenerlo"}.${g.restricted.tuo && TESTI_VINCOLO[v.vincolo] ? ` ${TESTI_VINCOLO[v.vincolo]}` : ""}` : "<b>Unrestricted</b>: sceglie lui dove andare, e nessuno può pareggiare."}</p>` : ""}
      ${v.tagliato ? '<p class="t-rossa piccolo">L\'hai tagliato: puoi riprenderlo dalla prossima estate.</p>' : ""}
      ${v.scontento ? `<p class="t-rossa piccolo">${v.scontento === "rifiuta" ? "Se n'è andato troppo scontento: da voi non torna." : "Se n'è andato scontento: per tornare da voi vuole più di quanto vorrebbe da un altro club."}</p>` : ""}
      ${v.bird || v.ex ? `<div class="etichette">${v.bird ? '<span class="etichetta">diritti Bird con te</span>' : ""}${v.ex ? '<span class="etichetta gialla">tuo ex</span>' : ""}</div>` : ""}</div>`;
  }
  if (g.da_firmare) {   // LEG296
    return `<div class="carta"><h3>Appena scelto</h3><p class="piccolo">${maiuscola(daFirmare(g))}: il contratto da esordiente arriva a draft finito, con il club che ha i suoi diritti.${stato.scambi ? " Fino ad allora si può scambiare." : ""}</p></div>`;
  }
  // LEG295: tra i rinnovi e il mercato
  if (g.restricted && g.restricted.attesa) {
    return `<div class="carta"><h3>Un tuo restricted</h3><p class="piccolo">Ha la tua offerta qualificante, ${cr(g.restricted.offerta)} per una stagione. Quando apre il mercato degli svincolati, dopo gli scambi,
      puoi offrirgli un contratto più lungo; se sceglie un altro club puoi pareggiare e tenerlo. ${TESTI_VINCOLO[g.restricted.attesa]}</p></div>`;
  }
  return "";
}

// DEC45: umore di un giocatore della tua rosa, con le cause e gli effetti
const NOMI_CAUSE = { minuti: "Minuti", risultati: "Risultati", contratto: "Contratto", tecnico: "Intesa con il tecnico",
  spogliatoio: "Spogliatoio", promesse: "Promesse", media: "Pressione dei media", gerarchie: "Gerarchie in attacco" };
const TESTI_CAUSE = { minuti: "gioca meno di quanto si aspetta", risultati: "la squadra perde troppo", contratto: "si sente pagato poco",
  tecnico: "non si trova con il tecnico", spogliatoio: "non sta bene nello spogliatoio", promesse: "non si fida più delle tue promesse",
  media: "soffre la pressione dei media", gerarchie: "vuole più responsabilità in attacco" };
function cartaUmore(g) {
  const u = g.umore_dettaglio;
  if (!u) return "";
  const cause = u.cause.length ? `<table class="tabella cause-umore"><tbody>${u.cause.map(([k, v]) =>
    `<tr><td class="sx">${esc(NOMI_CAUSE[k] || k)}</td><td class="${v < 0 ? "t-rossa" : v > 0 ? "t-verde" : "tenue"}"><b>${v > 0 ? "+" : ""}${num(v)}</b></td></tr>`).join("")}</tbody></table>`
    : '<p class="tenue piccolo">Le cause si vedono dopo la prima giornata giocata con te.</p>';
  const effetti = [u.cessione && "<b>Ha chiesto la cessione.</b>", u.effetto < 0 && `In campo rende meno (${num(u.effetto, 2)} punti).`,
    u.rifiuta ? "Non rinnova con te." : u.rincaro > 0 && `Per rinnovare chiede il ${u.rincaro}% in più.`].filter(Boolean).join(" ");
  return `<div class="carta"><h3>Umore</h3>${barraValore(u.livello[0].toUpperCase() + u.livello.slice(1), u.valore)}
    ${effetti ? `<p class="piccolo t-rossa">${effetti}</p>` : ""}${cause}
    <p class="tenue piccolo">L'umore va verso 60 più queste cause, un po' ogni giornata. Sotto 40 rende meno e per rinnovare chiede di più; sotto 32 per 4 giornate chiede la cessione;
      sotto 25 non rinnova. Chi cambia club riparte da 60.</p></div>`;
}

// DEC82, DEC83: carattere (di tutti), rapporti e promesse (dei tuoi)
const STATI_PROMESSA = { aperta: ["in corso", ""], mantenuta: ["mantenuta", "verde"], mancata: ["mancata", "rossa"], annullata: ["annullata", ""] };
const rigaPromessa = (p, conNome) => `<div class="voce"><div class="corpo">${conNome ? `<div class="nome">${esc(p.nome)}</div>` : ""}<div class="dett">${esc(p.testo)}${p.tipo === "minuti" && p.gare ? ` · finora ${num(p.media)} in ${p.gare} ${p.gare === 1 ? "gara" : "gare"}` : ""}</div></div>
  <span class="etichetta ${STATI_PROMESSA[p.stato][1]}">${STATI_PROMESSA[p.stato][0]}</span></div>`;
function cartaPersonalita(g) {
  const p = g.personalita;
  if (!p) return "";
  const nomi = (xs) => xs.map((x) => `<button class="link" data-giocatore="${esc(x.id)}">${nomeG(x)}</button>`).join(", ");
  const promesse = (p.promesse || []).map((x) => rigaPromessa(x, false)).join("");
  const nuove = (p.promettere || []).map(([k, nome, minuti]) =>
    `<button class="bottone secondario piccolo" data-azione="prometti" data-id="${esc(g.id)}" data-nome="${esc(g.nome)}" data-tipo="${k}">${esc(nome)}${minuti ? ` (${minuti} a partita)` : ""}</button>`).join("");
  return `<div class="carta"><h3>Personalità</h3><p class="piccolo"><b>${esc(p.carattere)}</b>: ${esc(p.testo)}.</p>
    ${p.leader ? '<div class="etichette"><span class="etichetta verde">leader dello spogliatoio</span></div>' : ""}
    ${p.amici && p.amici.length ? `<p class="piccolo">Amico di ${nomi(p.amici)}.</p>` : ""}${p.attriti && p.attriti.length ? `<p class="piccolo t-rossa">Non va d'accordo con ${nomi(p.attriti)}.</p>` : ""}
    ${promesse ? `<div class="lista">${promesse}</div>` : ""}
    ${nuove ? `<p class="tenue piccolo sotto">Puoi promettergli:</p><div class="bottoni">${nuove}</div>` : ""}
    <p class="tenue piccolo">Il carattere è inventato e cambia da una carriera all'altra: non parla della persona vera.</p></div>`;
}

const EFFETTI_PROMESSA = "Finché è in corso il suo umore migliora. Se la mantieni sale ancora; se la manchi crolla, ne risentono i compagni e per tutta la stagione non ti crede più.";
async function prometti(el) {
  const { id, nome, tipo } = el.dataset;
  if (!(await conferma({ titolo: `Promettere a ${nome}: ${el.textContent.trim().toLowerCase()}?`, testo: EFFETTI_PROMESSA, si: "Prometti" }))) return;
  if (await azione("prometti", { id, tipo }, null)) avviso("Promessa fatta", true);
}

async function conferenza(el) {
  const s = await azione("conferenza", { tono: el.dataset.tono }, null);
  if (s && s.conferenza) avviso(`Pressione dei media ${s.conferenza[0]} → ${s.conferenza[1]}`, true);
}

function cartaSpogliatoio() {
  const s = stato.spogliatoio;
  if (!s) return "";
  const persona = (x) => `<button class="link" data-giocatore="${esc(x.id)}">${nomeG(x)}</button>`;
  const coppie = (xs) => xs.map(([a, b]) => `${persona(a)} e ${persona(b)}`).join(" · ");
  const l = s.leader;
  const toni = SC().conferenze || {};
  const stampa = s.conferenza === 0 ? `<div class="campo"><label>Parla ai giornalisti</label><div class="bottoni">${Object.entries(toni).map(([k, [nome]]) =>
    `<button class="bottone secondario piccolo" data-azione="conferenza" data-tono="${k}">${esc(nome)}</button>`).join("")}</div>
      <p class="tenue piccolo">${Object.values(toni).map(([nome, testo]) => `<b>${esc(nome)}</b>: ${esc(testo)}`).join(". ")}.</p></div>`
    : s.conferenza ? `<p class="tenue piccolo sotto">Potrai parlare di nuovo ai giornalisti tra ${s.conferenza} ${s.conferenza === 1 ? "giornata" : "giornate"}.</p>` : "";
  return `<div class="carta"><h3>Spogliatoio e media</h3>
    <p class="piccolo">${l ? `Leader: ${persona(l)}, umore ${l.umore}${l.effetto > 0 ? ": tira su i compagni" : l.effetto < 0 ? ": è scontento e pesa su tutti" : ""}.` : "Nessun leader: serve qualcuno con carisma, esperienza e valore."}</p>
    ${s.amici.length ? `<p class="piccolo">Amici: ${coppie(s.amici)}.</p>` : ""}${s.attriti.length ? `<p class="piccolo t-rossa">Non vanno d'accordo: ${coppie(s.attriti)}.</p>` : ""}
    ${barraValore(`Pressione dei media (${s.livello})`, s.pressione)}${stampa}
    ${s.promesse.length ? `<p class="tenue piccolo sotto">Le tue promesse (al massimo ${s.massimo_promesse} in corso)</p><div class="lista">${s.promesse.map((x) => rigaPromessa(x, true)).join("")}</div>` : ""}
    <p class="tenue piccolo">La pressione sale se sei sotto l'obiettivo, se perdi più partite di fila, se qualcuno chiede la cessione o se manchi una promessa. Sopra 50 pesa sull'umore. Le promesse si fanno dalla scheda di un giocatore scontento.</p></div>`;
}

// DEC138, LEG235: all'inizio dei rinnovi una finestra dice di quanto sale il tetto della prossima stagione
const saleTetto = (p) => `sale di ${crediti1(p.tetto - p.tetto_prima)} (+${cr(p.sale)}%)`;
function htmlTetto() {
  const p = stato.prossima_stagione, spazio = p.tetto - p.firmati - p.scelti;
  const riga = (nome, prima, dopo) => (prima == null || dopo == null ? "" : `<span>${nome}</span><b>${cr(prima)} → ${cr(dopo)}</b><small class="t-verde">+${cr(dopo - prima)}</small>`);
  return `<h2>Il salary cap sale</h2><div class="carta in-evidenza">
      <p>Nella prossima stagione il tetto ingaggi <b>${saleTetto(p)}</b>${p.votato ? `: +${cr(p.votato)}% l'ha deciso la lega in riunione` : ""}.</p>
      <div class="effetti">${riga("Tetto", p.tetto_prima, p.tetto)}${riga("Tassa di lusso", p.tassa_prima, p.tassa)}${riga("Minimo", p.minimo_prima, p.stipendio_minimo)}</div>
      <p class="piccolo">Con gli stipendi già firmati, ${cr(p.firmati + p.scelti)}, ${spazio >= 0 ? `sotto il tetto nuovo ti restano <b>${crediti1(spazio)}</b>` : `sei sopra il tetto nuovo di <b>${crediti1(-spazio)}</b>`}.</p>
      <p class="tenue piccolo">Con il tetto salgono anche gli stipendi che i giocatori chiedono. I contratti già firmati restano com'erano, mai sotto il minimo nuovo.</p></div>
    <div class="bottoni"><button class="bottone" data-chiudi>Vai ai rinnovi</button></div>`;
}

// DEC84, DEC85: il presidente e il tecnico chiedono, l'utente sta in mezzo
const TESTI_RISPOSTE = {
  accetta: ["Accetta", "ci pensi tu"], senti: ["Senti il tecnico", "se è d'accordo ci pensa lui"],
  leggera: ["Chiedi meno", "se cede, la richiesta è più facile ma vale la metà"],
  crediti: ["Chiedi crediti", "se cede, arrivano solo se ci riesci; una volta a stagione"],
  rifiuta: ["Rifiuta", "la fiducia scende subito"],
  convinci: ["Prova a convincerlo", "conta il vostro rapporto; un tentativo solo"],
  insisti: ["Imponiglielo", "lo farà, ma il rapporto scende molto"],
  difendi: ["Difendi il tecnico", "dici di no al presidente e il rapporto sale"],
  porta: ["Portala al presidente", "se è d'accordo, la fiducia non rischia"],
};
const TESTI_TECNICO = {
  accetta: ["Digli di sì", "senza il presidente dalla tua parte puoi perdere fiducia"], rifiuta: ["Digli di no", "il rapporto scende"],
};
const testoSegno = (x) => `${x > 0 ? "+" : x < 0 ? "−" : ""}${num(Math.abs(x))}`;
const testiRisposta = (r, k) => (r.da === "tecnico" && TESTI_TECNICO[k]) || TESTI_RISPOSTE[k];

// Che cosa chiede, quanto vale la fiducia e a che punto è: nella carta dell'Ufficio e nella finestra
function testoRichiesta(r) {
  const e = r.effetti;
  const note = [r.parere === false ? (r.da === "presidente" ? "Il tecnico non è d'accordo." : "Il presidente ha detto di no.") : "",
    r.trattata && !r.concessa ? "Il presidente non vuole trattare." : "", r.crediti ? `Se ci riesci ricevi ${crediti1(r.crediti)}.` : "",
    r.accordo ? "Se ne occupa il tecnico." : "", r.punto ? `A che punto sei: ${r.punto}.` : "",
    r.risposte.length ? `Rispondi entro la giornata ${r.rispondi_entro}: dopo vale come un no.` : ""].filter(Boolean).join(" ");
  return `<div class="nome">${esc(r.nome)}</div><p class="piccolo">${esc(r.testo)}.</p>
      ${e ? `<p class="tenue piccolo">Fiducia: ${testoSegno(e[0])} se ci riesci, ${testoSegno(e[1])} se no${r.risposte.length ? `, ${testoSegno(e[2])} se rifiuti` : ""}.</p>` : ""}
      ${note ? `<p class="tenue piccolo">${esc(note)}</p>` : ""}`;
}

function cartaPresidenza() {
  const p = stato.presidenza;
  if (!p) return "";
  const r = p.oggi;
  const chi = (x) => (x.da === "presidente" ? "Presidente" : "Tecnico");
  let oggi = '<p class="tenue piccolo sotto">Per ora nessuno ti chiede niente.</p>';
  if (r) {
    oggi = `<div class="proposta"><div class="etichette"><span class="etichetta">${chi(r)}</span><span class="etichetta">${r.stato === "nuova" ? "da decidere" : "in corso"}</span></div>
      ${testoRichiesta(r)}
      ${r.risposte.length ? `<div class="bottoni">${r.risposte.map((k) => `<button class="bottone piccolo ${k === "accetta" ? "" : "secondario"}" data-azione="rispondi-richiesta" data-risposta="${k}">${esc(testiRisposta(r, k)[0])}</button>`).join("")}</div>
        <p class="tenue piccolo">${r.risposte.map((k) => `<b>${esc(testiRisposta(r, k)[0])}</b>: ${esc(testiRisposta(r, k)[1])}`).join(". ")}.</p>` : ""}</div>`;
  }
  const ESITI = { riuscita: ["riuscita", "verde"], fallita: ["fallita", "rossa"], rifiutata: ["rifiutata", "rossa"], caduta: ["non vale più", ""] };
  const chiuse = p.chiuse.length ? `<p class="tenue piccolo sotto">Già chiuse in questa stagione</p><div class="lista">${p.chiuse.map((x) => `<div class="voce"><div class="corpo">
      <div class="nome">${esc(x.nome)}</div><div class="dett">${chi(x)}${x.fiducia ? ` · fiducia ${testoSegno(x.fiducia)}` : ""}</div>
      <div class="etichette"><span class="etichetta ${ESITI[x.stato][1]}">${ESITI[x.stato][0]}</span></div></div></div>`).join("")}</div>` : "";
  return `<div class="carta ${r && r.risposte.length ? "in-evidenza" : ""}"><h3>Presidente e tecnico</h3>
    <p class="piccolo"><b>${esc(p.nome)}</b>, presidente. ${esc(p.carattere)}: ${esc(p.descrizione)}.</p>
    ${p.rapporto != null ? barraValore(`Rapporto con il tecnico (${p.livello})`, p.rapporto) : ""}
    ${oggi}${chiuse}
    <p class="tenue piccolo">Se il rapporto con il tecnico è buono ascolta di più i tuoi mandati; sotto ${p.soglia_rinnovo} non rinnova il contratto.</p></div>`;
}

// DEC139: quando la simulazione si ferma per una richiesta si apre una finestra: si decide lì o si va all'Ufficio
let ripresa = null;   // la simulazione che si è fermata: {args, giornate che mancavano, calendario}
function htmlRichiesta(esito = "") {
  const p = stato.presidenza, r = p.oggi, dal = r.da === "presidente";
  const chi = dal ? p.nome : stato.tecnico ? stato.tecnico.nome : "";
  return `<h2>${dal ? "Il presidente" : "Il tecnico"} ti chiede</h2>${esito ? `<div class="carta"><p>${esc(esito)}</p></div>` : ""}
    <div class="carta in-evidenza richiesta">${chi ? `<p class="tenue piccolo">${esc(chi)}, ${dal ? "presidente" : "tecnico"}</p>` : ""}${testoRichiesta(r)}</div>
    <div class="carta"><h3>Che cosa rispondi?</h3><div class="risposte">${r.risposte.map((k) => `<button class="risposta" data-azione="rispondi-richiesta" data-risposta="${k}"><b>${esc(testiRisposta(r, k)[0])}</b><small>${esc(maiuscola(testiRisposta(r, k)[1]))}</small></button>`).join("")}</div></div>
    <div class="bottoni"><button class="bottone secondario" data-azione="richiesta-ufficio">Decido dopo, nell'Ufficio</button></div>`;
}

async function rispondiRichiesta(el) {
  const daFinestra = !!el.closest("#foglio");
  const s = await azione("rispondi", { risposta: el.dataset.risposta }, null);
  const r = s && s.risposta_richiesta;
  if (!r) {
    if (daFinestra && !richiestaNuova()) chiudiFoglio();   // non c'è più niente da decidere
    return;
  }
  const cambi = [["fiducia", r.fiducia], ["rapporto", r.rapporto]].filter(([, [a, b]]) => a !== b).map(([k, [a, b]]) => `${k} ${a} → ${b}`);
  const testo = [r.testo, ...cambi].join(" · ");
  if (!daFinestra) return avviso(testo, true);
  if (richiestaNuova()) return apriFoglio(htmlRichiesta(testo));   // c'è ancora da decidere: il tecnico non è d'accordo
  if (!ripresa) return avviso(testo, true);
  apriFoglio(`<h2>Risposta data</h2><div class="carta in-evidenza"><p>${esc(testo)}</p></div>
    <div class="bottoni"><button class="bottone" data-azione="riprendi">Riprendi a simulare (${ripresa.giornate === 1 ? "manca una giornata" : `mancano ${giornate1(ripresa.giornate)}`})</button>
      <button class="bottone secondario" data-chiudi>Mi fermo qui</button></div>`);
}

// Dopo una simulazione: se si è fermata per una richiesta, la finestra
function dopoSimulazione(s, args, calendario = false) {
  ripresa = s && s.fermata ? { args, giornate: s.fermata, calendario } : null;
  if (!s || s.fermata == null || !richiestaNuova()) return false;
  finestra(() => richiestaNuova() && htmlRichiesta());
  return true;
}

function riprendi() {
  const x = ripresa;
  ripresa = null;   // un doppio tocco non fa partire due simulazioni
  chiudiFoglio();
  if (!x) return null;
  if (!x.calendario || !calDati) return simula(x.args);
  calScelta = x.args.data;
  return simulaCalendario();
}

// Una richiesta da decidere che la carta mette in cima
const richiestaNuova = () => Boolean(stato.presidenza && stato.presidenza.oggi && stato.presidenza.oggi.risposte.length);

// DEC45: l'umore della squadra nell'Ufficio
function cartaUmoreSquadra() {
  const u = stato.umore;
  if (!u) return "";
  const voci = u.scontenti.map((x) => `<button class="voce" data-giocatore="${esc(x.id)}"><div class="corpo"><div class="nome">${nomeG(x)}</div>
      <div class="dett">${x.causa ? esc(TESTI_CAUSE[x.causa]) : ""}</div>${x.cessione ? '<div class="etichette"><span class="etichetta rossa">chiede la cessione</span></div>' : ""}</div>
      <div class="valore">${x.umore}<small>umore</small></div></button>`).join("");
  return `<div class="carta"><h3>Umore della squadra</h3><div class="cifre">${cifra("media", u.media)}${cifra("scontenti", u.scontenti.length)}</div>
    ${voci ? `<div class="lista">${voci}</div>` : '<p class="tenue piccolo">Nessuno è scontento.</p>'}
    <p class="tenue piccolo">Pesano i minuti, i risultati, il contratto, l'intesa con il tecnico, lo spogliatoio, le promesse e i media, ognuno secondo il carattere. Chi è scontento rende meno e rinnova più caro.</p></div>`;
}

function cartaIntesa(g) {
  const i = g.intesa;
  if (!i || (!i.tecnico && !i.compagni)) return "";
  const t = i.tecnico, c = i.compagni;
  const voce = (x) => `<button class="link" data-giocatore="${esc(x.id)}">${nomeG(x)}</button> ${x.intesa}`;
  return `<div class="carta"><h3>Intesa</h3>
    ${t ? `<p class="piccolo">${pallino(t.adesione)} Con il tecnico ${esc(t.nome)}: <b>${giudizioIntesa(t.adesione)}</b>, ${segno(t.adesione)} punti in ogni partita.
      Familiarità con il suo sistema: ${t.familiarita}/100.</p>` : ""}
    ${c ? `<p class="piccolo">Con i compagni: <b>${c.media}/100</b> in media, ${giudizioCompagni(c.media)}.</p>
      <p class="piccolo">${c.peggiori.length ? `Meglio con ${c.migliori.map(voce).join(", ")}; meno con ${c.peggiori.map(voce).join(", ")}.` : `Con ${c.migliori.map(voce).join(", ")}.`}</p>` : ""}
    <p class="tenue piccolo">L'intesa con il tecnico dipende da quanto le tendenze del giocatore sono vicine a quello che il tecnico chiede, e migliora con la familiarità;
      quella con i compagni cresce stando e giocando insieme.</p></div>`;
}

const NOMI_COMPETIZIONI = { regular: "Regular season", final_eight: "Final Eight", play_in: "Play-in", playoff: "Playoff" };
const nomeCompetizione = (k) => (k === "final_eight" ? COPPA() : NOMI_COMPETIZIONI[k] || k);

// DEC72: righe di statistiche (della stagione o della carriera): [etichetta, riga]. Una riga sola per ogni voce, che
// scorre di lato dentro la carta con l'etichetta ferma a sinistra; le colonne in quattro gruppi: [sigla, nome, valore]
const coppiaTiri = (x) => `${num(x[0])}/${num(x[1])}`;
const GRUPPI_STATISTICHE = [
  ["A partita", [["PG", "partite giocate", (r) => r.partite], ["TIT", "partite da titolare", (r) => r.partenze], ["MIN", "minuti", (r) => num(r.minuti)],
    ["PT", "punti", (r) => `<b>${num(r.punti)}</b>`], ["RO", "rimbalzi offensivi", (r) => num(r.rimbalzi_offensivi)],
    ["RD", "rimbalzi difensivi", (r) => num(r.rimbalzi_difensivi)], ["RIM", "rimbalzi", (r) => `<b>${num(r.rimbalzi)}</b>`],
    ["AST", "assist", (r) => `<b>${num(r.assist)}</b>`], ["REC", "recuperi", (r) => num(r.recuperi)], ["STO", "stoppate", (r) => num(r.stoppate)],
    ["PP", "palle perse", (r) => num(r.palle_perse)], ["FAL", "falli", (r) => num(r.falli)], ["FS", "falli subiti", (r) => num(r.falli_subiti)],
    ["+/−", "punti della squadra meno quelli degli avversari con lui in campo", (r) => segno(r.piu_meno)], ["VAL", "valutazione", (r) => num(r.valutazione)]]],
  ["Tiro", [["TIRI", "tiri segnati e tentati, da due e da tre insieme", (r) => coppiaTiri(r.tiri)], ["T%", "percentuale di tiro", (r) => num(r.tiri_pct)],
    ["2P%", "percentuale da due", (r) => num(r["2p"])], ["3P", "tiri da tre segnati e tentati", (r) => coppiaTiri(r.tre)],
    ["3P%", "percentuale da tre", (r) => num(r["3p"])], ["TL", "tiri liberi segnati e tentati", (r) => coppiaTiri(r.liberi)],
    ["TL%", "percentuale ai liberi", (r) => num(r.tl)]]],
  ["Avanzate", [["eFG%", "percentuale di tiro in cui un canestro da tre vale una volta e mezza", (r) => num(r.efg)],
    ["TS%", "resa di tutti i tiri, liberi compresi", (r) => num(r.ts)],
    ["USG%", "quanta parte delle azioni della squadra finisce con lui quando è in campo (la media è 20)", (r) => num(r.usg)],
    ["AST/PP", "assist per ogni palla persa", (r) => num(r.assist_palle_perse)],
    ["DD", "doppie doppie", (r) => r.doppie_doppie], ["TD", "triple doppie", (r) => r.triple_doppie]]],
  ["Per 36 minuti", [["PT", "", (r) => num(r.per36.punti)], ["RIM", "", (r) => num(r.per36.rimbalzi)], ["AST", "", (r) => num(r.per36.assist)]]],
];
const VOCI_STATISTICHE = GRUPPI_STATISTICHE.flatMap(([, voci]) => voci.map(([n, nome, f], i) => [n, nome, f, i ? "" : "gruppo"]));
function tabellaStatistiche(righe) {
  return `<div class="scorre"><table class="tabella statistiche"><thead>
    <tr><th class="sx fisso"></th>${GRUPPI_STATISTICHE.map(([nome, voci]) => `<th class="gruppo" colspan="${voci.length}"><span>${nome}</span></th>`).join("")}</tr>
    <tr><th class="sx fisso"></th>${VOCI_STATISTICHE.map(([n, nome, , cls]) => `<th class="${cls}" title="${nome}">${n}</th>`).join("")}</tr></thead>
    <tbody>${righe.map(([nome, r, classe]) => `<tr${classe ? ` class="${classe}"` : ""}><td class="sx fisso">${nome}</td>${VOCI_STATISTICHE.map(([, , f, cls]) => `<td class="${cls}">${f(r)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
}
const SIGLE_STATISTICHE = `<details class="sigle"><summary>Che cosa vogliono dire le sigle</summary>
  <p class="tenue piccolo">${VOCI_STATISTICHE.filter(([, nome]) => nome).map(([n, nome]) => `<b>${n}</b> ${nome}`).join(" · ")}.</p></details>`;

// DEC120: ogni riga dice con quale squadra; chi ha cambiato club a stagione in corso ha la riga di tutta la stagione e,
// sotto, una riga per club
const conSquadra = (c) => `<span class="club-riga" title="${esc(c.nome)}">${mini(c)}<span>${esc(c.sigla)}</span></span>`;
function righeStagione(nome, r, squadra, divise) {
  if (!r) return [];
  if (!divise) return [[nome + conSquadra(squadra), r]];
  return [[`${nome} · totale`, r], ...divise.map((t) => [conSquadra(t.squadra), t, "tratto"])];
}
function cartaStatistiche(g) {
  const st = Object.entries(g.statistiche || {}).filter(([, r]) => r);
  const car = g.carriera || [];
  if (!st.length && !car.length) return "";
  const righeOra = st.flatMap(([k, r]) => righeStagione(k === "regular" ? "Regular" : esc(nomeCompetizione(k)), r, r.squadra, r.divise));
  const righeCarriera = car.flatMap((x) => [...righeStagione(`S${x.stagione}`, x.regular, x.squadra, x.divise),
    ...righeStagione(`S${x.stagione} playoff`, x.playoff, x.squadra)]);
  const club = new Map([...st.flatMap(([, r]) => r.divise || [r]), ...car.flatMap((x) => x.divise || [x])].map((x) => [x.squadra.numero, x.squadra]));
  return `<div class="carta"><h3>Statistiche</h3>
    ${st.length ? `<p class="tenue piccolo">Questa stagione</p>${tabellaStatistiche(righeOra)}` : ""}
    ${righeCarriera.length ? `<p class="tenue piccolo sotto">Carriera nella lega</p>${tabellaStatistiche(righeCarriera)}` : ""}
    <p class="tenue piccolo sotto">${[...club.values()].map((c) => `<b>${esc(c.sigla)}</b> ${esc(c.nome)}`).join(" · ")}</p>
    ${SIGLE_STATISTICHE}</div>`;
}

// DEC76: titoli, coppe e premi vinti nella lega, con le stagioni
const nomeVittoria = (k) => (k === "titoli" ? "Titoli" : k === "coppe" ? `Coppe (${COPPA()})` : nomePremio(k));
function cartaPalmares(g) {
  const righe = (g.palmares || []).map((p) => `<div class="riga-palmares"><b>${esc(nomeVittoria(p.premio))}${p.volte > 1 ? ` ×${p.volte}` : ""}</b>
    <span class="tenue">${p.stagioni.length === 1 ? "stagione" : "stagioni"} ${p.stagioni.join(", ")}</span></div>`).join("");
  return righe ? `<div class="carta"><h3>Palmarès nella lega</h3>${righe}</div>` : "";
}

// DEC122: a che punto è il rapporto del capo osservatore su un giocatore
const QUANDO_RAPPORTO = {
  corso: "Va avanti a ogni giornata e si completa a fine stagione.",
  fine: "La regular season è finita: il rapporto si completa a fine stagione.",
  prossima: "Comincia con la prossima stagione e va avanti a ogni giornata.",
  draft: "Il capo osservatore lo guarda appena cominci il draft.",
};
const barraRapporto = (quota) => `<div class="barra"><div style="width:${Number(quota)}%"></div></div>`;
function cartaOsservazione(g) {
  const o = g.osservazione;
  if (!o) return "";
  const [prima, ora, fine] = o.conoscenza, dopo = o.quando === "draft" ? "al draft" : "a fine stagione";
  const cambiata = o.prima[0] !== g.min || o.prima[1] !== g.max;
  return `<div class="carta"><h3>Rapporto dell'osservatore <span class="tenue piccolo">${o.quota ? `fatto al ${o.quota}%` : "non ancora cominciato"}</span></h3>${barraRapporto(o.quota)}
    <div class="cifre tre">${cifra("conoscenza prima", prima)}${cifra("adesso", ora)}${cifra(`${dopo}, circa`, fine)}</div>
    <p class="piccolo">${cambiata ? `La stima era <b>${o.prima[0]}–${o.prima[1]}</b>, adesso è ${stimaB(g, "stretto")}.` : `La stima è ${stimaB(g, "stretto")}.`}
      Il margine è ±${num(o.margine[0])}${o.margine[1] < o.margine[0] ? `, ${dopo} circa ±${num(o.margine[1])}` : ""}.</p>
    <p class="tenue piccolo">${QUANDO_RAPPORTO[o.quando]}${o.quota_fine < 100 ? ` Arriverà al ${o.quota_fine}%, perché hai cambiato spesso chi osservare: in una stagione si fanno ${SC().incarichi} rapporti interi.` : ""}</p></div>`;
}
function voceRapporto(g, prima, ora, quota, nota) {
  return `<button class="voce" data-giocatore="${esc(g.id)}">${posB(g.pos)}<div class="corpo"><div class="nome">${nomeG(g)} ${fasciaB(g.fascia)}</div>
      <div class="dett">conoscenza ${prima[0]}${quota ? ` → ${ora}` : ""}${nota}</div>${quota && quota < 100 ? barraRapporto(quota) : ""}</div>
    <div class="valore">${stimaB(g)}<small>${quota ? `era ${prima[1]}–${prima[2]}` : "stima"}</small></div></button>`;
}
function apriOsservati() {
  return chiediFoglio("osservati", () => chiama("osservati"), (d) => {
    const chi = d.osservatore ? `Il capo osservatore ${esc(d.osservatore)}` : "Senza un capo osservatore, il suo aiutante";
    const inCorso = d.giocatori.map((g) => {
      const o = g.osservazione;
      return voceRapporto(g, [o.conoscenza[0], ...o.prima], o.conoscenza[1], o.quota, ` · ${o.quando === "draft" ? "al draft" : "a fine stagione"} circa ${o.conoscenza[2]}${o.quota ? ` · fatto al ${o.quota}%` : ""}`);
    });
    const finiti = (tuoi) => d.rapporti.filter((g) => g.tuo === tuoi).map((g) => voceRapporto(g, g.prima, g.conoscenza, 100, g.quota < 100 ? ` · fatto al ${g.quota}%` : ""));
    const blocco = (titolo, righe) => (righe.length ? `<div class="carta"><h3>${titolo}</h3><div class="lista">${aPezzi(righe, 10)}</div></div>` : "");
    apriFoglio(`<h2>Osservati</h2>
      <p class="tenue piccolo">${chi} può seguire per te ${d.incarichi} giocatori: apri la scheda di un giocatore e tocca «Osserva». ${inCorso.length ? QUANDO_RAPPORTO[d.giocatori[0].osservazione.quando].replace("Va avanti", "Ogni rapporto va avanti").replace("Il capo osservatore lo guarda", "Li guarda") : "I posti che lasci liberi li usa lui, per i giovani del prossimo draft."}</p>
      ${blocco(`In corso: ${d.giocatori.length} di ${d.incarichi}`, inCorso)}
      ${blocco("Ultimi rapporti finiti", finiti(true))}${blocco("Giovani scelti da lui", finiti(false))}`);
  });
}

// DEC66: le cifre della stagione in cima alla scheda, grandi: la regular season in corso o, se non ha ancora giocato,
// l'ultima stagione giocata nella lega
const VOCI_IN_ALTO = [["punti", (r) => num(r.punti)], ["rimbalzi", (r) => num(r.rimbalzi)], ["assist", (r) => num(r.assist)],
  ["valutazione", (r) => num(r.valutazione)], ["minuti", (r) => num(r.minuti)], ["partite", (r) => r.partite]];
function statisticheInAlto(g) {
  const ora = (g.statistiche || {}).regular;
  const ultima = (g.carriera || []).filter((x) => x.regular).slice(-1)[0];
  const [titolo, dett, r] = ora ? [`Stagione ${g.stagione_statistiche}`, `${ora.divise ? `${ora.divise.length} squadre` : ora.squadra.nome}, regular season, a partita`, ora]
    : ultima ? [`Stagione ${ultima.stagione}`, `${ultima.divise ? `${ultima.divise.length} squadre` : ultima.club}, regular season, a partita`, ultima.regular] : [];
  if (!r) return "";
  return `<div class="carta in-alto"><h3>${esc(titolo)} <span class="tenue piccolo">${esc(dett)}</span></h3>
    <div class="cifre tre">${VOCI_IN_ALTO.map(([n, f]) => cifra(n, f(r))).join("")}</div></div>`;
}

// DEC68, DEC90: d'estate, le offerte che lo svincolato ha adesso, dalla preferita
const RUOLI_OFFERTA = { titolare: "titolare", rotazione: "in rotazione", riserva: "riserva" };
function cartaOfferteOggi(g) {
  const o = g.offerte_oggi;
  if (!o) return "";
  const righe = o.offerte.map((r, i) => {
    const etichette = [i === 0 && `<span class="etichetta verde">${r.prelazione ? "ha la prelazione e pareggia" : "la preferita"}</span>`, r.tua && '<span class="etichetta">la tua</span>',
      r.ex && '<span class="etichetta">il suo club di prima</span>'].filter(Boolean).join("");
    return `<div class="voce ${r.tua ? "mia" : ""}">${mini(r.club)}<div class="corpo"><div class="nome">${esc(r.club.nome)}</div>
      <div class="dett">${RUOLI_OFFERTA[r.ruolo]}${r.qualificante ? " · offerta qualificante" : ""}${testoUltima(r.ultima, r.anni, r.tua)}${r.taglio ? ` · taglierebbe ${esc(r.taglio)}` : ""}</div>
      ${etichette ? `<div class="etichette">${etichette}</div>` : ""}</div>
      <div class="valore">${cr(r.stipendio)}<small>× ${stagioni(r.anni)}</small></div></div>`;
  });
  const quante = o.offerte.length === 1 ? "un'offerta" : `${o.offerte.length} offerte`;
  const cercano = (g.svincolato && g.svincolato.interesse) || 0;
  const sopra = !o.offerte.length ? `<p>${cercano ? `${maiuscola(quantiClub(cercano))}, ma adesso ${cercano === 1 ? "aspetta" : "aspettano"} prima giocatori migliori: se quelli firmano altrove tocca a lui.`
    : "Oggi nessun club gli farebbe un'offerta."}</p>`
    : o.considerato ? `<p class="tenue piccolo">Ha ${quante}, dalla preferita. Guarda i soldi, ma anche dove giocherebbe titolare,
      la squadra più forte e il club di prima. Se nessuna gli basta aspetta la prossima giornata.</p>`
    : `<p class="tenue piccolo">Oggi i club del computer non lo guardano: guardano i 150 svincolati migliori. Se gli fai un'offerta lo guardano
      anche loro, e queste sarebbero le loro offerte (${quante}), dalla preferita.</p>`;
  // il posto in fila: più è in basso, più i club avranno già firmato i migliori e finito spazio e posti
  const coda = o.posto == null || !o.offerte.length ? ""
    : o.posto === 1 ? "<p class=\"piccolo\">È il primo della fila: i club decidono per lui prima che per tutti gli altri.</p>"
    : o.posto <= 10 ? `<p class="piccolo">È ${ilN(o.posto)} della fila: prima di lui ${o.posto === 2 ? "ne firma al massimo uno" : `ne firmano al massimo ${o.posto - 1}`}, quindi queste offerte sono vicine a quelle che avrà.</p>`
    : `<p class="piccolo"><b>È ${ilN(o.posto)} della fila</b>: prima di lui possono firmare ${o.posto - 1} giocatori migliori, e i club che li prendono finiscono
      spazio nel tetto e posti in rosa. Più è in basso, più queste offerte possono sparire.</p>`;
  const note = [o.tua_non_vale && "La tua offerta oggi non vale: non c'è posto in rosa o non entra nelle regole del tetto.",
    o.offerte.length && "Ogni giornata i club firmano prima i giocatori migliori e tengono il posto a chi aspettano: le offerte possono cambiare."].filter(Boolean);
  return `<div class="carta"><h3>Offerte di oggi</h3>${sopra}${coda}${righe.length ? `<div class="lista">${aPezzi(righe, 5)}</div>` : ""}
    ${note.map((x) => `<p class="tenue piccolo">${x}</p>`).join("")}</div>`;
}

// DEC123: sotto le cose da sapere subito la scheda è divisa in quattro parti, una alla volta. Resta aperta l'ultima
// scelta: così si guardano le statistiche di più giocatori di fila.
const PARTI_SCHEDA = [["valori", "Valori"], ["statistiche", "Statistiche"], ["contratto", "Contratto"], ["storia", "Storia"]];
let parteScheda = "valori";
function partiScheda(parti) {
  const voci = PARTI_SCHEDA.filter(([k]) => parti[k].trim());
  const aperta = parti[parteScheda].trim() ? parteScheda : "valori";
  return `<div class="parti-scheda">${segmenti(voci, aperta, "parte-scheda", "Parti della scheda")}</div>
    ${voci.map(([k]) => `<div data-parte="${k}" ${k === aperta ? "" : "hidden"}>${parti[k]}</div>`).join("")}`;
}
function cambiaParte(el) {
  const k = parteScheda = el.dataset.voce;
  const corpo = el.closest(".foglio-corpo");
  corpo.querySelectorAll("[data-parte]").forEach((x) => {
    x.hidden = x.dataset.parte !== k;
    if (!x.hidden) entra(x);
  });
  corpo.querySelectorAll('[data-azione="parte-scheda"]').forEach((b) => {
    b.classList.toggle("attivo", b.dataset.voce === k);
    b.setAttribute("aria-pressed", String(b.dataset.voce === k));
  });
}

function htmlGiocatore(g) {
  const info = g.info || {};
  const fisico = [info.altezza && `${info.altezza} cm`, info.peso && `${info.peso} kg`, info.mano && `mano ${info.mano}`].filter(Boolean).join(" · ");
  const origine = [info.nazione, info.anno && `nato nel ${info.anno}`, info.circuito].filter(Boolean).join(" · ");
  const squadre = (info.squadre || []).map(([n, da, a]) => `${esc(n)}${da ? ` (${da}${a && a !== da ? `–${a}` : ""})` : ""}`).join(", ");
  const f = g.futuro;
  const p = g.potenziale;
  const salute = [g.infortunio && `<p class="t-rossa piccolo">${esc(g.infortunio.descrizione)}: fuori ${stimaPartite(g.infortunio.stima)} secondo il medico.</p>`,
    g.squalifica && `<p class="t-rossa piccolo">Squalificato per ${g.squalifica === 1 ? "una partita" : `${g.squalifica} partite`}.</p>`].filter(Boolean).join("");
  const capacita = g.capacita ? `<div class="aree">${aPezzi(g.capacita.map(([k, v]) => barraValore(nomeCodice("capacita", k), v)), 10)}</div>`
    : `<p class="tenue piccolo">Le capacità si vedono quando lo conosci almeno a 60.</p>`;
  const tendenze = g.tendenze ? `<div class="aree">${Object.entries(g.tendenze).map(([k, v]) => barraValore(nomeCodice("tendenze", k), v)).join("")}</div>`
    : `<p class="tenue piccolo">Le tendenze si vedono quando lo conosci almeno a 40.</p>`;
  const azioni = azioniGiocatore(g);
  const infortuni = (g.infortuni || []).slice().reverse().map((x) => `<div class="piccolo">S${x.stagione}: ${esc(x.descrizione)}${x.gravita ? ` (${esc(x.gravita)})` : ""}${x.partite ? `, ${partite1(x.partite)}` : ""}</div>`).join("");
  return `<div class="testa-giocatore"><div class="figure-giocatore">${canotta(g.canotta)}${campoPosizione(g.pos, g.sec || [])}</div>
      <div class="scheda-testa">${posB(g.pos)}<h2>${nomeG(g)} ${fasciaB(g.fascia)}</h2></div>
      <p class="tenue piccolo">${g.eta} anni${R(g.id) ? ", al primo anno" : ""} · ${esc(g.ruolo)}${g.sec.length ? `, anche ${g.sec.join(", ")}` : ""} · ${clubGiocatore(g)}</p>
      ${fisico ? `<p class="piccolo">${esc(fisico)}</p>` : ""}${origine ? `<p class="tenue piccolo">${esc(origine)}</p>` : ""}
      ${g.simile ? `<p class="piccolo">SIMILE A: <b>${esc(g.simile.nome)}</b></p>` : ""}
      ${g.padre ? `<p class="piccolo">Figlio d'arte: il padre è <button class="link" data-giocatore="${esc(g.padre.id)}">${nomeG(g.padre)}</button></p>` : ""}
      ${g.figli ? `<p class="piccolo">Padre di ${g.figli.map((x) => `<button class="link" data-giocatore="${esc(x.id)}">${nomeG(x)}</button>`).join(", ")}</p>` : ""}
      ${rigaEx(g.ex_di)}
      ${g.hall ? `<p class="piccolo"><b>Hall of Fame</b> dalla stagione ${g.hall}</p>` : ""}
      ${g.maglie ? `<p class="piccolo">Maglia ritirata: ${g.maglie.map(esc).join(", ")}</p>` : ""}
      <div class="bottoni"><button class="bottone secondario piccolo" data-azione="confronta" data-id="${esc(g.id)}" data-nome="${esc(g.nome)}">Confronta con…</button></div></div>
    <div class="stima-grande">${stimaB(g)}<span>la tua stima</span></div>
    <div class="conoscenza"><span>Conoscenza ${g.conoscenza}</span><div class="barra"><div style="width:${g.conoscenza}%"></div></div></div>
    ${statisticheInAlto(g)}${salute}${azioni.sopra}
    ${partiScheda({ valori: `${cartaOsservazione(g)}${g.rapporto_provino ? `<div class="carta"><h3>Provino</h3>${testoRapportoProvino(g, g.rapporto_provino)}</div>` : ""}
    ${p ? `<div class="carta"><h3>Potenziale</h3><div class="cifre">${cifra("minimo", ovB(p.minimo, p.minimo))}${cifra("massimo", ovB(p.massimo, p.massimo))}${cifra("BOOM", `${p.boom}%`)}${cifra("BUST", `${p.bust}%`)}</div>
      <p class="tenue piccolo">Il picco che può raggiungere, come lo vedi tu. BOOM: probabilità di avvicinarsi al massimo; BUST: di restare vicino al minimo. Dove arriva davvero dipende anche da quanto e come gioca fino a 25 anni.</p></div>` : ""}
    ${f ? `<div class="carta"><h3>Tra 3 stagioni</h3><div class="cifre">${[["prudente", f.prudente], ["probabile", f.probabile], ["ottimista", f.ottimista]].map(([k, v]) => cifra(k, ovB(v, v))).join("")}</div></div>` : ""}
    <div class="carta"><h3>Aree</h3><div class="aree">${Object.entries(g.aree || {}).map(([a, v]) => barraValore(nomeCodice("aree", a), v, g.aree_ruolo && g.aree_ruolo[a])).join("")}</div>
      ${g.aree_ruolo ? `<p class="tenue piccolo">Il segno scuro è la media dei ${esc(g.pos)} della lega, come li conosci oggi.</p>` : ""}</div>
    ${gruppo("", [tendina("g-capacita", `<div class="carta"><h3>Capacità</h3>${capacita}</div>`, g.capacita ? `${g.capacita.length} voci` : "da conoscere"),
    tendina("g-tendenze", `<div class="carta"><h3>Tendenze</h3>${tendenze}</div>`, g.tendenze ? `${Object.keys(g.tendenze).length} voci` : "da conoscere"),
    tendina("g-intesa", cartaIntesa(g))])}${azioni.piano}`,
    statistiche: `${cartaUltimePartite(g)}${cartaStatistiche(g)}${cartaAndamentoGiocatori([g])}`,
    contratto: `${cartaOfferteOggi(g)}${cartaContratto(g)}${azioni.contratto}${cartaUmore(g)}${cartaPersonalita(g)}`,
    storia: `${cartaPalmares(g)}${infortuni ? `<div class="carta"><h3>Infortuni</h3>${infortuni}</div>` : ""}
      ${squadre ? `<div class="carta"><h3>Carriera reale</h3><p class="piccolo">${squadre}.</p></div>` : ""}` })}`;
}

function apriGiocatore(id) {
  return chiediFoglio(`giocatore|${id}`, () => chiama("scheda", { id }), (g) => {
    apriFoglio(htmlGiocatore(g));
    graficati = [g];   // dopo: il foglio coperto si ricorda i suoi
  });
}

// ------------------------------------------------------------ DEC133: i grafici delle statistiche
// Una serie in evidenza con il colore del club, le altre grigie. Toccando un punto o una barra (o passandoci sopra) i
// suoi numeri compaiono sotto il grafico: data-punto è quel testo.
const RIGA_DETTAGLIO = '<p class="dettaglio-grafico piccolo" aria-live="polite">Tocca il grafico per i numeri.</p>';
function mostraPunto(ev) {
  const p = ev.target.closest && ev.target.closest("[data-punto]");
  const g = p && p.closest(".grafico");
  if (!g) return;
  g.querySelectorAll(".acceso").forEach((x) => x.classList.remove("acceso"));
  p.classList.add("acceso");
  g.querySelector(".dettaglio-grafico").textContent = p.dataset.punto;
}
document.addEventListener("click", mostraPunto);
document.addEventListener("pointerover", (ev) => { if (ev.pointerType === "mouse") mostraPunto(ev); });

const px = (x) => x.toFixed(1);
const segnato = (x, d = 0) => `${x > 0 ? "+" : x < 0 ? "−" : ""}${num(Math.abs(x), d)}`;
const contro = (g) => `${g.neutro ? "in campo neutro con" : g.in_casa ? "in casa con" : "a casa di"} ${g.avversario.nome}`;

// Barre verticali da una linea di base: voci [{valore, testo, classe}]. Con i negativi la base sta dove serve.
function colonne(voci, { alto = 130, segni = [], nome }) {
  const L = 340, n = voci.length, passo = L / n, valori = [...voci, ...segni].map((v) => v.valore);
  const su = Math.max(1, ...valori), giu = Math.max(0, ...valori.map((v) => -v)), scala = (alto - 14) / (su + giu);
  const base = 8 + su * scala, l = Math.max(1.2, Math.min(22, passo - Math.min(2, passo * 0.3)));
  const Y = (v) => base - scala * v;
  const barre = voci.map((v, i) => {
    const x = i * passo + (passo - l) / 2, h = Math.max(1, Math.abs(Y(v.valore) - base));
    return `<g data-punto="${esc(v.testo)}"><rect class="tocco" x="${px(i * passo)}" y="0" width="${px(passo)}" height="${alto}"/>
      <rect class="${v.classe}" x="${px(x)}" y="${px(v.valore >= 0 ? base - h : base)}" width="${px(l)}" height="${px(h)}" rx="${px(Math.min(3, l / 3))}"/></g>`;
  }).join("");
  const linee = segni.map((s) => `<line class="media" x1="0" x2="${L}" y1="${px(Y(s.valore))}" y2="${px(Y(s.valore))}"/>`).join("");
  return `<svg viewBox="0 0 ${L} ${alto}" role="img" aria-label="${esc(nome)}">${barre}<line class="asse" x1="0" x2="${L}" y1="${px(base)}" y2="${px(base)}"/>${linee}</svg>`;
}

const cartaGrafico = (titolo, grafico, nota = "", { sopra = "", legenda = "", dettaglio = true } = {}) =>
  `<div class="carta"><h3>${titolo}</h3>${sopra}<div class="grafico">${legenda}${grafico}${dettaglio ? RIGA_DETTAGLIO : ""}</div>${nota ? `<p class="tenue piccolo">${nota}</p>` : ""}</div>`;
const voceLegenda = (colore, testo) => `<span><i style="background:${colore}"></i>${testo}</span>`;

function graficoScarti(partite) {
  const voci = partite.map((g) => {
    const d = g.punti[0] - g.punti[1];
    return { valore: d, classe: d > 0 ? "b-vinta" : "b-persa", testo: `${maiuscola(dataCorta(g.data))}, ${contro(g)}: ${g.vinta ? "vinta" : "persa"} ${g.punti[0]}-${g.punti[1]} (${segnato(d)})` };
  });
  const vinte = partite.filter((g) => g.vinta), perse = partite.filter((g) => !g.vinta);
  const medio = (x) => num(x.reduce((s, g) => s + Math.abs(g.punti[0] - g.punti[1]), 0) / x.length);
  return cartaGrafico("Partita per partita", colonne(voci, { nome: "Lo scarto di ogni partita, dalla prima all'ultima" }),
    `${vinte.length ? `Vinci di ${medio(vinte)} punti in media` : "Ancora nessuna vittoria"}${perse.length ? ` e perdi di ${medio(perse)}` : ""}.`,
    { legenda: `<div class="legenda-andamento piccolo">${voceLegenda("var(--verde)", "sopra: vinte")}${voceLegenda("var(--rosso)", "sotto: perse")}</div>` });
}

function graficoPosti(d) {
  const L = 340, A = 170, sx = 27, mio = d.posti.find((x) => x.club.numero === stato.club.numero);
  const n = mio.posti.length, club = d.posti.length;
  if (n < 2) return "";
  const altri = d.posti.filter((x) => x !== mio).sort((a, b) => a.posti[n - 1] - b.posti[n - 1]);
  const rivale = altri.find((x) => x.club.numero === Number(sceltaGrafici.rivale)) || altri[0];
  const X = (i) => sx + ((L - sx - 6) * i) / (n - 1), Y = (p) => 10 + ((A - 26) * (p - 1)) / (club - 1);
  const linea = (x, classe) => `<polyline class="${classe}" points="${x.posti.map((p, i) => `${px(X(i))},${px(Y(p))}`).join(" ")}"/>`;
  const fine = (x, classe) => `<circle class="${classe}" cx="${px(X(n - 1))}" cy="${px(Y(x.posti[n - 1]))}" r="4"/>`;
  const passo = (L - sx - 6) / (n - 1);
  const tocchi = mio.posti.map((p, i) => `<g data-punto="${esc(`Dopo la giornata ${i + 1}: tu ${p}°, ${rivale.club.nome} ${rivale.posti[i]}°`)}">
    <rect class="tocco" x="${px(X(i) - passo / 2)}" y="0" width="${px(passo)}" height="${A - 14}"/><line class="mirino" x1="${px(X(i))}" x2="${px(X(i))}" y1="6" y2="${A - 16}"/></g>`).join("");
  const scala = [1, Math.round(club / 2), club].map((p) => `<line class="griglia" x1="${sx}" x2="${L}" y1="${px(Y(p))}" y2="${px(Y(p))}"/><text x="${sx - 5}" y="${px(Y(p) + 3.5)}" text-anchor="end">${p}°</text>`).join("");
  const giorni = [...new Set([0, Math.round((n - 1) / 2), n - 1])].map((i) => `<text x="${px(X(i))}" y="${A - 2}" text-anchor="${i === 0 ? "start" : i === n - 1 ? "end" : "middle"}">${i === 0 ? "giornata 1" : i + 1}</text>`).join("");
  const scelta = `<div class="campo"><label for="grafico-rivale">Confronta con</label><select id="grafico-rivale">${altri.map((x) =>
    `<option value="${x.club.numero}" ${x === rivale ? "selected" : ""}>${esc(x.club.nome)} (${x.posti[n - 1]}°)</option>`).join("")}</select></div>`;
  return cartaGrafico("Il posto in classifica", `<svg viewBox="0 0 ${L} ${A}" role="img" aria-label="Il posto in classifica dopo ogni giornata: oggi ${mio.posti[n - 1]}°">
      ${scala}${altri.filter((x) => x !== rivale).map((x) => linea(x, "l-altri")).join("")}${linea(rivale, "l-rivale")}${linea(mio, "l-mia")}${fine(rivale, "p-rivale")}${fine(mio, "p-mio")}${giorni}${tocchi}</svg>`,
    Math.min(...mio.posti) === Math.max(...mio.posti) ? `Finora sei sempre stato ${mio.posti[0]}°.` : `Il tuo posto migliore è ${ilN(Math.min(...mio.posti))}, il peggiore ${ilN(Math.max(...mio.posti))}.`,
    { sopra: scelta, legenda: `<div class="legenda-andamento piccolo">${voceLegenda("var(--accento)", esc(stato.club.nome))}${voceLegenda("var(--altro)", esc(rivale.club.nome))}${voceLegenda("var(--altri)", "gli altri")}</div>` });
}

// Le voci di squadra: dal peggiore al migliore della lega, con la media e il tuo posto
const NOMI_CONFRONTO = { offensivo: "Attacco (punti ogni 100 possessi)", difensivo: "Difesa (subiti ogni 100 possessi)", efg: "Tiro, con le triple che contano di più (eFG%)", "3p": "Tiro da tre %",
  tl: "Tiri liberi %", rimbalzi: "Rimbalzi", assist: "Assist", palle_perse: "Palle perse" };
function cartaContoLega(voci) {
  const righe = voci.map((v) => {
    const largo = v.massimo - v.minimo || 1, X = (x) => { const q = (100 * (x - v.minimo)) / largo; return v.alto ? q : 100 - q; };
    return `<div class="riga-lega"><span>${NOMI_CONFRONTO[v.voce]}</span><b>${num(v.valore)} <small class="tenue">${ilPosto(v.posto)} su ${v.club}</small></b>
      <div class="pista"><i class="segno-media" style="left:${px(X(v.media))}%"></i><i class="punto-mio" style="left:${px(X(v.valore))}%"></i></div></div>`;
  }).join("");
  return `<div class="carta"><h3>Contro la lega</h3><div class="righe-lega">${righe}</div>
    <p class="tenue piccolo">Il punto è la tua squadra e il segno scuro la media della lega; a sinistra c'è il club peggiore, a destra il migliore.</p></div>`;
}
const ilPosto = (n) => `${n}ª`;

// Barre orizzontali: [{nome, valore, testo, attr, mia}]
function barreOrizzontali(righe) {
  const M = Math.max(...righe.map((r) => r.valore), 0.1);
  return `<div class="barre-nomi">${righe.map((r) => `<button class="riga-barra" ${r.attr}><span>${esc(r.nome)}</span>
    <div><i class="${r.mia ? "mia" : ""}" style="width:${px((100 * r.valore) / M)}%"></i></div><b>${r.testo}</b></button>`).join("")}</div>`;
}
const cartaMarcatori = (m) => `<div class="carta"><h3>Chi segna</h3>${barreOrizzontali(m.map((g) => ({ nome: g.nome, valore: g.punti, testo: num(g.punti), attr: `data-giocatore="${esc(g.id)}"`, mia: true })))}
  <p class="tenue piccolo">Punti a partita in regular season.</p></div>`;

function cartaStagioni(stagioni) {
  const club = Math.max(stato.club_lega.length, ...stagioni.map((x) => x.posizione));
  const voci = stagioni.map((x) => ({ valore: club + 1 - x.posizione, classe: x.campione ? "b-titolo" : "b-mia", testo: `Stagione ${x.stagione}: ${x.posizione}° posto${x.campione ? ", campione" : ""}` }));
  return cartaGrafico("Stagione per stagione", colonne(voci, { alto: 110, nome: "Il posto in classifica di ogni stagione" }), "Più la barra è alta, più in alto hai chiuso la regular season.",
    { legenda: stagioni.some((x) => x.campione) ? `<div class="legenda-andamento piccolo">${voceLegenda("var(--accento)", "stagione")}${voceLegenda("var(--giallo)", "campione")}</div>` : "" });
}

function graficoAttaccoDifesa(d) {
  const L = 340, A = 250, m = 16, q = d.squadre, off = q.map((r) => r.offensivo), dif = q.map((r) => r.difensivo);
  const largo = (v) => { const a = Math.min(...v), b = Math.max(...v), p = Math.max(1, (b - a) * 0.08); return [a - p, b + p]; };
  const [x0, x1] = largo(off), [y0, y1] = largo(dif);
  const X = (v) => m + ((L - 2 * m) * (v - x0)) / (x1 - x0), Y = (v) => m + ((A - 2 * m) * (v - y0)) / (y1 - y0);   // meno subiti, più in alto
  const mio = (r) => r.club.numero === stato.club.numero;
  const punti = [...q].sort((a, b) => mio(a) - mio(b)).map((r) => `<g data-punto="${esc(`${r.club.nome}: ${num(r.offensivo)} segnati e ${num(r.difensivo)} subiti ogni 100 possessi (${segnato(r.netto, 1)})`)}">
      <circle class="tocco" cx="${px(X(r.offensivo))}" cy="${px(Y(r.difensivo))}" r="12"/><circle class="${mio(r) ? "p-mio" : "p-altri"}" cx="${px(X(r.offensivo))}" cy="${px(Y(r.difensivo))}" r="${mio(r) ? 7 : 5}"/></g>`).join("");
  const mia = q.find(mio), dx = mia && X(mia.offensivo) > L / 2;
  const nome = mia ? `<text class="nome-mio" x="${px(X(mia.offensivo) + (dx ? -11 : 11))}" y="${px(Y(mia.difensivo) + 4)}" text-anchor="${dx ? "end" : "start"}">${esc(nomeBreve(mia.club.nome))}</text>` : "";
  const mx = px(X(d.lega.offensivo)), my = px(Y(d.lega.difensivo));
  return cartaGrafico("Attacco e difesa", `<svg viewBox="0 0 ${L} ${A}" role="img" aria-label="Attacco e difesa dei club: a destra chi segna di più, in alto chi subisce di meno">
      <line class="media" x1="${mx}" x2="${mx}" y1="0" y2="${A}"/><line class="media" x1="0" x2="${L}" y1="${my}" y2="${my}"/>
      <text x="${L - 2}" y="10" text-anchor="end">attacco e difesa forti</text><text x="2" y="10">solo difesa</text>
      <text x="2" y="${A - 3}">in difficoltà</text><text x="${L - 2}" y="${A - 3}" text-anchor="end">solo attacco</text>${punti}${nome}</svg>`,
    "Più a destra chi segna di più, più in alto chi subisce di meno, ogni 100 possessi. Le righe tratteggiate sono la media della lega. I numeri di tutti sono in «Squadre».");
}

function cartaUltimePartite(g) {
  const p = g.ultime_partite || [];
  if (p.length < 3) return "";
  const media = p.reduce((s, x) => s + x.punti, 0) / p.length;
  const voci = p.map((x) => ({ valore: x.punti, classe: "b-mia", testo: `${x.vinta ? "Vinta" : "Persa"} contro ${x.avversario.nome}: ${x.punti} punti, ${x.rimbalzi} rimbalzi, ${x.assist} assist in ${x.minuti} minuti (valutazione ${x.valutazione})` }));
  return cartaGrafico(`Ultime ${p.length} partite`, colonne(voci, { alto: 110, segni: [{ valore: media }], nome: `I punti nelle ultime ${p.length} partite, in media ${num(media)}` }),
    `Punti segnati, dalla più vecchia alla più recente. La riga tratteggiata è la media: ${num(media)}.`);
}

// ------------------------------------------------------------ DEC44: andamento nel tempo e confronto
const VOCI_ANDAMENTO = [["stima", "Valore"], ["punti", "Punti"], ["rimbalzi", "Rimbalzi"], ["assist", "Assist"], ["valutazione", "Valutazione"]];
let voceAndamento = "stima";
let graficati = [];        // i giocatori del grafico aperto (uno nella scheda, due nel confronto)
let confrontoDa = null;    // {id, nome} del primo giocatore del confronto
let timerConfronto;

// I punti di una voce, stagione per stagione: la stima a fine stagione (e oggi), o le medie di regular season
function puntiAndamento(g, voce) {
  if (voce === "stima") return (g.andamento || []).map((x) => [x.stagione == null ? "oggi" : x.stagione, x.stima]);
  return (g.carriera || []).filter((x) => x.regular).map((x) => [x.stagione, x.regular[voce]]);
}

function graficoAndamentoGiocatori(giocatori, voce) {
  const serie = giocatori.map((g) => puntiAndamento(g, voce));
  const etichette = [...new Set(serie.flat().map(([x]) => x))].sort((a, b) => (a === "oggi") - (b === "oggi") || a - b);
  if (!serie.some((s) => s.length > 1)) return `<p class="tenue piccolo">${voce === "stima" ? "La stima si segna alla fine di ogni stagione: il grafico compare dopo la prima stagione finita nella lega." : "Il grafico compare con almeno due stagioni finite nella lega."}</p>`;
  const valori = serie.flat().map(([, y]) => y);
  let basso = Math.min(...valori), alto = Math.max(...valori);
  if (alto - basso < 4) { basso -= 2; alto += 2; }
  const n = etichette.length;
  const X = (x) => (n === 1 ? 150 : 16 + (268 * etichette.indexOf(x)) / (n - 1));
  const Y = (y) => 84 - (70 * (y - basso)) / (alto - basso);
  const colori = ["var(--accento)", "var(--altro)"];
  const linee = serie.map((s, i) => s.length ? `<polyline points="${s.map(([x, y]) => `${X(x).toFixed(1)},${Y(y).toFixed(1)}`).join(" ")}" fill="none" stroke="${colori[i]}" stroke-width="2.5" vector-effect="non-scaling-stroke"/>`
    + s.map(([x, y]) => `<circle cx="${X(x).toFixed(1)}" cy="${Y(y).toFixed(1)}" r="2.6" fill="${colori[i]}"/>`).join("") : "").join("");
  const passo = Math.ceil(n / 8);
  const assi = etichette.map((x, i) => (i % passo && i !== n - 1 ? "" : `<text x="${X(x).toFixed(1)}" y="98" text-anchor="middle">${x === "oggi" ? "oggi" : `S${x}`}</text>`)).join("");
  const legenda = giocatori.length > 1 ? `<div class="legenda-andamento piccolo">${giocatori.map((g, i) => `<span><i style="background:${colori[i]}"></i>${esc(g.nome)}</span>`).join("")}</div>` : "";
  return `<svg class="andamento-giocatore" viewBox="0 0 300 100" role="img" aria-label="Andamento: ${esc(voce)}">
      <line x1="10" y1="84" x2="290" y2="84" class="asse"/>
      <text x="4" y="${Y(alto).toFixed(1)}" class="scala">${num(alto, voce === "stima" ? 0 : 1)}</text><text x="4" y="${(Y(basso) - 3).toFixed(1)}" class="scala">${num(basso, voce === "stima" ? 0 : 1)}</text>
      ${linee}${assi}</svg>${legenda}`;
}

function cartaAndamentoGiocatori(giocatori) {
  const chips = VOCI_ANDAMENTO.map(([k, n]) => `<button class="chip ${voceAndamento === k ? "attiva" : ""}" data-azione="andamento-voce" data-voce="${k}">${esc(n)}</button>`).join("");
  return `<div class="carta"><h3>Andamento nel tempo</h3><div class="chips">${chips}</div>
    <div id="grafico-giocatori">${graficoAndamentoGiocatori(giocatori, voceAndamento)}</div>
    <p class="tenue piccolo">${voceAndamento === "stima" ? "La stima alla fine di ogni stagione, con quello che sai oggi del giocatore." : "Medie a partita di regular season, stagione per stagione."}</p></div>`;
}

function apriConfronto(el) {
  const { id, nome } = el.dataset;
  apriFoglio(`<h2>Confronta ${esc(nome)}</h2>
    <p class="tenue piccolo">Cerca il giocatore da mettere a confronto: nei club, tra gli svincolati o tra gli ex della lega.</p>
    <div class="cerca"><input id="cerca-confronto" type="search" placeholder="Cerca per nome" autocomplete="off"></div>
    <div id="esito-confronto" class="lista"></div>`);
  confrontoDa = { id, nome };
  if (!conTasti) setTimeout(() => $("#cerca-confronto") && $("#cerca-confronto").focus(), 50);
}

async function cercaConfronto(testo) {
  const el = $("#esito-confronto");
  if (!el) return;
  try {
    const r = await chiama("cerca_giocatori", { testo });
    if ($("#cerca-confronto") && $("#cerca-confronto").value.trim() !== testo) return;   // risposta superata
    el.innerHTML = r.giocatori.filter((g) => g.id !== confrontoDa.id).map((g) => `<button class="voce" data-azione="confronta-con" data-id="${esc(g.id)}">${posB(g.pos)}
      <div class="corpo"><div class="nome">${esc(g.nome)}</div><div class="dett">${g.eta} anni · ${clubGiocatore(g)}</div></div>
      <div class="valore">${stimaB(g)}<small>stima</small></div></button>`).join("") || (testo.length >= 2 ? '<p class="tenue piccolo">Nessuno con questo nome.</p>' : "");
  } catch (e) { avviso(e.message); }
}

function htmlConfronto(c) {
  const [a, b] = c.giocatori;
  const riga = (nome, fa, fb = fa, meglio = null) => {
    const va = fa(a), vb = fb(b);
    const [ma, mb] = meglio ? meglio(a, b) : [false, false];
    return `<tr><td class="${ma ? "meglio" : ""}">${va ?? "–"}</td><th>${esc(nome)}</th><td class="${mb ? "meglio" : ""}">${vb ?? "–"}</td></tr>`;
  };
  const piu = (f) => (x, y) => { const p = f(x), q = f(y); return p == null || q == null || p === q ? [false, false] : [p > q, q > p]; };
  const pal = (g) => Object.entries(g.palmares || {}).filter(([, n]) => n).map(([k, n]) => `${k === "titoli" ? "Titoli" : k === "coppe" ? "Coppe" : nomePremio(k)}${n > 1 ? ` ×${n}` : ""}`).join(", ") || "–";
  const stag = (k) => (g) => (g.partite ? num(g[k]) : null);
  const lega = (k) => (g) => (g.lega.partite ? num(g.lega[k]) : null);
  const aree = Object.keys(a.aree || {}).map((k) => riga(nomeCodice("aree", k), (g) => g.aree[k], undefined, piu((g) => g.aree[k]))).join("");
  return `<h2>Confronto</h2>
    <table class="tabella confronto"><thead><tr><th class="c-a"><button class="link" data-giocatore="${esc(a.id)}">${nomeG(a)}</button></th><th></th>
      <th class="c-b"><button class="link" data-giocatore="${esc(b.id)}">${nomeG(b)}</button></th></tr></thead><tbody>
      ${riga("Club", clubGiocatore)}${riga("Età", (g) => g.eta)}${riga("Posizione", (g) => `${g.pos}${g.sec.length ? ` (${g.sec.join(", ")})` : ""}`)}
      ${riga("Altezza", (g) => (g.altezza ? `${g.altezza} cm` : null))}${riga("Fascia", (g) => g.fascia)}
      ${riga("Stima", (g) => stimaB(g), undefined, piu((g) => g.stima))}${riga("Conoscenza", (g) => g.conoscenza)}
      ${riga("Potenziale", (g) => (g.potenziale ? potenzialeB(g.potenziale) : null))}
      ${riga("Stipendio", (g) => (g.stipendio != null ? `${cr(g.stipendio)} × ${g.anni}${freccia(g)}` : null))}
      <tr class="titoletto"><th colspan="3">Questa stagione, a partita</th></tr>
      ${riga("Partite", (g) => g.partite ?? null)}${riga("Punti", stag("punti"), undefined, piu((g) => g.punti))}
      ${riga("Rimbalzi", stag("rimbalzi"), undefined, piu((g) => g.rimbalzi))}${riga("Assist", stag("assist"), undefined, piu((g) => g.assist))}
      ${riga("Valutazione", stag("valutazione"), undefined, piu((g) => g.valutazione))}
      <tr class="titoletto"><th colspan="3">Nella lega, a partita</th></tr>
      ${riga("Stagioni", (g) => g.lega.stagioni)}${riga("Partite", (g) => g.lega.partite)}
      ${riga("Punti", lega("punti"), undefined, piu((g) => g.lega.partite && g.lega.punti))}${riga("Rimbalzi", lega("rimbalzi"), undefined, piu((g) => g.lega.partite && g.lega.rimbalzi))}
      ${riga("Assist", lega("assist"), undefined, piu((g) => g.lega.partite && g.lega.assist))}${riga("Valutazione", lega("valutazione"), undefined, piu((g) => g.lega.partite && g.lega.valutazione))}
      ${riga("Palmarès", pal)}
      <tr class="titoletto"><th colspan="3">Aree, come le stimi tu</th></tr>${aree}
    </tbody></table>
    ${cartaAndamentoGiocatori(c.giocatori)}`;
}

async function confrontaCon(el) {
  try {
    const c = await chiama("confronto", { a: confrontoDa.id, b: el.dataset.id }, "Preparo il confronto…");
    apriFoglio(htmlConfronto(c));
    graficati = c.giocatori;
  } catch (e) { avviso(e.message); }
}

// Filosofia: barra a gradiente con un indicatore (0 e 100 sono i due estremi, il nome dice quali)
const barraFilosofia = (nome, v) => `<div class="area filo"><span>${esc(nome)}</span><div class="traccia"><i style="left:${Math.max(0, Math.min(100, v))}%"></i></div><b>${v}</b></div>`;

// LEG209: gli schemi che conosce, con quanto sono adatti alla tua rosa
function cartaRepertorio(t) {
  const gruppo = (attacco, nome) => `<h4 class="titolo-schemi">${nome}</h4><div class="lista">${t.repertorio.filter((x) => x.attacco === attacco).map((x) => `<div class="voce"><div class="corpo">
      <div class="nome">${esc(x.nome)}</div><div class="etichette">${adattoB(x)}</div></div><div class="valore">${x.padronanza}<small>padronanza</small></div></div>`).join("")}</div>`;
  return `<div class="carta"><h3>Schemi che conosce</h3>${gruppo(true, "Attacco")}${gruppo(false, "Difesa")}
    ${t.repertorio.some((x) => x.adatto) ? '<p class="tenue piccolo">Il giudizio dice quanto ogni schema è adatto ai tuoi giocatori di oggi.</p>' : ""}</div>`;
}

function htmlTecnico(t) {
  const info = t.info || {};
  const prezzo = t.stipendio != null ? ` a ${crediti1(t.stipendio)} a stagione` : "";
  const mio = stato.tecnico;
  const esonero = mio && mio.id !== t.id && !mio.scaduto && !FASI_INIZIALI.includes(stato.fase);
  const scegli = (t.azioni || []).includes("scegli") ? `<div class="azioni-scheda">${sceltaDurata()}
      <button class="bottone" data-azione="scegli-tecnico" data-id="${esc(t.id)}" ${t.pagabile === false ? "disabled" : ""}>${esonero ? `Esonera ${esc(mio.nome)} e chiama` : "Sceglilo"} per <span data-durata>${stagioni(durata)}</span>${prezzo}</button>
      ${t.pagabile === false ? '<p class="t-rossa piccolo">La cassa non basta.</p>' : ""}</div>` : "";
  const k = t.contratto;
  return `<h2>${esc(t.nome)} ${fasciaB(t.fascia)}</h2>
    <div class="tenue piccolo">${[`${t.eta} anni`, info.nazione, info.periodo, t.nome_club, t.ex_giocatore && "ex giocatore"].filter(Boolean).map(esc).join(" · ")}</div>
    <div class="stima-grande"><b>${num(t.indice)}</b><span>indice</span></div>${scegli}
    ${k ? `<p class="piccolo">Contratto: ${crediti1(k.stipendio)} a stagione, ancora ${stagioni(k.anni)}.</p>` : ""}
    ${info.stile ? `<p><b>${esc(info.stile)}</b></p>` : ""}${info.note ? `<p class="tenue piccolo">${esc(info.note)}</p>` : ""}
    <div class="cifre">${cifra("quintetto", esc(t.quintetto))}${cifra("attacco", esc(t.sistema))}${cifra("difesa", esc(t.difesa))}</div>
    ${cartaPalmares(t)}${cartaRepertorio(t)}
    <div class="carta"><h3>Filosofia</h3><div class="aree">${Object.entries(t.filosofia).map(([k2, v]) => barraFilosofia(nomeCodice("filosofia", k2), v)).join("")}</div>
      <p class="tenue piccolo">Il segno indica dove sta il tecnico tra i due estremi: a sinistra poco, a destra molto.</p></div>
    <div class="carta"><h3>Competenze</h3><div class="aree">${Object.entries(t.competenze).map(([k2, v]) => barraValore(nomeCodice("competenze", k2), v)).join("")}</div></div>
    <div class="carta"><h3>Gestione</h3><div class="aree">${barraValore("Preferenza per i giovani", t.giovani)}</div>
      <p class="piccolo">Di solito fa giocare ${t.rotazione} giocatori.</p>
      ${t.compiti.length ? `<p class="tenue piccolo">Compiti che usa: ${t.compiti.map(esc).join(", ")}.</p>` : ""}</div>`;
}

function apriTecnico(id) {
  return chiediFoglio(`tecnico|${id}`, () => chiama("tecnico", { id }), (t) => apriFoglio(htmlTecnico(t)));
}

// Colore di un club sui grafici: il primo, o il secondo se il primo è troppo chiaro sul bianco
function coloreClub(club) {
  const [a, b] = club.colori || ["#334155", "#f8fafc"];
  const luce = (h) => { const n = parseInt(String(h).slice(1, 7), 16) || 0; return 0.299 * (n >> 16) + 0.587 * ((n >> 8) & 255) + 0.114 * (n & 255); };
  return luce(a) > 205 && luce(b) < luce(a) ? b : a;
}

function graficoAndamento(p, colori) {
  const a = p.andamento;
  if (!a || !a.length) return "";
  const fine = p.periodi[p.periodi.length - 1];
  const scarti = a.map(([, x, y]) => x - y);
  const massimo = Math.max(5, ...scarti.map(Math.abs));
  const X = (t) => (300 * t) / fine, Y = (d) => 50 - (44 * d) / massimo;
  let punti = `0,50`;
  for (const [t, x, y] of a) punti += ` ${X(t).toFixed(1)},${Y(x - y).toFixed(1)}`;
  punti += ` 300,${Y(scarti[scarti.length - 1]).toFixed(1)}`;
  const area = `M${punti.split(" ").join(" L")} L300,50 Z`;
  const linee = p.periodi.slice(0, -1).map((t) => `<line x1="${X(t)}" y1="2" x2="${X(t)}" y2="98" class="divisore"/>`).join("");
  const [A, B] = p.squadre;
  return `<div class="carta"><h3>Andamento</h3><svg class="andamento" viewBox="0 0 300 100" preserveAspectRatio="none" role="img" aria-label="Andamento del punteggio">
      <defs><clipPath id="sopra"><rect x="0" y="0" width="300" height="50"/></clipPath><clipPath id="sotto"><rect x="0" y="50" width="300" height="50"/></clipPath></defs>
      ${linee}<line x1="0" y1="50" x2="300" y2="50" class="asse"/>
      <path d="${area}" fill="${colori[0]}" clip-path="url(#sopra)" opacity="0.75"/><path d="${area}" fill="${colori[1]}" clip-path="url(#sotto)" opacity="0.75"/></svg>
    <div class="legenda-andamento piccolo"><span><i style="background:${colori[0]}"></i>${esc(A.club.nome)} avanti</span><span><i style="background:${colori[1]}"></i>${esc(B.club.nome)} avanti</span>
      <span class="tenue">massimo scarto ${massimo}</span></div></div>`;
}

// DEC73: i tiri come nella NBA, da due e da tre insieme, poi da tre e liberi, con la percentuale
const tiriSquadra = (f, t) => `${f}/${t}${t ? ` <small>${num((100 * f) / t, 0)}%</small>` : ""}`;
const VOCI_SQUADRA = [
  ["Tiri", (s) => s.t2f + s.t3f, (s) => tiriSquadra(s.t2f + s.t3f, s.t2t + s.t3t)], ["Tiri da 3", (s) => s.t3f, (s) => tiriSquadra(s.t3f, s.t3t)],
  ["Tiri liberi", (s) => s.tlf, (s) => tiriSquadra(s.tlf, s.tlt)], ["Rimbalzi", (s) => s.rimbalzi_offensivi + s.rimbalzi_difensivi],
  ["Rimbalzi offensivi", (s) => s.rimbalzi_offensivi], ["Assist", (s) => s.assist], ["Recuperi", (s) => s.recuperi],
  ["Stoppate", (s) => s.stoppate], ["Palle perse", (s) => s.palle_perse], ["Falli", (s) => s.falli],
  ["Punti in area", (s) => s.punti_area], ["Punti in contropiede", (s) => s.punti_contropiede],
  ["Punti della panchina", (s) => s.punti_panchina], ["Massimo vantaggio", (s) => s.massimo_vantaggio],
];

function barreSquadre(p, colori) {
  const [x, y] = p.squadre.map((s) => s.statistiche);
  return `<div class="carta"><h3>Statistiche di squadra</h3>${VOCI_SQUADRA.map(([nome, valore, testo = valore]) => {
    const a = valore(x), b = valore(y), tot = a + b;
    return `<div class="stat-riga"><b>${testo(x)}</b><span>${nome}</span><b>${testo(y)}</b>
      <div class="stat-barra"><div style="width:${tot ? (100 * a) / tot : 50}%;background:${colori[0]}"></div><div style="width:${tot ? (100 * b) / tot : 50}%;background:${colori[1]}"></div></div></div>`;
  }).join("")}</div>`;
}

// Cronaca: simboli per tiri, stoppate, falli, infortuni, espulsioni e cambi
const SIMBOLI = { tre: ["3", "da tre"], due: ["2", "da due"], ferro: ["↓", "al ferro"], stoppata: ["S", "stoppata"], fallo: ["F", "fallo"],
  infortunio: ["+", "infortunio"], espulsione: ["E", "espulsione"], cambio: ["⇄", "cambio"], difesa: ["D", "difesa"] };

function htmlCronaca(p, colori) {
  if (!p.cronaca) return `<div class="carta"><h3>Cronaca</h3><p class="tenue piccolo">La cronaca resta per le ultime partite della tua squadra e per tutte quelle dell'ultima giornata.</p></div>`;
  const quarti = p.periodi.length - p.supplementari;
  const nome = (n) => (n <= quarti ? `${n}° quarto` : `${n - quarti}° supplementare`);
  const per = new Map();
  for (const e of p.cronaca) {
    if (!per.has(e.periodo)) per.set(e.periodo, []);
    if (e.tipo !== "periodo") per.get(e.periodo).push(e);
  }
  const somma = [0, 0];
  const blocchi = [...per].map(([n, eventi], i, tutti) => {
    const parziale = p.parziali[n - 1] || [0, 0];
    somma[0] += parziale[0];
    somma[1] += parziale[1];
    const righe = eventi.map((e) => {
      const [s, titolo] = SIMBOLI[e.tipo] || ["·", e.tipo];
      return `<div class="evento"><span class="tempo">${esc(e.tempo)}</span><span class="segno" style="background:${colori[e.lato]}"></span>
        <span class="simbolo s-${esc(e.tipo)}" title="${esc(titolo)}">${s}</span><span>${esc(e.testo)}</span></div>`;
    }).join("");
    return `<details ${i === tutti.length - 1 ? "open" : ""}><summary>${nome(n)} · ${somma[0]}–${somma[1]}</summary>${righe}</details>`;
  }).join("");
  const legenda = Object.values(SIMBOLI).map(([s, t]) => `<span class="simbolo">${s}</span> ${t}`).join(" · ");
  return `<div class="carta"><h3>Cronaca</h3>${blocchi}<p class="tenue piccolo legenda">${legenda}</p></div>`;
}

// DEC48: il tabellino si ordina toccando una voce: la prima volta dal più alto, la seconda dal più basso; «Giocatore»
// torna all'ordine della partita (titolari prima). L'ordine vale per le due squadre e resta per le altre partite
// finché l'app è aperta.
const tiri = (x) => `${x[0]}/${x[1]}`;
const VOCI_TABELLINO = [
  ["minuti", "MIN", "minuti", (g) => Math.round(g.minuti)], ["punti", "PT", "punti", (g) => `<b>${g.punti}</b>`],
  ["tiri", "TIRI", "tiri, da due e da tre insieme", (g) => tiri(g.tiri)], ["3p", "3P", "tiri da tre", (g) => tiri(g["3p"])],
  ["tl", "TL", "tiri liberi", (g) => tiri(g.tl)], ["ro", "RO", "rimbalzi offensivi"], ["rimbalzi", "RIM", "rimbalzi"], ["assist", "AST", "assist"],
  ["recuperi", "REC", "recuperi"], ["stoppate", "STO", "stoppate"], ["palle_perse", "PP", "palle perse"], ["falli", "FAL", "falli"],
  ["piu_meno", "+/−", "più/meno", (g) => `${g.piu_meno > 0 ? "+" : ""}${g.piu_meno}`], ["valutazione", "VAL", "valutazione"],
];
let partitaAperta = null;
let ordineTabellino = null; // {voce, su}: su = dal più basso

// i tiri contano i canestri, a pari canestri prima chi ha tirato meno
const valoreTabellino = (g, voce) => (Array.isArray(g[voce]) ? g[voce][0] * 1000 - g[voce][1] : g[voce]);

function tabellino(s) {
  const o = ordineTabellino;
  const giocatori = o ? [...s.giocatori].sort((x, y) => (o.su ? 1 : -1) * (valoreTabellino(x, o.voce) - valoreTabellino(y, o.voce)))
    : s.giocatori;
  const testa = (voce, sigla, nome, cls = "") => {
    const attiva = o ? o.voce === voce : voce === "";
    const freccia = attiva && o ? (o.su ? " ▲" : " ▼") : "";
    const ordine = attiva && o ? (o.su ? "ascending" : "descending") : "none";
    return `<th class="${cls}" aria-sort="${ordine}"><button class="ordina ${attiva ? "attiva" : ""}" data-azione="ordina-tabellino" data-voce="${voce}"
      title="${voce ? `Ordina per ${nome}` : "Ordine della partita"}">${sigla}${freccia}</button></th>`;
  };
  const cella = (g, [voce, , , mostra]) => `<td class="${o && o.voce === voce ? "ordinata" : ""}">${mostra ? mostra(g) : g[voce]}</td>`;
  return `<h3>${esc(s.club.nome)}</h3><div class="scorre"><table class="tabella tabellino"><thead><tr>${testa("", "Giocatore", "", "sx fisso")}
      ${VOCI_TABELLINO.map(([voce, sigla, nome]) => testa(voce, sigla, nome)).join("")}</tr></thead><tbody>
    ${giocatori.map((g) => `<tr><td class="sx fisso"><button class="link ${g.titolare ? "titolare" : ""}" data-giocatore="${esc(g.id)}">${nomeG(g)}</button>${g.sigla ? ` <span class="tenue">${esc(g.sigla)}</span>` : ""}${g.infortunio ? ' <span class="t-rossa" title="infortunato">+</span>' : ""}${g.espulso ? ' <span class="t-rossa" title="espulso">×</span>' : ""}</td>
      ${VOCI_TABELLINO.map((v) => cella(g, v)).join("")}</tr>`).join("")}</tbody></table></div>`;
}

const htmlTabellini = (p) => `<div class="carta">${tabellino(p.squadre[0])}</div><div class="carta">${tabellino(p.squadre[1])}</div>`;

function ordinaTabellino(el) {
  const voce = el.dataset.voce;
  ordineTabellino = !voce ? null : ordineTabellino && ordineTabellino.voce === voce ? { voce, su: !ordineTabellino.su } : { voce, su: false };
  const box = $("#tabellini");
  if (!box || !partitaAperta) return;
  const spostate = [...box.querySelectorAll(".scorre")].map((x) => x.scrollLeft);   // resta dove si era scorso di lato
  box.innerHTML = htmlTabellini(partitaAperta);
  box.querySelectorAll(".scorre").forEach((x, i) => (x.scrollLeft = spostate[i] || 0));
}

function htmlPartita(p) {
  const [a, b] = p.squadre;
  const colori = [coloreClub(a.club), coloreClub(b.club)];
  const conta = (s) => (s.importanza ? etichettaImportanza(s.importanza) : "");   // DEC74
  const quarti = p.periodi.length - p.supplementari;
  const periodo = (i) => (i < quarti ? `${i + 1}°` : `TS${i - quarti + 1}`);
  const parziali = `<table class="tabella"><thead><tr><th class="sx"></th>${p.parziali.map((_, i) => `<th>${periodo(i)}</th>`).join("")}<th>Tot</th></tr></thead><tbody>
    ${[a, b].map((s, lato) => `<tr><td class="sx">${mini(s.club)}</td>${p.parziali.map((x) => `<td>${x[lato]}</td>`).join("")}<td><b>${p.punti[lato]}</b></td></tr>`).join("")}</tbody></table>`;
  return `<h2>${esc(p.titolo)}</h2>
    <div class="punteggio-grande"><div>${stemma(a.club.colori, a.club.sigla)}<span>${esc(a.club.nome)}</span>${conta(a)}</div>
      <b>${p.punti[0]}–${p.punti[1]}</b><div>${stemma(b.club.colori, b.club.sigla)}<span>${esc(b.club.nome)}</span>${conta(b)}</div></div>
    ${a.importanza ? '<p class="tenue piccolo importanza centro">Sotto i nomi, quanto contava la partita per i due tecnici.</p>' : ""}
    <div class="carta">${parziali}</div>${graficoAndamento(p, colori)}${barreSquadre(p, colori)}${htmlPiani(p)}
    <div id="tabellini">${htmlTabellini(p)}</div>
    <p class="tenue piccolo">Sottolineati i titolari. TIRI: da due e da tre insieme. Tocca una voce per ordinare i giocatori (di nuovo per l'ordine inverso), un giocatore per la sua scheda.</p>${htmlCronaca(p, colori)}`;
}

function apriPartita(chiave) {
  return chiediFoglio(`partita|${chiave}`, () => chiama("partita", { chiave }), (p) => {
    apriFoglio(htmlPartita(p));
    partitaAperta = p;
  });
}

function apriSerie(chiave) {
  return chiediFoglio(`serie|${chiave}`, () => chiama("serie", { chiave }), (s) => {
    const club = (n) => (n === s.alta.numero ? s.alta : s.bassa);
    const gare = s.gare.map((g) => rigaRisultato({ chiave: g.chiave, casa: club(g.casa), ospite: club(g.ospite), punti: g.punti,
      supplementari: g.supplementari, dettaglio: g.dettaglio })).join("");
    apriFoglio(`<h2>${esc(s.turno)}: ${esc(s.alta.nome)} – ${esc(s.bassa.nome)}</h2>
      <div class="stima-grande"><b>${s.vittorie[0]}–${s.vittorie[1]}</b><span>${s.vincente ? `passa ${esc(s.vincente.nome)}` : "serie in corso"}</span></div>
      <div class="carta"><h3>Gara per gara</h3><div class="risultati">${gare}</div></div>`);
  });
}

// Piano di allenamento: chi, quale piano e, per la nuova posizione, quale
const TESTI_PIANI = {
  crescita: "Fa crescere di più chi deve ancora crescere.",
  mantenimento: "Rallenta il declino di chi comincia a perdere valore con l'età.",
  posizione: "Insegna una posizione vicina a quella principale: serve quasi una stagione intera di lavoro.",
  tre: "Migliora il tiro da tre di chi è sotto la media della sua posizione.",
};

function apriPiano() {
  return chiediFoglio("piano", () => chiama("rosa"), (rosa) => {
    const sc = SC();
    apriFoglio(`<h2>Piano di allenamento</h2>
      <p class="tenue piccolo">Ogni piano lavora per tutta la stagione, di più con un tecnico che insegna bene la tecnica e con allenamenti intensi.
        Un piano nuovo prende il posto del vecchio. Posti: ${stato.allenamento.piani.length} di ${sc.posti_piani}.</p>
      <div class="carta">${Object.entries(sc.piani).map(([k, n]) => `<p class="piccolo"><b>${esc(n)}</b>: ${esc(TESTI_PIANI[k] || "")}</p>`).join("")}</div>
      <div class="carta"><div class="campo"><label for="p-giocatore">Giocatore</label><select id="p-giocatore">${rosa.giocatori.map((g) =>
        `<option value="${esc(g.id)}">${esc(g.nome)} (${esc(g.pos)}, ${g.eta} anni)${g.piano ? ` · ora ${esc((sc.piani[g.piano] || g.piano).toLowerCase())}` : ""}</option>`).join("")}</select></div>
      <div class="due"><div class="campo"><label for="p-tipo">Piano</label><select id="p-tipo">${Object.entries(sc.piani).map(([k, n]) => `<option value="${k}">${esc(n)}</option>`).join("")}</select></div>
        <div class="campo"><label for="p-pos">Nuova posizione</label><select id="p-pos" disabled>${opzioni.posizioni.map((p) => `<option>${p}</option>`).join("")}</select></div></div>
      <div class="bottoni"><button class="bottone" data-azione="assegna-piano">Dai il piano</button></div></div>`);
  });
}

// ------------------------------------------------------------ pezzi comuni delle schede
const vuoto = (testo) => `<div class="carta"><p class="tenue">${testo}</p></div>`;
const altriClub = () => stato.club_lega.filter((c) => c.numero !== stato.club.numero);
const nomeClub = (n) => ((stato.club_lega || []).find((c) => c.numero === n) || {}).nome || "";
const opzioniSelect = (valori, scelto, primo = null) => (primo != null ? `<option value="">${esc(primo)}</option>` : "")
  + valori.map(([v, n]) => `<option value="${esc(v)}" ${String(scelto) === String(v) ? "selected" : ""}>${esc(n)}</option>`).join("");
const chipsSezioni = (sezioni, attiva, azione) => `<div class="chips sezioni">${sezioni.map(([k, n]) =>
  `<button class="chip ${attiva === k ? "attiva" : ""}" data-azione="${azione}" data-sezione="${k}">${esc(n)}</button>`).join("")}</div>`;

// DEC109: una scelta sola tra poche voci, in una barra: [chiave, nome]
const segmenti = (voci, attiva, azione, nome) => `<div class="segmenti" role="group" aria-label="${esc(nome)}">${voci.map(([k, n]) =>
  `<button class="${attiva === k ? "attivo" : ""}" aria-pressed="${attiva === k}" data-azione="${azione}" data-voce="${k}">${esc(n)}</button>`).join("")}</div>`;

// Tabella con alcune righe visibili (da..a) e le altre dietro «Mostra tutto»
function tabellaAPezzi(testa, righe, da, a, classe = "") {
  const nascoste = (r) => (r.length ? `<tbody class="altri" hidden>${r.join("")}</tbody>` : "");
  const altre = righe.length - (a - da);
  return `<table class="tabella ${classe}">${testa}${nascoste(righe.slice(0, da))}<tbody>${righe.slice(da, a).join("")}</tbody>${nascoste(righe.slice(a))}</table>`
    + (altre > 0 ? `<button class="bottone secondario piccolo mostra-altri" data-azione="mostra-tutto">Mostra tutto (${altre})</button>` : "");
}

// ------------------------------------------------------------ Rosa
let rosaClub = null;   // il club mostrato nella scheda Rosa: null è il tuo

function apriClub(n) {
  rosaClub = n == null || n === stato.club.numero ? null : n;
  scheda = "rosa";
  lasciaFogli();
  inCima();
  disegna();
}

// DEC74: la formazione cambia con l'importanza della partita; si guarda un livello alla volta
let rosaMostrata = null, livelloRosa = "normale";
const TESTI_IMPORTANZA = {
  poco: "Più spazio alle riserve, le stelle si risparmiano.", normale: "La rotazione di sempre del tecnico.",
  importante: "Più minuti ai migliori, meno alle riserve.", decisiva: "Il quintetto più forte, con tutti i minuti che regge.",
};

function mostraLivello(k) {
  livelloRosa = k;
  $("#carta-formazione").outerHTML = cartaFormazione(rosaMostrata);
}

function cartaFormazione(r) {
  const f = r.formazioni[livelloRosa];
  if (!f) return `<div class="carta"><h3>Quintetto e rotazione</h3><p class="tenue piccolo">${r.tecnico ? "Ancora nessuna formazione." : "Senza tecnico non c'è una formazione."}</p></div>`;
  const titolari = f.rotazione.filter((x) => x.titolare);
  const riserve = f.rotazione.filter((x) => !x.titolare);
  const punti = puntiQuintetto(titolari.map((x) => x.posto));
  const inPiedi = puntiQuintetto(titolari.map((x) => x.posto), PUNTI_PROSPETTIVA).map(inProspettiva);   // DEC158
  const stime = new Map(r.giocatori.map((g) => [g.id, g.stima]));   // DEC156
  const ov = (x) => (stime.has(x.id) ? ovB(stime.get(x.id), stime.get(x.id), "stretto") : "");
  const maglia = (x, i) => {
    const [px, py] = punti[i], [vx, vy] = inPiedi[i];
    return `<button class="maglia" data-giocatore="${esc(x.id)}" style="--x:${px}%;--y:${(py / 64) * 100}%;--vx:${vx.toFixed(1)}%;--vy:${((vy / ALTO_PROSPETTIVA) * 100).toFixed(1)}%" title="${esc(x.nome)}${x.compito ? `: ${esc(x.compito)}` : ""}">
      <b>${esc(x.posto)}${x.posto !== x.pos ? ` <span>(${esc(x.pos)})</span>` : ""}</b>${pallino(x.intesa)}${R(x.id)}<span class="cognome">${esc(x.cognome)}</span><span class="sotto-maglia">${ov(x)}<small class="${x.fissati ? "tuoi" : ""}">${x.minuti}'</small></span></button>`;
  };
  const conIntesa = f.rotazione.some((x) => x.intesa != null);
  return `<div class="carta" id="carta-formazione"><h3>Quintetto e rotazione</h3>
    <p class="tenue piccolo">Quintetto ${esc(f.quintetto.toLowerCase())}${f.quintetto !== f.quintetto_tipo ? ` (di solito ${esc(f.quintetto_tipo.toLowerCase())})` : ""} · attacco ${esc(f.sistema)} · difesa ${esc(f.difesa)}. Minuti previsti secondo l'importanza della partita.</p>
    <div class="chips livelli">${Object.entries(SC().importanze).map(([k, nome]) =>
    `<button class="chip ${k === livelloRosa ? "attiva" : ""}" data-azione="livello-rosa" data-livello="${k}">${esc(nome.split(" ")[0])}</button>`).join("")}</div>
    <p class="tenue piccolo">${f.rotazione.length} uomini. ${f.tua ? "La tua rotazione: in evidenza i minuti decisi da te." : TESTI_IMPORTANZA[livelloRosa]}</p>
    <div class="mezzo-campo"><svg class="solo-piatta" viewBox="0 0 100 64" aria-hidden="true">${LINEE_CAMPO}</svg>
      <svg class="solo-3d" viewBox="0 0 100 ${ALTO_PROSPETTIVA}" aria-hidden="true">${campoSdraiato("luce-campo")}</svg>${titolari.map(maglia).join("")}</div>
    ${riserve.length ? `<div class="panchina">${riserve.map((x) => `<button class="maglia-panchina" data-giocatore="${esc(x.id)}" title="${esc(x.nome)}${x.compito ? `: ${esc(x.compito)}` : ""}">
      ${pallino(x.intesa)}<b>${esc(x.pos)}</b> ${esc(x.cognome)}${R(x.id)} ${ov(x)} <small class="${x.fissati ? "tuoi" : ""}">${x.minuti}'</small></button>`).join("")}</div>` : ""}
    ${conIntesa ? LEGENDA_INTESA : ""}
    ${rosaMostrata.utente && stato.rotazione ? `<div class="bottoni"><button class="bottone secondario" data-azione="rotazione" data-quale="${stato.rotazione.importanti && ["importante", "decisiva"].includes(livelloRosa) ? "importanti" : "tutte"}">Scegli rotazione e minuti</button>
      <button class="bottone secondario" data-azione="schemi">Schemi e gerarchie</button></div>` : ""}</div>`;
}

// ------------------------------------------------------------ DEC75: la rotazione decisa dall'utente
// Il foglio «Rotazione»: quanti uomini, chi parte, chi entra, chi resta fuori e i minuti di ognuno. Quello che resta
// libero lo decide il tecnico: a ogni cambio il motore dice come verrebbe (lettura «rotazione» con prova). Le modifiche
// valgono dopo «Salva»; la seconda rotazione, per le partite importanti, nasce come copia della prima.
let rot = null;          // {quale, uomini, ruoli, minuti, ordine, aperto, salvata, dati, seconda}
let richiestaRotazione = 0, timerRotazione = null;
const NOMI_ROTAZIONI = { tutte: "Tutte le partite", importanti: "Partite importanti" };
const MINUTI_DI_CHI_ENTRA = 10;   // i primi minuti dati a chi il tecnico non farebbe giocare
const sceltaRotazione = () => ({ uomini: rot.uomini, ruoli: rot.ruoli, minuti: rot.minuti });
const improntaRotazione = (x) => JSON.stringify([x.uomini, Object.entries(x.ruoli).sort(), Object.entries(x.minuti).sort()]);
const rotazioneCambiata = () => !!rot && (rot.seconda || improntaRotazione(rot) !== rot.salvata);

const leggiRotazione = async (quale) => prendiRotazione(quale, await chiama("rotazione", { quale }));
function prendiRotazione(quale, d) {
  rot = { quale, uomini: d.uomini, ruoli: { ...d.ruoli }, minuti: { ...d.minuti }, ordine: d.giocatori.map((g) => g.id),
    aperto: null, dati: d, partiti: d.partiti, seconda: false };
  rot.salvata = improntaRotazione(rot);
}

function apriRotazione(quale = "tutte") {
  return chiediFoglio(`rotazione|${quale}`, () => chiama("rotazione", { quale }), (d) => {
    prendiRotazione(quale, d);
    apriFoglio(`<h2 class="testa-ferma">Rotazione</h2>
      <p class="tenue piccolo">Scegli quanti giocano, chi e per quanti minuti. Quello che lasci libero lo decide il tecnico.</p>
      <div id="rotazione">${htmlRotazione()}</div>`);
  });
}

const abbandonaRotazione = () => conferma({ titolo: "Lasciare le modifiche?", testo: "Non hai ancora salvato questa rotazione.", si: "Lascia senza salvare" });

async function cambiaRotazione(quale) {
  if (quale === rot.quale || (rotazioneCambiata() && !(await abbandonaRotazione()))) return;
  try {
    await leggiRotazione(quale);
    ridisegnaRotazione();
  } catch (e) { avviso(e.message); }
}

function ridisegnaRotazione() {
  const box = $("#rotazione");
  if (box && rot) box.innerHTML = htmlRotazione();
}

// Dopo ogni cambio: la pagina si aggiorna subito, i minuti del tecnico appena il motore risponde
function provaRotazione() {
  ridisegnaRotazione();
  clearTimeout(timerRotazione);
  timerRotazione = setTimeout(async () => {
    if (!rot) return;
    const mia = ++richiestaRotazione;
    try {
      const d = await chiama("rotazione", { quale: rot.quale, prova: true, ...sceltaRotazione() });
      if (mia !== richiestaRotazione || !rot || d.quale !== rot.quale) return;
      rot.dati = d;
      ridisegnaRotazione();
    } catch (e) { avviso(e.message); }
  }, 120);
}

function rigaRotazione(g) {
  const scelta = rot.ruoli[g.id], fissati = rot.minuti[g.id], [da, a] = rot.dati.limiti.minuti;
  const fuori = scelta === "fuori" || (fissati == null && !g.previsti);
  const minuti = scelta === "fuori" ? 0 : fissati ?? g.previsti ?? 0;
  const stato_ = scelta === "fuori" ? "Fuori" : g.previsti ? (g.titolare ? `Titolare${g.posto ? ` · ${g.posto}` : ""}` : "Panchina")
    : scelta ? { titolare: "Titolare", panchina: "Panchina" }[scelta] : fissati != null ? "In rotazione" : "Non gioca";
  const fermo = g.infortunio ? "infortunato" : g.squalifica ? "squalificato" : "";
  const aperto = rot.aperto === g.id;
  const ruoli = [["", "Tecnico"], ["titolare", "Titolare"], ["panchina", "Panchina"], ["fuori", "Fuori"]];
  const nome = esc(g.nome);
  return `<div class="voce-rotazione ${fuori ? "fuori" : ""} ${aperto ? "aperta" : ""}">
    <div class="riga-rotazione">
      <button class="chi" data-azione="rot-apri" data-id="${esc(g.id)}" aria-expanded="${aperto}">${posB(g.pos)}
        <span><b>${nome}${R(g.id)}</b><small>${stato_}${scelta ? ' <i>tua scelta</i>' : ""}${fermo ? ` <em class="t-rossa">${fermo}</em>` : ""}${g.fuori_ruolo && scelta !== "fuori" ? ' <em class="t-rossa">fuori ruolo</em>' : ""}</small></span></button>
      <div class="passo"><button data-azione="rot-minuti" data-id="${esc(g.id)}" data-di="-1" aria-label="Un minuto in meno a ${nome}" ${fuori ? "disabled" : ""}>−</button>
        <output class="${fissati != null ? "tuoi" : ""}">${minuti}'</output>
        <button data-azione="rot-minuti" data-id="${esc(g.id)}" data-di="1" aria-label="Un minuto in più a ${nome}" ${minuti >= a ? "disabled" : ""}>+</button></div></div>
    ${aperto ? `<div class="scelte-rotazione">
      <div class="chips livelli">${ruoli.map(([k, n]) => `<button class="chip ${(scelta || "") === k ? "attiva" : ""}" data-azione="rot-ruolo" data-id="${esc(g.id)}" data-ruolo="${k}">${n}</button>`).join("")}</div>
      ${scelta === "fuori" ? "" : `<input type="range" min="${da}" max="${a}" value="${Math.max(da, minuti)}" data-rot-minuti="${esc(g.id)}" aria-label="Minuti di ${nome}">`}
      <div class="sotto"><span class="tenue piccolo">${g.eta} anni · stima ${stimaB(g, "stretto")} · condizione ${g.condizione}</span>
        ${fissati != null ? `<button class="link piccolo" data-azione="rot-libera" data-id="${esc(g.id)}">Minuti al tecnico</button>` : ""}
        <button class="link piccolo" data-giocatore="${esc(g.id)}">Scheda</button></div></div>` : ""}</div>`;
}

function avvisiRotazione() {
  const d = rot.dati, righe = [];
  const nomi = (xs) => xs.map((x) => esc(x.nome)).join(", ");
  if (rot.partiti.length) righe.push(`${nomi(rot.partiti)}: non ${rot.partiti.length > 1 ? "sono" : "è"} più in rosa. ${rot.partiti.length > 1 ? "I loro minuti sono" : "I suoi minuti sono"} da ridare.`);
  const inRotazione = d.giocatori.filter((g) => rot.ruoli[g.id] !== "fuori" && (rot.ruoli[g.id] || rot.minuti[g.id] != null));
  const fermi = inRotazione.filter((g) => g.infortunio || g.squalifica);
  if (fermi.length) righe.push(`${nomi(fermi)}: finché non ${fermi.length > 1 ? "possono" : "può"} giocare decide il tecnico chi ${fermi.length > 1 ? "li" : "lo"} sostituisce.`);
  const troppi = inRotazione.filter((g) => rot.minuti[g.id] > d.limiti.rischio);
  if (troppi.length) righe.push(`${nomi(troppi)}: con più di ${d.limiti.rischio} minuti di media si gioca più stanchi e gli infortuni aumentano.`);
  return righe.map((t) => `<p class="piccolo avviso-rotazione">${t}</p>`).join("");
}

function barraRotazione() {
  const totale = rot.dati.limiti.totale;
  const fissati = Object.values(rot.minuti).reduce((s, m) => s + m, 0);
  const vuota = rot.uomini == null && !Object.keys(rot.ruoli).length && !Object.keys(rot.minuti).length;
  const problema = !vuota && rot.dati.problema;
  const cambiata = rotazioneCambiata();
  return `<div class="barra-scambio barra-rotazione">
    <div class="minuti-rotazione"><span>Decisi da te <b>${fissati}'</b></span><span>${fissati > totale ? `troppi <b class="t-rossa">${fissati - totale}'</b>` : `al tecnico <b>${totale - fissati}'</b>`}</span></div>
    ${problema ? `<p class="t-rossa piccolo">${esc(problema)}.</p>` : ""}
    <div class="bottoni"><button class="bottone" data-azione="rot-salva" ${problema || !cambiata ? "disabled" : ""}>${cambiata || !rot.dati.salvate.includes(rot.quale) ? "Salva" : "Salvata"}</button>
      ${vuota ? "" : '<button class="bottone secondario" data-azione="rot-azzera">Ridai tutto al tecnico</button>'}</div></div>`;
}

function htmlRotazione() {
  const d = rot.dati, [da, a] = d.limiti.uomini;
  const estate = rot.quale === "summer";   // DEC87
  const schede = estate ? "" : `<div class="chips livelli" role="tablist">${SC().rotazioni.map((k) => `<button class="chip ${k === rot.quale ? "attiva" : ""}" role="tab"
    aria-selected="${k === rot.quale}" data-azione="rot-quale" data-quale="${k}">${NOMI_ROTAZIONI[k]}</button>`).join("")}</div>`;
  if (rot.quale === "importanti" && !d.salvate.includes("importanti") && !rot.seconda) {
    return `${schede}<div class="carta"><h3>Una rotazione a parte?</h3>
      <p class="piccolo">Nelle partite importanti e decisive ora vale la rotazione di tutte le partite${d.salvate.includes("tutte") ? "" : ", e per adesso la decide il tecnico"}. Se vuoi, preparane una apposta: parte dalla stessa e poi la cambi.</p>
      <div class="bottoni"><button class="bottone" data-azione="rot-seconda">Prepara la seconda rotazione</button></div></div>`;
  }
  const perId = Object.fromEntries(d.giocatori.map((g) => [g.id, g]));
  const righe = rot.ordine.map((id) => perId[id]).filter(Boolean).map(rigaRotazione).join("");
  const uomini = rot.uomini ?? d.previsti;
  return `${schede}
    <p class="tenue piccolo">${estate ? "Vale nelle partite di Summer League che restano. Il premio possono averlo solo quelli che ne giocano almeno 3." : rot.quale === "tutte" ? `Vale ${d.salvate.includes("importanti") ? "nelle partite poco importanti e normali" : "sempre"}. Qui la vedi in una partita normale.` : "Vale nelle partite importanti e decisive, playoff compresi. Qui la vedi in una partita importante."}
      I minuti che fissi tu restano quelli; sugli altri il tecnico si regola secondo la partita.
      ${rot.quale === "importanti" && !rot.seconda ? '<button class="link piccolo" data-azione="rot-togli">Togli la seconda rotazione</button>' : ""}</p>
    ${avvisiRotazione()}
    <div class="carta uomini-rotazione"><div><b>Uomini in rotazione</b><small class="tenue">${rot.uomini == null ? "Decide il tecnico" : "Tua scelta"}</small></div>
      <div class="passo"><button data-azione="rot-uomini" data-di="-1" aria-label="Un uomo in meno" ${uomini != null && uomini <= da ? "disabled" : ""}>−</button>
        <output class="${rot.uomini != null ? "tuoi" : ""}">${uomini ?? "–"}</output>
        <button data-azione="rot-uomini" data-di="1" aria-label="Un uomo in più" ${uomini != null && uomini >= a ? "disabled" : ""}>+</button></div>
      ${rot.uomini != null ? '<button class="link piccolo" data-azione="rot-uomini" data-di="0">Fai decidere al tecnico</button>' : ""}</div>
    <div class="carta lista-rotazione"><p class="tenue piccolo">Tocca un giocatore per scegliere se parte, entra dalla panchina o resta fuori. In evidenza i minuti decisi da te.</p>${righe}</div>
    <p class="tenue piccolo">In campo il tecnico cambia solo per infortuni, falli, stanchezza forte e partite già decise. Se il finale è punto a punto, giocano i cinque con più minuti.</p>
    ${barraRotazione()}`;
}

function minutiRotazione(id, m) {
  const [da, a] = rot.dati.limiti.minuti;
  if (m < da) {   // sotto il minimo resta fuori
    delete rot.minuti[id];
    rot.ruoli[id] = "fuori";
  } else {
    if (rot.ruoli[id] === "fuori") delete rot.ruoli[id];
    rot.minuti[id] = Math.min(a, m);
  }
}

function passoMinuti(el) {
  const g = rot.dati.giocatori.find((x) => x.id === el.dataset.id);
  const ora = rot.ruoli[g.id] === "fuori" ? 0 : rot.minuti[g.id] ?? g.previsti ?? 0;
  minutiRotazione(g.id, ora ? ora + Number(el.dataset.di) : MINUTI_DI_CHI_ENTRA);
  provaRotazione();
}

function ruoloRotazione(el) {
  const { id, ruolo } = el.dataset;
  if (ruolo) rot.ruoli[id] = ruolo;
  else delete rot.ruoli[id];
  if (ruolo === "fuori") delete rot.minuti[id];
  provaRotazione();
}

function uominiRotazione(el) {
  const di = Number(el.dataset.di), [da, a] = rot.dati.limiti.uomini;
  rot.uomini = di ? Math.max(da, Math.min(a, (rot.uomini ?? rot.dati.previsti ?? 9) + di)) : null;
  provaRotazione();
}

async function salvaRotazione() {
  const quale = rot.quale;
  try {
    stato = await chiama("scegli_rotazione", { quale, ...sceltaRotazione() });
    await leggiRotazione(quale);
    ridisegnaRotazione();
    disegna();
    avviso("Rotazione salvata", true);
  } catch (e) { avviso(e.message); }
}

function azzeraRotazione() {
  Object.assign(rot, { uomini: null, ruoli: {}, minuti: {}, partiti: [] });
  provaRotazione();
}

async function togliSeconda() {
  if (!(await conferma({ titolo: "Togliere la seconda rotazione?", testo: "Nelle partite importanti torna a valere quella di tutte le partite.", si: "Togli" }))) return;
  try {
    stato = await chiama("togli_rotazione", { quale: "importanti" });
    await leggiRotazione("importanti");
    ridisegnaRotazione();
    disegna();
  } catch (e) { avviso(e.message); }
}

// In breve, per la carta della prossima partita
function rigaRotazioneBreve() {
  const r = stato.rotazione;
  if (!r) return "";
  const una = (x) => [x.uomini != null && `${x.uomini} uomini`, x.fissati ? `minuti decisi per ${x.fissati}` : x.scelti && `${x.scelti} in campo`,
    x.fuori && `${x.fuori} fuori`].filter(Boolean).join(", ");
  const sua = (x) => (una(x) ? `la tua (${una(x)})` : "decide il tecnico");
  const testo = `${r.tutte ? sua(r.tutte) : "decide il tecnico"}${r.importanti ? `; nelle partite importanti ${sua(r.importanti)}` : ""}`;
  const chi = (k) => [...new Map(Object.values(r).flatMap((x) => x[k]).map((x) => [x.id, x.nome])).values()].map(esc).join(", ");
  const fermi = chi("fermi"), partiti = chi("partiti");
  return `<p class="piccolo riga-breve"><span>Rotazione: ${testo}.${fermi ? ` <span class="t-rossa">Oggi manca: ${fermi}.</span>` : ""}${partiti ? ` <span class="t-rossa">Non più in rosa: ${partiti}.</span>` : ""}</span>
    <button class="bottone secondario piccolo" data-azione="rotazione">Rotazione</button></p>${["prestagione", "stagione"].includes(stato.fase) ? "" : rigaSchemiBreve()}${rigaPianoBreve()}`;
}

// ------------------------------------------------------------ DEC96: piano per l'avversario
// Chi marca la loro stella, quanto raddoppiarla, a chi lasciare il tiro. Ogni tocco vale subito, per tutte le partite
// contro quel club in questa stagione; dove non si sceglie decide il tecnico.
let contromosse = null;
const RADDOPPI = { mai: "Mai", normale: "Ogni tanto", spesso: "Spesso" };

function rigaPianoBreve() {
  const c = stato.contromosse;
  if (!c || c.avversario == null) return "";
  const p = c.piano;
  const scelte = p ? [p.marcatore && `${esc(p.marcatore.cognome)} sulla stella`, p.raddoppio && `raddoppi: ${RADDOPPI[p.raddoppio].toLowerCase()}`,
    p.lasciato ? `tiro lasciato: ${esc(p.lasciato.cognome)}` : p.lasciato === "" && "nessun tiro lasciato"].filter(Boolean).join(", ") : "";
  return `<p class="piccolo riga-breve"><span>Piano per l'avversario: ${scelte || "decide il tecnico"}.</span>
    <button class="bottone secondario piccolo" data-azione="contromosse">Piano</button></p>`;
}

function apriContromosse() {
  return chiediFoglio("contromosse", () => chiama("piano"), (piano) => {
    contromosse = piano;
    if (!contromosse.club) return avviso("Il prossimo avversario non si conosce ancora");
    if (!contromosse.stella) return avviso(contromosse.problema);
    apriFoglio(`<h2>Piano per l'avversario</h2><div id="contromosse">${htmlContromosse(contromosse)}</div>`);
  });
}

const salvaContromosse = (voce, valore) => inFila(() => mandaContromosse(voce, valore));
async function mandaContromosse(voce, valore) {
  const t = contromosse.tuo, id = (x) => (x && x.id ? x.id : x);
  const args = voce ? { marcatore: id(t.marcatore), raddoppio: t.raddoppio, lasciato: id(t.lasciato), [voce]: valore } : {};
  const club = contromosse.club.numero;
  try {
    stato = await chiama("piano_avversario", { club, ...args });
    contromosse = await chiama("piano", { club_avversario: club });
    disegna();
  } catch (e) { avviso(e.message); }
  const box = $("#contromosse");
  if (box) box.innerHTML = htmlContromosse(contromosse);
}

function treTesto(t) {
  if (!t) return "nessun dato sul tiro da tre";
  if (t.percentuale == null) return "non tira da tre";
  return `${num(t.tentati)} tiri da tre a partita, ${num(t.percentuale)}%${t.scorsa ? " (stagione scorsa)" : ""}`;
}

function htmlContromosse(p) {
  const s = p.stella, t = p.tuo, x = p.tecnico, suo = esc(p.nome_tecnico);
  const chip = (voce, valore, testo, attiva) => `<button class="chip ${attiva ? "attiva" : ""}" aria-pressed="${attiva}" data-azione="contro-scegli" data-voce="${voce}" ${valore == null ? "" : `data-valore="${esc(valore)}"`}>${testo}</button>`;
  const marca = p.marcatori.find((g) => t.marcatore && g.id === t.marcatore.id);
  const riga = (g) => {
    const scelto = t.lasciato && t.lasciato.id === g.id;
    return `<div class="voce"><div class="corpo"><div class="nome">${nomeG(g)} <span class="tenue">${esc(g.pos)}, ${g.previsti} minuti</span></div>
      <div class="dett">${treTesto(g.tre)}</div></div>${!g.lasciabile ? '<span class="tenue piccolo">gioca poco</span>'
    : scelto ? '<span class="etichetta verde">libero</span>' : `<button class="bottone secondario piccolo" data-azione="contro-scegli" data-voce="lasciato" data-valore="${esc(g.id)}">Lascialo tirare</button>`}</div>`;
  };
  const gare = p.precedenti.map((g) => `<button class="link" data-partita="${esc(g.chiave)}">${g.punti[0] > g.punti[1] ? "vinta" : "persa"} ${g.punti[0]}–${g.punti[1]}</button>${g.stella != null ? ` (${esc(s.cognome)} ${punti1(g.stella)})` : ""}`).join(", ");
  return `<div class="voce">${mini(p.club)}<div class="corpo"><div class="nome">${esc(p.club.nome)}</div><div class="dett">Il piano vale per tutte le partite contro di loro in questa stagione.</div></div></div>
    ${gare ? `<p class="piccolo">Già giocate: ${gare}.</p>` : ""}
    <div class="carta"><h3>La loro stella</h3><button class="voce" data-giocatore="${esc(s.id)}"><div class="corpo"><div class="nome">${nomeG(s)}</div>
      <div class="dett">${esc(s.pos)}${s.punti != null ? ` · ${num(s.punti)} punti e ${num(s.assist)} assist a partita` : ""}</div><div class="dett">${treTesto(s.tre)}</div></div><div class="valore">${ovB(s.stima, s.stima)}<small>stima</small></div></button>
      <div class="campo"><label for="contro-marcatore">Chi la marca</label><select id="contro-marcatore" data-contro="marcatore"><option value="">Il più adatto in campo</option>
        ${p.marcatori.map((g) => `<option value="${esc(g.id)}" ${marca === g ? "selected" : ""}>${esc(g.nome)} (${esc(g.pos)}, ${esc(g.adatto)})</option>`).join("")}</select>
        <div class="tenue piccolo">Chi la marca si stanca di più. Quando riposa, tocca al più adatto tra quelli in campo.</div></div></div>
    <div class="carta"><h3>Raddoppio</h3><div class="chips">${chip("raddoppio", null, "Decide il tecnico", t.raddoppio == null)}${Object.entries(RADDOPPI).map(([k, nome]) => chip("raddoppio", k, nome, t.raddoppio === k)).join("")}</div>
      <p class="tenue piccolo">Con due uomini addosso la stella deve passare la palla. Conviene se passa male e i compagni tirano poco e male da tre; se passa bene e loro segnano${p.tre_lega != null ? ` (media della lega ${num(p.tre_lega)}%)` : ""}, si paga.</p>
      <p class="piccolo">${suo} farebbe: <b>${RADDOPPI[x.raddoppio].toLowerCase()}</b>.</p></div>
    <div class="carta"><h3>A chi lasciare il tiro</h3><div class="chips">${chip("lasciato", null, "Decide il tecnico", t.lasciato == null)}${chip("lasciato", "", "A nessuno", t.lasciato === "")}</div>
      <p class="tenue piccolo">Chi lo marca sta lontano e aiuta sugli altri quattro. Lui però tira libero e riceve più palloni: scegli uno che da tre tira poco e male.</p>
      <div class="lista">${p.compagni.map(riga).join("")}</div>
      <p class="piccolo">${suo} lascerebbe tirare: <b>${x.lasciato ? esc(x.lasciato.nome) : "nessuno"}</b>.</p></div>
    <p class="tenue piccolo">Più il tecnico è bravo a preparare le partite, più i suoi consigli sono giusti.</p>
    ${t.marcatore || t.raddoppio != null || t.lasciato != null ? '<div class="bottoni"><button class="bottone secondario" data-azione="contro-togli">Fai decidere tutto al tecnico</button></div>' : ""}`;
}

// Pagina di una partita: che cosa avevano preparato i due tecnici e com'è andata
function htmlPiani(p) {
  if (!p.squadre.every((s) => s.piano)) return "";
  const cerca = (lato, id) => p.squadre[lato].giocatori.find((g) => g.id === id);
  return `<div class="carta"><h3>I piani</h3>${p.squadre.map((s, lato) => {
    const x = s.piano, stella = cerca(1 - lato, x.stella.id), libero = x.lasciato && cerca(1 - lato, x.lasciato.id);
    const n = s.statistiche.raddoppi;
    return `<p class="piccolo"><b>${esc(s.club.nome)}</b> su ${esc(x.stella.nome)}${stella ? ` (${punti1(stella.punti)})` : ""}: ${x.marcatore ? `lo marcava ${esc(x.marcatore.nome)}` : "lo marcava il più adatto in campo"}, ${n ? `${n} ${n === 1 ? "raddoppio" : "raddoppi"}` : "nessun raddoppio"}.
      ${libero ? `Tiro lasciato: ${esc(x.lasciato.nome)}, ${tiri(libero["3p"])} da tre, ${punti1(libero.punti)}.` : "Nessun tiro lasciato."}</p>`;
  }).join("")}</div>`;
}

// ------------------------------------------------------------ DEC91, DEC92: schemi e gerarchie
// Il foglio ha quattro schede: attacco, difesa, gerarchie e situazioni (DEC97). Ogni tocco vale subito, dalla prossima partita.
let sch = null;          // {quale, dati}
const SCHEDE_SCHEMI = { attacco: "Attacco", difesa: "Difesa", gerarchie: "Gerarchie", situazioni: "Situazioni" };
const COLORI_ADATTO = { 5: "verde", 4: "verde", 3: "", 2: "gialla", 1: "rossa" };
const VOCI_GERARCHIE = { prima: "Prima scelta", seconda: "Seconda scelta", terza: "Terza scelta", regia: "Porta palla", finale: "Tira nel finale" };
const adattoB = (x) => (x.adatto ? `<span class="etichetta ${COLORI_ADATTO[x.grado]}">${esc(x.adatto)}</span>` : "");
const schemiInBreve = (s) => `in attacco ${esc(s.attacco.nome)}, in difesa ${esc(s.difesa.nome)}`;

function rigaSchemiBreve() {
  const s = stato.schemi;
  if (!s) return "";
  return `<p class="piccolo riga-breve"><span>Schemi: ${schemiInBreve(s)}.</span>
    <button class="bottone secondario piccolo" data-azione="schemi">Schemi</button></p>`;
}

function cartaSchemi() {
  const s = stato.schemi;
  if (!s) return "";
  const riga = (voce) => `<div class="voce"><div class="corpo"><div class="nome">${esc(s[voce].nome)}</div>
      <div class="dett">${SCHEDE_SCHEMI[voce]} · ${s[voce].tuo ? "l'hai chiesto tu" : "scelto dal tecnico"}</div></div>
      <div class="valore">${s[voce].assimilato}%<small>assimilato</small></div></div>`;
  const g = Object.entries(s.gerarchie).map(([k, x]) => `${VOCI_GERARCHIE[k].toLowerCase()} ${esc(x.cognome)}`);
  return `<div class="carta"><h3>Schemi e gerarchie</h3><div class="lista">${riga("attacco")}${riga("difesa")}</div>
    <p class="tenue piccolo">${g.length ? `Gerarchie in attacco: ${g.join(", ")}.` : "Gerarchie in attacco: nessuna, i tiri si dividono da soli."}${s.studio ? ` Il tecnico studia: ${esc(s.studio)}.` : ""}</p>
    <div class="bottoni"><button class="bottone secondario" data-azione="schemi">Scegli schemi e gerarchie</button></div></div>`;
}

function apriSchemi(quale = "attacco") {
  return chiediFoglio("schemi", () => chiama("schemi"), (dati) => {
    sch = { quale, dati };
    apriFoglio(`<h2>Schemi e gerarchie</h2><div id="schemi">${htmlSchemi()}</div>`);
  });
}

function ridisegnaSchemi() {
  const box = $("#schemi");
  if (box && sch) box.innerHTML = htmlSchemi();
}

// Una scelta: si salva, poi si rileggono la pagina e l'Ufficio sotto
async function salvaSchemi(cmd, args, testo) {
  try {
    stato = await chiama(cmd, args);
    sch.dati = await chiama("schemi");
    disegna();
    if (testo) avviso(testo, true);
  } catch (e) { avviso(e.message); }
  ridisegnaSchemi();
}

function rigaSchema(x, d) {
  const conosce = x.padronanza != null, usa = d.in_uso === x.nome, studia = sch.dati.studio && sch.dati.studio.nome === x.nome;
  const bottone = conosce
    ? usa ? `<span class="etichetta verde">in uso</span>` : `<button class="bottone secondario piccolo" data-azione="sch-usa" data-nome="${esc(x.nome)}">Usa</button>`
    : !sch.dati.tecnico ? "" : studia ? '<button class="bottone secondario piccolo" data-azione="sch-studia">Smetti</button>'
      : `<button class="bottone secondario piccolo" data-azione="sch-studia" data-nome="${esc(x.nome)}">Fagli studiare</button>`;
  return `<div class="schema ${usa ? "usato" : ""}"><div class="testa-schema"><div><b>${esc(x.nome)}</b>
      <span class="etichette">${adattoB(x)}${x.casa ? '<span class="etichetta">il suo preferito</span>' : ""}</span></div>${bottone}</div>
    <p class="tenue piccolo">${esc(x.testo)} Per farlo bene: ${esc(x.serve)}.</p>
    ${conosce ? `<div class="aree">${barraValore("Il tecnico", x.padronanza)}${barraValore("La squadra", x.assimilato)}</div>`
    : `<p class="piccolo">${studia ? `Lo sta studiando: ancora ${giornate1(x.giornate)}.` : `Il tecnico non lo conosce${x.giornate ? `: lo impara in ${giornate1(x.giornate)}` : ""}.`}</p>`}</div>`;
}

function htmlSchemi() {
  const s = sch.dati, q = sch.quale;
  const schede = `<div class="chips livelli" role="tablist">${Object.entries(SCHEDE_SCHEMI).map(([k, nome]) => `<button class="chip ${k === q ? "attiva" : ""}" role="tab"
    aria-selected="${k === q}" data-azione="sch-quale" data-quale="${k}">${nome}</button>`).join("")}</div>`;
  if (q === "gerarchie") return schede + htmlGerarchie(s);
  if (q === "situazioni") return schede + htmlSituazioni(s);
  const d = s[q];
  return `${schede}
    <p class="tenue piccolo">Scegli tra ${q === "attacco" ? "gli attacchi" : "le difese"} che ${esc(s.nome_tecnico)} conosce. Con uno schema nuovo all'inizio si gioca un po' peggio: la squadra lo impara partita dopo partita.
      Il giudizio («adatto», «poco adatto»…) dice quanto i tuoi giocatori hanno quello che serve, rispetto agli altri club; le barre, quanto lo sanno il tecnico e la squadra.</p>
    <div class="carta uomini-rotazione"><div><b>${d.voluto ? "Hai scelto tu" : "Decide il tecnico"}</b><small class="tenue">${d.voluto ? `Il tecnico userebbe ${esc(d.del_tecnico)}` : "Sceglie a inizio e a metà stagione"}</small></div>
      ${d.voluto ? '<button class="bottone secondario piccolo" data-azione="sch-usa">Fai decidere a lui</button>' : ""}</div>
    <div class="carta">${d.schemi.map((x) => rigaSchema(x, d)).join("")}</div>
    <p class="tenue piccolo">Il tecnico può studiare uno schema alla volta. Se cambi tecnico si riparte dai suoi.</p>`;
}

function htmlGerarchie(s) {
  const scelto = (k) => (s.gerarchie[k] ? s.gerarchie[k].id : "");
  const campo = (k, vuoto) => `<div class="campo"><label for="ger-${k}">${VOCI_GERARCHIE[k]}</label><select id="ger-${k}" data-gerarchia="${k}">
    <option value="">${vuoto}</option>${s.giocatori.map((g) => `<option value="${esc(g.id)}" ${scelto(k) === g.id ? "selected" : ""}>${esc(g.nome)} (${esc(g.pos)}, ${g.stima}${g.punti != null ? `, ${num(g.punti)} punti` : ""})</option>`).join("")}</select></div>`;
  return `<p class="tenue piccolo">Decidi a chi vanno i palloni. Chi ha più tiri segna di più, ma trova difese più attente: se sono davvero i più bravi non ci perdi, altrimenti la squadra segna meno.</p>
    <div class="carta"><h3>Chi attacca</h3>${campo("prima", "Nessuna: si dividono da soli")}${campo("seconda", "Nessuna")}${campo("terza", "Nessuna")}
      <p class="tenue piccolo">Essere una scelta fa piacere. Se uno dei tuoi due migliori non ha nessun compito, ci resta male.</p></div>
    <div class="carta"><h3>Compiti</h3>${campo("regia", "Decide il gioco")}${campo("finale", "I due migliori in campo")}
      <p class="tenue piccolo">Chi porta palla gioca più pick and roll e fa più passaggi: scegli uno che lo sa fare. Chi tira nel finale è in campo e ha più palloni quando la partita è punto a punto.</p></div>
    ${Object.keys(s.gerarchie).length ? '<div class="bottoni"><button class="bottone secondario" data-azione="ger-togli">Togli tutte le gerarchie</button></div>' : ""}`;
}

const PRESSING_SCELTE = { no: "Mai", tecnico: "Decide il tecnico", si: "Sempre" };
const ZONA_SCELTE = { mai: "Mai", tecnico: "Decide il tecnico", presto: "Appena si può" };

function htmlSituazioni(s) {
  const x = s.situazioni, scelti = x.finale.map((g) => g.id), tecnico = esc(s.nome_tecnico);
  const chips = (voce, scelte) => `<div class="chips">${Object.entries(scelte).map(([k, nome]) => `<button class="chip ${x[voce] === k ? "attiva" : ""}" aria-pressed="${x[voce] === k}"
    data-azione="sit-scegli" data-voce="${voce}" data-valore="${k}">${nome}</button>`).join("")}</div>`;
  const ignota = (voce, nome) => (x.conosce[voce] ? "" : `<p class="piccolo t-rossa">${tecnico} non conosce ${nome}: la squadra la farebbe peggio.</p>`);
  return `<div class="carta"><h3>Quintetto del finale</h3>
      <p class="tenue piccolo">Chi vuoi in campo negli ultimi 4 minuti, se la partita è punto a punto (fino a 10 punti di scarto). Scegline fino a cinque: gli altri posti vanno a chi gioca di più.</p>
      <div class="chips">${s.giocatori.map((g) => `<button class="chip ${scelti.includes(g.id) ? "attiva" : ""}" aria-pressed="${scelti.includes(g.id)}" data-azione="sit-finale" data-id="${esc(g.id)}">${esc(g.cognome)} <small>${esc(g.pos)}</small></button>`).join("")}</div>
      <p class="piccolo">${scelti.length ? `Scelti ${scelti.length} su 5.` : "Decide il tecnico."}</p></div>
    <div class="carta"><h3>Pressing quando sei sotto</h3>${chips("pressing", PRESSING_SCELTE)}
      <p class="tenue piccolo">Negli ultimi 7 minuti, sotto di 6 punti o più, la squadra pressa a tutto campo finché non ricuce. Si recuperano più palloni e si gioca più in fretta, ma ci si stanca e si fanno più falli. Il tecnico lo usa solo se lo conosce.</p>${ignota("pressing", "la difesa a tutto campo")}</div>
    <div class="carta"><h3>Zona a partita in corso</h3>${chips("zona", ZONA_SCELTE)}
      <p class="tenue piccolo">Se gli avversari sbagliano da tre, conviene chiudere l'area. Un tecnico che legge bene le partite lo fa all'intervallo, se conosce la zona; con «${ZONA_SCELTE.presto}» la squadra ci prova alla fine di ogni quarto.</p>${ignota("zona", "la zona")}</div>
    ${scelti.length || x.pressing !== "tecnico" || x.zona !== "tecnico" ? '<div class="bottoni"><button class="bottone secondario" data-azione="sit-togli">Fai decidere tutto al tecnico</button></div>' : ""}`;
}

// Le tre scelte partono in fila (inFila) e si calcolano quando tocca a loro, sugli ultimi dati salvati
function cambiaSituazione(nuovo) {
  const x = sch.dati.situazioni;
  return salvaSchemi("scegli_situazioni", { finale: x.finale.map((g) => g.id), pressing: x.pressing, zona: x.zona, ...nuovo });
}

function cambiaFinale(id) {
  const ora = sch.dati.situazioni.finale.map((g) => g.id);
  if (!ora.includes(id) && ora.length >= 5) return avviso("Nel finale giocano in cinque: prima togline uno");
  return cambiaSituazione({ finale: ora.includes(id) ? ora.filter((x) => x !== id) : [...ora, id] });
}

// Prima, seconda e terza scelta restano in fila e senza doppioni: chi si sposta lascia il posto di prima
function cambiaGerarchia(voce, id) {
  const ora = Object.fromEntries(Object.entries(sch.dati.gerarchie).map(([k, x]) => [k, x.id]));
  const fila = ["prima", "seconda", "terza"];
  if (fila.includes(voce)) {
    const posti = fila.map((k) => ora[k] || null), i = fila.indexOf(voce), prima = posti.indexOf(id);
    if (id && prima >= 0) posti[prima] = posti[i];
    posti[i] = id || null;
    const pieni = posti.filter(Boolean);
    fila.forEach((k, n) => { ora[k] = pieni[n] || null; });
  } else ora[voce] = id || null;
  return salvaSchemi("scegli_gerarchie", ora);
}

function usaSchema(quale, nome) {
  const args = { attacco: sch.dati.attacco.voluto, difesa: sch.dati.difesa.voluto };
  args[quale] = nome || null;
  return salvaSchemi("scegli_schemi", args, nome ? `${nome}: dalla prossima partita` : "Decide il tecnico");
}

function cartaStaffDi(r) {
  const persone = Object.entries(SC().ruoli_staff).map(([ruolo, nome]) => {
    const p = r.staff[ruolo];
    return `<div class="voce"><div class="corpo"><div class="nome">${esc(nome)}: ${p ? esc(p.nome) : "nessuno"}</div>
      ${p ? `<div class="dett">${p.eta} anni${p.specialita ? ` · ${esc(p.specialita)}` : ""}</div>` : ""}</div>${p ? `<div class="valore">${num(p.indice)}<small>indice</small></div>` : ""}</div>`;
  }).join("");
  const t = r.tecnico;
  return `<div class="carta"><h3>Tecnico e staff</h3><div class="lista">
    ${t ? `<button class="voce" data-tecnico="${esc(t.id)}"><div class="corpo"><div class="nome">Tecnico: ${esc(t.nome)} ${fasciaB(t.fascia)}</div>
      <div class="dett">${t.eta} anni${t.contratto ? ` · ancora ${stagioni(t.contratto.anni)}` : ""}</div></div><div class="valore">${num(t.indice)}<small>indice</small></div></button>`
      : '<div class="voce"><div class="corpo"><div class="nome">Tecnico: nessuno</div></div></div>'}${persone}</div></div>`;
}

// DEC154, DEC155: dalla Rosa alle statistiche dei giocatori e alle partite di quel club
function vaiStatistiche(club) {
  sceltaGiocatori = { ...PRIMI_GIOCATORI(), club: club === stato.club.numero ? null : club };
  scheda = "lega";
  sezioneLega = "giocatori";
  inCima();
  disegna();
}
function vaiRisultati(club) {
  clubRisultati = club;
  scheda = "lega";
  sezioneLega = "risultati";
  inCima();
  disegna();
}

async function vistaRosa(v, mio) {
  const menu = menuOrdine("rosa", ["posizione", ...SC().ordini], { stipendio: "Stipendio" });
  const { ordine, stagione } = ordineRosa;
  const r = await chiama("rosa", { ...(rosaClub == null ? {} : { club: rosaClub }), ...(ordine === "posizione" ? {} : { ordine, stagione }) });
  if (mio !== giro) return;
  rosaMostrata = r;
  const k = r.club, tuo = r.utente;
  const record = r.record ? ` · ${r.record[0]}-${r.record[1]}${r.posizione ? `, ${r.posizione}°` : ""}` : "";
  const club = stato.club_lega.map((c) => [c.numero, c.numero === stato.club.numero ? `${c.nome} (il tuo)` : c.nome]);
  const anni = [...new Set(r.scelte.map((x) => x.anno))].sort((a, b) => a - b);
  const scelte = r.scelte.length ? `<div class="carta"><h3>Scelte del draft</h3>${anni.map((a) => `<p class="piccolo"><b>Stagione ${a}</b>: ${r.scelte
    .filter((x) => x.anno === a).map((x) => esc(x.corto || x.nome) + (x.impegnata ? " <span class=\"tenue\">(impegnata)</span>" : "")).join(", ")}</p>`).join("")}</div>` : "";
  const nota = (g) => [costoGiocatore(g), g.partite && !r.stagione ? `${partite1(g.partite)}, ${num(g.punti)} punti` : ""]
    .filter(Boolean).map((t) => ` · ${t}`).join("");
  posa(v, `<div class="carta ${tuo ? "in-evidenza" : ""}"><div class="voce">${stemma(k.colori, k.sigla)}
      <div class="corpo"><div class="nome">${esc(k.nome)}</div><div class="dett">${giocatori(r.giocatori.length)}${record} · monte ${cr(r.monte)}${r.tetto != null ? ` su ${cr(r.tetto)}` : ""}</div></div></div>
      <select id="rosa-club" aria-label="Guarda la rosa di un club">${opzioniSelect(club, k.numero)}</select>
      ${testoProgetto(r.progetto)}
      ${!tuo && stato.scambi ? `<div class="bottoni"><button class="bottone" data-azione="scambio" data-club="${k.numero}">Proponi uno scambio</button>
        <button class="bottone secondario" data-azione="che-cosa-volete" data-club="${k.numero}">Che cosa volete per lui?</button></div>` : ""}
      ${r.record && r.record[0] + r.record[1] ? `<div class="bottoni"><button class="bottone secondario piccolo" data-azione="giocatori-di" data-club="${k.numero}">Statistiche</button>
        <button class="bottone secondario piccolo" data-azione="risultati-di" data-club="${k.numero}">Partite giocate</button></div>` : ""}
      ${!tuo ? `<div class="bottoni"><button class="bottone secondario piccolo" data-azione="rosa-mia">Torna alla tua rosa</button></div>` : ""}</div>
    ${cartaFormazione(r)}
    <div class="carta"><h3>Giocatori</h3>${menu}${notaOrdine(r) || '<p class="tenue piccolo">Tocca un giocatore per la sua scheda. <button class="link" data-azione="guida" data-capitolo="colori">Che cosa dicono i colori</button></p>'}
      <div class="lista">${r.giocatori.map((g) => voceInOrdine(r, g, nota(g))).join("")}</div></div>
    ${gruppo(tuo ? "Il tuo club" : "Il club", [tendina("ruoli", contaRuoli(r.ruoli, r.giocatori.length, "Ruoli", r.rosa_massima), Object.entries(r.ruoli).map(([k, n]) => `${n} ${k[0]}`).join(" · "), { titolo: "Ruoli" }),
    tendina("giovani", cartaGiovani(r.giovani, r.posti_giovani, tuo), `${(r.giovani || []).length} su ${r.posti_giovani}`, { titolo: "Posti per i giovani" }),
    tendina("scelte", scelte, `${r.scelte.length} ${r.scelte.length === 1 ? "scelta" : "scelte"}`),
    tendina("staff-club", cartaStaffDi(r), r.tecnico ? esc(r.tecnico.nome) : "nessun tecnico"),
    tendina("rivali", cartaRivali(r), r.rivali.length ? esc(r.rivali[0].club.nome) : "nessuno")])}`);
}

// DEC80: che cosa cerca negli scambi un club del computer
const PROGETTI = {
  contende: ["Punta al titolo", "cerca chi serve subito e valuta meno giovani e scelte"],
  ricostruisce: ["Ricostruisce", "cerca giovani e scelte e cede più volentieri i veterani"],
  equilibrio: ["In equilibrio", "pesa insieme il presente e il futuro"],
};
const testoProgetto = (p) => (PROGETTI[p] ? `<p class="tenue piccolo"><b>${PROGETTI[p][0]}</b>: negli scambi ${PROGETTI[p][1]}.</p>` : "");

// ------------------------------------------------------------ scambi: il foglio della proposta
// DEC52: in alto la risposta del club, se ha detto no, e cosa cambia con lo scambio; sotto, a schede, chi dai e chi
// chiedi, con un filtro per ruolo; in fondo una barra fissa con gli scelti e «Proponi», che apre il riepilogo
let scambio = { club: null, dai: [], ricevi: [], crDai: "", crRicevi: "" };
let scambioRose = null;      // {club, noi, loro}: le due rose del foglio, lette quando si apre
let richiestaScambio = 0;
let latoScambio = "ricevi";  // la scheda aperta: «dai» o «ricevi»
let ruoloScambio = "";       // il filtro della scheda: "" tutti, un ruolo o «scelte»
let anteprimaScambio = null; // l'ultima anteprima del motore (per la barra, il riepilogo e la risposta)
let rispostaScambio = null;  // l'ultimo no: {club, motivo, dai, ricevi} con gli elementi proposti
// DEC78: la proposta ricevuta da cui parte una controproposta: {tipo: "ricevuta" o "contro", club, dai, ricevi}
let partenzaScambio = null;
let schedaDaRifare = false;  // la scheda aperta va ridisegnata, non solo le cifre
const crediti = (t) => Math.max(0, Number(String(t || "").trim().replace(",", ".")) || 0);
// DEC78: crediti a passi di 0,5, da una parte sola e mai più di quelli che il club può spendere
const PASSO_CREDITI = 0.5;
const CAMPO_CREDITI = { dai: "crDai", ricevi: "crRicevi" };
const creditiMassimi = (lato) => (anteprimaScambio ? anteprimaScambio.crediti_massimi[lato === "dai" ? 0 : 1] : Infinity);
const creditiScambio = (lato) => Math.min(Math.round(crediti(scambio[CAMPO_CREDITI[lato]]) / PASSO_CREDITI) * PASSO_CREDITI, creditiMassimi(lato));
const testoCrediti = (lato) => (creditiScambio(lato) > 0 ? cr(creditiScambio(lato)) : "");
const conCrediti = (lato) => [...scambio[lato], ...(creditiScambio(lato) > 0 ? [`CR${creditiScambio(lato)}`] : [])];
const elementiScambio = () => ({ dai: conCrediti("dai"), ricevi: conCrediti("ricevi") });

function impostaCrediti(lato, testo) {
  scambio[CAMPO_CREDITI[lato]] = testo;
  if (crediti(testo) > 0) scambio[CAMPO_CREDITI[lato === "dai" ? "ricevi" : "dai"]] = "";
}

// I bottoni − e + accanto al campo
function passoCrediti(el) {
  const lato = el.dataset.lato;
  const nuovo = Math.max(0, creditiScambio(lato) + Number(el.dataset.di) * PASSO_CREDITI);
  impostaCrediti(lato, nuovo > 0 ? cr(nuovo) : "");
  $(`#sc-cr-${lato}`).value = testoCrediti(lato);
  clearTimeout(timerCrediti);
  caricaScambio(true);
}

function campoCrediti(lato, nome) {
  const massimo = creditiMassimi(lato), valore = creditiScambio(lato), chi = lato === "dai";
  if (massimo <= 0) {
    return `<p class="tenue piccolo">${chi ? `Crediti: adesso non ne hai da dare, ${stato.scambi && stato.scambi.stagione
      ? "la cassa si riempie in estate" : "quelli in cassa servono per tecnico e staff"}.` : `Crediti: adesso ${nome} non ne ha da dare.`}</p>`;
  }
  return `<div class="campo"><label for="sc-cr-${lato}">${chi ? "Crediti che dai" : "Crediti che chiedi"}</label>
      <div class="passo passo-crediti"><button data-azione="scambio-crediti" data-lato="${lato}" data-di="-1" aria-label="Mezzo credito in meno" ${valore <= 0 ? "disabled" : ""}>−</button>
        <input id="sc-cr-${lato}" data-crediti="${lato}" inputmode="decimal" autocomplete="off" placeholder="0" value="${esc(scambio[CAMPO_CREDITI[lato]])}">
        <button data-azione="scambio-crediti" data-lato="${lato}" data-di="1" aria-label="Mezzo credito in più" ${valore >= massimo ? "disabled" : ""}>+</button></div>
      <span class="tenue piccolo">${chi ? "Puoi darne" : `${nome} può darne`} fino a ${cr(massimo)}, a passi di 0,5.</span></div>`;
}
const NOMI_RUOLI = { Guardia: ["guardia", "guardie"], Ala: ["ala", "ali"], Centro: ["centro", "centri"] };
const ruoloN = (r, n) => `${n} ${(NOMI_RUOLI[r] || [r.toLowerCase(), r.toLowerCase()])[n === 1 ? 0 : 1]}`;
const noN = (n) => (n === 1 ? "un no già detto" : `${n} no già detti`);
// DEC55: proposte senza limite, ma ogni no rende il club un po' più esigente
const testoRifiuti = (a, nome) => (a.rifiuti
  ? `${nome} ti ha già detto no ${a.rifiuti === 1 ? "una volta" : `${a.rifiuti} volte`}: per dire sì ora vuole guadagnarci ${cr(a.rialzo * a.rifiuti)} punti di forza in più.`
  : `puoi riprovare quanto vuoi, ma ogni no rende ${nome} un po' più esigente.`);

function azzeraScambio(club = null) {
  scambio = { club, dai: [], ricevi: [], crDai: "", crRicevi: "" };
  scambioRose = null;
  anteprimaScambio = null;
  rispostaScambio = null;
  partenzaScambio = null;
}

// Gli elementi di una proposta (con i crediti a parte) come scambio in preparazione
function riempiScambio(p) {
  const soldi = (xs) => { const x = xs.find((y) => y.tipo === "crediti"); return x ? cr(x.importo) : ""; };
  const altri = (xs) => xs.filter((x) => x.tipo !== "crediti").map((x) => x.id);
  scambio = { club: scambio.club, dai: altri(p.dai), ricevi: altri(p.ricevi), crDai: soldi(p.dai), crRicevi: soldi(p.ricevi) };
}

// DEC78: risponde a una proposta ricevuta (data-indice) o alla controproposta di un club (data-club) partendo dai suoi
// elementi. Dal foglio dello scambio resta nello stesso foglio.
function controproponi(el) {
  const f = stato.scambi;
  if (!f) return avviso("La finestra degli scambi è chiusa");
  const ricevuta = el.dataset.indice != null;
  const p = ricevuta ? f.ricevute[Number(el.dataset.indice)] : f.controproposte.find((x) => x.club.numero === Number(el.dataset.club));
  if (!p) return avviso("La proposta non c'è più");
  const club = p.club.numero, memoria = memoriaFogli();
  azzeraScambio(club);
  riempiScambio(p);
  const partenza = { tipo: ricevuta ? "ricevuta" : "contro", club, dai: p.dai, ricevi: p.ricevi };
  if (!nelFoglio("#scambio")) return apriScambio(club, [], partenza, memoria);
  partenzaScambio = partenza;
  latoScambio = "ricevi";
  ruoloScambio = "";
  caricaScambio();
  $(".foglio-corpo").scrollTop = 0;
}

function opzioniClubScambio(club, esclusi = []) {
  const f = stato.scambi;
  const altri = stato.club_lega.filter((c) => c.numero !== stato.club.numero && !esclusi.includes(c.numero))
    .map((c) => [c.numero, f.rifiuti[c.numero] ? `${c.nome} · ${noN(f.rifiuti[c.numero])}` : c.nome]);
  return opzioniSelect(altri, club ?? "", "Scegli un club");
}

function apriScambio(club = scambio.club, ricevi = [], partenza = null, memoria = memoriaFogli()) {
  if (!stato.scambi) return avviso("La finestra degli scambi è chiusa");
  if (club !== scambio.club || (partenzaScambio && !partenza)) azzeraScambio(club);   // una controproposta lasciata a metà non resta
  partenzaScambio = partenza;
  anteprimaScambio = null;
  for (const id of ricevi) if (!scambio.ricevi.includes(id)) scambio.ricevi.push(id);
  scambioRose = null;
  latoScambio = scambio.ricevi.length && !partenza ? "dai" : "ricevi";   // chi parte da un giocatore sceglie poi cosa dare
  ruoloScambio = "";
  apriFoglio(partenza ? `<h2>Controproposta a ${esc(nomeClub(club))}</h2><div id="scambio"></div>` : `<h2>Proponi uno scambio</h2>
    <p class="tenue piccolo">Il club risponde secondo le sue stime: accetta se ci guadagna. I contratti passano come sono; se rifiuta, può farti una controproposta.</p>
    <div class="campo"><label for="sc-club">Con</label><select id="sc-club">${opzioniClubScambio(club)}</select>
      <button class="link piccolo" data-azione="apri-tavolo">Aggiungi un altro club</button></div>
    <div id="scambio"></div>`, memoria);
  caricaScambio();
}

// Dal menu «Con»: lo stesso foglio, con l'altro club
function cambiaClubScambio(club) {
  azzeraScambio(club);
  latoScambio = "ricevi";
  ruoloScambio = "";
  $("#scambio").innerHTML = "";
  caricaScambio();
}

function voceScambio(g, lato, scelti = scambio[lato], azione = "scambio-tocca") {
  const scelto = scelti.includes(g.id);
  return `<button class="voce ${scelto ? "scelta" : ""}" data-azione="${azione}" data-lato="${lato}" data-id="${esc(g.id)}">${posB(g.pos)}
    <div class="corpo"><div class="nome">${scelto ? "✓ " : ""}${nomeG(g)} ${fasciaB(g.fascia)}</div>
      <div class="dett">${g.eta} anni · ${costoGiocatore(g)}</div>${g.somma ? `
      <div class="dett">Stipendio sommabile ${esc(g.somma)}</div>` : ""}</div>
    <div class="valore">${stimaB(g)}<small>stima</small></div></button>`;
}

// DEC57-DEC58: le scelte dei 7 draft, divise per draft, con il numero di scelta atteso; quelle impegnate da una
// protezione non si scambiano. Nel filtro «Scelte», sotto, le altre forme: la scelta protetta, la migliore o la
// peggiore di due, il diritto di scambio (LEG162, LEG163).
const POI_SCELTA = [
  ["L", "passa l'anno dopo, senza protezione"],
  ["S", "passa l'anno dopo con la stessa protezione (fino a 3 volte, poi diventa la sua del 2° giro)"],
  ["G", "diventa la sua scelta del 2° giro dello stesso draft"],
  ["E", "niente: il debito si estingue"],
];

function dettSceltaScambio(x) {
  const parti = [];
  if (x.numero) parti.push(`scelta n° ${x.numero} di questo draft`);
  else if (x.attesa != null) parti.push(`scelta n° ${num(x.attesa)} attesa`);
  if (x.protezione) parti.push(`se esce tra le prime ${x.protezione} resta al club: ${(POI_SCELTA.find(([k]) => k === x.poi) || [, ""])[1]}`);
  if (x.quale) parti.push(`decide il numero di scelta delle due`);
  if (x.impegnata) parti.push(`non si scambia: ${x.impegnata}`);
  return parti.join(" · ");
}

function voceSceltaScambio(x, lato, scelti = scambio[lato], azione = "scambio-tocca") {
  const scelto = scelti.includes(x.id);
  return `<button class="voce ${scelto ? "scelta" : ""}" data-azione="${azione}" data-lato="${lato}" data-id="${esc(x.id)}" ${x.impegnata ? "disabled" : ""}><span class="pos">${x.giro}°</span>
    <div class="corpo"><div class="nome">${scelto ? "✓ " : ""}${esc(maiuscola(x.corto || x.nome))}</div><div class="dett">${esc(dettSceltaScambio(x))}</div></div></button>`;
}

function scelteScambio(rosa, lato, scelti = scambio[lato], azione = "scambio-tocca") {
  const anni = [...new Set(rosa.scelte.map((x) => x.anno))].sort((a, b) => a - b);
  return anni.map((a) => `<div class="gruppo-scelte">Draft della stagione ${a}</div>`
    + rosa.scelte.filter((x) => x.anno === a).map((x) => voceSceltaScambio(x, lato, scelti, azione)).join(""));
}

// In cima al filtro «Scelte»: si può cedere anche una scelta protetta, la migliore o la peggiore di due, un diritto
const FORME_SCELTE = [["protetta", "Scelta protetta"], ["coppia", "Migliore o peggiore di due"], ["diritto", "Diritto di scambio"]];
const scorciatoieForme = () => `<p class="tenue piccolo">Tocca una scelta per darla così com'è, oppure:</p>
  <div class="chips">${FORME_SCELTE.map(([k, n]) => `<button class="chip" data-azione="vai-forma" data-forma="${k}">${n}</button>`).join("")}</div>`;

// Le altre forme, per chi cede nella scheda aperta: le sue scelte semplici non impegnate. Se una non si può fare, dice perché
function altreFormeScelte(lato) {
  const { noi, loro } = scambioRose;
  const mia = lato === "dai";
  const chi = mia ? noi : loro, altro = mia ? loro : noi;
  const libere = (r) => r.scelte.filter((x) => x.tipo === "scelta" && x.semplice && !x.impegnata && !x.numero);   // LEG296: a lotteria fatta solo così com'è
  const n = stato.club_lega.length;
  const loroNome = esc(loro.club.nome);
  const forme = [];
  const aggiungi = (k, corpo) => forme.push(`<div class="forma" id="forma-${k}"><h4>${FORME_SCELTE.find(([x]) => x === k)[1]}</h4>${corpo}</div>`);
  const manca = (testo) => `<p class="tenue piccolo">${testo}</p>`;
  const proprie = libere(chi).filter((x) => x.giro === 1 && x.origine === chi.club.numero);
  if (proprie.length) {
    const poi = POI_SCELTA.filter(([k]) => stato.giri > 1 || k === "L" || k === "E");
    // LEG165: con la lotteria 3-2-1 alcune protezioni non si danno (come 1–12 … 1–15 nella NBA)
    const vietate = stato.protezioni_vietate;
    const protezioni = Array.from({ length: n - 1 }, (_, i) => i + 1).filter((k) => !vietate || k < vietate[0] || k > vietate[1]);
    aggiungi("protetta", `<p class="tenue piccolo">${mia ? "Una tua scelta del 1° giro" : `Una scelta del 1° giro di ${loroNome}`}: se esce tra le prime N resta a ${mia ? "te" : loroNome}, altrimenti passa.</p>
      <div class="campo"><label for="pr-scelta">Scelta</label><select id="pr-scelta">${opzioniSelect(proprie.map((x) => [x.id, `1° giro, draft della stagione ${x.anno}`]))}</select></div>
      <div class="campo"><label for="pr-n">Protetta dalla 1ª alla</label><select id="pr-n">${opzioniSelect(protezioni.map((k) => [k, `${k}ª`]), protezioni.filter((k) => k <= 10).pop() || protezioni[0])}</select></div>
      ${vietate ? `<p class="tenue piccolo">Con la lotteria 3-2-1 non si danno protezioni ${vietate[1] > vietate[0] ? `${dallaN(vietate[0])} ${allaN(vietate[1])}` : `fino ${allaN(vietate[0])}`}.</p>` : ""}
      <div class="campo"><label for="pr-poi">Se resta a ${mia ? "te" : loroNome}</label><select id="pr-poi">${opzioniSelect(poi)}</select></div>
      <div class="bottoni"><button class="bottone secondario piccolo" data-azione="scambio-proteggi" data-lato="${lato}">Aggiungi la scelta protetta</button></div>`);
  } else aggiungi("protetta", manca(`Si protegge solo una propria scelta del 1° giro: ora ${mia ? "non ne hai" : `${loroNome} non ne ha`} di libere.`));
  const lib = libere(chi), coppie = [];
  lib.forEach((x, i) => lib.slice(i + 1).forEach((y) => { if (x.anno === y.anno && x.giro === y.giro) coppie.push([x, y]); }));
  if (coppie.length) {
    const valore = ([x, y]) => `${Math.min(x.origine, y.origine)}.${Math.max(x.origine, y.origine)}-${x.giro}-${x.anno}`;
    aggiungi("coppia", `<p class="tenue piccolo">Di due scelte dello stesso draft e giro passa quella che esce prima (la migliore) o dopo (la peggiore); l'altra resta a ${mia ? "te" : loroNome}.</p>
      <div class="campo"><label for="cp-scelte">Le due scelte</label><select id="cp-scelte">${opzioniSelect(coppie.map((c) => [valore(c),
        `${c[0].giro}° giro, draft ${c[0].anno}: ${nomeClub(c[0].origine)} e ${nomeClub(c[1].origine)}`]))}</select></div>
      <div class="campo"><label for="cp-quale">Passa</label><select id="cp-quale">${opzioniSelect([["M", "la migliore delle due"], ["W", "la peggiore delle due"]])}</select></div>
      <div class="bottoni"><button class="bottone secondario piccolo" data-azione="scambio-coppia" data-lato="${lato}">Aggiungi</button></div>`);
  } else aggiungi("coppia", manca(`Servono due scelte dello stesso draft e giro, per esempio la propria e quella di un altro club: ora ${mia ? "non le hai" : `${loroNome} non le ha`}. Con una scelta a testa c'è il diritto di scambio.`));
  const diritti = [];
  for (const x of lib) for (const y of libere(altro)) if (x.anno === y.anno && x.giro === y.giro && x.origine !== y.origine) diritti.push([x, y]);
  if (diritti.length) {
    aggiungi("diritto", `<p class="tenue piccolo">${mia ? `Dai a ${loroNome} il diritto di prendersi la migliore tra una tua scelta e una sua: a te resta la peggiore.`
        : `Chiedi a ${loroNome} il diritto di prenderti la migliore tra una sua scelta e una tua: a ${loroNome} resta la peggiore.`}</p>
      <div class="campo"><label for="dr-scelte">Le due scelte</label><select id="dr-scelte">${opzioniSelect(diritti.map(([x, y]) => [`D${x.origine}-${y.origine}-${x.giro}-${x.anno}`,
        `${x.giro}° giro, draft ${x.anno}: ${nomeClub(x.origine)} ↔ ${nomeClub(y.origine)}`]))}</select></div>
      <div class="bottoni"><button class="bottone secondario piccolo" data-azione="scambio-diritto" data-lato="${lato}">Aggiungi il diritto</button></div>`);
  } else aggiungi("diritto", manca("Serve una scelta libera a testa, dello stesso draft e giro."));
  return `<div class="altre-forme"><h3>Protette, migliore o peggiore, diritto</h3>${forme.join("")}</div>`;
}

// Aggiunge una scelta ricavata (protetta, coppia, diritto) e toglie le scelte semplici che usa
function aggiungiForma(el, id, usa) {
  const lato = el.dataset.lato, altro = lato === "dai" ? "ricevi" : "dai";
  scambio[lato] = scambio[lato].filter((x) => !usa.includes(x));
  scambio[altro] = scambio[altro].filter((x) => !usa.includes(x));
  if (!scambio[lato].includes(id)) scambio[lato].push(id);
  caricaScambio();
}

function proteggiScelta(el) {
  const base = $("#pr-scelta").value;
  aggiungiForma(el, `${base}-P${$("#pr-n").value}${$("#pr-poi").value}0`, [base]);
}

function coppiaScelte(el) {
  const v = $("#cp-scelte").value;
  const [o, resto] = v.split(".");
  const [a, g, anno] = resto.split("-");
  aggiungiForma(el, `S${v}-${$("#cp-quale").value}`, [`S${o}-${g}-${anno}`, `S${a}-${g}-${anno}`]);
}

function dirittoScelte(el) {
  const v = $("#dr-scelte").value;
  const [d, r, g, anno] = v.slice(1).split("-");
  aggiungiForma(el, v, [`S${d}-${g}-${anno}`, `S${r}-${g}-${anno}`]);
}

// DEC52: cosa cambia con lo scambio, prima → dopo, con la differenza della forza in verde o in rosso
function effettiScambio(a) {
  const df = a.forza[1] - a.forza[0];
  const segno = Math.abs(df) < 0.05 ? "±0" : `${df > 0 ? "+" : "−"}${num(Math.abs(df))}`;
  const sopra = a.tetto != null && a.monte[1] > a.tetto + 1e-9;
  const ruoli = Object.entries(a.ruoli).map(([r, n]) => ruoloN(r, n)).join(", ");
  return `<div class="effetti">
      <span>Forza</span><b>${num(a.forza[0])} → ${num(a.forza[1])}</b><small class="${df >= 0.05 ? "t-verde" : df <= -0.05 ? "t-rossa" : "tenue"}">${segno}</small>
      <span>Monte</span><b>${cr(a.monte[0])} → <span class="${sopra && a.monte[1] > a.monte[0] + 1e-9 ? "t-rossa" : ""}">${cr(a.monte[1])}</span></b><small class="tenue">tetto ${tettoT(a.tetto)}${sopra ? ", sei sopra" : ""}</small>
      <span>Rosa</span><b>${a.rosa[0]} → ${a.rosa[1]}</b><small class="tenue">${ruoli}</small>
    </div>`;
}

// I nomi corti degli elementi scelti, per la barra
function nomeElemento(id) {
  if (id.startsWith("CR")) return crediti1(id.slice(2));
  const a = anteprimaScambio;
  if (a) for (const x of [...a.dai, ...a.ricevi]) if (x.id === id) return x.breve || x.nome;
  const { noi, loro } = scambioRose;
  for (const r of [noi, loro]) {
    const g = r.giocatori.find((x) => x.id === id);
    if (g) return g.nome;
    const x = r.scelte.find((y) => y.id === id);
    if (x) return x.breve || x.nome;
  }
  return id;
}

function barraScambio(a) {
  const el = elementiScambio();
  const vuota = !el.dai.length && !el.ricevi.length;
  const pillole = (lato, ids) => (ids.length ? ids.map((id) => `<button class="pillola-scambio" data-azione="scambio-togli" data-lato="${lato}" data-id="${esc(id)}"
      aria-label="Togli ${esc(nomeElemento(id))}">${esc(nomeElemento(id))}<span aria-hidden="true">×</span></button>`).join("") : '<span class="tenue piccolo">niente</span>');
  const uguale = ugualePartenza(a);
  const puo = a.ammesso && !uguale;
  const chiedi = el.ricevi.length && !el.dai.length && !partenzaScambio;   // DEC129
  const perche = puo || vuota ? "" : chiedi ? "Scegli che cosa dai, oppure chiedi a loro che cosa vogliono." : uguale ? "È ancora la sua proposta: cambia qualcosa, oppure accettala." : `${maiuscola(a.problemi[0])}.`;
  return `<div class="barra-scambio">
      <div class="riga-scambio"><span class="tenue piccolo">Dai</span><div>${pillole("dai", el.dai)}</div></div>
      <div class="riga-scambio"><span class="tenue piccolo">Ricevi</span><div>${pillole("ricevi", el.ricevi)}</div></div>
      ${perche ? `<p class="${uguale || chiedi ? "tenue" : "t-rossa"} piccolo">${esc(perche)}</p>` : ""}
      <div class="bottoni">${chiedi ? '<button class="bottone" data-azione="prezzo-scambio">Che cosa volete in cambio?</button>'
    : `<button class="bottone" data-azione="rivedi-scambio" ${puo ? "" : "disabled"}>${partenzaScambio ? "Controproposta" : "Proponi"} a ${esc(a.club.nome)}</button>`}
        ${partenzaScambio ? (uguale ? "" : '<button class="bottone secondario" data-azione="scambio-ripristina">Ricomincia</button>')
          : vuota ? "" : '<button class="bottone secondario" data-azione="scambio-azzera">Azzera</button>'}</div></div>`;
}

// DEC52: la controproposta come differenza da quello che avevi proposto; DEC78: la tua, come differenza dalla sua
const DIFFERENZE_LORO = { piuDai: "In più ti chiedono", menoDai: "Non vogliono più", menoRicevi: "Non ti danno più",
  piuRicevi: "In più ti danno", daiCr: "Crediti che dai", riceviCr: "Crediti che ricevi" };
const DIFFERENZE_TUE = { piuDai: "In più dai", menoDai: "Non dai più", menoRicevi: "Non chiedi più",
  piuRicevi: "In più chiedi", daiCr: "Crediti che dai", riceviCr: "Crediti che chiedi" };

function differenzeContro(r, p, t = DIFFERENZE_LORO) {
  const ids = (xs) => new Set(xs.filter((x) => x.tipo !== "crediti").map((x) => x.id));
  const soldi = (xs) => (xs.find((x) => x.tipo === "crediti") || {}).importo || 0;
  const nomi = (xs) => xs.map((x) => `<b>${esc(x.nome)}</b>`).join(", ");
  const nuovi = (dopo, prima) => dopo.filter((x) => x.tipo !== "crediti" && !ids(prima).has(x.id));
  const righe = [];
  if (nuovi(p.dai, r.dai).length) righe.push(`${t.piuDai} ${nomi(nuovi(p.dai, r.dai))}`);
  if (nuovi(r.dai, p.dai).length) righe.push(`${t.menoDai} ${nomi(nuovi(r.dai, p.dai))}`);
  if (nuovi(r.ricevi, p.ricevi).length) righe.push(`${t.menoRicevi} ${nomi(nuovi(r.ricevi, p.ricevi))}`);
  if (nuovi(p.ricevi, r.ricevi).length) righe.push(`${t.piuRicevi} ${nomi(nuovi(p.ricevi, r.ricevi))}`);
  const importi = (prima, dopo, piu, meno, cifra) => {
    if (dopo !== prima) righe.push(!prima ? `${piu} <b>${crediti1(dopo)}</b>` : !dopo ? `${meno} ${prima === 1 ? "il credito" : `i ${cr(prima)} crediti`}` : `${cifra}: <b>${cr(dopo)}</b> invece di ${cr(prima)}`);
  };
  importi(soldi(r.dai), soldi(p.dai), t.piuDai, t.menoDai, t.daiCr);
  importi(soldi(r.ricevi), soldi(p.ricevi), t.piuRicevi, t.menoRicevi, t.riceviCr);
  return righe;
}

const elencoDifferenze = (diff) => (diff.length ? `<ul class="differenze">${diff.map((d) => `<li>${d}</li>`).join("")}</ul>` : "");
const ugualePartenza = (a) => !!partenzaScambio && !differenzeContro(partenzaScambio, a).length;

// La proposta ricevuta da cui sei partito, se è ancora aperta: il suo posto nello stato, o -1
const indicePartenza = () => (partenzaScambio && partenzaScambio.tipo === "ricevuta" && stato.scambi
  ? stato.scambi.ricevute.findIndex((p) => p.club.numero === partenzaScambio.club) : -1);
function sePartenzaNo() {
  const i = indicePartenza();
  if (i < 0) return "la sua controproposta di adesso non vale più";
  const { scade } = stato.scambi.ricevute[i];
  return `la sua proposta resta valida ${scade ? `fino alla giornata ${scade}` : "finché la finestra è aperta"}`;
}

// DEC78: in cima alla controproposta, cosa hai cambiato rispetto alla proposta del club
function cartaPartenza(a) {
  if (!partenzaScambio) return "";
  const diff = differenzeContro(partenzaScambio, a, DIFFERENZE_TUE), i = indicePartenza();
  return `<div class="carta"><p class="piccolo">${diff.length ? "Rispetto alla sua proposta:"
    : "Qui sotto c'è la sua proposta: togli, aggiungi o cambia i crediti, poi mandagliela."}</p>${elencoDifferenze(diff)}
    <p class="tenue piccolo">Se dice sì, lo scambio è fatto subito. Se dice no, ${sePartenzaNo()}.</p>
    ${i >= 0 ? `<div class="bottoni"><button class="bottone secondario piccolo" data-azione="accetta-proposta" data-indice="${i}">Accetta la sua proposta</button></div>` : ""}</div>`;
}

function cartaRispostaScambio(a) {
  const r = rispostaScambio;
  if (!r || r.club !== scambio.club) return "";
  const nome = esc(nomeClub(r.club));
  const contro = stato.scambi && stato.scambi.controproposte.find((p) => p.club.numero === r.club);
  const diff = contro ? differenzeContro(r, contro) : [];
  return `<div class="carta avvertenza risposta-scambio"><h3>${nome} dice di no</h3><p>«${esc(r.motivo)}»</p>
    ${contro ? `<p class="piccolo"><b>Ti fa una controproposta</b>, che resta valida ${stato.scambi.stagione ? "fino alla prossima giornata" : "finché la finestra è aperta"}:</p>
        ${elencoDifferenze(diff)}
        ${cartaProposta(contro, bottoniContro(contro, true), "La controproposta per intero")}`
      : `<p class="tenue piccolo">Cambia la proposta qui sotto e riprova: ${testoRifiuti(a, nome)}</p>`}</div>`;
}

// Il foglio è in quattro parti: cosa cambia, le due schede, la scheda aperta e la barra. Mentre si scrivono i crediti
// si rifanno le altre tre, così il campo resta aperto (DEC78).
function cambiaScambio(a) {
  const nome = esc(a.club.nome);
  const el = elementiScambio();
  const vuota = !el.dai.length && !el.ricevi.length;
  const problemi = a.problemi.length && el.dai.length && el.ricevi.length ? `<p class="t-rossa piccolo">${a.problemi.map((t) => esc(maiuscola(t))).join(". ")}.</p>` : "";
  return `${cartaRispostaScambio(a)}${cartaPartenza(a)}
    <div class="carta in-evidenza">${vuota ? '<p class="piccolo">Scegli chi chiedi e chi dai: qui vedi subito cosa cambia per la tua squadra.</p>' : ""}${problemi}
      ${effettiScambio(a)}
      <p class="tenue piccolo">Stipendi che dai ${cr(a.stipendi[0])}, che ricevi ${cr(a.stipendi[1])}. La forza è quella della rotazione, secondo le tue stime.
        ${a.rifiuti ? testoRifiuti(a, nome) : ""}</p></div>`;
}

function titoliSchede(a) {
  const el = elementiScambio();
  const conta = (xs) => (xs.length ? ` (${xs.length})` : "");
  return `<button class="chip ${latoScambio === "dai" ? "attiva" : ""}" role="tab" aria-selected="${latoScambio === "dai"}" data-azione="scambio-lato" data-lato="dai">Tu dai${conta(el.dai)}</button>
      <button class="chip ${latoScambio === "ricevi" ? "attiva" : ""}" role="tab" aria-selected="${latoScambio === "ricevi"}" data-azione="scambio-lato" data-lato="ricevi">Chiedi a ${esc(a.club.nome)}${conta(el.ricevi)}</button>`;
}

function schedaScambio(a) {
  const { noi, loro } = scambioRose;
  const nome = esc(a.club.nome);
  const rosa = latoScambio === "dai" ? noi : loro;
  const scelte = ruoloScambio === "" || ruoloScambio === "scelte" ? scelteScambio(rosa, latoScambio) : [];
  const giocatori = ruoloScambio === "scelte" ? [] : rosa.giocatori.filter((g) => !ruoloScambio || g.ruolo === ruoloScambio).map((g) => voceScambio(g, latoScambio));
  const forme = ruoloScambio === "scelte" ? altreFormeScelte(latoScambio) : "";
  const filtri = [["", "Tutti"], ...Object.keys(NOMI_RUOLI).map((r) => [r, maiuscola(NOMI_RUOLI[r][1])]), ["scelte", "Scelte"]];
  return `<div class="chips filtri-scambio">${filtri.map(([k, n]) => `<button class="chip ${ruoloScambio === k ? "attiva" : ""}" data-azione="scambio-ruolo" data-ruolo="${k}">${n}</button>`).join("")}</div>
      ${testoProgetto(loro.progetto)}
      ${campoCrediti(latoScambio, nome)}
      ${forme ? scorciatoieForme() : ""}
      <div class="lista">${[...giocatori, ...scelte].join("") || '<p class="tenue piccolo">Nessuno.</p>'}</div>${forme}`;
}

const htmlScambio = (a) => `<div id="sc-cambia">${cambiaScambio(a)}</div>
    <div class="chips schede-scambio" role="tablist" id="sc-schede">${titoliSchede(a)}</div>
    <div class="carta" id="sc-scheda">${schedaScambio(a)}</div>
    ${barraScambio(a)}`;

// Dopo un'anteprima: tutto il foglio, o solo le cifre se la scheda aperta non è cambiata
function disegnaScambio(box, a) {
  if (schedaDaRifare || !$("#sc-scheda", box)) {
    box.innerHTML = htmlScambio(a);
    schedaDaRifare = false;
    return;
  }
  $("#sc-cambia", box).innerHTML = cambiaScambio(a);
  $("#sc-schede", box).innerHTML = titoliSchede(a);
  $(".barra-scambio", box).outerHTML = barraScambio(a);
  for (const b of box.querySelectorAll('[data-azione="scambio-crediti"]')) {
    const v = creditiScambio(b.dataset.lato);
    b.disabled = Number(b.dataset.di) < 0 ? v <= 0 : v >= creditiMassimi(b.dataset.lato);
  }
}

// Ridisegna il foglio con l'ultima anteprima (cambio di scheda o di filtro: niente da chiedere al motore)
function ridisegnaScambio() {
  const box = $("#scambio");
  if (box && anteprimaScambio && scambioRose) box.innerHTML = htmlScambio(anteprimaScambio);
}

async function caricaScambio(soloCifre = false) {
  if (!soloCifre) schedaDaRifare = true;
  const box = $("#scambio");
  if (!box) return;
  if (scambio.club == null) { box.innerHTML = '<p class="tenue piccolo">Scegli il club con cui trattare.</p>'; return; }
  const mia = ++richiestaScambio;
  try {
    if (!scambioRose || scambioRose.club !== scambio.club) {
      if (!box.innerHTML) box.innerHTML = '<p class="tenue piccolo">Carico le rose…</p>';
      const [noi, loro] = await Promise.all([chiama("rosa"), chiama("rosa", { club: scambio.club })]);
      scambioRose = { club: scambio.club, noi, loro };
    }
    const chiesti = elementiScambio();
    const a = await chiama("anteprima_scambio", { club: scambio.club, ...chiesti });
    if (mia !== richiestaScambio || !box.isConnected) return;
    anteprimaScambio = { ...a, chiesti: JSON.stringify(chiesti) };
    if (!anteprimaInPari()) return await caricaScambio(soloCifre);   // più crediti di quelli che si possono spendere
    disegnaScambio(box, anteprimaScambio);
  } catch (e) { avviso(e.message); }
}

// L'anteprima è quella degli elementi scelti adesso
const anteprimaInPari = () => !!anteprimaScambio && anteprimaScambio.chiesti === JSON.stringify(elementiScambio());

function toccaScambio(el) {
  const lista = scambio[el.dataset.lato];
  const i = lista.indexOf(el.dataset.id);
  if (i >= 0) lista.splice(i, 1);
  else lista.push(el.dataset.id);
  el.classList.toggle("scelta", i < 0);
  caricaScambio();
}

// Dalla barra: toglie un elemento (i crediti azzerano il loro campo)
function togliDaScambio(el) {
  const { lato, id } = el.dataset;
  if (id.startsWith("CR")) scambio[lato === "dai" ? "crDai" : "crRicevi"] = "";
  else scambio[lato] = scambio[lato].filter((x) => x !== id);
  caricaScambio();
}

const bottoniContro = (p, nelFoglio = false) => `<button class="bottone piccolo" data-azione="accetta-contro" data-club="${p.club.numero}">Accetta</button>
  <button class="bottone piccolo secondario" data-azione="controproponi" data-club="${p.club.numero}">${nelFoglio ? "Modifica" : "Controproposta"}</button>
  <button class="bottone piccolo secondario" data-azione="rifiuta-contro" data-club="${p.club.numero}" ${nelFoglio ? 'data-resta="1"' : ""}>Rifiuta</button>`;

// Un elemento dello scambio con i suoi dettagli; link: il nome del giocatore apre la sua scheda
const elementoScambio = (x, link = false) => `<div class="elemento">${x.tipo === "giocatore" && link
  ? `<button class="link" data-giocatore="${esc(x.id)}">${nomeG(x)}</button>` : `<b>${nomeG(x)}</b>`}${x.tipo === "giocatore"
  ? `<span class="tenue piccolo">${esc(x.pos)}, ${x.eta} anni, stima ${ovB(x.stima, x.stima, "stretto")}${x.stipendio != null ? ` · ${cr(x.stipendio)} × ${stagioni(x.anni)}` : x.da_firmare ? ` · ${daFirmare(x)}` : ""}</span>`
  : x.tipo === "scelta" && dettSceltaScambio(x) ? `<span class="tenue piccolo">${esc(dettSceltaScambio(x))}</span>` : ""}</div>`;

// DEC52: il riepilogo prima della proposta, in un foglio sopra quello dello scambio («Modifica» ci torna)
async function rivediScambio() {
  clearTimeout(timerCrediti);
  if (!anteprimaInPari()) await caricaScambio(true);   // un tocco mentre si scrivono i crediti
  const a = anteprimaScambio;
  if (!a || !a.ammesso || !anteprimaInPari() || ugualePartenza(a)) return;
  const nome = esc(a.club.nome);
  const colonna = (xs) => xs.map((x) => elementoScambio(x)).join("") || '<div class="tenue">niente</div>';
  const verbo = partenzaScambio ? "Controproposta" : "Proponi";
  apriFoglio(`<h2 id="riepilogo-scambio">${verbo} a ${nome}</h2>
    <div class="carta"><div class="riepilogo-scambio"><div><h3>Dai</h3>${colonna(a.dai)}</div><div><h3>Ricevi</h3>${colonna(a.ricevi)}</div></div></div>
    <div class="carta">${effettiScambio(a)}${notaIncedibili(a.dai)}</div>
    <p class="piccolo">Se ${nome} accetta, lo scambio è fatto subito. Se dice no, ${partenzaScambio ? `${sePartenzaNo()} e ` : ""}può farti una controproposta; puoi riprovare quanto vuoi, ma ogni no rende ${nome} un po' più esigente.</p>
    <div class="bottoni"><button class="bottone" data-azione="proponi-scambio">${verbo} a ${nome}</button>
      <button class="bottone secondario" data-azione="indietro">Modifica</button></div>`);
}

async function proponiScambio() {
  const club = scambio.club, nome = nomeClub(club);
  const proposti = anteprimaScambio ? { dai: anteprimaScambio.dai, ricevi: anteprimaScambio.ricevi } : { dai: [], ricevi: [] };
  let s;
  try {
    s = await chiama("proponi_scambio", { club, ...elementiScambio() }, `${nome} valuta la proposta…`);
  } catch (e) {
    return avviso(e.message);
  }
  if (s && s.fase) stato = s;
  const r = s.risposta_scambio;
  if (r.accettato) {
    azzeraScambio();
    chiudiFoglio();
    disegna();
    return avviso(`Scambio fatto con ${nome}`, true);
  }
  // DEC52: la risposta resta nel foglio dello scambio, con la proposta com'era (prima ci si torna: ha i suoi dati)
  disegna();
  if ($("#riepilogo-scambio")) indietro();
  rispostaScambio = { club, motivo: r.motivo, ...proposti };
  if (indicePartenza() < 0) partenzaScambio = null;   // la controproposta del club da cui eri partito non c'è più
  const sel = $("#sc-club");
  if (sel) sel.innerHTML = opzioniClubScambio(club);
  await caricaScambio();
  $(".foglio-corpo").scrollTop = 0;
}

// Rifiuta la controproposta dal foglio dello scambio: il foglio resta aperto
async function rifiutaContro(el) {
  const club = Number(el.dataset.club);
  if (!el.dataset.resta) return azione("rifiuta_controproposta", { club }, null);
  try {
    const s = await chiama("rifiuta_controproposta", { club });
    if (s && s.fase) stato = s;
    disegna();
    ridisegnaScambio();
  } catch (e) { avviso(e.message); }
}

// Accetta una proposta o una controproposta: lo scambio in preparazione non vale più
async function accettaScambio(cmd, args, domanda) {
  if (!(await conferma({ titolo: domanda, testo: "Lo scambio si fa subito.", si: "Accetta" }))) return;
  const s = await fatto(cmd, args, "Scambio fatto");
  if (s) azzeraScambio();
}

// ------------------------------------------------------------ scambi: cerca offerte (DEC65, LEG168)
// Scegli chi metti sul mercato (giocatori e scelte): ogni club del computer interessato ti fa un'offerta, la migliore
// per lui tra quelle che secondo la stima pubblica convengono anche a te. «Accetta» gliela propone e il club dice sì;
// «Modifica» apre il foglio dello scambio già compilato. Cercare non conta come proposta né come rifiuto.
let ricerca = [];             // gli id che metti sul mercato
let ruoloRicerca = "";        // il filtro: "" tutti, un ruolo o «scelte»
let rosaRicerca = null;       // la tua rosa, letta quando si apre il foglio
let offerteRicerca = null;    // l'ultima risposta del motore: {dai, offerte, interessati, club, fermi}

function apriRicerca(dai = []) {
  if (!stato.scambi) return avviso("La finestra degli scambi è chiusa");
  const memoria = memoriaFogli();
  ricerca = [...dai];
  ruoloRicerca = "";
  rosaRicerca = null;
  apriFoglio(`<h2>Cerca offerte</h2>
    <p class="tenue piccolo">Scegli chi metti sul mercato: i club interessati ti fanno un'offerta, secondo le loro stime. Cercare non conta come proposta: nessun club diventa più esigente.</p>
    <div id="ricerca"></div>`, memoria);
  caricaRicerca();
}

async function caricaRicerca() {
  const box = $("#ricerca");
  if (!box) return;
  try {
    if (!rosaRicerca) {
      box.innerHTML = '<p class="tenue piccolo">Carico la rosa…</p>';
      rosaRicerca = await chiama("rosa");
    }
    if (box.isConnected) box.innerHTML = htmlRicerca();
  } catch (e) { avviso(e.message); }
}

const ridisegnaRicerca = () => { const box = $("#ricerca"); if (box && rosaRicerca) box.innerHTML = htmlRicerca(); };

function nomeNellaRosa(r, id) {
  const g = r.giocatori.find((x) => x.id === id);
  if (g) return g.nome;
  const x = r.scelte.find((y) => y.id === id);
  return x ? x.breve || x.nome : id;
}

// Una rosa da cui scegliere un pacchetto di giocatori e scelte, con la barra in fondo: la tua («Cerca offerte») o quella
// di un altro club (DEC129). p: {rosa, scelti, ruolo, azione (l'inizio dei nomi delle azioni), riga, bottone}
function sceltaPacchetto(p) {
  const { rosa, scelti, ruolo, azione } = p, lato = p.riga === "Dai" ? "dai" : "ricevi";
  const giocatori = ruolo === "scelte" ? [] : rosa.giocatori.filter((g) => !ruolo || g.ruolo === ruolo)
    .map((g) => voceScambio(g, lato, scelti, `${azione}-tocca`));
  // il diritto di scambio è tra una scelta tua e una di un club preciso: si dà e si chiede dal foglio dello scambio
  const scelte = ruolo === "" || ruolo === "scelte"
    ? scelteScambio({ scelte: rosa.scelte.filter((x) => x.tipo !== "diritto") }, lato, scelti, `${azione}-tocca`) : [];
  const filtri = [["", "Tutti"], ...Object.keys(NOMI_RUOLI).map((k) => [k, maiuscola(NOMI_RUOLI[k][1])]), ["scelte", "Scelte"]];
  const m = stato.scambi.massimi;
  const nG = scelti.filter((id) => rosa.giocatori.some((g) => g.id === id)).length, nS = scelti.length - nG;
  const troppi = nG > m.giocatori || nS > m.scelte;
  const pillole = scelti.length ? scelti.map((id) => `<button class="pillola-scambio" data-azione="${azione}-togli" data-id="${esc(id)}"
      aria-label="Togli ${esc(nomeNellaRosa(rosa, id))}">${esc(nomeNellaRosa(rosa, id))}<span aria-hidden="true">×</span></button>`).join("") : '<span class="tenue piccolo">niente</span>';
  return `<div class="carta">
      <div class="chips filtri-scambio">${filtri.map(([k, n]) => `<button class="chip ${ruolo === k ? "attiva" : ""}" data-azione="${azione}-ruolo" data-ruolo="${k}">${n}</button>`).join("")}</div>
      <div class="lista">${[...giocatori, ...scelte].join("") || '<p class="tenue piccolo">Nessuno.</p>'}</div></div>
    <div class="barra-scambio">
      <div class="riga-scambio"><span class="tenue piccolo">${p.riga}</span><div>${pillole}</div></div>
      ${troppi ? `<p class="t-rossa piccolo">Al massimo ${m.giocatori} giocatori e ${m.scelte} scelte.</p>` : ""}
      <div class="bottoni"><button class="bottone" data-azione="${azione}-cerca" ${!scelti.length || troppi ? "disabled" : ""}>${p.bottone}</button>
        ${scelti.length ? `<button class="bottone secondario" data-azione="${azione}-azzera">Azzera</button>` : ""}</div></div>`;
}

const htmlRicerca = () => sceltaPacchetto({ rosa: rosaRicerca, scelti: ricerca, ruolo: ruoloRicerca, azione: "ricerca", riga: "Dai", bottone: "Cerca offerte" });

function toccaRicerca(el) {
  const id = el.dataset.id;
  ricerca = ricerca.includes(id) ? ricerca.filter((x) => x !== id) : [...ricerca, id];
  ridisegnaRicerca();
}

// Le offerte, in un foglio sopra quello della scelta (la freccia ci torna per cambiare chi metti sul mercato)
async function cercaOfferte() {
  let s;
  try {
    s = await chiama("cerca_offerte", { dai: ricerca }, "Chiedo ai club…");
  } catch (e) {
    return avviso(e.message);
  }
  if (s && s.fase) stato = s;
  const memoria = memoriaFogli();
  // con i no detti a ogni club al momento della ricerca: le offerte valgono finché non cambiano
  offerteRicerca = { ...s.offerte_scambio, rifiuti: { ...((stato.scambi && stato.scambi.rifiuti) || {}) } };
  if (nelFoglio("#offerte-ricerca")) $("#foglio-contenuto").innerHTML = htmlOfferte();
  else apriFoglio(htmlOfferte(), memoria);
}

// Chi farebbe un'offerta se non fosse per la tua rosa o i tuoi stipendi, e che cosa puoi fare (DEC149, LEG312)
const MOTIVI_FERMI = { posto: "non hai abbastanza posti in rosa", corta: "resteresti con troppo pochi giocatori", stipendi: "gli stipendi non rispettano le regole del tetto", ruoli: "resteresti con troppi o troppo pochi giocatori in un ruolo" };
function righeFermi(o) {
  const fermi = o.fermi || [], uno = o.interessati ? "Un altro club" : "Un club", piu = o.interessati ? "Altri " : "";
  const righe = fermi.map((f) => `<p>${f.club === 1 ? `${uno} sarebbe interessato` : `${piu}${f.club} club sarebbero interessati`}, ma ${inFilaE(f.motivi.map((m) => MOTIVI_FERMI[m]))}.</p>`);
  const ha = (m) => fermi.some((f) => f.motivi.includes(m));
  const cosa = [ha("posto") && "libera un posto in rosa", (ha("posto") || ha("stipendi")) && "aggiungi un tuo giocatore a quello che metti sul mercato", ha("corta") && "metti sul mercato meno giocatori"].filter(Boolean);
  return righe.join("") + (cosa.length ? `<p class="tenue piccolo">${maiuscola(cosa.join(" o "))}, poi cerca di nuovo.</p>` : "");
}

function htmlOfferte() {
  const o = offerteRicerca;
  const cosa = inFilaE(o.dai.map((id) => nomeNellaRosa(rosaRicerca, id)));   // i nomi corti, come nella barra
  const titolo = `<h2 id="offerte-ricerca">Offerte per ${esc(cosa)}</h2>`;
  if (!o.offerte.length) {
    const fermi = righeFermi(o);
    if (fermi) {
      return `${titolo}<div class="carta"><p>Per adesso nessun club può farti un'offerta.</p>${fermi}</div>
        <div class="bottoni"><button class="bottone secondario" data-azione="indietro">Cambia chi metti sul mercato</button></div>`;
    }
    return `${titolo}<div class="carta"><p>Nessun club ti fa un'offerta: secondo le loro stime non c'è uno scambio che convenga a loro e a te.</p>
      <p class="tenue piccolo">Prova con altri giocatori o aggiungi una scelta. Puoi anche proporre tu uno scambio a un club: ti risponde e, se dice no, può farti una controproposta.</p></div>
      <div class="bottoni"><button class="bottone secondario" data-azione="indietro">Cambia chi metti sul mercato</button></div>`;
  }
  const quanti = o.interessati === 1 ? "Un club su" : `${o.interessati} club su`;
  const carte = o.offerte.map((a, i) => `<div class="carta offerta">
      <h3>${mini(a.club)} ${esc(a.club.nome)}</h3>
      <div class="tenue piccolo">Ti dà</div>${a.ricevi.map((x) => elementoScambio(x, true)).join("")}
      ${effettiScambio(a)}
      <div class="bottoni"><button class="bottone" data-azione="accetta-offerta" data-indice="${i}">Accetta</button>
        <button class="bottone secondario" data-azione="modifica-offerta" data-indice="${i}">Modifica</button></div></div>`).join("");
  return `${titolo}
    <p class="tenue piccolo">${quanti} ${o.club} ti ${o.interessati === 1 ? "fa" : "fanno"} un'offerta${o.interessati > o.offerte.length ? `: ecco le ${o.offerte.length} migliori per te` : ", dalla migliore per te"}.
      Ogni club offre quello che conviene di più a lui: se accetti, lo scambio è fatto subito; con «Modifica» puoi chiedere di più, ma ogni no rende quel club un po' più esigente.</p>
    ${carte}${(o.fermi || []).length ? `<div class="carta">${righeFermi(o)}</div>` : ""}`;
}

function accettaOfferta(el) {
  const o = offerteRicerca, a = o.offerte[Number(el.dataset.indice)];
  return accettaPronto(a.club, o.dai, a.ids, o.rifiuti, `Accetti l'offerta di ${a.club.nome}?`, () => { ricerca = [...o.dai]; return cercaOfferte(); });
}

// Uno scambio a cui il club ha già detto di sì, da un'offerta (DEC65) o da una richiesta (DEC129). rifiuti: i no detti
// ai club quando l'ha fatta; rifai: chiede di nuovo
async function accettaPronto(club, dai, ricevi, rifiuti, titolo, rifai) {
  const { nome, numero } = club;
  // Un no di quel club nel foglio dello scambio, dopo, lo ha reso più esigente: si chiede di nuovo, senza proporre
  const no = (r) => (r && r[numero]) || 0;
  if (stato.scambi && no(stato.scambi.rifiuti) !== no(rifiuti)) {
    avviso(`${nome} ha detto no a una tua proposta: chiedo di nuovo`);
    return rifai();
  }
  if (!(await conferma({ titolo, testo: "Lo scambio si fa subito.", si: "Accetta" }))) return;
  let s;
  try {
    s = await chiama("proponi_scambio", { club: numero, dai, ricevi }, `${nome} conferma…`);
  } catch (e) {
    return avviso(e.message);
  }
  if (s && s.fase) stato = s;
  disegna();
  if (s.risposta_scambio.accettato) {
    azzeraScambio();
    offerteRicerca = prezzo = null;
    chiudiFoglio();
    return avviso(`Scambio fatto con ${nome}`, true);
  }
  // Non dovrebbe succedere (lo stesso scambio con gli stessi no è accettato); se succede, si chiede di nuovo
  avviso(`${nome} non accetta più: «${s.risposta_scambio.motivo}»`);
  return rifai();
}

// Il foglio dello scambio con quel club, già compilato con l'offerta
function modificaOfferta(el) {
  const o = offerteRicerca, a = o.offerte[Number(el.dataset.indice)], memoria = memoriaFogli();
  compilaScambio(a.club.numero, o.dai, a.ids);
  apriScambio(a.club.numero, [], null, memoria);
}

function compilaScambio(club, dai, ricevi) {
  const soldi = (ids) => { const x = ids.find((id) => id.startsWith("CR")); return x ? x.slice(2).replace(".", ",") : ""; };
  const altri = (ids) => ids.filter((id) => !id.startsWith("CR"));
  azzeraScambio(club);
  scambio = { club, dai: altri(dai), ricevi: altri(ricevi), crDai: soldi(dai), crRicevi: soldi(ricevi) };
}

// ------------------------------------------------------------ scambi: «Che cosa volete per lui?» (DEC129, LEG278)
// Scegli giocatori e scelte di un club e lui ti dice che cosa vorrebbe in cambio: al massimo tre richieste, a cui
// direbbe di sì. Si parte dall'elenco della sua rosa, dalla scheda di un suo giocatore o dal foglio dello scambio.
let prezzo = null;   // {club, scelti, ruolo, rosa, risposta, rifiuti, daScambio}

function apriPrezzo(club = null, scelti = []) {
  if (!stato.scambi) return avviso("La finestra degli scambi è chiusa");
  const memoria = memoriaFogli();
  prezzo = { club, scelti: [...scelti], ruolo: "", rosa: null, risposta: null, rifiuti: {}, daScambio: false };
  apriFoglio(`<h2 id="scelta-prezzo">Che cosa volete per lui?</h2>
    <p class="tenue piccolo">Scegli chi ti interessa di un club: ti dice che cosa vorrebbe in cambio. Chiedere non conta come proposta: il club non diventa più esigente.</p>
    <div class="campo"><label for="pz-club">Chiedi a</label><select id="pz-club">${opzioniClubScambio(club)}</select></div>
    <div id="prezzo"></div>`, memoria);
  return caricaPrezzo();
}

async function caricaPrezzo() {
  const box = $("#prezzo"), p = prezzo;
  if (!box || !p) return;
  if (p.club == null) { box.innerHTML = '<p class="tenue piccolo">Scegli il club a cui chiedere.</p>'; return; }
  try {
    if (!p.rosa) {
      box.innerHTML = '<p class="tenue piccolo">Carico la rosa…</p>';
      const rosa = await chiama("rosa", { club: p.club });
      if (prezzo !== p) return;   // intanto si è scelto un altro club
      p.rosa = rosa;
    }
    ridisegnaPrezzo();
  } catch (e) { avviso(e.message); }
}

function ridisegnaPrezzo() {
  const box = $("#prezzo"), p = prezzo;
  if (box && p && p.rosa) {
    box.innerHTML = testoProgetto(p.rosa.progetto)
      + sceltaPacchetto({ rosa: p.rosa, scelti: p.scelti, ruolo: p.ruolo, azione: "prezzo", riga: "Chiedi", bottone: "Che cosa volete?" });
  }
}

function cambiaClubPrezzo(club) {
  prezzo = { ...prezzo, club, scelti: [], ruolo: "", rosa: null };
  return caricaPrezzo();
}

function toccaPrezzo(el) {
  const id = el.dataset.id;
  prezzo.scelti = prezzo.scelti.includes(id) ? prezzo.scelti.filter((x) => x !== id) : [...prezzo.scelti, id];
  ridisegnaPrezzo();
}

// Le richieste, in un foglio sopra quello da cui si parte
async function chiediPrezzo(club, scelti, daScambio = false) {
  if (!stato.scambi) return avviso("La finestra degli scambi è chiusa");
  let s;
  try {
    s = await chiama("chiedi_prezzo", { club, ricevi: scelti }, `Chiedo a ${nomeClub(club)}…`);
  } catch (e) {
    return avviso(e.message);
  }
  if (s && s.fase) stato = s;
  const memoria = memoriaFogli();
  prezzo = { ...(prezzo && prezzo.club === club ? prezzo : { ruolo: "", rosa: null }), club, scelti: [...scelti], daScambio,
    risposta: s.prezzo_scambio, rifiuti: { ...((stato.scambi && stato.scambi.rifiuti) || {}) } };
  if (nelFoglio("#risposta-prezzo")) $("#foglio-contenuto").innerHTML = htmlPrezzo();
  else apriFoglio(htmlPrezzo(), memoria);
}

function htmlPrezzo() {
  const r = prezzo.risposta, nome = esc(r.club.nome);
  const cosa = esc(inFilaE(r.chiesti.map((x) => x.breve || x.nome)));
  const titolo = `<h2 id="risposta-prezzo">Che cosa vogliono per ${cosa}</h2>`;
  const altro = prezzo.daScambio ? "" : `<div class="bottoni"><button class="bottone secondario" data-azione="prezzo-altro">Chiedi per qualcun altro</button>
    <button class="bottone secondario" data-azione="prezzo-cambia">Cambia questa richiesta</button></div>`;
  if (!r.richieste.length) {
    return `${titolo}<div class="carta offerta"><h3>${mini(r.club)} <span>${nome} non ${r.chiesti.length === 1 && r.chiesti[0].tipo === "giocatore" ? "lo cede" : "accetta"}</span></h3><p>«${esc(r.motivo)}»</p>
      <p class="tenue piccolo">Prova a chiedere altro, o a cambiare prima la tua squadra. Puoi anche proporre tu uno scambio: se dice no, può farti una controproposta.</p></div>${altro}`;
  }
  const carte = r.richieste.map((a, i) => {
    const inPiu = a.ricevi.filter((x) => a.in_piu.includes(x.id)).map((x) => elementoScambio(x, true)).join("");
    return `<div class="carta offerta"><h3>${r.richieste.length > 1 ? `Richiesta ${i + 1}` : "La richiesta"}</h3>
      <div class="tenue piccolo">Vogliono</div>${a.dai.map((x) => elementoScambio(x, true)).join("")}
      ${inPiu ? `<div class="tenue piccolo">Ti danno anche, per far quadrare gli stipendi</div>${inPiu}` : ""}
      ${effettiScambio(a)}
      <div class="bottoni"><button class="bottone" data-azione="accetta-prezzo" data-indice="${i}">Accetta</button>
        <button class="bottone secondario" data-azione="modifica-prezzo" data-indice="${i}">Modifica</button></div></div>`;
  }).join("");
  return `${titolo}<div class="piccolo nota-prezzo">${mini(r.club)}<span><b>${nome}</b> ${r.richieste.length > 1 ? `ha ${r.richieste.length} richieste: ne basta una` : "ha una richiesta"}.</span></div>
    <p class="tenue piccolo">Se accetti, lo scambio è fatto subito. Con «Modifica» puoi offrire di meno, ma ogni no rende il club un po' più esigente.</p>
    ${carte}${altro}`;
}

function accettaPrezzo(el) {
  const p = prezzo, a = p.risposta.richieste[Number(el.dataset.indice)];
  return accettaPronto(a.club, ...a.ids, p.rifiuti, `Accetti la richiesta di ${a.club.nome}?`, () => chiediPrezzo(p.club, p.scelti, p.daScambio));
}

// Il foglio dello scambio con la richiesta già dentro: quello da cui si è partiti, se è lì sotto
function modificaPrezzo(el) {
  const p = prezzo, a = p.risposta.richieste[Number(el.dataset.indice)];
  if (p.daScambio) indietro();
  const memoria = memoriaFogli();
  compilaScambio(p.club, ...a.ids);
  if (!p.daScambio || !nelFoglio("#scambio")) return apriScambio(p.club, [], null, memoria);
  caricaScambio();
  $(".foglio-corpo").scrollTop = 0;
}

// Dal foglio delle richieste a quello dove si sceglie che cosa chiedere, che può essere già lì sotto: con la scelta
// di prima, o vuoto per chiedere di un altro
function cambiaPrezzo(daCapo = false) {
  const { club } = prezzo, scelti = daCapo ? [] : prezzo.scelti;
  indietro();
  if (!nelFoglio("#scelta-prezzo") || prezzo.club !== club) return apriPrezzo(club, scelti);
  prezzo.scelti = [...scelti];
  ridisegnaPrezzo();
}

// ------------------------------------------------------------ scambi a 3 o 4 squadre (DEC130, LEG279, LEG280)
// Si parte dal foglio dello scambio, con quello che c'è già dentro. Una scheda per squadra: tocchi chi parte e scegli
// dove va; in alto quello che riceve ognuno. Lo scambio si fa solo se dicono tutti sì.
let tavolo = null;   // {club: gli altri 2 o 3, mosse: [{id, da, a}], soldi: {"da-a": crediti}, rose, scheda, ruolo, aperto, anteprima, risposta}
let richiestaTavolo = 0;
const clubTavolo = () => tavolo.club.filter((n) => n != null);
const squadreTavolo = () => [stato.club.numero, ...clubTavolo()];
const mosseTavolo = () => [...tavolo.mosse, ...Object.entries(tavolo.soldi).map(([k, x]) => ({ id: `CR${x}`, da: Number(k.split("-")[0]), a: Number(k.split("-")[1]) }))];
const propostaTavolo = () => ({ club: clubTavolo(), mosse: mosseTavolo() });
const tuo = (n) => n === stato.club.numero;

// Le mosse di una proposta (con i crediti tra le altre) come scambio in preparazione
function mettiMosse(mosse) {
  tavolo.mosse = mosse.filter((m) => !m.id.startsWith("CR"));
  tavolo.soldi = Object.fromEntries(mosse.filter((m) => m.id.startsWith("CR")).map((m) => [`${m.da}-${m.a}`, Number(m.id.slice(2))]));
}

function apriTavolo() {
  if (!stato.scambi) return avviso("La finestra degli scambi è chiusa");
  const io = stato.club.numero, { club } = scambio, el = elementiScambio(), memoria = memoriaFogli();
  tavolo = { club: [club, null], mosse: [], soldi: {}, rose: {}, scheda: io, ruolo: "", aperto: null, anteprima: null, risposta: null };
  if (club != null) mettiMosse([...el.dai.map((id) => ({ id, da: io, a: club })), ...el.ricevi.map((id) => ({ id, da: club, a: io }))]);
  apriFoglio(`<h2>Scambio a 3 o 4 squadre</h2>
    <p class="tenue piccolo">Tocca chi parte e scegli dove va. Ogni club deve dare e ricevere qualcosa, e lo scambio si fa solo se dicono tutti sì.</p>
    <div id="tavolo"></div>`, memoria);
  return caricaTavolo();
}

async function caricaTavolo() {
  const t = tavolo, box = $("#tavolo");
  if (!t || !box) return;
  const mia = ++richiestaTavolo;
  try {
    const manca = squadreTavolo().filter((n) => !t.rose[n]);
    if (manca.length) {
      if (!box.innerHTML) box.innerHTML = '<p class="tenue piccolo">Carico le rose…</p>';
      const rose = await Promise.all(manca.map((n) => chiama("rosa", tuo(n) ? {} : { club: n })));
      manca.forEach((n, i) => { t.rose[n] = rose[i]; });
      if (mia !== richiestaTavolo || tavolo !== t) return;
    }
    const chiesta = propostaTavolo();
    const a = await chiama("anteprima_scambio_multiplo", chiesta);
    if (mia !== richiestaTavolo || tavolo !== t || !box.isConnected) return;
    t.anteprima = { ...a, chiesta: JSON.stringify(chiesta) };
    ridisegnaTavolo();
  } catch (e) { avviso(e.message); }
}

const tavoloInPari = () => !!tavolo && !!tavolo.anteprima && tavolo.anteprima.chiesta === JSON.stringify(propostaTavolo());

// Quello che si è toccato resta dov'era, anche se sopra compare una riga in più (su iPhone un bottone toccato non prende
// il fuoco: lo si segna)
const sulTavolo = (f) => (el) => { tavolo.toccato = el; return f(el); };
function ridisegnaTavolo() {
  const box = $("#tavolo"), corpo = $(".foglio-corpo"), t = tavolo;
  if (!box || !t || !t.anteprima) return;
  const toccato = [t.toccato, document.activeElement].find((x) => x && box.contains(x));
  t.toccato = null;
  const chiave = toccato && (toccato.id ? `#${toccato.id}` : toccato.dataset.azione && Object.entries(toccato.dataset).map(([k, v]) => `[data-${k}="${CSS.escape(v)}"]`).join(""));
  const prima = toccato && toccato.getBoundingClientRect().top;
  box.innerHTML = htmlTavolo(t.anteprima);
  const dopo = chiave && $(chiave, box);
  if (dopo) {
    dopo.focus({ preventScroll: true });
    if (!dopo.closest(".barra-scambio")) corpo.scrollTop += dopo.getBoundingClientRect().top - prima;
  }
}

function cambiaClubTavolo(i, club) {
  const t = tavolo, lasciato = t.club[i];
  t.club[i] = club;
  return togliClubTavolo(lasciato);
}

function togliClubTavolo(n) {
  const t = tavolo;
  t.mosse = t.mosse.filter((m) => m.da !== n && m.a !== n);
  t.soldi = Object.fromEntries(Object.entries(t.soldi).filter(([k]) => !k.split("-").includes(String(n))));
  t.risposta = null;
  t.aperto = null;
  if (!squadreTavolo().includes(t.scheda)) t.scheda = stato.club.numero;
  return caricaTavolo();
}

function toccaTavolo(el) {
  const t = tavolo, { id } = el.dataset;
  if (t.mosse.some((m) => m.id === id)) {
    t.mosse = t.mosse.filter((m) => m.id !== id);
    t.aperto = null;
    return caricaTavolo();
  }
  t.aperto = t.aperto === id ? null : id;
  ridisegnaTavolo();
}

function metaTavolo(el) {
  const t = tavolo, { id } = el.dataset;
  t.mosse = [...t.mosse.filter((m) => m.id !== id), { id, da: t.scheda, a: Number(el.dataset.a) }];
  t.aperto = null;
  return caricaTavolo();
}

function togliDaTavolo(el) {
  const { id, da, a } = el.dataset;
  if (id.startsWith("CR")) delete tavolo.soldi[`${da}-${a}`];
  else tavolo.mosse = tavolo.mosse.filter((m) => m.id !== id);
  return caricaTavolo();
}

// Chi dà crediti non ne riceve (LEG279): una scelta toglie quelle che non ci stanno più
function impostaSoldi(k, quanti) {
  const [da, a] = k.split("-");
  tavolo.soldi = Object.fromEntries(Object.entries(tavolo.soldi).filter(([x]) => {
    const [d, v] = x.split("-");
    return x !== k && !(quanti > 0 && (d === a || v === da));
  }));
  if (quanti > 0) tavolo.soldi[k] = quanti;
  return caricaTavolo();
}

function htmlTavolo(a) {
  const t = tavolo, etichette = ["Con", "E con", "E con"];
  const campi = t.club.map((n, i) => `<div class="campo"><label for="tv-club-${i}">${etichette[i]}</label>
      <select id="tv-club-${i}" data-tavolo-club="${i}">${opzioniClubScambio(n, t.club.filter((x, j) => j !== i && x != null))}</select></div>`).join("");
  return `<div class="club-tavolo">${campi}</div>
    <button class="link piccolo" data-azione="tavolo-quarta">${t.club.length < 3 ? "Aggiungi la quarta squadra" : "Togli la quarta squadra"}</button>
    ${cartaRispostaTavolo()}${cartaTavolo(a)}
    <div class="chips schede-scambio" role="tablist">${a.parti.map((p) => `<button class="chip ${t.scheda === p.club.numero ? "attiva" : ""}" role="tab" aria-selected="${t.scheda === p.club.numero}"
      aria-label="${tuo(p.club.numero) ? "Tu dai" : `${esc(p.club.nome)} dà`}" data-azione="tavolo-scheda" data-club="${p.club.numero}">${tuo(p.club.numero) ? "Tu" : esc(p.club.sigla)}${p.dai ? ` (${p.dai})` : ""}</button>`).join("")}</div>
    ${schedaTavolo(a)}${barraTavolo(a)}`;
}

// Che cosa riceve ogni squadra, da chi, e che cosa cambia per te
function cartaTavolo(a) {
  const sigle = Object.fromEntries(a.parti.map((p) => [p.club.numero, tuo(p.club.numero) ? "te" : p.club.sigla]));
  const parti = a.parti.map((p) => {
    const mia = tuo(p.club.numero), nome = esc(p.club.nome);
    const pillole = p.ricevi.map((x) => `<button class="pillola-scambio" data-azione="tavolo-togli" data-id="${esc(x.id)}" data-da="${x.da}" data-a="${p.club.numero}"
        aria-label="Togli ${esc(x.nome)}">${esc(x.breve || x.nome)} <small>da ${esc(sigle[x.da])}</small><span aria-hidden="true">×</span></button>`).join("");
    const cambia = !mia && (p.dai || p.ricevi.length) ? `<p class="tenue piccolo">Monte ${cr(p.monte[0])} → ${cr(p.monte[1])}, rosa ${p.rosa[0]} → ${p.rosa[1]}.${p.rifiuti ? ` Ti ha già detto no ${p.rifiuti === 1 ? "una volta" : `${p.rifiuti} volte`}.` : ""}</p>` : "";
    return `<div class="parte-tavolo"><div class="chi">${mini(p.club)} <b>${mia ? "Tu ricevi" : `${nome} riceve`}</b></div>
        <div class="pillole">${pillole || '<span class="tenue piccolo">niente</span>'}</div>${cambia}</div>`;
  }).join("");
  const problemi = tavoloCompleto(a) && a.problemi.length ? `<p class="t-rossa piccolo">${a.problemi.map((x) => esc(maiuscola(x))).join(". ")}.</p>` : "";
  return `<div class="carta in-evidenza">${parti}${problemi}${effettiScambio(a.effetti)}</div>`;
}

const tavoloCompleto = (a) => tavolo.club.every((n) => n != null) && a.parti.every((p) => p.dai && p.ricevi.length);

function schedaTavolo(a) {
  const t = tavolo, da = t.scheda, rosa = t.rose[da], mia = tuo(da), parte = a.parti.find((p) => p.club.numero === da);
  const nome = esc(parte.club.nome), mete = squadreTavolo().filter((n) => n !== da);
  // un elemento con sotto dove può andare: quando lo tocchi, e finché è nello scambio
  const conMete = (id, voce) => {
    const m = t.mosse.find((x) => x.id === id);
    if (!m && t.aperto !== id) return voce;
    return `<div class="voce-tavolo">${voce}<div class="chips"><span class="tenue piccolo">Va a</span>${mete.map((n) => `<button class="chip ${m && m.a === n ? "attiva" : ""}" aria-pressed="${!!m && m.a === n}"
        data-azione="tavolo-meta" data-id="${esc(id)}" data-a="${n}">${tuo(n) ? "te" : esc(nomeClub(n))}</button>`).join("")}</div></div>`;
  };
  const scelti = t.mosse.filter((m) => m.da === da).map((m) => m.id), lato = mia ? "dai" : "ricevi";
  const giocatori = t.ruolo === "scelte" ? [] : rosa.giocatori.filter((g) => !t.ruolo || g.ruolo === t.ruolo)
    .map((g) => conMete(g.id, voceScambio(g, lato, scelti, "tavolo-tocca")));
  const scelte = t.ruolo && t.ruolo !== "scelte" ? [] : [...new Set(rosa.scelte.map((x) => x.anno))].sort((x, y) => x - y)
    .map((anno) => `<div class="gruppo-scelte">Draft della stagione ${anno}</div>${rosa.scelte.filter((x) => x.anno === anno && x.tipo !== "diritto")
      .map((x) => conMete(x.id, voceSceltaScambio(x, lato, scelti, "tavolo-tocca"))).join("")}`);
  const filtri = [["", "Tutti"], ...Object.keys(NOMI_RUOLI).map((k) => [k, maiuscola(NOMI_RUOLI[k][1])]), ["scelte", "Scelte"]];
  return `<div class="carta"><h3>${mia ? "Che cosa dai" : `Che cosa dà ${nome}`}</h3>
      <div class="chips filtri-scambio">${filtri.map(([k, n]) => `<button class="chip ${t.ruolo === k ? "attiva" : ""}" data-azione="tavolo-ruolo" data-ruolo="${k}">${n}</button>`).join("")}</div>
      ${mia ? "" : testoProgetto(rosa.progetto)}
      ${t.ruolo === "scelte" && mia ? `<p class="tenue piccolo">Una scelta protetta, la migliore o la peggiore di due: preparala nello scambio a due e poi aggiungi l'altro club.</p>` : ""}
      ${mete.length ? soldiTavolo(parte, mete) : ""}
      <div class="lista">${[...giocatori, ...scelte].join("") || '<p class="tenue piccolo">Nessuno.</p>'}</div></div>`;
}

function soldiTavolo(parte, mete) {
  const da = parte.club.numero, massimo = parte.crediti_massimi, mia = tuo(da), nome = esc(parte.club.nome);
  if (massimo <= 0) return `<p class="tenue piccolo">Crediti: adesso ${mia ? "non ne hai" : `${nome} non ne ha`} da dare.</p>`;
  return `<div class="soldi-tavolo">${mete.map((n) => {
    const k = `${da}-${n}`, ora = tavolo.soldi[k] || 0;
    const valori = Array.from({ length: Math.round(massimo / PASSO_CREDITI) + 1 }, (_, i) => i * PASSO_CREDITI);
    if (!valori.includes(ora)) valori.push(ora);
    return `<div class="campo"><label for="tv-cr-${k}">Crediti a ${tuo(n) ? "te" : esc(nomeClub(n))}</label>
        <select id="tv-cr-${k}" data-tavolo-soldi="${k}">${opzioniSelect(valori.map((x) => [x, x ? cr(x) : "nessuno"]), ora)}</select></div>`;
  }).join("")}</div>`;
}

function barraTavolo(a) {
  const t = tavolo, vuoto = !t.mosse.length && !Object.keys(t.soldi).length;
  const senza = a.parti.find((p) => !p.dai || !p.ricevi.length);
  const nome = senza && (tuo(senza.club.numero) ? "Tu" : senza.club.nome);
  const perche = t.club.includes(null) ? "Scegli l'altro club."
    : senza ? (nome === "Tu" ? `Non ${senza.dai ? "ricevi" : "dai"} ancora niente.` : `${nome} non ${senza.dai ? "riceve" : "dà"} ancora niente.`)
      : a.problemi.length ? `${maiuscola(a.problemi[0])}.` : "";
  return `<div class="barra-scambio">${perche ? `<p class="${tavoloCompleto(a) ? "t-rossa" : "tenue"} piccolo">${esc(perche)}</p>` : ""}
      <div class="bottoni"><button class="bottone" data-azione="rivedi-tavolo" ${a.ammesso && !t.club.includes(null) ? "" : "disabled"}>Proponi ${t.club.length > 2 ? "ai tre club" : "ai due club"}</button>
        ${vuoto ? "" : '<button class="bottone secondario" data-azione="tavolo-azzera">Azzera</button>'}</div></div>`;
}

// LEG280: chi ha detto sì, chi no e perché, e che cosa aggiungere perché dicano tutti sì
function cartaRispostaTavolo() {
  const r = tavolo.risposta;
  if (!r) return "";
  const righe = r.risposte.map((x) => `<li>${x.accetta ? `<b>${esc(x.club.nome)}</b> dice <b class="t-verde">sì</b>` : `<b>${esc(x.club.nome)}</b> dice <b class="t-rossa">no</b>: «${esc(x.motivo)}»`}</li>`).join("");
  const no = r.risposte.filter((x) => !x.accetta).length;
  const via = r.rilancio ? `<p class="piccolo"><b>Così direbbero tutti sì:</b></p>${elencoDifferenze(differenzeTavolo(r.rilancio))}
      <div class="bottoni"><button class="bottone piccolo" data-azione="tavolo-rilancio">Proponi così</button>
        <button class="bottone piccolo secondario" data-azione="tavolo-prepara">Mettilo nello scambio</button></div>`
    : `<p class="tenue piccolo">Cambia lo scambio qui sotto e riprova quanto vuoi: ogni no rende un po' più esigente solo chi l'ha detto.</p>`;
  return `<div class="carta avvertenza risposta-scambio"><h3>${no === 1 ? "Un club dice di no" : `${no} club dicono di no`}</h3><ul class="differenze">${righe}</ul>${via}</div>`;
}

function differenzeTavolo({ in_piu: piu, in_meno: meno }) {
  const chi = (n) => esc(nomeClub(n)), crediti = (x) => x.tipo === "crediti";
  const prima = (x) => crediti(x) && meno.find((y) => crediti(y) && y.da === x.da && y.a === x.a);
  return [...piu.map((x) => (prima(x) ? `Dai a ${chi(x.a)} <b>${crediti1(x.importo)}</b> invece di ${cr(prima(x).importo)}` : `Dai anche <b>${esc(x.nome)}</b> a ${chi(x.a)}`)),
    ...meno.filter((x) => !piu.some((y) => prima(y) === x)).map((x) => `Non ricevi più <b>${esc(x.nome)}</b> da ${chi(x.da)}`)];
}

async function rivediTavolo() {
  if (!tavoloInPari()) await caricaTavolo();
  const a = tavolo && tavolo.anteprima;
  if (!a || !a.ammesso || !tavoloInPari()) return;
  const da = (n) => (tuo(n) ? "da te" : `da ${esc(nomeClub(n))}`);
  apriFoglio(`<h2 id="riepilogo-tavolo">Scambio a ${a.parti.length} squadre</h2>
    ${a.parti.map((p) => `<div class="carta offerta"><h3>${mini(p.club)} ${tuo(p.club.numero) ? "Ricevi" : `${esc(p.club.nome)} riceve`}</h3>
      ${p.ricevi.map((x) => `${elementoScambio(x)}<div class="tenue piccolo da-chi">${da(x.da)}</div>`).join("")}</div>`).join("")}
    <div class="carta">${effettiScambio(a.effetti)}${notaIncedibili(a.parti.flatMap((p) => p.ricevi.filter((x) => tuo(x.da))))}</div>
    <p class="piccolo">Se dicono tutti sì, lo scambio è fatto subito. Se qualcuno dice no ti spiega perché, e se basta poco ti diciamo che cosa aggiungere.</p>
    <div class="bottoni"><button class="bottone" data-azione="proponi-tavolo">Proponi</button>
      <button class="bottone secondario" data-azione="indietro">Modifica</button></div>`);
}

async function proponiTavolo(mosse = mosseTavolo()) {
  const t = tavolo, club = clubTavolo();
  let s;
  try {
    s = await chiama("proponi_scambio_multiplo", { club, mosse }, "I club valutano la proposta…");
  } catch (e) {
    return avviso(e.message);
  }
  if (s && s.fase) stato = s;
  const r = s.risposta_multipla;
  if (r.accettato) {
    azzeraScambio();
    tavolo = null;
    chiudiFoglio();
    disegna();
    return avviso(`Scambio a ${club.length + 1} squadre fatto`, true);
  }
  mettiMosse(mosse);
  t.risposta = r;
  disegna();
  if ($("#riepilogo-tavolo")) indietro();
  await caricaTavolo();
  $(".foglio-corpo").scrollTop = 0;
}

async function rilanciaTavolo() {
  const { mosse } = tavolo.risposta.rilancio;
  if (await conferma({ titolo: "Proponi lo scambio così?", testo: "Dicono tutti sì: lo scambio si fa subito.", si: "Proponi" })) return proponiTavolo(mosse);
}

// ------------------------------------------------------------ Lega
// DEC109: le sezioni in tre gruppi; ogni gruppo si riapre sull'ultima sezione vista
const NOMI_SEZIONI = { summer: "Summer League", classifica: "Classifica", risultati: "Risultati", calendario: "Calendario", final_eight: "Final Eight",
  all_star: "All-Star", playoff: "Playoff", club: "Club", leader: "Leader", giocatori: "Team leader", squadre: "Squadre", grafici: "Grafici", albo: "Albo", premi: "Premi", draft: "Draft", riunioni: "Riunioni" };
const GRUPPI_LEGA = [["stagione", "Stagione", ["summer", "classifica", "risultati", "calendario", "final_eight", "all_star", "playoff", "club"]],
  ["statistiche", "Statistiche", ["leader", "giocatori", "squadre", "grafici"]], ["storia", "Storia", ["albo", "premi", "draft", "riunioni"]]];
const ultimaLega = { stagione: "classifica", statistiche: "leader", storia: "albo" };
const NOMI_LEADER = { punti: "Punti", rimbalzi: "Rimbalzi", assist: "Assist", recuperi: "Recuperi", stoppate: "Stoppate", valutazione: "Valutazione",
  triple: "Triple", tiri_pct: "% tiro", "3p": "% da tre", tl: "% liberi", ts: "TS%", doppie_doppie: "Doppie doppie", triple_doppie: "Triple doppie" };
// DEC81: le statistiche di squadra: [voce, sigla, nome, meglio se bassa]
const VOCI_SQUADRE = [["netto", "NET", "differenza tra i due rating"], ["offensivo", "OFF", "rating offensivo: punti segnati ogni 100 possessi"],
  ["difensivo", "DIF", "rating difensivo: punti subiti ogni 100 possessi, meglio se basso", true], ["ritmo", "RIT", "ritmo: possessi ogni 48 minuti"],
  ["punti", "PT", "punti a partita"], ["subiti", "SUB", "punti subiti a partita", true], ["tiri_pct", "TIR%", "percentuale di tiro"],
  ["3p", "3P%", "percentuale da tre"], ["tl", "TL%", "percentuale ai liberi"], ["efg", "eFG%", "percentuale di tiro in cui un canestro da tre vale una volta e mezza"],
  ["rimbalzi", "RIM", "rimbalzi a partita"], ["assist", "AST", "assist a partita"], ["palle_perse", "PP", "palle perse a partita", true]];
let sceltaSquadre = { voce: "netto", competizione: "regular" };
const GIOCATORI_LEGA = 25;   // righe della tabella di tutta la lega; poi «Mostra altri»
const PRIMI_GIOCATORI = () => ({ club: null, competizione: "regular", vista: "migliori", voce: "PT", su: false, quanti: GIOCATORI_LEGA });   // club: null = il tuo, 0 = tutta la lega
let sceltaGiocatori = PRIMI_GIOCATORI(), giocatoriVisti = null;
let giornataRisultati = null, clubRisultati = null;   // null: l'ultima giornata, tutte le squadre
let sceltaGrafici = { vista: "squadra", rivale: null, voce: "punti" };   // DEC133
let sezioneLega = "classifica";
let vistaClassifica = "vittorie";   // DEC127: vittorie o forza; DEC147: con le conference anche totale
let vistaDraft = "giovani";         // DEC128: giovani o mock
let vistaStelle = "partita";        // DEC135: partita, gare o giovani
let sceltaLeader = { statistica: "punti", competizione: "regular", ordine: "media" };
let stagionePremi = "";
let stagioneRitiri = "";   // DEC152: la stagione dei ritiri che si guarda; vuota = l'ultima finita
// DEC43: albo della lega
// DEC109: l'albo si apre sulla vetrina dei primati; ogni gruppo ha i suoi tipi di record
const GRUPPI_ALBO = [["gara", "Gara", [["gara", "Giocatori"], ["squadra", "Squadre"]]], ["stagione", "Stagione", [["stagione", "Medie"], ["stagione_totali", "Totali"]]],
  ["carriera", "Carriera", [["carriera_medie", "Medie"], ["carriera", "Totali"], ["palmares", "Palmarès"]]], ["playoff", "Playoff", [["playoff", "Totali"]]]];
const NOMI_TIPI = { gara: "in una gara", squadra: "record di squadra", stagione: "media di una stagione", stagione_totali: "totale di una stagione",
  carriera: "totale in carriera", carriera_medie: "media in carriera", playoff: "totale nei playoff", palmares: "palmarès" };
const NOMI_ALBO = { punti: "Punti", rimbalzi: "Rimbalzi", assist: "Assist", recuperi: "Recuperi", stoppate: "Stoppate", t3f: "Triple",
  valutazione: "Valutazione", partite: "Partite", punti_squadra: "Punti segnati", scarto: "Scarto", punti_due: "Punti delle due squadre",
  titoli: "Titoli", mvp: "MVP", quintetto: "Quintetti ideali", all_star: "All-Star", canestri: "Canestri", tlf: "Liberi segnati", rimbalzi_offensivi: "Rimbalzi offensivi",
  rimbalzi_difensivi: "Rimbalzi difensivi", piu_meno: "+/−", minuti: "Minuti", palle_perse: "Palle perse", falli: "Falli",
  doppie_doppie: "Doppie doppie", triple_doppie: "Triple doppie", da_30: "Partite da 30 punti", da_40: "Partite da 40 punti", da_50: "Partite da 50 punti", da_60: "Partite da 60 punti",
  tiri_pct: "% tiro", "3p": "% da tre", tl: "% liberi", ts: "TS%" };
let sezioneAlbo = "record";
let sceltaAlbo = { tipo: "gara" };
let alboVisto = null;    // l'ultima lettura dell'albo: la classifica intera di una voce si apre da qui

// LEG259: con le conference la classifica è divisa in Est e Ovest, ognuna con i suoi posti e il suo distacco
function gruppiClassifica(cl) {
  if (!cl.gruppi.length) return [{ nome: null, righe: cl.righe }];
  const riga = new Map(cl.righe.map((r) => [r.club.numero, r]));
  return cl.gruppi.map((g) => ({ nome: g.nome, righe: g.club.map((k, i) => ({ ...riga.get(k), posizione: i + 1, distacco: riga.get(k).distacco - riga.get(g.club[0]).distacco })) }));
}

// DEC147: con le conference anche la classifica di tutta la lega; i posti ai playoff restano quelli della conference
function righeTotali(cl) {
  const posto = new Map(gruppiClassifica(cl).flatMap((g) => g.righe.map((r) => [r.club.numero, { conference: g.nome, posto: r.posizione }])));
  return cl.righe.map((r) => ({ ...r, ...posto.get(r.club.numero) }));
}

function tabellaClassifica(cl, totale = false) {
  const z = cl.zone, di = totale ? " di ogni conference" : "";
  const zona = (n) => (n <= z.playoff ? "z-playoff" : n <= z.play_in ? "z-playin" : "");
  const righe = cl.righe.map((r) => `<tr class="${r.club.numero === stato.club.numero ? "mia" : ""} ${zona(r.posto || r.posizione)}" data-rosa="${r.club.numero}" tabindex="0">
    <td class="sx fisso"><span class="club-riga"><b class="num">${r.posizione}</b>${mini(r.club)}<span>${esc(r.posto ? nomeBreve(r.club.nome) : r.club.nome)}${r.posto ? `<span class="sotto-nome">${r.posto}° a ${esc(r.conference)}</span>` : ""}</span></span></td>
    <td>${r.vinte}</td><td>${r.perse}</td><td>${num(r.percentuale * 100, 0)}</td><td>${r.distacco ? num(r.distacco, r.distacco % 1 ? 1 : 0) : "–"}</td>
    <td>${esc(r.striscia)}</td><td>${r.ultime[0]}-${r.ultime[1]}</td></tr>`).join("");
  return `<div class="scorre"><table class="tabella classifica"><thead><tr><th class="sx fisso">Club</th><th>V</th><th>P</th><th>%</th><th>Dist.</th><th>Serie</th><th>Ult. 10</th></tr></thead>
    <tbody>${righe}</tbody></table></div>
    <p class="tenue piccolo"><span class="zona z-playoff"></span> playoff (le prime ${z.playoff}${di})${z.play_in > z.playoff ? ` · <span class="zona z-playin"></span> play-in (fino ${allaN(z.play_in)})` : ""}. Tocca un club per la sua rosa.</p>`;
}

// DEC127, LEG275: la classifica di forza. Prima della stagione dice anche chi sono i più forti di ogni club
function cartaForza(fo) {
  const prima = !fo.giornata;
  const mio = fo.righe.find((r) => r.club.numero === stato.club.numero);
  const righe = fo.righe.map((r) => `<tr class="${r === mio ? "mia" : ""}" data-rosa="${r.club.numero}" tabindex="0">
    <td class="sx"><span class="club-riga"><b class="num">${r.posizione}</b>${mini(r.club)}<span>${esc(r.club.nome)}${prima ? `<span class="sotto-nome">${r.stelle.map(esc).join(", ")}</span>` : ""}</span></span></td>
    ${prima ? "" : `<td class="stretta">${saltoUscita(r, r.prima == null)}</td><td class="stretta">${r.vinte}-${r.perse}</td>`}</tr>`);
  const testa = prima ? "" : '<thead><tr><th class="sx">Club</th><th></th><th>V-P</th></tr></thead>';
  return `<div class="carta"><h3>Classifica di forza · ${esc(fo.quando)}</h3>
    <p class="tenue piccolo">Le squadre dalla più forte, secondo gli esperti${mio ? `: ti mettono ${alN(mio.posizione)} posto su ${fo.righe.length}` : ""}. ${prima
      ? "Prima della stagione conta solo la rosa. Si aggiorna alla fine di ogni mese." : "Contano la rosa di oggi e, sempre di più, i risultati, soprattutto dell'ultimo mese. Le frecce dicono chi sale e chi scende."}</p>
    ${prima ? tabellaAPezzi(testa, righe, 0, Math.min(righe.length, 10)) : `<table class="tabella">${testa}<tbody>${righe.join("")}</tbody></table>`}</div>`;
}

// DEC127, LEG276: i primi 10 per l'MVP
function cartaCorsa(co) {
  if (!co.righe.length) return "";
  const righe = co.righe.map((r) => `<tr class="${r.numero === stato.club.numero ? "mia" : ""}" data-giocatore="${esc(r.id)}" tabindex="0"><td>${r.posizione}</td>
    <td class="sx"><span class="club-riga">${mini(r.colori)}<span>${nomeG(r)}<span class="sotto-nome">${num(r.cifre.punti)} PT · ${num(r.cifre.rimbalzi)} RIM · ${num(r.cifre.assist)} AST</span></span></span></td>
    <td class="stretta">${saltoUscita(r, co.prima_uscita)}</td><td><b>${num(r.cifre.valutazione)}</b><span class="sotto-nome">${r.squadra[0]}-${r.squadra[1]}</span></td></tr>`).join("");
  return `<div class="carta"><h3>Corsa all'MVP · ${esc(co.quando)}</h3>
    <table class="tabella"><thead><tr><th></th><th class="sx">Giocatore</th><th></th><th>VAL</th></tr></thead><tbody>${righe}</tbody></table>
    <p class="tenue piccolo">Contano la valutazione a partita (VAL) e le vittorie della squadra, qui sotto alla valutazione. Si aggiorna alla fine di ogni mese.</p></div>`;
}

// DEC128, LEG277: a ogni scelta il giovane che gli esperti si aspettano; dal draft in poi anche com'è andata davvero
function cartaMock(mo) {
  const riga = (r) => {
    const g = r.giocatore, v = r.vera;
    const giusta = v && v.numero === r.numero && v.club.numero === r.club.numero;
    const esito = !v ? "" : giusta ? ' · <span class="t-verde">indovinata</span>' : ` · preso ${allaN(v.numero)} da ${esc(nomeBreve(v.club.nome))}`;
    return `<button class="voce ${r.club.numero === stato.club.numero ? "mia" : ""}" data-giocatore="${esc(g.id)}"><b class="num">${r.numero}</b>${mini(r.club)}
      <div class="corpo"><div class="nome">${nomeG(g)}</div><div class="dett">${esc(r.club.nome)}${r.origine ? ` (da ${esc(nomeBreve(r.origine.nome))})` : ""} · ${esc(g.pos)}, ${g.eta} anni${esito}</div></div>
      <div class="valore">${ovB(g.stima, g.stima)}<small>${saltoUscita({ prima: r.prima, posizione: r.numero }, mo.prima_uscita) || "stima"}</small></div></button>`;
  };
  const giri = [...new Set(mo.scelte.map((r) => r.giro))];
  const mie = mo.scelte.filter((r) => r.club.numero === stato.club.numero);
  const lista = (n) => aPezzi(mo.scelte.filter((r) => r.giro === n).map(riga));
  return `<div class="carta"><h3>Mock draft · ${esc(mo.quando)}</h3>
    <p class="tenue piccolo">Che cosa si aspettano gli esperti: guardano la stima di ogni giovane, il ruolo che manca al club e le voci che girano, e a volte sbagliano. ${mo.fatte
      ? `${mo.fatte < mo.scelte.length ? "Finora hanno" : "Hanno"} indovinato ${mo.indovinate === 1 ? "1 scelta" : `${mo.indovinate} scelte`} su ${mo.fatte}.`
      : mo.quando === "dopo la lotteria" ? "L'ordine è quello vero." : `L'ordine è quello ${mo.quando === "prima della stagione" ? "che ci si aspetta" : "della classifica di quel momento"}: si aggiorna ogni mese e dopo la lotteria.`}</p>
    ${mie.length ? `<p class="piccolo">Per te: ${mie.map((r) => `${allaN(r.numero)} <button class="link" data-giocatore="${esc(r.giocatore.id)}">${nomeG(r.giocatore)}</button>`).join(", ")}.</p>` : '<p class="piccolo">Non hai scelte in questo draft.</p>'}
    <div class="lista">${lista(giri[0])}</div></div>${gruppo("", giri.slice(1).map((n) => tendina(`mock-giro-${n}`, `<div class="carta"><h3>Giro ${n}</h3><div class="lista">${lista(n)}</div></div>`, `${mo.scelte.filter((r) => r.giro === n).length} scelte`)))}`;
}

// DEC126, LEG274: la classifica delle giornate di coppa e le partite dell'utente che contano
function cartaGirone(fe) {
  const g = fe.girone;
  const segno = (n) => (n > 0 ? "+" : "") + num(n, g.a_partita ? 1 : 0);
  const righe = g.righe.map((r) => `<tr class="${r.club.numero === stato.club.numero ? "mia" : ""} ${r.posizione <= g.passano ? "z-playoff" : ""}" data-rosa="${r.club.numero}" tabindex="0">
    <td class="sx fisso"><span class="club-riga"><b class="num">${r.posizione}</b>${mini(r.club)}<span>${esc(r.club.nome)}</span></span></td>
    <td>${r.vinte}</td><td>${r.perse}</td><td>${r.vinte + r.perse ? segno(r.differenza) : "–"}</td></tr>`).join("");
  return `<div class="carta"><h3>Classifica della coppa</h3>
    <p class="tenue piccolo">${g.finita ? "" : `${g.giocate ? `Giocate ${g.giocate} giornate su ${g.gare.length}. ` : ""}`}Contano ${g.gare.length} giornate di campionato estratte prima della stagione. Le prime ${g.passano} vanno alla ${esc(fe.nome)}: prima ${g.a_partita ? "la percentuale di vittorie" : "le vittorie"}, poi la differenza punti${g.a_partita ? " a partita, perché chi riposa ne gioca una di meno" : ""}.</p>
    ${g.giocate ? `<table class="tabella classifica"><thead><tr><th class="sx fisso">Club</th><th>V</th><th>P</th><th>Diff.</th></tr></thead><tbody>${righe}</tbody></table>
    <p class="tenue piccolo"><span class="zona z-playoff"></span> ${g.finita ? "qualificate" : "oggi qualificate"}. Tocca un club per la sua rosa.</p>` : ""}</div>`;
}

const carteGareCoppa = (g) => `<div class="carta"><h3>Le tue partite di coppa</h3><table class="tabella"><tbody>${g.gare.map((x) => (x.riposo
  ? `<tr><td class="sx tenue">${dataCorta(x.data)} · riposo</td><td></td></tr>`
  : `<tr ${x.dettaglio ? `class="toccabile" data-partita="${esc(x.chiave)}" tabindex="0"` : ""}><td class="sx"><div class="tenue piccolo">${dataCorta(x.data)} · giornata ${x.giornata}</div><span class="club-riga">${x.neutro ? "in campo neutro con" : x.in_casa ? "in casa con" : "a casa di"} ${mini(x.avversario)}<span>${esc(x.avversario.nome)}</span></span></td><td>${x.giocata ? `<b class="${x.vinta ? "t-verde" : "t-rossa"}">${x.vinta ? "V" : "P"}</b> ${x.punti[0]}-${x.punti[1]}` : ""}</td></tr>`)).join("")}</tbody></table></div>`;

// LEG257, LEG258: quante vittorie servono e come si formano gli accoppiamenti
const testoSerie = (po) => `${po.vittorie[0] === po.vittorie.at(-1) ? `Serie al meglio di ${2 * po.vittorie[0] - 1}` : `Primo turno al meglio di ${2 * po.vittorie[0] - 1}, poi al meglio di ${2 * po.vittorie.at(-1) - 1}`}.${po.scelta ? " Al primo turno le migliori scelgono l'avversario." : ""}${po.gruppi.length ? " Est e Ovest si incontrano solo in finale." : ""}`;

const postoVuoto = (po) => (po.scelta ? "da scegliere" : "dal play-in");

const turniTabellone = (nomi, turni) => turni.map((t, i) => `<div class="carta"><h3>${esc(nomi[i])}</h3><div class="risultati">${t.map(rigaSerie).join("")}</div></div>`);
const premiato = (x) => (x ? `<button class="link" ${x.tecnico ? "data-tecnico" : "data-giocatore"}="${esc(x.id)}">${esc(x.nome)}</button> <span class="tenue">(${esc(x.club)})</span>` : "–");
// Le cifre a partita del premiato nella competizione del premio (le stagioni giocate prima non le hanno).
const CIFRE_PREMIO = {
  marcatore: (s) => `${num(s.punti)} punti a partita`,
  difensore: (s) => `${num(s.recuperi)} REC · ${num(s.stoppate)} STO · ${num(s.rimbalzi)} RIM · ${num(s.valutazione)} VAL`,
  migliorato: (s) => (s.valutazione_prima != null ? `valutazione da ${num(s.valutazione_prima)} a ${num(s.valutazione)} · ` : "")
    + `${num(s.punti)} PT · ${num(s.rimbalzi)} RIM · ${num(s.assist)} AST`,
  allenatore: (s) => `${s.vinte}-${s.perse}, ne erano attese ${s.attese}`,   // DEC136
  gara_tre: (s) => `${s.finale} punti in finale`,                            // DEC135
  gara_schiacciate: (s) => `${s.finale} su 100 in finale`,
  gara_abilita: (s) => `${num(s.finale)} secondi in finale`,
};
CIFRE_PREMIO.quintetto_difensivo = CIFRE_PREMIO.difensore;
const cifrePremio = (k, x) => {
  const s = x && x.cifre;
  if (!s) return "";
  if (k === "mvp_all_star" || k === "mvp_giovani") return `${s.punti} PT · ${s.rimbalzi} RIM · ${s.assist} AST · ${s.valutazione} VAL`;   // una partita sola
  const testo = CIFRE_PREMIO[k] ? CIFRE_PREMIO[k](s) : `${num(s.punti)} PT · ${num(s.rimbalzi)} RIM · ${num(s.assist)} AST · ${num(s.valutazione)} VAL`;
  return s.partite == null ? testo : `${testo} · ${partite1(s.partite)}`;
};
const PREMI_WEEKEND = ["mvp_giovani", "gara_tre", "gara_schiacciate", "gara_abilita"];   // DEC135
const PREMI_DURANTE = ["all_star", "mvp_all_star", ...PREMI_WEEKEND, "mese", "settimana"];   // DEC76: non aspettano la fine della stagione
const righePremio = (k, v, prima = () => "") => (Array.isArray(v) ? v : [v]).map((x) => {
  const c = cifrePremio(k, x);
  return `<div class="premiato">${prima(x)}${premiato(x)}${c ? `<div class="tenue piccolo">${c}</div>` : ""}</div>`;
}).join("");

// ---------------- DEC125: gli avvisi dei trofei
// Dopo un'azione il motore dice quali premi sono stati assegnati. Settimana, mese, convocati e Summer League: una striscia
// sotto alla testata, che va via da sola. Coppa, titolo, All-Star Game e premi della stagione: una schermata, con dentro
// anche i piccoli se si è simulato un pezzo di stagione.
const TROFEI_GRANDI = ["titolo", "premi", "coppa", "all_star"];   // in quest'ordine, dal più importante
const COPPA_SVG = '<svg class="coppa" viewBox="0 0 48 48" aria-hidden="true"><path d="M14 6h20v12a10 10 0 0 1-20 0V6ZM14 10H6c0 7 3 11 9 12M34 10h8c0 7-3 11-9 12" fill="none" stroke="currentColor" stroke-width="3" stroke-linejoin="round"/><path d="M14 6h20v12a10 10 0 0 1-20 0V6Z" fill="currentColor"/><path d="M24 28v8M15 42h18l-2-6H17l-2 6Z" fill="currentColor" stroke="currentColor" stroke-width="2.4" stroke-linejoin="round"/></svg>';
const elencoNomi = (xs) => xs.map((x) => esc(x.nome)).join(", ").replace(/, ([^,]*)$/, " e $1");
const TESTI_TROFEI = {   // titolo e riga sotto di un premio piccolo
  settimana: (x) => [`Giocatore della settimana (${esc(x.quando)})`, premiatoBreve(x)],
  mese: (x) => [`Giocatore del mese${x.conference ? ` dell'${esc(x.conference)}` : ""} (${esc(x.quando)})`, premiatoBreve(x)],   // LEG311
  convocati: (x) => (x.miei.length ? [`${x.miei.length === 1 ? "Convocato" : "Convocati"} all'All-Star Game`, elencoNomi(x.miei)] : ["All-Star Game: ecco i 24 convocati", `In testa ai voti ${elencoNomi(x.capitani)}`]),
  summer: (x) => [`${esc(x.club.nome)} vince la Summer League`, x.premiato ? `MVP ${esc(x.premiato.nome)}` : ""],
};
const premiatoBreve = (x) => `${esc(x.premiato.nome)}, ${x.mio ? "della tua squadra" : esc(x.club.nome)} · ${cifrePremio(x.tipo, x.premiato).split(" · ").slice(0, 3).join(" · ")}`;

// Più premi piccoli insieme: in una riga chi li ha vinti; se sono tanti si parla solo dei tuoi, il resto con un tocco
function rigaPremi(xs) {
  const nomi = { settimana: "settimana", mese: "mese", convocati: "All-Star", summer: "Summer League" };
  const uno = (x) => `${nomi[x.tipo]}${x.conference ? ` a ${esc(x.conference)}` : ""}: ${x.tipo === "convocati" ? (x.miei.length ? elencoNomi(x.miei) : "ecco i convocati") : esc(x.premiato ? x.premiato.nome : x.club.nome)}`;
  const miei = xs.filter((x) => x.mio);
  if (xs.length <= 3) return maiuscola(xs.map(uno).join(" · "));
  return miei.length ? `${miei.length === 1 ? "Uno è tuo" : `${miei.length} sono tuoi`} · ${miei.slice(-2).map(uno).join(" · ")}` : "Tocca per vedere chi li ha vinti";
}

const vocePremio = (x) => `<div class="voce"><div class="corpo"><div class="nome">${esc(nomePremio(x.premio))}</div><div class="dett">${righePremio(x.premio, x.premiato)}</div></div></div>`;

let trofeiVisti = [], timerStriscia;
function mostraTrofei(s) {
  $("#striscia").hidden = true;
  trofeiVisti = (s && s.trofei) || [];
  if (!trofeiVisti.length) return;
  if (trofeiVisti.some((x) => TROFEI_GRANDI.includes(x.tipo))) return apriFoglio(htmlTrofei(trofeiVisti));
  const miei = trofeiVisti.filter((x) => x.mio);
  const [titolo, sotto] = trofeiVisti.length === 1 ? TESTI_TROFEI[trofeiVisti[0].tipo](trofeiVisti[0]) : [`${trofeiVisti.length} premi assegnati`, rigaPremi(trofeiVisti)];
  const el = $("#striscia");
  el.className = `striscia${miei.length ? " mio" : ""}`;
  el.innerHTML = `<button data-azione="striscia">${COPPA_SVG}<span><b>${titolo}</b><small>${sotto}</small></span></button><button class="chiudi-striscia" data-azione="chiudi-striscia" aria-label="Chiudi">✕</button>`;
  el.style.top = `${Math.max(8, $("#testata").getBoundingClientRect().bottom + 8)}px`;
  el.hidden = false;
  clearTimeout(timerStriscia);
  timerStriscia = setTimeout(() => { el.hidden = true; }, 7000);
}

function toccaStriscia() {
  $("#striscia").hidden = true;
  const [x] = trofeiVisti;
  if (trofeiVisti.length > 1) return apriFoglio(htmlTrofei(trofeiVisti));
  if (x.tipo !== "convocati" && x.premiato) return apriGiocatore(x.premiato.id);
  scheda = "lega";
  sezioneLega = x.tipo === "convocati" ? "all_star" : "summer";
  inCima();
  return disegna();
}

function cartaTrofeo(x) {
  const mvp = (nome, p) => (p ? `<p class="mvp-trofeo"><span>${nome}</span>${premiato(p)}<small class="tenue">${cifrePremio(x.tipo === "all_star" ? "mvp_all_star" : x.tipo, p)}</small></p>` : "");
  const [a, b] = x.club ? x.club.colori : ["#d9a400", "#fff"];
  const testa = (titolo, nome, grande) => `<div class="fascia-trofeo" style="background:linear-gradient(100deg, ${esc(a)} 0 70%, ${esc(b)} 70% 78%, ${esc(a)} 78%)"></div>
    ${COPPA_SVG}<h3>${titolo}</h3>${grande ? `<div class="club-trofeo">${stemma(x.club.colori, x.club.sigla)}<b>${esc(nome)}</b></div>` : ""}`;
  let dentro = "";
  if (x.tipo === "coppa") dentro = testa(`${x.mio ? "La coppa è tua" : esc(x.nome)}`, x.club.nome, true) + `<p>${x.mio ? "Hai vinto" : "Vince"} la ${esc(x.nome)} della stagione ${x.stagione}.</p>` + mvp("MVP", x.premiato);
  if (x.tipo === "titolo") dentro = testa(x.mio ? "Il titolo è tuo" : `Campioni della stagione ${x.stagione}`, x.club.nome, true) + `<p>${x.mio ? `Hai vinto il titolo della stagione ${x.stagione}.` : "Vince i playoff e il titolo."}</p>` + mvp("MVP delle finali", x.premiato);
  if (x.tipo === "all_star") {
    const [i, j] = x.punti[0] > x.punti[1] ? [0, 1] : [1, 0];
    dentro = testa("All-Star Game") + `<p><b>${esc(x.squadre[i])}</b> batte ${esc(x.squadre[j])} <span class="intero">${x.punti[i]}–${x.punti[j]}.</span></p>${mvp("MVP", x.premiato)}
      ${x.miei.length ? `<p class="piccolo">${x.miei.length === 1 ? "Convocato della tua squadra" : "Convocati della tua squadra"}: ${elencoNomi(x.miei)}.</p>` : ""}
      ${(x.weekend || []).length ? `<div class="lista">${x.weekend.map(vocePremio).join("")}</div>` : ""}`;
  }
  if (x.tipo === "premi") {
    const altri = Object.keys(SC().premi).filter((k) => k !== "mvp" && x.premi[k] && !Array.isArray(x.premi[k]));
    const tuoi = Object.keys(SC().premi).filter((k) => Array.isArray(x.premi[k])).map((k) => [k, x.premi[k].filter((p) => p.numero === stato.club.numero)]).filter(([, xs]) => xs.length);
    dentro = testa(`MVP della stagione ${x.stagione}`) + mvp("", x.premi.mvp) + `<div class="lista">${altri.map((k) => `<div class="voce"><div class="corpo"><div class="nome">${esc(nomePremio(k))}</div><div class="dett">${righePremio(k, x.premi[k])}</div></div></div>`).join("")}</div>
      ${tuoi.map(([k, xs]) => `<p class="piccolo">Dei tuoi nel ${esc(nomePremio(k).toLowerCase())}: <b>${elencoNomi(xs)}</b>.</p>`).join("")}<p class="tenue piccolo">I quintetti e tutti i premi sono in Lega, sotto Premi.</p>`;
  }
  return `<div class="carta trofeo${x.mio ? " mio" : ""}">${dentro}${x.mio && x.tipo !== "all_star" ? `<div class="coriandoli" aria-hidden="true">${"<i></i>".repeat(14)}</div>` : ""}</div>`;
}

function htmlTrofei(xs) {
  const grandi = TROFEI_GRANDI.flatMap((t) => xs.filter((x) => x.tipo === t)), piccoli = xs.filter((x) => !TROFEI_GRANDI.includes(x.tipo)).reverse();
  const righe = piccoli.map((x) => {
    const [titolo, sotto] = TESTI_TROFEI[x.tipo](x);
    return `<div class="voce ${x.mio ? "mia" : ""}"><div class="corpo"><div class="nome">${titolo}</div><div class="dett">${x.premiato && x.tipo !== "summer" ? righePremio(x.tipo, x.premiato) : sotto}</div></div></div>`;
  });
  return `<h2>${grandi.length === 1 && !piccoli.length ? "Trofeo assegnato" : "Trofei assegnati"}</h2><div class="trofei">${grandi.map(cartaTrofeo).join("")}
    ${righe.length ? `<div class="carta"><h3>${grandi.length ? "E intanto" : "Premi"}</h3><div class="lista">${aPezzi(righe, 6)}</div></div>` : ""}</div>
    <div class="bottoni"><button class="bottone" data-chiudi>Continua</button></div>`;
}

// ---------------- DEC46: calendario a mese e «gioca fino a una data» (le date le dà il motore, LEG156)
let calVista = "mese";        // mese o elenco
let calMese = null;           // {stagione, mese: "AAAA-MM"} scelto con le frecce; null = il mese della prossima gara
let calScelta = null;         // il giorno scelto per «Simula fino a»
let calDati = null;           // l'ultimo calendario letto, aggiornato giornata per giornata mentre si gioca
let calCorre = null;          // mentre si gioca: {n, tot}
let calAppena = null;         // il giorno della gara appena arrivata (per l'animazione)
const RITMO_CALENDARIO = 220; // millisecondi almeno tra un risultato e il successivo
const SIGLE_EVENTI = { all_star: "AS", weekend: "AS", play_in: "PI", playoff: "PO" };
const siglaEvento = (tipo) => (tipo === "coppa" ? (COPPA() === "Final Four" ? "F4" : "F8") : SIGLE_EVENTI[tipo] || "");

// I mesi del calendario, dal primo giorno con qualcosa all'ultimo (da ottobre a giugno)
function mesiCalendario(cal) {
  const date = [...cal.gare, ...cal.altre, ...cal.eventi].map((x) => x.data).sort();
  const fine = date[date.length - 1].slice(0, 7);
  let [a, m] = date[0].slice(0, 7).split("-").map(Number);
  const mesi = [];
  for (;;) {
    const k = `${a}-${String(m).padStart(2, "0")}`;
    mesi.push(k);
    if (k >= fine) return mesi;
    m += 1;
    if (m > 12) { m = 1; a += 1; }
  }
}

const prossimeGare = (cal) => [...cal.gare.filter((g) => !g.giocata && !g.riposo), ...cal.altre.filter((g) => !g.giocata)].map((g) => g.data).sort();
function meseAutomatico(cal) {
  const prossime = prossimeGare(cal);
  if (prossime.length) return prossime[0].slice(0, 7);
  const giocate = [...cal.gare.filter((g) => g.giocata && !g.riposo), ...cal.altre].map((g) => g.data).sort();
  return (giocate.length ? giocate[giocate.length - 1] : cal.gare[0].data).slice(0, 7);
}
const meseMostrato = (cal) => (calMese && calMese.stagione === stato.stagione ? calMese.mese : meseAutomatico(cal));
// «Gioca fino a una data» arriva dal giorno della prossima giornata a quello dell'ultima che il motore lascia giocare ora
const primoGiorno = (cal) => cal.gare[cal.simula.da - 1].data;
const sceglibile = (cal, iso) => !calCorre && cal.simula && iso >= primoGiorno(cal) && iso <= cal.simula.data;

function descriviGara(g) {
  if (g.riposo) return "riposo";
  const dove = g.neutro ? "in campo neutro" : g.in_casa ? "in casa" : "in trasferta";
  const nome = g.competizione ? `${g.competizione === "coppa" ? COPPA() : g.competizione === "play_in" ? "Play-in" : "Playoff"} (${g.nome}), ` : "";
  return `${nome}${dove} contro ${g.avversario.nome}${g.rivali ? " (rivali)" : ""}${g.coppa ? ", vale anche per la coppa" : ""}${diFila(g) ? ", seconda partita in due giorni" : ""}${g.giocata ? `: ${g.vinta ? "vinta" : "persa"} ${g.punti[0]}-${g.punti[1]}` : ""}`;
}

function casellaGiorno(cal, iso, giorno, cosa, prossima) {
  const { gara, eventi } = cosa;
  const classi = ["gg"];
  let dentro = `<span class="gg-n">${giorno}</span>`;
  let attr = "";
  if (gara && gara.riposo) {
    classi.push("riposo");
    dentro += '<span class="gg-t">riposo</span>';
  } else if (gara) {
    classi.push("partita");
    if (gara.rivali) classi.push("sentita");
    if (diFila(gara)) classi.push("di-fila");
    const esito = gara.giocata ? `<b class="gg-esito">${gara.vinta ? "V" : "P"}</b>` : "";
    const segno = gara.neutro ? (gara.competizione ? "" : '<i aria-hidden="true">N</i>') : gara.in_casa ? "" : '<i aria-hidden="true">@</i>';
    dentro += `<span class="gg-avv">${segno}${mini(gara.avversario)}${esito}</span>`;
    if (gara.giocata) {
      classi.push(gara.vinta ? "vinta" : "persa");
      dentro += `<span class="gg-ris">${gara.punti[0]}-${gara.punti[1]}</span>`;
      if (gara.dettaglio) attr = `data-partita="${esc(gara.chiave)}"`;
    }
  }
  if (eventi.length) dentro += `<span class="gg-ev ev-${eventi[0].tipo}">${siglaEvento(eventi[0].tipo)}</span>`;
  else if (gara && gara.coppa) dentro += '<span class="gg-ev ev-coppa" aria-hidden="true">C</span>';   // DEC126
  const aperto = !attr && eventi.find((e) => e.chiave);   // DEC76: l'All-Star Game giocato si apre
  if (aperto) attr = `data-partita="${esc(aperto.chiave)}"`;
  if (iso === prossima) classi.push("prossima");
  if (iso === calAppena) classi.push("appena");
  if (!attr && sceglibile(cal, iso)) {
    classi.push("scegli");
    attr = `data-azione="cal-giorno" data-data="${iso}"`;
    if (calScelta && iso <= calScelta) classi.push(iso === calScelta ? "scelta" : "tratto");
  }
  const testo = [dataLunga(iso), gara ? descriviGara(gara) : "", ...eventi.map((e) => e.testo)].filter(Boolean).join(" · ");
  const tag = attr ? "button" : "div";
  return `<${tag} class="${classi.join(" ")}" ${attr} title="${esc(testo)}" aria-label="${esc(testo)}">${dentro}</${tag}>`;
}

function barraCalendario(cal) {
  if (calCorre) {
    return `<div class="cal-barra"><div class="piccolo"><b>Si gioca…</b> giornata ${calCorre.n} di ${calCorre.tot}</div>
      <div class="barra"><div style="width:${Math.round((100 * calCorre.n) / Math.max(1, calCorre.tot))}%"></div></div></div>`;
  }
  const s = cal.simula;
  if (s && calScelta) {
    const giornate = cal.gare.filter((g) => !g.giocata && g.data <= calScelta);
    const mie = giornate.filter((g) => !g.riposo).length;
    return `<div class="cal-barra scelta"><div><b>Simula fino a ${dataLunga(calScelta)}</b>
        <div class="tenue piccolo">${giornate.length === 1 ? "1 giornata" : `${giornate.length} giornate`}, ${mie === 1 ? "1 partita tua" : `${mie} partite tue`}: i risultati compaiono uno alla volta.</div></div>
      <div class="bottoni"><button class="bottone" data-azione="cal-simula">Simula</button><button class="bottone secondario" data-azione="cal-annulla">Annulla</button></div></div>`;
  }
  if (s) {
    const poi = s.ferma === "meta" ? "poi si fanno le scelte di metà stagione" : s.ferma === "coppa" ? `poi c'è la ${COPPA()}` : "poi finisce la regular season";
    // DEC49: la scorciatoia che prima stava nell'Ufficio («Fino a metà stagione», «Fino alla fine della regular season»)
    const fino = s.ferma === "meta" ? "Fino a metà stagione" : s.ferma === "coppa" ? `Fino alla ${COPPA()}` : "Fino alla fine della regular season";
    return `<div class="cal-barra"><p class="piccolo">Tocca un giorno per simulare fino a lì: puoi arrivare a ${dataLunga(s.data)}, ${poi}.</p>
      <div class="bottoni"><button class="bottone secondario piccolo" data-azione="cal-fino">${fino}</button></div></div>`;
  }
  const testi = { final_eight: `La ${COPPA()} si gioca dall'Ufficio.`, meta: "A metà stagione le scelte si fanno dall'Ufficio; poi si riprende da qui.",
    playoff: "Play-in e playoff si giocano dall'Ufficio." };
  return testi[stato.fase] ? `<div class="cal-barra"><p class="piccolo">${testi[stato.fase]}</p>
    <div class="bottoni"><button class="bottone secondario piccolo" data-azione="vai-ufficio">Vai all'Ufficio</button></div></div>` : "";
}

function cartaMese() {
  const cal = calDati;
  const mesi = mesiCalendario(cal);
  let mese = meseMostrato(cal);
  if (!mesi.includes(mese)) mese = mesi[0];
  const i = mesi.indexOf(mese);
  const [a, m] = mese.split("-").map(Number);
  const per = {};
  const cosa = (iso) => (per[iso] = per[iso] || { gara: null, eventi: [] });
  for (const g of [...cal.gare, ...cal.altre]) cosa(g.data).gara = g;
  for (const e of cal.eventi) cosa(e.data).eventi.push(e);
  const prossima = prossimeGare(cal)[0];
  let caselle = ["lun", "mar", "mer", "gio", "ven", "sab", "dom"].map((x) => `<div class="cal-testa">${x}</div>`).join("");
  caselle += '<div class="gg vuoto"></div>'.repeat((new Date(a, m - 1, 1).getDay() + 6) % 7);
  for (let d = 1; d <= new Date(a, m, 0).getDate(); d++) {
    const iso = `${mese}-${String(d).padStart(2, "0")}`;
    caselle += casellaGiorno(cal, iso, d, per[iso] || { gara: null, eventi: [] }, prossima);
  }
  const freccia = (j, segno, nome) => `<button class="bottone secondario piccolo" data-azione="cal-mese" data-mese="${mesi[j] || ""}" aria-label="${nome}" ${mesi[j] ? "" : "disabled"}>${segno}</button>`;
  return `<h3>Calendario · stagione ${stato.stagione}</h3>
    <div class="cal-nav">${freccia(i - 1, "‹", "Mese prima")}<b>${maiuscola(MESI[m - 1])}</b>${freccia(i + 1, "›", "Mese dopo")}</div>
    <div class="cal-griglia">${caselle}</div>${barraCalendario(cal)}
    <p class="tenue piccolo">@ in trasferta · bordo giallo: contro un rivale · ${cal.gare.some(diFila) ? "riga arancione: seconda partita in due giorni · " : ""}${stato.gironi === 3 ? "N in campo neutro · " : ""}${cal.gare.some((g) => g.coppa) ? "C vale anche per la coppa · " : ""}${conCoppa() ? `${siglaEvento("coppa")} ${esc(COPPA())} · ` : ""}AS All-Star Weekend · PI play-in · PO playoff. Tocca una partita giocata per il tabellino.</p>`;
}

// DEC134: quanto viaggia la squadra in questa stagione, rispetto alla media dei club
function cartaViaggi(v) {
  if (!v) return "";
  return tendina("viaggi", `<div class="carta"><h3>Riposi e viaggi</h3>
    <div class="cifre">${cifra("in due giorni di fila", v.fila)}${cifra("media dei club", num(v.fila_media))}${cifra("km di viaggio", intero(v.km))}${cifra("media dei club", intero(v.km_media))}</div>
    <p class="piccolo">Per i chilometri sei ${ilN(v.piu_km)} su ${v.club}. La tua città è <b>${esc(v.citta)}</b>${v.del_nome ? "" : ": nel nome del club non c'è una città che il gioco conosce, e per i viaggi ne ha scelta una"}.</p>
    <p class="tenue piccolo">Chi gioca due giorni di fila rende meno nella seconda partita, recupera poca condizione e rischia di più gli infortuni; un viaggio lungo con poco riposo pesa un po' anche lui. Con almeno tre giorni liberi la squadra torna a casa e riparte da lì. In coppa e nei playoff non conta.</p></div>`,
  `${v.fila} di fila · ${intero(v.km)} km`);
}

function ridisegnaMese() {
  const box = $("#calendario-mese");
  if (box && calDati) box.innerHTML = cartaMese();
}

// Simula fino al giorno scelto: il motore gioca giornata per giornata e a ogni giornata manda la gara dell'utente, che
// compare nella sua casella (almeno RITMO_CALENDARIO ms tra una e l'altra); alla fine si ridisegna con lo stato nuovo.
async function simulaCalendario() {
  const data = calScelta;
  if (!data || calCorre || !calDati) return;
  const prima = stato.fase;
  calScelta = null;
  calCorre = { n: calDati.giornata, tot: calDati.gare.length };
  ridisegnaMese();
  let coda = Promise.resolve();
  suAvanzamento = (m) => {
    coda = coda.then(async () => {
      if (!m.dati || !calDati) return;
      calDati.gare[m.dati.giornata - 1] = m.dati;
      calDati.giornata = m.n;
      calCorre = { n: m.n, tot: m.tot };
      calAppena = m.dati.data;
      calMese = { stagione: stato.stagione, mese: m.dati.data.slice(0, 7) };
      ridisegnaMese();
      segnaGiornata(m);
      await pausa(RITMO_CALENDARIO);
    });
  };
  let s = null;
  try {
    s = await chiama("gioca", { data, richieste: true });
  } catch (e) {
    avviso(e.message);
  }
  await coda;
  suAvanzamento = null;
  calCorre = calAppena = calMese = null;
  if (s && s.fase) {
    stato = s;
    if (stato.fase !== prima) nuovaFase();
  }
  disegna();
  mostraTrofei(s);
  if (dopoSimulazione(s, { data, richieste: true }, true)) return;
  if (s && stato.fase === "final_eight") avviso(`${fineAndata()}: tocca alla ${COPPA()}, dall'Ufficio.`, true);
  else if (s && stato.fase === "playoff") avviso("Finita la regular season: play-in e playoff si giocano dall'Ufficio.", true);
}

const intero = (x) => Number(x).toLocaleString("it-IT");
// DEC76, DEC135: i pezzi della pagina dell'All-Star Weekend
const rigaStella = (g, sotto, valore = "", nota = "") => `<button class="voce ${g.utente ? "mia" : ""}" data-giocatore="${esc(g.id)}">${posB(g.pos)}
      <div class="corpo"><div class="nome">${nomeG(g)}${g.capitano ? ' <span class="etichetta">capitano</span>' : ""}${nota}</div><div class="dett">${sotto}</div></div>${valore ? `<div class="valore">${valore}</div>` : mini(g.club)}</button>`;
const cartaPartitaStelle = (titolo, p, premio) => `<div class="carta in-evidenza"><h2>${titolo}</h2><div class="risultati">${rigaRisultato(p.gara)}</div>
        <p class="piccolo">MVP: ${premiato(p.mvp)} <span class="tenue">${cifrePremio(premio, p.mvp)}</span></p>
        <p class="tenue piccolo">Tocca il risultato per il tabellino e la cronaca.</p></div>`;
const carteSquadreStelle = (p, riga) => p.squadre.map((s) => `<div class="carta"><h3><span class="club-riga">${mini(s.club)}<span>${esc(s.club.nome)}</span></span></h3>
        <p class="tenue piccolo">In panchina ${esc(s.tecnico.nome)} (${esc(s.tecnico.club.nome)}).</p>
        <p class="piccolo sotto"><b>Titolari</b></p><div class="lista">${s.giocatori.slice(0, 5).map((g) => riga(g)).join("")}</div>
        <details class="riserve"><summary>Riserve (${s.giocatori.length - 5})</summary><div class="lista">${s.giocatori.slice(5).map((g) => riga(g)).join("")}</div></details></div>`).join("");
const GARE_STELLE = {   // unità del risultato e come funziona
  gara_tre: ["punti", "Cinque carrelli da cinque palloni e due tiri da lontano: al massimo 40 punti. I migliori tre vanno in finale."],
  gara_schiacciate: ["punti", "Due schiacciate a turno, cinque giudici con voti da 6 a 10: al massimo 100 punti. I migliori due vanno in finale."],
  gara_abilita: ["secondi", "Un percorso di palleggio, passaggio e tiro da tre: vince chi ci mette meno. I migliori due vanno in finale."],
};
function cartaGaraStelle(x) {
  const [unita, come] = GARE_STELLE[x.tipo];
  const cifra1 = (n) => (unita === "secondi" ? num(n) : n);
  const righe = x.righe.map((g, i) => {   // a destra l'ultimo risultato che conta; sotto quello di prima, gli spareggi e le figure
    const [primo, finale, ...spareggi] = g.turni, conta = finale || primo;
    const sotto = [finale && `1° turno ${cifra1(primo.punti)}`, spareggi.length && `spareggio ${spareggi.map((t) => cifra1(t.punti)).join(", ")}`].filter(Boolean).join(" · ");
    const figure = conta.prove ? conta.prove.map(([nome, voto]) => `${esc(nome)} ${voto}`).join(", ") : "";
    return rigaStella(g, [esc(g.club.nome), sotto, figure && maiuscola(figure)].filter(Boolean).join("<br>"),
      `${cifra1(conta.punti)}<small>${finale ? "finale" : "1° turno"}</small>`, i ? "" : ' <span class="etichetta">vince</span>');
  });
  return `<div class="carta"><h3>${esc(x.nome)}</h3><div class="lista gara-stelle">${aPezzi(righe, 3)}</div><p class="tenue piccolo">${come}</p></div>`;
}

// DEC154: le voci dei migliori, in gruppi: [voce, nome, come si scrive]
const perCento = (v) => `${num(v)}%`;
const GRUPPI_MIGLIORI = [
  ["Le principali", [["punti", "Punti"], ["rimbalzi", "Rimbalzi"], ["assist", "Assist"], ["valutazione", "Valutazione"]]],
  ["Tiro", [["tiri_pct", "% tiro", perCento], ["3p", "% da tre", perCento], ["tl", "% liberi", perCento], ["triple", "Triple segnate"], ["efg", "eFG%", perCento], ["ts", "TS%", perCento]]],
  ["Difesa e rimbalzi", [["recuperi", "Recuperi"], ["stoppate", "Stoppate"], ["rimbalzi_difensivi", "Rimbalzi difensivi"], ["rimbalzi_offensivi", "Rimbalzi offensivi"]]],
  ["Altro", [["minuti", "Minuti"], ["piu_meno", "+/−", (v) => segno(v)], ["usg", "USG%", perCento], ["falli_subiti", "Falli subiti"], ["doppie_doppie", "Doppie doppie", (v) => v], ["triple_doppie", "Triple doppie", (v) => v]]],
];
function cartaMigliori(q) {
  const lega = !q.club;
  const voce = ([k, nome, f = num]) => {
    const [primo, ...altri] = q.migliori[k] || [];
    if (!primo) return "";
    return `<div class="migliore"><span class="tenue">${nome}</span><b>${f(primo.valore)}</b>
      <button class="link" data-giocatore="${esc(primo.id)}">${nomeG(primo)}</button>${lega ? `<small class="tenue">${esc(primo.club.nome)}</small>` : ""}
      ${altri.map((g, i) => `<small>${i + 2}. <button class="link" data-giocatore="${esc(g.id)}">${nomeG(g)}</button> ${f(g.valore)}</small>`).join("")}</div>`;
  };
  return GRUPPI_MIGLIORI.map(([nome, voci]) => [nome, voci.map(voce).join("")]).filter(([, dentro]) => dentro).map(([nome, dentro]) =>
    `<div class="carta"><h3>${nome}</h3><div class="migliori">${dentro}</div></div>`).join("")
    + `<p class="tenue piccolo centro">Medie a partita. Conta chi ha giocato buona parte delle partite${lega ? " della sua squadra" : ""} e, per le percentuali, chi ha segnato abbastanza.</p>`;
}

// La tabella con tutti: si ordina toccando una sigla (di nuovo per l'ordine inverso), con il migliore di ogni colonna in evidenza
const VOCE_MIGLIORI = { MIN: "minuti", PT: "punti", RO: "rimbalzi_offensivi", RD: "rimbalzi_difensivi", RIM: "rimbalzi", AST: "assist", REC: "recuperi", STO: "stoppate",
  FS: "falli_subiti", "+/−": "piu_meno", VAL: "valutazione", "T%": "tiri_pct", "3P": "triple", "3P%": "3p", "TL%": "tl", "eFG%": "efg", "TS%": "ts", "USG%": "usg", DD: "doppie_doppie", TD: "triple_doppie" };
const VALORI_GIOCATORI = { PG: (r) => r.partite, TIT: (r) => r.partenze, PP: (r) => r.palle_perse, FAL: (r) => r.falli, TIRI: (r) => r.tiri[0], "3P": (r) => r.tre[0], TL: (r) => r.liberi[0],
  "2P%": (r) => r["2p"], "AST/PP": (r) => r.assist_palle_perse };
const COLONNE_GIOCATORI = GRUPPI_STATISTICHE.slice(0, 3);   // senza le medie ogni 36 minuti, che stanno nella scheda
const valoreGiocatore = (r, sigla) => (VALORI_GIOCATORI[sigla] ? VALORI_GIOCATORI[sigla](r) : r[VOCE_MIGLIORI[sigla]]) ?? -Infinity;
function tabellaGiocatori() {
  const q = giocatoriVisti, x = sceltaGiocatori, lega = !q.club;
  const righe = [...q.righe].sort((a, b) => (x.su ? -1 : 1) * (valoreGiocatore(b, x.voce) - valoreGiocatore(a, x.voce)) || b.minuti - a.minuti);
  const mostra = lega ? righe.slice(0, x.quanti) : righe;
  const primo = (sigla) => ((q.migliori[VOCE_MIGLIORI[sigla]] || [])[0] || {}).id;
  const voci = COLONNE_GIOCATORI.flatMap(([, v]) => v.map(([sigla, nome, f], i) => ({ sigla, nome, f, cls: i ? "" : "gruppo", primo: primo(sigla) })));
  return `<div class="carta"><h3>${lega ? "Tutta la lega" : esc(q.club.nome)} <span class="tenue piccolo">${righe.length} giocatori</span></h3>
    <div class="scorre"><table class="tabella statistiche giocatori"><thead><tr><th class="sx fisso">Giocatore</th>${voci.map((v) =>
      `<th class="${v.cls}" title="${esc(v.nome)}" aria-sort="${v.sigla === x.voce ? (x.su ? "ascending" : "descending") : "none"}"><button class="ordina ${v.sigla === x.voce ? "attiva" : ""}" data-azione="giocatori-voce" data-voce="${v.sigla}">${v.sigla}${v.sigla === x.voce ? (x.su ? " ▲" : " ▼") : ""}</button></th>`).join("")}</tr></thead>
    <tbody>${mostra.map((r) => `<tr class="${lega && r.club.numero === stato.club.numero ? "mia" : ""}"><td class="sx fisso"><button class="link" data-giocatore="${esc(r.id)}">${nomeG(r)}</button>
      <small class="tenue">${esc(r.pos)}${lega ? ` · ${esc(r.club.sigla)}` : ""}${"ora" in r ? ` · ${r.ora ? `ora ${esc(r.ora)}` : "andato via"}` : ""}</small></td>${voci.map((v) =>
      `<td class="${[v.cls, v.sigla === x.voce && "ordinata", v.primo === r.id && "il-migliore"].filter(Boolean).join(" ")}">${v.f(r)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>
    ${mostra.length < righe.length ? `<button class="bottone secondario piccolo mostra-altri" data-azione="giocatori-altri">Mostra altri (${righe.length - mostra.length})</button>` : ""}
    <p class="tenue piccolo"><span class="il-migliore">In evidenza</span> il migliore di ogni voce. Tocca una sigla per ordinare, un nome per la scheda.${lega ? "" : " Contano le partite giocate con questa squadra, anche di chi poi è andato via."}</p>${SIGLE_STATISTICHE}</div>`;
}
function ridisegnaGiocatori() {
  const box = $("#giocatori-stagione");
  if (!box || !giocatoriVisti) return;
  const spostata = (box.querySelector(".scorre") || {}).scrollLeft || 0;   // resta dove si era scorso di lato
  box.innerHTML = tabellaGiocatori();
  box.querySelector(".scorre").scrollLeft = spostata;
}
const segmentiCompetizione = (attiva, azione) => segmenti(SC().competizioni.map((k) => [k, k === "regular" ? "Stagione" : nomeCompetizione(k)]), attiva, azione, "Competizione");
const SEZIONI_LEGA_F = {
  async classifica() {
    const [cl, fo] = await Promise.all([chiama("classifica"), chiama("classifica_forza")]);
    const giocata = cl.righe.length && cl.giornata;
    if (!giocata) return fo.righe.length ? cartaForza(fo) : vuoto("La classifica comincia con la prima giornata.");
    const viste = [...(cl.gruppi.length ? [["vittorie", cl.gruppi.map((g) => g.nome).join(" e ")], ["totale", "Totale"]] : [["vittorie", "Vittorie"]]), ...(fo.righe.length ? [["forza", "Forza"]] : [])];
    const vista = viste.some(([k]) => k === vistaClassifica) ? vistaClassifica : "vittorie";
    const scelta = viste.length > 1 ? `<div class="carta filtri-leader">${segmenti(viste, vista, "vista-classifica", "Quale classifica")}</div>` : "";
    if (vista === "forza") return scelta + cartaForza(fo);
    const titolo = `<h3>${cl.finale ? "Classifica finale" : `Giornata ${cl.giornata} di ${cl.giornate}`}</h3>`;
    if (vista === "totale") return `${scelta}<div class="carta">${titolo}${tabellaClassifica({ ...cl, righe: righeTotali(cl) }, true)}</div>`;
    return `${scelta}<div class="carta">${titolo}${gruppiClassifica(cl).map((g) =>
      `${g.nome ? `<h4>${esc(g.nome)}</h4>` : ""}${tabellaClassifica({ ...cl, righe: g.righe })}`).join("")}</div>`;
  },
  // DEC155: una giornata alla volta, o tutte le partite di un club; ognuna si apre con il tabellino finché dura la stagione
  async risultati() {
    if (giornataRisultati > (stato.giornata ?? Infinity)) giornataRisultati = null;
    if (clubRisultati && !stato.club_lega.some((c) => c.numero === clubRisultati)) clubRisultati = null;
    const r = await chiama("risultati", clubRisultati ? { club: clubRisultati } : giornataRisultati ? { giornata: giornataRisultati } : {});
    if (!r.gare.length && !r.club) return vuoto("Nessuna giornata giocata.");
    if (r.giornata === r.giornate) giornataRisultati = null;   // sull'ultima si resta sull'ultima, anche dopo aver giocato
    const club = [["", "Tutte le squadre"], [stato.club.numero, `${stato.club.nome} (la tua)`], ...altriClub().map((c) => [c.numero, c.nome])];
    const giornate = Array.from({ length: r.giornate }, (_, i) => [r.giornate - i, `Giornata ${r.giornate - i}`]);
    const passo = (k, testo, nome) => `<button class="bottone secondario" data-azione="giornata-risultati" data-giornata="${k}" aria-label="${nome}" ${k < 1 || k > r.giornate ? "disabled" : ""}>${testo}</button>`;
    const filtri = `<div class="carta filtri-leader">${r.club ? "" : `<div class="passo-giornata">${passo(r.giornata - 1, "‹", "Giornata prima")}
        <select id="risultati-giornata" aria-label="Giornata">${opzioniSelect(giornate, r.giornata)}</select>${passo(r.giornata + 1, "›", "Giornata dopo")}</div>`}
      <select id="risultati-club" aria-label="Squadra">${opzioniSelect(club, clubRisultati || "")}</select></div>`;
    const esito = (g) => (g.punti[g.casa.numero === r.club.numero ? 0 : 1] > g.punti[g.casa.numero === r.club.numero ? 1 : 0] ? "vinta" : "persa");
    const righe = r.club ? aPezzi(r.gare.map((g) => `<div class="con-titolo"><small class="tenue">${[g.titolo, g.data && dataCorta(g.data), esito(g)].filter(Boolean).map(esc).join(" · ")}</small>${rigaRisultato(g)}</div>`), 12)
      : r.gare.map(rigaRisultato).join("");
    return `${filtri}<div class="carta"><h3>${r.club ? esc(r.club.nome) : `Giornata ${r.giornata}`}</h3><div class="risultati">${righe}</div>
      <p class="tenue piccolo">Tocca una partita per il tabellino: restano tutti fino alla prossima stagione.${r.mancano ? ` ${r.mancano === 1 ? "Una partita è stata giocata" : `${r.mancano} partite sono state giocate`} con una versione di prima del gioco e non lo ${r.mancano === 1 ? "ha" : "hanno"}.` : ""}</p></div>`;
  },
  async final_eight() {
    const fe = await chiama("final_eight");
    if (fe.abolita) return vuoto(`La lega ha votato di non giocare più la ${fe.nome}.`);
    if (!fe.attiva) {
      return fe.girone ? cartaGirone(fe) + carteGareCoppa(fe.girone)
        : vuoto(`La ${fe.nome} si gioca a metà stagione, in campo neutro e in gare secche.${stato.giornata ? " Ci vanno le migliori della classifica a metà regular season." : ""}`);
    }
    const testa = fe.vincente ? `<div class="carta in-evidenza"><h2>${esc(fe.vincente.nome)} vince la ${esc(fe.nome)}</h2>${fe.mvp ? `<p class="piccolo">Miglior giocatore: ${premiato(fe.mvp)}</p>` : ""}</div>`
      : `<div class="carta"><h3>Qualificate</h3><p class="piccolo">${fe.qualificate.map((c, i) => `${i + 1}. ${esc(c.nome)}`).join(" · ")}</p></div>`;
    return testa + cartaBracket(fe.bracket) + turniTabellone(fe.nomi, fe.turni).join("")
      + (fe.girone ? gruppo("", [tendina("coppa-girone", cartaGirone(fe), `le prime ${fe.girone.passano}`), tendina("coppa-gare", carteGareCoppa(fe.girone), `${fe.girone.gare.filter((x) => x.vinta).length} vinte su ${fe.girone.gare.filter((x) => x.giocata && !x.riposo).length}`)]) : "");
  },
  // DEC76: i 24 convocati, poi le due squadre dei capitani con il risultato
  // DEC87: il torneo dell'estate, finché non comincia la stagione nuova
  async summer() {
    const d = await chiama("summer");
    if (!d.confermata) return '<div class="carta"><p>I club stanno scegliendo i convocati: si comincia dall\'Ufficio.</p></div>';
    return `${d.finita ? `<div class="carta in-evidenza"><h3>Summer League</h3>${esitoSummer(d)}</div>` : ""}${cartaClassificaSummer(d)}
      ${gruppo("", [righeSummer(d)[1], tendina("su-squadra", cartaSquadraSummer(d))])}
      ${gruppo("Partite", d.turni.map((t, i) => tendina(`su-turno-${i}`, cartaTurnoSummer(t), partite1(t.gare.length))).reverse())}`;
  },
  async all_star() {
    const a = await chiama("all_star");
    const quando = `${dataLunga(a.data)}${conCoppa() ? `, dopo la ${COPPA()}` : ""}`;
    const programma = `<div class="lista">${a.programma.map((x) => `<div class="voce"><div class="corpo"><div class="nome">${esc(x.nome)}</div><div class="dett">${dataLunga(x.data)}</div></div></div>`).join("")}</div>`;
    if (!a.attivo) return `<div class="carta"><h3>All-Star Weekend</h3><p>A metà regular season si scelgono i 24 migliori della lega, 10 titolari e 14 riserve.</p>${programma}</div>`;
    const riga = (g, nota = "") => rigaStella(g, `${esc(g.club.nome)}${nota}`);
    const note = (g) => (g.sostituto ? ` · <span class="t-rossa">infortunato</span>, al suo posto ${esc(g.sostituto.nome)}` : g.fuori ? ' · <span class="t-rossa">infortunato</span>' : "");
    const regole = `<p class="tenue piccolo">Contano la valutazione media nelle partite giocate finora e le vittorie della squadra, tra chi ne ha giocate almeno il 60%. I due voti più alti sono i capitani e scelgono le squadre.
      Chi è infortunato resta All-Star, ma gioca il primo escluso del suo ruolo.</p>`;
    if (!a.gara) {
      const gruppo = (titolo, t) => `<div class="carta"><h3>${titolo}</h3><div class="lista">${a.convocati.filter((g) => g.titolare === t).map((g) => riga(g, note(g))).join("")}</div></div>`;
      return `<div class="carta in-evidenza"><h2>All-Star Game</h2><p>Ecco i 24 convocati: si gioca ${quando}.</p>${regole}</div>${gruppo("Titolari", true)}${gruppo("Riserve", false)}
        <div class="carta"><h3>Il weekend</h3>${programma}<p class="tenue piccolo">Chi gioca con i giovani e chi fa le gare si sceglie quel giorno, tra chi sta bene.</p></div>`;
    }
    const parti = [["partita", "All-Star"], ...(a.gare.length ? [["gare", "Gare"]] : []), ...(a.giovani ? [["giovani", "Giovani"]] : [])];
    const parte = parti.some(([k]) => k === vistaStelle) ? vistaStelle : "partita";
    const testa = parti.length > 1 ? `<div class="carta filtri-leader">${segmenti(parti, parte, "vista-stelle", "Che cosa vedere")}</div>` : "";
    if (parte === "gare") return testa + a.gare.map(cartaGaraStelle).join("");
    if (parte === "giovani") return `${testa}${cartaPartitaStelle("Partita dei giovani", a.giovani, "mvp_giovani")}${carteSquadreStelle(a.giovani, riga)}
      <p class="tenue piccolo">I 20 migliori tra i più giovani della lega, con lo stesso voto dell'All-Star Game: fino a 22 anni, o un po' di più se non bastano.</p>`;
    const fuori = a.convocati.filter((g) => g.sostituto);
    return `${testa}${cartaPartitaStelle("All-Star Game", a, "mvp_all_star")}${carteSquadreStelle(a, riga)}
      ${gruppo("", [tendina("stelle-regole", `<div class="carta"><h3>Come si scelgono</h3>${fuori.length ? `<p class="piccolo">Convocati ma infortunati: ${fuori.map((g) => `${premiato({ id: g.id, nome: g.nome, club: g.club.nome })}, al suo posto ${esc(g.sostituto.nome)}`).join("; ")}.</p>` : ""}${regole}</div>`)])}`;
  },
  async playoff() {
    const po = await chiama("playoff");
    if (!po.attivo) return vuoto("I playoff cominciano dopo la regular season: le prime entrano direttamente; se c'è il play-in, le altre si giocano gli ultimi due posti.");
    const testa = po.campione ? `<div class="carta in-evidenza"><h2>${esc(po.campione.nome)} campione</h2>${po.mvp_finali ? `<p class="piccolo">MVP delle finali: ${premiato(po.mvp_finali)}</p>` : ""}</div>`
      : `<div class="carta"><h3>Teste di serie</h3>${(po.gruppi.length ? po.gruppi : [{ teste: po.teste }]).map((g) =>
        `<p class="piccolo">${g.nome ? `<b>${esc(g.nome)}</b> · ` : ""}${g.teste.map((c, i) => `${i + 1}. ${esc(c.nome)}`).join(" · ")}</p>`).join("")}
        <p class="tenue piccolo">${testoSerie(po)}</p></div>`;
    const playIn = po.play_in.length ? `<div class="carta"><h3>Play-in</h3><div class="risultati">${po.play_in.map(rigaSerie).join("")}</div></div>` : "";
    return testa + cartaBracket(po.bracket, postoVuoto(po)) + turniTabellone(po.nomi, po.turni).reverse().join("") + playIn + cartaTorneo(po.torneo);
  },
  async leader() {
    const l = await chiama("leader", sceltaLeader);
    const voci = SC().leader.map((k) => [k, NOMI_LEADER[k] || k]);
    const totali = l.tipo === "media" && l.ordine === "totale";
    const [colonna, ultima, nota] = totali ? ["Totale", "A partita", "La somma di tutte le partite giocate."] : { media: ["A partita", "Totale", "Media a partita, tra chi ha giocato buona parte delle partite della sua squadra."],
      percentuale: ["%", "Tiri", "Solo chi ha segnato abbastanza: il minimo cresce con le partite, in proporzione a quello della NBA."],
      conteggio: ["Quante", "", "Una doppia doppia è una partita con almeno 10 in due voci tra punti, rimbalzi, assist, recuperi e stoppate; una tripla doppia in tre."] }[l.tipo];
    const righe = l.righe.map((r, i) => `<tr class="${r.club.numero === stato.club.numero ? "mia" : ""}" data-giocatore="${esc(r.id)}" tabindex="0"><td>${i + 1}</td>
      <td class="sx"><span class="club-riga">${mini(r.club)}<span>${nomeG(r)}</span></span></td><td>${r.partite}</td><td><b>${l.tipo === "conteggio" ? r.valore : totali ? intero(r.totale) : num(r.valore)}</b></td>${ultima ? `<td>${l.tipo === "percentuale" ? `${r.totale}/${r.tentati}` : totali ? num(r.valore) : intero(r.totale)}</td>` : ""}</tr>`).join("");
    const scelta = `<select id="leader-voce" aria-label="Statistica">${opzioniSelect(voci, sceltaLeader.statistica)}</select>`;
    return `<div class="carta filtri-leader">${segmentiCompetizione(sceltaLeader.competizione, "leader-competizione")}
      ${l.tipo === "media" ? `<div class="due">${segmenti([["media", "Medie"], ["totale", "Totali"]], l.ordine, "leader-ordine", "Medie o totali")}${scelta}</div>` : scelta}</div>
      <div class="carta">${righe ? `<table class="tabella"><thead><tr><th></th><th class="sx">Giocatore</th><th>PG</th><th>${colonna}</th>${ultima ? `<th>${ultima}</th>` : ""}</tr></thead><tbody>${righe}</tbody></table>
        <p class="tenue piccolo">${nota}</p>` : '<p class="tenue piccolo">Ancora nessuno.</p>'}</div>`;
  },
  // DEC154: per un club, o per tutta la lega, i migliori in ogni voce e accanto la tabella con tutti i giocatori
  async giocatori() {
    const x = sceltaGiocatori;
    if (x.club && !stato.club_lega.some((c) => c.numero === x.club)) x.club = null;
    const club = [["", `${stato.club.nome} (la tua)`], [0, "Tutta la lega"], ...altriClub().map((c) => [c.numero, c.nome])];
    const q = giocatoriVisti = await chiama("statistiche_giocatori", { ...(x.club == null ? {} : { club: x.club }), competizione: x.competizione });
    const filtri = `<div class="carta filtri-leader">${segmentiCompetizione(x.competizione, "giocatori-competizione")}
      <select id="giocatori-club" aria-label="Squadra">${opzioniSelect(club, x.club ?? "")}</select>
      ${segmenti([["migliori", "Migliori"], ["tutti", "Tutti i giocatori"]], x.vista, "giocatori-vista", "Che cosa vedere")}</div>`;
    if (!q.righe.length) return `${filtri}${vuoto("Ancora nessuna partita con queste statistiche.")}`;
    return `${filtri}<div id="giocatori-stagione">${x.vista === "tutti" ? tabellaGiocatori() : cartaMigliori(q)}</div>`;
  },
  async squadre() {
    const q = await chiama("statistiche_squadre", { competizione: sceltaSquadre.competizione });
    const testa = `<div class="carta">${segmentiCompetizione(sceltaSquadre.competizione, "squadre-competizione")}</div>`;
    if (!q.righe.length) return `${testa}${vuoto("Ancora nessuna partita con queste statistiche.")}`;
    const scelta = VOCI_SQUADRE.find(([k]) => k === sceltaSquadre.voce);
    const righe = [...q.righe].sort((a, b) => (scelta[3] ? 1 : -1) * (a[scelta[0]] - b[scelta[0]]) || a.club.numero - b.club.numero);
    const cifra1 = (k, v) => (k === "netto" && v > 0 ? "+" : "") + num(v);
    return `${testa}<div class="carta"><h3>Statistiche di squadra</h3><div class="scorre"><table class="tabella classifica squadre"><thead><tr><th class="sx fisso">Club</th>${VOCI_SQUADRE.map(([k, sigla, nome]) =>
      `<th title="${esc(nome)}" ${k === scelta[0] ? `aria-sort="${scelta[3] ? "ascending" : "descending"}"` : ""}><button class="link" data-azione="squadre-voce" data-voce="${k}">${sigla}${k === scelta[0] ? (scelta[3] ? " ↑" : " ↓") : ""}</button></th>`).join("")}</tr></thead>
      <tbody>${righe.map((r, i) => `<tr class="${r.club.numero === stato.club.numero ? "mia" : ""}" data-rosa="${r.club.numero}" tabindex="0"><td class="sx fisso"><span class="club-riga"><b class="num">${i + 1}</b>${mini(r.club)}<span>${esc(r.club.nome)}</span></span></td>${VOCI_SQUADRE.map(([k]) =>
        `<td>${k === scelta[0] ? `<b>${cifra1(k, r[k])}</b>` : cifra1(k, r[k])}</td>`).join("")}</tr>`).join("")}
        <tr><td class="sx fisso"><b>Media della lega</b></td>${VOCI_SQUADRE.map(([k]) => `<td>${cifra1(k, q.lega[k])}</td>`).join("")}</tr></tbody></table></div>
      <p class="tenue piccolo">Tocca una sigla per ordinare, un club per la sua rosa.</p>
      <details class="sigle"><summary>Che cosa vogliono dire le sigle</summary><p class="tenue piccolo">${VOCI_SQUADRE.map(([, s, n]) => `<b>${s}</b> ${n}`).join(" · ")}.</p></details></div>`;
  },
  // DEC133: la tua squadra (partite, posto, voci contro la lega, marcatori, stagioni) o tutta la lega
  async grafici() {
    const g = sceltaGrafici, testa = `<div class="carta filtri-leader">${segmenti([["squadra", "La tua squadra"], ["lega", "Tutta la lega"]], g.vista, "grafici-vista", "Che cosa vedere")}</div>`;
    const [d, l] = await Promise.all([chiama("grafici"), g.vista === "lega" ? chiama("leader", { statistica: g.voce, competizione: "regular", ordine: "media" }) : null]);
    if (g.vista === "lega") {
      if (!d.squadre.length) return testa + vuoto("I grafici della lega arrivano con le prime partite.");
      const chips = `<div class="chips">${["punti", "rimbalzi", "assist", "valutazione"].map((k) => `<button class="chip ${g.voce === k ? "attiva" : ""}" data-azione="grafici-voce" data-voce="${k}">${esc(NOMI_LEADER[k] || k)}</button>`).join("")}</div>`;
      const righe = l.righe.slice(0, 10).map((r) => ({ nome: r.nome, valore: r.valore, testo: num(r.valore), attr: `data-giocatore="${esc(r.id)}"`, mia: r.club.numero === stato.club.numero }));
      return `${testa}${graficoAttaccoDifesa(d)}<div class="carta"><h3>I migliori dieci</h3>${chips}${righe.length ? barreOrizzontali(righe) : '<p class="tenue piccolo">Servono più partite.</p>'}
        <p class="tenue piccolo">Media a partita in regular season; con il colore del club i tuoi giocatori.</p></div>`;
    }
    const storia = d.stagioni.length > 1 && cartaStagioni(d.stagioni);
    if (!d.partite.length) return testa + (storia || vuoto("I grafici della tua squadra arrivano con le prime partite."));
    return `${testa}${graficoScarti(d.partite)}${graficoPosti(d)}${gruppo("", [
      d.voci.length && tendina("graf-lega", cartaContoLega(d.voci), `attacco ${ilPosto(d.voci[0].posto)} · difesa ${ilPosto(d.voci[1].posto)}`),
      d.marcatori.length && tendina("graf-marcatori", cartaMarcatori(d.marcatori), `${esc(d.marcatori[0].nome)} ${num(d.marcatori[0].punti)}`),
      storia && tendina("graf-stagioni", storia, `${d.stagioni.length} stagioni`)])}`;
  },
  async calendario() {
    const cal = await chiama("calendario");
    if (!cal.gare.length) return vuoto("Il calendario arriva con la stagione.");
    calDati = cal;
    if (!calCorre) calScelta = null;
    const chips = `<div class="chips">${[["mese", "Mese"], ["elenco", "Elenco"]].map(([k, n]) =>
      `<button class="chip ${calVista === k ? "attiva" : ""}" data-azione="cal-vista" data-vista="${k}">${n}</button>`).join("")}</div>`;
    if (calVista === "mese") return `<div class="carta">${chips}</div><div id="calendario-mese" class="carta">${cartaMese()}</div>${gruppo("", [cartaViaggi(cal.viaggi)])}`;
    const prossima = cal.gare.findIndex((g) => !g.giocata && !g.riposo);
    const da = prossima < 0 ? Math.max(0, cal.gare.length - 13) : Math.max(0, prossima - 3);
    const righe = cal.gare.map((g) => {
      if (g.riposo) return `<tr><td>${g.giornata}</td><td class="sx tenue">${dataCorta(g.data)} · riposo</td><td></td></tr>`;
      const esito = g.giocata ? `<b class="${g.vinta ? "t-verde" : "t-rossa"}">${g.vinta ? "V" : "P"}</b> ${g.punti[0]}-${g.punti[1]}${g.supplementari ? '<div class="tenue piccolo">d.t.s.</div>' : ""}` : "";
      return `<tr ${g.dettaglio ? `class="toccabile" data-partita="${esc(g.chiave)}" tabindex="0"` : ""}><td>${g.giornata}</td>
        <td class="sx"><div class="tenue piccolo">${dataCorta(g.data)}${g.coppa ? " · coppa" : ""}${g.rivali ? " · rivali" : ""}${diFila(g) ? " · 2ª in due giorni" : ""}${g.tu && g.tu.km ? ` · ${intero(g.tu.km)}&nbsp;km` : ""}</div><span class="club-riga${g.neutro ? " neutro" : ""}">${g.neutro ? "in campo neutro con" : g.in_casa ? "in casa con" : "a casa di"} ${mini(g.avversario)}<span>${esc(g.avversario.nome)}</span></span></td><td class="stretta">${esito}</td></tr>`;
    });
    return `<div class="carta">${chips}</div><div class="carta"><h3>Il tuo calendario</h3>${tabellaAPezzi("", righe, da, da + 13, "calendario")}
      <p class="tenue piccolo">Tocca una partita giocata per il tabellino.</p></div>${gruppo("", [cartaViaggi(cal.viaggi)])}`;
  },
  async draft() {
    const menu = menuOrdine("classe", SC().ordini.filter((o) => o !== "stipendio"), { medie: false });
    const [pc, lo, tb] = await Promise.all([chiama("prossima_classe", { ordine: ordineClasse.ordine }), chiama("lotteria"), chiama("tabellone_draft")]);
    const lotteria = lo.modo === "torneo" ? (lo.torneo ? cartaTorneo(lo.torneo) : `<div class="carta"><h3>${esc(lo.nome)}</h3><p class="tenue piccolo">${testoLotteria(lo)}</p></div>`)
      : lo.attiva && !(lo.provvisoria && !stato.giornata) ? `<div class="carta"><h3>Lotteria${lo.provvisoria ? " (con la classifica di oggi)" : ""}</h3>
        <p class="tenue piccolo">${esc(lo.nome)}: ${lo.modo === "1985" ? "si estrae tutto l'ordine delle squadre fuori dai playoff" : lo.modo === "2027" ? `si estrae tutto l'ordine delle ${lo.scelte} squadre in lotteria` : `le prime ${lo.scelte} scelte si estraggono tra le squadre fuori dai playoff`}.${lo.estratte.length ? ` Estratte: ${lo.estratte.map((c, i) => `${i + 1}ª ${esc(c.nome)}`).join(", ")}.` : ""}</p>
        ${tabellaLotteria(lo)}</div>` : "";
    const tabellone = `<div class="bottoni"><button class="bottone secondario" data-azione="osservati">Osservati${stato.incarichi.length ? ` (${stato.incarichi.length})` : ""}</button>${tb.avviato || tb.ordine || tb.archivio
      ? `<button class="bottone secondario" data-azione="tabellone">${tb.avviato ? "Tabellone del draft" : "Ultimo tabellone"}</button>` : ""}</div>`;
    const mock = await chiama("mock_draft");
    const scelta = mock.scelte.length ? `<div class="carta filtri-leader">${segmenti([["giovani", "Giovani"], ["mock", "Mock draft"]], vistaDraft, "vista-draft", "Che cosa vedere")}</div>` : "";
    if (scelta && vistaDraft === "mock") return scelta + cartaMock(mock);
    return `${scelta}${lotteria}<div class="carta"><h3>Prossimo draft${pc.stagione ? ` · stagione ${pc.stagione}` : ""}</h3>${tabellone}
      ${pc.giocatori.length ? `${menu}<div class="lista">${aPezzi(pc.giocatori.map((g) => voceInOrdine({ ordine: ordineClasse.ordine }, g)))}</div>` : '<p class="tenue piccolo">La classe del prossimo draft si conosce con la stagione.</p>'}</div>`;
  },
  async premi() {
    const [p, co] = await Promise.all([chiama("premi", stagionePremi ? { stagione: Number(stagionePremi) } : {}), chiama("corsa_mvp")]);
    if (!p.premi) return vuoto("Il primo premio, il giocatore della settimana, arriva dopo le prime giornate; quelli della stagione alla fine.");
    const stagioniP = p.stagioni.map((n) => [n, `Stagione ${n}`]).reverse();
    const voce = (nome, dentro) => `<div class="voce"><div class="corpo"><div class="nome">${esc(nome)}</div><div class="dett">${dentro}</div></div></div>`;
    const righe = Object.keys(SC().premi).filter((k) => p.premi[k] && !PREMI_DURANTE.includes(k)).map((k) => voce(nomePremio(k), righePremio(k, p.premi[k]))).join("");
    // DEC76: i premi dati durante la stagione, dal più recente
    const periodi = (k) => (p.premi[k] || []).slice().reverse().map((x) => voce(maiuscola(x.quando), righePremio(k, x)));
    const settimane = periodi("settimana");
    // LEG311: con le conference ogni mese ha due premiati, uno a Est e uno a Ovest
    const diMese = [...new Set((p.premi.mese || []).map((x) => x.quando))].map((q) => p.premi.mese.filter((x) => x.quando === q)).reverse();
    const mesi = diMese.map((xs) => voce(maiuscola(xs[0].quando), righePremio("mese", xs, (x) => (x.conference ? `<span class="tenue">${esc(x.conference)}:</span> ` : ""))));
    const stelle = p.premi.all_star;
    const corsa = p.stagione === stato.stagione ? cartaCorsa(co) : "";   // DEC127: in cima finché l'MVP non c'è
    return `${p.finita ? "" : corsa}<div class="carta"><h3>Premi della stagione ${p.stagione}</h3>${stagioniP.length > 1 ? `<select id="premi-stagione" aria-label="Stagione">${opzioniSelect(stagioniP, p.stagione)}</select>` : ""}
      ${righe ? `<div class="lista">${righe}</div>` : '<p class="tenue piccolo">MVP, quintetti e gli altri premi della stagione si assegnano alla fine.</p>'}</div>
      <div class="tendine">${p.finita && corsa ? tendina("premi-corsa", corsa, "l'ultima classifica", { titolo: "Corsa all'MVP" }) : ""}
      ${stelle ? tendina("premi-stelle", `<div class="carta"><h3>All-Star Weekend</h3>${p.gara ? `<p class="piccolo"><b>${esc(p.gara.squadre[0])} ${p.gara.punti[0]}–${p.gara.punti[1]} ${esc(p.gara.squadre[1])}</b></p>` : ""}
        <div class="lista">${["mvp_all_star", ...PREMI_WEEKEND].filter((k) => p.premi[k]).map((k) => voce(nomePremio(k), righePremio(k, p.premi[k]))).join("")}${voce("Convocati", stelle.map(premiato).join(", "))}</div></div>`, p.premi.mvp_all_star ? `MVP ${esc(p.premi.mvp_all_star.nome)}` : "i convocati") : ""}
      ${mesi.length ? tendina("premi-mese", `<div class="carta"><h3>${esc(nomePremio("mese"))}</h3><div class="lista">${mesi.join("")}</div></div>`, elencoNomi(diMese[0])) : ""}
      ${settimane.length ? tendina("premi-settimana", `<div class="carta"><h3>${esc(nomePremio("settimana"))}</h3><div class="lista">${aPezzi(settimane, 6)}</div></div>`, esc(p.premi.settimana[p.premi.settimana.length - 1].nome)) : ""}</div>`;
  },
  async albo() {
    alboVisto = await chiama("albo");
    return PARTI_ALBO[sezioneAlbo](alboVisto);
  },
  // DEC93, DEC94: le regole che si votano, le riunioni passate e l'ultimo draft di espansione
  async riunioni() {
    const [d, e] = await Promise.all([chiama("riunioni"), chiama("espansione")]);
    const storia = d.passate.map((r) => `<div class="carta"><h3>Estate della stagione ${r.stagione}</h3>${r.proposte.map((p) => esitoProposta(p)).join("")}</div>`).join("");
    return `${d.aperta && !d.oggi.votata ? '<div class="carta in-evidenza"><p>La lega è in riunione: si vota dall\'Ufficio.</p></div>' : ""}${cartaRegoleLega(d)}
      ${e.attiva && e.fatta ? carteEspansione(e) : ""}${storia || '<div class="carta"><p class="tenue piccolo">La prima riunione di lega è alla fine di questa stagione, dopo la Summer League. Ogni club ha un voto e servono i due terzi per cambiare una regola.</p></div>'}`;
  },
  async club() {
    const cl = await chiama("classifica");
    const riga = Object.fromEntries(cl.righe.map((r) => [r.club.numero, r]));
    return `<div class="carta"><div class="lista">${stato.club_lega.map((c) => {
      const r = riga[c.numero];
      return `<button class="voce ${c.numero === stato.club.numero ? "mia" : ""}" data-rosa="${c.numero}">${stemma(c.colori, c.sigla)}
        <div class="corpo"><div class="nome">${esc(c.nome)}</div>${r && cl.giornata ? `<div class="dett">${r.posizione}° · ${r.vinte}-${r.perse}</div>` : ""}</div><div class="valore">›</div></button>`;
    }).join("")}</div></div>`;
  },
};

function menuLega() {
  const [gruppo, , sezioni] = GRUPPI_LEGA.find(([, , x]) => x.includes(sezioneLega));
  ultimaLega[gruppo] = sezioneLega;
  const visibili = sezioni.filter((k) => (k !== "summer" || stato.summer) && (k !== "final_eight" || conCoppa()));
  return segmenti(GRUPPI_LEGA, gruppo, "gruppo-lega", "Parti della Lega")
    + chipsSezioni(visibili.map((k) => [k, k === "final_eight" ? COPPA() : NOMI_SEZIONI[k]]), sezioneLega, "sezione-lega");
}

async function vistaLega(v, mio) {
  if ((sezioneLega === "summer" && !stato.summer) || (sezioneLega === "final_eight" && !conCoppa())) sezioneLega = "classifica";
  const corpo = await SEZIONI_LEGA_F[sezioneLega]();
  if (mio !== giro) return;
  posa(v, menuLega() + corpo);
  centraBracket(v);
}

// DEC43: le parti dell'albo
const giocatoreAlbo = (r) => `<span class="club-riga">${r.club ? mini(r.club) : ""}<button class="link" ${r.tecnico ? "data-tecnico" : "data-giocatore"}="${esc(r.id)}">${esc(r.nome)}</button></span>`;
const voceAlbo = (k) => (k === "coppe" ? `Coppe (${COPPA()})` : NOMI_ALBO[k] || nomePremio(k));
const righeAlbo = (a, tipo, voce) => a[tipo][voce] || [];
const gruppoAlbo = (tipo) => GRUPPI_ALBO.find(([, , x]) => x.some(([k]) => k === tipo));

// DEC109: una voce della vetrina: chi ha il primato e quanto; toccandola si apre la classifica intera
function rigaVetrina(a, tipo, voce) {
  const righe = righeAlbo(a, tipo, voce), r = righe[0];
  if (!r) return `<div class="voce"><div class="corpo"><div class="dett">${esc(voceAlbo(voce))}</div><div class="tenue">ancora nessuno</div></div></div>`;
  const pari = righe.filter((x) => x.valore === r.valore).length;
  const altri = pari === 1 ? "" : pari === 2 ? " e un altro" : pari < 10 ? ` e altri ${pari - 1}` : " e altri";   // le righe sono al massimo 10
  const media = MEDIE_ALBO.includes(tipo);
  return `<button class="voce ${r.club && r.club.numero === stato.club.numero ? "mia" : ""}" data-azione="apri-record" data-voce="${voce}">
    <div class="corpo"><div class="dett">${esc(voceAlbo(voce))}</div><div class="nome">${esc(tipo === "squadra" ? r.club.nome : r.nome)}${altri ? `<span class="tenue">${altri}</span>` : ""}</div></div>
    <div class="valore">${media ? num(r.valore) : intero(r.valore)}${r.stagione ? `<small>stagione ${r.stagione}</small>` : ""}</div><span class="freccia" aria-hidden="true">›</span></button>`;
}

// La classifica intera di una voce, nel foglio
function apriRecord(voce) {
  const a = alboVisto, tipo = sceltaAlbo.tipo, media = MEDIE_ALBO.includes(tipo), diStagione = ["stagione", "stagione_totali"].includes(tipo);
  const conPartite = diStagione || (["carriera", "carriera_medie", "playoff"].includes(tipo) && voce !== "partite");
  // gara e squadra: avversario, stagione e competizione in una seconda riga, perché a 375 px la tabella stia nella carta
  const corpo = righeAlbo(a, tipo, voce).map((r, i) => {
    const valore = `<td><b>${media ? num(r.valore) : intero(r.valore)}</b></td>`;
    const quando = `S${r.stagione} ${esc(nomeCompetizione(r.competizione))}`;
    if (tipo === "squadra") return `<tr><td>${i + 1}</td><td class="sx"><span class="club-riga">${mini(r.club)}<span>${esc(r.club.nome)}</span></span>
      <div class="riga2">${r.punti[0]}-${r.punti[1]} contro ${esc(r.avversario.nome)} · ${quando}</div></td>${valore}</tr>`;
    if (tipo === "gara") return `<tr><td>${i + 1}</td><td class="sx">${giocatoreAlbo(r)}<div class="riga2">contro ${esc(r.avversario.nome)} · ${quando}</div></td>${valore}</tr>`;
    const sotto = [diStagione && `stagione ${r.stagione}`, conPartite && partite1(r.partite), !diStagione && r.ritirato && "ritirato"].filter(Boolean).join(" · ");
    return `<tr><td>${i + 1}</td><td class="sx">${giocatoreAlbo(r)}${sotto ? `<div class="riga2">${sotto}</div>` : ""}</td>${valore}</tr>`;
  }).join("");
  // DEC88: le partite da 30, 40, 50 e 60 si contano da quando ci sono
  const daQuando = voce.startsWith("da_") ? " Una partita da 52 punti conta tra quelle da 30, da 40 e da 50. Nelle carriere iniziate prima di questa versione si contano solo le partite giocate da ora in poi." : "";
  apriFoglio(`<h2>${esc(voceAlbo(voce))}</h2><p class="tenue">${esc(maiuscola(NOMI_TIPI[tipo]))}</p>
    <div class="carta"><table class="tabella"><thead><tr><th></th><th class="sx">${tipo === "squadra" ? "Club" : "Giocatore"}</th><th>${esc(voceAlbo(voce))}</th></tr></thead><tbody>${corpo}</tbody></table>
      <p class="tenue piccolo">${NOTE_ALBO[tipo]}${daQuando}</p></div>`);
}

const MEDIE_ALBO = ["stagione", "carriera_medie"];
const NOTE_ALBO = { gara: "Le migliori prestazioni in una partita, in tutte le competizioni, stagione in corso compresa.",
  squadra: "Le partite con più punti segnati e le vittorie più larghe, in tutte le competizioni.",
  stagione: "Le migliori medie a partita di una regular season, tra chi ha giocato almeno il 60% delle partite di chi ne ha giocate di più. Per le percentuali serve anche un minimo di canestri.",
  stagione_totali: "I totali più alti in una regular season, stagione in corso compresa.",
  carriera: "I totali di regular season nella lega, stagione in corso compresa.",
  carriera_medie: "Le medie di regular season nella lega, delle stagioni finite, tra chi ha giocato almeno il 60% delle partite di 3 stagioni (di quelle finite, se sono meno).",
  playoff: "I totali nei playoff della lega, stagione in corso compresa.", palmares: "Titoli, coppe e premi vinti nella lega, stagione in corso compresa." };
const PARTI_ALBO = {
  record(a) {
    const tipo = sceltaAlbo.tipo, [gruppo, , tipi] = gruppoAlbo(tipo);
    const primo = a.club[0], m = a.maglie;
    const tasto = (k, nome, testo) => `<button data-azione="sezione-albo" data-sezione="${k}"><b>${nome}</b><span>${esc(testo)}</span></button>`;
    const voci = a.voci[tipo];
    return `<div class="tasti-albo">${tasto("hall", "Hall of Fame", a.hall.length === 1 ? "1 giocatore" : a.hall.length ? `${a.hall.length} giocatori` : "ancora nessuno")}
        ${tasto("club", "Club più vincenti", primo && primo.titoli ? nomeBreve(primo.club.nome) : "ancora nessuno")}
        ${tasto("maglie", "Maglie ritirate", m.ritirate.length ? String(m.ritirate.length) : m.candidati.length ? "puoi sceglierne" : "ancora nessuna")}
        ${tasto("ritiri", "Ritiri", "stagione per stagione")}</div>
      <div class="carta vetrina"><h3>Primati</h3>${segmenti(GRUPPI_ALBO, gruppo, "albo-gruppo", "Primati di")}${tipi.length > 1 ? segmenti(tipi, tipo, "albo-tipo", "Tipo di primato") : ""}
        ${voci.some((k) => righeAlbo(a, tipo, k).length) ? `<div class="lista">${voci.map((k) => rigaVetrina(a, tipo, k)).join("")}</div>`
      : `<p class="tenue piccolo">Ancora nessun primato: ${MEDIE_ALBO.includes(tipo) ? "le medie arrivano a stagione finita" : tipo === "palmares" ? "arriva con i primi premi" : tipo === "playoff" ? "arrivano con i playoff" : "arrivano con le partite"}.</p>`}</div>`;
  },
  // DEC152: chi ha smesso alla fine di ogni stagione
  async ritiri() {
    const d = await chiama("ritiri", stagioneRitiri ? { stagione: Number(stagioneRitiri) } : {});
    if (!d.attiva) return `<div class="carta"><h3>I ritiri</h3><p class="tenue piccolo">${esc(d.motivo)}.</p></div>`;
    const carta = (titolo, righe, n) => (righe.length ? `<div class="carta"><h3>${titolo}</h3><div class="lista">${aPezzi(righe.map((r) => voceRitirato(r)), n)}</div></div>` : "");
    const maglie = d.giocatori.filter((r) => d.maglie.includes(r.id)).map((r) => `<b>${esc(r.nome)}</b>`).join(", ").replace(/, ([^,]*)$/, " e $1");
    return `<div class="carta in-evidenza"><h3>I ritiri della stagione ${d.stagione}</h3>
        ${d.stagioni.length > 1 ? `<select id="ritiri-stagione" aria-label="Stagione">${opzioniSelect(d.stagioni.map((n) => [n, `Stagione ${n}`]).reverse(), d.stagione)}</select>` : ""}
        <p>${riassuntoRitiri(d)}${d.altri ? ` ${d.altri === 1 ? "Un altro ha" : `Altri ${d.altri} hanno`} smesso senza avere mai giocato nella lega.` : ""}</p>
        ${maglie ? `<p class="piccolo">Puoi ritirare la maglia di ${maglie}.</p><div class="bottoni"><button class="bottone secondario piccolo" data-azione="sezione-albo" data-sezione="maglie">Maglie ritirate</button></div>` : ""}</div>
      ${carta("Entrano nella Hall of Fame", d.giocatori.filter((r) => r.hall), 10)}${carta("Dal tuo club", d.giocatori.filter((r) => !r.hall && r.mio), 10)}
      ${carta("Tutti gli altri", d.giocatori.filter((r) => !r.hall && !r.mio), 8)}
      <p class="tenue piccolo nota-ritiri">Le cifre sono quelle fatte in questa lega, in regular season. I punti Hall vengono da premi, titoli e valutazione: nella Hall of Fame si entra con ${num(d.soglia, 0)} punti e almeno ${d.minimo} stagioni.</p>`;
  },
  hall(a) {
    const premi = (p) => elencoVittorie(Object.entries(p));
    const voci = a.hall.map((r) => `<div class="voce"><div class="corpo"><div class="nome">${giocatoreAlbo(r)}</div>
        <div class="dett">Entra nella stagione ${r.stagione} · ${stagioni(r.stagioni)} nella lega, ${partite1(r.partite)}, ${num(r.punti)} punti e ${num(r.valutazione)} di valutazione a partita</div>
        ${Object.keys(r.palmares).length ? `<div class="dett">${esc(premi(r.palmares))}</div>` : ""}</div><div class="valore">${num(r.punteggio, 0)}<small>punti</small></div></div>`);
    const h = a.regole_hall;
    const punti = Object.entries(h.premi).map(([k, n]) => `${nomePremio(k)} ${n}`).join(", ");
    return `<div class="carta"><h3>Hall of Fame della lega</h3>
      <p class="tenue piccolo">Ci entra da solo chi si ritira con almeno ${h.stagioni} stagioni nella lega e ${num(h.punteggio, 0)} punti: ${esc(punti)};
        ogni titolo ${h.titolo}, ogni coppa ${h.coppa}, e un punto ogni ${num(h.valutazione, 0)} di valutazione totale. Conta solo quello che ha fatto in questa lega.</p>
      ${voci.length ? `<div class="lista">${aPezzi(voci, 15)}</div>` : '<p class="tenue piccolo">Ancora nessuno: si entra quando ci si ritira.</p>'}</div>`;
  },
  club(a) {
    const righe = a.club.map((r) => `<tr class="${r.club.numero === stato.club.numero ? "mia" : ""}" data-rosa="${r.club.numero}" tabindex="0">
      <td class="sx"><span class="club-riga">${mini(r.club)}<span>${esc(r.club.nome)}</span></span></td><td><b>${r.titoli}</b></td><td>${r.coppe}</td>
      <td>${r.migliore ? `${r.migliore.vinte}-${r.migliore.perse} <span class="tenue">(${r.migliore.stagione})</span>` : "–"}</td></tr>`).join("");
    return `<div class="carta"><h3>Club più vincenti</h3><table class="tabella"><thead><tr><th class="sx">Club</th><th>Titoli</th><th>Coppe</th><th>Migliore stagione</th></tr></thead><tbody>${righe}</tbody></table>
      <p class="tenue piccolo">Titoli dei playoff, coppe (${esc(COPPA())}) e la migliore regular season di ogni club nella lega.</p></div>`;
  },
  maglie(a) {
    const m = a.maglie;
    const fatte = m.ritirate.map((r) => `<div class="voce"><b class="numero-maglia">${esc(r.numero)}</b><div class="corpo"><div class="nome">${giocatoreAlbo(r)}</div>
        <div class="dett">${stagioni(r.stagioni)} nel club, ${partite1(r.partite)}, ${num(r.punti)} punti a partita · maglia ritirata nella stagione ${r.quando}</div></div></div>`).join("");
    const candidati = m.candidati.map((r) => `<div class="con-bottoni"><div class="voce"><div class="corpo"><div class="nome">${giocatoreAlbo(r)}</div>
        <div class="dett">${stagioni(r.stagioni)} nel club, ${partite1(r.partite)}, ${num(r.punti)} punti a partita</div></div></div>
      <div class="bottoni"><button class="bottone secondario piccolo" data-azione="ritira-maglia" data-id="${esc(r.id)}" data-nome="${esc(r.nome)}">Ritira la maglia</button></div></div>`);
    return `<div class="carta in-evidenza"><h3>Maglie ritirate · ${esc(stato.club.nome)}</h3>
        ${fatte ? `<div class="lista">${fatte}</div>` : '<p class="tenue piccolo">Ancora nessuna.</p>'}</div>
      <div class="carta"><h3>Puoi ritirare la maglia di</h3>
        <p class="tenue piccolo">Ex giocatori del club che hanno smesso di giocare, con almeno ${a.stagioni_maglia} stagioni qui. La maglia ritirata resta per sempre.</p>
        ${candidati.length ? `<div class="lista">${aPezzi(candidati, 10)}</div>` : '<p class="tenue piccolo">Per ora nessuno.</p>'}</div>`;
  },
};

// ------------------------------------------------------------ Mercato
const SEZIONI_MERCATO = [["cerca", "Cerca"], ["trattative", "Le mie trattative"], ["contratti", "Contratti"], ["stipendi", "Stipendi"],
  ["bilancio", "Bilancio"],
  ["movimenti", "Movimenti della lega"]];
const NOMI_MOVIMENTI = { draft: "Draft", firma: "Firma", rinnovo: "Rinnovo", scambio: "Scambio", espansione: "Espansione", taglio: "Taglio", rinuncia: "Rinuncia", giovane: "Posto per i giovani", promozione: "Promozione", scadenza: "Scadenza", ritiro: "Ritiro" };
let sezioneMercato = "cerca";
let filtroMercato = { ruolo: "", pos: "", eta_max: "", stima_min: "", club: "", prezzo_max: "", testo: "", ordine: "stima", stagione: "" };
let filtroMovimenti = { club: "", stagione: "", tipo: "" };

function testaMercato() {
  const s = stato;
  const m = s.mercato_stagione;
  const righe = [s.scambi ? `La finestra degli scambi è aperta${s.scambi.stagione ? ` fino alla giornata ${s.scambi.fino_giornata}` : ""}: proponi quanto vuoi, ma ogni no rende quel club un po' più esigente.`
    : m ? "La finestra degli scambi è chiusa: si riapre d'estate, dopo la lotteria del draft, e poi da inizio stagione fino alla scadenza."
      : "La finestra degli scambi è chiusa: si apre in estate, dopo la lotteria del draft, e in stagione fino alla scadenza."];
  if (s.fase === "svincolati") righe.push(`Mercato degli svincolati, giornata ${s.mercato.giorno} di ${s.mercato.giorni}: l'offerta si fa dalla scheda del giocatore, la risposta arriva alla fine della giornata.`);
  if (m && m.aperto) righe.push(`Gli svincolati si firmano fino alla giornata ${m.fino_giornata}: dalla scheda del giocatore, firma subito se offri almeno quello che chiede.`);
  if (m && m.scegli_prima) righe.push(SCEGLI_PRIMA);
  if (m && !m.aperto) righe.push("Gli svincolati non si firmano più fino all'estate: mancano meno di 10 giornate alla fine della regular season.");
  if (s.fase === "completamento") righe.push("Gli svincolati rimasti firmano al minimo, dalla loro scheda.");
  return `<div class="carta ${s.scambi || s.fase === "svincolati" || (m && m.aperto) ? "in-evidenza" : ""}"><h2>Mercato</h2>${righe.map((t) => `<p class="piccolo">${t}</p>`).join("")}
    ${s.scambi ? avvisoBloccato("scambi") : ""}${s.fase === "svincolati" || (m && m.aperto) ? avvisoBloccato("offerte") : ""}
    ${s.scambi ? `<div class="bottoni"><button class="bottone" data-azione="scambio">Proponi uno scambio</button>
      <button class="bottone secondario" data-azione="cerca-offerte">Cerca offerte</button>
      <button class="bottone secondario" data-azione="che-cosa-volete">Che cosa volete per lui?</button></div>` : ""}</div>`;
}

function mercatoCerca() {
  if (FASI_INIZIALI.includes(stato.fase)) return vuoto("Prima del draft iniziale i club non hanno giocatori: quelli del draft si guardano nell'Ufficio.");
  const f = filtroMercato;
  const club = [["0", "Svincolati"], ...stato.club_lega.filter((c) => c.numero !== stato.club.numero).map((c) => [c.numero, c.nome])];
  const campo = (k, nome, attr) => `<div class="campo"><label for="mf-${k}">${nome}</label><input id="mf-${k}" data-mf="${k}" ${attr} autocomplete="off" placeholder="qualsiasi" value="${esc(f[k])}"></div>`;
  return `<div class="carta"><div class="due">
      <div class="campo"><label for="mf-ruolo">Ruolo</label><select id="mf-ruolo" data-mf="ruolo">${opzioniSelect(Object.keys(stato.ruoli).map((r) => [r, r]), f.ruolo, "Tutti")}</select></div>
      <div class="campo"><label for="mf-pos">Posizione</label><select id="mf-pos" data-mf="pos">${opzioniSelect(opzioni.posizioni.map((p) => [p, p]), f.pos, "Tutte")}</select></div>
      ${campo("eta_max", "Età massima", 'inputmode="numeric"')}${campo("stima_min", "Stima minima", 'inputmode="numeric"')}
      <div class="campo"><label for="mf-club">Club</label><select id="mf-club" data-mf="club">${opzioniSelect(club, f.club, "Tutti gli altri")}</select></div>
      ${campo("prezzo_max", "Prezzo massimo", 'inputmode="decimal"')}</div>
    <div class="cerca"><input id="mf-testo" data-mf="testo" type="search" placeholder="Cerca per nome" autocomplete="off" value="${esc(f.testo)}"></div>${menuOrdine("mercato", SC().ordini, { stipendio: "Prezzo" })}
    <p class="tenue piccolo">Il prezzo è lo stipendio; per gli svincolati, la richiesta come la stimi tu. La ricerca per nome ignora gli accenti.</p></div>
    <div class="carta"><div id="mercato-elenco" class="lista"><p class="tenue piccolo">Cerco…</p></div></div>`;
}

let richiestaMercato = 0;
async function caricaMercato() {
  const mia = ++richiestaMercato;
  const args = Object.fromEntries(Object.entries(filtroMercato).filter(([, x]) => String(x).trim() !== "").map(([k, x]) => [k, String(x).trim()]));
  try {
    const r = await chiama("mercato_cerca", args);
    const el = $("#mercato-elenco");
    if (mia !== richiestaMercato || !el) return;
    const righe = r.giocatori.map((g) => {
      const prezzo = g.club ? ` · ${costoGiocatore(g)}` : ` · svincolato, chiede ${cr(g.prezzo)}${g.interesse != null ? `, ${quantiClub(g.interesse)}` : ""}`;
      const tratta = r.finestra && g.club
        ? `<div class="bottoni"><button class="bottone piccolo secondario" data-azione="tratta" data-club="${g.club}" data-id="${esc(g.id)}">Tratta</button></div>` : "";
      return `<div class="con-bottoni">${voceInOrdine(r, g, prezzo)}${tratta}</div>`;
    });
    el.innerHTML = righe.length ? notaOrdine(r) + aPezzi(righe) + (r.totale > r.giocatori.length ? `<p class="tenue piccolo">I primi ${r.giocatori.length} di ${r.totale}: usa i filtri per gli altri.</p>` : "")
      : '<p class="tenue piccolo">Nessun giocatore con questi filtri.</p>';
  } catch (e) { avviso(e.message); }
}

function mercatoTrattative() {
  const s = stato;
  const parti = [];
  if (s.scambi) parti.push(cartaFinestra());
  if (s.fase === "svincolati") {
    parti.push(`<div class="carta"><h3>Offerte agli svincolati</h3>${listaOfferte() || '<p class="tenue piccolo">Nessuna offerta. Cercali in «Cerca» con il club «Svincolati».</p>'}</div>`);
  }
  return parti.join("") || vuoto("Nessuna trattativa aperta: gli scambi si fanno in stagione, fino alla scadenza, e in estate dalla lotteria del draft in poi, le offerte agli svincolati nel loro mercato d'estate.");
}

async function mercatoContratti() {
  const c = await chiama("contratti");
  const aperto = SC().fasi_anticipato.includes(stato.fase);
  const giocatoriC = c.giocatori.map((g) => {
    const x = g.anticipato || {};
    const et = etichetteContratto(g);
    const durate = x.massimo > x.minimo ? `da ${x.minimo} a ${stagioni(x.massimo)}` : stagioni(x.anni);
    const rinnovo = aperto && x.stipendio != null ? `rinnovo anticipato possibile: ${durate}, chiede ${cr(x.stipendio)}` : "";
    return `<div class="con-bottoni"><button class="voce" data-giocatore="${esc(g.id)}">${posB(g.pos)}<div class="corpo"><div class="nome">${nomeG(g)}</div>
        <div class="dett">${g.eta} anni · firmato per ${stagioni(g.durata)}, ancora ${stagioni(g.anni)}${g.in_coda ? ` · ${cr(g.prossimi[g.in_coda])} dal contratto nuovo, tra ${stagioni(g.in_coda)}` : g.variazione && g.anni > 1 ? ` · ${testoVariazione(g.variazione)}` : ""}</div>${rinnovo ? `<div class="dett">${maiuscola(rinnovo)}</div>` : ""}
        ${et ? `<div class="etichette">${et}</div>` : ""}</div><div class="valore">${cr(g.stipendio)}<small>a stagione</small></div></button>
      ${aperto && x.stipendio != null ? `<div class="bottoni">${bottoneAnticipato(g.id, g.nome, { stipendio: g.stipendio, anni: g.anni, perde: g.esordiente && g.opzione }, x, "piccolo")}</div>` : ""}</div>`;
  }).join("");
  const persone = c.tecnico_e_staff.map((p) => `<div class="voce"><div class="corpo"><div class="nome">${esc(p.chi === "tecnico" ? "Tecnico" : SC().ruoli_staff[p.chi] || p.chi)}: ${esc(p.nome)}</div>
    <div class="dett">${p.contratto ? `ancora ${stagioni(p.contratto.anni)}` : ""}</div></div><div class="valore">${p.contratto ? cr(p.contratto.stipendio) : "–"}<small>a stagione</small></div></div>`).join("");
  const k = c.cassa;
  return `<div class="carta"><h3>Monte ingaggi</h3><div class="cifre">${cifra("monte", cr(c.monte))}${cifra("tetto", tettoT(c.tetto))}${cifra("stipendio minimo", cr(stato.stipendio_minimo))}
      ${c.soglia_tassa != null ? cifra("soglia tassa", cr(c.soglia_tassa)) : ""}${cifra("tassa", cr(c.tassa))}${c.morto ? cifra("tagliati", cr(c.morto)) : ""}</div>
      <p class="tenue piccolo">Stipendi già firmati: ${c.stagioni.map((x, j) => `${j ? `tra ${stagioni(j)}` : "ora"} ${cr(x)}`).join(" · ")}.</p>
      <p class="tenue piccolo">${aperto ? "Ora puoi rinnovare in anticipo chi ha il bottone; per gli altri il motivo è nella loro scheda, sotto «Contratto»."
        : "Chi è in scadenza si rinnova per tutta la stagione; gli altri a metà stagione e in estate, dopo le scadenze."} Il nuovo contratto vale da subito o, se è meno di oggi, quando finisce quello in corso.</p></div>
    <div class="carta"><h3>Giocatori</h3><div class="lista">${giocatoriC}</div></div>
    ${gruppo("", [tendina("c-staff", `<div class="carta"><h3>Tecnico e staff</h3><div class="lista">${persone || '<p class="tenue piccolo">Nessuno.</p>'}</div></div>`, `${c.tecnico_e_staff.length} sotto contratto`),
    tendina("c-cassa", `<div class="carta"><h3>Cassa</h3><div class="cifre">${cifra("in cassa", importo(k.cassa))}${cifra("da spendere", cr(k.disponibile))}${cifra("massimo", cr(k.massimo))}</div>
      ${k.movimenti.length ? `<div class="lista">${k.movimenti.map(([voce, x]) => `<div class="voce"><div class="corpo">${esc(voce)}</div><div class="valore">${x > 0 ? "+" : ""}${importo(x)}</div></div>`).join("")}</div>` : ""}</div>`, `${importo(k.cassa)} in cassa`)])}`;
}

// DEC107, DEC108: guadagni, spese e debiti del club
const importo = (x) => `${x < 0 ? "−" : ""}${cr(Math.abs(x))}`;
const conSegno = (x) => `<span class="${x < 0 ? "t-rossa" : x > 0 ? "t-verde" : ""}">${x > 0 ? "+" : ""}${importo(x)}</span>`;

function tabellaConti(x) {
  const riga = ([nome, y], segno) => `<tr><td class="sx">${esc(nome)}</td><td>${segno}${cr(y)}</td></tr>`;
  const somma = (righe) => righe.reduce((t, [, y]) => t + y, 0);
  return `<table class="tabella conti"><tbody>
    <tr class="conti-testa"><th class="sx">Guadagni</th><th>${cr(somma(x.guadagni))}</th></tr>${x.guadagni.map((r) => riga(r, "+")).join("")}
    <tr class="conti-testa"><th class="sx">Spese</th><th>${cr(somma(x.spese))}</th></tr>${x.spese.map((r) => riga(r, "−")).join("")}
    <tr class="conti-saldo"><th class="sx">Saldo</th><th>${conSegno(x.saldo)}</th></tr></tbody></table>`;
}

async function mercatoBilancio() {
  const b = await chiama("bilancio");
  const p = b.previsione;
  const rosso = b.cassa < 0;
  const avvisi = rosso ? `<p class="piccolo t-rossa">Sei in debito di ${crediti1(-b.cassa)}${b.mercato_fermo ? ": il mercato è bloccato finché la cassa non torna sopra zero" : ""}.</p>` : "";
  const spazio = !p ? "" : p.spazio >= 0 ? `Puoi aggiungere stipendi fino a circa ${crediti1(p.spazio)} senza chiudere in rosso.`
    : `Per non chiudere in rosso devi togliere circa ${crediti1(-p.spazio)} di stipendi.`;
  const prossimo = !p ? "" : `<div class="carta in-evidenza"><h3>${p.aperta ? "Questa stagione, se va avanti così" : "La prossima stagione, con la rosa di oggi"}</h3>
      ${tabellaConti(p)}
      <p class="piccolo">In cassa alla fine: <b class="${p.attesa < 0 ? "t-rossa" : ""}">${importo(p.attesa)}</b>. ${spazio}</p>
      <p class="tenue piccolo">È una stima: cambia con i risultati, i tifosi e gli stipendi. Il conto vero si chiude in estate.</p></div>`;
  const chiusi = b.chiusi.map((x, i) => `<details class="conto-chiuso"${i ? "" : " open"}><summary>Stagione ${x.stagione}: saldo ${conSegno(x.saldo)}, in cassa ${importo(x.cassa)}</summary>${tabellaConti(x)}</details>`).join("");
  const r = b.regola;
  const club = b.club.map((c) => `<tr tabindex="0" data-rosa="${c.numero}" class="${c.numero === stato.club.numero ? "mia" : ""}"><td class="sx"><div class="st-nome">${mini(c)}<span>${esc(c.nome)}</span></div></td>
    <td class="${c.cassa < 0 ? "t-rossa" : ""}">${importo(c.cassa)}</td><td>${c.saldo == null ? "–" : conSegno(c.saldo)}</td><td>${cr(c.monte)}</td><td>${c.tifosi}</td></tr>`).join("");
  return `<div class="carta ${rosso ? "in-evidenza" : ""}"><h3>Conti del club</h3><div class="cifre">${cifra("in cassa", importo(b.cassa))}${b.chiusi.length ? cifra("ultimo saldo", conSegno(b.chiusi[0].saldo)) : ""}${cifra("monte ingaggi", cr(b.monte))}${cifra("tifosi (su 100)", b.tifosi)}</div>
      ${avvisi}<p class="tenue piccolo">In cassa restano al massimo ${crediti1(b.massimo)}: il resto va alla proprietà. Più vinci e più tifosi hai: riempiono il palazzetto e attirano gli sponsor. Le stelle fanno vendere le maglie.</p></div>
    ${prossimo}
    ${gruppo("", [tendina("b-rosso", `<div class="carta"><h3>Se chiudi in rosso</h3><p class="piccolo">Regola di oggi: penalità ${esc(r.nome)}${r.dopo ? `; dalla prossima stagione ${esc(r.dopo)}` : ""}.</p>
      <ul class="penalita">${r.penalita.map(([testo, vale]) => `<li class="${vale ? "" : "tenue"}">${esc(testo)}${vale ? "" : " <b>Oggi non vale.</b>"}</li>`).join("")}</ul>
      <p class="tenue piccolo">Le penalità si possono votare alla riunione di lega, in estate.</p></div>`, `penalità ${esc(r.nome)}`),
    tendina("b-chiusi", b.chiusi.length ? `<div class="carta"><h3>Bilanci chiusi</h3>${chiusi}</div>` : "", stagioni(b.chiusi.length)),
    tendina("b-altri", `<div class="carta"><h3>I conti degli altri</h3><table class="tabella conti-club"><thead><tr><th class="sx">Club</th><th>Cassa</th><th>Ultimo saldo</th><th>Monte</th><th>Tifosi</th></tr></thead><tbody>${club}</tbody></table></div>`, `${b.club.length} club`)])}`;
}

// DEC47, LEG157: gli stipendi per stagione, una riga per giocatore e una colonna per stagione
let clubStipendi = "";   // "" = il tuo club
const FINE_CONTRATTO = { restricted: ["restr.", "alla scadenza può essere un restricted: il club può pareggiare le offerte degli altri"],
  bird: ["Bird", "alla scadenza è svincolato, ma puoi rifirmarlo con i diritti Bird"], libero: ["libero", "alla scadenza è svincolato"],
  scade: ["scade", "il contratto è finito"] };

function casellaStipendio(c, riga) {
  if (!c) return "<td></td>";
  if (c.k === "f") {
    const [breve, lungo] = FINE_CONTRATTO[c.t] || [c.t, c.t];
    return `<td><span class="st st-fine st-${esc(c.t)}" title="${esc(lungo)}">${esc(breve)}</span></td>`;
  }
  if (c.k === "o") return `<td><span class="st st-opz" title="opzione del club: 2 stagioni a stipendio doppio">${cr(c.s)}</span></td>`;
  const classi = ["st", c.u ? "st-ultima" : "", riga.esordiente ? "st-esord" : "", riga.minimo ? "st-min" : ""].filter(Boolean).join(" ");
  return `<td><span class="${classi}" ${c.u ? `title="ultima stagione di contratto${c.x ? `, a scelta del ${c.x === "giocatore" ? "giocatore" : "club"}` : ""}"` : ""}>${cr(c.s)}${c.x ? `<sup>${c.x === "giocatore" ? "G" : "C"}</sup>` : ""}</span></td>`;
}

async function mercatoStipendi() {
  if (clubStipendi && !stato.club_lega.some((c) => String(c.numero) === String(clubStipendi))) clubStipendi = "";
  const x = await chiama("stipendi", clubStipendi ? { club: Number(clubStipendi) } : {});
  const club = stato.club_lega.filter((c) => c.numero !== stato.club.numero).map((c) => [c.numero, c.nome]);
  const testa = (nome) => `<thead><tr><th class="sx fisso">${nome}</th>${x.stagioni.map((n, j) =>
    `<th>S${n}${j === 0 && x.in_corso ? "<small>in corso</small>" : ""}</th>`).join("")}</tr></thead>`;
  const righe = x.giocatori.map((g) => `<tr tabindex="0" data-giocatore="${esc(g.id)}" class="${g.tieni ? "mia" : ""}"><td class="sx fisso"><div class="st-nome">${posB(g.pos)}<span>${nomeG(g)}</span></div>
      <small class="tenue">${g.eta} anni${g.esordiente ? " · esordiente" : ""}${g.minimo ? " · al minimo" : ""}${g.tieni ? " · lo tieni" : ""}</small></td>
    ${g.celle.map((c) => casellaStipendio(c, g)).join("")}</tr>`).join("");
  const livello = (t) => (x.soglia_tassa != null && t.monte > x.soglia_tassa + 1e-9 ? "st-tassa" : x.tetto != null && t.monte > x.tetto + 1e-9 ? "st-sopra" : "st-sotto");
  const totale = (nome, f, classe = "") => `<tr class="st-totale ${classe}"><th class="sx fisso">${nome}</th>${x.totali.map(f).join("")}</tr>`;
  let piede = totale("Monte", (t) => `<td><b class="${livello(t)}">${cr(t.monte)}</b></td>`);
  if (x.tetto != null) piede += totale("Spazio", (t) => `<td class="${t.spazio < 0 ? "t-rossa" : ""}">${t.spazio < 0 ? "−" : ""}${cr(Math.abs(t.spazio))}</td>`);
  if (x.totali.some((t) => t.tassa > 0)) piede += totale("Tassa", (t) => `<td class="${t.tassa > 0 ? "t-rossa" : "tenue"}">${t.tassa > 0 ? cr(t.tassa) : "–"}</td>`);
  if (x.totali.some((t) => t.opzioni > 0)) piede += totale("Opzioni", (t) => `<td class="tenue">${t.opzioni > 0 ? `+${cr(t.opzioni)}` : ""}</td>`);
  piede += totale("Sotto contratto", (t) => `<td class="tenue">${t.giocatori}</td>`);
  const persone = x.tecnico_e_staff.map((p) => `<tr ${p.chi === "tecnico" ? `tabindex="0" data-tecnico="${esc(p.id)}"` : ""}><td class="sx fisso"><div class="st-nome"><span>${esc(p.nome)}</span></div>
      <small class="tenue">${esc(p.chi === "tecnico" ? "Tecnico" : SC().ruoli_staff[p.chi] || p.chi)}</small></td>${p.celle.map((c) => casellaStipendio(c, p)).join("")}</tr>`).join("");
  const cassa = `<tr class="st-totale"><th class="sx fisso">Dalla cassa</th>${x.totali.map((t) => `<td><b>${t.cassa ? cr(t.cassa) : "–"}</b></td>`).join("")}</tr>`;
  const tetto = x.tetto == null ? "Senza tetto ingaggi."
    : `Tetto di oggi ${cr(x.tetto)}${x.soglia_tassa != null ? `, tassa di lusso sopra ${cr(x.soglia_tassa)}` : ""}: ogni estate sale, di solito di circa il 3%, quindi nelle stagioni future ci sarà un po' più di spazio.`;
  return `<div class="carta"><div class="campo"><label for="stipendi-club">Club</label><select id="stipendi-club">${opzioniSelect(club, clubStipendi, "Il tuo club")}</select></div>
      <p class="tenue piccolo">Una riga per giocatore, una colonna per stagione: il numero è lo stipendio, con il bordo pieno l'ultima stagione di contratto («G» se la decide il giocatore, «C» il club); a tratteggio le stagioni in più di un esordiente (stipendio doppio). Dopo l'ultima: «restr.» può essere un restricted, «Bird» lo rifirmi con i diritti Bird, «libero» diventa svincolato.</p></div>
    <div class="carta"><h3>Giocatori${x.utente ? "" : ` · ${esc(x.club.nome)}`}</h3>${x.giocatori.length ? `<div class="scorre"><table class="tabella stipendi">${testa("Giocatore")}<tbody>${righe}</tbody><tfoot>${piede}</tfoot></table></div>` : '<p class="tenue piccolo">Nessun giocatore sotto contratto.</p>'}
      ${x.morto ? `<p class="tenue piccolo">Nel monte della S${x.stagioni[0]} ci sono anche ${cr(x.morto)} di tagliati.</p>` : ""}
      <p class="tenue piccolo"><b class="st-sotto">Verde</b> sotto il tetto, <b class="st-sopra">arancio</b> sopra, <b class="st-tassa">rosso</b> sopra la soglia della tassa. ${tetto}</p></div>
    ${gruppo("", [tendina("s-staff", `<div class="carta"><h3>Tecnico e staff</h3>${persone ? `<div class="scorre"><table class="tabella stipendi">${testa("Chi")}<tbody>${persone}</tbody><tfoot>${cassa}</tfoot></table></div>
      <p class="tenue piccolo">Tecnico e staff non entrano nel monte: li paga la cassa, a inizio stagione.</p>` : '<p class="tenue piccolo">Nessuno.</p>'}</div>`, `${x.tecnico_e_staff.length} sotto contratto`)])}`;
}

function testoMovimento(x) {
  const k = x.stipendio != null && x.anni ? ` · ${cr(x.stipendio)} × ${x.anni}` : "";
  const testi = { draft: `scelto da ${x.a}`, firma: `firma con ${x.a}`, rinnovo: `rinnova con ${x.a}`, scambio: `da ${x.da} a ${x.a}`,
    espansione: `scelto da ${x.a}, lascia ${x.da}`,
    taglio: `tagliato da ${x.da}`, rinuncia: `non firmato da ${x.da} dopo il draft`, giovane: `posto per i giovani a ${x.a}`, promozione: `passa in rosa a ${x.a}`, scadenza: `lascia ${x.da} a contratto scaduto`, ritiro: `si ritira${x.da ? ` (${x.da})` : ""}` };
  return esc(testi[x.tipo] || "") + k;
}

async function mercatoMovimenti() {
  const args = Object.fromEntries(Object.entries(filtroMovimenti).filter(([, x]) => x !== ""));
  const m = await chiama("movimenti", args);
  const club = stato.club_lega.map((c) => [c.numero, c.nome]);
  const fasi = opzioni.fasi || {};
  const righe = m.movimenti.map((x) => `<div class="movimento ${[x.da, x.a].includes(stato.club.nome) ? "mio" : ""}"><span class="tenue piccolo">S${x.stagione} · ${esc(fasi[x.momento] || x.momento)}</span>
    <div><button class="link" data-giocatore="${esc(x.id)}">${nomeG(x)}</button> ${testoMovimento(x)}</div></div>`);
  return `<div class="carta"><div class="due">
      <div class="campo"><label for="mv-club">Club</label><select id="mv-club" data-mv="club">${opzioniSelect(club, filtroMovimenti.club, "Tutti")}</select></div>
      <div class="campo"><label for="mv-tipo">Tipo</label><select id="mv-tipo" data-mv="tipo">${opzioniSelect(m.tipi.map((t) => [t, NOMI_MOVIMENTI[t] || t]), filtroMovimenti.tipo, "Tutti")}</select></div></div>
      <div class="campo"><label for="mv-stagione">Stagione</label><select id="mv-stagione" data-mv="stagione">${opzioniSelect(m.stagioni.map((s) => [s, `Stagione ${s}`]), filtroMovimenti.stagione, "Tutte")}</select></div></div>
    <div class="carta">${righe.length ? aPezzi(righe) : '<p class="tenue piccolo">Nessun movimento.</p>'}
      ${m.totale > m.movimenti.length ? `<p class="tenue piccolo">I più recenti ${m.movimenti.length} di ${m.totale}: usa i filtri per gli altri.</p>` : ""}</div>`;
}

const SEZIONI_MERCATO_F = { cerca: mercatoCerca, trattative: mercatoTrattative, contratti: mercatoContratti, stipendi: mercatoStipendi,
  bilancio: mercatoBilancio, movimenti: mercatoMovimenti };

async function vistaMercato(v, mio) {
  const corpo = await SEZIONI_MERCATO_F[sezioneMercato]();
  if (mio !== giro) return;
  posa(v, testaMercato() + chipsSezioni(SEZIONI_MERCATO, sezioneMercato, "sezione-mercato") + corpo);
  if ($("#mercato-elenco")) await caricaMercato();
}

// ------------------------------------------------------------ Notizie e storia
let vistaStoria = false;

function cartaStagione(x) {
  const p = x.premi || {};
  return `<div class="carta"><h3>Stagione ${x.stagione}</h3>
    <div class="cifre">${cifra("campione", esc(x.campione))}${x.final_eight ? cifra(COPPA(), esc(x.final_eight)) : ""}${cifra(x.utente.club, `${x.utente.posizione}°`)}</div>
    ${p.mvp ? `<p class="piccolo">MVP: ${premiato(p.mvp)}</p>` : ""}
    ${p.quintetto ? `<p class="piccolo">Quintetto ideale: ${p.quintetto.map(premiato).join(", ")}</p>` : ""}</div>`;
}

async function vistaNotizie(v, mio) {
  let corpo;
  if (vistaStoria) {
    const st = await chiama("storia");
    corpo = st.stagioni.length ? st.stagioni.slice().reverse().map(cartaStagione).join("") : vuoto("Ancora nessuna stagione conclusa.");
  } else {
    const n = await chiama("notizie");
    corpo = `<div class="carta">${n.notizie.length ? `<div class="notizie">${aPezzi(n.notizie.map((x) =>
      `<div class="notizia ${x.k === "utente" ? "mia" : ""}"><span class="stagione">S${x.s}</span>${esc(x.t)}</div>`))}</div>` : '<p class="tenue piccolo">Ancora nessuna notizia.</p>'}</div>`;
  }
  if (mio !== giro) return;
  posa(v, chipsSezioni([["notizie", "Notizie"], ["storia", "Storia"]], vistaStoria ? "storia" : "notizie", "sezione-notizie") + corpo
    + '<div class="bottoni"><button class="bottone secondario" data-azione="menu">Menu iniziale</button></div>');
}

// ------------------------------------------------------------ DEC115: la guida per chi inizia
// Per ogni fase della carriera: che cosa succede e che cosa conviene fare (la carta in cima all'Ufficio)
const GUIDA_FASI = {
  tecnico_iniziale: () => ["Ogni club sceglie il tecnico: decide quintetto, minuti e gioco, e fa crescere i giocatori.",
    "Guarda la fascia e lo stipendio: si paga dalla cassa, e ti servono crediti anche per lo staff. Per cominciare va bene un tecnico di fascia A o B per 2 o 3 stagioni."],
  staff_iniziale: () => ["Quattro persone ti aiutano: medico, preparatore atletico, capo osservatore e analista.",
    "Se i crediti sono pochi parti dal capo osservatore, che ti fa conoscere meglio i giocatori del draft. Un posto può anche restare vuoto."],
  draft_iniziale: () => ["Le squadre scelgono i giocatori uno alla volta, finché le rose sono piene.",
    `All'inizio prendi il più forte, poi pensa ai ruoli: servono almeno ${minimiRuoli()}. Se non sai chi prendere, tocca «Scegli per me».`],
  prestagione: () => ["La stagione sta per cominciare e la proprietà ti ha dato un obiettivo di classifica.",
    "Puoi giocare subito: al resto pensa il tecnico. Se vuoi, più in basso tocca «Allenamento», «Mandato al tecnico» o «Schemi e gerarchie» per aprirli."],
  stagione: () => [`Si gioca la regular season. ${stato.scambi ? `Fino alla giornata ${stato.scambi.fino_giornata} puoi fare scambi.` : "Gli scambi sono chiusi: si riaprono d'estate."}`,
    "Tocca «Gioca la prossima partita», o «Gioca fino a una data» per andare più veloce. Ogni tanto controlla infortuni, morale e proposte degli altri club."],
  final_eight: () => [`Le migliori si giocano la ${esc(COPPA())} in gare secche: chi perde è fuori.`,
    "Se sei in gara giochi un turno alla volta, e prima di ogni partita puoi cambiare la rotazione."],
  meta: () => [stato.scambi && stato.scambi.dopo_meta ? `Metà stagione: gli scambi restano aperti fino alla giornata ${stato.scambi.fino_giornata}.` : "Metà stagione: è l'ultimo momento per gli scambi, poi si riaprono d'estate.",
    "Se punti in alto cerca chi ti manca; se sei indietro puoi cedere un veterano per un giovane o una scelta del draft. Poi continua."],
  playoff: () => ["Chi vince la serie va avanti, chi la perde ha finito la stagione.",
    "Le partite qui contano di più e i migliori giocano più minuti. Tra una gara e l'altra puoi cambiare rotazione e piano per l'avversario."],
  fine_stagione: () => ["La proprietà giudica la stagione: la fiducia sale se hai raggiunto l'obiettivo e scende se l'hai mancato. Intanto i giocatori crescono o calano.",
    "Leggi il resoconto: tecnico e analista dicono chi ha reso meglio e chi non cederebbero. Poi guarda chi smette di giocare, chi è cresciuto e chi è calato: ti serve tra poco, per i rinnovi."],
  esonerato: () => ["La fiducia della proprietà è finita e hai perso il posto.",
    "Se un altro club ti cerca puoi ripartire da lì: guarda la rosa e l'obiettivo prima di scegliere."],
  fine_carriera: () => ["La carriera è finita: qui sotto c'è com'è andata.", "Dal menu iniziale puoi cominciarne un'altra."],
  tecnico: () => ["Comincia l'estate: si parte dai contratti di tecnico e staff.",
    "Se qualcuno è in scadenza rinnovalo o scegline un altro. Se sei contento, vai avanti."],
  rinnovi: () => ["A qualcuno finisce il contratto: chi non rinnovi diventa svincolato e può andare altrove.",
    "Tratta prima con i più importanti. La cifra la scrivi tu, ma ogni no gli fa chiedere il 5% in più. Occhio al monte ingaggi: quello che spendi qui non lo avrai per il mercato."],
  lotteria: () => ["Si estrae l'ordine del prossimo draft: di solito chi è andato peggio ha più probabilità di scegliere tra i primi.",
    "Estrai e scopri quando toccherà a te: subito dopo si riaprono gli scambi. Intanto leggi «I consigli del tecnico»: che ruoli vuole e chi prenderebbe."],
  espansione: () => ["Entrano squadre nuove, che scelgono i giocatori dalle rose delle altre.",
    "Proteggi quelli che non vuoi perdere: di solito i più forti e i giovani migliori."],
  provini: () => ["Prima del draft puoi vedere da vicino alcuni giovani e conoscerli meglio.",
    "Invita quelli tra cui pensi di dover scegliere, o lascia fare allo staff. Gli scambi sono già aperti: puoi salire o scendere nell'ordine, o cedere la scelta."],
  draft: () => ["Le squadre scelgono i giovani che entrano nella lega.",
    "Guarda il potenziale più della stima di oggi: un giovane può metterci qualche stagione a crescere. «Scegli per me» funziona anche qui. Se chi vuoi sta per andare via, chiedi la scelta a chi è di turno, o cedi la tua."],
  firme_draft: () => ["Decidi se dare un contratto ai giovani che hai scelto.",
    "Costano poco e, all'inizio, il club decide se tenerli: di solito conviene firmarli, se in rosa c'è posto."],
  summer: () => ["I giovani giocano un piccolo torneo estivo.", "Manda chi ha bisogno di giocare: cresce un po' e impari a conoscerlo. Poi guarda come va."],
  riunione: () => ["I club votano le regole della prossima stagione.", "Leggi a chi conviene ogni proposta e vota. Se una regola ti va bene com'è, vota no."],
  scambi: () => ["Adesso scambiano tutti i club.", "Un club accetta se ci guadagna anche lui: con «Cerca offerte» scopri che cosa ti danno per un tuo giocatore, con «Che cosa volete per lui?» che cosa vorrebbero per uno dei loro."],
  svincolati: () => ["Mercato degli svincolati: a ogni giornata i giocatori liberi scelgono tra le offerte ricevute.",
    "Offri a chi ti serve almeno quello che chiede, e tieni un'alternativa: puoi trovare concorrenza. Se un restricted sceglie un altro club, il suo può pareggiare."],
  completamento: () => ["Ultimo passo dell'estate: la rosa deve essere pronta per la nuova stagione.",
    `Servono almeno ${opzioni.rosa.minima} giocatori, con almeno ${minimiRuoli()}. Chi manca puoi firmarlo al minimo; se lasci buchi li riempie il gioco.`],
};
const RUOLI_PLURALI = { Guardia: "guardie", Ala: "ali", Centro: "centri" };
const RUOLI_ARTICOLO = { Guardia: "le guardie", Ala: "le ali", Centro: "i centri" };
const minimiRuoli = () => inFilaE(Object.entries(opzioni.rosa.minimi).map(([r, n]) => `${n} ${RUOLI_PLURALI[r] || r.toLowerCase()}`));

// I capitoli della guida: titolo e paragrafi (o voci «parola: spiegazione»)
const CAPITOLI = [
  ["idea", "In breve", () => ["Sei il general manager di un club: scegli tecnico, staff e giocatori, fai quadrare i conti e provi a vincere il titolo. In campo ci va la squadra, con il tuo tecnico.",
    "Durante la stagione il <b>presidente</b> e il <b>tecnico</b> possono chiederti qualcosa: la simulazione si ferma e una finestra ti fa rispondere subito, o decidere dopo nell'Ufficio.",
    "Una stagione va così: regular season (con una coppa a metà, se la lega non l'ha tolta), playoff, poi l'estate con contratti, draft e mercato. E si ricomincia.",
    "Alla coppa vanno le migliori di 4 giornate di campionato, estratte prima della stagione: nel calendario hanno una C, e la loro classifica è in Lega, sotto il nome della coppa.",
    "La proprietà ti dà un obiettivo di classifica. Se lo raggiungi la <b>fiducia</b> sale, se lo manchi scende: a zero, se hai lasciato accesa la regola, ti esonera.",
    "Quasi tutto può farlo qualcun altro: il tecnico decide minuti e schemi, lo staff propone i giovani, «Scegli per me» sceglie nel draft. Comincia così e prendi in mano una cosa alla volta."]],
  ["prima", "La prima stagione, passo per passo", () => [`<ol class="passi"><li><b>Tecnico e staff.</b> Scegli chi puoi pagare: conta di più il tecnico.</li>
      <li><b>Draft iniziale.</b> Prima i più forti, poi i ruoli che mancano. Con «NBA di oggi» questi due passi sono già fatti.</li>
      <li><b>Pre-stagione.</b> Guarda l'obiettivo e comincia a giocare.</li>
      <li><b>Regular season.</b> Gioca una partita alla volta o fino a una data. Se perdi spesso guarda in Rosa quale ruolo è debole.</li>
      <li><b>Metà stagione.</b> Di solito è l'ultima occasione per uno scambio.</li>
      <li><b>Playoff.</b> Se ci arrivi, gioca gara per gara; se no guarda chi vince.</li>
      <li><b>Estate.</b> Rinnova chi vuoi tenere, scegli nel draft, firma gli svincolati che ti servono e riparti.</li></ol>`]],
  ["giocatori", "Capire i giocatori", () => ["<b>Fascia</b>: da S, i più grandi, ad A, B, C e D. Dice quanto è grande il giocatore al suo meglio, non quanto vale oggi.",
    "<b>Stima</b>: due numeri, per esempio 72–78. Il valore vero sta quasi sempre lì in mezzo: più <b>conosci</b> il giocatore, più i due numeri si avvicinano. Quelli della tua rosa li conosci bene.",
    "<b>Potenziale</b>: per i giovani, il minimo e il massimo che possono raggiungere. BOOM è la probabilità di avvicinarsi al massimo, BUST quella di restare vicino al minimo.",
    "<b>Età</b>: si cresce da giovani, poi si resta al proprio meglio per qualche stagione, poi si cala. Un contratto lungo a un veterano è un rischio.",
    "<b>Umore e carattere</b>: chi gioca poco o perde sempre può chiedere di andarsene. Nella sua scheda, sotto «Contratto», puoi vedere perché e fargli una promessa."]],
  ["squadra", "Rosa e partite", () => [`In rosa stanno da ${opzioni.rosa.minima} a ${stato ? stato.rosa_massima : opzioni.rosa.massima} giocatori, con almeno ${minimiRuoli()}.`,
    "Quintetto e minuti li sceglie il tecnico. Se vuoi deciderli tu: Rosa, poi «Scegli rotazione e minuti». «Schemi e gerarchie» dice come si attacca, come si difende e chi tira di più.",
    "Chi gioca insieme a lungo si trova meglio: è l'<b>intesa</b>. Cambiare mezza squadra ogni estate costa qualcosa.",
    "Il tecnico può far riposare qualcuno nelle partite che contano poco. Se vuoi dare più peso a tutte, cambia la «Priorità delle prossime gare».",
    "Giocare <b>due partite in due giorni</b> o arrivare da un viaggio lungo stanca: si recupera meno e si rende un po' meno. In Lega, nel calendario, quelle partite sono in arancione.",
    "Contro un <b>rivale</b> la partita conta di più e muove di più il morale. E un <b>ex</b> che ritrova la squadra che l'ha lasciato andare gioca un po' meglio."]],
  ["mercato", "Scambi, svincolati e draft", () => ["<b>Scambi</b>: aperti dalla pre-stagione a metà stagione (o più avanti, se la lega lo vota), e di nuovo d'estate dalla lotteria del draft in poi, anche mentre si sceglie. L'altro club accetta solo se ci guadagna. «Cerca offerte» è il modo più semplice per cominciare; se invece ti piace un giocatore di un altro club, «Che cosa volete per lui?» ti dice che cosa chiederebbero.",
    "Se in due non vi mettete d'accordo, dallo scambio puoi <b>aggiungere un altro club</b>, fino a 4 squadre: decidi tu dove va ogni giocatore e ogni scelta, e lo scambio si fa solo se dicono tutti sì.",
    "<b>Svincolati</b>: giocatori senza squadra. D'estate scelgono tra le offerte di tutti; in stagione, finché il mercato è aperto, rispondono subito.",
    "<b>Draft</b>: ogni estate entrano i giovani. Prima ci sono i <b>provini</b>, per conoscerne meglio alcuni; chi scegli lo puoi firmare o lasciare libero.",
    "<b>Chi prendere</b>: d'estate, dalla lotteria in poi, «I consigli del tecnico» ti dice quali ruoli rinforzare, che tipo di giocatore vuole e tre nomi per ruolo tra draft, altri club e svincolati. In «Resoconto e incedibili» ritrovi chi lui e l'analista non cederebbero. Sono pareri: decidi tu.",
    "Le <b>scelte</b> dei prossimi draft si possono scambiare come i giocatori. Darle via aiuta oggi e costa domani. Puoi anche <b>proteggerle</b> (se escono tra le prime, fino al numero che decidi, restano a te) o dare la migliore o la peggiore di due: nello scambio, filtro «Scelte»."]],
  ["soldi", "Soldi e contratti", () => ["I soldi del gioco sono i <b>crediti</b>. Il <b>monte ingaggi</b> è la somma degli stipendi della rosa; il <b>tetto</b> è quanto si può spendere, secondo la regola scelta all'inizio.",
    "Con «NBA leggero» il tetto si può superare solo in alcuni casi, per esempio per rinnovare un tuo giocatore; chi va molto oltre paga la <b>tassa di lusso</b>. Con «Stretto», «Normale» e «Largo» il tetto non si supera quasi mai.",
    "La <b>cassa</b> è un'altra cosa: d'estate ci entra quello che il club ha guadagnato meno quello che ha speso, stipendi compresi, e paga tecnico, staff, esoneri e tassa di lusso. La trovi, con guadagni e spese, in Mercato, «Bilancio».",
    "Quando rinnovi un giocatore, o fai un'offerta a uno svincolato, la <b>cifra</b> la scrivi tu. Chi rinnova risponde subito: se gli dai quello che chiede accetta; con meno può dire di no, e poi chiede il 5% in più.",
    "Il tetto (in America <b>salary cap</b>) sale un po' ogni estate: all'inizio dei rinnovi un avviso ti dice di quanto.",
    "Nei contratti di almeno 2 stagioni l'<b>ultima</b> può essere a scelta: l'estate prima il giocatore può andarsene, o tu puoi lasciarlo andare senza pagargliela. Si decide nella fase «Rinnovi».",
    "Un giovane fino a 24 anni, o chi finisce il primo contratto, può diventare <b>restricted</b>: gli fai l'offerta qualificante e, se poi sceglie un altro club, puoi pareggiare e tenerlo. Gli altri sono <b>unrestricted</b>: scelgono loro.",
    "Prima di firmare guarda la durata: tagliare un giocatore con anni di contratto davanti può costare, e chi tagli non puoi riprenderlo fino alla prossima estate."]],
  ["dove", "Dove trovare le cose", () => ["<b>Ufficio</b>: in cima che cosa c'è da fare adesso, sotto una riga per ogni altra cosa: toccala per aprirla. Se non sai come andare avanti, torna qui.",
    "<b>Rosa</b>: i tuoi giocatori e, dal menu in alto, quelli degli altri club, con i loro rivali.",
    "<b>Mercato</b>: cerca giocatori, contratti, stipendi, bilancio e movimenti.",
    "<b>Lega</b>: classifica, calendario, All-Star Weekend, playoff, statistiche con i grafici, regole e albo.",
    "<b>I migliori e i tabellini</b>: in Lega, sotto «Team leader», i primi di ogni squadra in ogni voce e la tabella con tutti i giocatori; sotto «Risultati» il tabellino di ogni partita della stagione, di qualunque squadra.",
    "<b>Che cosa dicono gli esperti</b>: escono prima della stagione e alla fine di ogni mese. In Lega trovi la classifica di «Forza» (sotto «Classifica»), la corsa all'MVP (sotto «Premi») e il «Mock draft», chi prenderà ogni club (sotto «Draft»).",
    "<b>Trofei</b>: quando si assegna un premio esce un avviso in alto, più grande per la coppa, il titolo, l'All-Star Game e l'MVP. Dopo restano in Lega, sotto «Premi».",
    "<b>Notizie</b>: quello che è successo e, in fondo, il menu iniziale con le altre carriere.",
    "<b>Grafica</b>: se la preferisci senza rilievo, tocca «Grafica piatta» in fondo a questa guida o nella pagina iniziale. Con lo stesso bottone torni a quella 3D, dove si girano col dito la maglia nella scheda di un giocatore e il pallone della pagina iniziale.",
    "Tocca un nome per aprire la sua scheda, divisa in «Valori», «Statistiche», «Contratto» e «Storia»; la freccia in alto a sinistra ti riporta indietro. La carriera si salva da sola su questo dispositivo: ogni tanto esporta una copia dal menu iniziale."]],
  ["colori", "I colori dei valori", () => ["Il colore dice a colpo d'occhio quanto è forte un giocatore: uno per decina, con il tono più forte dalla metà in su.",
    ...[["campioni", 90, 95], ["stelle", 80, 85], ["titolari", 70, 75], ["da rotazione", 60, 65], ["riserve", 50, 55], ["non ancora pronti", 40]].map(([nome, ...toni]) =>
      `<span class="legenda-ov">${toni.map((t) => `<span class="ov o${t}">${t === 40 ? "0–49" : `${t}–${t + 4}`}</span>`).join("")} ${nome}</span>`),
    "Il colore segue il valore a metà della tua stima. Se il bordo è tratteggiato lo conosci ancora poco, e può essere più forte o più scarso di così: fallo osservare."]],
  ["tasti", "Tastiera e controller", () => ["Si può giocare anche con una <b>tastiera</b>, o con un <b>controller</b> che fa da tastiera. La croce, o le frecce, spostano la selezione, che ha un bordo arancione; un tasto conferma, uno torna indietro, due cambiano scheda e due scorrono la pagina.",
    "I tasti li scegli tu in «Tasti e controller»: tocca «Assegna tutti» e premili uno alla volta.",
    "I menu a tendina si cambiano con sinistra e destra; con su e giù si passa a quello accanto. Per scrivere serve ancora il telefono."]],
  ["parole", "Parole da sapere", () => [["Prelazione", "se hai invitato uno svincolato alla Summer League e gli offri almeno quanto gli altri, firma per te"],
    ["Restricted", "svincolato a cui il club di prima ha fatto l'offerta qualificante: può pareggiare l'offerta che lui sceglie"],
    ["Unrestricted", "svincolato libero di scegliere: nessuno può pareggiare"],
    ["Offerta qualificante", "una stagione al 125% dell'ultimo stipendio, per poter pareggiare le offerte degli altri"],
    ["Diritti Bird", "permettono di rinnovare un proprio giocatore anche sopra il tetto, con «NBA leggero»"],
    ["Opzione", "chi decide se si gioca l'ultima stagione: il giocatore o il club. Alla fine del primo contratto di un giovane il club può anche tenerlo altre 2 stagioni, a stipendio doppio"],
    ["Mandato", "quello che chiedi al tecnico: più giovani, un certo quintetto, un certo gioco"],
    ["Morale", "quello della squadra: sale con le vittorie, soprattutto se inattese"],
    ["R accanto al nome", "rookie: è al primo anno, scelto nell'ultimo draft"],
    ["Play-in", "le gare secche per gli ultimi posti nei playoff"],
    ["Valutazione", "un numero che riassume la partita: punti, rimbalzi, assist e il resto, meno gli errori"],
    ["Posti per i giovani", "posti in più fuori dalla rosa: chi li occupa si allena e gioca poche partite"],
  ].map(([k, t]) => `<b>${k}</b>: ${t}.`)],
];

const CHIAVE_GUIDA = "baa-guida";
// La carta nell'Ufficio: accesa nella prima stagione, poi solo se l'utente la vuole; la scelta resta sul dispositivo
function guidaAccesa() {
  let scelta = null;
  try { scelta = localStorage.getItem(CHIAVE_GUIDA); } catch (e) { /* senza localStorage vale la prima stagione */ }
  return scelta ? scelta === "si" : stato.stagione <= 1;
}
function accendiGuida(si) {
  try { localStorage.setItem(CHIAVE_GUIDA, si ? "si" : "no"); } catch (e) { /* non si ricorda */ }
}

function cartaGuida() {
  const testi = GUIDA_FASI[stato.fase];
  if (!testi || !guidaAccesa()) return "";
  const [cosa, fai] = testi();
  return `<div class="carta guida"><h3>Guida · ${esc(stato.nome_fase)}</h3><p class="piccolo">${cosa}</p><p class="piccolo"><b>Che cosa fare.</b> ${fai}</p>
    <div class="bottoni"><button class="bottone secondario piccolo" data-azione="guida">Apri la guida</button>
      <button class="bottone secondario piccolo" data-azione="guida-ufficio">Nascondi</button></div></div>`;
}
const RIGA_GUIDA = '<div class="riga-guida"><button class="link" data-azione="guida">Guida: come si gioca</button></div>';
const testoAccendi = () => (guidaAccesa() ? "Non mostrarla nell'Ufficio" : "Mostrala nell'Ufficio a ogni passo");

function apriGuida(capitolo) {
  const aperto = Math.max(0, CAPITOLI.findIndex(([k]) => k === capitolo));
  const capitoli = CAPITOLI.map(([, titolo, testi], i) => `<details class="capitolo"${i === aperto ? " open" : ""}><summary>${titolo}</summary>${testi()
    .map((t) => (t.startsWith("<ol") ? t : `<p class="piccolo">${t}</p>`)).join("")}</details>`).join("");
  apriFoglio(`<h2>Guida</h2><div class="carta">${capitoli}</div>
    <div class="bottoni"><button class="bottone secondario piccolo" data-azione="tasti">Tasti e controller</button>${stato ? `<button class="bottone secondario piccolo" data-azione="guida-ufficio">${testoAccendi()}</button>` : ""}${BOTTONE_GRAFICA()}</div>`);
  if (aperto) $(".capitolo[open]").scrollIntoView({ block: "start" });
}

function cambiaGuida(el) {
  const si = !guidaAccesa();
  accendiGuida(si);
  if (el.closest("#foglio")) el.textContent = testoAccendi();
  else avviso("La ritrovi in fondo all'Ufficio", true);
  disegna();
}

// Le scelte consigliate per la prima carriera: una lega più piccola e regole più semplici
const PER_INIZIARE = { squadre: 16, livello: "Facile", tetto: "Largo" };
function sceltePerIniziare() {
  for (const [k, valore] of Object.entries(PER_INIZIARE)) {
    const campo = $(`#n-${k}`);
    campo.value = String(valore);
    campo.dispatchEvent(new Event("change", { bubbles: true }));
  }
  $("#n-esonero").checked = false;
  avviso("Scelte consigliate messe: ora crea la lega", true);
}

// ------------------------------------------------------------ azioni della pagina
function valoreMandato() {
  const dimensione = $("#m-dimensione").value || null;
  return { quintetto: $("#m-quintetto").value || null, dimensione, verso: Number($("#m-verso").value), giovani: $("#m-giovani").checked };
}

// Un'azione che non cambia fase, con un avviso quando riesce
// D'estate la risposta arriva alla fine della giornata di mercato; in stagione (DEC54) lo svincolato risponde subito e, se dice no,
// la sua scheda si riapre con la richiesta aggiornata
async function offriSvincolato(id, stipendio, anni, variazione = 0, ultima = "") {
  const s = await azione("offri", { id, stipendio, anni, variazione: anni > 1 ? variazione : 0, ultima: anni > 1 ? ultima : "" }, stato.mercato_stagione ? "Il giocatore valuta l'offerta…" : null);
  if (!s) return;
  const r = s.risposta_offerta;
  if (!r) {
    const v = ((s.trattative || []).find((x) => x.id === id) || {}).svincolato || {};
    return v.ostacolo ? avviso(`Offerta fatta, ma adesso non vale: ${OSTACOLI[v.ostacolo]}`)
      : avviso("Offerta fatta: risponde alla fine della giornata", true);
  }
  if (r.firmato) return avviso(`${r.nome} firma per te${r.altre ? ". Ora hanno firmato anche le altre squadre" : ""}`, true);
  avviso(`${r.nome} dice di no. ${r.motivo}`);
  apriGiocatore(id);
}

async function fatto(cmd, args, testo, messaggio = null) {
  const s = await azione(cmd, args, messaggio);
  if (s) avviso(testo, true);
  return s;
}

// Dalla scheda del giocatore (il bottone ha l'id) o dal foglio del piano (giocatore scelto nel menu)
function assegnaPiano(el) {
  const daScheda = !!el.dataset.id;
  const id = daScheda ? el.dataset.id : $("#p-giocatore").value;
  const tipo = $(daScheda ? "#piano-tipo" : "#p-tipo").value;
  const pos = tipo === SC().piano_posizione ? $(daScheda ? "#piano-pos" : "#p-pos").value : null;
  return azione("assegna_piano", { id, tipo, pos }, null);
}

async function discorso(el) {
  const s = await azione("discorso", { tono: el.dataset.tono });
  if (s && s.discorso != null) avviso(`Morale della squadra ${segno(s.discorso)}`, true);
}

async function osserva(el) {
  const s = await azione("osserva", { id: el.dataset.id }, null);
  if (s) avviso(`Incarichi agli osservatori: ${s.incarichi.length} di ${SC().incarichi}`, true);
}

function gioca(el) {
  // DEC49: l'Ufficio gioca la prossima giornata, oppure fino al giorno della prossima partita se prima c'è un riposo
  return simula({ ...(el.dataset.data ? { data: el.dataset.data } : { fino: el.dataset.fino }), richieste: el.dataset.fino !== "tutto" });
}

async function simula(args) {
  const s = await azione("gioca", args, "Si gioca…");
  dopoSimulazione(s, args);
  return s;
}

function giocaPlayoff(el) {
  return azione("gioca_playoff", { fino: el.dataset.fino }, "Si gioca…");
}

const AZIONI_PAGINA = {
  indietro: () => indietro(),
  nuova: nuovaCarriera, "mescola-nomi": mescolaNomi, continua, esporta, importa, elimina, menu: menuIniziale,
  "riprova-salvataggio": riprovaSalvataggio,
  striscia: toccaStriscia, "chiudi-striscia": () => { $("#striscia").hidden = true; },
  "parte-scheda": cambiaParte,
  "mostra-altri": (el) => { const altri = el.previousElementSibling; if (altri) altri.hidden = false; el.remove(); },
  durata: sceltaAnni,
  "filtro-pos": filtraPosizione,
  // tecnico e staff
  "scegli-tecnico": (el) => azione("scegli_tecnico", { id: el.dataset.id, anni: durata }),
  "scegli-staff": (el) => azione("scegli_staff", { id: el.dataset.id, anni: durata }),
  "conferma-staff": () => azione("conferma_staff"),
  "cambia-tecnico": apriTecnici,
  "cambia-staff": (el) => apriStaff(el.dataset.ruolo),
  "rinnova-contratto": (el) => fatto("rinnova_contratto", { chi: el.dataset.chi, anni: durata ?? SC().anni_predefiniti }, "Contratto rinnovato"),
  "tieni-tecnico": () => azione("tieni_tecnico"),
  // draft e lotteria
  osservati: () => apriOsservati(),
  "avvia-draft": () => azione("avvia_draft", {}, "Gli osservatori fanno il loro lavoro…"),
  "avanza-draft": (el) => azione("avanza_draft", { modo: el.dataset.modo }, el.dataset.modo === "una" ? null : "Il draft va avanti…"),
  calma: avanzaConCalma,
  pausa: () => { calma = false; },
  "completa-draft": async () => (await conferma({ titolo: "Completare il draft?", testo: "Le tue scelte rimaste le fa il tuo staff.", si: "Completa il draft" }))
    && azione("completa_draft", {}, "Completo il draft…"),
  "scelta-auto": (el) => unaVolta(el, () => azione("scelta_automatica", {}, null)),
  "scegli-giocatore": (el) => unaVolta(el, () => azione("scegli_giocatore", { id: el.dataset.id }, null)),
  "firme-scegli": scegliFirma,
  "firme-conferma": confermaFirme,
  osserva,
  tabellone: apriTabellone,
  estrai: estraiLotteria,
  "provini-tocca": toccaProvino,
  "provini-staff": proviniDelloStaff,
  "provini-fai": async () => { if (await azione("fai_provini", { scelti: sceltaProvini.ids }, "I giovani arrivano in palestra…")) inCima(); },
  "provini-chiudi": async () => { if (await azione("chiudi_provini")) inCima(); },
  mostra_lotteria: () => { if (rivelazioneAperta) rivelazioneAperta(); },
  // stagione
  gioca,
  rotazione: (el) => apriRotazione(el.dataset.quale),
  "rot-quale": (el) => cambiaRotazione(el.dataset.quale),
  "rot-seconda": () => { rot.seconda = true; ridisegnaRotazione(); },
  "rot-apri": (el) => { rot.aperto = rot.aperto === el.dataset.id ? null : el.dataset.id; ridisegnaRotazione(); },
  "rot-minuti": passoMinuti,
  "rot-ruolo": ruoloRotazione,
  "rot-libera": (el) => { delete rot.minuti[el.dataset.id]; provaRotazione(); },
  "rot-uomini": uominiRotazione,
  "rot-salva": salvaRotazione,
  "rot-azzera": azzeraRotazione,
  "rot-togli": togliSeconda,
  schemi: (el) => apriSchemi(el.dataset.quale),
  "sch-quale": (el) => { sch.quale = el.dataset.quale; ridisegnaSchemi(); },
  "sch-usa": (el) => { const { quale } = sch, { nome } = el.dataset; return inFila(() => usaSchema(quale, nome)); },
  "sch-studia": (el) => { const { nome } = el.dataset; return inFila(() => salvaSchemi("studia_schema", { nome: nome || null }, nome ? `Il tecnico studia ${nome}` : "")); },
  "ger-togli": () => inFila(() => salvaSchemi("scegli_gerarchie", {})),
  "sit-scegli": (el) => { const { voce, valore } = el.dataset; return inFila(() => cambiaSituazione({ [voce]: valore })); },
  "sit-finale": (el) => { const { id } = el.dataset; return inFila(() => cambiaFinale(id)); },
  "sit-togli": () => inFila(() => salvaSchemi("scegli_situazioni", {})),
  contromosse: apriContromosse,
  "contro-scegli": (el) => salvaContromosse(el.dataset.voce, el.dataset.valore ?? null),
  "contro-togli": () => salvaContromosse(),
  priorita: (el) => azione("priorita", { priorita: el.dataset.priorita }, null),
  intensita: (el) => azione("scegli_intensita", { intensita: el.dataset.intensita }, null),
  discorso,
  prometti,
  conferenza,
  "rispondi-richiesta": rispondiRichiesta,
  "richiesta-ufficio": () => { chiudiFoglio(); scheda = "ufficio"; inCima(); disegna(); },
  riprendi,
  "avviso-tetto": () => apriFoglio(htmlTetto()),
  mandato: () => azione("mandato", valoreMandato()),
  "assegna-piano": assegnaPiano,
  "togli-piano": (el) => azione("togli_piano", { id: el.dataset.id }, null),
  "piani-auto": () => azione("piani_automatici", {}, null),
  "final-eight": () => azione("gioca_final_eight", {}, `Si gioca la ${COPPA()}…`),
  "continua-meta": () => azione("continua_meta"),
  "gioca-playoff": giocaPlayoff,
  "scegli-avversario": async (el) => (await conferma({ titolo: `Affrontare ${el.dataset.nome}?`, testo: "Dopo non si cambia.", si: "Sì, scelgo loro" }))
    && azione("scegli_avversario", { club: Number(el.dataset.club) }, null),
  // fine stagione ed esonero
  "continua-estate": () => azione("continua"),
  "nuovo-club": async (el) => (await conferma({ titolo: `Ripartire da ${el.dataset.nome}?`, si: "Riparti" }))
    && azione("nuovo_club", { club: Number(el.dataset.club) }),
  "fine-carriera": async () => (await conferma({ titolo: "Chiudere la carriera?", testo: "Non si potrà più giocare.", si: "Chiudi la carriera", pericolo: true }))
    && azione("nuovo_club", { club: null }),
  // estate
  rinnova: (el) => azione("rinnova", { id: el.dataset.id, tipo: el.dataset.tipo }, null),
  "conferma-rinnovi": () => azione("conferma_rinnovi"),
  "accetta-proposta": (el) => accettaScambio("accetta_proposta", { indice: Number(el.dataset.indice) }, "Accettare lo scambio?"),
  "rifiuta-proposta": (el) => unaVolta(el, () => azione("rifiuta_proposta", { club: Number(el.dataset.club) }, null)),
  "accetta-contro": (el) => accettaScambio("accetta_controproposta", { club: Number(el.dataset.club) }, "Accettare la controproposta?"),
  "rifiuta-contro": rifiutaContro,
  "summer-tocca": toccaConvocato,
  "summer-conferma": confermaConvocati,
  "summer-gioca": (el) => azione("gioca_summer", { fino: el.dataset.fino }, "Si gioca la Summer League…"),
  "summer-chiudi": () => azione("chiudi_summer", {}, "I club si riuniscono…"),
  "riunione-scegli": scegliVoto,
  "riunione-vota": votaRiunione,
  "riunione-decido": () => { sceltaVoti.decido = !sceltaVoti.decido; inCima(); disegna(); },
  "riunione-presenta": apriPresenta,
  "riunione-proponi": presentaProposta,
  "riunione-club": (el) => apriColloqui(el.dataset.tema),
  "colloquio-verso": (el) => { colloquio.verso = el.dataset.voto === "sì"; ridisegnaColloqui(); },
  "colloquio-parla": parlaClub,
  "riunione-chiudi": () => azione("chiudi_riunione", {}, "Si apre il mercato degli scambi…"),
  "espansione-tocca": toccaProtetto,
  "espansione-conferma": confermaProtetti,
  "espansione-chiudi": () => azione("chiudi_espansione", {}, "Si prepara il draft…"),
  "chiudi-scambi": () => azione("chiudi_scambi"),
  offri: (el) => offriSvincolato(el.dataset.id, $("#offerta").value.trim(), Number($("#offerta-anni").value), Number($("#offerta-variazione").value), $("#offerta-ultima").value),
  pareggia: (el) => fatto("pareggia", { id: el.dataset.id, si: !!el.dataset.si }, el.dataset.si ? `${el.dataset.nome} resta da te` : `${el.dataset.nome} va via`),
  "ritira-offerta": (el) => fatto("ritira_offerta", { id: el.dataset.id }, "Offerta ritirata"),
  "giornata-mercato": async () => { if (await azione("giornata_mercato", {}, "Gli svincolati decidono…")) inCima(); },
  "chiudi-mercato": async () => (await conferma({ titolo: "Simulare tutto il mercato?", testo: "Si giocano tutte le giornate che restano, con le offerte che hai fatto finora.", si: "Simula tutto" }))
    && azione("chiudi_mercato", {}, "Gli svincolati scelgono…"),
  "firma-minimo": (el) => fatto("firma_minimo", { id: el.dataset.id }, "Firmato al minimo per una stagione"),
  "firma-giovane": (el) => fatto("firma_giovane", { id: el.dataset.id }, "Occupa un posto per i giovani"),
  promuovi: (el) => fatto("promuovi", { id: el.dataset.id }, `${el.dataset.nome} è in rosa`),
  "completa-minimi": () => azione("completa_minimi"),
  taglia: async (el) => (await conferma({ titolo: `Tagliare ${el.dataset.nome}?`, testo: el.dataset.resta, si: "Taglia", pericolo: true }))
    && fatto("taglia", { id: el.dataset.id }, `${el.dataset.nome} tagliato`),
  "apri-rinnovo": apriRinnovo,
  "offri-rinnovo": offriRinnovo,
  "cifra-chiesta": cifraChiesta,
  "variazione-rinnovo": (el) => scegliVariazione(Number(el.dataset.variazione)),
  "ultima-rinnovo": (el) => cambiaRinnovo({ ultima: el.dataset.ultima }),
  "anni-rinnovo": (el) => cambiaRinnovo({ anni: Number(el.dataset.anni) }),
  "vai-contratti": () => { scheda = "mercato"; sezioneMercato = "contratti"; inCima(); disegna(); },
  "apri-bilancio": () => { scheda = "mercato"; sezioneMercato = "bilancio"; inCima(); disegna(); },
  "vai-svincolati": () => { scheda = "mercato"; sezioneMercato = "cerca"; filtroMercato.club = "0"; inCima(); disegna(); },
  "offri-subito": (el) => offriSvincolato(el.dataset.id, el.dataset.stipendio, Number(el.dataset.anni), Number(el.dataset.variazione || 0), el.dataset.ultima || ""),
  "vai-notizie": () => { scheda = "notizie"; vistaStoria = false; inCima(); disegna(); },
  // schede Rosa, Lega, Mercato e Notizie
  "mostra-tutto": (el) => { el.parentElement.querySelectorAll("tbody.altri").forEach((x) => (x.hidden = false)); el.remove(); },
  "rosa-mia": () => apriClub(null),
  guida: (el) => apriGuida(el.dataset.capitolo),
  "guida-ufficio": (el) => cambiaGuida(el),
  tasti: () => apriTasti(),
  grafica: () => cambiaGrafica(),
  "tasti-tutti": () => aspettaTasto(COMANDI.map(([k]) => k)),
  "tasti-partenza": () => { salvaTasti({}); ridisegnaTasti(); },
  "tasto-scegli": (el) => aspettaTasto([el.dataset.voce]),
  "tasto-salta": () => attesaTasto && prossimoTasto(),
  "tasto-annulla": () => { attesaTasto = null; ridisegnaTasti(); },
  "per-iniziare": () => sceltePerIniziare(),
  "livello-rosa": (el) => mostraLivello(el.dataset.livello),
  // DEC109: «Albo» porta sempre alla vetrina, anche da una sua pagina
  "sezione-lega": (el) => { sezioneLega = el.dataset.sezione; if (sezioneLega === "albo") sezioneAlbo = "record"; disegna(); },
  "gruppo-lega": (el) => { if (!GRUPPI_LEGA.find(([k]) => k === el.dataset.voce)[2].includes(sezioneLega)) sezioneLega = ultimaLega[el.dataset.voce]; disegna(); },
  // DEC46: calendario a mese
  "cal-vista": (el) => { calVista = el.dataset.vista; disegna(); },
  "cal-mese": (el) => { calMese = { stagione: stato.stagione, mese: el.dataset.mese }; ridisegnaMese(); },
  "cal-giorno": (el) => { calScelta = el.dataset.data === calScelta ? null : el.dataset.data; ridisegnaMese(); },
  "cal-annulla": () => { calScelta = null; ridisegnaMese(); },
  "cal-fino": () => { calScelta = calDati && calDati.simula ? calDati.simula.data : null; ridisegnaMese(); },
  // DEC48: tabellino ordinabile
  "ordina-tabellino": ordinaTabellino,
  "cal-simula": simulaCalendario,
  "vai-ritiri": () => { scheda = "lega"; sezioneLega = "albo"; sezioneAlbo = "ritiri"; stagioneRitiri = ""; inCima(); disegna(); },   // DEC152
  "vai-totale": () => { scheda = "lega"; sezioneLega = "classifica"; vistaClassifica = "totale"; inCima(); disegna(); },   // DEC147
  "vai-forza": () => { scheda = "lega"; sezioneLega = "classifica"; vistaClassifica = "forza"; inCima(); disegna(); },
  "vai-calendario": () => { scheda = "lega"; sezioneLega = "calendario"; calVista = "mese"; calMese = null; inCima(); disegna(); },
  "vai-all-star": () => { scheda = "lega"; sezioneLega = "all_star"; inCima(); disegna(); },
  "vista-stelle": (el) => { vistaStelle = el.dataset.voce; disegna(); },
  "vai-ufficio": () => { scheda = "ufficio"; inCima(); disegna(); },
  "sezione-mercato": (el) => { sezioneMercato = el.dataset.sezione; disegna(); },
  "sezione-notizie": (el) => { vistaStoria = el.dataset.sezione === "storia"; disegna(); },
  "leader-competizione": (el) => { sceltaLeader.competizione = el.dataset.voce; disegna(); },
  "vista-classifica": (el) => { vistaClassifica = el.dataset.voce; disegna(); },
  "vista-draft": (el) => { vistaDraft = el.dataset.voce; disegna(); },
  "leader-ordine": (el) => { sceltaLeader.ordine = el.dataset.voce; disegna(); },
  "grafici-vista": (el) => { sceltaGrafici.vista = el.dataset.voce; disegna(); },
  "grafici-voce": (el) => { sceltaGrafici.voce = el.dataset.voce; disegna(); },
  "squadre-competizione": (el) => { sceltaSquadre.competizione = el.dataset.voce; disegna(); },
  "giocatori-competizione": (el) => { sceltaGiocatori.competizione = el.dataset.voce; disegna(); },
  "giocatori-vista": (el) => { sceltaGiocatori.vista = el.dataset.voce; disegna(); },
  "giocatori-voce": (el) => {
    const x = sceltaGiocatori, voce = el.dataset.voce;
    Object.assign(x, { voce, su: x.voce === voce && !x.su });
    ridisegnaGiocatori();
  },
  "giocatori-altri": () => { sceltaGiocatori.quanti += 2 * GIOCATORI_LEGA; ridisegnaGiocatori(); },
  "giocatori-di": (el) => vaiStatistiche(Number(el.dataset.club)),
  "giornata-risultati": (el) => { giornataRisultati = Number(el.dataset.giornata); disegna(); },
  "risultati-di": (el) => vaiRisultati(Number(el.dataset.club)),
  "squadre-voce": (el) => { sceltaSquadre.voce = el.dataset.voce; disegna(); },
  "sezione-albo": (el) => { sezioneAlbo = el.dataset.sezione; disegna(); },
  "andamento-voce": (el) => {
    voceAndamento = el.dataset.voce;
    const carta = el.closest(".carta");
    if (carta) carta.outerHTML = cartaAndamentoGiocatori(graficati);
  },
  confronta: apriConfronto,
  "confronta-con": confrontaCon,
  "albo-tipo": (el) => { sceltaAlbo.tipo = el.dataset.voce; disegna(); },
  // il primo tipo del gruppo che ha già qualcosa: nella prima stagione le medie sono vuote
  "albo-gruppo": (el) => {
    const tipi = GRUPPI_ALBO.find(([k]) => k === el.dataset.voce)[2].map(([k]) => k);
    if (!tipi.includes(sceltaAlbo.tipo)) sceltaAlbo.tipo = tipi.find((t) => alboVisto && alboVisto.voci[t].some((k) => righeAlbo(alboVisto, t, k).length)) || tipi[0];
    disegna();
  },
  "apri-record": (el) => apriRecord(el.dataset.voce),
  "ritira-maglia": async (el) => (await conferma({ titolo: `Ritirare la maglia di ${el.dataset.nome}?`, testo: "Resta ritirata per sempre.", si: "Ritira la maglia" }))
    && fatto("ritira_maglia", { id: el.dataset.id }, "Maglia ritirata"),
  piano: apriPiano,
  scambio: (el) => apriScambio(el.dataset.club ? Number(el.dataset.club) : undefined),
  tratta: (el) => apriScambio(Number(el.dataset.club), [el.dataset.id]),
  "scambio-tocca": toccaScambio,
  "scambio-azzera": () => { scambio = { ...scambio, dai: [], ricevi: [], crDai: "", crRicevi: "" }; caricaScambio(); },
  "scambio-ripristina": () => { riempiScambio(partenzaScambio); caricaScambio(); },
  "scambio-togli": togliDaScambio,
  "scambio-crediti": passoCrediti,
  controproponi,
  "scambio-lato": (el) => { latoScambio = el.dataset.lato; ridisegnaScambio(); },
  "scambio-ruolo": (el) => { ruoloScambio = el.dataset.ruolo; ridisegnaScambio(); },
  "vai-forma": (el) => $(`#forma-${el.dataset.forma}`).scrollIntoView({ block: "start", behavior: "smooth" }),
  "scambio-proteggi": proteggiScelta,
  "scambio-coppia": coppiaScelte,
  "scambio-diritto": dirittoScelte,
  "rivedi-scambio": rivediScambio,
  "proponi-scambio": proponiScambio,
  "che-cosa-volete": (el) => (el.dataset.id ? chiediPrezzo(Number(el.dataset.club), [el.dataset.id]) : apriPrezzo(el.dataset.club ? Number(el.dataset.club) : null)),
  "prezzo-tocca": toccaPrezzo,
  "prezzo-togli": toccaPrezzo,
  "prezzo-ruolo": (el) => { prezzo.ruolo = el.dataset.ruolo; ridisegnaPrezzo(); },
  "prezzo-azzera": () => { prezzo.scelti = []; ridisegnaPrezzo(); },
  "prezzo-cerca": () => chiediPrezzo(prezzo.club, prezzo.scelti),
  "prezzo-scambio": () => chiediPrezzo(scambio.club, elementiScambio().ricevi, true),
  "prezzo-cambia": () => cambiaPrezzo(),
  "prezzo-altro": () => cambiaPrezzo(true),
  "accetta-prezzo": accettaPrezzo,
  "modifica-prezzo": modificaPrezzo,
  "apri-tavolo": apriTavolo,
  "tavolo-quarta": () => { if (tavolo.club.length < 3) { tavolo.club.push(null); return caricaTavolo(); } return togliClubTavolo(tavolo.club.pop()); },
  "tavolo-scheda": sulTavolo((el) => { tavolo.scheda = Number(el.dataset.club); tavolo.aperto = null; ridisegnaTavolo(); }),
  "tavolo-ruolo": sulTavolo((el) => { tavolo.ruolo = el.dataset.ruolo; tavolo.aperto = null; ridisegnaTavolo(); }),
  "tavolo-tocca": sulTavolo(toccaTavolo),
  "tavolo-meta": sulTavolo(metaTavolo),
  "tavolo-togli": togliDaTavolo,
  "tavolo-azzera": () => { mettiMosse([]); tavolo.risposta = null; return caricaTavolo(); },
  "tavolo-prepara": () => { mettiMosse(tavolo.risposta.rilancio.mosse); tavolo.risposta = null; return caricaTavolo(); },
  "tavolo-rilancio": rilanciaTavolo,
  "rivedi-tavolo": rivediTavolo,
  "proponi-tavolo": () => proponiTavolo(),
  "cerca-offerte": (el) => apriRicerca(el.dataset.id ? [el.dataset.id] : []),
  "ricerca-tocca": toccaRicerca,
  "ricerca-togli": (el) => { ricerca = ricerca.filter((x) => x !== el.dataset.id); ridisegnaRicerca(); },
  "ricerca-ruolo": (el) => { ruoloRicerca = el.dataset.ruolo; ridisegnaRicerca(); },
  "ricerca-azzera": () => { ricerca = []; ridisegnaRicerca(); },
  "ricerca-cerca": cercaOfferte,
  "accetta-offerta": accettaOfferta,
  "modifica-offerta": modificaOfferta,
  "inizia-stagione": () => azione("inizia_stagione", {}, "Comincia la stagione nuova…"),
};

// ------------------------------------------------------------ tocchi: un solo ascoltatore delegato
document.addEventListener("click", (ev) => {
  chiediConservazione();
  if (doppioTocco(ev)) return;
  const el = ev.target.closest("[data-azione], [data-giocatore], [data-tecnico], [data-partita], [data-serie], [data-rosa]");
  if (!el || el.disabled) return;
  const d = el.dataset;
  if (d.azione) {
    const f = AZIONI_PAGINA[d.azione];
    if (f) f(el);
  } else if (d.giocatore) apriGiocatore(d.giocatore);
  else if (d.tecnico) apriTecnico(d.tecnico);
  else if (d.partita) apriPartita(d.partita);
  else if (d.serie) apriSerie(d.serie);
  else if (d.rosa) apriClub(Number(d.rosa));
});

// ------------------------------------------------------------ service worker (SPECIFICA, sezione 8)
// Alla prima installazione il service worker prende la pagina senza dire niente; dopo, ogni cambio vuol dire che è
// arrivata una versione pubblicata nuova: la si carica quando l'utente lo chiede, così non si perde la schermata.
if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("sw.js").catch(() => {});
  let primo = !navigator.serviceWorker.controller;
  navigator.serviceWorker.addEventListener("controllerchange", () => {
    if (primo) { primo = false; return; }
    $("#aggiorna").hidden = false;
  });
  $("#ricarica").addEventListener("click", async () => { if (await lasciaNonSalvata()) location.reload(); });
}

// ------------------------------------------------------------ avvio
(async () => {
  $("#avvio-logo").innerHTML = inRilievo() ? "<canvas></canvas>" : LOGO;
  if (inRilievo()) {
    const palla = $("#avvio-logo canvas");
    stampa(palla, fattezze(fitto(palla, 120)));   // subito, poi nitido
    ritrai(palla);
  }
  const lento = setTimeout(() => notaAvvio("La prima volta può volerci un minuto: si scarica Python."), 12000);
  const m = await pronto;
  clearTimeout(lento);
  opzioni = m.opzioni;
  carriere = m.carriere || [];
  massimoCarriere = m.massimo || massimoCarriere;
  disegna();
  chiudiAvvio();
})();

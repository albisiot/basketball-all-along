// Motore del gioco nel browser (SPECIFICA, sezione 6, «Architettura»): Pyodide esegue i moduli Python del motore,
// copiati in py/ da strumenti/crea_pwa.py. Nessuna regola di gioco sta qui.
// Messaggi dalla pagina: {id, cmd, args}; risposte {id, ok: true, dati} oppure {id, ok: false, errore}.
// Messaggi spontanei: avvio (testo di caricamento), errore_avvio, pronto (salvataggio e opzioni), avanzamento.
// Il worker fa da sé carica, info, cancella, esporta e importa; il resto va a gioco.api. Le azioni (salva vero)
// si salvano subito in IndexedDB: database basketball-all-along, store salvataggi, una sola chiave «carriera».

// Le due righe seguenti le scrive strumenti/crea_pwa.py (DEC16): non vanno cambiate a mano.
const PYODIDE = "314.0.8";
const MODULI = ["avvio.py", "allenamento.py", "calendario.py", "cassa.py", "club.py", "conoscenza.py", "contratti.py", "costanti.py", "direttore.py", "draft.py", "formazione.py", "giocatori.py", "gioco.py", "intesa.py", "inventati.py", "lega.py", "mercato.py", "nomi.py", "partita.py", "salute.py", "scambi.py", "staff.py", "stagione.py", "statistiche.py", "tattica.py", "tecnici.py", "viste.py"];

const BASE = `https://cdn.jsdelivr.net/pyodide/v${PYODIDE}/full/`;
const CARTELLA = "/gioco";
const FILE_PACCHETTO = `${CARTELLA}/pacchetto.bin`;
const FILE_SALVATAGGIO = "/salvataggio.bin";
const DATABASE = "basketball-all-along";
const STORE = "salvataggi";
const CHIAVE = "carriera";

let pyodide = null;
let gioco = null;
let avvio = null;

const post = (m) => self.postMessage(m);

// ------------------------------------------------------------ IndexedDB
function apriDatabase() {
  return new Promise((ok, ko) => {
    const r = indexedDB.open(DATABASE, 1);
    r.onupgradeneeded = () => r.result.createObjectStore(STORE);
    r.onsuccess = () => ok(r.result);
    r.onerror = () => ko(r.error);
  });
}
async function leggi() {
  const d = await apriDatabase();
  return new Promise((ok, ko) => {
    const r = d.transaction(STORE).objectStore(STORE).get(CHIAVE);
    r.onsuccess = () => ok(r.result || null);
    r.onerror = () => ko(r.error);
  });
}
async function scrivi(valore) {   // null cancella
  const d = await apriDatabase();
  return new Promise((ok, ko) => {
    const t = d.transaction(STORE, "readwrite");
    if (valore === null) t.objectStore(STORE).delete(CHIAVE);
    else t.objectStore(STORE).put(valore, CHIAVE);
    t.oncomplete = () => ok();
    t.onerror = () => ko(t.error);
  });
}

// ------------------------------------------------------------ avvio
async function scarica(percorso, tipo) {
  const r = await fetch(percorso);
  if (!r.ok) throw new Error(`Manca ${percorso}`);
  return tipo === "testo" ? r.text() : new Uint8Array(await r.arrayBuffer());
}

async function avvia() {
  post({ tipo: "avvio", testo: "Carico Python (la prima volta può volerci un minuto)…" });
  const { loadPyodide } = await import(BASE + "pyodide.mjs");   // import dinamico: l'indirizzo usa la costante
  pyodide = await loadPyodide({ indexURL: BASE });
  post({ tipo: "avvio", testo: "Carico giocatori e tecnici…" });
  const [testi, pacchetto] = await Promise.all([
    Promise.all(MODULI.map((m) => scarica("py/" + m, "testo"))),
    scarica("dati/pacchetto.bin", "byte"),
  ]);
  pyodide.FS.mkdirTree(CARTELLA);
  MODULI.forEach((m, i) => pyodide.FS.writeFile(`${CARTELLA}/${m}`, testi[i]));
  pyodide.FS.writeFile(FILE_PACCHETTO, pacchetto);
  pyodide.runPython(`import sys\nif "${CARTELLA}" not in sys.path:\n    sys.path.insert(0, "${CARTELLA}")`);
  avvio = pyodide.pyimport("avvio");
  avvio.prepara(CARTELLA);
  const opzioni = JSON.parse(avvio.carica(FILE_PACCHETTO));
  if (!opzioni.ok) throw new Error(opzioni.errore);
  gioco = pyodide.pyimport("gioco");
  const s = await leggi();
  post({ tipo: "pronto", salvataggio: s ? s.info : null, opzioni: opzioni.dati });
}

// ------------------------------------------------------------ salvataggio
async function salva(stato) {
  const r = JSON.parse(avvio.salva(FILE_SALVATAGGIO));
  if (!r.ok) throw new Error(r.errore);
  const dati = pyodide.FS.readFile(FILE_SALVATAGGIO);
  pyodide.FS.unlink(FILE_SALVATAGGIO);
  const quando = Date.now();
  await scrivi({
    dati, quando,
    info: { club: stato.club.nome, sigla: stato.club.sigla, colori: stato.club.colori, stagione: stato.stagione,
      fase: stato.nome_fase, quando },
  });
}

function apri(dati) {
  pyodide.FS.writeFile(FILE_SALVATAGGIO, dati);
  return JSON.parse(avvio.apri(FILE_SALVATAGGIO));
}

// ------------------------------------------------------------ comandi
async function esegui(id, cmd, args) {
  if (cmd === "carica") {
    const s = await leggi();
    if (!s) throw new Error("Nessun salvataggio");
    return apri(s.dati);
  }
  if (cmd === "info") {
    const s = await leggi();
    return s ? s.info : null;
  }
  if (cmd === "cancella") {
    await scrivi(null);
    return null;
  }
  if (cmd === "esporta") {
    const s = await leggi();
    if (!s) throw new Error("Nessun salvataggio");
    return s.dati;
  }
  if (cmd === "importa") {
    const r = apri(new Uint8Array(args.dati));
    if (r.ok) await salva(r.dati);
    return r;
  }
  const avanzamento = (n, tot, testo) => post({ tipo: "avanzamento", id, n, tot, testo });
  const r = JSON.parse(gioco.api(cmd, JSON.stringify(args || {}), avanzamento));
  if (r.ok && r.salva) await salva(r.dati);
  return r;
}

const pronto = avvia().catch((e) => post({ tipo: "errore_avvio", errore: String((e && e.message) || e) }));

self.onmessage = async (ev) => {
  const { id, cmd, args } = ev.data;
  await pronto;
  try {
    if (!gioco) throw new Error("Il gioco non è partito");
    const r = await esegui(id, cmd, args);
    if (r && typeof r === "object" && !(r instanceof Uint8Array) && "ok" in r) post({ id, ...r });
    else post({ id, ok: true, dati: r });
  } catch (e) {
    post({ id, ok: false, errore: String((e && e.message) || e) });
  }
};

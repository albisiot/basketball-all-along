// Motore del gioco nel browser (SPECIFICA, sezione 6, «Architettura»): Pyodide esegue i moduli Python del motore,
// copiati in py/ da strumenti/crea_pwa.py. Nessuna regola di gioco sta qui.
// Messaggi dalla pagina: {id, cmd, args}; risposte {id, ok: true, dati} oppure {id, ok: false, errore}.
// Messaggi spontanei: avvio (testo di caricamento), errore_avvio, pronto (carriere salvate e opzioni), avanzamento.
// Il worker fa da sé carica, info, cancella, esporta e importa; il resto va a gioco.api. Le azioni (salva vero)
// si salvano subito in IndexedDB (DEC42): database basketball-all-along, store salvataggi (chiave della carriera →
// {dati, quando, info}) e indice (chiave → info, per l'elenco senza leggere i dati). La chiave arriva dalla pagina
// in args.carriera con carica, nuova, importa, esporta e cancella; la carriera dell'app di prima ha la chiave «carriera».

// Le due righe seguenti le scrive strumenti/crea_pwa.py (DEC16): non vanno cambiate a mano.
const PYODIDE = "314.0.8";
const MODULI = ["avvio.py", "albo.py", "all_star.py", "allenamento.py", "bilancio.py", "calendario.py", "cassa.py", "club.py", "conoscenza.py", "contratti.py", "contromosse.py", "costanti.py", "direttore.py", "draft.py", "espansione.py", "formazione.py", "giocatori.py", "gioco.py", "intesa.py", "inventati.py", "lega.py", "maglie.py", "mercato.py", "nomi.py", "nomi_club.py", "partita.py", "presidente.py", "provini.py", "regolamento.py", "riunioni.py", "rivali.py", "salute.py", "scambi.py", "schemi.py", "spogliatoio.py", "staff.py", "stagione.py", "statistiche.py", "summer.py", "tattica.py", "tecnici.py", "umore.py", "viste.py"];

const BASE = `https://cdn.jsdelivr.net/pyodide/v${PYODIDE}/full/`;
const CARTELLA = "/gioco";
const FILE_PACCHETTO = `${CARTELLA}/pacchetto.bin`;
const FILE_SALVATAGGIO = "/salvataggio.bin";
const DATABASE = "basketball-all-along";
const VERSIONE_DB = 2;
const STORE = "salvataggi";
const INDICE = "indice";
const MASSIMO_CARRIERE = 10;   // DEC42

let pyodide = null;
let gioco = null;
let avvio = null;
let attiva = null;   // chiave della carriera aperta

const post = (m) => self.postMessage(m);

// ------------------------------------------------------------ IndexedDB
let database = null;
function apriDatabase() {
  if (database) return Promise.resolve(database);
  return new Promise((ok, ko) => {
    const r = indexedDB.open(DATABASE, VERSIONE_DB);
    r.onupgradeneeded = (ev) => {
      const d = r.result;
      if (!d.objectStoreNames.contains(STORE)) d.createObjectStore(STORE);
      if (!d.objectStoreNames.contains(INDICE)) {
        const indice = d.createObjectStore(INDICE);
        if (ev.oldVersion >= 1) {   // la carriera dell'app di prima entra nell'indice con la sua chiave
          const vecchie = r.transaction.objectStore(STORE).openCursor();
          vecchie.onsuccess = () => {
            const c = vecchie.result;
            if (!c) return;
            if (c.value && c.value.info) indice.put({ ...c.value.info, quando: c.value.quando }, c.key);
            c.continue();
          };
        }
      }
    };
    r.onsuccess = () => {
      database = r.result;
      database.onversionchange = () => { database.close(); database = null; };
      ok(database);
    };
    r.onerror = () => ko(r.error);
  });
}
async function leggi(chiave) {
  const d = await apriDatabase();
  return new Promise((ok, ko) => {
    const r = d.transaction(STORE).objectStore(STORE).get(chiave);
    r.onsuccess = () => ok(r.result || null);
    r.onerror = () => ko(r.error);
  });
}
async function scrivi(chiave, valore) {   // null cancella
  const d = await apriDatabase();
  return new Promise((ok, ko) => {
    const t = d.transaction([STORE, INDICE], "readwrite");
    if (valore === null) {
      t.objectStore(STORE).delete(chiave);
      t.objectStore(INDICE).delete(chiave);
    } else {
      t.objectStore(STORE).put(valore, chiave);
      t.objectStore(INDICE).put(valore.info, chiave);
    }
    t.oncomplete = () => ok();
    t.onerror = () => ko(t.error);
  });
}
// Le carriere salvate, dalla più recente: [{carriera, club, sigla, colori, stagione, fase, quando}]
async function elenco() {
  const d = await apriDatabase();
  return new Promise((ok, ko) => {
    const voci = [];
    const r = d.transaction(INDICE).objectStore(INDICE).openCursor();
    r.onsuccess = () => {
      const c = r.result;
      if (!c) return ok(voci.sort((a, b) => b.quando - a.quando));
      voci.push({ ...c.value, carriera: c.key });
      c.continue();
    };
    r.onerror = () => ko(r.error);
  });
}
function chiave(args) {
  const k = args && args.carriera;
  if (typeof k !== "string" || !k || k.length > 40) throw new Error("Carriera non valida");
  return k;
}
async function postoLibero(k) {
  const voci = await elenco();
  if (!voci.some((v) => v.carriera === k) && voci.length >= MASSIMO_CARRIERE)
    throw new Error(`Hai già ${MASSIMO_CARRIERE} carriere salvate: eliminane una per farne un'altra.`);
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
  post({ tipo: "pronto", carriere: await elenco(), massimo: MASSIMO_CARRIERE, opzioni: opzioni.dati });
}

// ------------------------------------------------------------ salvataggio
async function salva(stato) {
  const r = JSON.parse(avvio.salva(FILE_SALVATAGGIO));
  if (!r.ok) throw new Error(r.errore);
  const dati = pyodide.FS.readFile(FILE_SALVATAGGIO);
  pyodide.FS.unlink(FILE_SALVATAGGIO);
  const quando = Date.now();
  if (!attiva) throw new Error("Nessuna carriera aperta");
  await scrivi(attiva, {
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
    const k = chiave(args);
    const s = await leggi(k);
    if (!s) throw new Error("Nessun salvataggio");
    const r = apri(s.dati);
    if (r.ok) attiva = k;
    return r;
  }
  if (cmd === "info") return elenco();
  if (cmd === "cancella") {
    const k = chiave(args);
    await scrivi(k, null);
    if (attiva === k) attiva = null;
    return elenco();
  }
  if (cmd === "esporta") {
    const s = await leggi(chiave(args));
    if (!s) throw new Error("Nessun salvataggio");
    return s.dati;
  }
  if (cmd === "importa") {   // DEC42: una carriera in più, non sopra quella aperta
    const k = chiave(args);
    await postoLibero(k);
    const r = apri(new Uint8Array(args.dati));
    if (r.ok) {
      attiva = k;
      await salva(r.dati);
    }
    return r;
  }
  if (cmd === "nuova") {
    const k = chiave(args);
    await postoLibero(k);
    args = { ...args };
    delete args.carriera;
    attiva = k;
  }
  // DEC46: in regular season l'avanzamento porta anche la gara dell'utente della giornata appena giocata (JSON)
  const avanzamento = (n, tot, testo, dati) => post({ tipo: "avanzamento", id, n, tot, testo, dati: dati ? JSON.parse(dati) : null });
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

// Motore del gioco nel browser (SPECIFICA, sezione 6, «Architettura»): Pyodide esegue i moduli Python del motore,
// copiati in py/ da strumenti/crea_pwa.py. Nessuna regola di gioco sta qui.
// Messaggi dalla pagina: {id, cmd, args}, eseguiti uno alla volta; risposte {id, ok: true, dati} oppure
// {id, ok: false, errore}, con nonSalvata (perché l'ultimo salvataggio non è riuscito, o null) e superata (DEC117).
// Messaggi spontanei: avvio (testo di caricamento), errore_avvio, pronto (carriere salvate e opzioni), avanzamento.
// Il worker fa da sé carica, info, cancella, esporta, importa, salva e allinea; il resto va a gioco.api. Le azioni (salva vero)
// si salvano subito in IndexedDB (DEC42): database basketball-all-along, store salvataggi (chiave della carriera →
// {dati, quando, info, fondo}) e indice (chiave → info, per l'elenco senza leggere i dati). La chiave arriva dalla pagina
// in args.carriera con carica, nuova, importa, esporta e cancella; la carriera dell'app di prima ha la chiave «carriera».
// DEC118: dati è la parte viva della carriera, scritta a ogni azione; quello che non cambia (il fondo) sta una volta sola
// nello stesso store, alla chiave «<chiave>|fondo», e il salvataggio ne ha la sigla. Un salvataggio senza sigla è di prima
// di DEC118: dati è tutta la carriera.

// Le due righe seguenti le scrive strumenti/crea_pwa.py (DEC16): non vanno cambiate a mano.
const PYODIDE = "314.0.8";
const MODULI = ["avvio.py", "albo.py", "all_star.py", "allenamento.py", "bilancio.py", "calendario.py", "cassa.py", "club.py", "conoscenza.py", "consigli.py", "contratti.py", "contromosse.py", "costanti.py", "direttore.py", "draft.py", "espansione.py", "figli.py", "formazione.py", "giocatori.py", "gioco.py", "graduatorie.py", "intesa.py", "inventati.py", "lega.py", "maglie.py", "mercato.py", "nba.py", "nomi.py", "nomi_club.py", "partita.py", "presidente.py", "provini.py", "regolamento.py", "riunioni.py", "rivali.py", "salute.py", "salvataggio.py", "scambi.py", "schemi.py", "spogliatoio.py", "staff.py", "stagione.py", "statistiche.py", "summer.py", "tattica.py", "tecnici.py", "umore.py", "viaggi.py", "viste.py", "weekend.py"];

const BASE = `https://cdn.jsdelivr.net/pyodide/v${PYODIDE}/full/`;
const CARTELLA = "/gioco";
const FILE_PACCHETTO = `${CARTELLA}/pacchetto.bin`;
const FILE_SALVATAGGIO = "/salvataggio.bin";
const FILE_FONDO = "/fondo.bin";
const FILE_COPIA = "/copia.bin";
const DATABASE = "basketball-all-along";
const VERSIONE_DB = 2;
const STORE = "salvataggi";
const INDICE = "indice";
const MASSIMO_CARRIERE = 10;   // DEC42

let pyodide = null;
let gioco = null;
let avvio = null;
let attiva = null;   // chiave della carriera aperta
// DEC117: l'ora («quando») del salvataggio letto o scritto per ultimo da qui. Se sul dispositivo ce n'è un altro, la carriera
// è andata avanti in un'altra scheda e non va sovrascritta.
let ultimoSalvataggio = null;
let nonSalvata = null;   // DEC117: perché le ultime scelte stanno solo in memoria; null se sono salvate
class Superata extends Error {}
class MancaFondo extends Error {}   // DEC118: sul dispositivo non c'è il fondo di questo salvataggio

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
      database.onversionchange = chiudiDatabase;
      database.onclose = () => { database = null; };
      ok(database);
    };
    r.onerror = () => ko(r.error);
  });
}
function chiudiDatabase() {
  if (database) database.close();
  database = null;
}
// Una transazione, conclusa quando i dati sono davvero scritti: lavoro(t, risultato, ferma) fa le richieste. Lo spazio
// finito arriva solo con onabort. Se la connessione si è persa (su iPhone capita dopo una pausa) la riapre e riprova una volta.
async function transazione(store, modo, lavoro) {
  for (let prova = 0; ; prova++) {
    try {
      const d = await apriDatabase();
      return await new Promise((ok, ko) => {
        const t = d.transaction(store, modo);
        let esito = null, motivo = null;
        t.oncomplete = () => ok(esito);
        t.onabort = () => ko(motivo || t.error || new Error("Scrittura interrotta"));
        lavoro(t, (x) => { esito = x; }, (e) => { motivo = e; t.abort(); }, prova);
      });
    } catch (e) {
      if (prova || e instanceof Superata || e instanceof MancaFondo || (e && e.name === "QuotaExceededError")) throw e;
      chiudiDatabase();
    }
  }
}
const chiaveFondo = (chiave) => `${chiave}|fondo`;
// Il salvataggio di una carriera, con byteFondo se è in due parti (DEC118); null se non c'è
const leggi = (chiave) => transazione(STORE, "readonly", (t, risultato, ferma) => {
  t.objectStore(STORE).get(chiave).onsuccess = (ev) => {
    const s = ev.target.result || null;
    if (!s || !s.fondo) return risultato(s);
    t.objectStore(STORE).get(chiaveFondo(chiave)).onsuccess = (ev2) => {
      const f = ev2.target.result;
      if (!f || f.sigla !== s.fondo) return ferma(new MancaFondo("Salvataggio non leggibile"));
      risultato({ ...s, byteFondo: f.dati });
    };
  };
});
const cancella = (chiave) => transazione([STORE, INDICE], "readwrite", (t) => {
  t.objectStore(STORE).delete(chiave);
  t.objectStore(STORE).delete(chiaveFondo(chiave));
  t.objectStore(INDICE).delete(chiave);
});
// Scrive solo sopra il salvataggio dell'ora «sopra»: controllo e scrittura stanno nella stessa transazione, così due
// schede non si sovrascrivono. Se il salvataggio non c'è (carriera nuova, o eliminata altrove) lo scrive. Al secondo
// tentativo può trovare il proprio: il primo aveva scritto, ma la connessione è caduta prima di dirlo.
// DEC118: se sul dispositivo non c'è il fondo con quella sigla non scrive niente (MancaFondo) finché non lo riceve in
// byteFondo: parte viva e fondo vanno nella stessa transazione, così un salvataggio non resta mai senza.
const scrivi = (chiave, valore, sopra, byteFondo) => transazione([STORE, INDICE], "readwrite", (t, risultato, ferma, prova) => {
  t.objectStore(INDICE).get(chiave).onsuccess = (ev) => {
    const c = ev.target.result;
    if (c && c.quando !== sopra && !(prova && c.quando === valore.quando)) return ferma(new Superata("Superata"));
    if (byteFondo) t.objectStore(STORE).put({ dati: byteFondo, sigla: valore.fondo }, chiaveFondo(chiave));
    else if (!c || c.fondo !== valore.fondo) return ferma(new MancaFondo("Manca il fondo"));
    t.objectStore(STORE).put(valore, chiave);
    t.objectStore(INDICE).put(valore.info, chiave);
  };
});
// Le carriere salvate, dalla più recente: [{carriera, club, sigla, colori, stagione, fase, quando}]
const elenco = () => transazione(INDICE, "readonly", (t, risultato) => {
  const voci = [];
  risultato(voci);
  t.objectStore(INDICE).openCursor().onsuccess = (ev) => {
    const c = ev.target.result;
    if (!c) return voci.sort((a, b) => b.quando - a.quando);
    voci.push({ ...c.value, carriera: c.key });
    c.continue();
  };
});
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
// I byte che il motore ha scritto in un file, che poi si cancella
function prendi(file) {
  const dati = pyodide.FS.readFile(file);
  pyodide.FS.unlink(file);
  return dati;
}
// La parte viva della carriera aperta, com'è adesso in memoria, e la sigla del suo fondo
function inMemoria() {
  const r = JSON.parse(avvio.salva(FILE_SALVATAGGIO));
  if (!r.ok) throw new Error(r.errore);
  return { dati: prendi(FILE_SALVATAGGIO), fondo: r.fondo };
}
// Il file da esportare: della carriera aperta com'è adesso, o di un salvataggio
function copiaAperta() {
  avvio.file(FILE_COPIA);
  return prendi(FILE_COPIA);
}
function copia(s) {
  if (!s.fondo) return s.dati;   // di prima di DEC118: è già il file intero
  pyodide.FS.writeFile(FILE_SALVATAGGIO, s.dati);
  pyodide.FS.writeFile(FILE_FONDO, s.byteFondo);
  avvio.componi(FILE_SALVATAGGIO, FILE_FONDO, FILE_COPIA);
  return prendi(FILE_COPIA);
}

// DEC117: se non riesce, la partita va avanti in memoria e la pagina lo dice (nonSalvata) finché un salvataggio riesce.
// Se la carriera è andata avanti in un'altra scheda lancia Superata, e non scrive niente.
async function salva(stato) {
  if (!attiva) throw new Error("Nessuna carriera aperta");
  const quando = Math.max(Date.now(), (ultimoSalvataggio || 0) + 1);
  try {
    const { dati, fondo } = inMemoria();
    const valore = { dati, quando, fondo,
      info: { club: stato.club.nome, sigla: stato.club.sigla, colori: stato.club.colori, stagione: stato.stagione,
        fase: stato.nome_fase, quando, fondo } };
    try {
      await scrivi(attiva, valore, ultimoSalvataggio);
    } catch (e) {
      if (!(e instanceof MancaFondo)) throw e;
      avvio.fondo(FILE_FONDO);
      await scrivi(attiva, valore, ultimoSalvataggio, prendi(FILE_FONDO));
    }
    ultimoSalvataggio = quando;
    nonSalvata = null;
  } catch (e) {
    if (e instanceof Superata) throw e;
    nonSalvata = e && e.name === "QuotaExceededError" ? "sul dispositivo non c'è più spazio"
      : "il browser non riesce a scrivere i dati";
  }
}
const statoAperta = () => JSON.parse(gioco.api("stato")).dati;

function aperta(k, quando) {   // la carriera in memoria è questa, salvata a quell'ora (null: mai)
  attiva = k;
  ultimoSalvataggio = quando;
  nonSalvata = null;
}

function apri(dati, byteFondo) {
  pyodide.FS.writeFile(FILE_SALVATAGGIO, dati);
  if (!byteFondo) return JSON.parse(avvio.apri(FILE_SALVATAGGIO));
  pyodide.FS.writeFile(FILE_FONDO, byteFondo);
  return JSON.parse(avvio.apri(FILE_SALVATAGGIO, FILE_FONDO));
}

// ------------------------------------------------------------ comandi
async function carica(k) {
  const s = await leggi(k);
  if (!s) throw new Error("Nessun salvataggio");
  const r = apri(s.dati, s.byteFondo);
  if (r.ok) aperta(k, s.quando);
  return r;
}

async function esegui(id, cmd, args) {
  if (cmd === "carica") {   // se è quella aperta e non è salvata, quello che conta sta in memoria
    const k = chiave(args);
    return k === attiva && nonSalvata ? { ok: true, dati: statoAperta() } : carica(k);
  }
  if (cmd === "info") return elenco();
  if (cmd === "cancella") {
    const k = chiave(args);
    await cancella(k);
    if (attiva === k) aperta(null, null);
    else if (attiva && nonSalvata) await salva(statoAperta());   // forse adesso c'è spazio
    return elenco();
  }
  if (cmd === "esporta") {
    const k = chiave(args);
    if (k === attiva && nonSalvata) return copiaAperta();
    const s = await leggi(k);
    if (!s) throw new Error("Nessun salvataggio");
    return copia(s);
  }
  if (cmd === "salva") {   // «Riprova» dopo un salvataggio non riuscito
    if (attiva && nonSalvata) await salva(statoAperta());
    return elenco();
  }
  if (cmd === "allinea") {   // la pagina torna in vista: la carriera è ancora quella salvata?
    if (attiva && !nonSalvata) {
      const s = (await elenco()).find((v) => v.carriera === attiva);
      if (s && s.quando !== ultimoSalvataggio) throw new Superata("Superata");
    }
    return null;
  }
  if (cmd === "importa") {   // DEC42: una carriera in più, non sopra quella aperta
    const k = chiave(args);
    await postoLibero(k);
    const r = apri(new Uint8Array(args.dati));
    if (r.ok) {
      aperta(k, null);
      await salva(r.dati);
    }
    return r;
  }
  let nuova = null;
  if (cmd === "nuova") {
    nuova = chiave(args);
    await postoLibero(nuova);
    args = { ...args };
    delete args.carriera;
  }
  // DEC46: in regular season l'avanzamento porta anche la gara dell'utente della giornata appena giocata (JSON)
  const avanzamento = (n, tot, testo, dati) => post({ tipo: "avanzamento", id, n, tot, testo, dati: dati ? JSON.parse(dati) : null });
  const r = JSON.parse(gioco.api(cmd, JSON.stringify(args || {}), avanzamento));
  if (r.ok && nuova) aperta(nuova, null);
  if (r.ok && r.salva) await salva(r.dati);
  return r;
}

const pronto = avvia().catch((e) => post({ tipo: "errore_avvio", errore: String((e && e.message) || e) }));

async function rispondi({ id, cmd, args }) {
  try {
    if (!gioco) throw new Error("Il gioco non è partito");
    const r = await esegui(id, cmd, args);
    if (r && typeof r === "object" && !(r instanceof Uint8Array) && "ok" in r) post({ id, ...r, nonSalvata });
    else post({ id, ok: true, dati: r, nonSalvata });
  } catch (e) {
    let errore = String((e && e.message) || e);
    const superata = e instanceof Superata;
    if (superata) {   // DEC117: si riparte da dov'è arrivata nell'altra scheda
      errore = "Carriera andata avanti in un'altra scheda: ora la vedi aggiornata.";
      if (cmd !== "allinea") errore += " Rifai l'ultima scelta.";
      try { await carica(attiva); } catch (x) { errore = String((x && x.message) || x); }
    }
    post({ id, ok: false, errore, superata, nonSalvata });
  }
}

// Un comando alla volta: chi arriva mentre si salva aspetta la fine
let coda = pronto;
self.onmessage = (ev) => { coda = coda.then(() => rispondi(ev.data)); };

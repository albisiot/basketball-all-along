// Service worker (SPECIFICA, sezione 8, «Funzionamento offline»): dopo il primo avvio l'app si apre e si gioca senza
// rete. Tre cache: i file dell'app (cambia a ogni versione), Pyodide (si scarica una volta sola) e il font Space Grotesk.
// All'installazione si precarica tutto e si passa subito alla versione nuova; la pagina mostra allora
// «Nuova versione pronta» (app.js, controllerchange).

// Le tre righe seguenti le scrive strumenti/crea_pwa.py (DEC16): non vanno cambiate a mano.
const PYODIDE = "314.0.8";
const LOCALI = ["./", "index.html", "app.js", "style.css", "worker.js", "manifest.webmanifest", "icons/apple-touch-icon.png", "icons/icon-192.png", "icons/icon-512.png", "icons/icon-maskable.png", "dati/pacchetto.bin", "py/avvio.py", "py/albo.py", "py/all_star.py", "py/allenamento.py", "py/bilancio.py", "py/calendario.py", "py/cassa.py", "py/club.py", "py/conoscenza.py", "py/consigli.py", "py/contratti.py", "py/contromosse.py", "py/costanti.py", "py/direttore.py", "py/draft.py", "py/espansione.py", "py/figli.py", "py/formazione.py", "py/giocatori.py", "py/gioco.py", "py/graduatorie.py", "py/intesa.py", "py/inventati.py", "py/lega.py", "py/maglie.py", "py/mercato.py", "py/nba.py", "py/nomi.py", "py/nomi_club.py", "py/partita.py", "py/presidente.py", "py/provini.py", "py/regolamento.py", "py/riunioni.py", "py/rivali.py", "py/salute.py", "py/salvataggio.py", "py/scambi.py", "py/schemi.py", "py/spogliatoio.py", "py/staff.py", "py/stagione.py", "py/statistiche.py", "py/summer.py", "py/tattica.py", "py/tecnici.py", "py/umore.py", "py/viaggi.py", "py/viste.py", "py/weekend.py"];
const VERSIONE = "52b5c88ea03b";

const CACHE = "baa-" + VERSIONE;
const CACHE_PYODIDE = "baa-pyodide-v" + PYODIDE;   // separata: non si riscarica a ogni versione del gioco
const CACHE_FONT = "baa-font-space-grotesk-1";    // il foglio di Google Fonts e i file del font, salvati al primo uso
const BASE_PYODIDE = `https://cdn.jsdelivr.net/pyodide/v${PYODIDE}/full/`;
const REMOTI = ["pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"]
  .map((f) => BASE_PYODIDE + f);
const HOST_FONT = ["fonts.googleapis.com", "fonts.gstatic.com"];

self.addEventListener("install", (ev) => {
  ev.waitUntil((async () => {
    const c = await caches.open(CACHE);
    await c.addAll(LOCALI.map((u) => new Request(u, { cache: "reload" })));   // mai dalla cache HTTP del browser
    const p = await caches.open(CACHE_PYODIDE);
    await Promise.all(REMOTI.map(async (u) => {
      if (!(await p.match(u))) await p.add(new Request(u, { mode: "cors" }));
    }));
    await self.skipWaiting();
  })());
});

self.addEventListener("activate", (ev) => {
  ev.waitUntil((async () => {
    const tenute = [CACHE, CACHE_PYODIDE, CACHE_FONT];
    for (const nome of await caches.keys()) {
      if (nome.startsWith("baa-") && !tenute.includes(nome)) await caches.delete(nome);
    }
    await self.clients.claim();
  })());
});

self.addEventListener("fetch", (ev) => {
  const req = ev.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  const remoto = req.url.startsWith(BASE_PYODIDE);
  const font = HOST_FONT.includes(url.hostname);
  if (!remoto && !font && url.origin !== self.location.origin) return;
  const locale = !remoto && !font;
  ev.respondWith((async () => {
    // i file dell'app ignorano «?…» (un ?v= non serve: la versione la decide la cache); il foglio dei font no,
    // perché la famiglia e i pesi stanno proprio nella query
    const trovata = await caches.match(req, { ignoreSearch: locale });
    if (trovata) return trovata;
    try {
      const risposta = await fetch(req);
      if (risposta.ok) {
        const c = await caches.open(remoto ? CACHE_PYODIDE : font ? CACHE_FONT : CACHE);
        c.put(req, risposta.clone());
      }
      return risposta;
    } catch (e) {
      if (req.mode === "navigate") return (await caches.match("index.html")) || Response.error();
      throw e;
    }
  })());
});

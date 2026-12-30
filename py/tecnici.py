"""Tecnici della carriera: ingressi, ritiri, ritorno da tecnico degli ex giocatori, assunzioni, rinnovi ed esoneri
(SPECIFICA, sezione 4, «Tecnici, staff, direttori e proprietà»). Ripreso da simula_draft.py del calcio (righe
370-572); la fine stagione dei tecnici, che lì era una funzione sola, qui è divisa in funzioni che la stagione
chiama nell'ordine dei passi.

DEC26: chi ha sia la scheda da giocatore sia quella da tecnico (Russell, Jackson, Obradović…) li ha indipendenti:
la scheda da tecnico entra nel mercato come le altre, anche se il giocatore è ancora in campo.
Stati di un tecnico: riserva (non ancora entrato), attesa (ex giocatore che entrerà più avanti), libero, squadra,
ritirato. Per il motore partita il tecnico ha anche competenze, sistema, difesa, quintetto tipo, compiti
preferiti, preferenza per i giovani, rotazione e dimensioni tattiche; chi non ha una scheda del catalogo (ex giocatori,
traghettatore) le riceve dalle regole della LEG034.
"""
import math
import statistics
from dataclasses import dataclass

import cassa as cs
import contratti
import direttore as dr

# LEG030: traghettatore ed effetto segnaposto del tecnico sulla forza: decide i risultati senza motore e le attese della
# proprietà; nel motore il tecnico agisce con la sua scheda (dalla fase 9 anche con adesione, piano partita e morale)
INDICE_TRAGHETTATORE = 60.0
CENTRO_TECNICI = 70.0
PESO_TECNICO = 0.1
# LEG031: ingressi e ritiri
QUOTA_INIZIALE = 0.6
ETA_INIZIALE = (40, 64)
INGRESSI = 3
LIBERI_OGGI = 15             # LEG308: tecnici inventati sul mercato dall'inizio, oltre ai 30 veri di oggi
ETA_INGRESSO = (40, 55, 46)
RITIRO = {64: 0.10, 65: 0.15, 66: 0.20, 67: 0.25, 68: 0.30, 69: 0.35, 70: 0.45, 71: 0.60}
ETA_MASSIMA = 72
# LEG032: rinnovo del contratto scaduto se nessun libero vale più dell'attuale + 2
CAMBIO_TECNICO = 2.0
DURATE_IA = {"S": 5, "A": 4, "B": 3}   # DEC41: stagioni del contratto che il computer firma, per fascia...
DURATA_IA_MINIMA = 2                   # ...e per le altre fasce
# LEG091: stipendio = round(2·2^((indice − media degli indici del catalogo)/8), 2)
STIPENDIO = (2.0, 8.0)
# LEG016: ritorno da tecnico degli ex giocatori
STAGIONI_MINIME_EX = 3
PROBABILITA_EX = {"S": 0.25, "A": 0.15, "B": 0.08, "C": 0.05, "D": 0.03}
BASE_EX = 58.0
BONUS_EX = {"S": 6.0, "A": 4.0, "B": 2.0, "C": 0.0, "D": -1.0}
PER_STAGIONE_TITOLARE = 0.5
MASSIMO_TITOLARE = 6.0
DISPERSIONE_EX = 3.0
LIMITI_EX = (50.0, 80.0)
ETA_EX = (40, 45)
DISPERSIONE_FILOSOFIA = 12.0   # voci della filosofia che le tendenze non dicono: media del catalogo ± questo
# LEG034: scheda per il motore dei tecnici senza scheda del catalogo (ex giocatori e traghettatore)
DISPERSIONE_COMPETENZE = 4.0
COMPITI_GENERATI = 3
GIOVANI_GENERATI = (50.0, 15.0, 10, 90)          # media, deviazione, minimo, massimo
ROTAZIONI_GENERATE = {8: 17, 9: 49, 10: 31, 11: 3}   # quote del catalogo
SISTEMA_GENERATO = (                              # sistema con il punteggio più alto secondo la filosofia
    ("Pick and roll", lambda f: f["pick_and_roll"]),
    ("Motion offense", lambda f: f["circolazione"]),
    ("Corsa e tiro", lambda f: (f["ritmo"] + f["tre"]) / 2),
    ("Gioco interno", lambda f: f["interno"]),
    ("Cinque fuori", lambda f: (f["tre"] + f["liberta"]) / 2 - 5),
    ("Triangolo", lambda f: (f["interno"] + f["circolazione"]) / 2 - 10),
    ("Princeton", lambda f: (f["circolazione"] + 100 - f["ritmo"]) / 2 - 10),
)
SOGLIE_DIFESA = {"zona": 60, "cambi": 65, "pressione": 75, "ritmo": 65, "drop": 35}
SOGLIE_QUINTETTO = {"piccolo_tre": 65, "piccolo_interno": 40, "due_lunghi": 70}
COMPETENZE = ("insegnamento_tecnico", "insegnamento_tattico", "preparazione_fisica", "sviluppo", "analisi",
              "piano_partita", "lettura_gara", "gestione_minuti", "motivazione", "comunicazione", "flessibilita")
TRAGHETTATORE = {"id": "TRAGHETTATORE", "nome": "Traghettatore", "sistema": "Motion offense",
                 "difesa": "Uomo con aiuti", "quintetto": "Classico", "giovani": 50.0, "rotazione": 9}

RISERVA, ATTESA, LIBERO, SQUADRA, RITIRATO = "riserva", "attesa", "libero", "squadra", "ritirato"


@dataclass(eq=False)   # un tecnico è uguale solo a sé stesso
class Tecnico:
    id: str
    nome: str
    indice: float
    fascia: str
    filosofia: dict
    id_giocatore: str | None = None
    stato: str = RISERVA
    eta: int = 0
    eta_ingresso: int = 0      # per chi è in attesa: età a cui entra nel mercato
    squadra: int | None = None
    contratto: object = None
    ex_giocatore: bool = False
    generato: bool = False
    competenze: dict = None    # per il motore partita: undici competenze da 1 a 100
    sistema: str = ""
    difesa: str = ""
    quintetto: str = ""
    compiti: tuple = ()
    giovani: float = 50.0
    rotazione: int = 9
    dimensioni: dict = None    # DIM01-DIM11 ricavate dalla filosofia
    schemi: dict = None        # attacchi e difese che conosce → padronanza (LEG209, schemi.conosce)


def da_catalogo(t):
    return Tecnico(id=t["id"], nome=t["nome"], indice=t["indice"], fascia=t["fascia"], filosofia=dict(t["filosofia"]),
                   id_giocatore=t.get("id_giocatore"), competenze=dict(t.get("competenze") or {}),
                   sistema=t.get("sistema", ""), difesa=t.get("difesa", ""), quintetto=t.get("quintetto", ""),
                   compiti=tuple(t.get("compiti", ())), giovani=t.get("giovani", 50.0), rotazione=t.get("rotazione", 9),
                   dimensioni=dict(t.get("dimensioni") or {}))


def dimensioni(filosofia, regole):
    """Dimensioni tattiche DIM01-DIM11: costante + somma dei pesi × voci, arrotondata e tenuta tra 0 e 100 (come
    crea_allenatori.py per le schede del catalogo)."""
    return {k: max(0, min(100, math.floor(d["costante"] + sum(p * filosofia[v] for v, p in d["pesi"].items()) + 0.5)))
            for k, d in regole.items()}


def distanza_compito(dims, compito, regole):
    """Quanto le dimensioni di un tecnico sono lontane dagli intervalli tattici di un compito."""
    return sum(max(0, a - dims[d], dims[d] - b) for d, (a, b) in compito["intervalli"].items())


def completa_scheda(t, regole, compiti, rnd):
    """LEG034: competenze attorno all'indice (con la stessa media), sistema e difesa dalla filosofia, quintetto tipo,
    i tre compiti più vicini alle sue dimensioni, preferenza per i giovani e rotazione."""
    f = t.filosofia
    t.dimensioni = dimensioni(f, regole)
    voci = list(COMPETENZE)
    grezze = [rnd.gauss(t.indice, DISPERSIONE_COMPETENZE) for _ in voci]
    spostamento = t.indice - sum(grezze) / len(grezze)
    t.competenze = {v: max(1, min(100, round(x + spostamento))) for v, x in zip(voci, grezze)}
    t.sistema = max(SISTEMA_GENERATO, key=lambda s: s[1](f))[0]
    t.difesa = difesa_da_filosofia(f)
    t.quintetto = quintetto_da_filosofia(f)
    t.compiti = tuple(sorted(compiti, key=lambda k: (distanza_compito(t.dimensioni, compiti[k], regole), k))
                      [:COMPITI_GENERATI])
    media, deviazione, minimo, massimo = GIOVANI_GENERATI
    t.giovani = max(minimo, min(massimo, round(rnd.gauss(media, deviazione))))
    t.rotazione = rnd.choices(list(ROTAZIONI_GENERATE), weights=list(ROTAZIONI_GENERATE.values()))[0]
    return t


def difesa_da_filosofia(f):
    s = SOGLIE_DIFESA
    if f["zona"] >= s["zona"]:
        return "Zona"
    if f["cambi"] >= s["cambi"]:
        return "Cambi su tutto"
    if f["pressione"] >= s["pressione"] and f["ritmo"] >= s["ritmo"]:
        return "Pressing a tutto campo"
    if f["cambi"] <= s["drop"] and f["pressione"] <= s["drop"]:
        return "Drop"
    return "Uomo con aiuti"


def quintetto_da_filosofia(f):
    s = SOGLIE_QUINTETTO
    if f["tre"] >= s["piccolo_tre"] and f["interno"] <= s["piccolo_interno"]:
        return "Piccolo"
    if f["interno"] >= s["due_lunghi"]:
        return "Due lunghi"
    return "Classico"


def traghettatore(medie, regole):
    """LEG030, LEG034: il tecnico di un club senza tecnico, con indice 60, la filosofia media del catalogo e tutte le
    competenze a 60."""
    dati = TRAGHETTATORE
    filosofia = {v: round(m) for v, m in medie.items()}
    return Tecnico(id=dati["id"], nome=dati["nome"], indice=INDICE_TRAGHETTATORE, fascia="C", filosofia=filosofia,
                   stato=SQUADRA, generato=True, competenze={v: INDICE_TRAGHETTATORE for v in COMPETENZE},
                   sistema=dati["sistema"], difesa=dati["difesa"], quintetto=dati["quintetto"], compiti=(),
                   giovani=dati["giovani"], rotazione=dati["rotazione"], dimensioni=dimensioni(filosofia, regole))


def indice(t):
    return t.indice if t is not None else INDICE_TRAGHETTATORE


def effetto(t):
    """LEG030: punti di forza della squadra dati dal tecnico (risultati senza motore, attese della proprietà)."""
    return PESO_TECNICO * (indice(t) - CENTRO_TECNICI)


def soglie_fasce(catalogo):
    """Indice minimo delle fasce S, A e B del catalogo, per dare la fascia ai tecnici generati."""
    return tuple(min((t["indice"] for t in catalogo if t["fascia"] == f), default=0.0) for f in "SAB")


def fascia_da_indice(valore, soglie):
    return next((f for f, minimo in zip("SAB", soglie) if valore >= minimo), "C")


def medie_filosofia(catalogo):
    voci = catalogo[0]["filosofia"]
    return {v: statistics.fmean(t["filosofia"][v] for t in catalogo) for v in voci}


def filosofia_da_tendenze(tendenze, dimensioni, medie, rnd):
    """LEG016: la filosofia dell'ex giocatore nasce dalle sue tendenze, attraverso le dimensioni tattiche (un
    tiratore da tre diventa un tecnico che tira da tre). Le voci che nessuna tendenza dice: media del catalogo più
    una parte casuale."""
    filosofia = {}
    regole = sorted(dimensioni.values(), key=lambda d: len(d["pesi"]))   # prima le dimensioni di una voce sola
    for d in regole:
        ignote = [v for v in d["pesi"] if v not in filosofia]
        if len(ignote) != 1:
            continue
        voce = ignote[0]
        noto = sum(p * filosofia[v] for v, p in d["pesi"].items() if v != voce)
        filosofia[voce] = (tendenze[d["tendenza"]] - d["costante"] - noto) / d["pesi"][voce]
    for voce, media in medie.items():
        if voce not in filosofia:
            filosofia[voce] = rnd.gauss(media, DISPERSIONE_FILOSOFIA)
    return {v: max(0, min(100, round(filosofia[v]))) for v in medie}


def iniziali(catalogo, rnd):
    """LEG031: istanze della carriera; il 60% di ogni fascia entra subito, gli altri restano in riserva."""
    tecnici = [da_catalogo(t) for t in catalogo]
    for fascia in "SABC":
        gruppo = [t for t in tecnici if t.fascia == fascia]
        rnd.shuffle(gruppo)
        for t in gruppo[:round(QUOTA_INIZIALE * len(gruppo))]:
            t.stato, t.eta = LIBERO, rnd.randint(*ETA_INIZIALE)
    return tecnici


def iniziali_oggi(catalogo, veri, rnd):
    """LEG308: nelle due carriere della stagione 2026-27 entrano subito i 30 tecnici veri (veri: i loro id) e 15
    inventati, a caso; gli altri inventati restano in riserva (LEG167)."""
    tecnici = [da_catalogo(t) for t in catalogo]
    subito = [t for t in tecnici if t.id in veri] + rnd.sample([t for t in tecnici if t.id not in veri], LIBERI_OGGI)
    for t in subito:
        t.stato, t.eta = LIBERO, rnd.randint(*ETA_INIZIALE)
    return tecnici


def valuta(s, t, rnd):
    """LEG032: indice del tecnico secondo il club, con l'errore del direttore."""
    errore = s.direttore.errore_tecnici() if s.direttore is not None else dr.TECNICI_MASSIMO / 2
    return t.indice + rnd.gauss(0, errore)


def stipendio(t, media, par):
    """LEG091: stipendio di mercato del tecnico; media: indice medio dei tecnici del catalogo; par: i parametri della
    cassa, con il livello degli stipendi (DEC107)."""
    base, scala = STIPENDIO
    return round(par.livello * base * 2 ** ((t.indice - media) / scala), 2)


def utilita(s, t, stima, par, media):
    """LEG091: come il club del computer confronta i tecnici: indice stimato meno 2 punti per credito di stipendio,
    pesati con il peso del credito (più alto con poca cassa)."""
    return stima - cs.PREZZO_TECNICO * cs.peso_credito(s, par) * stipendio(t, media, par)


def liberi(tecnici):
    return [t for t in tecnici if t.stato == LIBERO]


def assumi(squadre, tecnici, rnd, par, media, esonerati=None):
    """LEG032, LEG091: le squadre, nell'ordine dato, prendono tra i liberi che possono pagare quello con l'utilità
    migliore (indice stimato meno il costo); chi non può pagarne nessuno resta con il traghettatore. Contratto da 2 a
    5 stagioni secondo la fascia (DEC41); a stagione iniziata si paga subito metà stipendio. esonerati {club: tecnico}:
    chi ogni club ha appena mandato via e quindi non riprende (LEG033). Restituisce quante hanno assunto."""
    assunti = 0
    for s in squadre:
        disponibili = [t for t in liberi(tecnici) if t is not (esonerati or {}).get(s.numero)]
        if not disponibili:
            continue
        pagabili = [t for t in disponibili if cs.accessibile(s, stipendio(t, media, par))]
        if not pagabili:
            continue
        t = max(pagabili, key=lambda t: utilita(s, t, valuta(s, t, rnd), par, media))
        firma(s, t, media, par)
        assunti += 1
    return assunti


def durata_ia(t):
    """DEC41: il computer firma i tecnici più bravi più a lungo: S 5 stagioni, A 4, B 3, gli altri 2."""
    return DURATE_IA.get(t.fascia, DURATA_IA_MINIMA)


def firma(s, t, media, par, anni=None):
    """Il tecnico t entra nel club s con un contratto allo stipendio di mercato; anni None = la durata del computer."""
    anni = durata_ia(t) if anni is None else anni
    t.stato, t.squadra, t.contratto = SQUADRA, s.numero, contratti.firma_tecnico(stipendio(t, media, par), anni)
    s.tecnico = t
    cs.firma(s, t.contratto.stipendio, f"Metà stipendio di {t.nome}")


def libera(s, esonero=False):
    """Il tecnico del club torna libero; se è un esonero prima della scadenza il club paga l'uscita (LEG090)."""
    t = s.tecnico
    if esonero:
        cs.esci(s, t.contratto, f"Esonero di {t.nome}")
    t.stato, t.squadra, t.contratto = LIBERO, None, None
    s.tecnico = None


def puo_esonerare(s, tecnici, media, par):
    """LEG033, LEG090: il club esonera solo se può pagare l'uscita e almeno un tecnico libero al suo posto."""
    vecchio = s.tecnico.contratto if s.tecnico is not None else None
    return any(cs.puo_sostituire(s, vecchio, stipendio(t, media, par)) for t in liberi(tecnici))


def ex_giocatori(ritirati, tecnici, soglie, regole, medie, compiti, rnd):
    """LEG016: i ritirati con almeno 3 stagioni in rosa e senza scheda da tecnico la ricevono con una probabilità
    secondo la fascia; entrano nel mercato a max(età + 1, randint(40, 45)). La scheda per il motore segue la LEG034.
    regole: dimensioni tattiche; compiti: CMP → compito. Restituisce i nuovi tecnici."""
    con_scheda = {t.id_giocatore for t in tecnici if t.id_giocatore}
    nuovi = []
    for g in ritirati:
        if g.id in con_scheda or g.stagioni_in_rosa < STAGIONI_MINIME_EX or rnd.random() >= PROBABILITA_EX[g.fascia]:
            continue
        valore = (BASE_EX + BONUS_EX[g.fascia] + min(MASSIMO_TITOLARE, PER_STAGIONE_TITOLARE * g.stagioni_titolare)
                  + rnd.gauss(0, DISPERSIONE_EX))
        valore = round(max(LIMITI_EX[0], min(LIMITI_EX[1], valore)), 1)
        t = Tecnico(id=f"GEN-{g.id}", nome=g.nome, indice=valore, fascia=fascia_da_indice(valore, soglie),
                    filosofia=filosofia_da_tendenze(g.tendenze, regole, medie, rnd), id_giocatore=g.id,
                    stato=ATTESA, eta=g.eta, eta_ingresso=max(g.eta + 1, rnd.randint(*ETA_EX)),
                    ex_giocatore=True, generato=True)
        completa_scheda(t, regole, compiti, rnd)
        tecnici.append(t)
        nuovi.append(t)
    return nuovi


def invecchia(tecnici, per_numero, rnd):
    """LEG031: un anno in più; chi è in attesa entra all'età prevista; ritiri di liberi e tecnici in squadra.
    Restituisce (ritirati, ex giocatori entrati nel mercato)."""
    ritirati, entrati = [], 0
    for t in tecnici:
        if t.stato not in (LIBERO, SQUADRA, ATTESA):
            continue
        t.eta += 1
        if t.stato == ATTESA:
            if t.eta >= t.eta_ingresso:
                t.stato = LIBERO
                entrati += 1
        elif t.eta >= ETA_MASSIMA or rnd.random() < RITIRO.get(t.eta, 0.0):
            if t.squadra is not None:
                per_numero[t.squadra].tecnico = None
            t.stato, t.squadra, t.contratto = RITIRATO, None, None
            ritirati.append(t)
    return ritirati, entrati


def ingressi(tecnici, rnd, quanti=INGRESSI):
    """LEG031: 3 tecnici del catalogo entrano dalla riserva a ogni stagione; LEG310: e uno per ogni squadra nuova."""
    riserva = [t for t in tecnici if t.stato == RISERVA]
    rnd.shuffle(riserva)
    for t in riserva[:quanti]:
        t.stato, t.eta = LIBERO, round(rnd.triangular(*ETA_INGRESSO))
    return riserva[:quanti]


def giudizi(classifica, tecnici, livello, rnd, media, par, esonero_utente=True):
    """LEG033, LEG042: la proprietà giudica il direttore sulla posizione in regular season (a zero di fiducia ne
    arriva uno nuovo); il direttore che resta esonera il tecnico dopo tante stagioni sotto l'obiettivo quanta è la
    sua pazienza, se può pagare l'uscita e un libero al suo posto. L'utente lo giudica la proprietà come gli altri:
    con esonero_utente, a zero di fiducia il suo club passa al computer con un direttore nuovo; il suo tecnico lo
    cambia solo lui. Restituisce (esoneri dei tecnici, club con un direttore nuovo, club lasciato dall'utente o
    None)."""
    esoneri, nuovi, lasciato = 0, [], None
    for posizione, s in enumerate(classifica, start=1):
        if dr.giudizio_proprieta(s.direttore, posizione):
            if s.utente and not esonero_utente:
                continue
            if s.utente:
                s.utente, lasciato = False, s
            s.direttore = dr.nuovo(rnd, livello)
            nuovi.append(s)
        elif (not s.utente and dr.cambia_tecnico_fine(s.direttore) and s.tecnico is not None
              and puo_esonerare(s, tecnici, media, par)):
            libera(s, esonero=True)
            s.direttore.stagioni_sotto = 0
            esoneri += 1
    return esoneri, nuovi, lasciato


def contratti_scaduti(squadre, tecnici, rnd, par, media):
    """LEG032, LEG091: contratto scaduto: rinnovo allo stipendio del momento, se il club può pagarlo e nessun libero
    che può pagare ha un'utilità più alta dell'attuale + 2. Restituisce (rinnovi, separazioni)."""
    rinnovi = separazioni = 0
    for s in squadre:
        t = s.tecnico
        if t is None or not t.contratto.scaduto:
            continue
        if cs.accessibile(s, stipendio(t, media, par)):
            pagabili = [x for x in liberi(tecnici) if cs.accessibile(s, stipendio(x, media, par))]
            migliore = max((utilita(s, x, valuta(s, x, rnd), par, media) for x in pagabili), default=float("-inf"))
            if migliore <= utilita(s, t, t.indice, par, media) + CAMBIO_TECNICO:
                t.contratto = contratti.firma_tecnico(stipendio(t, media, par), durata_ia(t))
                rinnovi += 1
                continue
        libera(s)
        separazioni += 1
    return rinnovi, separazioni


def passa_stagione(squadre):
    """Contratti dei tecnici in squadra: una stagione in meno."""
    for s in squadre:
        if s.tecnico is not None:
            s.tecnico.contratto.passa_stagione()

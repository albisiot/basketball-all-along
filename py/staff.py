"""Staff dei club (SPECIFICA, sezione 4, «Tecnici, staff, direttori e proprietà»; LEG050-LEG051). Ripreso da staff.py
del calcio: persone, mercato, ingressi, ritiri e cambi dei club del computer.

Quattro ruoli: medico (riabilitazione, diagnosi), preparatore (prevenzione), capo osservatore (valutazione attuale,
valutazione dello sviluppo e un'area di specialità: Nord America, Europa o resto del mondo) e analista (analisi dei
dati). Gli effetti di medico e preparatore sono in salute.py; quelli di osservatore e analista in conoscenza.py (con
gli incarichi in draft.py; le aree sono quelle di conoscenza.NAZIONI_AREA). Qui ci sono le persone, il mercato e le
scelte dei club.

Lo stipendio lo paga la cassa (cassa.py, LEG090): il club del computer sceglie tra chi può pagare con l'utilità =
valore stimato − 6 punti per credito di stipendio (pesati con il peso del credito), e cambia una persona a contratto
in corso solo se il nuovo vale almeno 10 punti di utilità in più dell'attuale più il costo d'uscita (LEG091).

Lo staff ha un generatore a parte, con il seme della carriera: le sue estrazioni non spostano il resto della
carriera. I nomi sono inventati (nomi.py) e diversi da quelli dei giocatori e dei tecnici del catalogo.
"""
import random
from dataclasses import dataclass, field

import cassa as cs
import contratti
import nomi

MEDICO, PREPARATORE, OSSERVATORE, ANALISTA = "medico", "preparatore", "osservatore", "analista"
RUOLI = (MEDICO, PREPARATORE, OSSERVATORE, ANALISTA)
COMPETENZE = {MEDICO: ("riabilitazione", "diagnosi"), PREPARATORE: ("prevenzione",),
              OSSERVATORE: ("attuale", "sviluppo"), ANALISTA: ("analisi",)}
NOMI_RUOLI = {MEDICO: "Medico", PREPARATORE: "Preparatore atletico", OSSERVATORE: "Capo osservatore",
              ANALISTA: "Analista"}
NOMI_COMPETENZE = {"riabilitazione": "Riabilitazione", "diagnosi": "Diagnosi", "prevenzione": "Carichi e prevenzione",
                   "attuale": "Valutazione attuale", "sviluppo": "Valutazione dello sviluppo",
                   "analisi": "Analisi dei dati"}
AREE_OSSERVATORI = ("Nord America", "Europa", "Resto del mondo")
LIBERO, SQUADRA, RITIRATO = "libero", "squadra", "ritirato"

# LEG050: mercato, valori, età, ritiri e ingressi
PER_CLUB = 1.5                 # persone nel mercato per club e per ruolo (occupate più libere)
VALORE = (55.0, 13.0, 8.0)     # base gauss(55, 13), più gauss(0, 8) per competenza
LIMITI = (15, 95)
ETA_INIZIALE = (32, 65)
ETA_INGRESSO = (30, 50, 38)    # triangolare (minimo, massimo, moda)
RITIRO = (65, 72)
# LEG051: scelta, contratto e rinnovo
CAMBIO = 10.0                  # il computer cambia solo per almeno tanti punti stimati in più
DURATE_IA = ((80, 5), (70, 4), (60, 3))   # DEC41: dall'indice in su il computer firma per tante stagioni...
DURATA_IA = 2                             # ...e sotto per 2
STIPENDIO = (0.5, 55.0, 15.0)  # round(0,5 · 2^((indice − 55)/15), 2)
VALORE_ASSENTE = 60.0          # valore usato dagli effetti quando il posto è vuoto (circa la media dello staff assunto)


@dataclass(eq=False)   # una persona è uguale solo a sé stessa
class Persona:
    id: str
    nome: str
    ruolo: str
    eta: int
    valori: dict                  # competenza → valore da 15 a 95
    ritiro: int                   # età in cui lascia
    specialita: str = ""          # capo osservatore: area che conosce meglio
    stato: str = LIBERO
    squadra: int | None = None
    contratto: object = None

    @property
    def indice(self):
        return sum(self.valori.values()) / len(self.valori)


@dataclass
class Mercato:
    persone: list = field(default_factory=list)
    contatore: int = 0
    rnd: random.Random = field(default_factory=random.Random)
    vietati: frozenset = frozenset()   # nomi normalizzati di giocatori e tecnici del catalogo

    def liberi(self, ruolo):
        return [p for p in self.persone if p.stato == LIBERO and p.ruolo == ruolo]


def _limita(x):
    return round(max(LIMITI[0], min(LIMITI[1], x)))


def nuova(m, ruolo, eta):
    """Una persona nuova nel mercato (LEG050)."""
    rnd = m.rnd
    m.contatore += 1
    base = rnd.gauss(VALORE[0], VALORE[1])
    valori = {k: _limita(base + rnd.gauss(0, VALORE[2])) for k in COMPETENZE[ruolo]}
    p = Persona(id=f"ST{m.contatore:04d}", nome=nomi.genera(rnd, vietati=m.vietati)[0], ruolo=ruolo, eta=eta,
                valori=valori, ritiro=rnd.randint(*RITIRO),
                specialita=rnd.choice(AREE_OSSERVATORI) if ruolo == OSSERVATORE else "")
    m.persone.append(p)
    return p


def crea(n_club, seme, vietati=frozenset()):
    """Mercato iniziale: PER_CLUB persone per club e per ruolo, con età uniformi (così i ritiri si distribuiscono)."""
    m = Mercato(rnd=random.Random(f"{seme}-staff"), vietati=frozenset(nomi.normalizza(x) for x in vietati))
    for ruolo in RUOLI:
        for _ in range(round(PER_CLUB * n_club)):
            nuova(m, ruolo, m.rnd.randint(*ETA_INIZIALE))
    return m


def stipendio(p, par):
    """LEG051: stipendio di mercato di una persona dello staff; par: i parametri della cassa, con il livello (DEC107)."""
    base, centro, scala = STIPENDIO
    return round(par.livello * base * 2 ** ((p.indice - centro) / scala), 2)


def stimato(s, p, rnd):
    """Valore di una persona come la vede il club: indice più l'errore di giudizio del direttore (lo stesso dei
    tecnici)."""
    errore = s.direttore.errore_tecnici() if s.direttore is not None else 0.0
    return p.indice + rnd.gauss(0, errore)


def utilita(s, p, stima, par):
    """LEG091: valore stimato meno 6 punti per credito di stipendio, pesati con il peso del credito."""
    return stima - cs.PREZZO_STAFF * cs.peso_credito(s, par) * stipendio(p, par)


def durata_ia(p):
    """DEC41: il computer firma più a lungo chi vale di più: 5 stagioni da 80 di indice, 4 da 70, 3 da 60, poi 2."""
    return next((anni for minimo, anni in DURATE_IA if p.indice >= minimo), DURATA_IA)


def prendi(s, p, par, anni=None):
    """La persona p entra nel club s con un contratto (anni None = la durata del computer); chi c'era nel ruolo torna
    libero (senza costo d'uscita: chi lo sostituisce a contratto in corso lo paga prima con cassa.esci)."""
    anni = durata_ia(p) if anni is None else anni
    lascia(s, p.ruolo)
    p.stato, p.squadra = SQUADRA, s.numero
    p.contratto = contratti.Contratto(stipendio=stipendio(p, par), durata=anni, anni=anni)
    s.staff[p.ruolo] = p
    cs.firma(s, p.contratto.stipendio, f"Metà stipendio di {p.nome}")


def lascia(s, ruolo):
    """La persona del ruolo torna libera (contratto scaduto e non rinnovato, o sostituita)."""
    p = s.staff.pop(ruolo, None)
    if p is not None:
        p.stato, p.squadra, p.contratto = LIBERO, None, None


def migliore(s, m, ruolo, par, gia=0.0):
    """(persona, utilità) del libero migliore che il club può pagare, o (None, None). gia: stipendio di chi lascia il
    posto, già contato negli impegni."""
    stime = [(utilita(s, p, stimato(s, p, m.rnd), par), p.id, p) for p in m.liberi(ruolo)
             if cs.accessibile(s, stipendio(p, par), gia)]
    if not stime:
        return None, None
    v, _, p = max(stime, key=lambda x: (x[0], x[1]))
    return p, v


def iniziali(squadre, m, par):
    """Staff iniziale: i club, nell'ordine dato, prendono per ogni ruolo il libero con l'utilità migliore tra chi
    possono pagare (LEG051, LEG091)."""
    for s in squadre:
        for ruolo in RUOLI:
            p, _ = migliore(s, m, ruolo, par)
            if p is not None:
                prendi(s, p, par)


def passa_stagione(squadre):
    """Contratti dello staff con una stagione in meno (passo 12)."""
    for s in squadre:
        for p in s.staff.values():
            p.contratto.passa_stagione()


def fine_stagione(classifica, m, par):
    """Passo 14 (LEG050-LEG051, LEG091): età e ritiri, nuovi ingressi, poi i club dal peggiore in
    classifica: chi ha il contratto scaduto rinnova se può pagarlo e nessun libero ha almeno CAMBIO punti di utilità
    in più, altrimenti prende il migliore; chi ha un posto vuoto lo riempie; chi ha un contratto in corso cambia se
    il migliore libero ha almeno CAMBIO punti di utilità in più più il costo d'uscita, e se può pagare uscita e nuovo
    stipendio. Lo staff del club dell'utente lo sceglie lui. Restituisce i conteggi."""
    conteggi = {"ritiri_staff": 0, "rinnovi_staff": 0, "cambi_staff": 0, "assunti_staff": 0, "uscite_staff": 0}
    per_numero = {s.numero: s for s in classifica}
    for p in m.persone:
        p.eta += 1
        if p.eta >= p.ritiro:
            if p.squadra is not None:
                per_numero[p.squadra].staff.pop(p.ruolo, None)
            p.stato, p.squadra, p.contratto = RITIRATO, None, None
            conteggi["ritiri_staff"] += 1
    m.persone = [p for p in m.persone if p.stato != RITIRATO]
    for ruolo in RUOLI:
        attivi = sum(1 for p in m.persone if p.ruolo == ruolo)
        for _ in range(max(0, round(PER_CLUB * len(classifica)) - attivi)):
            nuova(m, ruolo, round(m.rnd.triangular(*ETA_INGRESSO)))
    for s in classifica[::-1]:
        if s.utente:
            continue
        for ruolo in RUOLI:
            attuale = s.staff.get(ruolo)
            if attuale is not None and not attuale.contratto.scaduto:
                p, v = migliore(s, m, ruolo, par)
                if p is None:
                    continue
                uscita = cs.costo_uscita(s, attuale.contratto)
                soglia = (utilita(s, attuale, stimato(s, attuale, m.rnd), par) + CAMBIO
                          + cs.PREZZO_STAFF * cs.peso_credito(s, par) * uscita)
                if v > soglia and cs.puo_sostituire(s, attuale.contratto, stipendio(p, par)):
                    cs.esci(s, attuale.contratto, f"Uscita anticipata di {attuale.nome}")
                    prendi(s, p, par)
                    conteggi["uscite_staff"] += 1
                continue
            p, v = migliore(s, m, ruolo, par)
            if attuale is not None:
                if cs.accessibile(s, stipendio(attuale, par)) and (
                        p is None or v <= utilita(s, attuale, stimato(s, attuale, m.rnd), par) + CAMBIO):
                    prendi(s, attuale, par)
                    conteggi["rinnovi_staff"] += 1
                    continue
                conteggi["cambi_staff"] += 1
            if p is not None:
                prendi(s, p, par)
                conteggi["assunti_staff"] += attuale is None
            elif attuale is not None:
                lascia(s, ruolo)
    return conteggi


def valore(s, ruolo, competenza):
    """Valore di una competenza dello staff del club; VALORE_ASSENTE se il posto è vuoto."""
    p = s.staff.get(ruolo)
    return p.valori[competenza] if p is not None else VALORE_ASSENTE


def indice_club(s):
    """Media degli indici dello staff del club (per le statistiche); None senza staff."""
    if not s.staff:
        return None
    return sum(p.indice for p in s.staff.values()) / len(s.staff)

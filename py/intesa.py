"""Intesa tra compagni e familiarità con il sistema del tecnico (SPECIFICA, sezione 5, «Tattica, morale e intesa»;
LEG062-LEG066). Ripreso da intesa.py del calcio: 48 minuti, compagni veri a 50, coppia portatore-lungo nel motore.

Stato della carriera che vive tra le stagioni, come la salute:
- intesa di ogni coppia di compagni dello stesso club, da 0 a 100 (LEG062): parte da 20, da 30 con una nazionalità in
  comune, da 50 per i compagni di squadra veri (lega.Dati.compagni, da strumenti/compagni.py); chi si ritrova
  riparte da 0,7 del valore di prima;
- crescita di ogni settimana (LEG063), cioè dopo ogni gara della squadra, con la pratica condivisa: la settimana in
  rosa insieme vale 0,3 (× 0,5, 1 o 1,5 secondo l'intensità degli allenamenti, LEG077), i minuti giocati insieme
  fino a 0,7 (a 48 minuti); i minuti insieme si stimano come minuti di uno × minuti dell'altro / 48;
- in partita (LEG064) il motore usa l'intesa media dei cinque in campo e quella della coppia portatore-lungo
  (partita.Formazione.intesa);
- familiarità con il sistema del tecnico, da 0 a 100 (LEG065): parte da 20, cresce con la pratica e l'insegnamento
  tattico; riduce la penalità di stile dell'adesione (tattica.adesione);
- adattamento delle tendenze (LEG066): ogni settimana le tendenze si spostano verso quelle che il tecnico chiede nel
  posto e nel compito del giocatore, fino a 15 punti da quelle del catalogo, più in fretta fino a 23 anni
  (giocatori.Giocatore.spostamenti).
Nessun numero casuale.
"""
from dataclasses import dataclass, field

import costanti as c

# LEG062: partenza e memoria
BASE = 20.0
BASE_NAZIONE = 30.0
BASE_COMPAGNI = 50.0
MEMORIA = 0.7
SOGLIA_MEMORIA = 40.0          # in memoria solo le coppie che valgono qualcosa
# LEG063: crescita settimanale a pratica piena: (100 − intesa) × tasso × pratica × fattori
TASSO = 0.030
PRATICA_ROSA = 0.3             # la settimana in rosa insieme
PRATICA_CAMPO = 0.7            # per 48 minuti giocati insieme
MINUTI_PIENI = float(c.MINUTI_PARTITA)
# LEG065: familiarità
TASSO_FAMILIARITA = 0.021
RIDUZIONE = 0.6                # quota della penalità di stile tolta a familiarità 100
# LEG066: adattamento delle tendenze
ESCURSIONE = 15.0              # punti massimi di spostamento di una tendenza da quella del catalogo
TASSO_TENDENZE = 0.015         # a settimana: (obiettivo − spostamento) × tasso × pratica × fattori
ETA_TENDENZE = (23, 33, 1.3, 0.7)   # fino a 23 anni ×1,3, poi in linea fino a ×0,7 a 33


def chiave(a, b):
    return (a, b) if a < b else (b, a)


@dataclass
class Intesa:
    """Intesa delle coppie, familiarità con i tecnici e i minuti della settimana in corso."""
    coppie: dict = field(default_factory=dict)            # (a, b) → intesa, compagni dello stesso club
    memoria: dict = field(default_factory=dict)           # (a, b) → intesa quando si sono separati
    familiarita: dict = field(default_factory=dict)       # id → familiarità con il tecnico di oggi
    tecnico: dict = field(default_factory=dict)           # id → id del tecnico della familiarità
    memoria_tecnici: dict = field(default_factory=dict)   # (id, id del tecnico) → familiarità quando l'ha lasciato
    club: dict = field(default_factory=dict)              # id → numero del club
    minuti: dict = field(default_factory=dict)            # id → minuti della settimana


def partenza(a, b, dati):
    """LEG062: 50 per i compagni veri, 30 con una nazionalità in comune, altrimenti 20."""
    if chiave(a, b) in dati.compagni:
        return BASE_COMPAGNI
    if set(dati.nazioni.get(a, ())) & set(dati.nazioni.get(b, ())):
        return BASE_NAZIONE
    return BASE


def coppia(st, a, b, dati):
    """Intesa della coppia; per chi non è ancora allineato, quella da cui partirebbe."""
    k = chiave(a, b)
    v = st.coppie.get(k)
    return v if v is not None else max(partenza(a, b, dati), MEMORIA * st.memoria.get(k, 0.0))


def familiarita_con(st, gid, id_tecnico):
    """LEG065: familiarità con questo tecnico; con uno nuovo quella da cui ripartirebbe."""
    if st.tecnico.get(gid) == id_tecnico and gid in st.familiarita:
        return st.familiarita[gid]
    return max(BASE, MEMORIA * st.memoria_tecnici.get((gid, id_tecnico), 0.0))


def _lascia(st, gid):
    t, f = st.tecnico.pop(gid, None), st.familiarita.pop(gid, None)
    if t is not None and f is not None and f >= SOGLIA_MEMORIA:
        st.memoria_tecnici[(gid, t)] = f


def allinea(st, squadre, tecnici, dati, liberi=frozenset()):
    """Coppie dei club come sono ora (le nuove partono da LEG062, chi si è separato va in memoria) e familiarità con
    il tecnico in panchina. squadre: [(numero, [id della rosa])]; tecnici: numero → id del tecnico. liberi: id degli
    svincolati che tengono coppie e familiarità come sono, finché non trovano un club (d'estate)."""
    nuove, club = {}, {}
    for numero, ids in squadre:
        for gid in ids:
            club[gid] = numero
        for x in range(len(ids)):
            for y in range(x + 1, len(ids)):
                k = chiave(ids[x], ids[y])
                nuove[k] = st.coppie[k] if k in st.coppie else coppia(st, ids[x], ids[y], dati)
                st.memoria.pop(k, None)
    for k, v in st.coppie.items():
        if k in nuove:
            continue
        if k[0] in liberi or k[1] in liberi:
            nuove[k] = v
        elif v >= SOGLIA_MEMORIA:
            st.memoria[k] = v
    st.coppie, st.club = nuove, club
    for gid in [g for g in st.familiarita if g not in club and g not in liberi]:
        _lascia(st, gid)
    for gid, numero in club.items():
        t = tecnici[numero]
        if st.tecnico.get(gid) != t:
            nuova = familiarita_con(st, gid, t)
            _lascia(st, gid)
            st.memoria_tecnici.pop((gid, t), None)
            st.tecnico[gid], st.familiarita[gid] = t, nuova


def dimentica(st, ids):
    """Ritirati: fuori dalla memoria."""
    ids = set(ids)
    st.memoria = {k: v for k, v in st.memoria.items() if k[0] not in ids and k[1] not in ids}
    st.memoria_tecnici = {k: v for k, v in st.memoria_tecnici.items() if k[0] not in ids}


def registra(st, minuti):
    """Dopo una gara: minuti giocati da ognuno ({id: minuti})."""
    for gid, m in minuti.items():
        if m > 0:
            st.minuti[gid] = st.minuti.get(gid, 0.0) + m


def pratica(st, gid, rosa=1.0):
    """Pratica della settimana: in rosa (× rosa, l'intensità degli allenamenti) più i minuti giocati."""
    return PRATICA_ROSA * rosa + PRATICA_CAMPO * min(1.0, st.minuti.get(gid, 0.0) / MINUTI_PIENI)


def settimana(st, fattori, qi):
    """LEG063, LEG065: fine della settimana (una giornata, una gara per club): crescita dell'intesa di tutte le coppie
    e della familiarità di tutti; poi i minuti si azzerano. fattori: numero del club → (comunicazione, insegnamento
    tattico del tecnico in panchina, pratica in rosa secondo l'intensità degli allenamenti); qi: id → area QI di
    oggi."""
    club, minuti = st.club, st.minuti
    comunica = {k: 0.7 + 0.6 * v[0] / 100.0 for k, v in fattori.items()}
    insegna = {k: 0.7 + 0.6 * v[1] / 100.0 for k, v in fattori.items()}
    rosa = {k: PRATICA_ROSA * v[2] for k, v in fattori.items()}
    for k, v in st.coppie.items():
        insieme = minuti.get(k[0], 0.0) * minuti.get(k[1], 0.0) / MINUTI_PIENI
        n = club[k[0]]
        p = rosa[n] + PRATICA_CAMPO * min(1.0, insieme / MINUTI_PIENI)
        fattore = comunica[n] * (0.85 + 0.3 * (qi[k[0]] + qi[k[1]]) / 200.0)
        st.coppie[k] = min(100.0, v + (100.0 - v) * TASSO * p * fattore)
    for gid, f in st.familiarita.items():
        n = club[gid]
        p = rosa[n] + PRATICA_CAMPO * min(1.0, minuti.get(gid, 0.0) / MINUTI_PIENI)
        st.familiarita[gid] = min(100.0, f + (100.0 - f) * TASSO_FAMILIARITA * p * insegna[n])
    minuti.clear()


def fattore_eta(eta):
    e0, e1, f0, f1 = ETA_TENDENZE
    if eta <= e0:
        return f0
    if eta >= e1:
        return f1
    return f0 + (f1 - f0) * (eta - e0) / (e1 - e0)


def adatta(g, richieste, p, insegnamento):
    """LEG066: le tendenze del giocatore si spostano verso le richieste del tecnico ({TNDnnn: valore}) con la pratica
    p della settimana; il giocatore tiene gli spostamenti rispetto alle tendenze del catalogo."""
    k = TASSO_TENDENZE * p * (0.7 + 0.6 * insegnamento / 100.0) * fattore_eta(g.eta)
    for tnd, richiesta in richieste.items():
        ora = g.spostamenti.get(tnd, 0.0)
        obiettivo = max(-ESCURSIONE, min(ESCURSIONE, richiesta - g.tendenze[tnd]))
        g.spostamenti[tnd] = ora + (obiettivo - ora) * k


def riduzione_stile(familiarita):
    """LEG065: quota della penalità di stile che resta con questa familiarità."""
    return 1.0 - RIDUZIONE * familiarita / 100.0


def per_la_formazione(st, ids, dati):
    """Intesa delle coppie dei giocatori di una formazione, per il motore: {(a, b): intesa}."""
    return {chiave(ids[x], ids[y]): coppia(st, ids[x], ids[y], dati)
            for x in range(len(ids)) for y in range(x + 1, len(ids))}

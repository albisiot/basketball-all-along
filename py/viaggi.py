"""Viaggi e riposi della regular season (DEC134; SPECIFICA, sezione 4, «Partite ravvicinate e viaggi»).

- Ogni gara ha il suo giorno dentro la giornata (LEG286, calendario.giorni_gare): i club riposano in modo diverso.
- Ogni club ha una città (LEG288): quella del suo nome o, se il gioco non la conosce, una a caso che resta sempre la
  stessa. Si va dalla sede di una gara a quella della gara dopo; con almeno tre giorni liberi si riparte da casa.
- Il riposo e i chilometri dicono quanta condizione si recupera (salute.py, LEG287, LEG288).

Il motore continua a giocare a giornate: qui ci sono solo le distanze e il programma di un club.
"""
import functools
import math
import random
from typing import NamedTuple

import nomi_club as nc

RAGGIO_TERRA = 6371.0
GIORNI_CASA = 4        # con tanti giorni tra due gare (tre liberi) la squadra torna a casa e riparte da lì
# LEG287, LEG288: punti di forza in meno a tutta la squadra (circa 2,6 punti di scarto ogni punto)
GAMBE = 0.3            # la gara giocata il giorno dopo un'altra
VIAGGIO = 0.07         # ogni 1000 km di viaggio …
VIAGGIO_MASSIMO = 0.2  # … fino a qui
VIAGGIO_GIORNI = 2     # … se dalla gara prima sono passati al massimo tanti giorni


class Tappa(NamedTuple):
    """Una gara di un club: la giornata (da 1), il giorno (dall'inizio dell'andata), i giorni dalla gara prima (None per
    la prima di un girone), i chilometri fatti per arrivarci e il numero di chi ospita (None in campo neutro)."""
    giornata: int
    giorno: int
    riposo: int | None
    km: int
    sede: int | None


def citta(seme, numero, nome):
    """LEG288: la città di un club per i viaggi e se è quella del suo nome."""
    nota = nc.citta(nome)
    if nota is not None:
        return nota, True
    return random.Random(f"{seme}|citta|{numero}").choice(nc.CITTA), False


def campo_neutro(seme, stagione, giornata, casa):
    """LEG288: la città di una gara in campo neutro."""
    return random.Random(f"{seme}|neutro|{stagione}|{giornata}|{casa}").choice(nc.CITTA)


@functools.lru_cache(maxsize=None)
def distanza(a, b):
    """I chilometri in linea d'aria tra due città, alla decina."""
    if a == b:
        return 0
    (la, oa), (lb, ob) = nc.COORDINATE[a], nc.COORDINATE[b]
    la, oa, lb, ob = map(math.radians, (la, oa, lb, ob))
    h = math.sin((lb - la) / 2) ** 2 + math.cos(la) * math.cos(lb) * math.sin((ob - oa) / 2) ** 2
    return 10 * round(2 * RAGGIO_TERRA * math.asin(math.sqrt(h)) / 10)


def tratta(casa, prima, dopo, giorni):
    """LEG288: i chilometri per arrivare alla gara nella città «dopo», da quella della gara prima o da casa."""
    return distanza(casa if prima is None or giorni is None or giorni >= GIORNI_CASA else prima, dopo)


def programmi(st, citta_di, neutra, meta):
    """Tutte le gare di regular season di ogni club: numero → {giornata: Tappa}. citta_di: numero → città; neutra:
    (giornata, casa) → città di una gara in campo neutro; meta: le giornate dell'andata."""
    esito = {k: {} for k in citta_di}
    ultima = {}                           # numero → (giorno, città) della gara prima
    for g, (gare, giorni) in enumerate(zip(st.calendario, st.giorni), start=1):
        if g == meta + 1:                 # tra i due gironi c'è la pausa
            ultima = {}
        neutro = g - 1 in st.neutre
        for (casa, ospite), giorno in zip(gare, giorni):
            qui = neutra(g, casa) if neutro else citta_di[casa]
            for k in (casa, ospite):
                prima, sede = ultima.get(k, (None, None))
                riposo = None if prima is None else giorno - prima
                esito[k][g] = Tappa(g, giorno, riposo, tratta(citta_di[k], sede, qui, riposo), None if neutro else casa)
                ultima[k] = giorno, qui
    return esito


def peso(tappa):
    """LEG287, LEG288: i punti di forza che la squadra perde in una gara per il poco riposo e per il viaggio."""
    if tappa is None or tappa.riposo is None:
        return 0.0
    viaggio = min(VIAGGIO_MASSIMO, VIAGGIO * tappa.km / 1000.0) if tappa.riposo <= VIAGGIO_GIORNI else 0.0
    return (GAMBE if tappa.riposo == 1 else 0.0) + viaggio

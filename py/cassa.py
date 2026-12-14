"""Cassa dei club (SPECIFICA, sezione 4, «Contratti, tetto ingaggi e cassa»; LEG090). Ripreso da cassa.py del calcio,
senza variabili globali (DEC10): entrata, massimo e scala dipendono dal modo del tetto e arrivano come Parametri.

- Ogni estate tutti i club ricevono la stessa entrata; quello che non si spende resta fino al massimo. La cassa non
  va sotto zero ed è separata dal tetto ingaggi: paga tecnico e staff, la tassa di lusso e i crediti degli scambi.
- Gli stipendi della stagione di tecnico e staff si pagano tutti insieme a inizio stagione; chi arriva a stagione
  iniziata paga metà stipendio. Uscita prima della scadenza: metà delle stagioni non ancora pagate.
- disponibile(s): quello che il club può spendere senza mancare gli stipendi della stagione in arrivo.
- I prezzi in crediti sono tarati su un'entrata di 6,5: con una cassa più grande (tetto Largo o nessun tetto) ogni
  credito vale SCALA volte meno.

Modulo foglia: non importa nessun altro modulo del progetto. Un club ha cassa, pagata e movimenti; tecnico e staff
hanno un contratto (contratti.Contratto) con stipendio e anni.
"""
from dataclasses import dataclass

ENTRATA = 7.5            # crediti a ogni club ogni estate
MASSIMO = 15.0           # la cassa non supera questo valore all'arrivo dell'entrata
ENTRATA_PREZZI = 6.5     # entrata su cui sono tarati i prezzi in crediti
VOLTE = {"Largo": 3.0, "Nessuno": 4.0}   # entrata e massimo più grandi con questi modi del tetto (gli altri 1)
PREZZO_TECNICO = 2.0     # LEG091: punti di indice del tecnico che il computer vuole per ogni credito di stipendio
PREZZO_STAFF = 6.0       # lo stesso per lo staff
VALORE_CREDITO = 0.3     # LEG093: punti di forza per credito negli scambi, con la cassa a metà del massimo
EPS = 1e-9


@dataclass(frozen=True)
class Parametri:
    entrata: float
    massimo: float
    scala: float


def parametri(modo):
    volte = VOLTE.get(modo, 1.0)
    return Parametri(entrata=ENTRATA * volte, massimo=MASSIMO * volte, scala=ENTRATA * volte / ENTRATA_PREZZI)


def persone(s):
    """Tecnico e staff sotto contratto con il club."""
    elenco = [s.tecnico] if s.tecnico is not None else []
    return elenco + list(s.staff.values())


def stipendi_annui(s):
    """Stipendi di una stagione di tecnico e staff sotto contratto, pagati o no."""
    return sum(x.contratto.stipendio for x in persone(s) if x.contratto is not None)


def impegni(s):
    """Stipendi della stagione in arrivo non ancora pagati."""
    if s.pagata:
        return 0.0
    return sum(x.contratto.stipendio for x in persone(s) if x.contratto is not None and x.contratto.anni > 0)


def disponibile(s):
    """Quanto il club può spendere ora senza mancare gli stipendi della stagione."""
    return max(0.0, s.cassa - impegni(s))


def muovi(s, importo, voce):
    """importo positivo: entra; negativo: esce. voce: descrizione per i movimenti della stagione."""
    s.cassa = round(s.cassa + importo, 2)
    s.movimenti.append((voce, round(importo, 2)))


def inizia(squadre, par):
    """A inizio carriera: un'entrata a ogni club, stagione ancora da pagare."""
    for s in squadre:
        s.cassa, s.pagata, s.movimenti = 0.0, False, []
        muovi(s, par.entrata, "Entrata")


def entrata(squadre, par):
    """Estate (passo 12): entrata fino al massimo, stagione nuova da pagare. Chi è sopra il massimo per i crediti
    ricevuti negli scambi non riceve niente, ma non perde niente."""
    for s in squadre:
        s.movimenti = []
        nuova = max(s.cassa, min(par.massimo, s.cassa + par.entrata))
        muovi(s, nuova - s.cassa, "Entrata" if nuova - s.cassa >= par.entrata - EPS else "Entrata (fino al massimo)")
        s.pagata = False


def paga(s):
    """Inizio stagione: il club paga gli stipendi della stagione di tecnico e staff."""
    if not s.pagata:
        totale = impegni(s)
        if totale:
            muovi(s, -min(totale, s.cassa), "Stipendi di tecnico e staff")
        s.pagata = True


def paga_tassa(s, importo):
    """LEG086: la tassa di lusso; se la cassa non basta va a zero. Restituisce i crediti che mancano."""
    pagati = min(importo, s.cassa)
    if importo > 0:
        muovi(s, -pagati, "Tassa di lusso")
    return round(importo - pagati, 2)


def costo_firma(s, stipendio):
    """Quanto costa subito un nuovo contratto: nulla in estate (si paga a inizio stagione), metà a stagione iniziata."""
    return 0.5 * stipendio if s.pagata else stipendio


def accessibile(s, stipendio, gia=0.0):
    """Il club può firmare un contratto con questo stipendio. gia: stipendio di chi lascia il posto, già contato negli
    impegni."""
    return costo_firma(s, stipendio) <= disponibile(s) + gia + EPS


def firma(s, stipendio, voce):
    """Contratto nuovo: a stagione già pagata il club paga subito metà stipendio."""
    if s.pagata and stipendio > 0:
        muovi(s, -0.5 * stipendio, voce)


def costo_uscita(s, k):
    """Metà degli stipendi non ancora pagati del contratto k."""
    if k is None:
        return 0.0
    da_pagare = max(0, k.anni - (1 if s.pagata else 0))
    return round(0.5 * da_pagare * k.stipendio, 2)


def puo_sostituire(s, vecchio, stipendio_nuovo):
    """Il club può prendere un nuovo contratto da stipendio_nuovo al posto del contratto «vecchio» (o di nessuno):
    uscita anticipata più costo del nuovo entro il disponibile, contando che lo stipendio del vecchio non è più da
    pagare."""
    libera = disponibile(s)
    costo = costo_firma(s, stipendio_nuovo)
    if vecchio is not None:
        costo += costo_uscita(s, vecchio)
        if not s.pagata and vecchio.anni > 0:
            libera += vecchio.stipendio
    return costo <= libera + EPS


def esci(s, k, voce):
    """Uscita prima della scadenza: il club paga la metà degli stipendi che restano."""
    costo = costo_uscita(s, k)
    if costo > 0:
        muovi(s, -costo, voce)


def peso_credito(s, par):
    """Quanto pesa un credito per il club: 1,5 con la cassa vuota, 0,5 con la cassa piena, diviso la scala."""
    return (1.5 - min(1.0, disponibile(s) / par.massimo)) / par.scala


def valore_credito(s, par):
    """LEG093: punti di forza per credito negli scambi."""
    return VALORE_CREDITO * peso_credito(s, par)

"""Provini prima del draft (DEC113; SPECIFICA, sezione 4, «Provini prima del draft»; LEG263-LEG264).

Tra la lotteria e il draft ogni club, anche quelli del computer, invita fino a 6 giovani della classe. Un giovane che si
aspetta di essere scelto molto prima della prima scelta del club non viene. Il provino dà conoscenza e un rapporto sullo
sviluppo, come un incarico del capo osservatore: la stima, BOOM e BUST diventano più precisi.

- LEG263: chi viene, chi sceglie gli inviti;
- LEG264: che cosa si impara.

Niente caso (DEC32): chi viene dipende solo dall'ordine del draft e dalla fama dei giovani.
"""
from dataclasses import dataclass, field

import club
import conoscenza as cn
import staff as sf

INVITI = 6                     # LEG263: provini per club
MARGINE = 3                    # un giovane viene se è previsto al massimo un terzo dei club prima della prima scelta
PUNTI = 40                     # LEG264: conoscenza di un provino, × resa della valutazione attuale


@dataclass
class Provini:
    """I provini di un'estate: per ogni club i giovani visti, e quello che l'utente ne sapeva prima."""
    inviti: dict = field(default_factory=dict)     # numero del club → id, nell'ordine
    prima: dict = field(default_factory=dict)      # id → (stima, deviazione, BOOM, BUST) dell'utente prima del provino
    fatti: bool = False


def prime_scelte(d):
    """Il numero della prima scelta di ogni club che ne ha: {club: numero}."""
    esito = {}
    for numero, (_, _, chi) in enumerate(d.turni, start=1):
        esito.setdefault(chi, numero)
    return esito


def posti_previsti(classe):
    """LEG263: a che numero ci si aspetta che venga scelto ogni giovane, dalla stima pubblica: {id: posto}."""
    return {g.id: k for k, g in enumerate(sorted(classe, key=lambda g: (-cn.chiave_pubblica(g), g.id)), start=1)}


def soglia(d, numero, squadre):
    """LEG263: il primo posto previsto che accetta l'invito del club: la sua prima scelta meno un terzo dei club. Chi
    non ha scelte invita come se scegliesse dopo tutti."""
    return max(1, prime_scelte(d).get(numero, len(d.turni) + 1) - squadre // MARGINE)


def interesse(s, g):
    """Quanto il club è interessato a un giovane, con la sua stima (come club.stima, senza toccare il caso)."""
    anni = s.direttore.orizzonte if s.direttore is not None else 1
    return g.proiezione(anni) + s.conoscenza.vista(g) + club.potenziale_atteso(s, g)


def dello_staff(s, classe, posti, dal, gia=()):
    """LEG263: gli inviti che il capo osservatore aggiunge a quelli già scelti (gia: id), fino a 6: i più interessanti
    tra chi accetta e si conosce meno di 80."""
    vengono = [g for g in classe if posti[g.id] >= dal and g.id not in gia]
    return cn.da_osservare(s.conoscenza, vengono, lambda g: interesse(s, g), max(0, INVITI - len(gia)))


def provino(s, g):
    """LEG264: il club vede g da vicino. L'area di specialità non conta: è il giovane che viene."""
    punti = PUNTI * cn.resa(sf.valore(s, sf.OSSERVATORE, "attuale"))
    s.conoscenza.osserva(g, punti, sviluppo=sf.valore(s, sf.OSSERVATORE, "sviluppo"))

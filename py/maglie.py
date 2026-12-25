"""Dopo la fase 13: i numeri di maglia (DEC110, LEG245).

- Ogni giocatore ha i suoi numeri, dal più suo: quelli veri del catalogo (strumenti/maglie.py) o, per chi non ne ha e per
  gli inventati, numeri estratti una volta per tutte secondo il ruolo, dal seme della carriera e dal suo id.
- Quando arriva in un club riprende il numero che aveva lì, se ci torna; altrimenti prende il primo dei suoi libero: non lo
  porta un compagno e il club non l'ha ritirato (LEG155). Lo tiene finché resta nel club.
- Chi porta già un numero che il club ritira lo tiene.

I numeri sono testi, perché «00» e «0» sono due numeri diversi. Servono solo a mostrare la canotta: niente nel gioco dipende
da loro e il caso della lega non cambia. Usa solo costanti.py."""
import itertools
import random

import costanti as c

# quanto sono comuni i numeri per ruolo, a gruppi (da, a): i pesi vengono dai numeri veri del catalogo
GRUPPI = ((0, 9), (10, 15), (16, 19), (20, 25), (26, 29), (30, 35), (36, 39), (40, 45), (46, 49), (50, 55), (56, 99))
PESI = {c.GUARDIA: (40.8, 22.5, 4.8, 17.1, 1.6, 7.0, 0.3, 3.1, 0.0, 1.7, 1.1),
        c.ALA: (24.0, 17.8, 6.7, 17.5, 2.1, 14.7, 0.6, 9.8, 0.2, 4.5, 2.0),
        c.CENTRO: (15.8, 16.0, 7.0, 12.4, 3.5, 15.2, 0.6, 14.6, 0.6, 12.2, 2.1)}
ESTRATTI = 3                 # numeri che ha chi non ne ha di veri
TUTTI = tuple(str(n) for n in range(100)) + ("00",)


def estrai(rnd, ruolo):
    da, a = rnd.choices(GRUPPI, weights=PESI[ruolo])[0]
    return str(rnd.randint(da, a))


def suoi(g, veri, seme):
    """LEG245: i numeri del giocatore, dal più suo, e poi tutti gli altri: prima quelli che gli somigliano (le cifre
    scambiate, dieci in più o in meno)."""
    rnd = random.Random(f"{seme}|maglia|{g.id}")
    esito = list(veri.get(g.id, ()))
    if not esito:
        esito = list(dict.fromkeys(estrai(rnd, g.ruolo) for _ in range(ESTRATTI)))
    primo = esito[0]
    simili = [primo[::-1]] if len(primo) == 2 and primo[1] != "0" else []
    simili += [str(int(primo) + k) for k in (10, -10, 20) if 0 <= int(primo) + k <= 55]
    resto = [x for x in TUTTI if x not in esito and x not in simili]
    rnd.shuffle(resto)
    return itertools.chain(esito, simili, (estrai(rnd, g.ruolo) for _ in range(20)), resto)


def nel_club(g, numero, veri, seme):
    """Il numero che il giocatore ha, o aveva, nel club; se non lo si sa (carriere di prima) il più suo."""
    return g.maglie.get(numero) or next(iter(suoi(g, veri, seme)))


def ritirati(giocatori, voci, numero, veri, seme):
    """LEG155: i numeri che il club non dà più. voci: (id, stagione) delle maglie ritirate dal club."""
    return {nel_club(giocatori[i], numero, veri, seme) for i, _ in voci if i in giocatori}


def assegna(s, veri, seme, vietati=()):
    """LEG245: i numeri dei nuovi del club, nell'ordine in cui sono arrivati; chi se n'è andato lascia il suo."""
    in_rosa = {g.id for g in s.tutti}
    s.numeri = {i: n for i, n in s.numeri.items() if i in in_rosa}
    for g in s.tutti:
        if g.id in s.numeri:
            continue
        occupati = set(s.numeri.values()) | set(vietati)
        prima = [g.maglie[s.numero]] if s.numero in g.maglie else []
        n = next(x for x in itertools.chain(prima, suoi(g, veri, seme)) if x not in occupati)
        s.numeri[g.id] = n
        g.maglie = {**{k: x for k, x in g.maglie.items() if k != s.numero}, s.numero: n}   # l'ultimo club sta in fondo


def sistema(lega, ritirate):
    """Le maglie di tutti i club. ritirate: club → [(id, stagione)] (LEG155)."""
    veri, seme = lega.dati.maglie, lega.seme
    for s in lega.squadre:
        if set(s.numeri) != {g.id for g in s.tutti}:
            assegna(s, veri, seme, ritirati(lega.giocatori, ritirate.get(s.numero, ()), s.numero, veri, seme))


def canotta(lega, g):
    """La maglia da mostrare: (club o None, numero, è quella di oggi). Chi non ha un club mostra il suo numero su una
    canotta neutra; chi ha smesso, quella dell'ultimo club."""
    if g.squadra is not None:
        return g.squadra, nel_club(g, g.squadra, lega.dati.maglie, lega.seme), True
    ultimo = next(reversed(g.maglie), None)
    if g.ritirato and ultimo in lega.per_numero:
        return ultimo, g.maglie[ultimo], False
    return None, next(iter(suoi(g, lega.dati.maglie, lega.seme))), False

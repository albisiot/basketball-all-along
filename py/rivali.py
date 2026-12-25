"""Rivalità tra i club ed ex giocatori (DEC114; SPECIFICA, sezione 4, «Rivalità ed ex»; LEG265-LEG267).

- LEG265: la rivalità tra due club, da 0 a 100: un rivale di sempre per club, il resto nasce sul campo (serie dei
  playoff, gare secche) e dalle stelle che passano da un club all'altro, e si raffredda ogni estate;
- LEG266: che cosa cambia in una partita tra rivali: conta un po' di più e muove di più il morale;
- LEG267: chi ritrova il club che l'ha lasciato andare dopo almeno due stagioni vuole dimostrare qualcosa; chi se n'è
  andato da svincolato in casa loro sente i fischi.

Niente caso (DEC32): i rivali di sempre vengono da un'impronta del seme, il resto da quello che succede. Il modulo non sa
niente di lega: riceve numeri di club e giocatori (stagione.py li legge).
"""
from dataclasses import dataclass, field

import spogliatoio as sp

# LEG265: punti di rivalità
STORICA = 35.0                 # tra un club e il suo rivale di sempre
MASSIMO = 100.0
SOGLIE = (30.0, 60.0)          # rivali, rivalità accesa
NOMI = ("", "Rivali", "Rivalità accesa")
SERIE = 15.0                   # una serie dei playoff
SERIE_ALL_ULTIMA = 8.0         # in più se finisce alla gara decisiva
SERIE_FINALE = 10.0            # in più se è la finale
SECCA = {"final_eight": 4.0, "play_in": 5.0, "torneo": 3.0}   # una gara secca, per competizione
SECCA_FINALE = 4.0             # in più se è una finale
STELLA = 10.0                  # una stella che va da un club all'altro da svincolata
STELLA_SOPRA = 10.0            # stella: vale almeno il riferimento della lega più 10
ESTATE = 0.8                   # quota che resta dopo ogni estate
SPARISCE = 1.0                 # sotto si dimentica
# LEG266: partita tra rivali
MORALE = (1.0, 1.5, 2.0)       # quanto pesa la gara sul morale, per livello
# LEG267: ex
CEDUTO, TAGLIATO, SCOPERTO, PARTITO = "ceduto", "tagliato", "scoperto", "partito"
STAGIONI_EX = 2                # stagioni nel club da cui conta
CONTAVA = 5.0                  # vale almeno il riferimento della lega meno 5: era nella rotazione
DURATA_EX = 2                  # stagioni dopo l'addio in cui conta
RIVINCITA = 1.0                # punti di valore contro chi l'ha lasciato andare
FISCHI = -0.5                  # punti di valore in casa di chi ha lasciato lui
PESO_CARATTERE = {"competitivo": 1.4, "passionale": 1.5, "professionista": 0.5}   # gli altri 1


@dataclass
class Memoria:
    """Quello che i club si ricordano: rivali di sempre, punti nati sul campo, scontri diretti, arrivi e addii."""
    storici: dict = field(default_factory=dict)    # club → il suo rivale di sempre
    punti: dict = field(default_factory=dict)      # (a, b) → punti oltre a quelli dei rivali di sempre
    scontri: dict = field(default_factory=dict)    # (a, b) → [gare vinte da a, da b, serie vinte da a, da b]
    arrivi: dict = field(default_factory=dict)     # id → (club, stagione d'arrivo, come ne è uscito o None)
    addii: dict = field(default_factory=dict)      # id → {club: (prima stagione altrove, come)}


def coppia(a, b):
    return (a, b) if a < b else (b, a)


# ---------------------------------------------------------------- rivalità (LEG265)

def prepara(m, seme, numeri):
    """Il rivale di sempre di ogni club che non ne ha ancora uno (all'inizio, e per le squadre nuove)."""
    for k in numeri:
        altri = [x for x in numeri if x != k]
        if k not in m.storici and altri:
            m.storici[k] = min(altri, key=lambda x: sp.impronta(seme, "rivale", *coppia(k, x)))


def storica(m, a, b):
    return STORICA if m.storici.get(a) == b or m.storici.get(b) == a else 0.0


def punti(m, a, b):
    return min(MASSIMO, storica(m, a, b) + m.punti.get(coppia(a, b), 0.0))


def livello(m, a, b):
    """0 niente, 1 rivali, 2 rivalità accesa."""
    p = punti(m, a, b)
    return sum(p >= x for x in SOGLIE)


def di(m, k, numeri):
    """I rivali del club k, dal più sentito: [(altro, punti)]."""
    con = [(x, punti(m, k, x)) for x in numeri if x != k]
    return sorted((x for x in con if x[1] >= SOGLIE[0]), key=lambda x: (-x[1], x[0]))


def scalda(m, a, b, quanto):
    m.punti[coppia(a, b)] = min(MASSIMO - storica(m, a, b), m.punti.get(coppia(a, b), 0.0) + quanto)


def estate(m, vivi, stagione):
    """Una stagione nuova: le rivalità si raffreddano, si dimentica chi non c'è più e gli addii passati."""
    m.punti = {k: v * ESTATE for k, v in m.punti.items() if v * ESTATE >= SPARISCE}
    m.arrivi = {i: x for i, x in m.arrivi.items() if i in vivi}
    addii = {i: {k: x for k, x in per_club.items() if stagione < x[0] + DURATA_EX} for i, per_club in m.addii.items()
             if i in vivi}
    m.addii = {i: x for i, x in addii.items() if x}


def gara(m, casa, ospite, vince_casa, competizione, finale=False):
    """Una gara giocata: gli scontri diretti e, se è secca, la rivalità."""
    a, b = coppia(casa, ospite)
    x = m.scontri.setdefault((a, b), [0, 0, 0, 0])
    x[0 if (casa if vince_casa else ospite) == a else 1] += 1
    if competizione in SECCA:
        scalda(m, a, b, SECCA[competizione] + (SECCA_FINALE if finale else 0.0))


def serie(m, vincente, perdente, all_ultima, finale):
    """Una serie dei playoff finita."""
    a, b = coppia(vincente, perdente)
    m.scontri.setdefault((a, b), [0, 0, 0, 0])[2 if vincente == a else 3] += 1
    scalda(m, a, b, SERIE + (SERIE_ALL_ULTIMA if all_ultima else 0.0) + (SERIE_FINALE if finale else 0.0))


def scontri(m, k, altro):
    """Gli scontri diretti visti dal club k: (gare vinte, perse, serie vinte, perse)."""
    a, b, sa, sb = m.scontri.get(coppia(k, altro), (0, 0, 0, 0))
    return (a, b, sa, sb) if k < altro else (b, a, sb, sa)


# ---------------------------------------------------------------- arrivi, addii ed ex (LEG267)

def aggiorna(m, rose, liberi, quando, riferimento, come=CEDUTO):
    """Dopo ogni cambio di rose: chi è arrivato, chi se n'è andato e come. rose: [(club, giocatori)]; quando: la stagione
    in corso, o la prossima d'estate; come: perché chi cambia club senza passare dagli svincolati l'ha fatto."""
    for g in liberi:
        x = m.arrivi.get(g.id)
        if x is not None and x[2] is None:
            m.arrivi[g.id] = (x[0], x[1], PARTITO if g.ex_squadra == x[0] else TAGLIATO)
    for k, giocatori in rose:
        for g in giocatori:
            x = m.arrivi.get(g.id)
            if x is None:
                m.arrivi[g.id] = (k, quando, None)
            elif x[0] == k:
                if x[2] is not None:
                    m.arrivi[g.id] = (k, x[1], None)     # è tornato prima di giocare altrove
            else:
                modo = x[2] or come
                if quando - x[1] >= STAGIONI_EX and g.valore >= riferimento - CONTAVA:
                    m.addii.setdefault(g.id, {})[x[0]] = (quando, modo)
                    if modo == PARTITO and g.valore >= riferimento + STELLA_SOPRA:
                        scalda(m, x[0], k, STELLA)
                m.addii.get(g.id, {}).pop(k, None)       # nel club dov'è non è un ex
                m.arrivi[g.id] = (k, quando, None)


def ex(m, gid, altro, stagione):
    """Come il giocatore ha lasciato il club «altro», se conta ancora; None altrimenti."""
    x = m.addii.get(gid, {}).get(altro)
    return x[1] if x is not None and stagione < x[0] + DURATA_EX else None


def bonus(come, in_casa_loro, carattere):
    """LEG267: punti di valore in più o in meno contro il club che ha lasciato."""
    peso = PESO_CARATTERE.get(carattere, 1.0)
    if come is None:
        return 0.0
    if come == PARTITO:
        return FISCHI * peso if in_casa_loro else 0.0
    return RIVINCITA * peso

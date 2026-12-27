"""All-Star Weekend (DEC135; SPECIFICA, sezione 4, «All-Star Weekend»): il venerdì la partita dei giovani, il sabato le
tre gare, la domenica l'All-Star Game (all_star.py).

- Partita dei giovani (LEG289): i 20 migliori fino a 22 anni, con lo stesso voto (LEG176) e le stesse regole dell'All-Star
  Game (LEG177).
- Chi partecipa alle gare (LEG290): i migliori del campionato per quella specialità, ognuno in una gara sola.
- Tiro da tre (LEG291), schiacciate (LEG292) e abilità (LEG293): un primo turno, poi la finale tra i migliori.

Come l'All-Star Game servono solo alla storia e alle notizie: non cambiano niente nella lega e il loro caso è a parte."""
import random

import all_star as asg
import costanti as c

# LEG289: la partita dei giovani
ETA = 22                     # … se non bastano si sale di un anno alla volta
ETA_MASSIMA = 25
RUOLI = {c.GUARDIA: 4, c.ALA: 4, c.CENTRO: 2}   # per squadra: 5 titolari e 5 riserve

# LEG290: le gare, nell'ordine in cui si scelgono i partecipanti
TRE, SCHIACCIATE, ABILITA = "gara_tre", "gara_schiacciate", "gara_abilita"
GARE = (TRE, SCHIACCIATE, ABILITA)
PARTECIPANTI = {TRE: 8, SCHIACCIATE: 4, ABILITA: 8}
FINALISTI = {TRE: 3, SCHIACCIATE: 2, ABILITA: 2}
FINALE = 1                   # posto della finale tra i turni di chi ci arriva

# LEG291: 5 carrelli da 5 palloni (l'ultimo vale 2, e un carrello è tutto da 2) e 2 tiri da lontano da 3: al massimo 40
PALLONI = (1, 1, 1, 1, 2) * 4 + (2,) * 5 + (3,) * 2
TIRO_BASE, TIRO_PER_PUNTO, TIRO_GIORNATA = 0.44, 0.0045, 0.06   # quota di canestri con CAP001 a 60, per punto, il caso
# LEG292: cinque giudici danno da 6 a 10 a ogni schiacciata; due schiacciate per turno
GIUDICI, VOTO_MINIMO, VOTO_MASSIMO = 5, 6, 10
SCHIACCIATE_TURNO = 2
SALTO_ETA, SALTO_PER_ANNO = 24, 0.6      # dopo i 24 anni si salta un po' meno: conta per chi invitare
VOTO_BASE, VOTO_PER_PUNTO, VOTO_DIFFICOLTA, VOTO_CASO, VOTO_GIUDICE = 7.9, 0.04, 0.35, 0.45, 0.35
ERRORE_BASE, ERRORE_PER_PUNTO, ERRORE_DIFFICOLTA, VOTO_ERRORE = 0.10, 0.004, 0.07, 1.1
FIGURE = (("a due mani all'indietro", 0), ("a mulino", 1), ("con il passaggio dal tabellone", 1), ("a 360 gradi", 2),
          ("sopra un compagno", 2), ("passando la palla sotto le gambe", 3), ("dalla linea del tiro libero", 3),
          ("sopra una fila di palloni", 1), ("con il gomito nel ferro", 2), ("a occhi coperti", 2))
# LEG293: il percorso in secondi: palleggio, passaggio nel cerchio, tiro da tre, ripartenza
CAPACITA_PERCORSO = ("CAP014", "CAP016", "CAP017", "CAP035")
SECONDI_BASE, SECONDI_PER_PUNTO, SECONDI_CASO, SECONDI_ERRORE = 29.0, 0.13, 1.2, 1.9
TENTATIVI = 5                # passaggi e tiri sbagliati al massimo, a testa


# ---------------------------------------------------------------- la partita dei giovani (LEG289)

def giovani(stat, giocatori, disponibile):
    """LEG289: i 20 convocati, o None se non ci sono abbastanza giovani."""
    ordine = [i for i in asg.graduatoria(stat, giocatori) if disponibile(giocatori[i])]
    quanti = 2 * sum(RUOLI.values())
    for eta in range(ETA, ETA_MASSIMA + 1):
        scelti = [i for i in ordine if giocatori[i].eta <= eta]
        if len(scelti) >= quanti:
            break
    else:
        return None
    ruoli = {i: giocatori[i].ruolo for i in scelti}
    titolari = asg.per_ruolo(scelti, ruoli, RUOLI)
    riserve = asg.per_ruolo([i for i in scelti if i not in titolari], ruoli, RUOLI)
    return asg.AllStar(titolari + riserve, titolari, {i: giocatori[i].squadra for i in titolari + riserve})


# ---------------------------------------------------------------- le gare (LEG290-LEG293)

def adatti(tipo, ammessi, stat, giocatori, capacita):
    """LEG290: gli ammessi dal più adatto alla gara. Tiro da tre: triple segnate a partita, tra chi tira almeno come la
    media della lega (poi gli altri). Schiacciate: chi schiaccia meglio, meglio se giovane. Abilità: palleggio, regia,
    passaggio e velocità."""
    x = stat.giocatori
    if tipo == TRE:
        tentate = sum(r["t3t"] for r in x.values())
        media = sum(r["t3f"] for r in x.values()) / max(1, tentate)
        return sorted(ammessi, key=lambda i: (x[i]["t3f"] < media * x[i]["t3t"] or not x[i]["t3f"],
                                              -x[i]["t3f"] / x[i]["partite"], i))
    if tipo == SCHIACCIATE:
        return sorted(ammessi, key=lambda i: (SALTO_PER_ANNO * max(0, giocatori[i].eta - SALTO_ETA)
                                              - capacita(i)["CAP009"], i))
    return sorted(ammessi, key=lambda i: (-percorso(capacita(i)), i))


def percorso(capacita):
    return sum(capacita[k] for k in CAPACITA_PERCORSO) / len(CAPACITA_PERCORSO)


def quota_tiro(capacita, rnd):
    """La quota di canestri di una serie di tiri piazzati, con la giornata buona o cattiva."""
    return min(0.9, max(0.25, TIRO_BASE + TIRO_PER_PUNTO * (capacita["CAP001"] - 60) + rnd.gauss(0, TIRO_GIORNATA)))


def tira(capacita, rnd):
    """LEG291: un giro di 27 tiri: (punti, None)."""
    quota = quota_tiro(capacita, rnd)
    return sum(valore for valore in PALLONI if rnd.random() < quota), None


def schiaccia(capacita, rnd, figure, quante=SCHIACCIATE_TURNO):
    """LEG292: un turno: (somma dei voti, [[figura, voto]]); figure: quelle che non ha ancora fatto."""
    fatte = []
    for _ in range(quante):
        if not figure:
            figure.extend(FIGURE)
        nome, difficile = figure.pop(rnd.randrange(len(figure)))
        salto = capacita["CAP009"] - 80
        voto = VOTO_BASE + VOTO_PER_PUNTO * salto + VOTO_DIFFICOLTA * difficile + rnd.gauss(0, VOTO_CASO)
        if rnd.random() < ERRORE_BASE - ERRORE_PER_PUNTO * salto + ERRORE_DIFFICOLTA * difficile:
            voto -= VOTO_ERRORE       # riesce solo al secondo tentativo
        giudici = [min(VOTO_MASSIMO, max(VOTO_MINIMO, round(voto + rnd.gauss(0, VOTO_GIUDICE)))) for _ in range(GIUDICI)]
        fatte.append([nome, sum(giudici)])
    return sum(v for _, v in fatte), fatte


def corri(capacita, rnd):
    """LEG293: un percorso: (secondi, None)."""
    secondi = SECONDI_BASE - SECONDI_PER_PUNTO * (percorso(capacita) - 70) + rnd.gauss(0, SECONDI_CASO)
    for quota in (0.45 + 0.005 * (capacita["CAP017"] - 60), quota_tiro(capacita, rnd)):   # il passaggio e la tripla
        for _ in range(TENTATIVI):
            if rnd.random() < quota:
                break
            secondi += SECONDI_ERRORE
    return round(max(20.0, secondi), 1), None


def disputa(chi, prova, finalisti, segno):
    """Primo turno per tutti, poi la finale tra i migliori; segno: 1 se vince chi fa di più, −1 se chi fa di meno. A pari
    merito nel primo turno passa chi è stato scelto prima; chi è pari in testa alla finale la ripete finché resta uno
    solo. prova(id, turno) → (punti, dettaglio). Restituisce le righe dal primo all'ultimo: {id, turni: [{punti, prove}]}."""
    turni = {i: [] for i in chi}

    def giro(quali, turno):
        for i in quali:
            punti, prove = prova(i, turno)
            turni[i].append({"punti": punti, "prove": prove})
        return sorted(quali, key=lambda i: -segno * turni[i][-1]["punti"])

    primo = giro(chi, 0)
    finale = giro(primo[:finalisti], FINALE)
    turno = FINALE
    while len(pari := [i for i in finale if turni[i][-1]["punti"] == turni[finale[0]][-1]["punti"]
                       and len(turni[i]) == turno + 1]) > 1:
        turno += 1
        finale = giro(pari, turno) + [i for i in finale if i not in pari]
    return [{"id": i, "turni": turni[i]} for i in finale + primo[finalisti:]]


def gara(tipo, chi, capacita, rnd):
    """Una gara del sabato, con i partecipanti già scelti: {tipo, righe}; vince la prima riga."""
    if tipo == SCHIACCIATE:
        figure = {i: list(FIGURE) for i in chi}

        def prova(i, turno):
            return schiaccia(capacita(i), rnd, figure[i], SCHIACCIATE_TURNO if turno <= FINALE else 1)
    else:
        def prova(i, _):
            return (tira if tipo == TRE else corri)(capacita(i), rnd)
    return {"tipo": tipo, "righe": disputa(chi, prova, FINALISTI[tipo], -1 if tipo == ABILITA else 1)}


def gare(stat, giocatori, disponibile, formule, seme):
    """LEG290: le tre gare, con chi sta bene e ha giocato almeno il 60% delle partite; ognuno ne fa una sola."""
    memoria = {}

    def capacita(i):
        if i not in memoria:
            memoria[i] = giocatori[i].capacita_attuali(formule)
        return memoria[i]

    restano = [i for i in asg.graduatoria(stat, giocatori) if disponibile(giocatori[i])]
    esito = []
    for tipo in GARE:
        chi = adatti(tipo, restano, stat, giocatori, capacita)[:PARTECIPANTI[tipo]]
        if len(chi) < PARTECIPANTI[tipo]:
            continue
        restano = [i for i in restano if i not in chi]
        g = gara(tipo, chi, capacita, random.Random(f"{seme}|{tipo}"))
        for r in g["righe"]:
            r["club"] = giocatori[r["id"]].squadra
        esito.append(g)
    return esito

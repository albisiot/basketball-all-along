"""Summer League (DEC86; SPECIFICA, sezione 4, «Summer League»): subito dopo il draft, prima degli scambi estivi e
degli svincolati, un torneo per i giovani e per chi vale poco.

- Chi partecipa (LEG198): chi ha meno di 23 anni oppure una stima pubblica sotto 70, e i giocatori appena scelti al
  draft; al massimo tre partecipazioni in carriera. Ogni club ne manda fino a 10: i suoi, poi svincolati invitati solo
  per il torneo.
- Torneo (LEG199): 4 partite per squadra, le prime quattro in semifinale, finale, MVP. Gli infortuni sono veri, con
  metà del rischio di una partita normale.
- L'utente (DEC87) sceglie chi mandare, chi invitare per primo (LEG203) e chi far giocare di più.
- Giocare bene (LEG200): la valutazione su 36 minuti confrontata con quella attesa per il valore del giocatore, dentro
  il suo ruolo; servono almeno 3 partite.
- Premi (LEG201): qualche punto al valore o al potenziale, più probabile per chi gioca meglio, mai certo.
- Prelazione (LEG202): il club che ha invitato uno svincolato può pareggiare le offerte degli altri (mercato.py).

Il caso del torneo è suo (un seme dalla carriera e dalla stagione), come per l'All-Star Game.
"""
import math
import statistics
from dataclasses import dataclass, field

import club
import conoscenza as cn
import costanti as c
import formazione as fm
import partita as pt
import salute as sl
import statistiche as sts
import tattica as tt

# LEG198: chi partecipa
ETA_GIOVANE = 23                   # sotto quest'età si partecipa sempre
SOGLIA_STIMA = 70.0                # gli altri solo con la stima pubblica sotto questo valore
SOGLIA_INVITO = 75.0               # uno svincolato giovane che vale almeno tanto non accetta l'invito
PARTECIPAZIONI = 3                 # al massimo in carriera
CONVOCATI = 10
PROPRI_COMPUTER = 8                # il computer tiene almeno due posti per gli svincolati
ETA_COMPUTER = 27                  # e tra i non giovani manda e invita chi ha al massimo quest'età
MINIMO_RUOLI = {c.GUARDIA: 3, c.ALA: 3, c.CENTRO: 2}   # gli invitati coprono prima i ruoli che mancano
# LEG199: torneo
GARE = 4
ULTIMI_TURNI = ("semifinali", "finale")
GIRONE = "girone"
RISCHIO_INFORTUNI = 0.5            # rispetto a una partita normale
# LEG203 (DEC87): le scelte dell'utente
SUMMER = "summer"                  # la sua rotazione del torneo, accanto a tattica.ROTAZIONI
RICHIESTI = 15                     # svincolati al massimo nella lista dei suoi inviti, riserve comprese
# LEG200: rendimento
GARE_MINIME = 3
MINUTI_PIENI = 96.0                # sotto, il rendimento pesa meno: × radice(minuti / 96)
GRUPPO_MINIMO = 8                  # con meno giocatori in un ruolo il confronto è con tutti
RENDIMENTO_MASSIMO = 2.5
# LEG201: premi a estate in una lega di riferimento, in proporzione al numero di club
CLUB_RIFERIMENTO = 24
VALORE, POTENZIALE = "valore", "potenziale"
PREMI = {VALORE: 6.0, POTENZIALE: 9.0}
PESO_RENDIMENTO = 1.2              # probabilità in proporzione a exp(1,2 × rendimento), solo sopra zero
PROBABILITA_MASSIMA = 0.8          # neanche il migliore ha il premio sicuro
ETA_PREMIO_POTENZIALE = 25         # dopo non resterebbe il tempo di arrivarci
NORMALE, MEDIO, RARO = "normale", "medio", "raro"
PUNTI = {VALORE: {NORMALE: (1, 3), MEDIO: (4, 6), RARO: (7, 9)},
         POTENZIALE: {NORMALE: (1, 4), MEDIO: (5, 8), RARO: (9, 10)}}
# premio medio e raro: (rendimento minimo, probabilità)
SOGLIE = {VALORE: {RARO: (1.5, 0.075), MEDIO: (0.75, 0.20)}, POTENZIALE: {RARO: (1.5, 0.023), MEDIO: (0.75, 0.25)}}


@dataclass
class SummerLeague:
    """Il torneo di un'estate."""
    convocati: dict                                   # numero del club → id
    invitati: dict = field(default_factory=dict)      # id dello svincolato → numero del club che lo ha invitato
    turni: list = field(default_factory=list)         # giornate del girone: elenchi di (club, club)
    partite: list = field(default_factory=list)       # {turno, giornata, casa, ospite, punti, supplementari} e, nelle
                                                      #  carriere con l'utente, il dettaglio per l'app (stagione.dettaglio)
    stat: sts.Statistiche = field(default_factory=sts.Statistiche)
    indicazioni: dict = field(default_factory=dict)   # numero del club → tattica.Indicazioni
    classifica: list = field(default_factory=list)
    campione: int | None = None
    mvp: str | None = None
    rendimenti: dict = field(default_factory=dict)
    premi: list = field(default_factory=list)         # {id, club, tipo, livello, punti}
    infortuni: list = field(default_factory=list)     # (club, id, gravità, tipo, descrizione, partite)
    finita: bool = False
    confermata: bool = False                          # inviti fatti: da qui i convocati non cambiano più
    richiesti: list = field(default_factory=list)     # LEG203: gli svincolati voluti dall'utente, dal preferito


# ---------------------------------------------------------------- chi partecipa (LEG198)

def idoneo(g, scelti=frozenset()):
    """LEG198: può giocare la Summer League. scelti: gli id del draft appena finito."""
    return (not g.ritirato and g.summer < PARTECIPAZIONI and sl.disponibile(g, squalifiche=False)
            and (g.id in scelti or g.eta < ETA_GIOVANE or cn.pubblico(g) < SOGLIA_STIMA))


def invitabile(g):
    """LEG198: lo svincolato accetta un invito; non un restricted, che ha ancora il suo club (LEG284)."""
    return g.squadra is None and g.pareggio is None and idoneo(g) and cn.pubblico(g) < SOGLIA_INVITO


def propri(s, scelti):
    """Chi manda il computer tra i suoi: le scelte del draft e i giovani, poi gli altri fino a 27 anni, prima chi vale
    di più; restano a casa i titolari della stagione finita."""
    ammessi = [g for g in s.rosa if idoneo(g, scelti) and (g.id in scelti or g.minutaggio != c.TITOLARE)
               and (g.id in scelti or g.eta <= ETA_COMPUTER)]
    ammessi.sort(key=lambda g: (g.id not in scelti, g.eta >= ETA_GIOVANE, -club.stima_pubblica(g), g.id))
    return ammessi[:PROPRI_COMPUTER]


def invita(convocati, liberi, giocatori, richiesti=None, esclusi=None):
    """Gli inviti, a giro tra i club nell'ordine di convocati (il primo sceglie per primo): il migliore per stima
    pubblica tra i ruoli che mancano di più, poi il migliore di tutti. richiesti: club → svincolati che vuole, dal
    preferito (LEG203): al suo turno invita il primo ancora libero, e quando sono finiti si va avanti come per gli
    altri. esclusi: club → id di chi ha tagliato, che non può invitare (LEG268). Restituisce {id: club}."""
    ordine = sorted((g for g in liberi if invitabile(g)),
                    key=lambda g: (g.eta > ETA_COMPUTER, -club.stima_pubblica(g), g.id))
    per_ruolo = {r: [g for g in ordine if g.ruolo == r] for r in c.RUOLI}
    invitati = {}
    while True:
        fatto = False
        for numero, ids in convocati.items():
            if len(ids) >= CONVOCATI:
                continue
            voluto = next((giocatori[i] for i in (richiesti or {}).get(numero, ()) if i not in invitati), None)
            if voluto is not None:
                per_ruolo[voluto.ruolo].remove(voluto)
                ids.append(voluto.id)
                invitati[voluto.id] = numero
                fatto = True
                continue
            no = (esclusi or {}).get(numero, ())
            primo = {r: next((g for g in per_ruolo[r] if g.id not in no), None) for r in c.RUOLI}
            conta = {r: sum(giocatori[i].ruolo == r for i in ids) for r in c.RUOLI}
            mancano = {r: n - conta[r] for r, n in MINIMO_RUOLI.items() if n > conta[r] and primo[r]}
            if mancano:
                ruolo = max(mancano, key=lambda r: (mancano[r], r))
            else:
                possibili = [r for r in c.RUOLI if primo[r]]
                if not possibili:
                    if not any(per_ruolo.values()):
                        return invitati
                    continue   # restano solo giocatori che questo club ha tagliato
                ruolo = min(possibili, key=lambda r: ordine.index(primo[r]))
            g = primo[ruolo]
            per_ruolo[ruolo].remove(g)
            ids.append(g.id)
            invitati[g.id] = numero
            fatto = True
        if not fatto:
            return invitati


# ---------------------------------------------------------------- torneo (LEG199)

def accoppia(numeri, rnd):
    """LEG199: le giornate del girone: 4 partite per squadra contro 4 avversarie diverse, al massimo una al giorno."""
    ordine = list(numeri)
    rnd.shuffle(ordine)
    n = len(ordine)
    if n % 2 == 0:
        turni = []
        for _ in range(GARE):
            turni.append([(ordine[k], ordine[n - 1 - k]) for k in range(n // 2)])
            ordine = [ordine[0], ordine[-1], *ordine[1:-1]]
        return turni
    coppie = [(ordine[k], ordine[(k + passo) % n]) for passo in range(1, GARE // 2 + 1) for k in range(n)]
    turni = []
    while coppie:   # con le squadre dispari qualcuno riposa e serve qualche giornata in più
        turno, dentro = [], set()
        for a, b in list(coppie):
            if a not in dentro and b not in dentro:
                turno.append((a, b))
                dentro |= {a, b}
                coppie.remove((a, b))
        turni.append(turno)
    return turni


def prossimo_turno(t):
    """(nome del turno, partite) ancora da giocare, o None se il torneo è finito."""
    fatti = [p["turno"] for p in t.partite]
    giocati = max((p["giornata"] for p in t.partite), default=0)
    if giocati < len(t.turni):
        return GIRONE, t.turni[giocati]
    if ULTIMI_TURNI[0] not in fatti:
        a, b, x, y = t.classifica[:4]
        return ULTIMI_TURNI[0], [(a, y), (b, x)]
    if ULTIMI_TURNI[1] not in fatti:
        return ULTIMI_TURNI[1], [tuple(vincente(p) for p in t.partite if p["turno"] == ULTIMI_TURNI[0])]
    return None


def vincente(p):
    return p["casa"] if p["punti"][0] > p["punti"][1] else p["ospite"]


def ordina(t):
    """La classifica del girone: vittorie, differenza punti, punti fatti, numero del club."""
    righe = {n: [0, 0, 0] for n in t.convocati}
    for p in t.partite:
        if p["turno"] == GIRONE:
            for n, fatti, subiti in ((p["casa"], *p["punti"]), (p["ospite"], *reversed(p["punti"]))):
                r = righe[n]
                r[0] += fatti > subiti
                r[1] += fatti - subiti
                r[2] += fatti
    return sorted(righe, key=lambda n: (*(-x for x in righe[n]), n))


def schiera(nome, rosa, tecnico, dati, prevenzione, indicazioni=None):
    """La formazione: tutti riposati, il rischio di infortunio è metà di quello del giocatore (LEG055, LEG199)."""
    f = fm.prepara(nome, rosa, tecnico, dati, tt.POCO, 0.0, indicazioni)
    per_id = {g.id: g for g in rosa}
    for x in f.giocatori:
        x.rischio = RISCHIO_INFORTUNI * sl.suscettibilita(per_id[x.id])
    f.prevenzione = prevenzione
    return f


def sani(t, numero, giocatori):
    """I convocati del club che possono giocare; se sono meno di 5 (quasi impossibile) rientrano i meno gravi."""
    rosa = [giocatori[i] for i in t.convocati[numero]]
    pronti = [g for g in rosa if g.salute.fuori == 0]
    return pronti if len(pronti) >= c.IN_CAMPO else sorted(rosa, key=lambda g: (g.salute.fuori, g.id))[:c.IN_CAMPO]


def gioca_turno(t, giocatori, panchine, dati, rnd):
    """Gioca il prossimo turno. panchine: numero → (nome, tecnico, prevenzione, riabilitazione, diagnosi).
    Restituisce gli esiti del motore, nell'ordine delle partite."""
    turno, coppie = prossimo_turno(t)
    giornata = max((p["giornata"] for p in t.partite), default=0) + 1
    esiti = []
    for casa, ospite in coppie:
        formazioni = []
        for n in (casa, ospite):
            nome, tecnico, prevenzione, _, _ = panchine[n]
            formazioni.append(schiera(nome, sani(t, n, giocatori), tecnico, dati, prevenzione, t.indicazioni.get(n)))
        esito = pt.gioca_partita(*formazioni, rnd.getrandbits(32), neutro=True)
        sts.registra(t.stat, esito, casa, ospite)
        t.partite.append({"turno": turno, "giornata": giornata, "casa": casa, "ospite": ospite,
                          "punti": tuple(esito.punti), "supplementari": esito.supplementari})
        for n, tabellino in zip((casa, ospite), esito.tabellino):
            for i in t.convocati[n]:
                g = giocatori[i]
                if i in tabellino and tabellino[i]["infortunio"]:
                    t.infortuni.append((n, i) + sl.nuovo_infortunio(g, rnd, *panchine[n][3:]))
                elif g.salute.fuori > 0:
                    g.salute.fuori -= 1
        esiti.append(esito)
    if turno == GIRONE and giornata == len(t.turni):
        t.classifica = ordina(t)
    elif turno == ULTIMI_TURNI[1]:
        t.campione = vincente(t.partite[-1])
    return esiti


# ---------------------------------------------------------------- giocare bene (LEG200)

def scarti(gruppo):
    """[(id, scarto standardizzato)] dalla retta valutazione su 36 minuti ~ valore. gruppo: [(id, valutazione, valore,
    minuti)]."""
    mx = statistics.fmean(x[2] for x in gruppo)
    my = statistics.fmean(x[1] for x in gruppo)
    sxx = sum((x[2] - mx) ** 2 for x in gruppo)
    b = sum((x[2] - mx) * (x[1] - my) for x in gruppo) / sxx if sxx > 1e-9 else 0.0
    residui = [(i, (v - my - b * (g - mx)) * math.sqrt(min(1.0, m / MINUTI_PIENI))) for i, v, g, m in gruppo]
    sd = math.sqrt(statistics.fmean(r * r for _, r in residui)) or 1.0
    return [(i, max(-RENDIMENTO_MASSIMO, min(RENDIMENTO_MASSIMO, r / sd))) for i, r in residui]


def calcola_rendimenti(stat, giocatori):
    """LEG200: {id: rendimento} di chi ha giocato almeno 3 partite."""
    righe = [(i, 36.0 * x["valutazione"] / x["minuti"], giocatori[i].valore, x["minuti"])
             for i, x in stat.giocatori.items() if x["partite"] >= GARE_MINIME and x["minuti"] > 0]
    gruppi = [[r for r in righe if giocatori[r[0]].ruolo == ruolo] for ruolo in c.RUOLI]
    if any(len(g) < GRUPPO_MINIMO for g in gruppi):
        gruppi = [righe]
    return dict(x for g in gruppi if g for x in scarti(g))


def migliore(t):
    """LEG199: l'MVP: la valutazione media più alta tra chi ha giocato almeno 3 partite ed è arrivato in finale."""
    finale = t.partite[-1]
    ammessi = [i for i, x in t.stat.giocatori.items()
               if x["partite"] >= GARE_MINIME and x["squadra"] in (finale["casa"], finale["ospite"])]
    return max(ammessi, key=lambda i: (sts.per_partita(t.stat.giocatori[i], "valutazione"), i), default=None)


# ---------------------------------------------------------------- premi (LEG201)

def probabilita(rendimenti, quanti):
    """La probabilità di ognuno, in proporzione a exp(1,2 × rendimento) per chi è sopra zero, così che la somma sia
    quanti; nessuno sopra 0,8 (quello che avanza va agli altri)."""
    pesi = {i: math.exp(PESO_RENDIMENTO * z) for i, z in rendimenti.items() if z > 0}
    pieni = set()
    while True:
        resto = quanti - PROBABILITA_MASSIMA * len(pieni)
        somma = sum(p for i, p in pesi.items() if i not in pieni)
        if resto <= 0 or somma <= 0:
            return dict.fromkeys(pieni, PROBABILITA_MASSIMA)
        nuovi = {i for i, p in pesi.items() if i not in pieni and resto * p / somma > PROBABILITA_MASSIMA}
        if not nuovi:
            return {i: PROBABILITA_MASSIMA if i in pieni else resto * p / somma for i, p in pesi.items()}
        pieni |= nuovi


def livello_premio(tipo, z, gia, rnd):
    """LEG201: normale, medio o raro: medio e raro solo a chi ha giocato molto bene, e una volta sola in carriera
    (gia)."""
    caso, base = rnd.random(), 0.0
    if gia:
        return NORMALE
    for livello, (soglia, p) in SOGLIE[tipo].items():
        if z >= soglia:
            if caso < base + p:
                return livello
            base += p
    return NORMALE


def assegna_premi(rendimenti, giocatori, squadre, rnd):
    """LEG201: estrae e applica i premi: prima quelli al potenziale, poi quelli al valore; uno a testa per estate.
    Restituisce [(id, tipo, livello, punti)], dal più alto."""
    premi, presi = [], set()
    ordine = sorted(rendimenti)
    for tipo in (POTENZIALE, VALORE):
        ammessi = {i: rendimenti[i] for i in ordine if i not in presi and (
            tipo == VALORE or giocatori[i].potenziale is not None and giocatori[i].eta <= ETA_PREMIO_POTENZIALE)}
        p = probabilita(ammessi, PREMI[tipo] * squadre / CLUB_RIFERIMENTO)
        for i in ammessi:
            if rnd.random() >= p.get(i, 0.0):
                continue
            g = giocatori[i]
            livello = livello_premio(tipo, rendimenti[i], g.premio_summer, rnd)
            punti = rnd.randint(*PUNTI[tipo][livello])
            g.premio_summer = g.premio_summer or livello != NORMALE
            (g.migliora if tipo == VALORE else g.alza_potenziale)(punti)
            presi.add(i)
            premi.append((i, tipo, livello, punti))
    return sorted(premi, key=lambda x: (-x[3], x[0]))

"""All-Star Game e premi durante la stagione (DEC76; SPECIFICA, sezione 4, «All-Star Game e premi durante la stagione»).

- Voto (LEG176): valutazione media × (0,75 + metà della quota di vittorie della squadra), nello stesso periodo. Con il
  voto si scelgono i convocati e il giocatore della settimana e del mese.
- Convocati (LEG176): a metà regular season 24 giocatori, 10 titolari (4 guardie, 4 ali, 2 centri) e 14 riserve
  (4, 4, 2 e i 4 migliori tra gli altri). Chi è infortunato il giorno della partita resta All-Star, ma lo sostituisce
  il primo escluso del suo ruolo.
- Partita (LEG177): i due voti più alti sono i capitani e scelgono le squadre; in panchina i tecnici dei primi due club
  della classifica. Si gioca in campo neutro con il motore partita, a ritmo alto e con poca difesa.
- Giocatore della settimana e del mese (LEG178): dal calendario (LEG156), con le partite di quel periodo. Con le
  conference quelli del mese sono due, uno a Est e uno a Ovest (LEG311).

Servono solo alla storia e alle notizie, come gli altri premi (LEG120): niente energia, infortuni, morale, intesa o
record; il caso della partita è suo (un seme dalla carriera e dalla stagione), così la lega resta la stessa.
"""
import math
import random
from dataclasses import dataclass, field

import calendario as cal
import costanti as c
import formazione as fm
import partita as pt
import statistiche as sts
import tattica as tt

# LEG176: voto e convocati
PESO_VITTORIE = (0.75, 0.5)        # il voto va da 0,75 (nessuna vittoria) a 1,25 (tutte) della valutazione media
TITOLARI = {c.GUARDIA: 4, c.ALA: 4, c.CENTRO: 2}
RISERVE = {c.GUARDIA: 4, c.ALA: 4, c.CENTRO: 2}
RISERVE_LIBERE = 4                 # le ultime riserve: i migliori tra gli altri, di qualsiasi ruolo
# LEG177: la partita
MINUTI_TITOLARI = 26               # a testa; il resto alle riserve
RITMO = 0.95                       # durata dei possessi: con la difesa così, circa 160 punti a squadra
DIFESA = 0.85                      # quanto resta delle capacità difensive
CAPACITA_DIFENSIVE = tuple(f"CAP{k:03d}" for k in range(28, 36))
TATTICA = {"DIM01": 100, "DIM02": 75, "DIM09": 0, "DIM11": 0}   # ritmo, tiro da tre, pressione e fisicità della difesa
AGGRESSIVITA = -50                 # tendenza ai falli (TND010) di tutti: circa la metà di una partita normale
SUFFISSI = {"jr", "sr", "ii", "iii", "iv"}
# LEG178: periodi dei premi
SETTIMANA, MESE = "settimana", "mese"
PERIODI = (SETTIMANA, MESE)
GIORNATE_SETTIMANA = 2             # una settimana con meno giornate si unisce alla seguente
UNITI = {10: 11, 4: 3}             # ottobre va con novembre e aprile con marzo


@dataclass
class AllStar:
    """L'All-Star Game di una stagione."""
    convocati: list                                   # id, dal voto più alto: prima i titolari, poi le riserve
    titolari: list                                    # id dei 10 titolari
    club: dict                                        # id → club il giorno della convocazione
    sostituti: dict = field(default_factory=dict)     # id di chi non può giocare → id di chi lo sostituisce
    capitani: list = field(default_factory=list)      # i due capitani, dal voto più alto
    squadre: list = field(default_factory=list)       # due elenchi di id: prima i 5 titolari della partita
    tecnici: list = field(default_factory=list)       # due (nome, club)
    gara: dict | None = None                          # il dettaglio della partita (stagione.dettaglio_gara)
    mvp: str | None = None
    weekend: dict | None = None                       # DEC135: «giovani», un altro AllStar o None, e «gare» (weekend.gare)


# ---------------------------------------------------------------- voto e convocati (LEG176)

def voto(stat, x):
    """LEG176: valutazione media × (0,75 + 0,5 × quota di vittorie della squadra) nelle partite di stat."""
    base, peso = PESO_VITTORIE
    return sts.per_partita(x, "valutazione") * (base + peso * sts.percentuale(stat, x["squadra"]))


def graduatoria(stat, giocatori):
    """Gli id di chi può essere convocato, dal voto più alto: è in un club e ha giocato almeno il 60% delle partite
    della sua squadra (come per i premi, LEG120)."""
    ammessi = {i: x for i, x in sts.concorrenti(stat).items()
               if i in giocatori and giocatori[i].squadra is not None}
    return sorted(ammessi, key=lambda i: (-voto(stat, ammessi[i]), i))


def per_ruolo(ordine, ruoli, posti):
    """I primi di ogni ruolo secondo posti; se in un ruolo non bastano, i posti che restano vanno ai migliori degli
    altri. Nell'ordine del voto."""
    scelti = {i for ruolo, n in posti.items() for i in [x for x in ordine if ruoli[x] == ruolo][:n]}
    mancano = sum(posti.values()) - len(scelti)
    scelti.update([i for i in ordine if i not in scelti][:mancano])
    return [i for i in ordine if i in scelti]


def convoca(stat, giocatori):
    """LEG176: i 24 convocati di metà stagione, o None se non ci sono abbastanza giocatori."""
    ordine = graduatoria(stat, giocatori)
    if len(ordine) < quanti():
        return None
    ruoli = {i: giocatori[i].ruolo for i in ordine}
    titolari = per_ruolo(ordine, ruoli, TITOLARI)
    restano = [i for i in ordine if i not in titolari]
    riserve = per_ruolo(restano, ruoli, RISERVE)
    libere = [i for i in restano if i not in riserve][:RISERVE_LIBERE]
    riserve = [i for i in restano if i in riserve or i in libere]
    return AllStar(titolari + riserve, titolari, {i: giocatori[i].squadra for i in titolari + riserve})


def quanti():
    return sum(TITOLARI.values()) + sum(RISERVE.values()) + RISERVE_LIBERE


def sostituisci(a, stat, giocatori, disponibile):
    """LEG176: per ogni convocato che non può giocare entra il primo escluso del suo ruolo (o il primo di tutti)."""
    ordine = [i for i in graduatoria(stat, giocatori) if i not in a.club and disponibile(giocatori[i])]
    for i in a.convocati:
        g = giocatori[i]
        if i in a.sostituti or (g.squadra is not None and disponibile(g)):
            continue
        nuovo = next((x for x in ordine if giocatori[x].ruolo == g.ruolo), ordine[0] if ordine else None)
        if nuovo is None:
            continue
        ordine.remove(nuovo)
        a.sostituti[i] = nuovo
        a.club[nuovo] = giocatori[nuovo].squadra


# ---------------------------------------------------------------- squadre e partita (LEG177)

def scelte(ordine, ruoli, squadre, primo):
    """I due capitani scelgono a turno (comincia primo) il voto più alto tra chi serve alla loro squadra: ogni ruolo si
    divide a metà."""
    meta = {r: math.ceil(sum(ruoli[i] == r for i in ordine) / 2) for r in c.RUOLI}
    presi = [[], []]
    for k, squadra in enumerate(squadre):      # i capitani, che sono già in squadra, contano per il loro ruolo
        presi[k] += [i for i in squadra if i in ordine]
    restano = [i for i in ordine if i not in squadre[0] and i not in squadre[1]]
    turno = primo
    while restano:
        if len(presi[turno]) >= math.ceil(len(ordine) / 2):
            turno = 1 - turno
        servono = [i for i in restano if sum(ruoli[x] == ruoli[i] for x in presi[turno]) < meta[ruoli[i]]]
        i = (servono or restano)[0]
        restano.remove(i)
        presi[turno].append(i)
        squadre[turno].append(i)
        turno = 1 - turno


def dividi(a, stat, giocatori):
    """LEG177: i titolari della partita (i migliori dei 24 che giocano, per ruolo), i capitani e le due squadre: per i
    titolari sceglie prima il secondo capitano, per le riserve il primo."""
    in_gara = {a.sostituti.get(i, i) for i in a.convocati}
    ordine = [i for i in graduatoria(stat, giocatori) if i in in_gara]
    ruoli = {i: giocatori[i].ruolo for i in ordine}
    titolari = per_ruolo(ordine, ruoli, TITOLARI)
    a.capitani = titolari[:2]
    a.squadre = [[a.capitani[0]], [a.capitani[1]]]
    scelte(titolari, ruoli, a.squadre, 1)
    scelte([i for i in ordine if i not in titolari], ruoli, a.squadre, 0)


def cognome(nome):
    """«Larry Nance Jr.» → «Nance Jr.», «Michael Jordan» → «Jordan»."""
    parti = nome.split()
    n = 2 if len(parti) > 2 and parti[-1].rstrip(".").casefold() in SUFFISSI else 1
    return " ".join(parti[-n:])


def nomi_squadre(a, giocatori):
    """«Squadra Jordan»; il nome intero se i capitani hanno lo stesso cognome."""
    nomi = [giocatori[i].nome for i in a.capitani]
    corti = [cognome(n) for n in nomi]
    return [f"Squadra {n}" for n in (corti if corti[0] != corti[1] else nomi)]


def prepara(nome, squadra, giocatori, tecnico, dati):
    """LEG177: la formazione di una squadra: 26 minuti ai 5 titolari, gli altri divisi tra le riserve; ritmo alto, poca
    difesa, nessun infortunio."""
    rosa = [giocatori[i] for i in squadra]
    riserve = squadra[c.IN_CAMPO:]
    base, resto = divmod(c.MINUTI_SQUADRA - MINUTI_TITOLARI * c.IN_CAMPO, len(riserve))
    minuti = dict.fromkeys(squadra[:c.IN_CAMPO], MINUTI_TITOLARI)
    minuti.update({i: base + (k < resto) for k, i in enumerate(riserve)})
    ruoli = {i: tt.PARTE if k < c.IN_CAMPO else tt.ENTRA for k, i in enumerate(squadra)}
    f = fm.prepara(nome, rosa, tecnico, dati, tt.POCO, 0.0, tt.Indicazioni(len(squadra), ruoli, minuti))
    f.ritmo = RITMO
    f.dimensioni.update(TATTICA)
    for x in f.giocatori:
        x.capacita = {k: v * DIFESA if k in CAPACITA_DIFENSIVE else v for k, v in x.capacita.items()}
        x.tendenze = {**x.tendenze, "TND010": AGGRESSIVITA}
    return f


def gioca(a, stat, giocatori, tecnici, dati, seme):
    """LEG177: squadre e partita; tecnici: i due in panchina, come (tecnico, club). Restituisce l'esito del motore
    (la prima squadra è «casa», ma il campo è neutro); il migliore dei vincitori per valutazione è l'MVP."""
    dividi(a, stat, giocatori)
    a.tecnici = [(t.nome, club) for t, club in tecnici]
    formazioni = [prepara(n, s, giocatori, t, dati)
                  for n, s, (t, _) in zip(nomi_squadre(a, giocatori), a.squadre, tecnici)]
    esito = pt.gioca_partita(*formazioni, random.Random(seme).getrandbits(32), neutro=True, registro=True)
    vince = esito.tabellino[0 if esito.punti[0] > esito.punti[1] else 1]
    a.mvp = max(vince, key=lambda i: (vince[i]["valutazione"], vince[i]["punti"], i))
    return esito


# ---------------------------------------------------------------- giocatore della settimana e del mese (LEG178)

def registra(periodi, giornata, esito, casa, ospite):
    """Aggiunge una partita della giornata ai periodi aperti: tipo → [prima giornata, Statistiche]."""
    for tipo in PERIODI:
        sts.registra(periodi.setdefault(tipo, [giornata, sts.Statistiche()])[1], esito, casa, ospite)


def mese(giorno):
    return UNITI.get(giorno.month, giorno.month)


def finito(tipo, dal, giornata, giornate):
    """LEG178: il periodo cominciato con la giornata dal finisce con questa giornata: la prossima cade in un'altra
    settimana (da lunedì a domenica, con almeno 2 giornate) o in un altro mese, o la regular season è finita."""
    if giornata >= giornate:
        return True
    oggi, prossima = cal.data_giornata(giornata, giornate), cal.data_giornata(giornata + 1, giornate)
    if tipo == MESE:
        return mese(oggi) != mese(prossima)
    return giornata - dal + 1 >= GIORNATE_SETTIMANA and oggi.isocalendar()[:2] != prossima.isocalendar()[:2]


def chiudi(periodi, premi, giornata, giornate, est=()):
    """Dopo una giornata: assegna i premi dei periodi finiti e li mette in premi (tipo → elenco, dal più vecchio).
    est: i club della conference dell'Est (LEG259), vuoto senza conference; con le conference il giocatore del mese è uno
    per ognuna, prima quello dell'Est (LEG311)."""
    for tipo in PERIODI:
        if tipo not in periodi:
            continue
        dal, stat = periodi[tipo]
        if not finito(tipo, dal, giornata, giornate):
            continue
        del periodi[tipo]
        ovest = [k for k in stat.squadre if k not in est]
        for nome, club in ((cal.EST, est), (cal.OVEST, ovest)) if est and tipo == MESE else ((None, None),):
            vince = migliore(stat, giornata - dal + 1, club)
            if vince is None:
                continue
            x = stat.giocatori[vince]
            s = stat.squadre[x["squadra"]]
            premi.setdefault(tipo, []).append({
                "id": vince, "club": x["squadra"], "dal": dal, "al": giornata, "cifre": sts.cifre_premio(x),
                "vinte": s["vinte"], "perse": s["giocate"] - s["vinte"], **({"conference": nome} if nome else {})})


def migliore(stat, giornate, club=None):
    """LEG178: il voto più alto (LEG176) tra chi ha giocato almeno il 60% delle giornate del periodo; club: solo tra chi
    alla fine del periodo gioca in uno di questi (LEG311), None = tutti."""
    ammessi = [i for i, x in stat.giocatori.items()
               if x["partite"] >= sts.QUOTA_PREMI * giornate and (club is None or x["squadra"] in club)]
    return max(ammessi, key=lambda i: (voto(stat, stat.giocatori[i]), i)) if ammessi else None

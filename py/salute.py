"""Salute e disciplina dei giocatori tra una partita e l'altra (SPECIFICA, sezione 4, «Allenamento, salute e
conoscenza» e «Lega, rose e calendario», e sezione 5, «Infortuni e condizione»; LEG052-LEG061). Ripreso da
motore_partita.py del calcio (righe 1465-1696): tre stati distinti, ogni causa contata una volta sola.

- L'energia in partita è del motore (partita.py, LEG112).
- La condizione tra le partite scende giocando e risale fino alla gara dopo; dà l'energia iniziale della partita e
  alza il rischio di infortunio.
- L'infortunio toglie il giocatore per un numero di partite della sua squadra.
- Il ritmo partita sale giocando e scende stando fuori; sotto 80 toglie fino a 1,5 punti.
- La disciplina: falli tecnici contati per la stagione e giornate di squalifica.

Una «settimana» è il tempo tra due partite della squadra: recupero, rientri, ricadute e infortuni in allenamento
si contano dopo ogni gara. Tutto vale solo quando le partite le gioca il motore.
"""
import math
from dataclasses import dataclass, field

import costanti as c

# LEG052: preparazione combinata di tecnico e preparatore; valore neutro dello staff
PESO_MIGLIORE = 0.7            # il migliore tra tecnico e preparatore conta il 70%, l'altro il 30%
CENTRO_STAFF = 60.0            # gli effetti dello staff sono centrati qui (circa la media dello staff assunto)
# LEG053: condizione
CONDIZIONE_PARTITA = 8.0       # punti persi in 36 minuti, × (0,85 + 0,3·intensità della difesa/100)
CONDIZIONE_INTENSITA = (0.85, 0.3)
RECUPERO = 0.6                 # quota di ciò che manca a 100 recuperata fino alla gara dopo, con valori medi
RECUPERO_RESISTENZA = (0.7, 0.6)      # × (0,7 + 0,6·CAP036/100)
RECUPERO_PREPARAZIONE = (0.85, 0.3)   # × (0,85 + 0,3·preparazione/100)
RECUPERO_ETA = (30, 0.04, 0.5)        # × max(0,5, 1 − 0,04·anni oltre i 30)
RECUPERO_GIORNI = (0.2, 2.5)   # LEG287: giorni fino alla gara dopo, in rapporto alla media del girone; vale tra questi due
VIAGGIO_CONDIZIONE = 0.6       # LEG288: punti di condizione persi ogni 1000 km …
VIAGGIO_MASSIMO = 2.0          # … fino a qui
# LEG054: ritmo partita
RITMO_SALITA = 0.35            # quota di ciò che manca a 100 guadagnata con 36 minuti giocati
RITMO_CALO = 6.0               # punti persi in una gara senza giocare
RITMO_SOGLIA = 80.0
RITMO_EFFETTO = 1.5
RITMO_ESTATE = 70.0
RITMO_MINIMO = 20.0            # senza giocare non scende sotto: l'allenamento tiene un po' di prontezza
# LEG055: rischio
SUSCETTIBILITA = 0.08          # exp(0,08·(media delle capacità − CAP037)): la durata conta rispetto al livello del
                               # giocatore (CAP037 segue il livello: correlazione 0,87), scarto con deviazione 4
RISCHIO_ETA = (29, 0.06)
RISCHIO_CONDIZIONE = 40.0      # il rischio raddoppia 40 punti sotto 100
RISCHIO_MINUTI = (36.0, 0.3)   # +30% a chi gioca più di 36 minuti di media
# LEG056: infortuni in allenamento e prevenzione (quelli in partita sono nel motore)
INFORTUNIO_SETTIMANA = 0.0095  # per gara della squadra, × rischio × intensità degli allenamenti (LEG077)
PREVENZIONE = 0.7              # senza contatto e in allenamento: × (1 + 0,7·(60 − preparazione)/100)
# LEG057: gravità, tipo, durata, stima del club, riabilitazione e diagnosi
GRAVITA = {"lieve": (1, 1, 0), "medio": (2, 5, 1), "grave": (6, 15, 3), "gravissimo": (20, 46, 8)}  # partite, ampiezza
ORDINE_GRAVITA = ("lieve", "medio", "grave", "gravissimo")
MUSCOLI = ("polpaccio", "coscia posteriore", "adduttore", "quadricipite")
_AL = {"polpaccio": "al polpaccio", "coscia posteriore": "alla coscia posteriore", "adduttore": "all'adduttore",
       "quadricipite": "al quadricipite"}
# quote in percentuale di tutti gli infortuni, per tipo e gravità (lieve, medio, grave, gravissimo): i totali dei
# tipi sono quelli della specifica; per gravità vengono 50, 30, 14,5 e 5,5
TIPI = {
    "caviglia": ((14, 8, 3, 0), ("distorsione della caviglia",)),
    "contusione": ((11, 4, 0, 0), ("contusione alla coscia", "contusione al ginocchio", "contusione all'anca",
                                   "contusione al costato")),
    "muscolare": ((8, 6, 4, 0), tuple(f"lesione muscolare {_AL[m]}" for m in MUSCOLI)),
    "schiena": ((4, 2.5, 1.5, 0), ("mal di schiena", "contrattura lombare")),
    "ginocchio": ((6, 3.5, 2.5, 0), ("tendinite rotulea", "lesione del menisco")),
    "piede": ((2, 2, 2.5, 0.5), ("fascite plantare", "frattura da stress al piede")),
    "mano": ((4, 2, 1, 0), ("distorsione di un dito", "frattura di un dito", "contusione alla mano")),
    "commozione": ((1, 2, 0, 0), ("commozione cerebrale",)),
    "crociato": ((0, 0, 0, 3), ("rottura del legamento crociato",)),
    "achille": ((0, 0, 0, 2), ("rottura del tendine d'Achille",)),
}
RIABILITAZIONE = 0.7           # durata di medi, gravi e gravissimi: × (1 + 0,7·(60 − riabilitazione)/100)
DIAGNOSI_STIMA = 1.0           # ampiezza della stima: × (1 + 1,0·(60 − diagnosi)/100)
DIAGNOSI_RICADUTA = 1.2        # rischio di ricaduta: 1 + 0,5·(1 + 1,2·(60 − diagnosi)/100)
# LEG058: ricadute e lesioni muscolari ripetute
RICADUTA = (8, 1.5)            # partite dopo il rientro con il rischio × 1,5 (con diagnosi 60)
CONTUSIONE_RICADUTA = 0.5      # dopo una contusione il rischio in più della ricaduta si dimezza
STESSO_MUSCOLO = 0.6           # probabilità che una nuova lesione muscolare sia nello stesso muscolo
RECIDIVA = 0.3                 # dopo una lesione muscolare, rischio senza contatto +30% fino a fine stagione
# LEG059: segni permanenti e pausa estiva
SEGNO = (1.0, 2.0, 30, 1.0)    # gravissimi: da 1 a 2 punti di declino, uno in più sopra i 30 anni
SEGNO_ACHILLE = (2.0, 4.0, 2.0)   # tendine d'Achille: da 2 a 4 punti, ATL perde il doppio delle altre aree
PAUSA_ESTIVA = 10              # partite (settimane) tra una stagione e l'altra
# LEG060: tecnici, espulsioni e squalifiche
TECNICI_SQUALIFICA = {"regular": 8, "playoff": 4}   # una giornata ogni tanti tecnici, conteggi separati
GIORNATE_ESPULSIONE = ((1, 0.70), (2, 0.25), (3, 0.05))   # espulsione per fallo flagrante grave


@dataclass
class Salute:
    """Stato fisico di un giocatore tra le partite."""
    condizione: float = 100.0
    ritmo: float = RITMO_ESTATE
    fuori: int = 0                # partite della squadra ancora da saltare per infortunio
    ricaduta: int = 0             # partite con il rischio di ricaduta
    fattore_ricaduta: float = RICADUTA[1]
    gravita: str = ""             # dell'ultimo infortunio
    tipo: str = ""
    descrizione: str = ""
    stima: tuple = ()             # partite di stop come le vede il club (la diagnosi del medico la stringe)
    muscolo: str = ""             # ultima lesione muscolare della stagione
    recidiva: float = 1.0
    segni: tuple = ()             # segni permanenti da applicare a fine stagione: ((punti, ATL in più), …)
    minuti: float = 0.0           # minuti e partite giocati nella stagione (media per il rischio)
    partite: int = 0


def _tecnici_vuoti():
    return {"regular": 0, "playoff": 0}


@dataclass
class Disciplina:
    tecnici: dict = field(default_factory=_tecnici_vuoti)   # «regular» e «playoff» → tecnici della stagione
    squalifica: int = 0           # giornate ancora da scontare (passano alla stagione dopo)


# ---------------------------------------------------------------- staff e preparazione

def preparazione(tecnico_preparazione, preparatore):
    """LEG052: preparazione combinata: il migliore tra tecnico e preparatore conta il 70%, l'altro il 30%."""
    basso, alto = sorted((tecnico_preparazione, preparatore))
    return PESO_MIGLIORE * alto + (1 - PESO_MIGLIORE) * basso


def prevenzione(prep):
    """LEG056: moltiplicatore degli infortuni senza contatto e in allenamento."""
    return max(0.3, 1 + PREVENZIONE * (CENTRO_STAFF - prep) / 100)


# ---------------------------------------------------------------- prima della gara

def disponibile(g, squalifiche=True):
    """Il giocatore può giocare: non è infortunato e, se la gara conta per le squalifiche, non è squalificato."""
    return g.salute.fuori == 0 and not (squalifiche and g.disciplina.squalifica > 0)


def suscettibilita(g):
    """LEG055: rischio personale fisso, dalla durata (CAP037 del catalogo) rispetto alla media delle sue capacità."""
    if not g.capacita:
        return 1.0
    media = sum(g.capacita.values()) / len(g.capacita)
    return math.exp(SUSCETTIBILITA * (media - g.capacita.get("CAP037", media)))


def rischio(g):
    """LEG055: suscettibilità × età × condizione × minuti di media × ricaduta."""
    s = g.salute
    eta, passo = RISCHIO_ETA
    r = suscettibilita(g) * (1 + passo * max(0, g.eta - eta)) * (1 + (100 - s.condizione) / RISCHIO_CONDIZIONE)
    if s.partite and s.minuti / s.partite > RISCHIO_MINUTI[0]:
        r *= 1 + RISCHIO_MINUTI[1]
    if s.ricaduta > 0:
        r *= s.fattore_ricaduta
    return r


def malus_ritmo(s):
    """LEG054: punti persi in partita per il ritmo partita."""
    return RITMO_EFFETTO * max(0.0, RITMO_SOGLIA - s.ritmo) / RITMO_SOGLIA


def per_la_gara(g):
    """(energia iniziale, bonus, rischio, recidiva) per lo Schierato del motore (LEG053-LEG055, LEG058)."""
    s = g.salute
    return s.condizione, -malus_ritmo(s), rischio(g), s.recidiva


# ---------------------------------------------------------------- infortuni

def _scegli(rnd, pesi):
    x = rnd.random() * sum(p for _, p in pesi)
    for voce, p in pesi:
        x -= p
        if x < 0:
            return voce
    return pesi[-1][0]


def nuovo_infortunio(g, rnd, riabilitazione=CENTRO_STAFF, diagnosi=CENTRO_STAFF):
    """LEG057-LEG059: tipo e gravità, durata in partite, stima del club, ricadute e segni permanenti.
    Restituisce (gravità, tipo, descrizione, durata)."""
    s = g.salute
    piede = c.PIEDE_LUNGHI.get(g.posizione, 1.0)
    celle = [((tipo, gravita), quota * (piede if tipo == "piede" else 1.0))
             for tipo, (quote, _) in TIPI.items() for gravita, quota in zip(ORDINE_GRAVITA, quote) if quota > 0]
    tipo, gravita = _scegli(rnd, celle)
    minimo, massimo, ampiezza = GRAVITA[gravita]
    descrizioni = TIPI[tipo][1]
    if tipo == "muscolare" and s.muscolo and rnd.random() < STESSO_MUSCOLO:   # LEG058: stesso muscolo
        descrizione = f"lesione muscolare {_AL[s.muscolo]}"
    elif tipo in ("piede", "ginocchio", "mano"):
        descrizione = descrizioni[min(len(descrizioni) - 1, ORDINE_GRAVITA.index(gravita) // 2)]
    else:
        descrizione = rnd.choice(descrizioni)
    durata = rnd.randint(minimo, massimo)
    if gravita != "lieve":
        durata = max(1, round(durata * (1 + RIABILITAZIONE * (CENTRO_STAFF - riabilitazione) / 100)))
    f_diagnosi = 1 + DIAGNOSI_RICADUTA * (CENTRO_STAFF - diagnosi) / 100
    ampiezza = max(0, round(ampiezza * (1 + DIAGNOSI_STIMA * (CENTRO_STAFF - diagnosi) / 100)))
    basso = max(1, durata - rnd.randint(0, ampiezza))
    s.fattore_ricaduta = 1 + (RICADUTA[1] - 1) * max(0.2, f_diagnosi) * (CONTUSIONE_RICADUTA if tipo == "contusione"
                                                                          else 1.0)
    if tipo == "muscolare":
        s.muscolo = next(m for m in MUSCOLI if _AL[m] in descrizione)
        s.recidiva = 1 + RECIDIVA * max(0.2, f_diagnosi)
    s.fuori = max(s.fuori, durata)
    s.gravita, s.tipo, s.descrizione, s.stima = gravita, tipo, descrizione, (basso, basso + ampiezza)
    if tipo == "achille":
        minimo_s, massimo_s, atl = SEGNO_ACHILLE
        s.segni += ((rnd.uniform(minimo_s, massimo_s) + (SEGNO[3] if g.eta > SEGNO[2] else 0.0), atl),)
    elif gravita == "gravissimo":
        s.segni += ((rnd.uniform(SEGNO[0], SEGNO[1]) + (SEGNO[3] if g.eta > SEGNO[2] else 0.0), 1.0),)
    return gravita, tipo, descrizione, durata


# ---------------------------------------------------------------- dopo la gara

def recupera(g, prep, carico=1.0, giorni=1.0, km=0):
    """LEG053: fino alla gara dopo la condizione risale una quota di ciò che manca a 100; carico: effetto
    dell'intensità degli allenamenti sul recupero (LEG077); giorni: quanti ne passano fino alla gara dopo, 1 = la media
    (LEG287: chi rigioca il giorno dopo recupera molto meno); km: il viaggio fino a lì (LEG288)."""
    s = g.salute
    base, peso = RECUPERO_RESISTENZA
    p0, p1 = RECUPERO_PREPARAZIONE
    eta0, passo, minimo = RECUPERO_ETA
    r = (RECUPERO * (base + peso * g.capacita.get("CAP036", 50.0) / 100) * (p0 + p1 * prep / 100)
         * max(minimo, 1 - passo * max(0, g.eta - eta0)) * carico)
    x = min(RECUPERO_GIORNI[1], max(RECUPERO_GIORNI[0], giorni))
    s.condizione += (1.0 - (1.0 - min(1.0, r)) ** x) * (100 - s.condizione)
    if km:
        s.condizione = max(0.0, s.condizione - min(VIAGGIO_MASSIMO, VIAGGIO_CONDIZIONE * km / 1000.0))


def gioca(g, minuti, intensita):
    """LEG053-LEG054: condizione persa e ritmo dopo una gara della squadra (minuti zero se non ha giocato)."""
    s = g.salute
    base, peso = CONDIZIONE_INTENSITA
    s.condizione = max(0.0, s.condizione - CONDIZIONE_PARTITA * minuti / 36.0 * (base + peso * intensita / 100.0))
    m = min(1.0, minuti / 36.0)
    s.ritmo = min(100.0, s.ritmo + (100 - s.ritmo) * RITMO_SALITA * m
                  - min(RITMO_CALO * (1 - m), max(0.0, s.ritmo - RITMO_MINIMO)))
    if minuti > 0:
        s.minuti += minuti
        s.partite += 1


def scala_assenza(s):
    """Una partita della squadra che passa: un'assenza in meno, o una in meno a rischio di ricaduta dopo il rientro."""
    if s.fuori > 0:
        s.fuori -= 1
        if s.fuori == 0:
            s.ricaduta = RICADUTA[0]
    elif s.ricaduta > 0:
        s.ricaduta -= 1


def da_svincolato(g):
    """LEG269: una giornata di campionato per chi non ha un club: l'infortunio si accorcia di una partita, come in
    squadra, e la condizione risale (da solo, senza preparatore). Infortuni nuovi non ne prende."""
    scala_assenza(g.salute)
    if g.salute.condizione < 100.0:
        recupera(g, 0.0)


def dopo_gara(rosa, minuti, infortunati, intensita, prep, riabilitazione, diagnosi, rnd, squalifiche=True,
              recupero=1.0, allenamento=1.0, giorni=1.0, km=0):
    """Una gara della squadra (LEG053-LEG058): condizione e ritmo, infortuni in partita, rientri, ricadute,
    giornate di squalifica scontate, recupero fino alla gara dopo e infortuni in allenamento.
    minuti: {id: minuti giocati}; infortunati: id che si sono fatti male in partita; squalifiche: la gara conta per
    le squalifiche (la Final Eight no); recupero e allenamento: effetti dell'intensità degli allenamenti sul recupero
    e sugli infortuni in allenamento (LEG077); giorni e km: quelli fino alla gara dopo (LEG287, LEG288).
    Restituisce [(id, causa, gravità, tipo, descrizione, durata)]."""
    eventi = []
    fattore_prevenzione = prevenzione(prep)
    for g in rosa:
        s = g.salute
        assente = s.fuori > 0
        squalificato = squalifiche and not assente and g.disciplina.squalifica > 0
        gioca(g, minuti.get(g.id, 0.0), intensita)
        if g.id in infortunati:
            eventi.append((g.id, "partita") + nuovo_infortunio(g, rnd, riabilitazione, diagnosi))
        else:
            scala_assenza(s)
        if squalificato:
            g.disciplina.squalifica -= 1
        recupera(g, prep, recupero, giorni, km)
        if s.fuori == 0 and rnd.random() < (INFORTUNIO_SETTIMANA * rischio(g) * fattore_prevenzione * allenamento
                                            * s.recidiva):
            eventi.append((g.id, "allenamento") + nuovo_infortunio(g, rnd, riabilitazione, diagnosi))
    return eventi


def disciplina(g, tecnici, espulso_grave, competizione, rnd):
    """LEG060: tecnici della gara e squalifiche. competizione: «regular», «playoff» o None (non conta).
    Restituisce le giornate di squalifica date."""
    if competizione is None:
        return 0
    d = g.disciplina
    giornate = 0
    if tecnici:
        soglia = TECNICI_SQUALIFICA[competizione]
        prima = d.tecnici[competizione] // soglia
        d.tecnici[competizione] += tecnici
        giornate += d.tecnici[competizione] // soglia - prima
    if espulso_grave:
        giornate += _scegli(rnd, GIORNATE_ESPULSIONE)
    d.squalifica += giornate
    return giornate


# ---------------------------------------------------------------- fine stagione

def segni(g):
    """LEG059: applica i segni permanenti della stagione (declino del valore, con ATL che perde di più per il tendine
    d'Achille). Restituisce i punti tolti."""
    totale = 0.0
    for punti, atl in g.salute.segni:
        g.aggiungi_segno(punti, atl)
        totale += punti
    g.salute.segni = ()
    return totale


def pausa_estiva(g):
    """LEG059: tra due stagioni condizione piena, ricadute finite, ritmo d'estate, infortuni lunghi che proseguono;
    i tecnici della stagione si azzerano (le giornate di squalifica restano)."""
    s = g.salute
    s.fuori = max(0, s.fuori - PAUSA_ESTIVA)
    s.condizione, s.ricaduta, s.ritmo = 100.0, 0, RITMO_ESTATE
    s.recidiva, s.muscolo, s.minuti, s.partite = 1.0, "", 0.0, 0
    g.disciplina.tecnici = _tecnici_vuoti()

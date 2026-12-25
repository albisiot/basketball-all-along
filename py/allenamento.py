"""Allenamento (SPECIFICA, sezione 4, «Allenamento, salute e conoscenza»; LEG075-LEG078). Ripreso da allenamento.py
del calcio: il tecnico nella crescita e nel declino, tre piani individuali a club, intensità degli allenamenti.
Nuovi per il basket: la posizione da imparare è solo quella vicina sulla scala, e c'è il piano «tiro da tre».

- LEG075: crescita e declino di tutta la rosa secondo lo sviluppo del tecnico e la preparazione combinata;
- LEG076: piani individuali (Squadra.piani = {id: Piano}); ogni settimana di regular season da sano vale
  (0,7 + 0,6·insegnamento tecnico/100) × intensità, e a fine stagione q = settimane pesate / giornate;
- LEG077: intensità leggera, normale o intensa (Squadra.intensita): pratica, piani, recupero e infortuni in
  allenamento; per i club del computer la sceglie il tecnico prima di ogni giornata;
- LEG078: piani dei club del computer a inizio stagione.

Il conteggio delle settimane sta nella stagione (stagione.py, Stagione.allenamento); qui le regole.
"""
from dataclasses import dataclass

import costanti as c
import giocatori as gm

# LEG075: il tecnico nella crescita e nel declino (centri: medie dei tecnici in panchina, misurate)
SVILUPPO = 0.5                 # crescita × (1 + 0,5·(sviluppo − 84)/100)
CENTRO_SVILUPPO = 84.0
MANTENIMENTO_TECNICO = 0.5     # declino × (1 − 0,5·(preparazione − 76)/100)
CENTRO_PREPARAZIONE = 76.0
# LEG076: piani individuali
POSTI = 3
CRESCITA, MANTENIMENTO, POSIZIONE, TRE = "crescita", "mantenimento", "posizione", "tre"
TIPI = (CRESCITA, MANTENIMENTO, POSIZIONE, TRE)
NOMI_TIPI = {CRESCITA: "Crescita", MANTENIMENTO: "Mantenimento", POSIZIONE: "Nuova posizione", TRE: "Tiro da tre"}
PIANO_CRESCITA = 0.30          # crescita × (1 + 0,30·q)
PIANO_MANTENIMENTO = 0.25      # declino × (1 − 0,25·q)
INSEGNA = (0.7, 0.6)           # peso di una settimana: 0,7 + 0,6·insegnamento tecnico/100
SOGLIA_POSIZIONE = 0.85        # somma dei q per imparare la posizione
AREA_TRE = "TR3"
TRE_PER_Q = 2.0                # +1 di TR3 ogni 0,5 di q (in proporzione)
TRE_MASSIMO = 6.0              # in carriera
# LEG077: intensità degli allenamenti
LEGGERA, NORMALE, INTENSA = "leggera", "normale", "intensa"


@dataclass(frozen=True)
class Intensita:
    pratica: float      # settimana in rosa per intesa, familiarità e tendenze (intesa.PRATICA_ROSA ×)
    piani: float        # peso della settimana dei piani individuali
    recupero: float     # recupero della condizione (salute.recupera ×)
    allenamento: float  # infortuni in allenamento ×


INTENSITA = {LEGGERA: Intensita(0.5, 0.9, 1.10, 0.85), NORMALE: Intensita(1.0, 1.0, 1.0, 1.0),
             INTENSA: Intensita(1.5, 1.1, 0.92, 1.2)}
# scelta del tecnico del computer: punti = profilo − età + intesa da costruire − stanchezza; i centri sono le medie
# misurate nelle carriere col motore (tecnici in panchina, 9 migliori disponibili di ogni club)
PROFILO_INTENSITA = (("pressione", 74.0, 13.0), ("preparazione_fisica", 81.0, 7.0))  # voce, centro, scala (×0,5)
ETA_INTENSITA = (28.0, 2.5)          # età media dei migliori: centro, scala
INTESA_INTENSITA = (83.0, 30.0, 0.5)  # intesa media dei migliori: centro, scala, limite
CONDIZIONE_INTENSITA = (97.5, 0.5)   # condizione media dei migliori: sotto 97,5 un punto in meno ogni 0,5
SOGLIA_INTENSITA = 0.6
MIGLIORI = 9                          # i giocatori che contano per la scelta
# LEG078: piani dei club del computer
ERRORE_SCELTA = 0.6            # rumore nella scelta (punti) con competenza zero
MINIMO_GUADAGNO = 0.15         # sotto questo guadagno atteso il posto resta vuoto
PESO_TITOLARE = (1.0, 0.6)     # titolari della rotazione, gli altri
GUADAGNO_POSIZIONE = 1.0       # punti per una posizione scoperta del tutto


@dataclass
class Piano:
    tipo: str
    pos: str | None = None      # nuova posizione
    fatto: float = 0.0          # somma dei q già fatti per la nuova posizione


def chiave(p):
    """Chiave del piano nel registro delle settimane: il tipo, o «posizione:AP»."""
    return p.tipo + (":" + p.pos if p.tipo == POSIZIONE else "")


def intensita(nome):
    return INTENSITA.get(nome, INTENSITA[NORMALE])


def peso_settimana(insegnamento, nome_intensita):
    """LEG076: peso di una settimana di piano da sano."""
    return (INSEGNA[0] + INSEGNA[1] * insegnamento / 100.0) * intensita(nome_intensita).piani


def fattori_tecnico(sviluppo, preparazione):
    """LEG075: (moltiplicatore della crescita, del declino) di tutta la rosa."""
    return (1 + SVILUPPO * (sviluppo - CENTRO_SVILUPPO) / 100.0,
            1 - MANTENIMENTO_TECNICO * (preparazione - CENTRO_PREPARAZIONE) / 100.0)


# ---------------------------------------------------------------- piani ammessi

def posizioni_nuove(g):
    """Le posizioni vicine sulla scala a quella principale che il giocatore non ha ancora."""
    k = c.SCALA[g.posizione]
    return [p for p in c.POSIZIONI if abs(c.SCALA[p] - k) == 1 and p not in g.secondarie]


def tre_attuale(g):
    """TR3 al picco con i punti già allenati (il confronto con la media della posizione non dipende dall'età)."""
    return g.aree[AREA_TRE] + g.allenate.get(AREA_TRE, 0.0)


def tre_ammesso(g, medie):
    """Piano «tiro da tre»: TR3 sotto la media della posizione nel catalogo e meno di 6 punti già allenati."""
    return tre_attuale(g) < medie[g.posizione] and g.allenate.get(AREA_TRE, 0.0) < TRE_MASSIMO


def ammessi(g, medie):
    """Piani possibili per il giocatore. medie: posizione → media di TR3 del catalogo."""
    tipi = []
    if g.deficit > 0 and g.eta + 1 <= gm.ULTIMA_ETA_CRESCITA:
        tipi.append(CRESCITA)
    if gm.declino_annuo(g.eta_effettiva + 1) > 0:
        tipi.append(MANTENIMENTO)
    if posizioni_nuove(g):
        tipi.append(POSIZIONE)
    if tre_ammesso(g, medie):
        tipi.append(TRE)
    return tipi


def valido(s, g, p, medie):
    return (g is not None and g.squadra == s.numero and not g.ritirato and p.tipo in ammessi(g, medie)
            and (p.tipo != POSIZIONE or p.pos in posizioni_nuove(g)))


def assegna(s, g, tipo, medie, pos=None):
    """Dà un piano al giocatore (al posto di quello che aveva). Errore come ValueError."""
    if g.squadra != s.numero:
        raise ValueError("Il giocatore non è nella tua rosa")
    if tipo not in TIPI:
        raise ValueError("Piano sconosciuto")
    if tipo not in ammessi(g, medie):
        raise ValueError({CRESCITA: "Ha già raggiunto il suo picco o non cresce più",
                          MANTENIMENTO: "Non perde ancora valore con l'età",
                          POSIZIONE: "Non ha posizioni vicine da imparare",
                          TRE: "Tira già da tre almeno come la media della sua posizione"}[tipo])
    if tipo == POSIZIONE and pos not in posizioni_nuove(g):
        raise ValueError("Si impara solo una posizione vicina a quella principale")
    if g.id not in s.piani and len(s.piani) >= POSTI:
        raise ValueError(f"Hai già {POSTI} piani: togline uno")
    vecchio = s.piani.get(g.id)
    fatto = vecchio.fatto if vecchio is not None and vecchio.tipo == POSIZIONE and vecchio.pos == pos else 0.0
    s.piani[g.id] = Piano(tipo, pos if tipo == POSIZIONE else None, fatto)


def togli(s, gid):
    s.piani.pop(gid, None)


def pulisci(s, per_id, medie):
    """Toglie i piani che non valgono più (giocatore partito o ritirato, picco raggiunto…). Restituisce gli id."""
    tolti = [gid for gid, p in s.piani.items() if not valido(s, per_id.get(gid), p, medie)]
    for gid in tolti:
        del s.piani[gid]
    return tolti


# ---------------------------------------------------------------- settimane e fine stagione

def conta_settimana(registro, s, peso):
    """LEG076: una settimana di regular season: ogni piano di chi è in rosa e sano conta il peso della settimana."""
    in_rosa = {g.id: g for g in s.rosa}
    for gid, p in s.piani.items():
        g = in_rosa.get(gid)
        if g is not None and g.salute.fuori == 0:
            k = (gid, chiave(p))
            registro[k] = registro.get(k, 0.0) + peso


def quota_valore(pesi, area, posizione):
    """Valore in più per un punto dell'area: il suo peso nella posizione sulla somma dei pesi."""
    return pesi[area][posizione] / sum(pesi[a][posizione] for a in pesi)


def fine_stagione(squadre, registro, giornate, tecnici, per_id, pesi):
    """LEG075-LEG076: effetti della stagione per chi è in rosa, con tutte le settimane del registro (anche quelle di
    un piano cambiato a metà stagione o fatte in un altro club); la nuova posizione conta le settimane del piano di
    oggi. tecnici: numero del club → fattori_tecnico. Le posizioni imparate e il tiro da tre si applicano subito.
    Restituisce ({id: (crescita, declino)}, eventi) con eventi (numero del club, id, tipo, posizione o punti di
    TR3)."""
    fattori, eventi, club = {}, [], {}
    for s in squadre:
        cr, de = tecnici[s.numero]
        for g in s.tutti:
            fattori[g.id] = [cr, de]
            club[g.id] = s.numero
    for (gid, k), peso in sorted(registro.items()):
        if gid in fattori:
            q = peso / giornate
            if k == CRESCITA:
                fattori[gid][0] *= 1 + PIANO_CRESCITA * q
            elif k == MANTENIMENTO:
                fattori[gid][1] *= 1 - PIANO_MANTENIMENTO * q
            elif k == TRE:
                g = per_id[gid]
                punti = min(TRE_MASSIMO - g.allenate.get(AREA_TRE, 0.0), TRE_PER_Q * q)
                if punti > 0:
                    g.allena(AREA_TRE, punti, quota_valore(pesi, AREA_TRE, g.posizione))
                    eventi.append((club[gid], gid, TRE, punti))
    for s in squadre:
        for gid, p in list(s.piani.items()):
            g = per_id.get(gid)
            if g is None or g.squadra != s.numero:
                continue
            q = registro.get((gid, chiave(p)), 0.0) / giornate
            if p.tipo == POSIZIONE:
                p.fatto += q
                if p.fatto >= SOGLIA_POSIZIONE and p.pos in posizioni_nuove(g):
                    g.impara(p.pos)
                    del s.piani[gid]
                    eventi.append((s.numero, gid, POSIZIONE, p.pos))
    return {k: tuple(v) for k, v in fattori.items()}, eventi


# ---------------------------------------------------------------- club del computer

def intensita_computer(tecnico, migliori, intesa_media, playoff=False):
    """LEG077: l'intensità che sceglie il tecnico di un club del computer prima della gara: profilo del tecnico
    (pressione e preparazione fisica), età dei migliori, intesa ancora da costruire, stanchezza. Nei playoff e
    nella Final Eight non si va oltre «normale»."""
    voci = {**tecnico.filosofia, **tecnico.competenze}
    punti = sum(0.5 * (voci.get(v, centro) - centro) / scala for v, centro, scala in PROFILO_INTENSITA)
    if migliori:
        centro, scala = ETA_INTENSITA
        punti -= (sum(g.eta for g in migliori) / len(migliori) - centro) / scala
        soglia, passo = CONDIZIONE_INTENSITA
        punti -= max(0.0, soglia - sum(g.salute.condizione for g in migliori) / len(migliori)) / passo
    centro, scala, limite = INTESA_INTENSITA
    punti += max(-limite, min(limite, (centro - intesa_media) / scala))
    scelta = INTENSA if punti > SOGLIA_INTENSITA else LEGGERA if punti < -SOGLIA_INTENSITA else NORMALE
    return NORMALE if playoff and scelta == INTENSA else scelta


def minutaggio_atteso(minuti):
    """Minutaggio della stagione che il club si aspetta dai minuti di riferimento della rotazione (LEG014)."""
    quota = minuti / c.MINUTI_PARTITA
    return c.TITOLARE if quota >= c.QUOTA_TITOLARE else c.ROTAZIONE if quota >= c.QUOTA_ROTAZIONE else c.RISERVA_ROSA


def guadagni(g, minuti, copertura, medie, pesi, peso_settimana_piena):
    """LEG078: guadagno atteso in punti di ogni piano possibile: [(guadagno, tipo, posizione)]. minuti: minuti di
    riferimento nella rotazione; peso_settimana_piena: q di una stagione intera da sano."""
    m = minutaggio_atteso(minuti)
    peso = PESO_TITOLARE[0] if m == c.TITOLARE else PESO_TITOLARE[1]
    esito = []
    tipi = ammessi(g, medie)
    if CRESCITA in tipi:
        crescita = gm.CRESCITA_ANNUA * gm.MINUTAGGIO_CRESCITA[m]
        esito.append((peso * PIANO_CRESCITA * peso_settimana_piena * min(g.deficit, crescita), CRESCITA, None))
    if MANTENIMENTO in tipi:
        declino = gm.declino_annuo(g.eta_effettiva + 1) * g.fattore_declino * gm.MINUTAGGIO_DECLINO[m]
        esito.append((peso * PIANO_MANTENIMENTO * peso_settimana_piena * declino, MANTENIMENTO, None))
    if POSIZIONE in tipi:
        for p in posizioni_nuove(g):
            obiettivo = c.OBIETTIVO_POSIZIONI[p]
            bisogno = max(0.0, obiettivo - copertura[p]) / obiettivo
            if bisogno > 0:
                esito.append((peso * GUADAGNO_POSIZIONE * bisogno, POSIZIONE, p))
    if TRE in tipi:
        punti = min(TRE_MASSIMO - g.allenate.get(AREA_TRE, 0.0), TRE_PER_Q * peso_settimana_piena)
        esito.append((peso * punti * quota_valore(pesi, AREA_TRE, g.posizione), TRE, None))
    return esito


def scegli(s, rnd, competenza, medie, pesi, insegnamento):
    """LEG078: piani di un club del computer a inizio stagione: tiene le nuove posizioni già avviate, poi riempie i
    posti con i guadagni attesi più alti, visti con l'errore di giudizio del direttore. Serve la rotazione della
    stagione (Squadra.rotazione)."""
    per_id = {g.id: g for g in s.rosa}
    pulisci(s, per_id, medie)
    for gid in [gid for gid, p in s.piani.items() if not (p.tipo == POSIZIONE and p.fatto > 0)]:
        del s.piani[gid]
    rumore = ERRORE_SCELTA * (1.0 - competenza / 100.0)
    minuti = s.rotazione.minuti()
    copertura = s.copertura()
    q = peso_settimana(insegnamento, NORMALE)
    opzioni = []
    for g in sorted(s.rosa, key=lambda g: g.id):
        if g.id in s.piani:
            continue
        for guadagno, tipo, pos in guadagni(g, minuti.get(id(g), 0), copertura, medie, pesi, q):
            opzioni.append((guadagno + rnd.gauss(0.0, rumore), g.id, tipo, pos))
    opzioni.sort(key=lambda x: (-x[0], x[1], x[2]))
    for valore, gid, tipo, pos in opzioni:
        if len(s.piani) >= POSTI:
            break
        if valore < MINIMO_GUADAGNO or gid in s.piani:
            continue
        if tipo == POSIZIONE and any(p.pos == pos for p in s.piani.values()):
            continue
        assegna(s, per_id[gid], tipo, medie, pos)

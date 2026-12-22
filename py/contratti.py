"""Contratto unico per giocatori, tecnici e staff (DEC15) e regole del tetto ingaggi (SPECIFICA, sezione 4,
«Contratti, tetto ingaggi e cassa»; LEG083-LEG086). Ripreso da mercato.py del calcio.

Modulo foglia: non importa nessun altro modulo del progetto. Le funzioni ricevono numeri (valore atteso, monte
ingaggi, tetto) e restituiscono numeri o contratti. Il controllo del tetto è uno solo (`firma_ammessa` per le firme,
`scambio_ammesso` per gli scambi) e conosce diritti Bird, contratti al minimo, scelte del draft e completamento delle
rose (DEC04: nel calcio le funzioni del tetto erano due e non sapevano delle eccezioni).
"""
import itertools
import math
from dataclasses import dataclass

DURATA_PROPOSTA = 2     # LEG032, LEG051: la durata che l'app propone all'utente per tecnico e staff

# LEG083: stipendio di mercato = max(0,3; 2^((valore atteso − RIF)/6)); durata secondo l'età effettiva
MINIMO = 0.3
RADDOPPIO = 6.0
PESO_ATTESO = 0.5             # valore atteso = valore + 0,5·(crescita che manca − declino delle 2 stagioni dopo)
STAGIONI_ATTESO = 2
DURATE = ((26, 4), (29, 3), (32, 2))   # fino a quell'età effettiva tante stagioni; oltre 1
DURATA_INIZIALE = (1, 4)      # draft iniziale: scadenze sfalsate
# DEC41: nelle sue offerte agli svincolati e nei rinnovi anticipati l'utente sceglie la durata, fino a un massimo
DURATE_MASSIME = ((24, 5), (26, 4), (29, 3), (32, 2))   # fino a quell'età effettiva al massimo tante; oltre 1
# LEG180 (DEC79): stipendio massimo, quota del tetto secondo l'età (nella NBA secondo gli anni nella lega: 25, 30, 35%)
QUOTE_MASSIMO = ((25, 0.25), (28, 0.30))   # fino a quell'età; oltre QUOTA_MASSIMO
QUOTA_MASSIMO = 0.35
# LEG181 (DEC79): chi firma sotto l'85% della sua richiesta lo fa per una stagione sola; al minimo al massimo per 2
QUOTA_RICHIESTA = 0.85
DURATA_MINIMO = 2
# LEG084: esordienti del draft annuale, opzione del club, prelazione
DURATA_ESORDIENTE = 3
ESORDIENTE_MASSIMO = 1.5      # la prima scelta; l'ultima prende il minimo
OPZIONE = 2                   # stagioni in più a scelta del club...
AUMENTO_OPZIONE = 2.0         # ...a stipendio doppio
ETA_PRELAZIONE = 24
# LEG085: modi del tetto (DEC04): margine sulla media dei monti ingaggi
NBA, STRETTO, NORMALE, LARGO, NESSUNO = "NBA leggero", "Stretto", "Normale", "Largo", "Nessuno"
TETTI = {NBA: 1.00, STRETTO: 1.00, NORMALE: 1.03, LARGO: 1.15, NESSUNO: math.inf}
BIRD_STAGIONI = 2             # diritti Bird: in rosa da almeno 2 stagioni di fila (passano con lo scambio)
SCAMBIO_QUOTA = 1.25          # NBA leggero, sopra il tetto dopo uno scambio: si riceve al massimo il 125%...
SCAMBIO_AGGIUNTA = 0.5        # ...degli stipendi ceduti + 0,5
SOMMA_GIORNI = 60             # LEG170, DEC70: chi arriva con uno scambio sopra il tetto per tanti giorni non si somma
BIRD, AL_MINIMO, DRAFT, COMPLETAMENTO = "bird", "minimo", "draft", "completamento"   # eccezioni al tetto
# LEG086: tassa di lusso (solo NBA leggero)
SOGLIA_TASSA = 1.15           # soglia = tetto × 1,15
TASSA = 1.5                   # crediti per ogni unità di monte oltre la soglia
MALUS_TASSA = 2.0             # punti di fiducia della proprietà per ogni credito di tassa che la cassa non copre
EPS = 1e-9


@dataclass
class Contratto:
    stipendio: float
    durata: int          # stagioni firmate
    anni: int            # stagioni rimaste, compresa quella in corso o in arrivo
    esordiente: bool = False   # contratto da esordiente del draft annuale (LEG084)
    opzione: bool = False      # il club può ancora allungarlo di 2 stagioni
    prelazione: bool = False   # alla scadenza il club può tenerlo, se ha ancora l'età (LEG084)
    bird: bool = False         # firmato sopra il tetto con i diritti Bird (LEG085)
    minimo: bool = False       # contratto al minimo

    @property
    def scaduto(self):
        return self.anni <= 0

    def passa_stagione(self):
        self.anni -= 1


def firma_tecnico(stipendio, durata):
    return Contratto(stipendio=stipendio, durata=durata, anni=durata)


def stipendio_mercato(atteso, riferimento):
    """LEG083: stipendio che il mercato chiede per un valore atteso, rispetto al riferimento RIF (la forza media delle
    rotazioni): raddoppia ogni 6 punti, mai sotto il minimo."""
    return round(max(MINIMO, 2 ** ((atteso - riferimento) / RADDOPPIO)), 2)


def massimo(eta, valore_tetto):
    """LEG180: lo stipendio più alto che un giocatore può firmare: 25% del tetto fino a 25 anni, 30% fino a 28, poi
    35%. Senza tetto non c'è massimo."""
    if math.isinf(valore_tetto):
        return math.inf
    quota = next((q for limite, q in QUOTE_MASSIMO if eta <= limite), QUOTA_MASSIMO)
    return max(MINIMO, round(quota * valore_tetto, 2))


def durata_firmata(anni, stipendio, richiesta):
    """LEG181: le stagioni che il giocatore firma davvero, se gliene offrono «anni»: una sola se lo stipendio è sotto
    l'85% della sua richiesta (l'estate dopo torna sul mercato), al massimo 2 al minimo."""
    if stipendio < QUOTA_RICHIESTA * richiesta - EPS:
        return 1
    return min(anni, DURATA_MINIMO) if stipendio <= MINIMO + EPS else anni


def durata(eta_effettiva):
    """LEG083: 4 stagioni fino a 26 anni, 3 fino a 29, 2 fino a 32, poi 1."""
    return _per_eta(DURATE, eta_effettiva)


def durata_massima(eta_effettiva):
    """DEC41: la durata più lunga che l'utente può offrire: 5 stagioni fino a 24 anni, poi come la durata di mercato
    (4 fino a 26, 3 fino a 29, 2 fino a 32, poi 1)."""
    return _per_eta(DURATE_MASSIME, eta_effettiva)


def _per_eta(scala, eta_effettiva):
    for eta, stagioni in scala:
        if eta_effettiva <= eta:
            return stagioni
    return 1


def esordiente(numero, totale):
    """LEG084: contratto della scelta numero «numero» su «totale»: 3 stagioni, da 1,5 (la prima) al minimo
    (l'ultima), con opzione del club e prelazione."""
    quota = (numero - 1) / max(1, totale - 1)
    stipendio = round(ESORDIENTE_MASSIMO - quota * (ESORDIENTE_MASSIMO - MINIMO), 2)
    return Contratto(stipendio=stipendio, durata=DURATA_ESORDIENTE, anni=DURATA_ESORDIENTE, esordiente=True,
                     opzione=True, prelazione=True)


def opzione(k):
    """LEG084: il club esercita l'opzione: 2 stagioni in più a stipendio doppio; resta la prelazione."""
    return Contratto(stipendio=round(k.stipendio * AUMENTO_OPZIONE, 2), durata=OPZIONE, anni=OPZIONE, esordiente=True,
                     prelazione=True)


def tetto(modo, monte_medio):
    """LEG085: margine del modo × media dei monti ingaggi; infinito senza tetto."""
    margine = TETTI[modo]
    return math.inf if math.isinf(margine) else margine * monte_medio


def soglia_tassa(modo, valore_tetto):
    """LEG086: soglia della tassa di lusso; infinita se il modo non ha la tassa."""
    return valore_tetto * SOGLIA_TASSA if modo == NBA else math.inf


def tassa(modo, valore_tetto, monte):
    """LEG086: crediti di tassa di lusso per una stagione con questo monte."""
    return TASSA * max(0.0, monte - soglia_tassa(modo, valore_tetto)) if modo == NBA else 0.0


def firma_ammessa(modo, valore_tetto, monte, stipendio, eccezione=None):
    """LEG085: la firma rispetta le regole del tetto? monte: il monte del club senza questo contratto.
    Le scelte del draft e il completamento delle rose (al minimo) si firmano sempre; con NBA leggero si supera il
    tetto anche per un proprio giocatore con i diritti Bird e per un contratto al minimo."""
    if modo == NESSUNO or eccezione in (DRAFT, COMPLETAMENTO) or monte + stipendio <= valore_tetto + EPS:
        return True
    return modo == NBA and (eccezione == BIRD or stipendio <= MINIMO + EPS)


def scambio_ammesso(modo, valore_tetto, prima, ceduti, ricevuti):
    """LEG085: lo scambio rispetta le regole del tetto per un club che cede stipendi «ceduti» e riceve «ricevuti»?
    Con i tetti rigidi dopo lo scambio il club sta nel tetto o non alza il monte; con NBA leggero chi resta sopra il
    tetto riceve al massimo il 125% degli stipendi ceduti + 0,5."""
    dopo = prima - ceduti + ricevuti
    if modo == NESSUNO or dopo <= valore_tetto + EPS:
        return True
    if modo == NBA:
        return ricevuti <= massimo_ricevuto(ceduti) + EPS
    return dopo <= prima + EPS


def massimo_ricevuto(ceduti):
    """LEG085: con NBA leggero, sopra il tetto, gli stipendi che si possono ricevere per «ceduti»."""
    return SCAMBIO_QUOTA * ceduti + SCAMBIO_AGGIUNTA


def ammesso_senza_somma(sommabili, soli, ricevuti):
    """LEG170, DEC70: lo scambio di un club sopra il tetto regge senza sommare gli stipendi «soli» (di chi è appena
    arrivato con uno scambio) agli altri? Gli stipendi ricevuti si dividono tra i ceduti: ognuno va con l'insieme dei
    «sommabili» o con uno dei «soli», e ogni gruppo rispetta il 125% + 0,5 per conto suo. I giocatori sono al massimo
    3 per parte: si provano tutte le divisioni."""
    limiti = [massimo_ricevuto(sum(sommabili))] + [massimo_ricevuto(x) for x in soli]
    return any(all(sum(x for x, j in zip(ricevuti, gruppi) if j == k) <= limite + EPS
                   for k, limite in enumerate(limiti))
               for gruppi in itertools.product(range(len(limiti)), repeat=len(ricevuti)))

"""Contratto unico per giocatori, tecnici e staff (DEC15) e regole del tetto ingaggi (SPECIFICA, sezione 4,
«Contratti, tetto ingaggi e cassa»; LEG083-LEG086). Ripreso da mercato.py del calcio.

Modulo foglia: importa solo i valori delle regole votabili (regolamento.py). Le funzioni ricevono numeri (valore atteso, monte
ingaggi, tetto) e restituiscono numeri o contratti. Il controllo del tetto è uno solo (`firma_ammessa` per le firme,
`scambio_ammesso` per gli scambi) e conosce diritti Bird, contratti al minimo, scelte del draft e completamento delle
rose (DEC04: nel calcio le funzioni del tetto erano due e non sapevano delle eccezioni).
"""
import itertools
import math
from dataclasses import dataclass, replace
from typing import NamedTuple

import regolamento as rg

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
FOGLIO_MINIMO = 2             # LEG295: stagioni che un'offerta al restricted di un altro club deve avere almeno
# LEG084: esordienti del draft annuale, opzione del club
DURATA_ESORDIENTE = 3
ESORDIENTE_MASSIMO = 1.5      # la prima scelta; l'ultima dei primi GIRI_ESORDIENTI giri prende il minimo
GIRI_ESORDIENTI = 2           # il terzo giro, se c'è, firma al minimo (LEG246)
OPZIONE = 2                   # stagioni in più a scelta del club...
AUMENTO_OPZIONE = 2.0         # ...a stipendio doppio
# LEG281 (DEC131): chi decide, l'estate prima, se si gioca l'ultima stagione di un contratto
GIOCATORE, SQUADRA = "giocatore", "squadra"
ULTIME = ("", GIOCATORE, SQUADRA)      # "" = l'ultima stagione è sicura
PESO_ULTIMA = {"": 1.0, GIOCATORE: 1.07, SQUADRA: 0.93}   # quanto vale per il giocatore, in stipendio
# LEG284 (DEC132): i restricted, a cui il club di prima può pareggiare le offerte degli altri
ETA_RESTRICTED = 24           # fino a questa età, o alla fine del contratto da esordiente a ogni età
QUOTA_QUALIFICANTE = 1.25     # l'offerta qualificante: una stagione al 125% dell'ultimo stipendio
# LEG085: modi del tetto (DEC04): il tetto della prima stagione, in quota della media dei monti ingaggi. Con NBA leggero
# i club spendono presto più del tetto (diritti Bird): si parte un po' più in alto
NBA, STRETTO, NORMALE, LARGO, NESSUNO = rg.NBA, *rg.RIGIDI, rg.SENZA
TETTI = {NBA: 1.08, STRETTO: 1.00, NORMALE: 1.03, LARGO: 1.15, NESSUNO: math.inf}
# LEG235 (DEC102): ogni estate gli stipendi (minimo, esordienti, richieste) salgono del 3% e il tetto del 3%, un po' di
# più se i club hanno speso sopra il tetto e un po' di meno se hanno speso sotto; la lega può votare un aumento in più
AUMENTO = 0.03
LIMITI_AUMENTO = (0.02, 0.05)
PESO_SPESA = 0.5              # punti di aumento del tetto per ogni punto di spesa media sopra quella normale
SPESA_NORMALE = {NBA: 1.0, STRETTO: 0.95, NORMALE: 0.95, LARGO: 0.9, NESSUNO: 1.0}   # monte medio, in quota del tetto
# LEG236 (DEC103): contratti che cambiano ogni stagione, in quota dello stipendio della prima
VARIAZIONE_SUOI = 0.08        # con chi è (o era fino a quest'estate) nel club
VARIAZIONE_ALTRI = 0.05       # con chi arriva da fuori
VARIAZIONI = (0.0, VARIAZIONE_ALTRI, VARIAZIONE_SUOI, -VARIAZIONE_ALTRI, -VARIAZIONE_SUOI)
BIRD_STAGIONI = 2             # diritti Bird: in rosa da almeno 2 stagioni di fila (passano con lo scambio)
SCAMBIO_QUOTA = 1.25          # NBA leggero, sopra il tetto dopo uno scambio: si riceve al massimo il 125%...
SCAMBIO_AGGIUNTA = 0.5        # ...degli stipendi ceduti + 0,5
SOMMA_GIORNI = 60             # LEG170, DEC70: chi arriva con uno scambio sopra il tetto per tanti giorni non si somma
BIRD, AL_MINIMO, DRAFT, COMPLETAMENTO = "bird", "minimo", "draft", "completamento"   # eccezioni al tetto
MEDIO = "medio"               # LEG248: quella per uno svincolato a stipendio medio, se la lega l'ha votata
QUALIFICANTE = "qualificante"   # LEG284: quella a un restricted, con NBA leggero
RESTRICTED = "restricted"       # LEG295: al proprio restricted, fino alla sua offerta qualificante, per più stagioni
# LEG086, LEG247: tassa di lusso con NBA leggero: la soglia in quota del tetto e i crediti per ogni unità di monte in più
TASSE = {rg.LEGGERA: (1.25, 1.0), rg.NORMALE: (1.15, 1.5), rg.SEVERA: (1.10, 2.5)}
# LEG262 (DEC112): con i tetti rigidi c'è solo se la lega la vota; sopra il 115% non andrebbe quasi nessuno
TASSE_RIGIDE = {rg.LEGGERA: (1.05, 1.0), rg.NORMALE: (1.05, 1.5), rg.SEVERA: (1.05, 2.5)}
SENZA_TASSA = (math.inf, 0.0)
PUNTI_MASSIMO = {rg.BASSO: -0.05, rg.NORMALE: 0.0, rg.ALTO: 0.05}   # LEG247: lo stipendio massimo, in quota del tetto
QUOTA_MEDIO = 0.08            # LEG248: lo stipendio medio dell'eccezione, in quota del tetto
SECONDA_SOGLIA = 1.30         # LEG249: in quota del tetto
MALUS_TASSA = 2.0             # punti di fiducia della proprietà per ogni credito di tassa che la cassa non copre
EPS = 1e-9
MEZZO_CENTESIMO = 0.005      # gli stipendi si scrivono al centesimo


class Patto(NamedTuple):
    """LEG246: le regole sui soldi che la lega può votare e che servono dove si guarda il tetto."""
    tassa: str = rg.NORMALE
    massimo: str = rg.NORMALE
    eccezione: bool = False
    seconda_soglia: bool = False
    esordienti: int = DURATA_ESORDIENTE
    tassa_rigida: str = rg.ASSENTE


PATTO = Patto()


class Tetto(float):
    """Il tetto ingaggi di una stagione con il livello degli stipendi (LEG235): 1 all'inizio della carriera, poi sale
    ogni estate; e con le regole votate sui soldi (LEG246). Dove basta il numero vale come un numero."""

    def __new__(cls, valore, livello=1.0, patto=PATTO):
        x = super().__new__(cls, valore)
        x.livello, x.patto = livello, patto
        return x

    def __reduce__(self):
        return Tetto, (float(self), self.livello, self.patto)


def patto(valore_tetto):
    """LEG246: le regole sui soldi di quest'anno."""
    return getattr(valore_tetto, "patto", PATTO)


def livello(valore_tetto):
    """LEG235: quante volte gli stipendi di oggi valgono quelli della prima stagione."""
    return getattr(valore_tetto, "livello", 1.0)


def minimo(valore_tetto):
    """LEG235: lo stipendio minimo di quest'anno."""
    return round(MINIMO * livello(valore_tetto), 2)


@dataclass
class Contratto:
    stipendio: float     # della stagione in corso, o in arrivo d'estate
    durata: int          # stagioni firmate
    anni: int            # stagioni rimaste, compresa quella in corso o in arrivo
    esordiente: bool = False   # contratto da esordiente del draft annuale (LEG084)
    opzione: bool = False      # il club può ancora allungarlo di 2 stagioni
    prelazione: bool = False   # alla scadenza può essere un restricted a ogni età (LEG284)
    bird: bool = False         # firmato sopra il tetto con i diritti Bird (LEG085)
    minimo: bool = False       # contratto al minimo
    variazione: float = 0.0    # LEG236: quanto cambia ogni stagione, in quota dello stipendio della prima
    primo: float = 0.0         # stipendio della prima stagione, se cambia
    giovane: bool = False      # occupa un posto per i giovani, fuori dalla rosa (LEG253)
    ultima: str = ""           # LEG281: chi decide se si gioca l'ultima stagione; "" se è sicura o già decisa
    qualificante: bool = False   # è l'offerta qualificante: alla fine non è più un restricted (LEG284)
    firmate: tuple = ()        # LEG302: gli stipendi delle stagioni del contratto di prima, se è un prolungamento

    @property
    def scaduto(self):
        return self.anni <= 0

    @property
    def sicure(self):
        """LEG281: le stagioni che il club deve pagare comunque: non l'ultima, se decide lui."""
        return self.anni - (self.ultima == SQUADRA and self.anni > 1)

    @property
    def si_decide(self):
        """LEG282: finita questa stagione resta solo quella a scelta: si decide d'estate, nella fase dei rinnovi."""
        return bool(self.ultima) and self.anni == 2

    def fra(self, stagioni):
        """LEG236, LEG302: lo stipendio tra tante stagioni (0: quella di adesso)."""
        if not stagioni or not (self.variazione or self.firmate):
            return self.stipendio
        passate = self.durata - self.anni + stagioni
        if passate < len(self.firmate):
            return self.firmate[passate]
        return round(self.primo * (1 + self.variazione * (passate - len(self.firmate))), 2)

    @property
    def in_coda(self):
        """LEG302: quante delle stagioni che restano sono ancora del contratto di prima (0: quello nuovo è cominciato)."""
        return max(0, len(self.firmate) - (self.durata - self.anni))

    def passa_stagione(self):
        if self.anni > 1:
            self.stipendio = self.fra(1)
        self.anni -= 1


def nuovo(stipendio, anni, variazione=0.0, ultima="", **altro):
    """LEG236: un contratto che parte adesso; di una stagione sola non cambia mai e non ha opzioni (LEG281)."""
    variazione = variazione if anni > 1 else 0.0
    return Contratto(stipendio=stipendio, durata=anni, anni=anni, variazione=variazione,
                     primo=stipendio if variazione else 0.0, ultima=ultima if anni > 1 else "", **altro)


def scende(k, x):
    """LEG302: il contratto x, se cominciasse adesso al posto di k, darebbe meno di k in una stagione già firmata?"""
    return any(x.fra(j) < k.fra(j) - MEZZO_CENTESIMO for j in range(min(k.anni, x.anni)))


def prolunga(k, x):
    """LEG302: il contratto k con in coda le stagioni nuove di x: quelle già firmate restano come sono."""
    return replace(x, stipendio=k.stipendio, primo=x.stipendio, durata=k.anni + x.durata, anni=k.anni + x.anni, bird=k.bird,
                   firmate=tuple(k.fra(j) for j in range(k.anni)))


def gradito(medio, ultima=""):
    """LEG281: quanto vale per il giocatore uno stipendio medio, con l'ultima stagione a scelta sua o del club."""
    return medio * PESO_ULTIMA[ultima]


def chiesto(medio, ultima, minimo_, massimo_=math.inf):
    """LEG281: lo stipendio medio che vuole con quell'opzione chi senza opzioni chiede «medio» (per eccesso, al centesimo);
    mai fuori dai due limiti."""
    if not ultima:
        return medio
    return min(max(minimo_, math.ceil(medio / PESO_ULTIMA[ultima] * 100 - 1e-6) / 100), max(medio, massimo_))


def media(primo, anni, variazione=0.0):
    """LEG236: lo stipendio medio di un contratto: è quello che il giocatore guarda."""
    return round(primo * (1 + variazione * (anni - 1) / 2), 2) if variazione else primo


def prima_stagione(medio, anni, variazione=0.0):
    """LEG236: lo stipendio della prima stagione per arrivare a quella media (per eccesso, al centesimo)."""
    return math.ceil(medio / (1 + variazione * (anni - 1) / 2) * 100 - 1e-6) / 100 if variazione else medio


def firma_tecnico(stipendio, durata):
    return Contratto(stipendio=stipendio, durata=durata, anni=durata)


def stipendio_mercato(atteso, riferimento, livello_=1.0):
    """LEG083: stipendio che il mercato chiede per un valore atteso, rispetto al riferimento RIF (la forza media delle
    rotazioni): raddoppia ogni 6 punti, mai sotto il minimo; sale con il livello degli stipendi (LEG235)."""
    return round(livello_ * max(MINIMO, 2 ** ((atteso - riferimento) / RADDOPPIO)), 2)


def massimo(eta, valore_tetto):
    """LEG180: lo stipendio più alto che un giocatore può firmare: 25% del tetto fino a 25 anni, 30% fino a 28, poi
    35%; 5 punti in più o in meno se la lega l'ha votato (LEG247). Senza tetto non c'è massimo."""
    if math.isinf(valore_tetto):
        return math.inf
    quota = next((q for limite, q in QUOTE_MASSIMO if eta <= limite), QUOTA_MASSIMO) + PUNTI_MASSIMO[patto(valore_tetto).massimo]
    return max(minimo(valore_tetto), round(quota * valore_tetto, 2))


def durata_firmata(anni, stipendio, richiesta, minimo_=MINIMO):
    """LEG181: le stagioni che il giocatore firma davvero, se gliene offrono «anni»: una sola se lo stipendio è sotto
    l'85% della sua richiesta (l'estate dopo torna sul mercato), al massimo 2 al minimo. stipendio: la media delle
    stagioni (LEG236); minimo_: quello di quest'anno."""
    if stipendio < QUOTA_RICHIESTA * richiesta - EPS:
        return 1
    return min(anni, DURATA_MINIMO) if stipendio <= minimo_ + EPS else anni


def durata(eta_effettiva):
    """LEG083: 4 stagioni fino a 26 anni, 3 fino a 29, 2 fino a 32, poi 1."""
    return _per_eta(DURATE, eta_effettiva)


def cifra(x):
    """Un numero scritto all'italiana, con al massimo due decimali."""
    return f"{round(x, 2):g}".replace(".", ",")


def quanti(n, uno, tanti):
    """«1 partita», «3 partite»."""
    return f"{n} {uno if n == 1 else tanti}"


def in_crediti(x):
    """«1 credito», «2,5 crediti»."""
    return quanti(1 if cifra(x) == "1" else cifra(x), "credito", "crediti")


def in_stagioni(n):
    return quanti(n, "stagione", "stagioni")


def durata_tra(minimo, massimo):
    """Quanto può durare un contratto, a parole."""
    return f"dura {in_stagioni(minimo)}" if minimo == massimo else f"dura da {minimo} a {massimo} stagioni"


def durata_massima(eta_effettiva):
    """DEC41: la durata più lunga che l'utente può offrire: 5 stagioni fino a 24 anni, poi come la durata di mercato
    (4 fino a 26, 3 fino a 29, 2 fino a 32, poi 1)."""
    return _per_eta(DURATE_MASSIME, eta_effettiva)


def _per_eta(scala, eta_effettiva):
    for eta, stagioni in scala:
        if eta_effettiva <= eta:
            return stagioni
    return 1


def esordiente(numero, totale, valore_tetto=None):
    """LEG084: contratto della scelta numero «numero» su «totale»: 3 stagioni (o quelle votate, LEG247), da 1,5 (la prima)
    al minimo (l'ultima e quelle dopo: il terzo giro, LEG246), al livello degli stipendi di quest'anno (LEG235), con
    opzione del club; alla fine può essere un restricted (LEG284)."""
    livello_, anni = livello(valore_tetto), patto(valore_tetto).esordienti
    quota = min(1.0, (numero - 1) / max(1, totale - 1))
    stipendio = round(livello_ * (ESORDIENTE_MASSIMO - quota * (ESORDIENTE_MASSIMO - MINIMO)), 2)
    return Contratto(stipendio=stipendio, durata=anni, anni=anni, esordiente=True,
                     opzione=True, prelazione=True)


def esordiente_in_corso(numero, totale, passate):
    """LEG300: il contratto di chi è stato scelto «passate» stagioni prima dell'inizio della carriera, con quelle che gli
    restano. Finite le prime vale come se il club avesse già esercitato l'opzione, ed è all'ultima."""
    k = esordiente(numero, totale)
    k.anni -= passate
    if k.anni <= 0:
        k = opzione(k)
        k.anni = 1
    return k


def opzione(k):
    """LEG084: il club esercita l'opzione: 2 stagioni in più a stipendio doppio; alla fine può essere un
    restricted (LEG284)."""
    return Contratto(stipendio=round(k.stipendio * AUMENTO_OPZIONE, 2), durata=OPZIONE, anni=OPZIONE, esordiente=True,
                     prelazione=True)


def qualificante(k, eta, valore_tetto):
    """LEG284: l'offerta qualificante a chi ha finito il contratto k: il 125% dell'ultimo stipendio, tra il minimo e il
    massimo di quest'anno."""
    return min(massimo(eta, valore_tetto), max(minimo(valore_tetto), round(QUOTA_QUALIFICANTE * k.stipendio, 2)))


def tetto(modo, monte_medio):
    """LEG085: il tetto della prima stagione: margine del modo × media dei monti ingaggi; infinito senza tetto."""
    margine = TETTI[modo]
    return math.inf if math.isinf(margine) else margine * monte_medio


def aumento(modo, valore_tetto, monte_medio):
    """LEG235: di quanto sale il tetto l'estate dopo una stagione con questi monti: 3%, più mezzo punto per ogni punto
    speso in media oltre la spesa normale con quel modo, tra il 2 e il 5%."""
    spesa = monte_medio / (SPESA_NORMALE[modo] * valore_tetto) - 1 if math.isfinite(valore_tetto) else 0.0
    return max(LIMITI_AUMENTO[0], min(LIMITI_AUMENTO[1], AUMENTO + PESO_SPESA * spesa))


def prossimo_tetto(modo, valore_tetto, monte_medio, in_piu=0.0):
    """LEG235: il tetto dell'estate dopo. in_piu: l'aumento votato dalla lega (LEG216), che alza insieme il tetto e il
    livello degli stipendi."""
    return Tetto(valore_tetto * (1 + aumento(modo, valore_tetto, monte_medio) + in_piu),
                 livello(valore_tetto) * (1 + AUMENTO + in_piu), patto(valore_tetto))


def regole_tassa(modo, valore_tetto):
    """LEG086, LEG247, LEG262: la tassa di lusso di quest'anno: la soglia in quota del tetto e i crediti per ogni unità di
    monte in più. Con NBA leggero c'è sempre, con i tetti rigidi se la lega l'ha votata, senza tetto mai."""
    if modo == NBA:
        return TASSE[patto(valore_tetto).tassa]
    return TASSE_RIGIDE.get(patto(valore_tetto).tassa_rigida, SENZA_TASSA) if modo != NESSUNO else SENZA_TASSA


def soglia_tassa(modo, valore_tetto):
    """LEG086, LEG247: soglia della tassa di lusso; infinita se la tassa non c'è."""
    return valore_tetto * regole_tassa(modo, valore_tetto)[0]


def aliquota(modo, valore_tetto):
    """LEG086, LEG247: crediti di tassa per ogni unità di monte oltre la soglia."""
    return regole_tassa(modo, valore_tetto)[1]


def tassa(modo, valore_tetto, monte):
    """LEG086: crediti di tassa di lusso per una stagione con questo monte."""
    return aliquota(modo, valore_tetto) * max(0.0, monte - soglia_tassa(modo, valore_tetto))


def seconda_soglia(modo, valore_tetto):
    """LEG249: la soglia oltre la quale ci sono altri limiti; infinita se la lega non l'ha votata."""
    return valore_tetto * SECONDA_SOGLIA if modo == NBA and patto(valore_tetto).seconda_soglia else math.inf


def medio(modo, valore_tetto, monte):
    """LEG248: lo stipendio più alto che un club con questo monte può dare con l'eccezione per gli svincolati; 0 se la
    lega non l'ha votata o se con quella firma supererebbe la seconda soglia (LEG249)."""
    if modo == NESSUNO or not patto(valore_tetto).eccezione or math.isinf(valore_tetto):
        return 0.0
    quanto = round(QUOTA_MEDIO * valore_tetto, 2)
    return quanto if monte + quanto <= seconda_soglia(modo, valore_tetto) + EPS else 0.0


def firma_ammessa(modo, valore_tetto, monte, stipendio, eccezione=None):
    """LEG085: la firma rispetta le regole del tetto? monte: il monte del club senza questo contratto.
    Le scelte del draft e il completamento delle rose (al minimo) si firmano sempre; con NBA leggero si supera il
    tetto anche per un proprio giocatore con i diritti Bird, per l'offerta qualificante (LEG284), per un proprio
    restricted fino a quell'importo (LEG295: chi chiama passa RESTRICTED solo se ci sta) e per un contratto al minimo;
    con ogni tetto, se la lega l'ha votata, con l'eccezione per gli svincolati (LEG248: chi chiama passa MEDIO solo se
    il club l'ha ancora)."""
    if modo == NESSUNO or eccezione in (DRAFT, COMPLETAMENTO) or monte + stipendio <= valore_tetto + EPS:
        return True
    if eccezione == MEDIO and stipendio <= medio(modo, valore_tetto, monte) + EPS:
        return True
    return modo == NBA and (eccezione in (BIRD, QUALIFICANTE, RESTRICTED) or stipendio <= minimo(valore_tetto) + EPS)


def scambio_ammesso(modo, valore_tetto, prima, ceduti, ricevuti):
    """LEG085: lo scambio rispetta le regole del tetto per un club che cede stipendi «ceduti» e riceve «ricevuti»?
    Con i tetti rigidi dopo lo scambio il club sta nel tetto o non alza il monte; con NBA leggero chi resta sopra il
    tetto riceve al massimo il 125% degli stipendi ceduti + 0,5, e chi resta sopra la seconda soglia (LEG249) non più di
    quello che cede."""
    dopo = prima - ceduti + ricevuti
    if modo == NESSUNO or dopo <= valore_tetto + EPS:
        return True
    if modo == NBA:
        if dopo > seconda_soglia(modo, valore_tetto) + EPS:
            return ricevuti <= ceduti + EPS
        return ricevuti <= massimo_ricevuto(ceduti, livello(valore_tetto)) + EPS
    return dopo <= prima + EPS


def massimo_ricevuto(ceduti, livello_=1.0):
    """LEG085: con NBA leggero, sopra il tetto, gli stipendi che si possono ricevere per «ceduti»."""
    return SCAMBIO_QUOTA * ceduti + SCAMBIO_AGGIUNTA * livello_


def uno_per_uno(ceduti, ricevuti):
    """LEG249: sopra la seconda soglia gli stipendi non si sommano: ogni giocatore che arriva costa al massimo quanto uno
    di quelli che partono, e ognuno di loro vale per uno solo."""
    ceduti = sorted(ceduti, reverse=True)
    return len(ricevuti) <= len(ceduti) and all(r <= x + EPS for r, x in zip(sorted(ricevuti, reverse=True), ceduti))


def ammesso_senza_somma(sommabili, soli, ricevuti, livello_=1.0):
    """LEG170, DEC70: lo scambio di un club sopra il tetto regge senza sommare gli stipendi «soli» (di chi è appena
    arrivato con uno scambio) agli altri? Gli stipendi ricevuti si dividono tra i ceduti: ognuno va con l'insieme dei
    «sommabili» o con uno dei «soli», e ogni gruppo rispetta il 125% + 0,5 per conto suo. I giocatori sono al massimo
    3 per parte: si provano tutte le divisioni."""
    limiti = [massimo_ricevuto(sum(sommabili), livello_)] + [massimo_ricevuto(x, livello_) for x in soli]
    return any(all(sum(x for x, j in zip(ricevuti, gruppi) if j == k) <= limite + EPS
                   for k, limite in enumerate(limiti))
               for gruppi in itertools.product(range(len(limiti)), repeat=len(ricevuti)))

"""Scambi tra club (SPECIFICA, sezione 4, «Scambi»; LEG092-LEG095). Ripreso da scambi.py del calcio, con la rotazione
al posto dell'undici, la regola del 125%, la tassa di lusso, i diritti Bird che passano con il giocatore e la
lotteria nel valore delle scelte.

- Finestre: in estate tra draft e svincolati; in stagione da inizio stagione alla fine di metà stagione, con un
  giro di scambi tra club del computer a ogni giornata e l'ultimo a metà stagione (DEC54). L'utente propone quanto
  vuole (DEC55).
- Con NBA leggero chi è arrivato con uno scambio in un club sopra il tetto per 60 giorni non si somma agli altri
  ceduti (LEG170, DEC70); da solo si scambia sempre.
- Elementi: giocatori sotto contratto, scelte del prossimo draft (club.Scelta), crediti della cassa (Crediti).
- Il club del computer valuta lo scambio come cambiamento della propria squadra secondo il suo orizzonte, con le
  sue stime per i giocatori degli altri (club.stima) e senza errori per i propri (DEC34): forza della rotazione, un
  poco la panchina, lo spazio nel tetto, la tassa, i crediti e il costo d'inserimento dei nuovi. Chi arriva da un
  altro club vale un po' meno, secondo l'incertezza (DEC30). Accetta se guadagna almeno la soglia (più il rialzo per
  ogni rifiuto già dato all'utente nella finestra, DEC55) e se, secondo lui, l'altro non guadagna di più. Le stime sono
  fisse per club e giocatore: la stessa proposta riceve la stessa risposta.
- DEC80: ogni club del computer punta al titolo, è in equilibrio o ricostruisce, e da questo dipende il suo orizzonte
  (LEG182); aggiunge un giocatore per far quadrare gli stipendi (LEG183) e cerca una squadra a chi chiede la cessione
  (LEG184).
- Tutto quello che serve alle valutazioni (modo e valore del tetto, RIF, cassa, scelte previste, inserimento,
  assenze, caso) sta in un Quadro, preparato da stagione.py per ogni finestra.
- Ricerca di scambi (LEG168, DEC65): l'utente mette sul mercato giocatori e scelte e ogni club del computer
  interessato risponde con l'offerta migliore per sé che accetterebbe e che, secondo la stima pubblica, conviene
  anche all'utente. Se a fermarla sono i posti in rosa, gli stipendi o i ruoli dell'utente, si dice (LEG312, DEC149).
- «Che cosa volete per lui?» (LEG278, DEC129): l'utente sceglie giocatori e scelte di un club del computer e lui dice
  che cosa vorrebbe in cambio, con al massimo tre richieste diverse.
- Scambi a 3 o 4 squadre (LEG279-LEG280, DEC130): l'utente decide dove va ogni giocatore, scelta e credito; ogni club ci
  sta con le stesse regole e lo stesso giudizio di uno scambio a due, e se qualcuno dice no dice che cosa gli manca.
"""
import functools
import math
from collections import Counter
from dataclasses import dataclass, field
from datetime import timedelta
from types import SimpleNamespace
from typing import NamedTuple

import calendario as cal
import cassa as cs
import club
import contratti as ct
import costanti as c
import direttore as dr
import draft
import giocatori as gm
import mercato as mc
import umore as um

# LEG092: finestre e regole
MASSIMO_PER_PARTE = 3
MASSIMO_SCELTE = 4         # DEC57: scelte (e diritti di scambio) per parte; prima 2
TENTATIVI_ESTATE = 3       # proposte che ogni club del computer prova agli altri all'apertura della finestra estiva
TENTATIVI_META = 2         # e nell'ultimo giro di metà stagione
RICEVUTE_MASSIME = 3       # proposte del computer all'utente aperte in una finestra, una per club
# DEC54: in stagione, dopo ogni giornata fino a metà campionato
TENTATIVO_GIORNATA = 0.1  # probabilità che un club del computer provi uno scambio con gli altri
SCAMBI_PER_CLUB = 3        # DEC80, LEG183: scambi tra loro che un club del computer conclude al massimo in una finestra
PROVA_CESSIONE = 0.25      # LEG184: probabilità, dopo una giornata, che un club cerchi una squadra a chi ha chiesto la cessione
PROVE_UTENTE_GIORNATA = 1  # club del computer, a caso, che dopo ogni giornata provano una proposta all'utente
RICEVUTE_GIORNATE = 3      # in stagione una proposta ricevuta vale per 3 giornate
SOGLIA_RIPENSA = 0.0       # LEG270: la ritira solo se ormai ci perderebbe: con la SOGLIA sparirebbe per un'oscillazione
PASSO_CREDITI = 0.5        # i crediti si arrotondano a questo passo
# LEG182 (DEC80): progetto di ogni club del computer, dal posto atteso in classifica finale
CONTENDE, EQUILIBRIO, RICOSTRUISCE = "contende", "equilibrio", "ricostruisce"
QUOTA_PROGETTO = 0.25      # il primo quarto punta al titolo, l'ultimo ricostruisce
ORIZZONTE_CONTENDE = 2     # negli scambi chi punta al titolo guarda al massimo così lontano, scelte comprese
ORIZZONTE_RICOSTRUISCE = 4 # chi ricostruisce almeno così
# LEG093: valutazione
SOGLIA = 0.2               # punti di forza che il club del computer vuole guadagnare
RIALZO = 0.05              # DEC55: in più per ogni rifiuto già dato all'utente da quel club nella finestra
SOGLIA_CESSIONE = 0.0      # LEG184: gli basta non perderci se dà via chi ha chiesto la cessione
PESO_PANCHINA = 0.1
PANCHINA = 4               # i migliori fuori dalla rotazione che contano
RIMPIAZZO = 10.0           # una riserva vale per quanto supera RIF meno questi punti
RIMPIAZZI_POSIZIONE = 2    # LEG297: giocatori di rimpiazzo per posizione che d'estate un club sa di trovare sul mercato
PESO_SPAZIO = 0.03         # punti per credito liberato nel tetto, al livello degli stipendi dell'inizio (LEG235)
INSERIMENTO = 0.06         # punti per giocatore nuovo della rotazione, per punto di affiatamento sopra il riferimento
AFFIATAMENTO_RIF = 55.0
# LEG094: il giovane preso con la scelta numero k arriva in media a un picco di a − b·ln k, con questa deviazione, in un
# draft con la classe di riferimento (misurati il 31 dicembre 2026 su 2322 scelte di 6 leghe da 12 a 30 squadre, dopo
# l'aumento di LEG232: a 24 squadre scelta 1 circa 83, 10 circa 69, 24 circa 64, 48 circa 60)
SCELTA_PICCO = (83.1, 5.9)
SCELTA_DEVIAZIONE = 5.4
SCELTA_CLASSE = 96         # giovani della classe di riferimento: con 24 squadre e 2 giri
# LEG094, DEC57: le scelte contano a parte, per il giocatore atteso al suo picco; numero di scelta come distribuzione
PESO_SCELTA = 0.07         # punti di forza per punto del picco atteso sopra RIF − 10, con l'orizzonte pieno (DEC150)
ORIZZONTE_SCELTE = 3       # per le scelte un club guarda almeno 3 stagioni: le tiene anche per gli scambi
ORIZZONTE_PIENO = 5        # con 5 stagioni (l'orizzonte più lungo dei direttori) la scelta vale per intero
SCONTO_ANNO = 0.8          # una scelta vale così di meno per ogni draft più in là
SIGMA_POSTO = 0.2          # deviazione del posto in classifica finale, in squadre: 0,2·n·√(parte di stagione che resta)
PESO_ANNO = 0.5            # per ogni draft più in là il posto di oggi conta la metà (il resto è a caso)
# LEG095: controproposte e proposte del computer
MARGINE_CONTRO = 0.5       # la controproposta deve rendere al club anche questo in più
BERSAGLI = 10              # giocatori degli altri club che il proponente considera (DEC69; prima 8)
BERSAGLI_RISERVE = 2       # per club: riserve dell'altro tra i bersagli
BERSAGLI_TITOLARI = 1      # per club: giocatori della rotazione dell'altro tra i bersagli
MARGINE_BERSAGLIO = 1.0    # un bersaglio vale almeno tanto più del giocatore più debole del suo ruolo in rotazione
CEDIBILI_IA = 4            # riserve del proponente tra cui sceglie che cosa offrire
SCELTE_IA = 4              # scelte del proponente tra cui sceglie che cosa offrire: quelle che valgono di più per lui
ZAVORRE = 3                # LEG183: giocatori diversi con cui prova a far quadrare gli stipendi di un'offerta
AGGIUNTE = 2               # offerte quasi buone che il proponente prova a migliorare
SOGLIA_UTENTE = 0.0        # proposte all'utente: quanto l'utente ci guadagna secondo la stima pubblica
# LEG168, DEC65: ricerca di scambi
RICERCA_CANDIDATI = 8      # elementi con cui il club allarga un'offerta: quelli che valgono di più all'utente per quanto
                           # costano al club
RICERCA_FASCIO = 4         # offerte quasi buone che il club allarga a ogni giro
RICERCA_GIRI = 4           # elementi al massimo nell'offerta del club, crediti a parte
RICERCA_OFFERTE = 10       # offerte che l'utente vede, dalla migliore per lui
# LEG312 (DEC149): che cosa ferma, dalla parte dell'utente, un'offerta che a un club piacerebbe fare
POSTO, CORTA, STIPENDI, RUOLI_PIENI = "posto", "corta", "stipendi", "ruoli"
# LEG278 (DEC129): «Che cosa volete per lui?», la ricerca al contrario: che cosa un club vuole dall'utente
PREZZI = 3                 # richieste diverse che il club fa, al massimo
PREZZO_SCARTO = 1.0        # le altre costano all'utente, secondo la stima pubblica, al massimo tanto più della prima
PREZZO_VALORE = "Niente di quello che hai ci basterebbe."
PREZZO_REGOLE = "Qualcosa di tuo ci piacerebbe, ma con gli stipendi e le rose di adesso nessuno scambio è in regola."
# LEG279-LEG280 (DEC130): scambi a 3 o 4 squadre, solo dell'utente
SQUADRE_SCAMBIO = 4        # club in uno scambio al massimo, quello dell'utente compreso
MASSIMO_RICEVUTI = 6       # giocatori che un club riceve al massimo in uno scambio a più squadre
REPARTI = {c.GUARDIA: "tra le guardie", c.ALA: "tra le ali", c.CENTRO: "sotto canestro"}
PRUDENZA = 0.25            # DEC30: a chi arriva da un altro club si toglie un quarto dell'incertezza su di lui
CALO_REPARTO = 0.1         # «Ci indebolisce …» se la rotazione perde forza e un ruolo perde almeno tanto
TASSA_TROPPO_ALTA = "La tassa di lusso costerebbe più della nostra cassa."
EPS = 1e-9


class Crediti:
    """Crediti della cassa come elemento di uno scambio (LEG092): da una parte sola, entro il disponibile."""

    def __init__(self, importo):
        self.importo = round(float(importo), 2)
        self.id = f"CR{self.importo:g}"
        self.nome = f"{self.importo:g} {'credito' if self.importo == 1 else 'crediti'}".replace(".", ",")


@dataclass
class Quadro:
    """Quello che serve alle valutazioni di una finestra."""
    modo: str
    tetto: float
    rif: float
    par: cs.Parametri
    rnd: object
    squadre: int                                  # numero di club della lega
    posti: dict = field(default_factory=dict)     # numero del club → posto atteso in classifica finale (1 = primo)
    sigma: float = 0.0                            # deviazione del posto per il prossimo draft (LEG094)
    prossimo: int = 0                             # il prossimo draft (DEC57)
    lotteria: str = draft.MODERNA
    qualificate: int = 8                          # squadre ai playoff
    play_in: bool = True                          # con il play-in (serve alla lotteria 3-2-1, LEG165)
    giri: int = 2                                 # giri del draft annuale
    tutte: list = field(default_factory=list)     # tutti i club, per le scelte impegnate (LEG162)
    inserimento: dict = field(default_factory=dict)   # numero del club → costo per giocatore nuovo della rotazione
    assenze: dict = field(default_factory=dict)   # id → parte del resto della stagione che salterà
    meta: bool = False                            # finestra della stagione in corso (DEC54)
    giornata: int = -1                            # giornata in cui è stato preparato
    oggi: object = None                           # LEG170: il giorno del calendario (LEG156); None in estate
    chiude: object = None                         # LEG255: il giorno in cui si chiudono gli scambi della stagione
    gruppi: int = 1                               # LEG259: 2 con le conference
    prime: bool = False                           # LEG252: non si resta senza prima scelta per due draft di fila
    estate: bool = False                          # LEG297: contratti scaduti e mercato da fare: rose ancora da completare
    numeri: dict = field(default_factory=dict)    # LEG296: (origine, giro) → numero delle scelte di quest'anno, a lotteria fatta
    novelli: dict = field(default_factory=dict)   # LEG296: id → numero della scelta dei giovani presi in questo draft
    usate: set = field(default_factory=set)       # LEG296: club che in questo draft hanno già usato una prima scelta
    tappa: object = None                          # LEG296: a che punto è l'estate quando è stato preparato
    cache: dict = field(default_factory=dict, repr=False, compare=False)

    def __getstate__(self):
        stato = dict(self.__dict__)
        stato["cache"] = {}
        return stato


@dataclass
class Finestra:
    """Stato di una finestra di scambi: proposte e rifiuti per club, proposte ricevute dall'utente, esiti. meta: la
    finestra della stagione in corso (DEC54), da inizio stagione alla fine di metà stagione."""
    meta: bool = False
    proposte: dict = field(default_factory=dict)   # club → proposte dell'utente (senza limite, DEC55)
    rifiuti: dict = field(default_factory=dict)    # club → rifiuti già dati all'utente
    esiti: list = field(default_factory=list)
    ricevute: list = field(default_factory=list)   # {club, cede_u, cede_s, giornata}: proposte del computer all'utente
    contro: dict = field(default_factory=dict)     # club → (cede_u, cede_s): controproposta aperta
    computer: list = field(default_factory=list)   # scambi tra club del computer
    conclusi: set = field(default_factory=set)     # club del computer che hanno già concluso uno scambio tra loro
    aperta: bool = True
    ritirate: list = field(default_factory=list)   # LEG270: (giornata, club) delle proposte ritirate


# ---------------------------------------------------------------- elementi

def giocatori(cede):
    return [x for x in cede if isinstance(x, gm.Giocatore)]


def scelte_in(cede):
    """Scelte e diritti di scambio (DEC58)."""
    return [x for x in cede if isinstance(x, (club.Scelta, club.Diritto))]


def crediti(cede):
    return sum(x.importo for x in cede if isinstance(x, Crediti))


def con_crediti(cede, importo):
    """cede con i crediti portati a «importo» (0: senza crediti)."""
    resto = [x for x in cede if not isinstance(x, Crediti)]
    return resto + [Crediti(importo)] if importo > EPS else resto


def arrotonda_su(x, passo=PASSO_CREDITI):
    return math.ceil(x / passo - EPS) * passo


def crediti_massimi(s):
    """DEC78: quanti crediti il club può mettere in uno scambio, a passi di 0,5: il disponibile arrotondato in giù."""
    return math.floor(cs.disponibile(s) / PASSO_CREDITI + EPS) * PASSO_CREDITI


def stipendi(cede):
    """Gli stipendi dei giocatori ceduti; un giovane appena scelto, finché non firma, non conta (LEG296)."""
    return sum(g.contratto.stipendio for g in giocatori(cede) if g.contratto is not None)


def paghe(cede):
    """Lo stipendio di ogni giocatore ceduto che ha un contratto."""
    return [g.contratto.stipendio for g in giocatori(cede) if g.contratto is not None]


def cedibile(q, g):
    """Se il giocatore può entrare in uno scambio: è sotto contratto, o è un giovane appena scelto che non ha ancora
    firmato (LEG296)."""
    return g.contratto.anni > 0 if g.contratto is not None else g.id in q.novelli


def valutata(s):
    """I giocatori del club: quelli che contano nella rotazione e in panchina (le scelte si valutano a parte,
    LEG094)."""
    return list(s.rosa)


def dopo(elementi, cede, riceve):
    via = {x.id for x in cede}
    return [x for x in elementi if x.id not in via] + [x for x in riceve if not isinstance(x, Crediti)]


# ---------------------------------------------------------------- scelte del draft (LEG094)

@functools.cache
def numeri_lotteria(pesi, estratte):
    """Per ogni partecipante alla lotteria (in ordine dal peggiore) la probabilità di ogni numero di scelta (da 1),
    con le prime «estratte» scelte estratte con quei pesi (tupla) e le altre in ordine. Una volta sola per pesi."""
    n = len(pesi)
    if estratte >= n and len(set(pesi)) <= 1:     # 1985 (DEC56): tutte uguali, tutto l'ordine estratto
        return tuple((1.0 / n,) * n for _ in range(n))
    tabella = [[0.0] * n for _ in range(n)]
    quante = min(estratte, n)
    insiemi = {}                       # estratti (senza ordine) → probabilità: decide il posto degli altri

    def giro(totale, presi, p):
        if len(presi) == quante:
            for k, i in enumerate(presi):
                tabella[i][k] += p
            chiave = frozenset(presi)
            insiemi[chiave] = insiemi.get(chiave, 0.0) + p
            return
        for i in range(n):
            if i not in presi:
                giro(totale - pesi[i], presi + (i,), p * pesi[i] / totale)

    giro(float(sum(pesi)), (), 1.0)
    for presi, p in insiemi.items():
        prima = 0
        for i in range(n):
            if i in presi:
                prima += 1
            else:
                tabella[i][quante + i - prima] += p
    return tuple(tuple(r) for r in tabella)


@functools.cache
def numeri_321(pesi, retrocesse, limite):
    """LEG165: per ogni partecipante alla lotteria 3-2-1 (in ordine dal peggiore) la probabilità di ogni numero di
    scelta (da 1), con tutto l'ordine estratto e le prime «retrocesse» mai oltre «limite». I partecipanti con le stesse
    palline (e lo stesso limite) sono uguali: si conta su quanti ne restano di ogni gruppo. Senza le scelte riservate a
    chi ha già avuto la prima o le prime 5 (che dipendono dai club, non dal posto)."""
    n = len(pesi)
    gruppi = []                                    # (palline, retrocesse?, posti in lotteria)
    for i, w in enumerate(pesi):
        chiave = (w, i < retrocesse)
        if gruppi and gruppi[-1][:2] == chiave:
            gruppi[-1][2].append(i)
        else:
            gruppi.append((w, i < retrocesse, [i]))
    tabella = [[0.0] * n for _ in range(n)]
    stati = {tuple(len(g[2]) for g in gruppi): 1.0}
    for k in range(1, n + 1):
        dopo = {}
        for conti, p in stati.items():
            r = sum(q for q, g in zip(conti, gruppi) if g[1])
            obbligo = r > 0 and r >= limite - k + 1     # le retrocesse rimaste servono tutte da qui al limite
            scelte = [(j, q * g[0]) for j, (q, g) in enumerate(zip(conti, gruppi)) if q and (g[1] or not obbligo)]
            totale = sum(w for _, w in scelte)
            for j, w in scelte:
                pj = p * w / totale
                for i in gruppi[j][2]:              # chi resta del gruppo è uno qualsiasi del gruppo
                    tabella[i][k - 1] += pj / len(gruppi[j][2])
                nuovi = conti[:j] + (conti[j] - 1,) + conti[j + 1:]
                dopo[nuovi] = dopo.get(nuovi, 0.0) + pj
        stati = dopo
    return tuple(tuple(r) for r in tabella)


def attese_lotteria(pesi, estratte):
    """Numero di scelta atteso di ogni partecipante alla lotteria (in ordine dal peggiore)."""
    return tuple(sum(k * p for k, p in enumerate(r, start=1)) for r in numeri_lotteria(tuple(pesi), estratte))


def posti_attesi(squadre, classifica=None):
    """LEG094: il posto atteso in classifica finale di ogni club (1 = primo): in estate e a inizio stagione dalla
    forza delle rose, in stagione dalla classifica (squadre dalla prima all'ultima)."""
    ordine = (sorted(squadre, key=lambda s: (-s.forza(), s.numero)) if classifica is None else list(classifica))
    return {s.numero: i for i, s in enumerate(ordine, start=1)}


def distribuzione_posto(q, numero, t):
    """LEG094: probabilità di ogni posto in classifica finale (da 1) del club per il draft tra t anni (0 = il
    prossimo): normale attorno al posto atteso, con deviazione q.sigma per il prossimo draft e 0,2·n per gli altri,
    e per ogni draft più in là metà del peso al caso."""
    chiave = ("posto", numero, t)
    if chiave in q.cache:
        return q.cache[chiave]
    n = q.squadre
    centro = q.posti.get(numero, (n + 1) / 2)
    sigma = q.sigma if t <= 0 else SIGMA_POSTO * n
    if sigma < 1e-6:
        base = [1.0 if r == round(centro) else 0.0 for r in range(1, n + 1)]
    else:
        base = [math.exp(-0.5 * ((r - centro) / sigma) ** 2) for r in range(1, n + 1)]
    somma = sum(base)
    peso = PESO_ANNO ** max(0, t)
    esito = q.cache[chiave] = [peso * b / somma + (1 - peso) / n for b in base]
    return esito


def distribuzione_scelta(q, origine, giro, anno):
    """LEG094: {numero di scelta: probabilità} della scelta del club «origine» (al primo giro da 1 a n, con la
    lotteria del formato della carriera tra chi è fuori dai playoff; al secondo da n + 1 a 2n, in ordine inverso). A
    lotteria fatta il numero di quelle di quest'anno si sa già (LEG296)."""
    if anno == q.prossimo and (origine, giro) in q.numeri:
        return {q.numeri[(origine, giro)]: 1.0}
    chiave = ("scelta", origine, giro, anno)
    if chiave in q.cache:
        return q.cache[chiave]
    n, dentro = q.squadre, q.qualificate
    posti = distribuzione_posto(q, origine, anno - q.prossimo)
    esito = {}
    if draft.modo_lotteria(q.lotteria) == draft.TRE_DUE_UNO:
        esito = q.cache[chiave] = distribuzione_321(q, posti, giro)
        return esito
    if giro >= 2:
        for r, p in enumerate(posti, start=1):
            k = (giro - 1) * n + n - r + 1
            esito[k] = esito.get(k, 0.0) + p
    else:
        partecipanti, pesi, estratte = draft.lotteria_di(q.lotteria, list(range(max(0, n - dentro))))
        tabella = numeri_lotteria(tuple(pesi), estratte) if partecipanti else ()
        for r, p in enumerate(posti, start=1):
            if p <= 0:
                continue
            j = n - r                       # tra chi è fuori: 0 = il peggiore
            if r <= dentro:
                esito[n - r + 1] = esito.get(n - r + 1, 0.0) + p
            elif j < len(partecipanti):
                for k, pk in enumerate(tabella[j], start=1):
                    esito[k] = esito.get(k, 0.0) + p * pk
            else:
                esito[j + 1] = esito.get(j + 1, 0.0) + p
    q.cache[chiave] = esito
    return esito


def distribuzione_321(q, posti, giro):
    """LEG094, LEG165: {numero di scelta: probabilità} con la lotteria 3-2-1, dai posti in classifica finale. Le
    dirette fuori dalla lotteria scelgono in ordine inverso dopo di essa; la settima e l'ottava vincono la loro gara
    del play-in una volta su due (chi vince sceglie per primo dopo la lotteria, chi perde va in lotteria con una
    pallina); nona e decima vanno in lotteria con due palline, chi è fuori dal play-in con tre (le retrocesse due). Al
    secondo giro chi era in lotteria sceglie in ordine inverso di quello uscito, gli altri come al primo."""
    n, dentro = q.squadre, q.qualificate
    g = q.gruppi                        # con le conference (LEG259) due settime, due ottave e così via
    dirette = dentro - 2 * g if q.play_in else dentro
    pesi, retrocesse, limite = draft.misura_321(n, dentro, q.play_in, g)
    quanti = len(pesi)
    tabella = numeri_321(pesi, retrocesse, limite)
    primo = {}

    def aggiungi(p, posto):
        if isinstance(posto, int):
            primo[posto] = primo.get(posto, 0.0) + p
        else:
            for k, pk in enumerate(tabella[posto[0]], start=1):
                if pk:
                    primo[k] = primo.get(k, 0.0) + p * pk

    for r, p in enumerate(posti, start=1):
        if p <= 0:
            continue
        if r <= dirette:
            aggiungi(p, n - r + 1)
        elif q.play_in and r <= dirette + 2 * g:
            lato = (r - dirette - 1) % g
            aggiungi(p / 2, n - dirette - lato)
            aggiungi(p / 2, (quanti - 1 - lato,))
        elif q.play_in and r <= dirette + 4 * g:
            aggiungi(p, (quanti + g - (r - dirette),))
        else:
            aggiungi(p, (n - r,))
    if giro < 2:
        return primo
    esito = {}
    for k, p in primo.items():
        k2 = (giro - 1) * n + (quanti + 1 - k if k <= quanti else k)
        esito[k2] = esito.get(k2, 0.0) + p
    return esito


def numero_atteso(q, x):
    """Il numero di scelta atteso di una scelta semplice (per la pagina)."""
    d = distribuzione_scelta(q, x.origine, x.giro, x.anno)
    return sum(k * p for k, p in d.items())


def picco_atteso(k, classe=SCELTA_CLASSE):
    """LEG094: il picco a cui arriva in media il giovane preso con la scelta numero k, tra «classe» candidati: in una
    classe più grande i primi sono più forti."""
    return SCELTA_PICCO[0] - SCELTA_PICCO[1] * math.log(max(1.0, k) * SCELTA_CLASSE / classe)


def sopra(media, soglia, deviazione=SCELTA_DEVIAZIONE):
    """LEG094: quanto supera in media la soglia un giovane che arriva in media a «media»: chi non ci arriva vale 0 e non
    toglie niente, perché si può lasciare andare (media di max(0; x − soglia) con x normale)."""
    z = (media - soglia) / deviazione
    return deviazione * (z * (1 + math.erf(z / math.sqrt(2))) / 2 + math.exp(-z * z / 2) / math.sqrt(2 * math.pi))


def progetto(q, s):
    """LEG182, DEC80: che cosa cerca il club s, dal posto atteso in classifica finale (Quadro.posti): il primo quarto
    della lega punta al titolo, l'ultimo ricostruisce, gli altri restano in equilibrio. Il club dell'utente non ha
    un progetto: decide lui."""
    posto = q.posti.get(s.numero)
    if posto is None or s.utente or s.direttore is None:
        return EQUILIBRIO
    quanti = max(1, round(QUOTA_PROGETTO * q.squadre))
    return CONTENDE if posto <= quanti else RICOSTRUISCE if posto > q.squadre - quanti else EQUILIBRIO


def orizzonte(q, s):
    """LEG182: le stagioni su cui il club giudica uno scambio: quelle del suo direttore, ma al massimo 2 se punta al
    titolo e almeno 4 se ricostruisce."""
    stagioni = s.direttore.orizzonte if s.direttore is not None else 3
    p = progetto(q, s)
    return (min(stagioni, ORIZZONTE_CONTENDE) if p == CONTENDE
            else max(stagioni, ORIZZONTE_RICOSTRUISCE) if p == RICOSTRUISCE else stagioni)


def orizzonte_scelte(q, s):
    """LEG094, LEG182: per le scelte un club guarda almeno 3 stagioni; chi punta al titolo no, chi ricostruisce le
    vale per intero."""
    p = progetto(q, s)
    return (ORIZZONTE_CONTENDE if p == CONTENDE else ORIZZONTE_PIENO if p == RICOSTRUISCE
            else max(orizzonte(q, s), ORIZZONTE_SCELTE))


def contributi(q, stagioni, t):
    """LEG094 (DEC57): quanto vale, in punti di forza, la scelta numero k (da 1 a 2n o 3n) per un club che guarda
    «stagioni» stagioni (almeno 3), per il draft tra t anni: 0,07 per ogni punto che il giovane avrà in media al suo
    picco sopra il rimpiazzo (RIF − 10), × stagioni/5, ×0,8 per ogni draft più in là. Anche una scelta tarda vale
    qualcosa, perché ogni tanto ne esce uno buono. Una scelta è un bene che dura: un club che guarda poco lontano la
    vale meno, ma non la regala."""
    chiave = ("contributi", stagioni, t)
    if chiave in q.cache:
        return q.cache[chiave]
    base, classe = q.rif - RIMPIAZZO, draft.quanti_in_classe(q.squadre, q.giri)
    fattore = PESO_SCELTA * min(stagioni, ORIZZONTE_PIENO) / ORIZZONTE_PIENO * SCONTO_ANNO ** max(0, t)
    esito = [0.0]
    for k in range(1, max(2, q.giri) * q.squadre + 2):     # una in più per la scelta della coppa (LEG256)
        esito.append(sopra(picco_atteso(k, classe), base) * fattore)
    q.cache[chiave] = esito
    return esito


def valore_scelta(q, s, x):
    """LEG094, LEG162, LEG163: quanto vale per il club s, in punti di forza, una scelta (semplice, protetta, la
    migliore o la peggiore tra due) o un diritto di scambio: la media sul numero di scelta. La protetta vale per chi
    la riceve quello che vale fuori dalle protette, più, con la probabilità di cadere tra le protette, quello che
    riceve in cambio; il diritto quanto la migliore delle due vale più della scelta di chi lo riceve."""
    stagioni = orizzonte_scelte(q, s)
    chiave = ("valore", stagioni, x)
    if chiave in q.cache:
        return q.cache[chiave]
    if isinstance(x, club.Diritto):
        v = (valore_scelta(q, s, club.coppia(x.data, x.ricevuta, x.giro, x.anno, club.MIGLIORE))
             - valore_scelta(q, s, club.Scelta(x.ricevuta, x.giro, x.anno)))
    else:
        f = contributi(q, stagioni, x.anno - q.prossimo)
        d = distribuzione_scelta(q, x.origine, x.giro, x.anno)
        if x.quale:
            d2 = distribuzione_scelta(q, x.altra, x.giro, x.anno)
            scegli = min if x.quale == club.MIGLIORE else max
            v = sum(p1 * p2 * f[scegli(k1, k2)] for k1, p1 in d.items() for k2, p2 in d2.items())
        elif x.protezione:
            fuori = sum(p * f[k] for k, p in d.items() if k > x.protezione)
            dentro = sum(p for k, p in d.items() if k <= x.protezione)
            v = fuori + dentro * valore_cambio(q, s, x)
        else:
            v = sum(p * f[k] for k, p in d.items())
    q.cache[chiave] = v
    return v


def valore_cambio(q, s, x):
    """LEG162: quello che riceve chi ha la scelta protetta se cade tra le protette."""
    if x.poi == club.LIBERA:
        return valore_scelta(q, s, club.Scelta(x.origine, 1, x.anno + 1))
    if x.poi == club.STESSA and x.slittamenti < club.SLITTAMENTI:
        return valore_scelta(q, s, club.Scelta(x.origine, 1, x.anno + 1, protezione=x.protezione, poi=club.STESSA,
                                               slittamenti=x.slittamenti + 1))
    if x.poi in (club.STESSA, club.SECONDO) and q.giri >= 2:
        return valore_scelta(q, s, club.Scelta(x.origine, 2, x.anno))
    return 0.0


def valore_scelte(q, s, elementi):
    return sum(valore_scelta(q, s, x) for x in scelte_in(elementi))


def propria(q, s, g):
    """DEC34: i propri giocatori il club li vede ogni giorno e negli scambi li valuta senza errori, con la sola
    proiezione sul suo orizzonte (LEG182). Con le stime sbagliate si terrebbe stretti proprio quelli che ha preso
    perché li sopravvalutava (maledizione del vincitore dalla parte di chi cede)."""
    return g.proiezione(orizzonte(q, s)) if s.direttore is not None else g.valore


def valore_di(q, s, x):
    """Valore per il club s di un giocatore: i propri senza errori (DEC34), gli altri con la stima del club. A metà stagione un infortunato vale meno per la parte di stagione che salterà, spalmata sull'orizzonte
    del direttore. Un proprio giocatore che ha chiesto la cessione vale 3 punti in meno (LEG152)."""
    v = propria(q, s, x) if x.squadra == s.numero else club.stima(s, x, q.rnd, orizzonte(q, s))
    if x.squadra == s.numero and x.cessione:
        v -= um.SCONTO_CESSIONE   # DEC45, LEG152: chi ha chiesto la cessione il suo club lo lascia andare più volentieri
    assenza = q.assenze.get(x.id, 0.0)
    if assenza:
        v -= assenza * max(0.0, v - (q.rif - RIMPIAZZO)) / orizzonte(q, s)
    return v


def valori_di(q, s, elementi):
    return {x.id: valore_di(q, s, x) for x in elementi}


def incertezza(s, g):
    """Quanto il club sa di poter sbagliare su un giocatore: deviazione dell'errore di conoscenza e di quello di
    giudizio del direttore (LEG079, LEG023)."""
    giudizio = dr.GIUDIZIO_MASSIMO * (1 - s.direttore.quota) if s.direttore is not None else 0.0
    return math.hypot(s.conoscenza.deviazione(g), giudizio)


def prudenti(q, s, valori, elementi):
    """DEC30, LEG093: i valori con cui il club del computer giudica il proprio guadagno: ai giocatori degli altri club
    toglie 0,25 volte l'incertezza che sa di avere su di loro. Senza prudenza chi propone sceglie proprio i giocatori
    che sopravvaluta di più e paga troppo (maledizione del vincitore). Per immaginare il guadagno dell'altro club usa
    i valori senza prudenza."""
    esito = dict(valori)
    if PRUDENZA:
        for x in elementi:
            if isinstance(x, gm.Giocatore) and x.squadra != s.numero:
                esito[x.id] = valori[x.id] - PRUDENZA * incertezza(s, x)
    return esito


# ---------------------------------------------------------------- valutazione (LEG093)

class Rimpiazzo(NamedTuple):
    """LEG297: un giocatore qualunque, di quelli che d'estate si trovano sul mercato, nei conti di un club."""
    id: str
    posizione: str
    ruolo: str
    secondarie: tuple = ()


RIMPIAZZI = tuple(Rimpiazzo(f"rimpiazzo {p} {k}", p, c.RUOLO[p]) for p in c.POSIZIONI for k in range(RIMPIAZZI_POSIZIONE))


class Rosa:
    """Un club visto con certi valori (le stime di chi valuta): rotazione e panchina di oggi e dopo uno scambio. La
    rotazione si rifà con costanti.Rotatore, che dà lo stesso risultato di costanti.rotazione senza rifarla da capo;
    chi esce senza essere nella rotazione non la cambia, quindi una rotazione già fatta con gli stessi arrivi e le
    stesse uscite dalla rotazione si riusa. D'estate, con i contratti appena scaduti, i posti vuoti li riempie il mercato
    (LEG297): nella rotazione ci sono anche dei giocatori di rimpiazzo, così un club con pochi giocatori non paga uno
    qualunque come un titolare."""

    def __init__(self, q, s, valori):
        self.q, self.s, self.valori = q, s, valori
        elementi = valutata(s)
        di_mercato = RIMPIAZZI if q.estate else ()
        valori.update((x.id, q.rif - RIMPIAZZO) for x in di_mercato)
        self.rotatore = c.Rotatore([*elementi, *di_mercato], valori)
        self.ordine = sorted((-valori[x.id], x.id) for x in elementi)
        self.giovani = {}                 # id → quanto il giovane appena scelto vale in più di quello che dà alla rotazione
        self.fatte = {}
        rot = self.rotatore.rotazione()
        self.dentro = {g.id for g, _ in rot.quintetto} | {g.id for g in rot.riserve}
        self.fatte[(frozenset(), ())] = rot
        self.base = self.bilancio((), ())

    def rotazione(self, tolti, nuovi):
        tolti = frozenset(tolti)
        chiave = (tolti if tolti & self.dentro else frozenset(), tuple(g.id for g in nuovi))
        rot = self.fatte.get(chiave)
        if rot is None:
            rot = self.fatte[chiave] = self.rotatore.rotazione(tolti, nuovi)
        return rot

    def bilancio(self, cede, riceve):
        """(forza della rotazione, panchina, rotazione) dopo aver ceduto «cede» e ricevuto «riceve». Le scelte non
        giocano e non stanno in panchina: si contano a parte (guadagno)."""
        via = {x.id for x in cede}
        nuovi = giocatori(riceve)
        rot = self.rotazione([g.id for g in giocatori(cede)], giocatori(nuovi))
        dentro = {g.id for g, _ in rot.quintetto} | {g.id for g in rot.riserve}
        fuori = []
        for meno_v, i in self.ordine:
            if i not in via and i not in dentro:
                fuori.append(-meno_v)
                if len(fuori) == PANCHINA:
                    break
        fuori = sorted(fuori + [self.valori[x.id] for x in nuovi if x.id not in dentro], reverse=True)[:PANCHINA]
        base = self.q.rif - RIMPIAZZO
        return rot.forza, sum(max(0.0, v - base) for v in fuori) / PANCHINA, rot

    def da_scelta(self, x):
        """LEG296: un giovane scelto in questo draft vale almeno quanto la scelta con cui è stato preso (LEG094): quanto
        aggiungere a quello che dà già a rotazione e panchina; 0 per gli altri."""
        k = self.q.novelli.get(x.id)
        if k is None:
            return 0.0
        if x.id not in self.giovani:
            u0, p0, _ = self.base
            mio = x.squadra == self.s.numero
            u1, p1, _ = self.bilancio((x,), ()) if mio else self.bilancio((), (x,))
            resa = (u1 - u0 + PESO_PANCHINA * (p1 - p0)) * (-1 if mio else 1)
            self.giovani[x.id] = max(0.0, contributi(self.q, orizzonte_scelte(self.q, self.s), 0)[k] - resa)
        return self.giovani[x.id]


def guadagno(rosa, cede, riceve):
    """LEG093: Δrotazione + 0,1·Δpanchina + Δscelte + 0,03·crediti liberati nel tetto − costo d'inserimento −
    Δtassa·valore del credito + Δcrediti·valore del credito, per il club di «rosa» che cede «cede» e riceve «riceve»;
    le scelte con il loro valore per quel club (LEG094), i giovani appena scelti almeno con quello (LEG296). Il costo
    d'inserimento di ogni nuovo arrivo della rotazione pesa per i suoi minuti. Restituisce (guadagno, rotazione
    prima, rotazione dopo)."""
    q, s = rosa.q, rosa.s
    u0, p0, r0 = rosa.base
    u1, p1, r1 = rosa.bilancio(cede, riceve)
    ceduti, ricevuti = stipendi(cede), stipendi(riceve)
    spazio = (ceduti - ricevuti) * (PESO_SPAZIO / ct.livello(q.tetto) if math.isfinite(q.tetto) else 0.0)
    monte = s.monte()
    tassa = ct.tassa(q.modo, q.tetto, monte - ceduti + ricevuti) - ct.tassa(q.modo, q.tetto, monte)
    vc = cs.valore_credito(s, q.par)
    minuti = r1.minuti()
    inserimento = q.inserimento.get(s.numero, 0.0) * sum(minuti.get(id(g), 0) for g in giocatori(riceve))
    scelte = valore_scelte(q, s, riceve) - valore_scelte(q, s, cede)
    if q.novelli:
        scelte += sum(map(rosa.da_scelta, giocatori(riceve))) - sum(map(rosa.da_scelta, giocatori(cede)))
    totale = (u1 - u0 + PESO_PANCHINA * (p1 - p0) + scelte + spazio - inserimento / c.MINUTI_SQUADRA
              - tassa * vc + (crediti(riceve) - crediti(cede)) * vc)
    return totale, r0, r1


def calo_reparto(r0, r1, valori):
    """Il ruolo che perde di più nella rotazione: (ruolo, punti di forza persi), con i valori pesati sui minuti."""
    def somme(rot):
        esito = {r: 0.0 for r in c.RUOLI}
        minuti = rot.minuti()
        for g in [g for g, _ in rot.quintetto] + list(rot.riserve):
            if g.id in valori:       # non i giocatori di rimpiazzo (LEG297)
                esito[g.ruolo] += valori[g.id] * minuti[id(g)] / c.MINUTI_SQUADRA
        return esito
    prima, poi = somme(r0), somme(r1)
    peggiore = max(c.RUOLI, key=lambda r: prima[r] - poi[r])
    return peggiore, prima[peggiore] - poi[peggiore]


def regge(q, s, cede, riceve):
    """LEG086: dopo lo scambio il club del computer può ancora pagare la tassa (mercato.regge_tassa)."""
    monte = s.monte()
    return mc.regge_tassa(s, q.modo, q.tetto, monte, monte - stipendi(cede) + stipendi(riceve),
                          crediti(riceve) - crediti(cede))


def valuta(q, s, altro, cede, riceve, rifiuti=0, dell_altro=None):
    """LEG093: risposta del club del computer s allo scambio in cui cede «cede» e riceve «riceve» da «altro».
    dell_altro: in uno scambio a più squadre (LEG280) che cosa cede e che cosa riceve in tutto «altro», cioè l'utente.
    Restituisce (accetta, motivo, guadagno proprio, guadagno dell'altro) secondo le stime di s. Il club rifiuta anche
    se poi la tassa di lusso costerebbe più di quello che ha in cassa (LEG086). Per dare via chi ha chiesto la
    cessione gli basta non perderci, anche se l'altro ci guadagna di più (LEG184)."""
    via = any(g.cessione for g in giocatori(cede))
    dati, presi = dell_altro or (riceve, cede)
    di_altri = [g for g in giocatori([*riceve, *presi]) if g.squadra not in (s.numero, altro.numero)]
    valori = valori_di(q, s, valutata(s) + valutata(altro) + di_altri)
    propri = prudenti(q, s, valori, valutata(altro) + di_altri)
    mio, r0, r1 = guadagno(Rosa(q, s, propri), cede, riceve)
    suo, _, _ = guadagno(Rosa(q, altro, valori), dati, presi)
    if not regge(q, s, cede, riceve):
        return False, TASSA_TROPPO_ALTA, mio, suo
    if mio < (SOGLIA_CESSIONE if via else SOGLIA) + RIALZO * rifiuti:
        ruolo, calo = calo_reparto(r0, r1, valori)
        if r1.forza < r0.forza and calo > CALO_REPARTO:
            return False, f"Ci indebolisce {REPARTI[ruolo]}.", mio, suo
        return False, "Non ci migliora abbastanza.", mio, suo
    if suo > mio and not via:
        return False, "Vi rafforza più di quanto rafforza noi.", mio, suo
    return True, "Affare fatto.", mio, suo


# ---------------------------------------------------------------- regole ed esecuzione (LEG092)

def ostacoli(q, a, b, cede_a, cede_b, nome=None):
    """Perché lo scambio non si può fare (lista vuota se si può). Oltre alle regole della specifica, in stagione nessun club
    scende sotto i 12 giocatori o sotto un minimo di ruolo (se non c'era già): non c'è il completamento delle rose."""
    nome = nome or (lambda s: s.nome)
    problemi = []
    for cede in (cede_a, cede_b):
        if (not cede or len(giocatori(cede)) > MASSIMO_PER_PARTE or len(scelte_in(cede)) > MASSIMO_SCELTE
                or sum(isinstance(x, Crediti) for x in cede) > 1):
            problemi.append(f"almeno un elemento per parte, fino a {MASSIMO_PER_PARTE} giocatori e "
                            f"{MASSIMO_SCELTE} scelte")
            break
    if crediti(cede_a) and crediti(cede_b):
        problemi.append("i crediti si danno da una parte sola")
    for s, cede in ((a, cede_a), (b, cede_b)):
        importo = crediti(cede)
        if importo < 0 or importo > cs.disponibile(s) + EPS:
            problemi.append(f"{nome(s)} non ha {Crediti(importo).nome} disponibil{'e' if importo == 1 else 'i'}")
        for x in cede:
            if not isinstance(x, Crediti):
                problemi += problemi_elemento(q, s, b if s is a else a, x, nome)
    if len({x.id for x in cede_a} | {x.id for x in cede_b}) != len(cede_a) + len(cede_b):
        problemi.append("elementi ripetuti")
    usate = [u for s, o, cede in ((a, b, cede_a), (b, a, cede_b)) for x in scelte_in(cede) for u in usate_da(q, s, o, x)]
    if len(set(usate)) != len(usate):
        problemi.append("la stessa scelta compare due volte nello scambio")
    if problemi:
        return problemi
    problemi = problemi_club(q, a, cede_a, cede_b, nome) + problemi_club(q, b, cede_b, cede_a, nome)
    return problemi + problemi_prime(q, mosse_a_due(a, b, cede_a, cede_b), nome)


def problemi_club(q, s, cede, riceve, nome):
    """LEG092: perché il club s non può cedere tutto quello che cede e ricevere tutto quello che riceve (freni_club), a
    parole."""
    return [testo for _, testo in freni_club(q, s, cede, riceve, nome)]


def freni_club(q, s, cede, riceve, nome):
    """LEG092: che cosa impedisce al club s di cedere «cede» e ricevere «riceve»: conti in rosso, tetto e somma degli
    stipendi (STIPENDI), posti in rosa (POSTO), rosa troppo corta (CORTA), ruoli (RUOLI_PIENI). Chi ha già più giocatori dei posti (d'estate, dopo il
    draft) può scambiare se non aumentano; d'estate non ci sono minimi, perché le rose si completano dopo (LEG297).
    Restituisce [(che cosa, a parole)]."""
    freni = []
    if s.mercato_fermo and stipendi(riceve) > stipendi(cede) + EPS:   # LEG242
        freni.append((STIPENDI, f"{nome(s)} ha i conti in rosso: non può prendere più stipendi di quanti ne cede"))
    if not ct.scambio_ammesso(q.modo, q.tetto, s.monte(), stipendi(cede), stipendi(riceve)):
        freni.append((STIPENDI, f"{nome(s)} non rispetta le regole del tetto ingaggi"))
    else:
        freni += [(STIPENDI, p) for p in (problemi_somma(q, s, cede, riceve, nome)
                                          or problemi_soglia(q, s, cede, riceve, nome))]
    via, arrivano = giocatori(cede), giocatori(riceve)
    dopo_rosa = len(s.rosa) - len(via) + len(arrivano)
    if dopo_rosa > max(s.posti, len(s.rosa)):
        freni.append((POSTO, f"{nome(s)} supera i {s.posti} giocatori"))
    if not q.estate and dopo_rosa < min(c.ROSA_MINIMA, len(s.rosa)):
        freni.append((CORTA, f"{nome(s)} scende sotto i {c.ROSA_MINIMA} giocatori"))
    for r in c.RUOLI:
        conta = s.conta(r)
        nuova = conta - sum(g.ruolo == r for g in via) + sum(g.ruolo == r for g in arrivano)
        if (not q.estate and nuova < min(c.MINIMI[r], conta)) or nuova > max(c.MASSIMI[r], conta):
            freni.append((RUOLI_PIENI, f"{nome(s)} esce dai limiti di ruolo ({r.lower()})"))
    return freni


def mosse_a_due(a, b, cede_a, cede_b):
    """Uno scambio tra due club come elenco di mosse (elemento, chi lo dà, chi lo riceve)."""
    return [(x, a, b) for x in cede_a] + [(x, b, a) for x in cede_b]


def problemi_soglia(q, s, cede, riceve, nome):
    """LEG249: chi dopo lo scambio resta sopra la seconda soglia non dà crediti e non somma gli stipendi: ogni giocatore
    che riceve costa al massimo quanto uno di quelli che cede. (Che in tutto non riceva più di quanto cede lo dice
    contratti.scambio_ammesso.)"""
    if s.monte() - stipendi(cede) + stipendi(riceve) <= ct.seconda_soglia(q.modo, q.tetto) + EPS:
        return []
    problemi = []
    if crediti(cede):
        problemi.append(f"{nome(s)} è sopra la seconda soglia: non può dare crediti")
    if not ct.uno_per_uno(paghe(cede), paghe(riceve)):
        problemi.append(f"{nome(s)} è sopra la seconda soglia: non può sommare gli stipendi, ogni giocatore che riceve deve "
                        "costare al massimo quanto uno di quelli che cede")
    return problemi


def draft_scoperti(q, scelte, usata=False):
    """LEG252: le coppie di draft di fila (il primo anno) in cui queste scelte non danno una prima scelta sicura: contano
    quelle semplici e quelle tra due, non le protette, che possono restare a chi le ha date. usata: nel draft in corso il
    club ha già scelto al primo giro (LEG296)."""
    anni = {x.anno for x in scelte if x.giro == 1 and not x.protezione} | ({q.prossimo} if usata else set())
    return {a for a in range(q.prossimo, q.prossimo + club.ANNI_SCELTE - 1) if a not in anni and a + 1 not in anni}


def problemi_prime(q, mosse, nome):
    """LEG252: se la lega l'ha votato, con uno scambio un club non può restare senza prima scelta per due draft di
    fila."""
    scelte = [(x, da, a) for x, da, a in mosse if scelte_in([x])] if q.prime else []
    if not scelte:
        return []
    dopo_ = {s.numero: (s, SimpleNamespace(scelte=list(s.scelte))) for m in mosse for s in m[1:]}
    for x, da, a in scelte:
        sposta_scelta(dopo_[da.numero][1], dopo_[a.numero][1], x)
    problemi = []
    for s, poi in dopo_.values():
        usata = s.numero in q.usate
        nuovi = draft_scoperti(q, poi.scelte, usata) - draft_scoperti(q, s.scelte, usata)
        if nuovi:
            problemi.append(f"{nome(s)} resterebbe senza prima scelta nei draft {min(nuovi)} e {min(nuovi) + 1}")
    return problemi


def non_sommabile(q, g):
    """LEG170, DEC70: con NBA leggero, lo stipendio di chi è arrivato da meno di 60 giorni con uno scambio, in un club
    sopra il tetto, non si somma a quello degli altri giocatori ceduti. Da solo il giocatore si scambia sempre."""
    return q.modo == ct.NBA and g.somma_dal is not None and (q.oggi is None or q.oggi < g.somma_dal)


def quando_somma(g, chiude=None):
    """LEG170: da quando si somma lo stipendio di chi è arrivato con uno scambio, a parole. chiude: il giorno in cui si
    chiudono gli scambi della stagione (LEG255)."""
    if g.somma_dal <= cal.INIZIO_ANDATA:
        return "dall'inizio della stagione"
    if g.somma_dal >= (chiude or cal.INIZIO_RITORNO):   # la finestra è già chiusa
        return "dalla prossima estate"
    return cal.dal_giorno(g.somma_dal)


def problemi_somma(q, s, cede, riceve, nome):
    """LEG170: se dopo lo scambio il club s resta sopra il tetto, perché non regge senza sommare gli stipendi di chi è
    appena arrivato (lista vuota se regge)."""
    via = giocatori(cede)
    soli = [g for g in via if non_sommabile(q, g)]
    if not soli or len(via) < 2 or s.monte() - stipendi(cede) + stipendi(riceve) <= q.tetto + EPS:
        return []
    if ct.ammesso_senza_somma(paghe(g for g in via if g not in soli), paghe(soli), paghe(riceve), ct.livello(q.tetto)):
        return []
    if len(soli) == 1:
        return [f"{nome(s)} non può sommare lo stipendio di {soli[0].nome} a quello degli altri: è arrivato da poco con "
                f"uno scambio (si somma {quando_somma(soli[0], q.chiude)})"]
    return [f"{nome(s)} non può sommare gli stipendi di chi è arrivato da poco con uno scambio ("
            + ", ".join(f"{g.nome}: {quando_somma(g, q.chiude)}" for g in soli) + ")"]


def problemi_elemento(q, s, altro, x, nome=None):
    """Perché il club s non può cedere ad altro il giocatore, la scelta o il diritto x (lista vuota se può)."""
    nome = nome or (lambda o: o.nome)
    if isinstance(x, (club.Scelta, club.Diritto)):
        return problemi_scelta(q, s, altro, x, nome)
    if x.squadra != s.numero or x not in s.rosa:
        return [f"{x.nome} non è nella rosa di {nome(s)}"]
    if not cedibile(q, x):
        return [f"{x.nome} non è sotto contratto"]
    return []


def bloccate(q):
    """LEG162: le scelte semplici impegnate da una protezione, che non si scambiano."""
    return draft.impegnate(q.tutte)


def esiste(q, chiave):
    """Se la scelta (origine, giro, anno) è già tra quelle dei 7 draft (le altre nasceranno al club d'origine)."""
    _, giro, anno = chiave
    return giro <= q.giri and anno < q.prossimo + club.ANNI_SCELTE


def usate_da(q, s, altro, x):
    """Le scelte semplici, (club, chiave), che l'elemento x ceduto da s consuma o impegna nello scambio con altro."""
    if isinstance(x, club.Diritto):
        return [(s.numero, (x.data, x.giro, x.anno)), (altro.numero, (x.ricevuta, x.giro, x.anno))]
    if x in s.scelte:
        return [(s.numero, x.chiave)] if x.semplice else [(s.numero, x.id)]
    if x.quale:
        return [(s.numero, k) for k in x.basi()]
    return [(s.numero, x.chiave)] + [(s.numero, k) for k in sorted(x.impegni()) if esiste(q, k)]


def descrivi(q, x, nome=None):
    """Una scelta in parole, per i messaggi degli ostacoli."""
    nomi = {o.numero: (nome(o) if nome else o.nome) for o in q.tutte}
    if isinstance(x, club.Diritto):
        return (f"il diritto di scambio tra le scelte del {x.giro}° giro del draft {x.anno} di {nomi.get(x.data)} e "
                f"di {nomi.get(x.ricevuta)}")
    return f"la scelta del {x.giro}° giro del draft {x.anno} di {nomi.get(x.origine, x.origine)}"


def problemi_scelta(q, s, altro, x, nome=None):
    """LEG092, LEG162, LEG163: perché il club s non può cedere la scelta o il diritto x ad altro (lista vuota se può).
    Una scelta che ha si cede così com'è, se non è impegnata da una protezione; dalle sue scelte semplici non
    impegnate ricava la protetta (solo le proprie del primo giro, con le scelte che la protezione impegna ancora
    sue e libere), la migliore o la peggiore tra due dello stesso draft e giro, e il diritto di scambio con una
    scelta semplice dell'altro club dello stesso draft e giro. A lotteria fatta quelle di quest'anno hanno già il loro
    numero e si cedono solo così come sono (LEG296)."""
    ferme = bloccate(q)
    nome = nome or (lambda o: o.nome)

    def libera(o, chiave):
        if club.Scelta(*chiave) not in o.scelte:
            return [f"{descrivi(q, club.Scelta(*chiave), nome)} non è di {nome(o)}"]
        if chiave in ferme:
            return [f"{descrivi(q, club.Scelta(*chiave), nome)} è impegnata da una protezione"]
        return []

    if q.numeri and x.anno == q.prossimo and (isinstance(x, club.Diritto) or not x.semplice):
        return [f"le scelte del draft {x.anno} hanno già il loro numero: si scambiano solo così come sono"]
    if isinstance(x, club.Diritto):
        if x.data == x.ricevuta:
            return ["il diritto di scambio è tra due scelte diverse"]
        return libera(s, (x.data, x.giro, x.anno)) + libera(altro, (x.ricevuta, x.giro, x.anno))
    if x in s.scelte:
        return [f"{descrivi(q, x, nome)} è impegnata da una protezione"] if x.semplice and x.chiave in ferme else []
    if x.semplice:
        return [f"{descrivi(q, x, nome)} non è di {nome(s)}"]
    if x.quale:
        return [p for k in x.basi() for p in libera(s, k)]
    if x.giro != 1 or x.origine != s.numero or x.slittamenti:
        return ["si proteggono solo le proprie scelte del primo giro"]
    if not 1 <= x.protezione < q.squadre:
        return [f"la protezione va da 1 a {q.squadre - 1}"]
    vietate = draft.protezioni_vietate(q.lotteria, q.squadre, q.qualificate, q.play_in, q.gruppi)
    if vietate and vietate[0] <= x.protezione <= vietate[1]:
        da, a = vietate
        return [f"con la lotteria 3-2-1 non si danno protezioni {f'da 1–{da} a 1–{a}' if a > da else f'1–{da}'}"]
    if x.poi not in club.POI:
        return ["protezione sconosciuta"]
    if x.poi in (club.SECONDO, club.STESSA) and q.giri < 2:
        return ["senza secondo giro la protezione non può ricadere sul secondo giro"]
    return libera(s, x.chiave) + [p for k in sorted(x.impegni()) if esiste(q, k) for p in libera(s, k)]


def sposta_scelta(da, verso, x):
    """LEG024, LEG162, LEG163: passa a «verso» la scelta x che «da» cede (o che ricava dalle sue scelte semplici); il
    diritto di scambio dà a «verso» la migliore delle due scelte e a «da» la peggiore."""
    if isinstance(x, club.Diritto):
        da.scelte.remove(club.Scelta(x.data, x.giro, x.anno))
        verso.scelte.remove(club.Scelta(x.ricevuta, x.giro, x.anno))
        verso.scelte.append(club.coppia(x.data, x.ricevuta, x.giro, x.anno, club.MIGLIORE))
        da.scelte.append(club.coppia(x.data, x.ricevuta, x.giro, x.anno, club.PEGGIORE))
    elif x in da.scelte:
        da.scelte.remove(x)
        verso.scelte.append(x)
    elif x.quale:
        for k in x.basi():
            da.scelte.remove(club.Scelta(*k))
        altra = club.PEGGIORE if x.quale == club.MIGLIORE else club.MIGLIORE
        da.scelte.append(club.coppia(x.origine, x.altra, x.giro, x.anno, altra))
        verso.scelte.append(x)
    else:
        da.scelte.remove(club.Scelta(*x.chiave))
        verso.scelte.append(x)


def offribili(q, s):
    """Le scelte che il club s può cedere così come sono: tutte tranne quelle impegnate da una protezione."""
    ferme = bloccate(q)
    return [x for x in s.scelte if not (x.semplice and x.chiave in ferme)]


def scelte_da_offrire(q, s, quante=SCELTE_IA, per=None):
    """Le scelte che un club offre o chiede: le cedibili di s che valgono qualcosa per il club «per» (s se manca),
    dalla più preziosa, al massimo «quante»."""
    per = per or s
    valori = sorted(((valore_scelta(q, per, x), x.id, x) for x in offribili(q, s)), key=lambda z: (-z[0], z[1]))
    return [x for v, _, x in valori if v > 0][:quante]


def esegui(a, b, cede_a, cede_b, q=None):
    """Lo scambio tra due club (esegui_mosse)."""
    esegui_mosse(mosse_a_due(a, b, cede_a, cede_b), q)


def esegui_mosse(mosse, q=None):
    """Lo scambio come elenco di mosse (elemento, chi lo dà, chi lo riceve). I contratti passano come sono, con le stagioni di fila (i diritti Bird passano con il giocatore); chi arriva
    si può scambiare di nuovo da subito (DEC69); il piano di allenamento resta al club di prima e si libera. Con il
    quadro q, chi arriva in un club che resta sopra il tetto per 60 giorni non si somma agli altri (LEG170); chi arriva
    nello spazio sotto il tetto non ha vincoli, e nemmeno quello che aveva nel club di prima."""
    for x, da, verso in mosse:
        if isinstance(x, Crediti):
            cs.muovi(da, -x.importo, f"Crediti a {verso.nome}")
            cs.muovi(verso, x.importo, f"Crediti da {da.nome}")
        elif isinstance(x, (club.Scelta, club.Diritto)):
            sposta_scelta(da, verso, x)
        else:
            da.piani.pop(x.id, None)
            da.rosa.remove(x)
            verso.rosa.append(x)
            x.squadra = verso.numero
            x.somma_dal = None
            um.nuovo_club(x)
    if q is not None and q.modo == ct.NBA:
        for g, _, verso in mosse:
            if isinstance(g, gm.Giocatore) and g.contratto is not None and verso.monte() > q.tetto + EPS:
                g.somma_dal = q.oggi + timedelta(days=ct.SOMMA_GIORNI) if q.oggi else cal.INIZIO_ANDATA


# ---------------------------------------------------------------- proposte del computer (LEG095)

def pareggia(q, s, o, cede, riceve, valori):
    """LEG183: le varianti dell'offerta di s a o che rispettano le regole del tetto e delle rose. Se uno dei due
    riceverebbe troppi stipendi, dà anche un suo giocatore che fa quadrare i conti (fino a 3 prove, dal meno prezioso);
    se una rosa supererebbe i posti che ha, quel club dà anche il suo meno prezioso. Se l'offerta va già bene resta com'è."""
    def ammessi(a, b):
        ca, cb = stipendi(a), stipendi(b)
        return (ct.scambio_ammesso(q.modo, q.tetto, monte_s, ca, cb) and not (s.mercato_fermo and cb > ca + EPS)
                and not problemi_soglia(q, s, a, b, lambda x: x.nome),
                ct.scambio_ammesso(q.modo, q.tetto, monte_o, cb, ca) and not (o.mercato_fermo and ca > cb + EPS)
                and not problemi_soglia(q, o, b, a, lambda x: x.nome))

    def altri_di(x, presi):
        return sorted((g for g in x.rosa if g.contratto is not None and g not in presi),
                      key=lambda g: (valori[g.id], g.id)) if len(giocatori(presi)) < MASSIMO_PER_PARTE else []

    monte_s, monte_o = s.monte(), o.monte()
    si_s, si_o = ammessi(cede, riceve)
    if si_s and si_o:
        coppie = [(cede, riceve)]
    elif si_s == si_o:
        return []
    elif si_o:
        coppie = [(cede + [g], riceve) for g in altri_di(s, cede)]
    else:
        coppie = [(cede, riceve + [g]) for g in altri_di(o, riceve)]
    esito = []
    for a, b in coppie:
        if not all(ammessi(a, b)):
            continue
        arrivi = len(giocatori(a)) - len(giocatori(b))
        if arrivi > 0 and len(o.rosa) + arrivi > o.posti:
            b = b + altri_di(o, b)[:1]
        elif arrivi < 0 and len(s.rosa) - arrivi > s.posti:
            a = a + altri_di(s, a)[:1]
        esito.append((a, b))
        if len(esito) == ZAVORRE:
            break
    return esito


def proposta_del_computer(q, s, altri, esclusi=(), stima_altro=None, soglia_altro=None, solo=None):
    """Lo scambio migliore per il club s con uno degli altri club, secondo le stime di s: ci guadagna almeno la
    soglia; secondo lui anche l'altro ci guadagna almeno la soglia, ma non più di lui. Bersagli: i giocatori degli
    altri che migliorerebbero di più la sua rotazione. stima_altro(o, x): come s immagina che l'altro valuti x (tra
    club del computer la stima dell'altro, come in una trattativa; con l'utente la stima pubblica). soglia_altro:
    con l'utente, quanto deve guadagnare secondo stima_altro. solo: il solo giocatore da cercare (LEG184). Chi ha
    chiesto la cessione è sempre tra i bersagli, e al suo club basta non perderci. Restituisce (altro, cede_s, cede_altro, mio, suo) o
    None."""
    elementi_s = valutata(s)
    valori = valori_di(q, s, elementi_s)
    propri = dict(valori)
    rosa_s = Rosa(q, s, propri)
    rot_s = rosa_s.base[2]
    in_rot = {g.id for g, _ in rot_s.quintetto} | {g.id for g in rot_s.riserve}
    peggiore = {}
    for g, posto in rot_s.quintetto:
        peggiore[g.ruolo] = min(peggiore.get(g.ruolo, math.inf), propri[g.id])
    for g in rot_s.riserve:
        peggiore[g.ruolo] = min(peggiore.get(g.ruolo, math.inf), propri[g.id])
    bersagli, basi = [], {}
    for o in altri:
        valori.update(valori_di(q, s, valutata(o)))
        propri.update(prudenti(q, s, {x.id: valori[x.id] for x in valutata(o)}, valutata(o)))
        basi[o.numero] = Rosa(q, o, valori)
        rot_o = basi[o.numero].base[2]
        suoi = {g.id for g, _ in rot_o.quintetto} | {g.id for g in rot_o.riserve}
        validi = sorted(((propri[g.id] - peggiore[g.ruolo], g.id, g) for g in o.rosa
                         if not (g.contratto is None or g.id in esclusi or g.ruolo not in peggiore)
                         and (solo is None or g is solo)
                         and propri[g.id] - peggiore[g.ruolo] >= MARGINE_BERSAGLIO), key=lambda x: (-x[0], x[1]))
        riserve_o = [x for x in validi if x[2].id not in suoi][:BERSAGLI_RISERVE]
        titolari_o = [x for x in validi if x[2].id in suoi][:BERSAGLI_TITOLARI]
        scontenti_o = [x for x in validi if x[2].cessione and x not in riserve_o + titolari_o]
        bersagli += [(d, gid, g, o) for d, gid, g in riserve_o + titolari_o + scontenti_o]
    bersagli.sort(key=lambda x: (-x[0], x[1]))
    bersagli = bersagli[:BERSAGLI] + [x for x in bersagli[BERSAGLI:] if x[2].cessione]
    cedibili = [g for g in s.rosa if g.contratto is not None and g.id not in esclusi]
    riserve = sorted((g for g in cedibili if g.id not in in_rot), key=lambda g: (-valori[g.id], g.id))[:CEDIBILI_IA]
    cassa_s = cs.disponibile(s)
    scelte_s = scelte_da_offrire(q, s)
    migliore = None
    lettura = {}   # numero di o → (Rosa di o, Rosa di s) secondo stima_altro
    for _, _, t, o in bersagli:
        if stima_altro is not None and o.numero not in lettura:
            valori_o = {x.id: stima_altro(o, x) for x in valutata(o) + elementi_s}
            propri_o = valori_o if soglia_altro is not None else prudenti(q, o, valori_o, elementi_s)
            lettura[o.numero] = Rosa(q, o, propri_o), Rosa(q, s, valori_o)
        stesso = [g for g in cedibili if g.id in in_rot and g.ruolo == t.ruolo]
        sostituito = [min(stesso, key=lambda g: (valori[g.id], g.id))] if stesso else []
        aggiunte = riserve[:2] + scelte_s
        soglia_o = soglia_altro if soglia_altro is not None else SOGLIA_CESSIONE if t.cessione else SOGLIA
        vc_o = cs.valore_credito(o, q.par) or cs.VALORE_CREDITO
        solo_crediti = []
        perdita = guadagno(basi[o.numero], [t], [])[0]
        if stima_altro is not None:
            perdita = min(perdita, guadagno(lettura[o.numero][0], [t], [])[0])
        importo = arrotonda_su((soglia_o - perdita) / vc_o)
        if 0 < importo <= cassa_s:
            solo_crediti = [[Crediti(importo)]]
        da_migliorare = []
        for giro in (0, 1):
            if giro == 0:
                offerte = [[x] for x in riserve + sostituito + scelte_s] + solo_crediti
            else:
                vicine = sorted(da_migliorare, key=lambda z: -z[0])[:AGGIUNTE]
                offerte = [cede + [x] for _, cede in vicine for x in aggiunte if x not in cede]
                for vicino, cede in vicine:
                    importo = arrotonda_su((soglia_o - vicino) / vc_o) + crediti(cede)
                    if 0 < importo <= cassa_s:
                        offerte.append(con_crediti(cede, importo))
            for cede, riceve in [z for a in offerte for z in pareggia(q, s, o, a, [t], valori)]:
                mio = guadagno(rosa_s, cede, riceve)[0]
                if mio < SOGLIA or (migliore is not None and mio <= migliore[3]):
                    continue
                suo = guadagno(basi[o.numero], riceve, cede)[0]
                if suo > mio and not t.cessione:
                    continue
                suo_o = suo
                if stima_altro is not None and (soglia_altro is not None or suo >= soglia_o):
                    rosa_o, rosa_s_o = lettura[o.numero]
                    suo_o = guadagno(rosa_o, riceve, cede)[0]
                    if (soglia_altro is None and suo_o >= soglia_o and not t.cessione
                            and guadagno(rosa_s_o, cede, riceve)[0] > suo_o):
                        continue
                vicino = min(suo, suo_o) if soglia_altro is None else suo_o
                if vicino < soglia_o:
                    da_migliorare.append((vicino, cede))
                    continue
                if ostacoli(q, s, o, cede, riceve) or not regge(q, s, cede, riceve) or (
                        not o.utente and not regge(q, o, riceve, cede)):
                    continue
                migliore = (o, cede, riceve, mio, suo)
    return migliore


def guadagno_vero(q, s, o, cede_s, cede_o):
    """Per i controlli (non è una regola): il guadagno di s secondo i valori veri, cioè la proiezione sul suo
    orizzonte senza errori di giudizio e di conoscenza; le scelte con il loro valore atteso."""
    veri = {x.id: x.proiezione(orizzonte(q, s)) for x in valutata(s) + valutata(o)}
    return guadagno(Rosa(q, s, veri), cede_s, cede_o)[0]


def concludi(q, s, o, cede_s, cede_o, mio, mio_o):
    """Esegue uno scambio tra due club del computer e lo descrive, con i dati per i controlli."""
    prima = s.forza(), o.forza()
    vero = guadagno_vero(q, s, o, cede_s, cede_o), guadagno_vero(q, o, s, cede_o, cede_s)
    scontenti = [x.id for x in giocatori(cede_s + cede_o) if x.cessione]
    esegui(s, o, cede_s, cede_o, q)
    return {"da": s.numero, "a": o.numero, "cede_da": [x.id for x in cede_s], "cede_a": [x.id for x in cede_o],
            "crediti": crediti(cede_s) + crediti(cede_o), "scelte": len(scelte_in(cede_s + cede_o)),
            "future": sum(1 for x in scelte_in(cede_s + cede_o) if x.anno > q.prossimo), "scontenti": scontenti,
            "stima_da": mio, "stima_a": mio_o, "vero_da": vero[0], "vero_a": vero[1],
            "forza_da": s.forza() - prima[0], "forza_a": o.forza() - prima[1]}


def gia_mossi(fatti):
    """Gli elementi già passati di mano negli scambi «fatti» tra club del computer: nella finestra non si rimuovono."""
    return {i for x in fatti for i in x["cede_da"] + x["cede_a"]}


def cerca_squadra(q, s, g, squadre, fatti=()):
    """LEG184, DEC80: il club del computer s cerca una squadra a g, che ha chiesto la cessione: ogni altro club del
    computer dice che cosa darebbe per lui e s sceglie l'offerta che gli rende di più. Non conta per il limite di
    scambi della finestra. Restituisce lo scambio fatto o None."""
    mossi = gia_mossi(fatti)
    migliore = None
    for b in squadre:
        if b is s or b.utente:
            continue
        p = proposta_del_computer(q, b, [s], mossi, lambda o, x: valore_di(q, o, x), solo=g)
        if p is None:
            continue
        _, cede_b, cede_s, mio_b, _ = p
        accetta, _, mio, _ = valuta(q, s, b, cede_s, cede_b)
        if accetta and (migliore is None or mio > migliore[0]):
            migliore = mio, b, cede_b, cede_s, mio_b
    if migliore is None:
        return None
    mio, b, cede_b, cede_s, mio_b = migliore
    return concludi(q, b, s, cede_b, cede_s, mio_b, mio)


def tra_computer(q, squadre, massimo, conclusi=None, chi=None, fatti_prima=()):
    """LEG095: ogni club del computer (o solo quelli in «chi»), in ordine casuale, propone fino a «massimo» scambi
    agli altri club del computer; al massimo 3 scambi conclusi per club nella finestra (LEG183; «conclusi», che si
    aggiorna, sono i club che ci sono arrivati e «fatti_prima» gli scambi già fatti). Chi è già passato di mano nella
    finestra tra loro non si muove di nuovo. Restituisce gli scambi fatti con, per i controlli, il guadagno di ognuno secondo le proprie
    stime e secondo i valori veri (niente scambi a senso unico) e il cambio della forza vera delle due rotazioni."""
    club_ia = [s for s in squadre if not s.utente]
    ordine = list(club_ia) if chi is None else [s for s in club_ia if s in chi]
    q.rnd.shuffle(ordine)
    conclusi = set() if conclusi is None else conclusi
    fatti = []
    for s in ordine:
        if s.numero in conclusi:
            continue
        provati = gia_mossi(list(fatti_prima) + fatti)
        for _ in range(massimo):
            if s.numero in conclusi:
                break
            altri = [o for o in club_ia if o is not s and o.numero not in conclusi]
            p = proposta_del_computer(q, s, altri, provati, lambda o, x: valore_di(q, o, x))
            if p is None:
                break
            o, cede_s, cede_o, mio, suo = p
            provati.update(x.id for x in cede_o)
            accetta, _, mio_o, _ = valuta(q, o, s, cede_o, cede_s)
            if accetta:
                fatti.append(concludi(q, s, o, cede_s, cede_o, mio, mio_o))
                provati.update(x.id for x in cede_s)
                for n in (s.numero, o.numero):
                    if sum(n in (x["da"], x["a"]) for x in [*fatti_prima, *fatti]) >= SCAMBI_PER_CLUB:
                        conclusi.add(n)
    return fatti


def stima_pubblica(q, o, x):
    """Valore di un giocatore secondo la stima pubblica (con metà della crescita che manca); le scelte secondo
    l'orizzonte di o."""
    if isinstance(x, club.Scelta):
        return valore_scelta(q, o, x)
    return club.stima_pubblica(x)


def proposte_all_utente(q, u, squadre, finestra, quante=RICEVUTE_MASSIME, tentativi=None, giornata=None):
    """LEG095: club del computer in ordine casuale propongono all'utente scambi buoni per loro che, secondo la stima
    pubblica, l'utente potrebbe accettare: fino a 3 proposte aperte, una per club, ognuna per un giocatore diverso.
    In stagione provano solo «tentativi» club e la proposta ricorda la giornata (DEC54)."""
    altri = [s for s in squadre if s is not u and not s.utente]
    q.rnd.shuffle(altri)
    if tentativi is not None:
        altri = altri[:tentativi]
    chiesti = {x.id for p in finestra.ricevute for x in p["cede_u"]}
    for s in altri:
        if len(finestra.ricevute) >= quante:
            break
        if any(p["club"] == s.numero for p in finestra.ricevute):
            continue
        p = proposta_del_computer(q, s, [u], chiesti, lambda o, x: stima_pubblica(q, o, x), SOGLIA_UTENTE)
        if p is not None:
            _, cede_s, cede_u, _, _ = p
            chiesti.update(x.id for x in cede_u)
            finestra.ricevute.append({"club": s.numero, "cede_u": cede_u, "cede_s": cede_s, "giornata": giornata})


def vale_ancora(q, u, s, p):
    """LEG270: vero se il club s rifarebbe la proposta p all'utente: gli elementi ci sono ancora tutti e con i valori di
    adesso (un infortunio lungo, un ruolo ormai coperto) non ci perde."""
    if any(problemi_elemento(q, da, a, x) for da, a, cede in ((s, u, p["cede_s"]), (u, s, p["cede_u"]))
           for x in cede if not isinstance(x, Crediti)):
        return False
    arrivi = giocatori(p["cede_u"])
    propri = prudenti(q, s, valori_di(q, s, valutata(s) + arrivi), arrivi)
    return guadagno(Rosa(q, s, propri), p["cede_s"], p["cede_u"])[0] >= SOGLIA_RIPENSA


def ripensa(q, u, squadre_per_numero, finestra, giornata):
    """LEG270: in stagione, dopo ogni giornata, i club riguardano le proposte che hanno fatto all'utente e ritirano
    quelle che non rifarebbero."""
    for p in list(finestra.ricevute):
        if not vale_ancora(q, u, squadre_per_numero[p["club"]], p):
            finestra.ricevute.remove(p)
            finestra.ritirate.append((giornata, p["club"]))


# ---------------------------------------------------------------- l'utente (LEG095)

def ricevuta_da(finestra, s):
    """La proposta aperta che l'utente ha ricevuto dal club s, o None (al massimo una per club)."""
    return next((p for p in finestra.ricevute if p["club"] == s.numero), None)


def chiudi_ricevuta(finestra, s):
    """LEG179: concluso uno scambio con il club s, la proposta che aveva fatto all'utente non vale più."""
    finestra.ricevute = [p for p in finestra.ricevute if p["club"] != s.numero]


def stessi_elementi(p, cede_u, cede_s):
    """Se lo scambio è proprio quello della proposta ricevuta p, crediti compresi."""
    return all({x.id for x in p[lato]} == {x.id for x in cede} for lato, cede in (("cede_u", cede_u), ("cede_s", cede_s)))


def proponi(q, u, s, cede_u, cede_s, finestra):
    """Proposta dell'utente u al club del computer s, anche come controproposta a quella ricevuta da lui (LEG179: se è
    uguale il club dice sì; se dice no, la sua resta aperta). Solleva ValueError se non si può fare; altrimenti conta
    la proposta, la esegue se accettata e restituisce (accettata, motivo, controproposta o None)."""
    if not finestra.aperta:
        raise ValueError("La finestra degli scambi è chiusa")
    if s.utente or s is u:
        raise ValueError("Si propone a un club del computer")
    problemi = ostacoli(q, u, s, cede_u, cede_s)
    if problemi:
        raise ValueError("; ".join(problemi))
    finestra.proposte[s.numero] = finestra.proposte.get(s.numero, 0) + 1
    rifiuti = finestra.rifiuti.get(s.numero, 0)
    accetta, motivo, mio, suo = valuta(q, s, u, cede_s, cede_u, rifiuti)
    ricevuta = ricevuta_da(finestra, s)
    if not accetta and ricevuta is not None and stessi_elementi(ricevuta, cede_u, cede_s):
        accetta, motivo = True, "Affare fatto."
    contro = None
    finestra.contro.pop(s.numero, None)
    if accetta:
        esegui(u, s, cede_u, cede_s, q)
        chiudi_ricevuta(finestra, s)
    else:
        contro = controproposta(q, s, u, cede_u, cede_s, rifiuti + 1)
        finestra.rifiuti[s.numero] = rifiuti + 1
        if contro is not None:
            finestra.contro[s.numero] = contro
    finestra.esiti.append({"club": s.numero, "cede": [x.id for x in cede_u], "riceve": [x.id for x in cede_s],
                           "accettato": accetta, "motivo": motivo, "guadagno_club": mio, "guadagno_utente": suo})
    return accetta, motivo, contro


def controproposta(q, s, u, cede_u, cede_s, rifiuti):
    """Dopo un rifiuto il club chiede in più un giocatore o una scelta dell'utente, o toglie uno dei suoi elementi,
    o chiede i crediti che mancano (a passi di 0,5); tra le varianti che accetterebbe con un margine di almeno 0,5
    sceglie quella che gli rende meno. Restituisce (cede_u, cede_s) o None."""
    varianti = []
    if len(giocatori(cede_u)) < MASSIMO_PER_PARTE:
        varianti += [(cede_u + [g], cede_s) for g in u.rosa
                     if g not in cede_u and cedibile(q, g)]
    if len(scelte_in(cede_u)) < MASSIMO_SCELTE:
        varianti += [(cede_u + [x], cede_s) for x in scelte_da_offrire(q, u, MASSIMO_SCELTE * 2, per=s)
                     if x not in cede_u]
    if len(cede_s) > 1:
        varianti += [(cede_u, [y for y in cede_s if y is not x]) for x in cede_s]
    _, _, mio0, _ = valuta(q, s, u, cede_s, cede_u, rifiuti)
    manca = SOGLIA + RIALZO * rifiuti + MARGINE_CONTRO - mio0
    vc = cs.valore_credito(s, q.par) or cs.VALORE_CREDITO
    if manca > 0:
        if crediti(cede_s):
            varianti.append((cede_u, con_crediti(cede_s, max(0.0, crediti(cede_s) - arrotonda_su(manca / vc)))))
        else:
            varianti.append((con_crediti(cede_u, crediti(cede_u) + arrotonda_su(manca / vc)), cede_s))
    migliore = None
    for cu, cs_ in varianti:
        if not cs_ or ostacoli(q, u, s, cu, cs_):
            continue
        accetta, _, mio, _ = valuta(q, s, u, cs_, cu, rifiuti)
        if accetta and mio >= SOGLIA + RIALZO * rifiuti + MARGINE_CONTRO and (migliore is None or mio < migliore[0]):
            migliore = (mio, cu, cs_)
    return (migliore[1], migliore[2]) if migliore else None


def accetta_controproposta(q, u, s, finestra):
    """L'utente accetta la controproposta aperta del club s: non consuma un'altra proposta."""
    contro = finestra.contro.pop(s.numero, None)
    if contro is None:
        raise ValueError("Nessuna controproposta aperta con questo club")
    cede_u, cede_s = contro
    problemi = ostacoli(q, u, s, cede_u, cede_s)
    if problemi:
        raise ValueError("La controproposta non è più valida: " + "; ".join(problemi))
    esegui(u, s, cede_u, cede_s, q)
    chiudi_ricevuta(finestra, s)
    finestra.esiti.append({"club": s.numero, "cede": [x.id for x in cede_u], "riceve": [x.id for x in cede_s],
                           "accettato": True, "motivo": "Controproposta accettata."})
    return cede_u, cede_s


def accetta_ricevuta(q, u, squadre_per_numero, finestra, indice):
    """L'utente accetta la proposta numero «indice» ricevuta da un club del computer."""
    if not 0 <= indice < len(finestra.ricevute):
        raise ValueError("Proposta inesistente")
    p = finestra.ricevute[indice]
    s = squadre_per_numero[p["club"]]
    problemi = ostacoli(q, u, s, p["cede_u"], p["cede_s"])
    if problemi:
        raise ValueError("La proposta non è più valida: " + "; ".join(problemi))
    finestra.ricevute.pop(indice)
    esegui(u, s, p["cede_u"], p["cede_s"], q)
    finestra.esiti.append({"club": s.numero, "cede": [x.id for x in p["cede_u"]],
                           "riceve": [x.id for x in p["cede_s"]], "accettato": True,
                           "motivo": "Proposta del club accettata."})
    return p


# ---------------------------------------------------------------- ricerca di scambi (LEG168, DEC65)

def problemi_pacchetto(q, u, pacchetto, nome=None, altro=None):
    """Perché l'utente u non può mettere sul mercato questo pacchetto (lista vuota se può): le regole di LEG092 per
    la sua parte. Il diritto di scambio no, perché è tra una sua scelta e una di un club preciso. altro (LEG278): u è un
    club del computer e il pacchetto va a quel club, quindi vale anche il diritto."""
    problemi = []
    if (not pacchetto or len(giocatori(pacchetto)) > MASSIMO_PER_PARTE or len(scelte_in(pacchetto)) > MASSIMO_SCELTE
            or sum(isinstance(x, Crediti) for x in pacchetto) > 1):
        problemi.append(f"da 1 a {MASSIMO_PER_PARTE} giocatori e fino a {MASSIMO_SCELTE} scelte")
    importo = crediti(pacchetto)
    if importo < 0 or importo > cs.disponibile(u) + EPS:
        chi = "non hai" if altro is None else f"{nome(u) if nome else u.nome} non ha"
        problemi.append(f"{chi} {Crediti(importo).nome} disponibil{'e' if importo == 1 else 'i'}")
    for x in pacchetto:
        if isinstance(x, club.Diritto) and altro is None:
            problemi.append("il diritto di scambio si dà a un club preciso")
        elif not isinstance(x, Crediti):
            problemi += problemi_elemento(q, u, altro or u, x, nome)
    if len({x.id for x in pacchetto}) != len(pacchetto):
        problemi.append("elementi ripetuti")
    return problemi


def fermata(q, u, s, pacchetto, cede):
    """LEG312: uno scambio che piace al club s e all'utente u ma non è in regola: che cosa lo ferma dalla parte
    dell'utente (freni_club), o None se non basta sistemare la sua rosa e i suoi stipendi."""
    def nome(x):
        return x.nome
    if problemi_club(q, s, cede, pacchetto, nome) or problemi_prime(q, mosse_a_due(u, s, pacchetto, cede), nome):
        return None
    return frozenset(che for che, _ in freni_club(q, u, pacchetto, cede, nome)) or None


def offerta_per(q, u, s, pacchetto, rosa_pub, rifiuti=0, fermate=None):
    """LEG168: l'offerta del club del computer s per il pacchetto che l'utente u mette sul mercato, cioè quello che s
    gli darebbe in cambio. È uno scambio che s accetterebbe se glielo proponesse l'utente (valuta, con i rifiuti già
    dati nella finestra) e che secondo la stima pubblica (rosa_pub) rende all'utente almeno SOGLIA_UTENTE, come le
    proposte del computer; tra questi s sceglie quello che rende di più a lui: un'offerta da trattativa (DEC65).
    Prova ogni giocatore cedibile e ogni scelta che vale qualcosa, da soli e con i soli crediti che servono; poi, per
    al massimo RICERCA_GIRI elementi, allarga le RICERCA_FASCIO offerte quasi buone (a s conviene, all'utente non
    ancora, o mancano giocatori per le regole della rosa) con uno degli RICERCA_CANDIDATI elementi che valgono di più
    all'utente per quanto costano a s, o con i crediti che mancano. fermate: un insieme dove mettere che cosa ha fermato
    le offerte buone per tutti e due ma non in regola per l'utente (LEG312). Restituisce (cede_s, guadagno di s,
    guadagno dell'utente secondo la stima pubblica) o None se s non è interessato."""
    soglia = SOGLIA + RIALZO * rifiuti
    elementi_u = valutata(u)
    valori = valori_di(q, s, valutata(s) + elementi_u)
    rosa_s = Rosa(q, s, prudenti(q, s, valori, elementi_u))
    rosa_u = Rosa(q, u, valori)          # come s immagina il guadagno dell'utente (valuta)
    vc_u = cs.valore_credito(u, q.par) or cs.VALORE_CREDITO
    cassa = 0.0 if crediti(pacchetto) else cs.disponibile(s)
    migliore = None
    visti = set()

    def esamina(cede, mio, pub):
        """Tiene la migliore offerta buona; restituisce l'offerta se è quasi buona (da allargare)."""
        nonlocal migliore
        if mio < soglia or (migliore is not None and mio <= migliore[1]):
            return None
        if (pub >= SOGLIA_UTENTE - EPS and regge(q, s, cede, pacchetto)
                and guadagno(rosa_u, pacchetto, cede)[0] <= mio):
            if not ostacoli(q, u, s, pacchetto, cede):
                migliore = (cede, mio, pub)
                return None
            if fermate is not None:
                fermate.add(fermata(q, u, s, pacchetto, cede))
        return cede, mio, pub

    def prova(cede):
        if cede is None or frozenset(x.id for x in cede) in visti:
            return None
        visti.add(frozenset(x.id for x in cede))
        mio = guadagno(rosa_s, cede, pacchetto)[0]
        if mio < soglia:
            return None
        return esamina(cede, mio, guadagno(rosa_pub, pacchetto, cede)[0])

    def con_soldi(cede, pub):
        importo = arrotonda_su((SOGLIA_UTENTE - pub) / vc_u)
        return con_crediti(cede, importo) if 0 < importo <= cassa + EPS else None

    mio0 = guadagno(rosa_s, [], pacchetto)[0]
    pub0 = guadagno(rosa_pub, pacchetto, [])[0]
    elementi = ([g for g in s.rosa if cedibile(q, g)]
                + [x for x in offribili(q, s) if valore_scelta(q, u, x) > 0])
    quasi, resa = [], {}
    for x in elementi:
        visti.add(frozenset([x.id]))
        mio = guadagno(rosa_s, [x], pacchetto)[0]
        pub = guadagno(rosa_pub, pacchetto, [x])[0]
        resa[x.id] = (pub - pub0) - (mio0 - mio)
        z = esamina([x], mio, pub)
        if z is not None:
            quasi.append(z)
    soldi = con_soldi([], pub0)
    if soldi is not None:
        prova(soldi)
    candidati = sorted(elementi, key=lambda x: (-resa[x.id], x.id))[:RICERCA_CANDIDATI]
    for giro in range(RICERCA_GIRI):
        fascio = sorted(quasi, key=lambda z: (-z[2], -z[1], sorted(x.id for x in z[0])))[:RICERCA_FASCIO]
        quasi = []
        for cede, _, pub in fascio:
            if pub < SOGLIA_UTENTE:
                prova(con_soldi(cede, pub))
            if giro == RICERCA_GIRI - 1:
                continue
            for x in candidati:
                nuovo = cede + [x]
                if (x in cede or len(giocatori(nuovo)) > MASSIMO_PER_PARTE
                        or len(scelte_in(nuovo)) > MASSIMO_SCELTE):
                    continue
                z = prova(nuovo)
                if z is not None:
                    quasi.append(z)
    return migliore


def offerte(q, u, pacchetto, squadre, finestra, nome=None):
    """LEG168 (DEC65): ricerca di scambi. L'utente mette sul mercato un pacchetto (giocatori, scelte); ogni club del
    computer interessato risponde con la sua offerta (offerta_per). Non conta come proposta né come rifiuto.
    Restituisce ([(club, cede_club, guadagno del club, guadagno dell'utente secondo la stima pubblica)], dalla
    migliore per l'utente, {che cosa: club}): quanti club farebbero un'offerta se non fosse per il posto in rosa, gli
    stipendi o i ruoli dell'utente (LEG312), ognuno contato una volta, con meno cose possibile da sistemare."""
    problemi = problemi_pacchetto(q, u, pacchetto, nome)
    if problemi:
        raise ValueError("; ".join(problemi))
    altri = [s for s in squadre if s is not u and not s.utente]
    pubblici = {g.id: stima_pubblica(q, u, g) for s in [u] + altri for g in valutata(s)}
    rosa_pub = Rosa(q, u, pubblici)      # una sola per tutti i club: le rotazioni già fatte si riusano
    esito, fermi = [], Counter()
    for s in altri:
        fermate = set()
        o = offerta_per(q, u, s, pacchetto, rosa_pub, finestra.rifiuti.get(s.numero, 0), fermate)
        fermate.discard(None)
        if o is not None:
            esito.append((s, *o))
        elif fermate:
            fermi[min(fermate, key=lambda f: (len(f), sorted(f)))] += 1
    esito.sort(key=lambda z: (-z[3], -z[2], z[0].numero))
    return esito, fermi


# ---------------------------------------------------------------- «Che cosa volete per lui?» (LEG278, DEC129)

def prezzi_di(q, u, s, pacchetto, rifiuti=0):
    """LEG278: che cosa il club del computer s vorrebbe dall'utente u per il pacchetto (giocatori, scelte, crediti di s).
    Una richiesta è uno scambio che s accetterebbe se glielo proponesse l'utente (come valuta, con i no già detti nella
    finestra). s prova ogni giocatore e ogni scelta dell'utente da soli, e i soli crediti; poi, fino a RICERCA_GIRI
    elementi, allarga le RICERCA_FASCIO richieste più vicine a bastargli con uno degli RICERCA_CANDIDATI elementi che gli
    rendono di più per quanto costano all'utente, o con i crediti che mancano. Se una richiesta gli basta ma non è in
    regola, prova ad aggiungere un giocatore dell'utente. Solo se così non trova niente mette anche un suo giocatore, per
    far quadrare gli stipendi. Vengono prima le richieste che secondo la stima pubblica all'utente non costano niente, e
    tra queste quella che rende di più al club; poi le meno care. Ognuna ruota attorno a un pezzo diverso. Restituisce
    ([(cede_u, cede_s, guadagno di s, guadagno dell'utente secondo la stima pubblica)], motivo se non ce ne sono)."""
    via = any(g.cessione for g in giocatori(pacchetto))
    soglia = (SOGLIA_CESSIONE if via else SOGLIA) + RIALZO * rifiuti
    elementi_u = valutata(u)
    valori = valori_di(q, s, valutata(s) + elementi_u)
    pubblici = {g.id: stima_pubblica(q, u, g) for g in elementi_u + valutata(s)}
    rosa_s = Rosa(q, s, prudenti(q, s, valori, elementi_u))
    rosa_u = Rosa(q, u, valori)          # come s immagina il guadagno dell'utente (valuta)
    rosa_pub = Rosa(q, u, pubblici)
    vc_s = cs.valore_credito(s, q.par) or cs.VALORE_CREDITO
    cassa = 0.0 if crediti(pacchetto) else cs.disponibile(u)
    elementi = ([g for g in u.rosa if cedibile(q, g)]
                + [x for x in offribili(q, u) if valore_scelta(q, s, x) > 0])
    base = guadagno(rosa_s, pacchetto, [])[0]
    base_pub = guadagno(rosa_pub, [], pacchetto)[0]
    peso, resa = {}, {}                  # quanto l'elemento rende al club; lo stesso meno quanto costa all'utente
    for x in elementi:
        peso[x.id] = guadagno(rosa_s, pacchetto, [x])[0] - base
        resa[x.id] = peso[x.id] + guadagno(rosa_pub, [x], pacchetto)[0] - base_pub
    candidati = sorted(elementi, key=lambda x: (-resa[x.id], x.id))[:RICERCA_CANDIDATI]
    in_regola = True                     # falso se una richiesta gli basterebbe ma le regole la fermano

    def cerca(del_suo):
        nonlocal in_regola
        buone, visti = [], set()

        def esamina(cede, da):
            """Mette da parte una richiesta buona; restituisce le altre come (in regola, quanto manca, cede, da,
            guadagno di s), da allargare."""
            chiave = frozenset(x.id for x in cede), frozenset(x.id for x in da)
            if chiave in visti or len(giocatori(cede)) > MASSIMO_PER_PARTE or len(scelte_in(cede)) > MASSIMO_SCELTE:
                return None
            visti.add(chiave)
            mio, pub = guadagno(rosa_s, da, cede)[0], guadagno(rosa_pub, cede, da)[0]
            manca = min(mio - soglia, 0.0) + min(pub, 0.0)
            if mio >= soglia:
                if ostacoli(q, u, s, cede, da) or not regge(q, s, da, cede):
                    return False, manca, cede, da, mio
                if via or guadagno(rosa_u, cede, da)[0] <= mio:
                    buone.append((cede, da, mio, pub))
                    return None
            return True, manca, cede, da, mio

        def con_soldi(cede, da, mio):
            importo = arrotonda_su((soglia - mio) / vc_s)
            if 0 < importo <= cassa + EPS:
                esamina(con_crediti(cede, importo), da)

        def pareggi(cede, da):
            """Le stesse richieste con un giocatore in più che le mette in regola, dal meno prezioso."""
            def prova(rosa, presi, fai):
                if len(giocatori(presi)) >= MASSIMO_PER_PARTE:
                    return []
                altri = sorted((g for g in rosa if g.contratto is not None and g not in presi),
                               key=lambda g: (pubblici[g.id], g.id))
                return [z for z in map(fai, altri) if not ostacoli(q, u, s, *z)][:ZAVORRE]
            trovati = prova(u.rosa, cede, lambda g: (cede + [g], da))
            if not trovati and del_suo and len(da) == len(pacchetto):
                trovati = prova(s.rosa, da, lambda g: (cede, da + [g]))
            return trovati

        quasi = [z for z in (esamina([x], pacchetto) for x in elementi) if z is not None]
        con_soldi([], pacchetto, base)
        for giro in range(RICERCA_GIRI):
            quasi.sort(key=lambda z: (-z[1], sorted(x.id for x in z[2]), len(z[3])))
            fascio = [z for z in quasi if z[0]][:RICERCA_FASCIO]
            fermi = [z for z in quasi if not z[0]][:RICERCA_FASCIO]
            in_regola = in_regola and not fermi
            nuovi = [esamina(*z) for _, _, cede, da, _ in fermi for z in pareggi(cede, da)]
            for _, _, cede, da, mio in fascio:
                con_soldi(cede, da, mio)
                if giro < RICERCA_GIRI - 1:
                    nuovi += [esamina(cede + [x], da) for x in candidati if x not in cede]
            quasi = [z for z in nuovi if z is not None]
        return buone

    buone = cerca(False) or cerca(True)
    buone.sort(key=lambda z: (-min(z[3], 0.0), -z[2], sorted(x.id for x in z[0])))
    scelte, pezzi = [], set()
    for cede, da, mio, pub in buone:
        ids = {x.id for x in cede}
        pezzo = max(cede, key=lambda x: (peso.get(x.id, 0.0), x.id)).id     # quello che al club interessa di più
        if pezzi & ids or any(pezzo in {x.id for x in z[0]} for z in scelte):
            continue
        if scelte and min(pub, 0.0) < min(scelte[0][3], 0.0) - PREZZO_SCARTO:
            break
        scelte.append((cede, da, mio, pub))
        pezzi.add(pezzo)
        if len(scelte) == PREZZI:
            break
    return scelte, "" if scelte else PREZZO_VALORE if in_regola else PREZZO_REGOLE


def prezzi(q, u, s, pacchetto, finestra, nome=None):
    """LEG278 (DEC129): l'utente u chiede al club del computer s che cosa vorrebbe per un suo pacchetto. Non conta come
    proposta né come rifiuto. Restituisce quello che dice prezzi_di."""
    if s.utente or s is u:
        raise ValueError("Si chiede a un club del computer")
    problemi = problemi_pacchetto(q, s, pacchetto, nome, altro=u)
    if problemi:
        raise ValueError("; ".join(problemi))
    return prezzi_di(q, u, s, pacchetto, finestra.rifiuti.get(s.numero, 0))


# ---------------------------------------------------------------- scambi a 3 o 4 squadre (LEG279-LEG280, DEC130)

def parte(s, mosse):
    """Che cosa cede e che cosa riceve in tutto il club s. mosse: (elemento, chi lo dà, chi lo riceve)."""
    return [x for x, da, _ in mosse if da is s], [x for x, _, a in mosse if a is s]


def ostacoli_tra(q, squadre, mosse, nome=None):
    """LEG279: perché lo scambio a 3 o 4 squadre non si può fare (lista vuota se si può). Ogni club dà e riceve almeno un
    elemento e dà al massimo 3 giocatori e 4 scelte; chi dà crediti non ne riceve. Per il
    resto valgono, club per club, le regole di uno scambio a due (problemi_club) su tutto quello che cede e riceve."""
    nome = nome or (lambda s: s.nome)
    dentro = {s.numero for s in squadre}
    if not 3 <= len(squadre) <= SQUADRE_SCAMBIO or len(dentro) != len(squadre):
        return [f"servono 3 o {SQUADRE_SCAMBIO} squadre diverse"]
    if any(da is a or not {da.numero, a.numero} <= dentro for _, da, a in mosse):
        return ["ogni elemento passa da una delle squadre a un'altra"]
    problemi = []
    parti = [(s, *parte(s, mosse)) for s in squadre]
    for s, cede, riceve in parti:
        if not cede or not riceve:
            problemi.append(f"{nome(s)} non {'dà' if riceve else 'riceve' if cede else 'dà e non riceve'} niente")
        if len(giocatori(cede)) > MASSIMO_PER_PARTE or len(scelte_in(cede)) > MASSIMO_SCELTE:
            problemi.append(f"{nome(s)} può dare al massimo {MASSIMO_PER_PARTE} giocatori e {MASSIMO_SCELTE} scelte")
        if len(giocatori(riceve)) > MASSIMO_RICEVUTI:
            problemi.append(f"{nome(s)} può ricevere al massimo {MASSIMO_RICEVUTI} giocatori")
        soldi, importo = [x for x in cede if isinstance(x, Crediti)], crediti(cede)
        if soldi and crediti(riceve):
            problemi.append(f"{nome(s)} non può dare e ricevere crediti nello stesso scambio")
        if any(x.importo <= 0 for x in soldi) or importo > cs.disponibile(s) + EPS:
            problemi.append(f"{nome(s)} non ha {Crediti(importo).nome} disponibil{'e' if importo == 1 else 'i'}")
    veri = [(x, da, a) for x, da, a in mosse if not isinstance(x, Crediti)]
    if len({(da.numero, a.numero) for x, da, a in mosse if isinstance(x, Crediti)}) != len(mosse) - len(veri):
        problemi.append("i crediti tra due club vanno in una cifra sola")
    problemi += [p for x, da, a in veri for p in problemi_elemento(q, da, a, x, nome)]
    if len({x.id for x, _, _ in veri}) != len(veri):
        problemi.append("elementi ripetuti")
    usate = [k for x, da, a in veri if scelte_in([x]) for k in usate_da(q, da, a, x)]
    if len(set(usate)) != len(usate):
        problemi.append("la stessa scelta compare due volte nello scambio")
    if problemi:
        return problemi
    insieme = {squadre[0].numero}          # chi è collegato all'utente da una mossa, anche passando da altri
    for _ in squadre:
        insieme |= {s.numero for _, da, a in mosse if {da.numero, a.numero} & insieme for s in (da, a)}
    if insieme != dentro:
        return ["sono due scambi separati: falli uno alla volta"]
    return [p for s, cede, riceve in parti for p in problemi_club(q, s, cede, riceve, nome)] + problemi_prime(q, mosse, nome)


def risponde(q, s, u, mosse, rifiuti=0):
    """LEG280: la risposta del club del computer s allo scambio a più squadre dell'utente u: la stessa di uno scambio a due
    (valuta), con tutto quello che s cede e riceve e tutto quello che cede e riceve l'utente."""
    return valuta(q, s, u, *parte(s, mosse), rifiuti, parte(u, mosse))


def proponi_tra(q, u, altri, mosse, finestra):
    """LEG280: proposta dell'utente u agli altri club (2 o 3) insieme. Lo scambio si fa se dicono tutti sì; chi dice no
    diventa più esigente (DEC55), gli altri no. Solleva ValueError se non si può fare; altrimenti restituisce
    (fatto, [(club, dice sì, motivo)], mosse a cui direbbero tutti sì o None)."""
    if not finestra.aperta:
        raise ValueError("La finestra degli scambi è chiusa")
    if any(s.utente or s is u for s in altri):
        raise ValueError("Si propone a club del computer")
    problemi = ostacoli_tra(q, [u, *altri], mosse)
    if problemi:
        raise ValueError("; ".join(problemi))
    risposte = []
    for s in altri:
        finestra.proposte[s.numero] = finestra.proposte.get(s.numero, 0) + 1
        finestra.contro.pop(s.numero, None)
        accetta, motivo, _, _ = risponde(q, s, u, mosse, finestra.rifiuti.get(s.numero, 0))
        risposte.append((s, accetta, motivo))
    fatto, rilancio = all(si for _, si, _ in risposte), None
    if fatto:
        esegui_mosse(mosse, q)
        for s in altri:
            chiudi_ricevuta(finestra, s)
    else:
        for s, si, _ in risposte:
            if not si:
                finestra.rifiuti[s.numero] = finestra.rifiuti.get(s.numero, 0) + 1
        rilancio = che_cosa_manca(q, u, altri, mosse, finestra)
    finestra.esiti.append({"club": [s.numero for s in altri], "mosse": [(x.id, da.numero, a.numero) for x, da, a in mosse],
                           "accettato": fatto, "motivo": "; ".join(m for _, si, m in risposte if not si) or "Affare fatto."})
    return fatto, risposte, rilancio


def che_cosa_manca(q, u, altri, mosse, finestra):
    """LEG280: dopo un no, le stesse mosse con quello che manca a chi l'ha detto: per ognuno, come nella controproposta a
    due, un giocatore o una scelta in più dell'utente, uno in meno di quelli che gli dà, o i crediti che mancano; tra le
    aggiunte che accetterebbe con un margine di almeno 0,5 quella che gli rende meno. None se per qualcuno non basta o se
    così un altro direbbe no."""
    squadre = [u, *altri]
    for s in altri:
        rifiuti = finestra.rifiuti.get(s.numero, 0)
        accetta, _, mio0, _ = risponde(q, s, u, mosse, rifiuti)
        if accetta:
            continue
        dati, presi = parte(u, mosse)
        gia = {x.id for x in dati}
        prove = [mosse + [(x, u, s)] for x in u.rosa + scelte_da_offrire(q, u, MASSIMO_SCELTE * 2, per=s)
                 if x.id not in gia and (isinstance(x, club.Scelta) or cedibile(q, x))]
        prove += [[m for m in mosse if m is not via] for via in mosse if via[1] is s and via[2] is u]
        manca = SOGLIA + RIALZO * rifiuti + MARGINE_CONTRO - mio0
        if manca > 0 and not crediti(presi):
            da_me = sum(x.importo for x, da, a in mosse if da is u and a is s and isinstance(x, Crediti))
            importo = da_me + arrotonda_su(manca / (cs.valore_credito(s, q.par) or cs.VALORE_CREDITO))
            prove.append([m for m in mosse if not (m[1] is u and m[2] is s and isinstance(m[0], Crediti))]
                         + [(Crediti(importo), u, s)])
        migliore = None
        for nuove in prove:
            if ostacoli_tra(q, squadre, nuove):
                continue
            accetta, _, mio, _ = risponde(q, s, u, nuove, rifiuti)
            if accetta and mio >= SOGLIA + RIALZO * rifiuti + MARGINE_CONTRO and (migliore is None or mio < migliore[0]):
                migliore = mio, nuove
        if migliore is None:
            return None
        mosse = migliore[1]
    return mosse if all(risponde(q, s, u, mosse, finestra.rifiuti.get(s.numero, 0))[0] for s in altri) else None

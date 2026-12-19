"""Scambi tra club (SPECIFICA, sezione 4, «Scambi»; LEG092-LEG095). Ripreso da scambi.py del calcio, con la rotazione
al posto dell'undici, la regola del 125%, la tassa di lusso, i diritti Bird che passano con il giocatore e la
lotteria nel valore delle scelte.

- Finestre: in estate tra draft e svincolati; in stagione da inizio stagione alla fine di metà stagione, con un
  giro di scambi tra club del computer a ogni giornata e l'ultimo a metà stagione (DEC54). L'utente propone quanto
  vuole (DEC55).
- Elementi: giocatori sotto contratto, scelte del prossimo draft (club.Scelta), crediti della cassa (Crediti).
- Il club del computer valuta lo scambio come cambiamento della propria squadra secondo il suo orizzonte, con le
  sue stime per i giocatori degli altri (club.stima) e senza errori per i propri (DEC34): forza della rotazione, un
  poco la panchina, lo spazio nel tetto, la tassa, i crediti e il costo d'inserimento dei nuovi. Chi arriva da un
  altro club vale un po' meno, secondo l'incertezza (DEC30). Accetta se guadagna almeno la soglia (più il rialzo per
  ogni rifiuto già dato all'utente nella finestra, DEC55) e se, secondo lui, l'altro non guadagna di più. Le stime sono
  fisse per club e giocatore: la stessa proposta riceve la stessa risposta.
- Tutto quello che serve alle valutazioni (modo e valore del tetto, RIF, cassa, scelte previste, inserimento,
  assenze, caso) sta in un Quadro, preparato da stagione.py per ogni finestra.
"""
import functools
import math
from dataclasses import dataclass, field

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
MASSIMO_SCELTE = 2
TENTATIVI_ESTATE = 3       # proposte che ogni club del computer prova agli altri all'apertura della finestra estiva
TENTATIVI_META = 2         # e nell'ultimo giro di metà stagione
RICEVUTE_MASSIME = 3       # proposte del computer all'utente aperte in una finestra, una per club
# DEC54: in stagione, dopo ogni giornata fino a metà campionato
TENTATIVO_GIORNATA = 0.05  # probabilità che un club del computer provi uno scambio con gli altri
PROVE_UTENTE_GIORNATA = 1  # club del computer, a caso, che dopo ogni giornata provano una proposta all'utente
RICEVUTE_GIORNATE = 3      # in stagione una proposta ricevuta vale per 3 giornate
PASSO_CREDITI = 0.5        # i crediti si arrotondano a questo passo
# LEG093: valutazione
SOGLIA = 0.2               # punti di forza che il club del computer vuole guadagnare
RIALZO = 0.05              # DEC55: in più per ogni rifiuto già dato all'utente da quel club nella finestra
PESO_PANCHINA = 0.1
PANCHINA = 4               # i migliori fuori dalla rotazione che contano
RIMPIAZZO = 10.0           # una riserva vale per quanto supera RIF meno questi punti
PESO_SPAZIO = 0.03         # punti per credito liberato nel tetto
INSERIMENTO = 0.06         # punti per giocatore nuovo della rotazione, per punto di affiatamento sopra il riferimento
AFFIATAMENTO_RIF = 55.0
# LEG094: valore della scelta numero k: giocatore atteso a − b·ln k con crescita che manca d (misurati sui draft
# annuali del basket, 4 leghe × 10 stagioni, dicembre 2026: scelta 1 circa 64, 24 circa 46, 48 circa 40)
SCELTA_VALORE = (71.6, 8.2)
SCELTA_DEFICIT = 12.8
# LEG095: controproposte e proposte del computer
MARGINE_CONTRO = 0.5       # la controproposta deve rendere al club anche questo in più
BERSAGLI = 8               # giocatori degli altri club che il proponente considera
BERSAGLI_RISERVE = 2       # per club: riserve dell'altro tra i bersagli
BERSAGLI_TITOLARI = 1      # per club: giocatori della rotazione dell'altro tra i bersagli
MARGINE_BERSAGLIO = 1.0    # un bersaglio vale almeno tanto più del giocatore più debole del suo ruolo in rotazione
CEDIBILI_IA = 4            # riserve del proponente tra cui sceglie che cosa offrire
AGGIUNTE = 2               # offerte quasi buone che il proponente prova a migliorare
SOGLIA_UTENTE = 0.0        # proposte all'utente: quanto l'utente ci guadagna secondo la stima pubblica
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
        self.nome = f"{self.importo:g} crediti".replace(".", ",")


@dataclass
class Quadro:
    """Quello che serve alle valutazioni di una finestra."""
    modo: str
    tetto: float
    rif: float
    par: cs.Parametri
    rnd: object
    squadre: int                                  # numero di club della lega
    previsti: dict = field(default_factory=dict)  # (origine, giro) → numero di scelta atteso
    inserimento: dict = field(default_factory=dict)   # numero del club → costo per giocatore nuovo della rotazione
    assenze: dict = field(default_factory=dict)   # id → parte del resto della stagione che salterà
    meta: bool = False                            # finestra della stagione in corso (DEC54)
    giornata: int = -1                            # giornata in cui è stato preparato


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


# ---------------------------------------------------------------- elementi

def giocatori(cede):
    return [x for x in cede if isinstance(x, gm.Giocatore)]


def scelte_in(cede):
    return [x for x in cede if isinstance(x, club.Scelta)]


def crediti(cede):
    return sum(x.importo for x in cede if isinstance(x, Crediti))


def con_crediti(cede, importo):
    """cede con i crediti portati a «importo» (0: senza crediti)."""
    resto = [x for x in cede if not isinstance(x, Crediti)]
    return resto + [Crediti(importo)] if importo > EPS else resto


def arrotonda_su(x, passo=PASSO_CREDITI):
    return math.ceil(x / passo - EPS) * passo


def stipendi(cede):
    return sum(g.contratto.stipendio for g in giocatori(cede))


def valutata(s):
    """Rosa del club più le sue scelte: quello che il club ha da valutare."""
    return list(s.rosa) + list(s.scelte)


def dopo(elementi, cede, riceve):
    via = {x.id for x in cede}
    return [x for x in elementi if x.id not in via] + [x for x in riceve if not isinstance(x, Crediti)]


# ---------------------------------------------------------------- scelte del draft (LEG094)

@functools.cache
def attese_lotteria(pesi, estratte):
    """Numero di scelta atteso di ogni partecipante alla lotteria (in ordine dal peggiore), con le prime «estratte»
    scelte estratte con quei pesi (tupla) e le altre in ordine. Si calcola una volta sola per pesi."""
    n = len(pesi)
    if estratte >= n and len(set(pesi)) <= 1:     # 1985 (DEC56): tutte uguali, tutto l'ordine estratto
        return ((n + 1) / 2,) * n
    attese = [0.0] * n

    def giro(rimasti, presi, p):
        if len(presi) == min(estratte, n):
            ordine = presi + [i for i in range(n) if i not in presi]
            for k, i in enumerate(ordine, start=1):
                attese[i] += p * k
            return
        totale = sum(pesi[i] for i in rimasti)
        for i in rimasti:
            giro([j for j in rimasti if j != i], presi + [i], p * pesi[i] / totale)

    giro(list(range(n)), [], 1.0)
    return tuple(attese)


def prevedi(squadre, giri, lotteria, classifica=None, qualificate=None):
    """LEG094: numero di scelta atteso di ogni scelta: in estate e a inizio stagione dalla forza delle rose (la più
    debole sceglie prima), in stagione dalla classifica (squadre dalla prima all'ultima); al primo giro con la
    lotteria del formato della carriera (DEC56) tra chi è fuori dai playoff (qualificate: le squadre ai playoff,
    DEC51; None = secondo il numero di squadre). Restituisce {(origine, giro): numero atteso}."""
    n = len(squadre)
    ordine = (sorted(squadre, key=lambda s: (s.forza(), s.numero)) if classifica is None
              else list(classifica)[::-1])
    base = {s.numero: i for i, s in enumerate(ordine, start=1)}
    primo = dict(base)
    dentro = qualificate or cal.formato(n).qualificate
    partecipanti, pesi, estratte = draft.lotteria_di(lotteria, ordine[:max(0, n - dentro)])
    if partecipanti:
        attese = attese_lotteria(pesi, estratte)
        primo.update({s.numero: k for s, k in zip(partecipanti, attese)})
    return {(s.numero, g): (primo[s.numero] if g == 1 else (g - 1) * n + base[s.numero])
            for s in squadre for g in range(1, giri + 1)}


def atteso(k):
    """Valore di oggi e crescita mancante attesi del giocatore preso con la scelta numero k."""
    return SCELTA_VALORE[0] - SCELTA_VALORE[1] * math.log(max(1.0, k)), SCELTA_DEFICIT


def orizzonte(s):
    return s.direttore.orizzonte if s.direttore is not None else 3


def valore_scelta(q, s, x):
    """LEG094: il giocatore atteso arriva con il prossimo draft, quindi conta dalla seconda stagione dell'orizzonte
    del direttore; nella prima vale un rimpiazzo (RIF − 10)."""
    k = q.previsti.get((x.origine, x.giro), (x.giro - 0.5) * q.squadre)
    v0, d0 = atteso(k)
    stagioni = orizzonte(s)
    base = q.rif - RIMPIAZZO
    if stagioni <= 1:
        return base
    crescita = gm.CRESCITA_ANNUA * gm.MINUTAGGIO_CRESCITA[c.RISERVA_ROSA]
    media = sum(v0 + min(d0, crescita * t) for t in range(stagioni - 1)) / (stagioni - 1)
    return base + (media - base) * (stagioni - 1) / stagioni


def propria(s, g):
    """DEC34: i propri giocatori il club li vede ogni giorno e negli scambi li valuta senza errori, con la sola
    proiezione sull'orizzonte del direttore. Con le stime sbagliate si terrebbe stretti proprio quelli che ha preso
    perché li sopravvalutava (maledizione del vincitore dalla parte di chi cede)."""
    return g.proiezione(s.direttore.orizzonte) if s.direttore is not None else g.valore


def valore_di(q, s, x):
    """Valore per il club s di un giocatore o di una scelta: i propri senza errori (DEC34), gli altri con la stima
    del club. A metà stagione un infortunato vale meno per la parte di stagione che salterà, spalmata sull'orizzonte
    del direttore. Un proprio giocatore che ha chiesto la cessione vale 3 punti in meno (LEG152)."""
    if isinstance(x, club.Scelta):
        return valore_scelta(q, s, x)
    v = propria(s, x) if x.squadra == s.numero else club.stima(s, x, q.rnd)
    if x.squadra == s.numero and x.cessione:
        v -= um.SCONTO_CESSIONE   # DEC45, LEG152: chi ha chiesto la cessione il suo club lo lascia andare più volentieri
    assenza = q.assenze.get(x.id, 0.0)
    if assenza:
        v -= assenza * max(0.0, v - (q.rif - RIMPIAZZO)) / orizzonte(s)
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

class Rosa:
    """Un club visto con certi valori (le stime di chi valuta): rotazione e panchina di oggi e dopo uno scambio. La
    rotazione si rifà con costanti.Rotatore, che dà lo stesso risultato di costanti.rotazione senza rifarla da capo;
    chi esce senza essere nella rotazione non la cambia, quindi una rotazione già fatta con gli stessi arrivi e le
    stesse uscite dalla rotazione si riusa."""

    def __init__(self, q, s, valori):
        self.q, self.s, self.valori = q, s, valori
        elementi = valutata(s)
        self.rotatore = c.Rotatore(giocatori(elementi), valori)
        self.ordine = sorted((-valori[x.id], x.id) for x in elementi)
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
        giocano: contano solo nella panchina."""
        via = {x.id for x in cede}
        nuovi = [x for x in riceve if not isinstance(x, Crediti)]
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


def guadagno(rosa, cede, riceve):
    """LEG093: Δrotazione + 0,1·Δpanchina + 0,03·crediti liberati nel tetto − costo d'inserimento − Δtassa·valore
    del credito + Δcrediti·valore del credito, per il club di «rosa» che cede «cede» e riceve «riceve». Il costo
    d'inserimento di ogni nuovo arrivo della rotazione pesa per i suoi minuti. Restituisce (guadagno, rotazione
    prima, rotazione dopo)."""
    q, s = rosa.q, rosa.s
    u0, p0, r0 = rosa.base
    u1, p1, r1 = rosa.bilancio(cede, riceve)
    ceduti, ricevuti = stipendi(cede), stipendi(riceve)
    spazio = (ceduti - ricevuti) * (PESO_SPAZIO if math.isfinite(q.tetto) else 0.0)
    monte = s.monte()
    tassa = ct.tassa(q.modo, q.tetto, monte - ceduti + ricevuti) - ct.tassa(q.modo, q.tetto, monte)
    vc = cs.valore_credito(s, q.par)
    minuti = r1.minuti()
    inserimento = q.inserimento.get(s.numero, 0.0) * sum(minuti.get(id(g), 0) for g in giocatori(riceve))
    totale = (u1 - u0 + PESO_PANCHINA * (p1 - p0) + spazio - inserimento / c.MINUTI_SQUADRA
              - tassa * vc + (crediti(riceve) - crediti(cede)) * vc)
    return totale, r0, r1


def calo_reparto(r0, r1, valori):
    """Il ruolo che perde di più nella rotazione: (ruolo, punti di forza persi), con i valori pesati sui minuti."""
    def somme(rot):
        esito = {r: 0.0 for r in c.RUOLI}
        minuti = rot.minuti()
        for g in [g for g, _ in rot.quintetto] + list(rot.riserve):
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


def valuta(q, s, altro, cede, riceve, rifiuti=0):
    """LEG093: risposta del club del computer s allo scambio in cui cede «cede» e riceve «riceve» da «altro».
    Restituisce (accetta, motivo, guadagno proprio, guadagno dell'altro) secondo le stime di s. Il club rifiuta anche
    se poi la tassa di lusso costerebbe più di quello che ha in cassa (LEG086)."""
    valori = valori_di(q, s, valutata(s) + valutata(altro))
    propri = prudenti(q, s, valori, valutata(altro))
    mio, r0, r1 = guadagno(Rosa(q, s, propri), cede, riceve)
    suo, _, _ = guadagno(Rosa(q, altro, valori), riceve, cede)
    if not regge(q, s, cede, riceve):
        return False, TASSA_TROPPO_ALTA, mio, suo
    if mio < SOGLIA + RIALZO * rifiuti:
        ruolo, calo = calo_reparto(r0, r1, valori)
        if r1.forza < r0.forza and calo > CALO_REPARTO:
            return False, f"Ci indebolisce {REPARTI[ruolo]}.", mio, suo
        return False, "Non ci migliora abbastanza.", mio, suo
    if suo > mio:
        return False, "Vi rafforza più di quanto rafforza noi.", mio, suo
    return True, "Affare fatto.", mio, suo


# ---------------------------------------------------------------- regole ed esecuzione (LEG092)

def ostacoli(q, a, b, cede_a, cede_b, nome=None):
    """Perché lo scambio non si può fare (lista vuota se si può). Oltre alle regole della specifica, nessun club
    scende sotto i 12 giocatori o sotto un minimo di ruolo (se non c'era già): a metà stagione non c'è il
    completamento delle rose."""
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
            problemi.append(f"{nome(s)} non ha {importo:g} crediti disponibili".replace(".", ","))
        for x in cede:
            if isinstance(x, Crediti):
                continue
            if isinstance(x, club.Scelta):
                if x not in s.scelte:
                    problemi.append(f"la scelta {x.id} non è di {nome(s)}")
                continue
            if x.squadra != s.numero or x not in s.rosa:
                problemi.append(f"{x.nome} non è nella rosa di {nome(s)}")
            elif x.contratto is None or x.contratto.anni <= 0:
                problemi.append(f"{x.nome} non è sotto contratto")
            elif x.bloccato:
                problemi.append(f"{x.nome} ha firmato quest'estate o è appena arrivato: non si può scambiare")
    if len({x.id for x in cede_a} | {x.id for x in cede_b}) != len(cede_a) + len(cede_b):
        problemi.append("elementi ripetuti")
    if problemi:
        return problemi
    for s, cede, riceve in ((a, cede_a, cede_b), (b, cede_b, cede_a)):
        if not ct.scambio_ammesso(q.modo, q.tetto, s.monte(), stipendi(cede), stipendi(riceve)):
            problemi.append(f"{nome(s)} non rispetta le regole del tetto ingaggi")
        via, arrivano = giocatori(cede), giocatori(riceve)
        dopo_rosa = len(s.rosa) - len(via) + len(arrivano)
        if dopo_rosa > c.ROSA_MASSIMA:
            problemi.append(f"{nome(s)} supera i {c.ROSA_MASSIMA} giocatori")
        if dopo_rosa < min(c.ROSA_MINIMA, len(s.rosa)):
            problemi.append(f"{nome(s)} scende sotto i {c.ROSA_MINIMA} giocatori")
        for r in c.RUOLI:
            conta = s.conta(r)
            nuova = conta - sum(g.ruolo == r for g in via) + sum(g.ruolo == r for g in arrivano)
            if nuova < min(c.MINIMI[r], conta) or nuova > max(c.MASSIMI[r], conta):
                problemi.append(f"{nome(s)} esce dai limiti di ruolo ({r.lower()})")
    return problemi


def esegui(a, b, cede_a, cede_b):
    """I contratti passano come sono, con le stagioni di fila (i diritti Bird passano con il giocatore); chi arriva
    con uno scambio non si scambia fino alla prossima estate; il piano di allenamento resta al club di prima e si
    libera."""
    for da, verso, cede in ((a, b, cede_a), (b, a, cede_b)):
        importo = crediti(cede)
        if importo:
            cs.muovi(da, -importo, f"Crediti a {verso.nome}")
            cs.muovi(verso, importo, f"Crediti da {da.nome}")
        for x in cede:
            if isinstance(x, Crediti):
                continue
            if isinstance(x, club.Scelta):
                da.scelte.remove(x)
                verso.scelte.append(x)
                continue
            da.piani.pop(x.id, None)
            da.rosa.remove(x)
            verso.rosa.append(x)
            x.squadra, x.bloccato = verso.numero, True
            um.nuovo_club(x)


# ---------------------------------------------------------------- proposte del computer (LEG095)

def proposta_del_computer(q, s, altri, esclusi=(), stima_altro=None, soglia_altro=None):
    """Lo scambio migliore per il club s con uno degli altri club, secondo le stime di s: ci guadagna almeno la
    soglia; secondo lui anche l'altro ci guadagna almeno la soglia, ma non più di lui. Bersagli: i giocatori degli
    altri che migliorerebbero di più la sua rotazione. stima_altro(o, x): come s immagina che l'altro valuti x (tra
    club del computer la stima dell'altro, come in una trattativa; con l'utente la stima pubblica). soglia_altro:
    con l'utente, quanto deve guadagnare secondo stima_altro. Restituisce (altro, cede_s, cede_altro, mio, suo) o
    None."""
    elementi_s = valutata(s)
    valori = valori_di(q, s, elementi_s)
    propri = dict(valori)
    rosa_s = Rosa(q, s, propri)
    rot_s = rosa_s.base[2]
    in_rot = {g.id for g, _ in rot_s.quintetto} | {g.id for g in rot_s.riserve}
    peggiore = {}
    for g, posto in rot_s.quintetto:
        peggiore[g.ruolo] = min(peggiore.get(g.ruolo, math.inf), valori[g.id])
    for g in rot_s.riserve:
        peggiore[g.ruolo] = min(peggiore.get(g.ruolo, math.inf), valori[g.id])
    bersagli, basi = [], {}
    for o in altri:
        valori.update(valori_di(q, s, valutata(o)))
        propri.update(prudenti(q, s, {x.id: valori[x.id] for x in valutata(o)}, valutata(o)))
        basi[o.numero] = Rosa(q, o, valori)
        rot_o = basi[o.numero].base[2]
        suoi = {g.id for g, _ in rot_o.quintetto} | {g.id for g in rot_o.riserve}
        validi = sorted(((propri[g.id] - peggiore[g.ruolo], g.id, g) for g in o.rosa
                         if not (g.bloccato or g.contratto is None or g.id in esclusi or g.ruolo not in peggiore)
                         and propri[g.id] - peggiore[g.ruolo] >= MARGINE_BERSAGLIO), key=lambda x: (-x[0], x[1]))
        riserve_o = [x for x in validi if x[2].id not in suoi][:BERSAGLI_RISERVE]
        titolari_o = [x for x in validi if x[2].id in suoi][:BERSAGLI_TITOLARI]
        bersagli += [(d, gid, g, o) for d, gid, g in riserve_o + titolari_o]
    bersagli.sort(key=lambda x: (-x[0], x[1]))
    cedibili = [g for g in s.rosa if not g.bloccato and g.contratto is not None]
    riserve = sorted((g for g in cedibili if g.id not in in_rot), key=lambda g: (-valori[g.id], g.id))[:CEDIBILI_IA]
    cassa_s = cs.disponibile(s)
    migliore = None
    lettura = {}   # numero di o → (Rosa di o, Rosa di s) secondo stima_altro
    for _, _, t, o in bersagli[:BERSAGLI]:
        if stima_altro is not None and o.numero not in lettura:
            valori_o = {x.id: stima_altro(o, x) for x in valutata(o) + elementi_s}
            propri_o = valori_o if soglia_altro is not None else prudenti(q, o, valori_o, elementi_s)
            lettura[o.numero] = Rosa(q, o, propri_o), Rosa(q, s, valori_o)
        stesso = [g for g in cedibili if g.id in in_rot and g.ruolo == t.ruolo]
        sostituito = [min(stesso, key=lambda g: (valori[g.id], g.id))] if stesso else []
        aggiunte = riserve[:2] + list(s.scelte)
        soglia_o = SOGLIA if soglia_altro is None else soglia_altro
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
                offerte = [[x] for x in riserve + sostituito + list(s.scelte)] + solo_crediti
            else:
                vicine = sorted(da_migliorare, key=lambda z: -z[0])[:AGGIUNTE]
                offerte = [cede + [x] for _, cede in vicine for x in aggiunte if x is not cede[0]]
                for vicino, cede in vicine:
                    importo = arrotonda_su((soglia_o - vicino) / vc_o) + crediti(cede)
                    if 0 < importo <= cassa_s:
                        offerte.append(con_crediti(cede, importo))
            for cede in offerte:
                mio = guadagno(rosa_s, cede, [t])[0]
                if mio < SOGLIA or (migliore is not None and mio <= migliore[3]):
                    continue
                suo = guadagno(basi[o.numero], [t], cede)[0]
                if suo > mio:
                    continue
                suo_o = suo
                if stima_altro is not None and (soglia_altro is not None or suo >= SOGLIA):
                    rosa_o, rosa_s_o = lettura[o.numero]
                    suo_o = guadagno(rosa_o, [t], cede)[0]
                    if (soglia_altro is None and suo_o >= SOGLIA
                            and guadagno(rosa_s_o, cede, [t])[0] > suo_o):
                        continue
                vicino = min(suo, suo_o) if soglia_altro is None else suo_o
                if vicino < soglia_o:
                    da_migliorare.append((vicino, cede))
                    continue
                if ostacoli(q, s, o, cede, [t]) or not regge(q, s, cede, [t]) or (
                        not o.utente and not regge(q, o, [t], cede)):
                    continue
                migliore = (o, cede, [t], mio, suo)
    return migliore


def guadagno_vero(q, s, o, cede_s, cede_o):
    """Per i controlli (non è una regola): il guadagno di s secondo i valori veri, cioè la proiezione sul suo
    orizzonte senza errori di giudizio e di conoscenza; le scelte con il loro valore atteso."""
    veri = {x.id: valore_scelta(q, s, x) if isinstance(x, club.Scelta) else x.proiezione(orizzonte(s))
            for x in valutata(s) + valutata(o)}
    return guadagno(Rosa(q, s, veri), cede_s, cede_o)[0]


def tra_computer(q, squadre, massimo, conclusi=None, chi=None):
    """LEG095: ogni club del computer (o solo quelli in «chi»), in ordine casuale, propone fino a «massimo» scambi
    agli altri club del computer; al massimo uno scambio concluso per club nella finestra («conclusi», che si
    aggiorna, DEC54). Restituisce gli scambi fatti con, per i controlli, il guadagno di ognuno secondo le proprie
    stime e secondo i valori veri (niente scambi a senso unico) e il cambio della forza vera delle due rotazioni."""
    club_ia = [s for s in squadre if not s.utente]
    ordine = list(club_ia) if chi is None else [s for s in club_ia if s in chi]
    q.rnd.shuffle(ordine)
    conclusi = set() if conclusi is None else conclusi
    fatti = []
    for s in ordine:
        if s.numero in conclusi:
            continue
        provati = set()
        for _ in range(massimo):
            altri = [o for o in club_ia if o is not s and o.numero not in conclusi]
            p = proposta_del_computer(q, s, altri, provati, lambda o, x: valore_di(q, o, x))
            if p is None:
                break
            o, cede_s, cede_o, mio, suo = p
            provati.update(x.id for x in cede_o)
            accetta, _, mio_o, _ = valuta(q, o, s, cede_o, cede_s)
            if accetta:
                prima = s.forza(), o.forza()
                vero = guadagno_vero(q, s, o, cede_s, cede_o), guadagno_vero(q, o, s, cede_o, cede_s)
                esegui(s, o, cede_s, cede_o)
                conclusi.update((s.numero, o.numero))
                fatti.append({"da": s.numero, "a": o.numero, "cede_da": [x.id for x in cede_s],
                              "cede_a": [x.id for x in cede_o], "crediti": crediti(cede_s) + crediti(cede_o),
                              "stima_da": mio, "stima_a": mio_o, "vero_da": vero[0], "vero_a": vero[1],
                              "forza_da": s.forza() - prima[0], "forza_a": o.forza() - prima[1]})
                break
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


# ---------------------------------------------------------------- l'utente (LEG095)

def proponi(q, u, s, cede_u, cede_s, finestra):
    """Proposta dell'utente u al club del computer s. Solleva ValueError se non si può fare; altrimenti conta la
    proposta, la esegue se accettata e restituisce (accettata, motivo, controproposta o None)."""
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
    contro = None
    finestra.contro.pop(s.numero, None)
    if accetta:
        esegui(u, s, cede_u, cede_s)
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
                     if g not in cede_u and not g.bloccato and g.contratto is not None]
    if len(scelte_in(cede_u)) < MASSIMO_SCELTE:
        varianti += [(cede_u + [x], cede_s) for x in u.scelte if x not in cede_u]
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
    esegui(u, s, cede_u, cede_s)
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
    esegui(u, s, p["cede_u"], p["cede_s"])
    finestra.esiti.append({"club": s.numero, "cede": [x.id for x in p["cede_u"]],
                           "riceve": [x.id for x in p["cede_s"]], "accettato": True,
                           "motivo": "Proposta del club accettata."})
    return p

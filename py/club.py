"""Club della lega: rosa, tecnico, direttore, scelte del draft, rotazione e forza; come il club valuta un giocatore
(SPECIFICA, sezione 4, «Lega, rose e calendario» e «Scelta del computer»)."""
import itertools
import re
from dataclasses import dataclass, field

import conoscenza as cn
import costanti as c
import regolamento as rg
import tecnici as tc

# LEG023: bonus per ruoli e posizioni scoperti nella valutazione del club
BONUS_RUOLO = 6.0
BONUS_POSIZIONE = 5.0


# LEG024, DEC57: ogni club ha le scelte dei prossimi 7 draft annuali (il prossimo e i 6 dopo)
ANNI_SCELTE = 7
# LEG162, DEC58: se la scelta protetta cade tra le protette resta al club d'origine, e poi…
LIBERA, STESSA, SECONDO, ESTINTA = "L", "S", "G", "E"
POI = {LIBERA: "l'anno dopo, senza protezione", STESSA: "l'anno dopo, con la stessa protezione",
       SECONDO: "la sua scelta del 2° giro dello stesso draft", ESTINTA: "niente: il debito si estingue"}
SLITTAMENTI = 3            # con la stessa protezione passa all'anno dopo al massimo 3 volte, poi diventa il 2° giro
# LEG163, DEC58: la migliore o la peggiore tra due scelte dello stesso draft e dello stesso giro
MIGLIORE, PEGGIORE = "M", "W"


@dataclass(frozen=True)
class Scelta:
    """Scelta del draft annuale che chiude la stagione «anno» (LEG024, DEC57): del club «origine», nel giro dato.
    Protetta (LEG162): se al primo giro cade tra le prime «protezione» resta al club d'origine, e il debito va come
    dice «poi» (LIBERA, STESSA, SECONDO o ESTINTA); «slittamenti»: volte che è già passata all'anno dopo. Con «quale»
    (LEG163) è la migliore (MIGLIORE) o la peggiore (PEGGIORE) tra la scelta del club «origine» e quella del club
    «altra» (origine < altra), dello stesso draft e dello stesso giro: chi ha l'una ha anche l'altra, o la ha un altro
    club. Una scelta semplice ha solo origine, giro e anno."""
    origine: int
    giro: int
    anno: int = 0
    protezione: int = 0
    poi: str = ""
    slittamenti: int = 0
    altra: int = 0
    quale: str = ""

    @property
    def id(self):
        if self.quale:
            return f"S{self.origine}.{self.altra}-{self.giro}-{self.anno}-{self.quale}"
        base = f"S{self.origine}-{self.giro}-{self.anno}"
        return f"{base}-P{self.protezione}{self.poi}{self.slittamenti}" if self.protezione else base

    @property
    def semplice(self):
        return not self.protezione and not self.quale

    @property
    def chiave(self):
        """(origine, giro, anno) della scelta di partenza."""
        return self.origine, self.giro, self.anno

    def basi(self):
        """Le chiavi delle scelte semplici da cui viene: una, o due per la migliore e la peggiore."""
        if self.quale:
            return (self.origine, self.giro, self.anno), (self.altra, self.giro, self.anno)
        return ((self.origine, self.giro, self.anno),)

    def impegni(self):
        """LEG162: le scelte semplici del club d'origine su cui la protezione può ricadere, che restano impegnate
        (non si scambiano) finché la protezione non si risolve."""
        o, a = self.origine, self.anno
        if not self.protezione:
            return set()
        if self.poi == LIBERA:
            return {(o, 1, a + 1)}
        if self.poi == STESSA:
            resto = SLITTAMENTI - self.slittamenti
            return {(o, 1, a + k) for k in range(1, resto + 1)} | {(o, 2, a + resto)}
        if self.poi == SECONDO:
            return {(o, 2, a)}
        return set()


def coppia(a, b, giro, anno, quale):
    """La migliore o la peggiore tra le scelte dei club a e b (LEG163)."""
    return Scelta(min(a, b), giro, anno, altra=max(a, b), quale=quale)


@dataclass(frozen=True)
class Diritto:
    """LEG163, DEC58: diritto di scambio. Il club che lo cede ha la scelta del club «data», l'altro quella del club
    «ricevuta», dello stesso draft e dello stesso giro: dopo lo scambio chi lo riceve ha la migliore delle due e chi
    lo cede la peggiore."""
    data: int
    ricevuta: int
    giro: int
    anno: int

    @property
    def id(self):
        return f"D{self.data}-{self.ricevuta}-{self.giro}-{self.anno}"


def leggi_scelta(testo):
    """Una scelta o un diritto di scambio dal suo id, o None se l'id è di altro."""
    m = re.fullmatch(r"S(\d+)-(\d+)-(\d+)", testo)
    if m:
        return Scelta(*map(int, m.groups()))
    m = re.fullmatch(r"S(\d+)-(\d+)-(\d+)-P(\d+)([LSGE])(\d)", testo)
    if m:
        o, g, a, n, poi, sl = m.groups()
        return Scelta(int(o), int(g), int(a), protezione=int(n), poi=poi, slittamenti=int(sl))
    m = re.fullmatch(r"S(\d+)\.(\d+)-(\d+)-(\d+)-([MW])", testo)
    if m:
        a, b, g, anno, quale = m.groups()
        if int(a) == int(b):
            return None
        return coppia(int(a), int(b), int(g), int(anno), quale)
    m = re.fullmatch(r"D(\d+)-(\d+)-(\d+)-(\d+)", testo)
    if m:
        return Diritto(*map(int, m.groups()))
    return None


@dataclass(frozen=True)
class Limiti:
    """LEG246: le regole votabili su rose e tagli, uguali per tutti i club."""
    rosa: int = c.ROSA_MASSIMA      # giocatori in rosa al massimo
    due_vie: int = 0                # posti in più per i giovani (LEG253)
    infortuni: bool = False         # un posto in più a chi ha un infortunato lungo (LEG254)
    tagli_pieni: bool = False       # chi si taglia pesa per intero, per tutte le stagioni che gli restano (LEG251)
    protetti: int = rg.PROTETTI               # quanti se ne proteggono nel draft di espansione (LEG218)


@dataclass(eq=False)   # un club è uguale solo a sé stesso
class Squadra:
    numero: int
    nome: str
    rosa: list = field(default_factory=list)
    tecnico: object = None
    direttore: object = None
    scelte: list = field(default_factory=list)   # Scelta possedute per i prossimi draft (DEC57)
    posizione_iniziale: int = 0                  # nell'ordine del draft iniziale
    rotazione: object = None                     # costanti.Rotazione della stagione in corso
    staff: dict = field(default_factory=dict)    # ruolo → staff.Persona (LEG050-LEG051)
    utente: bool = False                         # il club dell'utente: mandato, discorsi e priorità li sceglie lui
    mandato: object = None                       # tattica.Mandato della stagione (LEG068-LEG069)
    morale: float = 60.0                         # LEG072
    priorita: str = "normale"                    # dell'utente, per le prossime gare (LEG074)
    piani: dict = field(default_factory=dict)    # id → allenamento.Piano (LEG076)
    intensita: str = "normale"                   # degli allenamenti (LEG077)
    conoscenza: cn.Conoscenza = field(default_factory=cn.Conoscenza)   # dei giocatori (LEG079-LEG081)
    incarichi: list = field(default_factory=list)   # id da osservare scelti dall'utente (LEG081)
    osservazioni: dict = field(default_factory=dict)   # id → lavoro fatto nella stagione (conoscenza.lavoro_nuovo, LEG272)
    rapporti: list = field(default_factory=list)    # dell'utente: gli ultimi incarichi finiti (draft.incarichi, LEG272)
    cassa: float = 0.0                           # crediti (LEG090)
    pagata: bool = False                         # stipendi della stagione di tecnico e staff già pagati
    movimenti: list = field(default_factory=list)   # (voce, importo) della cassa nella stagione
    morto: float = 0.0                           # metà degli stipendi dei tagliati nella stagione (LEG089)
    rinnovi: dict = field(default_factory=dict)  # id → True: chi l'utente tiene con un'opzione del club (LEG084,
                                                 #  LEG282); un numero: le stagioni di un accordo (LEG206)
    offerte: dict = field(default_factory=dict)  # id → stipendio offerto dall'utente a uno svincolato (LEG088)
    durate: dict = field(default_factory=dict)   # id → stagioni di quell'offerta, scelte dall'utente (DEC41)
    forme: dict = field(default_factory=dict)    # id → di quanto cambia ogni stagione, per offerte e rinnovi (LEG236)
    ultime: dict = field(default_factory=dict)   # id → chi decide l'ultima stagione, per offerte e rinnovi (LEG281)
    cifre: dict = field(default_factory=dict)    # id → stipendio della prima stagione, negli accordi di rinnovo (LEG298)
    rifiuti: dict = field(default_factory=dict)  # id → offerte di rinnovo rifiutate, fino alla fine dei rinnovi (LEG298)
    qualificanti: list = field(default_factory=list)   # id a cui l'utente fa l'offerta qualificante (LEG284)
    leader: str | None = None                    # id del leader dello spogliatoio (LEG188)
    pressione: float = 25.0                      # dei media, da 0 a 100 (LEG191)
    rapporto: float = 50.0                       # tra l'utente e il suo tecnico, da 0 a 100 (LEG196)
    rotazioni: dict = field(default_factory=dict)   # «tutte» e «importanti» → tattica.Indicazioni (LEG174)
    schemi: object = None                        # schemi.Schemi con il tecnico di oggi (LEG210)
    gerarchie: object = None                     # schemi.Gerarchie decise dall'utente (LEG212)
    contro: dict = field(default_factory=dict)   # numero di un avversario → contromosse.Piano dell'utente (LEG226)
    situazioni: object = None                    # contromosse.Situazioni decise dall'utente (LEG227-LEG229)
    tifo: float = 50.0                           # tifosi, da 0 a 100 (LEG241)
    monte_inizio: float | None = None            # monte ingaggi a inizio e a fine stagione: in mezzo c'è quello che il
    monte_fine: float | None = None              #  club paga (LEG240)
    conti: tuple = ()                            # i bilanci delle stagioni chiuse, dal più vecchio (LEG240)
    budget: float | None = None                  # il monte più alto per non finire in rosso (LEG243); None = non ancora
    punito: bool = False                         # ha chiuso l'ultima stagione in rosso, con il blocco del mercato (LEG242)
    numeri: dict = field(default_factory=dict)   # id → numero di maglia di chi è in rosa (LEG245)
    limiti: Limiti = Limiti()                    # le regole di oggi su rose e tagli (LEG246)
    morti: tuple = ()                            # quanto peseranno i tagliati nelle prossime stagioni (LEG251)
    tagliati: tuple = ()                         # id di chi ha tagliato dall'inizio dell'ultima estate (LEG268)
    eccezione_usata: bool = False                # l'eccezione per uno svincolato di quest'estate (LEG248)
    posto_infortunio: bool = False               # il posto in più di questa stagione (LEG254)
    giovani: list = field(default_factory=list)  # chi occupa i posti per i giovani (LEG253)

    @property
    def mercato_fermo(self):
        """LEG242: mercato bloccato, finché la cassa non torna sopra zero."""
        return self.punito and self.cassa < 0

    @property
    def posti(self):
        """Quanti giocatori può avere in rosa oggi: 15, o quelli votati dalla lega (LEG246), e uno in più per un infortunato
        lungo (LEG254)."""
        return self.limiti.rosa + (self.limiti.infortuni and self.posto_infortunio)

    @property
    def tutti(self):
        """La rosa e chi occupa i posti per i giovani (LEG253)."""
        return self.rosa + self.giovani

    @property
    def obiettivo_rosa(self):
        """LEG003, LEG026: il computer completa la rosa lasciando un posto libero; l'utente solo fino a 12."""
        return c.ROSA_MINIMA if self.utente else self.limiti.rosa - (c.ROSA_MASSIMA - c.ROSA_COMPUTER)

    def conta(self, ruolo):
        ruoli = c.RUOLO
        return [ruoli[g.posizione] for g in self.rosa].count(ruolo)

    def copertura(self, escluso=None):
        """Quanti giocatori coprono ogni posizione: 1 la principale, 0,5 ogni secondaria."""
        esito = {p: 0.0 for p in c.POSIZIONI}
        for g in self.rosa:
            if g is escluso:
                continue
            esito[g.posizione] += 1
            for p in g.secondarie:
                esito[p] += c.COPERTURA_SECONDARIA
        return esito

    def calcola_rotazione(self):
        self.rotazione = c.rotazione(self.rosa, lambda g: g.valore)
        return self.rotazione

    def forza(self):
        """LEG005: forza della rotazione migliore della rosa di oggi (senza il tecnico)."""
        return c.rotazione(self.rosa, lambda g: g.valore).forza

    def forza_prevista(self):
        """LEG041: forza più l'effetto del tecnico, per l'obiettivo della proprietà."""
        return self.forza() + tc.effetto(self.tecnico)

    def monte(self):
        """LEG085: monte ingaggi: stipendi della rosa più quello che pesa dei tagliati (LEG089, LEG251)."""
        return sum(g.contratto.stipendio for g in self.rosa if g.contratto is not None) + self.morto


def pesa_tagliato(s, g):
    """LEG089, LEG251: quanto resta nel monte del club se taglia g, stagione per stagione: metà dello stipendio di questa, o
    tutto e per tutte quelle che gli restano se la lega ha votato i tagli cari."""
    k = g.contratto
    if k is None:
        return ()
    if not s.limiti.tagli_pieni:
        return (k.stipendio / 2,)
    return tuple(k.fra(i) for i in range(max(1, k.sicure)))   # non la stagione che decide il club (LEG281)


def risparmio(s, g):
    """Quanto si libera nel monte di quest'anno tagliando g."""
    return g.contratto.stipendio - pesa_tagliato(s, g)[0]


def costo_taglio(s, g):
    """LEG251: quello che un taglio costa in tutto."""
    return sum(pesa_tagliato(s, g))


def taglio_caro(s, g):
    """LEG251: con i tagli cari un club del computer non taglia, se può, chi ha ancora più stagioni di contratto."""
    k = g.contratto
    return s.limiti.tagli_pieni and k is not None and k.sicure > 1 and not k.minimo


def taglia(s, g):
    """LEG089: il giocatore diventa svincolato; metà dello stipendio resta nel monte del club per la stagione (o tutto, per
    tutte quelle che gli restano: LEG251). Il piano di allenamento si libera e un accordo di rinnovo salta. Il club non può
    riprenderlo fino alla prossima estate (LEG268)."""
    s.rosa.remove(g)
    s.tagliati += (g.id,)
    pesi = pesa_tagliato(s, g)
    s.morto += sum(pesi[:1])
    if len(pesi) > 1:
        s.morti = tuple(round(a + b, 2) for a, b in itertools.zip_longest(s.morti, pesi[1:], fillvalue=0.0))
    g.squadra, g.contratto, g.ex_squadra = None, None, None
    for scelte in (s.piani, s.rinnovi, s.forme, s.ultime, s.cifre, s.rifiuti):
        scelte.pop(g.id, None)
    return g


def ha_tagliato(s, g):
    """LEG268: il club ha tagliato g dall'inizio dell'ultima estate, e fino alla prossima non può riprenderlo."""
    return g.id in s.tagliati


def rinuncia(s, g):
    """LEG234: il club non firma il giovane che ha appena scelto: diventa svincolato, e niente resta nel monte."""
    s.rosa.remove(g)
    g.squadra = None
    s.piani.pop(g.id, None)
    return g


def tetto_visto(g, visto):
    """LEG233: dove può ancora arrivare il giocatore per il club che oggi lo vede a «visto»: il massimo della forbice, o
    la crescita che manca a chi non ha un potenziale."""
    return visto + max(0.0, g.potenziale[1] - g.valore if g.potenziale_aperto else g.deficit)


def in_rotazione(rot):
    """Gli id di chi gioca in una rotazione."""
    return {g.id for g, _ in rot.quintetto} | {g.id for g in rot.riserve}


def stima_pubblica(g):
    """LEG079: ordine dei candidati: stima pubblica più metà della crescita che manca."""
    return cn.chiave_pubblica(g)


def stima(s, g, rnd, stagioni=None):
    """LEG023, LEG079: valore visto dal club (errore di conoscenza e errore di giudizio del direttore) più la
    proiezione sugli anni del suo orizzonte (o su «stagioni», negli scambi: LEG182) e quello che si aspetta ancora dal
    potenziale (LEG028)."""
    d = s.direttore
    if d is None:
        return g.valore + s.conoscenza.errore(g, rnd)
    giudizio = d.errore_giudizio(g.id, rnd)
    return g.proiezione(d.orizzonte if stagioni is None else stagioni) + giudizio + s.conoscenza.errore(g, rnd) + potenziale_atteso(s, g)


def con_rosa(s, rosa):
    """Lo stesso club con un'altra rosa, solo per fare dei conti: s non cambia. Senza copy.copy, che scrive un segno
    (__slotnames__) sulla classe: mentre si apre un salvataggio di prima (DEC119) sembrerebbe una manomissione."""
    x = object.__new__(type(s))
    x.__dict__.update(s.__dict__)
    x.rosa = rosa
    return x


def interesse(s, g):
    """Quanto il club è interessato a un giovane, con la sua stima (come stima, senza toccare il caso)."""
    anni = s.direttore.orizzonte if s.direttore is not None else 1
    return g.proiezione(anni) + s.conoscenza.vista(g) + potenziale_atteso(s, g)


def potenziale_atteso(s, g):
    """LEG028: quanto il club si aspetta ancora dal potenziale di un giovane: lo scarto atteso dal picco secondo BOOM
    e BUST come li vede, meno lo sviluppo già avvenuto (che è già nel valore)."""
    if not g.potenziale_aperto:
        return 0.0
    boom, bust = s.conoscenza.boom_bust(g)
    return cn.attesa_potenziale(boom, bust, g.larghezza) + g.spinta - g.sviluppo   # LEG201: i premi si vedono


def stima_attuale(s, g, rnd):
    """LEG079, LEG088: valore di oggi visto dal club (errore di conoscenza ed errore di giudizio del direttore), senza
    proiezione: serve a capire se un giocatore entrerebbe nella rotazione."""
    giudizio = s.direttore.errore_giudizio(g.id, rnd) if s.direttore is not None else 0.0
    return g.valore + giudizio + s.conoscenza.errore(g, rnd)


def bisogno_posizione(g, copertura):
    """Da 0 a 1: quanto manca nella rosa la posizione del giocatore (la secondaria conta a metà)."""
    def manca(p):
        obiettivo = c.OBIETTIVO_POSIZIONI[p]
        return max(0.0, obiettivo - copertura[p]) / obiettivo
    return max([manca(g.posizione)] + [c.COPERTURA_SECONDARIA * manca(p) for p in g.secondarie])


def mancanza_ruolo(s, ruolo):
    obiettivo = c.OBIETTIVO_RUOLI[ruolo]
    return max(0, obiettivo - s.conta(ruolo)) / obiettivo


def punteggio(s, g, rnd, copertura, quanto=stima):
    """LEG023: stima + peso·(6·mancanza del ruolo + 5·bisogno della posizione), peso = 0,5 + 0,5·competenza/100. Con
    «quanto» stima_attuale conta il valore di oggi (LEG233)."""
    return quanto(s, g, rnd) + peso_mancanza(s, g, copertura)


def peso_mancanza(s, g, copertura):
    """LEG023: quanto il club dà in più a un giocatore del ruolo e della posizione che gli mancano."""
    peso = s.direttore.peso_bisogni() if s.direttore is not None else 1.0
    return peso * (BONUS_RUOLO * mancanza_ruolo(s, g.ruolo) + BONUS_POSIZIONE * bisogno_posizione(g, copertura))

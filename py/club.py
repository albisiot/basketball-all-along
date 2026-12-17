"""Club della lega: rosa, tecnico, direttore, scelte del draft, rotazione e forza; come il club valuta un giocatore
(SPECIFICA, sezione 4, «Lega, rose e calendario» e «Scelta del computer»)."""
from dataclasses import dataclass, field

import conoscenza as cn
import costanti as c
import tecnici as tc

# LEG023: bonus per ruoli e posizioni scoperti nella valutazione del club
BONUS_RUOLO = 6.0
BONUS_POSIZIONE = 5.0


@dataclass(frozen=True)
class Scelta:
    """Scelta del prossimo draft annuale: del club «origine», nel giro dato (LEG024)."""
    origine: int
    giro: int

    @property
    def id(self):
        return f"S{self.origine}-{self.giro}"


@dataclass(eq=False)   # un club è uguale solo a sé stesso
class Squadra:
    numero: int
    nome: str
    rosa: list = field(default_factory=list)
    tecnico: object = None
    direttore: object = None
    scelte: list = field(default_factory=list)   # Scelta possedute per il prossimo draft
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
    cassa: float = 0.0                           # crediti (LEG090)
    pagata: bool = False                         # stipendi della stagione di tecnico e staff già pagati
    movimenti: list = field(default_factory=list)   # (voce, importo) della cassa nella stagione
    morto: float = 0.0                           # metà degli stipendi dei tagliati nella stagione (LEG089)
    rinnovi: dict = field(default_factory=dict)  # id → True: scadenze che l'utente vuole tenere (LEG084)
    offerte: dict = field(default_factory=dict)  # id → stipendio offerto dall'utente a uno svincolato (LEG088)
    durate: dict = field(default_factory=dict)   # id → stagioni di quell'offerta, scelte dall'utente (DEC41)

    def conta(self, ruolo):
        return sum(1 for g in self.rosa if g.ruolo == ruolo)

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
        """LEG085: monte ingaggi: stipendi della rosa più metà degli stipendi dei tagliati nella stagione."""
        return sum(g.contratto.stipendio for g in self.rosa if g.contratto is not None) + self.morto


def taglia(s, g):
    """LEG089: il giocatore diventa svincolato; metà dello stipendio resta nel monte del club per la stagione. Il
    piano di allenamento si libera."""
    s.rosa.remove(g)
    if g.contratto is not None:
        s.morto += g.contratto.stipendio / 2
    g.squadra, g.contratto, g.ex_squadra = None, None, None
    s.piani.pop(g.id, None)
    return g


def stima_pubblica(g):
    """LEG079: ordine dei candidati: stima pubblica più metà della crescita che manca."""
    return cn.chiave_pubblica(g)


def stima(s, g, rnd):
    """LEG023, LEG079: valore visto dal club (errore di conoscenza e errore di giudizio del direttore) più la
    proiezione sugli anni del suo orizzonte e quello che si aspetta ancora dal potenziale (LEG028)."""
    d = s.direttore
    if d is None:
        return g.valore + s.conoscenza.errore(g, rnd)
    giudizio = d.errore_giudizio(g.id, rnd)
    return g.proiezione(d.orizzonte) + giudizio + s.conoscenza.errore(g, rnd) + potenziale_atteso(s, g)


def potenziale_atteso(s, g):
    """LEG028: quanto il club si aspetta ancora dal potenziale di un giovane: lo scarto atteso dal picco secondo BOOM
    e BUST come li vede, meno lo sviluppo già avvenuto (che è già nel valore)."""
    if not g.potenziale_aperto:
        return 0.0
    boom, bust = s.conoscenza.boom_bust(g)
    return cn.attesa_potenziale(boom, bust, g.larghezza) - g.sviluppo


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


def punteggio(s, g, rnd, copertura):
    """LEG023: stima + peso·(6·mancanza del ruolo + 5·bisogno della posizione), peso = 0,5 + 0,5·competenza/100."""
    peso = s.direttore.peso_bisogni() if s.direttore is not None else 1.0
    return stima(s, g, rnd) + peso * (BONUS_RUOLO * mancanza_ruolo(s, g.ruolo)
                                      + BONUS_POSIZIONE * bisogno_posizione(g, copertura))

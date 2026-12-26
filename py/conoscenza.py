"""Conoscenza dei giocatori (SPECIFICA, sezione 4, «Allenamento, salute e conoscenza»; LEG079-LEG082). Ripreso da
conoscenza.py del calcio: 20 incarichi a stagione, specialità del capo osservatore per area geografica.

Ogni club ha una conoscenza da 0 a 100 di ogni giocatore. La stima del club è il valore reale più un errore personale
e costante nel tempo (il club sbaglia sempre nella stessa direzione su quel giocatore), con ampiezza che cala quando
la conoscenza cresce. I giovani hanno un margine in più: il loro futuro non è mai sicuro.

- LEG079: partenza dalla fascia (le leggende sono note), errore, stima pubblica;
- LEG080: fine stagione: i propri giocatori quasi esatti, chi ha giocato nella lega un poco (secondo l'analista), chi
  non si vede perde conoscenza fino alla partenza;
- LEG081: incarichi del capo osservatore (valutazione attuale, specialità, valutazione dello sviluppo);
- LEG082: cosa vede l'utente;
- LEG028: BOOM e BUST del potenziale dei giovani come li vede il club.

Il modulo non sa niente di club e staff: riceve i valori delle competenze come numeri (stagione.py li legge).

Il club dell'utente ha un seme (DEC32): il suo z su ogni giocatore viene da un generatore fisso per carriera e
giocatore, non dal caso della lega, così guardare una scheda non cambia il resto della carriera.
"""
import functools
import random
from dataclasses import dataclass, field

# LEG079: partenza, errore, stima pubblica
PARTENZA = {"S": 70, "A": 55, "B": 35, "C": 20, "D": 10}
ERRORE_MASSIMO = 5.0           # deviazione standard dell'errore con conoscenza zero
ERRORE_GIOVANI = 0.3           # in più per ogni anno sotto ETA_INCERTA
ETA_INCERTA = 25
PESO_MARGINE = 0.5             # stima pubblica per ordinare i candidati: più metà della crescita che manca
# LEG080: fine stagione
ROSA = 95                      # i propri giocatori salgono almeno qui
PARTITE = 8                    # chi ha giocato nella lega, × resa dell'analista
OBLIO = 10                     # chi non si vede, fino alla partenza
# LEG081: osservatori
INCARICHI = 20                 # a stagione e nel draft iniziale, per club
PUNTI_INCARICO = 30            # × resa della valutazione attuale
SOGLIA_INCARICO = 80           # chi si conosce già almeno così non si osserva
SPECIALITA = 1.3               # nell'area di specialità del capo osservatore
MEDIO = 55                     # competenza dello staff che dà resa 1
PENDENZA = 1.0                 # resa = 1 + (competenza − 55)/100
MINIMO_GIOVANI = 0.2           # l'incertezza in più dei giovani non scende sotto questa quota
CANDIDATI_INIZIALI = 400       # draft iniziale: i club osservano tra i migliori del bacino per stima pubblica
# LEG082: l'utente vede
VEDE_CAPACITA = 60
VEDE_TENDENZE = 40
# LEG028: BOOM e BUST visti dal club
ERRORE_BOOM = 12.0             # deviazione standard dell'errore con conoscenza zero (a 100 nessun errore)
ARROTONDA_BOOM = 5             # l'app li mostra arrotondati a 5
# Aree delle specialità (le stesse di staff.AREE_OSSERVATORI), secondo le nazioni del giocatore
NORD_AMERICA, EUROPA, RESTO = "Nord America", "Europa", "Resto del mondo"
NAZIONI_AREA = {
    NORD_AMERICA: frozenset((
        "Antigua e Barbuda", "Bahamas", "Belize", "Canada", "Costa Rica", "Cuba", "Dominica", "Giamaica", "Haiti",
        "Isole Vergini americane", "Messico", "Nicaragua", "Panama", "Porto Rico", "Repubblica Dominicana",
        "Saint Vincent e Grenadine", "Santa Lucia", "Stati Uniti", "Trinidad e Tobago")),
    EUROPA: frozenset((
        "Albania", "Andorra", "Armenia", "Austria", "Azerbaigian", "Belgio", "Bielorussia", "Bosnia ed Erzegovina",
        "Bulgaria", "Cecoslovacchia", "Cipro", "Croazia", "Danimarca", "Estonia", "Finlandia", "Francia", "Georgia",
        "Germania", "Grecia", "Irlanda", "Islanda", "Israele", "Italia", "Jugoslavia", "Kosovo", "Lettonia",
        "Lituania", "Lussemburgo", "Macedonia del Nord", "Montenegro", "Norvegia", "Paesi Bassi", "Polonia",
        "Portogallo", "Regno Unito", "Repubblica Ceca", "Repubblica Socialista Sovietica Lituana", "Romania",
        "Russia", "Scozia", "Serbia", "Serbia e Montenegro", "Slovacchia", "Slovenia", "Spagna", "Svezia",
        "Svizzera", "Turchia", "Ucraina", "Ungheria", "Unione Sovietica")),
}


def aree(nazioni):
    """Aree geografiche del giocatore: una per ogni sua nazione (chi ha due nazionalità può averne due)."""
    esito = set()
    for n in nazioni:
        esito.add(next((a for a, elenco in NAZIONI_AREA.items() if n in elenco), RESTO))
    return esito or {RESTO}


def partenza(g):
    return PARTENZA.get(g.fascia, PARTENZA["D"])


def deviazione(livello, eta, giovani=1.0):
    """LEG079: 5·(1 − livello/100) + 0,3·max(0; 25 − età)·fattore giovani."""
    return ERRORE_MASSIMO * (1 - livello / 100.0) + giovani * ERRORE_GIOVANI * max(0, ETA_INCERTA - eta)


def errore_boom(livello):
    """LEG028: deviazione dell'errore su BOOM e BUST: 12·(1 − conoscenza/100)."""
    return ERRORE_BOOM * (1 - livello / 100.0)


def attesa_potenziale(boom, bust, larghezza):
    """LEG028: scarto atteso del traguardo dal picco secondo BOOM e BUST: (BOOM − BUST)/3 della larghezza (il terzo
    alto vale +1/3, quello basso −1/3, quello di mezzo 0)."""
    return (boom - bust) / 300.0 * larghezza


def resa(competenza):
    """LEG080-LEG081: resa di un incarico (valutazione attuale) o delle partite (analisi dei dati); 1 con 55."""
    return max(0.1, 1 + PENDENZA * (competenza - MEDIO) / 100.0)


def fattore_giovani(sviluppo):
    """LEG081: quota dell'incertezza in più dei giovani dopo il rapporto del capo osservatore (valutazione dello
    sviluppo)."""
    return max(MINIMO_GIOVANI, 1 - PENDENZA * (sviluppo - MEDIO) / 100.0)


def pubblico(g):
    """LEG079: stima pubblica: valore più l'errore di chi conosce il giocatore solo per la fama."""
    return g.valore + g.z_pubblico * deviazione(partenza(g), g.eta)


def chiave_pubblica(g):
    """LEG079: ordine dei candidati del draft e degli svincolati: stima pubblica più metà della crescita che manca."""
    return pubblico(g) + PESO_MARGINE * g.deficit


@functools.lru_cache(maxsize=20000)
def scarto_fisso(seme, gid):
    """DEC32: sempre lo stesso per una carriera e un giocatore: le pagine lo chiedono per migliaia di giocatori."""
    return random.Random(f"{seme}|{gid}").gauss(0, 1)


@dataclass
class Conoscenza:
    """Conoscenza di un club: livello per giocatore, scarto personale costante e fattore dei giovani."""
    livelli: dict = field(default_factory=dict)    # id → livello, se diverso dalla partenza
    scarti: dict = field(default_factory=dict)     # id → z fisso dell'errore
    giovani: dict = field(default_factory=dict)    # id → fattore giovani dal miglior rapporto ricevuto
    seme: str | None = None                        # solo per l'utente: z fisso da seme e giocatore (DEC32)

    def livello(self, g):
        return self.livelli.get(g.id, partenza(g))

    def deviazione(self, g):
        return deviazione(self.livello(g), g.eta, self.giovani.get(g.id, 1.0))

    def z_fisso(self, g):
        """DEC32: lo z dell'utente, dal seme della carriera e dal giocatore."""
        return scarto_fisso(self.seme, g.id)

    def errore(self, g, rnd):
        z = self.scarti.get(g.id)
        if z is None:
            z = self.scarti[g.id] = self.z_fisso(g) if self.seme is not None else rnd.gauss(0, 1)
        return z * self.deviazione(g)

    def vista(self, g):
        """DEC32: l'errore come lo vede l'app, senza scrivere niente (per un club senza seme e senza z ancora
        estratto, zero)."""
        z = self.scarti.get(g.id)
        if z is None:
            z = self.z_fisso(g) if self.seme is not None else 0.0
        return z * self.deviazione(g)

    def stima(self, g, rnd):
        return g.valore + self.errore(g, rnd)

    def boom_bust(self, g):
        """LEG028: BOOM e BUST come li vede il club, veri più un errore fisso entro 0–100. L'utente ha due scarti dal
        seme della carriera e dal giocatore (DEC32); un club del computer usa lo scarto della sua stima, in più su BOOM
        e in meno su BUST (chi sopravvaluta un giocatore ne sopravvaluta anche il potenziale; zero se non lo ha ancora
        stimato)."""
        e = errore_boom(self.livello(g))
        if self.seme is not None:
            r = random.Random(f"{self.seme}|{g.id}|potenziale")
            z_boom, z_bust = r.gauss(0, 1), r.gauss(0, 1)
        else:
            z_boom = self.scarti.get(g.id, 0.0)
            z_bust = -z_boom
        return max(0.0, min(100.0, g.boom + z_boom * e)), max(0.0, min(100.0, g.bust + z_bust * e))

    def osserva(self, g, punti, minimo=0, sviluppo=None):
        """Più conoscenza (fino a 100), almeno «minimo»; con il rapporto sullo sviluppo, meno incertezza sui giovani."""
        self.livelli[g.id] = min(100.0, max(self.livello(g), minimo) + punti)
        if sviluppo is not None:
            f = fattore_giovani(sviluppo)
            self.giovani[g.id] = min(f, self.giovani.get(g.id, f))

    def dimentica(self, ids):
        """Ritirati: niente più da sapere."""
        for i in ids:
            self.livelli.pop(i, None)
            self.scarti.pop(i, None)
            self.giovani.pop(i, None)


def punti_incarico(attuale, specialita, aree_giocatore):
    """LEG081: conoscenza che dà un incarico: 30 × resa della valutazione attuale, × 1,3 nell'area di specialità."""
    punti = PUNTI_INCARICO * resa(attuale)
    return punti * SPECIALITA if specialita in aree_giocatore else punti


def incarico(con, g, attuale, sviluppo, specialita, aree_giocatore):
    """LEG081: un incarico del capo osservatore su g."""
    con.osserva(g, punti_incarico(attuale, specialita, aree_giocatore), sviluppo=sviluppo)


def fine_stagione(con, propri, hanno_giocato, analisi, per_id):
    """LEG080: oblio per chi non è in rosa (mai sotto la partenza), poi partite e rosa.
    propri: giocatori della rosa; hanno_giocato: giocatori della lega scesi in campo nella stagione; analisi: valore
    dell'analista."""
    ids_propri = {g.id for g in propri}
    for gid in list(con.livelli):
        if gid in ids_propri:
            continue
        g = per_id[gid]
        con.livelli[gid] -= OBLIO
        if con.livelli[gid] <= partenza(g):
            del con.livelli[gid]
            con.giovani.pop(gid, None)
    punti = PARTITE * resa(analisi)
    for g in hanno_giocato:
        if g.id not in ids_propri:
            con.osserva(g, punti)
    for g in propri:
        con.osserva(g, 0, minimo=ROSA)


def da_osservare(con, candidati, interesse, n=INCARICHI):
    """LEG081: i candidati che il club ritiene più interessanti tra quelli che conosce meno di 80."""
    return sorted((g for g in candidati if con.livello(g) < SOGLIA_INCARICO), key=lambda g: (-interesse(g), g.id))[:n]


def vede_capacita(con, g, proprio=False):
    """LEG082: l'utente vede le capacità di un giocatore da 60 di conoscenza; quelle dei suoi sempre."""
    return proprio or con.livello(g) >= VEDE_CAPACITA


def vede_tendenze(con, g, proprio=False):
    """LEG082: l'utente vede le tendenze da 40 di conoscenza; quelle dei suoi sempre."""
    return proprio or con.livello(g) >= VEDE_TENDENZE

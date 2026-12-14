"""Direttori sportivi dei club del computer e giudizio della proprietà (SPECIFICA, sezione 4, «Tecnici, staff,
direttori e proprietà»). Ripreso da direttore.py del calcio.

Tre tratti: competenza (0-100, quanto bene usa ciò che sa: giudizio sui giocatori e sui tecnici, attenzione alle
posizioni scoperte), orizzonte (da 1 a 5 stagioni: il club valuta un giocatore con la media dei valori previsti in
quelle stagioni) e pazienza (stagioni di fila sotto l'obiettivo prima di cambiare tecnico; chi ha pazienza 1 lo
cambia anche a metà stagione se è molto sotto). La proprietà fissa un obiettivo di classifica e aggiorna la
fiducia: a zero il direttore è esonerato e ne arriva uno nuovo.
"""
from dataclasses import dataclass, field

# LEG040: competenza dei direttori per livello di difficoltà
LIVELLI = {"Facile": 35, "Normale": 50, "Difficile": 65, "Esperto": 80}
DISPERSIONE_COMPETENZA = 15
ORIZZONTE = (1, 5)
PAZIENZA = (1, 2, 3)
GIUDIZIO_MASSIMO = 10.0     # errore di giudizio sui giocatori con competenza zero (z fisso per giocatore)
TECNICI_MASSIMO = 8.0       # errore nel valutare i tecnici con competenza zero
BISOGNI_MINIMO = 0.5        # peso dei bonus per ruoli e posizioni scoperti con competenza zero (1 con 100)
# LEG041-LEG042: obiettivo e fiducia della proprietà
OBIETTIVO_AMPIEZZA = 2
FIDUCIA_INIZIALE = 50.0
FIDUCIA_DENTRO = 5.0
FIDUCIA_SOPRA = (10.0, 3.0)   # base + per posizione sopra l'obiettivo
FIDUCIA_SOTTO = (10.0, 5.0)   # base + per posizione sotto
FIDUCIA_MASSIMA_PASSO = 25.0
PREMIO_SERIE = 3.0            # per ogni serie di playoff vinta
PREMIO_TITOLO = 5.0           # in più per il titolo
PREMIO_FINAL_EIGHT = (5.0, 2.0)   # vincitrice e finalista
# LEG033: esonero a metà stagione per chi ha pazienza 1
META_STAGIONE = 3
# LEG040: il direttore dell'utente
ORIZZONTE_UTENTE = 3      # stagioni su cui il motore fa le stime per conto dell'utente (scelte automatiche)


@dataclass
class Direttore:
    competenza: float
    orizzonte: int
    pazienza: int
    fiducia: float = FIDUCIA_INIZIALE
    stagioni_sotto: int = 0
    stagioni: int = 0
    obiettivo: tuple = (1, 99)
    giudizi: dict = field(default_factory=dict)   # id del giocatore → z fisso dell'errore di giudizio

    @property
    def quota(self):
        return self.competenza / 100

    def errore_giudizio(self, id_giocatore, rnd):
        z = self.giudizi.get(id_giocatore)
        if z is None:
            z = self.giudizi[id_giocatore] = rnd.gauss(0, 1)
        return z * GIUDIZIO_MASSIMO * (1 - self.quota)

    def errore_tecnici(self):
        return TECNICI_MASSIMO * (1 - self.quota)

    def peso_bisogni(self):
        return BISOGNI_MINIMO + (1 - BISOGNI_MINIMO) * self.quota


def nuovo(rnd, livello):
    competenza = max(0.0, min(100.0, rnd.gauss(LIVELLI[livello], DISPERSIONE_COMPETENZA)))
    return Direttore(competenza=competenza, orizzonte=rnd.randint(*ORIZZONTE), pazienza=rnd.choice(PAZIENZA))


def utente():
    """LEG040: l'utente ha competenza 100 e nessun errore di giudizio."""
    return Direttore(competenza=100.0, orizzonte=ORIZZONTE_UTENTE, pazienza=PAZIENZA[-1])


def fissa_obiettivi(squadre, forza_prevista):
    """LEG041: a inizio stagione, posizione prevista in regular season ± 2."""
    n = len(squadre)
    for posto, s in enumerate(sorted(squadre, key=lambda s: (-forza_prevista(s), s.numero)), start=1):
        s.direttore.obiettivo = (max(1, posto - OBIETTIVO_AMPIEZZA), min(n, posto + OBIETTIVO_AMPIEZZA))


def distanza(d, posizione):
    """Positiva se sotto l'obiettivo (posizioni in più), negativa se sopra, zero se dentro."""
    alto, basso = d.obiettivo
    return posizione - basso if posizione > basso else posizione - alto if posizione < alto else 0


def premia(d, punti):
    """LEG042: fiducia da Final Eight e playoff."""
    d.fiducia = max(0.0, min(100.0, d.fiducia + punti))


def giudizio_proprieta(d, posizione):
    """LEG042: fine stagione, posizione in regular season; True se il direttore è esonerato."""
    scarto = distanza(d, posizione)
    if scarto == 0:
        passo = FIDUCIA_DENTRO
    elif scarto < 0:
        passo = min(FIDUCIA_MASSIMA_PASSO, FIDUCIA_SOPRA[0] + FIDUCIA_SOPRA[1] * (-scarto))
    else:
        passo = -min(FIDUCIA_MASSIMA_PASSO, FIDUCIA_SOTTO[0] + FIDUCIA_SOTTO[1] * scarto)
    d.fiducia = max(0.0, min(100.0, d.fiducia + passo))
    d.stagioni += 1
    d.stagioni_sotto = d.stagioni_sotto + 1 if scarto > 0 else 0
    return d.fiducia <= 0


def cambia_tecnico_fine(d):
    """LEG033: tante stagioni di fila sotto l'obiettivo quanta è la pazienza."""
    return d.stagioni_sotto >= d.pazienza


def cambia_tecnico_meta(d, posizione):
    """LEG033: a metà stagione solo i direttori con pazienza 1, se almeno 3 posizioni sotto l'obiettivo."""
    return d.pazienza == 1 and distanza(d, posizione) >= META_STAGIONE

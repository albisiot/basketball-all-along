"""Piano per l'avversario e situazioni di gara (SPECIFICA, sezione 5, «Piano per l'avversario e situazioni»; DEC96,
DEC97, LEG223-LEG229).

- Chi marca la stella (LEG223): il più adatto tra i cinque in campo, o chi vuole l'utente quando è in campo.
- Raddoppio (LEG224): mai, normale o spesso. Toglie la palla alla stella e la dà ai compagni: conviene contro chi
  passa male e ha compagni che non tirano, costa contro chi passa bene e ha tiratori intorno.
- Tiro lasciato (LEG225): un avversario libero di tirare da fuori, per aiutare di più sugli altri.
- Chi decide (LEG226): il tecnico, che sbaglia di più se prepara male le partite; l'utente può cambiare il piano contro
  un club, e vale per tutta la stagione.
- Situazioni (LEG227-LEG229): i cinque del finale, il pressing quando si è sotto, la zona a partita in corso.
Il modulo non conosce la lega: riceve formazioni, competenze e numeri; i valori vengono dalle misure sul motore.
"""
from dataclasses import dataclass, replace
from typing import NamedTuple

import costanti as c
import partita as pt

# ---------------------------------------------------------------- quanto vale una scelta, in punti ogni 100 attacchi
RADDOPPIO_VALE = 0.75          # raddoppiare a ogni pallone la stella tipo …
RADDOPPIO_DISTACCO = (9.0, 0.13)   # … in più per ogni punto di valore sopra la media dei compagni, oltre 9
RADDOPPIO_TIRO = (69.0, 0.53)      # … in meno per ogni punto di tiro da tre dei compagni sopra 69
RADDOPPIO_PASSAGGIO = (80.0, 0.135)   # … e per ogni punto di passaggio della stella sopra 80
LASCIATO_VALE = (1.0, 0.02)    # lasciare un tiro: 1, meno 0,02 per ogni punto di pericolo da fuori
MINUTI_LASCIATO = 14.0         # solo a chi gioca almeno tanto
MARCA_MINUTI = 10.0            # chi si può proporre per marcare la stella

# ---------------------------------------------------------------- il giudizio del tecnico (LEG226)
ERRORE_PIANO = 4.0             # punti di errore: × (1,3 − piano partita/100), verso l'alto o il basso
SOGLIA_PIANO = 0.3             # guadagno che serve per lasciare il piano normale

# ---------------------------------------------------------------- situazioni (LEG227-LEG229)
SI, NO, TECNICO = "si", "no", pt.DECIDE_LUI
PRESSING_SCELTE = (NO, TECNICO, SI)
NESSUNO = ""                   # l'utente non vuole lasciare il tiro a nessuno

# quanto uno è adatto a marcare la stella rispetto al migliore della squadra
TESTI_MARCA = ((-2.0, "il più adatto"), (-6.0, "adatto"), (-12.0, "così così"), (-20.0, "poco adatto"))
INADATTO = "inadatto"


@dataclass(frozen=True)
class Piano:
    """LEG226: quello che l'utente ha deciso contro un club; None = decide il tecnico."""
    marcatore: str | None = None
    raddoppio: str | None = None
    lasciato: str | None = None       # NESSUNO = a nessuno

    def vuoto(self):
        return self.marcatore is None and self.raddoppio is None and self.lasciato is None


@dataclass(frozen=True)
class Situazioni:
    """LEG227-LEG229: le indicazioni dell'utente per ogni gara."""
    finale: tuple = ()                # fino a cinque giocatori
    pressing: str = TECNICO
    zona: str = TECNICO

    def vuote(self):
        return self == Situazioni()


# ---------------------------------------------------------------- l'avversario

def rotazione(f):
    return [g for g in f.giocatori if g.minuti > 0] or list(f.giocatori)


def stella(f):
    """Il più forte tra chi gioca: è lui che si raddoppia, come nel motore."""
    return max(rotazione(f), key=lambda g: g.valore)


def pericolo(g):
    """Quanto un giocatore è pericoloso da fuori: quanto tira bene da tre e quanto spesso."""
    return g.capacita["CAP001"] * (g.tendenze["TND001"] + 5.0) / 55.0


def _media(giocatori, voce):
    minuti = sum(g.minuti for g in giocatori)
    return sum(g.minuti * voce(g) for g in giocatori) / minuti if minuti else 0.0


def valore_raddoppio(f):
    """LEG224: punti guadagnati ogni 100 attacchi raddoppiando sempre la stella di questa squadra."""
    s = stella(f)
    altri = [g for g in rotazione(f) if g is not s]
    if not altri:
        return 0.0
    return (RADDOPPIO_VALE + RADDOPPIO_DISTACCO[1] * (s.valore - _media(altri, lambda g: g.valore) - RADDOPPIO_DISTACCO[0])
            - RADDOPPIO_TIRO[1] * (_media(altri, lambda g: g.capacita["CAP001"]) - RADDOPPIO_TIRO[0])
            - RADDOPPIO_PASSAGGIO[1] * (s.capacita["CAP017"] - RADDOPPIO_PASSAGGIO[0]))


def quota_normale(f):
    """Quanto spesso si raddoppia la stella con il piano normale, con i titolari in campo."""
    s, (pendenza, massimo) = stella(f), pt.RADDOPPIO
    altri = [g.valore for g in rotazione(f) if g is not s]
    return max(0.0, min(massimo, pendenza * (s.valore - max(altri)))) if altri else 0.0


def valori_raddoppio(f):
    """Punti a partita di ogni scelta sul raddoppio rispetto al piano normale."""
    v = valore_raddoppio(f) * min(1.0, stella(f).minuti / c.MINUTI_PARTITA)
    return {pt.MAI: -quota_normale(f) * v, pt.NORMALE: 0.0, pt.SPESSO: pt.RADDOPPIO_SPESSO * v}


def valore_lasciato(g):
    """LEG225: punti a partita guadagnati lasciandogli il tiro."""
    base, pendenza = LASCIATO_VALE
    return (base - pendenza * pericolo(g)) * min(1.0, g.minuti / c.MINUTI_PARTITA)


def candidati_lasciati(f):
    """Gli avversari a cui si può lasciare il tiro, dal meno pericoloso; mai la stella."""
    s = stella(f)
    return sorted((g for g in rotazione(f) if g is not s and g.minuti >= MINUTI_LASCIATO), key=lambda g: (pericolo(g), g.id))


# ---------------------------------------------------------------- il piano del tecnico

def del_tecnico(competenze, avversaria, caso):
    """LEG226: il piano che il tecnico prepara contro questa formazione. caso(voce) → un numero da 0 a 1, sempre lo
    stesso per la stessa voce: è il suo errore di giudizio."""
    errore = ERRORE_PIANO * (1.3 - competenze.get("piano_partita", 50.0) / 100.0)

    def giudizio(vero, voce, peso):
        return vero + errore * peso * (2.0 * caso(voce) - 1.0)
    attesi = {n: giudizio(v, n, 0.0 if n == pt.NORMALE else 0.5 if n == pt.MAI else 1.0)
              for n, v in valori_raddoppio(avversaria).items()}
    raddoppio = max(attesi, key=lambda n: attesi[n])
    if attesi[raddoppio] < SOGLIA_PIANO:
        raddoppio = pt.NORMALE
    lasciabili = {g.id: giudizio(valore_lasciato(g), g.id, 0.5) for g in candidati_lasciati(avversaria)}
    lasciato = max(lasciabili, key=lambda i: (lasciabili[i], i)) if lasciabili else None
    return Piano(raddoppio=raddoppio, lasciato=lasciato if lasciato and lasciabili[lasciato] >= SOGLIA_PIANO else NESSUNO)


def completo(piano, tecnico):
    """Il piano della gara: quello dell'utente, e dove non ha deciso quello del tecnico."""
    if piano is None:
        return tecnico
    return Piano(piano.marcatore, piano.raddoppio or tecnico.raddoppio,
                 tecnico.lasciato if piano.lasciato is None else piano.lasciato)


def senza(piano, miei, loro):
    """Il piano senza chi non è più nelle due rose; None se non resta niente."""
    if piano is None:
        return None
    x = replace(piano, marcatore=piano.marcatore if piano.marcatore in miei else None,
                lasciato=piano.lasciato if piano.lasciato == NESSUNO or piano.lasciato in loro else None)
    return None if x.vuoto() else x


def problema_piano(piano, miei, loro):
    """LEG226: perché il piano non sta in piedi con queste due rose (id), o None."""
    if piano.marcatore is not None and piano.marcatore not in miei:
        return "Chi marca la stella deve essere nella tua rosa"
    if piano.raddoppio is not None and piano.raddoppio not in pt.RADDOPPI:
        return f"Raddoppio sconosciuto: {piano.raddoppio}"
    if piano.lasciato not in (None, NESSUNO) and piano.lasciato not in loro:
        return "Chi lasci tirare deve essere nella rosa dell'avversario"
    return None


def in_campo(piano, f):
    """Scrive il piano nella formazione della gara."""
    f.marcatore, f.raddoppio, f.lasciato = piano.marcatore, piano.raddoppio or pt.NORMALE, piano.lasciato or None


# ---------------------------------------------------------------- chi marca la stella

class Taglia(NamedTuple):
    """Quello che serve alle regole del motore sulle marcature fuori dal campo."""
    scala: int


def attitudine(g, s):
    """LEG223: quanto un giocatore è adatto a marcare questa stella (come nel motore, senza ruolo e stanchezza)."""
    lui, chi = Taglia(c.SCALA[s.posizione] - 1), Taglia(c.SCALA[g.posizione] - 1)
    return sum(p * v for p, v in zip(pt.pesi_marca(lui), pt.difesa_persona(g.capacita))) - pt.fuori_misura(chi, lui)


def marcatori(f, s):
    """[(giocatore, attitudine)] di chi può marcare la stella, dal più adatto; prima chi gioca davvero."""
    scelti = [(g, attitudine(g, s)) for g in f.giocatori if g.minuti >= MARCA_MINUTI] or [
        (g, attitudine(g, s)) for g in f.giocatori]
    return sorted(scelti, key=lambda x: (-x[1], x[0].id))


# ---------------------------------------------------------------- situazioni

def problema_situazioni(x, rosa):
    """LEG227-LEG229: perché le indicazioni non stanno in piedi con questa rosa (id), o None."""
    if len(x.finale) > c.IN_CAMPO:
        return f"Nel finale giocano al massimo {c.IN_CAMPO} giocatori"
    if len(set(x.finale)) < len(x.finale):
        return "Lo stesso giocatore non può essere due volte nel quintetto del finale"
    if any(i not in rosa for i in x.finale):
        return "C'è un giocatore che non è nella tua rosa"
    if x.pressing not in PRESSING_SCELTE:
        return f"Scelta sconosciuta per il pressing: {x.pressing}"
    if x.zona not in pt.ZONE:
        return f"Scelta sconosciuta per la zona: {x.zona}"
    return None


def situazioni_in_campo(x, f, conosciute, costi):
    """LEG227-LEG229: scrive le situazioni nella formazione. conosciute: le difese che il tecnico conosce; costi: nome →
    punti di zona e pressing quando il tecnico non li conosce."""
    x = x or Situazioni()
    f.ultimi = tuple(g.id for g in f.giocatori if g.id in x.finale and not g.escluso)
    f.pressing = x.pressing == SI or x.pressing == TECNICO and pt.PRESSING in conosciute
    f.zona = x.zona
    f.punti_situazioni = costi

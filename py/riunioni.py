"""Dopo la fase 13: le riunioni di lega (DEC93; LEG214-LEG216). Ogni estate i club votano 2 o 3 proposte per cambiare le
regole della carriera: lotteria, incontri, playoff, tetto ingaggi, squadre nuove.

- Proposte (LEG214): i temi si estraggono, quelli votati da poco più di rado; ognuna sposta una regola di un passo.
- Voti (LEG215): un voto a club, servono i due terzi. Ogni club del computer guarda il suo interesse (classifica, monte,
  cassa, età, panchina), più quello che si dice della proposta nella lega e un po' di testa sua.
- Quando valgono (LEG216): dalla stagione che sta per cominciare; il tetto dall'estate dopo, quando si ricalcola; le
  squadre nuove entrano l'estate dopo, con il draft di espansione (espansione.py).

Il modulo lavora su numeri: i dati dei club li raccoglie stagione.py, che applica anche quello che è stato approvato."""
import math
from dataclasses import dataclass, field
from typing import NamedTuple

import calendario as cal
import contratti as ct
import costanti as c
import draft

LOTTERIA, INCONTRI, PLAYOFF, TETTO, ESPANSIONE = "lotteria", "incontri", "playoff", "tetto", "espansione"
NOMI = {LOTTERIA: "Lotteria del draft", INCONTRI: "Numero di partite", PLAYOFF: "Playoff", TETTO: "Tetto ingaggi",
        ESPANSIONE: "Espansione"}
TEMI = tuple(NOMI)
# LEG214: quante proposte, e quanto spesso torna un tema
QUANTE = (2, 3)
PESO = {ESPANSIONE: 2.0}               # gli altri 1
PESO_VOTATO = 0.25                     # un tema votato l'estate prima
PESO_APPROVATO = 0.1                   # un tema approvato nelle ultime 3 estati
ESTATI_APPROVATO = 3
OGNI_ESPANSIONE = 5                    # tra due voti sulle squadre nuove passano almeno 5 stagioni
PARTITE_MASSIME = 90                   # non si propone di superarle in regular season
QUOTA_PLAYOFF = (1 / 6, 2 / 3)         # ai playoff, tra un sesto e due terzi della lega
PASSO_TETTO = 0.05
MARGINI = (0.90, 1.10)                 # quanto le riunioni possono spostare il tetto, in tutto
P_DUE = 0.7                            # con un numero pari di squadre: quante volte se ne propongono due
# LEG215
MAGGIORANZA = (2, 3)
AIUTO = {draft.NESSUNA: 1.0, draft.NOVANTAQUATTRO: 0.7, draft.MODERNA: 0.4, draft.TRE_DUE_UNO: 0.15,
         draft.OTTANTACINQUE: 0.0}     # quanto ogni lotteria aiuta le ultime
PESO_LOTTERIA = {"ultime": 1.5, "centro": -0.75, "prime": -0.45}
PESO_INCONTRI = (1.2, 0.15)            # chi è forte vuole più partite; chi ha una rosa vecchia meno, per anno
PESO_PLAYOFF, COSTO_PLAYOFF = 2.0, 0.5   # posti in più: chi ci guadagna poco preferisce lasciare com'è
SIGMA_POSTO = 0.2                      # quanto può cambiare la classifica da un anno all'altro, in quota della lega
PESO_TETTO, TETTO_MASSIMO = 2.5, 0.8
PESO_ESPANSIONE = (1.0, 0.12, 0.3)     # cassa vuota, panchina lunga (per giocatore), posto in classifica
VENTO = {ESPANSIONE: 0.3}              # che aria tira, in media (gli altri −0,3: di solito le regole restano)
VENTO_BASE, VENTO_DEVIAZIONE = -0.3, 0.45
TESTA_SUA = 0.45                       # deviazione del giudizio di ogni club
# come si annuncia il voto prima di votare: voti in più o in meno di quelli che servono
VERSO_SI, VERSO_NO = 2, -4


@dataclass
class Proposta:
    """prima e dopo: la regola di oggi e quella proposta (lotteria: il formato; incontri: 2, 3 o 4; playoff: (squadre,
    play-in); tetto: il margine; espansione: 0 e quante squadre nuove). voti: numero del club → vero o falso."""
    tema: str
    prima: object
    dopo: object
    vento: float = 0.0
    voti: dict = field(default_factory=dict)
    approvata: bool | None = None

    @property
    def favorevoli(self):
        return sum(self.voti.values())


@dataclass
class Riunione:
    """La riunione dell'estate che chiude la stagione."""
    stagione: int
    squadre: int                           # club che votano
    proposte: list = field(default_factory=list)

    @property
    def votata(self):
        return all(p.approvata is not None for p in self.proposte)


class Votante(NamedTuple):
    """Quello che un club guarda per votare (LEG215)."""
    numero: int
    posto: float          # nell'ultima classifica, da 0 (primo) a 1 (ultimo)
    monte: float          # monte ingaggi sopra (o sotto) la media della lega, in quota: 0,1 = 10% sopra
    cassa: float          # cassa sopra (o sotto) la media della lega, in quota del massimo
    eta: float            # anni della rosa in più della media della lega
    panchina: float       # giocatori oltre gli 8 che potrebbe proteggere, in più della media della lega


def servono(squadre):
    """LEG215: i voti favorevoli che servono: due terzi dei club, per eccesso."""
    return math.ceil(squadre * MAGGIORANZA[0] / MAGGIORANZA[1] - 1e-9)


# ---------------------------------------------------------------- proposte (LEG214)

def possibili(regole, squadre, stagione, riunioni):
    """Tema → i valori che oggi si possono proporre (senza quelli che non ne hanno)."""
    esito = {LOTTERIA: [k for k in draft.NOMI_LOTTERIE if k != regole.lotteria]}
    esito[INCONTRI] = [n for n in cal.GIRONI if abs(n - regole.gironi) == 1
                       and (n < regole.gironi or n * (squadre - 1) <= PARTITE_MASSIME)]
    f = cal.formato(squadre, regole.playoff, regole.play_in)
    scala = cal.SQUADRE_PLAYOFF
    i = scala.index(f.squadre_playoff)
    vicini = [(n, f.con_play_in) for n in scala[max(0, i - 1):i + 2] if n != f.squadre_playoff
              and QUOTA_PLAYOFF[0] * squadre <= n <= QUOTA_PLAYOFF[1] * squadre]
    vicini.append((f.squadre_playoff, not f.con_play_in))
    esito[PLAYOFF] = [(n, p) for n, p in vicini if n in cal.playoff_possibili(squadre, p)]
    if regole.tetto != ct.NESSUNO:
        esito[TETTO] = [x for x in (round(regole.margine + d, 2) for d in (PASSO_TETTO, -PASSO_TETTO))
                        if MARGINI[0] <= x <= MARGINI[1]]
    ultimo = max((r.stagione for r in riunioni for p in r.proposte if p.tema == ESPANSIONE), default=None)
    posti = c.SQUADRE_MASSIME - squadre
    if posti > 0 and (ultimo is None or stagione - ultimo >= OGNI_ESPANSIONE):
        esito[ESPANSIONE] = [1] if posti == 1 or squadre % 2 else [1, 2]   # con i dispari una sola: nessuno riposa più
    return {k: v for k, v in esito.items() if v}


def peso(tema, stagione, riunioni):
    """LEG214: quanto è probabile che il tema torni in discussione."""
    esito = PESO.get(tema, 1.0)
    for r in riunioni:
        for p in r.proposte:
            if p.tema != tema or tema == ESPANSIONE:   # per l'espansione vale già l'attesa di 5 stagioni
                continue
            if p.approvata and stagione - r.stagione <= ESTATI_APPROVATO:
                return PESO_APPROVATO
            if stagione - r.stagione == 1:
                esito = PESO_VOTATO
    return esito


def proposte(regole, squadre, stagione, riunioni, rnd):
    """LEG214: le proposte di quest'estate, senza i voti."""
    valori = possibili(regole, squadre, stagione, riunioni)
    prima = {LOTTERIA: regole.lotteria, INCONTRI: regole.gironi, TETTO: regole.margine, ESPANSIONE: 0}
    f = cal.formato(squadre, regole.playoff, regole.play_in)
    prima[PLAYOFF] = (f.squadre_playoff, f.con_play_in)
    esito = []
    for _ in range(min(rnd.choice(QUANTE), len(valori))):
        temi = list(valori)
        tema = rnd.choices(temi, weights=[peso(t, stagione, riunioni) for t in temi])[0]
        scelte = valori.pop(tema)
        if tema == ESPANSIONE and len(scelte) > 1:
            dopo = 2 if rnd.random() < P_DUE else 1
        else:
            dopo = rnd.choice(scelte)
        esito.append(Proposta(tema=tema, prima=prima[tema], dopo=dopo,
                              vento=rnd.gauss(VENTO.get(tema, VENTO_BASE), VENTO_DEVIAZIONE)))
    return sorted(esito, key=lambda p: TEMI.index(p.tema))


# ---------------------------------------------------------------- voti (LEG215)

def probabilita_playoff(posto, squadre, f):
    """Quanto è probabile per il club al «posto» (da 0 a 1) andare ai playoff l'anno dopo con il formato f: il posto
    può cambiare (deviazione 0,2 della lega); chi fa il play-in vale metà."""
    centro, sigma = 1 + posto * (squadre - 1), SIGMA_POSTO * squadre
    pesi = [math.exp(-0.5 * ((k - centro) / sigma) ** 2) for k in range(1, squadre + 1)]
    dentro = sum(w * (1.0 if k <= f.dirette else 0.5 if k <= f.play_in else 0.0)
                 for k, w in enumerate(pesi, start=1))
    return dentro / sum(pesi)


def interesse(p, v, squadre):
    """LEG215: quanto conviene la proposta al club v, più o meno da −1 a 1."""
    if p.tema == LOTTERIA:
        chi = "ultime" if v.posto > 2 / 3 else "centro" if v.posto > 1 / 3 else "prime"
        return (AIUTO[p.dopo] - AIUTO[p.prima]) * PESO_LOTTERIA[chi]
    if p.tema == INCONTRI:
        return (p.dopo - p.prima) * (PESO_INCONTRI[0] * (0.5 - v.posto) - PESO_INCONTRI[1] * v.eta)
    if p.tema == PLAYOFF:
        prima, dopo = (probabilita_playoff(v.posto, squadre, cal.formato(squadre, *x)) for x in (p.prima, p.dopo))
        verso = (p.dopo[0] > p.prima[0]) - (p.dopo[0] < p.prima[0])
        return PESO_PLAYOFF * (dopo - prima) - COSTO_PLAYOFF * verso
    if p.tema == TETTO:
        verso = 1 if p.dopo > p.prima else -1
        return verso * max(-TETTO_MASSIMO, min(TETTO_MASSIMO, PESO_TETTO * v.monte))
    cassa, panchina, posto = PESO_ESPANSIONE
    return -cassa * v.cassa - panchina * v.panchina + posto * (2 * v.posto - 1)


def vota(proposte, votanti, squadre, rnd, utente=None):
    """LEG215: i voti dei club del computer; quello dell'utente resta da dare."""
    for p in proposte:
        for v in votanti:
            giudizio = interesse(p, v, squadre) + p.vento + rnd.gauss(0, TESTA_SUA)
            if v.numero != utente:
                p.voti[v.numero] = giudizio > 0


def conta(p, squadre):
    """LEG215: chiude il voto: approvata con i due terzi dei club."""
    p.approvata = p.favorevoli >= servono(squadre)
    return p.approvata


def orientamento(p, squadre):
    """Quello che si dice prima del voto dell'utente: «si», «no» o «bilico»."""
    margine = p.favorevoli - servono(squadre)
    return "si" if margine >= VERSO_SI else "no" if margine <= VERSO_NO else "bilico"


def riforma(p):
    """LEG216: i campi di lega.Regole che la proposta cambia (l'espansione nessuno: la fa espansione.py)."""
    if p.tema == PLAYOFF:
        return {"playoff": p.dopo[0], "play_in": p.dopo[1]}
    campo = {LOTTERIA: "lotteria", INCONTRI: "gironi", TETTO: "margine"}.get(p.tema)
    return {campo: p.dopo} if campo else {}


# ---------------------------------------------------------------- a parole

def testo_valore(tema, x, squadre):
    """La regola a parole."""
    if tema == LOTTERIA:
        return draft.NOMI_LOTTERIE[x]
    if tema == INCONTRI:
        return f"{x} volte contro ogni squadra ({x * (squadre - 1)} partite)"
    if tema == PLAYOFF:
        return f"{x[0]} squadre, {'con' if x[1] else 'senza'} play-in"
    if tema == TETTO:
        punti = round(100 * (x - 1))
        if not punti:
            return "quello di base"
        return f"{abs(punti)}% {'in più' if punti > 0 else 'in meno'} di quello di base"
    return f"{squadre + x} squadre"


def titolo(p):
    if p.tema == LOTTERIA:
        return "Cambiare la lotteria del draft"
    if p.tema == INCONTRI:
        return f"{'Più' if p.dopo > p.prima else 'Meno'} partite di regular season"
    if p.tema == PLAYOFF:
        if p.dopo[0] == p.prima[0]:
            return "Introdurre il play-in" if p.dopo[1] else "Togliere il play-in"
        return f"{'Più' if p.dopo[0] > p.prima[0] else 'Meno'} squadre ai playoff"
    if p.tema == TETTO:
        return f"{'Alzare' if p.dopo > p.prima else 'Abbassare'} il tetto ingaggi"
    return "Far entrare una squadra nuova" if p.dopo == 1 else f"Far entrare {p.dopo} squadre nuove"


def ragioni(p):
    """LEG215: a chi conviene e a chi no."""
    if p.tema == LOTTERIA:
        aiuta = AIUTO[p.dopo] > AIUTO[p.prima]
        ultime, altre = "le ultime in classifica, che avrebbero scelte migliori", "chi sta a metà classifica o in alto"
        if aiuta:
            return ultime, altre
        return "chi sta a metà classifica o in alto", "le ultime in classifica, che perderebbero scelte migliori"
    if p.tema == INCONTRI:
        deboli = "le più deboli e chi ha una rosa anziana"
        if p.dopo > p.prima:
            return "le squadre più forti: con più partite conta meno il caso", deboli
        return deboli, "le squadre più forti: con meno partite conta di più il caso"
    if p.tema == PLAYOFF:
        if p.dopo[0] > p.prima[0]:
            return "chi resta fuori di poco", "le prime, che ci vanno comunque"
        if p.dopo[0] < p.prima[0]:
            return "le prime, che avrebbero meno rivali", "chi entra per poco"
        sotto, sopra = "chi arriva subito sotto i playoff", "chi si qualifica per ultimo"
        return (sotto, sopra) if p.dopo[1] else (sopra, sotto)
    if p.tema == TETTO:
        sopra, sotto = "chi ha già un monte ingaggi alto", "chi spende poco"
        return (sopra, sotto) if p.dopo > p.prima else (sotto, sopra)
    return ("chi ha poco in cassa: ogni club riceve crediti",
            "chi ha una panchina lunga e rischia di perdere un giocatore")


def quando(p):
    """LEG216: da quando vale, a parole."""
    if p.tema == ESPANSIONE:
        return "Entrano l'estate prossima, con un draft di espansione." if p.dopo > 1 else \
            "Entra l'estate prossima, con un draft di espansione."
    if p.tema == TETTO:
        return "Vale dall'estate prossima, quando il tetto si ricalcola."
    return "Vale dalla stagione che sta per cominciare."

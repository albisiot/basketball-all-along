"""Dopo la fase 13: le riunioni di lega (DEC93, DEC98; LEG214-LEG216, LEG230, LEG231). Ogni estate i club votano 2 o 3
proposte per cambiare le regole della carriera: lotteria, incontri, playoff, un aumento in più del tetto, squadre nuove e
le regole di regolamento.py (DEC111).

- Proposte (LEG214): i temi si estraggono, quelli votati da poco più di rado; ognuna sposta una regola di un passo.
- Voti (LEG215): un voto a club, servono i due terzi. Ogni club del computer guarda il suo interesse (classifica, monte,
  cassa, età, panchina), più quello che si dice della proposta nella lega e un po' di testa sua.
- Quando valgono (LEG216): dalla stagione che sta per cominciare; quelle su soldi e rose già da quest'estate (LEG246);
  l'aumento del tetto l'estate dopo, una volta sola; le squadre nuove entrano l'estate dopo, con il draft di espansione
  (espansione.py).
- L'utente (DEC98) può presentare una proposta sua (LEG230) e parlare con qualche club per fargli cambiare voto, anche
  promettendo il suo su un'altra proposta (LEG231).
- Con «Decido io» (DEC105, LEG237) l'utente passa sopra al voto: ogni proposta è approvata o respinta come dice lui, e può
  aggiungerne quante ne vuole, con ogni valore possibile.

Il modulo lavora su numeri: i dati dei club li raccoglie stagione.py, che applica anche quello che è stato approvato."""
import math
from dataclasses import dataclass, field
from typing import NamedTuple

import bilancio as bl
import calendario as cal
import contratti as ct
import costanti as c
import draft
import regolamento as rg

LOTTERIA, INCONTRI, PLAYOFF, AUMENTO, ESPANSIONE = "lotteria", "incontri", "playoff", "aumento", "espansione"
CONTI = "conti"                        # DEC108: le penalità per chi chiude in rosso
TETTO = "tetto"                        # fino a DEC102 si votava il margine del tetto: resta nelle riunioni già fatte
NOMI = {LOTTERIA: "Lotteria del draft", INCONTRI: "Numero di partite", PLAYOFF: "Playoff", TETTO: "Tetto ingaggi",
        AUMENTO: "Tetto ingaggi", CONTI: "Conti in rosso", ESPANSIONE: "Espansione",
        **{k: x.nome for k, x in rg.REGOLE.items()}}
TEMI = tuple(NOMI)
GRUPPO = {LOTTERIA: rg.ROSE, INCONTRI: rg.STAGIONE, PLAYOFF: rg.STAGIONE, TETTO: rg.SOLDI, AUMENTO: rg.SOLDI,
          CONTI: rg.SOLDI, ESPANSIONE: rg.STAGIONE, **{k: x.gruppo for k, x in rg.REGOLE.items()}}
# LEG214: quante proposte, e quanto spesso torna un tema
QUANTE = (2, 3)
PESO = {ESPANSIONE: 6.0, LOTTERIA: 2.0, INCONTRI: 2.0, PLAYOFF: 2.0, AUMENTO: 2.0, CONTI: 2.0}   # gli altri 1
PESO_VOTATO = 0.25                     # un tema votato l'estate prima
PESO_APPROVATO = 0.1                   # un tema approvato nelle ultime 3 estati
ESTATI_APPROVATO = 3
OGNI_ESPANSIONE = 5                    # tra due voti sulle squadre nuove passano almeno 5 stagioni
PARTITE_MASSIME = 90                   # non si propone di superarle in regular season
QUOTA_PLAYOFF = (1 / 6, 2 / 3)         # ai playoff, tra un sesto e due terzi della lega
AUMENTI = (0.03, 0.05)                 # quanto il tetto può salire in più: in tutto al massimo 10%, come nella NBA
P_DUE = 0.7                            # con un numero pari di squadre: quante volte se ne propongono due
UNA_OGNI = 3                           # LEG310: l'utente può proporre fino a una squadra nuova ogni 3 che ci sono
# LEG215
MAGGIORANZA = (2, 3)
AIUTO = {draft.NESSUNA: 1.0, draft.NOVANTAQUATTRO: 0.7, draft.MODERNA: 0.4, draft.TORNEO: 0.25, draft.TRE_DUE_UNO: 0.15,
         draft.OTTANTACINQUE: 0.0}     # quanto ogni lotteria aiuta le ultime
PESO_LOTTERIA = {"ultime": 1.5, "centro": -0.75, "prime": -0.45}
PESO_INCONTRI = (1.2, 0.15)            # chi è forte vuole più partite; chi ha una rosa vecchia meno, per anno
PESO_PLAYOFF, COSTO_PLAYOFF = 2.0, 0.5   # posti in più: chi ci guadagna poco preferisce lasciare com'è
SIGMA_POSTO = 0.2                      # quanto può cambiare la classifica da un anno all'altro, in quota della lega
PESO_TETTO, TETTO_MASSIMO = 2.5, 0.8
PESO_CONTI, CONTI_MASSIMO = 2.5, 0.8   # LEG244: chi ha poco in cassa vuole regole leggere, chi ne ha tanta severe
PESO_ESPANSIONE = (1.0, 0.12, 0.3)     # cassa vuota, panchina lunga (per giocatore), posto in classifica
COSTO_ESPANSIONE = 0.15                # LEG310: ogni squadra nuova oltre la seconda piace un po' meno a tutti
VENTO = {ESPANSIONE: 0.3, AUMENTO: -0.1}   # che aria tira, in media (gli altri −0,3: di solito le regole restano)
VENTO_BASE, VENTO_DEVIAZIONE = -0.3, 0.45
TESTA_SUA = 0.45                       # deviazione del giudizio di ogni club
# come si annuncia il voto prima di votare: voti in più o in meno di quelli che servono
VERSO_SI, VERSO_NO = 2, -4
# LEG231: convincere un club
CLUB_A_COLLOQUIO = 6                   # un colloquio ogni 6 club, per eccesso
INCERTO = 0.25                         # un giudizio più vicino a zero: il club si dice incerto
P_COLLOQUIO = (0.60, 0.60)             # probabilità: di partenza, e meno per ogni punto di giudizio contrario
P_SCAMBIO, P_VOTO = 0.15, 0.25         # in più: uno scambio di giocatori in stagione, il voto promesso
P_LIMITI = (0.05, 0.90)
A_CUORE = 0.25                         # il giudizio da cui un tema gli sta a cuore, e vale un voto in cambio
POSSIBILITA = ((0.60, "buone possibilità"), (0.35, "può darsi"), (0.0, "difficile"))
GIA_CON_TE, CONVINTO, FERMO = "già con te", "convinto", "fermo"


@dataclass
class Proposta:
    """prima e dopo: la regola di oggi e quella proposta (lotteria: il formato; incontri: 2, 3 o 4; playoff: (squadre,
    play-in); aumento: 0 e di quanto sale in più; conti: leggere, normali o severe; espansione: 0 e quante squadre nuove). voti: numero del club → vero o
    falso; giudizi: quanto ne è convinto (sopra zero sì), finché non si vota. utente: l'ha presentata lui (LEG230);
    forzata: ha deciso lui, senza contare i voti (LEG237); superata: il tema della proposta con cui non sta insieme, se
    è caduta per quella (LEG271)."""
    tema: str
    prima: object
    dopo: object
    vento: float = 0.0
    voti: dict = field(default_factory=dict)
    approvata: bool | None = None
    giudizi: dict = field(default_factory=dict)
    utente: bool = False
    forzata: bool = False
    superata: str = ""

    @property
    def favorevoli(self):
        return sum(self.voti.values())


@dataclass
class Riunione:
    """La riunione dell'estate che chiude la stagione. colloqui: club → Colloquio dell'utente; impegni: tema → il voto
    che l'utente deve dare, perché l'ha promesso o perché la proposta è sua (LEG230, LEG231)."""
    stagione: int
    squadre: int                           # club che votano
    proposte: list = field(default_factory=list)
    colloqui: dict = field(default_factory=dict)
    impegni: dict = field(default_factory=dict)

    @property
    def votata(self):
        return all(p.approvata is not None for p in self.proposte)

    @property
    def spesi(self):
        """LEG231: i colloqui che contano: con chi era già d'accordo non se ne consuma uno."""
        return sum(k.esito != GIA_CON_TE for k in self.colloqui.values())

    def su(self, tema):
        """La proposta di quest'estate su quel tema, o None."""
        return next((p for p in self.proposte if p.tema == tema), None)


class Colloquio(NamedTuple):
    """LEG231: con chi l'utente ha parlato, di che cosa e com'è andata."""
    tema: str
    verso: bool           # il voto che gli ha chiesto
    esito: str            # già con te, convinto o fermo
    in_cambio: str | None = None   # il tema su cui l'utente ha promesso il suo voto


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

def espansioni(squadre):
    """LEG310: quante squadre nuove può proporre l'utente: da una a un terzo di quelle che ci sono, mai oltre 40 in
    tutto (DEC101)."""
    return list(range(1, min(squadre // UNA_OGNI, c.SQUADRE_ESPANSIONE - squadre) + 1))


def possibili(regole, squadre, stagione, riunioni, libero=False):
    """Tema → i valori che oggi si possono proporre (senza quelli che non ne hanno). libero (LEG237): anche più passi in
    una volta."""
    esito = {LOTTERIA: [k for k in draft.NOMI_LOTTERIE if k != regole.lotteria]}
    esito[INCONTRI] = [n for n in cal.GIRONI if n != regole.gironi and (libero or abs(n - regole.gironi) == 1)
                       and (n < regole.gironi or n * (squadre - 1) <= PARTITE_MASSIME)]
    f = cal.formato(squadre, regole.playoff, regole.play_in)
    scala, oggi = cal.SQUADRE_PLAYOFF, (f.squadre_playoff, f.con_play_in)
    if libero:
        vicini = [(n, p) for n in scala for p in (True, False) if (n, p) != oggi]
    else:
        i = scala.index(f.squadre_playoff)
        vicini = [(n, f.con_play_in) for n in scala[max(0, i - 1):i + 2] if n != f.squadre_playoff
                  and QUOTA_PLAYOFF[0] * squadre <= n <= QUOTA_PLAYOFF[1] * squadre]
        vicini.append((f.squadre_playoff, not f.con_play_in))
    esito[PLAYOFF] = [(n, p) for n, p in vicini if n in cal.playoff_possibili(squadre, p)
                      and (not regole.conference or cal.conference_possibili(squadre, n, p))]   # LEG259
    if regole.tetto != ct.NESSUNO:
        esito[AUMENTO] = list(AUMENTI)
    quanto = bl.REGOLE.index(regole.conti)
    esito[CONTI] = [x for i, x in enumerate(bl.REGOLE) if i != quanto and (libero or abs(i - quanto) == 1)]
    ultimo = max((r.stagione for r in riunioni for p in r.proposte if p.tema == ESPANSIONE), default=None)
    if libero:
        esito[ESPANSIONE] = espansioni(squadre)
    elif ultimo is None or stagione - ultimo >= OGNI_ESPANSIONE:
        esito[ESPANSIONE] = espansioni(squadre)[:1 if squadre % 2 else 2]   # con i dispari una sola: nessuno riposa più
    esito.update({k: valori_regola(k, regole, squadre, libero) for k in rg.REGOLE})
    return {k: v for k, v in esito.items() if v}


def ha_senso(tema, regole, squadre):
    """LEG246: falso per una regola che oggi non cambierebbe niente: quelle che con questo tetto non esistono (LEG262), i
    crediti di una tassa che non c'è, il premio di una coppa che non c'è, i protetti quando la lega non può più crescere,
    le conference con poche squadre."""
    if regole.tetto not in rg.REGOLE[tema].tetti:
        return False
    if tema == "tassa_divisa":
        return regole.tetto == ct.NBA or regole.tassa_rigida != rg.ASSENTE
    if tema == "protetti":
        return squadre < c.SQUADRE_ESPANSIONE
    if tema == "premio_coppa":
        return regole.coppa
    if tema == "conference" and not regole.conference:
        return squadre >= rg.SQUADRE_CONFERENCE and cal.conference_possibili(squadre, regole.playoff, regole.play_in)
    return True


def valori_regola(tema, regole, squadre, libero=False):
    """LEG246: i valori di una regola che oggi si possono proporre: quelli vicini a quello di oggi, o tutti gli altri se la
    regola non è una scala o se decide l'utente. Nessuno se quella regola adesso non avrebbe senso."""
    x = rg.REGOLE[tema]
    if not ha_senso(tema, regole, squadre):
        return []
    i = x.valori.index(getattr(regole, x.campo))
    return [v for j, v in enumerate(x.valori) if j != i and (libero or not x.scala or abs(i - j) == 1)]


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
    prima = di_oggi(regole, squadre)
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


def piu_severe(p):
    """LEG244: vero se la proposta rende più dure le penalità sui conti."""
    return bl.REGOLE.index(p.dopo) > bl.REGOLE.index(p.prima)


def avanti(p):
    """LEG246: 1 se la proposta va avanti nella scala della regola, -1 se torna indietro."""
    valori = rg.REGOLE[p.tema].valori
    return 1 if valori.index(p.dopo) > valori.index(p.prima) else -1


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
    if p.tema in (AUMENTO, TETTO):
        verso = 1 if p.dopo > p.prima else -1
        return verso * max(-TETTO_MASSIMO, min(TETTO_MASSIMO, PESO_TETTO * v.monte))
    if p.tema == CONTI:
        return (1 if piu_severe(p) else -1) * max(-CONTI_MASSIMO, min(CONTI_MASSIMO, PESO_CONTI * v.cassa))
    if p.tema in rg.REGOLE:
        return avanti(p) * rg.REGOLE[p.tema].interesse(v)
    cassa, panchina, posto = PESO_ESPANSIONE
    return (-cassa * v.cassa - panchina * v.panchina + posto * (2 * v.posto - 1)
            - COSTO_ESPANSIONE * max(0, p.dopo - 2))


def vota(proposte, votanti, squadre, rnd, utente=None):
    """LEG215: i voti dei club del computer; quello dell'utente resta da dare."""
    for p in proposte:
        for v in votanti:
            giudizio = interesse(p, v, squadre) + p.vento + rnd.gauss(0, TESTA_SUA)
            if v.numero != utente:
                p.voti[v.numero], p.giudizi[v.numero] = giudizio > 0, giudizio


def conta(p, squadre):
    """LEG215: chiude il voto: approvata con i due terzi dei club."""
    p.approvata = p.favorevoli >= servono(squadre)
    p.giudizi = {}
    return p.approvata


def decidi(p, approvata):
    """LEG237: l'utente decide da solo: i voti restano scritti ma non contano."""
    p.approvata, p.forzata = approvata, True
    p.giudizi = {}
    return approvata


def in_contrasto(approvate, squadre):
    """LEG271: le due proposte che passerebbero insieme ma non si possono applicare insieme, o None: due conference e dei
    playoff che non si dividono in due (LEG259). Le altre stanno tutte insieme."""
    p = {x.tema: x for x in approvate}
    if PLAYOFF in p and "conference" in p and p["conference"].dopo and not cal.conference_possibili(squadre, *p[PLAYOFF].dopo):
        return p["conference"], p[PLAYOFF]
    return None


def supera(coppia):
    """LEG271: tra due proposte in contrasto vale quella con più sì (a parità quella sui playoff); l'altra cade."""
    cade, resta = sorted(coppia, key=lambda p: (p.favorevoli, p.tema == PLAYOFF))
    cade.approvata, cade.superata = False, resta.tema


def orientamento(p, squadre):
    """Quello che si dice prima del voto dell'utente: «si», «no» o «bilico»."""
    margine = p.favorevoli - servono(squadre)
    return "si" if margine >= VERSO_SI else "no" if margine <= VERSO_NO else "bilico"


# ---------------------------------------------------------------- l'utente propone e convince (DEC98)

def presentabili(regole, squadre, stagione, riunioni, oggi, libero=False):
    """LEG230: tema → i valori che l'utente può proporre, con i limiti di LEG214: niente su cui la lega vota già, che ha
    cambiato l'estate prima o che lui ha già proposto l'estate prima. L'espansione invece ogni estate, con quante squadre
    vuole (LEG310). libero (LEG237): ogni tema non ancora sul tavolo, e dell'espansione sul tavolo gli altri numeri."""
    sul_tavolo = {p.tema: p.dopo for p in oggi.proposte}
    if libero:
        esito = {k: v for k, v in possibili(regole, squadre, stagione, riunioni, True).items() if k not in sul_tavolo}
        altre = [n for n in espansioni(squadre) if n != sul_tavolo.get(ESPANSIONE)]
    else:
        scorse = [p for r in riunioni if r.stagione == stagione - 1 for p in r.proposte]
        fermi = {*sul_tavolo, *(p.tema for p in scorse if p.approvata or p.utente)}
        esito = {k: v for k, v in possibili(regole, squadre, stagione, riunioni).items() if k not in fermi}
        altre = [] if ESPANSIONE in sul_tavolo else espansioni(squadre)
    if altre:
        esito[ESPANSIONE] = altre
    return esito


def di_oggi(regole, squadre):
    """Tema → la regola di oggi, come «prima» di una proposta."""
    f = cal.formato(squadre, regole.playoff, regole.play_in)
    return {LOTTERIA: regole.lotteria, INCONTRI: regole.gironi, PLAYOFF: (f.squadre_playoff, f.con_play_in),
            AUMENTO: 0.0, CONTI: regole.conti, ESPANSIONE: 0,
            **{k: getattr(regole, x.campo) for k, x in rg.REGOLE.items()}}


def presenta(r, tema, prima, dopo, votanti, rnd, utente):
    """LEG230: la proposta dell'utente, una a estate; gli altri decidono subito, come per le altre (LEG215), e il suo
    voto è sì. Prende il posto di quella che c'era sullo stesso tema (LEG310: un altro numero di squadre nuove)."""
    r.proposte = [p for p in r.proposte if p.tema != tema]
    p = Proposta(tema=tema, prima=prima, dopo=dopo, vento=rnd.gauss(VENTO.get(tema, VENTO_BASE), VENTO_DEVIAZIONE),
                 utente=True)
    vota([p], votanti, r.squadre, rnd, utente)
    r.proposte.append(p)
    r.impegni[tema] = True
    return p


def colloqui_massimi(squadre):
    """LEG231: con quanti club l'utente può parlare in un'estate, senza contare chi era già d'accordo."""
    return math.ceil(squadre / CLUB_A_COLLOQUIO)


def posizione(r, p, club):
    """LEG231: quello che un club dice prima del voto: «si», «no» o «incerto». Chi ha parlato con l'utente di questa
    proposta è sicuro."""
    k = r.colloqui.get(club)
    if abs(p.giudizi[club]) < INCERTO and not (k is not None and k.tema == p.tema):
        return "incerto"
    return "si" if p.voti[club] else "no"


def in_cambio(r, p, club):
    """LEG231: la proposta su cui il club vorrebbe il voto dell'utente: quella che gli sta più a cuore tra le altre su cui
    l'utente non si è già impegnato. None se non ce n'è."""
    altre = [x for x in r.proposte if x is not p and x.tema not in r.impegni and abs(x.giudizi[club]) >= A_CUORE]
    return max(altre, key=lambda x: abs(x.giudizi[club]), default=None)


def probabilita(p, club, amico=False, voto=False):
    """LEG231: quanto è probabile che un club contrario cambi idea: meno se è lontano, di più se quest'anno ha fatto uno
    scambio con l'utente e se in cambio ha il suo voto."""
    base, distanza = P_COLLOQUIO
    esito = base - distanza * abs(p.giudizi[club]) + P_SCAMBIO * amico + P_VOTO * voto
    return max(P_LIMITI[0], min(P_LIMITI[1], esito))


def possibilita(x):
    """La probabilità a parole."""
    return next(nome for soglia, nome in POSSIBILITA if x >= soglia)


def convinci(r, p, club, verso, rnd, amico=False, voto=False):
    """LEG231: l'utente parla con un club della proposta p e gli chiede di votare «verso»; con voto promette il suo su
    un'altra (in_cambio), e la promessa vale solo se il club cambia idea."""
    if r.spesi >= colloqui_massimi(r.squadre):
        raise ValueError("Non c'è più tempo per altri colloqui")
    if club in r.colloqui:
        raise ValueError("Con questo club hai già parlato")
    if posizione(r, p, club) == ("si" if verso else "no"):
        raise ValueError("Questo club è già d'accordo con te")
    if r.impegni.get(p.tema, verso) is not verso:
        raise ValueError(f"Su questa proposta voti {'sì' if r.impegni[p.tema] else 'no'}: non puoi chiedere il contrario")
    altra = in_cambio(r, p, club) if voto else None
    if voto and altra is None:
        raise ValueError("Non c'è un voto che gli interessi in cambio")
    riuscito = rnd.random() < probabilita(p, club, amico, voto)
    if p.voti[club] is verso:
        esito, altra = GIA_CON_TE, None
    elif riuscito:
        esito, p.voti[club] = CONVINTO, verso
        if altra is not None:
            r.impegni[altra.tema] = altra.voti[club]
    else:
        esito, altra = FERMO, None
    r.colloqui[club] = Colloquio(p.tema, verso, esito, altra.tema if altra is not None else None)
    return r.colloqui[club]


def riforma(p):
    """LEG216: i campi di lega.Regole che la proposta cambia (espansione e aumento del tetto nessuno: valgono una volta)."""
    if p.tema == PLAYOFF:
        return {"playoff": p.dopo[0], "play_in": p.dopo[1]}
    campo = {LOTTERIA: "lotteria", INCONTRI: "gironi", CONTI: "conti",
             **{k: x.campo for k, x in rg.REGOLE.items()}}.get(p.tema)
    return {campo: p.dopo} if campo else {}


def subito(p):
    """LEG246: vero se la regola vale già da quest'estate; le altre dalla stagione che sta per cominciare. I giri del
    draft cambiano subito perché cambiano le scelte che i club hanno da scambiare."""
    return p.tema in rg.REGOLE and rg.REGOLE[p.tema].quando != rg.PROSSIMA


def aumento(p):
    """LEG216: quanto il tetto sale in più l'estate dopo. Un voto di prima di DEC102 spostava il tetto del 5%: vale come
    un aumento, o come un'estate in cui il tetto resta quasi fermo."""
    if p.tema == AUMENTO:
        return p.dopo
    return max(-ct.LIMITI_AUMENTO[0], round(p.dopo / p.prima - 1, 4)) if p.tema == TETTO else 0.0


# ---------------------------------------------------------------- a parole

PENALITA = {bl.LEGGERE: "penalità leggere: interessi e fiducia in calo",
            bl.NORMALI: "penalità normali: anche il mercato bloccato",
            bl.SEVERE: "penalità severe: anche la prima scelta in fondo al giro"}   # LEG242

def testo_valore(tema, x, squadre):
    """La regola a parole."""
    if tema in rg.REGOLE:
        return rg.REGOLE[tema].testo(x)
    if tema == LOTTERIA:
        return draft.NOMI_LOTTERIE[x]
    if tema == INCONTRI:
        return f"{x} volte contro ogni squadra ({x * (squadre - 1)} partite)"
    if tema == PLAYOFF:
        return f"{x[0]} squadre, {'con' if x[1] else 'senza'} play-in"
    if tema == AUMENTO:
        if x:
            return f"circa {ct.AUMENTO + x:.0%} l'estate prossima, poi di nuovo {ct.AUMENTO:.0%}"
        return f"circa {ct.AUMENTO:.0%} ogni estate"
    if tema == CONTI:
        return PENALITA[x]
    if tema == TETTO:
        punti = round(100 * (x - 1))
        if not punti:
            return "quello di base"
        return f"{abs(punti)}% {'in più' if punti > 0 else 'in meno'} di quello di base"
    return f"{squadre + x} squadre"


def titolo(p):
    if p.tema in rg.REGOLE:
        return rg.REGOLE[p.tema].titolo(p.dopo)
    if p.tema == LOTTERIA:
        return "Cambiare la lotteria del draft"
    if p.tema == INCONTRI:
        return f"{'Più' if p.dopo > p.prima else 'Meno'} partite di regular season"
    if p.tema == PLAYOFF:
        if p.dopo[0] == p.prima[0]:
            return "Introdurre il play-in" if p.dopo[1] else "Togliere il play-in"
        return f"{'Più' if p.dopo[0] > p.prima[0] else 'Meno'} squadre ai playoff"
    if p.tema == AUMENTO:
        return f"Alzare il tetto ingaggi del {p.dopo:.0%} in più"
    if p.tema == TETTO:
        return f"{'Alzare' if p.dopo > p.prima else 'Abbassare'} il tetto ingaggi"
    if p.tema == CONTI:
        return f"Penalità più {'dure' if piu_severe(p) else 'leggere'} per chi è in rosso"
    return "Far entrare una squadra nuova" if p.dopo == 1 else f"Far entrare {p.dopo} squadre nuove"


def ragioni(p):
    """LEG215: a chi conviene e a chi no."""
    if p.tema in rg.REGOLE:
        x = rg.REGOLE[p.tema]
        if avanti(p) > 0:
            return x.piu, x.meno
        return x.meno.partition(":")[0], x.piu.partition(":")[0]     # il perché dopo i due punti vale solo in avanti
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
    if p.tema == AUMENTO:
        return ("chi ha già un monte ingaggi alto: i suoi contratti peseranno di meno",
                "chi spende poco: sul mercato i giocatori chiederanno di più")
    if p.tema == TETTO:
        sopra, sotto = "chi ha già un monte ingaggi alto", "chi spende poco"
        return (sopra, sotto) if p.dopo > p.prima else (sotto, sopra)
    if p.tema == CONTI:
        ricchi, poveri = "chi ha la cassa piena", "chi ha poco in cassa o è già in rosso"
        return (ricchi, poveri) if piu_severe(p) else (poveri, ricchi)
    # uno per squadra nuova tra i non protetti, che di solito sono 7: con tante squadre nuove finiscono quasi tutti
    quanti = "perdere un giocatore" if p.dopo == 1 else f"perdere fino a {p.dopo} giocatori" if p.dopo <= 5 else "perderla quasi tutta"
    return "chi ha poco in cassa: ogni club riceve crediti", f"chi ha una panchina lunga e rischia di {quanti}"


def quando(p):
    """LEG216: da quando vale, a parole."""
    if p.tema in rg.REGOLE:
        return rg.QUANDO[rg.REGOLE[p.tema].quando]
    if p.tema == ESPANSIONE:
        return f"Entra{'no' if p.dopo > 1 else ''} l'estate prossima, con un draft di espansione."
    if p.tema == AUMENTO:
        return "Vale una volta sola, l'estate prossima: poi il tetto torna a salire come sempre."
    if p.tema == TETTO:
        return "Vale dall'estate prossima, quando il tetto si ricalcola."
    return "Vale dalla stagione che sta per cominciare."

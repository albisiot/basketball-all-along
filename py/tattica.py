"""Tattica (SPECIFICA, sezione 5, «Tattica, morale e intesa»; LEG067-LEG074): adesione al tecnico, mandato, piano
partita, morale, discorsi alla squadra e priorità della partita. Ripreso da tattica.py e dal mandato del motore del
calcio; cambiano i tre approcci (rallentare, normale, accelerare), il morale sulla vittoria contro l'attesa e la
priorità «riposo».

- Adesione (LEG067): punti persi giocando lontano dalle tendenze che il tecnico chiede nel posto e nel compito, fino a
  −4; la riducono insegnamento tattico, comunicazione e flessibilità del tecnico e la familiarità (intesa.py).
- Mandato (LEG068): fino a tre richieste al tecnico (quintetto tipo, una dimensione con il suo verso, più minuti ai
  giovani); il tecnico accetta secondo la flessibilità e ogni richiesta lontana dalla sua idea costa a tutti un po'
  di adesione (dissonanza). Il mandato del computer (LEG069) lo sceglie stagione.py, che sa valutare la formazione.
- Piano partita (LEG070): il tecnico stima la differenza di forza e sceglie se rallentare, giocare normale o
  accelerare; la scelta giusta vale un piccolo bonus, centrato sulla quota media di scelte giuste.
- Morale (LEG072): da 20 a 90, riparte da 60 a ogni stagione; dopo ogni gara +8·(vittoria − probabilità attesa),
  poi torna verso 60 del 10%; in campo da −0,4 a +0,3 punti.
- Discorsi (LEG073): uno per girone e uno prima dei playoff, tre toni.
- Importanza della partita (DEC74, LEG172, LEG173): quattro livelli, da «poco importante» a «decisiva». Più conta la
  partita, più corta è la rotazione e più minuti hanno i migliori (USO, letto da formazione.py).
- Priorità (LEG074): massima (come una partita decisiva, nessuno riposa), normale (decide il tecnico secondo
  l'importanza), riposo (come una partita poco importante: stanno fuori le stelle stanche).
- Rotazione dell'utente (DEC75, LEG174, LEG175): quanti uomini, chi parte, chi entra, chi resta fuori e per quanti
  minuti; il tecnico completa quello che l'utente non decide (formazione.secondo_indicazioni).
Il motore partita non importa questo modulo: riceve i bonus, il ritmo e la priorità già calcolati.
"""
import statistics
from dataclasses import dataclass, field, replace

import costanti as c

# ---------------------------------------------------------------- adesione (LEG067)
RICHIESTA_DIMENSIONE = 0.6     # richiesta senza compito: media della posizione + 0,6·(dimensione − 50)
CENTRO_ADESIONE = 13.0         # distanza media dalle richieste che non costa niente (da tarare)
PENDENZA_ADESIONE = 0.25       # punti per punto di distanza oltre il centro
ADESIONE_LIMITI = (-4.0, 0.5)

# ---------------------------------------------------------------- mandato (LEG068-LEG069)
TOLLERANZA = (25.0, 0.6)       # flessibilità sotto la quale non cambia nulla; punti di tolleranza per punto sopra
DISTANZA_QUINTETTO = (15.0, 30.0)   # altro quintetto tipo: stessi lunghi, numero di lunghi diverso
PASSO_DIMENSIONE = 20.0        # punti di una richiesta di dimensione; accettata in parte da metà in su
GIOVANI_ACCETTA = 45.0         # preferenza per i giovani + 0,5·(flessibilità − 50) che serve per accettare
ETA_GIOVANI = 22
BONUS_GIOVANI = 6.0            # punti di vantaggio nella scelta della rotazione e nei minuti
DISSONANZA = 0.15              # punti persi da tutti per 20 punti di distanza, con comunicazione 50
SOGLIA_MANDATO = (0.1, 0.8)    # guadagno previsto per chiedere: 0,1 + 0,8·(1 − competenza/100)
ORIZZONTE_GIOVANI = 4          # stagioni di orizzonte del direttore per chiedere più minuti ai giovani

# ---------------------------------------------------------------- piano partita (LEG070)
RALLENTARE, NORMALE, ACCELERARE = "rallentare", "normale", "accelerare"
APPROCCI = (RALLENTARE, NORMALE, ACCELERARE)
SOGLIA_APPROCCIO = 3.0         # punti di forza di differenza oltre i quali conviene cambiare ritmo
ERRORE_STIMA = 2.0             # deviazione dell'errore: × (1,3 − analisi/100)
RITMO_APPROCCIO = {RALLENTARE: 1.12, NORMALE: 1.0, ACCELERARE: 0.9}   # moltiplica la durata dei possessi
GUADAGNO_PIANO = 0.5           # punti tra scelta giusta e sbagliata, con analisi e piano partita 70
P_GIUSTO = 0.89                # quota media di scelte giuste nelle carriere (misurata, 0,894): il bonus è centrato qui

# ---------------------------------------------------------------- morale (LEG072)
MORALE_INIZIO = 60.0
MORALE_LIMITI = (20.0, 90.0)
MORALE_PASSO = 8.0             # per (vittoria − probabilità attesa)
MORALE_RITORNO = 0.10          # quota della distanza da 60 recuperata ogni settimana
MORALE_EFFETTO = (-0.4, 0.3)   # punti con il morale al minimo e al massimo

# ---------------------------------------------------------------- discorsi (LEG073)
INCORAGGIA, PRETENDI, TOGLI_PRESSIONE = "incoraggia", "pretendi", "togli_pressione"
TONI = (INCORAGGIA, PRETENDI, TOGLI_PRESSIONE)
NOMI_TONI = {INCORAGGIA: "Incoraggia", PRETENDI: "Pretendi di più", TOGLI_PRESSIONE: "Togli pressione"}
ANDATA, RITORNO, PRIMA_DEI_PLAYOFF = 0, 1, 2   # i tre momenti dei discorsi
CASO_DISCORSO = 3.0
VOLATA = 8                     # ultime giornate in cui togliere pressione aiuta chi è vicino al limite dell'obiettivo
ATTESA_DISCORSO = 3            # nelle prime giornate del girone il computer non parla
ULTIME_DEL_GIRONE = 2

# ---------------------------------------------------------------- importanza della partita (DEC74, LEG172, LEG173)
POCO, IMPORTANTE, DECISIVA = "poco", "importante", "decisiva"
IMPORTANZE = (POCO, NORMALE, IMPORTANTE, DECISIVA)
NOMI_IMPORTANZA = {POCO: "Poco importante", NORMALE: "Normale", IMPORTANTE: "Importante", DECISIVA: "Decisiva"}
BILICO = (0.065, 1.0)          # decisiva: nell'ultimo 6,5% delle gare del club (3 su 46, 1 su 18), a non più di 1
                               #  partita da un taglio
CORSA = (0.175, 2.0)           # importante: nell'ultimo 17,5% (8 su 46, 3 su 18), a non più di 2 partite da un taglio
SCONTRO = (0.5, 2, 2.0)        # importante: da metà stagione, a non più di 2 posti dall'avversario ed entrambi a non
                               #  più di 2 partite da un taglio
VERTICE = (0.25, 3)            # importante: da un quarto della stagione, tutti e due tra i primi 3
AVVERSARIO_DEBOLE = 5.0        # poco importante: almeno tanti punti di forza (campo compreso) sopra l'avversario


@dataclass(frozen=True)
class Uso:
    """LEG173: come il tecnico usa la rosa secondo l'importanza della partita."""
    rotazione: int      # uomini in più o in meno della sua rotazione di sempre (sempre tra 8 e 11)
    peso: float         # quanto contano i punti di valore nei minuti: exp(peso·(valore − media della rotazione))
    massimo: int        # minuti previsti al massimo per un giocatore
    cambio: float       # quota della soglia per lasciare il quintetto tipo; sotto 1 serve anche una rotazione più forte
    giovani: float      # quota del vantaggio dei giovani del mandato (LEG068)


USO = {POCO: Uso(1, 0.02, 34, 1.0, 1.0), NORMALE: Uso(0, 0.04, 36, 1.0, 1.0),
       IMPORTANTE: Uso(-1, 0.05, 38, 0.5, 0.5), DECISIVA: Uso(-2, 0.06, 42, 0.0, 0.0)}

# ---------------------------------------------------------------- priorità (LEG074)
MASSIMA, RIPOSO = "massima", "riposo"
PRIORITA = (MASSIMA, NORMALE, RIPOSO)
STANCO = 75.0                  # con priorità normale riposa chi ha meno di questa condizione
STELLE = 3                     # con priorità riposo: i migliori della rosa per valore …
STELLA_STANCA = (95.0, 97.0, 32)   # … sotto questa condizione (la seconda dai 32 anni)
RIPOSI_MASSIMI = 2
MINIMO_DISPONIBILI = 9         # nessuno riposa se così restano meno giocatori
SCONTRO_DIRETTO = (2, 2)       # massima: avversario a non più di 2 posti, entrambi a non più di 2 da un taglio
DIFFERENZA_RIPOSO = 3.0        # riposo contro chi ha almeno tanti punti di forza in meno (come il piano partita)


# ---------------------------------------------------------------- adesione

def richieste(posizione, compito, dimensioni, regole, compiti, medie):
    """LEG067: tendenze che il tecnico chiede a un giocatore ({TNDnnn: valore}): il centro dell'intervallo del
    compito, se il compito ne ha uno per quella dimensione, altrimenti la media della posizione spostata secondo la
    dimensione. regole: lega.Dati.dimensioni; compiti: lega.Dati.compiti; medie: posizione → {TND: media}."""
    intervalli = compiti.get(compito, {}).get("intervalli", {}) if compito else {}
    esito = {}
    for d, valore in dimensioni.items():
        tnd = regole[d]["tendenza"]
        if d in intervalli:
            a, b = intervalli[d]
            esito[tnd] = (a + b) / 2.0
        else:
            esito[tnd] = medie[posizione][tnd] + RICHIESTA_DIMENSIONE * (valore - 50.0)
    return esito


def distanza(tendenze, richieste_):
    return statistics.fmean(abs(tendenze[t] - r) for t, r in richieste_.items())


def adesione(tendenze, richieste_, competenze, riduzione=1.0, dissonanza=0.0):
    """LEG067: punti di adesione (da −4 a +0,5, meno la dissonanza del mandato). riduzione: quota della penalità di
    stile che resta con la familiarità (intesa.riduzione_stile)."""
    scala = 1.3 - 0.6 * statistics.fmean((competenze.get("insegnamento_tattico", 50.0),
                                          competenze.get("comunicazione", 50.0),
                                          competenze.get("flessibilita", 50.0))) / 100.0
    stile = -PENDENZA_ADESIONE * (distanza(tendenze, richieste_) - CENTRO_ADESIONE) * scala
    if stile < 0:
        stile *= riduzione
    basso, alto = ADESIONE_LIMITI
    return max(basso, min(alto, stile)) - dissonanza


# ---------------------------------------------------------------- rotazione dell'utente (DEC75, LEG174)
PARTE, ENTRA, FUORI = "titolare", "panchina", "fuori"
RUOLI_ROTAZIONE = (PARTE, ENTRA, FUORI)
TUTTE, IMPORTANTI = "tutte", "importanti"     # la rotazione di sempre e la seconda, per le gare importanti e decisive
ROTAZIONI = (TUTTE, IMPORTANTI)
UOMINI_UTENTE = (min(c.MINUTI_ROTAZIONE_UTENTE), max(c.MINUTI_ROTAZIONE_UTENTE))
MINUTI_UTENTE = (4, c.MINUTI_PARTITA)         # minuti che si possono fissare a un giocatore; meno di 4 = fuori
MINUTI_LIBERI = 42                            # quanti ne può avere al massimo chi resta al tecnico, per il controllo


@dataclass(frozen=True)
class Indicazioni:
    """LEG174: quello che l'utente ha deciso della rotazione; il resto lo decide il tecnico."""
    uomini: int | None = None                       # quanti giocano; None = decide il tecnico
    ruoli: dict = field(default_factory=dict)       # id → titolare, panchina o fuori
    minuti: dict = field(default_factory=dict)      # id → minuti fissati

    def decisi(self):
        """Gli id di chi l'utente vuole in campo: titolari, dalla panchina o con i minuti fissati."""
        return {i for i, r in self.ruoli.items() if r != FUORI} | set(self.minuti)

    def vuote(self):
        return self.uomini is None and not self.ruoli and not self.minuti


def rotazione_scelta(rotazioni, importanza):
    """LEG174: le indicazioni che valgono in una gara di questa importanza: la seconda rotazione, se c'è, nelle gare
    importanti e decisive, altrimenti quella di sempre. None se decide tutto il tecnico."""
    ind = rotazioni.get(TUTTE)
    if importanza in (IMPORTANTE, DECISIVA):
        ind = rotazioni.get(IMPORTANTI, ind)
    return None if ind is None or ind.vuote() else ind


def _quanti(n, uno, tanti):
    return f"{n} {uno if n == 1 else tanti}"


def problema_indicazioni(ind, rosa):
    """LEG174: perché le indicazioni non stanno in piedi con questa rosa (id dei giocatori), in una frase per
    l'utente; None se vanno bene."""
    n, ruoli, minuti = ind.uomini, ind.ruoli, ind.minuti
    if n is not None and not UOMINI_UTENTE[0] <= n <= UOMINI_UTENTE[1]:
        return f"Gli uomini in rotazione vanno da {UOMINI_UTENTE[0]} a {UOMINI_UTENTE[1]}"
    if any(i not in rosa for i in (*ruoli, *minuti)):
        return "C'è un giocatore che non è nella tua rosa"
    if any(r not in RUOLI_ROTAZIONE for r in ruoli.values()):
        return "Ruolo in rotazione sconosciuto"
    da, a = MINUTI_UTENTE
    if any(not da <= m <= a for m in minuti.values()):
        return f"I minuti di un giocatore vanno da {da} a {a}: per non farlo giocare mettilo fuori"
    if any(ruoli.get(i) == FUORI for i in minuti):
        return "Chi resta fuori non può avere minuti"
    titolari = sum(r == PARTE for r in ruoli.values())
    panchina = sum(r == ENTRA for r in ruoli.values())
    fuori = sum(r == FUORI for r in ruoli.values())
    if titolari > c.IN_CAMPO:
        return f"I titolari sono {c.IN_CAMPO}: ne hai scelti {titolari}"
    if len(rosa) - fuori - panchina < c.IN_CAMPO:
        return "Restano meno di 5 giocatori che possono partire titolari"
    decisi, massimo = ind.decisi(), n or UOMINI_UTENTE[1]
    if len(rosa) - fuori < (n or UOMINI_UTENTE[0]):
        return f"Restano solo {len(rosa) - fuori} giocatori per la rotazione: ne servono {n or UOMINI_UTENTE[0]}"
    if len(decisi) > massimo:
        return f"Hai messo in rotazione {len(decisi)} giocatori, ma gli uomini sono {massimo}"
    if panchina > massimo - c.IN_CAMPO:
        return f"Con {massimo} uomini dalla panchina ne entrano al massimo {massimo - c.IN_CAMPO}"
    resto = c.MINUTI_SQUADRA - sum(minuti.values())
    if resto < 0:
        return (f"I minuti fissati sono {c.MINUTI_SQUADRA - resto}: una squadra ne ha {c.MINUTI_SQUADRA}, "
                f"togline {-resto}")
    # quanti giocano almeno, senza contare chi ha i minuti fissati: con chi entra ci sono sempre cinque titolari
    servono = (n if n is not None else max(len(decisi), panchina + c.IN_CAMPO)) - len(minuti)
    if n is None and not servono and resto and len(minuti) < massimo:
        servono = 1
    if resto < da * servono:
        return (f"{'Resta' if resto == 1 else 'Restano'} {_quanti(resto, 'minuto', 'minuti')} per "
                f"{_quanti(servono, 'uomo', 'uomini')}: ne servono almeno {da * servono}")
    liberi = min(massimo, len(rosa) - fuori) - len(minuti)   # quanti altri possono giocare
    if resto > MINUTI_LIBERI * liberi:
        if not liberi:
            return f"I minuti devono fare {c.MINUTI_SQUADRA}: ne {'manca' if resto == 1 else 'mancano'} {resto}"
        return (f"Restano {resto} minuti per {_quanti(liberi, 'uomo', 'uomini')}: sono troppi, dai più minuti o "
                "usa più uomini")
    return None


# ---------------------------------------------------------------- mandato

@dataclass
class Mandato:
    """Fino a tre richieste, una per tipo. dimensione: (DIMnn, +1 per di più, −1 per di meno)."""
    quintetto: str | None = None
    dimensione: tuple | None = None
    giovani: bool = False

    def richieste(self):
        return [k for k in ("quintetto", "dimensione", "giovani") if getattr(self, k)]


@dataclass
class InCampo:
    """Il tecnico com'è in campo dopo il mandato."""
    tecnico: object               # copia del tecnici.Tecnico con quintetto tipo e dimensioni del mandato
    esito: dict                   # richiesta → quota accettata, da 0 a 1
    dissonanza: float = 0.0       # punti di adesione persi da tutti
    giovani: float = 0.0          # punti di vantaggio dei giovani nella rotazione


def tolleranza(tecnico):
    zero, pendenza = TOLLERANZA
    return max(0.0, pendenza * (tecnico.competenze.get("flessibilita", 50.0) - zero))


def lunghi(quintetto):
    posti = c.QUINTETTI_TIPO.get(quintetto)
    return None if posti is None else sum(1 for p in posti if p in c.LUNGHI)


def applica_mandato(tecnico, mandato, ascolto=0.0):
    """LEG068: il tecnico in campo dopo il mandato. Ordine: quintetto, dimensione, giovani; quintetto e dimensione
    consumano la stessa tolleranza. ascolto: punti di tolleranza in più o in meno per il rapporto con l'utente
    (LEG196); nei club del computer è 0."""
    if mandato is None or not mandato.richieste():
        return InCampo(tecnico=tecnico, esito={})
    comp = tecnico.competenze
    resto, lontananza, esito = max(0.0, tolleranza(tecnico) + ascolto), 0.0, {}
    quintetto, dimensioni, giovani = tecnico.quintetto, dict(tecnico.dimensioni), 0.0
    if mandato.quintetto:
        if mandato.quintetto == tecnico.quintetto:
            esito["quintetto"] = 1.0
        else:
            stessi = lunghi(mandato.quintetto) is not None and lunghi(mandato.quintetto) == lunghi(tecnico.quintetto)
            d = DISTANZA_QUINTETTO[0 if stessi else 1]
            esito["quintetto"] = float(d <= resto)
            if d <= resto:
                quintetto, resto, lontananza = mandato.quintetto, resto - d, lontananza + d
    if mandato.dimensione:
        dim, verso = mandato.dimensione
        passo = min(PASSO_DIMENSIONE, resto)
        if passo >= PASSO_DIMENSIONE / 2:
            dimensioni[dim] = max(0, min(100, round(dimensioni[dim] + verso * passo)))
            resto, lontananza = resto - passo, lontananza + passo
            esito["dimensione"] = passo / PASSO_DIMENSIONE
        else:
            esito["dimensione"] = 0.0
    if mandato.giovani:
        accetta = tecnico.giovani + 0.5 * (comp.get("flessibilita", 50.0) - 50.0) + ascolto >= GIOVANI_ACCETTA
        esito["giovani"] = float(accetta)
        if accetta:
            giovani = BONUS_GIOVANI
            lontananza += max(0.0, 50.0 - tecnico.giovani) / 2.0
    dissonanza = DISSONANZA * lontananza / 20.0 * (1.3 - 0.6 * comp.get("comunicazione", 50.0) / 100.0)
    return InCampo(tecnico=replace(tecnico, quintetto=quintetto, dimensioni=dimensioni), esito=esito,
                   dissonanza=dissonanza, giovani=giovani)


def soglia_mandato(competenza):
    """LEG069: guadagno previsto che serve al direttore del computer per chiedere quintetto o dimensione."""
    base, margine = SOGLIA_MANDATO
    return base + margine * (1.0 - competenza / 100.0)


# ---------------------------------------------------------------- piano partita

def classe(diff):
    """Approccio giusto per una differenza di forza (positiva: la propria squadra è più forte)."""
    if diff <= -SOGLIA_APPROCCIO:
        return RALLENTARE
    if diff >= SOGLIA_APPROCCIO:
        return ACCELERARE
    return NORMALE


def errore_stima(competenze):
    return ERRORE_STIMA * (1.3 - competenze.get("analisi", 50.0) / 100.0)


def piano_partita(competenze, diff_vera, rnd):
    """LEG070: (approccio, giusto, bonus in punti, moltiplicatore della durata dei possessi)."""
    approccio = classe(diff_vera + rnd.gauss(0.0, errore_stima(competenze)))
    giusto = approccio == classe(diff_vera)
    guadagno = GUADAGNO_PIANO * (competenze.get("analisi", 50.0) + competenze.get("piano_partita", 50.0)) / 140.0
    return approccio, giusto, guadagno * ((1.0 if giusto else 0.0) - P_GIUSTO), RITMO_APPROCCIO[approccio]


# ---------------------------------------------------------------- morale

def effetto_morale(morale):
    """Punti a tutti i giocatori in campo: zero a 60, −0,4 a 20, +0,3 a 90."""
    basso, alto = MORALE_LIMITI
    if morale < MORALE_INIZIO:
        return MORALE_EFFETTO[0] * (MORALE_INIZIO - morale) / (MORALE_INIZIO - basso)
    return MORALE_EFFETTO[1] * (morale - MORALE_INIZIO) / (alto - MORALE_INIZIO)


def limita(m):
    return max(MORALE_LIMITI[0], min(MORALE_LIMITI[1], m))


def dopo_gara(morale, vinta, attesa, peso=1.0):
    """LEG072: dopo una gara, +8·(vittoria − probabilità attesa di vittoria), poi il ritorno della settimana. peso: di più
    tra rivali (LEG266)."""
    m = limita(morale + peso * MORALE_PASSO * ((1.0 if vinta else 0.0) - attesa))
    return m + MORALE_RITORNO * (MORALE_INIZIO - m)


# ---------------------------------------------------------------- discorsi

def effetto_tono(tono, morale, distanza_, mancano, vicino):
    """LEG073: effetto di base sul morale. distanza_: posizioni sotto l'obiettivo (positiva), sopra (negativa), zero
    dentro. mancano: gare di regular season che restano. vicino: a una posizione o meno dal limite dell'obiettivo."""
    if tono == INCORAGGIA:
        return 8.0 if morale < 50 else 3.0
    if tono == PRETENDI:
        if morale < 35 or distanza_ <= 0:
            return -8.0
        return 10.0 if 40 <= morale <= 70 else 0.0
    if tono == TOGLI_PRESSIONE:
        return 6.0 if (morale < 40 or (mancano <= VOLATA and vicino)) else -3.0
    raise ValueError("Tono sconosciuto")


def moltiplicatore(competenze):
    """Comunicazione del tecnico: da 0,7 a 1,3 volte."""
    return 0.7 + 0.6 * competenze.get("comunicazione", 50.0) / 100.0


def discorso(tono, morale, distanza_, mancano, vicino, competenze, rnd):
    """LEG073: variazione del morale di un discorso."""
    base = effetto_tono(tono, morale, distanza_, mancano, vicino)
    return base * moltiplicatore(competenze) + rnd.gauss(0.0, CASO_DISCORSO)


def tono_migliore(morale, distanza_, mancano, vicino):
    return max(TONI, key=lambda t: effetto_tono(t, morale, distanza_, mancano, vicino))


def tono_computer(competenza, morale, distanza_, mancano, vicino, rnd):
    """Il direttore del computer sceglie il tono giusto con probabilità pari alla competenza, altrimenti a caso."""
    if rnd.random() < competenza / 100.0:
        return tono_migliore(morale, distanza_, mancano, vicino)
    return rnd.choice(TONI)


def vuole_parlare(morale, distanza_, mancano, vicino, ultime):
    """Il computer parla quando un tono promette molto, o comunque nelle ultime gare del girone."""
    return max(effetto_tono(t, morale, distanza_, mancano, vicino) for t in TONI) >= 6 or ultime


def racconto(tono, delta):
    if delta >= 7:
        esito = "la squadra ha risposto con entusiasmo"
    elif delta >= 2:
        esito = "la squadra ha recepito il messaggio"
    elif delta > -2:
        esito = "il discorso è scivolato via senza grandi effetti"
    elif delta > -6:
        esito = "lo spogliatoio non ha gradito"
    else:
        esito = "il discorso ha creato malumore nello spogliatoio"
    return f"Discorso alla squadra ({NOMI_TONI[tono].lower()}): {esito}"


def vicino_al_limite(obiettivo, posizione):
    alto, basso = obiettivo
    return min(abs(posizione - basso), abs(posizione - alto)) <= 1


# ---------------------------------------------------------------- priorità

def medie_tendenze(schede):
    """Media di ogni tendenza per posizione principale, su tutto il catalogo (per le richieste del tecnico).
    schede: elenco di dict con posizione e tendenze."""
    gruppi = {}
    for s in schede:
        gruppi.setdefault(s["posizione"], []).append(s["tendenze"])
    return {p: {t: statistics.fmean(x[t] for x in elenco) for t in elenco[0]} for p, elenco in gruppi.items()}


def stella_stanca(g):
    soglia, soglia_anziani, eta = STELLA_STANCA
    return g.salute.condizione < (soglia_anziani if g.eta >= eta else soglia)


def importanza_regular(posizione, posizione_avversario, distacchi, distacchi_avversario, mancano, gare, diff):
    """LEG172: quanto conta per un club una gara di regular season: (livello, motivo). distacchi: partite di distacco
    da ogni taglio della classifica (vuoto prima della prima giornata); mancano: gare che restano al club, questa
    compresa, su «gare» in tutto; diff: punti di forza in più rispetto all'avversario, campo compreso."""
    if distacchi:
        fatte, vicino = 1.0 - mancano / gare, min(distacchi)
        if vicino > mancano:
            return POCO, "la classifica è già decisa"
        if mancano <= round(BILICO[0] * gare) and vicino <= BILICO[1]:
            return DECISIVA, "ultime gare con la classifica in bilico"
        da, posti, partite = SCONTRO
        if (fatte >= da and abs(posizione - posizione_avversario) <= posti
                and max(vicino, min(distacchi_avversario)) <= partite):
            return IMPORTANTE, "scontro diretto in classifica"
        if mancano <= round(CORSA[0] * gare) and vicino <= CORSA[1]:
            return IMPORTANTE, "volata per un posto migliore"
        if fatte >= VERTICE[0] and max(posizione, posizione_avversario) <= VERTICE[1]:
            return IMPORTANTE, "sfida tra le prime della classifica"
    if diff >= AVVERSARIO_DEBOLE:
        return POCO, "avversario molto più debole"
    return NORMALE, ""


def tra_rivali(livello, motivo):
    """LEG266: tra rivali la gara conta un livello in più, fino a Importante."""
    if livello in (POCO, NORMALE):
        return (NORMALE if livello == POCO else IMPORTANTE), "partita tra rivali"
    return livello, motivo


def con_priorita(importanza, priorita, utente):
    """LEG074: il livello che vale in campo. La priorità dell'utente vince sempre sul giudizio del tecnico; quella del
    direttore del computer non fa riposare nessuno in una gara importante."""
    if priorita == MASSIMA:
        return DECISIVA
    if priorita == RIPOSO and (utente or importanza in (POCO, NORMALE)):
        return POCO
    return importanza


def a_riposo(pronti, importanza, decisi=frozenset()):
    """LEG074, LEG173: chi tra i disponibili sta fuori: nelle gare normali chi è sotto 75 di condizione, in quelle poco
    importanti anche le stelle stanche (al massimo 2), in quelle importanti e decisive nessuno. Mai sotto 9
    disponibili. decisi: chi l'utente ha messo in rotazione, che riposa solo sotto 75 (LEG175)."""
    if importanza in (IMPORTANTE, DECISIVA):
        return []
    scelti = []
    if importanza == POCO:
        stelle = sorted(pronti, key=lambda g: (-g.valore, g.id))[:STELLE]
        scelti = [g for g in stelle if stella_stanca(g) and g.id not in decisi][:RIPOSI_MASSIMI]
    scelti += sorted((g for g in pronti if g.salute.condizione < STANCO and g not in scelti),
                     key=lambda g: (g.salute.condizione, g.id))
    return scelti[:max(0, len(pronti) - MINIMO_DISPONIBILI)]


def priorita_computer(competenza, posizione, posizione_avversario, tagli, mancano, diff, stelle_stanche, rnd):
    """LEG074 per i club del computer: massima negli scontri diretti delle ultime 8 gare vicino a un taglio della
    classifica (playoff, play-in), riposo contro chi è molto più debole se una stella è stanca; con poca competenza
    resta normale. tagli: posizioni dopo le quali cambia qualcosa (6 e 10)."""
    if rnd.random() >= competenza / 100.0:
        return NORMALE
    avversario, taglio = SCONTRO_DIRETTO
    vicini = all(min(abs(p - t - 0.5) for t in tagli) <= taglio for p in (posizione, posizione_avversario))
    if mancano <= VOLATA and abs(posizione - posizione_avversario) <= avversario and vicini:
        return MASSIMA
    if diff >= DIFFERENZA_RIPOSO and stelle_stanche:
        return RIPOSO
    return NORMALE

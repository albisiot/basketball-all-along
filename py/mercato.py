"""Contratti dei giocatori, tetto ingaggi, scadenze, rinnovi anticipati e mercato degli svincolati (SPECIFICA,
sezione 4, «Contratti, tetto ingaggi e cassa»; LEG083-LEG089). Ripreso da mercato.py del calcio.

Le regole del tetto sono in contratti.py (un solo controllo, con diritti Bird, minimo e scelte del draft); la cassa
in cassa.py. Il riferimento degli stipendi RIF (la forza media delle rotazioni) e il tetto stanno nel contesto della
lega e arrivano come parametri. I club del computer giudicano i giocatori con le proprie stime (club.stima_attuale),
non con il valore vero.

Il mercato degli svincolati dura 6 giornate (DEC90, LEG207, LEG208): ogni giocatore firma quando un'offerta gli piace
abbastanza, e si accontenta di meno ogni giorno che passa. Prima, ogni club tratta con chi ha appena finito il contratto
con lui (DEC89, LEG205, LEG206).

Con NBA leggero un club del computer non firma né rinnova se poi la tassa di lusso della stagione supererebbe quello
che ha in cassa (LEG086): la tassa si paga con la cassa, e nessuno si indebita per un giocatore.
"""
import dataclasses
import math
import random
import statistics
from dataclasses import dataclass, field
from typing import NamedTuple

import cassa as cs
import club
import contratti as ct
import costanti as c
import umore as um

# LEG087: rinnovi anticipati del computer
ETA_ANTICIPATO = 29
MINUTI_TITOLARE = 24        # titolare: almeno metà dei minuti di riferimento (il quintetto e la prima riserva)
# LEG205-LEG206 (DEC89): il giocatore risponde al suo club. La voglia di restare si misura come le offerte del mercato
VOGLIA_RINNOVO = 1.0        # sotto questa voglia chiede di più: e^((1 − voglia)/3) volte il mercato
PESO_UMORE = 0.02           # voglia per punto di umore sopra o sotto 60
PESA_MOTIVO = 0.15          # da quanto una voce toglie voglia per dirla all'utente
MOTIVI = {"riserva": "da voi parte dalla panchina", "squadra": "cerca una squadra più forte",
          "umore": "non è contento", "ambizione": "crede di valere di più"}
PROVA_MERCATO = 1.5         # se chiederebbe più di una volta e mezza il mercato, preferisce provarlo
OLTRE_MASSIMO = 1.1         # o se chiederebbe oltre il 10% più dello stipendio massimo (LEG180)
RINCARO_COMPUTER = 1.15     # il computer, prima del mercato, paga al massimo il 15% in più
QUOTA_TRATTATIVE = 0.5      # e chiude l'accordo con probabilità competenza/100 per questa quota
# LEG207-LEG208 (DEC90): il mercato in giornate
GIORNI_MERCATO = 6
SOGLIE_FIRMA = (0.3, -0.2, -0.7, -1.2, -1.8)   # utilità per firmare nelle prime cinque, rispetto all'attesa di
                                               #  quell'estate; nell'ultima basta un'offerta
ATTESA_PER_CLUB = 3         # l'attesa si misura sui migliori svincolati: 3 per club
SUPERA = 0.01               # di quanto l'offerta deve piacere più delle altre
# LEG088: mercato degli svincolati
CONSIDERATI = 150           # gli svincolati migliori per stima pubblica che i club guardano
PREMIO_MASSIMO = 0.3        # chi ha molto spazio offre fino al 30% sopra la richiesta
PESO_SOLDI = 3.0            # utilità per ogni unità di logaritmo dello stipendio offerto sulla richiesta
PESO_TITOLARE = 1.0         # sarebbe titolare
PESO_MARGINE = 0.1          # per punto di valore sopra il titolare più debole (fino a 10)
MARGINE_MASSIMO = 10.0
PESO_FEDELTA = 0.5          # il club di prima
PESO_FORZA = 0.2            # per punto di forza del club sopra la media (tarato: con 0,05 il tetto livellava i club)
RUMORE = 0.3
PERCHE_NON_PAREGGIA = {   # LEG285
    "rosa": "Hai la rosa piena: taglia qualcuno per fargli posto",
    "conti": "Hai i conti in rosso e il mercato bloccato: puoi pareggiare solo un'offerta al minimo",
    "tetto": "Il suo stipendio non entra nelle regole del tetto ingaggi"}
NON_SI_RIPRENDE = "L'hai tagliato: puoi riprenderlo dalla prossima estate"   # LEG268
# LEG089: taglio del computer per far posto a uno svincolato
SCARTO_TAGLIO = 5.0         # lo svincolato deve valere almeno tanto più del tagliato, secondo il club
TAGLI_SESSIONE = 1
# DEC54: svincolati in stagione
MANCANO_FIRME = 10          # si firma finché mancano almeno 10 giornate alla fine della regular season
RIALZO_SVINCOLATO = 0.05    # ogni offerta rifiutata alza del 5% la richiesta di quel giocatore fino a fine stagione
RIALZO_RINNOVO = 0.05       # lo stesso per chi rifiuta un rinnovo, fino alla fine dei rinnovi (LEG298)
UN_CENTESIMO = 0.01         # gli stipendi si scrivono al centesimo: per meno di così nessuno dice di no
# LEG253: i posti per i giovani
ETA_GIOVANE = 23
PAGA_GIOVANE = 0.5          # × lo stipendio minimo di quest'anno, dalla cassa del club e fuori dal monte ingaggi
PARTITE_GIOVANE = 0.5       # quota della regular season in cui può giocare
FUORI_LUNGO = 15            # il computer cerca un sostituto per chi della rotazione è fuori almeno 15 partite
CONSIDERATI_STAGIONE = 40   # gli svincolati migliori per stima pubblica che il computer esamina in stagione
TURNI_TETTO = 50            # LEG180: ricalcoli del tetto iniziale (ne bastano pochi)
# LEG236 (DEC103): che contratto fa il computer, secondo l'età effettiva
ETA_SALE = 26               # fino a qui lo stipendio sale ogni stagione
ETA_SCENDE = 30             # da qui scende; in mezzo sale solo se il club resta con poco spazio
SPAZIO_STRETTO = 0.05       # «poco»: meno di questa quota del tetto
# LEG282-LEG283 (DEC131): l'ultima stagione a scelta del giocatore o del club
RESTA_CONTENTO = 1.15       # chi sta bene nel suo club resta anche se sul mercato prenderebbe fino al 15% in più
TIENE_NEI_PIANI = 1.15      # il club tiene chi è nei suoi piani anche se costa fino al 15% più del mercato
STIPENDIO_FORTE = 1.5       # × il livello degli stipendi: da qui l'opzione di solito la vuole il giocatore
QUOTE_ULTIMA = {True: (0.35, 0.05), False: (0.10, 0.25)}   # forte o no: quanti contratti con opzione (del giocatore,
                                                           #  del club)
# LEG284-LEG285 (DEC132): i restricted
PAREGGIA_FINO = {True: 1.30, False: 1.10}   # il computer pareggia fino a tante volte la richiesta: titolare o no
QUOTA_CREDITI = 0.5    # LEG243: metà dei crediti che entrano con uno scambio allargano il budget, come la cassa
EPS = 1e-9


def valore_atteso(g):
    """LEG083: valore + 0,5·(crescita che manca − declino delle 2 stagioni dopo)."""
    return g.valore + ct.PESO_ATTESO * (g.deficit - g.declino_atteso(ct.STAGIONI_ATTESO))


def richiesta(g, rif, valore_tetto):
    """LEG083, LEG180: stipendio di mercato del giocatore, mai sopra il massimo per la sua età."""
    return min(ct.stipendio_mercato(valore_atteso(g), rif, ct.livello(valore_tetto)), ct.massimo(g.eta, valore_tetto))


def suo(g, s):
    """LEG236: il giocatore è del club, o lo era fino a quest'estate."""
    return s.numero in (g.squadra, g.ex_squadra)


def variazione_massima(g, s):
    """LEG236: di quanto può cambiare ogni stagione il suo stipendio in un contratto con il club s: 8% se è già suo, 5%
    se arriva da fuori."""
    return ct.VARIAZIONE_SUOI if suo(g, s) else ct.VARIAZIONE_ALTRI


def controlla_variazione(g, s, primo, anni, variazione, valore_tetto):
    """LEG236: la variazione che l'utente può dare a un contratto; solleva ValueError se non si può. Con una stagione sola
    non conta."""
    if variazione not in ct.VARIAZIONI:
        raise ValueError("Lo stipendio può restare uguale, salire o scendere del 5% o dell'8% a stagione")
    if anni < 2 or not variazione:
        return 0.0
    if abs(variazione) > variazione_massima(g, s) + EPS:
        raise ValueError("L'8% a stagione vale solo con i tuoi giocatori: con chi arriva da fuori al massimo il 5%")
    basso = ct.minimo(valore_tetto)
    if primo <= basso + EPS:
        raise ValueError("Al minimo lo stipendio non può cambiare da una stagione all'altra")
    if primo * (1 + variazione * (anni - 1)) < basso - EPS:
        raise ValueError(f"Scendendo così finirebbe sotto lo stipendio minimo ({cifra(basso)})")
    return variazione


def cifra(x):
    return f"{round(x, 2):g}".replace(".", ",")


def forma(g, s, medio, anni, modo, valore_tetto, monte, ecc=None, ultima=""):
    """LEG236: come un club del computer divide lo stipendio medio tra le stagioni: sale per chi ha fino a 26 anni
    effettivi, scende da 30 in su, e in mezzo sale se dopo la firma il club avrebbe poco spazio; dell'8% con i suoi, del 5%
    con gli altri. monte: gli stipendi del club senza di lui. Resta uguale un contratto che salendo comincerebbe dal
    minimo, e uno che scende se la prima stagione, che costa di più, non entra nelle regole. ultima: chi decide l'ultima
    stagione (LEG281). Restituisce il contratto."""
    eta, basso, v = g.eta_effettiva, ct.minimo(valore_tetto), 0.0
    if anni > 1 and medio > basso + EPS:
        if eta <= ETA_SALE:
            v = 1
        elif eta >= ETA_SCENDE:
            v = -1
        elif valore_tetto - monte - medio < SPAZIO_STRETTO * valore_tetto and math.isfinite(valore_tetto):
            v = 1
        v *= variazione_massima(g, s)
    primo = max(basso, ct.prima_stagione(medio, anni, v))
    if (v > 0 and primo <= basso + EPS
            or v < 0 and (primo > ct.massimo(g.eta, valore_tetto) + EPS or primo * (1 + v * (anni - 1)) < basso - EPS
                          or not ct.firma_ammessa(modo, valore_tetto, monte, primo, ecc)
                          or not regge_tassa(s, modo, valore_tetto, monte, monte + primo))):
        primo, v = medio, 0.0
    return ct.nuovo(primo, anni, v, bird=ecc == ct.BIRD and monte + primo > valore_tetto + EPS,
                    minimo=primo <= basso + EPS, ultima=ultima if primo > basso + EPS else "")


def dado_ultima(seme, g):
    """LEG283: il caso del giocatore per l'opzione nei contratti del computer: lo stesso con ogni club."""
    return random.Random(f"{seme}|{g.id}|opzione").random()


def ultima_computer(dado, medio, anni, valore_tetto):
    """LEG283: chi decide l'ultima stagione di un contratto fatto dal computer: di solito nessuno; il giocatore più
    spesso se è pagato molto, il club più spesso con gli altri. Mai con una stagione sola o al minimo."""
    if dado is None or anni < 2 or medio <= ct.minimo(valore_tetto) + EPS:
        return ""
    sua, del_club = QUOTE_ULTIMA[medio >= STIPENDIO_FORTE * ct.livello(valore_tetto) - EPS]
    return ct.GIOCATORE if dado < sua else ct.SQUADRA if dado >= 1 - del_club else ""


def controlla_ultima(ultima, primo, anni, valore_tetto):
    """LEG281: l'opzione che l'utente può dare a un contratto; solleva ValueError se non si può. Con una stagione sola non
    conta."""
    if ultima not in ct.ULTIME:
        raise ValueError("L'ultima stagione può essere sicura, a scelta del giocatore o a scelta tua")
    if anni < 2 or not ultima:
        return ""
    if primo <= ct.minimo(valore_tetto) + EPS:
        raise ValueError("Un contratto al minimo non può avere opzioni")
    return ultima


def riferimento(squadre):
    """RIF: la forza media delle rotazioni della lega (valori veri)."""
    return statistics.fmean(c.rotazione(s.rosa, lambda g: g.valore).forza for s in squadre)


def bird(g, s):
    """LEG085: il club s ha i diritti Bird sul giocatore: è (o era fino a quest'estate) nella sua rosa da almeno 2
    stagioni di fila."""
    return g.stagioni_club >= ct.BIRD_STAGIONI and s.numero in (g.squadra, g.ex_squadra)


def firma(g, s, contratto):
    """Il giocatore firma con il club. Chi arriva da fuori ricomincia le stagioni di fila, tranne chi torna al club
    con cui gli è appena scaduto il contratto. Si può scambiare da subito (DEC69, LEG092)."""
    if g.squadra != s.numero:
        if g.ex_squadra != s.numero:
            g.stagioni_club = 0
            um.nuovo_club(g)   # DEC45: in un club nuovo l'umore riparte da 60
        g.squadra, g.somma_dal = s.numero, None   # LEG170: vale solo per chi arriva con uno scambio
        s.rosa.append(g)
    g.contratto, g.ex_squadra, g.pareggio = contratto, None, None


def contratti_iniziali(squadre, modo, rif, rnd, in_corso=None):
    """LEG083: dopo il draft iniziale stipendio di mercato e durata casuale da 1 a 4 stagioni (al minimo fino a 2,
    LEG181). Metà dei contratti lunghi sale o scende ogni stagione, secondo l'età (LEG236): la prima è comunque al
    prezzo di mercato; alcuni hanno l'ultima stagione a scelta (LEG283). Restituisce il tetto: dipende dagli stipendi e
    il massimo (LEG180) dipende dal tetto, quindi si ricalcolano a turno finché il tetto non si muove più. in_corso: id →
    il contratto di chi ne ha già uno (LEG300)."""
    valore_tetto, in_corso = math.inf, in_corso or {}
    for _ in range(TURNI_TETTO):
        monti = [sum(in_corso[g.id].stipendio if g.id in in_corso else richiesta(g, rif, valore_tetto) for g in s.rosa)
                 for s in squadre]
        nuovo = ct.tetto(modo, statistics.fmean(monti))
        fermo = nuovo == valore_tetto or abs(nuovo - valore_tetto) < 0.001
        valore_tetto = nuovo
        if fermo:
            break
    for s in squadre:
        for g in s.rosa:
            if g.id in in_corso:
                g.contratto = in_corso[g.id]
                continue
            stipendio = richiesta(g, rif, valore_tetto)
            anni = ct.durata_firmata(rnd.randint(*ct.DURATA_INIZIALE), stipendio, stipendio)
            g.contratto = ct.nuovo(stipendio, anni, variazione_iniziale(g, stipendio, anni), ultima_computer(
                dado_ultima(f"{stipendio}|{anni}", g), stipendio, anni, ct.Tetto(valore_tetto)))
    return calcola_tetto(squadre, modo)


def variazione_iniziale(g, stipendio, anni):
    """LEG236: nel draft iniziale un contratto lungo su due cambia ogni stagione, dell'8 o del 5%: sale fino a 28 anni
    effettivi, poi scende. Il caso è del giocatore, non della lega."""
    caso = random.Random(f"{g.id}|{stipendio}|{anni}")
    if anni < 2 or stipendio <= ct.MINIMO + EPS or caso.random() < 0.5:
        return 0.0
    v = caso.choice((ct.VARIAZIONE_ALTRI, ct.VARIAZIONE_SUOI)) * (1 if g.eta_effettiva <= 28 else -1)
    return v if stipendio * (1 + v * (anni - 1)) >= ct.MINIMO else 0.0


def calcola_tetto(squadre, modo):
    """LEG085: il tetto della prima stagione: margine del modo × media dei monti ingaggi."""
    return ct.Tetto(ct.tetto(modo, statistics.fmean(s.monte() for s in squadre)))


def prossimo_tetto(squadre, modo, valore_tetto, in_piu=0.0):
    """LEG235: il tetto dell'estate dopo una stagione con i monti di adesso; in_piu: quello votato dalla lega (LEG216)."""
    return ct.prossimo_tetto(modo, valore_tetto, statistics.fmean(s.monte() for s in squadre), in_piu)


def inizio_estate(squadre, liberi, valore_tetto=None):
    """Passo 15: i tagli della stagione finita non pesano più, i contratti hanno una stagione in meno e lo stipendio di
    quella nuova (LEG236), mai sotto il minimo di quest'anno (LEG235); chi è svincolato da una stagione intera non ha più
    un club di prima. Chi è arrivato con uno scambio nella stagione finita si somma di nuovo (LEG170). Ogni club può
    riprendere chi aveva tagliato (LEG268)."""
    usciti = []
    for s in squadre:
        s.morto, s.morti = sum(s.morti[:1]), s.morti[1:]   # con i tagli cari pesano ancora (LEG251)
        s.tagliati = ()
        s.eccezione_usata = s.posto_infortunio = False
        lasciano = s.giovani          # LEG253: valgono una stagione
        s.giovani = []
        for g in s.rosa:
            g.somma_dal = None
            if g.contratto is not None:
                g.contratto.passa_stagione()
                if not g.contratto.scaduto:
                    g.contratto.stipendio = max(g.contratto.stipendio, ct.minimo(valore_tetto))
        usciti += [(g, s.numero) for g in lasciano]
    for g in liberi:
        libera(g)
    for g, numero in usciti:
        libera(g)
        g.ex_squadra = numero
        liberi.append(g)


def libera(g):
    g.contratto, g.ex_squadra, g.squadra, g.pareggio = None, None, None, None


def nei_piani(g, s):
    """LEG084: il club lo vuole tenere: è tra i primi del suo ruolo per valore atteso (5 guardie, 6 ali, 3 centri)."""
    stessi = sorted((x for x in s.rosa if x.ruolo == g.ruolo), key=lambda x: (-valore_atteso(x), x.id))
    return g in stessi[:c.OBIETTIVO_RUOLI[g.ruolo]]


def regge_tassa(s, modo, valore_tetto, prima, dopo, crediti=0.0):
    """LEG086: un club del computer passa da un monte «prima» a «dopo» solo se la tassa non sale o se la cassa la
    copre in questa stagione e nella prossima: tassa ≤ disponibile e 2·tassa ≤ disponibile + entrata − stipendi di
    tecnico e staff (i contratti durano più di una stagione). crediti: quanti ne entrano (o escono) con l'operazione.
    LEG243: un aumento più alto dello stipendio minimo deve anche stare nel budget del club."""
    if (s.budget is not None and dopo - prima > ct.minimo(valore_tetto) + EPS
            and dopo > s.budget + QUOTA_CREDITI * crediti + EPS):
        return False
    tassa = ct.tassa(modo, valore_tetto, dopo)
    if tassa <= ct.tassa(modo, valore_tetto, prima) + EPS:
        return True
    disponibile = cs.disponibile(s) + crediti
    margine = cs.parametri(modo, ct.livello(valore_tetto)).entrata - cs.stipendi_annui(s)
    return tassa <= disponibile + EPS and 2 * tassa <= disponibile + margine + EPS


def eccezione(g, s):
    """L'eccezione con cui il club s può andare sopra il tetto per g: i diritti Bird, che valgono solo con NBA leggero."""
    return ct.BIRD if bird(g, s) else None


def fino_a_qualificante(g, s, modo):
    """LEG295: con NBA leggero, quanto il club s può dare sopra il tetto al suo restricted g anche senza i diritti Bird e
    anche per più stagioni: l'importo dell'offerta qualificante; 0 se non è un suo restricted."""
    return g.pareggio[1] if modo == ct.NBA and g.pareggio is not None and g.pareggio[0] == s.numero else 0.0


def eccezione_estate(g, s, modo, stipendio, medio_libero=True):
    """Quella del mercato d'estate per dare a g questo stipendio: i diritti Bird, l'offerta qualificante del suo restricted
    (LEG295) o l'eccezione per uno svincolato a stipendio medio, se la lega l'ha votata e il club non l'ha ancora usata
    (LEG248) né messa da parte per un altro (medio_libero); con i tetti rigidi solo la terza (LEG262). Non vale con il
    mercato bloccato dai conti (LEG242)."""
    if modo == ct.NBA and bird(g, s):
        return ct.BIRD
    if stipendio <= fino_a_qualificante(g, s, modo) + EPS:
        return ct.RESTRICTED
    return ct.MEDIO if medio_libero and not s.eccezione_usata and not s.mercato_fermo else None


@dataclass
class Clima:
    """LEG205: quello che un giocatore guarda per decidere se restare: per ogni club i titolari e la forza (valori
    veri), e la forza media della lega. seme: del caso di ogni giocatore, uno per stagione."""
    seme: str
    media: float
    club: dict      # numero → (id dei titolari, forza)


def clima(squadre, seme, quali=None):
    """Il Clima di oggi; quali: i club di cui servono i titolari (None = tutti)."""
    rotazioni = {s.numero: c.rotazione(s.rosa, lambda g: g.valore) for s in squadre}
    media = statistics.fmean(r.forza for r in rotazioni.values())
    return Clima(seme, media, {n: ({g.id for g in titolari(r)}, r.forza) for n, r in rotazioni.items()
                               if quali is None or n in quali})


def voglia_restare(g, s, q):
    """LEG205: le voci che fanno restare o partire un giocatore e la loro somma, nella misura delle offerte del mercato."""
    tit, forza = q.club[s.numero]
    caso = random.Random(f"{q.seme}|{g.id}").gauss(0, RUMORE)
    voci = {"riserva": PESO_TITOLARE * (g.id in tit) - PESO_TITOLARE, "squadra": PESO_FORZA * (forza - q.media),
            "umore": PESO_UMORE * (g.umore - um.INIZIO), "ambizione": caso}
    return voci, PESO_TITOLARE + PESO_FEDELTA + sum(voci.values())


def esce(g, s, q, stipendio, rif, valore_tetto):
    """LEG282: il giocatore che decide l'ultima stagione lascia il contratto? Sì se sul mercato chiederebbe più di quello
    stipendio: chi sta bene nel club (con la voglia di LEG205) resta anche per un po' meno, fino al 15%; chi è scontento
    (LEG153) se ne va anche per un po' meno. Senza il clima q contano solo i soldi e l'umore."""
    volte = 1.0 if q is None else sconto_contento(g, s, q)
    return richiesta(g, rif, valore_tetto) * volte * um.rincaro(g.umore) > stipendio + EPS


def sconto_contento(g, s, q):
    """LEG282, LEG298: di quanto si accontenta, sotto il prezzo di mercato, chi sta bene nel suo club: da 1 (niente) al 15%."""
    return max(1 / RESTA_CONTENTO, min(1.0, math.exp((VOGLIA_RINNOVO - voglia_restare(g, s, q)[1]) / PESO_SOLDI)))


def conviene_tenere(g, s, stipendio, prima, modo, valore_tetto, rif, monte):
    """LEG282: il club del computer tiene il giocatore per l'ultima stagione? Sì se non costa più di quanto chiederebbe sul
    mercato (fino al 15% in più se è nei piani) e se regge la tassa. prima: lo stipendio della stagione finita."""
    limite = richiesta(g, rif, valore_tetto) * (TIENE_NEI_PIANI if nei_piani(g, s) else 1.0)
    return stipendio <= limite + EPS and regge_tassa(s, modo, valore_tetto, monte + prima, monte + stipendio)


def restricted(g):
    """LEG284: alla fine di questo contratto il club può farlo diventare un restricted: ha fino a 24 anni, o è alla fine del
    contratto da esordiente; non chi ha appena giocato con l'offerta qualificante."""
    k = g.contratto
    return not k.qualificante and (k.esordiente and k.prelazione or g.eta <= ct.ETA_RESTRICTED)


def fa_qualificante(g, s, valore_tetto, rif):
    """LEG284: il club del computer fa l'offerta qualificante se il giocatore vale almeno quello stipendio, o quasi (il 15% in
    meno) se è nei piani."""
    limite = richiesta(g, rif, valore_tetto) * (TIENE_NEI_PIANI if nei_piani(g, s) else 1.0)
    return ct.qualificante(g.contratto, g.eta, valore_tetto) <= limite + EPS


def risposta(g, s, q):
    """LEG205: quanto chiede in più del mercato (moltiplicatore, da 1) un giocatore per restare nel suo club, e perché.
    Conta come nel mercato (LEG088) il posto da titolare, il club di prima e la forza della squadra, più l'umore e un
    po' di carattere suo; sotto 40 di umore c'è anche il rincaro di LEG153."""
    voci, voglia = voglia_restare(g, s, q)
    volte = max(1.0, math.exp((VOGLIA_RINNOVO - voglia) / PESO_SOLDI)) * um.rincaro(g.umore)
    motivi = [k for k, v in sorted(voci.items(), key=lambda x: x[1]) if v <= -PESA_MOTIVO] if volte > 1.005 else []
    return volte, motivi


def perche_no(motivi):
    """Le ragioni di risposta, in parole, da attaccare a una frase."""
    return ": " + " e ".join(MOTIVI[k] for k in motivi[:2]) if motivi else ""


def chiede_rinnovo(g, s, q, rif, valore_tetto, oggi=0.0):
    """LEG205: (stipendio che il giocatore chiede per restare, volte la richiesta di mercato, motivi), con None al posto
    dello stipendio se vuole provare il mercato: perché chiederebbe più di una volta e mezza il mercato, o troppo più
    del massimo (LEG180). oggi: quanto prende già, in un rinnovo anticipato: può chiedere di meno (LEG302), e se è sopra il
    massimo può restarci. Ogni offerta che ha già rifiutato (Squadra.rifiuti) lo fa chiedere il 5% in più (LEG298)."""
    volte, motivi = risposta(g, s, q)
    volte *= 1 + RIALZO_RINNOVO * s.rifiuti.get(g.id, 0)
    vuole, massimo = richiesta(g, rif, valore_tetto) * volte, max(ct.massimo(g.eta, valore_tetto), oggi)
    if vuole > oggi + EPS and (volte > PROVA_MERCATO or vuole > OLTRE_MASSIMO * massimo):
        return None, volte, motivi
    return round(min(vuole, massimo), 2), volte, motivi


def gli_basta(g, s, q, rif, valore_tetto, oggi=0.0):
    """LEG298: lo stipendio medio, senza opzioni, da cui dice di sì a una cifra dell'utente. Chi resterebbe volentieri al
    prezzo di mercato si accontenta anche di un po' meno (sconto_contento); chi vuole più del mercato non fa sconti.
    oggi: come in chiede_rinnovo."""
    volte, _ = risposta(g, s, q)
    if volte <= 1 + EPS:
        volte = sconto_contento(g, s, q)
    vuole = richiesta(g, rif, valore_tetto) * volte * (1 + RIALZO_RINNOVO * s.rifiuti.get(g.id, 0))
    return max(round(min(vuole, max(ct.massimo(g.eta, valore_tetto), oggi)), 2), ct.minimo(valore_tetto))


def con_opzione(g, medio, ultima, valore_tetto):
    """LEG281, LEG298: quanto vuole in media, con quell'ultima stagione, chi senza opzioni vuole «medio»."""
    return ct.chiesto(medio, ultima, ct.minimo(valore_tetto), ct.massimo(g.eta, valore_tetto))


def dice_si(medio, serve):
    """LEG298: un'offerta di «medio» a stagione arriva a quello che gli serve, al centesimo?"""
    return medio >= serve - UN_CENTESIMO - EPS


def controlla_cifra(g, offerto, valore_tetto, oggi=0.0):
    """LEG298: la cifra di un rinnovo sta tra lo stipendio minimo e quello massimo per l'età (LEG180), o quello di oggi se è
    più alto. oggi: quanto prende già, in un rinnovo anticipato. Solleva ValueError se non va bene."""
    basso, massimo = ct.minimo(valore_tetto), max(ct.massimo(g.eta, valore_tetto), oggi)
    if offerto < basso - EPS:
        raise ValueError(f"Lo stipendio minimo è {cifra(basso)}")
    if offerto > massimo + EPS:
        raise ValueError(f"Alla sua età lo stipendio massimo è {cifra(massimo)}")


def trattativa(g, s, q, modo, valore_tetto, rif, monte, scelta=None):
    """LEG206: il contratto nuovo che il giocatore appena scaduto accetta dal suo club prima che il mercato apra.
    monte: gli stipendi del club senza di lui; scelta: (stagioni, variazione, chi decide l'ultima, stipendio della prima)
    se l'utente ha già deciso (LEG236, LEG281); senza stipendio (None) vale quello che il giocatore chiede (LEG298).
    Restituisce {stipendio, primo, anni, minimo, massimo, pieno, volte, motivi, bird, perche, base}: stipendio è la media
    delle stagioni, base quella che chiede senza opzioni, primo lo stipendio della prima; massimo le stagioni che può
    firmare a quello stipendio, pieno quelle per la sua età; perche è None se si può fare (senza una scelta, in almeno un
    modo), «rifiuta» se è troppo scontento, «mercato» se vuole provare il mercato, «tetto» se lo stipendio non entra
    nelle regole del tetto."""
    if um.rifiuta(g.umore):
        return {"perche": "rifiuta", "motivi": []}
    stipendio, volte, motivi = chiede_rinnovo(g, s, q, rif, valore_tetto)
    if stipendio is None:
        return {"perche": "mercato", "motivi": motivi}
    basso, pieno = ct.minimo(valore_tetto), ct.durata_massima(g.eta_effettiva)
    offerto = scelta[3] if scelta is not None else None
    prende = stipendio if offerto is None else offerto
    massimo = ct.durata_firmata(pieno, prende, prende, basso)
    anni, v, ultima = scelta[:3] if scelta is not None else (massimo, ct.VARIAZIONE_SUOI if stipendio > basso + EPS else 0.0, "")
    base, durata = stipendio, max(1, min(massimo, anni))
    if offerto is None:
        stipendio = ct.chiesto(stipendio, ultima if durata > 1 else "", basso, ct.massimo(g.eta, valore_tetto))
        primo = min(max(basso, ct.prima_stagione(stipendio, durata, v)), max(stipendio, ct.massimo(g.eta, valore_tetto)))
    else:
        primo, stipendio = offerto, ct.media(offerto, durata, v)
    return {"stipendio": stipendio, "primo": primo if scelta is not None else stipendio,
            "anni": ct.durata_firmata(ct.durata(g.eta_effettiva), base, base, basso),
            "minimo": 1, "massimo": massimo, "pieno": pieno, "volte": volte, "motivi": motivi, "base": base,
            "bird": monte + primo > valore_tetto + EPS,
            "perche": None if ct.firma_ammessa(modo, valore_tetto, monte, primo, eccezione(g, s)) else "tetto"}


def in_ordine(scadono):
    """L'ordine in cui il club decide su chi scade: dal migliore per valore atteso."""
    return sorted(scadono, key=lambda g: (-valore_atteso(g), g.id))


def scadenze(squadre, liberi, modo, valore_tetto, rif, conteggi, rnd=None, q=None):
    """LEG084, LEG282: fine dei contratti e ultime stagioni a scelta. Prima si sa chi resta con un'opzione: quella del
    club sugli esordienti, se il giocatore è nei piani, e quelle sull'ultima stagione, che decide il giocatore (esce) o
    il club (conviene_tenere). Con gli altri il club può trattare prima del mercato (LEG206, se c'è il clima q); chi non
    resta diventa svincolato, con il club di prima, e un restricted se il club gli fa l'offerta qualificante (LEG284).
    Chi lascia un contratto per un'opzione è sempre libero di scegliere. Per il club dell'utente contano le sue scelte
    (Squadra.rinnovi: True per le opzioni del club, il numero di stagioni per la trattativa; Squadra.qualificanti). Il
    computer esercita l'opzione su un esordiente solo se lo stipendio doppio non supera quello di mercato (altrimenti
    gli conviene la trattativa o il mercato) e se poi la tassa non supera la sua cassa (LEG086)."""
    conta = lambda chiave: conteggi.__setitem__(chiave, conteggi.get(chiave, 0) + 1)
    for s in squadre:
        scadono = in_ordine(g for g in s.rosa if g.contratto is not None
                            and (g.contratto.scaduto or g.contratto.ultima and g.contratto.anni == 1))
        via = {g.id for g in scadono}
        monte = s.morto + sum(g.contratto.stipendio for g in s.rosa if g.contratto is not None and g.id not in via)
        da_trattare, usciti = [], set()
        for g in scadono:
            k = g.contratto
            if not k.scaduto:   # LEG282: resta solo l'ultima stagione, a scelta
                if k.ultima == ct.GIOCATORE:
                    resta = not esce(g, s, q, k.stipendio, rif, valore_tetto)
                elif s.utente:
                    resta = s.rinnovi.get(g.id) is True
                else:
                    resta = conviene_tenere(g, s, k.stipendio, k.fra(-1), modo, valore_tetto, rif, monte)
                conta(f"ultima_{k.ultima}_{'resta' if resta else 'esce'}")
                if resta:
                    k.ultima = ""
                    monte += k.stipendio
                else:
                    usciti.add(g.id)
                    da_trattare.append(g)
                continue
            vuole = s.rinnovi.get(g.id) is True if s.utente else nei_piani(g, s)
            raddoppio = round(k.stipendio * ct.AUMENTO_OPZIONE, 2)
            conviene = s.utente or (raddoppio <= richiesta(g, rif, valore_tetto) + EPS and regge_tassa(
                s, modo, valore_tetto, monte + k.stipendio, monte + raddoppio))
            if vuole and k.esordiente and k.opzione and conviene:
                g.contratto = ct.opzione(k)
                monte += g.contratto.stipendio
                conta("opzioni")
                continue
            da_trattare.append(g)
        # LEG206: prima si sa chi resta con un'opzione, poi si tratta con gli altri, dal migliore
        for g in da_trattare:
            accordo = _tratta(g, s, q, modo, valore_tetto, rif, monte, rnd) if q is not None else None
            if accordo is not None:
                g.contratto = accordo
                monte += accordo.stipendio
                conta("trattative")
                continue
            if g.id not in usciti and restricted(g):   # LEG284
                if g.id in s.qualificanti or s.rinnovi.get(g.id) is True if s.utente else fa_qualificante(
                        g, s, valore_tetto, rif):
                    g.pareggio = s.numero, ct.qualificante(g.contratto, g.eta, valore_tetto)
                    conta("restricted")
            s.rosa.remove(g)
            s.piani.pop(g.id, None)
            g.squadra, g.contratto, g.ex_squadra = None, None, s.numero
            liberi.append(g)
            conta("scaduti")
        for scelte in (s.rinnovi, s.forme, s.ultime, s.cifre, s.rifiuti, s.qualificanti):
            scelte.clear()


def prospetto_scadenze(s, q, modo, valore_tetto, rif):
    """LEG206: per ogni giocatore dell'utente in scadenza, o con l'ultima stagione a scelta (LEG282), la trattativa con le
    scelte fatte finora (Squadra.rinnovi); non c'è chi ha già deciso di restare per l'ultima stagione. È solo una
    lettura, nello stesso ordine e con gli stessi conti di scadenze, prima che i contratti perdano una stagione."""
    basso = ct.minimo(valore_tetto)
    dopo = lambda g: max(g.contratto.fra(1), basso)
    scadono = in_ordine(g for g in s.rosa if g.contratto is not None and (g.contratto.anni <= 1 or g.contratto.si_decide))
    via = {g.id for g in scadono}
    monte = sum(s.morti[:1]) + sum(dopo(g) for g in s.rosa if g.contratto is not None and g.id not in via)
    altri = []
    for g in scadono:
        k = g.contratto
        if k.si_decide and k.ultima == ct.GIOCATORE:
            if esce(g, s, q, dopo(g), rif, valore_tetto):
                altri.append(g)
            else:
                monte += dopo(g)
        elif s.rinnovi.get(g.id) is True and (k.si_decide or k.esordiente and k.opzione):
            monte += dopo(g) if k.si_decide else round(k.stipendio * ct.AUMENTO_OPZIONE, 2)
        else:
            altri.append(g)
    esito = {}
    for g in altri:
        scelta = s.rinnovi.get(g.id)   # attenzione: 1 stagione è uguale a True, si guarda l'identità
        scelta = accordo_scelto(s, g.id) if scelta is not None and scelta is not True else None
        x = esito[g.id] = trattativa(g, s, q, modo, valore_tetto, rif, monte, scelta)
        if scelta is not None and x["perche"] is None:
            monte += x["primo"]
    for g in scadono:   # chi resta con un'opzione del club potrebbe comunque preferire la trattativa
        if g.id not in esito and g.contratto.ultima != ct.GIOCATORE:
            esito[g.id] = trattativa(g, s, q, modo, valore_tetto, rif, monte)
    return esito


def accordo_scelto(s, gid):
    """LEG206, LEG298: l'accordo che l'utente ha fatto con chi scade: (stagioni, variazione, chi decide l'ultima, stipendio
    della prima; None = quello che il giocatore chiede)."""
    return s.rinnovi[gid], s.forme.get(gid, 0.0), s.ultime.get(gid, ""), s.cifre.get(gid)


def _tratta(g, s, q, modo, valore_tetto, rif, monte, rnd):
    """LEG206: il contratto dell'accordo prima del mercato, o None. Per l'utente vale quello che ha concordato: stagioni,
    variazione (LEG236) e cifra (LEG298); il computer tratta con i suoi titolari, se non
    chiedono più del 15% sopra il mercato e se poi regge la tassa, e chiude con probabilità 0,5·competenza/100."""
    basso = ct.minimo(valore_tetto)
    if s.utente:
        if s.rinnovi.get(g.id) is None or s.rinnovi[g.id] is True:
            return None
        accordo = accordo_scelto(s, g.id)
        x = trattativa(g, s, q, modo, valore_tetto, rif, monte, accordo)
        if x["perche"] is not None:
            return None
        return ct.nuovo(x["primo"], max(x["minimo"], min(x["massimo"], accordo[0])), accordo[1], accordo[2], bird=x["bird"],
                        minimo=x["primo"] <= basso + EPS)
    x = trattativa(g, s, q, modo, valore_tetto, rif, monte, (1, 0.0, "", None))
    if x["perche"] is not None:
        return None
    if (g.id not in q.club[s.numero][0] or x["volte"] > RINCARO_COMPUTER
            or not regge_tassa(s, modo, valore_tetto, monte, monte + x["stipendio"])
            or rnd.random() >= QUOTA_TRATTATIVE * s.direttore.competenza / 100):
        return None
    medio, ultima = con_ultima(dado_ultima(q.seme, g), g, x["stipendio"], x["anni"], valore_tetto)
    if not ct.firma_ammessa(modo, valore_tetto, monte, medio, eccezione(g, s)):
        medio, ultima = x["stipendio"], ""
    return forma(g, s, medio, x["anni"], modo, valore_tetto, monte, eccezione(g, s), ultima)


def con_ultima(dado, g, medio, anni, valore_tetto):
    """LEG283: un accordo del computer con il suo giocatore: lo stipendio medio, che con l'opzione cambia (LEG281), e chi
    decide l'ultima stagione. Al minimo opzioni non ce ne sono: se ci si arriverebbe con quella, si firma senza (sennò
    varrebbero al minimo anche più stagioni di quelle di LEG181)."""
    ultima = ultima_computer(dado, medio, anni, valore_tetto)
    con = con_opzione(g, medio, ultima, valore_tetto)
    return (con, ultima) if con > ct.minimo(valore_tetto) + EPS else (medio, "")


def stime(s, rnd):
    """Valori di oggi della rosa secondo il club."""
    return {g.id: club.stima_attuale(s, g, rnd) for g in s.rosa}


def titolari(rot):
    """Titolari della rotazione: il quintetto e la prima riserva (almeno 24 minuti di riferimento)."""
    return [g for g, _ in rot.quintetto] + list(rot.riserve[:1])


def stipendio_rinnovo(g, rif, valore_tetto):
    """LEG087: lo stipendio del rinnovo anticipato: quello di mercato, più alto per chi è scontento (LEG153) ma non
    sopra il massimo (LEG180), o sopra quello di oggi se è più alto; può essere meno di oggi (LEG302)."""
    chiede = round(richiesta(g, rif, valore_tetto) * um.rincaro(g.umore), 2)
    return min(chiede, max(ct.massimo(g.eta, valore_tetto), g.contratto.stipendio))


def rinnovi_anticipati(squadre, modo, valore_tetto, rif, rnd, conteggi, q=None):
    """LEG087: in estate, dopo le scadenze, i club del computer rinnovano in anticipo i titolari fino a 29 anni
    all'ultima stagione di un contratto di almeno 2 (non esordienti), con probabilità competenza/100: stipendio di
    mercato e durata secondo l'età, se entra nelle regole del tetto e regge la tassa. La stagione già firmata non scende: se
    il contratto nuovo la abbasserebbe, comincia da quella dopo (LEG302).
    Chi è scontento chiede di più o non rinnova (LEG153). Con il clima q il giocatore risponde come all'utente (LEG205)
    e il club paga al massimo il 15% sopra il mercato."""
    for s in squadre:
        if s.utente:
            continue
        p = s.direttore.competenza / 100
        valori = stime(s, rnd)
        tit = {g.id for g in titolari(c.rotazione(s.rosa, lambda g: valori[g.id]))}
        for g in sorted(s.rosa, key=lambda g: (-valore_atteso(g), g.id)):
            k = g.contratto
            if (k is None or k.anni != 1 or k.esordiente or k.durata < 2 or g.eta > ETA_ANTICIPATO
                    or g.id not in tit):
                continue
            if um.rifiuta(g.umore):   # DEC45, LEG153
                conteggi["rinnovi_rifiutati"] = conteggi.get("rinnovi_rifiutati", 0) + 1
                continue
            if q is None:
                nuovo, volte = stipendio_rinnovo(g, rif, valore_tetto), 1.0
            else:
                nuovo, volte, _ = chiede_rinnovo(g, s, q, rif, valore_tetto, k.stipendio)
            if nuovo is None or (volte > RINCARO_COMPUTER and nuovo > k.stipendio + EPS):
                conteggi["rinnovi_mancati"] = conteggi.get("rinnovi_mancati", 0) + 1
                continue
            anni = ct.durata_firmata(ct.durata(g.eta_effettiva), nuovo, nuovo, ct.minimo(valore_tetto))
            monte = s.monte() - k.stipendio
            if anni < 2 or not regge_tassa(s, modo, valore_tetto, monte + k.stipendio, monte + nuovo):
                continue
            if nuovo > k.stipendio + EPS and not ct.firma_ammessa(modo, valore_tetto, monte, nuovo, eccezione(g, s)):
                continue
            if rnd.random() >= p:
                continue
            medio, ultima = nuovo, ""
            if q is not None:   # LEG283: un'opzione che cambia lo stipendio solo se resta nelle regole
                medio, ultima = con_ultima(dado_ultima(q.seme, g), g, nuovo, anni, valore_tetto)
                if medio > max(nuovo, k.stipendio) + EPS and not (
                        ct.firma_ammessa(modo, valore_tetto, monte, medio, eccezione(g, s))
                        and regge_tassa(s, modo, valore_tetto, monte + k.stipendio, monte + medio)):
                    medio, ultima = nuovo, ""
            x = forma(g, s, medio, anni, modo, valore_tetto, monte, eccezione(g, s), ultima)
            if ct.scende(k, x):   # LEG302: parte quando finisce quello in corso; per una stagione sola niente opzioni
                nuove = anni - k.anni
                x = ct.prolunga(k, forma(g, s, medio if nuove > 1 else nuovo, nuove, modo, valore_tetto, monte,
                                         eccezione(g, s), ultima))
                conteggi["prolungati"] = conteggi.get("prolungati", 0) + 1
            g.contratto = x
            conteggi["anticipati"] = conteggi.get("anticipati", 0) + 1


FUORI_TETTO = "Il nuovo stipendio non entra nel tetto ingaggi"


def anticipato(g, s, in_stagione, stagione, modo, valore_tetto, rif, anni=None, q=None, variazione=0.0, ultima="",
               offerto=None):
    """LEG087: il rinnovo anticipato che l'utente può fare, durante la stagione o in estate dopo le scadenze, una volta
    a stagione per giocatore, se il contratto in corso era di almeno 2 stagioni e il nuovo è più lungo. L'utente
    sceglie la durata (DEC41): da una stagione più di quelle che restano al massimo per l'età; in stagione chi è in
    scadenza può sempre aggiungerne almeno una (LEG205). anni None = la durata di mercato, se sta lì in mezzo. Con il
    clima q il giocatore risponde (LEG205): accetta, chiede di più o vuole provare il mercato; senza, conta solo
    l'umore (LEG153).
    variazione: di quanto lo stipendio cambia ogni stagione (LEG236); ultima: chi decide l'ultima (LEG281); offerto: lo
    stipendio della prima stagione che offre l'utente (LEG298), None = quello che il giocatore chiede.
    LEG302: può essere meno di oggi, ma le stagioni già firmate non scendono: se il contratto nuovo ne abbasserebbe una,
    comincia quando finisce quello in corso (coda), e stipendio, primo, variazione e ultima riguardano solo le stagioni
    nuove; con una sola, niente variazione né opzione.
    Restituisce ({stipendio, chiede, basta, accetta, base, primo, variazione, ultima, anni, nuove, coda, minimo, massimo,
    pieno, bird, volte, motivi}, None), con in stipendio la media delle stagioni, in chiede quella che vorrebbe lui, in
    basta quella da cui dice di sì, in base quella che chiede senza opzioni, in primo la prima, in anni le stagioni da
    adesso, in nuove quelle del contratto nuovo, in massimo le stagioni che può firmare a quello stipendio e in pieno
    quelle per la sua età, oppure (None, motivo)."""
    k = g.contratto
    if g.squadra != s.numero or k is None:
        return None, "Non è nella tua rosa"
    if g.rinnovo_stagione == stagione:
        return None, "Già rinnovato in questa stagione"
    if k.durata < 2:
        return None, "Il contratto in corso è di una sola stagione: ne parlate a fine stagione, prima del mercato"
    if um.rifiuta(g.umore):   # DEC45, LEG153
        return None, "È troppo scontento per rinnovare"
    volte, motivi = 1.0, []
    if q is None:
        nuovo = stipendio_rinnovo(g, rif, valore_tetto)
    else:
        nuovo, volte, motivi = chiede_rinnovo(g, s, q, rif, valore_tetto, k.stipendio)
        if nuovo is None:
            return None, "Vuole provare il mercato" + perche_no(motivi)
    minimo = k.anni + 1
    per_eta = max(ct.durata_massima(g.eta_effettiva), minimo if in_stagione and k.anni == 1 else 0)
    basso, base = ct.minimo(valore_tetto), nuovo
    if offerto is not None:
        try:
            controlla_cifra(g, offerto, valore_tetto, k.stipendio)
        except ValueError as e:
            return None, str(e)
        nuovo = offerto
    massimo = ct.durata_firmata(per_eta, nuovo, nuovo, basso)
    if massimo < minimo:
        if nuovo <= basso + EPS and per_eta >= minimo:
            return None, f"Un contratto al minimo dura al massimo {ct.DURATA_MINIMO} stagioni"
        return None, "Alla sua età il nuovo contratto non sarebbe più lungo di quello in corso"
    anni = max(minimo, min(massimo, ct.durata(g.eta_effettiva))) if anni is None else int(anni)
    if not minimo <= anni <= massimo:
        return None, f"Il nuovo contratto {ct.durata_tra(minimo, massimo)}"
    vuole = lambda medio: con_opzione(g, medio, ultima if ultima in ct.ULTIME else "", valore_tetto)
    prima = lambda nuove: offerto if offerto is not None else max(basso, ct.prima_stagione(vuole(base), nuove, variazione))
    abbassa = lambda: ct.scende(k, ct.nuovo(prima(anni), anni, variazione))
    coda = abbassa()
    if coda and anni - k.anni < 2:
        variazione, ultima = 0.0, ""
        coda = abbassa()
    nuove = anni - k.anni if coda else anni
    chiede, primo = vuole(base), prima(nuove)
    nuovo = chiede if offerto is None else ct.media(offerto, nuove, variazione)
    try:
        ultima = controlla_ultima(ultima, primo, nuove, valore_tetto)
        variazione = controlla_variazione(g, s, primo, nuove, variazione, valore_tetto)
    except ValueError as e:
        return None, str(e)
    monte = s.monte() - k.stipendio
    if (not coda and primo > k.stipendio + EPS
            and not ct.firma_ammessa(modo, valore_tetto, monte, primo, eccezione(g, s))):
        return None, FUORI_TETTO
    if variazione and primo > max(ct.massimo(g.eta, valore_tetto), k.stipendio) + EPS:
        return None, f"Alla sua età lo stipendio massimo è {cifra(ct.massimo(g.eta, valore_tetto))}"
    basta = chiede if q is None else vuole(gli_basta(g, s, q, rif, valore_tetto, k.stipendio))
    return {"stipendio": nuovo, "chiede": chiede, "basta": basta, "accetta": offerto is None or dice_si(nuovo, basta),
            "base": base, "primo": primo, "variazione": variazione,
            "ultima": ultima, "anni": anni, "nuove": nuove, "coda": coda, "minimo": minimo, "pieno": per_eta,
            "massimo": massimo, "bird": monte + primo > valore_tetto + EPS, "volte": volte, "motivi": motivi}, None


def rinnova_anticipato(g, nuovo, stagione):
    """LEG087, LEG302: il nuovo contratto sostituisce il vecchio da subito, o comincia quando finisce; l'esordiente perde
    l'opzione del club."""
    x = ct.nuovo(nuovo["primo"], nuovo["nuove"], nuovo["variazione"], nuovo["ultima"], bird=nuovo["bird"])
    g.contratto = ct.prolunga(g.contratto, x) if nuovo["coda"] else x
    g.rinnovo_stagione = stagione


def contratto_esordiente(g, s, numero, totale, valore_tetto=None):
    """LEG084: la scelta numero «numero» del draft annuale firma da esordiente."""
    firma(g, s, ct.esordiente(numero, totale, valore_tetto))


class _Club:
    """Quello che un club sa di sé durante la sessione degli svincolati: stime, rotazione, forza vera. In stagione
    (DEC54) la rotazione si fa senza gli «assenti» (gli infortunati lunghi), che non si tagliano. scarto: quanto deve
    valere in più di un tagliato chi ne prende il posto."""

    def __init__(self, s, rnd, assenti=frozenset(), protetti=(), scarto=SCARTO_TAGLIO):
        self.s, self.rnd, self.assenti, self.protetti = s, rnd, frozenset(assenti), frozenset(protetti)
        self.scarto = scarto
        self.libera_tenuti()
        self.aggiorna()

    def libera_tenuti(self):
        """LEG207: posti, soldi, tagli ed eccezione (LEG248) messi da parte per chi non ha ancora deciso."""
        self.posti, self.soldi, self.tagli, self.medio = 0, 0.0, 0, False

    def tieni(self, stipendio, taglio, ecc=None):
        self.soldi += stipendio - (club.risparmio(self.s, taglio) if taglio is not None else 0.0)
        self.posti += taglio is None
        self.tagli += taglio is not None
        self.medio |= ecc == ct.MEDIO

    def lascia(self, stipendio):
        """LEG285: tocca al suo restricted: il posto e i soldi tenuti per lui tornano liberi."""
        self.soldi -= stipendio
        self.posti -= 1

    def aggiorna(self):
        s = self.s
        self.valori = {g.id: club.stima_attuale(s, g, self.rnd) for g in s.rosa}
        self.rotatore = c.Rotatore([g for g in s.rosa if g.id not in self.assenti] if self.assenti else s.rosa,
                                   self.valori)
        self.rotazione = rot = self.rotatore.rotazione()
        # chi non vale più del più debole della rotazione (nel suo posto) non ci entra: niente rotazione da rifare
        nei_posti = [self.valori[g.id] + c.scarto_posizione(g.posizione, g.secondarie, p) for g, p in rot.quintetto]
        piena = len(rot.quintetto) + len(rot.riserve) == len(c.MINUTI_QUINTETTO) + len(c.MINUTI_RISERVE)
        self.soglia = min(nei_posti + [self.valori[g.id] for g in rot.riserve]) if piena else -math.inf
        vera = c.rotazione(s.rosa, lambda g: g.valore)
        self.forza = vera.forza
        # LEG089: chi non si taglia, perché gioca (secondo il club o davvero) o perché è protetto
        self.dentro = club.in_rotazione(rot) | club.in_rotazione(vera) | self.assenti | self.protetti
        self.copertura = s.copertura()


def ruolo_promesso(stato, g, v):
    """LEG088: (entra nella rotazione, titolare, margine sul titolare più debole) se il club prendesse g, secondo le
    sue stime. Chi non vale più del più debole della rotazione di oggi resta fuori (in casi rarissimi entrerebbe
    cambiando schieramento: non conta)."""
    if v <= stato.soglia:
        return False, False, 0.0
    valori = stato.valori
    valori[g.id] = v
    rot = stato.rotatore.rotazione((), [g])
    minuti = rot.minuti().get(id(g), 0)
    nel_posto = {x.id: valori[x.id] + c.scarto_posizione(x.posizione, x.secondarie, p) for x, p in rot.quintetto}
    tit = titolari(rot)
    altri = [nel_posto.get(x.id, valori[x.id]) for x in tit if x is not g]
    margine = nel_posto.get(g.id, v) - min(altri) if altri else MARGINE_MASSIMO
    return minuti > 0, minuti >= MINUTI_TITOLARE, margine


def offerta_con_spazio(rich, spazio, massimo=math.inf, minimo=ct.MINIMO):
    """LEG088: con spazio nel tetto il club offre la richiesta·(1 + min(0,3; 0,3·(spazio/richiesta − 1)/2)), al
    massimo lo spazio e lo stipendio massimo del giocatore (LEG180) e mai meno del minimo."""
    premio = min(PREMIO_MASSIMO, PREMIO_MASSIMO * (spazio / rich - 1) / 2)
    return max(minimo, round(min(spazio, massimo, rich * (1 + premio)), 2))


def preferenza(offerta, rich, titolare, margine, fedele, forza_relativa, rumore, senza_tetto=False):
    """LEG088: utilità di un'offerta per il giocatore: 3·ln(offerta/richiesta) + 1·titolare + 0,1·margine (da 0 a 10)
    + 0,5·club di prima + 0,2·(forza del club − media) + rumore. Senza tetto i soldi contano solo fino al 30% sopra
    la richiesta."""
    soldi = min(offerta, rich * (1 + PREMIO_MASSIMO)) if senza_tetto else offerta
    return (PESO_SOLDI * math.log(soldi / rich) + PESO_TITOLARE * titolare
            + PESO_MARGINE * max(0.0, min(MARGINE_MASSIMO, margine)) + PESO_FEDELTA * fedele
            + PESO_FORZA * forza_relativa + rumore)


def offerta_parziale(spazio):
    """LEG181: a chi chiede più dello spazio il club offre tutto lo spazio che ha (per difetto, al centesimo)."""
    return math.floor(spazio * 100 + EPS) / 100


def da_tagliare(stato, g, v, monte, limite, tagli):
    """LEG089: la riserva da tagliare per far posto a uno svincolato che secondo il club vale almeno 5 di più e almeno
    quanto la riserva può ancora diventare, senza scendere sotto i minimi di ruolo; con un limite, il taglio deve anche
    liberare abbastanza monte. Non si taglia chi è nella rotazione, quella vera o quella che farebbe il club, né una
    prima scelta di quest'estate (DEC100). Al massimo un taglio per club e sessione; None se non conviene."""
    s = stato.s
    if s.utente or tagli.get(s.numero, 0) + stato.tagli >= TAGLI_SESSIONE:
        return None
    possibili = [x for x in s.rosa if x.id not in stato.dentro and not club.taglio_caro(s, x)
                 and s.conta(x.ruolo) - 1 + (g.ruolo == x.ruolo) >= c.MINIMI[x.ruolo]
                 and v >= max(stato.valori[x.id] + stato.scarto, club.tetto_visto(x, stato.valori[x.id]))
                 and (limite is None or monte - club.risparmio(s, x) <= limite + EPS)]
    return min(possibili, key=lambda x: (stato.valori[x.id], x.id), default=None)


def offerta_computer(stato, g, rich, modo, valore_tetto, tagli):
    """LEG088: l'offerta di un club del computer: (offerta, titolare, margine, tagliato, eccezione) o None. Offre se ha
    posto (o taglia una riserva), se il giocatore entrerebbe nella rotazione o copre un ruolo o una posizione scoperta,
    e se lo stipendio entra nelle regole del tetto: con spazio offre la richiesta più un premio; se lo spazio non
    basta, con NBA leggero offre la richiesta con i diritti Bird, a un suo restricted l'importo dell'offerta qualificante se è
    più di quello che potrebbe dargli (LEG295), altrimenti lo stipendio medio dell'eccezione, se c'è ed è
    più dello spazio (LEG248), lo spazio che ha o almeno il minimo; con i tetti rigidi usa l'eccezione se copre la
    richiesta, poi taglia una riserva, poi offre il più alto tra lo stipendio medio e lo spazio che ha (LEG181, LEG262)."""
    s = stato.s
    massimo, basso = ct.massimo(g.eta, valore_tetto), ct.minimo(valore_tetto)
    if s.conta(g.ruolo) >= c.MASSIMI[g.ruolo]:
        return None
    v = club.stima_attuale(s, g, stato.rnd)
    entra, titolare, margine = ruolo_promesso(stato, g, v)
    serve = (s.conta(g.ruolo) < c.OBIETTIVO_RUOLI[g.ruolo] or club.bisogno_posizione(g, stato.copertura) > 0)
    if not (entra or serve):
        return None
    monte, taglio = s.monte() + stato.soldi, None
    if len(s.rosa) + stato.posti >= s.posti:
        if not entra:
            return None
        taglio = da_tagliare(stato, g, v, monte, None, tagli)
        if taglio is None:
            return None
        monte -= club.risparmio(s, taglio)
    spazio, ecc = min(valore_tetto, math.inf if s.budget is None else s.budget) - monte, None   # LEG243
    medio = 0.0 if stato.medio or stato.assenti or s.eccezione_usata else min(rich, ct.medio(modo, valore_tetto, monte))
    sua = fino_a_qualificante(g, s, modo)
    if rich <= spazio + EPS:
        offerta = offerta_con_spazio(rich, spazio, massimo, basso)
    elif modo == ct.NBA:
        if bird(g, s):
            ecc, offerta = ct.BIRD, rich
        elif (max(medio, spazio, basso) + EPS < sua <= rich + EPS   # LEG295
              and regge_tassa(s, modo, valore_tetto, monte, monte + sua)):
            ecc, offerta = ct.RESTRICTED, sua
        elif medio > max(spazio, basso) + EPS and regge_tassa(s, modo, valore_tetto, monte, monte + medio):
            ecc, offerta = ct.MEDIO, medio
        elif spazio > basso + EPS:
            offerta = offerta_parziale(spazio)
        else:
            ecc, offerta = ct.AL_MINIMO, basso
    else:
        con_medio = (medio > max(spazio, 0.0) + EPS and not s.mercato_fermo
                     and regge_tassa(s, modo, valore_tetto, monte, monte + medio))
        intera = con_medio and medio >= rich - EPS
        libera_spazio = (da_tagliare(stato, g, v, monte, valore_tetto - rich, tagli)
                         if entra and taglio is None and not intera else None)
        if con_medio and libera_spazio is None:
            ecc, offerta = ct.MEDIO, medio
        elif libera_spazio is not None:
            taglio = libera_spazio
            monte -= club.risparmio(s, taglio)
            offerta = offerta_con_spazio(rich, valore_tetto - monte, massimo, basso)
        elif spazio >= basso - EPS:
            offerta = offerta_parziale(spazio)
        else:
            return None
    offerta = max(basso, round(offerta, 2))
    if s.mercato_fermo and offerta > basso + EPS:   # LEG242
        ecc, offerta = ct.AL_MINIMO if modo == ct.NBA else None, basso
    if not regge_tassa(s, modo, valore_tetto, monte, monte + offerta):
        return None
    return offerta, titolare, margine, taglio, ecc


def ostacolo_offerta(g, s, offerta, modo, valore_tetto):
    """Che cosa impedisce adesso all'offerta dell'utente di valere: «rosa» piena, «conti» in rosso con il mercato
    bloccato (LEG242), «tetto» o None."""
    if len(s.rosa) >= s.posti:
        return "rosa"
    offerta = min(offerta, ct.massimo(g.eta, valore_tetto))   # LEG180: vale anche per le offerte già salvate
    if s.mercato_fermo and offerta > ct.minimo(valore_tetto) + EPS:
        return "conti"
    ecc = eccezione_estate(g, s, modo, offerta)
    return None if ct.firma_ammessa(modo, valore_tetto, s.monte(), offerta, ecc) else "tetto"


def media_offerta(s, g):
    """LEG236: lo stipendio medio dell'offerta dell'utente, con le stagioni e la variazione che ha scelto; None senza."""
    if g.id not in s.offerte:
        return None
    return ct.media(s.offerte[g.id], s.durate.get(g.id, ct.durata(g.eta_effettiva)), s.forme.get(g.id, 0.0))


def gradita(s, g):
    """LEG281: quanto vale per il giocatore quell'offerta, con l'ultima stagione a scelta sua o del club."""
    piu_di_una = s.durate.get(g.id, ct.durata(g.eta_effettiva)) > 1
    return ct.gradito(media_offerta(s, g), s.ultime.get(g.id, "") if piu_di_una else "")


def foglio_minimo(g, s):
    """LEG295: le stagioni che il club s deve offrire almeno a g: 2 se è il restricted di un altro club, come nella NBA."""
    suo = g.pareggio is None or g.pareggio[0] == s.numero
    return 1 if suo else min(ct.FOGLIO_MINIMO, ct.durata_massima(g.eta_effettiva))


def sotto_qualificante(s, g):
    """LEG295: l'offerta dell'utente al suo restricted vale, in media, meno della qualificante: se resta con lui il giocatore
    firma quella, per una stagione."""
    return (g.pareggio is not None and g.pareggio[0] == s.numero and g.id in s.offerte
            and media_offerta(s, g) < g.pareggio[1] - EPS)


def offerta_utente(stato, g, modo, valore_tetto, rich):
    """LEG088: l'offerta che l'utente ha fatto al giocatore (Squadra.offerte), se è ancora possibile: nel tetto conta la
    prima stagione, per il giocatore la media (LEG236) delle stagioni che firmerebbe davvero: sotto l'85% della richiesta
    rich ne firma una (LEG181), e gli aumenti delle altre non li vede."""
    s, ultima = stato.s, stato.s.ultime.get(g.id, "")
    offerta = s.offerte.get(g.id)
    if offerta is None or ostacolo_offerta(g, s, offerta, modo, valore_tetto) is not None:
        return None
    offerta = min(offerta, ct.massimo(g.eta, valore_tetto))
    ecc = eccezione_estate(g, s, modo, offerta)
    if modo == ct.NBA and ecc == ct.MEDIO and offerta <= ct.minimo(valore_tetto) + EPS:
        ecc = None   # al minimo l'eccezione non si consuma: con i tetti rigidi invece serve anche lì
    _, titolare, margine = ruolo_promesso(stato, g, club.stima_attuale(s, g, stato.rnd))
    sopra = s.monte() + offerta > valore_tetto + EPS
    anni, variazione = s.durate.get(g.id, ct.durata(g.eta_effettiva)), s.forme.get(g.id, 0.0)
    firmati = ct.durata_firmata(anni, ct.media(offerta, anni, variazione), rich, ct.minimo(valore_tetto))
    medio = ct.media(offerta, firmati, variazione)
    return (medio, titolare, margine, None, (ecc or ct.AL_MINIMO) if sopra else None,
            ultima if firmati > 1 and offerta > ct.minimo(valore_tetto) + EPS else "")


def offerta_qualificante(stato, g, modo, valore_tetto):
    """LEG284: quella che il club di prima ha fatto al suo restricted vale per tutto il mercato, se c'è posto in rosa e se
    entra nelle regole (con NBA leggero anche sopra il tetto). Come le altre offerte: (stipendio, titolare, margine,
    tagliato, eccezione), o None."""
    s, quanto = stato.s, g.pareggio[1]
    monte = s.monte() + stato.soldi
    if (len(s.rosa) + stato.posti >= s.posti or s.mercato_fermo and quanto > ct.minimo(valore_tetto) + EPS
            or not ct.firma_ammessa(modo, valore_tetto, monte, quanto, ct.QUALIFICANTE)
            or not s.utente and (s.conta(g.ruolo) >= c.MASSIMI[g.ruolo]
                                 or not regge_tassa(s, modo, valore_tetto, monte, monte + quanto))):
        return None
    _, titolare, margine = ruolo_promesso(stato, g, club.stima_attuale(s, g, stato.rnd))
    return quanto, titolare, margine, None, ct.QUALIFICANTE


@dataclass
class Foglio:
    """LEG285: l'offerta di un altro club che un restricted dell'utente ha scelto: aspetta che l'utente la pareggi o no."""
    giorno: int
    id: str
    offerta: object      # Offerta
    contratto: object    # quello che firma, con l'altro club o con il suo
    richiesta: float


@dataclass
class Mercato:
    """DEC90, LEG207: il mercato degli svincolati di un'estate, in GIORNI_MERCATO giornate."""
    seme: object                                     # del caso di ogni giocatore: ambizione e gusti (LEG208)
    giorno: int = 0                                  # giornate finite
    firme: list = field(default_factory=list)        # (giorno, id, club, stipendio, stagioni)
    interesse: dict = field(default_factory=dict)    # id → club del computer che adesso gli farebbero un'offerta,
                                                     #  compresi quelli che prima aspettano un altro
    tagli: dict = field(default_factory=dict)        # numero → riserve tagliate per far posto (LEG089)
    tenuti: dict = field(default_factory=dict)       # numero → (posto in fila del giocatore, stipendio, taglio,
                                                     #  eccezione) che il club ha messo da parte nell'ultima giornata
    risposte: dict = field(default_factory=dict)     # id → la risposta all'offerta dell'utente dopo l'ultima giornata
    attesa: float | None = None                      # quanto piacciono di solito, quest'estate, le offerte migliori
    protetti: tuple = ()                             # id delle prime scelte dell'estate: il computer non le taglia
    fogli: list = field(default_factory=list)        # Foglio: le offerte che l'utente deve decidere se pareggiare
    pareggi: list = field(default_factory=list)      # (giorno, id, club che offriva, club di prima, pareggiata)
    riservati: dict = field(default_factory=dict)    # numero → [(id, offerta qualificante)] dei restricted ancora liberi

    @property
    def finito(self):
        return self.giorno >= GIORNI_MERCATO


class Offerta(NamedTuple):
    """L'offerta di un club a uno svincolato, con quanto gli piace (LEG088). stipendio: la media delle stagioni."""
    utilita: float
    numero: int
    squadra: object
    stipendio: float
    taglio: object
    eccezione: str | None
    titolare: bool
    ultima: str = ""     # chi decide l'ultima stagione (LEG281)


def caso_giocatore(m, g, squadre):
    """LEG208: l'ambizione dello svincolato (quanto alza o abbassa quello che vuole per firmare subito) e quanto gli
    piace ogni club: restano gli stessi per tutto il mercato."""
    caso = random.Random(f"{m.seme}|{g.id}")
    return caso.gauss(0, RUMORE), {s.numero: caso.gauss(0, RUMORE) for s in sorted(squadre, key=lambda s: s.numero)}


def soglia_firma(m, giorno, ambizione):
    """LEG208: l'utilità che la migliore offerta deve avere perché il giocatore firmi nella giornata «giorno»: parte da
    quanto offrono i club quest'estate (se hanno pochi soldi tutti chiedono meno), scende ogni giorno, e nell'ultima
    firma comunque."""
    return -math.inf if giorno >= GIORNI_MERCATO else m.attesa + SOGLIE_FIRMA[giorno - 1] + ambizione


def stati_club(squadre, rnd, protetti=()):
    """Quello che ogni club sa di sé (per numero) e la forza media della lega. protetti: chi il computer non taglia."""
    stati = {s.numero: _Club(s, rnd, protetti=protetti) for s in squadre}
    return stati, statistics.fmean(x.forza for x in stati.values())


def raccogli_offerte(g, squadre, stati, media, gusti, modo, valore_tetto, rich, tagli, conteggi=None, dado=None):
    """LEG088: le offerte che lo svincolato avrebbe adesso, una per club che gliela fa; non chi lo ha tagliato (LEG268).
    Il club di un restricted gli fa almeno l'offerta qualificante (LEG284); quelle degli altri che finirebbero in un
    contratto di una stagione non valgono (LEG295). dado: dado_ultima, per le opzioni nelle
    offerte del computer (LEG283); None = nessuna."""
    senza_tetto, basso = math.isinf(valore_tetto), ct.minimo(valore_tetto)
    anni = ct.durata(g.eta_effettiva)
    offerte = []
    for s in squadre:
        if club.ha_tagliato(s, g):
            continue
        stato = stati[s.numero]
        o = (offerta_utente(stato, g, modo, valore_tetto, rich) if s.utente
             else offerta_computer(stato, g, rich, modo, valore_tetto, tagli))
        if g.pareggio is not None and g.pareggio[0] == s.numero and (o is None or o[0] < g.pareggio[1] - EPS):
            o = offerta_qualificante(stato, g, modo, valore_tetto) or o
        if o is None:
            continue
        stipendio, titolare, margine, taglio, ecc = o[:5]
        if ct.durata_firmata(s.durate.get(g.id, anni) if s.utente else anni, stipendio, rich, basso) < foglio_minimo(g, s):
            continue
        ultima = (o[5] if len(o) > 5 else "" if ecc == ct.QUALIFICANTE
                  else ultima_computer(dado, stipendio, ct.durata_firmata(anni, stipendio, rich, basso), valore_tetto))
        fedele = um.fedelta(g.umore) if g.ex_squadra == s.numero else 0.0   # DEC45, LEG153
        if fedele is None:
            if conteggi is not None:
                conteggi["non_tornano"] = conteggi.get("non_tornano", 0) + 1
            continue
        offerte.append(Offerta(preferenza(ct.gradito(stipendio, ultima), rich, titolare, margine, fedele,
                                          stato.forza - media, gusti[s.numero], senza_tetto),
                               s.numero, s, stipendio, taglio, ecc, titolare, ultima))
    return offerte


def in_fila(g):
    """LEG088: l'ordine in cui i club guardano gli svincolati: dal migliore per stima pubblica."""
    return -club.stima_pubblica(g), g.id


def candidati_mercato(squadre, liberi):
    """LEG088: chi guardano i club, dal migliore per stima pubblica: i 150 migliori, più quelli a cui l'utente ha fatto
    un'offerta, gli invitati alla Summer League (LEG202) e i restricted (LEG284)."""
    ordine = sorted(liberi, key=in_fila)
    scelti = {gid for s in squadre if s.utente for gid in s.offerte}
    return ordine[:CONSIDERATI] + [g for g in ordine[CONSIDERATI:] if g.id in scelti or g.prelazione is not None
                                   or g.pareggio is not None]


def tieni_posti(m, stati, liberi):
    """LEG285: ogni club del computer tiene un posto e l'offerta qualificante per i suoi restricted ancora liberi, e chi ha
    fatto a un restricted dell'utente l'offerta che lui ha scelto tiene tutto finché l'utente non decide."""
    m.riservati = {}
    for g in liberi:
        if g.pareggio is not None and not stati[g.pareggio[0]].s.utente:
            m.riservati.setdefault(g.pareggio[0], []).append((g.id, g.pareggio[1]))
            stati[g.pareggio[0]].tieni(g.pareggio[1], None)
    for x in m.fogli:
        stati[x.offerta.numero].tieni(x.contratto.stipendio, x.offerta.taglio, x.offerta.eccezione)


def suo_restricted(g, stati):
    """LEG285: quello che sa di sé il club del computer che può pareggiare per g; None se non c'è."""
    stato = stati[g.pareggio[0]] if g.pareggio is not None else None
    return stato if stato is not None and not stato.s.utente else None


def sondaggio(m, squadre, liberi, modo, valore_tetto, rif, rnd):
    """LEG207: all'apertura e dopo ogni giornata, quanti club del computer farebbero un'offerta a ogni svincolato, con
    lo spazio e i posti che hanno e senza contare chi stanno aspettando. All'apertura anche quanto piacciono di solito
    le offerte migliori (l'attesa: la mediana sui primi 3 giocatori per club)."""
    m.interesse = {}
    stati, media = stati_club(squadre, rnd, m.protetti)
    tieni_posti(m, stati, liberi)
    in_sospeso = {x.id for x in m.fogli}
    gusti, migliori = {s.numero: 0.0 for s in squadre}, []
    for i, g in enumerate(candidati_mercato(squadre, liberi)):
        if g.id in in_sospeso:
            continue
        rich, casa = richiesta(g, rif, valore_tetto), suo_restricted(g, stati)
        if casa is not None:
            casa.lascia(g.pareggio[1])
        offerte = [x for x in raccogli_offerte(g, squadre, stati, media, gusti, modo, valore_tetto, rich, m.tagli)
                   if not x.squadra.utente]
        if casa is not None:
            casa.tieni(g.pareggio[1], None)
        m.interesse[g.id] = len(offerte)
        if offerte and i < ATTESA_PER_CLUB * len(squadre):
            migliori.append(max(x.utilita for x in offerte))
    if m.attesa is None:
        m.attesa = statistics.median(migliori) if migliori else 0.0


def giornata_mercato(m, squadre, liberi, modo, valore_tetto, rif, rnd, conteggi):
    """LEG207: una giornata del mercato. Dal migliore, ogni svincolato riceve le offerte dei club, con lo spazio e i
    posti di adesso, e firma la preferita se arriva a quello che vuole oggi (soglia_firma); altrimenti aspetta, e per
    oggi il club del computer che preferisce gli tiene posto e stipendio davanti ai più deboli di lui. Fino alla
    penultima giornata i club non guardano chi non interessa a nessuno. Alla fine si rifà il sondaggio. Chi firma sotto la richiesta
    lo fa per una stagione (LEG181). Se un restricted sceglie un altro club, il suo club può pareggiare (LEG285): quello
    del computer decide subito, l'utente dopo la giornata (m.fogli). A un restricted senza offerte, nemmeno la qualificante
    del suo club del computer, quella viene ritirata: è uno svincolato come gli altri (LEG303). Restituisce i nuovi
    svincolati: chi resta e i tagliati."""
    if m.attesa is None:
        sondaggio(m, squadre, liberi, modo, valore_tetto, rif, rnd)
    giorno = m.giorno + 1
    m.tenuti = {}
    stati, media = stati_club(squadre, rnd, m.protetti)
    tieni_posti(m, stati, liberi)
    firmati, tagliati = set(), []
    for g in candidati_mercato(squadre, liberi):
        cercato = (g.prelazione is not None or g.pareggio is not None
                   or any(s.utente and g.id in s.offerte for s in squadre))
        if giorno < GIORNI_MERCATO and not cercato and not m.interesse.get(g.id, 1):
            continue
        rich = richiesta(g, rif, valore_tetto)
        ambizione, gusti = caso_giocatore(m, g, squadre)
        casa = suo_restricted(g, stati)
        if casa is not None:
            casa.lascia(g.pareggio[1])
        offerte = raccogli_offerte(g, squadre, stati, media, gusti, modo, valore_tetto, rich, m.tagli,
                                   conteggi if giorno == 1 else None, dado_ultima(m.seme, g))
        if not offerte and casa is not None:   # LEG303: il suo club non può mantenere l'offerta e la ritira
            g.pareggio = casa = None
            conteggi["qualificanti_ritirate"] = conteggi.get("qualificanti_ritirate", 0) + 1
            offerte = raccogli_offerte(g, squadre, stati, media, gusti, modo, valore_tetto, rich, m.tagli, None,
                                       dado_ultima(m.seme, g))
        if not offerte:
            if casa is not None:
                casa.tieni(g.pareggio[1], None)
            continue
        scelta = max(offerte, key=lambda x: (x.utilita, -x.numero))
        if scelta.utilita < soglia_firma(m, giorno, ambizione):
            sue = [x for x in offerte if not x.squadra.utente]
            preferito = None
            if sue:   # chi aspetta trova ancora il posto nel club che preferisce, se non arriva uno più forte
                x = max(sue, key=lambda x: (x.utilita, -x.numero))
                preferito = stati[x.numero]
                preferito.tieni(x.stipendio, x.taglio, x.eccezione)
                m.tenuti.setdefault(x.numero, []).append((in_fila(g), x.stipendio, x.taglio, x.eccezione))
            if casa is not None and preferito is not casa:
                casa.tieni(g.pareggio[1], None)
            continue
        pari = pareggia(g, offerte, scelta, modo, valore_tetto)
        if pari is not None:
            scelta = pari
            conteggi["prelazioni_summer"] = conteggi.get("prelazioni_summer", 0) + 1
        k = contratto_scelto(g, scelta, rich, modo, valore_tetto)
        if g.pareggio is not None and scelta.numero != g.pareggio[0]:   # LEG285
            conteggi["fogli"] = conteggi.get("fogli", 0) + 1
            if casa is None:   # il suo club è quello dell'utente: decide lui
                m.fogli.append(Foglio(giorno, g.id, scelta, k, rich))
                stati[scelta.numero].tieni(k.stipendio, scelta.taglio, scelta.eccezione)
                continue
            sua = pareggia_restricted(g, casa, k, rich, modo, valore_tetto, m.tagli)
            m.pareggi.append((giorno, g.id, scelta.numero, casa.s.numero, sua is not None))
            if sua is not None:
                scelta, k = sua, dataclasses.replace(k, bird=sua.eccezione == ct.BIRD)
                conteggi["pareggi"] = conteggi.get("pareggi", 0) + 1
        s = scelta.squadra
        tagliati += concludi(m, giorno, squadre, g, scelta, k, rich, conteggi)
        firmati.add(g.id)
        stati[s.numero].aggiorna()
    m.giorno = giorno
    liberi = [g for g in liberi if g.id not in firmati] + tagliati
    if m.finito:
        for s in squadre:
            for scelte in (s.offerte, s.durate, s.forme, s.ultime):
                scelte.clear()
    else:
        sondaggio(m, squadre, liberi, modo, valore_tetto, rif, rnd)
    return liberi


def contratto_scelto(g, x, rich, modo, valore_tetto):
    """Il contratto che lo svincolato firma se sceglie l'offerta x. DEC41, LEG236, LEG281: l'utente sceglie durata,
    variazione e opzione delle sue; LEG181: sotto la richiesta si firma per una stagione, come con l'offerta qualificante
    (LEG284)."""
    s, basso = x.squadra, ct.minimo(valore_tetto)
    if x.eccezione == ct.QUALIFICANTE:
        return ct.nuovo(x.stipendio, 1, minimo=x.stipendio <= basso + EPS, qualificante=True)
    anni = ct.durata_firmata(s.durate.get(g.id, ct.durata(g.eta_effettiva)), x.stipendio, rich, basso)
    if s.utente:
        primo = min(s.offerte[g.id], ct.massimo(g.eta, valore_tetto))
        return ct.nuovo(primo, anni, s.forme.get(g.id, 0.0), x.ultima, bird=x.eccezione == ct.BIRD,
                        minimo=primo <= basso + EPS)
    monte = s.monte() - (club.risparmio(s, x.taglio) if x.taglio is not None else 0.0)
    k = forma(g, s, x.stipendio, anni, modo, valore_tetto, monte, x.eccezione, x.ultima)
    k.bird = x.eccezione == ct.BIRD
    return k


def concludi(m, giorno, squadre, g, x, k, rich, conteggi):
    """LEG207: lo svincolato firma il contratto k con il club dell'offerta x, che se serve taglia una riserva. Restituisce i
    tagliati."""
    s, tagliati = x.squadra, []
    if x.taglio is not None:
        tagliati.append(club.taglia(s, x.taglio))
        m.tagli[s.numero] = m.tagli.get(s.numero, 0) + 1
        conteggi["tagli_mercato"] = conteggi.get("tagli_mercato", 0) + 1
    for chiave, vero in (("firme_mercato", True), (f"firme_giorno_{giorno}", True),
                         ("ritorni", g.ex_squadra == s.numero), ("firme_bird", x.eccezione == ct.BIRD),
                         ("firme_minimo", x.eccezione == ct.AL_MINIMO), ("firme_medio", x.eccezione == ct.MEDIO),
                         ("firme_qualificanti", k.qualificante), ("firme_opzione", bool(k.ultima)),
                         ("firme_brevi", x.stipendio < ct.QUOTA_RICHIESTA * rich - EPS)):
        conteggi[chiave] = conteggi.get(chiave, 0) + vero
    s.eccezione_usata |= x.eccezione == ct.MEDIO   # LEG248: una per estate
    firma(g, s, k)
    m.firme.append((giorno, g.id, s.numero, k.stipendio, k.durata))
    m.interesse.pop(g.id, None)
    m.risposte.pop(g.id, None)
    for u in squadre:   # le offerte dell'utente a chi ha firmato non servono più
        for scelte in (u.offerte, u.durate, u.forme, u.ultime):
            scelte.pop(g.id, None)
    return tagliati


def ostacolo_pareggio(g, s, k, modo, valore_tetto):
    """LEG285: che cosa impedisce al club s di pareggiare per il suo restricted il contratto k: «rosa» piena, «conti» in rosso
    con il mercato bloccato, «tetto» o None. Sopra il tetto valgono le eccezioni di LEG295."""
    if len(s.rosa) >= s.posti:
        return "rosa"
    if s.mercato_fermo and k.stipendio > ct.minimo(valore_tetto) + EPS:
        return "conti"
    ecc = eccezione_estate(g, s, modo, k.stipendio)
    return None if ct.firma_ammessa(modo, valore_tetto, s.monte(), k.stipendio, ecc) else "tetto"


def pareggia_restricted(g, stato, k, rich, modo, valore_tetto, tagli):
    """LEG285: il club del computer pareggia l'offerta che il suo restricted ha scelto? Sì se lo stipendio medio non supera del
    30% la richiesta, o del 10% se non sarebbe titolare, se entra nelle regole del tetto, se regge la tassa e se ha
    posto o una riserva da tagliare. Restituisce la sua Offerta, con lo stesso stipendio, o None."""
    s = stato.s
    v = club.stima_attuale(s, g, stato.rnd)
    titolare = ruolo_promesso(stato, g, v)[1]
    medio, monte, taglio = ct.media(k.stipendio, k.durata, k.variazione), s.monte() + stato.soldi, None
    if medio > rich * PAREGGIA_FINO[titolare] + EPS or s.mercato_fermo and k.stipendio > ct.minimo(valore_tetto) + EPS:
        return None
    if len(s.rosa) + stato.posti >= s.posti:
        taglio = da_tagliare(stato, g, v, monte, None, tagli)
        if taglio is None:
            return None
        monte -= club.risparmio(s, taglio)
    ecc = eccezione_estate(g, s, modo, k.stipendio, not stato.medio)
    if not (ct.firma_ammessa(modo, valore_tetto, monte, k.stipendio, ecc)
            and regge_tassa(s, modo, valore_tetto, monte, monte + k.stipendio)):
        return None
    sopra = monte + k.stipendio > valore_tetto + EPS
    return Offerta(0.0, s.numero, s, medio, taglio, ecc if sopra else None, titolare, k.ultima)


def rispondi_foglio(m, squadre, liberi, foglio, si, modo, valore_tetto, conteggi):
    """LEG285: l'utente pareggia l'offerta che il suo restricted ha scelto, o lo lascia andare. Solleva ValueError se non può
    pareggiare. Restituisce i nuovi svincolati."""
    g = next(g for g in liberi if g.id == foglio.id)
    x, k = foglio.offerta, foglio.contratto
    casa = next(s for s in squadre if s.numero == g.pareggio[0])
    if si:
        ostacolo = ostacolo_pareggio(g, casa, k, modo, valore_tetto)
        if ostacolo is not None:
            raise ValueError(PERCHE_NON_PAREGGIA[ostacolo])
        sopra = casa.monte() + k.stipendio > valore_tetto + EPS
        ecc = eccezione_estate(g, casa, modo, k.stipendio) if sopra else None
        k = dataclasses.replace(k, bird=ecc == ct.BIRD)
        x = x._replace(numero=casa.numero, squadra=casa, taglio=None, eccezione=ecc)
        conteggi["pareggi"] = conteggi.get("pareggi", 0) + 1
    m.pareggi.append((foglio.giorno, g.id, foglio.offerta.numero, casa.numero, si))
    m.fogli.remove(foglio)
    tagliati = concludi(m, foglio.giorno, squadre, g, x, k, foglio.richiesta, conteggi)
    return [y for y in liberi if y is not g] + tagliati


def conviene_pareggiare(g, s, foglio, modo, valore_tetto, rnd):
    """LEG285: quando l'utente non decide (il mercato va avanti da solo) si pareggia come farebbe il computer, ma senza
    tagliare nessuno."""
    k = foglio.contratto
    return (ostacolo_pareggio(g, s, k, modo, valore_tetto) is None
            and pareggia_restricted(g, _Club(s, rnd), k, foglio.richiesta, modo, valore_tetto, {}) is not None)


def nuovo_mercato(rnd):
    return Mercato(rnd.getrandbits(32))


def svincolati(squadre, liberi, modo, valore_tetto, rif, rnd, conteggi, m=None):
    """LEG207: tutto il mercato, o le giornate che restano di quello già aperto (m). Restituisce i nuovi svincolati."""
    m = nuovo_mercato(rnd) if m is None else m
    while not m.finito:
        liberi = giornata_mercato(m, squadre, liberi, modo, valore_tetto, rif, rnd, conteggi)
    return liberi


def pareggia(g, offerte, scelta, modo, valore_tetto):
    """LEG202: la prelazione del club che ha invitato lo svincolato alla Summer League: se gli ha fatto un'offerta e il
    giocatore ne ha scelta un'altra, il club del computer la pareggia quando entra nelle regole del tetto e nella tassa;
    quella dell'utente vince se lo stipendio è almeno lo stesso. Restituisce l'Offerta che vince al suo posto, o
    None."""
    sua = next((x for x in offerte if x.numero == g.prelazione), None)
    if sua is None or sua is scelta:
        return None
    if sua.stipendio >= scelta.stipendio - EPS:
        return sua
    s = sua.squadra
    if s.utente:
        return None
    monte = s.monte() - (club.risparmio(s, sua.taglio) if sua.taglio is not None else 0.0)
    if not (ct.firma_ammessa(modo, valore_tetto, monte, scelta.stipendio, sua.eccezione)
            and not (s.mercato_fermo and scelta.stipendio > ct.minimo(valore_tetto) + EPS)
            and regge_tassa(s, modo, valore_tetto, monte, monte + scelta.stipendio)):
        return None
    return sua._replace(stipendio=scelta.stipendio, ultima=scelta.ultima)


def posto_in_coda(liberi, g, offerte_utente):
    """LEG088, LEG169: il posto di g nella sessione degli svincolati (da 1): prima i 150 migliori per stima pubblica,
    poi, nello stesso ordine, quelli più in basso a cui l'utente ha fatto un'offerta, che un club ha invitato alla
    Summer League (LEG202) o restricted (LEG284); None se la sessione non lo guarda."""
    guardato = lambda x: x.id in offerte_utente or x.prelazione is not None or x.pareggio is not None
    chiave = in_fila(g)
    prima = [x for x in liberi if in_fila(x) < chiave]
    if len(prima) < CONSIDERATI:
        return len(prima) + 1
    if not guardato(g):
        return None
    ordine = sorted(prima, key=in_fila)
    return CONSIDERATI + sum(1 for x in ordine[CONSIDERATI:] if guardato(x)) + 1


def offerte_di_oggi(squadre, g, modo, valore_tetto, rif, rnd, m=None, quadro=None):
    """LEG169 (DEC68), LEG208: le offerte che lo svincolato g avrebbe se toccasse a lui adesso, con le rose e il monte
    di oggi: per ogni club che gliela fa (quella del computer, o quella che l'utente gli ha fatto se è ancora possibile)
    stipendio, stagioni, il ruolo che avrebbe secondo le stime del club (titolare, in rotazione o riserva), se il club
    taglierebbe qualcuno per fargli posto e quanto gli piace; dalla preferita, o da quella di chi ha la prelazione se la
    pareggia (LEG202). quadro: stati_club già calcolato. Non firma e non taglia nessuno; le stime che i club estraggono
    qui per la prima volta le tiene da parte chi chiama (le letture non cambiano la carriera, DEC32)."""
    stati, media = quadro or stati_club(squadre, rnd, m.protetti if m is not None else ())
    for numero, stato in stati.items():   # quello che i club tengono per chi viene prima di lui (LEG207)
        stato.libera_tenuti()
        for gid, quanto in (m.riservati.get(numero, ()) if m is not None else ()):   # LEG285
            if gid != g.id:
                stato.tieni(quanto, None)
        for fila, *tenuto in (m.tenuti.get(numero, ()) if m is not None else ()):
            if fila < in_fila(g):
                stato.tieni(*tenuto)
    rich = richiesta(g, rif, valore_tetto)
    gusti = caso_giocatore(m, g, squadre)[1] if m is not None else {s.numero: 0.0 for s in squadre}
    offerte = raccogli_offerte(g, squadre, stati, media, gusti, modo, valore_tetto, rich, m.tagli if m else {},
                               dado=dado_ultima(m.seme, g) if m is not None else None)
    offerte.sort(key=lambda x: (-x.utilita, x.numero))   # a parità vince il numero più basso, come nel mercato
    pari = pareggia(g, offerte, offerte[0], modo, valore_tetto) if offerte else None
    if pari is not None:
        offerte = [pari] + [x for x in offerte if x.numero != pari.numero]
    esito = []
    for x in offerte:
        s = x.squadra
        entra = ruolo_promesso(stati[s.numero], g, club.stima_attuale(s, g, rnd))[0]
        anni = s.durate.get(g.id, ct.durata(g.eta_effettiva)) if s.utente else ct.durata(g.eta_effettiva)
        qualificante = x.eccezione == ct.QUALIFICANTE
        esito.append({"squadra": s, "stipendio": x.stipendio, "ultima": x.ultima, "qualificante": qualificante,
                      "anni": 1 if qualificante else ct.durata_firmata(anni, x.stipendio, rich, ct.minimo(valore_tetto)),
                      "ruolo": "titolare" if x.titolare else "rotazione" if entra else "riserva",
                      "taglio": x.taglio, "ecc": x.eccezione, "ex": g.ex_squadra == s.numero, "prelazione": x is pari,
                      "utilita": x.utilita})
    return esito


def per_firmare(m, g, s, squadre, offerte, modo, valore_tetto, rif, rnd, quadro):
    """LEG208: che cosa chiede lo svincolato al club s per firmare nella prossima giornata: lo stipendio con cui la sua
    offerta arriverebbe alla soglia di quel giorno e supererebbe quelle degli altri club di oggi. Restituisce lo
    stipendio medio senza opzioni (con un'opzione cambia: contratti.chiesto), o None se i soldi non bastano, perché ne
    vuole più del massimo anche se l'ultima stagione la decide lui. offerte: quelle di offerte_di_oggi."""
    stati, media = quadro
    rich, massimo = richiesta(g, rif, valore_tetto), ct.massimo(g.eta, valore_tetto)
    ambizione, gusti = caso_giocatore(m, g, squadre)
    fedele = um.fedelta(g.umore) if g.ex_squadra == s.numero else 0.0
    if fedele is None:
        return None
    _, titolare, margine = ruolo_promesso(stati[s.numero], g, club.stima_attuale(s, g, rnd))
    resto = preferenza(rich, rich, titolare, margine, fedele, stati[s.numero].forza - media, gusti[s.numero])
    serve = max([soglia_firma(m, m.giorno + 1, ambizione)]
                + [x["utilita"] + SUPERA for x in offerte if x["squadra"] is not s])
    if serve == -math.inf and foglio_minimo(g, s) == 1:
        return ct.minimo(valore_tetto)
    chiede = rich * math.exp((serve - resto) / PESO_SOLDI)
    if foglio_minimo(g, s) > 1:   # LEG295: sotto l'85% firmerebbe per una stagione
        chiede = max(chiede, ct.QUOTA_RICHIESTA * rich)
    limite = min(massimo, rich * (1 + PREMIO_MASSIMO)) if math.isinf(valore_tetto) else massimo
    if chiede > (limite if math.isinf(valore_tetto) else ct.gradito(limite, ct.GIOCATORE)) + EPS:
        return None
    return max(ct.minimo(valore_tetto), math.ceil(chiede * 100 - EPS) / 100)


def richiesta_stagione(g, rif, rifiuti, valore_tetto):
    """DEC54, LEG160: in stagione lo svincolato chiede lo stipendio di mercato, 5% in più per ogni offerta che ha già
    rifiutato in questa stagione, mai sopra il massimo (LEG180)."""
    chiede = round(richiesta(g, rif, valore_tetto) * (1 + RIALZO_SVINCOLATO * rifiuti), 2)
    return min(chiede, ct.massimo(g.eta, valore_tetto))


def firma_in_stagione(g, s, stipendio, anni, modo, valore_tetto, rif, rifiuti, variazione=0.0, ultima=""):
    """DEC54, LEG160: l'offerta dell'utente a uno svincolato in stagione: se lo stipendio arriva alla richiesta e
    rispetta le regole del tetto (con i diritti Bird se li ha, sopra il tetto con NBA leggero il minimo) firma subito.
    stipendio è quello della prima stagione: per il giocatore conta la media (LEG236), e chi decide l'ultima (LEG281).
    Solleva ValueError se l'offerta non si può fare; restituisce vero se firma, falso se rifiuta."""
    if len(s.rosa) >= s.posti:
        raise ValueError(f"La rosa è già di {len(s.rosa)} giocatori: taglia qualcuno per fargli posto")
    ecc = eccezione(g, s)
    if s.mercato_fermo and stipendio > ct.minimo(valore_tetto) + EPS:
        raise ValueError("Hai i conti in rosso e il mercato bloccato: puoi offrire solo il minimo")
    if not ct.firma_ammessa(modo, valore_tetto, s.monte(), stipendio, ecc):
        raise ValueError("Lo stipendio non entra nelle regole del tetto ingaggi" +
                         (": sopra il tetto puoi offrire solo il minimo" if modo == ct.NBA and ecc is None else ""))
    chiede, basso = richiesta_stagione(g, rif, rifiuti, valore_tetto), ct.minimo(valore_tetto)
    medio = ct.media(stipendio, anni, variazione)
    if ct.gradito(medio, ultima) < chiede - EPS:
        return False
    anni = ct.durata_firmata(anni, medio, chiede, basso)   # LEG181: al minimo al massimo 2 stagioni
    sopra = s.monte() + stipendio > valore_tetto + EPS
    firma(g, s, ct.nuovo(round(stipendio, 2), anni, variazione, ultima, bird=sopra and ecc == ct.BIRD,
                         minimo=stipendio <= basso + EPS))
    return True


def firma_per_infortunio(s, assenti, liberi, modo, valore_tetto, rif, rnd, protetti=(), scarto=SCARTO_TAGLIO,
                         davvero=False):
    """DEC54, LEG161: in stagione un club del computer con giocatori della rotazione fuori a lungo («assenti») cerca
    tra i 40 svincolati migliori per stima pubblica chi entrerebbe nella sua rotazione senza di loro: gli offre quello
    che offrirebbe d'estate (LEG088, con il taglio di una riserva se la rosa è piena) e, se l'offerta arriva alla
    richiesta, firma il migliore secondo le sue stime per una stagione. Senza assenti cerca chi entrerebbe nella
    rotazione di sempre (LEG309); protetti: gli id di chi non si taglia, scarto: quanto deve valere in più del tagliato,
    davvero: deve entrare anche nella rotazione vera, non solo in quella che farebbe il club. Restituisce (giocatore,
    stipendio, tagliato) o None."""
    stato = _Club(s, rnd, assenti, protetti, scarto)
    candidati = sorted(liberi, key=lambda g: (-club.stima_pubblica(g), g.id))[:CONSIDERATI_STAGIONE]
    migliore = None
    for g in candidati:
        if club.ha_tagliato(s, g):   # LEG268
            continue
        if g.ex_squadra == s.numero and um.fedelta(g.umore) is None:   # LEG153: non torna da chi ha lasciato scontento
            continue
        v = club.stima_attuale(s, g, rnd)
        if migliore is not None and v <= migliore[0]:
            continue
        rich = richiesta(g, rif, valore_tetto)
        o = offerta_computer(stato, g, rich, modo, valore_tetto, {})
        if o is None or o[0] < rich - EPS or not ruolo_promesso(stato, g, v)[0]:
            continue
        if davvero and g.id not in club.in_rotazione(c.rotazione(s.rosa + [g], lambda x: x.valore)):
            continue
        migliore = (v, g, o)
    if migliore is None:
        return None
    _, g, (offerta, _, _, taglio, ecc) = migliore
    if taglio is not None:
        club.taglia(s, taglio)
    firma(g, s, ct.nuovo(offerta, 1, bird=ecc == ct.BIRD, minimo=offerta <= ct.minimo(valore_tetto) + EPS))
    return g, offerta, taglio


def completa_contratti(squadre, valore_tetto=None):
    """LEG089: chi è entrato in rosa per i minimi o per arrivare a 14 firma una stagione al minimo, anche oltre il
    tetto."""
    for s in squadre:
        for g in s.rosa:
            if g.contratto is None:
                if g.ex_squadra != s.numero:
                    g.stagioni_club = 0
                g.contratto = ct.nuovo(ct.minimo(valore_tetto), 1, minimo=True)
                g.ex_squadra = None


def paga_giovane(valore_tetto):
    """LEG253: quanto costa per una stagione chi occupa un posto per i giovani."""
    return round(PAGA_GIOVANE * ct.minimo(valore_tetto), 2)


def problema_giovane(g, s, rif, valore_tetto):
    """LEG253: perché lo svincolato g non può occupare un posto per i giovani del club s; None se può. Accetta chi ha fino a
    23 anni e sul mercato chiederebbe solo il minimo."""
    if not s.limiti.due_vie:
        return "La lega non ha i posti per i giovani"
    if g.squadra is not None or g.ritirato:
        return "Non è svincolato"
    if g.eta > ETA_GIOVANE:
        return f"Ha più di {ETA_GIOVANE} anni"
    if len(s.giovani) >= s.limiti.due_vie:
        return f"I {s.limiti.due_vie} posti per i giovani sono occupati"
    if richiesta(g, rif, valore_tetto) > ct.minimo(valore_tetto) + EPS:
        return "Vale più del minimo: vuole un posto in rosa"
    if club.ha_tagliato(s, g):   # LEG268
        return NON_SI_RIPRENDE
    if g.ex_squadra == s.numero and um.rifiuta(g.umore):
        return "È troppo scontento per tornare da voi"
    return None


def firma_giovane(g, s, valore_tetto):
    """LEG253: occupa un posto per i giovani per questa stagione: è del club, ma fuori da rosa e monte ingaggi."""
    if g.ex_squadra != s.numero:
        g.stagioni_club = 0
        um.nuovo_club(g)
    paga = paga_giovane(valore_tetto)
    g.squadra, g.ex_squadra, g.somma_dal = s.numero, None, None
    g.contratto = ct.Contratto(stipendio=paga, durata=1, anni=1, minimo=True, giovane=True)
    s.giovani.append(g)
    cs.muovi(s, -paga, cs.GIOVANI)


def libera_giovane(g, s):
    """LEG253: lascia il posto per i giovani e torna svincolato, senza lasciare niente nel monte."""
    s.giovani.remove(g)
    libera(g)
    return g


def promuovi(g, s, modo, valore_tetto):
    """LEG253: dal posto per i giovani alla rosa, con un contratto al minimo fino a fine stagione. Solleva ValueError se non
    si può."""
    if g not in s.giovani:
        raise ValueError(f"{g.nome} non occupa un posto per i giovani")
    contratto, di_fila, umore = g.contratto, g.stagioni_club, g.umore
    posto = s.giovani.index(g)
    libera_giovane(g, s)
    try:
        firma_minimo(g, s, modo, valore_tetto)
    except ValueError:
        s.giovani.insert(posto, g)
        g.squadra, g.contratto = s.numero, contratto
        raise
    g.stagioni_club, g.umore = di_fila, umore   # è sempre lo stesso club


def firma_minimo(g, s, modo, valore_tetto):
    """LEG089: l'utente firma uno svincolato per una stagione al minimo: con NBA leggero sempre, con i tetti rigidi se
    entra nel tetto o se serve a un minimo di ruolo. Solleva ValueError se non si può."""
    if g.squadra is not None:
        raise ValueError(f"{g.nome} non è svincolato")
    if len(s.rosa) >= s.posti:
        raise ValueError(f"La rosa è già di {len(s.rosa)} giocatori")
    serve = s.conta(g.ruolo) < c.MINIMI[g.ruolo] or len(s.rosa) < c.ROSA_MINIMA
    eccezione_ = ct.COMPLETAMENTO if serve else None
    basso = ct.minimo(valore_tetto)
    if not ct.firma_ammessa(modo, valore_tetto, s.monte(), basso, eccezione_):
        raise ValueError("Il minimo non entra nel tetto ingaggi")
    firma(g, s, ct.nuovo(basso, 1, minimo=True))

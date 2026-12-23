"""Contratti dei giocatori, tetto ingaggi, scadenze, rinnovi anticipati e mercato degli svincolati (SPECIFICA,
sezione 4, «Contratti, tetto ingaggi e cassa»; LEG083-LEG089). Ripreso da mercato.py del calcio.

Le regole del tetto sono in contratti.py (un solo controllo, con diritti Bird, minimo e scelte del draft); la cassa
in cassa.py. Il riferimento degli stipendi RIF (la forza media delle rotazioni) e il tetto stanno nel contesto della
lega e arrivano come parametri. I club del computer giudicano i giocatori con le proprie stime (club.stima_attuale),
non con il valore vero.

Con NBA leggero un club del computer non firma né rinnova se poi la tassa di lusso della stagione supererebbe quello
che ha in cassa (LEG086): la tassa si paga con la cassa, e nessuno si indebita per un giocatore.
"""
import math
import statistics

import cassa as cs
import club
import contratti as ct
import costanti as c
import umore as um

# LEG087: rinnovi anticipati del computer
ETA_ANTICIPATO = 29
MINUTI_TITOLARE = 24        # titolare: almeno metà dei minuti di riferimento (il quintetto e la prima riserva)
# LEG088: mercato degli svincolati
CONSIDERATI = 150           # gli svincolati migliori per stima pubblica esaminati in ogni sessione
PREMIO_MASSIMO = 0.3        # chi ha molto spazio offre fino al 30% sopra la richiesta
PESO_SOLDI = 3.0            # utilità per ogni unità di logaritmo dello stipendio offerto sulla richiesta
PESO_TITOLARE = 1.0         # sarebbe titolare
PESO_MARGINE = 0.1          # per punto di valore sopra il titolare più debole (fino a 10)
MARGINE_MASSIMO = 10.0
PESO_FEDELTA = 0.5          # il club di prima
PESO_FORZA = 0.2            # per punto di forza del club sopra la media (tarato: con 0,05 il tetto livellava i club)
RUMORE = 0.3
# LEG089: taglio del computer per far posto a uno svincolato
SCARTO_TAGLIO = 5.0         # lo svincolato deve valere almeno tanto più del tagliato, secondo il club
TAGLI_SESSIONE = 1
# DEC54: svincolati in stagione
MANCANO_FIRME = 10          # si firma finché mancano almeno 10 giornate alla fine della regular season
RIALZO_SVINCOLATO = 0.05    # ogni offerta rifiutata alza del 5% la richiesta di quel giocatore fino a fine stagione
FUORI_LUNGO = 15            # il computer cerca un sostituto per chi della rotazione è fuori almeno 15 partite
CONSIDERATI_STAGIONE = 40   # gli svincolati migliori per stima pubblica che il computer esamina in stagione
TURNI_TETTO = 50            # LEG180: ricalcoli del tetto iniziale (ne bastano pochi)
EPS = 1e-9


def valore_atteso(g):
    """LEG083: valore + 0,5·(crescita che manca − declino delle 2 stagioni dopo)."""
    return g.valore + ct.PESO_ATTESO * (g.deficit - g.declino_atteso(ct.STAGIONI_ATTESO))


def richiesta(g, rif, valore_tetto):
    """LEG083, LEG180: stipendio di mercato del giocatore, mai sopra il massimo per la sua età."""
    return min(ct.stipendio_mercato(valore_atteso(g), rif), ct.massimo(g.eta, valore_tetto))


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
    g.contratto, g.ex_squadra = contratto, None


def contratti_iniziali(squadre, modo, rif, rnd):
    """LEG083: dopo il draft iniziale stipendio di mercato e durata casuale da 1 a 4 stagioni (al minimo fino a 2,
    LEG181). Restituisce il tetto: dipende dagli stipendi e il massimo (LEG180) dipende dal tetto, quindi si
    ricalcolano a turno finché il tetto non si muove più."""
    valore_tetto = math.inf
    for _ in range(TURNI_TETTO):
        monti = [sum(richiesta(g, rif, valore_tetto) for g in s.rosa) for s in squadre]
        nuovo = ct.tetto(modo, statistics.fmean(monti))
        fermo = nuovo == valore_tetto or abs(nuovo - valore_tetto) < 0.001
        valore_tetto = nuovo
        if fermo:
            break
    for s in squadre:
        for g in s.rosa:
            stipendio = richiesta(g, rif, valore_tetto)
            anni = ct.durata_firmata(rnd.randint(*ct.DURATA_INIZIALE), stipendio, stipendio)
            g.contratto = ct.Contratto(stipendio=stipendio, durata=anni, anni=anni)
    return calcola_tetto(squadre, modo)


def calcola_tetto(squadre, modo):
    """LEG085: margine del modo × media dei monti ingaggi."""
    return ct.tetto(modo, statistics.fmean(s.monte() for s in squadre))


def inizio_estate(squadre, liberi):
    """Passo 15, prima del tetto: i tagli della stagione finita non pesano più, i contratti hanno una stagione in
    meno; chi è svincolato da una stagione intera non ha più un club di prima. Chi è arrivato con uno scambio nella
    stagione finita si somma di nuovo (LEG170)."""
    for s in squadre:
        s.morto = 0.0
        for g in s.rosa:
            g.somma_dal = None
            if g.contratto is not None:
                g.contratto.passa_stagione()
    for g in liberi:
        libera(g)


def libera(g):
    g.contratto, g.ex_squadra, g.squadra = None, None, None


def nei_piani(g, s):
    """LEG084: il club lo vuole tenere: è tra i primi del suo ruolo per valore atteso (5 guardie, 6 ali, 3 centri)."""
    stessi = sorted((x for x in s.rosa if x.ruolo == g.ruolo), key=lambda x: (-valore_atteso(x), x.id))
    return g in stessi[:c.OBIETTIVO_RUOLI[g.ruolo]]


def regge_tassa(s, modo, valore_tetto, prima, dopo, crediti=0.0):
    """LEG086: un club del computer passa da un monte «prima» a «dopo» solo se la tassa non sale o se la cassa la
    copre in questa stagione e nella prossima: tassa ≤ disponibile e 2·tassa ≤ disponibile + entrata − stipendi di
    tecnico e staff (i contratti durano più di una stagione). crediti: quanti ne entrano (o escono) con l'operazione."""
    tassa = ct.tassa(modo, valore_tetto, dopo)
    if tassa <= ct.tassa(modo, valore_tetto, prima) + EPS:
        return True
    disponibile = cs.disponibile(s) + crediti
    margine = cs.parametri(modo).entrata - cs.stipendi_annui(s)
    return tassa <= disponibile + EPS and 2 * tassa <= disponibile + margine + EPS


def eccezione(g, s):
    return ct.BIRD if bird(g, s) else None


def scadenze(squadre, liberi, modo, valore_tetto, rif, conteggi):
    """LEG084: fine dei contratti. Opzione se il giocatore è nei piani; altrimenti prelazione se esordiente, fino a 24
    anni, nei piani e con il nuovo stipendio che entra nelle regole del tetto (con i diritti Bird). Gli altri diventano
    svincolati, con il club di prima. Per il club dell'utente «nei piani» sono quelli che ha scelto (Squadra.rinnovi).
    Il computer esercita l'opzione solo se lo stipendio doppio non supera quello di mercato (altrimenti gli conviene la
    prelazione o il mercato) e non esercita opzione né prelazione se poi la tassa supera la sua cassa (LEG086)."""
    for s in squadre:
        scadono = sorted((g for g in s.rosa if g.contratto is not None and g.contratto.scaduto),
                         key=lambda g: (-valore_atteso(g), g.id))
        for g in scadono:
            k = g.contratto
            vuole = s.rinnovi.get(g.id, False) if s.utente else nei_piani(g, s)
            raddoppio = round(k.stipendio * ct.AUMENTO_OPZIONE, 2)
            conviene = s.utente or (raddoppio <= richiesta(g, rif, valore_tetto) + EPS and regge_tassa(
                s, modo, valore_tetto, s.monte(), s.monte() + raddoppio - k.stipendio))
            if vuole and k.esordiente and k.opzione and conviene:
                g.contratto = ct.opzione(k)
                conteggi["opzioni"] = conteggi.get("opzioni", 0) + 1
                continue
            if vuole and k.esordiente and k.prelazione and g.eta <= ct.ETA_PRELAZIONE:
                nuovo, monte = richiesta(g, rif, valore_tetto), s.monte() - k.stipendio
                if (ct.firma_ammessa(modo, valore_tetto, monte, nuovo, eccezione(g, s))
                        and (s.utente or regge_tassa(s, modo, valore_tetto, monte + k.stipendio, monte + nuovo))):
                    anni = ct.durata_firmata(ct.durata(g.eta_effettiva), nuovo, nuovo)
                    g.contratto = ct.Contratto(stipendio=nuovo, durata=anni, anni=anni,
                                               bird=monte + nuovo > valore_tetto + EPS)
                    conteggi["prelazioni"] = conteggi.get("prelazioni", 0) + 1
                    continue
            s.rosa.remove(g)
            s.piani.pop(g.id, None)
            g.squadra, g.contratto, g.ex_squadra = None, None, s.numero
            liberi.append(g)
            conteggi["scaduti"] = conteggi.get("scaduti", 0) + 1
        s.rinnovi.clear()


def stime(s, rnd):
    """Valori di oggi della rosa secondo il club."""
    return {g.id: club.stima_attuale(s, g, rnd) for g in s.rosa}


def titolari(rot):
    """Titolari della rotazione: il quintetto e la prima riserva (almeno 24 minuti di riferimento)."""
    return [g for g, _ in rot.quintetto] + list(rot.riserve[:1])


def stipendio_rinnovo(g, rif, valore_tetto):
    """LEG087: lo stipendio del rinnovo anticipato: quello di mercato, più alto per chi è scontento (LEG153) ma non
    sopra il massimo (LEG180), e mai meno di quello di oggi."""
    chiede = round(richiesta(g, rif, valore_tetto) * um.rincaro(g.umore), 2)
    return max(min(chiede, ct.massimo(g.eta, valore_tetto)), g.contratto.stipendio)


def rinnovi_anticipati(squadre, modo, valore_tetto, rif, rnd, conteggi):
    """LEG087: in estate, dopo le scadenze, i club del computer rinnovano in anticipo i titolari fino a 29 anni
    all'ultima stagione di un contratto di almeno 2 (non esordienti), con probabilità competenza/100: stipendio di
    mercato (mai meno di quello attuale) e durata secondo l'età, se entra nelle regole del tetto e regge la tassa.
    Chi è scontento chiede di più o non rinnova (LEG153)."""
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
            nuovo = stipendio_rinnovo(g, rif, valore_tetto)
            anni = ct.durata_firmata(ct.durata(g.eta_effettiva), nuovo, nuovo)
            monte = s.monte() - k.stipendio
            if anni < 2 or not regge_tassa(s, modo, valore_tetto, monte + k.stipendio, monte + nuovo):
                continue
            if nuovo > k.stipendio + EPS and not ct.firma_ammessa(modo, valore_tetto, monte, nuovo, eccezione(g, s)):
                continue
            if rnd.random() >= p:
                continue
            g.contratto = ct.Contratto(stipendio=nuovo, durata=anni, anni=anni, bird=monte + nuovo > valore_tetto + EPS)
            conteggi["anticipati"] = conteggi.get("anticipati", 0) + 1


def anticipato(g, s, restano, stagione, modo, valore_tetto, rif, anni=None):
    """LEG087: il rinnovo anticipato che l'utente può fare, in estate dopo le scadenze (restano 1) o a metà stagione
    (restano 2), una volta a stagione per giocatore, se il contratto in corso era di almeno 2 stagioni e il nuovo è
    più lungo. L'utente sceglie la durata (DEC41): da una stagione più di quelle che restano al massimo per l'età;
    anni None = la durata di mercato, se sta lì in mezzo. Chi è scontento chiede di più o non rinnova (LEG153).
    Restituisce ({stipendio, anni, minimo, massimo, bird}, None) oppure (None, motivo)."""
    k = g.contratto
    if g.squadra != s.numero or k is None:
        return None, "Non è nella tua rosa"
    if g.rinnovo_stagione == stagione:
        return None, "Già rinnovato in questa stagione"
    if k.durata < 2:
        return None, "Il contratto in corso era di una sola stagione"
    if k.anni < restano:
        return None, "È all'ultima stagione di contratto: si decide alla scadenza"
    if um.rifiuta(g.umore):   # DEC45, LEG153
        return None, "È troppo scontento per rinnovare"
    nuovo = stipendio_rinnovo(g, rif, valore_tetto)
    minimo, massimo = k.anni + 1, ct.durata_firmata(ct.durata_massima(g.eta_effettiva), nuovo, nuovo)
    if massimo < minimo:
        if nuovo <= ct.MINIMO + EPS and ct.durata_massima(g.eta_effettiva) >= minimo:
            return None, f"Un contratto al minimo dura al massimo {ct.DURATA_MINIMO} stagioni"
        return None, "Alla sua età il nuovo contratto non sarebbe più lungo di quello in corso"
    anni = max(minimo, min(massimo, ct.durata(g.eta_effettiva))) if anni is None else int(anni)
    if not minimo <= anni <= massimo:
        return None, f"Il nuovo contratto dura da {minimo} a {massimo} stagioni"
    monte = s.monte() - k.stipendio
    if nuovo > k.stipendio + EPS and not ct.firma_ammessa(modo, valore_tetto, monte, nuovo, eccezione(g, s)):
        return None, "Il nuovo stipendio non entra nel tetto ingaggi"
    return {"stipendio": nuovo, "anni": anni, "minimo": minimo, "massimo": massimo,
            "bird": monte + nuovo > valore_tetto + EPS}, None


def rinnova_anticipato(g, nuovo, stagione):
    """LEG087: il nuovo contratto sostituisce il vecchio da subito; l'esordiente perde opzione e prelazione."""
    g.contratto = ct.Contratto(stipendio=nuovo["stipendio"], durata=nuovo["anni"], anni=nuovo["anni"],
                               bird=nuovo["bird"])
    g.rinnovo_stagione = stagione


def contratto_esordiente(g, s, numero, totale):
    """LEG084: la scelta numero «numero» del draft annuale firma da esordiente."""
    firma(g, s, ct.esordiente(numero, totale))


class _Club:
    """Quello che un club sa di sé durante la sessione degli svincolati: stime, rotazione, forza vera. In stagione
    (DEC54) la rotazione si fa senza gli «assenti» (gli infortunati lunghi), che non si tagliano."""

    def __init__(self, s, rnd, assenti=frozenset()):
        self.s, self.rnd, self.assenti = s, rnd, frozenset(assenti)
        self.aggiorna()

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
        self.dentro = ({g.id for g, _ in self.rotazione.quintetto} | {g.id for g in self.rotazione.riserve}
                       | self.assenti)
        self.forza = c.rotazione(s.rosa, lambda g: g.valore).forza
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


def offerta_con_spazio(rich, spazio, massimo=math.inf):
    """LEG088: con spazio nel tetto il club offre la richiesta·(1 + min(0,3; 0,3·(spazio/richiesta − 1)/2)), al
    massimo lo spazio e lo stipendio massimo del giocatore (LEG180) e mai meno del minimo."""
    premio = min(PREMIO_MASSIMO, PREMIO_MASSIMO * (spazio / rich - 1) / 2)
    return max(ct.MINIMO, round(min(spazio, massimo, rich * (1 + premio)), 2))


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
    """LEG089: la riserva (fuori dalla rotazione) da tagliare per far posto a uno svincolato che vale almeno 5 di più
    secondo il club, senza scendere sotto i minimi di ruolo; con un limite, il taglio deve anche liberare abbastanza
    monte. Al massimo un taglio per club e sessione; None se non conviene."""
    s = stato.s
    if s.utente or tagli.get(s.numero, 0) >= TAGLI_SESSIONE:
        return None
    possibili = [x for x in s.rosa if x.id not in stato.dentro
                 and s.conta(x.ruolo) - 1 + (g.ruolo == x.ruolo) >= c.MINIMI[x.ruolo]
                 and v - stato.valori[x.id] >= SCARTO_TAGLIO
                 and (limite is None or monte - x.contratto.stipendio / 2 <= limite + EPS)]
    return min(possibili, key=lambda x: (stato.valori[x.id], x.id), default=None)


def offerta_computer(stato, g, rich, modo, valore_tetto, tagli):
    """LEG088: l'offerta di un club del computer: (offerta, titolare, margine, tagliato, eccezione) o None. Offre se ha
    posto (o taglia una riserva), se il giocatore entrerebbe nella rotazione o copre un ruolo o una posizione scoperta,
    e se lo stipendio entra nelle regole del tetto: con spazio offre la richiesta più un premio; se lo spazio non
    basta, con NBA leggero offre la richiesta con i diritti Bird, altrimenti lo spazio che ha o almeno il minimo; con i
    tetti rigidi taglia una riserva o offre lo spazio che ha (LEG181)."""
    s = stato.s
    massimo = ct.massimo(g.eta, valore_tetto)
    if s.conta(g.ruolo) >= c.MASSIMI[g.ruolo]:
        return None
    v = club.stima_attuale(s, g, stato.rnd)
    entra, titolare, margine = ruolo_promesso(stato, g, v)
    serve = (s.conta(g.ruolo) < c.OBIETTIVO_RUOLI[g.ruolo] or club.bisogno_posizione(g, stato.copertura) > 0)
    if not (entra or serve):
        return None
    monte, taglio = s.monte(), None
    if len(s.rosa) >= c.ROSA_MASSIMA:
        if not entra:
            return None
        taglio = da_tagliare(stato, g, v, monte, None, tagli)
        if taglio is None:
            return None
        monte -= taglio.contratto.stipendio / 2
    spazio, ecc = valore_tetto - monte, None
    if rich <= spazio + EPS:
        offerta = offerta_con_spazio(rich, spazio, massimo)
    elif modo == ct.NBA:
        if bird(g, s):
            ecc, offerta = ct.BIRD, rich
        elif spazio > ct.MINIMO + EPS:
            offerta = offerta_parziale(spazio)
        else:
            ecc, offerta = ct.AL_MINIMO, ct.MINIMO
    else:
        libera_spazio = da_tagliare(stato, g, v, monte, valore_tetto - rich, tagli) if entra and taglio is None else None
        if libera_spazio is not None:
            taglio = libera_spazio
            monte -= taglio.contratto.stipendio / 2
            offerta = offerta_con_spazio(rich, valore_tetto - monte, massimo)
        elif spazio >= ct.MINIMO - EPS:
            offerta = offerta_parziale(spazio)
        else:
            return None
    offerta = max(ct.MINIMO, round(offerta, 2))
    if not regge_tassa(s, modo, valore_tetto, monte, monte + offerta):
        return None
    return offerta, titolare, margine, taglio, ecc


def offerta_utente(stato, g, modo, valore_tetto):
    """LEG088: l'offerta che l'utente ha fatto al giocatore (Squadra.offerte), se è ancora possibile."""
    s = stato.s
    offerta = s.offerte.get(g.id)
    if offerta is None or len(s.rosa) >= c.ROSA_MASSIMA:
        return None
    offerta = min(offerta, ct.massimo(g.eta, valore_tetto))   # LEG180: vale anche per le offerte già salvate
    ecc = eccezione(g, s)
    if not ct.firma_ammessa(modo, valore_tetto, s.monte(), offerta, ecc):
        return None
    _, titolare, margine = ruolo_promesso(stato, g, club.stima_attuale(s, g, stato.rnd))
    sopra = s.monte() + offerta > valore_tetto + EPS
    return offerta, titolare, margine, None, (ecc or ct.AL_MINIMO) if sopra else None


def svincolati(squadre, liberi, modo, valore_tetto, rif, rnd, conteggi):
    """LEG088-LEG089: sessione degli svincolati, dal migliore per stima pubblica (i 150 migliori più quelli a cui
    l'utente ha fatto un'offerta): ogni club che vuole il giocatore fa un'offerta, il giocatore sceglie quella con
    l'utilità più alta: 3·ln(offerta/richiesta) + 1·titolare + 0,1·margine sul titolare più debole (da 0 a 10)
    + 0,5·club di prima + 0,2·(forza del club − media) + gauss(0; 0,3). Senza tetto i soldi convincono solo fino al
    30% sopra la richiesta. Chi lascia il club di prima scontento non ci torna sotto 25 di umore e sotto 40 il club di
    prima gli pesa −1 invece di +0,5 (LEG153). Chi firma sotto la richiesta lo fa per una
    stagione (LEG181). Restituisce i nuovi svincolati (chi resta e i tagliati)."""
    ordine = sorted(liberi, key=lambda g: (-club.stima_pubblica(g), g.id))
    candidati = ordine[:CONSIDERATI]
    scelti = {gid for s in squadre if s.utente for gid in s.offerte}
    candidati += [g for g in ordine[CONSIDERATI:] if g.id in scelti or g.prelazione is not None]
    stati = {s.numero: _Club(s, rnd) for s in squadre}
    media = statistics.fmean(x.forza for x in stati.values())
    senza_tetto = math.isinf(valore_tetto)
    firmati, tagliati, tagli = set(), [], {}
    for g in candidati:
        rich = richiesta(g, rif, valore_tetto)
        offerte = []
        for s in squadre:
            stato = stati[s.numero]
            o = (offerta_utente(stato, g, modo, valore_tetto) if s.utente
                 else offerta_computer(stato, g, rich, modo, valore_tetto, tagli))
            if o is None:
                continue
            offerta, titolare, margine, taglio, ecc = o
            fedele = um.fedelta(g.umore) if g.ex_squadra == s.numero else 0.0   # DEC45, LEG153
            if fedele is None:
                conteggi["non_tornano"] = conteggi.get("non_tornano", 0) + 1
                continue
            utilita = preferenza(offerta, rich, titolare, margine, fedele, stato.forza - media,
                                 rnd.gauss(0, RUMORE), senza_tetto)
            offerte.append((utilita, s.numero, s, offerta, taglio, ecc))
        if not offerte:
            continue
        scelta = max(offerte, key=lambda x: (x[0], -x[1]))
        pari = pareggia(g, offerte, scelta, modo, valore_tetto)
        if pari is not None:
            scelta = pari
            conteggi["prelazioni_summer"] = conteggi.get("prelazioni_summer", 0) + 1
        _, _, s, offerta, taglio, ecc = scelta
        if taglio is not None:
            tagliati.append(club.taglia(s, taglio))
            tagli[s.numero] = tagli.get(s.numero, 0) + 1
            conteggi["tagli_mercato"] = conteggi.get("tagli_mercato", 0) + 1
        conteggi["firme_mercato"] = conteggi.get("firme_mercato", 0) + 1
        conteggi["ritorni"] = conteggi.get("ritorni", 0) + (g.ex_squadra == s.numero)
        conteggi["firme_bird"] = conteggi.get("firme_bird", 0) + (ecc == ct.BIRD)
        conteggi["firme_minimo"] = conteggi.get("firme_minimo", 0) + (ecc == ct.AL_MINIMO)
        # DEC41: l'utente sceglie la durata delle sue offerte; LEG181: sotto la richiesta si firma per una stagione
        anni = ct.durata_firmata(s.durate.get(g.id, ct.durata(g.eta_effettiva)), offerta, rich)
        conteggi["firme_brevi"] = conteggi.get("firme_brevi", 0) + (offerta < ct.QUOTA_RICHIESTA * rich - EPS)
        firma(g, s, ct.Contratto(stipendio=offerta, durata=anni, anni=anni, bird=ecc == ct.BIRD,
                                 minimo=offerta <= ct.MINIMO + EPS))
        s.offerte.pop(g.id, None)
        s.durate.pop(g.id, None)
        firmati.add(g.id)
        stati[s.numero].aggiorna()
    for s in squadre:
        s.offerte.clear()
        s.durate.clear()
    return [g for g in liberi if g.id not in firmati] + tagliati


def pareggia(g, offerte, scelta, modo, valore_tetto):
    """LEG202: la prelazione del club che ha invitato lo svincolato alla Summer League: se gli ha fatto un'offerta e il
    giocatore ne ha scelta un'altra, il club del computer la pareggia quando entra nelle regole del tetto e nella tassa;
    quella dell'utente vince se lo stipendio è almeno lo stesso. offerte e scelta: (utilità, numero, club, stipendio,
    tagliato, eccezione). Restituisce l'offerta che vince al suo posto, o None."""
    sua = next((x for x in offerte if x[1] == g.prelazione), None)
    if sua is None or sua is scelta:
        return None
    utilita, numero, s, offerta, taglio, ecc = sua
    if offerta >= scelta[3] - EPS:
        return sua
    if s.utente:
        return None
    monte = s.monte() - (taglio.contratto.stipendio / 2 if taglio is not None else 0.0)
    if not (ct.firma_ammessa(modo, valore_tetto, monte, scelta[3], ecc)
            and regge_tassa(s, modo, valore_tetto, monte, monte + scelta[3])):
        return None
    return utilita, numero, s, scelta[3], taglio, ecc


def posto_in_coda(liberi, g, offerte_utente):
    """LEG088, LEG169: il posto di g nella sessione degli svincolati (da 1): prima i 150 migliori per stima pubblica,
    poi, nello stesso ordine, quelli più in basso a cui l'utente ha fatto un'offerta o che un club ha invitato alla
    Summer League (LEG202); None se la sessione non lo guarda."""
    guardato = lambda x: x.id in offerte_utente or x.prelazione is not None
    chiave = (-club.stima_pubblica(g), g.id)
    prima = [x for x in liberi if (-club.stima_pubblica(x), x.id) < chiave]
    if len(prima) < CONSIDERATI:
        return len(prima) + 1
    if not guardato(g):
        return None
    ordine = sorted(prima, key=lambda x: (-club.stima_pubblica(x), x.id))
    return CONSIDERATI + sum(1 for x in ordine[CONSIDERATI:] if guardato(x)) + 1


def offerte_di_oggi(squadre, g, modo, valore_tetto, rif, rnd):
    """LEG169 (DEC68): le offerte che lo svincolato g avrebbe se la sessione (LEG088) si chiudesse adesso e
    toccasse a lui, con le rose e il monte di oggi: per ogni club che gliela fa (quella del computer, o quella che
    l'utente gli ha fatto se è ancora possibile) stipendio, stagioni, il ruolo che avrebbe secondo le stime del club
    (titolare, in rotazione o riserva), se il club taglierebbe qualcuno per fargli posto e quanto gli piace, senza la
    parte di caso; dalla preferita, o da quella di chi ha la prelazione se la pareggia (LEG202). Non firma e non taglia nessuno; le stime che i club estraggono qui per la prima
    volta le tiene da parte chi chiama (le letture non cambiano la carriera, DEC32)."""
    stati = {s.numero: _Club(s, rnd) for s in squadre}
    media = statistics.fmean(x.forza for x in stati.values())
    senza_tetto = math.isinf(valore_tetto)
    rich = richiesta(g, rif, valore_tetto)
    esito = []
    for s in squadre:
        stato = stati[s.numero]
        o = (offerta_utente(stato, g, modo, valore_tetto) if s.utente
             else offerta_computer(stato, g, rich, modo, valore_tetto, {}))
        if o is None:
            continue
        offerta, titolare, margine, taglio, ecc = o
        fedele = um.fedelta(g.umore) if g.ex_squadra == s.numero else 0.0   # DEC45, LEG153
        if fedele is None:
            continue
        entra = ruolo_promesso(stato, g, club.stima_attuale(s, g, rnd))[0]
        esito.append({"squadra": s, "stipendio": offerta,
                      "anni": ct.durata_firmata(s.durate.get(g.id, ct.durata(g.eta_effettiva)) if s.utente
                                                else ct.durata(g.eta_effettiva), offerta, rich),
                      "ruolo": "titolare" if titolare else "rotazione" if entra else "riserva",
                      "taglio": taglio, "ecc": ecc, "ex": g.ex_squadra == s.numero, "prelazione": False,
                      "utilita": preferenza(offerta, rich, titolare, margine, fedele, stato.forza - media, 0.0,
                                            senza_tetto)})
    # a parità di utilità vince il club con il numero più basso, come nella sessione
    esito.sort(key=lambda x: (-x["utilita"], x["squadra"].numero))
    terne = [(x["utilita"], x["squadra"].numero, x["squadra"], x["stipendio"], x["taglio"], x["ecc"]) for x in esito]
    pari = pareggia(g, terne, terne[0], modo, valore_tetto) if terne else None
    if pari is not None:
        k = next(k for k, x in enumerate(esito) if x["squadra"] is pari[2])
        x = esito.pop(k)
        anni = x["anni"] if x["squadra"].utente else ct.durata_firmata(ct.durata(g.eta_effettiva), pari[3], rich)
        esito.insert(0, {**x, "stipendio": pari[3], "anni": anni, "prelazione": True})
    return esito


def richiesta_stagione(g, rif, rifiuti, valore_tetto):
    """DEC54, LEG160: in stagione lo svincolato chiede lo stipendio di mercato, 5% in più per ogni offerta che ha già
    rifiutato in questa stagione, mai sopra il massimo (LEG180)."""
    chiede = round(richiesta(g, rif, valore_tetto) * (1 + RIALZO_SVINCOLATO * rifiuti), 2)
    return min(chiede, ct.massimo(g.eta, valore_tetto))


def firma_in_stagione(g, s, stipendio, anni, modo, valore_tetto, rif, rifiuti):
    """DEC54, LEG160: l'offerta dell'utente a uno svincolato in stagione: se lo stipendio arriva alla richiesta e
    rispetta le regole del tetto (con i diritti Bird se li ha, sopra il tetto con NBA leggero il minimo) firma subito.
    Solleva ValueError se l'offerta non si può fare; restituisce vero se firma, falso se rifiuta."""
    if len(s.rosa) >= c.ROSA_MASSIMA:
        raise ValueError(f"La rosa è già di {c.ROSA_MASSIMA} giocatori: taglia qualcuno per fargli posto")
    ecc = eccezione(g, s)
    if not ct.firma_ammessa(modo, valore_tetto, s.monte(), stipendio, ecc):
        raise ValueError("Lo stipendio non entra nelle regole del tetto ingaggi" +
                         (": sopra il tetto puoi offrire solo il minimo" if modo == ct.NBA and ecc is None else ""))
    chiede = richiesta_stagione(g, rif, rifiuti, valore_tetto)
    if stipendio < chiede - EPS:
        return False
    anni = ct.durata_firmata(anni, stipendio, chiede)   # LEG181: al minimo al massimo 2 stagioni
    sopra = s.monte() + stipendio > valore_tetto + EPS
    firma(g, s, ct.Contratto(stipendio=round(stipendio, 2), durata=anni, anni=anni, bird=sopra and ecc == ct.BIRD,
                             minimo=stipendio <= ct.MINIMO + EPS))
    return True


def firma_per_infortunio(s, assenti, liberi, modo, valore_tetto, rif, rnd):
    """DEC54, LEG161: in stagione un club del computer con giocatori della rotazione fuori a lungo («assenti») cerca
    tra i 40 svincolati migliori per stima pubblica chi entrerebbe nella sua rotazione senza di loro: gli offre quello
    che offrirebbe d'estate (LEG088, con il taglio di una riserva se la rosa è piena) e, se l'offerta arriva alla
    richiesta, firma il migliore secondo le sue stime per una stagione. Restituisce (giocatore, stipendio, tagliato)
    o None."""
    stato = _Club(s, rnd, assenti)
    candidati = sorted(liberi, key=lambda g: (-club.stima_pubblica(g), g.id))[:CONSIDERATI_STAGIONE]
    migliore = None
    for g in candidati:
        if g.ex_squadra == s.numero and um.fedelta(g.umore) is None:   # LEG153: non torna da chi ha lasciato scontento
            continue
        v = club.stima_attuale(s, g, rnd)
        if migliore is not None and v <= migliore[0]:
            continue
        rich = richiesta(g, rif, valore_tetto)
        o = offerta_computer(stato, g, rich, modo, valore_tetto, {})
        if o is None or o[0] < rich - EPS or not ruolo_promesso(stato, g, v)[0]:
            continue
        migliore = (v, g, o)
    if migliore is None:
        return None
    _, g, (offerta, _, _, taglio, ecc) = migliore
    if taglio is not None:
        club.taglia(s, taglio)
    firma(g, s, ct.Contratto(stipendio=offerta, durata=1, anni=1, bird=ecc == ct.BIRD,
                             minimo=offerta <= ct.MINIMO + EPS))
    return g, offerta, taglio


def completa_contratti(squadre):
    """LEG089: chi è entrato in rosa per i minimi o per arrivare a 14 firma una stagione al minimo, anche oltre il
    tetto."""
    for s in squadre:
        for g in s.rosa:
            if g.contratto is None:
                if g.ex_squadra != s.numero:
                    g.stagioni_club = 0
                g.contratto = ct.Contratto(stipendio=ct.MINIMO, durata=1, anni=1, minimo=True)
                g.ex_squadra = None


def firma_minimo(g, s, modo, valore_tetto):
    """LEG089: l'utente firma uno svincolato per una stagione al minimo: con NBA leggero sempre, con i tetti rigidi se
    entra nel tetto o se serve a un minimo di ruolo. Solleva ValueError se non si può."""
    if g.squadra is not None:
        raise ValueError(f"{g.nome} non è svincolato")
    if len(s.rosa) >= c.ROSA_MASSIMA:
        raise ValueError("La rosa è già di 15 giocatori")
    serve = s.conta(g.ruolo) < c.MINIMI[g.ruolo] or len(s.rosa) < c.ROSA_MINIMA
    eccezione_ = ct.COMPLETAMENTO if serve else None
    if not ct.firma_ammessa(modo, valore_tetto, s.monte(), ct.MINIMO, eccezione_):
        raise ValueError("Il minimo non entra nel tetto ingaggi")
    firma(g, s, ct.Contratto(stipendio=ct.MINIMO, durata=1, anni=1, minimo=True))

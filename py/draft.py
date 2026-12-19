"""Bacino, draft iniziale e annuale con lotteria, tagli e completamento delle rose (SPECIFICA, sezione 4, «Draft»).
Ripreso da simula_draft.py del calcio (righe 318-368 e 642-830). Qui anche gli incarichi del capo osservatore
(LEG081), che lavora per il draft: sul bacino prima del draft iniziale, sulla classe del draft a fine stagione.

Un draft in corso è un oggetto Draft che si avanza una scelta alla volta (DEC31): l'app si ferma al turno
dell'utente, la simulazione fa tutte le scelte con le stesse funzioni."""
import math
from dataclasses import dataclass, field

import club
import conoscenza as cn
import costanti as c
import staff as sf

# LEG020: bacino iniziale per fascia (stratificato per fascia e ruolo); il resto va in riserva
BACINO = {"S": 0.30, "A": 0.30, "B": 0.40, "C": 0.40, "D": 0.40}
ETA_BACINO = (19, 34, 26)          # minimo, massimo, moda
# LEG021: draft annuale
ETA_CLASSE = (18, 22, 19)
CANDIDATI_PER_SCELTA = 2           # classe = giri × squadre × 2
CANDIDATI_PER_POSIZIONE = 6
# LEG022, DEC56: formati della lotteria, scelti a inizio carriera. Moderna (NBA dal 2019): prime 4 scelte tra le 14
# peggiori fuori dai playoff; 1994 (NBA 1994-2018, pesi su 1000): prime 3 scelte tra le 14 peggiori; 1985: tutte le
# squadre fuori dai playoff con la stessa probabilità, tutto il loro ordine estratto; nessuna: ordine inverso.
LOTTERIA_PESI = (14, 14, 14, 12.5, 10.5, 9, 7.5, 6, 4.5, 3, 2, 1.5, 1, 0.5)
LOTTERIA_SCELTE = 4
MODERNA, NOVANTAQUATTRO, OTTANTACINQUE, NESSUNA = "moderna", "1994", "1985", "nessuna"
LOTTERIE = {
    MODERNA: (LOTTERIA_PESI, LOTTERIA_SCELTE),
    NOVANTAQUATTRO: ((250, 199, 156, 119, 88, 63, 43, 28, 17, 11, 8, 7, 6, 5), 3),
    OTTANTACINQUE: (None, None),
}
NOMI_LOTTERIE = {MODERNA: "Moderna (NBA dal 2019)", NOVANTAQUATTRO: "1994–2018", OTTANTACINQUE: "1985",
                 NESSUNA: "Nessuna"}


def estrai_bacino(giocatori, rnd):
    """Bacino iniziale stratificato per fascia e ruolo; il resto va in riserva."""
    gruppi = {}
    for g in giocatori:
        gruppi.setdefault((g.fascia, g.ruolo), []).append(g)
    bacino, riserva = [], []
    for chiave in sorted(gruppi):
        elenco = gruppi[chiave]
        rnd.shuffle(elenco)
        n = round(BACINO[chiave[0]] * len(elenco))
        bacino += elenco[:n]
        riserva += elenco[n:]
    for g in bacino:
        g.imposta_eta(round(rnd.triangular(*ETA_BACINO)), rnd)
    return bacino, riserva


class Candidati:
    """Giocatori ancora liberi, per posizione, ordinati per stima pubblica."""

    def __init__(self, giocatori):
        self.per_posizione = {p: sorted((g for g in giocatori if g.posizione == p),
                                        key=lambda g: (-club.stima_pubblica(g), g.id)) for p in c.POSIZIONI}
        self.presi = set()

    def migliori(self, ruolo, n=CANDIDATI_PER_POSIZIONE):
        """I migliori n liberi per ciascuna posizione del ruolo."""
        return [g for p in c.POSIZIONI if c.RUOLO[p] == ruolo for g in self.migliori_posizione(p, n)]

    def migliori_posizione(self, posizione, n):
        esito = []
        for g in self.per_posizione[posizione]:
            if g.id not in self.presi:
                esito.append(g)
                if len(esito) == n:
                    break
        return esito

    def rimasti(self):
        return [g for p in c.POSIZIONI for g in self.per_posizione[p] if g.id not in self.presi]


def incarichi(s, candidati, rnd, nazioni, scelti=()):
    """LEG081: i 20 incarichi del capo osservatore del club: prima i giocatori scelti dall'utente, poi quelli che il
    club ritiene più interessanti (con la sua stima) tra i candidati che conosce meno di 80. Senza capo osservatore
    lavorano i suoi aiutanti, con i valori di un posto vuoto. Restituisce gli osservati."""
    o = s.staff.get(sf.OSSERVATORE)
    attuale, sviluppo = sf.valore(s, sf.OSSERVATORE, "attuale"), sf.valore(s, sf.OSSERVATORE, "sviluppo")
    specialita = o.specialita if o is not None else ""
    osservati = list(scelti)[:cn.INCARICHI]
    gia = {g.id for g in osservati}
    altri = [g for g in candidati if g.id not in gia and g.squadra != s.numero]
    osservati += cn.da_osservare(s.conoscenza, altri, lambda g: club.stima(s, g, rnd),
                                 cn.INCARICHI - len(osservati))
    for g in osservati:
        cn.incarico(s.conoscenza, g, attuale, sviluppo, specialita, cn.aree(nazioni.get(g.id, ())))
    return osservati


def osservatori_iniziali(squadre, bacino, rnd, nazioni):
    """LEG081: prima del draft iniziale ogni club osserva 20 giocatori tra i migliori del bacino per stima
    pubblica, quelli che gli sembrano più interessanti; il club dell'utente prima quelli che ha scelto lui
    (Squadra.incarichi, id del bacino)."""
    candidati = sorted(bacino, key=lambda g: (-cn.chiave_pubblica(g), g.id))[:cn.CANDIDATI_INIZIALI]
    per_id = {g.id: g for g in bacino}
    for s in squadre:
        incarichi(s, candidati, rnd, nazioni, [per_id[i] for i in s.incarichi if i in per_id])
        s.incarichi = []


def ruoli_ammessi(s, posti_da_coprire=None):
    """LEG023: se i posti rimasti bastano appena ai minimi mancanti, solo i ruoli sotto il minimo; altrimenti quelli
    sotto il massimo."""
    mancanti = {r: max(0, c.MINIMI[r] - s.conta(r)) for r in c.RUOLI}
    if posti_da_coprire is not None and sum(mancanti.values()) >= posti_da_coprire:
        return [r for r in c.RUOLI if mancanti[r] > 0]
    return [r for r in c.RUOLI if s.conta(r) < c.MASSIMI[r]]


def prendi(s, g):
    g.squadra = s.numero
    s.rosa.append(g)


def scelta(s, candidati, rnd, posti_da_coprire=None):
    """LEG023: il club sceglie il candidato con il punteggio migliore tra i primi 6 per posizione dei ruoli ammessi."""
    migliore, punteggio_migliore = None, -math.inf
    copertura = s.copertura()
    for ruolo in ruoli_ammessi(s, posti_da_coprire):
        for g in candidati.migliori(ruolo):
            valutazione = club.punteggio(s, g, rnd, copertura)
            if valutazione > punteggio_migliore:
                migliore, punteggio_migliore = g, valutazione
    if migliore is not None:
        candidati.presi.add(migliore.id)
        prendi(s, migliore)
    return migliore


@dataclass
class Draft:
    """Draft in corso: i turni (giro, club d'origine della scelta, club che sceglie) in ordine e le scelte fatte
    (giro, origine, chi, id del giocatore o None se la scelta salta)."""
    turni: list
    candidati: Candidati
    iniziale: bool = False
    fatte: list = field(default_factory=list)

    @property
    def indice(self):
        return len(self.fatte)

    @property
    def finito(self):
        return self.indice >= len(self.turni)

    @property
    def turno(self):
        return self.turni[self.indice] if not self.finito else None


def apri_iniziale(ordine, bacino):
    """LEG020: 14 giri a serpentina nell'ordine sorteggiato."""
    turni = [(giro, s.numero, s.numero) for giro in range(1, c.ROSA_COMPUTER + 1)
             for s in (ordine if giro % 2 == 1 else ordine[::-1])]
    return Draft(turni=turni, candidati=Candidati(bacino), iniziale=True)


def apri_annuale(giri_ordine, squadre, classe):
    """LEG021: ogni scelta la usa il club che la possiede."""
    possessori = proprietari(squadre)
    turni = [(giro, s.numero, possessori[(s.numero, giro)].numero)
             for giro, ordine in enumerate(giri_ordine, start=1) for s in ordine if (s.numero, giro) in possessori]
    return Draft(turni=turni, candidati=Candidati(classe))


def posti(d, s):
    """Posti da coprire che contano per i ruoli ammessi: nel draft iniziale fino a 14."""
    return c.ROSA_COMPUTER - len(s.rosa) if d.iniziale else None


def perche_no(d, s, g):
    """Perché il club s non può scegliere g nel turno di oggi, o None se può."""
    if d.finito or d.turno[2] != s.numero:
        return "Non è il tuo turno"
    if g.id in d.candidati.presi or g not in d.candidati.per_posizione[g.posizione]:
        return f"{g.nome} non è tra i giocatori del draft"
    if g.ruolo not in ruoli_ammessi(s, posti(d, s)):
        return f"Non puoi prendere un altro giocatore di questo ruolo ({g.ruolo.lower()})"
    return None


def avanza(d, per_numero, rnd, g=None):
    """La scelta del turno: il giocatore g, se dato (l'utente), o la scelta del club (LEG023). Restituisce il
    giocatore scelto, o None se la scelta salta."""
    giro, origine, chi = d.turno
    s = per_numero[chi]
    if g is None:
        g = scelta(s, d.candidati, rnd, posti(d, s))
    else:
        motivo = perche_no(d, s, g)
        if motivo:
            raise ValueError(motivo)
        d.candidati.presi.add(g.id)
        prendi(s, g)
    d.fatte.append((giro, origine, chi, g.id if g is not None else None))
    return g


def draft_iniziale(ordine, bacino, rnd):
    """LEG020: il draft iniziale intero. Restituisce (svincolati, prime scelte)."""
    d = apri_iniziale(ordine, bacino)
    per_numero = {s.numero: s for s in ordine}
    while not d.finito:
        avanza(d, per_numero, rnd)
    return d.candidati.rimasti(), [x[3] for x in d.fatte if x[0] == 1]


def nuove_scelte(squadre, giri):
    """LEG024: le scelte del prossimo draft nascono subito dopo ogni draft, ognuna al suo club."""
    for s in squadre:
        s.scelte = [club.Scelta(s.numero, giro) for giro in range(1, giri + 1)]


def modo_lotteria(valore):
    """Il formato della lotteria (DEC56); nei salvataggi di prima vero vale moderna e falso nessuna."""
    if valore is True:
        return MODERNA
    if valore in (False, None, ""):
        return NESSUNA
    if valore not in NOMI_LOTTERIE:
        raise ValueError(f"lotteria sconosciuta: {valore}")
    return valore


def lotteria_di(modo, fuori):
    """LEG022, DEC56: chi va in lotteria (fuori: chi è fuori dai playoff, dal peggiore), con quali pesi e quante
    scelte si estraggono: (partecipanti, pesi, estratte). Senza lotteria nessun partecipante."""
    modo = modo_lotteria(modo)
    if modo == NESSUNA:
        return [], (), 0
    pesi, estratte = LOTTERIE[modo]
    if pesi is None:                        # 1985: tutte uguali, tutto l'ordine estratto
        return list(fuori), (1,) * len(fuori), len(fuori)
    partecipanti = list(fuori[:len(pesi)])
    return partecipanti, tuple(pesi[:len(partecipanti)]), min(estratte, len(partecipanti))


def ordine_annuale(classifica, ai_playoff, lotteria, rnd):
    """LEG022: prima chi è fuori dai playoff in ordine inverso di classifica, poi chi c'è in ordine inverso di regular
    season; le prime scelte del primo giro a lotteria tra chi è fuori dai playoff, secondo il formato (DEC56). Il
    secondo giro va in ordine inverso, senza lotteria. Restituisce (primo giro, secondo giro, estratte)."""
    fuori = [s for s in classifica[::-1] if s.numero not in ai_playoff]
    dentro = [s for s in classifica[::-1] if s.numero in ai_playoff]
    base = fuori + dentro
    estratte = []
    partecipanti, pesi, quante = lotteria_di(lotteria, fuori)
    if partecipanti:
        pesi = list(pesi)
        for _ in range(quante):
            i = rnd.choices(range(len(partecipanti)), weights=pesi)[0]
            estratte.append(partecipanti.pop(i))
            pesi.pop(i)
    primo = estratte + [s for s in base if s not in estratte]
    return primo, base, estratte


def estrai_classe(riserva, squadre, giri, rnd):
    """LEG021: classe del prossimo draft, presa a caso dalla riserva, età round(triangolare(18, 22, 19))."""
    richiesti = round(giri * squadre * CANDIDATI_PER_SCELTA)
    rnd.shuffle(riserva)
    classe = riserva[:richiesti]
    del riserva[:len(classe)]
    for g in classe:
        g.imposta_eta(round(rnd.triangular(*ETA_CLASSE)), rnd)
    return classe


def proprietari(squadre):
    """Chi possiede ogni scelta: {(origine, giro): club}."""
    return {(x.origine, x.giro): s for s in squadre for x in s.scelte}


def draft_annuale(giri_ordine, squadre, classe, rnd):
    """LEG021: il draft annuale intero. Restituisce (scelte fatte, non scelti)."""
    d = apri_annuale(giri_ordine, squadre, classe)
    per_numero = {s.numero: s for s in squadre}
    while not d.finito:
        avanza(d, per_numero, rnd)
    return [x for x in d.fatte if x[3] is not None], d.candidati.rimasti()


def taglia_esuberi(s, rnd, liberi):
    """LEG025: sopra i 15 (lasciando spazio ai ruoli sotto il minimo) il club taglia chi vale meno per lui, contando
    anche quanto resterebbe scoperta la sua posizione; metà dello stipendio resta nel monte (LEG089). Restituisce
    i tagliati."""
    tagliati = []
    mancanti = sum(max(0, c.MINIMI[r] - s.conta(r)) for r in c.RUOLI)
    while len(s.rosa) > c.ROSA_MASSIMA - mancanti:
        tagliabili = [g for g in s.rosa if s.conta(g.ruolo) > c.MINIMI[g.ruolo]]
        peggiore = min(tagliabili, key=lambda g: (club.stima(s, g, rnd) + club.BONUS_POSIZIONE
                                                  * club.bisogno_posizione(g, s.copertura(escluso=g)), g.id))
        liberi.append(club.taglia(s, peggiore))
        tagliati.append(peggiore)
    return tagliati


def obiettivo_rosa(s):
    """LEG003, LEG026: il computer completa la rosa fino a 14; per l'utente solo l'obbligatorio, fino a 12."""
    return c.ROSA_MINIMA if s.utente else c.ROSA_COMPUTER


def completa_rose(ordine, liberi, riserva, rnd):
    """LEG026: nell'ordine del draft, prima chi è sotto un minimo di ruolo (obbligatorio), poi il computer fino a 14
    (l'utente fino a 12), con il punteggio del draft. Se mancano svincolati del ruolo, un'integrazione dalla riserva
    con il profilo più basso. Restituisce (svincolati rimasti, conteggi)."""
    mercato = Candidati(liberi)
    conte = {"firme": 0, "integrazioni": 0, "carenze": 0}

    def sotto_minimo(s):
        return [r for r in c.RUOLI if s.conta(r) < c.MINIMI[r]]

    while True:
        da_completare = [s for s in ordine if sotto_minimo(s) or len(s.rosa) < obiettivo_rosa(s)]
        if not da_completare:
            break
        mosse = 0
        for s in da_completare:
            ammessi = sotto_minimo(s) or ruoli_ammessi(s, obiettivo_rosa(s) - len(s.rosa))
            disponibili = [g for r in ammessi for g in mercato.migliori(r)]
            if disponibili:
                copertura = s.copertura()
                g = max(disponibili, key=lambda g: (club.punteggio(s, g, rnd, copertura), g.id))
                mercato.presi.add(g.id)
                conte["firme"] += 1
            else:
                dalla_riserva = [g for g in riserva if g.ruolo in ammessi]
                if not dalla_riserva:
                    conte["carenze"] += 1
                    continue
                g = min(dalla_riserva, key=lambda g: (g.picco, g.id))
                riserva.remove(g)
                g.imposta_eta(round(rnd.triangular(*ETA_CLASSE)), rnd)
                conte["integrazioni"] += 1
            prendi(s, g)
            mosse += 1
        if mosse == 0:
            break
    return mercato.rimasti(), conte

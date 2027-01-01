"""Bacino, draft iniziale e annuale con lotteria, tagli e completamento delle rose (SPECIFICA, sezione 4, «Draft»).
Ripreso da simula_draft.py del calcio (righe 318-368 e 642-830). Qui anche gli incarichi del capo osservatore
(LEG081), che lavora per il draft: sul bacino prima del draft iniziale, sulla classe del draft a fine stagione.

Un draft in corso è un oggetto Draft che si avanza una scelta alla volta (DEC31): l'app si ferma al turno
dell'utente, la simulazione fa tutte le scelte con le stesse funzioni."""
import math
from dataclasses import dataclass, field
from typing import NamedTuple

import club
import conoscenza as cn
import costanti as c
import giocatori as gm
import staff as sf
import umore as um

# LEG020: bacino iniziale per fascia (stratificato per fascia e ruolo); il resto va in riserva
BACINO = {"S": 0.30, "A": 0.30, "B": 0.40, "C": 0.40, "D": 0.40}
ETA_BACINO = (19, 34, 26)          # minimo, massimo, moda
# LEG021: draft annuale
ETA_CLASSE = (18, 22, 19)
CANDIDATI_PER_SCELTA = 2           # classe = giri × squadre × 2
CANDIDATI_PER_POSIZIONE = 6
# LEG232 (DEC99): quanto sale il picco dei giovani meno forti della classe: 6 punti fino a 62, poi sempre meno, 0 da 78
RINFORZO, RINFORZO_PIENO, RINFORZO_FINE = 6.0, 62.0, 78.0
# LEG313 (DEC150): quanta della crescita che manca alla sua età resta da fare a un giovane della classe
CRESCITA_MANCANTE = (0.2, 0.8)
# LEG233 (DEC99): a fine estate il computer cambia una riserva con uno svincolato che oggi vale almeno 8 di più
SCARTO_PANCHINA = 8.0
CAMBI_PANCHINA = 3                  # al massimo, per club e per estate
CONSIDERATI_PANCHINA = 60           # gli svincolati che il club guarda: i migliori di oggi per stima pubblica
# LEG022, DEC56: formati della lotteria, scelti a inizio carriera. Moderna (NBA dal 2019): prime 4 scelte tra le 14
# peggiori fuori dai playoff; 1994 (NBA 1994-2018, pesi su 1000): prime 3 scelte tra le 14 peggiori; 1985: tutte le
# squadre fuori dai playoff con la stessa probabilità, tutto il loro ordine estratto; nessuna: ordine inverso.
LOTTERIA_PESI = (14, 14, 14, 12.5, 10.5, 9, 7.5, 6, 4.5, 3, 2, 1.5, 1, 0.5)
LOTTERIA_SCELTE = 4
MODERNA, NOVANTAQUATTRO, OTTANTACINQUE, NESSUNA = "moderna", "1994", "1985", "nessuna"
TRE_DUE_UNO = "2027"
TORNEO = "torneo"                   # LEG261: le prime 4 scelte si vincono in campo
LOTTERIE = {
    MODERNA: (LOTTERIA_PESI, LOTTERIA_SCELTE),
    NOVANTAQUATTRO: ((250, 199, 156, 119, 88, 63, 43, 28, 17, 11, 8, 7, 6, 5), 3),
    OTTANTACINQUE: (None, None),
    TORNEO: ((1,) * 16, 4),         # per le previsioni: chi è fuori dai playoff ha le stesse possibilità
}
NOMI_LOTTERIE = {MODERNA: "Moderna (NBA dal 2019)", TRE_DUE_UNO: "3-2-1 (NBA dal 2027)", NOVANTAQUATTRO: "1994–2018",
                 OTTANTACINQUE: "1985", TORNEO: "Torneo per la prima scelta", NESSUNA: "Nessuna"}
# LEG165, DEC61: lotteria 3-2-1 (NBA dal 2027). In lotteria chi è fuori da playoff e play-in (3 palline; le tre
# peggiori, «retrocesse», una in meno), le ultime due del play-in (2 palline) e chi perde la gara tra le prime due del
# play-in (1 pallina); senza play-in chi è fuori dai playoff. Si estrae tutto l'ordine della lotteria. Le retrocesse
# non scendono nell'ultimo quarto della lotteria (NBA: non oltre la 12ª su 16; DEC61, scelta dell'utente); la scelta
# di un club non esce prima in due draft di fila né tra le prime 5 in tre draft di fila.
PALLINE, PALLINE_RETROCESSE, PALLINE_PLAY_IN, PALLINE_PERDENTE = 3, 2, 2, 1
RETROCESSE = 3
PARTE_LIBERA = 0.75                 # le retrocesse non scendono oltre i 3/4 della lotteria (12 su 16)
PRIME_RISERVATE = 5                 # non tra le prime 5 in tre draft di fila


class Lotteria(NamedTuple):
    """Chi va in lotteria, dal peggiore, con i pesi, quante scelte si estraggono, quante retrocesse e la loro scelta
    più bassa (LEG022, LEG165)."""
    partecipanti: list
    pesi: tuple
    estratte: int
    retrocesse: int
    limite: int


class Ordine(NamedTuple):
    """L'ordine del draft annuale: primo e secondo giro, le estratte e l'ordine prima della lotteria (LEG022)."""
    primo: list
    secondo: list
    estratte: list
    base: list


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


def bacino_oggi(giocatori, oggi, rnd):
    """LEG166, DEC62: nelle carriere della stagione 2026-27 il bacino sono i giocatori veri di quella stagione, tutti,
    con l'età vera e il valore di oggi: il picco è il valore di oggi più la crescita che manca e il declino già
    avvenuto, così il valore d'ingresso è proprio quello di oggi; sotto i 25 anni il potenziale si apre attorno a quel
    picco (LEG028). Gli altri giocatori della carriera (gli inventati) sono la riserva. oggi: id → {eta, valore}."""
    bacino = [giocatori[i] for i in sorted(oggi) if i in giocatori]
    riserva = [g for i, g in sorted(giocatori.items()) if i not in oggi]
    for g in bacino:
        g.imposta_eta(oggi[g.id]["eta"])
        g.picco = oggi[g.id]["valore"] + g.deficit + g.declino
        if g.eta < gm.ETA_POTENZIALE:
            gm.apri_potenziale(g, rnd)
    return bacino, riserva


class Candidati:
    """Giocatori ancora liberi, per posizione, ordinati per stima pubblica (o per un altro voto)."""

    def __init__(self, giocatori, voto=club.stima_pubblica):
        self.per_posizione = {p: sorted((g for g in giocatori if g.posizione == p),
                                        key=lambda g: (-voto(g), g.id)) for p in c.POSIZIONI}
        self.presi = set()

    def migliori(self, ruolo, n=CANDIDATI_PER_POSIZIONE, esclusi=()):
        """I migliori n liberi per ciascuna posizione del ruolo, senza gli esclusi (id)."""
        return [g for p in c.POSIZIONI if c.RUOLO[p] == ruolo for g in self.migliori_posizione(p, n, esclusi)]

    def migliori_posizione(self, posizione, n, esclusi=()):
        esito = []
        for g in self.per_posizione[posizione]:
            if g.id not in self.presi and g.id not in esclusi:
                esito.append(g)
                if len(esito) == n:
                    break
        return esito

    def rimasti(self):
        return [g for p in c.POSIZIONI for g in self.per_posizione[p] if g.id not in self.presi]


def incarichi(s, candidati, rnd, nazioni, scelti=()):
    """LEG081: i 20 incarichi del capo osservatore del club: prima i giocatori scelti dall'utente, poi quelli che il
    club ritiene più interessanti (con la sua stima) tra i candidati che conosce meno di 80. Senza capo osservatore
    lavorano i suoi aiutanti, con i valori di un posto vuoto. Quelli già cominciati nella stagione si finiscono
    (LEG272). Il club dell'utente si ricorda che cosa sapeva prima (Squadra.rapporti). Restituisce gli osservati."""
    pezzi, liberi = cn.da_finire([g.id for g in scelti], s.osservazioni)
    osservati = [g for g in scelti if g.id in pezzi]
    altri = [g for g in candidati if g.id not in pezzi and g.squadra != s.numero]
    osservati += cn.da_osservare(s.conoscenza, altri, lambda g: club.stima(s, g, rnd), liberi)
    s.rapporti = []
    for g in osservati:
        x = avanza_incarico(s, g, pezzi.get(g.id, 1.0), nazioni)
        if s.utente:
            s.rapporti.append({"id": g.id, "prima": x["prima"], "quota": x["quota"], "tuo": g.id in pezzi})
    s.osservazioni = {}
    return osservati


def avanza_incarico(s, g, pezzo, nazioni):
    """LEG081, LEG272: il capo osservatore del club fa un pezzo (1 = tutto) dell'incarico su g. Restituisce il lavoro
    fatto fin qui."""
    o = s.staff.get(sf.OSSERVATORE)
    if g.id not in s.osservazioni:
        s.osservazioni[g.id] = cn.lavoro_nuovo(s.conoscenza, g)
    lavoro = s.osservazioni[g.id]
    cn.avanza(s.conoscenza, g, lavoro, pezzo, sf.valore(s, sf.OSSERVATORE, "attuale"),
              sf.valore(s, sf.OSSERVATORE, "sviluppo"), o.specialita if o is not None else "",
              cn.aree(nazioni.get(g.id, ())))
    return lavoro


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


def turni_annuali(giri_ordine, possessori, in_piu=()):
    """LEG021: ogni scelta la usa il club che la possiede ({(origine, giro): numero}, da risolvi_scelte). in_piu: i club
    con una scelta in più in fondo al primo giro (LEG256)."""
    turni = [(giro, s.numero, possessori[(s.numero, giro)])
             for giro, ordine in enumerate(giri_ordine, start=1) for s in ordine if (s.numero, giro) in possessori]
    prime = sum(1 for t in turni if t[0] == 1)
    turni[prime:prime] = [(1, k, k) for k in in_piu]
    return turni


def apri_annuale(giri_ordine, possessori, classe, in_piu=()):
    return Draft(turni=turni_annuali(giri_ordine, possessori, in_piu), candidati=Candidati(classe))


def posti(d, s):
    """Posti da coprire che contano per i ruoli ammessi: nel draft iniziale fino a 14."""
    return c.ROSA_COMPUTER - len(s.rosa) if d.iniziale else None


def normali(d):
    """I turni del draft senza la scelta in più di chi ha vinto la coppa (LEG256), che ha la stessa origine di quella
    normale e viene dopo: (numero, giro, origine, chi sceglie)."""
    viste = set()
    for k, (giro, origine, chi) in enumerate(d.turni, start=1):
        if (giro, origine) not in viste:
            viste.add((giro, origine))
            yield k, giro, origine, chi


def scelte_dai_turni(d, squadre, anno):
    """LEG296: a lotteria fatta protezioni e coppie sono risolte: ogni club ha, semplici, le scelte di questo draft che gli
    toccano e che non ha ancora usato. La scelta in più della coppa non si scambia e resta fuori."""
    restano = {}
    for k, giro, origine, chi in normali(d):
        if k > d.indice:
            restano.setdefault(chi, []).append(club.Scelta(origine, giro, anno))
    for s in squadre:
        s.scelte = [x for x in s.scelte if x.anno != anno] + restano.get(s.numero, [])


def turni_dalle_scelte(d, squadre, anno):
    """LEG296: dopo uno scambio, i turni che mancano toccano a chi ha adesso la scelta."""
    di = {(x.giro, x.origine): s.numero for s in squadre for x in s.scelte if x.anno == anno}
    for k, giro, origine, chi in list(normali(d)):
        if k > d.indice:
            d.turni[k - 1] = (giro, origine, di.get((giro, origine), chi))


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


def nuove_scelte(squadre, giri, anno):
    """LEG024, DEC57: alla creazione ogni club ha le sue scelte dei 7 draft annuali a partire da quello che chiude la
    stagione «anno»."""
    for s in squadre:
        s.scelte = [club.Scelta(s.numero, giro, a) for a in range(anno, anno + club.ANNI_SCELTE)
                    for giro in range(1, giri + 1)]


def rinnova_scelte(squadre, giri, anno):
    """LEG024, DEC57: dopo il draft che chiude la stagione «anno» le sue scelte spariscono e ogni club riceve le sue
    del draft 7 stagioni più in là."""
    nuovo = anno + club.ANNI_SCELTE
    for s in squadre:
        s.scelte = [x for x in s.scelte if x.anno > anno] + [club.Scelta(s.numero, giro, nuovo)
                                                             for giro in range(1, giri + 1)]


def allinea_giri(squadre, giri):
    """LEG246: dopo un voto sui giri del draft spariscono le scelte dei giri tolti, di chiunque siano, e ogni club riceve
    le sue dei giri nuovi, per tutti e 7 i draft."""
    anno = prossimo_draft(squadre)
    for s in squadre:
        s.scelte = [x for x in s.scelte if x.giro <= giri]
    ci_sono = {x.giro for s in squadre for x in s.scelte}
    for s in squadre:
        s.scelte += [club.Scelta(s.numero, giro, a) for a in range(anno, anno + club.ANNI_SCELTE)
                     for giro in range(1, giri + 1) if giro not in ci_sono]


def prossimo_draft(squadre):
    """Il draft delle scelte più vicine: quello che chiude la stagione in corso, o la prossima dopo il suo draft."""
    return min((x.anno for s in squadre for x in s.scelte), default=0)


def impegnate(squadre):
    """LEG162: le scelte semplici (origine, giro, anno) su cui ricade una protezione ancora da risolvere."""
    return {k for s in squadre for x in s.scelte for k in x.impegni()}


def risolvi_scelte(squadre, anno, primo, secondo=(), terzo=(), in_piu=0):
    """LEG024, LEG162, LEG163 (DEC57, DEC58): chi usa ogni scelta del draft che chiude la stagione «anno», dato
    l'ordine dei giri (club d'origine). Le scelte semplici vanno a chi le ha; la migliore e la peggiore tra due
    a chi le ha, secondo il loro numero dopo la lotteria; una protetta che cade tra le protette resta al club
    d'origine, e chi la aveva riceve, secondo «poi», la sua scelta del primo giro dell'anno dopo (libera o con la
    stessa protezione, fino a 3 volte), la sua del secondo giro dello stesso draft, o niente. Sposta le scelte
    dell'anno dopo che passano di mano. Restituisce ({(origine, giro): numero di chi sceglie}, esiti) con gli esiti
    delle protette e delle coppie: {giro, origine, numero, chi, testo}. in_piu: scelte in fondo al primo giro che non
    sono di nessun draft (LEG256): spostano i numeri dei giri dopo."""
    per_numero = {s.numero: s for s in squadre}
    n = len(squadre)
    numero = {(s.numero, 1): i for i, s in enumerate(primo, start=1)}
    numero.update({(s.numero, giro): (giro - 1) * n + in_piu + i for giro, ordine in ((2, secondo), (3, terzo))
                   for i, s in enumerate(ordine, start=1)})
    possessori, esiti, protette, coppie = {}, [], [], []
    for s in squadre:
        for x in s.scelte:
            if x.anno != anno or (x.origine, x.giro) not in numero:
                continue
            if x.quale:
                coppie.append((s, x))
            elif x.protezione:
                protette.append((s, x))
            else:
                possessori[(x.origine, x.giro)] = s.numero
    for s, x in coppie:
        k1, k2 = numero[(x.origine, x.giro)], numero[(x.altra, x.giro)]
        migliore, peggiore = (x.origine, x.altra) if k1 < k2 else (x.altra, x.origine)
        presa = migliore if x.quale == club.MIGLIORE else peggiore
        possessori[(presa, x.giro)] = s.numero
        esiti.append({"giro": x.giro, "origine": presa, "numero": numero[(presa, x.giro)], "chi": s.numero,
                      "testo": "la migliore delle due" if x.quale == club.MIGLIORE else "la peggiore delle due"})
    for s, x in protette:
        o = per_numero[x.origine]
        k = numero[(x.origine, 1)]
        if k > x.protezione:
            possessori[(x.origine, 1)] = s.numero
            esiti.append({"giro": 1, "origine": x.origine, "numero": k, "chi": s.numero,
                          "testo": f"protetta 1–{x.protezione}: passa"})
            continue
        possessori[(x.origine, 1)] = x.origine
        testo = f"protetta 1–{x.protezione}: resta al club d'origine"
        dopo = club.Scelta(x.origine, 1, anno + 1)
        if x.poi in (club.LIBERA, club.STESSA) and not (x.poi == club.STESSA
                                                         and x.slittamenti >= club.SLITTAMENTI):
            if dopo in o.scelte:
                o.scelte.remove(dopo)
                s.scelte.append(dopo if x.poi == club.LIBERA else
                                club.Scelta(x.origine, 1, anno + 1, protezione=x.protezione, poi=club.STESSA,
                                            slittamenti=x.slittamenti + 1))
                testo += (", in cambio la sua del 1° giro del draft dopo"
                          + (" con la stessa protezione" if x.poi == club.STESSA else ""))
            else:
                testo += ", ma la scelta dell'anno dopo non c'è più"
        elif x.poi in (club.SECONDO, club.STESSA) and (x.origine, 2) in numero:
            possessori[(x.origine, 2)] = s.numero
            testo += ", in cambio la sua del 2° giro"
        else:
            testo += ": il debito si estingue"
        esiti.append({"giro": 1, "origine": x.origine, "numero": k, "chi": x.origine, "testo": testo,
                      "creditore": s.numero})
    return possessori, esiti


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
    scelte si estraggono: (partecipanti, pesi, estratte). Senza lotteria nessun partecipante. Non per la 3-2-1, che
    guarda anche il play-in (in_lotteria)."""
    modo = modo_lotteria(modo)
    if modo == TRE_DUE_UNO:
        raise ValueError("la lotteria 3-2-1 si prepara con in_lotteria")
    if modo == NESSUNA:
        return [], (), 0
    pesi, estratte = LOTTERIE[modo]
    if pesi is None:                        # 1985: tutte uguali, tutto l'ordine estratto
        return list(fuori), (1,) * len(fuori), len(fuori)
    partecipanti = list(fuori[:len(pesi)])
    return partecipanti, tuple(pesi[:len(partecipanti)]), min(estratte, len(partecipanti))


def pesi_321(fuori, play_in, gruppi=1):
    """LEG165: palline dal peggiore della lotteria 3-2-1 con «fuori» club fuori da playoff e play-in: le retrocesse,
    gli altri fuori, poi (con il play-in) decima, nona e chi perde la gara tra le prime due (di ogni conference,
    LEG259). Restituisce (pesi, quante retrocesse)."""
    retrocesse = min(RETROCESSE, fuori)
    pesi = ((PALLINE_RETROCESSE,) * retrocesse + (PALLINE,) * (fuori - retrocesse)
            + (((PALLINE_PLAY_IN,) * 2 * gruppi + (PALLINE_PERDENTE,) * gruppi) if play_in else ()))
    return pesi, retrocesse


def limite_retrocesse(quanti, retrocesse):
    """DEC61: la scelta più bassa che una retrocessa può avere con «quanti» club in lotteria: mai nell'ultimo quarto
    (12 su 16, 7 su 9, 13 su 17), e almeno tante quante le retrocesse."""
    return max(retrocesse, int(PARTE_LIBERA * quanti + 0.5))


def misura_321(squadre, qualificate, play_in, gruppi=1):
    """LEG165: (pesi, retrocesse, limite) della lotteria 3-2-1 di una lega, senza sapere chi ci sarà."""
    pesi, retrocesse = pesi_321(squadre - qualificate - (2 * gruppi if play_in else 0), play_in, gruppi)
    return pesi, retrocesse, limite_retrocesse(len(pesi), retrocesse)


def protezioni_vietate(modo, squadre, qualificate, play_in, gruppi=1):
    """LEG165: con la lotteria 3-2-1 non si danno protezioni dal limite delle retrocesse alla penultima della
    lotteria (NBA: da 1–12 a 1–15). Restituisce (da, a), o None."""
    if modo_lotteria(modo) != TRE_DUE_UNO:
        return None
    pesi, _, limite = misura_321(squadre, qualificate, play_in, gruppi)
    return (limite, len(pesi) - 1) if limite <= len(pesi) - 1 else None


def numero_di(s):
    return getattr(s, "numero", s)


def in_lotteria(modo, classifica, ai_playoff, f=None, perdente=None):
    """LEG022, LEG165: chi va in lotteria nel formato della carriera (DEC56, DEC61), dal peggiore, con i pesi, quante
    scelte si estraggono, quante retrocesse e la loro scelta più bassa: Lotteria(partecipanti, pesi, estratte,
    retrocesse, limite). classifica: dal primo all'ultimo (club o numeri); ai_playoff: i numeri di chi è ai playoff;
    f: il formato dei playoff (serve alla 3-2-1); perdente: chi ha perso la gara tra le prime due del play-in, None
    finché non si gioca (si fa conto che perda la peggio piazzata); con le conference (LEG259) un elenco, uno per
    conference."""
    modo = modo_lotteria(modo)
    if modo != TRE_DUE_UNO:
        fuori = [s for s in classifica[::-1] if numero_di(s) not in ai_playoff]
        partecipanti, pesi, estratte = lotteria_di(modo, fuori)
        return Lotteria(partecipanti, pesi, estratte, 0, len(partecipanti))
    if f is None:
        raise ValueError("la lotteria 3-2-1 vuole il formato dei playoff")
    classifica = list(classifica)
    persi = {numero_di(x) for x in (perdente if isinstance(perdente, (list, tuple)) else [perdente]) if x is not None}
    chi, d = {numero_di(s): s for s in classifica}, f.dirette
    gruppi = [[chi[k] for k in g] for g in f.gruppi(list(chi))]
    dopo = {numero_di(s) for g in gruppi for s in g[f.play_in:]}
    fuori = [s for s in classifica[::-1] if numero_di(s) in dopo]
    partecipanti = list(fuori)
    if f.con_play_in:
        none = [s for g in gruppi for s in g[d + 2:d + 4]]
        partecipanti += [s for s in classifica[::-1] if s in none] if f.conference else none[::-1]
        ultime = [next((s for s in g[d:d + 2] if numero_di(s) in persi), g[d + 1]) for g in gruppi]
        partecipanti += [s for s in classifica[::-1] if s in ultime]
    pesi, retrocesse = pesi_321(len(fuori), f.con_play_in, f.quanti)
    return Lotteria(partecipanti, pesi, len(partecipanti), retrocesse,
                    limite_retrocesse(len(partecipanti), retrocesse))


def riservate_321(precedenti, partecipanti):
    """LEG165: {numero del club: prima scelta che può avere}: chi ha avuto la prima scelta nel draft prima non la
    può riavere, chi ha avuto una delle prime 5 nei due draft prima non può riaverne una (vale per la scelta del club,
    chiunque la abbia). precedenti: gli ordini del primo giro dei draft prima, dal più recente."""
    esito = {}
    for s in partecipanti:
        k = numero_di(s)
        if len(precedenti) >= 2 and all(k in o[:PRIME_RISERVATE] for o in precedenti[:2]):
            esito[k] = PRIME_RISERVATE + 1
        elif precedenti and precedenti[0][:1] == [k]:
            esito[k] = 2
    return esito


def fattibile(rimasti, k, minimo, massimo):
    """Si possono dare ai «rimasti» le scelte da k in poi, ognuno tra il suo minimo e il suo massimo? Ogni scelta va,
    tra chi la può avere, a chi ha il massimo più basso."""
    liberi = list(rimasti)
    for numero in range(k, k + len(liberi)):
        possibili = [i for i in liberi if minimo[i] <= numero]
        if not possibili:
            return False
        i = min(possibili, key=lambda j: (massimo[j], j))
        if massimo[i] < numero:
            return False
        liberi.remove(i)
    return True


def vincoli_321(lot, riservate):
    """LEG165: (minimo, massimo) della scelta di ogni partecipante: le riservate e il limite delle retrocesse. Se
    insieme non si possono rispettare (solo in lotterie piccole) cede prima il limite, poi le riservate."""
    n = len(lot.partecipanti)
    minimi = [riservate.get(numero_di(s), 1) for s in lot.partecipanti]
    massimi = [lot.limite if i < lot.retrocesse else n for i in range(n)]
    for minimo, massimo in ((minimi, massimi), (minimi, [n] * n), ([1] * n, massimi), ([1] * n, [n] * n)):
        if fattibile(range(n), 1, minimo, massimo):
            return minimo, massimo
    return [1] * n, [n] * n


def candidati_321(lot, rimasti, k, minimo, massimo):
    """Chi può avere la scelta k, tra i rimasti, perché gli altri trovino ancora posto."""
    return [i for i in rimasti if minimo[i] <= k <= massimo[i]
            and fattibile([j for j in rimasti if j != i], k + 1, minimo, massimo)]


def prima_321(lot, riservate):
    """LEG165: probabilità della prima scelta di ogni partecipante (in percentuale)."""
    minimo, massimo = vincoli_321(lot, riservate)
    candidati = candidati_321(lot, range(len(lot.partecipanti)), 1, minimo, massimo)
    totale = sum(lot.pesi[i] for i in candidati) or 1
    return [100.0 * lot.pesi[i] / totale if i in candidati else 0.0 for i in range(len(lot.partecipanti))]


def estrai_321(lot, rnd, riservate):
    """LEG165: tutto l'ordine della lotteria 3-2-1, una scelta alla volta dalla prima, ognuna a una pallina estratta
    tra chi la può avere."""
    minimo, massimo = vincoli_321(lot, riservate)
    rimasti = list(range(len(lot.partecipanti)))
    estratte = []
    for k in range(1, len(rimasti) + 1):
        candidati = candidati_321(lot, rimasti, k, minimo, massimo)
        i = rnd.choices(candidati, weights=[lot.pesi[j] for j in candidati])[0]
        rimasti.remove(i)
        estratte.append(lot.partecipanti[i])
    return estratte


def ordine_annuale(classifica, ai_playoff, lotteria, rnd, f=None, perdente=None, precedenti=(), torneo=()):
    """LEG022: prima chi è fuori dai playoff in ordine inverso di classifica, poi chi c'è in ordine inverso di regular
    season; le prime scelte del primo giro a lotteria tra chi è fuori dai playoff, secondo il formato (DEC56). Il
    secondo giro va in ordine inverso, senza lotteria. Con la 3-2-1 (LEG165) la lotteria decide tutto il suo ordine,
    poi chi non c'è in ordine inverso di regular season; al secondo giro prima chi era in lotteria in ordine inverso
    di quello uscito, poi gli altri come al primo. Con il torneo (LEG261) le prime scelte sono di chi le ha vinte in campo
    («torneo»: i numeri dei club, dal primo). Restituisce Ordine(primo giro, secondo giro, estratte, ordine
    prima della lotteria)."""
    if modo_lotteria(lotteria) == TRE_DUE_UNO:
        lot = in_lotteria(lotteria, classifica, ai_playoff, f, perdente)
        resto = [s for s in classifica[::-1] if s not in lot.partecipanti]
        estratte = estrai_321(lot, rnd, riservate_321(precedenti, lot.partecipanti))
        return Ordine(estratte + resto, estratte[::-1] + resto, estratte, list(lot.partecipanti) + resto)
    fuori = [s for s in classifica[::-1] if s.numero not in ai_playoff]
    dentro = [s for s in classifica[::-1] if s.numero in ai_playoff]
    base = fuori + dentro
    estratte = []
    partecipanti, pesi, quante = lotteria_di(lotteria, fuori)
    if modo_lotteria(lotteria) == TORNEO:
        chi = {s.numero: s for s in fuori}
        estratte = [chi[k] for k in torneo[:quante]]
    elif partecipanti:
        pesi = list(pesi)
        for _ in range(quante):
            i = rnd.choices(range(len(partecipanti)), weights=pesi)[0]
            estratte.append(partecipanti.pop(i))
            pesi.pop(i)
    primo = estratte + [s for s in base if s not in estratte]
    return Ordine(primo, base, estratte, base)


def quanti_in_classe(squadre, giri):
    """LEG021: giocatori della classe di un draft annuale."""
    return round(giri * squadre * CANDIDATI_PER_SCELTA)


def rinforzo(picco):
    """LEG232: punti in più al picco di un giovane della classe: 6 fino a 62, poi scendono fino a 0 a 78. L'ordine tra
    due giovani non cambia mai."""
    return RINFORZO * max(0.0, min(1.0, (RINFORZO_FINE - picco) / (RINFORZO_FINE - RINFORZO_PIENO)))


def matura(g, rnd):
    """LEG313: quanto è già pronto un giovane della classe: gli manca solo una parte, a caso, della crescita della sua età.
    Il picco e il potenziale non cambiano: cambia quanto vale il giorno del draft."""
    g.deficit *= rnd.uniform(*CRESCITA_MANCANTE)


def estrai_classe(riserva, richiesti, rnd):
    """LEG021: classe del prossimo draft, presa a caso dalla riserva, età round(triangolare(18, 22, 19)). Il picco dei
    meno forti sale (LEG232), e con lui il valore d'ingresso e la forbice del potenziale; ognuno è più o meno pronto
    (LEG313)."""
    rnd.shuffle(riserva)
    classe = riserva[:richiesti]
    del riserva[:len(classe)]
    for g in classe:
        g.picco += rinforzo(g.picco)
        g.imposta_eta(round(rnd.triangular(*ETA_CLASSE)), rnd)
        matura(g, rnd)
    return classe


def taglia_esuberi(s, rnd, liberi, protetti=()):
    """LEG025: sopra i 15, o i posti votati dalla lega (LEG246), il club taglia chi vale meno per lui, lasciando spazio ai
    ruoli sotto il minimo e contando anche quanto resterebbe scoperta la sua posizione; metà dello stipendio resta nel
    monte (LEG089, LEG251). Finché c'è un altro da tagliare restano chi gioca davvero e i protetti (id: le prime scelte
    dell'estate, DEC100). Restituisce i tagliati."""
    tagliati = []
    mancanti = sum(max(0, c.MINIMI[r] - s.conta(r)) for r in c.RUOLI)
    while len(s.rosa) > s.posti - mancanti:
        tagliabili = [g for g in s.rosa if s.conta(g.ruolo) > c.MINIMI[g.ruolo]]
        restano = club.in_rotazione(c.rotazione(s.rosa, lambda g: g.valore)).union(protetti)
        tagliabili = [g for g in tagliabili if g.id not in restano] or tagliabili
        tagliabili = [g for g in tagliabili if not club.taglio_caro(s, g)] or tagliabili
        peggiore = min(tagliabili, key=lambda g: (club.stima(s, g, rnd) + club.BONUS_POSIZIONE
                                                  * club.bisogno_posizione(g, s.copertura(escluso=g)), g.id))
        liberi.append(club.taglia(s, peggiore))
        tagliati.append(peggiore)
    return tagliati


def rinnova_panchine(ordine, liberi, rnd, protetti=()):
    """LEG233: nell'ordine del draft ogni club del computer cambia fino a 3 riserve con svincolati dello stesso ruolo
    che oggi, secondo lui, valgono almeno 8 di più e almeno quanto la riserva può ancora diventare. Prima il cambio che
    rende di più. Riserva è chi resta fuori dalla rotazione, quella vera e quella che farebbe il club con le sue stime:
    chi gioca non si taglia per un giudizio sbagliato. Non si tagliano i protetti (id: le prime scelte dell'estate). Il
    club non riprende chi ha tagliato (LEG268) né chi lo ha lasciato troppo scontento (LEG153).
    Restituisce (svincolati rimasti, cambi)."""
    liberi, cambi = list(liberi), 0
    for s in ordine:
        if s.utente:
            continue
        for _ in range(CAMBI_PANCHINA):
            visti = {g.id: club.stima_attuale(s, g, rnd) for g in s.rosa}
            dentro = (club.in_rotazione(c.rotazione(s.rosa, lambda g: visti[g.id]))
                      | club.in_rotazione(c.rotazione(s.rosa, lambda g: g.valore)))
            soglie = {}
            for g in s.rosa:
                if g.id not in dentro and g.id not in protetti and not club.taglio_caro(s, g):
                    soglia = max(visti[g.id] + SCARTO_PANCHINA, club.tetto_visto(g, visti[g.id]))
                    soglie.setdefault(g.ruolo, []).append((soglia, g))
            migliore = None
            for x in sorted(liberi, key=lambda x: (-cn.pubblico(x), x.id))[:CONSIDERATI_PANCHINA]:
                if club.ha_tagliato(s, x) or (x.ex_squadra == s.numero and um.fedelta(x.umore) is None):
                    continue
                v = club.stima_attuale(s, x, rnd)
                for soglia, g in soglie.get(x.ruolo, ()):
                    chiave = (v - visti[g.id], x.id, g.id)
                    if v >= soglia and (migliore is None or chiave > migliore[0]):
                        migliore = chiave, x, g
            if migliore is None:
                break
            _, x, g = migliore
            liberi.remove(x)
            liberi.append(club.taglia(s, g))
            prendi(s, x)
            cambi += 1
    return liberi, cambi


def completa_rose(ordine, liberi, riserva, rnd):
    """LEG026: nell'ordine del draft, prima chi è sotto un minimo di ruolo (obbligatorio), poi il computer fino a 14
    (l'utente fino a 12), con il punteggio del draft; il computer guarda il valore di oggi, senza la crescita che verrà
    (LEG233). Nessuno riprende chi ha tagliato (LEG268). Se mancano svincolati del ruolo, un'integrazione dalla riserva
    con il profilo più basso. Restituisce (svincolati rimasti, conteggi)."""
    mercato = Candidati(liberi)
    conte = {"firme": 0, "integrazioni": 0, "carenze": 0}

    def sotto_minimo(s):
        return [r for r in c.RUOLI if s.conta(r) < c.MINIMI[r]]

    while True:
        da_completare = [s for s in ordine if sotto_minimo(s) or len(s.rosa) < s.obiettivo_rosa]
        if not da_completare:
            break
        mosse = 0
        for s in da_completare:
            ammessi = sotto_minimo(s) or ruoli_ammessi(s, s.obiettivo_rosa - len(s.rosa))
            disponibili = [g for r in ammessi for g in mercato.migliori(r, esclusi=s.tagliati)]
            if disponibili:
                copertura = s.copertura()
                quanto = club.stima if s.utente else club.stima_attuale
                g = max(disponibili, key=lambda g: (club.punteggio(s, g, rnd, copertura, quanto), g.id))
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

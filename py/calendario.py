"""Calendario, classifica, Final Eight, play-in e playoff (SPECIFICA, sezione 4, «Lega, rose e calendario»; DEC03).

Le gare le gioca una funzione passata da fuori, gioca(casa, ospite, neutro, turno) → (punti di casa, punti
dell'ospite, supplementari): in stagione è il motore partita, oppure, senza motore (Regole.motore falso), il risultato
estratto dalla forza (LEG018, da_forze): scarto di punti normale attorno a PUNTI_PER_FORZA × differenza di forza più il
fattore campo; in parità, supplementari da 5 minuti. Le squadre sono indicate con il loro numero.

Final Eight e playoff sono un Tabellone che si gioca una giornata alla volta (DEC31): in una giornata ogni serie aperta
del turno gioca la sua gara successiva, e quando il turno è finito si apre il successivo. Il play-in si gioca in due
giornate. Così l'app può fermarsi dopo ogni gara e la simulazione gioca tutto con le stesse funzioni.

La coppa dipende dal numero di squadre (DEC35): da 16 in su Final Eight, sotto Final Four. Ci va chi è davanti nella
classifica della coppa (DEC126, LEG274): 4 giornate della prima metà, estratte prima della stagione. I playoff si scelgono a
inizio carriera (DEC51, LEG158): 4, 8 o 16 squadre, con o senza il play-in per gli ultimi due posti; se non si sceglie,
come prima, da 16 squadre in su prime 6 ai playoff e play-in tra 7ª e 10ª, sotto prime 2 e play-in tra 3ª e 6ª. Con un
numero dispari di squadre ogni giornata una riposa. Le funzioni che ricevono una classifica (di tutte le squadre) ne
ricavano la coppa dalla lunghezza; i playoff li ricevono dal formato, o li ricavano come prima.
"""
import math
from dataclasses import dataclass, field, replace
from datetime import date, timedelta

import costanti as c

# LEG018: risultato estratto dalla forza, quando le partite non le gioca il motore
PUNTI_PER_FORZA = 2.0
FATTORE_CAMPO = 2.5
SCARTO_DEVIAZIONE = 12.0
PUNTI_MEDI = 110.0            # per squadra in una gara
TOTALE_DEVIAZIONE = 14.0      # deviazione dei punti totali di una gara
SUPPLEMENTARE_PUNTI = 11.0    # per squadra in un supplementare
SUPPLEMENTARE_DEVIAZIONE = 3.0

# LEG008: serie al meglio di 7 con campo 2-2-1-1-1
VITTORIE_SERIE = 4
CAMPO_SERIE = (True, True, False, False, True, False, True)   # True = in casa della meglio piazzata
PLAYIN_NOME, PLAYOFF_NOME = "Play-in", "Playoff"
FINALE = "Finale"


# Tabelloni di coppa e playoff: primo turno per posizione (la meglio piazzata contro la peggiore), poi le vincenti
# delle prime due coppie, delle seconde due e così via (LEG007, LEG008; 16 squadre: DEC51)
ACCOPPIAMENTI = {
    4: ((1, 4), (2, 3)),
    8: ((1, 8), (4, 5), (2, 7), (3, 6)),
    16: ((1, 16), (8, 9), (5, 12), (4, 13), (3, 14), (6, 11), (7, 10), (2, 15)),
}
NOMI_TURNI = {4: ("Semifinali", FINALE), 8: ("Quarti", "Semifinali", FINALE),
              16: ("Ottavi", "Quarti", "Semifinali", FINALE)}
# LEG259: con le conference i primi turni sono dentro Est e Ovest, la finale tra le due campionesse
NOMI_CONFERENCE = {8: ("Semifinali di conference", "Finali di conference", FINALE),
                   16: ("Primo turno", "Semifinali di conference", "Finali di conference", FINALE)}
EST, OVEST = "Est", "Ovest"
VITTORIE_PRIMO = {5: 3, 7: 4}                # LEG257: gare vinte che servono al primo turno, al meglio di 5 o di 7
POSTO = {4: "Quarto posto", 8: "Ottavo posto", 16: "Sedicesimo posto"}
SQUADRE_PLAYOFF = tuple(ACCOPPIAMENTI)       # DEC51: le scelte a inizio carriera
GIRONI = (2, 3, 4)                           # DEC60, LEG164: incontri tra due club in regular season
SQUADRE_GRANDE = 16


@dataclass(frozen=True)
class Formato:
    """LEG007, LEG008, DEC35, DEC51: la coppa di metà stagione, secondo il numero di squadre, e i playoff, scelti a
    inizio carriera. Con il play-in le ultime due teste di serie dei playoff vengono dal play-in tra le quattro
    squadre dopo le dirette (7ª-8ª e 9ª-10ª, poi la perdente della prima contro la vincente della seconda)."""
    coppa: str                # nome della coppa di metà stagione
    squadre_coppa: int        # squadre nella coppa: 8 o 4
    squadre_playoff: int      # squadre nei playoff: 4, 8 o 16
    con_play_in: bool = True
    primo_turno: int = 7      # LEG257: primo turno al meglio di 5 o di 7
    scelta: bool = False      # LEG258: al primo turno le migliori scelgono l'avversario
    est: tuple = ()           # LEG259: i club dell'Est; vuoto senza conference

    @property
    def conference(self):
        return bool(self.est)

    @property
    def quanti(self):
        """Quante classifiche danno posti ai playoff: una, o due con le conference (LEG259)."""
        return 2 if self.est else 1

    @property
    def per_gruppo(self):
        """Squadre ai playoff da ogni classifica."""
        return self.squadre_playoff // self.quanti

    def gruppi(self, classifica):
        """Le classifiche che danno posti ai playoff: quella della lega, o Est e Ovest nello stesso ordine (LEG259)."""
        if not self.est:
            return [list(classifica)]
        return [[k for k in classifica if (k in self.est) == dentro] for dentro in (True, False)]

    @property
    def vittorie(self):
        """Vittorie che servono in ogni turno dei playoff (LEG008, LEG257)."""
        return (VITTORIE_PRIMO[self.primo_turno],) + (VITTORIE_SERIE,) * (len(self.turni) - 1)

    @property
    def turni_coppa(self):
        return NOMI_TURNI[self.squadre_coppa]

    @property
    def accoppiamenti_coppa(self):
        return ACCOPPIAMENTI[self.squadre_coppa]

    @property
    def qualificate(self):
        """Squadre nei playoff."""
        return self.squadre_playoff

    @property
    def dirette(self):
        """Squadre direttamente ai playoff (con le conference, da ognuna)."""
        return self.per_gruppo - 2 if self.con_play_in else self.per_gruppo

    @property
    def play_in(self):
        """Ultima posizione del play-in (le dirette, senza play-in)."""
        return self.dirette + 4 if self.con_play_in else self.dirette

    @property
    def accoppiamenti(self):
        """Primo turno dei playoff, per testa di serie (con le conference, di ognuna)."""
        return ACCOPPIAMENTI[self.per_gruppo]

    @property
    def turni(self):
        """Nomi dei turni dei playoff."""
        return (NOMI_CONFERENCE if self.est else NOMI_TURNI)[self.squadre_playoff]

    @property
    def turni_play_in(self):
        """Nomi delle gare del play-in: tre, o sei con le conference (nessuna senza play-in)."""
        if not self.con_play_in:
            return ()
        d, ultimo = self.dirette, POSTO[self.per_gruppo]
        prime = (f"{d + 1}-{d + 2}", f"{d + 3}-{d + 4}")
        if not self.est:
            return prime + (ultimo,)
        return (tuple(f"{nome}, {x}" for nome in (EST, OVEST) for x in prime)
                + tuple(f"{nome}, {ultimo.lower()}" for nome in (EST, OVEST)))


# LEG007, LEG008: Final Eight, prime 6 ai playoff, play-in tra 7ª e 10ª
GRANDE = Formato("Final Eight", 8, 8)
# DEC35: sotto le 16 squadre Final Four, prime 2 ai playoff, play-in tra 3ª e 6ª
PICCOLO = Formato("Final Four", 4, 4)


def playoff_possibili(squadre, con_play_in=True):
    """DEC51, LEG158: quante squadre possono andare ai playoff in una lega di queste dimensioni: almeno una deve
    restare fuori da playoff e play-in."""
    return [n for n in SQUADRE_PLAYOFF if squadre > n + (2 if con_play_in else 0)]


def playoff_base(squadre):
    """DEC35: le squadre ai playoff se non si sceglie: 8 da 16 squadre in su, 4 sotto."""
    return 8 if squadre >= SQUADRE_GRANDE else 4


def conference_possibili(squadre, playoff=0, con_play_in=True):
    """LEG259: due conference vogliono almeno 8 squadre ai playoff, e in ognuna almeno una deve restare fuori."""
    n = playoff or playoff_base(squadre)
    return n in NOMI_CONFERENCE and squadre // 2 > n // 2 + (2 if con_play_in else 0)


def formato(squadre, playoff=0, con_play_in=True, primo_turno=7, scelta=False, est=()):
    """Il formato di una lega con questo numero di squadre; playoff 0 vuol dire come prima (DEC35). Primo turno, scelta
    dell'avversario e conference (i club dell'Est) secondo i voti della lega (LEG257-LEG259)."""
    base = GRANDE if squadre >= SQUADRE_GRANDE else PICCOLO
    if primo_turno != 7 or scelta or est:
        return replace(formato(squadre, playoff, con_play_in), primo_turno=primo_turno, scelta=scelta,
                       est=tuple(est) if conference_possibili(squadre, playoff, con_play_in) else ())
    n = playoff or playoff_base(squadre)
    if n == base.squadre_playoff and con_play_in:
        return base
    if n not in playoff_possibili(squadre, con_play_in):
        raise ValueError(f"Con {squadre} squadre ai playoff possono andare "
                         f"{', '.join(map(str, playoff_possibili(squadre, con_play_in))) or 'nessuna'}"
                         f"{'' if con_play_in else ' senza play-in'}")
    return Formato(base.coppa, base.squadre_coppa, n, bool(con_play_in))


# LEG156: date del calendario (DEC46). Il motore gioca a giornate: le date servono per mostrare le gare, per «gioca fino a
# una data», per i 60 giorni della somma degli stipendi (LEG170) e per i giorni di riposo tra le gare (LEG286, LEG287). Ogni
# stagione ha le stesse date, quelle di una stagione di riferimento (2025-26, senza l'anno): andata dal martedì 21 ottobre
# alla domenica 11 gennaio e ritorno dal giovedì 22 gennaio alla domenica 12 aprile, con le giornate sparse in modo uniforme
# in ogni girone; tra i due gironi la coppa di metà stagione (quarti martedì 13 gennaio, semifinali mercoledì 14, finale
# giovedì 15; la Final Four solo le ultime due) e l'All-Star Weekend (DEC135: i giovani venerdì 16, le gare sabato 17,
# l'All-Star Game domenica 18); il play-in martedì 14 aprile (le prime due gare) e venerdì 17 (l'ultima); i playoff dalla
# domenica 19 aprile, una gara ogni 2 giorni e un turno ogni 16 (c'è posto per le 7 gare).
INIZIO_ANDATA, FINE_ANDATA = date(2025, 10, 21), date(2026, 1, 11)
INIZIO_RITORNO, FINE_RITORNO = date(2026, 1, 22), date(2026, 4, 12)
DATE_COPPA = (date(2026, 1, 13), date(2026, 1, 14), date(2026, 1, 15))   # le ultime tante quanti i turni
DATA_GIOVANI, DATA_GARE, DATA_ALL_STAR = date(2026, 1, 16), date(2026, 1, 17), date(2026, 1, 18)   # DEC76, DEC135
DATE_PLAY_IN = (date(2026, 4, 14), date(2026, 4, 17))
INIZIO_PLAYOFF = date(2026, 4, 19)
GIORNI_GARA, GIORNI_TURNO = 2, 16
# LEG286: il giorno di una gara dentro la sua giornata
QUOTA_STRETTE = 0.16           # quante gare, di solito, si giocano il giorno dopo un'altra (nella NBA circa il 17%)
PESO_STRETTA = 5.0             # … più probabili per chi ne ha avute meno di così
PESO_TROPPE = 0.6              # … meno per chi ne ha avute di più
PESO_TERZA = 0.01              # la terza gara in tre giorni
PESO_ULTIMO = 1.6              # l'ultimo giorno di una giornata, l'unico che può dare due gare in due giorni
MESI = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre",
        "novembre", "dicembre")


def dal_giorno(d):
    """Una data a parole con la preposizione: «dal 1° marzo», «dall'8 gennaio», «dal 20 gennaio»."""
    numero = {1: "dal 1°", 8: "dall'8", 11: "dall'11"}.get(d.day, f"dal {d.day}")
    return f"{numero} {MESI[d.month - 1]}"


def data_giornata(k, giornate):
    """LEG156: la data della giornata k (da 1) in una regular season di «giornate» giornate."""
    meta = giornate // 2
    if k <= meta:
        primo, ultimo, i, n = INIZIO_ANDATA, FINE_ANDATA, k - 1, meta
    else:
        primo, ultimo, i, n = INIZIO_RITORNO, FINE_RITORNO, k - meta - 1, giornate - meta
    if n <= 1:
        return primo
    return primo + timedelta(days=round(i * (ultimo - primo).days / (n - 1)))


def giornate_fino(giorno, giornate):
    """LEG156: quante giornate della regular season cadono entro quel giorno (compreso)."""
    return sum(1 for k in range(1, giornate + 1) if data_giornata(k, giornate) <= giorno)


def giorno_da_data(d):
    """LEG286: i giorni dall'inizio dell'andata: così stanno nei salvataggi i giorni delle gare."""
    return (d - INIZIO_ANDATA).days


def data_da_giorno(n):
    return INIZIO_ANDATA + timedelta(days=n)


def giorni_gare(calendario, rnd, fatte=0):
    """LEG286: il giorno di ogni gara, per giornata e nell'ordine del calendario. Una giornata va dalla sua data (LEG156) al
    giorno prima della giornata dopo; l'ultima di ogni girone si gioca tutta in un giorno. Nella finestra il giorno è a
    caso, ma due gare in due giorni capitano più spesso a chi ne ha avute meno, e tre in tre giorni quasi mai.
    fatte: le giornate già giocate nei salvataggi di prima di DEC134, che tengono la data che avevano."""
    n = len(calendario)
    meta, esito = n // 2, []
    prima, strette, quante = {}, {}, {}
    for k, gare in enumerate(calendario, start=1):
        da = giorno_da_data(data_giornata(k, n))
        fine = k in (meta, n) or k <= fatte
        giorni = range(da, da + 1 if fine else giorno_da_data(data_giornata(k + 1, n)))
        if k == meta + 1:
            prima, strette = {}, {}
        oggi = {}
        for i in rnd.sample(range(len(gare)), len(gare)):
            pesi = []
            for g in giorni:
                p = PESO_ULTIMO if g == giorni[-1] and len(giorni) > 1 else 1.0
                for club in gare[i]:
                    if g - prima.get(club, -9) == 1:
                        ne_mancano = quante.get(club, 0) < QUOTA_STRETTE * (k - 1)
                        p *= PESO_TERZA if strette.get(club) else PESO_STRETTA if ne_mancano else PESO_TROPPE
                pesi.append(p)
            oggi[i] = rnd.choices(giorni, pesi)[0]
        for i, g in oggi.items():
            for club in gare[i]:
                strette[club] = g - prima.get(club, -9) == 1
                quante[club] = quante.get(club, 0) + strette[club]
                prima[club] = g
        esito.append([oggi[i] for i in range(len(gare))])
    return esito


def passo_medio(k, giornate):
    """LEG287: i giorni che passano in media tra due giornate del girone della giornata k."""
    meta = giornate // 2
    primo, ultimo, n = (INIZIO_ANDATA, FINE_ANDATA, meta) if k <= meta else (INIZIO_RITORNO, FINE_RITORNO, giornate - meta)
    return (ultimo - primo).days / max(1, n - 1)


def data_coppa(turno, turni):
    """LEG156: la data del turno (da 1) della coppa di metà stagione che ha «turni» turni."""
    return DATE_COPPA[len(DATE_COPPA) - turni + turno - 1]


def data_play_in(gara, gruppi=1):
    """LEG156: la data della gara (da 1) del play-in: le prime due insieme, poi l'ultima (con due conference, LEG259, le
    prime quattro e le ultime due)."""
    return DATE_PLAY_IN[0 if gara <= 2 * gruppi else 1]


def data_playoff(turno, gara):
    """LEG156: la data della gara (da 1) di una serie del turno (da 1) dei playoff."""
    return INIZIO_PLAYOFF + timedelta(days=GIORNI_TURNO * (turno - 1) + GIORNI_GARA * (gara - 1))


def calendario(numeri, rnd):
    """LEG006: doppio turno con il metodo del cerchio, ordine mescolato. Restituisce 2(n − 1) giornate, ognuna un
    elenco di (casa, ospite); il ritorno ripete l'andata a campi invertiti. Con un numero dispari di squadre (DEC35)
    al cerchio si aggiunge un posto vuoto: chi ci capita riposa, e le giornate sono 2n, con un riposo a testa per
    girone. Per 3 o 4 incontri vedi calendario_gironi."""
    squadre = list(numeri)
    rnd.shuffle(squadre)
    if len(squadre) % 2:
        squadre.append(None)
    n = len(squadre)
    andata = []
    for giro in range(n - 1):
        giornata = []
        for i in range(n // 2):
            a, b = squadre[i], squadre[n - 1 - i]
            casa_a = (giro % 2 == 0) if i == 0 else ((giro + i) % 2 == 0)
            if a is not None and b is not None:
                giornata.append((a, b) if casa_a else (b, a))
        andata.append(giornata)
        squadre = [squadre[0], squadre[-1]] + squadre[1:-1]
    rnd.shuffle(andata)
    return andata + [[(o, k) for k, o in giornata] for giornata in andata]


def calendario_gironi(numeri, rnd, gironi=2):
    """LEG006, LEG164 (DEC60): la regular season con 2, 3 o 4 incontri tra ogni coppia di club. Si parte dal doppio
    turno (lo stesso, con lo stesso caso, di calendario); il terzo girone ripete le coppie dell'andata in un altro
    ordine, in campo neutro (la «casa» è solo il nome scritto per primo); il quarto e il quinto, per 4 incontri,
    sono un'altra andata in un altro ordine e il suo ritorno. Restituisce (giornate, giornate in campo neutro)."""
    giornate = calendario(numeri, rnd)
    andata = giornate[:len(giornate) // 2]
    neutre = set()
    if gironi == 3:
        terzo = rnd.sample(andata, len(andata))
        neutre = set(range(len(giornate), len(giornate) + len(terzo)))
        giornate = giornate + terzo
    elif gironi == 4:
        altra = rnd.sample(andata, len(andata))
        giornate = giornate + altra + [[(o, k) for k, o in g] for g in altra]
    elif gironi != 2:
        raise ValueError(f"incontri in regular season: {', '.join(map(str, GIRONI))}")
    return giornate, neutre


def gara(forza_casa, forza_ospite, rnd, neutro=False):
    """LEG018: (punti di casa, punti dell'ospite, supplementari)."""
    attesa = PUNTI_PER_FORZA * (forza_casa - forza_ospite) + (0.0 if neutro else FATTORE_CAMPO)
    scarto = rnd.gauss(attesa, SCARTO_DEVIAZIONE)
    totale = rnd.gauss(2 * PUNTI_MEDI, TOTALE_DEVIAZIONE)
    casa = round((totale + scarto) / 2)
    ospite = round((totale - scarto) / 2)
    supplementari = 0
    quota = c.MINUTI_SUPPLEMENTARE / c.MINUTI_PARTITA
    while casa == ospite:
        supplementari += 1
        casa += max(0, round(rnd.gauss(SUPPLEMENTARE_PUNTI + attesa * quota / 2, SUPPLEMENTARE_DEVIAZIONE)))
        ospite += max(0, round(rnd.gauss(SUPPLEMENTARE_PUNTI - attesa * quota / 2, SUPPLEMENTARE_DEVIAZIONE)))
    return casa, ospite, supplementari


def da_forze(forze, rnd):
    """La funzione gioca senza motore: forze {numero: forza di gara}, già con l'effetto del tecnico."""
    def gioca(casa, ospite, neutro=False, turno=None):
        return gara(forze[casa], forze[ospite], rnd, neutro)
    return gioca


@dataclass
class Risultato:
    giornata: int
    casa: int
    ospite: int
    punti_casa: int
    punti_ospite: int
    supplementari: int = 0

    @property
    def vincente(self):
        return self.casa if self.punti_casa > self.punti_ospite else self.ospite

    @property
    def perdente(self):
        return self.ospite if self.punti_casa > self.punti_ospite else self.casa


def classifica(numeri, risultati, rnd):
    """LEG009: percentuale di vittorie; a parità scontri diretti tra le squadre pari (vittorie, poi differenza
    punti), differenza punti totale, punti fatti, sorteggio."""
    vinte = {k: 0 for k in numeri}
    giocate = {k: 0 for k in numeri}
    fatti = {k: 0 for k in numeri}
    subiti = {k: 0 for k in numeri}
    for r in risultati:
        for k, pf, ps in ((r.casa, r.punti_casa, r.punti_ospite), (r.ospite, r.punti_ospite, r.punti_casa)):
            giocate[k] += 1
            fatti[k] += pf
            subiti[k] += ps
        vinte[r.vincente] += 1
    sorteggio = {k: rnd.random() for k in sorted(numeri)}

    def percentuale(k):
        return vinte[k] / giocate[k] if giocate[k] else 0.0

    gruppi = {}
    for k in numeri:
        gruppi.setdefault(percentuale(k), []).append(k)
    ordine = []
    for p in sorted(gruppi, reverse=True):
        pari = set(gruppi[p])
        diretti_v = {k: 0 for k in pari}
        diretti_d = {k: 0 for k in pari}
        if len(pari) > 1:
            for r in risultati:
                if r.casa in pari and r.ospite in pari:
                    diretti_v[r.vincente] += 1
                    diretti_d[r.casa] += r.punti_casa - r.punti_ospite
                    diretti_d[r.ospite] += r.punti_ospite - r.punti_casa
        ordine += sorted(pari, key=lambda k: (-diretti_v[k], -diretti_d[k], -(fatti[k] - subiti[k]), -fatti[k],
                                              sorteggio[k]))
    tabella = {k: {"vinte": vinte[k], "perse": giocate[k] - vinte[k], "fatti": fatti[k], "subiti": subiti[k]}
               for k in numeri}
    return ordine, tabella


@dataclass
class Serie:
    """Gara secca o serie: «alta» è la meglio piazzata (in casa nelle gare secche del play-in e con il fattore
    campo nelle serie), salvo campo neutro."""
    turno: str
    alta: int
    bassa: int
    gare: list = field(default_factory=list)
    vincente: int | None = None

    @property
    def perdente(self):
        return self.bassa if self.vincente == self.alta else self.alta

    def vittorie(self, k):
        return sum(1 for r in self.gare if r.vincente == k)


def gioca_gara(s, gioca, vittorie, neutro):
    """La gara successiva della serie s: gara secca (vittorie 1) in casa della meglio piazzata, salvo campo neutro;
    serie al meglio di 7 con il campo 2-2-1-1-1 (LEG008), o di 5 con il campo 2-2-1 (LEG257). Restituisce il
    risultato."""
    numero = len(s.gare) + 1
    if vittorie == 1:
        casa, ospite, giornata = s.alta, s.bassa, 0
    else:
        casa, ospite = (s.alta, s.bassa) if CAMPO_SERIE[numero - 1] else (s.bassa, s.alta)
        giornata = numero
    pc, po, ot = gioca(casa, ospite, neutro, s.turno)
    r = Risultato(giornata, casa, ospite, pc, po, ot)
    s.gare.append(r)
    for k in (s.alta, s.bassa):
        if s.vittorie(k) == vittorie:
            s.vincente = k
    return r


def gioca_secca(turno, alta, bassa, gioca, neutro):
    s = Serie(turno, alta, bassa)
    gioca_gara(s, gioca, 1, neutro)
    return s


def gioca_serie(turno, alta, bassa, gioca):
    """LEG008: al meglio di 7, campo 2-2-1-1-1 con il fattore campo alla meglio piazzata."""
    s = Serie(turno, alta, bassa)
    while s.vincente is None:
        if len(s.gare) == len(CAMPO_SERIE):
            raise AssertionError("serie senza vincitrice")
        gioca_gara(s, gioca, VITTORIE_SERIE, False)
    return s


def meglio_piazzata(a, b, ordine):
    return (a, b) if ordine.index(a) < ordine.index(b) else (b, a)


@dataclass
class Tabellone:
    """Final Eight o playoff in corso (DEC31): turni di serie (gare secche se vittorie = 1) con i nomi dati; la
    meglio piazzata secondo «ordine» ha il fattore campo e il turno dopo accoppia le vincenti in ordine."""
    nomi: tuple
    ordine: list
    vittorie: object        # quante ne servono: un numero, o uno per turno (LEG257)
    neutro: bool
    turni: list = field(default_factory=list)

    def servono(self, turno=None):
        """Le vittorie che servono in un turno (da 1), o in quello in corso."""
        return self.vittorie if isinstance(self.vittorie, int) else self.vittorie[(turno or len(self.turni)) - 1]

    @property
    def finito(self):
        return len(self.turni) == len(self.nomi) and all(s.vincente is not None for s in self.turni[-1])

    @property
    def vincente(self):
        return self.turni[-1][0].vincente if self.finito else None

    @property
    def turno(self):
        """Le serie del turno in corso (o dell'ultimo giocato)."""
        return self.turni[-1]


def apri_tabellone(nomi, ordine, accoppiamenti, vittorie, neutro):
    t = Tabellone(tuple(nomi), list(ordine), vittorie, neutro)
    t.turni.append([Serie(t.nomi[0], *meglio_piazzata(a, b, t.ordine)) for a, b in accoppiamenti])
    return t


def giornata(t, gioca):
    """Una giornata del tabellone: ogni serie aperta del turno in corso gioca la sua gara successiva; se il turno
    finisce si apre il successivo. Restituisce le gare giocate, come (serie, risultato)."""
    if t.finito:
        return []
    fatte = [(s, gioca_gara(s, gioca, t.servono(), t.neutro)) for s in t.turno if s.vincente is None]
    if all(s.vincente is not None for s in t.turno) and len(t.turni) < len(t.nomi):
        vincenti = [s.vincente for s in t.turno]
        t.turni.append([Serie(t.nomi[len(t.turni)], *meglio_piazzata(vincenti[i], vincenti[i + 1], t.ordine))
                        for i in range(0, len(vincenti) - 1, 2)])
    return fatte


# LEG274 (DEC126): come i gironi della NBA Cup, alcune giornate della prima metà valgono anche per la coppa
GIORNATE_COPPA = 4


def estrai_coppa(calendario, fino, rnd):
    """LEG274: le giornate (da 1) che valgono anche per la coppa: 4 a caso tra le prime «fino», uguali per tutti. Con un
    numero dispari di squadre nessuno riposa in due di queste, e due club non si incontrano due volte, se si può."""
    club = {k for coppia in calendario[0] for k in coppia} | {k for coppia in calendario[1] for k in coppia}
    ordine = rnd.sample(range(1, fino + 1), fino)
    scelte, coppie, riposi = [], set(), set()
    for g in ordine:
        qui = {frozenset(x) for x in calendario[g - 1]}
        fermi = club - {k for x in qui for k in x}
        if len(scelte) < GIORNATE_COPPA and not qui & coppie and not fermi & riposi:
            scelte.append(g)
            coppie |= qui
            riposi |= fermi
    scelte += [g for g in ordine if g not in scelte][:GIORNATE_COPPA - len(scelte)]
    return sorted(scelte)


def classifica_coppa(risultati, giornate, ordine):
    """LEG274: la classifica della coppa: percentuale di vittorie nelle sue giornate (chi riposa ne gioca una di meno), poi
    differenza punti e punti fatti a partita, poi il posto in campionato («ordine»: i club dal primo). Restituisce i club
    in ordine e {club: vinte, perse, fatti, subiti}."""
    t = {k: {"vinte": 0, "perse": 0, "fatti": 0, "subiti": 0} for k in ordine}
    for r in risultati:
        if r.giornata in giornate:
            for k, pf, ps in ((r.casa, r.punti_casa, r.punti_ospite), (r.ospite, r.punti_ospite, r.punti_casa)):
                t[k]["vinte" if pf > ps else "perse"] += 1
                t[k]["fatti"] += pf
                t[k]["subiti"] += ps
    posto = {k: i for i, k in enumerate(ordine)}

    def chiave(k):
        x = t[k]
        gare = max(1, x["vinte"] + x["perse"])
        return -x["vinte"] / gare, (x["subiti"] - x["fatti"]) / gare, -x["fatti"] / gare, posto[k]
    return sorted(ordine, key=chiave), t


def apri_final_eight(ordine):
    """LEG007, LEG274: le prime 8 della classifica della coppa (4 nella Final Four, DEC35) a metà stagione, gare secche in
    campo neutro, tabellone fisso."""
    f = formato(len(ordine))
    return apri_tabellone(f.turni_coppa, ordine, [(ordine[a - 1], ordine[b - 1]) for a, b in f.accoppiamenti_coppa],
                          1, True)


def final_eight(ordine, gioca):
    """La Final Eight (o Four) intera. Restituisce i turni: [quarti (4 serie), semifinali (2), finale (1)]."""
    t = apri_final_eight(ordine)
    while not t.finito:
        giornata(t, gioca)
    return t.turni


@dataclass
class PlayIn:
    """LEG008: 7ª-8ª (chi vince è la settima testa di serie) e 9ª-10ª nella prima giornata, poi la perdente di 7-8
    contro la vincente di 9-10 (chi vince è l'ottava), in gara secca in casa della meglio piazzata. Nelle leghe sotto
    le 16 squadre (DEC35) lo stesso con 3ª-4ª e 5ª-6ª: «settima» e «ottava» sono allora la terza e la quarta testa
    di serie; con altri playoff (DEC51) le ultime due. Senza play-in è finito subito, senza gare. Con le conference
    (LEG259) uno a Est e uno a Ovest nelle stesse due giornate: «settima» e «ottava» sono allora coppie (Est, Ovest)."""
    ordine: list
    gare: list = field(default_factory=list)
    formato: Formato = None       # None nelle carriere di prima: si ricava dalla classifica

    @property
    def f(self):
        return self.formato or formato(len(self.ordine))

    @property
    def finito(self):
        return len(self.gare) == len(self.f.turni_play_in)

    def _una_o_due(self, serie):
        vincenti = tuple(s.vincente for s in serie)
        return vincenti if self.f.conference else vincenti[0]

    @property
    def settima(self):
        return self._una_o_due(self.gare[:2 * self.f.quanti:2]) if self.gare else None

    @property
    def ottava(self):
        return self._una_o_due(self.gare[2 * self.f.quanti:]) if self.finito and self.gare else None

    @property
    def prossimi(self):
        """I club che giocano la prossima giornata."""
        f = self.f
        if self.finito:
            return []
        if not self.gare:
            return [k for g in f.gruppi(self.ordine) for k in g[f.dirette:f.play_in]]
        return [k for i in range(f.quanti) for k in (self.gare[2 * i].perdente, self.gare[2 * i + 1].vincente)]


def perdenti_play_in(gare, f):
    """LEG165: chi ha perso la gara tra le prime due del play-in (una per conference, LEG259)."""
    return [gare[2 * i].perdente for i in range(f.quanti)] if gare else []


def giornata_play_in(p, gioca):
    """Una giornata del play-in. Restituisce le gare giocate, come (serie, risultato)."""
    f = p.f
    if p.finito:
        return []
    gia, nomi = len(p.gare), f.turni_play_in
    if not p.gare:
        for i, gruppo in enumerate(f.gruppi(p.ordine)):
            s7, s8, s9, s10 = gruppo[f.dirette:f.play_in]
            p.gare += [gioca_secca(nomi[2 * i], s7, s8, gioca, False),
                       gioca_secca(nomi[2 * i + 1], s9, s10, gioca, False)]
    else:
        for i in range(f.quanti):
            p.gare.append(gioca_secca(nomi[2 * f.quanti + i], *meglio_piazzata(
                p.gare[2 * i].perdente, p.gare[2 * i + 1].vincente, p.ordine), gioca, False))
    return [(s, s.gare[0]) for s in p.gare[gia:]]


def play_in(classifica_finale, gioca, f=None):
    """Il play-in intero. Restituisce (gare, settima, ottava)."""
    p = PlayIn(list(classifica_finale), formato=f)
    while not p.finito:
        giornata_play_in(p, gioca)
    return p.gare, p.settima, p.ottava


def teste_di_serie(classifica_finale, settima, ottava, f):
    """LEG008: le teste di serie dei playoff, con quelle del play-in (None finché non si sanno): un elenco, o due con le
    conference (LEG259)."""
    if not f.con_play_in:
        ultime = [[]] * f.quanti
    elif f.conference:
        ultime = [list(x) for x in zip(settima or (None, None), ottava or (None, None))]
    else:
        ultime = [[settima, ottava]]
    return [gruppo[:f.dirette] + x for gruppo, x in zip(f.gruppi(classifica_finale), ultime)]


def primo_turno(teste, f, avversari=None):
    """LEG008: le coppie del primo turno, secondo le teste di serie. avversari (LEG258): {chi ha scelto: chi ha scelto}:
    chi sceglie resta al suo posto nel tabellone, e di fronte trova l'avversario che ha voluto."""
    coppie = [(gruppo[a - 1], gruppo[b - 1]) for gruppo in teste for a, b in f.accoppiamenti]
    return [(a, avversari[a]) for a, _ in coppie] if avversari else coppie


def apri_playoff(classifica_finale, settima, ottava, f=None, avversari=None):
    """LEG008: quarti 1-8, 4-5, 2-7, 3-6 (semifinali 1-4, 2-3 sotto le 16 squadre, DEC35; ottavi 1-16, 8-9, 5-12,
    4-13, 3-14, 6-11, 7-10, 2-15 con 16 squadre, DEC51), poi semifinali e finale, tutte al meglio di 7 (il primo turno
    anche di 5, LEG257). Settima e ottava sono le teste di serie del play-in (None senza play-in). Con le conference
    (LEG259) metà tabellone è dell'Est e metà dell'Ovest: si incontrano solo in finale."""
    f = f or formato(len(classifica_finale))
    teste = teste_di_serie(classifica_finale, settima, ottava, f)
    vittorie = f.vittorie
    return apri_tabellone(f.turni, classifica_finale, primo_turno(teste, f, avversari),
                          VITTORIE_SERIE if set(vittorie) == {VITTORIE_SERIE} else vittorie, False)


def playoff(classifica_finale, settima, ottava, gioca, f=None):
    """I playoff interi, una giornata alla volta. Restituisce i turni [quarti, semifinali, finale]."""
    t = apri_playoff(classifica_finale, settima, ottava, f)
    while not t.finito:
        giornata(t, gioca)
    return t.turni


def controlla_regular(numeri, risultati, gironi=2):
    """Problemi della regular season giocata (LEG006, LEG164): ogni coppia di club si incontra «gironi» volte, almeno
    una volta in casa di ciascuno (con 4 incontri due), niente pareggi, al massimo una gara a giornata per club."""
    problemi = []
    numeri = list(numeri)
    incontri = {}
    giornate = {}
    for r in risultati:
        incontri[(r.casa, r.ospite)] = incontri.get((r.casa, r.ospite), 0) + 1
        for k in (r.casa, r.ospite):
            giornate.setdefault(k, []).append(r.giornata)
        if r.punti_casa == r.punti_ospite:
            problemi.append(f"regular season, giornata {r.giornata}: pareggio")
    attesi = {(a, b) for a in numeri for b in numeri if a != b}
    if (set(incontri) != attesi or any(v < gironi // 2 for v in incontri.values())
            or any(incontri[(a, b)] + incontri[(b, a)] != gironi for a, b in attesi)):
        problemi.append("regular season: incontri sbagliati")
    if any(len(g) != len(set(g)) for g in giornate.values()):
        problemi.append("regular season: un club gioca due volte nella stessa giornata")
    return problemi


def controlla_final_eight(turni, ordine):
    """Problemi del tabellone della Final Eight o Four (elenco vuoto se è corretto)."""
    f = formato(len(ordine))
    attese = [(ordine[a - 1], ordine[b - 1]) for a, b in f.accoppiamenti_coppa]
    return controlla_tabellone(turni, attese, f.coppa, ordine, secche=True, neutro=True)


def controlla_playoff(gare_play_in, settima, ottava, turni, classifica_finale, f=None, avversari=None):
    problemi = []
    s = classifica_finale
    f = f or formato(len(s))
    d, n = f.dirette, f.quanti
    if f.con_play_in:
        if len(gare_play_in) != len(f.turni_play_in):
            return ["play-in: numero di gare sbagliato"]
        for i, gruppo in enumerate(f.gruppi(s)):
            prima, seconda, terza = gare_play_in[2 * i], gare_play_in[2 * i + 1], gare_play_in[2 * n + i]
            if (prima.alta, prima.bassa, seconda.alta, seconda.bassa) != tuple(gruppo[d:d + 4]):
                problemi.append("play-in: accoppiamenti sbagliati")
            if {terza.alta, terza.bassa} != {prima.perdente, seconda.vincente}:
                problemi.append("play-in: gara dell'ultimo posto sbagliata")
            if (settima[i] if f.conference else settima, ottava[i] if f.conference else ottava) != (
                    prima.vincente, terza.vincente):
                problemi.append("play-in: teste di serie sbagliate")
        for g in gare_play_in:
            problemi += controlla_gara(g, s, neutro=False)
    elif gare_play_in or settima is not None or ottava is not None:
        problemi.append("play-in giocato senza play-in")
    teste = teste_di_serie(s, settima, ottava, f)
    if avversari:                       # LEG258: ognuna delle migliori ne ha scelta una della metà bassa della sua parte
        for gruppo in teste:
            meta = len(gruppo) // 2
            if sorted(avversari.get(k, -1) for k in gruppo[:meta]) != sorted(gruppo[meta:]):
                return problemi + ["playoff: avversari scelti sbagliati"]
    problemi += controlla_tabellone(turni, primo_turno(teste, f, avversari), "playoff", s, secche=False, neutro=False,
                                    vittorie=f.vittorie)
    return problemi


def controlla_tabellone(turni, attese, nome, ordine, secche, neutro, vittorie=()):
    problemi = []
    serie = [len(attese) >> k for k in range(len(attese).bit_length())]     # 4, 2, 1 (o 2, 1)
    if [len(t) for t in turni] != serie:
        return [f"{nome}: numero di gare sbagliato"]
    for turno, coppie in zip(turni, [attese, None, None]):
        if coppie is None:
            break
        for s, (a, b) in zip(turno, coppie):
            if {s.alta, s.bassa} != {a, b}:
                problemi.append(f"{nome}: accoppiamento {s.alta}-{s.bassa} invece di {a}-{b}")
    for prima, dopo in zip(turni, turni[1:]):
        vincenti = [s.vincente for s in prima]
        for i, s in enumerate(dopo):
            if {s.alta, s.bassa} != {vincenti[2 * i], vincenti[2 * i + 1]}:
                problemi.append(f"{nome}: {s.turno} non tra le vincenti del turno prima")
    for i, turno in enumerate(turni):
        for s in turno:
            if ordine.index(s.alta) > ordine.index(s.bassa):
                problemi.append(f"{nome}: fattore campo sbagliato in {s.alta}-{s.bassa}")
            problemi += (controlla_gara(s, ordine, neutro) if secche else
                         controlla_serie(s, nome, vittorie[i] if vittorie else VITTORIE_SERIE))
    return problemi


def controlla_gara(s, ordine, neutro):
    problemi = []
    if len(s.gare) != 1:
        return [f"{s.turno}: gara secca con {len(s.gare)} gare"]
    r = s.gare[0]
    if r.punti_casa == r.punti_ospite:
        problemi.append(f"{s.turno}: pareggio")
    if not neutro and r.casa != s.alta:
        problemi.append(f"{s.turno}: in casa della peggio piazzata")
    if s.vincente != r.vincente:
        problemi.append(f"{s.turno}: vincente sbagliata")
    return problemi


def controlla_serie(s, nome, vittorie=VITTORIE_SERIE):
    problemi = []
    va, vb = s.vittorie(s.alta), s.vittorie(s.bassa)
    if max(va, vb) != vittorie or min(va, vb) >= vittorie or len(s.gare) != va + vb:
        problemi.append(f"{nome} {s.turno}: serie finita {va}-{vb}")
    if s.vincente != (s.alta if va > vb else s.bassa):
        problemi.append(f"{nome} {s.turno}: vincente sbagliata")
    for r, in_casa_alta in zip(s.gare, CAMPO_SERIE):
        if (r.casa == s.alta) != in_casa_alta or r.punti_casa == r.punti_ospite:
            problemi.append(f"{nome} {s.turno}: gara {r.giornata} con il campo sbagliato o pari")
    return problemi


# ---------------------------------------------------------------- torneo per la prima scelta (LEG261)

MASSIMO_TORNEO = 16
FINALINA = "Terzo posto"


@dataclass
class Torneo:
    """LEG261: chi è fuori dai playoff si gioca le prime scelte del draft, in gare secche. «ordine»: i club dal peggiore
    della classifica. A ogni turno il peggiore rimasto riceve il migliore, il secondo peggiore il secondo migliore e così
    via; al primo turno, se non sono 2, 4, 8 o 16, i peggiori passano senza giocare. Chi perde in semifinale gioca per la
    terza scelta."""
    ordine: list
    turni: list = field(default_factory=list)     # turno → le sue gare (Serie: «alta» gioca in casa)
    dentro: list = field(default_factory=list)    # chi può ancora vincere, dal peggiore

    @property
    def finito(self):
        return len(self.dentro) < 2

    @property
    def prossime(self):
        """Le gare del prossimo turno: (nome, chi gioca in casa, ospite)."""
        n = len(self.dentro)
        if n < 2:
            return []
        posti = 1 << (n - 1).bit_length()
        giocano = self.dentro[posti - n:]           # gli altri passano il turno
        nome = {2: FINALE, 4: "Semifinali", 8: "Quarti"}.get(posti, "Primo turno")
        gare = [(nome, giocano[i], giocano[-1 - i]) for i in range(len(giocano) // 2)]
        if n == 2 and self.turni and len(self.turni[-1]) == 2:
            a, b = sorted((s.perdente for s in self.turni[-1]), key=self.ordine.index)
            gare.append((FINALINA, a, b))
        return gare

    @property
    def riposano(self):
        """Chi passa il prossimo turno senza giocare."""
        n = len(self.dentro)
        return self.dentro[:(1 << (n - 1).bit_length()) - n] if n > 1 else []

    @property
    def scelte(self):
        """A torneo finito i club con le prime scelte: chi vince la finale, chi la perde, terzo e quarto (o chi ha perso la
        semifinale, se era una sola)."""
        if not self.finito:
            return []
        if not self.turni:
            return list(self.dentro)
        finale = self.turni[-1][0]
        esito = [finale.vincente, finale.perdente]
        if len(self.turni[-1]) > 1:
            esito += [self.turni[-1][1].vincente, self.turni[-1][1].perdente]
        elif len(self.turni) > 1:
            esito += [s.perdente for s in self.turni[-2]]
        return esito


def apri_torneo(fuori):
    """LEG261: il torneo tra chi è fuori dai playoff, dal peggiore: al massimo 16 club."""
    ordine = list(fuori)[:MASSIMO_TORNEO]
    return Torneo(ordine, dentro=list(ordine))


def giornata_torneo(t, gioca):
    """Un turno del torneo per la prima scelta. Restituisce le gare giocate, come (serie, risultato)."""
    if t.finito:
        return []
    riposano = t.riposano
    turno = [gioca_secca(nome, casa, ospite, gioca, False) for nome, casa, ospite in t.prossime]
    t.turni.append(turno)
    avanti = set(riposano) | {s.vincente for s in turno if s.turno != FINALINA}
    t.dentro = [k for k in t.dentro if k in avanti]
    return [(s, s.gare[0]) for s in turno]


def probabilita_vittoria(differenza_forza, neutro=False):
    """Probabilità che vinca la prima squadra (senza supplementari), per i controlli della taratura."""
    attesa = PUNTI_PER_FORZA * differenza_forza + (0.0 if neutro else FATTORE_CAMPO)
    return 0.5 * (1 + math.erf(attesa / (SCARTO_DEVIAZIONE * math.sqrt(2))))

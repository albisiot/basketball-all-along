"""Calendario, classifica, Final Eight, play-in e playoff (SPECIFICA, sezione 4, «Lega, rose e calendario»; DEC03).

Le gare le gioca una funzione passata da fuori, gioca(casa, ospite, neutro, turno) → (punti di casa, punti
dell'ospite, supplementari): in stagione è il motore partita, oppure, senza motore (Regole.motore falso), il risultato
estratto dalla forza (LEG018, da_forze): scarto di punti normale attorno a PUNTI_PER_FORZA × differenza di forza più il
fattore campo; in parità, supplementari da 5 minuti. Le squadre sono indicate con il loro numero.

Final Eight e playoff sono un Tabellone che si gioca una giornata alla volta (DEC31): in una giornata ogni serie aperta
del turno gioca la sua gara successiva, e quando il turno è finito si apre il successivo. Il play-in si gioca in due
giornate. Così l'app può fermarsi dopo ogni gara e la simulazione gioca tutto con le stesse funzioni.
"""
import math
from dataclasses import dataclass, field

import costanti as c

# LEG018: risultato estratto dalla forza, quando le partite non le gioca il motore
PUNTI_PER_FORZA = 2.0
FATTORE_CAMPO = 2.5
SCARTO_DEVIAZIONE = 12.0
PUNTI_MEDI = 110.0            # per squadra in una gara
TOTALE_DEVIAZIONE = 14.0      # deviazione dei punti totali di una gara
SUPPLEMENTARE_PUNTI = 11.0    # per squadra in un supplementare
SUPPLEMENTARE_DEVIAZIONE = 3.0

# LEG007: Final Eight dopo la giornata n − 1, tabellone fisso, campo neutro
FINAL_EIGHT = 8
QUARTI = ((1, 8), (4, 5), (2, 7), (3, 6))     # posizioni in classifica; poi vincenti 1-2 e 3-4
# LEG008: prime 6 ai playoff, play-in tra 7ª e 10ª, serie al meglio di 7 con campo 2-2-1-1-1
DIRETTE_PLAYOFF = 6
VITTORIE_SERIE = 4
CAMPO_SERIE = (True, True, False, False, True, False, True)   # True = in casa della meglio piazzata
FINAL_EIGHT_NOME, PLAYIN_NOME, PLAYOFF_NOME = "Final Eight", "Play-in", "Playoff"
TURNI_PLAYOFF = ("Quarti", "Semifinali", "Finale")
TURNI_PLAY_IN = ("7-8", "9-10", "Ottavo posto")


def calendario(numeri, rnd):
    """LEG006: doppio turno con il metodo del cerchio, ordine mescolato. Restituisce 2(n − 1) giornate, ognuna un
    elenco di (casa, ospite); il ritorno ripete l'andata a campi invertiti."""
    squadre = list(numeri)
    rnd.shuffle(squadre)
    n = len(squadre)
    andata = []
    for giro in range(n - 1):
        giornata = []
        for i in range(n // 2):
            a, b = squadre[i], squadre[n - 1 - i]
            casa_a = (giro % 2 == 0) if i == 0 else ((giro + i) % 2 == 0)
            giornata.append((a, b) if casa_a else (b, a))
        andata.append(giornata)
        squadre = [squadre[0], squadre[-1]] + squadre[1:-1]
    rnd.shuffle(andata)
    return andata + [[(o, k) for k, o in giornata] for giornata in andata]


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
    serie al meglio di 7 con il campo 2-2-1-1-1 (LEG008). Restituisce il risultato."""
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
    vittorie: int
    neutro: bool
    turni: list = field(default_factory=list)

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
    fatte = [(s, gioca_gara(s, gioca, t.vittorie, t.neutro)) for s in t.turno if s.vincente is None]
    if all(s.vincente is not None for s in t.turno) and len(t.turni) < len(t.nomi):
        vincenti = [s.vincente for s in t.turno]
        t.turni.append([Serie(t.nomi[len(t.turni)], *meglio_piazzata(vincenti[i], vincenti[i + 1], t.ordine))
                        for i in range(0, len(vincenti) - 1, 2)])
    return fatte


def apri_final_eight(classifica_meta):
    """LEG007: le prime 8 dopo la giornata n − 1, gare secche in campo neutro, tabellone fisso."""
    qualificate = classifica_meta[:FINAL_EIGHT]
    return apri_tabellone(TURNI_PLAYOFF, classifica_meta, [(qualificate[a - 1], qualificate[b - 1])
                                                           for a, b in QUARTI], 1, True)


def final_eight(classifica_meta, gioca):
    """La Final Eight intera. Restituisce i turni: [quarti (4 serie), semifinali (2), finale (1)]."""
    t = apri_final_eight(classifica_meta)
    while not t.finito:
        giornata(t, gioca)
    return t.turni


@dataclass
class PlayIn:
    """LEG008: 7ª-8ª (chi vince è la settima testa di serie) e 9ª-10ª nella prima giornata, poi la perdente di 7-8
    contro la vincente di 9-10 (chi vince è l'ottava), in gara secca in casa della meglio piazzata."""
    ordine: list
    gare: list = field(default_factory=list)

    @property
    def finito(self):
        return len(self.gare) == 3

    @property
    def settima(self):
        return self.gare[0].vincente if self.gare else None

    @property
    def ottava(self):
        return self.gare[2].vincente if self.finito else None


def giornata_play_in(p, gioca):
    """Una giornata del play-in. Restituisce le gare giocate, come (serie, risultato)."""
    if not p.gare:
        s7, s8, s9, s10 = p.ordine[DIRETTE_PLAYOFF:DIRETTE_PLAYOFF + 4]
        p.gare += [gioca_secca(TURNI_PLAY_IN[0], s7, s8, gioca, False),
                   gioca_secca(TURNI_PLAY_IN[1], s9, s10, gioca, False)]
    elif len(p.gare) == 2:
        p.gare.append(gioca_secca(TURNI_PLAY_IN[2],
                                  *meglio_piazzata(p.gare[0].perdente, p.gare[1].vincente, p.ordine), gioca, False))
    else:
        return []
    return [(s, s.gare[0]) for s in p.gare[-2 if len(p.gare) == 2 else -1:]]


def play_in(classifica_finale, gioca):
    """Il play-in intero. Restituisce (gare, settima, ottava)."""
    p = PlayIn(list(classifica_finale))
    while not p.finito:
        giornata_play_in(p, gioca)
    return p.gare, p.settima, p.ottava


def apri_playoff(classifica_finale, settima, ottava):
    """LEG008: quarti 1-8, 4-5, 2-7, 3-6, poi semifinali e finale, tutte al meglio di 7."""
    teste = classifica_finale[:DIRETTE_PLAYOFF] + [settima, ottava]
    return apri_tabellone(TURNI_PLAYOFF, classifica_finale, [(teste[a - 1], teste[b - 1]) for a, b in QUARTI],
                          VITTORIE_SERIE, False)


def playoff(classifica_finale, settima, ottava, gioca):
    """I playoff interi, una giornata alla volta. Restituisce i turni [quarti, semifinali, finale]."""
    t = apri_playoff(classifica_finale, settima, ottava)
    while not t.finito:
        giornata(t, gioca)
    return t.turni


def controlla_final_eight(turni, classifica_meta):
    """Problemi del tabellone della Final Eight (elenco vuoto se è corretto)."""
    problemi = []
    attese = [(classifica_meta[a - 1], classifica_meta[b - 1]) for a, b in QUARTI]
    problemi += controlla_tabellone(turni, attese, "Final Eight", classifica_meta, secche=True, neutro=True)
    return problemi


def controlla_playoff(gare_play_in, settima, ottava, turni, classifica_finale):
    problemi = []
    s = classifica_finale
    prima, seconda, terza = gare_play_in
    if (prima.alta, prima.bassa) != (s[6], s[7]) or (seconda.alta, seconda.bassa) != (s[8], s[9]):
        problemi.append("play-in: accoppiamenti sbagliati")
    if {terza.alta, terza.bassa} != {prima.perdente, seconda.vincente}:
        problemi.append("play-in: gara dell'ottavo posto sbagliata")
    if settima != prima.vincente or ottava != terza.vincente:
        problemi.append("play-in: teste di serie sbagliate")
    for g in gare_play_in:
        problemi += controlla_gara(g, s, neutro=False)
    teste = s[:DIRETTE_PLAYOFF] + [settima, ottava]
    attese = [(teste[a - 1], teste[b - 1]) for a, b in QUARTI]
    problemi += controlla_tabellone(turni, attese, "playoff", s, secche=False, neutro=False)
    return problemi


def controlla_tabellone(turni, attese, nome, ordine, secche, neutro):
    problemi = []
    if [len(t) for t in turni] != [4, 2, 1]:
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
    for turno in turni:
        for s in turno:
            if ordine.index(s.alta) > ordine.index(s.bassa):
                problemi.append(f"{nome}: fattore campo sbagliato in {s.alta}-{s.bassa}")
            problemi += controlla_gara(s, ordine, neutro) if secche else controlla_serie(s, nome)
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


def controlla_serie(s, nome):
    problemi = []
    va, vb = s.vittorie(s.alta), s.vittorie(s.bassa)
    if max(va, vb) != VITTORIE_SERIE or min(va, vb) >= VITTORIE_SERIE or len(s.gare) != va + vb:
        problemi.append(f"{nome} {s.turno}: serie finita {va}-{vb}")
    if s.vincente != (s.alta if va > vb else s.bassa):
        problemi.append(f"{nome} {s.turno}: vincente sbagliata")
    for r, in_casa_alta in zip(s.gare, CAMPO_SERIE):
        if (r.casa == s.alta) != in_casa_alta or r.punti_casa == r.punti_ospite:
            problemi.append(f"{nome} {s.turno}: gara {r.giornata} con il campo sbagliato o pari")
    return problemi


def probabilita_vittoria(differenza_forza, neutro=False):
    """Probabilità che vinca la prima squadra (senza supplementari), per i controlli della taratura."""
    attesa = PUNTI_PER_FORZA * differenza_forza + (0.0 if neutro else FATTORE_CAMPO)
    return 0.5 * (1 + math.erf(attesa / (SCARTO_DEVIAZIONE * math.sqrt(2))))

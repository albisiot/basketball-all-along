"""Albo della lega (DEC43): record di gara, di stagione e di carriera nella lega, titoli e premi, Hall of Fame (LEG154)
e maglie ritirate (LEG155).

Funzioni pure sui dati che la Carriera conserva (le statistiche delle stagioni passate, la storia) e sui record di gara
che la stagione tiene mentre si gioca: l'albo non cambia la lega e non usa il caso.

Forme dei dati:
- righe di carriera: id → [(stagione, club, regular, playoff)], con le voci di VOCI_CARRIERA (gioco.Carriera.carriere);
- storia: una voce per stagione con «premi» (premio → {id, …} o elenco per il quintetto) e, dalle carriere di DEC43,
  «campioni» e «coppa» (id di chi ha giocato i playoff per il campione e la coppa per chi l'ha vinta);
- record di gara: voce → [(valore, id, club, avversario, competizione, stagione, giorno)], i migliori POSTI;
  per le squadre (valore, club, avversario, competizione, stagione, giorno, punti fatti, punti subiti).
"""
import statistics

import statistiche as sts

POSTI = 10                    # record per voce
VOCI_GARA = ("punti", "rimbalzi", "assist", "recuperi", "stoppate", "t3f", "valutazione", "canestri", "tlf",
             "rimbalzi_offensivi", "rimbalzi_difensivi", "piu_meno", "minuti", "palle_perse")
VOCI_SQUADRA = ("punti_squadra", "scarto", "punti_due")
VOCI_MEDIE = ("punti", "rimbalzi", "assist", "recuperi", "stoppate", "valutazione", "t3f", "rimbalzi_offensivi",
              "rimbalzi_difensivi", "minuti", *sts.PERCENTUALI)
VOCI_TOTALI = ("partite", "minuti", "punti", "rimbalzi", "assist", "recuperi", "stoppate", "valutazione",
               *sts.CONTEGGI, *sts.CONTEGGI_PUNTI, "canestri", "t3f", "tlf", "rimbalzi_offensivi",
               "rimbalzi_difensivi", "palle_perse", "falli")
VOCI_PALMARES = ("titoli", "coppe", "mvp", "mvp_finali", "quintetto", "quintetto_2", "quintetto_difensivo", "all_star",
                 "marcatore", "difensore", "sesto_uomo", "allenatore", "mvp_final_eight", "mvp_all_star", "mvp_giovani",
                 "gara_tre", "gara_schiacciate", "gara_abilita", "mese", "settimana")
# righe delle stagioni passate; le voci nuove vanno in coda, così le righe salvate prima si leggono ancora
VOCI_CARRIERA = ("partite", "partenze") + sts.VOCI + sts.CONTEGGI + sts.CONTEGGI_PUNTI
INDICI = {v: i for i, v in enumerate(VOCI_CARRIERA)}
SOMME = {"rimbalzi": ("rimbalzi_offensivi", "rimbalzi_difensivi"), "canestri": ("t2f", "t3f")}
POSTI_VOCE = {**{v: (i,) for v, i in INDICI.items()}, **{v: tuple(INDICI[k] for k in x) for v, x in SOMME.items()}}
REGULAR, PLAYOFF = 2, 3       # posto delle due righe in una stagione
QUOTA_STAGIONE = 0.6          # medie di una stagione: almeno il 60% delle partite di chi ne ha giocate di più
STAGIONI_MEDIE = 3            # LEG204: medie di carriera: il minimo cresce fino a quello di 3 stagioni

# LEG154: Hall of Fame della lega. Punteggio di carriera nella lega = premi + titoli + valutazione totale/1000
PUNTI_PREMI = {"mvp": 8, "mvp_finali": 5, "quintetto": 3, "difensore": 3, "marcatore": 2, "mvp_final_eight": 2,
               "sesto_uomo": 1, "matricola": 1, "migliorato": 1}
PUNTI_TITOLO = 3
PUNTI_COPPA = 1
VALUTAZIONE_PER_PUNTO = 1000.0   # valutazione totale (regular season e playoff) per un punto
SOGLIA_HALL = 20.0          # tarata: in 3 leghe di 20 stagioni ne entrano circa 1,3 a stagione dalla sesta
STAGIONI_HALL = 4                # stagioni nella lega

# LEG155: maglie ritirate del club dell'utente
STAGIONI_MAGLIA = 2              # stagioni nel club


# ---------------------------------------------------------------- record di gara

def aggiungi(elenco, voce):
    """Mette voce (il valore per primo) tra i migliori POSTI di elenco, se ci entra. A pari valore resta prima la più
    vecchia: chi arriva dopo entra solo con un valore più alto dell'ultimo."""
    if len(elenco) >= POSTI and voce[0] <= elenco[-1][0]:
        return
    elenco.append(voce)
    elenco.sort(key=lambda x: -x[0])   # stabile: a pari valore resta l'ordine di arrivo
    del elenco[POSTI:]


def registra_gara(massimi, stagione, giorno, competizione, casa, ospite, punti, tabellini):
    """I record di gara della stagione (massimi: voce → elenco) dopo una gara: punti, tabellini nell'ordine casa,
    ospite; ogni tabellino id → riga con le voci del motore."""
    for lato, (club, altro) in enumerate(((casa, ospite), (ospite, casa))):
        fatti, subiti = punti[lato], punti[1 - lato]
        aggiungi(massimi.setdefault("punti_squadra", []),
                 (fatti, club, altro, competizione, stagione, giorno, fatti, subiti))
        if fatti > subiti:
            aggiungi(massimi.setdefault("scarto", []),
                     (fatti - subiti, club, altro, competizione, stagione, giorno, fatti, subiti))
            aggiungi(massimi.setdefault("punti_due", []),
                     (fatti + subiti, club, altro, competizione, stagione, giorno, fatti, subiti))
        for gid, r in tabellini[lato].items():
            if r["minuti"] <= 0:
                continue
            for voce in VOCI_GARA:
                v = sum(r[k] for k in SOMME.get(voce, (voce,)))
                if voce == "minuti":
                    v = round(v)
                aggiungi(massimi.setdefault(voce, []), (v, gid, club, altro, competizione, stagione, giorno))


def unisci(albo, massimi):
    """I record di gara di sempre (albo) con quelli di una stagione (massimi), in un dizionario nuovo."""
    esito = {}
    for voce in VOCI_GARA + VOCI_SQUADRA:
        elenco = []
        for x in list(albo.get(voce, ())) + list(massimi.get(voce, ())):
            aggiungi(elenco, tuple(x))
        esito[voce] = elenco
    return esito


# ---------------------------------------------------------------- record di stagione e di carriera

def _voce(t, voce):
    """Il totale di voce in una riga delle statistiche delle stagioni passate (rimbalzi = offensivi + difensivi,
    canestri = da due + da tre); zero se la riga è stata salvata prima che la voce ci fosse."""
    posti = POSTI_VOCE[voce]
    if len(posti) == 1:
        return t[posti[0]] if posti[0] < len(t) else 0
    return sum([t[i] for i in posti if i < len(t)])


def _migliori(righe, chiave):
    """I primi POSTI di righe in ordine di chiave, che comincia dal valore più alto (il primo di ogni riga). Prima si
    tolgono quelle sotto il valore dell'ultimo posto: con molte stagioni restano poche righe da mettere in ordine."""
    if len(righe) > POSTI:
        ultimo = sorted([r[0] for r in righe], reverse=True)[POSTI - 1]
        righe = [r for r in righe if r[0] >= ultimo]
    return sorted(righe, key=chiave)[:POSTI]


def _somma(righe):
    """Una riga con le somme di più righe, lunga come VOCI_CARRIERA."""
    esito = [0] * len(VOCI_CARRIERA)
    for t in righe:
        for i, v in enumerate(t):
            esito[i] += v
    return esito


def _media(t, voce, partite_minime):
    """La media a partita o, per le percentuali (LEG185), la quota in centesimi; None se ha segnato meno di quello che
    serve in partite_minime partite."""
    if voce not in sts.PERCENTUALI:
        return _voce(t, voce) / t[0]
    segnati, tentati, minimo = sts.PERCENTUALI[voce]
    f, n = sum(_voce(t, k) for k in segnati), sum(_voce(t, k) for k in tentati)
    if not n or f < minimo * partite_minime:
        return None
    return 100.0 * (_voce(t, "punti") / (2 * (n + sts.PESO_LIBERI * _voce(t, "tlt"))) if voce == "ts" else f / n)


def _partite_stagione(carriere):
    """Le partite di chi ne ha giocate di più, stagione per stagione."""
    massime = {}
    for righe in carriere.values():
        for r in righe:
            massime[r[0]] = max(massime.get(r[0], 0), r[REGULAR][0])
    return massime


def medie_stagione(carriere):
    """Record di stagione: le migliori medie a partita di regular season, voce → [(media, id, stagione, club,
    partite)], tra chi ha giocato almeno il 60% delle partite di chi ne ha giocate di più in quella stagione."""
    massime = _partite_stagione(carriere)
    esito = {voce: [] for voce in VOCI_MEDIE}
    for gid, righe in carriere.items():
        for stagione, club, regular, _ in righe:
            partite = regular[0]
            if partite <= 0 or partite < QUOTA_STAGIONE * massime[stagione]:
                continue
            for voce in VOCI_MEDIE:
                v = _media(regular, voce, massime[stagione])
                if v is not None:
                    esito[voce].append((v, gid, stagione, club, partite))
    return {voce: _migliori(x, lambda r: (-r[0], r[2], r[1])) for voce, x in esito.items()}


def totali_stagione(carriere):
    """DEC88: i totali più alti in una regular season, voce → [(totale, id, stagione, club, partite)]."""
    righe = [(r[REGULAR], gid, r[0], r[1]) for gid, elenco in carriere.items() for r in elenco]
    esito = {}
    for voce in VOCI_TOTALI:
        esito[voce] = _migliori([(v, gid, stagione, club, t[0]) for t, gid, stagione, club in righe
                                 if (v := _voce(t, voce)) > 0], lambda r: (-r[0], r[2], r[1]))
    return esito


def totali(righe):
    """I totali di carriera nella lega di un giocatore (regular season), voce → valore, e le stagioni giocate."""
    esito = {voce: sum(_voce(r[2], voce) for r in righe) for voce in VOCI_TOTALI}
    esito["stagioni"] = len({r[0] for r in righe})
    return esito


def totali_carriera(carriere, quale=REGULAR):
    """Record di carriera nella lega, in regular season o nei playoff: voce → [(totale, id, partite)], i migliori
    POSTI."""
    tutti = [(gid, _somma(r[quale] for r in righe if r[quale])) for gid, righe in carriere.items()]
    return {voce: _migliori([(v, gid, t[0]) for gid, t in tutti if (v := _voce(t, voce)) > 0],
                            lambda r: (-r[0], r[1])) for voce in VOCI_TOTALI}


def medie_carriera(carriere):
    """LEG204: le migliori medie di carriera in regular season: voce → [(media, id, partite)]. Serve almeno il 60%
    delle partite di 3 stagioni piene (di quelle finite, se sono meno); per le percentuali i canestri di LEG185 in 3
    stagioni."""
    massime = _partite_stagione(carriere)
    if not massime:
        return {voce: [] for voce in VOCI_MEDIE}
    piene = statistics.fmean(massime.values()) * min(STAGIONI_MEDIE, len(massime))
    tutti = [(gid, _somma(r[REGULAR] for r in righe)) for gid, righe in carriere.items()]
    tutti = [(gid, t) for gid, t in tutti if t[0] and t[0] >= QUOTA_STAGIONE * piene]
    return {voce: _migliori([(v, gid, t[0]) for gid, t in tutti if (v := _media(t, voce, piene)) is not None],
                            lambda r: (-r[0], r[1])) for voce in VOCI_MEDIE}


def palmares(storia):
    """Premi, titoli e coppe di ogni giocatore: id → {premio: volte, «titoli»: n, «coppe»: n}."""
    esito = {}
    for voce in storia:
        for k, v in (voce.get("premi") or {}).items():
            for x in (v if isinstance(v, list) else [v]):
                if isinstance(x, dict) and x.get("id"):
                    d = esito.setdefault(x["id"], {})
                    d[k] = d.get(k, 0) + 1
        for chiave, nome in (("campioni", "titoli"), ("coppa", "coppe")):
            for gid in voce.get(chiave) or ():
                d = esito.setdefault(gid, {})
                d[nome] = d.get(nome, 0) + 1
    return esito


def stagioni_premi(storia, gid):
    """DEC76: le stagioni in cui un giocatore ha vinto ogni premio, titolo e coppa, dalla prima: premio → [stagione]
    (una per volta: due mesi vinti nella stessa stagione la mettono due volte)."""
    esito = {}
    for voce in storia:
        for k, n in palmares([voce]).get(gid, {}).items():
            esito.setdefault(k, []).extend([voce["stagione"]] * n)
    return esito


# ---------------------------------------------------------------- Hall of Fame (LEG154)

def punteggio(righe, premi):
    """LEG154: punteggio di carriera nella lega: punti dei premi (MVP 8, MVP delle finali 5, quintetto e difensore 3,
    marcatore e MVP della coppa 2, sesto uomo, matricola e più migliorato 1), 3 per titolo, 1 per coppa e un punto
    ogni 1000 di valutazione totale (regular season e playoff). I premi di DEC76 e DEC135 non danno punti."""
    valutazione = sum(_voce(r[2], "valutazione") + (_voce(r[3], "valutazione") if r[3] else 0) for r in righe)
    return (sum(PUNTI_PREMI.get(k, 0) * n for k, n in premi.items())
            + PUNTI_TITOLO * premi.get("titoli", 0) + PUNTI_COPPA * premi.get("coppe", 0)
            + valutazione / VALUTAZIONE_PER_PUNTO)


def entra_in_hall(righe, premi):
    """LEG154: entra chi si ritira con almeno 4 stagioni nella lega e almeno 20 punti."""
    stagioni = len({r[0] for r in righe})
    return stagioni >= STAGIONI_HALL and punteggio(righe, premi) >= SOGLIA_HALL


# ---------------------------------------------------------------- maglie ritirate (LEG155)

def stagioni_nel_club(righe, club):
    """Le stagioni giocate nel club (quelle in cui il giocatore ha chiuso la regular season lì)."""
    return len({r[0] for r in righe if r[1] == club})


def puo_avere_la_maglia(righe, club, ritirato):
    """LEG155: il club ritira la maglia di un suo ex giocatore ritirato, con almeno 2 stagioni nel club."""
    return ritirato and stagioni_nel_club(righe, club) >= STAGIONI_MAGLIA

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
import statistiche as sts

POSTI = 10                    # record per voce
VOCI_GARA = ("punti", "rimbalzi", "assist", "recuperi", "stoppate", "t3f", "valutazione")
VOCI_SQUADRA = ("punti_squadra", "scarto")
VOCI_MEDIE = ("punti", "rimbalzi", "assist", "recuperi", "stoppate", "valutazione")
VOCI_TOTALI = ("partite", "punti", "rimbalzi", "assist", "recuperi", "stoppate", "valutazione")
VOCI_CARRIERA = ("partite", "partenze") + sts.VOCI + sts.CONTEGGI     # come viste.VOCI_CARRIERA
QUOTA_STAGIONE = 0.6          # medie di una stagione: almeno il 60% delle partite di chi ne ha giocate di più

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
        for gid, r in tabellini[lato].items():
            if r["minuti"] <= 0:
                continue
            for voce in VOCI_GARA:
                v = r["rimbalzi_offensivi"] + r["rimbalzi_difensivi"] if voce == "rimbalzi" else r[voce]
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
    """Il totale di voce in una riga delle statistiche delle stagioni passate (rimbalzi = offensivi + difensivi)."""
    if voce == "rimbalzi":
        return t[VOCI_CARRIERA.index("rimbalzi_offensivi")] + t[VOCI_CARRIERA.index("rimbalzi_difensivi")]
    return t[VOCI_CARRIERA.index(voce)]


def medie_stagione(carriere):
    """Record di stagione: le migliori medie a partita di regular season, voce → [(media, id, stagione, club,
    partite)], tra chi ha giocato almeno il 60% delle partite di chi ne ha giocate di più in quella stagione."""
    massime = {}
    for righe in carriere.values():
        for stagione, _, regular, _ in righe:
            massime[stagione] = max(massime.get(stagione, 0), regular[0])
    esito = {voce: [] for voce in VOCI_MEDIE}
    for gid, righe in carriere.items():
        for stagione, club, regular, _ in righe:
            partite = regular[0]
            if partite <= 0 or partite < QUOTA_STAGIONE * massime[stagione]:
                continue
            for voce in VOCI_MEDIE:
                esito[voce].append((_voce(regular, voce) / partite, gid, stagione, club, partite))
    return {voce: sorted(x, key=lambda r: (-r[0], r[2], r[1]))[:POSTI] for voce, x in esito.items()}


def totali(righe):
    """I totali di carriera nella lega di un giocatore (regular season), voce → valore, e le stagioni giocate."""
    esito = {voce: sum(_voce(r[2], voce) for r in righe) for voce in VOCI_TOTALI}
    esito["stagioni"] = len({r[0] for r in righe})
    return esito


def totali_carriera(carriere):
    """Record di carriera nella lega: voce → [(totale, id)], i migliori POSTI."""
    tutti = {gid: totali(righe) for gid, righe in carriere.items()}
    return {voce: sorted(((t[voce], gid) for gid, t in tutti.items() if t[voce] > 0),
                         key=lambda r: (-r[0], r[1]))[:POSTI] for voce in VOCI_TOTALI}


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
    ogni 1000 di valutazione totale (regular season e playoff). I premi di DEC76 non danno punti."""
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

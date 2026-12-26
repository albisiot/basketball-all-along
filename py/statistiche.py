"""Statistiche della stagione dal motore partita, rendimento di fine stagione e premi (SPECIFICA, sezione 4,
«Crescita, declino e ritiri» e «Premi della stagione»).

Le statistiche si sommano partita per partita dai tabellini (partita.Esito). Da qui vengono:
- il minutaggio della stagione (LEG019): titolare da metà dei minuti possibili, rotazione da un quarto;
- il rendimento (prestazioni_stagione, LEG017): valutazione per 36 minuti di chi ha almeno 500 minuti, nel suo
  macro-ruolo, al netto della parte dovuta alle vittorie della squadra; poi z-score entro ±2,5. Ripreso da
  simula_draft.prestazioni_stagione del calcio, con la percentuale di vittorie al posto dei punti a partita;
- i premi, che servono solo alla storia e alle notizie.
Nessuna regola di gioco cambia qui i giocatori: invecchiamento e crescita stanno in giocatori.py.
"""
import statistics
from dataclasses import dataclass, field

import costanti as c

VOCI = ("minuti", "punti", "t2f", "t2t", "t3f", "t3t", "tlf", "tlt", "rimbalzi_offensivi", "rimbalzi_difensivi",
        "assist", "recuperi", "stoppate", "palle_perse", "falli", "falli_subiti", "stoppate_subite", "piu_meno",
        "valutazione")
# DEC81: quante doppie doppie e triple doppie (almeno 10 in due o tre di queste voci). Stanno dopo VOCI, così le righe
# salvate prima restano leggibili
CONTEGGI = ("doppie_doppie", "triple_doppie")
SOGLIE_PUNTI = (30, 40, 50, 60)     # DEC88: quante partite con almeno questi punti (una da 52 conta per 30, 40 e 50)
CONTEGGI_PUNTI = tuple(f"da_{n}" for n in SOGLIE_PUNTI)
VOCI_TRATTO = ("partite", "partenze") + VOCI + CONTEGGI    # DEC120: quello che serve a una riga di statistiche
# DEC81, LEG185: percentuali: (segnati, tentati, quanti segnati servono per ogni gara della squadra). Nella NBA servono
# 300 canestri, 82 triple o 125 liberi segnati in 82 partite
PERCENTUALI = {"tiri_pct": (("t2f", "t3f"), ("t2t", "t3t"), 300 / 82), "3p": (("t3f",), ("t3t",), 1.0),
               "tl": (("tlf",), ("tlt",), 125 / 82), "ts": (("t2f", "t3f"), ("t2t", "t3t"), 300 / 82)}
PESO_LIBERI = 0.44                  # LEG171: possessi per tiro libero, come nelle statistiche NBA
SOGLIA_DOPPIA = 10
VOCI_DOPPIE = (("punti",), ("rimbalzi_offensivi", "rimbalzi_difensivi"), ("assist",), ("recuperi",), ("stoppate",))
# DEC81, LEG186: somme di squadra per i rating, solo delle gare registrate da quando ci sono
VOCI_RATING = ("punti", "possessi", "t2f", "t2t", "t3f", "t3t", "tlf", "tlt", "rimbalzi_offensivi",
               "rimbalzi_difensivi", "assist", "palle_perse")

# LEG017: rendimento dal motore
MINUTI_RENDIMENTO = 500
GRUPPO_MINIMO = 3
GRUPPO_REGRESSIONE = 6
RENDIMENTO_MASSIMO = 2.5
# premi
QUOTA_PREMI = 0.6              # partite giocate, sul totale della squadra
PESO_DIFESA_SQUADRA = 0.25     # miglior difensore: per punto subito in meno della media a partita
QUINTETTO = {c.GUARDIA: 2, c.ALA: 2, c.CENTRO: 1}   # del quintetto difensivo; gli altri due non guardano il ruolo
VOCI_PREMIO = ("punti", "rimbalzi", "assist", "recuperi", "stoppate", "valutazione")   # le cifre del premiato


@dataclass
class Statistiche:
    """Somme di una competizione: per giocatore (id → voci, partite, partenze, squadra) e per squadra."""
    giocatori: dict = field(default_factory=dict)
    squadre: dict = field(default_factory=dict)    # numero → {giocate, vinte, fatti, subiti, rating: {...}}
    partite: int = 0
    cambi: dict = field(default_factory=dict)      # DEC120: id → [(club lasciato, le sue somme fin lì)] di chi ha cambiato

    def __setstate__(self, stato):
        self.__dict__.update(stato)
        self.__dict__.setdefault("cambi", {})      # salvataggi di prima di DEC120


def doppie(riga):
    """In quante voci (punti, rimbalzi, assist, recuperi, stoppate) una riga del tabellino arriva a 10."""
    return sum(sum(riga[v] for v in voci) >= SOGLIA_DOPPIA for voci in VOCI_DOPPIE)


def registra_rating(s, sua, altra, minuti):
    """LEG186: somma alla squadra le sue cifre della gara, i punti e i possessi dell'avversaria e i minuti giocati."""
    r = s.setdefault("rating", dict.fromkeys(VOCI_RATING + ("subiti", "possessi_subiti", "minuti", "gare"), 0))
    for v in VOCI_RATING:
        r[v] += sua[v]
    r["subiti"] += altra["punti"]
    r["possessi_subiti"] += altra["possessi"]
    r["minuti"] += minuti
    r["gare"] += 1


def registra(stat, esito, casa, ospite):
    """Aggiunge una partita (esito di partita.gioca_partita tra le squadre casa e ospite)."""
    stat.partite += 1
    minuti = c.MINUTI_PARTITA + c.MINUTI_SUPPLEMENTARE * esito.supplementari
    for lato, (numero, tabellino, fatti, subiti) in enumerate(((casa, esito.tabellino[0], *esito.punti),
                                                               (ospite, esito.tabellino[1], *reversed(esito.punti)))):
        s = stat.squadre.setdefault(numero, {"giocate": 0, "vinte": 0, "fatti": 0, "subiti": 0})
        s["giocate"] += 1
        s["vinte"] += fatti > subiti
        s["fatti"] += fatti
        s["subiti"] += subiti
        registra_rating(s, esito.squadre[lato], esito.squadre[1 - lato], minuti)
        for i, riga in tabellino.items():
            if riga["minuti"] <= 0:
                continue
            g = stat.giocatori.get(i)
            if g is None:
                g = stat.giocatori[i] = dict.fromkeys(VOCI + CONTEGGI + CONTEGGI_PUNTI, 0) | {"partite": 0, "partenze": 0, "squadra": numero}
            elif g["squadra"] != numero:
                stat.cambi.setdefault(i, []).append((g["squadra"], {v: g.get(v, 0) for v in VOCI_TRATTO}))
            g["partite"] += 1
            g["partenze"] += riga["titolare"]
            g["squadra"] = numero
            for v in VOCI:
                g[v] += riga[v]
            n = doppie(riga)
            for v, quante in zip(CONTEGGI, (2, 3)):
                if n >= quante:
                    g[v] = g.get(v, 0) + 1
            for v, soglia in zip(CONTEGGI_PUNTI, SOGLIE_PUNTI):
                if riga["punti"] >= soglia:
                    g[v] = g.get(v, 0) + 1


def tratti(stat, gid):
    """DEC120: le somme di chi ha cambiato club divise per club, in ordine: [(numero, voci)]; vuoto per tutti gli altri."""
    cambi = stat.cambi.get(gid)
    if not cambi:
        return []
    x, esito, prima = stat.giocatori[gid], [], {}
    for numero, somme in [*cambi, (x["squadra"], x)]:
        esito.append((numero, {v: somme.get(v, 0) - prima.get(v, 0) for v in VOCI_TRATTO}))
        prima = somme
    return esito


def percentuale(stat, numero):
    s = stat.squadre.get(numero)
    return s["vinte"] / s["giocate"] if s and s["giocate"] else 0.0


def minutaggi(stat, rose):
    """LEG019: {id: titolare, rotazione o riserva} per chi è in rosa; rose: {numero: [giocatori]}."""
    esito = {}
    for numero, rosa in rose.items():
        possibili = stat.squadre.get(numero, {}).get("giocate", 0) * c.MINUTI_PARTITA
        for g in rosa:
            quota = stat.giocatori.get(g.id, {}).get("minuti", 0.0) / possibili if possibili else 0.0
            esito[g.id] = (c.TITOLARE if quota >= c.QUOTA_TITOLARE
                           else c.ROTAZIONE if quota >= c.QUOTA_ROTAZIONE else c.RISERVA_ROSA)
    return esito


def effetto_squadra(gruppo):
    """Coefficiente della percentuale di vittorie nella regressione valutazione ~ valore + percentuale."""
    mv = statistics.fmean(x[1] for x in gruppo)
    mx = statistics.fmean(x[2] for x in gruppo)
    my = statistics.fmean(x[3] for x in gruppo)
    sxx = sum((x[2] - mx) ** 2 for x in gruppo)
    syy = sum((x[3] - my) ** 2 for x in gruppo)
    sxy = sum((x[2] - mx) * (x[3] - my) for x in gruppo)
    sxv = sum((x[2] - mx) * (x[1] - mv) for x in gruppo)
    syv = sum((x[3] - my) * (x[1] - mv) for x in gruppo)
    det = sxx * syy - sxy ** 2
    return (sxx * syv - sxy * sxv) / det if det > 1e-9 else 0.0


def prestazioni_stagione(stat, giocatori):
    """LEG017: {id: rendimento} entro ±2,5; chi non ha 500 minuti o è in un gruppo troppo piccolo non c'è (vale 0).
    giocatori: id → Giocatore (valore e ruolo di fine stagione)."""
    gruppi = {}
    for i, x in stat.giocatori.items():
        g = giocatori.get(i)
        if g is None or x["minuti"] < MINUTI_RENDIMENTO:
            continue
        gruppi.setdefault(g.ruolo, []).append((i, 36.0 * x["valutazione"] / x["minuti"], g.valore,
                                               percentuale(stat, x["squadra"])))
    rendimenti = {}
    for gruppo in gruppi.values():
        if len(gruppo) < GRUPPO_MINIMO:
            continue
        b = effetto_squadra(gruppo) if len(gruppo) >= GRUPPO_REGRESSIONE else 0.0
        media_vittorie = statistics.fmean(x[3] for x in gruppo)
        netti = [v - b * (p - media_vittorie) for _, v, _, p in gruppo]
        m = statistics.fmean(netti)
        sd = statistics.pstdev(netti) or 1.0
        for (i, *_), v in zip(gruppo, netti):
            rendimenti[i] = max(-RENDIMENTO_MASSIMO, min(RENDIMENTO_MASSIMO, (v - m) / sd))
    return rendimenti


def per_partita(x, voce):
    return x[voce] / x["partite"] if x["partite"] else 0.0


def concorrenti(stat, quota=QUOTA_PREMI):
    """LEG120: chi concorre ai premi: almeno il 60% delle partite della sua squadra, o la quota votata dalla lega
    (LEG260). {id: voci}."""
    return {i: x for i, x in stat.giocatori.items()
            if x["partite"] >= quota * stat.squadre[x["squadra"]]["giocate"]}


def valutazioni(stat):
    """La valutazione media in regular season di chi concorre ai premi: a inizio stagione si tiene quella della
    stagione prima, per il premio del più migliorato. {id: valutazione a partita}."""
    return {i: per_partita(x, "valutazione") for i, x in concorrenti(stat).items()} if stat is not None else {}


def classifica_mvp(stat, giocatori, quota=QUOTA_PREMI):
    """LEG120: chi concorre ai premi, dal voto più alto per l'MVP: valutazione media × (0,5 + quota di vittorie della
    squadra). Con questa classifica si danno l'MVP e i quintetti, e durante la stagione la corsa all'MVP (LEG276)."""
    voti = {i: per_partita(x, "valutazione") * (0.5 + percentuale(stat, x["squadra"]))
            for i, x in concorrenti(stat, quota).items() if i in giocatori}
    return sorted(voti, key=lambda i: (voti[i], i), reverse=True)


def premi(stat, giocatori, matricole, prima=None, quota=QUOTA_PREMI):
    """LEG120: premi della regular season: {premio: id} (primo, secondo quintetto e quintetto difensivo: elenchi di id).
    Primo e secondo quintetto (DEC77) sono i posti 1-5 e 6-10 della classifica per l'MVP, di qualsiasi ruolo.
    matricole: id al primo anno dopo il draft annuale; prima: valutazioni medie della stagione prima (valutazioni()).
    Chi non ha giocato almeno il 60% delle partite della squadra, o la quota votata dalla lega (LEG260), non concorre; per
    il più migliorato serve il 60% anche nella stagione prima."""
    ammessi = {i: x for i, x in concorrenti(stat, quota).items() if i in giocatori}
    if not ammessi:
        return {}
    prima = prima or {}
    subiti = {k: s["subiti"] / s["giocate"] for k, s in stat.squadre.items() if s["giocate"]}
    media_subiti = statistics.fmean(subiti.values())

    def migliore(candidati, chiave):
        candidati = list(candidati)
        return max(candidati, key=lambda i: (chiave(ammessi[i]), i)) if candidati else None

    def difesa(x):
        per36 = 36.0 * (x["recuperi"] + x["stoppate"] + x["rimbalzi_difensivi"]) / max(1.0, x["minuti"])
        return per36 + PESO_DIFESA_SQUADRA * (media_subiti - subiti[x["squadra"]])

    valutazione = lambda x: per_partita(x, "valutazione")   # noqa: E731
    corsa = classifica_mvp(stat, giocatori, quota)
    migliorati = [i for i in ammessi if i in prima and valutazione(ammessi[i]) > prima[i]]
    esito = {
        "mvp": corsa[0],
        "marcatore": migliore(ammessi, lambda x: per_partita(x, "punti")),
        "difensore": migliore(ammessi, difesa),
        "matricola": migliore((i for i in ammessi if i in matricole), valutazione),
        "sesto_uomo": migliore((i for i, x in ammessi.items() if 2 * x["partenze"] < x["partite"]), valutazione),
        "migliorato": max(migliorati, key=lambda i: (valutazione(ammessi[i]) - prima[i], i)) if migliorati else None,
    }
    esito["quintetto"] = corsa[:c.IN_CAMPO]
    esito["quintetto_2"] = corsa[c.IN_CAMPO:2 * c.IN_CAMPO]
    esito["quintetto_difensivo"] = [i for ruolo, n in QUINTETTO.items() for i in sorted(
        (i for i in ammessi if giocatori[i].ruolo == ruolo), key=lambda i: (difesa(ammessi[i]), i), reverse=True)[:n]]
    return esito


def cifre_premio(x):
    """Le cifre a partita del premiato nelle partite del premio, a un decimale (restano nella storia)."""
    p = max(1, x["partite"])
    righe = dict(x, rimbalzi=x["rimbalzi_offensivi"] + x["rimbalzi_difensivi"])
    return {"partite": x["partite"]} | {v: round(righe[v] / p, 1) for v in VOCI_PREMIO}


def mvp_squadra(stat, numero):
    """Il giocatore della squadra con la valutazione totale più alta in una competizione (Final Eight, finale)."""
    candidati = [i for i, x in stat.giocatori.items() if x["squadra"] == numero]
    return max(candidati, key=lambda i: (stat.giocatori[i]["valutazione"], i)) if candidati else None

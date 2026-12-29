"""Giocatori e tecnici inventati (SPECIFICA, sezione 4, «Giocatori e tecnici inventati»; LEG027, LEG035, DEC37).

Con la scelta «inventati» della nuova carriera il catalogo di quella carriera non è quello vero: è un catalogo
nuovo, creato dal seme della carriera, con lo stesso numero di giocatori e di tecnici e le stesse fasce, posizioni e
livelli di quello vero, così la lega resta tarata come prima. Ogni inventato prende fascia, posizione e livello da un
giocatore vero (il suo «posto»), ma il profilo lo prende da altri 3 giocatori veri della stessa posizione e di livello
vicino: aree, tendenze, capacità, altezza e peso sono la media pesata dei loro scarti dalla media della posizione,
riportata alla varietà di un giocatore solo (diviso per la radice della somma dei pesi al quadrato), più una piccola
parte casuale; la parte mescolata si riduce quanto basta perché, con quella casuale, la varietà di ogni voce sia
quella del catalogo vero. Nome, nazionalità e mano sono nuovi; la nazionalità è quella del modello con il peso più
alto, con i paesi che non ci sono più portati a quelli di oggi. I tecnici nascono allo stesso modo da 3 tecnici veri,
con un modello prevalente da cui prendono sistema, difesa, quintetto, compiti e rotazione.

Il caso è ripetibile: tre generatori con il seme della carriera, uno per i valori, uno per il fisico e uno per i nomi,
così i valori (gli unici che il motore usa) non dipendono dalle informazioni pubbliche caricate né dai nomi. I nomi
non sono quelli di nessun giocatore o tecnico vero e sono tutti diversi tra loro. Il catalogo inventato si salva con
la carriera (Lega.inventati): un catalogo vero cambiato in una versione nuova non cambia le carriere già iniziate.

Quando la riserva da cui nascono le classi del draft sta per finire, in qualsiasi carriera entra una leva: un gruppo
di giocatori inventati nuovi, fatti allo stesso modo (genera_leva; LEG221, DEC95), salvati con lei (Lega.leva).
"""
import bisect
import itertools
import math
import random
import statistics
from dataclasses import replace

import costanti as c
import nomi
import tecnici as tc

VERSIONE = 1
# LEG027: giocatori inventati
PREFISSO_GIOCATORI = "I-"
MODELLI = 3                 # giocatori veri mescolati per ogni inventato
VICINI = 40                 # scelti tra i 40 della stessa posizione con il livello più vicino al posto
FORMA_PESI = 2.0            # pesi dei modelli: gamma(2, 1), poi divisi per la somma
RUMORE_AREE = 2.0
RUMORE_TENDENZE = 4.0
RUMORE_CAPACITA = 1.5
RUMORE_ALTEZZA = 2.0        # cm
RUMORE_PESO = 3.0           # kg
FATTORE_MINIMO = 0.5
QUOTA_MANCINI = 0.095       # 663 mancini su 6.958 nel catalogo vero
ALTEZZE_TIPICHE = dict(zip(c.POSIZIONI, (188, 196, 201, 206, 211)))   # cm, senza informazioni pubbliche
INDICE_MASSA = 24.5         # kg/m², senza informazioni pubbliche
NAZIONE_RIPIEGO = "Stati Uniti"
# LEG035: tecnici inventati
PREFISSO_TECNICI = "IT-"
MODELLI_TECNICI = 3
PESO_PRINCIPALE = (0.5, 0.7)    # peso del modello prevalente; gli altri due si dividono il resto
RUMORE_FILOSOFIA = 5.0
RUMORE_COMPETENZE = 2.0
RUMORE_GIOVANI = 5.0
LIMITI_GIOVANI = (10, 90)

# paesi che non ci sono più: se il giocatore ne ha anche uno di oggi restano solo quelli di oggi, altrimenti diventano
# questi; la repubblica sovietica lituana è la Lituania anche accanto all'Unione Sovietica
RINOMINATE = {"Repubblica Socialista Sovietica Lituana": "Lituania"}
STORICHE = {"Unione Sovietica": "Russia", "Jugoslavia": "Serbia", "Serbia e Montenegro": "Serbia",
            "Cecoslovacchia": "Repubblica Ceca", "Germania Ovest": "Germania", "Germania Est": "Germania"}


def moderne(nazioni):
    """Le nazioni di oggi di un giocatore vero, nello stesso ordine e senza ripetizioni."""
    nazioni = [RINOMINATE.get(n, n) for n in nazioni if n]
    oggi = [n for n in nazioni if n not in STORICHE]
    return tuple(dict.fromkeys(oggi or [STORICHE[n] for n in nazioni]))


def genera(dati, seme, con_tecnici=True, altri=()):
    """Il catalogo inventato di una carriera (tipi di base, come il pacchetto): giocatori, informazioni, nazioni,
    tecnici e informazioni dei tecnici. dati: il catalogo vero (lega.Dati). Con con_tecnici falso solo i giocatori
    (gli stessi, a parità di seme). altri: altri nomi veri che nessun inventato può avere."""
    valori = random.Random(f"{seme}|inventati")
    fisico = random.Random(f"{seme}|inventati|fisico")
    per_nomi = random.Random(f"{seme}|inventati|nomi")
    giocatori, info, nazioni = _giocatori(dati, valori, fisico)
    tecnici, info_tecnici = _tecnici(dati, valori) if con_tecnici else ([], {})
    vietati = ({nomi.normalizza(x["nome"]) for x in dati.giocatori.values()}
               | {nomi.normalizza(t["nome"]) for t in dati.tecnici} | {nomi.normalizza(x) for x in altri})
    usati = set()
    _battezza(giocatori, nazioni, per_nomi, vietati, usati)
    for t in tecnici:
        t["nome"] = nomi.genera(per_nomi, info_tecnici[t["id"]]["nazione"], vietati, usati)[0]
    return {"versione": VERSIONE, "giocatori": giocatori, "info": info, "nazioni": nazioni, "tecnici": tecnici,
            "info_tecnici": info_tecnici}


def _battezza(giocatori, nazioni, per_nomi, vietati, usati):
    """I nomi dei giocatori, secondo la prima nazionalità."""
    for gid, g in giocatori.items():
        origine = nazioni[gid][0] if nomi.conosciuta(nazioni[gid][0]) else NAZIONE_RIPIEGO
        g["nome"] = nomi.genera(per_nomi, origine, vietati, usati)[0]


def genera_leva(veri, seme, numero, quanti, quote, primo, vietati):
    """LEG221, DEC95: la leva numero «numero» della carriera: quanti giocatori inventati nuovi, con gli id da «primo»
    in poi. I posti vengono dal catalogo vero in proporzione a fascia e posizione, ogni fascia con il suo peso (quote:
    fascia → peso). Il caso viene solo dal seme della carriera e dal numero della leva. vietati: i nomi già usati,
    normalizzati. Restituisce giocatori, informazioni e nazioni, come in genera."""
    base = f"{seme}|leva|{numero}"
    valori = random.Random(base)
    posti = _posti_leva(veri.giocatori, quanti, quote, valori)
    giocatori, info, nazioni = _giocatori(veri, valori, random.Random(f"{base}|fisico"), posti, primo)
    _battezza(giocatori, nazioni, random.Random(f"{base}|nomi"), vietati, set())
    return {"giocatori": giocatori, "info": info, "nazioni": nazioni}


def _posti_leva(schede, quanti, quote, rnd):
    """Estrazione a passo costante sui posti in fila per fascia e posizione: ogni gruppo ha la sua parte, più o meno
    uno, e nessun posto esce due volte."""
    fila = sorted(schede)
    rnd.shuffle(fila)
    fila.sort(key=lambda i: (schede[i]["fascia"], schede[i]["posizione"]))
    somme = list(itertools.accumulate(quote[schede[i]["fascia"]] for i in fila))
    passo = somme[-1] / quanti
    partenza = rnd.random() * passo
    return [fila[min(len(fila) - 1, bisect.bisect_right(somme, partenza + k * passo))] for k in range(quanti)]


def genera_oggi(dati, seme, nba=False):
    """LEG166, DEC62: il catalogo di una carriera della stagione 2026-27: i giocatori inventati (la riserva da cui
    nascono le classi del draft), i tecnici inventati (la riserva dei tecnici, LEG167, DEC63) e, alla voce «oggi», gli
    id dei giocatori veri della stagione e dei tecnici della lega moderna, presi da dati.oggi al momento della
    creazione e salvati con la carriera. I giocatori inventati sono gli stessi che senza i tecnici. Con nba (LEG299)
    anche le schede dei tecnici NBA che non sono nel catalogo, le posizioni e le maglie di oggi."""
    squadre = dati.oggi["nba"] if nba else {"tecnici": [], "aggiunti": {}}
    inventati = genera(dati, seme, altri=[t["nome"] for t in squadre["tecnici"]])
    tecnici, nuovi = {t["id"] for t in dati.tecnici}, [t["id"] for t in squadre["tecnici"]]
    inventati["oggi"] = {"stagione": dati.oggi.get("stagione", ""),
                         "giocatori": sorted(i for i in {*dati.oggi["giocatori"], *squadre["aggiunti"]}
                                             if i in dati.giocatori),
                         "tecnici": [t for t in dati.oggi.get("tecnici", []) if t in tecnici] + nuovi}
    if nba:
        inventati["tecnici"] += squadre["tecnici"]
        inventati["oggi"].update(posizioni=squadre["posizioni"], maglie=squadre["maglie"])
    return inventati


def con_leva(dati, leva):
    """I dati della carriera con i giocatori di una o più leve (LEG221); quelli di prima non cambiano."""
    if not leva:
        return dati
    return replace(dati, giocatori={**dati.giocatori, **leva["giocatori"]}, info={**dati.info, **leva["info"]},
                   nazioni={**dati.nazioni, **leva["nazioni"]}, veri=dati.veri if dati.veri is not None else dati)


def dati_carriera(dati, inventati, leva=None):
    """I dati che la carriera usa, con le leve entrate finora (LEG221): catalogo_carriera più con_leva."""
    return con_leva(catalogo_carriera(dati, inventati), leva)


def catalogo_carriera(dati, inventati):
    """I dati della carriera alla creazione: il catalogo vero, o con il catalogo inventato al posto di giocatori, tecnici,
    nazioni e informazioni (niente compagni di squadra veri); il catalogo vero resta in «veri» per «Simile a»
    (LEG099). Nelle carriere della stagione 2026-27 (LEG166) i giocatori veri della stagione più gli inventati, i
    tecnici della lega moderna più gli inventati della riserva (LEG167; nessuno nelle carriere create prima), i
    compagni di squadra veri; con le squadre NBA (LEG299) anche le posizioni di oggi, e la maglia di oggi prima delle
    altre."""
    if not inventati:
        return dati
    if "oggi" in inventati:
        veri = [i for i in inventati["oggi"]["giocatori"] if i in dati.giocatori]
        scelti, maglie = set(inventati["oggi"]["tecnici"]), inventati["oggi"].get("maglie", {})
        schede = {i: dati.giocatori[i] for i in veri}
        for i, (posizione, secondarie) in inventati["oggi"].get("posizioni", {}).items():
            schede[i] = {**schede[i], "posizione": posizione, "secondarie": secondarie}
        return replace(dati, giocatori={**schede, **inventati["giocatori"]},
                       tecnici=[t for t in dati.tecnici if t["id"] in scelti] + list(inventati.get("tecnici", ())),
                       info_tecnici={**dati.info_tecnici, **inventati.get("info_tecnici", {})},
                       info={**{i: dati.info[i] for i in veri if i in dati.info}, **inventati["info"]},
                       nazioni={**{i: dati.nazioni[i] for i in veri if i in dati.nazioni}, **inventati["nazioni"]},
                       maglie={**dati.maglie, **{i: [n, *(x for x in dati.maglie.get(i, ()) if x != n)]
                                                 for i, n in maglie.items()}},
                       veri=dati)
    return replace(dati, giocatori=inventati["giocatori"], tecnici=inventati["tecnici"], info=inventati["info"],
                   info_tecnici=inventati["info_tecnici"], nazioni=inventati["nazioni"], compagni=frozenset(),
                   veri=dati)


# ---------------------------------------------------------------- giocatori (LEG027)

def _pesi(rnd, n):
    """Pesi dei modelli (gamma(2, 1) divisi per la somma) moltiplicati per la scala che riporta la media pesata alla
    varietà di un giocatore solo: 1 / radice della somma dei pesi al quadrato."""
    grezzi = [rnd.gammavariate(FORMA_PESI, 1.0) for _ in range(n)]
    totale = sum(grezzi)
    pesi = [x / totale for x in grezzi]
    scala = 1.0 / math.sqrt(sum(p * p for p in pesi))
    return pesi, [scala * p for p in pesi]


def _misto(media, valori, q, fattore=1.0):
    """Media della posizione più gli scarti dei modelli pesati e riportati alla varietà di un giocatore solo
    (q: pesi già moltiplicati per la scala), per il fattore che lascia posto alla parte casuale."""
    return media + fattore * sum(qq * (v - media) for qq, v in zip(q, valori))


def _misti(medie, fattori, vettori, q):
    """_misto per tutte le voci di un vettore."""
    somma = sum(q)
    pesate = [0.0] * len(medie)
    for qq, v in zip(q, vettori):
        pesate = [e + qq * x for e, x in zip(pesate, v)]
    return [m + f * (e - m * somma) for m, f, e in zip(medie, fattori, pesate)]


def _fattore(valori, rumore):
    """Quanto tenere degli scarti mescolati perché, con la parte casuale, abbiano la varietà del catalogo vero:
    radice di 1 − rumore² / varianza, almeno FATTORE_MINIMO."""
    varianza = statistics.pvariance(valori) if len(valori) > 1 else 0.0
    return math.sqrt(max(FATTORE_MINIMO ** 2, 1.0 - rumore ** 2 / varianza)) if varianza > 0 else FATTORE_MINIMO


def _limita(x, basso, alto):
    return max(basso, min(alto, round(x)))


def _vicini(ordinati, livelli, livello, escluso):
    """I VICINI giocatori della posizione con il livello più vicino, senza quello del posto."""
    k = bisect.bisect_left(livelli, livello)
    sinistra, destra, esito = k - 1, k, []
    while len(esito) < VICINI and (sinistra >= 0 or destra < len(ordinati)):
        if destra >= len(ordinati) or (sinistra >= 0 and livello - livelli[sinistra] <= livelli[destra] - livello):
            scelto, sinistra = ordinati[sinistra], sinistra - 1
        else:
            scelto, destra = ordinati[destra], destra + 1
        if scelto != escluso:
            esito.append(scelto)
    return sorted(esito)


def _giocatori(dati, rnd, fisico, posti=None, primo=1):
    """Un inventato per ogni posto (id di un giocatore vero), con gli id da «primo» in poi; senza posti, tutti."""
    schede, formule = dati.giocatori, dati.formule
    ids = sorted(schede)
    aree = list(schede[ids[0]]["aree"])
    tendenze = list(schede[ids[0]]["tendenze"])
    capacita = list(schede[ids[0]]["capacita"])
    legami = [(aree.index(formule[k][0]), aree.index(formule[k][1]), formule[k][2]) for k in capacita]

    def altezza(i):
        return (dati.info.get(i) or {}).get("altezza")

    def massa(i):
        x = dati.info.get(i) or {}
        return x["peso"] / (x["altezza"] / 100) ** 2 if x.get("peso") and x.get("altezza") else None

    # vettori nell'ordine dei codici: scarti delle aree dal livello, tendenze, residui delle capacità dalla formula
    scarti, tend, res = {}, {}, {}
    for i in ids:
        s = schede[i]
        va = [s["aree"][a] for a in aree]
        scarti[i] = [x - s["livello"] for x in va]
        tend[i] = [s["tendenze"][k] for k in tendenze]
        res[i] = [s["capacita"][k] - (p * va[a1] + (1 - p) * va[a2]) for k, (a1, a2, p) in zip(capacita, legami)]
    per_posizione, livelli, medie = {}, {}, {}
    for p in c.POSIZIONI:
        gruppo = sorted((i for i in ids if schede[i]["posizione"] == p), key=lambda i: (schede[i]["livello"], i))
        per_posizione[p] = gruppo
        livelli[p] = [schede[i]["livello"] for i in gruppo]
        alte = [altezza(i) for i in gruppo if altezza(i)]
        masse = [massa(i) for i in gruppo if massa(i)]
        pesi_pos = [dati.pesi_aree[a][p] for a in aree]
        colonne = {"aree": (list(zip(*(scarti[i] for i in gruppo))), RUMORE_AREE),
                   "tendenze": (list(zip(*(tend[i] for i in gruppo))), RUMORE_TENDENZE),
                   "residui": (list(zip(*(res[i] for i in gruppo))), RUMORE_CAPACITA)}
        medie[p] = {"altezza": statistics.fmean(alte) if alte else ALTEZZE_TIPICHE[p],
                    "fattore_altezza": _fattore(alte, RUMORE_ALTEZZA) if alte else 1.0,
                    "massa": statistics.fmean(masse) if masse else INDICE_MASSA,
                    "pesi": pesi_pos, "totale": sum(pesi_pos)}
        for nome, (elenco, rumore) in colonne.items():
            medie[p][nome] = [statistics.fmean(col) for col in elenco]
            medie[p]["fattori_" + nome] = [_fattore(col, rumore) for col in elenco]
    posti = list(ids if posti is None else posti)
    rnd.shuffle(posti)
    cifre = max(5, len(str(primo + len(posti) - 1)))
    gauss = rnd.gauss
    giocatori, info, nazioni = {}, {}, {}
    for numero, posto in enumerate(posti, start=primo):
        gid = f"{PREFISSO_GIOCATORI}{numero:0{cifre}d}"
        sorgente = schede[posto]
        p, livello = sorgente["posizione"], sorgente["livello"]
        m = medie[p]
        modelli = rnd.sample(_vicini(per_posizione[p], livelli[p], livello, posto), MODELLI)
        pesi, q = _pesi(rnd, MODELLI)
        principale = modelli[max(range(MODELLI), key=lambda k: pesi[k])]
        grezze = [livello + x + gauss(0, RUMORE_AREE)
                  for x in _misti(m["aree"], m["fattori_aree"], [scarti[x] for x in modelli], q)]
        spostamento = livello - sum(x * w for x, w in zip(grezze, m["pesi"])) / m["totale"]
        va = [_limita(x + spostamento, 1, 99) for x in grezze]
        vt = [_limita(x + gauss(0, RUMORE_TENDENZE), 0, 100)
              for x in _misti(m["tendenze"], m["fattori_tendenze"], [tend[x] for x in modelli], q)]
        vc = [_limita(pp * va[a1] + (1 - pp) * va[a2] + x + gauss(0, RUMORE_CAPACITA), 1, 99)
              for (a1, a2, pp), x in zip(legami, _misti(m["residui"], m["fattori_residui"],
                                                        [res[x] for x in modelli], q))]
        giocatori[gid] = {"nome": "", "fascia": sorgente["fascia"], "livello": livello, "posizione": p,
                          "secondarie": list(schede[principale]["secondarie"]), "aree": dict(zip(aree, va)),
                          "tendenze": dict(zip(tendenze, vt)), "capacita": dict(zip(capacita, vc))}
        nazioni[gid] = moderne(dati.nazioni.get(principale, ())) or (NAZIONE_RIPIEGO,)
        # il fisico ha il suo generatore e le sue estrazioni ci sono sempre, con o senza informazioni pubbliche
        alto = (_misto(m["altezza"], [altezza(x) or m["altezza"] for x in modelli], q, m["fattore_altezza"])
                + fisico.gauss(0, RUMORE_ALTEZZA))
        indice_massa = _misto(m["massa"], [massa(x) or m["massa"] for x in modelli], q)
        peso_kg = indice_massa * (alto / 100) ** 2 + fisico.gauss(0, RUMORE_PESO)
        mano = "sinistra" if fisico.random() < QUOTA_MANCINI else "destra"
        info[gid] = {"nazione": " / ".join(nazioni[gid]), "anno": None, "mano": mano, "altezza": round(alto),
                     "peso": round(peso_kg), "circuito": "", "squadre": []}
    return giocatori, info, nazioni


# ---------------------------------------------------------------- tecnici (LEG035)

def _tecnici(dati, rnd):
    catalogo = sorted(dati.tecnici, key=lambda t: t["id"])
    voci = list(catalogo[0]["filosofia"])
    competenze = list(tc.COMPETENZE)
    medie = {v: statistics.fmean(t["filosofia"][v] for t in catalogo) for v in voci}
    medie_res = {v: statistics.fmean(t["competenze"][v] - t["indice"] for t in catalogo) for v in competenze}
    media_giovani = statistics.fmean(t["giovani"] for t in catalogo)
    posti = [(t["indice"], t["fascia"]) for t in catalogo]
    rnd.shuffle(posti)
    cifre = len(str(len(posti)))
    tecnici, info = [], {}
    for numero, (indice, fascia) in enumerate(posti, start=1):
        tid = f"{PREFISSO_TECNICI}{numero:0{max(3, cifre)}d}"
        modelli = rnd.sample(catalogo, MODELLI_TECNICI)
        primo = rnd.uniform(*PESO_PRINCIPALE)
        quota = rnd.random()
        pesi = [primo, (1 - primo) * quota, (1 - primo) * (1 - quota)]
        scala = 1.0 / math.sqrt(sum(p * p for p in pesi))
        q = [scala * p for p in pesi]
        principale = modelli[0]
        filosofia = {v: _limita(_misto(medie[v], [t["filosofia"][v] for t in modelli], q)
                                + rnd.gauss(0, RUMORE_FILOSOFIA), 0, 100) for v in voci}
        grezze = {v: indice + _misto(medie_res[v], [t["competenze"][v] - t["indice"] for t in modelli], q)
                  + rnd.gauss(0, RUMORE_COMPETENZE) for v in competenze}
        spostamento = indice - statistics.fmean(grezze.values())
        tarate = {v: _limita(x + spostamento, 1, 100) for v, x in grezze.items()}
        giovani = _limita(_misto(media_giovani, [t["giovani"] for t in modelli], q)
                          + rnd.gauss(0, RUMORE_GIOVANI), *LIMITI_GIOVANI)
        tecnici.append({"id": tid, "nome": "", "indice": round(statistics.fmean(tarate.values()), 1), "fascia": fascia,
                        "filosofia": filosofia, "id_giocatore": None, "competenze": tarate,
                        "sistema": principale["sistema"], "difesa": principale["difesa"],
                        "quintetto": principale["quintetto"], "compiti": list(principale["compiti"]),
                        "giovani": giovani, "rotazione": principale["rotazione"],
                        "dimensioni": tc.dimensioni(filosofia, dati.dimensioni), "versione": ""})
        origine = (dati.info_tecnici.get(principale["id"]) or {}).get("nazione")
        nazione = (moderne((origine,)) or (NAZIONE_RIPIEGO,))[0]
        if not nomi.conosciuta(nazione):
            nazione = NAZIONE_RIPIEGO
        info[tid] = {"nazione": nazione, "nascita": None, "periodo": "",
                     "stile": f"{principale['sistema']}, difesa {principale['difesa'].lower()}", "note": ""}
    return tecnici, info

"""La carriera «NBA di oggi» (DEC140; SPECIFICA, sezione 4, «NBA di oggi»; LEG299-LEG301): le 30 squadre NBA della
stagione 2026-27, ognuna con la sua rosa e il suo tecnico, al posto del draft iniziale.

- LEG299: la partenza: 30 club numerati in ordine di nome, tecnico e rosa di oggi, staff scelto dai club, gli altri
  giocatori NBA svincolati, ogni club conosce i suoi come a fine stagione, i rivali di sempre sono quelli veri;
- LEG300: i contratti: chi è stato scelto da poco ha quello da esordiente, con le stagioni che gli restano; gli altri
  come dopo il draft iniziale (LEG083);
- LEG301: i giocatori di EuroLeague restano in Europa e ogni estate alcuni diventano svincolati.

Nessun nome di squadra o di persona sta qui: arrivano tutti dal pacchetto (dati.oggi["nba"], strumenti/dati_lega.py).
Il modulo riceve la Lega come parametro e non importa lega.py.
"""
import copy
import math
import random

import conoscenza as cn
import contratti as ct
import draft
import mercato as mc
import staff as sf
import tecnici as tc

SQUADRE = 30
SCELTE = 60                  # scelte di un draft NBA: dove cade un esordiente tra la prima e l'ultima (LEG084)
ROTAZIONE = 8                # chi conta per dire a che punto è una squadra
STAGIONI_INTERIM = 1         # LEG299: il contratto di un tecnico ad interim
# LEG301: chi arriva dall'Europa
ARRIVI = 4                   # al massimo, ogni estate
ETA_ARRIVO = 32              # dopo non si muove più
VALORE_ARRIVO = 60.0         # chi vale meno non ha mercato: resta dov'è
SCALA_ARRIVO = 4.0           # la probabilità raddoppia ogni 4 punti di valore


def dati_nba(dati):
    """Le squadre NBA del pacchetto; vuoto se non ci sono."""
    return dati.oggi.get("nba") or {}


def numero(dati, sigla):
    """Il numero del club con quella sigla, da 1 a 30."""
    sigle = [q["sigla"] for q in dati_nba(dati)["squadre"]]
    if sigla not in sigle:
        raise ValueError(f"Squadra NBA sconosciuta: {sigla}")
    return sigle.index(sigla) + 1


def giocatori_di_oggi(dati):
    """id → età e valore di oggi, anche di chi è entrato in una rosa dopo l'elenco della stagione."""
    return {**dati.oggi["giocatori"], **dati_nba(dati)["aggiunti"]}


def anno(dati):
    """L'anno in cui comincia la stagione di oggi: quello dell'ultimo draft."""
    return int(dati.oggi["stagione"][:4])


def presenta(dati):
    """Le squadre tra cui sceglie l'utente, in ordine di nome: conference, tecnico, i tre migliori e, per dire a che punto
    è la squadra, il suo posto tra le 30 per la forza degli 8 migliori. Vuoto se i dati non ci sono."""
    nba = dati_nba(dati)
    if not nba:
        return []
    oggi, tecnici = giocatori_di_oggi(dati), {t["id"]: t["nome"] for t in [*dati.tecnici, *nba["tecnici"]]}
    rose = {q["sigla"]: sorted(q["rosa"], key=lambda i: (-oggi[i]["valore"], i)) for q in nba["squadre"]}
    forza = {k: sum(oggi[i]["valore"] for i in rosa[:ROTAZIONE]) for k, rosa in rose.items()}
    posti = {k: n for n, k in enumerate(sorted(forza, key=lambda k: (-forza[k], k)), start=1)}
    return [{"sigla": q["sigla"], "nome": q["nome"], "conference": q["conference"], "colori": list(q["colori"]),
             "tecnico": tecnici[q["tecnico"]], "migliori": [dati.giocatori[i]["nome"] for i in rose[q["sigla"]][:3]],
             "posto": posti[q["sigla"]]} for q in nba["squadre"]]


# ---------------------------------------------------------------- partenza (LEG299, LEG300)

def comincia(lega, dati, liberi):
    """Tecnici, staff, rose, conoscenza e contratti dei 30 club. dati: quelli del pacchetto; liberi: tutti i giocatori veri
    di oggi, che da qui stanno nelle rose, tra gli svincolati o in Europa."""
    nba, per_id = dati_nba(dati), {t.id: t for t in lega.tecnici}
    par, media = lega.regole.cassa, lega.contesto.media_tecnici
    per_sigla = {q["sigla"]: s for q, s in zip(nba["squadre"], lega.squadre)}
    for q, s in zip(nba["squadre"], lega.squadre):
        tc.firma(s, per_id[q["tecnico"]], media, par, STAGIONI_INTERIM if q["interim"] else None)
        for i in q["rosa"]:
            draft.prendi(s, lega.giocatori[i])
        lega.rivali.storici[s.numero] = per_sigla[q["rivale"]].numero
    sf.iniziali([lega.per_numero[k] for k in lega.inizio["turni_staff"]], lega.staff, par)
    svincolati = set(nba["svincolati"])
    lega.liberi = [g for g in liberi if g.id in svincolati]
    lega.europa = [g for g in liberi if g.squadra is None and g.id not in svincolati]
    conosce(lega)
    draft.nuove_scelte(lega.squadre, lega.regole.giri_annuali, lega.contesto.stagione)
    rif = lega.contesto.riferimento = mc.riferimento(lega.squadre)
    scelte = {lega.giocatori[i]: x for i, x in nba["scelte"].items() if lega.giocatori[i].squadra is not None}
    lega.contesto.tetto = mc.contratti_iniziali(lega.squadre, lega.regole.tetto, rif, lega.rnd,
                                                in_corso(scelte, anno(dati), rif))
    lega.inizio = {"ordine": lega.inizio["ordine"],
                   "matricole": sorted(g.id for g, (quando, _, _) in scelte.items() if quando == anno(dati))}


def in_corso(scelte, ultimo, rif):
    """LEG300: id → il contratto da esordiente di chi è stato scelto da poco. scelte: giocatore → [anno, giro, numero];
    ultimo: l'anno dell'ultimo draft. Chi sarebbe già nelle stagioni dell'opzione ce l'ha solo se al club conveniva,
    come nel gioco (LEG084); gli altri hanno un contratto di mercato."""
    esito = {}
    for g, (quando, _, n) in scelte.items():
        k = ct.esordiente_in_corso(n, SCELTE, ultimo - quando)
        if k.opzione or k.stipendio <= mc.richiesta(g, rif, math.inf):
            esito[g.id] = k
    return esito


def conosce(lega):
    """LEG299: i club si conoscono già: come alla fine di una stagione giocata insieme (LEG080)."""
    in_lega = [g for s in lega.squadre for g in s.rosa]
    for s in lega.squadre:
        cn.fine_stagione(s.conoscenza, s.rosa, in_lega, sf.valore(s, sf.ANALISTA, "analisi"), lega.giocatori)


def esente(regole, stagione):
    """LEG299: nella prima stagione non si paga la tassa di lusso: gli stipendi di partenza non li ha decisi il club."""
    return regole.nba and stagione == 1


# ---------------------------------------------------------------- dall'Europa (LEG301)

def valore_oggi(g, stagioni):
    """Il valore di chi sta ancora in Europa: la sua scheda resta ferma all'inizio della carriera."""
    g = copy.copy(g)
    g.imposta_eta(g.eta + stagioni)
    return g.valore


def arrivano(europa, stagioni, rnd, quanti=ARRIVI):
    """Chi lascia l'Europa quest'estate, tolto dall'elenco: più facilmente i più forti di adesso, mai oltre l'età massima o
    sotto il valore minimo. stagioni: quante ne sono passate dall'inizio della carriera. Arriva con l'età e il valore di
    adesso."""
    valori = {g.id: valore_oggi(g, stagioni) for g in europa if g.eta + stagioni <= ETA_ARRIVO}
    adatti = [g for g in europa if valori.get(g.id, 0.0) >= VALORE_ARRIVO]
    pesi = [2 ** ((valori[g.id] - VALORE_ARRIVO) / SCALA_ARRIVO) for g in adatti]
    scelti = []
    while adatti and len(scelti) < quanti:
        k = rnd.choices(range(len(adatti)), weights=pesi)[0]
        pesi.pop(k)
        scelti.append(adatti.pop(k))
    for g in scelti:
        europa.remove(g)
        g.imposta_eta(g.eta + stagioni)
    return sorted(scelti, key=lambda g: (-g.valore, g.id))


def estate_europa(lega):
    """LEG301: gli arrivi dell'estate, tra gli svincolati; il caso è della carriera e della stagione, non della lega."""
    stagione = lega.contesto.stagione
    scelti = arrivano(lega.europa, stagione, random.Random(f"{lega.seme}|europa|{stagione}"))
    lega.liberi += scelti
    return scelti

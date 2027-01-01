"""Letture dell'app (SPECIFICA, sezione 6, «Comandi del motore»; fase 10, blocco 2): rosa, schede di giocatori e
tecnici, classifica, calendario, Final Eight, playoff, partite e serie, leader, premi, elenchi del draft e degli
svincolati, mercato, anteprima degli scambi, movimenti, contratti, tabellone del draft, prossima classe, lotteria,
storia, notizie e il rapporto dell'analista (LEG098); per i giovani il potenziale (LEG028) e, nel draft e nelle
carriere inventate, il giocatore vero più simile (LEG099); nel riepilogo di fine stagione chi della rosa dell'utente
sale e chi scende (DEC40).

Ogni funzione riceve la carriera (gioco.Carriera) e restituisce dati pronti per JSON. Le letture non cambiano la
carriera (DEC32): non estraggono dal caso della lega e non scrivono niente. Le stime sono quelle del club dell'utente
(LEG079, LEG082), con il suo z fisso da seme e giocatore; il futuro tra 3 stagioni (LEG096) e la richiesta degli
svincolati (LEG097) partono da queste stime, non dal valore vero.
"""
import bisect
import collections
import contextlib
import dataclasses
import functools
import math
import operator
import random
import statistics
import unicodedata
from datetime import timedelta

import albo
import all_star as asg
import calendario as cal
import bilancio as bl
import cassa as cs
import club as cb
import conoscenza as cn
import consigli as co
import contratti as ct
import contromosse as cm
import costanti as c
import draft
import espansione as es
import figli as fg
import formazione as fm
import giocatori as gm
import graduatorie as gd
import intesa as it
import inventati as inv
import maglie as mg
import mercato as mc
import nba
import partita as pt
import presidente as pd
import provini as pv
import regolamento as rg
import riunioni as ru
import rivali as rv
import salute as sl
import scambi as sc
import schemi as sk
import staff as sf
import stagione as sg
import spogliatoio as sp
import statistiche as sts
import summer as sm
import tattica as tt
import tecnici as tc
import umore as um
import weekend as wk

RIVALI = 5                    # DEC114: rivali mostrati nella pagina di un club
RIGHE = 80                    # righe al massimo negli elenchi, più il totale
LEADER = 15                   # giocatori in ogni classifica dei leader
ULTIME_GARE = 10              # classifica: bilancio delle ultime 10
COMPAGNI = 3                  # scheda: le migliori e le peggiori intese con i compagni
PARTITE_TIRO = 5              # piano: prima di tante partite il tiro da tre è quello della scorsa stagione
INFORTUNI_TENUTI = 12         # scheda: infortuni della carriera nella lega
# LEG096: futuro tra 3 stagioni
STAGIONI_FUTURO = 3
INCERTEZZA_FUTURO = 0.3       # crescita e declino ±30%, meno con il rapporto sullo sviluppo dell'osservatore
SIMILI_VICINI = 40            # LEG099: «Simile a» sceglie tra i 40 giocatori veri della posizione più vicini al livello
PREFISSO_NBA = "N-"           # DEC67: «Simile a» solo tra chi ha giocato nella NBA (id N-<ID NBA>, SPECIFICA, sezione 1)
VOCI_LEADER = {"punti": ("punti",), "rimbalzi": ("rimbalzi_offensivi", "rimbalzi_difensivi"), "assist": ("assist",),
               "recuperi": ("recuperi",), "stoppate": ("stoppate",), "valutazione": ("valutazione",)}
PERCENTUALI = sts.PERCENTUALI     # LEG185
VOCI_CLASSIFICHE = ("punti", "rimbalzi", "assist", "recuperi", "stoppate", "valutazione", "triple", *PERCENTUALI,
                    *sts.CONTEGGI)
# LEG171: statistiche avanzate. Un tiro libero vale 0,44 possessi, come nelle statistiche NBA
PESO_LIBERI = sts.PESO_LIBERI
VOCI_PER36 = ("punti", "rimbalzi", "assist")
# LEG098: rapporto dell'analista
RAPPORTO = 5                  # giocatori segnalati
RAPPORTO_QUOTA = 0.2          # dopo il 20% della regular season
RAPPORTO_MINUTI = 15.0        # minuti a partita, oltre al 60% delle gare della sua squadra (come i leader)
RAPPORTO_RUOLO = 5            # giocatori per ruolo che servono al confronto
RAPPORTO_RUMORE = 0.25        # errore della lettura (in percentile) con analisi dei dati zero
COMPETIZIONI = {"regular": sg.REGULAR, "final_eight": sg.FINAL_EIGHT, "play_in": sg.PLAY_IN, "playoff": sg.PLAYOFF}
ORDINI = ("stima", "potenziale", "eta", "pubblico", "nome", "stipendio")
# DEC124, LEG273: gli elenchi si ordinano anche per le medie di questa stagione o della scorsa; prima chi ha giocato
# abbastanza partite della sua squadra e, per il tiro da tre, ha tentato abbastanza
STATISTICHE_ELENCHI = ("punti", "rimbalzi", "assist", "recuperi", "stoppate", "3p", "valutazione")
QUOTA_ELENCHI = 0.3
TENTATI_ELENCHI = 2.0         # tiri da tre a partita
ORDINI_LEADER = ("media", "totale")   # DEC109
TIPI_MOVIMENTO = ("draft", "firma", "rinnovo", "scambio", "espansione", "taglio", "rinuncia", "giovane", "promozione", "scadenza",
                  "ritiro")
FASI_DRAFT = ("draft_iniziale", "draft")
FASI_PROVINI = ("provini", "draft", "firme_draft")   # DEC113: quando contano i rapporti dei provini
PROVINO_DIVERSO = 1.5         # LEG264: da quanti punti di stima il rapporto dice «meglio» o «meno» di quanto pensavi
FASI_INIZIALI = ("tecnico_iniziale", "staff_iniziale", "draft_iniziale")   # prima del draft iniziale: il bacino
FASI_MERCATO = ("svincolati", "completamento")
FASI_CONSIGLI = tuple(co.CANALI)     # DEC143: quando il tecnico dà consigli sul mercato
FASI_SCADENZE = ("fine_stagione", "tecnico", "rinnovi")   # quando chi è all'ultima stagione può ancora andarsene
FASI_RESOCONTO = ("fine_stagione", "tecnico", "rinnovi", "espansione", *FASI_CONSIGLI)   # DEC142
FASI_PROMESSE = ("stagione", "final_eight", "meta")   # promesse e giornalisti (LEG190, LEG191)
FASI_STAGIONE = ("prestagione", "stagione", "final_eight", "meta", "playoff")   # come gioco.FASI_STAGIONE
VOCI_CARRIERA = albo.VOCI_CARRIERA   # righe delle stagioni passate (gioco.Carriera.carriere)
NOMI_PREMI = {"mvp": "MVP", "marcatore": "Miglior marcatore", "difensore": "Difensore dell'anno",
              "matricola": "Matricola dell'anno", "sesto_uomo": "Sesto uomo", "migliorato": "Giocatore più migliorato",
              "allenatore": "Allenatore dell'anno",
              "quintetto": "Quintetto ideale", "quintetto_2": "Secondo quintetto",
              "quintetto_difensivo": "Quintetto difensivo", "mvp_final_eight": "MVP della Final Eight",
              "mvp_finali": "MVP delle finali", "all_star": "All-Star", "mvp_all_star": "MVP dell'All-Star Game",
              "mvp_giovani": "MVP della partita dei giovani", wk.TRE: "Gara del tiro da tre",
              wk.SCHIACCIATE: "Gara delle schiacciate", wk.ABILITA: "Gara di abilità",   # DEC135
              asg.MESE: "Giocatore del mese", asg.SETTIMANA: "Giocatore della settimana"}   # DEC76
PREMI_WEEKEND = ("mvp_giovani", *wk.GARE)
PREMI_LUNGHI = ("all_star", asg.SETTIMANA)   # nella storia non si mandano all'app: li dà la lettura «premi»
CHIAVE_ALL_STAR, CHIAVE_GIOVANI = "a1", "a2"   # le partite delle stelle e dei giovani, come stagione.chiave_gara
PROGRAMMA_WEEKEND = ((cal.DATA_GIOVANI, "Partita dei giovani"), (cal.DATA_GARE, "Tiro da tre, schiacciate e abilità"),
                     (cal.DATA_ALL_STAR, "All-Star Game"))
COLORI_ALL_STAR = (["#1d4ed8", "#f8fafc"], ["#b91c1c", "#f8fafc"])
TRADUZIONI = str.maketrans({"đ": "d", "ð": "d", "ł": "l", "ø": "o", "æ": "ae", "œ": "oe", "ı": "i", "þ": "th"})


# ---------------------------------------------------------------- utilità

def nome_premio(k, formato):
    """Il nome del premio k, con la coppa del formato della lega (MVP della Final Eight o della Final Four)."""
    return NOMI_PREMI[k].replace(cal.GRANDE.coppa, formato.coppa)


@functools.lru_cache(maxsize=20000)
def semplice(testo):
    """Testo per la ricerca: minuscolo, senza accenti e segni diacritici («Marčiulionis» → «marciulionis»)."""
    t = unicodedata.normalize("NFKD", (testo or "").casefold().translate(TRADUZIONI))
    return "".join(ch for ch in t if not unicodedata.combining(ch)).strip()


def tetto(lega):
    return round(lega.contesto.tetto, 2) if not math.isinf(lega.contesto.tetto) else None


def soglia(lega):
    x = ct.soglia_tassa(lega.regole.tetto, lega.contesto.tetto)
    return round(x, 2) if not math.isinf(x) else None


def statistiche(car, competizione=sg.REGULAR):
    st = car.lega.stagione
    return st.statistiche.get(competizione) if st is not None else None


def club(car, numero):
    return car.club(car.lega.per_numero[numero]) if numero is not None else None


def contratto(x):
    k = x.contratto if x is not None else None
    return {"stipendio": round(k.stipendio, 2), "anni": k.anni, "durata": k.durata} if k is not None else None


def posto_n(articolo, n):
    """«il 3°», «l'8°», «al 3°», «all'11°»: otto e undici vogliono l'apostrofo. articolo: «il» o «al»."""
    return f"{'l' if articolo == 'il' else 'all'}'{n}°" if n in (8, 11) else f"{articolo} {n}°"


def testo_contratto(k):
    """Un contratto che comincia, a parole: stagioni, stipendio e quanto cambia ogni anno (LEG236). Se parte dopo quello in
    corso, anche che cosa c'è prima (LEG302)."""
    stipendio, anni = parte_nuova(k)
    testo = f"{ct.in_stagioni(anni)} a {ct.in_crediti(stipendio)}"
    if k.variazione and anni > 1:
        testo += f", poi {abs(k.variazione):.0%} in {'più' if k.variazione > 0 else 'meno'} ogni stagione"
    testo += TESTI_ULTIMA[k.ultima]
    if n := k.in_coda:
        testo += ", dopo " + ("quella già firmata" if n == 1 else f"le {n} già firmate")
    return testo


def parte_nuova(k):
    """LEG302: (stipendio, stagioni) di quello che si è firmato: in un prolungamento non le stagioni del contratto di prima."""
    return (k.primo, k.anni - k.in_coda) if k.in_coda else (k.stipendio, k.anni)


TESTI_ULTIMA = {"": "", ct.GIOCATORE: ", l'ultima a scelta del giocatore", ct.SQUADRA: ", l'ultima a scelta del club"}   # LEG281


def numero(x, nome):
    try:
        return int(x)
    except (TypeError, ValueError):
        raise ValueError(f"{nome} non valido") from None


def numero_scritto(x, errore):
    """Un numero scritto dall'utente, anche con la virgola; «nan» e «inf», che Python accetta, non sono numeri."""
    try:
        v = float(str(x).replace(",", "."))
    except ValueError:
        v = math.nan
    if not math.isfinite(v):
        raise ValueError(errore)
    return v


def stima(car, g):
    """LEG079, LEG082: la stima del club dell'utente (valore più il suo errore), la deviazione e la conoscenza."""
    con = car.u.conoscenza
    return g.valore + con.vista(g), con.deviazione(g), con.livello(g)


def per_partita(x, voci):
    return round(sum(x[v] for v in voci) / x["partite"], 1) if x["partite"] else 0.0


def da_firmare(car, g):
    """LEG296: il numero della scelta con cui un club ha preso g, se g non ha ancora firmato; None per tutti gli altri."""
    if g.contratto is not None or g.squadra is None or car.lega.stagione is None:
        return None
    return sg.quadro_draft(car.lega).get("novelli", {}).get(g.id)


def matricole(car):
    """DEC153, LEG317: gli id di chi è al primo anno, da segnare con la R: gli scelti dell'ultimo draft annuale, gli stessi
    che concorrono a matricola dell'anno. Da quando comincia il draft nuovo sono i suoi, che giocheranno la prossima
    stagione. Nella carriera «NBA di oggi», prima della prima stagione, gli ultimi scelti nella NBA (LEG299)."""
    st = car.lega.stagione
    if st is None:
        return set(car.lega.inizio.get("matricole", ()))
    nuove = {x[3] for x in (st.draft.fatte if st.draft is not None else st.scelte) if x[3] is not None}
    return nuove or set(st.matricole)


def breve(car, g, stat=None, s=None):
    """Una riga di giocatore: stima dell'utente (con il margine), contratto, salute e statistiche della stagione."""
    valore, dev, livello = stima(car, g) if s is None else s
    u = car.u
    d = {"id": g.id, "nome": g.nome, "eta": g.eta, "pos": g.posizione, "sec": list(g.secondarie), "ruolo": g.ruolo,
         "fascia": g.fascia, "stima": round(valore), "min": round(valore - dev), "max": round(valore + dev),
         "conoscenza": round(livello), "club": g.squadra, "nome_club": car.nome(g.squadra)}
    k = g.contratto
    if k is not None and g.squadra is not None:   # chi si ritira può avere ancora un contratto: non vale più
        d.update(stipendio=round(k.stipendio, 2), anni=k.anni, esordiente=k.esordiente)
        if k.in_coda:                     # LEG302: quanto cambia quando comincia il contratto nuovo
            d["variazione"] = round(k.primo / k.fra(k.in_coda - 1) - 1, 3)
        elif k.variazione and k.anni > 1:   # LEG236: cambia ancora
            d["variazione"] = k.variazione
        if k.ultima:                      # LEG281: chi decide se si gioca l'ultima stagione
            d["ultima"] = k.ultima
        if k.giovane:                     # LEG253: occupa un posto per i giovani
            d["giovane"] = True
    elif n := da_firmare(car, g):
        d["da_firmare"] = n
    if g.padre is not None and nel_draft(car, g):   # LEG314
        d["figlio_di"] = car.lega.giocatori[g.padre].nome
    if g.cessione and g.squadra is not None:   # DEC45: le richieste di cessione si sanno
        d["cessione"] = True
    if g.squadra is not None and g.somma_dal is not None and (da := sg.somma_bloccata(car.lega, g)):
        d["somma"] = da   # LEG170: da quando negli scambi il suo stipendio si somma a quello degli altri
    if g.squadra == u.numero:
        d["umore"] = round(g.umore)
    if g.prelazione == u.numero:   # LEG202
        d["prelazione"] = True
    if g.pareggio is not None:     # LEG284: il suo club può pareggiare le offerte degli altri
        d["restricted"] = {"club": car.nome(g.pareggio[0]), "tuo": g.pareggio[0] == u.numero, "offerta": g.pareggio[1]}
    d["condizione"] = round(g.salute.condizione)
    if g.salute.fuori > 0:
        d["infortunio"] = {"descrizione": g.salute.descrizione or g.salute.tipo, "gravita": g.salute.gravita,
                           "stima": list(g.salute.stima)}
    if g.disciplina.squalifica:
        d["squalifica"] = g.disciplina.squalifica
    if g.squadra == u.numero and g.id in u.piani:
        d["piano"] = u.piani[g.id].tipo
    if g.id in u.incarichi and g.squadra != u.numero:
        d["osservato"] = True
        if g.id in u.osservazioni:   # DEC122: a che punto è il rapporto
            d["lavoro"] = round(100 * u.osservazioni[g.id]["quota"])
    if provino_fatto(car, g):
        d["provino"] = True
    x = stat.giocatori.get(g.id) if stat is not None else None
    if x and x["partite"]:
        d["partite"] = x["partite"]
        d.update({k: per_partita(x, voci) for k, voci in VOCI_LEADER.items()})
    return d


def osservazione(car, g):
    """DEC122, LEG272: a che punto è il rapporto del capo osservatore su un giocatore tra gli incarichi dell'utente:
    quanto è fatto e quanto lo sarà a fine stagione (in centesimi), la conoscenza prima, oggi e come sarà circa, la
    stima di prima, il margine di oggi e quello previsto. «quando»: in corso, «fine» (la regular season è finita e si
    completa a fine stagione), «prossima» (comincia con la prossima stagione), «draft» (prima del draft iniziale)."""
    L, u, st = car.lega, car.u, car.lega.stagione
    con = u.conoscenza
    creata = st is not None
    chiusa = creata and "incarichi_classe" in st.conteggi
    x = u.osservazioni.get(g.id) or cn.lavoro_nuovo(con, g)
    pezzo = cn.da_finire(sg.da_osservare(L, u), u.osservazioni)[0].get(g.id, 0.0)
    o = u.staff.get(sf.OSSERVATORE)
    dopo = cn.Conoscenza(livelli={g.id: con.livello(g)}, giovani=dict(con.giovani), seme=con.seme)
    if creata:   # fine stagione: l'oblio, poi le partite viste
        dopo.livelli[g.id] = cn.dopo_oblio(con.livello(g), cn.partenza(g), x)
        regular = st.statistiche.get(sg.REGULAR)
        if not chiusa and regular is not None and regular.giocatori.get(g.id, {}).get("minuti"):
            dopo.osserva(g, cn.PARTITE * cn.resa(sf.valore(u, sf.ANALISTA, "analisi")))
    cn.avanza(dopo, g, dict(x), pezzo, sf.valore(u, sf.OSSERVATORE, "attuale"),
              sf.valore(u, sf.OSSERVATORE, "sviluppo"), o.specialita if o is not None else "",
              cn.aree(L.dati.nazioni.get(g.id, ())))
    return {"quota": round(100 * x["quota"]), "quota_fine": round(100 * min(1.0, x["quota"] + pezzo)),
            "conoscenza": [x["prima"][0], round(con.livello(g)), round(dopo.livello(g))], "prima": x["prima"][1:],
            "margine": [round(con.deviazione(g), 1), round(dopo.deviazione(g), 1)],
            "quando": ("draft" if not creata else "prossima" if chiusa
                       else "fine" if st.giornata >= len(st.calendario) else "corso")}


def osservati(car):
    """DEC122: chi il capo osservatore sta seguendo per l'utente, con i progressi, e gli ultimi rapporti finiti con
    quello che si sapeva prima: prima quelli chiesti dall'utente, poi quelli dei giovani scelti da lui."""
    L, u = car.lega, car.u
    o = u.staff.get(sf.OSSERVATORE)
    return {"incarichi": cn.INCARICHI, "osservatore": o.nome if o is not None else None,
            "giocatori": [{**breve(car, g), "osservazione": osservazione(car, g)}
                          for g in (L.giocatori[i] for i in sg.da_osservare(L, u))],
            "rapporti": [{**breve(car, L.giocatori[x["id"]]), "prima": x["prima"], "tuo": x["tuo"],
                          "quota": round(100 * x["quota"])} for x in sorted(u.rapporti, key=lambda x: not x["tuo"])]}


def record_club(car):
    """DEC121: vinte e perse del club dell'utente in regular season e il posto nella classifica della lega (quello
    dell'obiettivo), per la testata; niente prima della prima partita."""
    st, k = car.lega.stagione, car.numero
    giocate = sg.giocate(car.lega, k)
    if not giocate:
        return None
    vinte = st.record[k][0]
    return {"vinte": vinte, "perse": giocate - vinte, "posto": st.provvisoria.get(k)}


def provino_fatto(car, g):
    """DEC113: se quest'estate l'utente ha visto il giovane in un provino (conta fino alla firma delle scelte)."""
    p = car.lega.stagione.provini if car.fase in FASI_PROVINI else None
    return p is not None and g.id in p.inviti.get(car.numero, ())


def andamento_rosa(car, prima):
    """DEC40: chi della rosa dell'utente sale e chi scende a fine stagione. «prima» dà per ogni giocatore il valore e
    la stima del club prima dei passi di fine stagione (id → (valore, stima)). Le due stime, prima e dopo, sono con la
    conoscenza di oggi: la variazione è la crescita o il declino della stagione (crescita, declino ed età), non
    l'errore che il club ha corretto conoscendo meglio i suoi giocatori. È tra i numeri arrotondati, come l'app li
    mostra. In ordine dalla salita più forte alla discesa più forte; chi si ritira va in fondo, con la stima di prima."""
    L = car.lega
    minutaggi = L.stagione.minutaggi
    righe = []
    for gid, (valore, stima_prima) in prima.items():
        g = L.giocatori[gid]
        if g.ritirato:
            d = {"id": g.id, "nome": g.nome, "eta": g.eta, "pos": g.posizione, "sec": list(g.secondarie),
                 "fascia": g.fascia, "ritirato": True, "prima": round(stima_prima)}
        else:
            d = breve(car, g)
            d.update(prima=round(valore + car.u.conoscenza.vista(g)), dopo=d["stima"])
            d["variazione"] = d["dopo"] - d["prima"]
        d["minutaggio"] = minutaggi.get(gid)
        righe.append(d)
    righe.sort(key=lambda d: (d.get("ritirato", False), -d.get("variazione", 0), -d.get("dopo", 0), d["nome"]))
    return righe


def tecnico_breve(t):
    if t is None:
        return None
    return {"id": t.id, "nome": t.nome, "indice": round(t.indice, 1), "fascia": t.fascia, "eta": t.eta,
            "contratto": contratto(t)}


def persona(p):
    return {"id": p.id, "nome": p.nome, "ruolo": p.ruolo, "eta": p.eta, "indice": round(p.indice, 1),
            "valori": {k: round(v) for k, v in p.valori.items()}, "specialita": p.specialita,
            "contratto": contratto(p)}


# ---------------------------------------------------------------- futuro e richiesta

def futuro(car, g, valore):
    """LEG096: tre scenari tra 3 stagioni dalla stima dell'utente, con la crescita di 2,5 a stagione fino a 29 anni e
    il declino per età: prudente (crescita −30%, declino +30%), probabile, ottimista (il contrario). Con il rapporto
    sullo sviluppo dell'osservatore la forbice si stringe (fattore giovani)."""
    k = INCERTEZZA_FUTURO * car.u.conoscenza.giovani.get(g.id, 1.0)
    scarto = g.eta - g.eta_effettiva
    esito = {}
    for nome, piu, meno in (("prudente", 1 - k, 1 + k), ("probabile", 1.0, 1.0), ("ottimista", 1 + k, 1 - k)):
        v, deficit = valore, g.deficit
        for anno in range(1, STAGIONI_FUTURO + 1):
            if deficit > 0 and g.eta + anno <= gm.ULTIMA_ETA_CRESCITA:
                passo = min(deficit, gm.CRESCITA_ANNUA * piu)
                v, deficit = v + passo, deficit - passo
            v -= g.fattore_declino * gm.declino_annuo(g.eta + anno - scarto) * meno
        esito[nome] = round(v)
    return esito


def potenziale(car, g, errore):
    """LEG028: il potenziale di un giovane come lo vede l'utente: minimo e massimo del picco con l'errore della sua
    stima, BOOM e BUST con l'errore della sua conoscenza, arrotondati a 5. None senza potenziale aperto."""
    if not g.potenziale_aperto:
        return None
    boom, bust = car.u.conoscenza.boom_bust(g)
    a = cn.ARROTONDA_BOOM
    return {"minimo": round(g.potenziale[0] + errore), "massimo": round(g.potenziale[1] + errore),
            "boom": a * round(boom / a), "bust": a * round(bust / a)}


def indice_simili(car):
    """LEG099: quello che serve a «Simile a», una volta per lettura: il catalogo vero (nelle carriere inventate quello
    tenuto in Dati.veri), per posizione i suoi giocatori che hanno giocato nella NBA (DEC67) ordinati per livello, i
    pesi delle aree divisi per la somma e i profili già calcolati."""
    dati = car.lega.dati
    veri = dati.veri if dati.veri is not None else dati
    per_posizione = {p: [] for p in c.POSIZIONI}
    for i, s in veri.giocatori.items():
        if i.startswith(PREFISSO_NBA):
            per_posizione[s["posizione"]].append((s["livello"], i))
    for elenco in per_posizione.values():
        elenco.sort()
    pesi = {p: [(a, w[p] / sum(x[p] for x in dati.pesi_aree.values())) for a, w in dati.pesi_aree.items()]
            for p in c.POSIZIONI}
    return {"catalogo": veri.giocatori, "per_posizione": per_posizione, "pesi": pesi, "profili": {}}


def profilo(aree_giocatore, pesi):
    """LEG099: lo scarto di ogni area dalla media pesata della posizione."""
    media = sum(aree_giocatore[a] * w for a, w in pesi)
    return {a: v - media for a, v in aree_giocatore.items()}


def simile(car, g, valore, indice=None):
    """LEG099: il giocatore vero più simile a quello che l'utente sa di g, tra quelli che hanno giocato nella NBA
    (DEC67). Tra i 40 della stessa posizione con il livello più vicino alla sua stima al picco (stima + crescita che
    manca + declino già avvenuto), quello con il profilo delle aree (come le vede l'utente) più simile; mai g stesso.
    {id, nome}."""
    indice = indice or indice_simili(car)
    catalogo, pesi, profili = indice["catalogo"], indice["pesi"][g.posizione], indice["profili"]
    livello = valore + g.deficit + g.declino
    elenco = indice["per_posizione"][g.posizione]
    k = bisect.bisect_left(elenco, (livello,))
    vicini = sorted((x for x in elenco[max(0, k - SIMILI_VICINI - 1):k + SIMILI_VICINI + 1] if x[1] != g.id),
                    key=lambda x: abs(x[0] - livello))[:SIMILI_VICINI]
    if not vicini:
        return None
    mio = profilo(aree(g, valore - g.valore), pesi)

    def distanza(x):
        altro = profili.get(x[1])
        if altro is None:
            altro = profili[x[1]] = profilo(catalogo[x[1]]["aree"], pesi)
        return sum((v - altro[a]) ** 2 for a, v in mio.items()), abs(x[0] - livello)
    scelto = min(vicini, key=distanza)
    return {"id": scelto[1], "nome": catalogo[scelto[1]]["nome"]}


def prospetto(car, g, s, indice):
    """LEG028, LEG099: quello che le righe del draft aggiungono: il potenziale (se aperto) e «Simile a»."""
    d = {"simile": simile(car, g, s[0], indice)}
    p = potenziale(car, g, s[0] - g.valore)
    if p is not None:
        d["potenziale"] = p
    return d


def nel_draft(car, g):
    """Un giocatore della prossima classe, o un candidato del draft in corso (o del bacino del draft iniziale)."""
    if g.squadra is not None or g.ritirato:
        return False
    L = car.lega
    if L.stagione is not None and any(x.id == g.id for x in L.stagione.classe):
        return True
    d = draft_in_corso(car)
    if d is not None:
        return any(x.id == g.id for x in d.candidati.rimasti())
    return car.fase in FASI_INIZIALI and any(x.id == g.id for x in L.inizio.get("bacino", ()))


def senza_club(car, g):
    """Perché un giocatore non ha un club: «svincolato» (il solo che si può firmare), «draft» (la prossima classe o i
    candidati del draft in corso), «riserva» (non ancora nella lega); None se è in un club o si è ritirato."""
    if g.squadra is not None or g.ritirato:
        return None
    if g in car.lega.liberi:   # prima del draft: chi non è stato scelto resta nella classe, ma ora è svincolato
        return "svincolato"
    return "draft" if nel_draft(car, g) else "riserva"


def richiesta(car, g, valore, rif=None, tetto=None):
    """LEG097: lo stipendio che lo svincolato chiede, come lo stima il club dell'utente: lo stipendio di mercato
    (LEG083) con la sua stima al posto del valore vero, mai sopra il massimo per la sua età (LEG180); rif e tetto None
    = quelli di oggi."""
    cx = car.lega.contesto
    rif = cx.riferimento if rif is None else rif
    tetto = cx.tetto if tetto is None else tetto
    return min(ct.stipendio_mercato(valore + mc.valore_atteso(g) - g.valore, rif, ct.livello(tetto)),
               ct.massimo(g.eta, tetto))


def durata_mercato(g, chiede, minimo):
    """LEG083, LEG181: le stagioni del contratto di mercato per uno stipendio «chiede»: al minimo (quello dell'anno, LEG235)
    al massimo 2."""
    return ct.durata_firmata(ct.durata(g.eta_effettiva), chiede, chiede, minimo)


def mercato_aperto(car):
    """Svincolati da firmare: d'estate nel mercato e nel completamento, in stagione finché mancano almeno 10 giornate
    (DEC54)."""
    return car.fase in FASI_MERCATO or (car.fase in FASI_STAGIONE and sg.svincolati_aperti(car.lega))


def rifiuti_stagione(car, g):
    """LEG160: le offerte dell'utente che lo svincolato ha già rifiutato in questa stagione."""
    st = car.lega.stagione
    return st.rifiuti_svincolati.get(g.id, 0) if st is not None and car.fase in FASI_STAGIONE else 0


def richiesta_offerta(car, g, valore):
    """La richiesta stimata (LEG097), in stagione con il 5% in più per ogni offerta già rifiutata (LEG160)."""
    chiede = round(richiesta(car, g, valore) * (1 + mc.RIALZO_SVINCOLATO * rifiuti_stagione(car, g)), 2)
    return min(chiede, ct.massimo(g.eta, car.lega.contesto.tetto))


def svincolato(car, g, valore):
    """Lo svincolato per l'offerta dell'utente: richiesta stimata (LEG097; in stagione con il 5% in più per ogni
    offerta già rifiutata, LEG160), durata di mercato e massima (DEC41), l'offerta fatta, i diritti Bird e cosa
    permettono (vincolo, DEC53), se l'utente è il suo club di prima e, in quel caso, se è scontento (LEG153)."""
    u = car.u
    chiede, piu_alto = richiesta_offerta(car, g, valore), ct.massimo(g.eta, car.lega.contesto.tetto)
    minimo = ct.minimo(car.lega.contesto.tetto)
    d = {"richiesta": chiede, "rifiuti": rifiuti_stagione(car, g),
         "stagione": car.fase in FASI_STAGIONE, "durata": durata_mercato(g, chiede, minimo),
         "stipendio_minimo": minimo, "variazione_massima": mc.variazione_massima(g, u),   # LEG235, LEG236
         "variazione_offerta": u.forme.get(g.id, 0.0), "media_offerta": mc.media_offerta(u, g),
         "ultima_offerta": u.ultime.get(g.id, ""),   # LEG281
         "stipendio_massimo": piu_alto if math.isfinite(piu_alto) else None,   # LEG180
         "massimo": ct.durata_massima(g.eta_effettiva), "minimo": mc.foglio_minimo(g, u), "offerta": u.offerte.get(g.id),
         "anni_offerta": u.durate.get(g.id), "bird": mc.bird(g, u), "vincolo": vincolo(car, g),
         "medio": medio(car), "pronta": chiede, "ex": g.ex_squadra == u.numero, "tagliato": cb.ha_tagliato(u, g)}   # LEG268
    if g.pareggio is not None and g.pareggio[0] == u.numero:   # LEG295
        d["qualificante"], d["sotto_qualificante"] = g.pareggio[1], mc.sotto_qualificante(u, g)
        d["pronta"] = offerta_pronta(car, g, chiede)
    if g.ex_squadra == u.numero and um.fedelta(g.umore) != 1.0:   # DEC45, LEG153
        d["scontento"] = "rifiuta" if um.rifiuta(g.umore) else "freddo"
    if car.fase == "svincolati":   # LEG207, LEG208
        m = sg.mercato(car.lega)
        d["interesse"] = m.interesse.get(g.id)
        if g.id in u.offerte:   # che cosa le impedisce di valere adesso
            d["ostacolo"] = mc.ostacolo_offerta(g, u, u.offerte[g.id], car.lega.regole.tetto, car.lega.contesto.tetto)
        r = m.risposte.get(g.id)
        if r is not None and g.id in u.offerte:   # con l'offerta e il posto di adesso
            chiede = chiede_con(car, g, r["chiede"], d["ultima_offerta"] if (d["anni_offerta"] or d["durata"]) > 1 else "")
            sotto = mc.sotto_qualificante(u, g)
            r = {**r, "ostacolo": d["ostacolo"], "basta": d["ostacolo"] is None and chiede is not None
                 and chiede <= (g.pareggio[1] if sotto else mc.media_offerta(u, g)) + 1e-9, "chiede": chiede,
                 "troppo": troppo(car, g, chiede), "sotto": sotto}
            d["risposta"] = {**r, "testo": testo_svincolato(car, "", r),
                             "vicino": car.club(car.lega.per_numero[r["vicino"]]) if r["vicino"] is not None else None}
    return d


def offerta_pronta(car, g, chiede):
    """LEG295: lo stipendio già scritto nell'offerta a un proprio restricted: quello che chiede, ma non meno dell'offerta
    qualificante, che ha già; e solo quella se di più non entra nelle regole del tetto."""
    regole, tetto, u, qualificante = car.lega.regole, car.lega.contesto.tetto, car.u, g.pareggio[1]
    piu = max(chiede, qualificante)
    entra = ct.firma_ammessa(regole.tetto, tetto, u.monte(), piu, mc.eccezione_estate(g, u, regole.tetto, piu))
    return piu if entra else qualificante


def chiede_con(car, g, neutro, ultima):
    """LEG281: quello che lo svincolato chiede per firmare, con l'opzione dell'offerta di adesso; None se vorrebbe più dello
    stipendio massimo. neutro: quello che chiede senza opzioni."""
    tetto = car.lega.contesto.tetto
    chiede = None if neutro is None else ct.chiesto(neutro, ultima, ct.minimo(tetto))
    return chiede if chiede is not None and chiede <= ct.massimo(g.eta, tetto) + 1e-9 else None


def offerta_fatta(car, g):
    """Uno svincolato a cui l'utente ha fatto un'offerta, con la sua risposta (LEG208)."""
    s, u = stima(car, g), car.u
    return {**breve(car, g, s=s), "offerta": u.offerte[g.id], "anni_offerta": u.durate.get(g.id),
            "variazione_offerta": u.forme.get(g.id, 0.0), "ultima_offerta": u.ultime.get(g.id, ""),
            "svincolato": svincolato(car, g, s[0])}


def troppo(car, g, chiede):
    """Quello che lo svincolato chiede per firmare non entra nelle regole del tetto dell'utente."""
    return chiede is not None and mc.ostacolo_offerta(g, car.u, chiede, car.lega.regole.tetto,
                                                      car.lega.contesto.tetto) in ("tetto", "conti")


def testo_svincolato(car, nome, r):
    """LEG208: la risposta di uno svincolato all'offerta dell'utente, in parole."""
    troppo = "con i conti in rosso non puoi darglieli" if car.u.mercato_fermo else "non entrano nel tetto"
    chiede = r["chiede"] is not None and ct.in_crediti(r["chiede"]) + (
        f", ma adesso {troppo}" if r.get("troppo") else "")
    if r["ostacolo"] is not None:
        frase = "non può firmare per te: " + {
            "rosa": "hai la rosa piena", "conti": "con i conti in rosso puoi offrire solo il minimo"}.get(
                r["ostacolo"], "la tua offerta non entra nel tetto")
        if r["vicino"] is not None:
            frase += f". Intanto sta per firmare con {car.nome(r['vicino'])}"
    elif r["basta"]:
        quale = "la tua offerta qualificante" if r.get("sotto") else "la tua offerta"
        frase = f"ci pensa: {quale} gli va bene, se domani non ne arriva una migliore"
    elif r["vicino"] is not None:
        frase = f"sta per firmare con {car.nome(r['vicino'])}: " + (
            "i soldi non bastano a fargli cambiare idea" if r["chiede"] is None
            else f"per convincerlo servono {chiede}")
    elif r["chiede"] is None:
        frase = "aspetta: i soldi non bastano, cerca un posto più importante o una squadra più forte"
    else:
        frase = f"aspetta: per firmare chiede {chiede}"
    return (f"{nome} {frase}" if nome else frase[0].upper() + frase[1:]) + "."


def giornate_mercato(car):
    """LEG207: a che giornata è il mercato degli svincolati e le firme più ricche dell'ultima giornata."""
    L = car.lega
    m = sg.mercato(L)
    ieri = sorted((f for f in m.firme if f[0] == m.giorno), key=lambda f: (-f[3], f[1]))
    pareggiati = {gid: chi for _, gid, chi, _, fatto in m.pareggi if fatto}   # LEG285: chi aveva fatto l'offerta
    return {"giorno": min(m.giorno + 1, mc.GIORNI_MERCATO), "giorni": mc.GIORNI_MERCATO, "firmati": len(m.firme),
            "finito": m.finito, "da_pareggiare": [foglio(car, x) for x in m.fogli],
            "ieri": len(ieri), "firme": [{"id": gid, "nome": L.giocatori[gid].nome, "pos": L.giocatori[gid].posizione,
                                          "club": car.club(L.per_numero[numero]), "stipendio": round(stipendio, 2),
                                          "anni": anni, "ultima": getattr(L.giocatori[gid].contratto, "ultima", ""),
                                          "pareggiata": car.nome(pareggiati[gid]) if gid in pareggiati else None,
                                          "variazione": getattr(L.giocatori[gid].contratto, "variazione", 0.0)}
                                         for _, gid, numero, stipendio, anni in ieri[:FIRME_MERCATO]]}


def in_sospeso(car, gid):
    """LEG285: il giocatore ha scelto un'offerta che l'utente può ancora pareggiare."""
    return car.fase == "svincolati" and any(x.id == gid for x in sg.mercato(car.lega).fogli)


def foglio(car, x):
    """LEG285: l'offerta che un restricted dell'utente ha scelto: il contratto che firma con l'utente, se la pareggia, o con
    l'altro club; e che cosa impedisce di pareggiarla."""
    L, u = car.lega, car.u
    g, k = L.giocatori[x.id], x.contratto
    s = stima(car, g)
    ostacolo = mc.ostacolo_pareggio(g, u, k, L.regole.tetto, L.contesto.tetto)
    return {**breve(car, g, s=s), "da": car.club(L.per_numero[x.offerta.numero]), "stipendio": round(k.stipendio, 2),
            "anni": k.anni, "variazione": k.variazione, "ultima": k.ultima, "media": ct.media(k.stipendio, k.anni, k.variazione),
            "richiesta": round(richiesta(car, g, s[0]), 2), "monte_dopo": round(u.monte() + k.stipendio, 2),
            "ostacolo": mc.PERCHE_NON_PAREGGIA[ostacolo] if ostacolo is not None else None}


FIRME_MERCATO = 8


@contextlib.contextmanager
def stime_da_parte(squadre):
    """DEC32: le stime che i club estraggono qui per la prima volta (errori di conoscenza e di giudizio) restano in
    uno strato a parte, buttato alla fine: la lettura non cambia la carriera."""
    salvati = []
    for s in squadre:
        for o, nome in ((s.conoscenza, "scarti"), (s.direttore, "giudizi")):
            if o is not None:
                salvati.append((o, nome, getattr(o, nome)))
                setattr(o, nome, collections.ChainMap({}, getattr(o, nome)))
    try:
        yield
    finally:
        for o, nome, v in salvati:
            setattr(o, nome, v)


def offerte_oggi(car, g):
    """LEG169 (DEC68): nel mercato d'estate, le offerte che lo svincolato ha adesso, dalla preferita (con i suoi gusti,
    LEG208), con la tua se gliene hai fatta una, e il suo posto in fila (None se i club del computer non lo guardano:
    guardano i 150 migliori per stima pubblica, chi ha un'offerta tua e gli invitati alla Summer League, LEG202). Gli
    errori di stima che un club non ha ancora vengono da un caso a parte (seme della carriera, stagione, giocatore)."""
    L, u = car.lega, car.u
    cx = L.contesto
    rnd = random.Random(f"{L.seme}|offerte|{L.stagione.numero}|{g.id}")
    with stime_da_parte(L.squadre):
        offerte = mc.offerte_di_oggi(L.squadre, g, L.regole.tetto, cx.tetto, cx.riferimento, rnd, sg.mercato(L))
    righe = [{"club": car.club(x["squadra"]), "stipendio": round(x["stipendio"], 2), "anni": x["anni"],
              "ruolo": x["ruolo"], "tua": x["squadra"].utente, "ex": x["ex"], "prelazione": x["prelazione"],
              "ultima": x["ultima"], "qualificante": x["qualificante"],
              "taglio": x["taglio"].nome if x["taglio"] is not None else None} for x in offerte]
    tua = u.offerte.get(g.id)
    posto = mc.posto_in_coda(L.liberi, g, u.offerte)
    return {"offerte": righe, "posto": posto, "considerato": posto is not None,
            "tua_non_vale": tua is not None and not any(r["tua"] for r in righe)}


# ---------------------------------------------------------------- DEC53: rinnovi più chiari

def medio(car):
    """LEG248: lo stipendio più alto che l'utente può ancora dare con l'eccezione per gli svincolati; None se non c'è."""
    L, u = car.lega, car.u
    if u.eccezione_usata or u.mercato_fermo or car.fase in FASI_STAGIONE:
        return None
    return ct.medio(L.regole.tetto, L.contesto.tetto, u.monte()) or None


def vincolo(car, g, qualificante=0.0):
    """Per rifirmare lo svincolato g (LEG085, contratti.firma_ammessa): «bird» se i diritti Bird gli fanno superare il
    tetto (NBA leggero), «restricted» se è un suo restricted e l'offerta qualificante è più dell'eccezione (LEG295), «medio»
    se il club ha ancora l'eccezione per gli svincolati (LEG248; con i tetti rigidi «medio_rigido»: LEG262), «minimo» se con
    NBA leggero lo stipendio deve entrare nel tetto o essere il minimo, «tetto» se deve entrare nel tetto (tetti rigidi),
    «nessuno» senza tetto. qualificante: quella che il club gli farà alla scadenza, se non l'ha ancora fatta."""
    modo = car.lega.regole.tetto
    if modo == ct.NESSUNO:
        return "nessuno"
    if modo == ct.NBA:
        if mc.bird(g, car.u):
            return "bird"
        offerta = mc.fino_a_qualificante(g, car.u, modo) or qualificante
        if offerta > max(medio(car) or 0.0, ct.minimo(car.lega.contesto.tetto)):
            return "restricted"
        return "medio" if medio(car) else "minimo"
    return "medio_rigido" if medio(car) else "tetto"


PERCHE_TRATTATIVA = {"rifiuta": "è troppo scontento per restare", "mercato": "vuole provare il mercato",
                     "tetto": "lo stipendio che chiede non entra nelle regole del tetto"}


# LEG298: quanto manca alla cifra che direbbe di sì
MANCA = ((1.05, "ci siete quasi"), (1.15, "è ancora poco"))
MOLTO_MENO = "è molto meno di quello che vuole"


def frasi_motivi(motivi):
    """LEG205: perché chiede di più o non resta, in parole."""
    return [mc.MOTIVI[k] for k in motivi[:2]]


def in_piu(volte):
    """Quanto chiede sopra il mercato, in percentuale."""
    return round(100 * (volte - 1))


def stipendi_ultima(base, minimo, massimo):
    """LEG281: lo stipendio medio che chiede secondo chi decide l'ultima stagione."""
    return {u: round(ct.chiesto(base, u, minimo, massimo), 2) for u in ct.ULTIME}


def risposta_rinnovo(g, si, medio, chiedeva, serve, dopo):
    """LEG298: che cosa risponde il giocatore alla cifra dell'utente. chiedeva: quello che voleva in media; serve: da dove
    diceva di sì; dopo: quello che chiede dopo un no, None se adesso vuole provare il mercato."""
    if si:
        testo = f"{g.nome} accetta" + (f": chiedeva {ct.in_crediti(chiedeva)}, gliene bastano {ct.cifra(medio)}"
                                       if round(medio, 2) < round(chiedeva, 2) else "")
    else:
        poco = next((frase for quota, frase in MANCA if serve <= medio * quota), MOLTO_MENO)
        testo = f"{g.nome} dice di no: {poco}. Ora " + (
            "vuole provare il mercato" if dopo is None else f"chiede {ct.in_crediti(dopo)} a stagione")
    return {"risposta_rinnovo": {"id": g.id, "accetta": si, "testo": testo}}


def finito(x):
    """Un limite per l'app: None se non c'è (senza tetto)."""
    return round(x, 2) if math.isfinite(x) else None


def trattativa(x, minimo, massimo):
    """LEG206: la trattativa prima del mercato, per l'app; None se ha già deciso di restare (LEG282). minimo e massimo: gli
    stipendi più basso e più alto della prossima estate."""
    if x is None:
        return None
    d = {"perche": x["perche"], "motivi": frasi_motivi(x["motivi"])}
    if "stipendio" in x:
        d.update({"stipendio": round(x["stipendio"], 2), "primo": round(x["primo"], 2), "anni": x["anni"], "minimo": x["minimo"],
                  "stipendi": stipendi_ultima(x["base"], minimo, massimo),
                  "massimo": x["massimo"], "pieno": x["pieno"], "bird": x["bird"], "in_piu": in_piu(x["volte"]),
                  "stipendio_massimo": finito(massimo)})
    return d


def scadenza(car, g, rif, tetto, accordo):
    """DEC53: chi scade o ha l'ultima stagione a scelta, secondo le stime dell'utente. Cosa costa tenerlo con un'opzione
    (LEG084, LEG282), che cosa ha deciso chi l'opzione ce l'ha lui (decide), l'offerta qualificante (LEG284), che cosa
    chiede per restare prima che il mercato apra (accordo, LEG206) e, se diventa svincolato, cosa chiederà con il
    riferimento della nuova estate (LEG097), per quante stagioni, se i diritti Bird gli fanno superare il tetto e se è
    scontento del club (LEG153)."""
    u = car.u
    tipo = car.tenibile(g)
    chiede = round(richiesta(car, g, stima(car, g)[0], rif, tetto), 2)
    eta = g.eta_effettiva
    qualificante = ct.qualificante(g.contratto, g.eta, tetto) if not g.contratto.si_decide and mc.restricted(g) else 0.0
    mercato = {"richiesta": chiede, "durata": durata_mercato(g, chiede, ct.minimo(tetto)), "massimo": ct.durata_massima(eta),
               "vincolo": vincolo(car, g, qualificante if g.id in u.qualificanti else 0.0)}
    if um.fedelta(g.umore) != 1.0:
        mercato["scontento"] = "rifiuta" if um.rifiuta(g.umore) else "freddo"
    scelta, k, minimo = u.rinnovi.get(g.id), g.contratto, ct.minimo(tetto)
    d = {"tieni": scelta is True, "tratta": None if scelta is True else scelta, "ultima_scelta": u.ultime.get(g.id, ""),
         "variazione_scelta": u.forme.get(g.id, 0.0), "variazione_massima": mc.variazione_massima(g, u),
         "cifra_scelta": u.cifre.get(g.id), "rifiuti": u.rifiuti.get(g.id, 0),   # LEG298
         "tenibile": tipo, "mercato": mercato,
         "trattativa": trattativa(accordo, minimo, ct.massimo(g.eta, tetto))}
    if tipo == "opzione":
        d["opzione"] = {"stipendio": round(k.stipendio * ct.AUMENTO_OPZIONE, 2), "anni": ct.OPZIONE}
    elif tipo == "squadra":
        d["squadra"] = {"stipendio": max(k.fra(1), minimo), "anni": 1}
    if k.si_decide and k.ultima == ct.GIOCATORE:
        d["decide"] = {"stipendio": max(k.fra(1), minimo), "resta": accordo is None}
    if qualificante:
        d["restricted_poi"] = {"offerta": qualificante, "scelto": g.id in u.qualificanti}
    return d


def rinnovi(car):
    """DEC53: la fase dei rinnovi. Chi scade (scadenza) e la prossima stagione: il tetto e il riferimento che il passo
    dei contratti sta per calcolare (LEG083, LEG235: solo letture) e gli stipendi già firmati di chi resta, come saranno
    allora (LEG236)."""
    L, u = car.lega, car.u
    rif, oggi, modo = mc.riferimento(L.squadre), L.contesto.tetto, L.regole.tetto
    tetto = sg.prossimo_tetto(L)
    accordi, scadono = sg.trattative_rinnovi(L, u), car.in_scadenza()
    aperti = {g.id for g in scadono if g.id in accordi}   # chi ha deciso di restare (LEG282) è già firmato
    firmati = sum(max(g.contratto.fra(1), ct.minimo(tetto)) for g in u.rosa
                  if g.contratto is not None and g.contratto.anni > 1 and g.id not in aperti)
    righe = [{**breve(car, g), **scadenza(car, g, rif, tetto, accordi.get(g.id))} for g in scadono]
    scelti = sum(d[d["tenibile"]]["stipendio"] if d["tieni"] else d["trattativa"].get("primo", 0.0) for d in righe
                 if d["trattativa"] is not None and (d["tieni"] and d["tenibile"] or (
                     d["tratta"] is not None and d["trattativa"]["perche"] is None)))
    return {"in_scadenza": righe,
            "prossima_stagione": {"tetto": finito(tetto), "tetto_prima": finito(oggi),
                                  "sale": round(100 * (tetto / oggi - 1), 1) if math.isfinite(tetto) else None,
                                  "votato": round(100 * L.contesto.aumento, 1),   # LEG216
                                  "tassa": finito(ct.soglia_tassa(modo, tetto)), "tassa_prima": finito(ct.soglia_tassa(modo, oggi)),
                                  "stipendio_minimo": ct.minimo(tetto), "minimo_prima": ct.minimo(oggi),
                                  "firmati": round(firmati, 2), "scelti": round(scelti, 2)}}


def firme_draft(car):
    """DEC100, LEG234: a draft finito, i giovani che l'utente ha scelto, con il contratto da esordiente che
    firmerebbero, e la rosa e il monte senza di loro."""
    L, u = car.lega, car.u
    indice, righe = indice_simili(car), []
    for giro, numero, g, k in sg.scelte_da_firmare(L):
        s = stima(car, g)
        righe.append({**breve(car, g, s=s), **prospetto(car, g, s, indice), "giro": giro, "numero": numero,
                      "contratto": {"stipendio": k.stipendio, "anni": k.anni, "opzione": ct.opzione(k).anni,
                                    "stipendio_opzione": ct.opzione(k).stipendio}})
    tetto = L.contesto.tetto
    return {"scelte": righe, "rosa": len(u.rosa) - len(righe), "massima": u.posti, "monte": round(u.monte(), 2),
            "tetto": round(tetto, 2) if math.isfinite(tetto) else None}


def invitati_summer(car):
    """DEC87: nel mercato degli svincolati, quelli che l'utente ha invitato alla Summer League (LEG202) e sono ancora
    liberi, dal migliore per stima, con la richiesta, l'offerta e com'è andata."""
    t = car.lega.stagione.summer
    righe = []
    for g in car.lega.liberi:
        if g.prelazione == car.numero and not g.ritirato:
            s = stima(car, g)
            righe.append({**riga_summer(car, t, g, s), "svincolato": svincolato(car, g, s[0])})
    return sorted(righe, key=lambda d: (-d["stima"], d["id"]))


def tuoi_scaduti(car):
    """DEC53: nel mercato degli svincolati, chi ha appena finito il contratto con l'utente, dal migliore per stima,
    con la richiesta e l'offerta (svincolato)."""
    righe = []
    for g in car.lega.liberi:
        if g.ex_squadra != car.numero or g.ritirato or in_sospeso(car, g.id):
            continue
        s = stima(car, g)
        righe.append({**breve(car, g, s=s), "svincolato": svincolato(car, g, s[0])})
    return sorted(righe, key=lambda d: (-d["stima"], d["id"]))


def nuovo_contratto(car, g, q=None):
    """Il rinnovo anticipato che si può proporre adesso, a quello che il giocatore chiede (LEG205); fuori_tetto: quella cifra
    non entra nel tetto, ma una più bassa può entrarci (LEG298). firmate: gli stipendi delle stagioni che ha già firmato, che
    non scendono (LEG302). Solleva ValueError se non si può."""
    tetto, fuori = car.lega.contesto.tetto, False
    try:
        nuovo = sg.rinnovo_anticipato(car.lega, car.u, g.id, conferma=False, q=q)
    except ValueError as e:
        if str(e) != mc.FUORI_TETTO:
            raise
        fuori = True
        nuovo = sg.rinnovo_anticipato(car.lega, car.u, g.id, conferma=False, q=q, offerto=g.contratto.stipendio)
    base, k = nuovo["base"], g.contratto
    return {"stipendio": round(base, 2), "anni": nuovo["anni"], "minimo": nuovo["minimo"],
            "stipendi": stipendi_ultima(base, ct.minimo(tetto), ct.massimo(g.eta, tetto)),
            "firmate": [round(k.fra(j), 2) for j in range(k.anni)],
            "massimo": ct.durata_firmata(nuovo["pieno"], base, base, ct.minimo(tetto)), "pieno": nuovo["pieno"],
            "variazione_massima": ct.VARIAZIONE_SUOI, "in_piu": in_piu(nuovo["volte"]),
            "motivi": frasi_motivi(nuovo["motivi"]), "fuori_tetto": fuori,
            "stipendio_massimo": finito(max(ct.massimo(g.eta, tetto), k.stipendio)), "rifiuti": car.u.rifiuti.get(g.id, 0)}


def anticipati(car):
    """DEC53: i giocatori dell'utente che ora si possono rinnovare in anticipo (LEG087, LEG205), da chi ha meno stagioni
    di contratto; per ognuno il contratto di oggi, quello nuovo e quanto chiede sopra il mercato, con il perché."""
    righe = []
    q = sg.clima_rinnovi(car.lega, {car.numero})
    for g in car.u.rosa:
        try:
            nuovo = nuovo_contratto(car, g, q)
        except ValueError:
            continue
        k = g.contratto
        righe.append({"id": g.id, "nome": g.nome, "pos": g.posizione, "stipendio": round(k.stipendio, 2),
                      "anni": k.anni, "perde": k.esordiente and k.opzione, "nuovo": nuovo})
    return sorted(righe, key=lambda d: (d["anni"], -d["stipendio"], d["id"]))


# ---------------------------------------------------------------- Summer League (DEC86, DEC87)

CHIAVE_SUMMER = "s"            # s<numero della partita>, come le chiavi di stagione.chiave_gara
MIGLIORI_SUMMER = 5


def nome_turno_summer(turno, giornata):
    return f"giornata {giornata}" if turno == sm.GIRONE else turno


def partita_summer(car, chiave):
    """La partita della Summer League con questa chiave, se c'è il dettaglio; altrimenti None."""
    st = car.lega.stagione
    k = chiave[len(CHIAVE_SUMMER):]
    if st is None or st.summer is None or not chiave.startswith(CHIAVE_SUMMER) or not k.isdigit():
        return None
    p = st.summer.partite[int(k)] if int(k) < len(st.summer.partite) else None
    return p if p is not None and "dettaglio" in p else None


def summer_breve(car):
    """DEC87, per la testata: a che punto è il torneo."""
    t = car.lega.stagione.summer
    return {"confermata": t.confermata, "finita": t.finita, "giocate": max((p["giornata"] for p in t.partite), default=0),
            "totale": len(t.turni) + len(sm.ULTIMI_TURNI)}


def giudizio_summer(z):
    """LEG200: come ha giocato rispetto al suo livello, a parole; None con meno di 3 partite."""
    if z is None:
        return None
    if z >= sm.SOGLIE[sm.VALORE][sm.RARO][0]:
        return "benissimo"
    return "bene" if z >= sm.SOGLIE[sm.VALORE][sm.MEDIO][0] else "normale" if z > -sm.SOGLIE[sm.VALORE][sm.MEDIO][0] else "male"


def riga_summer(car, t, g, s=None):
    """Un giocatore del torneo: la riga breve, le cifre a partita e, alla fine, com'è andato e il premio."""
    d = breve(car, g, t.stat, s)
    d["invitato"] = g.id in t.invitati
    x = t.stat.giocatori.get(g.id)
    if x and x["partite"]:
        d["minuti"] = round(x["minuti"] / x["partite"], 1)
    if t.finita:
        d["giudizio"] = giudizio_summer(t.rendimenti.get(g.id))
        d["premio"] = next(({"tipo": p["tipo"], "punti": p["punti"]} for p in t.premi if p["id"] == g.id), None)
    return d


def summer(car):
    """DEC87: la Summer League per l'app. Prima della conferma: chi puoi mandare tra i tuoi (con quelli proposti) e
    quando tocca a te negli inviti; dopo: i tuoi convocati con le cifre, i risultati, il prossimo turno e la classifica;
    alla fine campione, MVP e premi (tutti i tuoi, degli altri quelli grandi)."""
    L, u = car.lega, car.u
    st = L.stagione
    t = st.summer if st is not None else None
    if t is None:
        return {"aperta": False}
    esito = {"aperta": True, **summer_breve(car), "convocati": sm.CONVOCATI, "si_gioca": car.fase == "summer"}
    if not t.confermata:
        scelti = {x[3] for x in st.scelte}
        righe = []
        for g in u.rosa:
            if sm.idoneo(g, scelti):
                righe.append({**breve(car, g), "scelto": g.id in scelti, "partecipazioni": g.summer,
                              "proposto": g.id in t.convocati[u.numero]})
        righe.sort(key=lambda d: (not d["proposto"], -d["stima"], d["id"]))
        return {**esito, "idonei": righe, "turno_inviti": st.ordine_draft.index(u.numero) + 1,
                "club": len(L.squadre), "richiesti_massimi": sm.RICHIESTI}

    def gara(casa, ospite, k=None):
        d = {"casa": club(car, casa), "ospite": club(car, ospite)}
        if k is not None:
            p = t.partite[k]
            d.update(chiave=f"{CHIAVE_SUMMER}{k}", punti=list(p["punti"]), supplementari=p["supplementari"],
                     dettaglio="dettaglio" in p)
        return d
    turni = {}
    for k, p in enumerate(t.partite):
        turni.setdefault(p["giornata"], {"nome": nome_turno_summer(p["turno"], p["giornata"]), "gare": []})[
            "gare"].append(gara(p["casa"], p["ospite"], k))
    prossimo = sm.prossimo_turno(t)
    if prossimo is not None:
        turno, coppie = prossimo
        mia = next((x for x in coppie if u.numero in x), None)
        prossimo = {"nome": nome_turno_summer(turno, esito["giocate"] + 1), "gare": [gara(*x) for x in coppie],
                    "avversario": club(car, next(n for n in mia if n != u.numero)) if mia else None}
    bilanci = {n: [0, 0, 0] for n in t.convocati}
    for p in t.partite:
        if p["turno"] == sm.GIRONE:
            for n, fatti, subiti in ((p["casa"], *p["punti"]), (p["ospite"], *reversed(p["punti"]))):
                bilanci[n][0 if fatti > subiti else 1] += 1
                bilanci[n][2] += fatti - subiti
    cifre = sorted((i for i, x in t.stat.giocatori.items() if x["partite"] >= min(sm.GARE_MINIME, esito["giocate"])),
                   key=lambda i: (-sts.per_partita(t.stat.giocatori[i], "valutazione"), i))
    club_di = {i: n for n, ids in t.convocati.items() for i in ids}

    def con_club(i):
        return {**riga_summer(car, t, L.giocatori[i]), "squadra": club(car, club_di[i])}
    return {**esito,
            "squadra": sorted((riga_summer(car, t, L.giocatori[i]) for i in t.convocati[u.numero]),
                              key=lambda d: (-d.get("valutazione", -99), -d["stima"], d["id"])),
            "persi": [{"nome": L.giocatori[i].nome, "club": car.nome(t.invitati[i])} for i in t.richiesti
                      if t.invitati.get(i) not in (None, u.numero)],
            "turni": [turni[k] for k in sorted(turni)], "prossimo": prossimo,
            "classifica": [{"club": club(car, n), "vinte": bilanci[n][0], "perse": bilanci[n][1],
                            "differenza": bilanci[n][2]} for n in sm.ordina(t)] if t.partite else [],
            "migliori": [con_club(i) for i in cifre[:MIGLIORI_SUMMER]],
            "campione": club(car, t.campione), "mvp": con_club(t.mvp) if t.mvp else None,
            "premi": [con_club(p["id"]) for p in t.premi if p["club"] == u.numero or p["livello"] != sm.NORMALE],
            "infortuni": [{"id": i, "nome": L.giocatori[i].nome, "descrizione": descrizione,
                           "stima": list(L.giocatori[i].salute.stima), "fuori": L.giocatori[i].salute.fuori > 0}
                          for n, i, _, _, descrizione, _ in t.infortuni if n == u.numero]}


def summer_liberi(car, pos=None, testo=None, ordine="stima", stagione=None):
    """LEG198, LEG203: gli svincolati che accettano un invito, con i filtri degli elenchi; non chi l'utente ha tagliato
    (LEG268)."""
    adatti = [g for g in car.lega.liberi if sm.invitabile(g) and not cb.ha_tagliato(car.u, g)]
    scelti = filtra(car, adatti, pos, None, testo)
    aggiunte, testa = in_ordine(car, scelti, ordine, stagione)
    return {"giocatori": [{**breve(car, g, s=s), **aggiunte(g, s), "partecipazioni": g.summer} for g, s in scelti[:RIGHE]],
            "totale": len(scelti), **testa}


# ---------------------------------------------------------------- formazione e intesa

def in_campo(lega, s):
    """Il tecnico in panchina com'è dopo il mandato e con gli schemi in uso, senza scriverlo nella stagione."""
    base = sg.tecnico_in_panchina(lega, s)
    st = lega.stagione
    x = st.in_campo.get(s.numero) if st is not None else None
    if x is not None and x.tecnico.id == base.id:
        return x
    return sg.con_schemi(tt.applica_mandato(base, s.mandato, sg.ascolto(lega, s)), sg.schemi_club(lega, s, scrivi=False))


def prevista(lega, s, importanza=tt.NORMALE, indicazioni=None):
    """La formazione che il tecnico schiererebbe oggi con i disponibili in una partita di questa importanza (LEG061,
    LEG101, LEG173), con l'adesione di ognuno (LEG067): (formazione del motore, tecnico in campo, {id: adesione}).
    Segue la rotazione dell'utente (LEG175): quella salvata, o le indicazioni da provare. None con meno di 5
    giocatori."""
    pronti = sg.disponibili(s, True)
    if len(pronti) < c.IN_CAMPO:
        return None
    campo = in_campo(lega, s)
    if indicazioni is None:
        indicazioni = sg.rotazione_utente(s, importanza)
    f = fm.prepara(s.nome, pronti, campo.tecnico, lega.dati, importanza, campo.giovani, indicazioni)
    richieste = sg.richieste_formazione(lega, f, campo.tecnico)
    adesioni = {}
    for x in f.giocatori:
        g = lega.giocatori[x.id]
        riduzione = it.riduzione_stile(it.familiarita_con(lega.intesa, x.id, campo.tecnico.id))
        adesioni[x.id] = tt.adesione(g.tendenze_attuali(), richieste[x.id], campo.tecnico.competenze, riduzione,
                                     campo.dissonanza)
    return f, campo, adesioni


def importanza_prossima(car):
    """DEC74, LEG172: quanto conta per il tecnico la prossima gara dell'utente: il giudizio con il suo motivo e il
    livello che vale in campo con la priorità scelta (LEG074). None se non c'è una gara da giocare o non si conosce
    ancora l'avversario."""
    L, u = car.lega, car.u
    gara = prossima_gara(car)
    if gara is None:
        return None
    competizione, altro, diff, turno = gara
    giudizio, motivo = sg.importanza_gara(L, u, L.per_numero.get(altro), competizione, diff, turno)
    livello = tt.con_priorita(giudizio, u.priorita, True) if competizione == sg.REGULAR else giudizio
    return {"giudizio": giudizio, "motivo": motivo, "livello": livello}


def rivale(car, k, altro):
    """DEC114: la rivalità del club k con un altro e gli scontri diretti, visti da k."""
    m = car.lega.rivali
    v, p, sv, sp_ = rv.scontri(m, k, altro)
    x = rv.livello(m, k, altro)
    return {"club": club(car, altro), "punti": round(rv.punti(m, k, altro)), "livello": x, "nome": rv.NOMI[x],
            "sempre": rv.storica(m, k, altro) > 0, "gare": [v, p], "serie": [sv, sp_]}


def ex_giocatore(car, g):
    """LEG267: i club che il giocatore ha lasciato e contro cui oggi conta ancora: come, e fino a che stagione."""
    L = car.lega
    ora = L.stagione.numero + bool(L.stagione.classifica) if L.stagione is not None else 1
    return [{"club": club(car, k), "come": come, "fino": dal + rv.DURATA_EX - 1}
            for k, (dal, come) in L.rivali.addii.get(g.id, {}).items()
            if ora < dal + rv.DURATA_EX and k in L.per_numero and g.squadra not in (None, k)]


def sfida(car):
    """DEC114: la prossima gara dell'utente vista dalla memoria dei club: rivalità, scontri diretti ed ex in campo. None se
    non c'è niente da raccontare."""
    gara = prossima_gara(car)
    if gara is None or gara[1] is None:
        return None
    L, n, altro = car.lega, car.numero, gara[1]
    r = rivale(car, n, altro)
    ex = [{"id": g.id, "nome": g.nome, "tuo": s.numero == n, "come": come}
          for s, contro in ((L.per_numero[altro], n), (car.u, altro)) for g in s.rosa
          if (come := rv.ex(L.rivali, g.id, contro, L.stagione.numero)) is not None]
    return {**r, "ex": ex} if r["livello"] or ex or sum(r["gare"]) else None


def prossima_gara(car):
    """La prossima gara dell'utente: (competizione, numero dell'avversario o None se non si conosce ancora, differenza
    di forza prevista, turno); None se non c'è."""
    L, u, n = car.lega, car.u, car.numero
    st = L.stagione
    if st is None or not L.regole.motore:
        return None

    def esito(competizione, altro=None, diff=0.0, turno=None):
        return competizione, altro, diff, turno
    if car.fase in ("prestagione", "stagione", "meta"):
        for k in range(st.giornata, len(st.calendario)):
            coppia = next((x for x in st.calendario[k] if n in x), None)
            if coppia is None:
                continue
            in_casa = coppia[0] == n
            altro = coppia[1] if in_casa else coppia[0]
            campo = 0.0 if k in getattr(st, "neutre", ()) else cal.FATTORE_CAMPO / cal.PUNTI_PER_FORZA
            diff = sg.forza_gara(L, u) - sg.forza_gara(L, L.per_numero[altro]) + (campo if in_casa else -campo)
            return esito(sg.REGULAR, altro, diff)
    elif car.fase == "final_eight":
        t = st.tabellone_final_eight or cal.apri_final_eight(sg.ordine_coppa(L))   # lettura: non lo salva
        s = next((x for x in t.turno if x.vincente is None and n in (x.alta, x.bassa)), None)
        if s is not None:
            return esito(sg.FINAL_EIGHT, s.bassa if s.alta == n else s.alta, turno=s.turno)
    elif car.fase == "playoff":
        s = car.serie_utente()
        if s == "play_in":
            return esito(sg.PLAY_IN)
        if s == "torneo":
            turno, casa, ospite = car.gara_torneo()
            return None if casa is None else esito(sg.TORNEO, ospite if casa == n else casa, turno=turno)
        if s is not None:
            return esito(sg.PLAYOFF, s.bassa if s.alta == n else s.alta, turno=s.turno)
    return None


def vede_intesa(car, g):
    return g.squadra == car.numero or cn.vede_tendenze(car.u.conoscenza, g)


def formazione(car, s, importanza=tt.NORMALE):
    """Quintetto e rotazione su mezzo campo in una partita di questa importanza (LEG173): posto, minuti previsti,
    compito e pallino d'intesa con il tecnico (per i giocatori dell'utente e per chi ha le tendenze visibili)."""
    L = car.lega
    f = prevista(L, s, importanza)
    if f is None:
        return None
    f, campo, adesioni = f
    compiti = L.dati.compiti
    ind = sg.rotazione_utente(s, importanza)
    interi = tondi([x.minuti for x in f.giocatori])
    righe = []
    for i, x in enumerate(f.giocatori):
        if x.minuti <= 0:
            continue
        g = L.giocatori[x.id]
        d = {"id": x.id, "nome": x.nome, "cognome": asg.cognome(x.nome), "pos": x.posizione, "posto": x.posto,
             "titolare": i < c.IN_CAMPO, "minuti": interi[i], "compito": compiti.get(x.compito, {}).get("nome")}
        if ind is not None and x.id in ind.minuti:
            d["fissati"] = True   # DEC75: i minuti li ha decisi l'utente
        if vede_intesa(car, g):
            d["intesa"] = round(adesioni[x.id], 1)
        righe.append(d)
    t = campo.tecnico
    return {"quintetto_tipo": t.quintetto, "quintetto": quintetto_schierato(f, t.quintetto), "sistema": t.sistema,
            "difesa": t.difesa, "rotazione": righe, "tua": ind is not None}


def quintetto_schierato(f, tipo):
    """Il quintetto tipo dei cinque titolari: il tecnico può passare dal suo al classico o al piccolo (LEG101)."""
    if f.senza_ruoli:
        return tipo
    piccolo = sorted(x.posto for x in f.giocatori[:c.IN_CAMPO]) == sorted(c.QUINTETTI_TIPO["Piccolo"])
    return "Piccolo" if piccolo else "Classico" if tipo == "Piccolo" else tipo


def tondi(minuti):
    """I minuti previsti interi, con lo stesso totale: chi ha il resto più alto prende il minuto in più."""
    interi = [math.floor(m + 1e-6) for m in minuti]
    ordine = sorted(range(len(minuti)), key=lambda k: (interi[k] - minuti[k], k))
    for k in ordine[:max(0, round(sum(minuti)) - sum(interi))]:
        interi[k] += 1
    return interi


def leggi_indicazioni(uomini=None, ruoli=None, minuti=None):
    """LEG174: le indicazioni dell'utente dai dati della pagina, con i tipi controllati."""
    ruoli, minuti = {} if ruoli is None else ruoli, {} if minuti is None else minuti
    if not isinstance(ruoli, dict) or not isinstance(minuti, dict):
        raise ValueError("Rotazione non valida")
    if any(isinstance(m, bool) or not isinstance(m, (int, float)) or m != int(m)
           for m in [*minuti.values(), *([] if uomini is None else [uomini])]):
        raise ValueError("Uomini e minuti sono numeri interi")
    return tt.Indicazioni(None if uomini is None else int(uomini), dict(ruoli), {k: int(m) for k, m in minuti.items()})


def assenti_rotazione(car, ind, rosa=None, pronti=None):
    """LEG175: chi l'utente vuole in campo e oggi non c'è: {"partiti": non più in rosa, "fermi": non disponibili}. rosa e
    pronti: quelli del club, o i convocati della Summer League."""
    L, u = car.lega, car.u
    decisi, rosa_ids = ind.decisi(), {g.id for g in (u.rosa if rosa is None else rosa)}
    pronti = {g.id for g in (sg.disponibili(u, True) if pronti is None else pronti)}

    def nomi(ids):
        return [{"id": i, "nome": L.giocatori[i].nome} for i in sorted(ids, key=lambda i: (L.giocatori[i].nome, i))]
    return {"partiti": nomi(decisi - rosa_ids), "fermi": nomi((decisi & rosa_ids) - pronti)}


def rotazione(car, quale=tt.TUTTE, prova=False, uomini=None, ruoli=None, minuti=None):
    """DEC75: la pagina «Rotazione» del club dell'utente. quale: la rotazione di sempre o quella delle partite
    importanti; con prova vale quello che la pagina manda (uomini, ruoli, minuti), altrimenti quello che è salvato. Per
    ogni giocatore della rosa il ruolo e i minuti decisi dall'utente e quelli previsti oggi, con il posto; i previsti
    mancano se le indicazioni non stanno in piedi (problema). Se la seconda rotazione non c'è ancora, dà la prima. Con
    «summer» (LEG203) quella della Summer League, con i convocati al posto della rosa."""
    L, u = car.lega, car.u
    torneo = L.stagione.summer if quale == sm.SUMMER and L.stagione is not None else None
    if quale not in tt.ROTAZIONI and (torneo is None or not torneo.confermata):
        raise ValueError(f"Rotazione sconosciuta: {quale}")
    rosa = u.rosa if torneo is None else [L.giocatori[i] for i in torneo.convocati[u.numero]]
    pronti = None if torneo is None else sm.sani(torneo, u.numero, L.giocatori)
    if prova:
        ind = leggi_indicazioni(uomini, ruoli, minuti)
    elif torneo is not None:
        ind = torneo.indicazioni.get(u.numero) or tt.Indicazioni()
    else:
        ind = u.rotazioni.get(quale, u.rotazioni.get(tt.TUTTE)) or tt.Indicazioni()   # la seconda parte dalla prima
    assenti = assenti_rotazione(car, ind, rosa, pronti) if not prova else None
    rosa_ids = {g.id for g in rosa}
    if not prova:   # chi non è più in rosa esce dalla pagina: i suoi minuti tornano da dare
        ind = tt.Indicazioni(ind.uomini, {i: r for i, r in ind.ruoli.items() if i in rosa_ids},
                             {i: m for i, m in ind.minuti.items() if i in rosa_ids})
    problema = tt.problema_indicazioni(ind, rosa_ids) if not ind.vuote() else None
    f = None
    if problema is None and torneo is not None:
        f = (sm.schiera(u.nome, pronti, sg.tecnico_in_panchina(L, u), L.dati, 1.0, ind),)
    elif problema is None:
        f = prevista(L, u, tt.IMPORTANTE if quale == tt.IMPORTANTI else tt.NORMALE, ind)
    previsti = {}
    if f is not None:
        for k, (x, m) in enumerate(zip(f[0].giocatori, tondi([x.minuti for x in f[0].giocatori]))):
            if x.minuti > 0:
                previsti[x.id] = {"previsti": m, "titolare": k < c.IN_CAMPO, "posto": x.posto}
                if x.posto and c.scarto_posizione(x.posizione, x.secondarie, x.posto) < c.SCARTO_SECONDARIA:
                    previsti[x.id]["fuori_ruolo"] = True
    stat = statistiche(car) if torneo is None else torneo.stat
    giocatori = [{**breve(car, g, stat), "cognome": asg.cognome(g.nome), "scelta": ind.ruoli.get(g.id),
                  "fissati": ind.minuti.get(g.id), **previsti.get(g.id, {})} for g in rosa]
    giocatori.sort(key=lambda d: (not d.get("titolare"), -(d.get("previsti") or 0), -(d["fissati"] or 0),
                                  d["scelta"] == tt.FUORI, -d["stima"], d["id"]))
    salvate = [k for k in tt.ROTAZIONI if k in u.rotazioni]
    if torneo is not None:
        salvate = [quale] if u.numero in torneo.indicazioni else []
    esito = {"quale": quale, "salvate": salvate, "uomini": ind.uomini,
             "ruoli": ind.ruoli, "minuti": ind.minuti, "fissati": sum(ind.minuti.values()), "problema": problema,
             "previsti": len(previsti) if f is not None else None, "giocatori": giocatori,
             "tecnico": tecnico_breve(u.tecnico), "si_puo": car.puo_ruotare() if torneo is None else sm.prossimo_turno(torneo) is not None,
             "limiti": {"uomini": list(tt.UOMINI_UTENTE), "minuti": list(tt.MINUTI_UTENTE), "totale": c.MINUTI_SQUADRA,
                        "titolari": c.IN_CAMPO, "rischio": sl.RISCHIO_MINUTI[0]}}
    if assenti is not None:
        esito.update(assenti)
    return esito


def rotazione_breve(car):
    """DEC75, per l'Ufficio: le rotazioni decise dall'utente, in breve, con chi oggi manca; {} se decide il tecnico."""
    return {k: {"uomini": ind.uomini, "scelti": len(ind.decisi()), "fissati": len(ind.minuti),
                "fuori": sum(r == tt.FUORI for r in ind.ruoli.values()), **assenti_rotazione(car, ind)}
            for k, ind in car.u.rotazioni.items()}


def riga_schema(nome, padronanza, z):
    """LEG209, LEG211: uno schema per la pagina: che cos'è, che cosa chiede e quanto la rosa dell'utente è adatta."""
    _, testo, serve = (sk.ATTACCHI if sk.e_attacco(nome) else sk.DIFESE)[nome]
    d = {"nome": nome, "attacco": sk.e_attacco(nome), "testo": testo, "serve": serve,
         "padronanza": round(padronanza) if padronanza is not None else None}
    if z is not None:
        d["adatto"] = sk.testo_adatto(z)
        d["grado"] = sk.grado_adatto(z)
    return d


def adatti_utente(car):
    """LEG211: quanto la rosa di oggi dell'utente è adatta a ogni schema; {} con meno di 5 giocatori."""
    L, u = car.lega, car.u
    if len(u.rosa) < c.IN_CAMPO:
        return {}
    return sk.adattamento(sg.grezzi_club(L, u), sg.profilo_schemi(L))


def schemi(car):
    """DEC91, DEC92: la pagina «Schemi e gerarchie» del club dell'utente. Per attacco e difesa: quello in uso, quello
    chiesto dall'utente e quello che sceglierebbe il tecnico; gli schemi, prima quelli che il tecnico conosce, con la
    sua padronanza, quanto la squadra li ha assimilati e quanto la rosa è adatta; quello in studio; le gerarchie e la
    rosa tra cui scegliere."""
    L, u = car.lega, car.u
    tecnico, x = sg.tecnico_in_panchina(L, u), sg.schemi_club(L, u, scrivi=False)
    noti, adatti = sk.conosce(tecnico), adatti_utente(car)
    parti = {}
    for voce, attacco, tutti in (("attacco", True, sk.ATTACCHI), ("difesa", False, sk.DIFESE)):
        righe = []
        conosciuti = sk.noti(tecnico, attacco)
        for nome in conosciuti + sorted((n for n in tutti if n not in noti), key=lambda n: (-adatti.get(n, 0.0), n)):
            d = riga_schema(nome, noti.get(nome), adatti.get(nome))
            d["casa"] = sk.casa(tecnico, nome)
            if nome in noti:
                d["assimilato"] = round(sk.assimilazione(x, tecnico, nome))
            elif u.tecnico is not None:
                d["giornate"] = sk.giornate_studio(x, tecnico, nome)
            righe.append(d)
        parti[voce] = {"in_uso": x.in_uso(attacco), "voluto": x.voluti.get(voce),
                       "del_tecnico": x.attacco if attacco else x.difesa, "schemi": righe}
    studio = {"nome": x.studio, "giornate": sk.giornate_studio(x, tecnico, x.studio)} if x.studio else None
    stat = statistiche(car)
    giocatori = [{**breve(car, g, stat), "cognome": asg.cognome(g.nome)} for g in u.rosa]
    giocatori.sort(key=lambda d: (-d["stima"], d["id"]))
    return {**parti, "studio": studio, "tecnico": tecnico_breve(u.tecnico), "nome_tecnico": tecnico.nome,
            "gerarchie": gerarchie_breve(car), "situazioni": situazioni(car), "giocatori": giocatori,
            "si_puo": car.puo_ruotare()}


def tiro_da_fuori(car, g, stat):
    """Il tiro da tre di un giocatore: tentati a partita e percentuale di questa stagione, o della scorsa finché ha
    giocato poco; None se non si sa."""
    x, scorsa = stat.giocatori.get(g.id) if stat is not None else None, False
    if x is None or x["partite"] < PARTITE_TIRO:
        righe = car.carriere.get(g.id)
        prima = dict(zip(VOCI_CARRIERA, righe[-1][2])) if righe and righe[-1][2] else None
        if prima and prima["partite"]:
            x, scorsa = prima, True
    if x is None or not x["partite"]:
        return None
    return {"tentati": round(x["t3t"] / x["partite"], 1), "scorsa": scorsa,
            "percentuale": round(100.0 * x["t3f"] / x["t3t"], 1) if x["t3t"] else None}


def nome_breve(car, gid):
    g = car.lega.giocatori[gid]
    return {"id": gid, "nome": g.nome, "cognome": asg.cognome(g.nome)}


def descrivi_piano(car, piano):
    """LEG226: un piano per l'app, con i nomi."""
    return {"marcatore": nome_breve(car, piano.marcatore) if piano.marcatore else None, "raddoppio": piano.raddoppio,
            "lasciato": piano.lasciato if piano.lasciato in (None, cm.NESSUNO) else nome_breve(car, piano.lasciato)}


def piano(car, club_avversario=None):
    """DEC96, LEG223-LEG226: il piano contro un club (il prossimo avversario se manca): la sua stella, chi dei tuoi può
    marcarla, che cosa si sa dei compagni (tiro da tre, minuti), quello che hai deciso, quello che farebbe il tecnico e
    com'è andata nelle gare già giocate contro di loro. Le percentuali sono quelle pubbliche: il tecnico consiglia, ma
    può sbagliare."""
    L, u = car.lega, car.u
    gara = prossima_gara(car)
    n = numero(club_avversario, "Club") if club_avversario is not None else gara[1] if gara is not None else None
    if n is None or n not in L.per_numero or n == u.numero or L.stagione is None or not L.regole.motore:
        return {"club": None, "si_puo": False}
    altro = L.per_numero[n]
    loro, noi = prevista(L, altro), prevista(L, u)
    if loro is None or noi is None:
        return {"club": club(car, n), "si_puo": False, "problema": "Una delle due squadre non ha cinque giocatori disponibili"}
    f, stat = loro[0], statistiche(car)
    s = cm.stella(f)
    dal_tecnico = sg.piano_tecnico(L, u, altro, f)
    tuo = sg.piano_utente(u, altro) or cm.Piano()
    possibili = cm.marcatori(noi[0], s)
    migliore = possibili[0][1]

    def riga(x):
        return {**breve(car, L.giocatori[x.id], stat), "cognome": asg.cognome(x.nome), "previsti": round(x.minuti),
                "tre": tiro_da_fuori(car, L.giocatori[x.id], stat)}
    marcatori = []
    for x, v in possibili:
        grado = sum(v - migliore >= soglia for soglia, _ in cm.TESTI_MARCA)
        marcatori.append({**riga(x), "grado": grado,
                          "adatto": cm.TESTI_MARCA[-grado][1] if grado else cm.INADATTO})
    compagni = sorted((x for x in cm.rotazione(f) if x is not s), key=lambda x: (-x.minuti, x.id))
    lasciabili = {x.id for x in cm.candidati_lasciati(f)}
    tre = [sum(x[k] for x in stat.giocatori.values()) for k in ("t3f", "t3t")] if stat is not None else (0, 0)
    return {"club": club(car, n), "prossimo": gara is not None and gara[1] == n, "stella": riga(s),
            "marcatori": marcatori,
            "compagni": [{**riga(x), "lasciabile": x.id in lasciabili} for x in compagni],
            "tre_lega": round(100.0 * tre[0] / tre[1], 1) if tre[1] else None,
            "tuo": descrivi_piano(car, tuo), "tecnico": descrivi_piano(car, dal_tecnico),
            "nome_tecnico": sg.tecnico_in_panchina(L, u).nome, "precedenti": precedenti(car, n, s.id),
            "si_puo": car.puo_ruotare()}


def precedenti(car, n, stella):
    """Le gare di questa stagione già giocate dall'utente contro un club, con i punti della sua stella."""
    righe = []
    for chiave, d in car.lega.stagione.dettagli.items():
        if d["utente"] and n in (d["casa"], d["ospite"]):
            lato = 0 if d["casa"] == n else 1
            punti = next((dict(zip(sg.VOCI_TABELLINO, voci))["punti"]
                          for gid, _, *voci, _, _ in sg.tabellini(d)[0][lato] if gid == stella), None)
            righe.append({"chiave": chiave, "punti": [d["punti"][1 - lato], d["punti"][lato]], "stella": punti})
    return righe


def situazioni(car):
    """DEC97, LEG227-LEG229, per la pagina «Schemi e gerarchie»: che cosa hai deciso e che cosa sa fare il tecnico."""
    u = car.u
    x = sg.situazioni_club(u) or cm.Situazioni()
    noti = sk.conosce(sg.tecnico_in_panchina(car.lega, u))
    return {"finale": [nome_breve(car, i) for i in x.finale], "pressing": x.pressing, "zona": x.zona,
            "conosce": {"pressing": pt.PRESSING in noti, "zona": pt.ZONA in noti}}


def contromosse_breve(car):
    """DEC96, DEC97, per l'Ufficio: quello che l'utente ha deciso per il prossimo avversario e per le situazioni; None
    dove decide tutto il tecnico."""
    gara = prossima_gara(car)
    altro = car.lega.per_numero.get(gara[1]) if gara is not None else None
    deciso = sg.piano_utente(car.u, altro) if altro is not None else None
    x = sg.situazioni_club(car.u)
    return {"avversario": altro.numero if altro is not None else None,
            "piano": descrivi_piano(car, deciso) if deciso is not None else None,
            "situazioni": {"finale": len(x.finale), "pressing": x.pressing, "zona": x.zona} if x is not None else None}


def gerarchie_breve(car):
    """LEG212: le gerarchie decise dall'utente: compito → (id, nome); {} se decide il gioco."""
    x = sg.gerarchie_club(car.u)
    if x is None:
        return {}
    return {voce: {"id": i, "nome": car.lega.giocatori[i].nome, "cognome": asg.cognome(car.lega.giocatori[i].nome)}
            for voce in sk.VOCI_GERARCHIE if (i := getattr(x, voce)) is not None}


def schemi_breve(car):
    """DEC91, DEC92, per l'Ufficio: attacco e difesa in uso, se li ha chiesti l'utente, quanto sono assimilati, che
    cosa studia il tecnico e le gerarchie."""
    L, u = car.lega, car.u
    tecnico, x = sg.tecnico_in_panchina(L, u), sg.schemi_club(L, u, scrivi=False)
    d = {voce: {"nome": x.in_uso(attacco), "tuo": voce in x.voluti,
                "assimilato": round(sk.assimilazione(x, tecnico, x.in_uso(attacco)))}
         for voce, attacco in (("attacco", True), ("difesa", False))}
    return {**d, "studio": x.studio, "gerarchie": gerarchie_breve(car)}


def intesa(car, g):
    """Intesa con il tecnico (adesione nel posto e nel compito di oggi, familiarità) e con i compagni di rosa."""
    L = car.lega
    if g.squadra is None or not vede_intesa(car, g):
        return None
    s = L.per_numero[g.squadra]
    f = prevista(L, s)
    esito = {}
    if f is not None and g.id in f[2]:
        campo = f[1]
        esito["tecnico"] = {"nome": campo.tecnico.nome, "adesione": round(f[2][g.id], 1),
                            "familiarita": round(it.familiarita_con(L.intesa, g.id, campo.tecnico.id))}
    coppie = sorted(((it.coppia(L.intesa, g.id, x.id, L.dati), x) for x in s.rosa if x is not g),
                    key=lambda v: (-v[0], v[1].id))
    if coppie:
        esito["compagni"] = {
            "media": round(sum(v for v, _ in coppie) / len(coppie)),
            "migliori": [{"id": x.id, "nome": x.nome, "intesa": round(v)} for v, x in coppie[:COMPAGNI]],
            "peggiori": [{"id": x.id, "nome": x.nome, "intesa": round(v)} for v, x in coppie[::-1][:COMPAGNI]]
            if len(coppie) > COMPAGNI else []}
    return esito


# ---------------------------------------------------------------- rosa e schede

def giovane(car, g, stat=None):
    """LEG253: chi occupa un posto per i giovani, con le partite che può ancora giocare."""
    d = breve(car, g, stat)
    st = car.lega.stagione
    if st is not None and st.calendario:
        d["restano"] = max(0, sg.partite_giovane(car.lega) - d.get("partite", 0))
    return d


def posto_giovane(car, g):
    """LEG253: il posto per i giovani per uno svincolato: quanto costa, quante partite può giocare e, se non si può,
    perché. None se la lega non ha questi posti o se ha più di 23 anni."""
    L, u = car.lega, car.u
    if not u.limiti.due_vie or g.eta > mc.ETA_GIOVANE or not (car.fase == "completamento" or car.fase in FASI_STAGIONE):
        return None
    st, cx = L.stagione, L.contesto
    return {"paga": mc.paga_giovane(cx.tetto), "motivo": mc.problema_giovane(g, u, cx.riferimento, cx.tetto),
            "partite": sg.partite_giovane(L) if st.calendario else None}


def costo_taglio(u, g):
    """LEG089, LEG251: quanto resta nel monte del club se taglia il giocatore: questa stagione, in tutto e per quante
    stagioni."""
    pesi = cb.pesa_tagliato(u, g)
    return {"subito": round(sum(pesi[:1]), 2), "totale": round(sum(pesi), 2), "stagioni": len(pesi),
            "pieno": u.limiti.tagli_pieni}

def rosa(car, club=None, ordine=None, stagione=None):
    """Rosa di un club (dell'utente se manca): tecnico, staff, formazione prevista per ogni livello di importanza
    della partita (DEC74), conteggi per ruolo, giocatori (per posizione o, con ordine e stagione, come negli elenchi:
    DEC124; per stipendio dal più alto) e scelte dei prossimi 7 draft (per gli scambi, DEC57), il progetto del club del
    computer (LEG182); in regular season anche vinte e perse e il posto in classifica."""
    L = car.lega
    s = L.per_numero[numero(club, "Club")] if club is not None else car.u
    stat = statistiche(car)
    posti = {p: i for i, p in enumerate(c.POSIZIONI)}
    testa = {}
    if ordine:
        scelti = [(g, stima(car, g)) for g in s.rosa]
        aggiunte, testa = in_ordine(car, scelti, ordine, stagione, {g.id: -(g.contratto.stipendio if g.contratto else 0) for g in s.rosa})
        giocatori = [{**breve(car, g, stat, x), **aggiunte(g, x)} for g, x in scelti]
    else:
        giocatori = sorted((breve(car, g, stat) for g in s.rosa), key=lambda d: (posti[d["pos"]], -d["stima"], d["id"]))
    st = L.stagione
    esito = {**testa, "club": car.club(s), "utente": s.numero == car.numero, "tecnico": tecnico_breve(s.tecnico),
             "staff": {r: persona(p) for r, p in s.staff.items()}, "monte": round(s.monte(), 2), "tetto": tetto(L),
             "ruoli": {r: s.conta(r) for r in c.RUOLI}, "minimi": dict(c.MINIMI), "massimi": dict(c.MASSIMI),
             "rosa_minima": c.ROSA_MINIMA, "rosa_massima": s.posti,
             "formazioni": {k: formazione(car, s, k) for k in tt.IMPORTANZE},
             "giocatori": giocatori, "giovani": [giovane(car, g, stat) for g in s.giovani],
             "posti_giovani": s.limiti.due_vie,
             "scelte": scelte_club(car, s),
             "progetto": None if s.utente else sc.progetto(sg.quadro_lettura(L), s),   # DEC80
             "rivali": [rivale(car, s.numero, k) for k, _ in rv.di(L.rivali, s.numero, sg.numeri(L))[:RIVALI]],
             "contro_di_te": None if s.utente else rivale(car, car.numero, s.numero)}   # DEC114
    if st is not None and s.numero in st.record:   # un club nuovo dell'espansione non ha giocato la stagione finita
        giocate = sum(s.numero in (r.casa, r.ospite) for r in st.risultati)
        esito["record"] = [st.record[s.numero][0], giocate - st.record[s.numero][0]]
        esito["posizione"] = st.provvisoria.get(s.numero)
    return esito


def aree(g, errore):
    delta = g.delta_aree()
    return {a: round(max(1.0, min(99.0, v + delta[a] + errore))) for a, v in g.aree.items()}


def scheda(car, id):
    """Scheda del giocatore (sezione 6, «Fogli di dettaglio»): stima con il margine, futuro, conoscenza, contratto,
    intesa, statistiche della stagione e della carriera nella lega, aree, capacità (da 60 di conoscenza) e tendenze
    (da 40), infortuni."""
    L, u = car.lega, car.u
    g = L.giocatori[id]
    s = stima(car, g)
    valore, dev, livello = s
    mio = g.squadra == u.numero
    d = breve(car, g, statistiche(car), s)
    errore = valore - g.valore
    con = u.conoscenza
    d.update({"info": dict(L.dati.info.get(g.id, {})), "nazioni": list(L.dati.nazioni.get(g.id, ())),
              "deviazione": round(dev, 1), "ritirato": g.ritirato, "stagioni_in_rosa": g.stagioni_in_rosa,
              "stagioni_titolare": g.stagioni_titolare, "apprese": list(g.apprese),
              "tre_allenato": round(sum(g.allenate.values()), 1), "aree": aree(g, errore),
              "senza_club": senza_club(car, g),
              "contratto": (contratto_giocatore(car, g) if g.contratto is not None and g.squadra is not None
                            else None),   # chi si ritira può averne ancora uno: non vale più
              "intesa": intesa(car, g), "statistiche": statistiche_giocatore(car, g),
              "stagione_statistiche": L.stagione.numero if L.stagione is not None else None,   # DEC66
              "carriera": carriera_giocatore(car, g), "infortuni": infortuni_giocatore(car, g),
              "andamento": andamento_giocatore(car, g), "palmares": palmares_giocatore(car, g.id),
              "aree_ruolo": aree_del_ruolo(car, g)})
    if ultime := ultime_partite(car, g.id):   # DEC155: di tutti, non solo dei suoi
        d["ultime_partite"] = ultime
    if mio:
        d["umore_dettaglio"] = umore_giocatore(g)
        if g in u.rosa and g.contratto is not None:
            d["taglio"] = costo_taglio(u, g)
        elif g in u.giovani:
            d["restano"] = giovane(car, g, statistiche(car)).get("restano")
    if L.regole.motore and not g.ritirato:
        d["personalita"] = personalita(car, g)
    hall = next((x for x in car.hall if x[0] == g.id), None)   # DEC43
    if hall is not None:
        d["hall"] = hall[1]
    maglie = [car.nome(k) for k, voci in car.maglie.items() if any(x[0] == g.id for x in voci)]
    if maglie:
        d["maglie"] = maglie
    d["canotta"] = canotta(car, g)
    if g.padre is not None:   # LEG314
        d["padre"] = {"id": g.padre, "nome": L.giocatori[g.padre].nome}
    if figli := fg.figli_di(L, g.id):
        d["figli"] = [{"id": x.id, "nome": x.nome} for x in figli]
    if ex := ex_giocatore(car, g):   # DEC114
        d["ex_di"] = ex
    if not g.ritirato:
        d["futuro"] = futuro(car, g, valore)
        p = potenziale(car, g, errore)
        if p is not None:
            d["potenziale"] = p
        if g.id.startswith(inv.PREFISSO_GIOCATORI) or nel_draft(car, g):   # LEG099: gli inventati, anche nelle
            d["simile"] = simile(car, g, valore)                            #  carriere 2026-27 (LEG166)
    if cn.vede_capacita(con, g, mio):
        d["capacita"] = sorted(([k, round(max(1.0, min(99.0, v + errore)))]
                                for k, v in g.capacita_attuali(L.dati.formule).items()), key=lambda x: (-x[1], x[0]))
    if cn.vede_tendenze(con, g, mio):
        d["tendenze"] = {k: round(v) for k, v in g.tendenze_attuali().items()}
    if provino_fatto(car, g):
        d["rapporto_provino"] = rapporto_provino(car, g)
    if g.pareggio is not None and g.pareggio[0] == u.numero and car.fase != "svincolati":
        d["restricted"]["attesa"] = vincolo(car, g)   # LEG295: il mercato deve ancora aprire
    if d["senza_club"] == "svincolato" and mercato_aperto(car):
        d["svincolato"] = svincolato(car, g, valore)
        d["posto_giovane"] = posto_giovane(car, g)
        if car.fase == "svincolati":   # DEC68: d'estate, le offerte che avrebbe oggi
            d["offerte_oggi"] = offerte_oggi(car, g)
    if car.fase in FASI_DRAFT:
        dr = draft_in_corso(car)
        if dr is not None and not dr.finito and car.tocca_utente(dr):
            d["draft"] = {"motivo": draft.perche_no(dr, u, g)}
    if d.get("osservato"):   # DEC122
        d["osservazione"] = osservazione(car, g)
    d["azioni"] = car.azioni_giocatore(g)
    return d


def canotta(car, g):
    """DEC110, LEG245: la canotta della scheda: numero, cognome, club (None: canotta neutra) e se è quella di oggi."""
    numero, n, oggi = mg.canotta(car.lega, g)
    return {"numero": n, "cognome": asg.cognome(g.nome), "club": club(car, numero), "oggi": oggi}


def diventa_restricted(g, k, dopo):
    """LEG284: tra «dopo» stagioni, quando scade, il club può farlo diventare un restricted."""
    return not k.qualificante and (k.esordiente and k.prelazione or g.eta + dopo <= ct.ETA_RESTRICTED)


def gia_finita(cx):
    """La stagione è finita ma i contratti la contano ancora: la perdono d'estate, al loro passo (LEG084)."""
    return int(sg.NOMI_PASSI.index("playoff") < cx.passo <= sg.NOMI_PASSI.index("contratti"))


def contratto_giocatore(car, g):
    k = g.contratto
    d = {"stipendio": round(k.stipendio, 2), "durata": k.durata, "anni": k.anni, "esordiente": k.esordiente,
         "variazione": k.variazione, "prossimi": [k.fra(j) for j in range(k.anni)], "in_coda": k.in_coda,   # LEG236, LEG302
         "opzione": k.opzione, "restricted": diventa_restricted(g, k, k.anni - gia_finita(car.lega.contesto)), "bird": k.bird, "minimo": k.minimo,
         "ultima": k.ultima, "qualificante": k.qualificante,
         "diritti_bird": mc.bird(g, car.lega.per_numero[g.squadra])}
    if g.squadra == car.numero:
        try:
            d["anticipato"] = nuovo_contratto(car, g)
        except ValueError as e:
            d["anticipato"] = {"motivo": str(e)}
    return d


def possessi_usati(x):
    """LEG171: i possessi che chiude un giocatore (o una squadra): tiri, liberi (0,44 l'uno) e palle perse."""
    return x["t2t"] + x["t3t"] + PESO_LIBERI * x["tlt"] + x["palle_perse"]


def riga_statistiche(x, squadra=None):
    """Una riga di statistiche (somme di statistiche.VOCI): medie a partita, tiri segnati e tentati, percentuali e
    statistiche avanzate (LEG171). squadra: minuti e possessi usati da tutta la squadra, per la USG%."""
    if not x or not x["partite"]:
        return None
    n, minuti = x["partite"], x["minuti"]

    def quota(fatti, tentati):
        return round(100.0 * fatti / tentati, 1) if tentati else None
    fatti, tentati = x["t2f"] + x["t3f"], x["t2t"] + x["t3t"]
    minuti_squadra, usati_squadra = squadra or (0, 0)
    return {"partite": n, "partenze": x["partenze"], "minuti": round(minuti / n, 1),
            **{k: per_partita(x, voci) for k, voci in VOCI_LEADER.items()},
            **{k: per_partita(x, (k,)) for k in ("rimbalzi_offensivi", "rimbalzi_difensivi", "palle_perse", "falli",
                                                 "falli_subiti", "piu_meno")},
            "tiri": [per_partita(x, ("t2f", "t3f")), per_partita(x, ("t2t", "t3t"))],
            "tre": [per_partita(x, ("t3f",)), per_partita(x, ("t3t",))],
            "liberi": [per_partita(x, ("tlf",)), per_partita(x, ("tlt",))],
            "tiri_pct": quota(fatti, tentati), "2p": quota(x["t2f"], x["t2t"]), "3p": quota(x["t3f"], x["t3t"]),
            "tl": quota(x["tlf"], x["tlt"]),
            "efg": quota(fatti + 0.5 * x["t3f"], tentati),
            "ts": quota(x["punti"], 2 * (tentati + PESO_LIBERI * x["tlt"])),
            **{k: x.get(k, 0) for k in sts.CONTEGGI},
            "usg": quota(possessi_usati(x) * minuti_squadra, minuti * c.IN_CAMPO * usati_squadra),
            "assist_palle_perse": round(x["assist"] / x["palle_perse"], 1) if x["palle_perse"] else None,
            "per36": {k: round(36.0 * sum(x[v] for v in VOCI_LEADER[k]) / minuti, 1) if minuti else None
                      for k in VOCI_PER36}}


def uso_squadra(righe):
    """Minuti e possessi usati in tutto da una squadra, dalle righe dei suoi giocatori (LEG171)."""
    righe = list(righe)
    return sum(x["minuti"] for x in righe), sum(possessi_usati(x) for x in righe)


def statistiche_giocatore(car, g):
    st = car.lega.stagione
    if st is None:
        return {}
    esito = {}
    for nome, k in COMPETIZIONI.items():
        stat = st.statistiche.get(k)
        x = stat.giocatori.get(g.id) if stat is not None else None
        if x is not None and x["partite"]:
            def uso(numero):
                return uso_squadra(y for y in stat.giocatori.values() if y["squadra"] == numero)
            esito[nome] = {**riga_statistiche(x, uso(x["squadra"])), "squadra": club(car, x["squadra"])}
            if nome == "regular" and (tratti := sts.tratti(stat, g.id)):   # DEC120: una riga per club
                esito[nome]["divise"] = [{**riga_statistiche(t, uso(n)), "squadra": club(car, n)} for n, t in tratti]
    return esito


def carriera_giocatore(car, g):
    """Le stagioni giocate nella lega (regular season e playoff), dalle righe che la carriera tiene a fine stagione.
    La USG% (LEG171) si ricava dalle righe di tutti quelli che hanno chiuso la stagione nello stesso club."""
    righe = car.carriere.get(g.id, [])
    voci = lambda riga: dict(zip(VOCI_CARRIERA, riga))    # noqa: E731
    squadre = {(stagione, numero_club): ([], []) for stagione, numero_club, _, _ in righe}
    divise = {r[0]: car.tratti[g.id, r[0]] for r in righe if (g.id, r[0]) in car.tratti}
    squadre.update({(stagione, k): ([], []) for stagione, tratti in divise.items() for k, _ in tratti})
    if squadre:
        for elenco in car.carriere.values():
            for stagione, numero_club, regular, playoff in elenco:
                compagni = squadre.get((stagione, numero_club))
                if compagni is not None:
                    compagni[0].append(voci(regular))
                    if playoff:
                        compagni[1].append(voci(playoff))
    esito = []
    for stagione, numero_club, regular, playoff in righe:
        della_regular, dei_playoff = squadre[stagione, numero_club]
        riga = {"stagione": stagione, "club": car.nome(numero_club), "squadra": club(car, numero_club),
                "regular": riga_statistiche(voci(regular), uso_squadra(della_regular)),
                "playoff": riga_statistiche(voci(playoff), uso_squadra(dei_playoff)) if playoff else None}
        if stagione in divise:   # DEC120: una riga per club a chi lo ha cambiato a stagione in corso
            riga["divise"] = [{**riga_statistiche(dict(zip(sts.VOCI_TRATTO, t)), uso_squadra(squadre[stagione, n][0])),
                               "squadra": club(car, n)} for n, t in divise[stagione]]
        esito.append(riga)
    return esito


def umore_giocatore(g):
    """DEC45: l'umore di un giocatore della rosa dell'utente, con le cause dell'ultima giornata (in punti) e gli
    effetti: in campo sotto 40, richiesta di cessione, rinnovi."""
    return {"valore": round(g.umore), "livello": um.livello(g.umore), "cessione": g.cessione,
            "cause": [[k, v] for k, v in zip(um.CAUSE, g.cause)], "causa": um.causa(g.cause),
            "effetto": round(um.effetto(g.umore), 2), "rincaro": round(100 * (um.rincaro(g.umore) - 1)),
            "rifiuta": um.rifiuta(g.umore)}


def testo_promessa(p):
    """LEG190: che cosa è stato promesso, e fino a quando."""
    if p.tipo == sp.MINUTI:
        return f"Almeno {p.minuti} minuti a partita nelle prossime {sp.GARE_MINUTI} gare in cui è disponibile"
    if p.tipo == sp.CESSIONE:
        return f"Una nuova squadra entro la giornata {p.scadenza}"
    if p.tipo == sp.RINFORZO:
        return (f"Un nuovo compagno tra i primi {sp.ROTAZIONE_RINFORZO} della rosa entro la chiusura degli "
                f"scambi (giornata {p.scadenza})")
    return "Playoff o play-in in questa stagione"


def promessa(car, p):
    return {"id": p.id, "nome": car.lega.giocatori[p.id].nome, "tipo": p.tipo, "testo": testo_promessa(p),
            "stato": p.stato, "gare": p.gare, "media": round(p.somma / p.gare, 1) if p.gare else None,
            "minuti": p.minuti or None}


def personalita(car, g):
    """DEC82, DEC83: il carattere (LEG187), se è il leader del suo club (LEG188) e, per i giocatori dell'utente, gli
    amici e chi non sopporta (LEG189), le promesse fatte e quelle che oggi si possono fare (LEG190)."""
    L, st = car.lega, car.lega.stagione
    nome, testo, *_ = sp.CARATTERI[sp.carattere(L.seme, g.id)]
    s = L.per_numero.get(g.squadra)
    d = {"carattere": nome, "testo": testo, "leader": s is not None and s.leader == g.id}
    if s is car.u:
        amici, attriti = sp.rapporti(L.seme, [x.id for x in s.rosa], L.intesa.coppie)
        for chiave, ids in (("amici", amici.get(g.id, ())), ("attriti", attriti.get(g.id, ()))):   # LEG253: i giovani no
            d[chiave] = [{"id": i, "nome": L.giocatori[i].nome} for i in sorted(ids)]
        d["promesse"] = [promessa(car, p) for p in st.promesse if p.id == g.id] if st is not None else []
        d["promettere"] = ([[t, sp.PROMESSE[t], minuti_promessi(car, g) if t == sp.MINUTI else None]
                            for t in sg.promesse_possibili(L, s, g)] if car.fase in FASI_PROMESSE and g not in s.giovani else [])
    return d


def minuti_promessi(car, g):
    return sp.minuti_da_promettere(um.minuti_attesi(g.valore - car.lega.contesto.riferimento))


def spogliatoio(car):
    """DEC82, DEC83: lo spogliatoio dell'utente per l'Ufficio: leader, amici e attriti, promesse, pressione dei media e
    tra quante giornate può parlare ai giornalisti. None senza motore."""
    L, u, st = car.lega, car.u, car.lega.stagione
    if not L.regole.motore or st is None or not u.rosa:
        return None
    amici, attriti = sp.rapporti(L.seme, [g.id for g in u.rosa], L.intesa.coppie)
    nome = lambda i: L.giocatori[i].nome    # noqa: E731
    coppie = lambda d: [[{"id": a, "nome": nome(a)}, {"id": b, "nome": nome(b)}]    # noqa: E731
                        for a in d for b in sorted(d[a]) if a < b]
    g = L.giocatori.get(u.leader) if u.leader else None
    if g is not None and g.squadra != u.numero:
        g = None
    return {"leader": {"id": g.id, "nome": g.nome, "umore": round(g.umore), "effetto": sp.punti_leader(g.umore)}
            if g is not None else None,
            "amici": coppie(amici), "attriti": coppie(attriti),
            "promesse": [promessa(car, p) for p in st.promesse], "massimo_promesse": sp.MASSIMO_APERTE,
            "pressione": round(u.pressione), "livello": sp.livello_pressione(u.pressione),
            "conferenza": sg.puo_conferenza(L) if car.fase in FASI_PROMESSE else None}


# ---------------------------------------------------------------- presidente e tecnico (DEC84, DEC85)

def testo_richiesta(car, r):
    """LEG193, LEG197: che cosa è stato chiesto, con quello che serve per controllarla."""
    L = car.lega
    nome = L.giocatori[r.id].nome if r.id else None
    entro = f"entro la giornata {r.scadenza}"
    if r.tipo == pd.GIOVANE:
        return f"Fai giocare {nome} almeno {r.soglia:.0f} minuti a partita nelle prossime {r.servono} gare"
    if r.tipo == pd.STELLA:
        return f"Prendi un giocatore che entri tra i primi {r.soglia:.0f} della tua rosa, {entro}"
    if r.tipo == pd.TASSA:
        return f"Scendi a {sg.cifra(r.soglia)} di monte stipendi o meno, {entro}"
    if r.tipo == pd.PREFERITO:
        return f"Non cedere {nome} fino alla giornata {r.scadenza}"
    if r.tipo == pd.RITMO:
        return (f"Gioca più veloce: ritmo del tecnico almeno {r.soglia:.0f} in {r.servono} gare, {entro}")
    if r.tipo == pd.PARTITA:
        cosa = f"Non perdere di più di {r.soglia:.0f} punti" if r.soglia else "Vinci la partita"
        return f"{cosa} contro {car.nome(r.avversario)}, giornata {r.scadenza}"
    if r.tipo == pd.RUOLO:
        ruolo = {c.GUARDIA: "una guardia", c.ALA: "un'ala", c.CENTRO: "un centro"}[r.ruolo]
        return f"Prendi {ruolo} che entri tra i primi {r.soglia:.0f} della rosa, {entro}"
    return f"Fai riposare {nome}: al massimo {r.soglia:.0f} minuti a partita nelle prossime {r.servono} gare"


def testo_esito_richiesta(car, r):
    """La notizia di fine richiesta."""
    cosa = testo_richiesta(car, r)
    cosa = cosa[0].lower() + cosa[1:]
    if r.da == pd.PRESIDENTE:
        testo = {pd.RIUSCITA: "Il presidente è contento", pd.FALLITA: "Il presidente è deluso",
                 pd.RIFIUTATA: "Il presidente non l'ha presa bene",
                 pd.CADUTA: "La richiesta del presidente non vale più"}[r.stato]
    else:
        testo = {pd.RIUSCITA: "Il tecnico è contento", pd.FALLITA: "Il tecnico è deluso",
                 pd.RIFIUTATA: "Il tecnico non ha avuto quello che chiedeva",
                 pd.CADUTA: "La richiesta del tecnico non vale più"}[r.stato]
    soldi = f" Il presidente ti dà {ct.in_crediti(r.crediti)}." if r.stato == pd.RIUSCITA and r.crediti else ""
    return f"{testo} ({cosa}).{soldi}"


def testo_risposta(car, r, risposta, esito):
    """Che cosa succede dopo la risposta dell'utente, in una frase."""
    if r.da == pd.TECNICO:
        if risposta == "porta":
            if not esito:
                return "Il presidente dice di no. Puoi ancora dire di sì al tecnico, ma contro il suo parere"
            return "Il presidente è d'accordo" + (f": {ct.in_crediti(r.crediti)} se lo prendi" if r.crediti else "")
        return "Hai detto di no al tecnico" if risposta == "rifiuta" else "Hai detto di sì al tecnico"
    if risposta in pd.TRATTATIVE:
        if not esito:
            return "Il presidente non cede: la richiesta resta com'è"
        return (f"Il presidente ci sta: {ct.in_crediti(r.crediti)} se ci riesci" if risposta == pd.CREDITI
                else "Il presidente si accontenta di meno")
    return {"senti": "Il tecnico è d'accordo: ci pensa lui" if esito else "Il tecnico non è d'accordo",
            "convinci": "L'hai convinto: ci pensa lui" if esito else "Non l'hai convinto",
            "insisti": "Il tecnico lo farà, ma non l'ha presa bene",
            "difendi": "Hai difeso il tecnico davanti al presidente", "rifiuta": "Hai detto di no al presidente",
            "accetta": "Hai accettato la richiesta"}[risposta]


def riga_richiesta(car, r):
    """Una richiesta per la pagina: testo, stato, a che punto è e le risposte possibili oggi."""
    L, u, st = car.lega, car.u, car.lega.stagione
    quale = sg.carattere_presidente(L, u)
    d = {"da": r.da, "tipo": r.tipo, "nome": pd.NOMI[r.tipo], "testo": testo_richiesta(car, r), "stato": r.stato,
         "scadenza": r.scadenza, "giocatore": r.id, "accordo": r.accordo, "parere": r.parere, "crediti": r.crediti,
         "trattata": r.trattata, "concessa": r.concessa, "fiducia": round(r.fiducia, 1), "risposte": []}
    if r.da == pd.PRESIDENTE:
        d["effetti"] = list(pd.effetti(r, quale))
        d["effetti"][0] = round(pd.guadagno(st.presidenza, d["effetti"][0]), 1)
    if r.stato == pd.NUOVA and car.fase in FASI_PROMESSE:
        d["risposte"] = sg.risposte_possibili(L, u, r)
        d["rispondi_entro"] = min(r.scadenza, st.presidenza[-1].giornata + pd.RISPOSTA)
    if r.stato == pd.APERTA:
        if r.tipo in (pd.GIOVANE, pd.RIPOSO):
            d["punto"] = (f"{ct.quanti(r.gare, 'gara', 'gare')} su {r.servono}, {r.somma / r.gare:.1f} minuti di media".replace(".", ",")
                          if r.gare else f"0 gare su {r.servono}")
        elif r.tipo == pd.RITMO:
            ritmo = in_campo(L, u).tecnico.dimensioni[pd.DIMENSIONE_RITMO]
            d["punto"] = f"{ct.quanti(r.gare, 'gara', 'gare')} su {r.servono}, ritmo di oggi {ritmo:.0f}"
        elif r.tipo == pd.TASSA:
            d["punto"] = f"monte di oggi {sg.cifra(u.monte())}"
    return d


def presidenza(car):
    """DEC84, DEC85, per l'Ufficio: il presidente, il rapporto con il tecnico, la richiesta di oggi e quelle già
    chiuse nella stagione. None senza motore o prima della prima stagione."""
    L, u, st = car.lega, car.u, car.lega.stagione
    if not L.regole.motore or st is None:
        return None
    nome, testo = pd.CARATTERI[sg.carattere_presidente(L, u)][:2]
    oggi = sg.aperta(st)
    return {"nome": sg.nome_presidente(L, u), "carattere": nome, "descrizione": testo,
            "rapporto": round(u.rapporto) if u.tecnico is not None else None,
            "livello": pd.livello_rapporto(u.rapporto), "soglia_rinnovo": pd.SOGLIA_RINNOVO,
            "oggi": riga_richiesta(car, oggi) if oggi is not None else None,
            "chiuse": [riga_richiesta(car, r) for r in st.presidenza if r is not oggi]}


def umore_squadra(car):
    """DEC45: l'umore della rosa dell'utente: la media e chi è sotto 40, dal più scontento."""
    rosa = car.u.rosa
    if not rosa:
        return None
    scontenti = sorted((g for g in rosa if g.umore < um.SCONTENTO), key=lambda g: (g.umore, g.id))
    return {"media": round(sum(g.umore for g in rosa) / len(rosa)), "soglia": um.SCONTENTO,
            "scontenti": [{"id": g.id, "nome": g.nome, "umore": round(g.umore), "cessione": g.cessione,
                           "causa": um.causa(g.cause)} for g in scontenti]}


def andamento_giocatore(car, g):
    """DEC44: la stima del giocatore alla fine di ogni stagione nella lega (prima di crescita e declino), con la conoscenza
    di oggi come nell'andamento della rosa (DEC40), e quella di oggi. Le stagioni prima di DEC44 non hanno il valore."""
    vista = car.u.conoscenza.vista(g)
    esito = [{"stagione": s, "stima": round(v / 10 + vista)} for s, v in car.valori.get(g.id, [])]
    if not g.ritirato:
        esito.append({"stagione": None, "stima": round(g.valore + vista)})
    return esito


def storia_e_oggi(car):
    """La storia con, in coda, i premi già dati nella stagione in corso (DEC76)."""
    st = car.lega.stagione
    if st is None or any(x["stagione"] == st.numero for x in car.storia):
        return car.storia
    return [*car.storia, {"stagione": st.numero, "premi": premi_stagione(car)}]


def palmares_giocatore(car, gid):
    """DEC76: titoli, coppe e premi vinti nella lega, stagione in corso compresa: [{premio, volte, stagioni}]. Vale anche per
    un tecnico (DEC136)."""
    vinti = albo.stagioni_premi(storia_e_oggi(car), gid)
    return [{"premio": k, "volte": len(vinti[k]), "stagioni": sorted(set(vinti[k]))}
            for k in ("titoli", "coppe", *NOMI_PREMI) if k in vinti]


def confronto(car, a, b):
    """DEC44: due giocatori a confronto, con le voci della scheda che si possono mettere una accanto all'altra."""
    L = car.lega
    if a not in L.giocatori or b not in L.giocatori:
        raise ValueError("Giocatore non trovato")
    if a == b:
        raise ValueError("Scegli due giocatori diversi")
    palmares = albo.palmares(storia_e_oggi(car))
    stat = statistiche(car)

    def uno(g):
        s = stima(car, g)
        errore = s[0] - g.valore
        t = albo.totali(car.carriere.get(g.id, []))
        n = max(1, t["partite"])
        info = L.dati.info.get(g.id, {})
        d = breve(car, g, stat, s)
        d.update({"ritirato": g.ritirato, "senza_club": senza_club(car, g),
                  "altezza": info.get("altezza"), "mano": info.get("mano"),
                  "aree": aree(g, errore), "andamento": andamento_giocatore(car, g),
                  "carriera": carriera_giocatore(car, g), "palmares": palmares.get(g.id, {}),
                  "lega": {"stagioni": t["stagioni"], "partite": t["partite"],
                           **{v: round(t[v] / n, 1) for v in ("punti", "rimbalzi", "assist", "valutazione")}}})
        if not g.ritirato:
            p = potenziale(car, g, errore)
            if p is not None:
                d["potenziale"] = p
        return d
    return {"giocatori": [uno(L.giocatori[a]), uno(L.giocatori[b])]}


CERCATI = 20


def cerca_giocatori(car, testo=""):
    """DEC44: i giocatori della lega (nei club, svincolati ed ex che hanno giocato nella lega) il cui nome contiene il
    testo, senza badare ad accenti e maiuscole; i primi 20 per stima."""
    chiave = semplice(testo)
    if len(chiave) < 2:
        return {"giocatori": []}
    L = car.lega
    liberi = {g.id for g in L.liberi}
    trovati = [g for g in L.giocatori.values()
               if (g.squadra is not None or g.id in liberi or (g.ritirato and g.id in car.carriere))
               and chiave in semplice(g.nome)]
    righe = sorted(((stima(car, g), g) for g in trovati), key=lambda x: (-x[0][0], x[1].id))[:CERCATI]
    return {"giocatori": [{**breve(car, g, None, s), "ritirato": g.ritirato} for s, g in righe]}


def infortuni_giocatore(car, g):
    """Infortuni nella lega: quelli delle stagioni passate (dalla carriera) e quelli di questa."""
    righe = [{"stagione": s, "descrizione": t, "gravita": gr, "partite": n}
             for s, t, gr, n in car.infortuni.get(g.id, [])]
    st = car.lega.stagione
    if st is not None and st.numero not in {r["stagione"] for r in righe}:
        righe += [{"stagione": st.numero, "descrizione": x[6] or x[5], "gravita": x[4], "partite": x[7]}
                  for x in st.infortuni if x[2] == g.id]
    return righe[-INFORTUNI_TENUTI:]


def tecnico(car, id):
    """Scheda del tecnico: filosofia, sistema, difesa, quintetto tipo, competenze, gestione, contratto."""
    L, u = car.lega, car.u
    t = next((t for t in L.tecnici if t.id == id), None)
    if t is None:
        raise KeyError(id)
    compiti = L.dati.compiti
    d = {"id": t.id, "nome": t.nome, "eta": t.eta, "fascia": t.fascia, "indice": round(t.indice, 1),
         "stato": t.stato, "club": t.squadra, "nome_club": car.nome(t.squadra), "ex_giocatore": t.ex_giocatore,
         "generato": t.generato, "info": dict(L.dati.info_tecnici.get(t.id, {})),
         "filosofia": {k: round(v) for k, v in t.filosofia.items()},
         "dimensioni": {k: round(v) for k, v in (t.dimensioni or {}).items()},
         "competenze": {k: round(v) for k, v in (t.competenze or {}).items()},
         "sistema": t.sistema, "difesa": t.difesa, "quintetto": t.quintetto,
         "compiti": [compiti.get(k, {}).get("nome", k) for k in t.compiti], "giovani": round(t.giovani),
         "rotazione": t.rotazione, "contratto": contratto(t), "tuo": t.squadra == u.numero}
    noti, adatti = sk.conosce(t), adatti_utente(car)   # LEG209, LEG211: il repertorio e quanto serve alla tua rosa
    d["palmares"] = palmares_giocatore(car, t.id)
    d["repertorio"] = [riga_schema(n, noti[n], adatti.get(n)) for a in (True, False) for n in sk.noti(t, a)]
    if t in tc.liberi(L.tecnici):
        stipendio = tc.stipendio(t, L.contesto.media_tecnici, L.regole.cassa)
        d["stipendio"] = stipendio
        d["pagabile"] = cs.puo_sostituire(u, sg.in_corso(u.tecnico), stipendio)
    d["azioni"] = car.azioni_tecnico(t)
    return d


# ---------------------------------------------------------------- lega: classifica, calendario, tabelloni

def classifica(car):
    """Classifica della regular season (provvisoria durante la stagione, con gli spareggi alla fine): vinte, perse,
    percentuale, distacco, striscia, ultime 10; i risultati dell'ultima giornata, con quello dell'utente in cima; le
    zone dei playoff (le prime 6) e del play-in (fino alla decima; 2 e 6 sotto le 16 squadre, DEC35; con i playoff
    scelti a inizio carriera, DEC51, le loro; senza play-in le due coincidono). Con le conference (LEG259) le zone sono di
    ognuna, e «gruppi» dice chi sta a Est e chi a Ovest."""
    L = car.lega
    st = L.stagione
    f = sg.formato(L)
    zone = {"playoff": f.dirette, "play_in": f.play_in}
    if st is None:
        return {"righe": [], "giornata": 0, "giornate": 0, "finale": False, "ultima": [], "zone": zone, "gruppi": []}
    numeri = [s.numero for s in L.squadre]
    finale = bool(st.classifica)
    ordine = list(st.classifica) if finale else sorted(numeri, key=lambda k: (st.provvisoria.get(k, len(numeri)), k))
    esiti = {k: [] for k in numeri}
    fatti = {k: [0, 0] for k in numeri}
    for r in st.risultati:
        for k, pf, ps in ((r.casa, r.punti_casa, r.punti_ospite), (r.ospite, r.punti_ospite, r.punti_casa)):
            esiti[k].append(pf > ps)
            fatti[k][0] += pf
            fatti[k][1] += ps
    vinte = {k: sum(v) for k, v in esiti.items()}
    perse = {k: len(v) - vinte[k] for k, v in esiti.items()}
    primo = ordine[0]
    righe = []
    for posizione, k in enumerate(ordine, start=1):
        e = esiti[k]
        striscia = 0
        for x in reversed(e):
            if x != e[-1]:
                break
            striscia += 1
        ultime = e[-ULTIME_GARE:]
        righe.append({"posizione": posizione, "club": club(car, k), "vinte": vinte[k], "perse": perse[k],
                      "percentuale": round(vinte[k] / len(e), 3) if e else 0.0,
                      "distacco": (vinte[primo] - vinte[k] + perse[k] - perse[primo]) / 2,
                      "striscia": (("V" if e[-1] else "P") + str(striscia)) if e else "",
                      "ultime": [sum(ultime), len(ultime) - sum(ultime)], "fatti": fatti[k][0], "subiti": fatti[k][1]})
    giornata = st.giornata
    ultima = [risultato(car, r) for r in st.risultati if r.giornata == giornata]
    ultima.sort(key=lambda x: car.numero not in (x["casa"]["numero"], x["ospite"]["numero"]))
    return {"righe": righe, "giornata": giornata, "giornate": len(st.calendario), "finale": finale,
            "meta": sg.meta(L), "ultima": ultima, "zone": zone,
            "gruppi": [{"nome": nome, "club": g} for nome, g in zip((cal.EST, cal.OVEST), f.gruppi(ordine))]
            if f.conference else []}


def risultato(car, r, chiave=None):
    st = car.lega.stagione
    chiave = chiave or f"r{r.giornata}-{r.casa}-{r.ospite}"
    return {"chiave": chiave, "casa": club(car, r.casa), "ospite": club(car, r.ospite),
            "punti": [r.punti_casa, r.punti_ospite], "supplementari": r.supplementari,
            "dettaglio": chiave in st.dettagli}


def calendario(car):
    """Le gare di regular season dell'utente, giocate (con il risultato) e da giocare, con la data (LEG156); con un
    numero dispari di squadre anche le giornate di riposo (DEC35). Per la vista a mese (DEC46) anche le gare
    dell'utente nella coppa, nel play-in e nei playoff (`altre`), i giorni di coppa, play-in e playoff (`eventi`) e
    fin dove si può giocare ora con «gioca fino a una data» (`simula`: prima e ultima giornata, la data dell'ultima e
    dove ci si ferma, alla coppa o alla fine della regular season)."""
    L = car.lega
    st = L.stagione
    if st is None:
        return {"gare": [], "giornata": 0, "altre": [], "eventi": [], "simula": None}
    giocate = {(r.giornata, r.casa, r.ospite): r for r in st.risultati}
    tappe = sg.programmi(L) if L.regole.motore else {}
    gare = [gara_calendario(car, k, giocate, tappe) for k in range(1, len(st.calendario) + 1)]
    simula = None
    if car.fase in ("prestagione", "stagione"):
        andata = car.prossimo_passo() == "andata"
        fine = sg.meta(L) if andata else len(st.calendario)
        if st.giornata < fine:
            simula = {"da": st.giornata + 1, "a": fine, "data": gare[fine - 1]["data"],
                      "ferma": "playoff" if not andata else "coppa" if L.regole.coppa else "meta"}
    return {"gare": gare, "giornata": st.giornata, "meta": sg.meta(L), "altre": gare_dopo(car),
            "eventi": eventi_calendario(car), "simula": simula, "viaggi": viaggi_stagione(car, tappe)}


def viaggi_stagione(car, tappe):
    """DEC134: le partite in due giorni di fila e i chilometri dell'utente e, in media, dei club; la sua città per i viaggi
    e se è quella del nome (LEG288). None senza il motore partita."""
    if not tappe:
        return None
    fila = {k: sum(t.riposo == 1 for t in x.values()) for k, x in tappe.items()}
    km = {k: sum(t.km for t in x.values()) for k, x in tappe.items()}
    n = car.numero
    citta, del_nome = sg.citta_club(car.lega, n)
    return {"citta": citta, "del_nome": del_nome, "fila": fila[n], "fila_media": round(sum(fila.values()) / len(fila), 1),
            "km": km[n], "km_media": round(sum(km.values()) / len(km), -2), "piu_km": 1 + sum(x > km[n] for x in km.values()),
            "club": len(km)}


def riposo_gara(tappa):
    """LEG287, LEG288: i giorni passati dalla gara prima (None: è la prima di un girone) e i chilometri del viaggio."""
    return {"giorni": tappa.riposo, "km": tappa.km}


def gara_calendario(car, k, giocate=None, tappe=None):
    """La riga del calendario dell'utente per la giornata k (da 1) della regular season, con la data (LEG286): la gara
    giocata (risultato e chiave) o da giocare, con riposo e viaggio suoi e dell'avversario (DEC134), o il riposo (DEC35)."""
    st = car.lega.stagione
    n = car.numero
    data = sg.data_gara(st, k, n).isoformat()
    coppia = next(((casa, ospite) for casa, ospite in st.calendario[k - 1] if n in (casa, ospite)), None)
    if coppia is None:
        return {"giornata": k, "data": data, "riposo": True, "giocata": k <= st.giornata}
    casa, ospite = coppia
    d = {"giornata": k, "data": data, "in_casa": casa == n, "avversario": club(car, ospite if casa == n else casa)}
    if x := rv.livello(car.lega.rivali, casa, ospite):   # DEC114
        d["rivali"] = x
    if k - 1 in getattr(st, "neutre", ()):     # DEC60, LEG164: il terzo incontro in campo neutro
        d["neutro"] = True
    if k in st.giornate_coppa:                 # LEG274: vale anche per la coppa
        d["coppa"] = True
    if tappe is None:
        tappe = sg.programmi(car.lega) if car.lega.regole.motore else {}
    if tappe:
        d["tu"], d["loro"] = riposo_gara(tappe[n][k]), riposo_gara(tappe[ospite if casa == n else casa][k])
    if giocate is None:
        r = next((r for r in st.risultati if (r.giornata, r.casa, r.ospite) == (k, casa, ospite)), None)
    else:
        r = giocate.get((k, casa, ospite))
    if r is None:
        d["giocata"] = False
    else:
        d.update(esito_gara(car, r, f"r{k}-{casa}-{ospite}"))
    return d


def esito_gara(car, r, chiave):
    """Il risultato di una gara visto dall'utente: punti suoi e dell'avversario, vinta, supplementari, chiave."""
    mie, loro = (r.punti_casa, r.punti_ospite) if r.casa == car.numero else (r.punti_ospite, r.punti_casa)
    return {"giocata": True, "punti": [mie, loro], "vinta": mie > loro, "supplementari": r.supplementari,
            "chiave": chiave, "dettaglio": chiave in car.lega.stagione.dettagli}


def gare_dopo(car):
    """DEC46: le gare dell'utente nella coppa di metà stagione, nel play-in e nei playoff, con la data (LEG156):
    quelle giocate con il risultato, e la prossima della coppa e dei playoff se si sa già con chi."""
    st = car.lega.stagione
    n = car.numero
    esito = []

    def voce(competizione, nome, giorno, casa, ospite, neutro, r=None, chiave=None):
        d = {"competizione": competizione, "nome": nome, "data": giorno.isoformat(), "in_casa": casa == n,
             "neutro": neutro, "avversario": club(car, ospite if casa == n else casa)}
        d.update(esito_gara(car, r, chiave) if r is not None else {"giocata": False})
        esito.append(d)

    t = st.tabellone_final_eight
    if t is None and st.classifica_meta and car.lega.regole.coppa:
        t = cal.apri_final_eight(sg.ordine_coppa(car.lega))   # lettura: non lo salva (il primo turno si sa già)
    if t is not None:
        for i, turno in enumerate(t.turni, start=1):
            for s in turno:
                if n not in (s.alta, s.bassa):
                    continue
                giorno = cal.data_coppa(i, len(t.nomi))
                if s.gare:
                    r = s.gare[0]
                    voce("coppa", s.turno, giorno, r.casa, r.ospite, True, r, f"f{i}-{r.casa}-{r.ospite}")
                else:
                    voce("coppa", s.turno, giorno, s.alta, s.bassa, True)
    p = st.tabellone_play_in
    for k, s in enumerate(p.gare if p is not None else [], start=1):
        if n in (s.alta, s.bassa) and s.gare:
            r = s.gare[0]
            voce("play_in", s.turno, cal.data_play_in(k, p.f.quanti), r.casa, r.ospite, False, r, f"i{k}-{s.alta}-{s.bassa}")
    t = st.tabellone_playoff
    if t is not None:
        for i, turno in enumerate(t.turni, start=1):
            for s in turno:
                if n not in (s.alta, s.bassa):
                    continue
                chiave = sg.chiave_serie(t, s)
                for j, r in enumerate(s.gare, start=1):
                    voce("playoff", f"{s.turno}, gara {j}", cal.data_playoff(i, j), r.casa, r.ospite, False, r,
                         f"{chiave}-{j}")
                if s.vincente is None:
                    j = len(s.gare) + 1
                    casa, ospite = (s.alta, s.bassa) if cal.CAMPO_SERIE[j - 1] else (s.bassa, s.alta)
                    voce("playoff", f"{s.turno}, gara {j}", cal.data_playoff(i, j), casa, ospite, False)
    t = st.torneo
    if t is not None:                   # LEG261: un turno per ogni giornata dei playoff
        for i, turno in enumerate(t.turni, start=1):
            for s in turno:
                if n in (s.alta, s.bassa):
                    r = s.gare[0]
                    voce("torneo", s.turno, cal.data_playoff(1, i), r.casa, r.ospite, False, r,
                         f"t{i}-{r.casa}-{r.ospite}")
        for turno, casa, ospite in t.prossime:
            if n in (casa, ospite):
                voce("torneo", turno, cal.data_playoff(1, len(t.turni) + 1), casa, ospite, False)
    return esito


def risultati(car, giornata=None, club=None):
    """DEC155: le partite già giocate della stagione, tutte con il tabellino (LEG319): quelle di una giornata di regular
    season (l'ultima, se non si dice quale) o tutte quelle di un club, dalla più recente, comprese coppa, play-in e
    playoff. «mancano»: quante di queste non hanno il tabellino, perché giocate con una versione di prima."""
    L, st = car.lega, car.lega.stagione
    if st is None or not st.giornata:
        return {"giornata": 0, "giornate": 0, "club": None, "gare": [], "mancano": 0}
    if club is not None:
        n = numero(club, "Club")
        if n not in L.per_numero:
            raise ValueError("Club sconosciuto")
        f = sg.formato(L)
        gare = [{**risultato(car, r), "titolo": f"Giornata {r.giornata}", "data": sg.data_gara(st, r.giornata, r.casa).isoformat()}
                for r in st.risultati if n in (r.casa, r.ospite)]
        gare += [{"chiave": k, "casa": car.club(L.per_numero[d["casa"]]), "ospite": car.club(L.per_numero[d["ospite"]]),
                  "punti": list(d["punti"]), "supplementari": d["supplementari"], "dettaglio": True,
                  "titolo": titolo_gara(k, f, st.torneo), "data": None}
                 for k, d in st.dettagli.items() if d["competizione"] != sg.REGULAR and n in (d["casa"], d["ospite"])]
        return {"giornata": None, "giornate": st.giornata, "club": car.club(L.per_numero[n]), "gare": gare[::-1],
                "mancano": sum(not x["dettaglio"] for x in gare)}
    k = st.giornata if giornata is None else numero(giornata, "Giornata")
    if not 1 <= k <= st.giornata:
        raise ValueError("Questa giornata non è ancora stata giocata")
    gare = [risultato(car, r) for r in st.risultati if r.giornata == k]
    gare.sort(key=lambda x: car.numero not in (x["casa"]["numero"], x["ospite"]["numero"]))
    return {"giornata": k, "giornate": st.giornata, "club": None, "gare": gare, "mancano": sum(not x["dettaglio"] for x in gare)}


def eventi_calendario(car):
    """DEC46, LEG156: i giorni della coppa di metà stagione, dell'All-Star Weekend (DEC76, DEC135), del play-in e dei
    playoff (tutte le gare possibili)."""
    f = sg.formato(car.lega)
    eventi = [{"data": cal.data_coppa(i, len(f.turni_coppa)).isoformat(), "tipo": "coppa",
               "testo": f"{f.coppa}: {nome}"} for i, nome in enumerate(f.turni_coppa, start=1)
              if car.lega.regole.coppa]
    if car.lega.regole.motore:
        for (giorno, nome), chiave in zip(PROGRAMMA_WEEKEND, (CHIAVE_GIOVANI, None, CHIAVE_ALL_STAR)):
            a = stelle_in_campo(car.lega.stagione, chiave)
            giocato = {"chiave": chiave} if a is not None and a.gara is not None else {}
            eventi.append({"data": giorno.isoformat(), "tipo": "all_star" if chiave == CHIAVE_ALL_STAR else "weekend",
                           "testo": nome, **giocato})
    eventi += [{"data": cal.data_play_in(k).isoformat(), "tipo": "play_in", "testo": cal.PLAYIN_NOME}
               for k in ((1, 3) if f.con_play_in else ())]
    eventi += [{"data": cal.data_playoff(i, j).isoformat(), "tipo": "playoff",
                "testo": f"{cal.PLAYOFF_NOME}: {nome}, gara {j}"}
               for i, nome in enumerate(f.turni, start=1) for j in range(1, 2 * f.vittorie[i - 1])]
    return eventi


def vista_serie(car, s, chiave, chiavi_gare):
    st = car.lega.stagione
    gare = []
    for i, (r, k) in enumerate(zip(s.gare, chiavi_gare), start=1):
        gare.append({"numero": i, "chiave": k, "casa": r.casa, "ospite": r.ospite,
                     "punti": [r.punti_casa, r.punti_ospite], "supplementari": r.supplementari,
                     "dettaglio": k in st.dettagli})
    return {"chiave": chiave, "turno": s.turno, "alta": club(car, s.alta), "bassa": club(car, s.bassa),
            "vittorie": [s.vittorie(s.alta), s.vittorie(s.bassa)], "gare": gare,
            "vincente": club(car, s.vincente), "utente": car.numero in (s.alta, s.bassa)}


def bracket(car, nomi, turni, primi, lettera, dettagli=None):
    """DEC71: il tabellone da disegnare. Per ogni turno gli incontri dall'alto in basso, anche quelli non ancora
    cominciati; di ogni incontro i due posti: club (None finché non si sa), testa di serie, vittorie nella serie e se
    ha passato il turno. turni: le serie aperte finora; primi: gli incontri del primo turno, come due coppie (testa di
    serie, club o None); dettagli: solo per le gare secche, le chiavi delle partite che si possono aprire (i posti
    hanno allora i punti)."""
    teste = {k: testa for incontro in primi for testa, k in incontro if k is not None}
    passate, esito = [], []
    for i in range(len(nomi)):
        incontri, vincenti = [], []
        for j in range(len(primi) >> i):
            s = turni[i][j] if i < len(turni) else None
            coppia = [k for _, k in primi[j]] if i == 0 else passate[2 * j:2 * j + 2]
            chiave, posti = f"{lettera}{i + 1}-{s.alta}-{s.bassa}" if s is not None else None, []
            for lato, k in enumerate(coppia):
                punti = None
                if s is not None and dettagli is None:
                    punti = s.vittorie(k)
                elif s is not None and s.gare:
                    r = s.gare[0]
                    punti = r.punti_casa if r.casa == k else r.punti_ospite
                testa = primi[j][lato][0] if i == 0 else teste.get(k)
                posti.append({"club": club(car, k), "testa": testa, "punti": punti,
                              "vince": s is not None and k is not None and s.vincente == k})
            apre = s is not None and s.gare and (dettagli is None or chiave in dettagli)
            incontri.append({"chiave": chiave if apre else None, "posti": posti, "utente": car.numero in coppia,
                             "finito": s is not None and s.vincente is not None})
            vincenti.append(s.vincente if s is not None else None)
        esito.append(incontri)
        passate = vincenti
    return {"nomi": list(nomi), "turni": esito, "secche": dettagli is not None}


def girone_coppa(car):
    """DEC126, LEG274: la classifica della coppa con le sue giornate: quante passano, le righe (vinte, perse e differenza
    punti, a partita se le squadre sono dispari, perché allora non tutte giocano lo stesso numero di gare), le partite
    dell'utente. None nelle stagioni cominciate prima."""
    L, st = car.lega, car.lega.stagione
    if not st.giornate_coppa:
        return None
    ordine, tabella = sg.tabella_coppa(L)
    dispari = len(ordine) % 2 == 1
    righe = []
    for posizione, k in enumerate(ordine, start=1):
        x = tabella[k]
        diff, gare = x["fatti"] - x["subiti"], x["vinte"] + x["perse"]
        righe.append({"posizione": posizione, "club": club(car, k), "vinte": x["vinte"], "perse": x["perse"],
                      "differenza": round(diff / max(1, gare), 1) if dispari else diff})
    return {"passano": sg.formato(L).squadre_coppa, "righe": righe, "a_partita": dispari,
            "finita": st.giornata >= st.giornate_coppa[-1], "giocate": sum(g <= st.giornata for g in st.giornate_coppa),
            "gare": [gara_calendario(car, g) for g in st.giornate_coppa]}


def final_eight(car):
    """La coppa: la classifica delle sue giornate (DEC126) e il tabellone della Final Eight (o Four) con le qualificate, i
    turni con i risultati, la vincitrice e l'MVP."""
    st = car.lega.stagione
    f = sg.formato(car.lega)
    if not car.lega.regole.coppa and not (st is not None and st.final_eight):   # LEG256: la lega l'ha tolta
        return {"attiva": False, "nome": f.coppa, "abolita": True}
    if st is None or not st.calendario:
        return {"attiva": False, "nome": f.coppa, "girone": None}
    if not st.classifica_meta:
        return {"attiva": False, "nome": f.coppa, "girone": girone_coppa(car)}
    ordine = sg.ordine_coppa(car.lega)
    t = st.tabellone_final_eight or cal.apri_final_eight(ordine)   # lettura: non lo salva
    turni = [[vista_serie(car, s, f"f{i}-{s.alta}-{s.bassa}", [f"f{i}-{r.casa}-{r.ospite}" for r in s.gare])
              for s in turno] for i, turno in enumerate(t.turni, start=1)]
    mvp = st.premi.get("mvp_final_eight") if st.premi else None
    return {"attiva": True, "nome": f.coppa, "girone": girone_coppa(car),
            "qualificate": [club(car, k) for k in ordine[:f.squadre_coppa]],
            "nomi": list(t.nomi), "turni": turni, "vincente": club(car, t.vincente) if t.finito else None,
            "bracket": bracket(car, t.nomi, t.turni, [[(k, ordine[k - 1]) for k in coppia]
                                                      for coppia in f.accoppiamenti_coppa], "f", st.dettagli),
            "mvp": giocatore_premio(car, mvp)}


def playoff(car):
    """Play-in e tabellone dei playoff, con le serie gara per gara e il campione."""
    st = car.lega.stagione
    if st is None or not st.classifica:
        return {"attivo": False}
    p = st.tabellone_play_in
    play_in = []
    for k, s in enumerate(p.gare if p is not None else [], start=1):
        chiave = f"i{k}-{s.alta}-{s.bassa}"
        play_in.append(vista_serie(car, s, chiave, [chiave]))
    t = st.tabellone_playoff
    turni = []
    if t is not None:
        for turno in t.turni:
            righe = []
            for s in turno:
                chiave = sg.chiave_serie(t, s)
                righe.append(vista_serie(car, s, chiave, [f"{chiave}-{i}" for i in range(1, len(s.gare) + 1)]))
            turni.append(righe)
    f = sg.formato(car.lega)
    # le teste di serie, con None per i posti che il play-in non ha ancora dato; con le conference (LEG259) prima quelle
    # dell'Est e poi quelle dell'Ovest
    ordine = p.ordine if p is not None else sg.ordine_playoff(car.lega)
    teste = cal.teste_di_serie(ordine, *((p.settima, p.ottava) if p is not None else (None, None)), f)
    primi = []
    for gruppo in teste:
        for a, b in f.accoppiamenti:
            alta, bassa = gruppo[a - 1], gruppo[b - 1]
            if f.scelta:                # LEG258: di fronte c'è chi ha scelto, se si sa già
                bassa = st.avversari.get(alta) if t is not None else None
                b = gruppo.index(bassa) + 1 if bassa is not None else None
            primi.append([(a, alta), (b, bassa)])
    gruppi = f.gruppi(ordine)
    return {"attivo": True, "teste": [club(car, k) for g in gruppi for k in g[:f.play_in]],
            "gruppi": [{"nome": nome, "teste": [club(car, k) for k in g[:f.play_in]]}
                       for nome, g in zip((cal.EST, cal.OVEST), gruppi)] if f.conference else [],
            "vittorie": list(f.vittorie), "scelta": f.scelta,
            "scegli": [avversario_possibile(car, k) for k in sg.scelta_avversario(car.lega)],
            "torneo": torneo(car),
            "bracket": bracket(car, f.turni, t.turni if t is not None else [], primi, "p"),
            "squadre": f.squadre_playoff, "dirette": f.dirette, "con_play_in": f.con_play_in,
            "play_in": play_in, "nomi": list(f.turni), "turni": turni, "campione": club(car, st.campione),
            "mvp_finali": giocatore_premio(car, st.premi.get("mvp_finali") if st.premi else None)}


def avversario_possibile(car, k):
    """LEG258: un avversario che l'utente può scegliere: club, posto in classifica, vinte e perse, e le vittorie tue contro
    di lui in regular season."""
    st, n = car.lega.stagione, car.numero
    vinte = st.record[k][0]
    contro = [r.vincente == n for r in st.risultati if {r.casa, r.ospite} == {n, k}]
    return {"club": club(car, k), "posizione": st.classifica.index(k) + 1, "vinte": vinte,
            "perse": sg.giocate(car.lega, k) - vinte, "contro": [sum(contro), len(contro) - sum(contro)]}


NOME_TORNEO = "Torneo per la prima scelta"


def torneo(car):
    """LEG261: il torneo per la prima scelta: i turni giocati, il prossimo, chi passa il turno e, alla fine, i club con le
    prime scelte. None se la lega non l'ha votato o se i playoff non sono cominciati."""
    st = car.lega.stagione
    t = st.torneo if st is not None else None
    if t is None:
        return None
    turni = []
    for i, turno in enumerate(t.turni, start=1):
        turni.append([vista_serie(car, s, f"t{i}-{s.alta}-{s.bassa}", [f"t{i}-{s.alta}-{s.bassa}"]) for s in turno])
    return {"nome": NOME_TORNEO, "squadre": [club(car, k) for k in t.ordine], "turni": turni, "finito": t.finito,
            "prossime": [{"turno": nome, "casa": club(car, a), "ospite": club(car, b),
                          "utente": car.numero in (a, b)} for nome, a, b in t.prossime],
            "riposano": [club(car, k) for k in t.riposano], "scelte": [club(car, k) for k in t.scelte]}


def serie(car, chiave):
    """Una serie dei playoff, dalla chiave p<turno>-<alta>-<bassa>."""
    st = car.lega.stagione
    t = st.tabellone_playoff if st is not None else None
    try:
        testa, alta, bassa = chiave.split("-")
        turno, alta, bassa = int(testa[1:]), int(alta), int(bassa)
    except (AttributeError, ValueError):
        raise ValueError(f"Chiave della serie non valida: {chiave}") from None
    if t is None or not testa.startswith("p") or not 1 <= turno <= len(t.turni):
        raise ValueError("Serie non trovata")
    s = next((s for s in t.turni[turno - 1] if (s.alta, s.bassa) == (alta, bassa)), None)
    if s is None:
        raise ValueError("Serie non trovata")
    return vista_serie(car, s, chiave, [f"{chiave}-{i}" for i in range(1, len(s.gare) + 1)])


# ---------------------------------------------------------------- All-Star Game (DEC76)

def periodo_premio(tipo, voce, giornate):
    """LEG178: il periodo di un premio a parole: «ottobre e novembre», «5–11 gennaio», «29 dicembre – 4 gennaio»."""
    dal, al = (cal.data_giornata(voce[k], giornate) for k in ("dal", "al"))
    if tipo == asg.MESE:
        nomi = [cal.MESI[m - 1] for m in dict.fromkeys((dal.month, al.month))]
        return " e ".join(nomi)
    dal, al = dal - timedelta(days=dal.weekday()), al + timedelta(days=6 - al.weekday())
    if dal.month == al.month:
        return f"{dal.day}–{al.day} {cal.MESI[al.month - 1]}"
    return f"{dal.day} {cal.MESI[dal.month - 1]} – {al.day} {cal.MESI[al.month - 1]}"


# ---------------------------------------------------------------- graduatorie degli esperti (DEC127, DEC128)

def quando_esce(car, uscita):
    """Il momento di un'uscita a parole: «prima della stagione», «fine novembre», «fine regular season», «dopo la
    lotteria»."""
    giornate = len(car.lega.stagione.calendario)
    if uscita.get("uscita") == "lotteria":
        return "dopo la lotteria"
    if not uscita["giornata"]:
        return "prima della stagione"
    if uscita["giornata"] >= giornate:
        return "fine regular season"
    return f"fine {cal.MESI[cal.data_giornata(uscita['giornata'], giornate).month - 1]}"


def ultime_uscite(car, tipo):
    """L'ultima uscita di una graduatoria e quella prima (None se non ci sono)."""
    st = car.lega.stagione
    fatte = st.graduatorie.get(tipo, []) if st is not None else []
    return (fatte[-1] if fatte else None), (fatte[-2] if len(fatte) > 1 else None)


def posti_di(ordine):
    return {k: i for i, k in enumerate(ordine, start=1)}


def classifica_forza(car):
    """DEC127, LEG275: le squadre dalla più forte secondo gli esperti, con il posto dell'uscita prima, le vittorie di quel
    momento e i due giocatori più quotati."""
    ultima, prima = ultime_uscite(car, gd.FORZA)
    if ultima is None:
        return {"righe": [], "quando": None}
    L, prima = car.lega, posti_di(prima["ordine"]) if prima else {}
    conto = {k: [0, 0] for k in ultima["ordine"]}
    for r in L.stagione.risultati:
        if r.giornata <= ultima["giornata"]:
            conto[r.vincente][0] += 1
            conto[r.ospite if r.vincente == r.casa else r.casa][1] += 1
    righe = []
    for posizione, k in enumerate(ultima["ordine"], start=1):
        stelle = sorted(L.per_numero[k].rosa, key=lambda g: (-cn.pubblico(g), g.id))[:2]
        righe.append({"posizione": posizione, "prima": prima.get(k), "club": club(car, k), "vinte": conto[k][0],
                      "perse": conto[k][1], "stelle": [g.nome for g in stelle]})
    return {"righe": righe, "quando": quando_esce(car, ultima), "giornata": ultima["giornata"]}


def posto_esperti(car):
    """DEC127: il posto dell'utente nell'ultima classifica di forza, per l'Ufficio."""
    ultima, _ = ultime_uscite(car, gd.FORZA)
    return ultima["ordine"].index(car.numero) + 1 if ultima and car.numero in ultima["ordine"] else None


def corsa_mvp(car):
    """DEC127, LEG276: i primi 10 per l'MVP all'ultima uscita, con le cifre e il posto di quella prima (None: è entrato
    adesso)."""
    ultima, prima = ultime_uscite(car, gd.MVP)
    if ultima is None:
        return {"righe": [], "quando": None}
    posti = posti_di(v["id"] for v in prima["voci"]) if prima else {}
    return {"quando": quando_esce(car, ultima), "prima_uscita": prima is None, "righe": [
        {**giocatore_premio(car, v["id"], v["club"]), "colori": club(car, v["club"]), "posizione": n, "cifre": v["cifre"],
         "squadra": [v["vinte"], v["perse"]], "prima": posti.get(v["id"])} for n, v in enumerate(ultima["voci"], start=1)]}


def mock_draft(car):
    """DEC128, LEG277: ogni scelta del prossimo draft con il giovane che gli esperti si aspettano, la stima dell'utente, il
    numero che aveva nell'uscita prima e, dal draft in poi, chi è stato preso davvero. indovinate: le scelte azzeccate."""
    L, st = car.lega, car.lega.stagione
    ultima, prima = ultime_uscite(car, gd.MOCK)
    if ultima is None:
        return {"scelte": [], "quando": None}
    posti = posti_di(x[3] for x in prima["scelte"]) if prima else {}
    fatte = st.draft.fatte if st.draft is not None else []
    presi = {x[3]: (n, x[2]) for n, x in enumerate(fatte, start=1) if x[3] is not None}
    righe = []
    for n, (giro, origine, chi, gid) in enumerate(ultima["scelte"], start=1):
        g = L.giocatori[gid]
        r = {"numero": n, "giro": giro, "club": club(car, chi), "origine": club(car, origine) if origine != chi else None,
             "giocatore": {"id": gid, "nome": g.nome, "pos": g.posizione, "eta": g.eta, "stima": round(stima(car, g)[0])},
             "prima": posti.get(gid)}
        if gid in presi:
            r["vera"] = {"numero": presi[gid][0], "club": club(car, presi[gid][1])}
        righe.append(r)
    return {"scelte": righe, "quando": quando_esce(car, ultima), "prima_uscita": prima is None, "fatte": len(fatte),
            "indovinate": sum(1 for r in righe if r.get("vera") and (r["vera"]["numero"], r["vera"]["club"]["numero"])
                              == (r["numero"], r["club"]["numero"]))}


def premi_in_corso(car):
    """DEC76, DEC135: i premi che si danno durante la stagione: gli All-Star (con chi è entrato al posto degli
    infortunati), l'MVP dell'All-Star Game e chi ha vinto le gare del weekend, i giocatori del mese (con le conference uno
    per ognuna, e quale: LEG311) e della settimana, con il club di quel momento e le cifre."""
    st = car.lega.stagione
    esito, a = {}, st.all_star
    if a is not None:
        esito["all_star"] = [giocatore_premio(car, i, a.club[i]) for i in (*a.convocati, *a.sostituti.values())]
        if a.mvp is not None:
            esito["mvp_all_star"] = mvp_all_star(car, a)
        esito.update({x["premio"]: x["premiato"] for x in vincitori_weekend(car, a)})
    for tipo in (asg.MESE, asg.SETTIMANA):
        voci = st.premi_periodi.get(tipo)
        if voci:
            esito[tipo] = [{**giocatore_premio(car, v["id"], v["club"]), "cifre": v["cifre"],
                            "quando": periodo_premio(tipo, v, len(st.calendario)), "conference": v.get("conference"),
                            "squadra": [v["vinte"], v["perse"]]} for v in voci]
    return esito


def vincitori_weekend(car, a):
    """DEC135: l'MVP della partita dei giovani e chi ha vinto le gare: [{premio, premiato}]; vuoto se non si è giocato."""
    w = a.weekend or {"giovani": None, "gare": []}
    esito = [{"premio": "mvp_giovani", "premiato": mvp_all_star(car, w["giovani"])}] if w["giovani"] is not None else []
    for x in w["gare"]:
        r = x["righe"][0]
        esito.append({"premio": x["tipo"], "premiato": {**giocatore_premio(car, r["id"], r["club"]),
                                                       "cifre": {"finale": r["turni"][wk.FINALE]["punti"]}}})
    return esito


def mvp_all_star(car, a):
    riga = next(r for t in a.gara["tabellino"] for r in t if r[0] == a.mvp)
    x = dict(zip(sg.VOCI_TABELLINO, riga[2:]))
    return {**giocatore_premio(car, a.mvp, a.club[a.mvp]), "cifre": sts.cifre_premio({**x, "partite": 1})}


def squadre_all_star(car, a):
    """LEG177: le due squadre come club da mostrare: nome del capitano, sigla e colori."""
    esito = []
    for lato, nome in enumerate(asg.nomi_squadre(a, car.lega.giocatori)):
        sigla = semplice(asg.cognome(car.lega.giocatori[a.capitani[lato]].nome)).replace("'", "")[:3].upper()
        esito.append({"numero": None, "nome": nome, "colori": COLORI_ALL_STAR[lato], "sigla": sigla})
    if esito[0]["sigla"] == esito[1]["sigla"]:
        for lato, x in enumerate(esito):
            x["sigla"] = x["sigla"][:2] + str(lato + 1)
    return esito


def stella(car, a, i):
    g = car.lega.giocatori[i]
    return {"id": i, "nome": g.nome, "pos": g.posizione, "ruolo": g.ruolo, "club": club(car, a.club[i]),
            "titolare": i in a.titolari, "capitano": i in a.capitani,
            "squadra": next((k for k, squadra in enumerate(a.squadre) if i in squadra), None),
            "utente": a.club[i] == car.numero}


def partita_stelle(car, a, chiave):
    """Una partita del weekend giocata: le due squadre con il tecnico, il risultato (si apre con la chiave) e l'MVP."""
    squadre = squadre_all_star(car, a)
    return {"squadre": [{"club": s, "tecnico": {"nome": t, "club": club(car, k)},
                         "giocatori": [stella(car, a, i) for i in ids]}
                        for s, (t, k), ids in zip(squadre, a.tecnici, a.squadre)],
            "gara": {"chiave": chiave, "casa": squadre[0], "ospite": squadre[1], "punti": list(a.gara["punti"]),
                     "supplementari": a.gara["supplementari"], "dettaglio": True},
            "mvp": mvp_all_star(car, a)}


def gara_weekend(car, x):
    """LEG290: una gara del sabato: chi ha partecipato, dal primo all'ultimo, con i punti (o i secondi) di ogni turno e i
    voti delle schiacciate; il terzo turno e i seguenti sono spareggi."""
    righe = []
    for r in x["righe"]:
        g = car.lega.giocatori[r["id"]]
        righe.append({"id": g.id, "nome": g.nome, "pos": g.posizione, "club": club(car, r["club"]),
                      "utente": r["club"] == car.numero, "turni": r["turni"]})
    return {"tipo": x["tipo"], "nome": NOMI_PREMI[x["tipo"]], "righe": righe}


def all_star(car):
    """DEC76, DEC135: l'All-Star Weekend della stagione in corso: il programma; i 24 convocati (titolare, capitano,
    infortunato, chi lo sostituisce, squadra); poi le due squadre con il tecnico, il risultato (si apre con partita «a1») e
    l'MVP, la partita dei giovani (partita «a2», None se non si è giocata) e le gare del sabato."""
    st = car.lega.stagione
    a = st.all_star if st is not None else None
    esito = {"attivo": a is not None, "data": cal.DATA_ALL_STAR.isoformat(),
             "programma": [{"data": d.isoformat(), "nome": nome} for d, nome in PROGRAMMA_WEEKEND]}
    if a is None:
        return esito
    convocati = []
    for i in a.convocati:
        nuovo = a.sostituti.get(i)
        convocati.append({**stella(car, a, i),
                          "fuori": nuovo is not None or a.gara is None and car.lega.giocatori[i].salute.fuori > 0,
                          "sostituto": stella(car, a, nuovo) if nuovo else None})
    esito.update(convocati=convocati, gara=None, squadre=[], mvp=None, giovani=None, gare=[])
    if a.gara is not None:
        esito.update(partita_stelle(car, a, CHIAVE_ALL_STAR))
    if a.weekend:
        giovani = a.weekend["giovani"]
        esito["giovani"] = partita_stelle(car, giovani, CHIAVE_GIOVANI) if giovani is not None else None
        esito["gare"] = [gara_weekend(car, x) for x in a.weekend["gare"]]
    return esito


def all_star_breve(car):
    """DEC76: per l'Ufficio: i convocati del club dell'utente, i capitani e, giocata la partita, risultato, MVP e chi ha
    vinto le gare del weekend (DEC135)."""
    d = all_star(car)
    if not d["attivo"]:
        return None
    tutti = d["convocati"] + [x["sostituto"] for x in d["convocati"] if x["sostituto"]]
    a = car.lega.stagione.all_star
    capitani = a.capitani or [x["id"] for x in d["convocati"][:2]]
    return {"data": d["data"], "miei": [x for x in tutti if x["utente"]], "gara": d["gara"], "mvp": d["mvp"],
            "weekend": vincitori_weekend(car, a),
            "capitani": [next(x for x in tutti if x["id"] == i) for i in capitani]}


def titolo_gara(chiave, f, t=None):
    """Il titolo di una gara dalla sua chiave; t: il torneo per la prima scelta, se c'è."""
    if chiave in (CHIAVE_ALL_STAR, CHIAVE_GIOVANI):
        return "All-Star Game" if chiave == CHIAVE_ALL_STAR else "Partita dei giovani"
    testa = chiave.split("-")
    k = int(testa[0][1:])
    if chiave.startswith("r"):
        return f"Giornata {k}"
    if chiave.startswith("f"):
        return f"{f.coppa} · {f.turni_coppa[k - 1]}"
    if chiave.startswith("t"):
        a, b = int(testa[1]), int(testa[2])
        nome = next((s.turno for s in (t.turni[k - 1] if t is not None else ()) if {s.alta, s.bassa} == {a, b}), "")
        return f"{NOME_TORNEO} · {nome}" if nome else NOME_TORNEO
    if chiave.startswith("i"):
        return f"{cal.PLAYIN_NOME} · {f.turni_play_in[k - 1]}"
    return f"{cal.PLAYOFF_NOME} · {f.turni[k - 1]} · gara {testa[3]}"


def stelle_in_campo(st, chiave):
    """L'AllStar della partita con questa chiave: quella delle stelle o quella dei giovani."""
    a = st.all_star if st is not None and chiave in (CHIAVE_ALL_STAR, CHIAVE_GIOVANI) else None
    return a.weekend["giovani"] if a is not None and chiave == CHIAVE_GIOVANI and a.weekend else \
        a if chiave == CHIAVE_ALL_STAR else None


def partita(car, chiave):
    """Il dettaglio di una gara: punteggio con i parziali, statistiche di squadra, tabellino per giocatore (MIN, PT,
    TIRI da due e da tre insieme, 3P, TL, RO, RIM, AST, REC, STO, PP, FAL, +/−, VAL), andamento del punteggio e
    cronaca, se tenuti (DEC32), e la fine di ogni periodo in secondi giocati (per il grafico dell'andamento). Con la
    chiave «a1» l'All-Star Game (DEC76), con «a2» la partita dei giovani (DEC135): le squadre sono dei capitani e ogni
    giocatore ha la sigla del suo club."""
    L = car.lega
    st = L.stagione
    a = stelle_in_campo(st, chiave)
    estiva = partita_summer(car, chiave)
    if a is not None and a.gara is not None:
        d, in_campo = {"competizione": "all_star", **a.gara}, squadre_all_star(car, a)
    elif estiva is not None:
        d, in_campo = estiva["dettaglio"], [club(car, estiva["casa"]), club(car, estiva["ospite"])]
        a = None
    else:
        d = st.dettagli.get(chiave) if st is not None else None
        if d is None:
            raise ValueError("Dettaglio della partita non disponibile")
        a, in_campo = None, [club(car, d["casa"]), club(car, d["ospite"])]
    squadre, (righe, somme) = [], sg.tabellini(d)
    for lato, il_club in enumerate(in_campo):
        giocatori = []
        for gid, titolare, *voci, infortunio, espulso in righe[lato]:
            x = dict(zip(sg.VOCI_TABELLINO, voci))
            g = L.giocatori.get(gid)
            giocatori.append({
                "id": gid, "nome": g.nome if g is not None else gid, "pos": g.posizione if g is not None else None,
                "titolare": titolare, "minuti": x["minuti"], "punti": x["punti"],
                "tiri": [x["t2f"] + x["t3f"], x["t2t"] + x["t3t"]],
                "3p": [x["t3f"], x["t3t"]], "tl": [x["tlf"], x["tlt"]],
                "rimbalzi": x["rimbalzi_offensivi"] + x["rimbalzi_difensivi"], "ro": x["rimbalzi_offensivi"],
                "assist": x["assist"], "recuperi": x["recuperi"], "stoppate": x["stoppate"],
                "palle_perse": x["palle_perse"], "falli": x["falli"], "piu_meno": x["piu_meno"],
                "valutazione": x["valutazione"], "infortunio": infortunio, "espulso": espulso})
            if a is not None:
                giocatori[-1]["sigla"] = club(car, a.club[gid])["sigla"]
        livelli, piani = d.get("importanze"), d.get("piani")   # DEC74, DEC96: non ci sono nelle gare di prima
        squadre.append({"club": il_club, "giocatori": giocatori,
                        "importanza": livelli[lato] if livelli else None,
                        "piano": piano_giocato(car, piani[lato]) if piani else None,
                        "statistiche": dict(zip(pt.VOCI_SQUADRA, somme[lato]))})
    cronaca = d["cronaca"]
    periodi = [60 * c.MINUTI_QUARTO * (i + 1) for i in range(c.QUARTI)]
    for _ in range(d["supplementari"]):
        periodi.append(periodi[-1] + 60 * c.MINUTI_SUPPLEMENTARE)
    titolo = (titolo_gara(chiave, sg.formato(L), L.stagione.torneo) if estiva is None
              else f"Summer League · {nome_turno_summer(estiva['turno'], estiva['giornata'])}")
    return {"chiave": chiave, "titolo": titolo, "competizione": d.get("competizione", sm.SUMMER),
            "periodi": periodi,
            "punti": list(d["punti"]), "parziali": [list(p) for p in d["parziali"]],
            "supplementari": d["supplementari"], "squadre": squadre,
            "andamento": [list(x) for x in d["andamento"]] if d["andamento"] is not None else None,
            "cronaca": [{"periodo": p, "tempo": t, "lato": lato, "tipo": tipo, "testo": testo}
                        for p, t, lato, tipo, testo in cronaca] if cronaca is not None else None}


def piano_giocato(car, x):
    """DEC96: il piano di una squadra in una gara giocata: la stella da fermare, chi la marcava, il raddoppio e
    l'avversario lasciato libero."""
    stella, marcatore, raddoppio, lasciato = x
    return {"stella": nome_breve(car, stella),
            **descrivi_piano(car, cm.Piano(marcatore, raddoppio, lasciato or cm.NESSUNO))}


def leader_percentuale(statistica, stat):
    """LEG185: [(valore, id, segnati, tentati)] di chi ha segnato abbastanza: il minimo cresce con le gare della sua
    squadra. Per la TS% il minimo è quello del tiro."""
    voci, tentati, minimo = PERCENTUALI[statistica]
    esito = []
    for gid, x in stat.giocatori.items():
        f, t = sum(x[k] for k in voci), sum(x[k] for k in tentati)
        if not t or f < minimo * stat.squadre[x["squadra"]]["giocate"]:
            continue
        v = x["punti"] / (2 * (t + PESO_LIBERI * x["tlt"])) if statistica == "ts" else f / t
        esito.append((round(100.0 * v, 1), gid, f, t))
    return sorted(esito, key=lambda r: (-r[0], -r[3], r[1]))


def leader(car, statistica="punti", competizione="regular", ordine="media"):
    """I 15 migliori per una voce. Medie a partita (punti, rimbalzi, assist, recuperi, stoppate, valutazione, triple),
    tra chi ha giocato almeno il 60% delle gare della sua squadra nella competizione; percentuali di tiro, da tre, ai
    liberi e TS% tra chi ha segnato abbastanza (LEG185); quante doppie doppie e triple doppie (DEC81). Le voci con una
    media si possono ordinare anche per totale, senza un minimo di gare (DEC109)."""
    if statistica not in VOCI_CLASSIFICHE:
        raise ValueError(f"Statistica sconosciuta: {statistica}")
    if competizione not in COMPETIZIONI:
        raise ValueError(f"Competizione sconosciuta: {competizione}")
    if ordine not in ORDINI_LEADER:
        raise ValueError(f"Ordine sconosciuto: {ordine}")
    stat = statistiche(car, COMPETIZIONI[competizione])
    righe = []
    tipo = "percentuale" if statistica in PERCENTUALI else "conteggio" if statistica in sts.CONTEGGI else "media"

    def riga(gid, valore, totale, **altro):
        x = stat.giocatori[gid]
        return {"id": gid, "nome": car.lega.giocatori[gid].nome, "club": club(car, x["squadra"]),
                "partite": x["partite"], "valore": valore, "totale": totale, **altro}
    if stat is not None and tipo == "percentuale":
        righe = [riga(gid, v, f, tentati=t) for v, gid, f, t in leader_percentuale(statistica, stat)[:LEADER]]
    elif stat is not None and tipo == "conteggio":
        conti = sorted(((x.get(statistica, 0), gid) for gid, x in stat.giocatori.items() if x.get(statistica, 0)),
                       key=lambda t: (-t[0], t[1]))
        righe = [riga(gid, v, v) for v, gid in conti[:LEADER]]
    elif stat is not None:
        voci = VOCI_LEADER.get(statistica, ("t3f",))
        tutti = [(per_partita(x, voci), gid, sum(x[k] for k in voci), x) for gid, x in stat.giocatori.items()]
        if ordine == "totale":
            tutti = sorted((t for t in tutti if t[2] > 0), key=lambda t: (-t[2], -t[0], t[1]))
        else:
            tutti = sorted((t for t in tutti if t[3]["partite"]
                            >= sg.quota_premi(car.lega) * stat.squadre[t[3]["squadra"]]["giocate"]), key=lambda t: (-t[0], t[1]))
        righe = [riga(gid, v, round(totale)) for v, gid, totale, _ in tutti[:LEADER]]
    return {"statistica": statistica, "tipo": tipo, "competizione": competizione, "ordine": ordine, "righe": righe}


def righe_club(stat, numero_club):
    """Le somme di chi ha giocato per un club in una competizione, solo con quel club: {id: voci} (DEC120)."""
    esito = {}
    for gid, x in stat.giocatori.items():
        if gid in stat.cambi:
            for n, t in sts.tratti(stat, gid):
                if n == numero_club and t["partite"]:   # può tornare dove era già stato
                    y = esito.get(gid)
                    esito[gid] = {k: v + y[k] for k, v in t.items()} if y else t
        elif x["squadra"] == numero_club:
            esito[gid] = x
    return esito


def statistiche_giocatori(car, club=None, competizione="regular"):
    """DEC154, LEG318: tutti i giocatori di un club (dell'utente se manca; 0 = tutta la lega) con le loro statistiche
    della stagione, e per ogni voce i primi tre («migliori»). Di un club contano le partite giocate con quel club, anche
    di chi poi è andato via («ora»: dove sta, None se è senza un club). I migliori sono scelti come nei leader della
    lega: le medie tra chi ha giocato abbastanza partite della squadra (LEG260), le percentuali tra chi ha segnato
    abbastanza (LEG185)."""
    if competizione not in COMPETIZIONI:
        raise ValueError(f"Competizione sconosciuta: {competizione}")
    L = car.lega
    scelto = car.numero if club is None else numero(club, "Club")
    if scelto and scelto not in L.per_numero:
        raise ValueError("Club sconosciuto")
    esito = {"club": car.club(L.per_numero[scelto]) if scelto else None, "competizione": competizione, "righe": [],
             "migliori": {}}
    stat = statistiche(car, COMPETIZIONI[competizione])
    if stat is None:
        return esito
    if scelto:
        gruppi = {scelto: righe_club(stat, scelto)}
    else:
        gruppi = {}
        for gid, x in stat.giocatori.items():
            gruppi.setdefault(x["squadra"], {})[gid] = x
    candidati = {k: [] for k in VOCI_MIGLIORI}
    for n, voci in gruppi.items():
        uso, giocate = uso_squadra(voci.values()), stat.squadre[n]["giocate"] if n in stat.squadre else 0
        for gid, x in voci.items():
            riga = riga_statistiche(x, uso)
            if riga is None:
                continue
            g = L.giocatori[gid]
            d = {"id": gid, "nome": g.nome, "pos": g.posizione, "eta": g.eta, "club": car.club(L.per_numero[n]), **riga}
            if scelto and g.squadra != scelto:
                d["ora"] = car.nome(g.squadra) if g.squadra is not None else None
            esito["righe"].append(d)
            for k, (valore, conta) in VOCI_MIGLIORI.items():
                if conta(x, giocate, L) and (v := valore(riga)) is not None:
                    candidati[k].append((v, x["minuti"], d))
    esito["righe"].sort(key=lambda d: (-d["punti"], -d["minuti"], d["id"]))
    for k, righe in candidati.items():
        righe.sort(key=lambda t: (-t[0], -t[1], t[2]["id"]))
        esito["migliori"][k] = [{"id": d["id"], "nome": d["nome"], "club": d["club"], "valore": v}
                                for v, _, d in righe[:MIGLIORI]]
    return esito


def _abbastanza_gare(x, giocate, lega):
    return x["partite"] >= sg.quota_premi(lega) * giocate


def _abbastanza_segnati(k):
    voci, _, minimo = PERCENTUALI[k]
    return lambda x, giocate, lega: sum(x[v] for v in voci) >= max(1, minimo * giocate)


MIGLIORI = 3                  # LEG318: quanti per ogni voce
# LEG318: voce → (il valore nella riga, chi conta)
VOCI_MIGLIORI = {
    **{k: (operator.itemgetter(k), _abbastanza_gare) for k in (
        "punti", "rimbalzi", "assist", "recuperi", "stoppate", "valutazione", "minuti", "rimbalzi_offensivi",
        "rimbalzi_difensivi", "falli_subiti", "piu_meno", "usg")},
    "triple": (lambda r: r["tre"][0], _abbastanza_gare),
    **{k: (operator.itemgetter(k), _abbastanza_segnati(k)) for k in PERCENTUALI},
    "efg": (operator.itemgetter("efg"), _abbastanza_segnati("tiri_pct")),
    **{k: (operator.itemgetter(k), lambda x, giocate, lega, k=k: x.get(k, 0) > 0) for k in sts.CONTEGGI},
}


def statistiche_squadre(car, competizione="regular"):
    """DEC81, LEG186: le statistiche di squadra: rating offensivo e difensivo (punti segnati e subiti ogni 100
    possessi), la differenza, il ritmo (possessi ogni 48 minuti), percentuali e medie a partita; e le medie della
    lega. Solo con il motore e dalle gare giocate da quando si contano i possessi."""
    if competizione not in COMPETIZIONI:
        raise ValueError(f"Competizione sconosciuta: {competizione}")
    stat = statistiche(car, COMPETIZIONI[competizione])
    dati = {k: s["rating"] for k, s in stat.squadre.items() if s.get("rating")} if stat is not None else {}

    def cifre(r):
        tiri, segnati = r["t2t"] + r["t3t"], r["t2f"] + r["t3f"]
        off, dif = 100.0 * r["punti"] / r["possessi"], 100.0 * r["subiti"] / r["possessi_subiti"]
        return {"offensivo": round(off, 1), "difensivo": round(dif, 1), "netto": round(off - dif, 1),
                "ritmo": round(c.MINUTI_PARTITA * (r["possessi"] + r["possessi_subiti"]) / 2 / r["minuti"], 1),
                "punti": round(r["punti"] / r["gare"], 1), "subiti": round(r["subiti"] / r["gare"], 1),
                "tiri_pct": round(100.0 * segnati / max(1, tiri), 1),
                "3p": round(100.0 * r["t3f"] / max(1, r["t3t"]), 1), "tl": round(100.0 * r["tlf"] / max(1, r["tlt"]), 1),
                "efg": round(100.0 * (segnati + 0.5 * r["t3f"]) / max(1, tiri), 1),
                "rimbalzi": round((r["rimbalzi_offensivi"] + r["rimbalzi_difensivi"]) / r["gare"], 1),
                "assist": round(r["assist"] / r["gare"], 1), "palle_perse": round(r["palle_perse"] / r["gare"], 1)}
    righe = [{"club": club(car, k), "partite": r["gare"], **cifre(r)} for k, r in dati.items()]
    righe.sort(key=lambda r: (-r["netto"], r["club"]["numero"]))
    lega = cifre({v: sum(r[v] for r in dati.values()) for v in next(iter(dati.values()))}) if dati else None
    return {"competizione": competizione, "righe": righe, "lega": lega}


# ---------------------------------------------------------------- grafici (DEC133)

# le voci di squadra messe accanto a quelle degli altri club; falso: è meglio averne meno
VOCI_CONFRONTO = (("offensivo", True), ("difensivo", False), ("efg", True), ("3p", True), ("tl", True), ("rimbalzi", True),
                  ("assist", True), ("palle_perse", False))
MARCATORI_GRAFICO = 10
PARTITE_GRAFICO = 20


def posti_per_giornata(car):
    """DEC133: numero → il posto in classifica dopo ogni giornata giocata, con lo stesso ordine della classifica
    provvisoria (percentuale di vittorie, poi differenza punti)."""
    st = car.lega.stagione
    conti = {k: [0, 0, 0] for k in st.record}            # vinte, giocate, differenza
    posti = {k: [] for k in st.record}
    per_giornata = [[] for _ in range(st.giornata)]
    for r in st.risultati:
        per_giornata[r.giornata - 1].append(r)
    for gare in per_giornata:
        for r in gare:
            d = r.punti_casa - r.punti_ospite
            for k, x in ((r.casa, d), (r.ospite, -d)):
                conti[k][0] += x > 0
                conti[k][1] += 1
                conti[k][2] += x
        for i, k in enumerate(sorted(conti, key=lambda k: (-conti[k][0] / max(1, conti[k][1]), -conti[k][2], k)), start=1):
            posti[k].append(i)
    return posti


def grafici(car):
    """DEC133: i dati dei grafici delle statistiche nella regular season: le partite dell'utente con lo scarto, il posto in
    classifica di ogni club dopo ogni giornata, le voci di squadra contro la lega, attacco e difesa dei club, i marcatori
    della rosa e il posto dell'utente nelle stagioni finite."""
    L, st, n = car.lega, car.lega.stagione, car.numero
    storia_ = [{"stagione": x["stagione"], "posizione": x["utente"]["posizione"], "campione": x["campione"] == x["utente"]["club"]}
               for x in car.storia if x.get("utente")]
    vuoti = {"partite": [], "posti": [], "voci": [], "squadre": [], "lega": None, "marcatori": [], "stagioni": storia_}
    if st is None or not st.giornata:
        return vuoti
    partite = [gara_calendario(car, r.giornata, {(r.giornata, r.casa, r.ospite): r}, {}) for r in st.risultati
               if n in (r.casa, r.ospite)]
    q = statistiche_squadre(car)
    mia = next((r for r in q["righe"] if r["club"]["numero"] == n), None)
    voci = []
    for voce, alto in VOCI_CONFRONTO if mia else ():
        valori = [r[voce] for r in q["righe"]]
        meglio = sum(v > mia[voce] if alto else v < mia[voce] for v in valori)
        voci.append({"voce": voce, "alto": alto, "valore": mia[voce], "media": q["lega"][voce], "minimo": min(valori),
                     "massimo": max(valori), "posto": meglio + 1, "club": len(valori)})
    stat = statistiche(car)
    marcatori = sorted(((per_partita(x, ("punti",)), gid, x["partite"]) for g in car.u.rosa
                        if (x := stat.giocatori.get(gid := g.id)) and x["partite"]), key=lambda t: (-t[0], t[1])) if stat else []
    return {**vuoti, "partite": partite,
            "posti": [{"club": club(car, k), "posti": v} for k, v in posti_per_giornata(car).items()],
            "voci": voci, "squadre": [{k: r[k] for k in ("club", "offensivo", "difensivo", "netto")} for r in q["righe"]],
            "lega": {k: q["lega"][k] for k in ("offensivo", "difensivo")} if q["lega"] else None,
            "marcatori": [{"id": gid, "nome": L.giocatori[gid].nome, "punti": v, "partite": p}
                          for v, gid, p in marcatori[:MARCATORI_GRAFICO]]}


def ultime_partite(car, gid):
    """DEC133, DEC155: le ultime partite di un giocatore nella stagione, con il club di allora: punti, minuti e valutazione,
    dalla più vecchia."""
    st = car.lega.stagione
    if st is None:
        return []
    club_suoi = {car.lega.giocatori[gid].squadra}
    for stat in st.statistiche.values():
        if gid in stat.giocatori:
            club_suoi |= {stat.giocatori[gid]["squadra"], *(n for n, _ in stat.cambi.get(gid, ()))}
    esito = []
    for chiave, d in reversed(st.dettagli.items()):
        if len(esito) == PARTITE_GRAFICO:
            break
        if not club_suoi & {d["casa"], d["ospite"]}:
            continue
        righe = sg.tabellini(d)[0]
        lato, riga = next(((i, r) for i in (0, 1) for r in righe[i] if r[0] == gid), (0, None))
        if riga is None or not riga[2]:
            continue
        x = dict(zip(sg.VOCI_TABELLINO, riga[2:]))
        esito.append({"chiave": chiave, "avversario": club(car, d["ospite"] if lato == 0 else d["casa"]),
                      "vinta": d["punti"][lato] > d["punti"][1 - lato],
                      **{v: round(x[v]) for v in ("punti", "minuti", "valutazione", "assist")},
                      "rimbalzi": x["rimbalzi_offensivi"] + x["rimbalzi_difensivi"]})
    return esito[::-1]


def aree_del_ruolo(car, g):
    """DEC133: le aree medie dei giocatori della lega nella stessa posizione, come le stima l'utente."""
    altri = [x for s in car.lega.squadre for x in s.rosa if x.posizione == g.posizione]
    if not altri:
        return None
    somme = collections.Counter()
    for x in altri:
        somme.update(aree(x, stima(car, x)[0] - x.valore))
    return {a: round(v / len(altri)) for a, v in somme.items()}


# ---------------------------------------------------------------- premi, storia, notizie

def giocatore_premio(car, gid, numero_club=None):
    if not gid:
        return None
    g = car.lega.giocatori[gid]
    numero_club = numero_club if numero_club is not None else g.squadra
    return {"id": gid, "nome": g.nome, "numero": numero_club, "club": car.nome(numero_club)}


def mvp_competizione(car, competizione, numero):
    """DEC125: il migliore del club che ha vinto una competizione, con le sue cifre lì: lo stesso che a fine stagione
    ne sarà l'MVP."""
    stat = statistiche(car, competizione)
    gid = sts.mvp_squadra(stat, numero) if stat is not None else None
    return {**giocatore_premio(car, gid, numero), "cifre": sts.cifre_premio(stat.giocatori[gid])} if gid else None


def cifra_notizia(k, voce):
    """Nella notizia dei premi: i punti del miglior marcatore e la crescita del più migliorato."""
    x = voce.get("cifre") or {}
    virgola = lambda v: f"{v:.1f}".replace(".", ",")    # noqa: E731
    if k == "marcatore" and x:
        return f", {virgola(x['punti'])} punti a partita"
    if k == "migliorato" and "valutazione_prima" in x:
        return f", valutazione da {virgola(x['valutazione_prima'])} a {virgola(x['valutazione'])}"
    if k == "allenatore":
        return f", {x['vinte']}-{x['perse']}"
    return ""


def premi_stagione(car):
    """I premi della stagione in corso, con il club in cui il giocatore li ha vinti (quello della competizione) e le sue
    cifre a partita lì: regular season, Final Eight o finali; per il più migliorato anche la valutazione media della
    stagione prima; per l'allenatore dell'anno (LEG294) le vittorie, le sconfitte e le vittorie attese. In coda quelli dati
    durante la stagione (DEC76)."""
    st = car.lega.stagione
    competizioni = {"mvp_final_eight": sg.FINAL_EIGHT, "mvp_finali": sg.FINALI}

    def premio(gid, k):
        stat = st.statistiche.get(competizioni.get(k, sg.REGULAR))
        x = stat.giocatori.get(gid) if stat is not None else None
        voce = giocatore_premio(car, gid, x["squadra"] if x else None)
        if x:
            voce["cifre"] = sts.cifre_premio(x)
            if k == "migliorato" and gid in (st.valutazioni_prima or {}):
                voce["cifre"]["valutazione_prima"] = round(st.valutazioni_prima[gid], 1)
        return voce

    def tecnico_premiato(v):
        t = next(t for t in car.lega.tecnici if t.id == v["id"])
        return {"id": t.id, "nome": t.nome, "numero": v["club"], "club": car.nome(v["club"]), "tecnico": True,
                "cifre": {k: v[k] for k in ("vinte", "perse", "attese")}}
    return {k: premio(v, k) if isinstance(v, str) else tecnico_premiato(v) if isinstance(v, dict) else [premio(i, k) for i in v]
            for k, v in (st.premi or {}).items() if v} | premi_in_corso(car)


def premi(car, stagione=None):
    """I premi di una stagione: quella in corso, se ne ha già (DEC76), o una delle passate (dalla storia). finita: ci
    sono anche i premi di fine stagione; stagioni: quelle che si possono chiedere; gara: il risultato dell'All-Star
    Game."""
    elenco = [x for x in storia_e_oggi(car) if x["premi"]]
    stagioni = [x["stagione"] for x in elenco]
    if stagione is None:
        stagione = stagioni[-1] if stagioni else None
    else:
        stagione = numero(stagione, "Stagione")
    voce = next((x for x in elenco if x["stagione"] == stagione), None)
    if voce is None:
        return {"stagione": stagione, "premi": None, "stagioni": stagioni}
    return {"stagione": stagione, "premi": voce["premi"], "stagioni": stagioni, "finita": "mvp" in voce["premi"],
            "gara": voce["all_star"] if "all_star" in voce else gara_all_star(car, stagione)}


def gara_all_star(car, stagione=None):
    """DEC76: il risultato dell'All-Star Game della stagione in corso, com'è nella storia: nomi delle squadre e punti."""
    st = car.lega.stagione
    a = st.all_star if st is not None and stagione in (None, st.numero) else None
    if a is None or a.gara is None:
        return None
    return {"squadre": asg.nomi_squadre(a, car.lega.giocatori), "punti": list(a.gara["punti"])}


def percentili(valori):
    """Il percentile di ogni valore tra 0 e 1 (rango medio per i pari merito)."""
    ordine = sorted(range(len(valori)), key=lambda i: valori[i])
    esito = [0.0] * len(valori)
    i = 0
    while i < len(ordine):
        j = i
        while j + 1 < len(ordine) and valori[ordine[j + 1]] == valori[ordine[i]]:
            j += 1
        for k in ordine[i:j + 1]:
            esito[k] = (i + j) / 2 / (len(valori) - 1)
        i = j + 1
    return esito


def rapporto(car):
    """LEG098: rapporto dell'analista. Per ogni ruolo, tra i giocatori degli altri club che giocano, il percentile
    della valutazione a partita in regular season meno quello della stima dell'utente; l'analista lo legge con un
    errore fisso da seme, stagione e giocatore che cala con la sua analisi dei dati, e segnala i 5 più alti sopra zero
    tra chi l'utente conosce meno di 80: chi rende più di quanto lo stimi, o solo una buona stagione. Dal 20% della
    regular season; senza analista niente rapporto."""
    L, u = car.lega, car.u
    st = L.stagione
    a = u.staff.get(sf.ANALISTA)
    if a is None:
        return {"attivo": False, "motivo": "Senza analista non c'è il rapporto"}
    stat = statistiche(car)
    if st is None or stat is None or st.giornata < math.ceil(RAPPORTO_QUOTA * len(st.calendario)):
        return {"attivo": False, "analista": a.nome,
                "motivo": f"Il rapporto arriva dopo il {round(100 * RAPPORTO_QUOTA)}% della regular season"}
    per_ruolo = {}
    for gid, x in stat.giocatori.items():
        g = L.giocatori[gid]
        if g.ritirato or g.squadra in (None, u.numero) or not x["partite"]:
            continue
        if (x["partite"] < sts.QUOTA_PREMI * stat.squadre[x["squadra"]]["giocate"]
                or x["minuti"] / x["partite"] < RAPPORTO_MINUTI):
            continue
        per_ruolo.setdefault(g.ruolo, []).append((g, stima(car, g), per_partita(x, ("valutazione",)), x["partite"]))
    rumore = RAPPORTO_RUMORE * (1 - a.valori["analisi"] / 100)
    letti = []
    for ruolo in c.RUOLI:
        righe = sorted(per_ruolo.get(ruolo, []), key=lambda r: r[0].id)
        if len(righe) < RAPPORTO_RUOLO:
            continue
        p_stima = percentili([r[1][0] for r in righe])
        p_resa = percentili([r[2] for r in righe])
        for r, ps, pv in zip(righe, p_stima, p_resa):
            if r[1][2] >= cn.SOGLIA_INCARICO:
                continue
            z = random.Random(f"{L.seme}|analista|{st.numero}|{r[0].id}").gauss(0.0, 1.0)
            letti.append((pv - ps + z * rumore, r))
    letti.sort(key=lambda t: (-t[0], t[1][0].id))
    giocatori = [{**breve(car, g, s=s), "valutazione": v, "partite": n}
                 for lettura, (g, s, v, n) in letti[:RAPPORTO] if lettura > 0]
    return {"attivo": True, "analista": a.nome, "analisi": round(a.valori["analisi"]), "giornata": st.giornata,
            "giocatori": giocatori}


# ---------------------------------------------------------------- resoconto e consigli (DEC142, DEC143)

def scarti_ruolo(car, stat):
    """LEG304: per chi ha giocato abbastanza, quanto si stacca dai giocatori della lega con il suo ruolo (scarti
    quadratici): valutazione a partita («resa»), per 36 minuti («efficienza»), più/meno rispetto alla sua squadra
    («impatto») e resa in più di quella che ci si aspettava dal suo valore («sorpresa»). Con il posto per valutazione tra
    quelli del suo ruolo. {id: voci}."""
    L, gruppi = car.lega, {}
    for gid, x in stat.giocatori.items():
        s = stat.squadre[x["squadra"]]
        if x["partite"] < co.QUOTA_GIUDIZIO * s["giocate"] or x["minuti"] < co.MINUTI_GIUDIZIO * x["partite"]:
            continue
        g = L.giocatori[gid]
        squadra = (s["fatti"] - s["subiti"]) / (s["giocate"] * c.MINUTI_PARTITA)
        gruppi.setdefault(g.ruolo, []).append((gid, x["valutazione"] / x["partite"], x["valutazione"] / x["minuti"],
                                               x["piu_meno"] / x["minuti"] - squadra, stima(car, g)[0]))
    esito = {}
    for ruolo, righe in gruppi.items():
        numeri = [(statistics.fmean(v), statistics.pstdev(v)) for v in list(zip(*righe))[1:]]
        ordine = sorted(righe, key=lambda r: (-r[1], r[0]))
        for posto, r in enumerate(ordine, start=1):
            resa, efficienza, impatto, atteso = (co.scarto(v, *n) for v, n in zip(r[1:], numeri))
            esito[r[0]] = {"resa": resa, "efficienza": efficienza, "impatto": impatto, "sorpresa": resa - atteso,
                           "posto": posto, "su": len(righe), "ruolo": ruolo}
    return esito


def con_rimpiazzi(car, rosa):
    """La rosa con i giocatori qualunque che d'estate si trovano sul mercato (LEG297) e i valori che vede l'utente."""
    L = car.lega
    valori = {g.id: stima(car, g)[0] for g in rosa}
    valori.update((x.id, L.contesto.riferimento - sc.RIMPIAZZO) for x in sc.RIMPIAZZI)
    return [*rosa, *sc.RIMPIAZZI], valori


def errore_di(car, voce, chi, gid):
    """L'errore, sempre lo stesso, di chi giudica un giocatore: dal seme, dalla stagione e da chi giudica (DEC32)."""
    return random.Random(f"{car.lega.seme}|{voce}|{chi.id}|{car.lega.stagione.numero}|{gid}").gauss(0.0, 1.0)


def tieni_stretti(car):
    """LEG305: chi il tecnico non vuole cedere: {id: (quanto ci tiene, perché)}, al massimo tre."""
    u = car.u
    t = u.tecnico
    if t is None or not u.rosa:
        return {}
    rosa, valori = con_rimpiazzi(car, u.rosa)
    rotatore = c.Rotatore(rosa, valori)
    forza = rotatore.rotazione().forza
    voti = []
    for g in u.rosa:
        if g.cessione or g.eta > co.ETA_TENUTO:      # chi vuole andarsene non si tiene per forza
            continue
        perdita = forza - rotatore.rotazione([g.id]).forza
        crescita = futuro(car, g, valori[g.id])["probabile"] - valori[g.id]
        leader = g.id == u.leader
        quanto = co.del_tecnico(perdita, crescita, t.giovani) + (co.PUNTI_LEADER if leader else 0.0)
        if quanto >= co.PERDITA_INCEDIBILE:
            voti.append((quanto, g.id, "leader" if leader else "futuro" if quanto > 2 * perdita else "forza"))
    return {gid: (quanto, perche) for quanto, gid, perche in sorted(voti, reverse=True)[:co.INCEDIBILI]}


def resoconto(car):
    """DEC142: il resoconto di fine stagione, d'estate finché la stagione nuova non comincia. Le pagelle di chi ha finito la
    stagione nel club (LEG304), i migliori per il tecnico e per l'analista, e gli incedibili di tutti e due tra chi è in
    rosa oggi (LEG305). Un tecnico appena arrivato non dà voti: non c'era."""
    L, u = car.lega, car.u
    st, stat = L.stagione, statistiche(car)
    t, a = u.tecnico, u.staff.get(sf.ANALISTA)
    if car.fase not in FASI_RESOCONTO or stat is None or not stat.giocatori:
        return {"attivo": False, "motivo": "Il resoconto arriva alla fine della stagione"}
    if t is None and a is None:
        return {"attivo": False, "motivo": "Senza tecnico e senza analista nessuno ti fa il resoconto"}
    scarti = scarti_ruolo(car, stat)
    cera = t is not None and (not st.panchine or t.id in st.panchine.get(u.numero, {}))
    pagelle = []
    for gid, x in stat.giocatori.items():
        if x["squadra"] != u.numero or gid not in scarti:
            continue
        g, voci = L.giocatori[gid], scarti[gid]
        d = {"id": gid, "nome": g.nome, "eta": g.eta, "pos": g.posizione, "sec": list(g.secondarie), "fascia": g.fascia,
             "club": g.squadra, "ritirato": g.ritirato, "partite": x["partite"], "minuti": per_partita(x, ("minuti",)),
             **{k: per_partita(x, VOCI_LEADER[k]) for k in ("punti", "rimbalzi", "assist", "valutazione")},
             "posto": voci["posto"], "su": voci["su"], "ruolo": voci["ruolo"]}
        if a is not None:
            z = co.giudizio(co.PESI_ANALISTA, voci,
                            co.ERRORE_VOTO * (1 - a.valori["analisi"] / 100) * errore_di(car, "pagelle", a, gid))
            d["analista"], d["z_analista"] = co.voto(z), z
        if cera:
            z = co.giudizio(co.PESI_TECNICO, voci, co.ERRORE_VOTO * (1 - t.competenze["analisi"] / 100)
                            * errore_di(car, "pagelle", t, gid))
            d["tecnico"], d["z_tecnico"] = co.voto(z), z
            d["perche"] = co.motivo(voci)
        pagelle.append(d)
    migliori = {chi: [d["id"] for d in sorted((d for d in pagelle if f"z_{chi}" in d),
                                              key=lambda d: (-d[f"z_{chi}"], d["id"]))[:co.MIGLIORI]]
                for chi in (co.TECNICO, co.ANALISTA)}
    suoi = {}
    for d in pagelle:
        g = L.giocatori[d["id"]]
        z = d.get("z_analista")
        if z is None or g not in u.rosa or g.contratto is None:
            continue
        mercato = richiesta(car, g, stima(car, g)[0])
        if co.dell_analista(z, g.eta, g.contratto.stipendio, mercato):
            suoi[g.id] = (z, "affare" if g.contratto.stipendio <= co.AFFARE * mercato else "cifre", mercato)
    suoi = dict(sorted(suoi.items(), key=lambda x: (-x[1][0], x[0]))[:co.INCEDIBILI])
    del_tecnico = tieni_stretti(car)
    per_id = {d["id"]: d for d in pagelle}
    incedibili, in_scadenza = [], {g.id for g in car.in_scadenza()} if car.fase in FASI_SCADENZE else ()
    for gid in sorted({*suoi, *del_tecnico}, key=lambda i: (-((i in suoi) + (i in del_tecnico)),
                                                            -stima(car, L.giocatori[i])[0], i)):
        d = {**breve(car, L.giocatori[gid]), "scade": gid in in_scadenza}
        if gid in del_tecnico:
            d["tecnico"] = del_tecnico[gid][1]
        if gid in suoi:
            d["analista"], d["mercato"] = suoi[gid][1], round(suoi[gid][2], 2)
            d["posto"], d["su"] = per_id[gid]["posto"], per_id[gid]["su"]
        incedibili.append(d)
    pagelle.sort(key=lambda d: (-sum(d[k] for k in ("z_analista", "z_tecnico") if k in d), d["id"]))
    for d in pagelle:
        d.pop("z_analista", None), d.pop("z_tecnico", None)
    return {"attivo": True, "stagione": st.numero, "tecnico": tecnico_breve(t), "cera": cera,
            "analista": {"nome": a.nome, "analisi": round(a.valori["analisi"])} if a is not None else None,
            "pagelle": pagelle, "migliori": migliori, "incedibili": incedibili}


def mie_scelte(car):
    """LEG307: i numeri delle scelte che l'utente ha ancora in questo draft; prima dell'estrazione quelli attesi."""
    L, u = car.lega, car.u
    st = L.stagione
    if car.fase == "lotteria":
        q = sg.quadro_lettura(L)
        return sorted(max(1, round(sc.numero_atteso(q, x))) for x in u.scelte if x.anno == q.prossimo)
    d = st.draft
    if car.fase not in ("provini", "draft") or d is None:
        return []
    return [k for k, x in enumerate(d.turni, start=1) if x[2] == u.numero and k > d.indice]


def chi_consigliare(car, strada, stretti, scelte):
    """LEG307: (giocatori, adatto) per una strada: i giocatori dal più forte per le stime dell'utente, e la funzione che di
    uno dice che cosa scrivere accanto al nome, o None se non si può prendere. Dal draft chi può arrivare alla prossima
    scelta dell'utente; dagli altri club chi non è tra i loro due migliori (o ha chiesto la cessione) e ha uno stipendio
    che può entrare; gli svincolati che si possono firmare con le regole del tetto."""
    L, u = car.lega, car.u
    cx, st = L.contesto, L.stagione
    if strada == co.DRAFT:
        d = st.draft if car.fase == "draft" else None
        fatte = d.indice if d is not None else 0
        classe = d.candidati.rimasti() if d is not None else [g for g in st.classe if g.squadra is None]
        posti = pv.posti_previsti(classe)

        def adatto(g):
            posto = posti[g.id] + fatte
            return ({"posto": posto, "scelta": scelte[0]}
                    if scelte[0] - co.ANTICIPO_DRAFT <= posto <= scelte[0] + co.RITARDO_DRAFT else None)
        chi = classe
    elif strada == co.SCAMBIO:
        cedibili = sorted((g.contratto.stipendio for g in u.rosa if g.contratto is not None and g.id not in stretti),
                          reverse=True)[:co.STIPENDI_CEDUTI]
        entra = max(0.0, cx.tetto - u.monte()) + co.SCARTO_STIPENDI * sum(cedibili)
        rose = {s.numero: sorted(s.rosa, key=lambda g: (-stima(car, g)[0], g.id)) for s in L.squadre if s is not u}
        stelle = {g.id for rosa in rose.values() for g in rosa[:co.STELLE_VIETATE] if not g.cessione}
        chi = [g for rosa in rose.values() for g in rosa]

        def adatto(g):
            k = g.contratto
            return {} if g.id not in stelle and k is not None and k.anni > 0 and k.stipendio <= entra else None
    else:
        modo, monte, minimo = L.regole.tetto, u.monte(), ct.minimo(cx.tetto)
        chi = L.liberi

        def adatto(g):
            chiede = minimo if car.fase == "completamento" else round(richiesta(car, g, stima(car, g)[0]), 2)
            if (cb.ha_tagliato(u, g) or (g.ex_squadra == u.numero and um.rifiuta(g.umore)) or in_sospeso(car, g.id)
                    or g.id in u.offerte or (u.mercato_fermo and chiede > minimo)
                    or not ct.firma_ammessa(modo, cx.tetto, monte, chiede, mc.eccezione_estate(g, u, modo, chiede))):
                return None
            return {"chiede": chiede, "tuo": g.ex_squadra == u.numero}
    serve = -math.inf if strada == co.DRAFT else cx.riferimento - sc.RIMPIAZZO   # uno più debole si trova sempre
    voti = sorted((-v, g.id, g) for g in chi if (v := stima(car, g)[0]) >= serve)
    return [g for _, _, g in voti], adatto


def consigli(car):
    """DEC143: i consigli del tecnico per l'estate, dalla lotteria al completamento della rosa: le posizioni da rinforzare,
    che tipo di giocatore vuole (LEG306) e i nomi (LEG307)."""
    L, u = car.lega, car.u
    t = u.tecnico
    if car.fase not in FASI_CONSIGLI:
        return {"attivo": False, "motivo": "Il tecnico dà i suoi consigli d'estate, dalla lotteria in poi"}
    if t is None:
        return {"attivo": False, "motivo": "Senza un tecnico nessuno ti consiglia chi prendere"}
    rif, canali, scelte = L.contesto.riferimento, co.CANALI[car.fase], mie_scelte(car)
    if co.DRAFT in canali and not scelte:
        canali = co.DOPO_IL_DRAFT
    rosa, valori = con_rimpiazzi(car, u.rosa)
    titolari = sorted((stima(car, g)[0] for s in L.squadre for g in s.rosa), reverse=True)[:c.IN_CAMPO * len(L.squadre)]
    livello = max(rif, statistics.fmean(titolari) if titolari else rif) + co.PIU_DI_UN_TITOLARE
    servono = co.bisogni(rosa, valori, livello)
    x = sg.schemi_club(L, u, scrivi=False)
    attacco, difesa = x.in_uso(True), x.in_uso(False)
    voci = {(dote, chi) for schemi, nome in ((sk.ATTACCHI, attacco), (sk.DIFESE, difesa)) for dote, chi, _ in schemi[nome][0]}
    formazioni = {s.numero: fm.prepara(s.nome, s.rosa, sg.tecnico_in_panchina(L, s), L.dati).giocatori
                  for s in L.squadre if len(s.rosa) >= c.IN_CAMPO}
    misure = {k: sk.misura(gs) for k, gs in formazioni.items()}
    lega = {}
    for v in voci if misure else ():
        xs = [m(*v) for m in misure.values()]
        lega[v] = statistics.fmean(xs), statistics.pstdev(xs)
    mie = {v: misure[u.numero](*v) for v in voci} if u.numero in misure else {}
    oggi = {p: g for g, p in c.rotazione(rosa, lambda g: valori[g.id]).quintetto}
    stretti = tieni_stretti(car)
    strade = {k: chi_consigliare(car, k, stretti, scelte) for k in canali}
    rotatore = c.Rotatore(rosa, valori)
    base = rotatore.rotazione().forza
    errore = co.ERRORE_NOMI * (1.3 - t.competenze["analisi"] / 100)
    medie, presi, righe, chieste = {}, set(), [], []

    def dote(g, capacita, nome):
        return sum(p * capacita[k] for k, p in sk.DOTI[nome].items()) - g.valore   # sopra o sotto il suo livello

    for pos, titolare, _ in servono:
        doti = co.tipo(pos, attacco, difesa, mie, lega, chieste) if lega else list(co.DI_SOLITO[pos])
        chieste += doti
        for d in doti:      # quanto quella dote sta di solito sopra o sotto il livello, per chi gioca in quel ruolo
            if (d, c.RUOLO[pos]) not in medie:
                xs = [dote(g, g.capacita, d) for gs in formazioni.values() for g in gs
                      if g.minuti > 0 and c.RUOLO[g.posizione] == c.RUOLO[pos]]
                medie[d, c.RUOLO[pos]] = statistics.fmean(xs) if xs else 0.0
        scelti = []
        for strada, quanti in canali.items():
            elenco, adatto = strade[strada]
            primi = []
            for g in elenco:
                if g.id in presi or (g.posizione != pos and pos not in g.secondarie) or (altro := adatto(g)) is None:
                    continue
                v = stima(car, g)[0]
                visto = v + errore * errore_di(car, "consigli", t, g.id)
                if strada == co.DRAFT:
                    guadagno = co.PESO_DRAFT * (cb.interesse(u, g) - v + visto - rif)
                else:
                    valori[g.id] = visto
                    guadagno = rotatore.rotazione((), (g,)).forza - base
                if strada == co.DRAFT or guadagno >= co.NOME_MINIMO:
                    primi.append((guadagno, g, altro))
                if len(primi) == co.DA_VAGLIARE:
                    break
            voti = []
            for guadagno, g, altro in sorted(primi, key=lambda n: (-n[0], n[1].id))[:co.DA_GUARDARE]:
                capacita = g.capacita_attuali(L.dati.formule)
                sopra = {d: dote(g, capacita, d) - medie[d, c.RUOLO[pos]] for d in doti}
                voti.append((co.interesse(guadagno, statistics.fmean(sopra.values()), g.eta, t.giovani), g, strada, altro,
                             [d for d in doti if sopra[d] >= co.DOTE_BUONA]))
            scelti += sorted(voti, key=lambda n: (-n[0], n[1].id))[:quanti]
        presi |= {n[1].id for n in scelti}
        x = oggi.get(pos)
        righe.append({"pos": pos, "titolare": titolare, "doti": [co.PAROLE[d] for d in doti],
                      "oggi": {"id": x.id, "nome": x.nome, "stima": round(valori[x.id])} if x is not None and x.id in L.giocatori
                      else None,
                      "nomi": [{**breve(car, g), "strada": strada, **altro, "qualita": [co.QUALITA[d] for d in buone],
                                "subito": strada != co.DRAFT or stima(car, g)[0] >= rif}
                               for _, g, strada, altro, buone in scelti]})
    return {"attivo": True, "tecnico": tecnico_breve(t), "attacco": attacco, "difesa": difesa,
            "eta": "giovani" if t.giovani >= co.VUOLE_GIOVANI else "esperti" if t.giovani <= co.VUOLE_ESPERTI else None,
            "rosa_piena": len(u.rosa) >= u.posti, "scelte": scelte, "bisogni": righe,
            "al_tetto": not ct.firma_ammessa(L.regole.tetto, L.contesto.tetto, u.monte(), 2 * ct.minimo(L.contesto.tetto))}


def storia(car):
    """Una carta per stagione: campione, finalista, Final Eight, premi e l'utente (senza i vincitori e la classifica,
    che servono all'albo, né i premi più lunghi, che dà la lettura «premi»)."""
    return {"stagioni": [{**{k: v for k, v in x.items() if k not in ("campioni", "coppa", "classifica")},
                          "premi": {k: v for k, v in (x["premi"] or {}).items() if k not in PREMI_LUNGHI}}
                         for x in car.storia]}


def notizie(car):
    return {"notizie": car.notizie[::-1], "totale": len(car.notizie)}


# ---------------------------------------------------------------- albo della lega (DEC43)

def carriere_e_oggi(car):
    """DEC88: le righe delle stagioni finite con, in coda, quella in corso (se non è già archiviata)."""
    st = car.lega.stagione
    regular = st.statistiche.get(sg.REGULAR) if st is not None else None
    if regular is None or any(r[0] == st.numero for righe in car.carriere.values() for r in righe):
        return car.carriere
    playoff = st.statistiche.get(sg.PLAYOFF)
    esito = dict(car.carriere)
    for gid, x in regular.giocatori.items():
        p = playoff.giocatori.get(gid) if playoff is not None else None
        esito[gid] = [*esito.get(gid, ()), (st.numero, x["squadra"], tuple(x.get(v, 0) for v in VOCI_CARRIERA),
                                            tuple(p.get(v, 0) for v in VOCI_CARRIERA) if p else None)]
    return esito


def albo_lega(car):
    """DEC43, DEC88: record di gara, di stagione (medie e totali) e di carriera nella lega (totali, medie, playoff);
    i record di gara e i totali comprendono la stagione in corso, le medie solo le stagioni finite (LEG204); palmarès dei giocatori e dei club, Hall of Fame (LEG154) e maglie ritirate del club dell'utente (LEG155)."""
    L, st = car.lega, car.lega.stagione
    palmares = albo.palmares(storia_e_oggi(car))

    tecnici = {t.id: t for t in L.tecnici}

    def chi(gid):
        if gid in tecnici:      # DEC136: nel palmarès c'è anche l'allenatore dell'anno
            return {"id": gid, "nome": tecnici[gid].nome, "ritirato": tecnici[gid].stato == tc.RITIRATO, "tecnico": True}
        g = L.giocatori.get(gid)
        return {"id": gid, "nome": g.nome if g else gid, "ritirato": bool(g is not None and g.ritirato)}

    gara = albo.unisci(car.albo, st.massimi if st is not None else {})
    record_gara = {v: [{"valore": x[0], **chi(x[1]), "club": club(car, x[2]), "avversario": club(car, x[3]),
                        "competizione": x[4], "stagione": x[5]} for x in gara[v]] for v in albo.VOCI_GARA}
    record_squadra = {v: [{"valore": x[0], "club": club(car, x[1]), "avversario": club(car, x[2]),
                           "competizione": x[3], "stagione": x[4], "punti": [x[6], x[7]]} for x in gara[v]]
                      for v in albo.VOCI_SQUADRA}
    medie = {v: [{"valore": round(x[0], 1), **chi(x[1]), "stagione": x[2], "club": club(car, x[3]), "partite": x[4]}
                 for x in righe] for v, righe in albo.medie_stagione(car.carriere).items()}
    oggi = carriere_e_oggi(car)
    stagionali = {v: [{"valore": round(x[0]), **chi(x[1]), "stagione": x[2], "club": club(car, x[3]), "partite": x[4]}
                      for x in righe] for v, righe in albo.totali_stagione(oggi).items()}
    totali, playoff = ({v: [{"valore": round(x[0]), **chi(x[1]), "partite": x[2]} for x in righe]
                        for v, righe in albo.totali_carriera(oggi, quale).items()} for quale in (albo.REGULAR, albo.PLAYOFF))
    medie_carriera = {v: [{"valore": round(x[0], 1), **chi(x[1]), "partite": x[2]} for x in righe]
                      for v, righe in albo.medie_carriera(car.carriere).items()}
    vittorie = {}
    for k in albo.VOCI_PALMARES:
        migliori = sorted(((n.get(k, 0), gid) for gid, n in palmares.items() if n.get(k)), key=lambda r: (-r[0], r[1]))
        vittorie[k] = [{"valore": n, **chi(gid)} for n, gid in migliori[:albo.POSTI]]
    return {"gara": record_gara, "squadra": record_squadra, "stagione": medie, "stagione_totali": stagionali,
            "carriera": totali, "carriera_medie": medie_carriera, "playoff": playoff, "palmares": vittorie, "club": albo_club(car), "hall": hall_of_fame(car, palmares, chi),
            "maglie": maglie(car, chi), "voci": {"gara": list(albo.VOCI_GARA), "squadra": list(albo.VOCI_SQUADRA),
                                                 "stagione": list(albo.VOCI_MEDIE), "stagione_totali": list(albo.VOCI_TOTALI),
                                                 "carriera": list(albo.VOCI_TOTALI), "playoff": list(albo.VOCI_TOTALI),
                                                 "carriera_medie": list(albo.VOCI_MEDIE),
                                                 "palmares": list(albo.VOCI_PALMARES)},
            "regole_hall": {"punteggio": albo.SOGLIA_HALL, "stagioni": albo.STAGIONI_HALL,
                            "premi": dict(albo.PUNTI_PREMI), "titolo": albo.PUNTI_TITOLO, "coppa": albo.PUNTI_COPPA,
                            "valutazione": albo.VALUTAZIONE_PER_PUNTO},
            "stagioni_maglia": albo.STAGIONI_MAGLIA}


def albo_club(car):
    """Titoli, coppe e migliore regular season di ogni club (dalla storia)."""
    titoli, coppe, migliori = {}, {}, {}
    for voce in car.storia:
        titoli[voce["campione"]] = titoli.get(voce["campione"], 0) + 1
        if voce["final_eight"]:         # LEG256: può non esserci
            coppe[voce["final_eight"]] = coppe.get(voce["final_eight"], 0) + 1
        for k, vinte, giocate in voce.get("classifica") or ():
            if giocate and (k not in migliori or vinte / giocate > migliori[k]["vinte"] / migliori[k]["giocate"]):
                migliori[k] = {"stagione": voce["stagione"], "vinte": vinte, "giocate": giocate}
    righe = []
    for s in car.lega.squadre:
        m = migliori.get(s.numero)
        righe.append({"club": club(car, s.numero), "titoli": titoli.get(s.nome, 0), "coppe": coppe.get(s.nome, 0),
                      "migliore": {**m, "perse": m["giocate"] - m["vinte"]} if m else None})
    return sorted(righe, key=lambda r: (-r["titoli"], -r["coppe"], r["club"]["numero"]))


def hall_of_fame(car, palmares, chi):
    """LEG154: i membri della Hall of Fame, dal più recente, con le cifre di carriera nella lega e il palmarès."""
    righe = []
    for gid, stagione, punteggio in reversed(car.hall):
        t = albo.totali(car.carriere.get(gid, []))
        squadre = [r[1] for r in car.carriere.get(gid, [])]
        principale = max(set(squadre), key=lambda k: (squadre.count(k), -k)) if squadre else None
        righe.append({**chi(gid), "stagione": stagione, "punteggio": punteggio, "stagioni": t["stagioni"],
                      "partite": t["partite"], "punti": round(t["punti"] / max(1, t["partite"]), 1),
                      "valutazione": round(t["valutazione"] / max(1, t["partite"]), 1),
                      "club": club(car, principale), "palmares": palmares.get(gid, {})})
    return righe


def ritirato_riga(car, g, palmares):
    """LEG316: la carriera nella lega di chi ha smesso: club, cifre a partita e totali di regular season, la stagione
    migliore (per valutazione a partita, tra quelle con almeno metà delle partite della sua stagione più piena), partite
    dei playoff, titoli, coppe e premi, punteggio per la Hall of Fame (LEG154) e se ci è entrato."""
    def medie(riga):
        voci = dict(zip(VOCI_CARRIERA, riga[albo.REGULAR]))
        return {k: per_partita(voci, VOCI_LEADER[k]) for k in ("punti", "rimbalzi", "assist", "valutazione")}

    righe, vinti = car.carriere[g.id], palmares.get(g.id, {})
    t = albo.totali(righe)
    club_suoi = []
    for stagione, k, _, _ in righe:
        if club_suoi and club_suoi[-1]["numero"] == k and club_suoi[-1]["a"] == stagione - 1:
            club_suoi[-1]["a"] = stagione
        else:
            club_suoi.append({**club(car, k), "da": stagione, "a": stagione})
    piene = max(r[albo.REGULAR][0] for r in righe)
    migliore = max((r for r in righe if 2 * r[albo.REGULAR][0] >= piene),
                   key=lambda r: (medie(r)["valutazione"], -r[0]))
    partite = max(1, t["partite"])
    return {"id": g.id, "nome": g.nome, "eta": g.eta, "pos": g.posizione, "fascia": g.fascia,
            "club": club_suoi, "mio": righe[-1][1] == car.numero and righe[-1][0] == g.ritirato_nel,
            "ex": any(r[1] == car.numero for r in righe), "stagioni": t["stagioni"], "partite": t["partite"],
            "medie": {k: round(t[k] / partite, 1) for k in ("punti", "rimbalzi", "assist", "valutazione")},
            "totali": {k: round(t[k]) for k in ("punti", "rimbalzi", "assist", "valutazione")},
            "playoff": sum(r[albo.PLAYOFF][0] for r in righe if r[albo.PLAYOFF]),
            "migliore": {"stagione": migliore[0], "club": club(car, migliore[1]), **medie(migliore)},
            "palmares": [[k, vinti[k]] for k in ("titoli", "coppe", *NOMI_PREMI) if vinti.get(k)],
            "hall": any(x[0] == g.id for x in car.hall), "punteggio": round(albo.punteggio(righe, vinti), 1)}


def ritiri(car, stagione=None):
    """DEC152, LEG316: chi ha smesso di giocare alla fine di una stagione (l'ultima finita, se non si dice quale), dalla
    carriera più importante: prima chi entra nella Hall of Fame, poi per punteggio (LEG154). Ci sono quelli che hanno
    giocato almeno una stagione nella lega; «altri» conta chi ha smesso senza averla mai giocata."""
    stagioni = [x["stagione"] for x in car.storia]
    if not stagioni:
        return {"attiva": False, "motivo": "I ritiri arrivano alla fine della prima stagione"}
    if stagione is None:
        stagione = stagioni[-1]
    if stagione not in stagioni:
        raise ValueError("Stagione non trovata")
    chi = [g for g in car.lega.giocatori.values() if g.ritirato and g.ritirato_nel == stagione]
    palmares = albo.palmares(car.storia)
    righe = sorted((ritirato_riga(car, g, palmares) for g in chi if car.carriere.get(g.id)),
                   key=lambda r: (not r["hall"], -r["punteggio"], r["id"]))
    return {"attiva": True, "stagione": stagione, "stagioni": stagioni, "giocatori": righe,
            "altri": len(chi) - len(righe), "hall": sum(r["hall"] for r in righe),
            "soglia": albo.SOGLIA_HALL, "minimo": albo.STAGIONI_HALL,
            "maglie": sorted(r["id"] for r in righe if albo.puo_avere_la_maglia(car.carriere[r["id"]], car.numero, True)
                             and all(x[0] != r["id"] for x in car.maglie.get(car.numero, ())))}


def maglie(car, chi):
    """LEG155: le maglie ritirate del club dell'utente e gli ex giocatori a cui si può ritirare."""
    fatte = car.maglie.get(car.numero, [])
    gia = {x[0] for x in fatte}

    def riga(gid):
        righe = car.carriere.get(gid, [])
        nel_club = [r for r in righe if r[1] == car.numero]
        t = albo.totali(nel_club)
        return {**chi(gid), "stagioni": t["stagioni"], "partite": t["partite"],
                "punti": round(t["punti"] / max(1, t["partite"]), 1)}
    candidati = [gid for gid, righe in car.carriere.items() if gid not in gia and albo.puo_avere_la_maglia(
        righe, car.numero, bool(car.lega.giocatori.get(gid) and car.lega.giocatori[gid].ritirato))]
    def numero_(gid):                     # LEG245: il numero che portava qui
        g = car.lega.giocatori.get(gid)
        return mg.nel_club(g, car.numero, car.lega.dati.maglie, car.lega.seme) if g is not None else ""
    return {"ritirate": [{**riga(gid), "quando": stagione, "numero": numero_(gid)} for gid, stagione in fatte],
            "candidati": sorted((riga(gid) for gid in candidati), key=lambda r: (-r["stagioni"], -r["punti"], r["id"]))}


# ---------------------------------------------------------------- draft, svincolati, mercato

def draft_in_corso(car):
    L = car.lega
    if car.fase == "draft_iniziale":
        return L.inizio.get("draft")
    if car.fase in ("draft", "firme_draft") and L.stagione is not None:
        return L.stagione.draft
    return None


def filtra(car, fonte, pos=None, ruolo=None, testo=None, eta_max=None, stima_min=None):
    """I giocatori che passano i filtri, con la stima dell'utente: [(giocatore, stima)]."""
    if pos and pos not in c.POSIZIONI:
        raise ValueError(f"Posizione sconosciuta: {pos}")
    if ruolo and ruolo not in c.RUOLI:
        raise ValueError(f"Ruolo sconosciuto: {ruolo}")
    cerca = semplice(testo)
    eta_max = numero(eta_max, "Età massima") if eta_max not in (None, "") else None
    stima_min = numero(stima_min, "Stima minima") if stima_min not in (None, "") else None
    esito = []
    for g in fonte:
        if pos and g.posizione != pos and pos not in g.secondarie:
            continue
        if ruolo and g.ruolo != ruolo:
            continue
        if eta_max is not None and g.eta > eta_max:
            continue
        if cerca and cerca not in semplice(g.nome):
            continue
        s = stima(car, g)
        if stima_min is not None and round(s[0]) < stima_min:
            continue
        esito.append((g, s))
    return esito


def stagioni_elenchi(car):
    """DEC124: le stagioni con le statistiche che gli elenchi possono usare, dalla più recente: quella di oggi, se si è
    già giocato, e quella prima."""
    st = car.lega.stagione
    if st is None:
        return []
    stat, prima = statistiche(car), st.numero - 1
    return ([st.numero] if stat is not None and stat.giocatori else []) \
        + ([prima] if any(r[0] == prima for righe in car.carriere.values() for r in righe) else [])


def medie_elenco(car, righe, voce, stagione):
    """LEG273: per ogni giocatore di righe che in quella stagione ha giocato: la sua media (o la percentuale da tre, con
    i tentati a partita), le partite e se bastano. Con le partite che servono per tutti."""
    st = car.lega.stagione
    if stagione == st.numero:
        stat = statistiche(car)
        somme = {g.id: stat.giocatori[g.id] for g, _ in righe if g.id in stat.giocatori}
        gare = {gid: stat.squadre[x["squadra"]]["giocate"] for gid, x in somme.items()}
        massimo = max((s["giocate"] for s in stat.squadre.values()), default=0)
    else:
        massimo = max((r[2][0] for passate in car.carriere.values() for r in passate if r[0] == stagione and r[2]), default=0)
        somme = {g.id: dict(zip(VOCI_CARRIERA, r[2])) for g, _ in righe for r in car.carriere.get(g.id, ())
                 if r[0] == stagione and r[2]}
        gare = dict.fromkeys(somme, massimo)
    esito = {}
    for gid, x in somme.items():
        if not x["partite"]:
            continue
        basta = x["partite"] >= QUOTA_ELENCHI * gare[gid]
        if voce == "3p":
            if not x["t3t"]:
                continue
            tentati = per_partita(x, ("t3t",))
            esito[gid] = {"valore": round(100.0 * x["t3f"] / x["t3t"], 1), "partite": x["partite"], "tentati": tentati,
                          "basta": basta and tentati >= TENTATI_ELENCHI}
        else:
            esito[gid] = {"valore": per_partita(x, VOCI_LEADER[voce]), "partite": x["partite"], "basta": basta}
    return esito, math.ceil(QUOTA_ELENCHI * massimo - 1e-9)


def in_ordine(car, scelti, ordine, stagione=None, prezzi=None):
    """DEC124: mette in ordine un elenco e dice che cosa aggiungere a ogni riga (la voce per cui è in ordine) e
    all'elenco (la stagione e le partite che servono). Senza stagioni giocate le statistiche non ci sono e resta
    l'ordine per stima; una stagione che non c'è vale come la più recente."""
    if ordine in STATISTICHE_ELENCHI:
        stagioni = stagioni_elenchi(car)
        scelta = numero(stagione, "Stagione") if stagione not in (None, "") else None
        scelta = scelta if scelta in stagioni else next(iter(stagioni), None)
        medie, minimo = medie_elenco(car, scelti, ordine, scelta) if scelta is not None else ({}, 0)
        ordina(scelti, ordine, medie=medie)
        return lambda g, s: {"voce": medie.get(g.id)}, {"ordine": ordine, "stagione": scelta, "minimo": minimo}
    ordina(scelti, ordine, prezzi)
    if ordine == "potenziale":
        return (lambda g, s: {"potenziale": p} if (p := potenziale(car, g, s[0] - g.valore)) else {}), {"ordine": ordine}
    return (lambda g, s: {}), {"ordine": ordine}


def per_potenziale(g, s):
    """Prima chi può ancora crescere, dal massimo più alto come lo vede l'utente (LEG028); poi gli altri, per stima."""
    if not g.potenziale_aperto:
        return (1, 0, 0, -s[0], g.id)
    errore = s[0] - g.valore
    return (0, -round(g.potenziale[1] + errore), -round(g.potenziale[0] + errore), -s[0], g.id)


def per_media(x, g, s):
    """Prima chi ha giocato abbastanza, dalla media più alta, poi chi ha giocato poco, poi chi non ha giocato (LEG273)."""
    return (2, 0.0, -s[0], g.id) if x is None else (0 if x["basta"] else 1, -x["valore"], -s[0], g.id)


def ordina(righe, ordine, prezzo=None, medie=None):
    if ordine not in ORDINI + STATISTICHE_ELENCHI:
        raise ValueError(f"Ordine sconosciuto: {ordine}")
    if ordine in STATISTICHE_ELENCHI:
        righe.sort(key=lambda x: per_media((medie or {}).get(x[0].id), *x))
        return righe
    chiavi = {"stima": lambda x: (-x[1][0], x[0].id), "eta": lambda x: (x[0].eta, -x[1][0], x[0].id),
              "potenziale": lambda x: per_potenziale(*x),
              "pubblico": lambda x: (-cn.chiave_pubblica(x[0]), x[0].id),
              "nome": lambda x: (semplice(x[0].nome), x[0].id),
              "stipendio": lambda x: ((prezzo or {}).get(x[0].id, 0.0), -x[1][0], x[0].id)}
    righe.sort(key=chiavi[ordine])
    return righe


def elenco(car, pos=None, ruolo=None, testo=None, ordine="stima", stagione=None):
    """Candidati del draft (prima del draft iniziale, il bacino) o svincolati, con la stima dell'utente; sul mercato
    degli svincolati anche richiesta, durata e offerta (LEG097). stagione: quella delle statistiche, se l'ordine è
    una di quelle (DEC124)."""
    L, u = car.lega, car.u
    d = draft_in_corso(car)
    if car.fase in FASI_DRAFT or car.fase in FASI_INIZIALI:
        tipo = "draft"
        fonte = d.candidati.rimasti() if d is not None else list(L.inizio.get("bacino", ()))
    elif mercato_aperto(car):
        tipo = "svincolati"
        fonte = list(L.liberi)
    else:
        return {"tipo": None, "giocatori": [], "totale": 0}
    scelti = filtra(car, fonte, pos, ruolo, testo)
    # le richieste di tutti servono solo per metterli in ordine di stipendio: se no bastano quelle di chi si vede
    prezzi = {g.id: richiesta_offerta(car, g, s[0]) for g, s in scelti} \
        if tipo == "svincolati" and ordine == "stipendio" else {}
    aggiunte, testa = in_ordine(car, scelti, ordine, stagione, prezzi)
    turno = d is not None and not d.finito and car.tocca_utente(d)
    indice = indice_simili(car) if tipo == "draft" else None
    interesse = sg.mercato(L).interesse if car.fase == "svincolati" else {}
    righe = []
    for g, s in scelti[:RIGHE]:
        r = {**breve(car, g, s=s), **aggiunte(g, s)}
        if tipo == "draft":
            r.update(prospetto(car, g, s, indice))
        if tipo == "svincolati":
            chiede = prezzi[g.id] if prezzi else richiesta_offerta(car, g, s[0])
            r.update(richiesta=chiede, durata=durata_mercato(g, chiede, ct.minimo(L.contesto.tetto)),
                     offerta=u.offerte.get(g.id), anni_offerta=u.durate.get(g.id),
                     variazione_offerta=u.forme.get(g.id, 0.0), ultima_offerta=u.ultime.get(g.id, ""),
                     bird=mc.bird(g, u), ex=g.ex_squadra == u.numero, tagliato=cb.ha_tagliato(u, g),
                     interesse=interesse.get(g.id))
        if turno:
            r["ammesso"] = draft.perche_no(d, u, g) is None
        righe.append(r)
    return {"tipo": tipo, "giocatori": righe, "totale": len(scelti), **testa}


def mercato_cerca(car, ruolo=None, pos=None, eta_max=None, stima_min=None, club=None, prezzo_max=None, testo=None,
                  ordine="stima", stagione=None):
    """Cerca nella lega: i giocatori degli altri club (club = numero) e gli svincolati (club = 0), o tutti (club
    vuoto). Il prezzo è lo stipendio, per gli svincolati la richiesta stimata (LEG097; in stagione con i rifiuti,
    LEG160)."""
    L = car.lega
    club = numero(club, "Club") if club not in (None, "") else None
    fonte = [g for s in L.squadre if s.numero != car.numero and club in (None, s.numero) for g in s.rosa]
    if club in (None, 0):
        fonte += L.liberi
    scelti = filtra(car, fonte, pos, ruolo, testo, eta_max, stima_min)

    def prezzo(g, s):
        return round(g.contratto.stipendio, 2) if g.contratto is not None else richiesta_offerta(car, g, s[0])
    # i prezzi di tutti servono solo per filtrarli o metterli in ordine: se no bastano quelli di chi si vede
    prezzi = {g.id: prezzo(g, s) for g, s in scelti} if prezzo_max not in (None, "") or ordine == "stipendio" else {}
    if prezzo_max not in (None, ""):
        limite = numero_scritto(prezzo_max, "Prezzo massimo non valido")
        scelti = [x for x in scelti if prezzi[x[0].id] <= limite + 1e-9]
    aggiunte, testa = in_ordine(car, scelti, ordine, stagione, prezzi)
    finestra = L.stagione is not None and L.stagione.finestra is not None and L.stagione.finestra.aperta
    righe = []
    for g, s in scelti[:RIGHE]:
        r = {**breve(car, g, s=s), **aggiunte(g, s)}
        r["prezzo"] = prezzi[g.id] if prezzi else prezzo(g, s)
        if g.squadra is None and car.fase == "svincolati":
            r["interesse"] = sg.mercato(L).interesse.get(g.id)   # LEG207
        righe.append(r)
    return {"giocatori": righe, "totale": len(scelti), "finestra": finestra, **testa}


def nome_draft(car, anno):
    """Il draft che chiude la stagione «anno», in parole (DEC57)."""
    return f"draft della stagione {anno}"


def nome_scelta(car, x):
    """Una scelta o un diritto di scambio in parole (LEG024, LEG162, LEG163)."""
    draft_ = nome_draft(car, x.anno)
    if isinstance(x, cb.Diritto):
        return (f"Diritto di scambio tra le scelte del {x.giro}° giro di {car.nome(x.data)} e di "
                f"{car.nome(x.ricevuta)}, {draft_}: a chi lo riceve la migliore")
    if x.quale:
        quale = "migliore" if x.quale == cb.MIGLIORE else "peggiore"
        return (f"La {quale} tra le scelte del {x.giro}° giro di {car.nome(x.origine)} e di {car.nome(x.altra)}, "
                f"{draft_}")
    testo = f"Scelta del {x.giro}° giro di {car.nome(x.origine)}, {draft_}"
    if x.protezione:
        testo += f", protetta 1–{x.protezione}"
    return testo


def corto_scelta(car, x):
    """Lo stesso, corto e senza il draft, per gli elenchi divisi per draft."""
    if isinstance(x, cb.Diritto):
        return f"diritto di scambio {x.giro}° giro ({car.nome(x.data)} ↔ {car.nome(x.ricevuta)})"
    if x.quale:
        quale = "migliore" if x.quale == cb.MIGLIORE else "peggiore"
        return f"{quale} {x.giro}° giro ({car.nome(x.origine)} o {car.nome(x.altra)})"
    testo = f"{x.giro}° giro {car.nome(x.origine)}"
    return testo + (f" (protetta 1–{x.protezione})" if x.protezione else "")


def breve_scelta(car, x):
    """Corto con il draft, per le pillole dello scambio."""
    testo = corto_scelta(car, x)
    return f"{testo[0].upper()}{testo[1:]}, draft {x.anno}"


def impegni_scelte(car):
    """LEG162: per ogni scelta semplice impegnata, la protetta che la impegna e chi la ha: {chiave: (club, x)}."""
    return {k: (s.numero, x) for s in car.lega.squadre for x in s.scelte for k in x.impegni()}


def scelte_club(car, s):
    """Le scelte del club s, dal draft più vicino (DEC57), con il numero atteso e le impegnate."""
    q, impegni = sg.quadro_lettura(car.lega), impegni_scelte(car)
    return [elemento(car, x, q, impegni) for x in sorted(s.scelte, key=lambda x: (x.anno, x.giro, x.origine,
                                                                                  x.altra, x.id))]


def elemento_scelta(car, x, q=None, impegni=None):
    """Una scelta del draft o un diritto di scambio, per la pagina: nome, giro, draft, protezione e cosa succede se
    resta al club d'origine, la coppia, il numero di scelta atteso (per le semplici e le protette), se è impegnata
    da una protezione (non si scambia)."""
    if isinstance(x, cb.Diritto):
        return {"id": x.id, "tipo": "diritto", "nome": nome_scelta(car, x), "breve": breve_scelta(car, x),
                "corto": corto_scelta(car, x), "giro": x.giro, "anno": x.anno, "data": x.data, "ricevuta": x.ricevuta}
    d = {"id": x.id, "tipo": "scelta", "nome": nome_scelta(car, x), "breve": breve_scelta(car, x),
         "corto": corto_scelta(car, x), "giro": x.giro,
         "origine": x.origine, "anno": x.anno, "semplice": x.semplice}
    if x.protezione:
        d.update(protezione=x.protezione, poi=x.poi, poi_testo=cb.POI[x.poi], slittamenti=x.slittamenti)
    if x.quale:
        d.update(quale=x.quale, altra=x.altra)
    if q is not None and not x.quale:
        d["attesa"] = round(sc.numero_atteso(q, cb.Scelta(*x.chiave)), 1)
        if x.anno == q.prossimo and (x.origine, x.giro) in q.numeri:   # LEG296: a lotteria fatta il numero si sa
            d["numero"] = q.numeri[(x.origine, x.giro)]
    if impegni is not None and x.semplice and x.chiave in impegni:
        chi, p = impegni[x.chiave]
        d["impegnata"] = (f"copre la protezione della scelta del 1° giro, draft {p.anno}, che ha "
                          f"{car.nome(chi)}")
    return d


def elemento(car, x, q=None, impegni=None):
    """Un elemento di uno scambio: giocatore, scelta del draft, diritto di scambio o crediti."""
    if isinstance(x, sc.Crediti):
        return {"id": x.id, "tipo": "crediti", "nome": x.nome, "importo": x.importo}
    if isinstance(x, (cb.Scelta, cb.Diritto)):
        return elemento_scelta(car, x, q, impegni)
    s = stima(car, x)
    return {"id": x.id, "tipo": "giocatore", "nome": x.nome, "pos": x.posizione, "eta": x.eta, "stima": round(s[0]),
            "stipendio": round(x.contratto.stipendio, 2) if x.contratto is not None else None,
            "anni": x.contratto.anni if x.contratto is not None else None,
            **({"da_firmare": n} if (n := da_firmare(car, x)) else {})}


def anteprima_scambio(car, club, dai=(), ricevi=()):
    """Cosa succede con uno scambio, prima di proporlo: ostacoli (LEG092), stipendi, monte e tetto, rosa e ruoli,
    forza della rotazione secondo le stime dell'utente, e quanti crediti può mettere ognuno dei due (DEC78). Chi nel
    frattempo è rimasto senza club o senza contratto è un ostacolo come gli altri."""
    L, u = car.lega, car.u
    f = sg.finestra_aperta(L)
    s = L.per_numero[numero(club, "Club")]
    if s is u:
        raise ValueError("Scegli un altro club")
    cede, dati = car.elementi(dai)
    riceve, chiesti = car.elementi(ricevi)
    cede_u = sg.elementi(L, u, cede, dati)
    cede_s = sg.elementi(L, s, riceve, chiesti)
    problemi = sc.ostacoli(sg.quadro_lettura(L), u, s, cede_u, cede_s)
    return {"ammesso": not problemi, "problemi": problemi, **effetti_scambio(car, s, cede_u, cede_s),
            "crediti_massimi": [sc.crediti_massimi(u), sc.crediti_massimi(s)],
            "rifiuti": f.rifiuti.get(s.numero, 0), "rialzo": sc.RIALZO}


def effetti_scambio(car, s, cede_u, cede_s, q=None, impegni=None):
    """Cosa cambia per l'utente con uno scambio con il club s (DEC52): gli elementi delle due parti, stipendi, monte e
    tetto, rosa e ruoli, forza della rotazione secondo le sue stime."""
    L, u = car.lega, car.u
    if q is None:
        q, impegni = sg.quadro_lettura(L), impegni_scelte(car)
    via = {x.id for x in sc.giocatori(cede_u)}
    arrivano = sc.giocatori(cede_s)
    dopo = [g for g in u.rosa if g.id not in via] + arrivano

    def forza(rosa):
        valori = {g.id: stima(car, g)[0] for g in rosa}
        return round(c.rotazione(rosa, lambda g: valori[g.id]).forza, 1)
    monte = u.monte()
    return {"club": car.club(s),
            "dai": [elemento(car, x, q, impegni) for x in cede_u],
            "ricevi": [elemento(car, x, q, impegni) for x in cede_s],
            "stipendi": [round(sc.stipendi(cede_u), 2), round(sc.stipendi(cede_s), 2)],
            "monte": [round(monte, 2), round(monte - sc.stipendi(cede_u) + sc.stipendi(cede_s), 2)],
            "tetto": tetto(L), "soglia_tassa": soglia(L), "rosa": [len(u.rosa), len(dopo)],
            "ruoli": {r: sum(1 for g in dopo if g.ruolo == r) for r in c.RUOLI},
            "forza": [forza(u.rosa), forza(dopo)]}


def elemento_mosso(car, mossa, q=None, impegni=None):
    """Un elemento di uno scambio a più squadre, dal suo id, con chi lo dà e chi lo riceve: {…elemento, da, a}."""
    i, da, a = mossa
    altri, crediti = car.elementi([i])
    x = sg.elementi(car.lega, car.lega.per_numero[da], altri, crediti)[0]
    return {**elemento(car, x, q, impegni), "da": da, "a": a}


def anteprima_scambio_multiplo(car, club=(), mosse=()):
    """LEG279 (DEC130): cosa succede con uno scambio a 3 o 4 squadre, prima di proporlo: ostacoli, per ogni club (l'utente
    per primo) che cosa riceve, stipendi ceduti e ricevuti, monte, giocatori in rosa, crediti che può dare e no già detti;
    e quello che cambia per l'utente, come in anteprima_scambio."""
    L, u = car.lega, car.u
    f = sg.finestra_aperta(L)
    squadre, m = sg.tavolo(L, u, [numero(n, "Club") for n in club], car.mosse(mosse))
    q, impegni = sg.quadro_lettura(L), impegni_scelte(car)
    problemi = sc.ostacoli_tra(q, squadre, m)
    parti = []
    for s in squadre:
        cede, riceve = sc.parte(s, m)
        monte, ceduti, ricevuti = s.monte(), sc.stipendi(cede), sc.stipendi(riceve)
        parti.append({"club": car.club(s), "dai": len(cede),
                      "ricevi": [{**elemento(car, x, q, impegni), "da": da.numero} for x, da, a in m if a is s],
                      "stipendi": [round(ceduti, 2), round(ricevuti, 2)],
                      "monte": [round(monte, 2), round(monte - ceduti + ricevuti, 2)],
                      "rosa": [len(s.rosa), len(s.rosa) - len(sc.giocatori(cede)) + len(sc.giocatori(riceve))],
                      "crediti_massimi": sc.crediti_massimi(s), "rifiuti": f.rifiuti.get(s.numero, 0)})
    return {"ammesso": not problemi, "problemi": problemi, "parti": parti, "rialzo": sc.RIALZO, "tetto": tetto(L),
            "effetti": effetti_scambio(car, u, *sc.parte(u, m), q, impegni)}


def movimenti(car, club=None, stagione=None, tipo=None):
    """I movimenti della lega, dal più recente: draft, firme, rinnovi, scambi, espansioni, tagli, scadenze e ritiri."""
    club = numero(club, "Club") if club not in (None, "") else None
    stagione = numero(stagione, "Stagione") if stagione not in (None, "") else None
    if tipo not in (None, "") and tipo not in TIPI_MOVIMENTO:
        raise ValueError(f"Tipo sconosciuto: {tipo}")
    righe = []
    for s, momento, t, gid, da, a, stipendio, anni in reversed(car.movimenti):
        if club is not None and club not in (da, a):
            continue
        if stagione is not None and s != stagione:
            continue
        if tipo and t != tipo:
            continue
        righe.append({"stagione": s, "momento": momento, "tipo": t, "id": gid, "nome": car.lega.giocatori[gid].nome,
                      "da": car.nome(da), "a": car.nome(a), "stipendio": stipendio, "anni": anni})
    return {"movimenti": righe[:RIGHE], "totale": len(righe),
            "stagioni": sorted({m[0] for m in car.movimenti}, reverse=True), "tipi": list(TIPI_MOVIMENTO)}


def contratti(car):
    """I contratti del club dell'utente: giocatori (con i diritti Bird e il rinnovo anticipato possibile), tecnico e
    staff, monte delle prossime stagioni, tetto, soglia e tassa, cassa."""
    L, u = car.lega, car.u
    righe = []
    for g in sorted(u.rosa, key=lambda g: (-(g.contratto.stipendio if g.contratto else 0.0), g.id)):
        if g.contratto is None:
            continue
        righe.append({"id": g.id, "nome": g.nome, "eta": g.eta, "pos": g.posizione,
                      **contratto_giocatore(car, g)})
    stagioni = []
    for j in range(max([g.contratto.anni for g in u.rosa if g.contratto] + [1])):
        stagioni.append(round(sum(g.contratto.fra(j) for g in u.rosa if g.contratto and g.contratto.anni > j), 2))
    par = L.regole.cassa
    estate = L.contesto.passo > sg.NOMI_PASSI.index("playoff")   # la tassa è quella della prossima stagione
    persone = [{"chi": "tecnico", "nome": u.tecnico.nome, "contratto": contratto(u.tecnico)}] if u.tecnico else []
    persone += [{"chi": r, "nome": p.nome, "contratto": contratto(p)} for r, p in u.staff.items()]
    return {"giocatori": righe, "monte": round(u.monte(), 2), "morto": round(u.morto, 2), "stagioni": stagioni,
            "tetto": tetto(L), "soglia_tassa": soglia(L),
            "tassa": (0.0 if nba.esente(L.regole, L.contesto.stagione + estate)
                      else round(ct.tassa(L.regole.tetto, L.contesto.tetto, u.monte()), 2)),
            "tecnico_e_staff": persone,
            "cassa": {"cassa": round(u.cassa, 2), "disponibile": round(cs.disponibile(u), 2),
                      "massimo": round(par.massimo, 2),
                      "movimenti": [[voce, round(x, 2)] for voce, x in u.movimenti]}}


NOMI_CONTI = {"tv": "Diritti TV", "biglietti": "Biglietti", "sponsor": "Sponsor", "maglie": "Maglie", "playoff": "Playoff in casa",
              "stipendi": "Stipendi dei giocatori", "palazzetto": "Palazzetto e viaggi", "staff": "Tecnico e staff",
              "tassa": "Tassa di lusso", "interessi": "Interessi sul debito", "proprieta": "Alla proprietà (cassa piena)",
              "altro": "Scambi, uscite e altro"}
PENALITA_CONTI = (   # LEG242: (da quale regola valgono, che cosa succede)
    (bl.LEGGERE, "Interessi del 10% sul debito, ogni stagione."),
    (bl.LEGGERE, "La fiducia della proprietà cala, di più se il debito è alto."),
    (bl.NORMALI, "Mercato bloccato finché la cassa non torna sopra zero: svincolati solo al minimo, e negli scambi non "
                 "puoi prendere più stipendi di quanti ne cedi. Rinnovi e scelte del draft si fanno lo stesso."),
    (bl.SEVERE, "La tua prossima prima scelta va in fondo al giro, se è ancora tua."))


def righe_conti(v):
    """LEG240: guadagni e spese di un bilancio come elenchi di [nome, importo], tutti positivi, e il saldo."""
    guadagni = [[k, v[k]] for k in sg.GUADAGNI]
    spese = [["stipendi", v["stipendi"]], ["palazzetto", v["palazzetto"]]]
    for k in ("staff", "tassa", "altro", "interessi", "proprieta"):
        x = v.get(k, 0.0)
        if abs(x) >= 0.005:
            (guadagni if x > 0 else spese).append([k, abs(x)])
    guadagni, spese = ([[NOMI_CONTI[k], round(x, 2)] for k, x in righe if x >= 0.005] for righe in (guadagni, spese))
    return {"guadagni": guadagni, "spese": spese, "saldo": round(sum(x for _, x in guadagni) - sum(x for _, x in spese), 2)}


def bilancio(car):
    """DEC107: i conti del club: la previsione della stagione aperta (o, d'estate, della prossima), i bilanci chiusi dal
    più recente, le penalità in vigore e la cassa di tutti i club."""
    L, u = car.lega, car.u
    p, par, regole = sg.previsione(L, u), L.regole.cassa, L.regole
    dopo = L.contesto.riforme.get("conti", regole.conti)
    quanto = bl.REGOLE.index(regole.conti)
    club_ = [{**club(car, s.numero), "cassa": round(s.cassa, 2), "monte": round(s.monte(), 2), "tifosi": round(s.tifo),
              "saldo": righe_conti(s.conti[-1])["saldo"] if s.conti else None, "mercato_fermo": s.mercato_fermo}
             for s in sorted(L.squadre, key=lambda s: (-s.cassa, s.numero))]
    return {"cassa": round(u.cassa, 2), "massimo": round(par.massimo, 2),
            "tifosi": round(u.tifo), "mercato_fermo": u.mercato_fermo, "monte": round(u.monte(), 2),
            "previsione": None if p is None else {**righe_conti(p), **{k: p[k] for k in ("aperta", "attesa", "spazio")}},
            "chiusi": [{"stagione": x["stagione"], "cassa": round(x["cassa"], 2), "tifosi": x["tifo"], **righe_conti(x)}
                       for x in reversed(u.conti)],
            "regola": {"nome": regole.conti, "dopo": dopo if dopo != regole.conti else None,
                       "penalita": [[testo, bl.REGOLE.index(da) <= quanto] for da, testo in PENALITA_CONTI]},
            "club": club_}


STIPENDI_COLONNE = 4   # DEC47: almeno tante stagioni nella tabella degli stipendi


def stipendi(car, club=None):
    """DEC47, LEG157: gli stipendi di un club (dell'utente se manca) stagione per stagione, dalla prima ancora da
    finire: una riga per giocatore e una per tecnico e staff, una colonna per stagione. Ogni casella è una stagione di
    contratto («c», con «u» all'ultima e «x» se è a scelta del giocatore o della squadra, LEG281), di opzione del club
    su un esordiente («o», a stipendio doppio, LEG084) o la scadenza («f»: può diventare un restricted, LEG284, il club
    lo rifirma con i diritti Bird, o è svincolato; per tecnico e staff «scade»). In fondo, per ogni stagione, il monte
    (con i tagliati nella prima, se pesano lì), lo spazio sotto il tetto e la tassa di lusso calcolati con il tetto di
    oggi, le opzioni e quanto paga la cassa per tecnico e staff."""
    L = car.lega
    s = L.per_numero[numero(club, "Club")] if club is not None else car.u
    cx, modo = L.contesto, L.regole.tetto
    passi = sg.NOMI_PASSI
    estate = cx.passo > passi.index("playoff")       # stagione finita: la prima colonna è la prossima
    prima = cx.stagione + estate
    # LEG157: i contratti perdono una stagione in estate, i giocatori al passo 15 e tecnico e staff al passo 12
    meno_giocatori = gia_finita(cx)
    meno_persone = int(estate and cx.passo <= passi.index("cassa"))
    morto_qui = not estate or cx.passo > passi.index("contratti")
    righe = []
    for g in s.rosa:
        k = g.contratto
        if k is None:
            continue
        anni = max(0, k.anni - meno_giocatori)
        celle = [{"k": "c", "s": round(k.fra(j + meno_giocatori), 2), "u": j == anni - 1} for j in range(anni)]
        if k.ultima and celle:
            celle[-1]["x"] = k.ultima
        if k.esordiente and k.opzione:
            celle += [{"k": "o", "s": round(k.stipendio * ct.AUMENTO_OPZIONE, 2)}] * ct.OPZIONE
        dopo = len(celle)   # stagioni da qui alla scadenza: tanti compleanni e stagioni nel club in più
        if diventa_restricted(g, k, dopo):
            fine = "restricted"
        elif modo == ct.NBA and g.stagioni_club + dopo >= ct.BIRD_STAGIONI:
            fine = "bird"
        else:
            fine = "libero"
        celle.append({"k": "f", "t": fine})
        righe.append({"id": g.id, "nome": g.nome, "eta": g.eta, "pos": g.posizione, "fascia": g.fascia,
                      "stipendio": round(k.stipendio, 2), "anni": anni, "durata": k.durata,
                      "esordiente": k.esordiente, "minimo": k.minimo, "bird": k.bird,
                      "tieni": s is car.u and g.id in s.rinnovi, "celle": celle})
    righe.sort(key=lambda r: (-r["stipendio"], r["id"]))
    persone = []
    for chi, p in ([("tecnico", s.tecnico)] if s.tecnico else []) + list(s.staff.items()):
        k = p.contratto
        if k is None:
            continue
        anni = max(0, k.anni - meno_persone)
        celle = [{"k": "c", "s": round(k.stipendio, 2), "u": j == anni - 1} for j in range(anni)]
        persone.append({"chi": chi, "id": p.id, "nome": p.nome, "stipendio": round(k.stipendio, 2), "anni": anni,
                        "celle": celle + [{"k": "f", "t": "scade"}]})
    colonne = max([STIPENDI_COLONNE] + [len(r["celle"]) for r in righe + persone])
    for r in righe + persone:
        r["celle"] += [None] * (colonne - len(r["celle"]))
    valore_tetto = cx.tetto
    totali = []
    for j in range(colonne):
        monte = sum(r["celle"][j]["s"] for r in righe if r["celle"][j] and r["celle"][j]["k"] == "c")
        pesano = (s.morto, *s.morti) if morto_qui else s.morti     # LEG251: con i tagli cari anche le stagioni dopo
        monte += pesano[j] if j < len(pesano) else 0.0
        totali.append({
            "stagione": prima + j, "monte": round(monte, 2),
            "giocatori": sum(1 for r in righe if r["celle"][j] and r["celle"][j]["k"] == "c"),
            "opzioni": round(sum(r["celle"][j]["s"] for r in righe if r["celle"][j] and r["celle"][j]["k"] == "o"), 2),
            "spazio": None if math.isinf(valore_tetto) else round(valore_tetto - monte, 2),
            "tassa": 0.0 if nba.esente(L.regole, prima + j) else round(ct.tassa(modo, valore_tetto, monte), 2),
            "cassa": round(sum(r["celle"][j]["s"] for r in persone if r["celle"][j] and r["celle"][j]["k"] == "c"),
                           2)})
    return {"club": car.club(s), "utente": s is car.u, "stagioni": [prima + j for j in range(colonne)],
            "in_corso": not estate, "giocatori": righe, "tecnico_e_staff": persone, "totali": totali,
            "morto": round(s.morto, 2) if morto_qui else round(sum(s.morti[:1]), 2), "tetto": tetto(L), "soglia_tassa": soglia(L),
            "modo": modo}


def tabellone_draft(car, indice=None):
    """Il tabellone del draft in corso (iniziale o annuale) o di uno passato (indice: 0 l'ultimo, 1 quello prima…):
    tutte le scelte, con il club d'origine se la scelta è stata scambiata e il giocatore preso."""
    L = car.lega
    d = draft_in_corso(car) if indice is None else None
    if d is not None:
        turni, fatte, stagione, rinunce = d.turni, d.fatte, (None if d.iniziale else car.stagione), ()
        avviato, iniziale = True, d.iniziale
    elif indice is not None or car.archivio_draft:
        k = numero(indice, "Indice") if indice is not None else 0
        if not 0 <= k < len(car.archivio_draft):
            raise ValueError("Draft non trovato")
        voce = car.archivio_draft[-1 - k]
        fatte, rinunce = voce["scelte"], voce.get("rinunce", ())
        turni, stagione, avviato, iniziale = [x[:3] for x in fatte], voce["stagione"], True, False
    elif car.fase in FASI_INIZIALI:
        ordine = L.inizio["ordine"]
        return {"avviato": False, "iniziale": True, "ordine": [club(car, k) for k in ordine],
                "archivio": len(car.archivio_draft)}
    else:
        return {"avviato": False, "archivio": len(car.archivio_draft)}
    righe = []
    for k, (giro, origine, chi) in enumerate(turni, start=1):
        r = {"numero": k, "giro": giro, "club": club(car, chi),
             "origine": club(car, origine) if origine != chi else None, "fatta": k <= len(fatte)}
        if k <= len(fatte) and fatte[k - 1][3]:
            g = L.giocatori[fatte[k - 1][3]]
            r["giocatore"] = {"id": g.id, "nome": g.nome, "pos": g.posizione, "eta": g.eta,
                              "stima": round(stima(car, g)[0])}
            if g.id in rinunce:   # LEG234
                r["rinuncia"] = True
        righe.append(r)
    esito = {"avviato": avviato, "iniziale": iniziale, "stagione": stagione, "scelte": righe,
             "archivio": len(car.archivio_draft)}
    if d is not None:
        esito.update(scelta=d.indice + 1, finito=d.finito, tocca_a_te=not d.finito and car.tocca_utente(d))
    return esito


def prossima_classe(car, ordine="stima"):
    """La classe del prossimo draft annuale (visibile tutto l'anno), con le stime dell'utente."""
    st = car.lega.stagione
    fonte = [g for g in (st.classe if st is not None else []) if g.squadra is None]
    scelti = ordina(filtra(car, fonte), ordine)
    indice = indice_simili(car)
    return {"stagione": st.numero if st is not None else None,
            "giocatori": [{**breve(car, g, s=s), **prospetto(car, g, s, indice)} for g, s in scelti[:RIGHE]],
            "totale": len(scelti)}


def rapporto_provino(car, g):
    """LEG264: che cosa ha detto il provino: la stima e BOOM e BUST prima e dopo, le due aree migliori e la più debole
    rispetto al suo livello, quanti altri club l'hanno visto."""
    p = car.lega.stagione.provini
    stima_prima, dev, boom, bust = p.prima[g.id]
    valore = stima(car, g)[0]
    pesi = car.lega.dati.pesi_aree
    scarti = profilo(aree(g, valore - g.valore), [(a, w[g.posizione]) for a, w in pesi.items()])
    ordine = sorted(scarti, key=lambda a: (-scarti[a], a))
    diff = valore - stima_prima
    a = cn.ARROTONDA_BOOM
    return {"min": round(stima_prima - dev), "max": round(stima_prima + dev),
            "boom": a * round(boom / a) if g.potenziale_aperto else None,
            "bust": a * round(bust / a) if g.potenziale_aperto else None,
            "giudizio": "meglio" if diff >= PROVINO_DIVERSO else "meno" if diff <= -PROVINO_DIVERSO else "conferma",
            "forti": ordine[:2], "debole": ordine[-1],
            "altri": sum(1 for k, ids in p.inviti.items() if k != car.numero and g.id in ids)}


def provini(car):
    """DEC113: i provini prima del draft. Prima: quanti se ne fanno, da che posto previsto i giovani accettano, chi
    propone lo staff; dopo: i giovani visti, con il rapporto."""
    L, u = car.lega, car.u
    st = L.stagione
    d = st.draft if st is not None else None
    if car.fase != "provini" or d is None:
        return {"attivi": False}
    p = st.provini
    fatti = p is not None and p.fatti
    esito = {"attivi": True, "fatti": fatti, "inviti": pv.INVITI, "scelte": len(d.turni),
             "mie": [k for k, x in enumerate(d.turni, start=1) if x[2] == u.numero]}
    posti = pv.posti_previsti(st.classe)
    if not fatti:
        dal = pv.soglia(d, u.numero, len(L.squadre))
        proposti = pv.dello_staff(u, st.classe, posti, dal)
        return {**esito, "dal": dal, "proposti": [{"id": g.id, "nome": g.nome} for g in proposti]}
    indice = indice_simili(car)
    righe = []
    for i in p.inviti[u.numero]:
        g = L.giocatori[i]
        s = stima(car, g)
        r = {**breve(car, g, s=s), **prospetto(car, g, s, indice), "posto": posti[i], "rapporto": rapporto_provino(car, g)}
        if L.regole.motore:
            nome, testo, *_ = sp.CARATTERI[sp.carattere(L.seme, i)]
            r.update(carattere=nome, carattere_testo=testo)
        righe.append(r)
    return {**esito, "visti": righe}


def provini_liberi(car, pos=None, testo=None, ordine="stima"):
    """LEG263: i giovani della classe con i filtri degli elenchi, il posto a cui sono previsti e se accettano."""
    L = car.lega
    st = L.stagione
    if car.fase != "provini":
        return {"giocatori": [], "totale": 0}
    posti, dal = pv.posti_previsti(st.classe), pv.soglia(st.draft, car.numero, len(L.squadre))
    scelti = ordina(filtra(car, st.classe, pos, None, testo), ordine)
    indice = indice_simili(car)
    return {"giocatori": [{**breve(car, g, s=s), **prospetto(car, g, s, indice), "posto": posti[g.id],
                           "viene": posti[g.id] >= dal} for g, s in scelti[:RIGHE]], "totale": len(scelti)}


def chi_ha_scelta(car, origine, giro, anno):
    """Chi ha la scelta (origine, giro) del draft «anno», in parole, con la protezione o la coppia (LEG162,
    LEG163): {"club": numero o None, "testo": ...}."""
    for s in car.lega.squadre:
        for x in s.scelte:
            if x.anno != anno or x.giro != giro:
                continue
            if x.quale and origine in (x.origine, x.altra):
                altra = x.altra if x.origine == origine else x.origine
                quale = "la migliore" if x.quale == cb.MIGLIORE else "la peggiore"
                return {"club": None, "testo": f"in coppia con quella di {car.nome(altra)}: {quale} a {car.nome(s.numero)}, "
                                               f"l'altra a chi ha la coppia opposta"}
            if x.origine == origine and not x.quale:
                testo = car.nome(s.numero)
                if x.protezione:
                    testo += f" (protetta 1–{x.protezione}: se esce tra le prime {x.protezione} resta al club)"
                return {"club": s.numero, "testo": testo}
    return {"club": None, "testo": "nessuno"}


def usa_scelta(car):
    """LEG296: a lotteria fatta, chi usa ogni scelta di questo draft: {(giro, club d'origine): club}."""
    return {(giro, o): chi for _, giro, o, chi in draft.normali(car.lega.stagione.draft)}


def rivelazione(car, quante):
    """DEC59: le posizioni della lotteria svelate dalla peggiore (l'ultima in lotteria) alla prima: numero, club,
    posto prima della lotteria, chi usa la scelta, protezione o coppia che ha deciso."""
    st = car.lega.stagione
    if st is None or not st.ordine_draft or st.draft is None:
        return []
    usa = usa_scelta(car)
    esiti = {(e["giro"], e["origine"]): e for e in getattr(st, "esiti_scelte", [])}
    base = getattr(st, "ordine_base", []) or st.ordine_draft
    posti = []
    for k in range(min(quante, len(st.ordine_draft)), 0, -1):
        o = st.ordine_draft[k - 1]
        prima = base.index(o) + 1 if o in base else k
        chi = usa.get((1, o))
        d = {"numero": k, "club": club(car, o), "prima": prima, "salto": prima - k, "estratta": o in st.estratte,
             "usa": club(car, chi) if chi is not None else None}
        if (1, o) in esiti:
            d["esito"] = esiti[(1, o)]["testo"]
        posti.append(d)
    return posti


def lotteria(car):
    """La lotteria del draft (LEG022) nel formato della carriera (DEC56, DEC61): chi è in lotteria con i pesi (nella
    3-2-1 le palline, le retrocesse e chi non può avere la prima o le prime 5, LEG165), la probabilità della prima
    scelta (provvisoria finché i playoff non sono decisi) e chi ha la scelta
    (protetta o in coppia, LEG162-LEG163); poi le estratte, l'ordine del primo giro e la rivelazione dalla peggiore
    posizione della lotteria alla prima (DEC59)."""
    L = car.lega
    st = L.stagione
    modo = draft.modo_lotteria(L.regole.lotteria)
    if modo == draft.NESSUNA:
        return {"attiva": False, "modo": modo, "nome": draft.NOMI_LOTTERIE[modo]}
    if st is None:
        return {"attiva": True, "modo": modo, "nome": draft.NOMI_LOTTERIE[modo], "partecipanti": [], "estratte": [],
                "provvisoria": True}
    numeri = [s.numero for s in L.squadre]
    ordine = list(st.classifica) or sorted(numeri, key=lambda k: (st.provvisoria.get(k, len(numeri)), k))
    definitiva = bool(st.playoff)
    ai_playoff = ({s.alta for s in st.playoff[0]} | {s.bassa for s in st.playoff[0]} if definitiva
                  else {k for g in sg.formato(L).gruppi(ordine) for k in g[:sg.formato(L).per_gruppo]})
    # LEG165: la 3-2-1 guarda anche il play-in (finché non si gioca, perde la peggio piazzata tra le prime due)
    perdente = cal.perdenti_play_in(st.play_in, sg.formato(L)) if definitiva else None
    lot = draft.in_lotteria(modo, ordine, ai_playoff, sg.formato(L), perdente)
    partecipanti, pesi = lot.partecipanti, lot.pesi
    riservate = {}
    if modo == draft.TRE_DUE_UNO:
        fatti = [r["ordine_draft"] for r in reversed(L.storico[-2:])]
        if st.ordine_draft and st.draft is not None and L.storico and L.storico[-1]["stagione"] == st.numero:
            fatti = fatti[1:]                       # il draft di questa stagione è già nello storico
        riservate = draft.riservate_321(fatti, partecipanti)
        probabilita = draft.prima_321(lot, riservate)
    else:
        totale = sum(pesi) or 1
        probabilita = [100.0 * w / totale for w in pesi]
    fatta = bool(st.ordine_draft) and st.draft is not None
    anno = sg.prossimo_draft(L)
    usa = usa_scelta(car) if fatta else {}

    def partecipante(i, k, w):
        d = {"club": club(car, k), "peso": w, "probabilita": round(probabilita[i], 1),
             "ha_scelta": ({"club": usa[(1, k)], "testo": car.nome(usa[(1, k)])} if (1, k) in usa
                           else chi_ha_scelta(car, k, 1, anno))}
        if modo == draft.TRE_DUE_UNO:
            d["retrocessa"] = i < lot.retrocesse
            if k in riservate:
                d["riservata"] = riservate[k]       # 2: non può avere la prima; 6: nessuna delle prime 5
        return d

    return {"attiva": True, "modo": modo, "nome": draft.NOMI_LOTTERIE[modo], "provvisoria": not definitiva,
            "scelte": lot.estratte, "anno": anno, "limite": lot.limite if lot.retrocesse else None,
            "partecipanti": [partecipante(i, k, w) for i, (k, w) in enumerate(zip(partecipanti, pesi))],
            "estratte": [club(car, k) for k in st.estratte],
            "ordine": [club(car, k) for k in st.ordine_draft],
            "torneo": torneo(car) if modo == draft.TORNEO else None,
            # le squadre nuove scelgono per quinte (LEG220): le ultime della lotteria slittano di tanti posti
            "rivelazione": rivelazione(car, len(partecipanti) + len(sg.nuove_in_lega(L))) if fatta else []}


# ---------------------------------------------------------------- riunioni di lega ed espansione (DEC93, DEC94)

def proposta_riunione(car, r, p):
    """Una proposta: che cosa cambia, da quando, a chi conviene; prima del voto l'aria che tira, dopo chi ha votato sì e
    chi no."""
    conviene, non_conviene = ru.ragioni(p)
    d = {"tema": p.tema, "nome": ru.NOMI[p.tema], "titolo": ru.titolo(p), "quando": ru.quando(p),
         "oggi": ru.testo_valore(p.tema, p.prima, r.squadre), "dopo": ru.testo_valore(p.tema, p.dopo, r.squadre),
         "conviene": conviene, "non_conviene": non_conviene, "approvata": p.approvata, "tua": p.utente,
         "decisa_da_te": p.forzata}
    if p.approvata is None:
        posizioni = {k: ru.posizione(r, p, k) for k in p.giudizi}
        d.update(orientamento=ru.orientamento(p, r.squadre), impegno=r.impegni.get(p.tema),
                 posizioni={x: sum(y == x for y in posizioni.values()) for x in ("si", "incerto", "no")})
        return d
    si, no = ([club(car, k) for k, x in sorted(p.voti.items()) if x is voto] for voto in (True, False))
    d.update(favorevoli=len(si), contrari=len(no), si=si, no=no, tuo=p.voti.get(car.numero),
             superata=ru.titolo(r.su(p.superata)) if p.superata else None)   # LEG271
    return d


def da_presentare(car, r, decido=False):
    """LEG230: le proposte che l'utente può presentare: per ogni tema la regola di oggi e i valori possibili, ognuno con a
    chi conviene e a chi no. decido (LEG237): quelle che può aggiungere quando decide lui."""
    esito = []
    prima = ru.di_oggi(car.lega.regole, r.squadre)
    for tema, valori in sg.presentabili(car.lega, decido).items():
        opzioni = []
        for x in valori:
            p = ru.Proposta(tema, prima[tema], x)
            conviene, non_conviene = ru.ragioni(p)
            opzioni.append({"titolo": ru.titolo(p), "dopo": ru.testo_valore(tema, x, r.squadre), "conviene": conviene,
                            "non_conviene": non_conviene, "quando": ru.quando(p),
                            **({"nuove": x, "partite": car.lega.regole.gironi * (r.squadre + x - 1)}
                               if tema == ru.ESPANSIONE else {})})   # LEG310
        esito.append({"tema": tema, "nome": ru.NOMI[tema], "gruppo": rg.GRUPPI[ru.GRUPPO[tema]],
                      "oggi": ru.testo_valore(tema, prima[tema], r.squadre), "opzioni": opzioni})
    return sorted(esito, key=lambda x: list(rg.GRUPPI.values()).index(x["gruppo"]))


def colloqui(car, tema):
    """LEG231: i club della lega davanti a una proposta, prima del voto: che cosa ne dicono, quanto è facile convincere
    chi non è d'accordo (con un colloquio o promettendo un voto) e com'è andata con chi l'utente ha già parlato."""
    r = car.lega.stagione.riunione if car.fase == "riunione" else None
    p = r.su(tema) if r is not None and not r.votata else None
    if p is None:
        raise ValueError("La lega non sta votando su questo")
    amici, righe = car.amici(), []
    for k in p.giudizi:
        fatto, altra, amico = r.colloqui.get(k), ru.in_cambio(r, p, k), k in amici
        d = {"club": club(car, k), "posizione": ru.posizione(r, p, k), "amico": amico, "colloquio": None,
             "possibilita": ru.possibilita(ru.probabilita(p, k, amico)), "scambio": None}
        if fatto is not None:
            d["colloquio"] = {"esito": fatto.esito, "qui": fatto.tema == tema, "su": ru.titolo(r.su(fatto.tema))}
        elif altra is not None:
            d["scambio"] = {"titolo": ru.titolo(altra), "voto": altra.voti[k],
                            "possibilita": ru.possibilita(ru.probabilita(p, k, amico, True))}
        righe.append(d)
    parole = [nome for _, nome in ru.POSSIBILITA]
    righe.sort(key=lambda d: (("incerto", "no", "si").index(d["posizione"]), parole.index(d["possibilita"]),
                              d["club"]["nome"]))
    return {**proposta_riunione(car, r, p), "servono": ru.servono(r.squadre), "squadre": r.squadre, "club": righe,
            "restano": ru.colloqui_massimi(r.squadre) - r.spesi}


def regole_oggi(car):
    """Le regole che la lega può votare, come sono oggi e, se cambiano, come saranno."""
    L = car.lega
    r, cx, n = L.regole, L.contesto, len(L.squadre)
    dopo = dataclasses.replace(r, **cx.riforme) if cx.riforme else r

    def in_piu(k):
        """LEG246: una regola in più, se oggi ha senso."""
        x = rg.REGOLE[k]
        prima, poi = getattr(r, x.campo), getattr(dopo, x.campo)
        if not ru.ha_senso(k, dopo, n) and prima == poi:
            return []
        return [{"tema": k, "nome": x.nome, "gruppo": rg.GRUPPI[x.gruppo], "oggi": x.testo(prima),
                 "dopo": x.testo(poi) if poi != prima else None}]

    def valori(x):
        f = cal.formato(n, x.playoff, x.play_in)
        return {ru.LOTTERIA: ru.testo_valore(ru.LOTTERIA, x.lotteria, n),
                ru.INCONTRI: ru.testo_valore(ru.INCONTRI, x.gironi, n),
                ru.PLAYOFF: ru.testo_valore(ru.PLAYOFF, (f.squadre_playoff, f.con_play_in), n)}
    oggi, poi = valori(r), valori(dopo)
    righe = [{"tema": k, "nome": ru.NOMI[k], "oggi": oggi[k], "dopo": poi[k] if poi[k] != oggi[k] else None}
             for k in oggi]
    con_tetto = r.tetto != ct.NESSUNO
    sale = "l'estate prossima quasi fermo" if cx.aumento < 0 else ru.testo_valore(ru.AUMENTO, cx.aumento, n)
    righe.append({"tema": ru.AUMENTO, "nome": ru.NOMI[ru.AUMENTO],
                  "oggi": r.tetto + (f", sale {ru.testo_valore(ru.AUMENTO, 0.0, n)}" if con_tetto else ""),
                  "dopo": sale if con_tetto and cx.aumento else None})
    righe.append({"tema": ru.CONTI, "nome": ru.NOMI[ru.CONTI], "oggi": ru.testo_valore(ru.CONTI, r.conti, n),
                  "dopo": ru.testo_valore(ru.CONTI, dopo.conti, n) if dopo.conti != r.conti else None})
    righe.append({"tema": ru.ESPANSIONE, "nome": "Squadre", "oggi": f"{n} squadre",
                  "dopo": f"{n + cx.nuove_squadre} squadre" if cx.nuove_squadre else None})
    for x in righe:
        x["gruppo"] = rg.GRUPPI[ru.GRUPPO[x["tema"]]]
    righe += [x for k in rg.REGOLE for x in in_piu(k)]
    return sorted(righe, key=lambda x: list(rg.GRUPPI.values()).index(x["gruppo"]))


def riunioni(car):
    """DEC93: la riunione di quest'estate (se c'è), le regole di oggi e i voti delle estati passate, dal più recente."""
    L = car.lega
    r = L.stagione.riunione if L.stagione is not None else None
    if r is not None and car.fase != "riunione" and not r.votata:
        r = None
    passate = [{"stagione": x.stagione, "proposte": [proposta_riunione(car, x, p) for p in x.proposte]}
               for x in reversed(L.riunioni) if x.votata]
    return {"aperta": car.fase == "riunione", "regole": regole_oggi(car), "passate": passate,
            "oggi": None if r is None else {"stagione": r.stagione, "squadre": r.squadre,
                                            "servono": ru.servono(r.squadre), "votata": r.votata,
                                            "da_presentare": [] if r.votata else da_presentare(car, r),
                                            "da_decidere": [] if r.votata else da_presentare(car, r, True),
                                            "presentata": any(p.utente for p in r.proposte),
                                            "colloqui": {"massimi": ru.colloqui_massimi(r.squadre),
                                                         "fatti": r.spesi},
                                            "proposte": [proposta_riunione(car, r, p) for p in r.proposte]}}


def espansione(car):
    """DEC94: il draft di espansione dell'estate. Prima: le squadre nuove e i giocatori da proteggere (con quelli
    proposti); dopo: chi hai perso, i crediti e le scelte di ogni squadra nuova."""
    L, u = car.lega, car.u
    e = L.stagione.espansione if L.stagione is not None else None
    if e is None:
        return {"attiva": False}
    cx, volte = L.contesto, L.regole.cassa.entrata / cs.ENTRATA
    nuove = [{**car.club(s), "tecnico": s.tecnico.nome if s.tecnico is not None else None} for s in e.nuove]
    esito = {"attiva": True, "fatta": e.fatta, "nuove": nuove}
    if not e.fatta:
        orizzonte = u.direttore.orizzonte

        def peso(g):   # come es.protetti, con le stime dell'utente e senza toccare il caso (DEC32)
            return (g.proiezione(orizzonte) + u.conoscenza.vista(g) + cb.potenziale_atteso(u, g)
                    + es.affare(g, cx.riferimento, cx.tetto))
        ordine = sorted(u.rosa, key=lambda g: (-peso(g), g.id))
        quanti = es.quanti_protetti(u)
        return {**esito, "quanti": quanti, "scelte_massime": es.SCELTE_MASSIME,
                "quota": round(volte * es.QUOTA * len(e.nuove), 2), "compenso": round(volte * es.COMPENSO, 2),
                "giocatori": [{**breve(car, g), "contratto": contratto(g), "proposto": i < quanti}
                              for i, g in enumerate(ordine)]}
    per_club = {s.numero: [] for s in e.nuove}
    for numero, (a, gid, da) in enumerate(e.scelte, start=1):
        g = L.giocatori[gid]
        per_club[a].append({**breve(car, g), "contratto": contratto(g), "da": club(car, da), "scelta": numero})
    persi = [{**x, "a": club(car, a)} for a, righe in per_club.items() for x in righe if x["da"]["numero"] == u.numero]
    return {**esito, "persi": persi, "crediti": e.crediti.get(u.numero, 0.0),
            "scelte": [{"club": x, "giocatori": per_club[x["numero"]]} for x in nuove]}


LETTURE = {
    "riunioni": riunioni, "colloqui": colloqui, "espansione": espansione, "provini": provini, "provini_liberi": provini_liberi,
    "rosa": rosa, "scheda": scheda, "tecnico": tecnico, "classifica": classifica, "calendario": calendario,
    "final_eight": final_eight, "playoff": playoff, "partita": partita, "serie": serie, "leader": leader,
    "premi": premi, "elenco": elenco, "anteprima_scambio": anteprima_scambio,
    "anteprima_scambio_multiplo": anteprima_scambio_multiplo, "storia": storia, "notizie": notizie,
    "tabellone_draft": tabellone_draft, "prossima_classe": prossima_classe, "lotteria": lotteria, "osservati": osservati,
    "mercato_cerca": mercato_cerca, "movimenti": movimenti, "contratti": contratti, "stipendi": stipendi,
    "bilancio": bilancio,
    "rapporto": rapporto, "resoconto": resoconto, "consigli": consigli, "statistiche_squadre": statistiche_squadre,
    "statistiche_giocatori": statistiche_giocatori, "risultati": risultati, "grafici": grafici,
    "classifica_forza": classifica_forza, "corsa_mvp": corsa_mvp, "mock_draft": mock_draft,
    "albo": albo_lega, "ritiri": ritiri, "confronto": confronto, "cerca_giocatori": cerca_giocatori, "rotazione": rotazione,
    "schemi": schemi, "piano": piano, "all_star": all_star, "summer": summer, "summer_liberi": summer_liberi,
}

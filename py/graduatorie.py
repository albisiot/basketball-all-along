"""Le graduatorie degli esperti (DEC127, DEC128; SPECIFICA, sezione 4, «Classifica di forza, corsa all'MVP e mock
draft»). Escono prima della stagione e si rifanno alla fine di ogni mese:

- classifica di forza (LEG275): le squadre dalla più forte; prima della stagione conta la rosa, poi sempre di più quello
  che si vede in campo;
- corsa all'MVP (LEG276): i primi 10 con il conto del premio (LEG120);
- mock draft (LEG277): ogni scelta del prossimo draft abbinata a un giovane, per stima, voci sul club e ruolo che manca;
  si rifà anche dopo la lotteria, e può sbagliare.

E a fine stagione l'allenatore dell'anno (DEC136, LEG294), che parte da quello che ci si aspettava prima della stagione.

Le guarda solo l'utente: non cambiano niente nella lega e non usano il suo caso (gli errori del mock draft hanno un seme
loro, dalla carriera e dalla stagione). Ogni uscita resta nella Stagione, così si vede chi sale e chi scende."""
import random
import statistics
from types import SimpleNamespace

import calendario as cal
import club
import draft
import mercato as mc
import statistiche as sts

FORZA, MVP, MOCK = "forza", "mvp", "mock"

# LEG275: la classifica di forza
GARE_CONVINCONO = 15        # dopo 15 partite la rosa e i risultati pesano uguale
PESO_MESE = 0.4             # nei risultati, quanto conta l'ultimo mese
SANI_MINIMO = 9             # con meno giocatori sani si guarda la rosa intera
CORSA = 10                  # LEG276: i posti della corsa all'MVP
# LEG277: gli errori degli esperti, in punti di stima: uno resta tutto l'anno, l'altro cambia a ogni uscita
ERRORE_ANNO, ERRORE_USCITA = 1.0, 0.5
# LEG294: l'allenatore dell'anno
QUOTA_PER_PUNTO = 0.032     # quota di vittorie in più per ogni punto di scarto atteso
ATTESE = (0.1, 0.9)         # nessuno è atteso sotto o sopra
PESO_SORPRESA = 1.5         # nel voto, le vittorie oltre le attese contro la quota di vittorie
QUOTA_PANCHINA = 0.6        # quante gare del suo club deve aver guidato
VOCI = 0.5                  # quanto contano le voci su che cosa pensa il club (non per quello dell'utente)


def vuote():
    return {FORZA: [], MVP: [], MOCK: []}


# ---------------------------------------------------------------- classifica di forza (LEG275)

def forza_rosa(s):
    """La forza della rosa di oggi con il tecnico, senza chi è fuori a lungo."""
    sani = [g for g in s.rosa if g.salute.fuori < mc.FUORI_LUNGO]
    if len(sani) < SANI_MINIMO:
        return s.forza_prevista()
    return club.con_rosa(s, sani).forza_prevista()


def margini(risultati, dalla=0):
    """{club: differenza punti media} nelle gare dopo la giornata «dalla»."""
    conto = {}
    for r in risultati:
        if r.giornata > dalla:
            for k, x in ((r.casa, r.punti_casa - r.punti_ospite), (r.ospite, r.punti_ospite - r.punti_casa)):
                conto.setdefault(k, []).append(x)
    return {k: statistics.fmean(v) for k, v in conto.items()}, {k: len(v) for k, v in conto.items()}


def punti_forza(squadre, risultati, ultima):
    """LEG275: {club: punti di scarto che gli esperti si aspettano contro una squadra media}: la rosa di oggi, e i
    risultati della stagione e dell'ultimo mese (dopo la giornata «ultima»), che pesano di più a ogni partita."""
    rose = {s.numero: forza_rosa(s) for s in squadre}
    media = statistics.fmean(rose.values())
    tutte, gare = margini(risultati)
    mese, _ = margini(risultati, ultima)
    esito = {}
    for k, forza in rose.items():
        attesa = cal.PUNTI_PER_FORZA * (forza - media)
        campo = (1 - PESO_MESE) * tutte.get(k, 0.0) + PESO_MESE * mese.get(k, tutte.get(k, 0.0))
        peso = gare.get(k, 0) / (gare.get(k, 0) + GARE_CONVINCONO)
        esito[k] = (1 - peso) * attesa + peso * campo
    return esito


def classifica_forza(squadre, st):
    fatte = st.graduatorie[FORZA]
    punti = punti_forza(squadre, st.risultati, fatte[-1]["giornata"] if fatte else 0)
    return {"giornata": st.giornata, "ordine": sorted(punti, key=lambda k: (-punti[k], k))}


# ---------------------------------------------------------------- corsa all'MVP (LEG276)

def corsa_mvp(stat, giocatori, giornata, quota):
    """I primi 10 per il voto dell'MVP fino a oggi, con il club e le cifre di oggi."""
    voci = []
    for i in sts.classifica_mvp(stat, giocatori, quota)[:CORSA]:
        x = stat.giocatori[i]
        s = stat.squadre[x["squadra"]]
        voci.append({"id": i, "club": x["squadra"], "cifre": sts.cifre_premio(x), "vinte": s["vinte"],
                     "perse": s["giocate"] - s["vinte"]})
    return {"giornata": giornata, "voci": voci}


# ---------------------------------------------------------------- allenatore dell'anno (DEC136, LEG294)

def attese(squadre):
    """LEG294: {club: quota di vittorie che ci si aspetta} dalla forza della rosa con il suo tecnico."""
    minimo, massimo = ATTESE
    return {k: min(massimo, max(minimo, 0.5 + QUOTA_PER_PUNTO * x)) for k, x in punti_forza(squadre, [], 0).items()}


def conta_panchina(panchine, k, tecnico, vinta):
    if tecnico is not None:
        x = panchine.setdefault(k, {}).setdefault(tecnico.id, [0, 0])
        x[0] += 1
        x[1] += vinta


def allenatore_anno(attesi, panchine):
    """LEG294: tra chi ha guidato almeno il 60% delle gare del suo club, il voto più alto: quota di vittorie più 1,5 volte
    quanto supera quella attesa. {id, club, vinte, perse, attese: vittorie attese nelle sue gare}, o None."""
    totale = max((sum(n for n, _ in x.values()) for x in panchine.values()), default=0)
    migliore = None
    for k, chi in panchine.items():
        for tid, (n, vinte) in chi.items():
            if n < QUOTA_PANCHINA * totale:
                continue
            voto = vinte / n + PESO_SORPRESA * (vinte / n - attesi[k])
            if migliore is None or (-voto, k) < migliore[0]:
                migliore = (-voto, k), {"id": tid, "club": k, "vinte": vinte, "perse": n - vinte, "attese": round(attesi[k] * n)}
    return migliore[1] if migliore else None


# ---------------------------------------------------------------- mock draft (LEG277)

def turni_previsti(squadre, anno, giri, in_piu=()):
    """I turni del draft se l'ordine fosse questo (giri: elenchi di club): chi usa ogni scelta, con protezioni e coppie
    (LEG162, LEG163), su una copia delle scelte."""
    copie = [SimpleNamespace(numero=s.numero, scelte=list(s.scelte)) for s in squadre]
    numeri = [[s.numero for s in giro] for giro in giri]
    per_numero = {x.numero: x for x in copie}
    possessori, _ = draft.risolvi_scelte(copie, anno, *[[per_numero[k] for k in giro] for giro in numeri], in_piu=len(in_piu))
    return draft.turni_annuali(giri, possessori, in_piu)


def abbina(turni, squadre, classe, seme, uscita):
    """LEG277: per ogni turno il giovane che gli esperti si aspettano: metà la stima pubblica con i loro errori, metà quello
    che si dice pensi il club, più quanto gli mancano il suo ruolo e la sua posizione (come LEG023), contando chi gli hanno
    già assegnato. Per il club dell'utente voci non ce ne sono: conta solo la stima pubblica."""
    def voto(g):
        return (club.stima_pubblica(g) + random.Random(f"{seme}|{g.id}").gauss(0, ERRORE_ANNO)
                + random.Random(f"{seme}|{uscita}|{g.id}").gauss(0, ERRORE_USCITA))
    voti = {g.id: voto(g) for g in classe}
    candidati = draft.Candidati(classe, lambda g: voti[g.id])
    rose = {}
    esito = []
    for giro, origine, chi in turni:
        s = rose.get(chi)
        if s is None:
            s = rose[chi] = club.con_rosa(squadre[chi], list(squadre[chi].rosa))
        copertura = s.copertura()
        ammessi = [g for r in draft.ruoli_ammessi(s) for g in candidati.migliori(r)] or candidati.rimasti()
        if not ammessi:
            break
        voci = 0.0 if s.utente else VOCI
        g = max(ammessi, key=lambda g: ((1 - voci) * voti[g.id] + (voci * club.interesse(s, g) if voci else 0.0)
                                        + club.peso_mancanza(s, g, copertura), g.id))
        candidati.presi.add(g.id)
        s.rosa.append(g)
        esito.append((giro, origine, chi, g.id))
    return esito


def mock_draft(turni, squadre, st, seme, uscita):
    return {"giornata": st.giornata, "uscita": uscita,
            "scelte": abbina(turni, {s.numero: s for s in squadre}, st.classe, f"{seme}|mock|{st.numero}", uscita)}

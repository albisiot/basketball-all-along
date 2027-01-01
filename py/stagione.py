"""La stagione come elenco di passi con un nome (DEC11; SPECIFICA, sezione 4, «Ordine delle fasi di una
stagione»). L'ordine è scritto solo qui: la simulazione senza utente esegue tutti i passi, l'app (gioco.py) si ferma
dove decide l'utente (DEC31). Con Regole.motore le gare le gioca il motore partita, altrimenti si estraggono dalla
forza.

I passi lunghi si possono giocare a pezzi: le giornate (gioca_giornate), i turni della Final Eight
(giornata_final_eight), le giornate di play-in e playoff (giornata_playoff), le scelte del draft annuale
(scelta_draft). Il passo poi finisce quello che resta, con le stesse funzioni.

Le finestre di scambi (metà stagione ed estate) si aprono nel loro passo e si chiudono al passo dopo: in mezzo l'app
lascia all'utente proposte, controproposte e proposte ricevute (funzioni della sezione «mercato e scambi»). Il
computer non decide per il club dell'utente esoneri, tecnico, staff, piani, intensità, mandato, discorsi, priorità,
rinnovi e offerte: le funzioni dell'utente stanno nelle sezioni di ogni sistema.

Le funzioni che riassumono la stagione (riassunto) non applicano regole. In una carriera con l'utente ogni gara lascia
il suo dettaglio per l'app (registra_gara, DEC32); la simulazione senza utente non ne tiene.
"""
import collections
import dataclasses
import functools
import json
import math
import random
import statistics
import zlib
from datetime import timedelta

import albo
import all_star as asg
import summer as sm
import allenamento as al
import calendario as cal
import bilancio as bl
import cassa as cs
import club
import conoscenza as cn
import contratti as ct
import contromosse as cm
import costanti as c
import direttore as dr
import draft
import espansione as es
import figli as fg
import formazione as fm
import giocatori as gm
import graduatorie as gd
import intesa as it
import lega as lg
import mercato as mc
import nba
import nomi
import nomi_club as nc
import partita as pt
import presidente as pd
import provini as pv
import regolamento as rg
import riunioni as ru
import rivali as rv
import salute as sl
import scambi as sc
import schemi as sk
import spogliatoio as sp
import staff as sf
import statistiche as sts
import tattica as tt
import umore as um
import tecnici as tc
import viaggi as vg
import weekend as wk

# competizioni di cui si tengono le statistiche quando gioca il motore
REGULAR, FINAL_EIGHT, PLAY_IN, PLAYOFF, FINALI = "regular", "final_eight", "play_in", "playoff", "finali"
TORNEO = "torneo"                       # LEG261: torneo per la prima scelta
SENZA_SQUALIFICHE = (FINAL_EIGHT, TORNEO)
# DEC32: dettagli delle gare per l'app
GIRI_PRIME_FIRME = 2       # LEG309: firme di ogni club del computer prima della prima partita, al massimo
CRONACHE_UTENTE = 10       # gare dell'utente che tengono cronaca e andamento (le altre il tabellino)
TABELLINO_MASSIMO = 100_000   # LEG319: byte di un tabellino aperto (ora sono circa 2.000), se il file è rovinato
VOCI_TABELLINO = ("minuti", "punti", "t2f", "t2t", "t3f", "t3t", "tlf", "tlt", "rimbalzi_offensivi",
                  "rimbalzi_difensivi", "assist", "recuperi", "stoppate", "palle_perse", "falli", "piu_meno",
                  "valutazione")
DURATE_UTENTE = (1, 2, 3, 4, 5)                 # LEG032, LEG051, DEC41: stagioni dei contratti di tecnico e staff
# LEG069: errore del direttore nel prevedere l'effetto di una richiesta, con competenza 0 (punti di valore)
ERRORE_MANDATO = 0.8
QUINTETTI_MANDATO = ("Classico", "Piccolo", "Due lunghi")   # «Senza ruoli» lo sceglie solo il tecnico
SENSO_UNICO = 1.0          # controllo: uno scambio è a senso unico se un club ci perde più di 1 punto con i valori veri


def numeri(lega):
    return [s.numero for s in lega.squadre]


def quante_squadre(lega):
    """Le squadre che giocano la stagione in corso: quelle entrate d'estate (LEG217) contano dalla prossima."""
    st = lega.stagione
    return len(st.record) if st is not None and st.record else len(lega.squadre)


def formato(lega):
    """Coppa di metà stagione secondo il numero di squadre (LEG007, DEC35), playoff e play-in come scelti a inizio
    carriera (LEG008, DEC51) o votati dalla lega (LEG216)."""
    r = lega.regole
    return cal.formato(quante_squadre(lega), r.playoff, r.play_in, r.primo_turno, r.scelta_avversario,
                       lega.contesto.est if r.conference else ())


def fissa_conference(lega):
    """LEG259: a inizio stagione, con le conference votate, chi sta a Est e chi a Ovest, secondo la città; si rifà solo
    quando cambiano i club. Senza conference l'elenco è vuoto."""
    cx, r = lega.contesto, lega.regole
    if not r.conference or not cal.conference_possibili(len(lega.squadre), r.playoff, r.play_in):
        cx.est = ()
    elif len(cx.est) != (len(lega.squadre) + 1) // 2:
        cx.est = nc.a_est({s.numero: s.nome for s in lega.squadre})


def nel_gruppo(lega, ordine, k):
    """La classifica che dà i posti ai playoff al club k: quella della lega o, con le conference, la sua (LEG259)."""
    return next(g for g in formato(lega).gruppi(ordine) if k in g)


def posto_playoff(lega, k):
    """Il posto del club k nella classifica che dà i posti ai playoff, dopo l'ultima giornata (0 se non c'è)."""
    st = lega.stagione
    if k not in st.provvisoria:
        return 0
    if not formato(lega).conference:
        return st.provvisoria[k]
    return nel_gruppo(lega, sorted(st.provvisoria, key=st.provvisoria.get), k).index(k) + 1


def quota_premi(lega):
    """LEG260: la parte delle partite della squadra che serve per i premi e per i leader della stagione."""
    return lega.regole.presenze_premi / 100.0


def tagli(lega):
    """LEG074: posizioni dopo le quali cambia qualcosa: dopo i playoff diretti e dopo il play-in (6 e 10, o 2 e 6
    sotto le 16 squadre; con altri playoff, DEC51, i loro; senza play-in le due coincidono)."""
    f = formato(lega)
    return f.dirette, f.play_in


def tagli_importanza(lega):
    """LEG172: i posti dopo i quali cambia qualcosa per l'importanza di una partita: quelli di LEG074 e l'ultimo con il
    fattore campo nel primo turno dei playoff."""
    return sorted({formato(lega).per_gruppo // 2, *tagli(lega)})


def distacchi(lega, k):
    """LEG172: le partite di distacco del club k da ogni taglio della classifica: dalla prima esclusa se è dentro,
    dall'ultima qualificata se è fuori. Vuoto prima della prima giornata."""
    st = lega.stagione
    if not st.provvisoria or not st.giornata:
        return []
    ordine = nel_gruppo(lega, sorted(st.provvisoria, key=st.provvisoria.get), k)

    def bilancio(n):
        return 2 * st.record[n][0] - giocate(lega, n)
    posto, mio = ordine.index(k) + 1, bilancio(k)
    return [abs(mio - bilancio(ordine[t] if posto <= t else ordine[t - 1])) / 2 for t in tagli_importanza(lega)]


def importanza_gara(lega, s, avversario, competizione, diff=0.0, turno=None):
    """DEC74, LEG172: quanto conta la gara per il club s, a giudizio del suo tecnico: (livello, motivo). Non usa il caso e
    non cambia niente. diff: punti di forza in più rispetto all'avversario, campo compreso (solo in regular season)."""
    st = lega.stagione
    if competizione == REGULAR:
        a, b = s.numero, avversario.numero
        esito = tt.importanza_regular(posto_playoff(lega, a), posto_playoff(lega, b), distacchi(lega, a),
                                      distacchi(lega, b), mancano(lega, a), gironi(lega) * (len(lega.squadre) - 1), diff)
        return tt.tra_rivali(*esito) if rv.livello(lega.rivali, a, b) else esito
    if competizione == PLAY_IN:
        return tt.DECISIVA, "gara secca per i playoff"
    if turno == cal.FINALE:
        return tt.DECISIVA, "è una finale"
    if competizione == FINAL_EIGHT:
        return tt.IMPORTANTE, "gara secca di coppa"
    if competizione == TORNEO:
        return tt.IMPORTANTE, "gara secca per la prima scelta"
    serie = next((x for x in st.tabellone_playoff.turno if {x.alta, x.bassa} == {s.numero, avversario.numero}), None)
    if serie is not None and max(serie.vittorie(serie.alta), serie.vittorie(serie.bassa)) == st.tabellone_playoff.servono() - 1:
        return tt.DECISIVA, "la serie può finire"
    return tt.IMPORTANTE, "gara dei playoff"


def meta(lega):
    """Giornate della prima metà della regular season: con due incontri il girone d'andata, n − 1 giornate (n con un
    numero dispari di squadre, DEC35); con 3 o 4 incontri (DEC60) la metà delle giornate, per difetto."""
    return len(lega.stagione.calendario) // 2


QUOTE_SCADENZA = {rg.DUE_TERZI: 2 / 3, rg.FINE: 5 / 6}   # LEG255: parte della regular season


PREMIO_CREDITI = 3.0                                     # LEG256: crediti a chi vince la coppa, per il livello


def scadenza(lega):
    """LEG255: la giornata dopo la quale si chiudono gli scambi della stagione: a metà, o più tardi se la lega l'ha
    votato."""
    quota, prima = QUOTE_SCADENZA.get(lega.regole.scadenza), meta(lega)
    return prima if quota is None else max(prima + 1, round(quota * len(lega.stagione.calendario)))


def scade_dopo(lega):
    """Vero se gli scambi vanno avanti anche dopo metà stagione (LEG255)."""
    return scadenza(lega) > meta(lega)


def giocate(lega, k):
    """Gare di regular season già giocate dal club k: con un numero dispari di squadre ogni giornata uno riposa."""
    st = lega.stagione
    if quante_squadre(lega) % 2 == 0:
        return st.giornata
    return sum(1 for g in st.calendario[:st.giornata] for coppia in g if k in coppia)


def gironi(lega):
    """DEC60: incontri tra due club in regular season (2 nelle carriere di prima)."""
    return getattr(lega.regole, "gironi", 2)


def mancano(lega, k):
    """Gare di regular season che restano al club k: gironi·(n − 1) in tutto (DEC60)."""
    return gironi(lega) * (len(lega.squadre) - 1) - giocate(lega, k)


def forze(lega):
    """Forza di gara: rotazione della stagione più l'effetto del tecnico di oggi (LEG018, LEG030)."""
    return {s.numero: s.rotazione.forza + tc.effetto(s.tecnico) for s in lega.squadre}


def tecnico_in_panchina(lega, s):
    """Il tecnico del club o, se manca, il traghettatore (LEG030, LEG034)."""
    return s.tecnico or tc.traghettatore(lega.contesto.medie_filosofia, lega.dati.dimensioni)


def preparazione(lega, s):
    """LEG052: preparazione combinata del tecnico in panchina e del preparatore."""
    return sl.preparazione(tecnico_in_panchina(lega, s).competenze.get("preparazione_fisica", sl.CENTRO_STAFF),
                           sf.valore(s, sf.PREPARATORE, "prevenzione"))


def giovani_pronti(lega, s):
    """LEG253: chi occupa un posto per i giovani e può ancora giocare: in regular season, fino a metà delle partite."""
    st = lega.stagione
    if not s.giovani or st is None or not st.calendario:
        return []
    fatte = st.statistiche[REGULAR].giocatori if REGULAR in st.statistiche else {}
    return [g for g in s.giovani if partite_giovane(lega) > fatte.get(g.id, {}).get("partite", 0)]


def partite_giovane(lega):
    """LEG253: quante partite può giocare al massimo un giovane fuori rosa."""
    return int(len(lega.stagione.calendario) * mc.PARTITE_GIOVANE)


def disponibili(s, squalifiche, giovani=()):
    """LEG061: chi può giocare la gara; se restano meno di 5 giocatori, giocano anche gli squalificati e poi gli
    infortunati che rientrano prima. giovani: chi può giocare senza essere in rosa (LEG253)."""
    pronti = [g for g in [*s.rosa, *giovani] if sl.disponibile(g, squalifiche)]
    if len(pronti) < c.IN_CAMPO:
        altri = sorted((g for g in s.rosa if g not in pronti), key=lambda g: (g.salute.fuori, g.id))
        pronti += altri[:c.IN_CAMPO - len(pronti)]
    return pronti


def in_campo(lega, s):
    """LEG068, LEG210: il tecnico in panchina com'è dopo il mandato del club e con gli schemi in uso; si rifà quando
    cambia il tecnico, il mandato o uno schema, e con lui la formazione."""
    st = lega.stagione
    tecnico = tecnico_in_panchina(lega, s)
    x = st.in_campo.get(s.numero)
    if x is None or x.tecnico.id != tecnico.id:
        x = st.in_campo[s.numero] = con_schemi(tt.applica_mandato(tecnico, s.mandato, ascolto(lega, s)),
                                               schemi_club(lega, s))
        st.chiavi.pop(s.numero, None)
        if s.mandato is not None and s.mandato.richieste():
            st.mandati[s.numero] = (s.mandato, x.esito)
    return x


# ---------------------------------------------------------------- schemi e gerarchie (DEC91, DEC92)

def con_schemi(campo, x):
    """LEG210: il tecnico in campo con l'attacco e la difesa in uso."""
    campo.tecnico = dataclasses.replace(campo.tecnico, sistema=x.in_uso(True), difesa=x.in_uso(False))
    return campo


def grezzi_club(lega, s):
    """LEG211: quanto la rosa intera ha quello che ogni schema chiede."""
    f = fm.prepara(s.nome, s.rosa, tecnico_in_panchina(lega, s), lega.dati)
    return sk.grezzi(f.giocatori)


def profilo_schemi(lega):
    """LEG211: media e scarto di ogni schema tra i club: quelli di inizio o metà stagione, o come sono ora."""
    st = lega.stagione
    if st is not None and st.profilo:
        return st.profilo
    return sk.profilo([grezzi_club(lega, s) for s in lega.squadre if len(s.rosa) >= c.IN_CAMPO])


def schemi_club(lega, s, scrivi=True):
    """LEG210: gli schemi del club con il tecnico di oggi. Con un tecnico nuovo si riparte: quello che chiedeva
    l'utente a quello di prima cade, e lui sceglie. scrivi falso: una lettura, non cambia la carriera (DEC32)."""
    tecnico = tecnico_in_panchina(lega, s)
    if s.schemi is not None and s.schemi.tecnico == tecnico.id:
        return s.schemi
    x = sk.nuovi(tecnico)
    if scrivi:
        sk.scheda(tecnico)
        s.schemi = x
        if lega.stagione is not None and lega.regole.motore:
            scelta_schemi(lega, s)
    return x


def scelta_schemi(lega, s):
    """LEG210: il tecnico sceglie attacco e difesa per la rosa di oggi, a inizio e a metà stagione e quando arriva. Il
    suo errore viene dal seme della carriera, non dal caso della lega."""
    st, x, tecnico = lega.stagione, s.schemi, tecnico_in_panchina(lega, s)
    if len(s.rosa) < c.IN_CAMPO:
        return
    adatti = sk.adattamento(grezzi_club(lega, s), profilo_schemi(lega))
    meta_ = st.giornata > 0
    x.attacco, x.difesa = sk.scelta_del_tecnico(
        x, tecnico, adatti, lambda nome: sp.impronta(lega.seme, "schema", st.numero, meta_, s.numero, nome))
    rifai_campo(lega, s)


def rifai_campo(lega, s):
    """Tecnico e formazione si rifanno alla prossima gara."""
    if lega.stagione is not None:
        lega.stagione.in_campo.pop(s.numero, None)
        lega.stagione.chiavi.pop(s.numero, None)


def schemi_inizio(lega):
    """LEG209, LEG210: a inizio stagione i tecnici possono arrivare con uno schema in più, le squadre hanno dimenticato
    qualcosa e ogni tecnico sceglie. Restituisce {numero del club: schema imparato}."""
    st, imparati = lega.stagione, {}
    st.profilo = {}
    st.profilo = profilo_schemi(lega)
    for s in lega.squadre:
        x, t = schemi_club(lega, s), tecnico_in_panchina(lega, s)
        s.contro = {}                  # LEG226: un piano vale una stagione
        sk.nuova_stagione(x, t)
        if s.tecnico is not None and st.numero > 1:
            nome = sk.estate(t, *(sp.impronta(lega.seme, voce, st.numero, t.id) for voce in ("impara", "che cosa")))
            if nome is not None:
                imparati[s.numero] = nome
                if x.studio == nome:
                    x.studio = None
                x.progressi.pop(nome, None)
        scelta_schemi(lega, s)
    return imparati


def schemi_settimana(lega, s, pratica):
    """LEG209, LEG210: dopo una giornata la squadra assimila gli schemi in uso e il tecnico li impara meglio."""
    st = lega.stagione
    imparato = sk.giornata(schemi_club(lega, s), tecnico_in_panchina(lega, s), pratica)
    if imparato is not None:
        st.storie.append((st.giornata, s.numero, "schema_imparato", (imparato,)))


def scegli_schema(lega, s, attacco, nome):
    """LEG210: l'utente chiede al tecnico un attacco (attacco vero) o una difesa tra quelli che conosce; None = decide
    lui."""
    x, tecnico = schemi_club(lega, s), tecnico_in_panchina(lega, s)
    voce = "attacco" if attacco else "difesa"
    if nome is None:
        x.voluti.pop(voce, None)
    elif nome not in sk.noti(tecnico, attacco):
        raise ValueError(f"{tecnico.nome} non conosce «{nome}»: puoi farglielo studiare")
    else:
        x.voluti[voce] = nome
    rifai_campo(lega, s)


def studia_schema(lega, s, nome):
    """LEG209: il tecnico dell'utente studia uno schema che non conosce, uno alla volta; None = smette. Quello che ha
    già imparato resta."""
    x, tecnico = schemi_club(lega, s), tecnico_in_panchina(lega, s)
    if s.tecnico is None:
        raise ValueError("Serve un tecnico: il traghettatore non impara schemi nuovi")
    if nome is not None and nome not in sk.ATTACCHI and nome not in sk.DIFESE:
        raise ValueError(f"Schema sconosciuto: {nome}")
    if nome in sk.conosce(tecnico):
        raise ValueError(f"{tecnico.nome} conosce già «{nome}»")
    x.studio = nome


def scegli_gerarchie(s, gerarchie):
    """LEG212: l'utente decide prima, seconda e terza scelta, chi porta palla e chi tira nel finale; vuote = decide il
    gioco, come sempre."""
    if gerarchie is None or gerarchie.vuote():
        s.gerarchie = None
        return
    problema = sk.problema_gerarchie(gerarchie, {g.id for g in s.rosa})
    if problema:
        raise ValueError(problema)
    s.gerarchie = gerarchie


def gerarchie_club(s):
    """LEG212: le gerarchie dell'utente senza chi non è più in rosa; None nei club del computer."""
    return sk.senza(s.gerarchie, {g.id for g in s.rosa}) if s.utente and s.gerarchie is not None else None


def schemi_in_gara(lega, s, f, adatti, x):
    """LEG211, LEG212: i punti degli schemi e le gerarchie nella formazione della gara."""
    tecnico = tecnico_in_panchina(lega, s)

    def punti(nome):
        return sk.punti(tecnico, nome, adatti[nome], sk.assimilazione(x, tecnico, nome))
    f.punti_attacco = punti(x.in_uso(True))
    f.punti_difese = {n: punti(n) for n in sk.noti(tecnico, False)}
    sk.in_campo(gerarchie_club(s), f)


# ---------------------------------------------------------------- piano per l'avversario e situazioni (DEC96, DEC97)

def piano_tecnico(lega, s, avversario, formazione_avversaria):
    """LEG226: il piano che il tecnico di s prepara contro questa formazione. Il suo errore viene dal seme della
    carriera: contro lo stesso club è uguale per tutta la stagione."""
    numero = lega.stagione.numero
    return cm.del_tecnico(tecnico_in_panchina(lega, s).competenze, formazione_avversaria,
                          lambda voce: sp.impronta(lega.seme, "piano", numero, s.numero, avversario.numero, voce))


def piano_utente(s, avversario):
    """LEG226: quello che l'utente ha deciso contro questo club, senza chi ha lasciato le due rose; None = niente."""
    if not s.utente:
        return None
    return cm.senza(s.contro.get(avversario.numero), {g.id for g in s.rosa}, {g.id for g in avversario.rosa})


def scegli_piano(s, avversario, piano):
    """LEG226: il piano dell'utente contro un club, per tutte le gare della stagione; vuoto = decide il tecnico."""
    if avversario is s:
        raise ValueError("Il piano si prepara contro un altro club")
    if piano.vuoto():
        s.contro.pop(avversario.numero, None)
        return
    problema = cm.problema_piano(piano, {g.id for g in s.rosa}, {g.id for g in avversario.rosa})
    if problema:
        raise ValueError(problema)
    s.contro[avversario.numero] = piano


def scegli_situazioni(s, situazioni):
    """LEG227-LEG229: il quintetto del finale, il pressing da sotto e la zona a partita in corso che vuole l'utente."""
    problema = cm.problema_situazioni(situazioni, {g.id for g in s.rosa})
    if problema:
        raise ValueError(problema)
    s.situazioni = None if situazioni.vuote() else situazioni


def situazioni_club(s):
    """Le situazioni dell'utente senza chi non è più in rosa; None nei club del computer."""
    x = s.situazioni if s.utente else None
    if x is None:
        return None
    rosa = {g.id for g in s.rosa}
    x = dataclasses.replace(x, finale=tuple(i for i in x.finale if i in rosa))
    return None if x.vuote() else x


def contromosse_in_gara(lega, s, avversario, f, fa):
    """LEG223-LEG229: scrive nella formazione della gara il piano contro l'avversario e le situazioni."""
    cm.in_campo(cm.completo(piano_utente(s, avversario), piano_tecnico(lega, s, avversario, fa)), f)
    tecnico, adatti = tecnico_in_panchina(lega, s), lega.stagione.adatti[s.numero]
    costi = {n: sk.punti(tecnico, n, adatti[n], 0.0) for n in (pt.ZONA, pt.PRESSING) if n not in f.punti_difese}
    cm.situazioni_in_campo(situazioni_club(s), f, f.punti_difese, costi)


def richieste_formazione(lega, f, tecnico):
    """LEG067: le tendenze che il tecnico chiede a ognuno, nel suo posto (o nella sua posizione) e nel suo compito."""
    regole, compiti, medie = lega.dati.dimensioni, lega.dati.compiti, lega.contesto.medie_tendenze
    return {x.id: tt.richieste(x.posto or x.posizione, x.compito, tecnico.dimensioni, regole, compiti, medie)
            for x in f.giocatori}


def rotazione_utente(s, importanza):
    """LEG174: le indicazioni dell'utente per una gara di questa importanza, o None se decide tutto il tecnico."""
    return tt.rotazione_scelta(s.rotazioni, importanza) if s.utente else None


def scegli_rotazione(s, quale, indicazioni):
    """LEG174 (DEC75): l'utente dice al tecnico la rotazione di sempre («tutte») o quella delle gare importanti e
    decisive («importanti»); None la toglie. Vuota decide il tecnico: la seconda resta, così nelle gare importanti non
    vale quella di sempre."""
    if quale not in tt.ROTAZIONI:
        raise ValueError(f"Rotazione sconosciuta: {quale}")
    if indicazioni is None or indicazioni.vuote() and (quale == tt.TUTTE or tt.TUTTE not in s.rotazioni):
        s.rotazioni.pop(quale, None)
        if quale == tt.TUTTE and tt.IMPORTANTI in s.rotazioni and s.rotazioni[tt.IMPORTANTI].vuote():
            del s.rotazioni[tt.IMPORTANTI]   # decide sempre il tecnico: la seconda vuota non serve più
        return
    problema = tt.problema_indicazioni(indicazioni, {g.id for g in s.rosa})
    if problema:
        raise ValueError(problema)
    s.rotazioni[quale] = indicazioni


def formazione_gara(lega, s, competizione, importanza=tt.NORMALE, tappa=None):
    """LEG061, LEG173: la formazione della gara secondo la sua importanza, con i soli disponibili meno chi riposa (solo
    in regular season). Si rifà solo quando cambiano i giocatori, il tecnico o l'importanza. Energia, bonus e rischio
    di ogni giocatore vengono dalla sua salute; al bonus si aggiungono adesione (LEG067) e morale (LEG072); la
    formazione riceve l'intesa delle coppie (LEG064). tappa: riposo e viaggio della gara (LEG287, LEG288)."""
    st = lega.stagione
    pronti = disponibili(s, competizione not in SENZA_SQUALIFICHE,
                         giovani_pronti(lega, s) if competizione == REGULAR else ())
    indicazioni = rotazione_utente(s, importanza)
    decisi = indicazioni.decisi() if indicazioni is not None else frozenset()
    riposano = tt.a_riposo(pronti, importanza, decisi) if competizione == REGULAR else []
    if riposano:
        pronti = [g for g in pronti if g not in riposano]
    campo = in_campo(lega, s)
    tecnico = campo.tecnico
    chiave = (tuple(g.id for g in pronti), tecnico.id, importanza, indicazioni)
    if st.chiavi.get(s.numero) != chiave:
        f = st.formazioni[s.numero] = fm.prepara(s.nome, pronti, tecnico, lega.dati, importanza, campo.giovani,
                                                indicazioni)
        st.richieste[s.numero] = richieste_formazione(lega, f, tecnico)
        st.forze_formazioni[s.numero] = fm.forza(f)
        st.migliori[s.numero] = c.rotazione(pronti, lambda g: g.valore).forza
        if not st.profilo:   # salvataggi di prima degli schemi: una volta sola
            st.profilo = profilo_schemi(lega)
        st.adatti[s.numero] = sk.adattamento(sk.grezzi(f.giocatori), st.profilo)
        st.chiavi[s.numero] = chiave
    f = st.formazioni[s.numero]
    richieste, comp, morale = st.richieste[s.numero], tecnico.competenze, tt.effetto_morale(s.morale)
    gambe = vg.peso(tappa)
    for x in f.giocatori:
        g = lega.giocatori[x.id]
        x.energia, bonus, x.rischio, x.recidiva = sl.per_la_gara(g)
        x.tendenze = g.tendenze_attuali()
        riduzione = it.riduzione_stile(it.familiarita_con(lega.intesa, x.id, tecnico.id))
        adesione = tt.adesione(x.tendenze, richieste[x.id], comp, riduzione, campo.dissonanza)
        x.bonus = bonus + adesione + morale + um.effetto(g.umore) - gambe   # DEC45, LEG151
        if competizione == REGULAR:
            st.adesioni[0] += adesione
            st.adesioni[1] += 1
            st.adesioni[2] += adesione < -2.0
    f.intesa = it.per_la_formazione(lega.intesa, [x.id for x in f.giocatori], lega.dati)
    f.prevenzione = sl.prevenzione(preparazione(lega, s))
    schemi_in_gara(lega, s, f, st.adatti[s.numero], schemi_club(lega, s))
    st.importanze.append((competizione, s.numero, importanza, len(riposano)))
    if competizione == REGULAR:
        for somme, forza in ((st.forze_gare, st.forze_formazioni), (st.forze_disponibili, st.migliori)):
            somma = somme.setdefault(s.numero, [0.0, 0])
            somma[0] += forza[s.numero]
            somma[1] += 1
        st.conteggi["gare_squadra"] = st.conteggi.get("gare_squadra", 0) + 1
        st.conteggi["assenze_infortunio"] = (st.conteggi.get("assenze_infortunio", 0)
                                             + sum(1 for g in s.rosa if g.salute.fuori > 0))
    return f


def dopo_gara(lega, s, tabellino, competizione, tappe=None):
    """Dopo ogni gara della squadra: salute (LEG053-LEG058, con l'intensità degli allenamenti, LEG077) e disciplina
    (LEG060). tappe: il programma del club in regular season: da lì i giorni e il viaggio fino alla prossima gara."""
    st = lega.stagione
    f = st.formazioni[s.numero]
    carico = al.intensita(s.intensita)
    giorni, km = fino_alla_prossima(st, tappe, st.giornata + 1) if tappe else (1.0, 0)
    eventi = sl.dopo_gara(s.tutti, {i: r["minuti"] for i, r in tabellino.items()},
                          {i for i, r in tabellino.items() if r["infortunio"]},
                          pt.intensita_difesa(f.dimensioni, f.difesa), preparazione(lega, s),
                          sf.valore(s, sf.MEDICO, "riabilitazione"), sf.valore(s, sf.MEDICO, "diagnosi"), lega.rnd,
                          squalifiche=competizione not in SENZA_SQUALIFICHE, recupero=carico.recupero,
                          allenamento=carico.allenamento, giorni=giorni, km=km)
    st.infortuni += [(competizione, s.numero) + e for e in eventi]
    conta = None if competizione in SENZA_SQUALIFICHE else "regular" if competizione == REGULAR else "playoff"
    for i, r in tabellino.items():
        if r["tecnici"] or r["flagrante_grave"]:
            giornate = sl.disciplina(lega.giocatori[i], r["tecnici"], r["flagrante_grave"], conta, lega.rnd)
            if giornate:
                st.squalifiche.append((competizione, s.numero, i, giornate))


def gare(lega, competizione, playoff=False):
    """La funzione che gioca una gara della competizione: gioca(casa, ospite, neutro, turno) → (punti di casa, punti
    dell'ospite, supplementari). Con il motore ogni partita ha un seme estratto dal caso della lega, le formazioni
    tengono conto di infortuni e squalifiche, il tabellino va nelle statistiche e poi nella salute; senza, il
    risultato si estrae dalla forza (LEG018)."""
    st = lega.stagione
    registro = lega.utente is not None

    def ricorda(casa, ospite, punti, turno):   # LEG265: scontri diretti e gare secche
        rv.gara(lega.rivali, casa, ospite, punti[0] > punti[1], competizione, turno == cal.FINALE)

    if not lega.regole.motore:
        estrai = cal.da_forze(forze(lega), lega.rnd)

        def da_forza(casa, ospite, neutro=False, turno=None):
            esito = estrai(casa, ospite, neutro, turno)
            ricorda(casa, ospite, esito, turno)
            return esito
        return da_forza

    tappe = programmi(lega) if competizione == REGULAR else {}

    def gioca(casa, ospite, neutro=False, turno=None):
        a, b = lega.per_numero[casa], lega.per_numero[ospite]
        ta, tb = tappe.get(casa, {}), tappe.get(ospite, {})
        sentita = rv.MORALE[rv.livello(lega.rivali, casa, ospite)]
        campo = 0.0 if neutro else cal.FATTORE_CAMPO / cal.PUNTI_PER_FORZA
        prevista = forza_gara(lega, a) - forza_gara(lega, b) + campo
        giudizi = [importanza_gara(lega, s, altro, competizione, d, turno)
                   for s, altro, d in ((a, b, prevista), (b, a, -prevista))]
        if competizione == REGULAR:
            for i, (s, altro, d) in enumerate(((a, b, prevista), (b, a, -prevista))):
                priorita = priorita_gara(lega, s, altro, d)
                if priorita != tt.NORMALE:
                    st.priorita.append((st.giornata + 1, s.numero, priorita))
                giudizi[i] = (tt.con_priorita(giudizi[i][0], priorita, s.utente), giudizi[i][1])
        for s in (a, b):
            st.intensita.append((competizione, s.numero, intensita_gara(lega, s, competizione)))
        fa = formazione_gara(lega, a, competizione, giudizi[0][0], ta.get(st.giornata + 1))
        fb = formazione_gara(lega, b, competizione, giudizi[1][0], tb.get(st.giornata + 1))
        ritorni = ex_in_gara(lega, fa, b, False) + ex_in_gara(lega, fb, a, not neutro)
        diff = forza_formazione(lega, a) - forza_formazione(lega, b) + campo
        for f, s, d in ((fa, a, diff), (fb, b, -diff)):
            approccio, giusto, f.bonus, f.ritmo = tt.piano_partita(st.in_campo[s.numero].tecnico.competenze, d,
                                                                    lega.rnd)
            st.piani.append((competizione, s.numero, approccio, giusto))
        contromosse_in_gara(lega, a, b, fa, fb)
        contromosse_in_gara(lega, b, a, fb, fa)
        esito = pt.gioca_partita(fa, fb, lega.rnd.getrandbits(32), neutro=neutro, playoff=playoff, registro=registro)
        if registro:
            registra_gara(lega, competizione, casa, ospite, esito, turno, [livello for livello, _ in giudizi],
                          [(cm.stella(altra).id, f.marcatore, f.raddoppio, f.lasciato) for f, altra in ((fa, fb), (fb, fa))])
        sts.registra(st.statistiche.setdefault(competizione, sts.Statistiche()), esito, casa, ospite)
        if competizione == REGULAR:
            asg.registra(st.periodi, st.giornata + 1, esito, casa, ospite)
        if competizione == PLAYOFF and turno == cal.FINALE:
            sts.registra(st.statistiche.setdefault(FINALI, sts.Statistiche()), esito, casa, ospite)
        dopo_gara(lega, a, esito.tabellino[0], competizione, ta)
        dopo_gara(lega, b, esito.tabellino[1], competizione, tb)
        attesa = cal.probabilita_vittoria(diff, neutro=True)
        vinta = esito.punti[0] > esito.punti[1]
        a.morale = tt.dopo_gara(a.morale, vinta, attesa, sentita)
        b.morale = tt.dopo_gara(b.morale, not vinta, 1.0 - attesa, sentita)
        ricorda(casa, ospite, esito.punti, turno)
        if registro and lega.utente.numero in (casa, ospite):
            righe = {**esito.tabellino[0], **esito.tabellino[1]}
            st.ex_in_campo += [(casa, ospite, i, altro, come, righe[i]["punti"]) for i, altro, come in ritorni
                               if i in righe and righe[i]["minuti"] > 0]
        st.conteggi["cambi_difesa"] = (st.conteggi.get("cambi_difesa", 0) + esito.squadre[0]["cambi_difesa"]
                                       + esito.squadre[1]["cambi_difesa"])
        if competizione == REGULAR:
            for tabellino in esito.tabellino:
                it.registra(lega.intesa, {i: r["minuti"] for i, r in tabellino.items()})
        return esito.punti[0], esito.punti[1], esito.supplementari
    return gioca


def ex_in_gara(lega, f, avversario, in_trasferta):
    """LEG267: gli ex di «avversario» nella formazione f, con il loro bonus. in_trasferta: se si gioca in casa del club che
    hanno lasciato. Restituisce [(id, il club lasciato, come)]."""
    m, trovati = lega.rivali, []
    if not m.addii:
        return trovati
    for x in f.giocatori:
        come = rv.ex(m, x.id, avversario.numero, lega.stagione.numero)
        if come is not None:
            x.bonus += rv.bonus(come, in_trasferta, sp.carattere(lega.seme, x.id))
            trovati.append((x.id, avversario.numero, come))
    return trovati


def chiave_gara(lega, competizione, casa, ospite, turno=None):
    """DEC32: la chiave di una gara per l'app, prima di giocarla: r<giornata>-<casa>-<ospite> in regular season,
    f<turno>-<casa>-<ospite> nella Final Eight, i<gara>-<casa>-<ospite> nel play-in (1 la 7-8, 2 la 9-10, 3 l'ottavo
    posto; sotto le 16 squadre 3-4, 5-6 e quarto posto), p<turno>-<alta>-<bassa>-<gara> nei playoff, con alta la
    meglio piazzata; t<turno>-<casa>-<ospite> nel torneo per la prima scelta (LEG261)."""
    st = lega.stagione
    if competizione == REGULAR:
        return f"r{st.giornata + 1}-{casa}-{ospite}"
    if competizione == FINAL_EIGHT:
        return f"f{len(st.tabellone_final_eight.turni)}-{casa}-{ospite}"
    if competizione == TORNEO:
        return f"t{len(st.torneo.turni) + 1}-{casa}-{ospite}"
    if competizione == PLAY_IN:
        return f"i{formato(lega).turni_play_in.index(turno) + 1}-{casa}-{ospite}"
    t = st.tabellone_playoff
    s = next(s for s in t.turno if {s.alta, s.bassa} == {casa, ospite})
    return f"{chiave_serie(t, s)}-{len(s.gare) + 1}"


def chiave_serie(t, s):
    """DEC32: p<turno>-<alta>-<bassa> per una serie dei playoff."""
    turno = next(k for k, serie in enumerate(t.turni, start=1) if s in serie)
    return f"p{turno}-{s.alta}-{s.bassa}"


def registra_gara(lega, competizione, casa, ospite, esito, turno=None, importanze=None, piani=None):
    """DEC32, DEC155: il dettaglio di una gara per l'app (solo nelle carriere con l'utente, non applica regole). Si
    tengono tabellino e statistiche di tutte le gare della stagione, dal giorno dopo compatti (LEG319); cronaca e
    andamento delle ultime 10 gare dell'utente e di tutte quelle dell'ultima giornata."""
    st = lega.stagione
    u = lega.utente
    mia = u is not None and u.numero in (casa, ospite)
    for d in reversed(st.dettagli.values()):
        if "compatto" in d:       # le gare sono in ordine: quelle prima lo sono già
            break
        if d["giorno"] < st.giorno:
            compatta(d)
    mie = [d for d in st.dettagli.values() if d["utente"] and d["cronaca"] is not None] if mia else []
    for d in mie[:max(0, len(mie) + mia - CRONACHE_UTENTE)]:
        if d["giorno"] < st.giorno:
            d["cronaca"] = d["andamento"] = None
    st.dettagli[chiave_gara(lega, competizione, casa, ospite, turno)] = {
        "competizione": competizione, "giorno": st.giorno, "casa": casa, "ospite": ospite, "utente": mia,
        "importanze": importanze, "piani": piani, **dettaglio(esito)}
    albo.registra_gara(st.massimi, st.numero, st.giorno, competizione, casa, ospite, tuple(esito.punti), esito.tabellino)


def compatta(d):
    """LEG319: il tabellino e le statistiche di squadra di una gara passata in pochi byte (circa 600 invece di 1.500): in
    una stagione le gare sono centinaia e la carriera si salva a ogni azione. Delle gare degli altri se ne vanno cronaca
    e andamento. È testo JSON e non un pickle, perché una carriera può arrivare da un file di chiunque (DEC119)."""
    d["compatto"] = zlib.compress(json.dumps([d.pop("tabellino"), d.pop("squadre")], separators=(",", ":")).encode())
    if not d["utente"]:
        d["cronaca"] = d["andamento"] = None


def tabellini(d):
    """I tabellini delle due squadre e le loro statistiche (pt.VOCI_SQUADRA) di una gara, compatta o no."""
    if "compatto" not in d:
        return d["tabellino"], d["squadre"]
    return json.loads(zlib.decompressobj().decompress(d["compatto"], TABELLINO_MASSIMO))


def dettaglio(esito):
    """DEC32: punteggio, statistiche di squadra, tabellino, cronaca e andamento di una gara, per l'app."""
    return {"punti": tuple(esito.punti), "parziali": [tuple(p) for p in esito.parziali],
            "supplementari": esito.supplementari,
            "squadre": tuple(tuple(s[v] for v in pt.VOCI_SQUADRA) for s in esito.squadre),
            "tabellino": tuple(tuple((i, r["titolare"], *(r[v] for v in VOCI_TABELLINO), bool(r["infortunio"]),
                                      bool(r["espulso"])) for i, r in t.items()) for t in esito.tabellino),
            "cronaca": esito.cronaca, "andamento": esito.andamento}


def forza_gara(lega, s):
    """Forza prevista prima della gara: rotazione della stagione più l'effetto del tecnico (LEG018, LEG030)."""
    return s.rotazione.forza + tc.effetto(s.tecnico)


def forza_formazione(lega, s):
    """Forza dei giocatori della gara più l'effetto del tecnico in panchina (per il piano partita e il morale)."""
    return lega.stagione.forze_formazioni[s.numero] + tc.effetto(lega.stagione.in_campo[s.numero].tecnico)


def priorita_gara(lega, s, avversario, diff):
    """LEG074: la priorità della gara: quella scelta dall'utente, o quella del direttore del computer."""
    if s.utente:
        return s.priorita
    st = lega.stagione
    stelle = sorted(disponibili(s, True), key=lambda g: (-g.valore, g.id))[:tt.STELLE]
    st.condizioni_stelle += [g.salute.condizione for g in stelle]
    return tt.priorita_computer(s.direttore.competenza, posto_playoff(lega, s.numero),
                                posto_playoff(lega, avversario.numero), tagli(lega), mancano(lega, s.numero),
                                diff, any(tt.stella_stanca(g) for g in stelle), lega.rnd)


def scegli_priorita(s, priorita):
    """LEG074: la priorità dell'utente per le prossime gare di regular season."""
    if priorita not in tt.PRIORITA:
        raise ValueError(f"priorità sconosciuta: {priorita}")
    s.priorita = priorita


# ---------------------------------------------------------------- intesa, mandato e discorsi

def allinea_intesa(lega, estate=False):
    """LEG062, LEG065: coppie dei club e familiarità con il tecnico in panchina, come sono ora. D'estate gli
    svincolati tengono coppie e familiarità finché non trovano un club: chi rifirma con il club di prima non perde
    niente; a inizio stagione chi è ancora svincolato le lascia, come chi cambia club."""
    liberi = {g.id for g in lega.liberi} if estate else frozenset()
    it.allinea(lega.intesa, [(s.numero, [g.id for g in s.tutti]) for s in lega.squadre],
               {s.numero: tecnico_in_panchina(lega, s).id for s in lega.squadre}, lega.dati, liberi)
    ricorda_rose(lega)


def ricorda_rose(lega, come=rv.CEDUTO):
    """LEG267: chi è arrivato e chi se n'è andato, com'è ora. D'estate conta la stagione che viene."""
    st = lega.stagione
    rv.aggiorna(lega.rivali, [(s.numero, s.tutti) for s in lega.squadre], lega.liberi,
                st.numero + bool(st.classifica) if st is not None else lega.contesto.stagione,
                lega.contesto.riferimento, come)


def settimana(lega):
    """LEG063, LEG065, LEG066: fine della giornata: le tendenze di chi è nella formazione si spostano verso quelle
    chieste dal tecnico, poi crescono intesa e familiarità; la settimana in rosa vale secondo l'intensità degli
    allenamenti (LEG077)."""
    st = lega.stagione
    fattori, qi = {}, {}
    for s in lega.squadre:
        comp = in_campo(lega, s).tecnico.competenze
        pratica = al.intensita(s.intensita).pratica
        fattori[s.numero] = (comp.get("comunicazione", 50.0), comp.get("insegnamento_tattico", 50.0), pratica)
        richieste = st.richieste.get(s.numero, {})
        for g in s.tutti:
            qi[g.id] = g.aree["QI"] + g.delta_aree()["QI"]
            if g.id in richieste:
                it.adatta(g, richieste[g.id], it.pratica(lega.intesa, g.id, pratica), fattori[s.numero][1])
        schemi_settimana(lega, s, pratica)
    it.settimana(lega.intesa, fattori, qi)


def umore_giornata(lega):
    """DEC45, LEG150-LEG152: dopo ogni giornata di regular season l'umore di chi è nelle rose si sposta verso il
    bersaglio delle sue cause. I minuti sono quelli dell'ultima formazione del club: chi non c'era (infortunato,
    squalificato, a riposo) tiene la causa dei minuti di prima. Le richieste di cessione vanno in Stagione.cessioni.
    Leader, rapporti, promesse e media (DEC82, DEC83) sono tre cause in più, e nel club dell'utente le gerarchie
    (DEC92, LEG213); il carattere pesa tutte (LEG187)."""
    st = lega.stagione
    rif = lega.contesto.riferimento
    amici_partiti(lega)
    strisce = strisce_di(lega)
    for s in lega.squadre:
        f = st.formazioni.get(s.numero)
        minuti = {x.id: x.minuti for x in f.giocatori} if f is not None else {}
        richieste = st.richieste.get(s.numero, {})
        campo = in_campo(lega, s)
        posti = {g.id: i for i, g in enumerate(sorted(s.rosa, key=lambda g: (-g.valore, g.id)))}
        vinte, fatte = st.record[s.numero][0], giocate(lega, s.numero)
        if s.utente:
            controlla_promesse(lega, s, minuti)
            controlla_richieste(lega, s, minuti)
        promesse = punti_promesse(st) if s.utente else {}
        gerarchie = s.gerarchie = gerarchie_club(s)
        s.situazioni = situazioni_club(s)
        pressione_media(lega, s, strisce.get(s.numero, 0))
        comunicazione = campo.tecnico.competenze.get("comunicazione", 50.0)
        leader, amici, attriti = spogliatoio_giornata(lega, s, posti)
        for g in s.rosa:
            if g.id in minuti:
                per_minuti = um.per_minuti(minuti[g.id], um.minuti_attesi(g.valore - rif), g.eta)
            else:
                per_minuti = g.cause[0] if g.cause else 0.0
            adesione = None
            if minuti.get(g.id) and g.id in richieste:
                riduzione = it.riduzione_stile(it.familiarita_con(lega.intesa, g.id, campo.tecnico.id))
                adesione = tt.adesione(g.tendenze_attuali(), richieste[g.id], campo.tecnico.competenze, riduzione,
                                       campo.dissonanza)
            k = g.contratto
            cause = (per_minuti, um.per_risultati(vinte, fatte, g.eta, posti[g.id] < um.STELLE),
                     um.per_contratto(k.stipendio, mc.richiesta(g, rif, lega.contesto.tetto), k.esordiente)
                     if k is not None else 0.0,
                     um.per_tecnico(adesione),
                     sp.per_spogliatoio(0.0 if g.id == s.leader else leader, len(amici[g.id]), len(attriti[g.id])),
                     promesse.get(g.id, 0.0),
                     sp.per_media(s.pressione, comunicazione, posti[g.id] < um.STELLE),
                     sk.umore(gerarchie, g.id, posti[g.id]))
            quale = sp.carattere(lega.seme, g.id)
            esito = um.settimana(g, (cause[0], *sp.pesa(quale, cause)[1:]) if g.id not in minuti else
                                 sp.pesa(quale, cause))   # chi era fuori tiene la causa dei minuti, già pesata
            if esito is not None:
                st.cessioni.append((st.giornata, s.numero, g.id, esito))
                if esito == "chiede":
                    st.conteggi["richieste_cessione"] = st.conteggi.get("richieste_cessione", 0) + 1
            if g.umore < um.SCONTENTO:
                st.conteggi["giornate_scontente"] = st.conteggi.get("giornate_scontente", 0) + 1
            st.conteggi["giornate_umore"] = st.conteggi.get("giornate_umore", 0) + 1


# ---------------------------------------------------------------- spogliatoio, promesse e media (DEC82, DEC83)

def strisce_di(lega):
    """Numero del club → vittorie (+) o sconfitte (−) di fila in regular season."""
    esito, chiuse = {}, set()
    for r in reversed(lega.stagione.risultati):
        for k, vinta in ((r.casa, r.punti_casa > r.punti_ospite), (r.ospite, r.punti_ospite > r.punti_casa)):
            if k in chiuse:
                continue
            x = esito.get(k, 0)
            if x and (x > 0) != vinta:
                chiuse.add(k)
            else:
                esito[k] = x + (1 if vinta else -1)
        if len(chiuse) == len(lega.squadre):
            break
    return esito


def amici_partiti(lega):
    """LEG189: chi dopo l'ultima giornata aveva un amico che nel frattempo ha lasciato il club ci resta male subito."""
    st = lega.stagione
    for gid, (numero, amici) in st.amici.items():
        g = lega.giocatori[gid]
        if g.squadra != numero:
            continue
        for x in sorted(amici):
            if lega.giocatori[x].squadra != numero:
                g.umore = um.limita(g.umore + sp.AMICO_PARTITO)
                st.storie.append((st.giornata, numero, "amico_partito", (gid, x)))


def spogliatoio_giornata(lega, s, posti):
    """LEG188, LEG189: il leader di oggi e i rapporti nella rosa. Restituisce (punti del leader per i compagni, amici,
    attriti)."""
    st = lega.stagione
    nuovo = sp.scegli_leader(lega.seme, s.rosa, posti, s.leader)
    if nuovo != s.leader:
        s.leader = nuovo
        if nuovo is not None:
            st.storie.append((st.giornata, s.numero, "leader", (nuovo,)))
    amici, attriti = sp.rapporti(lega.seme, [g.id for g in s.rosa], lega.intesa.coppie)
    for g in s.rosa:
        st.amici[g.id] = (s.numero, frozenset(amici[g.id]))
        for x in attriti[g.id]:
            k = it.chiave(g.id, x)
            if k not in st.attriti:
                st.attriti.add(k)
                st.storie.append((st.giornata, s.numero, "attrito", k))
    return (sp.punti_leader(lega.giocatori[nuovo].umore) if nuovo is not None else 0.0), amici, attriti


def pressione_media(lega, s, striscia):
    """LEG191: la pressione dei media sul club si sposta di un quarto verso il suo bersaglio."""
    st = lega.stagione
    mancate = sum(p.stato == sp.MANCATA for p in st.promesse) if s.utente else 0
    obiettivo = sp.bersaglio_pressione(dr.distanza(s.direttore, st.provvisoria[s.numero]), striscia,
                                       sum(g.cessione for g in s.rosa), mancate, st.giornata)
    prima = s.pressione
    s.pressione += sp.PASSO_PRESSIONE * (obiettivo - s.pressione)
    if prima < sp.ALLARME <= s.pressione:
        st.storie.append((st.giornata, s.numero, "pressione", ()))


def punti_promesse(st):
    """LEG190: id → la causa «promesse»: conta l'ultima fatta, ma una mancata resta per tutta la stagione."""
    esito = {}
    for p in st.promesse:
        if esito.get(p.id) != sp.PUNTI_PROMESSA[sp.MANCATA]:
            esito[p.id] = sp.PUNTI_PROMESSA[p.stato]
    return esito


def promesse_possibili(lega, s, g):
    """LEG190: i tipi di promessa che oggi l'utente può fare a un suo giocatore; elenco vuoto se non può."""
    st = lega.stagione
    if (not lega.regole.motore or st is None or not st.calendario or st.classifica or g.squadra != s.numero
            or not st.giornata or not g.cause or sum(p.stato == sp.APERTA for p in st.promesse) >= sp.MASSIMO_APERTE
            or any(p.id == g.id and p.stato in (sp.APERTA, sp.MANCATA) for p in st.promesse)):
        return []
    fatte = {p.tipo for p in st.promesse if p.id == g.id}
    resta, esito = len(st.calendario) - st.giornata, []
    if g.cause[0] < 0 and resta >= sp.GARE_MINUTI and g.salute.fuori == 0:
        esito.append(sp.MINUTI)
    if g.cessione and st.giornata < scadenza(lega):
        esito.append(sp.CESSIONE)
    if g.cause[1] < 0:
        if st.giornata < scadenza(lega):
            esito.append(sp.RINFORZO)
        if resta >= sp.GARE_MINUTI:
            esito.append(sp.PLAYOFF)
    return [t for t in esito if t not in fatte]


def prometti(lega, s, g, tipo):
    """LEG190: l'utente fa una promessa a un suo giocatore. Restituisce la promessa."""
    if tipo not in sp.PROMESSE:
        raise ValueError(f"Promessa sconosciuta: {tipo}")
    if tipo not in promesse_possibili(lega, s, g):
        raise ValueError("Questa promessa ora non si può fare")
    st = lega.stagione
    fine = len(st.calendario)
    p = sp.Promessa(g.id, tipo, st.giornata, {sp.CESSIONE: min(st.giornata + sp.GIORNATE_CESSIONE, scadenza(lega)),
                                              sp.RINFORZO: scadenza(lega)}.get(tipo, fine))
    if tipo == sp.MINUTI:
        p.minuti = sp.minuti_da_promettere(um.minuti_attesi(g.valore - lega.contesto.riferimento))
    if tipo == sp.RINFORZO:
        p.presenti = frozenset(x.id for x in s.rosa)
    st.promesse.append(p)
    return p


def controlla_promesse(lega, s, minuti=None, fine=False):
    """LEG190: dopo ogni giornata (minuti: quelli della formazione, per id) e a fine regular season: le promesse
    mantenute, mancate o cadute perché il giocatore non è più nel club."""
    st = lega.stagione
    in_rosa = {g.id: g for g in s.rosa}

    def chiudi(p, esito):
        if esito is None:
            p.stato = sp.ANNULLATA
        else:
            sp.decidi(p, esito, in_rosa.get(p.id), s.rosa)
            st.storie.append((st.giornata, s.numero, "promessa_" + p.stato, (p.id, p.tipo)))
    for p in st.promesse:
        if p.stato != sp.APERTA:
            continue
        if p.id not in in_rosa:
            ceduto = lega.giocatori[p.id].squadra is not None
            chiudi(p, True if p.tipo == sp.CESSIONE and ceduto else None)
        elif p.tipo == sp.MINUTI:
            if minuti and p.id in minuti:
                p.somma += minuti[p.id]
                p.gare += 1
            if p.gare >= sp.GARE_MINUTI or fine:
                chiudi(p, p.somma / p.gare >= p.minuti - 0.5 if p.gare >= sp.GARE_MINUTI_MINIME else None)
        elif p.tipo == sp.RINFORZO:
            migliori = sorted(s.rosa, key=lambda g: (-g.valore, g.id))[:sp.ROTAZIONE_RINFORZO]
            if any(g.id not in p.presenti for g in migliori):
                chiudi(p, True)
            elif st.giornata > p.scadenza or fine:
                chiudi(p, False)
        elif p.tipo == sp.CESSIONE and (st.giornata > p.scadenza or fine):
            chiudi(p, False)
        elif p.tipo == sp.PLAYOFF and fine:
            chiudi(p, in_corsa(lega, s.numero))


def puo_conferenza(lega):
    """LEG191: tra quante giornate l'utente può parlare ai giornalisti (0 = ora), o None se non può."""
    st = lega.stagione
    if not lega.regole.motore or st is None or not st.calendario or not st.giornata or st.classifica:
        return None
    return max(0, st.conferenze[-1][0] + sp.ATTESA_CONFERENZA - st.giornata) if st.conferenze else 0


def conferenza(lega, s, tono):
    """LEG191: l'utente parla ai giornalisti. Restituisce (pressione prima, dopo)."""
    if tono not in sp.TONI:
        raise ValueError(f"Tono sconosciuto: {tono}")
    if puo_conferenza(lega) != 0:
        raise ValueError(f"Con i giornalisti parli una volta ogni {sp.ATTESA_CONFERENZA} giornate di regular season")
    _, _, pressione, fiducia, umore = sp.TONI[tono]
    prima = s.pressione
    s.pressione = max(0.0, s.pressione + pressione)
    s.direttore.fiducia = max(1.0, s.direttore.fiducia + fiducia) if fiducia else s.direttore.fiducia
    for g in s.rosa:
        punti = umore + (sp.EFFETTO_STIMOLO.get(sp.carattere(lega.seme, g.id), 0.0) if tono == sp.STIMOLA else 0.0)
        g.umore = um.limita(g.umore + punti)
    lega.stagione.conferenze.append((lega.stagione.giornata, tono))
    return prima, s.pressione


def valore_formazione(lega, s, campo, pronte):
    """LEG069: valore medio della rotazione che il tecnico schiererebbe con la rosa intera, pesato sui minuti: valore
    nel posto più adesione (senza familiarità né salute). pronte: le formazioni già preparate per questo club e questo
    tecnico; un mandato le cambia solo con il quintetto e con i giovani, non con le dimensioni."""
    chiave = campo.tecnico.quintetto, campo.giovani
    if chiave not in pronte:
        pronte[chiave] = fm.prepara(s.nome, s.rosa, campo.tecnico, lega.dati, tt.NORMALE, campo.giovani)
    f = pronte[chiave]
    richieste = richieste_formazione(lega, f, campo.tecnico)
    comp = campo.tecnico.competenze
    adesione = sum(x.minuti * tt.adesione(x.tendenze, richieste[x.id], comp, 1.0, campo.dissonanza)
                   for x in f.giocatori)
    return fm.forza(f) + adesione / c.MINUTI_SQUADRA


def mandato_computer(lega, s):
    """LEG069: il mandato del direttore del computer: più minuti ai giovani se guarda ad almeno 4 stagioni; poi il
    quintetto tipo e una dimensione, ognuno se il guadagno previsto (con un errore che cala con la competenza)
    supera 0,1 + 0,8·(1 − competenza/100)."""
    d, tecnico = s.direttore, tecnico_in_panchina(lega, s)
    errore = ERRORE_MANDATO * (1.0 - d.competenza / 100.0)
    soglia, pronte = tt.soglia_mandato(d.competenza), {}

    def valore(m):
        return valore_formazione(lega, s, tt.applica_mandato(tecnico, m), pronte)

    m = tt.Mandato(giovani=d.orizzonte >= tt.ORIZZONTE_GIOVANI and any(g.eta <= tt.ETA_GIOVANI for g in s.rosa))
    base = valore(m)
    quintetti = [(valore(tt.Mandato(q, None, m.giovani)) - base + lega.rnd.gauss(0.0, errore), q)
                 for q in QUINTETTI_MANDATO if q != tecnico.quintetto]
    guadagno, quintetto = max(quintetti)
    if guadagno > soglia:
        m.quintetto = quintetto
        base = valore(m)
    dimensioni = [(valore(tt.Mandato(m.quintetto, (dim, verso), m.giovani)) - base + lega.rnd.gauss(0.0, errore),
                   (dim, verso)) for dim in sorted(tecnico.dimensioni) for verso in (1, -1)]
    guadagno, dimensione = max(dimensioni)
    if guadagno > soglia:
        m.dimensione = dimensione
    return m


def dai_mandato(lega, s, mandato):
    """LEG068: il mandato dell'utente al tecnico, dalla prossima gara. Restituisce l'esito: richiesta → quota
    accettata."""
    s.mandato = mandato
    if lega.stagione is not None:
        lega.stagione.in_campo.pop(s.numero, None)
        return in_campo(lega, s).esito
    return tt.applica_mandato(tecnico_in_panchina(lega, s), mandato, ascolto(lega, s)).esito


def momento(lega):
    """LEG073: il momento dei discorsi: girone d'andata, di ritorno o prima dei playoff."""
    st = lega.stagione
    if st.giornata >= len(st.calendario):
        return tt.PRIMA_DEI_PLAYOFF
    return tt.ANDATA if st.giornata < meta(lega) else tt.RITORNO


def situazione(lega, s):
    """(distanza dall'obiettivo, gare di regular season che mancano, vicino al limite dell'obiettivo) secondo la
    classifica provvisoria."""
    st = lega.stagione
    posizione = st.provvisoria.get(s.numero, s.direttore.obiettivo[0])
    return (dr.distanza(s.direttore, posizione), mancano(lega, s.numero),
            tt.vicino_al_limite(s.direttore.obiettivo, posizione))


def puo_parlare(lega, s):
    """LEG073: se s può parlare alla squadra nel momento di oggi: uno per girone e uno prima dei playoff (per chi li
    gioca, play-in compreso)."""
    st = lega.stagione
    m = momento(lega)
    if any(x[0] == m and x[2] == s.numero for x in st.discorsi):
        return False
    return m != tt.PRIMA_DEI_PLAYOFF or in_corsa(lega, s.numero)


def parla(lega, s, tono):
    """LEG073: discorso alla squadra nel momento di oggi. Restituisce la variazione del morale, o None se in questo
    momento non si può parlare."""
    if tono not in tt.TONI:
        raise ValueError(f"tono sconosciuto: {tono}")
    if not puo_parlare(lega, s):
        return None
    st = lega.stagione
    m = momento(lega)
    distanza, mancano, vicino = situazione(lega, s)
    delta = tt.discorso(tono, s.morale, distanza, mancano, vicino, in_campo(lega, s).tecnico.competenze, lega.rnd)
    s.morale = tt.limita(s.morale + delta)
    st.discorsi.append((m, st.giornata, s.numero, tono, delta))
    return delta


def discorsi_computer(lega):
    """LEG073 per i club del computer: dalla quarta giornata del girone parlano quando un tono promette molto, o
    comunque nelle ultime due; prima dei playoff parlano sempre."""
    st = lega.stagione
    m, n = momento(lega), meta(lega)
    nel_girone = st.giornata if m == tt.ANDATA else st.giornata - n
    if m != tt.PRIMA_DEI_PLAYOFF and nel_girone < tt.ATTESA_DISCORSO:
        return
    ultime = m == tt.PRIMA_DEI_PLAYOFF or nel_girone >= n - tt.ULTIME_DEL_GIRONE
    fatti = {x[2] for x in st.discorsi if x[0] == m}
    for s in lega.squadre:
        if s.utente or s.numero in fatti:
            continue
        distanza, mancano, vicino = situazione(lega, s)
        if tt.vuole_parlare(s.morale, distanza, mancano, vicino, ultime):
            parla(lega, s, tt.tono_computer(s.direttore.competenza, s.morale, distanza, mancano, vicino, lega.rnd))


# ---------------------------------------------------------------- allenamento e conoscenza

def insegnamento(lega, s):
    """Insegnamento tecnico del tecnico in panchina (piani individuali, LEG076)."""
    return tecnico_in_panchina(lega, s).competenze.get("insegnamento_tecnico", sl.CENTRO_STAFF)


def piani_inizio(lega):
    """LEG076, LEG078: a inizio stagione i club del computer scelgono i piani individuali e ripartono da
    un'intensità normale; quelli dell'utente perdono i piani che non valgono più."""
    medie, pesi = lega.contesto.medie_tre, lega.dati.pesi_aree
    for s in lega.squadre:
        if s.utente:
            al.pulisci(s, {g.id: g for g in s.rosa}, medie)
        else:
            al.scegli(s, lega.rnd, s.direttore.competenza, medie, pesi, insegnamento(lega, s))
            s.intensita = al.NORMALE


def intensita_gara(lega, s, competizione):
    """LEG077: prima di ogni gara il tecnico di un club del computer sceglie l'intensità degli allenamenti fino alla
    gara dopo, guardando i 9 migliori disponibili; quella dell'utente resta la sua."""
    if s.utente:
        return s.intensita
    migliori = sorted(disponibili(s, True), key=lambda g: (-g.valore, g.id))[:al.MIGLIORI]
    ids = [g.id for g in migliori]
    coppie = [it.coppia(lega.intesa, a, b, lega.dati) for k, a in enumerate(ids) for b in ids[k + 1:]]
    media = statistics.fmean(coppie) if coppie else it.BASE
    s.intensita = al.intensita_computer(tecnico_in_panchina(lega, s), migliori, media, competizione != REGULAR)
    return s.intensita


def piani_settimana(lega):
    """LEG076: fine della giornata di regular season: ogni piano di chi è in rosa e sano conta una settimana."""
    st = lega.stagione
    for s in lega.squadre:
        if s.piani:
            al.conta_settimana(st.allenamento, s, al.peso_settimana(insegnamento(lega, s), s.intensita))


def scegli_intensita(s, intensita):
    """LEG077: l'intensità degli allenamenti dell'utente, dalla prossima gara."""
    if intensita not in al.INTENSITA:
        raise ValueError(f"intensità sconosciuta: {intensita}")
    s.intensita = intensita


def dai_piano(lega, s, gid, tipo, pos=None):
    """LEG076: piano individuale dell'utente per un giocatore della sua rosa (al posto di quello che aveva)."""
    al.assegna(s, lega.giocatori[gid], tipo, lega.contesto.medie_tre, pos)


def da_osservare(lega, s):
    """LEG081: gli incarichi dell'utente che si possono ancora fare: non chi si è ritirato o è arrivato nel suo club."""
    return [i for i in s.incarichi if i not in lega.giocatori
            or not (lega.giocatori[i].ritirato or lega.giocatori[i].squadra == s.numero)]


def osserva_giornata(lega):
    """LEG272: a ogni giornata di regular season gli incarichi dell'utente vanno avanti di un pezzo, in parti uguali
    fino all'ultima giornata: chi si osserva dalla prima ha il rapporto finito alla fine della regular season."""
    for s in lega.squadre:
        for i in da_osservare(lega, s):
            draft.avanza_incarico(s, lega.giocatori[i], 1 / len(lega.stagione.calendario), lega.dati.nazioni)


def scegli_incarichi(lega, s, ids):
    """LEG081: i giocatori che l'utente vuole far osservare a fine stagione (al massimo 20, fuori dalla sua rosa);
    gli incarichi che restano li sceglie il capo osservatore."""
    ids = list(dict.fromkeys(ids))
    if len(ids) > cn.INCARICHI:
        raise ValueError(f"al massimo {cn.INCARICHI} incarichi")
    for i in ids:
        g = lega.giocatori.get(i)
        if g is None or g.ritirato or g.squadra == s.numero:
            raise ValueError(f"giocatore da non osservare: {i}")
    s.incarichi = ids


# ---------------------------------------------------------------- mercato e scambi

GIORNATE_CLASSIFICA = 10  # DEC54: in stagione le scelte si prevedono dalla classifica dalla 10ª giornata


def ordine_di_oggi(lega):
    """DEC54: la classifica (numeri) che dice quanto valgono le scelte: quella di metà stagione se c'è, altrimenti quella
    dell'ultima giornata; None nelle prime 10 giornate. Se gli scambi vanno avanti dopo metà stagione (LEG255) conta
    sempre l'ultima giornata."""
    st = lega.stagione
    if st.classifica_meta and (st.giornata <= meta(lega) or not scade_dopo(lega)):
        return st.classifica_meta
    if st.giornata < GIORNATE_CLASSIFICA:
        return None
    return sorted(st.provvisoria, key=lambda k: (st.provvisoria[k], k))


def quadro_scambi(lega, meta, rnd=None):
    """LEG093-LEG094: quello che serve alle valutazioni della finestra: scelte previste (in estate e fino alla 10ª
    giornata dalla forza delle rose, poi dalla classifica: quella di metà stagione se c'è, altrimenti quella
    dell'ultima giornata, DEC54), costo d'inserimento per club (affiatamento della rotazione sopra 55, per la parte di
    stagione che resta, diviso l'orizzonte del direttore) e assenze per infortunio. meta: la finestra della stagione
    in corso. Il quadro ricorda la giornata. rnd: un caso a parte, se non è quello della lega (LEG296)."""
    st = lega.stagione
    gare = len(st.calendario)
    classifica = None
    if meta:
        rimaste, pausa = max(1, gare - st.giornata), 0
        frazione = rimaste / gare
        ordine = ordine_di_oggi(lega)
        classifica = [lega.per_numero[k] for k in ordine] if ordine else None
    else:
        rimaste, frazione, pausa = gare, 1.0, sl.PAUSA_ESTIVA
    base = quadro_scelte(lega, classifica, frazione)
    orizzonti = {s.numero: sc.orizzonte(base, s) for s in lega.squadre}
    inserimento = {s.numero: sc.INSERIMENTO * max(0.0, affiatamento(lega, s) - sc.AFFIATAMENTO_RIF) * frazione
                   / orizzonti[s.numero] for s in lega.squadre}
    assenze = {g.id: min(1.0, (g.salute.fuori - pausa) / rimaste) for s in lega.squadre for g in s.rosa
               if g.salute.fuori > pausa}
    return quadro_scelte(lega, classifica, frazione, rnd, inserimento=inserimento, assenze=assenze, meta=meta)


def data_di_oggi(lega):
    """LEG156, DEC70: il giorno a cui è arrivata la stagione: l'inizio dell'andata prima della prima giornata, poi il
    giorno dell'ultima giornata giocata; dopo la coppa, a metà stagione, l'ultimo giorno prima del ritorno (quando si
    chiudono gli scambi). None in estate, che nel calendario non ha date."""
    st = lega.stagione
    passo = lega.contesto.passo
    if st is None or not st.calendario or passo > NOMI_PASSI.index("playoff"):
        return None
    if st.giornata <= 0:
        return cal.INIZIO_ANDATA
    if passo in (NOMI_PASSI.index("meta_stagione"), NOMI_PASSI.index("ritorno")) and st.giornata <= meta(lega):
        return cal.INIZIO_RITORNO - timedelta(days=1)
    return cal.data_giornata(st.giornata, len(st.calendario))


def somma_bloccata(lega, g):
    """LEG170: a finestra aperta, da quando lo stipendio del giocatore si somma di nuovo a quello degli altri negli
    scambi del suo club («dal 15 gennaio»); None se si somma già."""
    st = lega.stagione
    if g.somma_dal is None or st is None or st.finestra is None or not st.finestra.aperta:
        return None
    q = quadro_lettura(lega)
    return sc.quando_somma(g, q.chiude) if sc.non_sommabile(q, g) else None


def draft_aperto(lega):
    """LEG296: tra la lotteria e i contratti dei giovani, quando le scelte di quest'anno hanno già il loro numero."""
    st = lega.stagione
    return st is not None and st.draft is not None and NOMI_PASSI[lega.contesto.passo] == "draft"


def prossimo_draft(lega):
    """Il draft delle scelte più vicine; quello in corso finché non è chiuso, anche quando le sue scelte sono finite."""
    return lega.stagione.anno_draft if draft_aperto(lega) else draft.prossimo_draft(lega.squadre)


def tappa_estate(lega):
    """LEG296: a che punto è l'estate per chi scambia: scelte fatte nel draft, contratti dei giovani firmati, riunione
    votata. A ogni tappa il quadro della finestra si rifà. None prima della lotteria."""
    st = lega.stagione
    if st is None or st.draft is None:
        return None
    return st.draft.indice, draft_aperto(lega), st.riunione is not None and st.riunione.votata


def quadro_draft(lega):
    """LEG296: quello che gli scambi sanno del draft di quest'estate: il numero di ogni scelta che manca, i giovani presi e
    con quale numero, chi ha già usato una prima scelta."""
    if tappa_estate(lega) is None:
        return {}
    d, aperto = lega.stagione.draft, draft_aperto(lega)
    return {"tappa": tappa_estate(lega),
            "novelli": {x[3]: k for k, x in enumerate(d.fatte, start=1)
                        if x[3] is not None and lega.giocatori[x[3]].squadra is not None},
            "numeri": {(origine, giro): k for k, giro, origine, _ in draft.normali(d) if k > d.indice} if aperto else {},
            "usate": {chi for giro, _, chi, _ in d.fatte if giro == 1} if aperto else set()}


def quadro_scelte(lega, classifica=None, frazione=1.0, rnd=None, **altro):
    """LEG094 (DEC57): il quadro con quello che serve al valore delle scelte: posto atteso di ogni club (dalla forza
    delle rose o dalla classifica), deviazione 0,2·n·√frazione per il prossimo draft, lotteria, squadre ai playoff,
    giri e prossimo draft. Le letture lo usano anche a finestra chiusa, per il numero di scelta atteso."""
    st = lega.stagione
    n = len(lega.squadre)
    return sc.Quadro(modo=lega.regole.tetto, tetto=lega.contesto.tetto, rif=lega.contesto.riferimento,
                     par=lega.regole.cassa, rnd=rnd or lega.rnd, squadre=n, posti=sc.posti_attesi(lega.squadre, classifica),
                     sigma=sc.SIGMA_POSTO * n * math.sqrt(max(0.0, frazione)),
                     prossimo=prossimo_draft(lega), lotteria=lega.regole.lotteria, estate=momento_mercato(lega) == "estate",
                     qualificate=formato(lega).qualificate, play_in=formato(lega).con_play_in,
                     gruppi=formato(lega).quanti,
                     giri=lega.regole.giri_annuali, tutte=lega.squadre, prime=lega.regole.prime_protette,
                     chiude=(cal.data_giornata(scadenza(lega) + 1, len(st.calendario))
                             if st is not None and st.calendario and scade_dopo(lega) else None),
                     giornata=st.giornata if st is not None else -1, oggi=data_di_oggi(lega), **quadro_draft(lega), **altro)


def quadro_lettura(lega):
    """Per le letture (DEC32: senza toccare la carriera): il quadro della finestra aperta se è di oggi, altrimenti
    uno con le sole scelte: dalla forza delle rose prima della stagione e dopo il draft, in regular season come nella
    finestra della stagione, a regular season finita dalla classifica."""
    st = lega.stagione
    if (st is not None and st.quadro is not None and st.finestra is not None and st.finestra.aperta
            and not da_rifare(lega)):
        return st.quadro
    if st is None or not st.calendario or draft_aperto(lega) or draft.prossimo_draft(lega.squadre) > st.numero:
        return quadro_scelte(lega)
    if st.classifica:
        return quadro_scelte(lega, [lega.per_numero[k] for k in st.classifica] + nuove_in_lega(lega), 0.0)
    gare = len(st.calendario)
    ordine = ordine_di_oggi(lega)
    return quadro_scelte(lega, [lega.per_numero[k] for k in ordine] if ordine else None,
                         max(1, gare - st.giornata) / gare)


def da_rifare(lega):
    """Vero se il quadro della finestra aperta è vecchio: in stagione di una giornata già passata (DEC54), d'estate di prima
    dell'ultima scelta, delle firme dei giovani o della riunione (LEG296)."""
    st = lega.stagione
    if st.quadro is None:
        return True
    return st.quadro.giornata != st.giornata if st.finestra.meta else st.quadro.tappa != tappa_estate(lega)


def caso_scambi(lega):
    """LEG296: fino alla finestra estiva di tutti gli errori di stima che i club non hanno ancora vengono da un caso a parte,
    dal seme della carriera, dalla stagione e dalla tappa: scambiare intorno al draft non sposta il caso della lega.
    None nelle altre finestre."""
    st = lega.stagione
    if st.finestra.meta or NOMI_PASSI[lega.contesto.passo] not in ("draft", "summer_league", "riunione", "scambi"):
        return None
    return random.Random(f"{lega.seme}|scambi draft|{st.numero}|{tappa_estate(lega)}")


def quadro_di(lega):
    """Il quadro della finestra aperta, rifatto se è vecchio."""
    st = lega.stagione
    if da_rifare(lega):
        st.quadro = quadro_scambi(lega, st.finestra.meta, caso_scambi(lega))
    return st.quadro


def affiatamento(lega, s):
    """Intesa media delle coppie della rotazione di oggi (LEG062)."""
    rot = c.rotazione(s.rosa, lambda g: g.valore)
    ids = [g.id for g, _ in rot.quintetto] + [g.id for g in rot.riserve]
    coppie = [it.coppia(lega.intesa, a, b, lega.dati) for k, a in enumerate(ids) for b in ids[k + 1:]]
    return statistics.fmean(coppie) if coppie else it.BASE


def apri_finestra(lega, meta):
    """LEG095: in estate apre la finestra: scambi tra club del computer (al massimo uno per club), poi le proposte dei
    club del computer all'utente. A metà stagione, o 3 giornate prima della scadenza votata dalla lega (LEG255), la
    finestra della stagione è già aperta (DEC54): l'ultimo giro di scambi del computer e di proposte all'utente, che
    restano fino alla chiusura."""
    st = lega.stagione
    if not meta or st.finestra is None or not st.finestra.aperta:
        st.finestra = sc.Finestra(meta=meta)
    st.quadro = quadro_scambi(lega, meta)
    fatti = giro_computer(lega, sc.TENTATIVI_META if meta else sc.TENTATIVI_ESTATE, None, "meta" if meta else "estate")
    if meta:
        ripensano(lega)
    for u in [s for s in lega.squadre if s.utente]:
        sc.proposte_all_utente(st.quadro, u, lega.squadre, st.finestra, giornata=st.giornata if meta else None)
    if fatti:
        dopo_scambi(lega, estate=not meta)


def apri_finestra_stagione(lega):
    """DEC54: a inizio stagione si apre la finestra degli scambi della stagione, fino alla fine di metà stagione o alla
    scadenza votata dalla lega (LEG255)."""
    st = lega.stagione
    st.finestra = sc.Finestra(meta=True)
    st.quadro = quadro_scambi(lega, True)


def apri_finestra_draft(lega, proposte=True):
    """LEG296 (DEC137): appena fatta la lotteria l'utente può già scambiare: prima, durante e dopo il draft, fino alla
    finestra estiva di tutti (apri_finestra), dove cominciano anche gli scambi tra club del computer. I club gli fanno
    subito qualche proposta (LEG095). Senza utente non serve."""
    st, u = lega.stagione, lega.utente
    if u is None or st.finestra is not None:
        return
    if draft_aperto(lega):
        draft.scelte_dai_turni(st.draft, lega.squadre, st.anno_draft)
    st.finestra = sc.Finestra(meta=False)
    q = quadro_di(lega)
    if proposte:
        sc.proposte_all_utente(q, u, lega.squadre, st.finestra)


def ripensano_draft(lega):
    """LEG296: il draft è andato avanti: le controproposte scadono e i club ritirano le proposte che non rifarebbero, anche
    perché una scelta è stata usata. Restituisce i club che ci hanno ripensato."""
    f = lega.stagione.finestra
    if f is None or f.meta:
        return []
    f.contro.clear()
    prima = [p["club"] for p in f.ricevute]
    ripensano(lega)
    f.ritirate.clear()
    return [k for k in prima if all(p["club"] != k for p in f.ricevute)]


def ripensano(lega):
    """LEG270: i club riguardano le proposte aperte che hanno fatto all'utente."""
    f = lega.stagione.finestra
    if f.ricevute:
        sc.ripensa(quadro_di(lega), lega.utente, lega.per_numero, f, lega.stagione.giornata)


def giro_computer(lega, massimo, chi, momento):
    """LEG095, DEC54: un giro di scambi tra club del computer (tutti o solo quelli in «chi») nella finestra aperta,
    al massimo 3 scambi conclusi per club nella finestra (LEG183); poi i club cercano una squadra a chi ha chiesto la
    cessione (LEG184: sempre in estate e a metà stagione, dopo una giornata con probabilità 0,25); li conta per momento: «estate», «meta» (l'ultimo giro di
    metà stagione) o «stagione» (dopo una giornata). Restituisce gli scambi fatti."""
    st = lega.stagione
    f = st.finestra
    fatti = sc.tra_computer(quadro_di(lega), lega.squadre, massimo, f.conclusi, chi, f.computer)
    for s, g in [(s, g) for s in lega.squadre if not s.utente for g in s.rosa if g.cessione]:
        if g.squadra == s.numero and g.contratto is not None and (
                momento != "stagione" or lega.rnd.random() < sc.PROVA_CESSIONE):
            x = sc.cerca_squadra(quadro_di(lega), s, g, lega.squadre, f.computer + fatti)
            if x is not None:
                fatti.append(x)
    st.conteggi["ceduti_scontenti"] = (st.conteggi.get("ceduti_scontenti", 0)   # DEC45: per i controlli
                                       + sum(len(x["scontenti"]) for x in fatti))
    for x in fatti:
        x["giornata"] = st.giornata
    st.scambi += [(momento, x) for x in fatti]
    f.computer += fatti
    st.conteggi["scambi_" + momento] = st.conteggi.get("scambi_" + momento, 0) + len(fatti)
    return fatti


def mercato_giornata(lega):
    """DEC54: dopo ogni giornata fino alla scadenza degli scambi, con la finestra della stagione aperta, le controproposte
    scadono e le proposte ricevute dopo 3 giornate, o prima se il club ci ripensa (LEG270); ogni club del computer con
    probabilità 10% (×2/incontri, DEC60)
    prova uno scambio con gli altri e un club del computer a caso prova una proposta all'utente. Se la scadenza è dopo metà
    stagione (LEG255) l'ultimo giro grande è 3 giornate prima, e qui la finestra si chiude. Poi, finché mancano almeno 10
    giornate, le firme del computer per gli infortuni lunghi (LEG161)."""
    st = lega.stagione
    posti_infortunio(lega)
    f = st.finestra
    aperta, mancano_ = f is not None and f.aperta and f.meta, scadenza(lega) - st.giornata
    if aperta and mancano_ > 0:
        f.contro.clear()
        f.ricevute = [p for p in f.ricevute
                      if p.get("giornata") is None or st.giornata - p["giornata"] < sc.RICEVUTE_GIORNATE]
    if aperta and scade_dopo(lega) and mancano_ <= 0:
        chiudi_finestra(lega)
    elif aperta and scade_dopo(lega) and mancano_ == sc.RICEVUTE_GIORNATE:
        apri_finestra(lega, meta=True)
    elif aperta and mancano_ > 0:
        prova = sc.TENTATIVO_GIORNATA * 2 / gironi(lega)     # DEC60: con più giornate, tante prove a stagione
        chi = [s for s in lega.squadre if not s.utente and lega.rnd.random() < prova]
        if giro_computer(lega, 1, chi, "stagione"):
            dopo_scambi(lega, estate=False)
        ripensano(lega)
        for u in [s for s in lega.squadre if s.utente]:
            sc.proposte_all_utente(quadro_di(lega), u, lega.squadre, f, tentativi=sc.PROVE_UTENTE_GIORNATA,
                                   giornata=st.giornata)
    if svincolati_aperti(lega):
        firme_computer(lega)
    if len(st.calendario) - st.giornata == mc.MANCANO_FIRME:
        promozioni_computer(lega)


def posti_infortunio(lega):
    """LEG254: chi ha un giocatore fuori per almeno 15 partite ha un posto in più in rosa fino a fine stagione."""
    for s in lega.squadre:
        if s.limiti.infortuni and not s.posto_infortunio:
            s.posto_infortunio = any(g.salute.fuori >= mc.FUORI_LUNGO for g in s.rosa)


def promozioni_computer(lega):
    """LEG253: a 10 giornate dalla fine i club del computer con un posto libero portano in rosa i giovani che
    giocherebbero, così possono fare i playoff."""
    for s in lega.squadre:
        if s.utente:
            continue
        for g in sorted(s.giovani, key=lambda g: (-g.valore, g.id)):
            if len(s.rosa) < s.posti and g.id in club.in_rotazione(c.rotazione(s.rosa + [g], lambda x: x.valore)):
                try:
                    mc.promuovi(g, s, lega.regole.tetto, lega.contesto.tetto)
                except ValueError:     # con un tetto rigido il minimo può non entrarci
                    continue
                lega.stagione.conteggi["promossi"] = lega.stagione.conteggi.get("promossi", 0) + 1
                s.calcola_rotazione()


def giovani_computer(lega, ordine):
    """LEG253: a rose fatte i club del computer riempiono i posti per i giovani, uno a testa nell'ordine del draft, con i
    più promettenti tra gli svincolati fino a 23 anni che chiedono il minimo."""
    cx, presi = lega.contesto, 0
    adatti = sorted((g for g in lega.liberi if g.eta <= mc.ETA_GIOVANE), key=lambda g: (-club.stima_pubblica(g), g.id))
    for _ in range(lega.regole.due_vie):
        for s in ordine:
            if s.utente:
                continue
            g = next((g for g in adatti if mc.problema_giovane(g, s, cx.riferimento, cx.tetto) is None), None)
            if g is not None:
                mc.firma_giovane(g, s, cx.tetto)
                adatti.remove(g)
                lega.liberi.remove(g)
                presi += 1
    return presi


def firma_giovane(lega, s, gid):
    """LEG253: l'utente dà un posto per i giovani a uno svincolato."""
    g = lega.giocatori[gid]
    problema = mc.problema_giovane(g, s, lega.contesto.riferimento, lega.contesto.tetto)
    if problema is None and g not in lega.liberi:
        problema = "Non è svincolato"
    if problema:
        raise ValueError(problema)
    mc.firma_giovane(g, s, lega.contesto.tetto)
    lega.liberi.remove(g)
    allinea_intesa(lega, estate=not lega.stagione.calendario or bool(lega.stagione.classifica))


def promuovi(lega, s, gid):
    """LEG253: l'utente porta in rosa un suo giovane, al minimo. In stagione la rotazione prevista si rifà con lui."""
    mc.promuovi(lega.giocatori[gid], s, lega.regole.tetto, lega.contesto.tetto)
    if lega.stagione.calendario and not lega.stagione.classifica:
        s.calcola_rotazione()


def svincolati_aperti(lega):
    """DEC54: in stagione gli svincolati si firmano (e si taglia) da inizio stagione finché mancano almeno 10 giornate
    alla fine della regular season."""
    st = lega.stagione
    if st is None or not st.calendario:
        return False
    return (NOMI_PASSI[lega.contesto.passo] in ("andata", "final_eight", "meta_stagione", "ritorno")
            and len(st.calendario) - st.giornata >= mc.MANCANO_FIRME)


def finestra_stagione(lega):
    """DEC54, LEG255: la finestra della stagione va aperta, da inizio stagione alla scadenza degli scambi."""
    st = lega.stagione
    if st is None or not st.calendario:
        return False
    passo = NOMI_PASSI[lega.contesto.passo]
    return (passo in ("andata", "final_eight", "meta_stagione")
            or passo == "ritorno" and scade_dopo(lega) and st.giornata < scadenza(lega))


def firme_computer(lega):
    """LEG161: i club del computer con un giocatore della rotazione fuori almeno 15 partite cercano un sostituto tra
    gli svincolati (una volta per infortunio)."""
    st = lega.stagione
    cx = lega.contesto
    for s in lega.squadre:
        if s.utente:
            continue
        rot = s.rotazione
        dentro = {g.id for g, _ in rot.quintetto} | {g.id for g in rot.riserve}
        lunghi = {g.id for g in s.rosa if g.salute.fuori >= mc.FUORI_LUNGO and g.id in dentro}
        nuovi = lunghi - st.coperti
        if not nuovi:
            continue
        st.coperti |= nuovi
        if firma_computer(lega, s, lunghi):
            st.conteggi["firme_stagione"] = st.conteggi.get("firme_stagione", 0) + 1
            allinea_intesa(lega)


def firma_computer(lega, s, assenti=(), **limiti):
    """LEG161, LEG309: il club del computer cerca uno svincolato che entrerebbe nella sua rotazione, senza gli «assenti».
    limiti: gli altri argomenti di mercato.firma_per_infortunio. Restituisce vero se ha firmato."""
    st, cx = lega.stagione, lega.contesto
    esito = mc.firma_per_infortunio(s, assenti, lega.liberi, lega.regole.tetto, cx.tetto, cx.riferimento, lega.rnd,
                                    **limiti)
    if esito is None:
        return False
    g, stipendio, tagliato = esito
    lega.liberi.remove(g)
    if tagliato is not None:
        lega.liberi.append(tagliato)
    st.firme_stagione.append((st.giornata, s.numero, g.id, stipendio, tagliato.id if tagliato else None))
    s.calcola_rotazione()
    return True


def prime_firme_attese(lega):
    """LEG309: con le squadre NBA vere, i club del computer devono ancora guardare gli svincolati dell'inizio."""
    st = lega.stagione
    return (lega.regole.nba and lega.contesto.stagione == 1 and st is not None and bool(st.calendario)
            and st.giornata == 0 and not st.prime_firme)


def prime_firme(lega):
    """LEG309: nella prima stagione con le squadre NBA vere i club del computer firmano gli svincolati che entrerebbero
    nella loro rotazione, quella vera e quella che farebbero con le loro stime, uno a testa per giro, dal club più debole
    al più forte. Se la rosa è piena fa posto una riserva che per il club vale almeno 8 di meno, come a fine estate
    (LEG233), mai chi ha ancora il contratto da esordiente o è appena arrivato. Succede appena l'utente firma il suo
    primo svincolato, o al più tardi prima della prima giornata."""
    if not prime_firme_attese(lega):
        return
    lega.stagione.prime_firme = True
    ordine = sorted((s for s in lega.squadre if not s.utente),
                    key=lambda s: (c.rotazione(s.rosa, lambda g: g.valore).forza, s.numero))
    for _ in range(GIRI_PRIME_FIRME):
        presi = {gid for _, _, gid, *_ in lega.stagione.firme_stagione}
        firmano = [firma_computer(lega, s, scarto=draft.SCARTO_PANCHINA, davvero=True,
                                  protetti=presi | {g.id for g in s.rosa if g.contratto.esordiente}) for s in ordine]
        if not any(firmano):
            break
    allinea_intesa(lega)


def dopo_scambi(lega, estate):
    """Dopo gli scambi: rotazioni e intesa come sono ora."""
    for s in lega.squadre:
        s.calcola_rotazione()
    allinea_intesa(lega, estate)


def chiudi_finestra(lega):
    """Chiude la finestra aperta; se l'utente ha concluso scambi rifà rotazioni e intesa."""
    st = lega.stagione
    f = st.finestra
    if f is None:
        return
    f.aperta = False
    if any(e["accettato"] for e in f.esiti):
        dopo_scambi(lega, estate=not f.meta)
    st.finestra = st.quadro = None


def momento_mercato(lega):
    """«meta» tra il passo di metà stagione e il ritorno, «estate» dalle scadenze dei contratti al completamento,
    altrimenti None (LEG087, LEG095)."""
    prossimo = NOMI_PASSI[lega.contesto.passo]
    if prossimo == "ritorno":
        return "meta"
    if prossimo in ("espansione", "draft", "summer_league", "riunione", "scambi", "svincolati", "completamento"):
        return "estate"
    return None


def elementi(lega, s, ids, importo=0.0):
    """Giocatori, scelte e diritti di scambio che il club s cede, dagli id, più i crediti. Le scelte che il club
    ricava dalle sue (protetta, migliore o peggiore tra due, diritto di scambio: LEG162, LEG163) si riconoscono
    dall'id; se le può cedere lo dicono gli ostacoli."""
    scelte = {x.id: x for x in s.scelte}
    cede = []
    for i in ids:
        if i in scelte:
            cede.append(scelte[i])
        elif i in lega.giocatori:
            cede.append(lega.giocatori[i])
        elif club.leggi_scelta(i) is not None:
            cede.append(club.leggi_scelta(i))
        else:
            raise ValueError(f"elemento sconosciuto: {i}")
    return sc.con_crediti(cede, importo)


def finestra_aperta(lega):
    st = lega.stagione
    if st is None or st.finestra is None or not st.finestra.aperta:
        raise ValueError("Nessuna finestra di scambi aperta")
    return st.finestra


def dopo_scambio_utente(lega):
    """In stagione (DEC54) chi gioca la giornata dopo ha già rotazioni e intesa nuove; in estate si rifanno alla
    chiusura della finestra. Intorno al draft (LEG296) i turni che mancano passano a chi ha adesso la scelta, con un mock
    draft nuovo, e chi ha cambiato club prima delle convocazioni gioca la Summer League con quello nuovo."""
    st = lega.stagione
    if st.finestra.meta:
        dopo_scambi(lega, estate=False)
    elif draft_aperto(lega):
        draft.turni_dalle_scelte(st.draft, lega.squadre, st.anno_draft)
        if lega.regole.motore and not st.draft.fatte:
            aggiorna_mock(lega)
        elif st.graduatorie[gd.MOCK]:   # a draft cominciato gli esperti hanno già parlato: cambia solo chi sceglie
            ultima = st.graduatorie[gd.MOCK][-1]
            ultima["scelte"] = [(*t, x[3]) for t, x in zip(st.draft.turni, ultima["scelte"])]
    elif st.summer is not None and not st.summer.confermata:
        st.summer.convocati = propri_summer(lega)


def proponi_scambio(lega, u, numero, cede, riceve, crediti_dati=0.0, crediti_chiesti=0.0):
    """LEG092-LEG095: proposta dell'utente u al club «numero»: id di giocatori e scelte che cede e che chiede, e
    crediti. Restituisce (accettata, motivo, controproposta come (cede, riceve) di id, o None)."""
    f = finestra_aperta(lega)
    s = lega.per_numero[numero]
    accetta, motivo, contro = sc.proponi(quadro_di(lega), u, s, elementi(lega, u, cede, crediti_dati),
                                         elementi(lega, s, riceve, crediti_chiesti), f)
    if accetta:
        dopo_scambio_utente(lega)
    if contro is not None:
        contro = ([x.id for x in contro[0]], [x.id for x in contro[1]])
    return accetta, motivo, contro


def cerca_offerte(lega, u, ids, crediti_dati=0.0, nome=None):
    """LEG168 (DEC65): ricerca di scambi: le offerte dei club del computer per il pacchetto che l'utente u mette sul
    mercato (id di giocatori e scelte, più crediti). Non conta come proposta né come rifiuto. Gli errori di stima
    che i club non hanno ancora li estraggono da un caso a parte (dal seme della carriera, dalla stagione e dalla
    giornata), così cercare non sposta il caso della lega; restano quelli, e la stessa ricerca dà le stesse offerte.
    Restituisce ([(numero del club, id che cede, guadagno del club, guadagno dell'utente secondo la stima
    pubblica)], {che cosa ferma gli altri dalla parte dell'utente: quanti club}, LEG312)."""
    f = finestra_aperta(lega)
    st = lega.stagione
    q = dataclasses.replace(quadro_di(lega), rnd=random.Random(f"{lega.seme}|ricerca|{st.numero}|{st.giornata}"))
    esito, fermi = sc.offerte(q, u, elementi(lega, u, ids, crediti_dati), lega.squadre, f, nome)
    return [(s.numero, [x.id for x in cede], mio, pub) for s, cede, mio, pub in esito], fermi


def chiedi_prezzo(lega, u, numero, ids, crediti_chiesti=0.0, nome=None):
    """LEG278 (DEC129): che cosa il club «numero» vorrebbe dall'utente u per un suo pacchetto (id di giocatori e scelte,
    più crediti). Come la ricerca di offerte non conta come proposta né come rifiuto e non sposta il caso della lega.
    Restituisce ([(id che l'utente cede, id che il club cede, guadagno del club, guadagno dell'utente secondo la stima
    pubblica)], motivo se il club non chiede niente)."""
    f = finestra_aperta(lega)
    st, s = lega.stagione, lega.per_numero[numero]
    q = dataclasses.replace(quadro_di(lega), rnd=random.Random(f"{lega.seme}|prezzo|{numero}|{st.numero}|{st.giornata}"))
    trovate, motivo = sc.prezzi(q, u, s, elementi(lega, s, ids, crediti_chiesti), f, nome)
    return [([x.id for x in cede], [x.id for x in da], mio, pub) for cede, da, mio, pub in trovate], motivo


def tavolo(lega, u, numeri, mosse):
    """LEG279: uno scambio a 3 o 4 squadre dell'utente u come oggetti del motore: ([u, gli altri club], [(elemento, chi lo
    dà, chi lo riceve)]). numeri: gli altri club; mosse: (id, o crediti come numero, numero di chi dà, di chi riceve)."""
    if any(n not in lega.per_numero for n in numeri):
        raise ValueError("Club non valido")
    squadre = [u] + [lega.per_numero[n] for n in numeri]
    dentro = {s.numero: s for s in squadre}
    if any(n not in dentro for _, da, a in mosse for n in (da, a)):
        raise ValueError("Una delle squadre non è nello scambio")
    return squadre, [(sc.Crediti(x) if isinstance(x, float) else elementi(lega, dentro[da], [x])[0], dentro[da], dentro[a])
                     for x, da, a in mosse]


def proponi_a_piu(lega, u, numeri, mosse):
    """LEG280: proposta dell'utente u a 2 o 3 club insieme (come tavolo). Restituisce (fatto, [(numero del club, dice sì,
    motivo)], mosse a cui direbbero tutti sì, con gli id, o None)."""
    f = finestra_aperta(lega)
    squadre, mosse = tavolo(lega, u, numeri, mosse)
    fatto, risposte, rilancio = sc.proponi_tra(quadro_di(lega), u, squadre[1:], mosse, f)
    if fatto:
        dopo_scambio_utente(lega)
    return (fatto, [(s.numero, si, motivo) for s, si, motivo in risposte],
            None if rilancio is None else [(x.id, da.numero, a.numero) for x, da, a in rilancio])


def accetta_controproposta(lega, u, numero):
    """L'utente accetta la controproposta aperta del club «numero»."""
    f = finestra_aperta(lega)
    fatto = sc.accetta_controproposta(quadro_di(lega), u, lega.per_numero[numero], f)
    dopo_scambio_utente(lega)
    return fatto


def accetta_proposta(lega, u, indice):
    """L'utente accetta una delle proposte ricevute dai club del computer nella finestra."""
    f = finestra_aperta(lega)
    fatto = sc.accetta_ricevuta(quadro_di(lega), u, lega.per_numero, f, indice)
    dopo_scambio_utente(lega)
    return fatto


def clima_rinnovi(lega, quali=None):
    """LEG205: quello che i giocatori guardano per decidere se restare; il loro caso è lo stesso per tutta la stagione
    (dal seme della carriera), così chiedere di nuovo non cambia la risposta."""
    return mc.clima(lega.squadre, f"{lega.seme}|rinnovi|{lega.contesto.stagione}", quali)


def rinnovo_anticipato(lega, s, gid, conferma=True, anni=None, q=None, variazione=0.0, ultima="", offerto=None):
    """LEG087, LEG205: rinnovo anticipato dell'utente, per anni stagioni (DEC41; None = la durata proposta): in estate
    dopo le scadenze o a metà stagione con tutti, nel resto della stagione solo con chi è in scadenza. Con
    conferma=False restituisce solo le condizioni. variazione: di quanto lo stipendio cambia ogni stagione (LEG236);
    ultima: chi decide l'ultima (LEG281); offerto: lo stipendio della prima, se lo decide l'utente (LEG298): se il
    giocatore dice di no non cambia niente (accetta è falso). q: il clima, se è già calcolato. Solleva ValueError se non
    si può."""
    prossimo = NOMI_PASSI[lega.contesto.passo]
    in_stagione = prossimo in PASSI_STAGIONE and lega.stagione is not None and bool(lega.stagione.calendario)
    if not in_stagione and momento_mercato(lega) != "estate":
        raise ValueError("I rinnovi anticipati si fanno durante la stagione o in estate, dopo le scadenze")
    g = lega.giocatori[gid]
    nuovo, motivo = mc.anticipato(g, s, in_stagione, lega.contesto.stagione, lega.regole.tetto, lega.contesto.tetto,
                                  lega.contesto.riferimento, anni, q or clima_rinnovi(lega, {s.numero}), variazione,
                                  ultima, offerto)
    if nuovo is None:
        raise ValueError(motivo)
    if in_stagione and g.contratto.anni > 1 and momento_mercato(lega) != "meta":
        raise ValueError(f"Ha ancora {ct.in_stagioni(g.contratto.anni)} di contratto: si rinnova a metà stagione o in estate")
    if conferma and nuovo["accetta"]:
        mc.rinnova_anticipato(g, nuovo, lega.contesto.stagione)
        s.rifiuti.pop(gid, None)
    return nuovo


def basta_rinnovo(lega, s, g):
    """LEG298: nella fase dei rinnovi, lo stipendio medio senza opzioni da cui chi scade dice di sì."""
    return mc.gli_basta(g, s, clima_rinnovi(lega, {s.numero}), mc.riferimento(lega.squadre), prossimo_tetto(lega))


def chiede_anticipato(lega, s, g):
    """LEG298: quanto chiede adesso, in media e senza opzioni, per un rinnovo anticipato; None se vuole provare il
    mercato."""
    cx = lega.contesto
    return mc.chiede_rinnovo(g, s, clima_rinnovi(lega, {s.numero}), cx.riferimento, cx.tetto, g.contratto.stipendio)[0]


def trattative_rinnovi(lega, s):
    """LEG206: per ogni giocatore del club s in scadenza, che cosa chiede per restare prima che il mercato apra, con il
    tetto e il riferimento che il passo dei contratti sta per calcolare. Solo una lettura."""
    return mc.prospetto_scadenze(s, clima_rinnovi(lega, {s.numero}), lega.regole.tetto, prossimo_tetto(lega),
                                 mc.riferimento(lega.squadre))


def prossimo_tetto(lega):
    """LEG235: il tetto dell'estate che comincia, con l'aumento in più che la lega ha votato (LEG216)."""
    return mc.prossimo_tetto(lega.squadre, lega.regole.tetto, lega.contesto.tetto, lega.contesto.aumento)


def scegli_rinnovi(lega, s, ids):
    """LEG084, LEG282, LEG284: i giocatori che l'utente vuole tenere con un'opzione del club o a cui fa l'offerta
    qualificante, prima del passo dei contratti."""
    for i in ids:
        g = lega.giocatori.get(i)
        if g is None or g.squadra != s.numero:
            raise ValueError(f"giocatore non in rosa: {i}")
    s.rinnovi = {i: True for i in ids}


def controlla_massimo(lega, g, stipendio):
    """LEG180: l'offerta dell'utente non supera lo stipendio massimo per l'età del giocatore."""
    massimo = ct.massimo(g.eta, lega.contesto.tetto)
    if stipendio > massimo + 1e-9:
        raise ValueError(f"alla sua età lo stipendio massimo è {cifra(massimo)}")


def controlla_minimo(lega, stipendio):
    """LEG235: l'offerta dell'utente non sta sotto lo stipendio minimo di quest'anno."""
    minimo = ct.minimo(lega.contesto.tetto)
    if stipendio < minimo - 1e-9:
        raise ValueError(f"lo stipendio minimo di quest'anno è {cifra(minimo)}")


def controlla_tagliato(s, g):
    """LEG268: l'utente non riprende chi ha tagliato, fino alla prossima estate."""
    if club.ha_tagliato(s, g):
        raise ValueError(mc.NON_SI_RIPRENDE)


def offri(lega, s, gid, stipendio, anni=None, variazione=0.0, ultima=""):
    """LEG088, DEC41: offerta dell'utente a uno svincolato per la sessione del mercato (passo 21), per anni stagioni:
    da 1 al massimo per la sua età (None = la durata di mercato). stipendio: quello della prima stagione, che poi cambia
    ogni anno di «variazione» (LEG236). ultima: chi decide l'ultima (LEG281)."""
    g = lega.giocatori.get(gid)
    if g is None or g.squadra is not None or g not in lega.liberi:
        raise ValueError(f"non è svincolato: {gid}")
    controlla_tagliato(s, g)
    controlla_minimo(lega, stipendio)
    if g.ex_squadra == s.numero and um.rifiuta(g.umore):   # DEC45, LEG153
        raise ValueError("è troppo scontento per tornare da voi")
    if any(x.id == gid for x in mercato(lega).fogli):   # LEG285
        raise ValueError(f"{g.nome} ha già scelto un'offerta: puoi solo pareggiarla")
    controlla_massimo(lega, g, stipendio)
    massimo = ct.durata_massima(g.eta_effettiva)
    anni = ct.durata(g.eta_effettiva) if anni is None else int(anni)
    if not 1 <= anni <= massimo:
        raise ValueError(f"alla sua età il contratto {ct.durata_tra(1, massimo)}")
    if anni < mc.foglio_minimo(g, s):   # LEG295
        raise ValueError(f"è il restricted di un altro club: devi offrirgli almeno {ct.in_stagioni(mc.foglio_minimo(g, s))}")
    variazione = mc.controlla_variazione(g, s, stipendio, anni, variazione, lega.contesto.tetto)
    ultima = mc.controlla_ultima(ultima, stipendio, anni, lega.contesto.tetto)
    if s.mercato_fermo and stipendio > ct.minimo(lega.contesto.tetto) + 1e-9:   # LEG242
        raise ValueError("Hai i conti in rosso e il mercato bloccato: puoi offrire solo il minimo")
    s.offerte[gid] = round(stipendio, 2)
    s.durate[gid] = anni
    s.forme[gid] = variazione
    s.ultime[gid] = ultima


def firma_minimo(lega, s, gid):
    """LEG089: l'utente firma uno svincolato per una stagione al minimo; non chi è troppo scontento del club che ha
    lasciato (LEG153) né chi ha tagliato (LEG268)."""
    g = lega.giocatori[gid]
    if g not in lega.liberi:
        raise ValueError(f"{g.nome} non è svincolato")
    controlla_tagliato(s, g)
    if g.ex_squadra == s.numero and um.rifiuta(g.umore):
        raise ValueError("È troppo scontento per tornare da voi")
    mc.firma_minimo(g, s, lega.regole.tetto, lega.contesto.tetto)
    lega.liberi.remove(g)


def taglia(lega, s, gid):
    """LEG089: l'utente taglia un giocatore: metà dello stipendio resta nel monte della stagione. Non può riprenderlo fino
    alla prossima estate, nemmeno se occupava un posto per i giovani (LEG268)."""
    g = lega.giocatori[gid]
    if g.squadra != s.numero:
        raise ValueError(f"non è nella rosa: {gid}")
    if g in s.giovani:   # LEG253
        lega.liberi.append(mc.libera_giovane(g, s))
        s.tagliati += (gid,)
        return
    if g.contratto is None:   # LEG234: durante il draft le scelte non hanno ancora firmato
        raise ValueError(f"{g.nome} non ha ancora firmato: a draft finito decidi se tenerlo")
    lega.liberi.append(club.taglia(s, g))


def taglia_in_stagione(lega, s, gid):
    """DEC54, LEG160: in stagione l'utente taglia finché si firmano svincolati, senza scendere sotto i 12 giocatori e
    sotto i minimi di ruolo (fino all'estate nessuno completa la rosa); metà dello stipendio resta nel monte."""
    g = lega.giocatori.get(gid)
    if g is None or g.squadra != s.numero:
        raise ValueError(f"non è nella rosa: {gid}")
    if g in s.giovani:
        taglia(lega, s, gid)
        dopo_scambi(lega, estate=False)
        return
    if len(s.rosa) <= c.ROSA_MINIMA:
        raise ValueError(f"In stagione la rosa non scende sotto i {c.ROSA_MINIMA} giocatori: firma prima qualcuno")
    if s.conta(g.ruolo) <= c.MINIMI[g.ruolo]:
        raise ValueError(f"In stagione servono almeno {c.MINIMI[g.ruolo]} giocatori del suo ruolo "
                         f"({g.ruolo.lower()}): firma prima qualcuno")
    taglia(lega, s, gid)
    dopo_scambi(lega, estate=False)


def firma_in_stagione(lega, s, gid, stipendio, anni=None, variazione=0.0, ultima=""):
    """DEC54, LEG160: l'offerta dell'utente a uno svincolato in stagione, finché mancano almeno 10 giornate: firma
    subito se lo stipendio medio (LEG236) arriva alla richiesta (5% in più per ogni offerta che ha già rifiutato in questa
    stagione)
    e rispetta le regole del tetto; non torna chi ha lasciato il club troppo scontento (LEG153). Restituisce vero se
    firma."""
    g = lega.giocatori.get(gid)
    if g is None or g.squadra is not None or g not in lega.liberi:
        raise ValueError(f"non è svincolato: {gid}")
    controlla_tagliato(s, g)
    controlla_minimo(lega, stipendio)
    if g.ex_squadra == s.numero and um.rifiuta(g.umore):
        raise ValueError("è troppo scontento per tornare da voi")
    controlla_massimo(lega, g, stipendio)
    massimo = ct.durata_massima(g.eta_effettiva)
    anni = ct.durata(g.eta_effettiva) if anni is None else int(anni)
    if not 1 <= anni <= massimo:
        raise ValueError(f"alla sua età il contratto {ct.durata_tra(1, massimo)}")
    st, cx = lega.stagione, lega.contesto
    variazione = mc.controlla_variazione(g, s, stipendio, anni, variazione, cx.tetto)
    ultima = mc.controlla_ultima(ultima, stipendio, anni, cx.tetto)
    rifiuti = st.rifiuti_svincolati.get(gid, 0)
    if not mc.firma_in_stagione(g, s, stipendio, anni, lega.regole.tetto, cx.tetto, cx.riferimento, rifiuti,
                                variazione, ultima):
        st.rifiuti_svincolati[gid] = rifiuti + 1
        return False
    lega.liberi.remove(g)
    st.conteggi["firme_stagione_utente"] = st.conteggi.get("firme_stagione_utente", 0) + 1
    dopo_scambi(lega, estate=False)
    prime_firme(lega)
    return True


# ---------------------------------------------------------------- tecnico, staff e club dell'utente (DEC31)

def cifra(x):
    """Crediti scritti all'italiana, con al massimo due decimali."""
    return f"{round(x, 2):g}".replace(".", ",")


def controlla_anni(anni):
    """LEG032, LEG051, DEC41: l'utente firma tecnico e staff da 1 a 5 stagioni."""
    anni = ct.DURATA_PROPOSTA if anni is None else int(anni)
    if anni not in DURATE_UTENTE:
        raise ValueError(f"Il contratto dura da {DURATE_UTENTE[0]} a {DURATE_UTENTE[-1]} stagioni")
    return anni


def controlla_cassa(s, vecchio, nome_vecchio, stipendio):
    """LEG090-LEG091: si firma solo chi si può pagare, con l'uscita anticipata di chi lascia un contratto in corso
    (vecchio, o None). Solleva ValueError con quanto serve."""
    if cs.puo_sostituire(s, vecchio, stipendio):
        return
    costo = cs.costo_firma(s, stipendio)
    uscita = cs.costo_uscita(s, vecchio) if vecchio is not None else 0.0
    libera = cs.disponibile(s) + (vecchio.stipendio if vecchio is not None and not s.pagata and vecchio.anni > 0
                                  else 0.0)
    raise ValueError(f"Cassa insufficiente: il costo è di {ct.in_crediti(costo + uscita)}"
                     + (f" (con {cifra(uscita)} di uscita anticipata di {nome_vecchio})" if uscita else "")
                     + f", disponibili {cifra(libera)}")


def in_corso(x):
    """Il contratto di x (tecnico o staff), se non è scaduto."""
    return x.contratto if x is not None and x.contratto is not None and not x.contratto.scaduto else None


# ---------------------------------------------------------------- presidente e tecnico (DEC84, DEC85)

def ascolto(lega, s):
    """LEG196: quanto il rapporto con l'utente cambia la tolleranza del tecnico ai mandati; di più quando il mandato è
    la richiesta del presidente su cui è d'accordo. Zero nei club del computer."""
    if not s.utente:
        return 0.0
    st = lega.stagione
    r = aperta(st) if st is not None else None
    accordo = r is not None and r.tipo == pd.RITMO and r.accordo and mandato_ritmo(s)
    return pd.ascolto(s.rapporto) + (pd.ASCOLTO_ACCORDO if accordo else 0.0)


def rifiuta_rinnovo(s):
    """LEG196: il tecnico dell'utente non rinnova più."""
    return s.utente and s.rapporto < pd.SOGLIA_RINNOVO


def muovi_rapporto(lega, s, motivo):
    s.rapporto = pd.limita(s.rapporto + pd.RAPPORTO[motivo])
    lega.stagione.in_campo.pop(s.numero, None)      # il tecnico in campo si rifà


def cambia_rapporto(lega, s):
    """Tecnico nuovo: il rapporto riparte da 50, le richieste di quello di prima cadono e i suoi accordi non valgono
    più."""
    s.rapporto = pd.RAPPORTO_INIZIO
    if lega.stagione is None:
        return
    for r in lega.stagione.presidenza:
        if r.stato not in (pd.NUOVA, pd.APERTA):
            continue
        if r.da == pd.TECNICO:
            chiudi_richiesta(lega, s, r, pd.CADUTA)
        elif r.stato == pd.NUOVA:
            r.parere = r.convinto = None      # il parere si chiede a quello nuovo


def carattere_presidente(lega, s):
    return pd.carattere(lega.seme, s.numero)


def nome_presidente(lega, s):
    """LEG192: il nome inventato del presidente, sempre lo stesso; mai quello di un giocatore o di un tecnico."""
    return nomi.genera(random.Random(f"{lega.seme}|presidente|{s.numero}"), vietati=lega.staff.vietati)[0]


def aperta(st):
    """La richiesta di oggi, del presidente o del tecnico: una alla volta."""
    return next((r for r in st.presidenza if r.stato in (pd.NUOVA, pd.APERTA)), None)


def mandato_ritmo(s):
    return s.mandato is not None and s.mandato.dimensione == (pd.DIMENSIONE_RITMO, 1)


def media_minuti(lega, g):
    x = lega.stagione.statistiche[REGULAR].giocatori.get(g.id)
    return x["minuti"] / x["partite"] if x and x["partite"] else 0.0


def prossima_sentita(lega, s, gare):
    """LEG193: (giornata, avversario) della partita sentita: contro il rivale più sentito (LEG265) se si gioca nelle
    prossime gare, altrimenti contro il club più in alto in classifica tra quelli che si incontrano. Mai la prossima, per
    avere il tempo di rispondere."""
    st = lega.stagione
    rivale = next((k for k, _ in rv.di(lega.rivali, s.numero, numeri(lega))), None)
    incontri = [(i + 1, a if b == s.numero else b)
                for i in range(st.giornata + 1, min(len(st.calendario), st.giornata + 1 + gare))
                for a, b in st.calendario[i] if s.numero in (a, b)]
    return next((x for x in incontri if x[1] == rivale), None) or min(
        incontri, key=lambda x: (st.provvisoria[x[1]], x[0]), default=None)


def possibili_presidente(lega, s):
    """LEG193: tipo → i dati della richiesta, per quelle che oggi hanno senso."""
    st, seme = lega.stagione, lega.seme
    totale, giornata = len(st.calendario), st.giornata
    gare = pd.durata(totale)
    mercato = min(giornata + gare, scadenza(lega))
    esito = {}
    migliori = sorted(s.rosa, key=lambda g: (-g.valore, g.id))
    contate = min(gare, totale - giornata)      # verso la fine se ne contano meno
    if contate >= pd.GARE[1]:
        giovani = [g for g in migliori if g.eta <= tt.ETA_GIOVANI and not g.salute.fuori
                   and media_minuti(lega, g) < pd.MEDIA_GIOVANE]
        if giovani:
            g = giovani[0]
            media = media_minuti(lega, g)
            piena, leggera = (round(max(pd.MINUTI_GIOVANE[0], min(pd.MINUTI_GIOVANE[1], media + x)))
                              for x in pd.MINUTI_IN_PIU)
            esito[pd.GIOVANE] = {"id": g.id, "soglia": piena, "leggera_a": leggera, "servono": contate,
                                 "scadenza": min(totale, giornata + gare + pd.SCARTO_GARE)}
        ritmo = tecnico_in_panchina(lega, s).dimensioni[pd.DIMENSIONE_RITMO]
        if ritmo <= pd.RITMO_MASSIMO and not mandato_ritmo(s):
            esito[pd.RITMO] = {"soglia": ritmo + pd.RITMO_IN_PIU[0], "leggera_a": ritmo + pd.RITMO_IN_PIU[1],
                               "servono": contate, "scadenza": min(totale, giornata + gare + pd.SCARTO_GARE)}
    if mercato - giornata >= pd.MARGINE_MERCATO:
        esito[pd.STELLA] = {"soglia": pd.PRIMI_STELLA[0], "leggera_a": pd.PRIMI_STELLA[1], "scadenza": mercato}
        primi = migliori[:pd.SCELTA_PREFERITO]
        g = min(primi, key=lambda g: (sp.impronta(seme, "preferito", s.numero, g.id), g.id))
        esito[pd.PREFERITO] = {"id": g.id, "soglia": mercato, "leggera_a": giornata + (mercato - giornata + 1) // 2,
                               "scadenza": mercato}
        soglia = ct.soglia_tassa(lega.regole.tetto, lega.contesto.tetto)
        eccesso = s.monte() - soglia
        if eccesso > cs.EPS:
            piena, leggera = (soglia + x * eccesso for x in pd.QUOTA_TASSA)
            esito[pd.TASSA] = {"soglia": piena, "leggera_a": leggera, "scadenza": mercato}
    sentita = prossima_sentita(lega, s, gare)
    if sentita is not None:
        esito[pd.PARTITA] = {"avversario": sentita[1], "scadenza": sentita[0], "soglia": pd.SCARTO_PARTITA[0],
                             "leggera_a": pd.SCARTO_PARTITA[1]}
    return esito


def possibili_tecnico(lega, s):
    """LEG197: tipo → i dati della richiesta del tecnico, per quelle che oggi hanno senso."""
    st = lega.stagione
    if s.tecnico is None:
        return {}
    totale, giornata = len(st.calendario), st.giornata
    gare = pd.durata(totale)
    mercato = min(giornata + gare, scadenza(lega))
    migliori = sorted(s.rosa, key=lambda g: (-g.valore, g.id))
    esito = {}
    if mercato - giornata >= pd.MARGINE_MERCATO:
        primi = migliori[:pd.PRIMI_RUOLO]
        servono = {r: c.MINIMI[r] / sum(c.MINIMI.values()) for r in c.RUOLI}
        ruolo = min(c.RUOLI, key=lambda r: sum(g.valore for g in primi if g.ruolo == r) / servono[r])
        esito[pd.RUOLO] = {"ruolo": ruolo, "soglia": pd.PRIMI_RUOLO, "scadenza": mercato}
    contate = min(gare, totale - giornata)      # verso la fine se ne contano meno
    if contate >= pd.GARE[1]:
        stanchi = [g for g in s.rosa if g.eta >= pd.ETA_RIPOSO and not g.salute.fuori
                   and media_minuti(lega, g) >= pd.MEDIA_RIPOSO]
        if stanchi:
            g = max(stanchi, key=lambda g: (media_minuti(lega, g), g.id))
            esito[pd.RIPOSO] = {"id": g.id, "soglia": round(media_minuti(lega, g) - pd.MINUTI_RIPOSO),
                                "servono": contate, "scadenza": min(totale, giornata + gare + pd.SCARTO_GARE)}
    return esito


def nuova_richiesta(lega, s):
    """LEG193, LEG197: dopo una giornata, la richiesta di oggi se è arrivato il suo posto e non ce n'è una in corso.
    Restituisce la richiesta o None."""
    st = lega.stagione
    if not lega.regole.motore or aperta(st) is not None or not 0 < st.giornata < len(st.calendario):
        return None
    usati = {(r.da, r.posto) for r in st.presidenza}
    fatti = {r.tipo for r in st.presidenza}
    for quando, da, posto in pd.posti(lega.seme, st.numero, len(st.calendario)):
        if (da, posto) in usati or not quando <= st.giornata <= quando + pd.ATTESA_POSTO:
            continue
        possibili = possibili_presidente(lega, s) if da == pd.PRESIDENTE else possibili_tecnico(lega, s)
        tipi = [t for t in possibili if t not in fatti]
        if not tipi:
            continue
        tipo = pd.scegli_tipo(lega.seme, st.numero, posto, carattere_presidente(lega, s), tipi)
        r = pd.Richiesta(da, tipo, posto, st.giornata, presenti=frozenset(g.id for g in s.rosa), **possibili[tipo])
        st.presidenza.append(r)
        return r
    return None


def dai_fiducia(lega, s, r, punti):
    """LEG194: muove la fiducia per una richiesta: in su al massimo 5 punti a stagione, in giù mai sotto 1."""
    d = s.direttore
    if punti > 0:
        punti = pd.guadagno(lega.stagione.presidenza, punti)
        dopo = pd.limita(d.fiducia + punti)
    else:
        dopo = min(d.fiducia, pd.limita(d.fiducia + punti, pd.MINIMO_FIDUCIA))
    r.fiducia += dopo - d.fiducia
    d.fiducia = dopo


def fissa_minuti(s, gid, minuti):
    """LEG195, LEG197: il tecnico mette d'accordo la rotazione con la richiesta: i minuti fissati del giocatore in ogni
    rotazione dell'utente. Errore se le indicazioni dell'utente non lasciano spazio."""
    in_rosa = {g.id for g in s.rosa}
    nuove = {}
    for quale in dict.fromkeys((tt.TUTTE, *s.rotazioni)):
        x = s.rotazioni.get(quale) or tt.Indicazioni()
        nuove[quale] = tt.Indicazioni(
            x.uomini, {i: v for i, v in x.ruoli.items() if i in in_rosa and (i != gid or v != tt.FUORI)},
            {**{i: m for i, m in x.minuti.items() if i in in_rosa}, gid: int(minuti)})
        problema = tt.problema_indicazioni(nuove[quale], in_rosa)
        if problema:
            raise ValueError(f"La tua rotazione non lascia spazio: {problema[0].lower()}{problema[1:]}")
    s.rotazioni.update(nuove)


def togli_minuti(s, gid, minuti):
    """Finita la richiesta, i minuti fissati per lei si tolgono, se l'utente non li ha cambiati."""
    for quale in sorted(s.rotazioni, key=lambda q: q == tt.TUTTE):
        x = s.rotazioni[quale]
        if x.minuti.get(gid) == int(minuti):
            s.rotazioni[quale] = tt.Indicazioni(x.uomini, dict(x.ruoli), {i: m for i, m in x.minuti.items() if i != gid})
    if tt.TUTTE in s.rotazioni and s.rotazioni[tt.TUTTE].vuote():
        scegli_rotazione(s, tt.TUTTE, None)


def metti_in_campo(lega, s, r):
    """La richiesta accettata dal tecnico va in campo: i minuti nella rotazione, o il ritmo nel mandato."""
    if r.tipo == pd.RITMO:
        m = s.mandato or tt.Mandato()
        r.prima = m.dimensione
        s.mandato = dataclasses.replace(m, dimensione=(pd.DIMENSIONE_RITMO, 1))
        lega.stagione.in_campo.pop(s.numero, None)
    else:
        fissa_minuti(s, r.id, r.soglia)
    r.accordo = True


def chiudi_richiesta(lega, s, r, stato):
    """LEG194, LEG197: la fine di una richiesta, con quello che muove."""
    st = lega.stagione
    r.stato = stato
    if r.accordo:
        if r.tipo == pd.RITMO:
            if mandato_ritmo(s):
                s.mandato = dataclasses.replace(s.mandato, dimensione=r.prima)
            st.in_campo.pop(s.numero, None)
        else:
            togli_minuti(s, r.id, r.soglia)
    if stato == pd.CADUTA:
        r.crediti = 0.0
    elif r.da == pd.PRESIDENTE:
        riesce, fallisce, rifiuto = pd.effetti(r, carattere_presidente(lega, s))
        dai_fiducia(lega, s, r, {pd.RIUSCITA: riesce, pd.FALLITA: fallisce, pd.RIFIUTATA: rifiuto}[stato])
    else:
        muovi_rapporto(lega, s, {pd.RIUSCITA: "mantenuta", pd.FALLITA: "mancata", pd.RIFIUTATA: "no"}[stato])
    if stato == pd.RIUSCITA and r.crediti:
        cs.muovi(s, r.crediti, "Dal presidente")
    st.storie.append((st.giornata, s.numero, "richiesta_" + stato, (st.presidenza.index(r),)))


def accetta_richiesta(lega, s, r):
    r.stato, r.giornata = pd.APERTA, lega.stagione.giornata


def crediti_possibili(lega):
    """LEG194: i crediti del presidente si chiedono una volta a stagione, a lui o per il tecnico."""
    return not any(r.crediti for r in lega.stagione.presidenza)


def risposte_possibili(lega, s, r):
    return pd.risposte(r, s.tecnico is not None, crediti_possibili(lega))


def parere_tecnico(lega, s, r):
    """LEG195: se il tecnico è d'accordo con la richiesta."""
    t = s.tecnico
    preferenza = t.giovani if r.tipo == pd.GIOVANE else t.dimensioni[pd.DIMENSIONE_RITMO]
    return pd.concorda(r.tipo, preferenza, t.competenze.get("flessibilita", 50.0), s.rapporto)


def rispondi(lega, s, risposta):
    """LEG194-LEG197: l'utente risponde alla richiesta di oggi. Restituisce (richiesta, esito): vero o falso quando
    qualcun altro dice sì o no, altrimenti None."""
    st = lega.stagione
    r = aperta(st) if st is not None else None
    if r is None or r.stato != pd.NUOVA:
        raise ValueError("Non c'è nessuna richiesta a cui rispondere")
    if risposta not in risposte_possibili(lega, s, r):
        raise ValueError("Questa risposta ora non si può dare")
    fiducia, quale = s.direttore.fiducia, carattere_presidente(lega, s)
    prova = lambda voce, p: sp.impronta(lega.seme, voce, st.numero, r.da, r.posto) < p    # noqa: E731
    crediti = round(pd.CREDITI_OFFERTI * lega.regole.cassa.entrata / cs.ENTRATA, 2)
    if r.da == pd.TECNICO:
        if risposta == "porta":
            appoggio = prova("appoggio", pd.p_appoggio(r.tipo, fiducia, quale))
            if appoggio and r.tipo == pd.RIPOSO:
                metti_in_campo(lega, s, r)   # prima di segnare il sì: se la rotazione non lo permette, non è successo niente
            r.parere = appoggio
            if appoggio:
                if r.tipo != pd.RIPOSO and crediti_possibili(lega):
                    r.crediti = crediti
                accetta_richiesta(lega, s, r)
            return r, appoggio
        if risposta == "rifiuta":
            chiudi_richiesta(lega, s, r, pd.RIFIUTATA)
            return r, None
        if r.tipo == pd.RIPOSO:
            metti_in_campo(lega, s, r)
        dai_fiducia(lega, s, r, pd.FIDUCIA_CONTRO if r.parere is False else pd.FIDUCIA_SENZA[r.tipo])
        accetta_richiesta(lega, s, r)
        return r, None
    if risposta in pd.TRATTATIVE:
        r.trattata, r.concessa = risposta, prova("tratta", pd.p_trattativa(risposta, fiducia, quale))
        if r.concessa and risposta == pd.CREDITI:
            r.crediti = crediti
        elif r.concessa:
            r.soglia = r.leggera_a
            if r.tipo == pd.PREFERITO:
                r.scadenza = int(r.leggera_a)
        return r, r.concessa
    if risposta == "senti":
        concorda = parere_tecnico(lega, s, r)
        if concorda:
            metti_in_campo(lega, s, r)
            muovi_rapporto(lega, s, "concorda")
            accetta_richiesta(lega, s, r)
        r.parere = concorda
        return r, concorda
    if risposta == "convinci":
        convinto = prova("convinci", pd.p_convinci(s.rapporto, s.tecnico.competenze.get("flessibilita", 50.0)))
        if convinto:
            metti_in_campo(lega, s, r)
            accetta_richiesta(lega, s, r)
        r.convinto = convinto
        muovi_rapporto(lega, s, "convinto" if convinto else "non_convinto")
        return r, convinto
    if risposta == "insisti":
        metti_in_campo(lega, s, r)
        muovi_rapporto(lega, s, "imposto")
        accetta_richiesta(lega, s, r)
    elif risposta == "difendi":
        muovi_rapporto(lega, s, "difeso")
        chiudi_richiesta(lega, s, r, pd.RIFIUTATA)
    elif risposta == "rifiuta":
        chiudi_richiesta(lega, s, r, pd.RIFIUTATA)
    else:
        if r.tipo in pd.DI_CAMPO and s.tecnico is not None and not parere_tecnico(lega, s, r):
            muovi_rapporto(lega, s, "scavalcato")
        accetta_richiesta(lega, s, r)
    return r, None


def controlla_richieste(lega, s, minuti=None, fine=False):
    """LEG193, LEG197: dopo ogni giornata (minuti: quelli della formazione, per id) e a fine regular season: la
    richiesta di oggi è riuscita, fallita, senza risposta da troppo tempo o caduta."""
    st = lega.stagione
    r = aperta(st)
    if r is None:
        return
    in_rosa = {g.id: g for g in s.rosa}
    esito = giudica(lega, s, r, in_rosa, minuti or {}, fine)
    if esito is not None:
        chiudi_richiesta(lega, s, r, esito)


def giudica(lega, s, r, in_rosa, minuti, fine):
    """Lo stato nuovo della richiesta, o None se resta com'è."""
    st = lega.stagione
    if r.stato == pd.NUOVA:
        if r.id is not None and r.id not in in_rosa:
            return pd.FALLITA if r.tipo == pd.PREFERITO else pd.CADUTA
        return pd.RIFIUTATA if fine or st.giornata >= min(r.giornata + pd.RISPOSTA, r.scadenza) else None
    scaduta = fine or st.giornata >= r.scadenza
    if r.tipo in (pd.GIOVANE, pd.RIPOSO):
        if r.id not in in_rosa:
            return pd.FALLITA if r.tipo == pd.GIOVANE else pd.CADUTA
        if minuti and (r.id in minuti or not in_rosa[r.id].salute.fuori):
            r.somma += minuti.get(r.id, 0.0)
            r.gare += 1
        if r.gare < r.servono and not scaduta:
            return None
        if r.gare < max(1, r.servono // 2):
            return pd.CADUTA                        # infortunato: non se ne può fare una colpa a nessuno
        media = r.somma / r.gare
        bene = media >= r.soglia - pd.TOLLERANZA_MINUTI if r.tipo == pd.GIOVANE else (
            media <= r.soglia + pd.TOLLERANZA_MINUTI)
        return pd.RIUSCITA if bene else pd.FALLITA
    if r.tipo == pd.RITMO:
        r.gare += in_campo(lega, s).tecnico.dimensioni[pd.DIMENSIONE_RITMO] >= r.soglia if minuti else 0
        return pd.RIUSCITA if r.gare >= r.servono else pd.FALLITA if scaduta else None
    if r.tipo == pd.PREFERITO:
        return pd.FALLITA if r.id not in in_rosa else pd.RIUSCITA if scaduta else None
    if r.tipo == pd.TASSA:
        return pd.RIUSCITA if s.monte() <= r.soglia + cs.EPS else pd.FALLITA if scaduta else None
    if r.tipo == pd.PARTITA:
        gara = next((x for x in reversed(st.risultati) if x.giornata == r.scadenza and s.numero in (x.casa, x.ospite)),
                    None)
        if gara is None:
            return None
        scarto = (gara.punti_casa - gara.punti_ospite) * (1 if gara.casa == s.numero else -1)
        return pd.RIUSCITA if scarto > 0 or -scarto <= r.soglia else pd.FALLITA
    primi = sorted(s.rosa, key=lambda g: (-g.valore, g.id))[:int(r.soglia)]
    arrivato = any(g.id not in r.presenti and (r.ruolo is None or g.ruolo == r.ruolo) for g in primi)
    return pd.RIUSCITA if arrivato else pd.FALLITA if scaduta else None


def tecnico_libero(lega, tid):
    t = next((t for t in lega.tecnici if t.id == tid), None)
    if t is None or t.stato != tc.LIBERO:
        raise ValueError("Tecnico non disponibile")
    return t


def prendi_tecnico(lega, s, tid, anni=None):
    """L'utente prende un tecnico libero per 1-5 stagioni allo stipendio di mercato (LEG091). Chi c'era lascia il
    posto: con il contratto in corso è un esonero, e il club paga l'uscita (LEG090). A stagione iniziata il nuovo
    tecnico costa subito metà stipendio e familiarità e intesa si riallineano."""
    anni = controlla_anni(anni)
    t = tecnico_libero(lega, tid)
    vecchio = s.tecnico
    k = in_corso(vecchio)
    controlla_cassa(s, k, vecchio.nome if vecchio is not None else "", tc.stipendio(t, lega.contesto.media_tecnici, lega.regole.cassa))
    if vecchio is not None:
        tc.libera(s, esonero=k is not None)
    tc.firma(s, t, lega.contesto.media_tecnici, lega.regole.cassa, anni)
    cambia_rapporto(lega, s)
    if lega.stagione is not None:
        estate = lega.contesto.passo > NOMI_PASSI.index("playoff")
        allinea_intesa(lega, estate=estate)
        if lega.regole.motore and not estate:   # LEG210: sceglie subito i suoi schemi
            schemi_club(lega, s)
    return t


def persona_libera(lega, pid):
    p = next((p for p in lega.staff.persone if p.id == pid), None)
    if p is None or p.stato != sf.LIBERO:
        raise ValueError("Non disponibile")
    return p


def prendi_staff(lega, s, pid, anni=None):
    """L'utente prende una persona libera dello staff per 1-5 stagioni (LEG051, LEG091); chi c'era nel ruolo lascia
    il posto, con l'uscita anticipata se il contratto è in corso."""
    anni = controlla_anni(anni)
    p = persona_libera(lega, pid)
    attuale = s.staff.get(p.ruolo)
    k = in_corso(attuale)
    controlla_cassa(s, k, attuale.nome if attuale is not None else "", sf.stipendio(p, lega.regole.cassa))
    if k is not None:
        cs.esci(s, k, f"Uscita anticipata di {attuale.nome}")
    sf.prendi(s, p, lega.regole.cassa, anni)
    return p


def rinnova_scaduto(lega, s, chi, anni=None):
    """L'utente rinnova il contratto scaduto del tecnico (chi = "tecnico") o di una persona dello staff (chi = il
    ruolo) allo stipendio di oggi, per 1-5 stagioni, se la cassa lo paga (LEG091)."""
    anni = controlla_anni(anni)
    x = s.tecnico if chi == "tecnico" else s.staff.get(chi)
    if x is None or in_corso(x) is not None:
        raise ValueError("Il contratto non è scaduto")
    if chi == "tecnico" and rifiuta_rinnovo(s):
        raise ValueError(f"{x.nome} non vuole rinnovare: il rapporto con te si è rotto")
    par = lega.regole.cassa
    stipendio = tc.stipendio(x, lega.contesto.media_tecnici, par) if chi == "tecnico" else sf.stipendio(x, par)
    if not cs.accessibile(s, stipendio):
        raise ValueError(f"Cassa insufficiente: il rinnovo costa {ct.in_crediti(cs.costo_firma(s, stipendio))}, "
                         f"disponibili {cifra(cs.disponibile(s))}")
    if chi == "tecnico":
        x.contratto = ct.firma_tecnico(stipendio, anni)
    else:
        sf.prendi(s, x, par, anni)
    return x


def lascia_scaduti(s):
    """Fine delle scelte estive dell'utente: tecnico e staff con il contratto scaduto e non rinnovato se ne vanno.
    Restituisce chi se ne va."""
    via = []
    if s.tecnico is not None and in_corso(s.tecnico) is None:
        via.append(s.tecnico)
        tc.libera(s)
    for ruolo in list(s.staff):
        if in_corso(s.staff[ruolo]) is None:
            via.append(s.staff[ruolo])
            sf.lascia(s, ruolo)
    return via


def lascia_utente(s):
    """LEG042: il club dell'utente esonerato passa al computer: via le scelte che erano solo dell'utente."""
    s.utente = False
    s.conoscenza.seme = None
    s.rinnovi.clear()
    s.offerte.clear()
    s.durate.clear()
    s.forme.clear()
    s.ultime.clear()
    s.cifre.clear()
    s.rifiuti.clear()
    s.qualificanti.clear()
    s.incarichi, s.osservazioni, s.rapporti = [], {}, []
    s.priorita = tt.NORMALE
    s.rotazioni = {}
    s.gerarchie = s.situazioni = None
    s.contro = {}
    if s.schemi is not None:
        s.schemi.voluti, s.schemi.studio = {}, None
    s.rapporto = pd.RAPPORTO_INIZIO


def nuovo_club(lega, numero):
    """LEG042: dopo l'esonero l'utente riparte da uno dei club che hanno appena cambiato direttore."""
    st = lega.stagione
    if st is None or st.esonero_utente is None or numero not in st.club_offerti:
        raise ValueError("Questo club non ti ha offerto il posto")
    s = lega.per_numero[numero]
    s.utente, s.direttore = True, dr.utente()
    s.conoscenza.seme = f"{lega.seme}|utente|{numero}"   # DEC32
    st.club_offerti = []
    st.presidenza = []        # le richieste erano del presidente di prima (DEC84)
    return s


def completa_utente(lega, s):
    """LEG089: il computer completa la rosa dell'utente fino ai minimi di ruolo e a 12 giocatori, con il punteggio
    del draft, e chi arriva firma una stagione al minimo. Restituisce chi è arrivato."""
    prima = set(g.id for g in s.rosa)
    lega.liberi, _ = draft.completa_rose([s], lega.liberi, lega.riserva, lega.rnd)
    mc.completa_contratti([s], lega.contesto.tetto)
    return [g for g in s.rosa if g.id not in prima]


# ---------------------------------------------------------------- passi

def inizio(lega):
    """1. Le regole votate d'estate (LEG216), pagamenti della cassa (stipendi di tecnico e staff) e tassa di lusso
    (LEG086, LEG090), pausa estiva (LEG059), classe del prossimo draft, rotazioni, obiettivi della proprietà,
    calendario, piani di allenamento (LEG076, LEG078), intesa, morale e mandati. Le matricole sono le scelte del draft
    annuale della stagione appena finita."""
    if lega.contesto.riforme:
        lega.regole = dataclasses.replace(lega.regole, **lega.contesto.riforme)
        lega.contesto.riforme = {}
        lg.applica_regole(lega)
    fissa_conference(lega)
    matricole = ({x[3] for x in lega.stagione.scelte} if lega.stagione is not None
                 else set(lega.inizio.get("matricole", ())))   # LEG299: gli ultimi scelti nella NBA
    prima = sts.valutazioni(lega.stagione.statistiche.get(REGULAR)) if lega.stagione is not None else {}
    if lega.stagione is not None:
        for g in [g for s in lega.squadre for g in s.tutti] + lega.liberi:
            sl.pausa_estiva(g)
    st = lega.stagione = lg.Stagione(numero=lega.contesto.stagione, matricole=matricole, valutazioni_prima=prima)
    for s in lega.squadre:
        s.rapporto += pd.ESTATE * (pd.RAPPORTO_INIZIO - s.rapporto)   # LEG196
        cs.paga(s)
        dovuta = 0.0 if nba.esente(lega.regole, st.numero) else ct.tassa(lega.regole.tetto, lega.contesto.tetto, s.monte())
        mancano = cs.paga_tassa(s, dovuta)
        if dovuta > 0:
            st.tasse[s.numero] = (dovuta, mancano)
        if mancano > 0:
            dr.premia(s.direttore, -ct.MALUS_TASSA * mancano / lega.regole.cassa.livello)
        s.monte_inizio, s.monte_fine = s.monte(), None   # LEG240
    dividi_tassa(lega)
    leva = lg.rifornisci(lega)               # LEG221: prima che la riserva finisca
    if leva:
        st.conteggi["leva"] = leva
    figli = fg.entrano(lega)                 # LEG314
    quanti = draft.quanti_in_classe(len(lega.squadre), lega.regole.giri_annuali) - len(figli)
    st.classe = draft.estrai_classe(lega.riserva, quanti, lega.rnd) + figli
    for s in lega.squadre:
        s.calcola_rotazione()
    st.forze_rose = {s.numero: s.rotazione.forza for s in lega.squadre}
    dr.fissa_obiettivi(lega.squadre, lambda s: s.rotazione.forza + tc.effetto(s.tecnico))
    st.obiettivi = {s.numero: s.direttore.obiettivo for s in lega.squadre}
    st.calendario, st.neutre = cal.calendario_gironi(numeri(lega), lega.rnd, gironi(lega))
    fissa_giorni(lega)
    st.record = {s.numero: [0, 0] for s in lega.squadre}
    estrai_coppa(lega)
    piani_inizio(lega)
    rv.prepara(lega.rivali, lega.seme, numeri(lega))   # LEG265
    rv.estate(lega.rivali, {g.id for s in lega.squadre for g in s.tutti} | {g.id for g in lega.liberi}, st.numero)
    allinea_intesa(lega)
    for s in lega.squadre:
        s.morale = tt.MORALE_INIZIO
        if lega.regole.motore and not s.utente:
            s.mandato = mandato_computer(lega, s)
    if lega.regole.motore:
        st.imparati = schemi_inizio(lega)
    apri_finestra_stagione(lega)
    apri_graduatorie(lega)


def apri_graduatorie(lega):
    """DEC127, DEC128: la prima uscita, prima della stagione (solo con il motore, come i premi)."""
    lega.stagione.graduatorie = gd.vuote()
    if lega.regole.motore:
        aggiorna_graduatorie(lega)


def apri_panchine(lega):
    """LEG294: prima della prima giornata, quante gare si aspetta di vincere ogni club. In un salvataggio di prima di DEC136 si
    fa al primo passaggio, e le gare già giocate vanno al tecnico di oggi."""
    st = lega.stagione
    if st.attese or not lega.regole.motore:
        return
    st.attese = gd.attese(lega.squadre)
    for k, (vinte, _) in st.record.items():
        t = lega.per_numero[k].tecnico
        if t is not None and (n := giocate(lega, k)):
            st.panchine[k] = {t.id: [n, vinte]}


def aggiorna_graduatorie(lega):
    """LEG275-LEG277: classifica di forza, corsa all'MVP (quando si è giocato) e mock draft con la stagione di oggi."""
    st = lega.stagione
    st.graduatorie[gd.FORZA].append(gd.classifica_forza(lega.squadre, st))
    if st.giornata:
        st.graduatorie[gd.MVP].append(gd.corsa_mvp(st.statistiche[REGULAR], lega.giocatori, st.giornata, quota_premi(lega)))
    aggiorna_mock(lega)


def aggiorna_mock(lega):
    """LEG277: il mock draft: dopo la lotteria con l'ordine vero; prima con quello che darebbe la classifica di oggi senza
    lotteria, o quella di forza finché non si gioca."""
    st = lega.stagione
    if st.draft is not None:
        turni, uscita = st.draft.turni, "lotteria"
        if st.graduatorie[gd.MOCK] and st.graduatorie[gd.MOCK][-1]["uscita"] == uscita:   # LEG296: dopo uno scambio
            st.graduatorie[gd.MOCK].pop()
    else:
        f = formato(lega)
        ordine = (sorted(st.provvisoria, key=lambda k: (st.provvisoria[k], k)) if st.giornata
                  else st.graduatorie[gd.FORZA][-1]["ordine"])
        dentro = {k for g in f.gruppi(ordine) for k in g[:f.per_gruppo]}
        o = draft.ordine_annuale([lega.per_numero[k] for k in ordine], dentro, draft.NESSUNA, None)
        premio = [st.final_eight[-1][0].vincente] if premia_con_scelta(lega) else []
        turni = gd.turni_previsti(lega.squadre, draft.prossimo_draft(lega.squadre),
                                  [o.primo, o.secondo, o.secondo][:lega.regole.giri_annuali], premio)
        uscita = st.giornata
    st.graduatorie[gd.MOCK].append(gd.mock_draft(turni, lega.squadre, st, lega.seme, uscita))


def premia_con_scelta(lega):
    """LEG256: vero se chi ha vinto la coppa di questa stagione ha una scelta in più."""
    st = lega.stagione
    return (lega.regole.premio_coppa == rg.SCELTA and st.tabellone_final_eight is not None
            and st.tabellone_final_eight.finito)


def fissa_giorni(lega):
    """LEG286: il giorno di ogni gara della regular season, con un caso suo (seme della carriera e stagione): il resto della
    lega non cambia. A stagione cominciata le giornate già giocate tengono la data che avevano."""
    st = lega.stagione
    st.giorni = cal.giorni_gare(st.calendario, random.Random(f"{lega.seme}|giorni|{st.numero}"), st.giornata)


def citta_club(lega, numero):
    """LEG288: (città, vero se è quella del nome) di un club, per i viaggi."""
    return vg.citta(lega.seme, numero, lega.per_numero[numero].nome)


def programmi(lega):
    """LEG286-LEG288: numero → {giornata: viaggi.Tappa}: giorni, riposi e chilometri di ogni club nella regular season."""
    st = lega.stagione
    return vg.programmi(st, {k: citta_club(lega, k)[0] for k in st.record},
                        lambda g, casa: vg.campo_neutro(lega.seme, st.numero, g, casa), meta(lega))


def data_gara(st, k, numero):
    """LEG286: la data della gara di un club nella giornata k (da 1); se riposa, quella della giornata."""
    for coppia, giorno in zip(st.calendario[k - 1], st.giorni[k - 1]):
        if numero in coppia:
            return cal.data_da_giorno(giorno)
    return cal.data_giornata(k, len(st.calendario))


def giornate_fino(st, giorno, numero):
    """LEG286: quante giornate il club ha giocato (o riposato) entro quel giorno compreso."""
    return sum(1 for k in range(1, len(st.calendario) + 1) if data_gara(st, k, numero) <= giorno)


def fino_alla_prossima(st, tappe, k):
    """LEG287, LEG288: (giorni in rapporto alla media del girone, chilometri) dalla gara della giornata k alla prossima del club;
    dopo l'ultima di un girone il riposo è lungo e il viaggio non conta."""
    dopo = next((tappe[j] for j in range(k + 1, len(st.calendario) + 1) if j in tappe), None)
    if dopo is None or dopo.riposo is None:
        return sl.RECUPERO_GIORNI[1], 0
    return dopo.riposo / cal.passo_medio(k, len(st.calendario)), dopo.km


def estrai_coppa(lega):
    """LEG274: prima della prima giornata si estraggono le giornate della coppa, con un caso suo (seme della carriera e
    stagione): il resto della lega non cambia."""
    st = lega.stagione
    if lega.regole.coppa:   # LEG256
        st.giornate_coppa = cal.estrai_coppa(st.calendario, meta(lega), random.Random(f"{lega.seme}|coppa|{st.numero}"))


def ordine_coppa(lega):
    """LEG274: la classifica che dà i posti nella coppa: quella delle sue giornate, provvisoria finché non si sono giocate
    tutte. Nelle stagioni cominciate prima di DEC126 è quella di metà stagione."""
    st = lega.stagione
    if not st.giornate_coppa:
        return st.classifica_meta
    return st.classifica_coppa or tabella_coppa(lega)[0]


def tabella_coppa(lega):
    """La classifica della coppa di oggi, con le vittorie e i punti (LEG274)."""
    st = lega.stagione
    ordine = st.classifica_meta or sorted(numeri(lega), key=lambda k: (st.provvisoria.get(k, 0), k))
    return cal.classifica_coppa(st.risultati, set(st.giornate_coppa), ordine)


def dividi_tassa(lega):
    """LEG250: se la lega l'ha votato, i crediti della tassa di lusso appena pagata vanno in parti uguali ai club che non
    la pagano."""
    st = lega.stagione
    senza = [s for s in lega.squadre if s.numero not in st.tasse]
    pagata = sum(dovuta - mancano for dovuta, mancano in st.tasse.values())
    if not lega.regole.tassa_divisa or not senza or pagata <= 0:
        return
    st.conteggi["tassa_divisa"] = parte = round(pagata / len(senza), 2)
    for s in senza:
        cs.muovi(s, parte, "Parte della tassa di lusso")


def completa_classe(lega):
    """LEG221: nelle carriere salvate prima di DEC95 la riserva può essere già finita e la classe di questa stagione
    vuota o corta: prima del draft si completa con una leva. Restituisce quanti giocatori ha aggiunto."""
    st = lega.stagione
    if st is None or st.numero != lega.contesto.stagione or st.draft is not None:
        return 0
    # i club di inizio stagione: le squadre nuove dell'estate non allargano la classe (LEG220)
    mancano = draft.quanti_in_classe(len(st.record), lega.regole.giri_annuali) - len(st.classe)
    if mancano <= 0:
        return 0
    st.conteggi["leva"] = lg.rifornisci(lega)
    st.classe += draft.estrai_classe(lega.riserva, mancano, lega.rnd)
    return mancano


def gioca_giornate(lega, fino):
    st = lega.stagione
    if fino > 0:
        prime_firme(lega)   # LEG309
    apri_panchine(lega)
    gioca = gare(lega, REGULAR)
    while st.giornata < fino:
        st.giorno += 1
        if lega.regole.motore:
            discorsi_computer(lega)
        neutro = st.giornata in st.neutre        # DEC60, LEG164: il terzo incontro in campo neutro
        for casa, ospite in st.calendario[st.giornata]:
            pc, po, ot = gioca(casa, ospite, neutro)
            st.risultati.append(cal.Risultato(st.giornata + 1, casa, ospite, pc, po, ot))
            for k, fatti, subiti in ((casa, pc, po), (ospite, po, pc)):
                st.record[k][0] += fatti > subiti
                st.record[k][1] += fatti - subiti
                if st.attese:
                    gd.conta_panchina(st.panchine, k, lega.per_numero[k].tecnico, fatti > subiti)
        st.giornata += 1
        fatte = {k: giocate(lega, k) for k in st.record}
        ordine = sorted(st.record, key=lambda k: (-st.record[k][0] / max(1, fatte[k]), -st.record[k][1], k))
        st.provvisoria = {k: i for i, k in enumerate(ordine, start=1)}
        piani_settimana(lega)
        osserva_giornata(lega)
        if lega.regole.motore:
            for g in lega.liberi:
                sl.da_svincolato(g)
            settimana(lega)
            umore_giornata(lega)
            asg.chiudi(st.periodi, st.premi_periodi, st.giornata, len(st.calendario), formato(lega).est)
            if asg.MESE not in st.periodi:   # è finito il mese
                aggiorna_graduatorie(lega)
        mercato_giornata(lega)


def andata(lega):
    """2. Girone d'andata (prima metà della regular season, DEC60): giornate 1 … meta, poi la classifica di metà
    stagione e, con il motore, i convocati per l'All-Star Game (DEC76, LEG176)."""
    gioca_giornate(lega, meta(lega))
    lega.stagione.classifica_meta = cal.classifica(numeri(lega), lega.stagione.risultati, lega.rnd)[0]
    if lega.stagione.giornate_coppa:   # LEG274
        lega.stagione.classifica_coppa = tabella_coppa(lega)[0]
    if lega.regole.motore:
        lega.stagione.all_star = asg.convoca(lega.stagione.statistiche[REGULAR], lega.giocatori)


def all_star(lega):
    """DEC76, DEC135: l'All-Star Weekend, tra la coppa e il girone di ritorno: la partita dei giovani (LEG289), le gare
    (LEG290-LEG293) e l'All-Star Game (LEG177). Non cambia la lega: il suo caso viene dal seme della carriera e dal numero
    della stagione, i giocatori non prendono stanchezza, infortuni o record."""
    st = lega.stagione
    if not lega.regole.motore:
        return
    regular = st.statistiche[REGULAR]
    a = st.all_star = st.all_star or asg.convoca(regular, lega.giocatori)
    if a is None or a.gara is not None:
        return
    disponibile = functools.partial(sl.disponibile, squalifiche=False)
    asg.sostituisci(a, regular, lega.giocatori, disponibile)
    panchine = [s for s in (lega.per_numero[k] for k in st.classifica_meta) if s.tecnico is not None][:4]
    while len(panchine) < 4:   # quasi tutti i club senza tecnico: i traghettatori
        panchine.append(next(s for s in lega.squadre if s not in panchine))
    tecnici = [(tecnico_in_panchina(lega, s), s.numero) for s in panchine]
    seme = f"{lega.seme}|all-star|{st.numero}"
    a.gara = dettaglio(asg.gioca(a, regular, lega.giocatori, tecnici[:2], lega.dati, seme))
    giovani = wk.giovani(regular, lega.giocatori, disponibile)
    if giovani is not None:
        giovani.gara = dettaglio(asg.gioca(giovani, regular, lega.giocatori, tecnici[2:], lega.dati, f"{seme}|giovani"))
    a.weekend = {"giovani": giovani, "gare": wk.gare(regular, lega.giocatori, disponibile, lega.dati.formule, seme)}


def apri_final_eight(lega):
    st = lega.stagione
    if st.tabellone_final_eight is None:
        st.tabellone_final_eight = cal.apri_final_eight(ordine_coppa(lega))
        st.final_eight = st.tabellone_final_eight.turni
    return st.tabellone_final_eight


def giornata_final_eight(lega):
    """Un turno della Final Eight. Restituisce le gare giocate, come (serie, risultato)."""
    t = apri_final_eight(lega)
    if not t.finito:
        lega.stagione.giorno += 1
    return cal.giornata(t, gare(lega, FINAL_EIGHT))


def final_eight(lega):
    """3. Final Eight (LEG007, LEG274), un turno alla volta."""
    if not lega.regole.coppa:   # LEG256: la lega l'ha tolta
        return
    st = lega.stagione
    t = apri_final_eight(lega)
    while not t.finito:
        giornata_final_eight(lega)
    st.problemi += cal.controlla_final_eight(st.final_eight, ordine_coppa(lega))
    if lega.regole.premio_coppa == rg.CREDITI:   # LEG256
        cs.muovi(lega.per_numero[t.vincente], round(PREMIO_CREDITI * lega.regole.cassa.livello, 2), "Premio della coppa")


def ordine_playoff(lega):
    """LEG256: la classifica che dà i posti ai playoff: quella della regular season, ma se la lega l'ha votato chi ha
    vinto la coppa, quando è più in basso, prende l'ultimo posto diretto (della sua conference, LEG259)."""
    st = lega.stagione
    ordine, f = list(st.classifica), formato(lega)
    if lega.regole.premio_coppa != rg.POSTO or not st.final_eight or not ordine:
        return ordine
    k = st.final_eight[-1][0].vincente
    gruppo = next(g for g in f.gruppi(ordine) if k in g)
    if gruppo.index(k) >= f.dirette:
        ordine.remove(k)
        ordine.insert(ordine.index(gruppo[f.dirette - 1]), k)
    return ordine


def meta_stagione(lega):
    """4. All-Star Game (LEG177); esoneri dei direttori con pazienza 1 molto sotto l'obiettivo, se il club può pagare
    l'uscita e un libero (LEG033, LEG090); finestra di scambi (LEG092-LEG095), che si chiude al ritorno (se la scadenza è
    dopo, LEG255, resta aperta come prima). Chi cambia tecnico o giocatori rifà la formazione alla gara dopo (LEG061)."""
    all_star(lega)
    st = lega.stagione
    cambiate = []
    media = lega.contesto.media_tecnici
    for posizione, k in enumerate(st.classifica_meta, start=1):
        s = lega.per_numero[k]
        if (not s.utente and s.tecnico is not None and dr.cambia_tecnico_meta(s.direttore, posizione)
                and tc.puo_esonerare(s, lega.tecnici, media, lega.regole.cassa)):
            esonerato = s.tecnico
            tc.libera(s, esonero=True)
            tc.assumi([s], lega.tecnici, lega.rnd, lega.regole.cassa, media, {k: esonerato})
            cambiate.append(k)
            if lega.regole.motore and not s.utente:
                s.mandato = mandato_computer(lega, s)
    st.conteggi["esoneri_meta"] = len(cambiate)
    allinea_intesa(lega)
    if lega.regole.motore:   # LEG210
        st.profilo = {}
        st.profilo = profilo_schemi(lega)
        for s in lega.squadre:
            schemi_club(lega, s)
            scelta_schemi(lega, s)
    if scade_dopo(lega):
        st.quadro = None   # si rifà con la classifica di metà stagione
    else:
        apri_finestra(lega, meta=True)


def ritorno(lega):
    """5. Chiusura della finestra di scambi (o alla sua scadenza, LEG255), girone di ritorno e classifica della regular
    season."""
    if not scade_dopo(lega):
        chiudi_finestra(lega)
    st = lega.stagione
    gioca_giornate(lega, len(st.calendario))
    st.classifica, st.tabella = cal.classifica(numeri(lega), st.risultati, lega.rnd)
    st.provvisoria = {k: i for i, k in enumerate(st.classifica, start=1)}
    if lega.regole.motore and lega.utente is not None:
        controlla_promesse(lega, lega.utente, fine=True)   # LEG190
        controlla_richieste(lega, lega.utente, fine=True)  # LEG193
    st.problemi += cal.controlla_regular(numeri(lega), st.risultati, gironi(lega))
    st.conteggi["morale_fine_regular"] = statistics.fmean(s.morale for s in lega.squadre)


def in_corsa(lega, k):
    """Vero se a fine regular season il club k è ai playoff o al play-in."""
    return nel_gruppo(lega, ordine_playoff(lega), k).index(k) < formato(lega).play_in


def ai_playoff_diretta(lega, k):
    """Vero se a fine regular season il club k ha un posto ai playoff senza play-in."""
    return nel_gruppo(lega, ordine_playoff(lega), k).index(k) < formato(lega).dirette


def da_scegliere(lega, teste):
    """LEG258: chi deve scegliere adesso l'avversario del primo turno e tra chi: (testa di serie, liberi), o None se hanno
    già scelto tutti. In ogni conference sceglie prima chi è arrivato più in alto; l'ultima non ha scelta."""
    st = lega.stagione
    for gruppo in teste:
        meta = len(gruppo) // 2
        liberi = [k for k in gruppo[meta:] if k not in st.avversari.values()]
        chi = next((k for k in gruppo[:meta] if k not in st.avversari), None)
        if chi is not None:
            return chi, liberi
    return None


def scegli_avversari(lega, teste, aspetta=False):
    """LEG258: ogni club del computer sceglie l'avversario più debole. Con «aspetta» si ferma quando tocca all'utente e c'è
    ancora da scegliere: vero se tutti hanno scelto."""
    st = lega.stagione
    while (tocca := da_scegliere(lega, teste)) is not None:
        chi, liberi = tocca
        if aspetta and len(liberi) > 1 and lega.per_numero[chi].utente:
            return False
        st.avversari[chi] = min(liberi, key=lambda k: (forza_gara(lega, lega.per_numero[k]), k))
    return True


def scelta_avversario(lega):
    """LEG258: gli avversari tra cui l'utente può scegliere adesso, o elenco vuoto se non tocca a lui."""
    st = lega.stagione
    p, f = st.tabellone_play_in, formato(lega)
    if not f.scelta or p is None or not p.finito or st.tabellone_playoff is not None:
        return []
    tocca = da_scegliere(lega, cal.teste_di_serie(p.ordine, p.settima, p.ottava, f))
    return tocca[1] if tocca is not None and lega.per_numero[tocca[0]].utente else []


def avversario_utente(lega, k):
    """LEG258: l'utente sceglie l'avversario del primo turno; poi scelgono gli altri e si apre il tabellone."""
    if k not in scelta_avversario(lega):
        raise ValueError("Questo avversario non si può scegliere")
    lega.stagione.avversari[lega.utente.numero] = k
    apri_playoff(lega)


def apri_playoff(lega, aspetta=False):
    """Prima della prima gara del play-in: i discorsi dei club del computer (LEG073). Finito il play-in, il tabellone e, se
    la lega l'ha votato, il torneo per la prima scelta (LEG261). Con «aspetta» il tabellone non si apre finché l'utente non
    ha scelto il suo avversario (LEG258)."""
    st, f = lega.stagione, formato(lega)
    if st.tabellone_play_in is None:
        if lega.regole.motore:
            discorsi_computer(lega)
        st.tabellone_play_in = cal.PlayIn(ordine_playoff(lega), formato=f)
        st.play_in = st.tabellone_play_in.gare
    p = st.tabellone_play_in
    if p.finito and st.tabellone_playoff is None:       # finito il play-in (subito, senza play-in): il tabellone
        teste = cal.teste_di_serie(p.ordine, p.settima, p.ottava, f)
        if f.scelta and not scegli_avversari(lega, teste, aspetta):
            return p
        st.teste_play_in = (p.settima, p.ottava)
        st.tabellone_playoff = cal.apri_playoff(p.ordine, p.settima, p.ottava, f, st.avversari)
        st.playoff = st.tabellone_playoff.turni
        if lega.regole.lotteria == draft.TORNEO:
            dentro = {k for gruppo in teste for k in gruppo}
            st.torneo = cal.apri_torneo([k for k in st.classifica[::-1] if k not in dentro])
    return p


def giornata_playoff(lega):
    """Una giornata di play-in (due in tutto) o di playoff: ogni serie aperta del turno gioca la sua gara dopo
    (DEC31); nelle prime giornate dei playoff si gioca anche il torneo per la prima scelta, un turno al giorno (LEG261).
    Restituisce le gare giocate, come (serie, risultato)."""
    st = lega.stagione
    p = apri_playoff(lega)
    if not playoff_finiti(lega):
        st.giorno += 1
    if not p.finito:
        fatte = cal.giornata_play_in(p, gare(lega, PLAY_IN))
        apri_playoff(lega, aspetta=True)
        return fatte
    fatte = cal.giornata(st.tabellone_playoff, gare(lega, PLAYOFF, playoff=True))
    if st.torneo is not None and not st.torneo.finito:
        fatte += cal.giornata_torneo(st.torneo, gare(lega, TORNEO))
    return fatte


def playoff_finiti(lega):
    t = lega.stagione.tabellone_playoff
    return t is not None and t.finito


def playoff(lega):
    """6. Play-in e playoff (LEG008), una giornata alla volta; con il motore, nei playoff formazioni da playoff
    (minuti più lunghi ai migliori)."""
    st = lega.stagione
    apri_playoff(lega)
    while not playoff_finiti(lega):
        giornata_playoff(lega)
    st.campione = st.playoff[-1][0].vincente
    for turno, serie in enumerate(st.playoff, start=1):   # LEG265
        for x in serie:
            rv.serie(lega.rivali, x.vincente, x.perdente, len(x.gare) == 2 * st.tabellone_playoff.servono(turno) - 1,
                     x.turno == cal.FINALE)
    p = st.tabellone_play_in
    st.problemi += cal.controlla_playoff(st.play_in, *st.teste_play_in, st.playoff, p.ordine, p.f, st.avversari)


def salute_e_premi(lega):
    """7. Segni permanenti degli infortuni gravissimi (LEG059); fiducia della proprietà da Final Eight e playoff
    (LEG042); con il motore, i premi della stagione (solo per la storia e le notizie)."""
    st = lega.stagione
    segnati = [g for g in [g for s in lega.squadre for g in s.tutti] + lega.liberi if g.salute.segni]
    st.conteggi["segni"] = sum(sl.segni(g) for g in segnati)
    if st.final_eight:
        finale = st.final_eight[-1][0]
        dr.premia(lega.per_numero[finale.vincente].direttore, dr.PREMIO_FINAL_EIGHT[0])
        dr.premia(lega.per_numero[finale.perdente].direttore, dr.PREMIO_FINAL_EIGHT[1])
    for turno in st.playoff:
        for serie in turno:
            dr.premia(lega.per_numero[serie.vincente].direttore, dr.PREMIO_SERIE)
    dr.premia(lega.per_numero[st.campione].direttore, dr.PREMIO_TITOLO)
    for s in lega.squadre:   # LEG239, LEG240: i conti si fanno con la rosa che ha finito la stagione
        s.monte_fine = s.monte()
    st.annate = annate(lega)
    if lega.regole.motore:
        st.premi = sts.premi(st.statistiche[REGULAR], lega.giocatori, st.matricole, st.valutazioni_prima,
                             quota_premi(lega))
        if st.final_eight:
            st.premi["mvp_final_eight"] = sts.mvp_squadra(st.statistiche[FINAL_EIGHT], finale.vincente)
        st.premi["mvp_finali"] = sts.mvp_squadra(st.statistiche[FINALI], st.campione)
        apri_panchine(lega)
        st.premi["allenatore"] = gd.allenatore_anno(st.attese, st.panchine)


def rendimenti(lega):
    """8. Minutaggio della stagione (LEG019) e rendimento (LEG017). Con il motore: minuti giocati in regular season,
    titolare da metà dei minuti possibili, rotazione da un quarto (LEG014), e rendimento dalla valutazione
    (statistiche.prestazioni_stagione). Senza motore: i minuti di riferimento della rotazione, e il rendimento si
    estrae in invecchiamento."""
    st = lega.stagione
    if lega.regole.motore:
        regular = st.statistiche[REGULAR]
        st.minutaggi = sts.minutaggi(regular, {s.numero: s.rosa for s in lega.squadre})
        st.minutaggi.update(minutaggi_giovani(lega, regular))
        st.rendimenti = sts.prestazioni_stagione(regular, lega.giocatori)
        return
    minutaggi = {}
    for s in lega.squadre:
        minuti = s.rotazione.minuti()
        for g in s.rosa:
            quota = minuti.get(id(g), 0) / c.MINUTI_PARTITA
            minutaggi[g.id] = (c.TITOLARE if quota >= c.QUOTA_TITOLARE
                               else c.ROTAZIONE if quota >= c.QUOTA_ROTAZIONE else c.RISERVA_ROSA)
    lega.stagione.minutaggi = {**minutaggi, **minutaggi_giovani(lega)}


def minutaggi_giovani(lega, regular=None):
    """LEG253: chi occupa un posto per i giovani cresce nella squadra di sviluppo almeno come chi è nella rotazione."""
    con = sts.minutaggi(regular, {s.numero: s.giovani for s in lega.squadre}) if regular is not None else {}
    return {g.id: c.TITOLARE if con.get(g.id) == c.TITOLARE else c.ROTAZIONE for s in lega.squadre for g in s.giovani}


def conoscenza(lega):
    """9. Conoscenza di fine stagione (LEG080), poi i 20 incarichi del capo osservatore (LEG081): prima i giocatori
    scelti dall'utente, poi i più interessanti della classe del draft. Con il motore «ha giocato» chi è sceso in campo
    in regular season, senza chi era in una rosa."""
    st = lega.stagione
    if lega.regole.motore:
        hanno_giocato = [lega.giocatori[i] for i, r in sorted(st.statistiche[REGULAR].giocatori.items())
                         if r["minuti"] > 0]
    else:
        hanno_giocato = [g for s in lega.squadre for g in s.tutti]
    osservati = 0
    for s in lega.squadre:
        cn.fine_stagione(s.conoscenza, s.tutti, hanno_giocato, sf.valore(s, sf.ANALISTA, "analisi"), lega.giocatori,
                         s.osservazioni)
        scelti = [lega.giocatori[i] for i in da_osservare(lega, s)]
        osservati += sum(1 for g in draft.incarichi(s, st.classe, lega.rnd, lega.dati.nazioni, scelti)
                         if g in st.classe)
        s.incarichi = []
    st.conteggi["incarichi_classe"] = osservati / len(lega.squadre)
    st.conteggi["conoscenza_classe"] = statistics.fmean(s.conoscenza.livello(g) for s in lega.squadre
                                                        for g in st.classe)
    st.conteggi["deviazione_classe"] = statistics.fmean(s.conoscenza.deviazione(g) for s in lega.squadre
                                                        for g in st.classe)


def allenamento(lega):
    """10. Fattori del tecnico per tutta la rosa (sviluppo e preparazione, LEG075) e piani individuali: crescita,
    mantenimento, posizioni imparate e tiro da tre (LEG076)."""
    st = lega.stagione
    tecnici = {s.numero: al.fattori_tecnico(tecnico_in_panchina(lega, s).competenze.get("sviluppo", sl.CENTRO_STAFF),
                                            preparazione(lega, s)) for s in lega.squadre}
    st.fattori, st.imparate = al.fine_stagione(lega.squadre, st.allenamento, len(st.calendario), tecnici,
                                               lega.giocatori, lega.dati.pesi_aree)


def invecchiamento(lega):
    """11. Crescita, declino (con i fattori dell'allenamento), età e ritiri di chi è in rosa e degli svincolati (la
    riserva non invecchia)."""
    st = lega.stagione
    in_lega = [g for s in lega.squadre for g in s.tutti] + lega.liberi
    st.ritirati = gm.invecchia(in_lega, st.minutaggi, lega.rnd, st.rendimenti, st.fattori)
    it.dimentica(lega.intesa, [g.id for g in st.ritirati])
    for s in lega.squadre:
        s.conoscenza.dimentica([g.id for g in st.ritirati])
    for g in st.ritirati:
        g.ritirato_nel = st.numero
        lega.ritirati.add(g.id)
        if g.squadra is not None:
            s = lega.per_numero[g.squadra]
            (s.giovani if g in s.giovani else s.rosa).remove(g)
            g.squadra = None
    lega.liberi = [g for g in lega.liberi if not g.ritirato]


def stelle(lega, s):
    """LEG239: gli stipendi di mercato delle prime stelle del club, al livello della prima stagione."""
    migliori = sorted((g.valore for g in s.rosa), reverse=True)[:bl.STELLE]
    return sum(ct.stipendio_mercato(v, lega.contesto.riferimento) for v in migliori)


def annate(lega, prudenza=0):
    """LEG239: numero → la stagione di ogni club che la gioca, per i suoi guadagni, fin qui. prudenza: partite in parità
    da aggiungere ai risultati di una stagione in corso."""
    st = lega.stagione
    giocate = collections.Counter(k for r in st.risultati for k in (r.casa, r.ospite))
    turni, casa = collections.Counter(), collections.Counter()
    for turno in st.playoff:
        for x in turno:
            turni.update((x.alta, x.bassa))
            casa.update(r.casa for r in x.gare)
    esito = {}
    for k, (vinte, _) in st.record.items():
        s, gare = lega.per_numero[k], giocate[k] + prudenza
        esito[k] = bl.Annata((vinte + prudenza / 2) / gare if gare else 0.5, s.tifo, stelle(lega, s), casa[k], turni[k],
                             st.campione == k)
    return esito


def conti_stagione(lega, stagioni):
    """LEG239, LEG240: numero → le voci del bilancio della stagione, prima di tecnico, staff, tassa e scambi, che la
    cassa paga durante l'anno. stagioni: numero → bilancio.Annata dei club che la giocano."""
    par = lega.regole.cassa
    incassi, monti = {}, {}
    for k, a in stagioni.items():
        s = lega.per_numero[k]
        inizio_ = s.monte() if s.monte_inizio is None else s.monte_inizio
        monti[k] = (inizio_ + (s.monte() if s.monte_fine is None else s.monte_fine)) / 2
        incassi[k] = bl.incassi(a, par.livello)
    tv = bl.diritti_tv(list(incassi.values()), list(monti.values()), par.entrata, par.livello)
    return {k: {**incassi[k], "tv": tv, "stipendi": monti[k], "palazzetto": par.livello * bl.PALAZZETTO}
            for k in stagioni}


GUADAGNI = ("tv", "biglietti", "sponsor", "maglie", "playoff")
VOCI_CASSA = ("staff", "tassa", "altro")


def voci_cassa(s):
    """LEG240: quello che la cassa del club ha già mosso nella stagione: tecnico e staff, tassa, il resto (crediti degli
    scambi, uscite anticipate, quote delle espansioni, premi del presidente)."""
    esito = dict.fromkeys(VOCI_CASSA, 0.0)
    for voce, importo in s.movimenti:
        if voce in (cs.SALDO, cs.INTERESSI, cs.ENTRATA_INIZIALE):
            continue
        dove = {cs.STIPENDI: "staff", cs.TASSA: "tassa"}.get(voce, "staff" if voce.startswith("Metà stipendio") else "altro")
        esito[dove] += importo
    return esito


def saldo(voci):
    """Guadagni meno stipendi dei giocatori e palazzetto."""
    return sum(voci[k] for k in GUADAGNI) - voci["stipendi"] - voci["palazzetto"]


def chiudi_bilanci(lega):
    """LEG239-LEG243: la chiusura della stagione: saldo in cassa, interessi e fiducia di chi è in rosso, tifosi, budget."""
    st, regole = lega.stagione, lega.regole
    par = regole.cassa
    finite = getattr(st, "annate", None) or annate(lega)
    voci = conti_stagione(lega, finite)
    for k, v in voci.items():
        s = lega.per_numero[k]
        gia = voci_cassa(s)
        fuori = cs.chiudi(s, saldo(v), par)
        dovuti = round(bl.interessi(s.cassa), 2)
        if dovuti:
            cs.muovi(s, -dovuti, cs.INTERESSI)
        s.punito = s.cassa < 0 and regole.conti != bl.LEGGERE
        if s.cassa < 0:
            dr.premia(s.direttore, -bl.sfiducia(s.cassa, par.livello))
        conto = {**v, **gia, "interessi": -dovuti, "proprieta": -fuori}
        s.conti = (*s.conti, {"stagione": st.numero, "cassa": s.cassa, "tifo": round(s.tifo), "livello": par.livello,
                              **{x: round(y, 2) for x, y in conto.items()}})[-CONTI_TENUTI:]
        s.tifo = bl.nuovo_tifo(finite[k])
        s.budget = budget(lega, s, finite[k], v["tv"], 1 + ct.AUMENTO)
    st.conteggi["in_rosso"] = sum(s.cassa < 0 for s in lega.squadre)


CONTI_TENUTI = 10   # bilanci che ogni club ricorda


def prossima_annata(lega, s, a):
    """LEG243: che cosa aspettarsi dopo la stagione a: risultati a metà strada tra quelli e la parità, i tifosi e le
    stelle di oggi."""
    peso = bl.PESO_RISULTATI
    vittorie, gare = (a.vittorie, a.playoff_casa) if a is not None else (0.5, 0)
    return bl.Annata(0.5 + peso * (vittorie - 0.5), s.tifo, stelle(lega, s), round(peso * gare))


def budget(lega, s, a, tv, volte=1.0):
    """LEG243: il monte ingaggi più alto per non chiudere in rosso la prossima stagione. volte: di quanto salgono i
    prezzi."""
    par = lega.regole.cassa
    margine = (tv + sum(bl.incassi(prossima_annata(lega, s, a), par.livello).values()) - par.livello * bl.PALAZZETTO
               - cs.stipendi_annui(s))
    return round(bl.budget(s.cassa, volte * margine, volte * ct.soglia_tassa(lega.regole.tetto, lega.contesto.tetto),
                           ct.aliquota(lega.regole.tetto, lega.contesto.tetto)), 2)


def previsione(lega, s):
    """LEG240: il bilancio atteso del club s: quello della stagione aperta, con i risultati fin qui, o d'estate quello
    della prossima con la rosa di oggi. Restituisce le voci (le spese già mosse dalla cassa hanno il segno meno), la cassa
    attesa alla chiusura e quanti stipendi si possono ancora aggiungere senza chiudere in rosso; None prima che la lega
    cominci. È una lettura: non cambia niente."""
    st, par, modo = lega.stagione, lega.regole.cassa, lega.regole.tetto
    if st is None:
        return None
    aperta = s.numero in st.record and not (s.conti and s.conti[-1]["stagione"] == st.numero)
    if aperta:
        v = {**conti_stagione(lega, annate(lega, bl.GARE_PRUDENZA))[s.numero], **voci_cassa(s)}
        da_pagare, peso = cs.impegni(s), 0.5   # uno stipendio aggiunto adesso pesa per metà: conta la media con l'inizio
    else:
        ultimo = s.conti[-1] if s.conti else None
        a = prossima_annata(lega, s, getattr(st, "annate", {}).get(s.numero))
        if ultimo is None:   # una squadra appena entrata: i diritti TV sono quelli degli altri
            ultimo = next((x.conti[-1] for x in lega.squadre if x.conti), None)
        tv = ultimo["tv"] * par.livello / ultimo["livello"] if ultimo is not None else par.entrata
        tassa = round(ct.tassa(modo, lega.contesto.tetto, s.monte()), 2)
        v = {**bl.incassi(a, par.livello), "tv": tv, "stipendi": s.monte(), "palazzetto": par.livello * bl.PALAZZETTO,
             "staff": -cs.impegni(s), "tassa": -tassa, "altro": 0.0}
        da_pagare, peso = cs.impegni(s) + tassa, 1.0
    attesa = s.cassa - da_pagare + saldo(v)
    if aperta:
        v["staff"] -= da_pagare
        spazio = attesa / peso
    else:   # oltre la soglia ogni unità di stipendio costa anche la tassa
        soglia, monte = ct.soglia_tassa(modo, lega.contesto.tetto), s.monte()
        limite = monte + attesa + tassa
        spazio = (limite if limite <= soglia else soglia + (limite - soglia) / (1 + ct.aliquota(modo, lega.contesto.tetto))) - monte
    return {**{k: round(x, 2) for k, x in v.items()}, "aperta": aperta, "attesa": round(min(attesa, max(par.massimo, s.cassa)), 2),
            "spazio": round(spazio, 2)}


def cassa(lega):
    """12. Bilancio della stagione (LEG239-LEG243), stagione nuova da pagare (LEG090); contratti di tecnici e staff con
    una stagione in meno."""
    chiudi_bilanci(lega)
    tc.passa_stagione(lega.squadre)
    sf.passa_stagione(lega.squadre)


def tecnici(lega):
    """13. Schede degli ex giocatori ritirati, età e ritiri, 3 ingressi, giudizio della proprietà ed esoneri,
    contratti scaduti, assunzioni dalla peggiore in classifica (LEG016, LEG031-LEG033, LEG042)."""
    st = lega.stagione
    nuovi = tc.ex_giocatori(st.ritirati, lega.tecnici, lega.contesto.soglie_tecnici, lega.dati.dimensioni,
                            lega.contesto.medie_filosofia, lega.dati.compiti, lega.rnd)
    ritirati, entrati_ex = tc.invecchia(lega.tecnici, lega.per_numero, lega.rnd)
    tc.ingressi(lega.tecnici, lega.rnd)
    classifica = [lega.per_numero[k] for k in st.classifica]
    media, par = lega.contesto.media_tecnici, lega.regole.cassa
    prima = {s.numero: s.tecnico for s in classifica}
    esoneri, cambiati, lasciato = tc.giudizi(classifica, lega.tecnici, lega.regole.livello, lega.rnd, media, par,
                                             lega.regole.esonero)
    esonerati = {s.numero: prima[s.numero] for s in classifica if s.tecnico is not prima[s.numero]}
    if lasciato is not None:
        lascia_utente(lasciato)
        st.esonero_utente = lasciato.numero
        st.club_offerti = [s.numero for s in cambiati if s is not lasciato]
    computer = [s for s in lega.squadre if not s.utente]
    rinnovi, separazioni = tc.contratti_scaduti(computer, lega.tecnici, lega.rnd, par, media)
    senza = [s for s in classifica[::-1] if s.tecnico is None and not s.utente]
    assunti = tc.assumi(senza, lega.tecnici, lega.rnd, par, media, esonerati)
    st.conteggi.update({"tecnici_generati": len(nuovi), "ritiri_tecnici": len(ritirati), "ex_entrati": entrati_ex,
                        "esoneri": esoneri, "esoneri_direttori": len(cambiati), "rinnovi_tecnici": rinnovi,
                        "separazioni": separazioni, "assunzioni": assunti})


def staff(lega):
    """14. Staff: età e ritiri, ingressi, contratti scaduti, posti vuoti e cambi a contratto in corso, dal club
    peggiore in classifica (LEG050-LEG051, LEG091)."""
    classifica = [lega.per_numero[k] for k in lega.stagione.classifica]
    lega.stagione.conteggi.update(sf.fine_stagione(classifica, lega.staff, lega.regole.cassa))


def contratti(lega):
    """15. Il tetto sale (LEG235), riferimento degli stipendi (LEG083), contratti con una stagione in meno e lo stipendio
    di quella nuova (LEG236), ultime stagioni a scelta (LEG282), scadenze (LEG084) con la trattativa prima del mercato
    (LEG206) e le offerte qualificanti (LEG284), rinnovi anticipati del computer (LEG087).
    Ogni passo estivo che sposta giocatori riallinea l'intesa alle rose (LEG062)."""
    st, cx, modo = lega.stagione, lega.contesto, lega.regole.tetto
    cx.tetto, cx.aumento = prossimo_tetto(lega), 0.0
    lega.regole = dataclasses.replace(lega.regole, soldi=ct.livello(cx.tetto))   # DEC107
    cx.riferimento = mc.riferimento(lega.squadre)
    st.conteggi["monte_finito"] = statistics.fmean(s.monte() for s in lega.squadre)
    q = clima_rinnovi(lega)
    mc.inizio_estate(lega.squadre, lega.liberi, cx.tetto)
    accordi = [] if lega.utente is None else [gid for gid, x in lega.utente.rinnovi.items() if x is not True]
    mc.scadenze(lega.squadre, lega.liberi, modo, cx.tetto, cx.riferimento, st.conteggi, lega.rnd, q)
    for gid in accordi:   # LEG206: un accordo vale come il rinnovo di questa stagione (LEG087)
        if lega.giocatori[gid].squadra == lega.utente.numero:
            lega.giocatori[gid].rinnovo_stagione = st.numero
    mc.rinnovi_anticipati(lega.squadre, modo, cx.tetto, cx.riferimento, lega.rnd, st.conteggi, q)
    allinea_intesa(lega, estate=True)


def caso_estate(lega, nome):
    """DEC93, DEC94: il caso di riunione ed espansione viene dal seme della carriera e dalla stagione."""
    return random.Random(f"{lega.seme}|{nome}|{lega.stagione.numero}")


def apri_espansione(lega):
    """LEG217: le squadre nuove votate l'estate prima, una volta sola: nome, direttore, tecnico, staff e la cassa di chi
    comincia. Nella lega entrano quando hanno scelto i giocatori. None se quest'estate non ne entrano."""
    st, cx, par = lega.stagione, lega.contesto, lega.regole.cassa
    if st.espansione is None and cx.nuove_squadre:
        rnd = caso_estate(lega, "espansione")
        nomi_club = nc.componi(rnd, cx.nuove_squadre, [s.nome for s in lega.squadre])   # LEG238
        primo = max(s.numero for s in lega.squadre) + 1
        nuove = [club.Squadra(numero=primo + i, nome=nomi_club[i], direttore=dr.nuovo(rnd, lega.regole.livello))
                 for i in range(cx.nuove_squadre)]
        cs.inizia(nuove, par)
        tc.ingressi(lega.tecnici, rnd, len(nuove))      # LEG310: più club, più tecnici: ne servono per tutti
        tc.assumi(nuove, lega.tecnici, rnd, par, cx.media_tecnici)
        sf.iniziali(nuove, lega.staff, par)
        st.espansione = es.Espansione(nuove)
        cx.nuove_squadre = 0
    return st.espansione


def fai_espansione(lega, protetti=None):
    """LEG217-LEG220: i club proteggono 8 giocatori (protetti: gli id dell'utente, None = come il computer), le squadre
    nuove scelgono ed entrano nella lega con le loro scelte dei prossimi draft; gli altri ricevono i crediti."""
    st, cx, r = lega.stagione, lega.contesto, lega.regole
    e = apri_espansione(lega)
    if e is None or e.fatta:
        raise ValueError("Quest'estate non c'è un draft di espansione da fare")
    if protetti is not None:
        protetti = es.controlla_protetti(lega.utente, protetti)
    rnd = caso_estate(lega, "scelte di espansione")
    for s in lega.squadre:
        e.protetti[s.numero] = (protetti if s.utente and protetti is not None
                                else es.protetti(s, rnd, cx.riferimento, cx.tetto))
    es.scegli(e, lega.squadre, rnd, r.tetto, cx.tetto, cx.riferimento)
    es.paga(e, lega.squadre, r.cassa)
    prossimo = draft.prossimo_draft(lega.squadre)
    draft.nuove_scelte(e.nuove, r.giri_annuali, prossimo)
    for s in e.nuove:
        lega.squadre.append(s)
        lega.per_numero[s.numero] = s
    lega.regole = dataclasses.replace(r, squadre=len(lega.squadre))
    lg.applica_regole(lega)      # i limiti di rose e tagli valgono anche per i club nuovi (LEG246)
    e.fatta = True
    st.conteggi.update({"nuove_squadre": len(e.nuove), "scelte_espansione": len(e.scelte)})
    ricorda_rose(lega, rv.SCOPERTO)
    allinea_intesa(lega, estate=True)
    return e


def espansione(lega):
    """16. Le squadre nuove e il draft di espansione, se la lega le ha votate l'estate prima (LEG217-LEG220)."""
    e = apri_espansione(lega)
    if e is not None and not e.fatta:
        fai_espansione(lega)


def nuove_in_lega(lega):
    """Le squadre entrate quest'estate: non sono nella classifica della stagione appena finita."""
    dentro = set(lega.stagione.classifica)
    return [s for s in lega.squadre if s.numero not in dentro]


def apri_draft(lega):
    """Lotteria e ordine del draft annuale (LEG022), una volta sola; le squadre nuove per quinte (LEG220)."""
    st = lega.stagione
    if st.draft is None:
        ai_playoff = {s.alta for s in st.playoff[0]} | {s.bassa for s in st.playoff[0]}
        classifica = [lega.per_numero[k] for k in st.classifica]
        # LEG165: la 3-2-1 guarda anche chi ha perso la gara tra le prime due del play-in e i due draft prima
        f = formato(lega)
        perdente = cal.perdenti_play_in(st.play_in, f)
        torneo = st.torneo.scelte if st.torneo is not None else ()
        precedenti = [r["ordine_draft"] for r in reversed(lega.storico[-2:])]
        o = draft.ordine_annuale(classifica, ai_playoff, lega.regole.lotteria, lega.rnd, f, perdente,
                                 precedenti, torneo)
        primo, secondo, base = (es.in_ordine(x, nuove_in_lega(lega)) for x in (o.primo, o.secondo, o.base))
        primo = penalizza(lega, primo)
        giri = [primo, secondo, secondo][:lega.regole.giri_annuali]
        st.ordine_draft = [s.numero for s in primo]
        st.ordine_base = [s.numero for s in base]
        st.estratte = [s.numero for s in o.estratte]
        st.anno_draft = draft.prossimo_draft(lega.squadre)
        # LEG256: chi ha vinto la coppa, se la lega l'ha votato, sceglie ancora in fondo al primo giro
        premio = [st.final_eight[-1][0].vincente] if premia_con_scelta(lega) else []
        possessori, st.esiti_scelte = draft.risolvi_scelte(lega.squadre, st.anno_draft, *giri, in_piu=len(premio))
        st.draft = draft.apri_annuale(giri, possessori, st.classe, premio)
        draft.scelte_dai_turni(st.draft, lega.squadre, st.anno_draft)
        if lega.regole.motore:
            aggiorna_mock(lega)
    return st.draft


def penalizza(lega, primo):
    """LEG242: con le penalità severe la prima scelta di chi ha chiuso in rosso va in fondo al giro, se è ancora sua e
    non è impegnata in uno scambio. Restituisce il giro nuovo."""
    anno = draft.prossimo_draft(lega.squadre)
    if lega.regole.conti != bl.SEVERE:
        return primo
    ferme = draft.impegnate(lega.squadre)
    sue = {s.numero for s in lega.squadre for x in s.scelte
           if x.semplice and x.chiave == (s.numero, 1, anno) and x.chiave not in ferme}
    giu = [s for s in primo if s.punito and s.numero in sue]
    lega.stagione.retrocesse = [s.numero for s in giu]
    return [s for s in primo if s not in giu] + giu


def fai_provini(lega, scelti=()):
    """LEG263, LEG264: i provini di tutti i club, una volta sola e prima della prima scelta. scelti: i giovani che vuole
    l'utente; i posti che lascia liberi li riempie il suo capo osservatore, come negli altri club."""
    st, u = lega.stagione, lega.utente
    d = apri_draft(lega)
    if st.provini is not None and st.provini.fatti:
        raise ValueError("I provini sono già finiti")
    if d.fatte:
        raise ValueError("Il draft è già cominciato")
    scelti = list(scelti)
    per_id = {g.id: g for g in st.classe}
    posti = pv.posti_previsti(st.classe)
    if u is not None:
        dal = pv.soglia(d, u.numero, len(lega.squadre))
        if len(set(scelti)) < len(scelti):
            raise ValueError("C'è un giovane scelto due volte")
        if len(scelti) > pv.INVITI:
            raise ValueError(f"I provini sono al massimo {pv.INVITI}")
        for i in scelti:
            if i not in per_id:
                raise ValueError("Puoi invitare solo i giovani di questo draft")
            if posti[i] < dal:
                raise ValueError(f"{per_id[i].nome} non accetta: si aspetta di essere scelto molto prima")
    st.provini = p = pv.Provini()
    for s in lega.squadre:
        miei = scelti if s is u else []
        visti = [per_id[i] for i in miei] + pv.dello_staff(s, st.classe, posti, pv.soglia(d, s.numero, len(lega.squadre)), miei)
        p.inviti[s.numero] = [g.id for g in visti]
        for g in visti:
            if s is u:
                con = s.conoscenza
                p.prima[g.id] = (g.valore + con.vista(g), con.deviazione(g), *con.boom_bust(g))
            pv.provino(s, g)
    p.fatti = True
    return p


def scelta_draft(lega, gid=None):
    """La scelta di turno del draft annuale: il giocatore gid, se l'utente lo indica, altrimenti quella del club
    (LEG023). Restituisce il giocatore scelto, o None se la scelta salta."""
    d = apri_draft(lega)
    if d.finito:
        raise ValueError("Il draft è finito")
    fatto = draft.avanza(d, lega.per_numero, lega.rnd, lega.giocatori[gid] if gid is not None else None)
    draft.scelte_dai_turni(d, lega.squadre, lega.stagione.anno_draft)
    return fatto


def scala_esordienti(giri):
    """LEG084, LEG246: quante scelte ha la scala degli stipendi da esordiente, dati i giri di tutte quelle fatte: i primi due
    giri. Il terzo, se la lega l'ha votato, firma al minimo."""
    return sum(giro <= ct.GIRI_ESORDIENTI for giro in giri)


def scelte_da_firmare(lega):
    """LEG234: i giovani del draft appena finito che sono dell'utente, prima che firmino: quelli che ha scelto e non ha
    ceduto e quelli che ha avuto con uno scambio (LEG296): (giro, numero della scelta, giocatore, contratto da
    esordiente)."""
    fatte = [(numero, x) for numero, x in enumerate(lega.stagione.draft.fatte, start=1) if x[3] is not None]
    scala = scala_esordienti(x[0] for _, x in fatte)
    return [(giro, numero, lega.giocatori[gid], ct.esordiente(posto, scala, lega.contesto.tetto))
            for posto, (numero, (giro, _, _, gid)) in enumerate(fatte, start=1)
            if lega.giocatori[gid].squadra == lega.utente.numero]


def rinuncia_scelte(lega, ids):
    """LEG234: a draft finito l'utente non firma questi giovani: diventano svincolati come chi non è stato scelto, e nel
    monte non resta niente."""
    st, u = lega.stagione, lega.utente
    prese = {g.id: g for _, _, g, _ in scelte_da_firmare(lega)}
    if len(set(ids)) < len(ids) or any(i not in prese for i in ids):
        raise ValueError("Puoi rinunciare solo ai giovani che hai appena scelto")
    for i in ids:
        lega.liberi.append(club.rinuncia(u, prese[i]))
    st.rinunce = list(ids)
    return [prese[i] for i in ids]


def rinunce_computer(lega):
    """LEG251: con i tagli cari un club del computer non firma le scelte dopo il primo giro, dall'ultima, che non
    troverebbero posto nella rosa: tagliarle costerebbe tutto il contratto. Restituisce gli id."""
    st, via = lega.stagione, []
    if not lega.regole.tagli_pieni:
        return via
    for giro, _, _, gid in reversed(st.scelte):
        g = lega.giocatori[gid]
        if g.squadra is None:            # l'utente ci ha già rinunciato
            continue
        s = lega.per_numero[g.squadra]   # chi l'ha adesso, che può non essere chi l'ha scelto (LEG296)
        mancano = sum(max(0, c.MINIMI[r] - s.conta(r)) for r in c.RUOLI)
        if giro > 1 and not s.utente and len(s.rosa) > s.posti - mancano and s.conta(g.ruolo) > c.MINIMI[g.ruolo]:
            lega.liberi.append(club.rinuncia(s, g))
            via.append(gid)
    return via


def prime_scelte(lega):
    """LEG089, LEG233: gli id delle scelte del primo giro di quest'estate, che i club del computer non tagliano."""
    st = lega.stagione
    return tuple(sorted(gid for giro, _, _, gid in st.scelte if giro == 1 and gid not in st.rinunce))


def draft_annuale(lega):
    """17. Lotteria, provini (LEG263) e draft annuale (LEG021-LEG024), una scelta alla volta; contratti da esordiente
    (LEG084), tranne a chi il club ha rinunciato (LEG234, LEG251)."""
    st = lega.stagione
    d = apri_draft(lega)
    if st.provini is None and not d.fatte:
        fai_provini(lega)
    while not d.finito:
        draft.avanza(d, lega.per_numero, lega.rnd)
    st.scelte = [x for x in d.fatte if x[3] is not None]
    non_scelti = d.candidati.rimasti()
    st.rinunce = [*st.rinunce, *rinunce_computer(lega)]
    scala = scala_esordienti(x[0] for x in st.scelte)
    for numero, (*_, gid) in enumerate(st.scelte, start=1):
        if gid not in st.rinunce:
            g = lega.giocatori[gid]
            mc.contratto_esordiente(g, lega.per_numero[g.squadra], numero, scala, lega.contesto.tetto)
    if st.scelte:
        st.conteggi["deviazione_scelte"] = statistics.fmean(
            lega.per_numero[chi].conoscenza.deviazione(lega.giocatori[gid]) for _, _, chi, gid in st.scelte)
    lega.liberi += non_scelti
    draft.rinnova_scelte(lega.squadre, lega.regole.giri_annuali, st.anno_draft)
    allinea_intesa(lega, estate=True)


def caso_summer(lega):
    """DEC86: il caso di ogni turno del torneo viene dal seme della carriera, dalla stagione e dalle partite già
    giocate: giocarlo un turno alla volta o tutto insieme è lo stesso."""
    st = lega.stagione
    giocate = len(st.summer.partite) if st.summer is not None else -1
    return random.Random(f"{lega.seme}|summer|{st.numero}|{giocate}")


def propri_summer(lega):
    """LEG198: chi manda ogni club tra i suoi alla Summer League, nell'ordine del draft: {club: id}."""
    st = lega.stagione
    scelti = {x[3] for x in st.scelte}
    return {k: [g.id for g in sm.propri(lega.per_numero[k], scelti)] for k in st.ordine_draft}


def apri_summer(lega):
    """18. Summer League (LEG198), una volta sola: chi manda ogni club tra i suoi, come sceglie il computer, e le
    giornate. Gli inviti si fanno dopo (convoca_summer), così l'utente può cambiare i suoi (LEG203)."""
    st = lega.stagione
    if st.summer is None:
        for g in lega.giocatori.values():
            g.prelazione = None
        convocati = propri_summer(lega)
        st.summer = sm.SummerLeague(convocati)
        st.summer.turni = sm.accoppia(sorted(convocati), caso_summer(lega))
    return st.summer


def convoca_summer(lega, propri=None, richiesti=()):
    """LEG198, LEG203: gli inviti di tutti i club, a giro nell'ordine del draft; poi i convocati non cambiano più.
    propri: chi manda l'utente tra i suoi (None = quelli proposti); richiesti: gli svincolati che vuole, dal preferito."""
    t, u = apri_summer(lega), lega.utente
    if t.confermata:
        raise ValueError("I convocati sono già confermati")
    propri = t.convocati[u.numero] if propri is None and u is not None else list(propri or ())
    richiesti = list(richiesti)
    if u is not None:
        scelti, rosa = {x[3] for x in lega.stagione.scelte}, {g.id for g in u.rosa}
        liberi = {g.id for g in lega.liberi}
        if len(set(propri)) < len(propri) or len(set(richiesti)) < len(richiesti):
            raise ValueError("C'è un giocatore scelto due volte")
        if len(propri) > sm.CONVOCATI:
            raise ValueError(f"I convocati sono al massimo {sm.CONVOCATI}")
        if len(richiesti) > sm.RICHIESTI:
            raise ValueError(f"Nella lista degli inviti stanno al massimo {sm.RICHIESTI} giocatori")
        for i in propri:
            if i not in rosa or not sm.idoneo(lega.giocatori[i], scelti):
                raise ValueError(f"{lega.giocatori[i].nome} non può giocare la Summer League per te")
        for i in richiesti:
            if i not in liberi or not sm.invitabile(lega.giocatori[i]):
                raise ValueError(f"{lega.giocatori[i].nome} non accetta un invito")
            controlla_tagliato(u, lega.giocatori[i])
        t.convocati[u.numero] = propri
        t.richiesti = richiesti
    t.invitati = sm.invita(t.convocati, lega.liberi, lega.giocatori, {u.numero: richiesti} if u is not None else None,
                           {s.numero: s.tagliati for s in lega.squadre if s.tagliati})
    t.confermata = True
    return t


def scegli_rotazione_summer(lega, indicazioni):
    """LEG203: chi gioca di più nella Summer League, con le regole della rotazione dell'utente (LEG174); vale dalla
    prossima partita. Vuota decide il tecnico."""
    t, n = lega.stagione.summer, lega.utente.numero
    if t is None or not t.confermata or sm.prossimo_turno(t) is None:
        raise ValueError("Ora non ci sono partite di Summer League da preparare")
    if indicazioni.vuote():
        t.indicazioni.pop(n, None)
        return
    problema = tt.problema_indicazioni(indicazioni, set(t.convocati[n]))
    if problema:
        raise ValueError(problema)
    t.indicazioni[n] = indicazioni


def turno_summer(lega):
    """LEG199: gioca il prossimo turno della Summer League con il motore. Nelle carriere con l'utente tiene il dettaglio
    di ogni partita, con cronaca e andamento solo per le sue e per la finale."""
    t = apri_summer(lega)
    if not t.confermata:
        convoca_summer(lega)
    panchine = {s.numero: (s.nome, tecnico_in_panchina(lega, s), sl.prevenzione(preparazione(lega, s)),
                           sf.valore(s, sf.MEDICO, "riabilitazione"), sf.valore(s, sf.MEDICO, "diagnosi"))
                for s in lega.squadre}
    esiti = sm.gioca_turno(t, lega.giocatori, panchine, lega.dati, caso_summer(lega))
    if lega.utente is not None:
        for p, esito in zip(t.partite[-len(esiti):], esiti):
            p["dettaglio"] = d = dettaglio(esito)
            if lega.utente.numero not in (p["casa"], p["ospite"]) and p["turno"] != sm.ULTIMI_TURNI[1]:
                d["cronaca"] = d["andamento"] = None
    return esiti


def chiudi_summer(lega):
    """LEG200-LEG202: MVP, rendimenti, premi, partecipazioni e prelazioni sugli invitati."""
    t = lega.stagione.summer
    if t.finita:
        return
    rnd = caso_summer(lega)
    if lega.regole.motore:
        t.mvp = sm.migliore(t)
        t.rendimenti = sm.calcola_rendimenti(t.stat, lega.giocatori)
        presenti = list(t.stat.giocatori)
    else:   # senza motore niente partite: il rendimento è casuale, come in LEG017
        presenti = [i for ids in t.convocati.values() for i in ids]
        t.rendimenti = {i: max(-sm.RENDIMENTO_MASSIMO, min(sm.RENDIMENTO_MASSIMO, rnd.gauss(0, 1))) for i in presenti}
    club_di = {i: n for n, ids in t.convocati.items() for i in ids}
    t.premi = [{"id": i, "club": club_di[i], "tipo": tipo, "livello": livello, "punti": punti} for
               i, tipo, livello, punti in sm.assegna_premi(t.rendimenti, lega.giocatori, len(lega.squadre), rnd)]
    for i in presenti:
        lega.giocatori[i].summer += 1
    for i, numero in t.invitati.items():
        lega.giocatori[i].prelazione = numero
    t.finita = True


def summer_league(lega):
    """18. La Summer League per intero (DEC86), o quello che ne resta."""
    t = apri_summer(lega)
    if not t.confermata:
        convoca_summer(lega)
    while lega.regole.motore and sm.prossimo_turno(t) is not None:
        turno_summer(lega)
    chiudi_summer(lega)


def votanti(lega):
    """LEG215: quello che ogni club guarda per votare."""
    ordine = list(lega.stagione.classifica) + [s.numero for s in nuove_in_lega(lega)]
    posto = {k: i / max(1, len(ordine) - 1) for i, k in enumerate(ordine)}
    con_rosa = [s for s in lega.squadre if s.rosa]

    def scarto(misura):
        """La misura di ogni club rispetto alla media della lega."""
        valori = {s.numero: misura(s) for s in con_rosa}
        media = statistics.fmean(valori.values())
        return lambda s: valori.get(s.numero, media) - media
    media_monte = statistics.fmean(s.monte() for s in lega.squadre) or 1.0
    monte = scarto(lambda s: s.monte() / media_monte)
    cassa_ = scarto(lambda s: s.cassa / lega.regole.cassa.massimo)
    eta = scarto(lambda s: statistics.fmean(g.eta for g in s.rosa))
    panchina = scarto(lambda s: max(0, len(s.rosa) - s.limiti.protetti))
    return [ru.Votante(s.numero, posto[s.numero], monte(s), cassa_(s), eta(s), panchina(s)) for s in lega.squadre]


def apri_riunione(lega):
    """LEG214, LEG215: le proposte dell'estate, una volta sola, con i voti dei club del computer: li hanno già decisi, e
    chiedere di nuovo non li cambia."""
    st = lega.stagione
    if st.riunione is None:
        rnd = caso_estate(lega, "riunione")
        n = len(lega.squadre)
        st.riunione = ru.Riunione(st.numero, n, ru.proposte(lega.regole, n, st.numero, lega.riunioni, rnd))
        ru.vota(st.riunione.proposte, votanti(lega), n, rnd, lega.utente.numero if lega.utente is not None else None)
        lega.riunioni.append(st.riunione)
    return st.riunione


def riunione_aperta(lega):
    r = apri_riunione(lega)
    if r.votata:
        raise ValueError("La lega ha già votato")
    return r


def presentabili(lega, decido=False):
    """LEG230: tema → i valori che l'utente può proporre quest'estate; nessuno se ha già presentato la sua. Con decido
    (LEG237) sempre, su ogni tema che non è già sul tavolo (l'espansione anche se c'è, per cambiarne il numero)."""
    r = apri_riunione(lega)
    if not decido and any(p.utente for p in r.proposte):
        return {}
    return ru.presentabili(lega.regole, r.squadre, r.stagione, lega.riunioni, r, decido)


def presenta_proposta(lega, tema, opzione, decido=False):
    """LEG230: la proposta dell'utente (opzione: il posto del valore tra quelli possibili per il tema). Il caso viene dal
    seme, dal tema e dal valore: riprovare non cambia i voti. Con decido (LEG237) se ne aggiungono quante si vuole."""
    r = riunione_aperta(lega)
    if not decido and any(p.utente for p in r.proposte):
        raise ValueError("Hai già presentato la tua proposta")
    valori = presentabili(lega, decido).get(tema, [])
    if isinstance(opzione, bool) or not isinstance(opzione, int) or not 0 <= opzione < len(valori):
        raise ValueError("Questa proposta non si può presentare")
    dopo = valori[opzione]
    prima = ru.di_oggi(lega.regole, r.squadre)[tema]
    return ru.presenta(r, tema, prima, dopo, votanti(lega), caso_estate(lega, f"riunione|{tema}|{dopo}"),
                       lega.utente.numero)


def convinci_club(lega, tema, numero, verso, voto=False, amici=()):
    """LEG231: un colloquio dell'utente con un club (amici: quelli con cui ha fatto uno scambio in stagione). Il caso viene
    dal seme e dal club: riprovare dà la stessa risposta."""
    r = riunione_aperta(lega)
    p = r.su(tema)
    if p is None:
        raise ValueError("La lega non vota su questo")
    if not isinstance(verso, bool) or not isinstance(voto, bool):
        raise ValueError("Voto non valido")
    if numero == lega.utente.numero or numero not in p.voti:
        raise ValueError("Club non valido")
    return ru.convinci(r, p, numero, verso, caso_estate(lega, f"colloquio|{numero}"), numero in amici, voto)


def vota_riunione(lega, voti=None, decido=False):
    """LEG215, LEG216: il voto dell'utente (tema → vero o falso, uno per ogni proposta), poi si contano i voti. Quello
    che passa vale dalla prossima stagione; le regole su soldi e rose e i giri del draft da subito (LEG246); squadre nuove
    e aumento del tetto dalla prossima estate. Con decido (LEG237) il voto dell'utente è la decisione, e i voti promessi
    non lo legano. Due proposte che non stanno insieme (LEG271) non passano tutte e due."""
    st, cx, u = lega.stagione, lega.contesto, lega.utente
    r = riunione_aperta(lega)
    decide = decido and u is not None
    if u is not None:
        voti = voti if isinstance(voti, dict) else {}
        if set(voti) != {p.tema for p in r.proposte} or not all(isinstance(x, bool) for x in voti.values()):
            raise ValueError("Devi votare sì o no a ogni proposta")
        for tema, voto in r.impegni.items():   # LEG230, LEG231
            if voti[tema] is not voto and not decide:
                raise ValueError(f"Su «{ru.titolo(r.su(tema))}» devi votare {'sì' if voto else 'no'}: "
                                 + ("è la tua proposta" if r.su(tema).utente else "l'hai promesso"))
        coppia = ru.in_contrasto([p for p in r.proposte if voti[p.tema]], r.squadre) if decide else None
        if coppia:
            raise ValueError(f"«{ru.titolo(coppia[0])}» e «{ru.titolo(coppia[1])}» non stanno insieme: con "
                             f"{coppia[1].dopo[0]} squadre ai playoff la lega non si divide in due. Approvane una sola")
        for p in r.proposte:
            p.voti[u.numero] = voti[p.tema]
    passano = [p for p in r.proposte if (ru.decidi(p, voti[p.tema]) if decide else ru.conta(p, r.squadre))]
    coppia = ru.in_contrasto(passano, r.squadre)
    if coppia:
        ru.supera(coppia)
    for p in passano:
        if p.approvata:
            if ru.subito(p):
                lega.regole = dataclasses.replace(lega.regole, **ru.riforma(p))
            else:
                cx.riforme.update(ru.riforma(p))
            cx.aumento = max(cx.aumento, ru.aumento(p), key=abs)
            if p.tema == ru.ESPANSIONE:
                cx.nuove_squadre = p.dopo
    lg.applica_regole(lega)
    draft.allinea_giri(lega.squadre, lega.regole.giri_annuali)
    st.conteggi.update({"proposte": len(r.proposte), "approvate": sum(p.approvata for p in r.proposte)})
    return r


def riunione(lega):
    """19. La riunione di lega (LEG214-LEG216). Se l'utente non ha votato, i suoi voti sono tutti no: le regole restano
    quelle che ha scelto."""
    r = apri_riunione(lega)
    if not r.votata:
        vota_riunione(lega, {p.tema: False for p in r.proposte})


def scambi(lega):
    """20. Finestra estiva di scambi (LEG092-LEG095), che si chiude con il mercato degli svincolati. Quella dell'utente,
    aperta dopo la lotteria (LEG296), finisce qui e comincia quella di tutti, con proposte e no da capo."""
    chiudi_finestra(lega)
    apri_finestra(lega, meta=False)


def mercato(lega):
    """LEG207: il mercato degli svincolati di quest'estate; se non è ancora aperto, uno nuovo (non salvato). Il caso dei
    giocatori viene dal seme della carriera e dalla stagione."""
    st = lega.stagione
    return st.mercato or mc.Mercato(f"{lega.seme}|mercato|{st.numero}", protetti=prime_scelte(lega))


def apri_mercato(lega):
    """LEG207: apre il mercato dell'utente, contando quanti club cercano ogni svincolato."""
    st, cx = lega.stagione, lega.contesto
    chiudi_finestra(lega)
    st.mercato = mercato(lega)
    mc.sondaggio(st.mercato, lega.squadre, lega.liberi, lega.regole.tetto, cx.tetto, cx.riferimento, lega.rnd)


def giornata_mercato(lega):
    """LEG207: la prossima giornata del mercato degli svincolati, con le offerte dell'utente e i tagli del computer
    (LEG088-LEG089), poi le risposte a chi aspetta."""
    st, cx = lega.stagione, lega.contesto
    chiudi_finestra(lega)
    m = st.mercato = mercato(lega)
    decidi_fogli(lega)
    lega.liberi = mc.giornata_mercato(m, lega.squadre, lega.liberi, lega.regole.tetto, cx.tetto, cx.riferimento,
                                      lega.rnd, st.conteggi)
    m.risposte = risposte_mercato(lega, m)


def rispondi_foglio(lega, gid, si):
    """LEG285: l'utente pareggia l'offerta che il suo restricted ha scelto, o lo lascia andare. Quando ha risposto a tutte si
    rifanno i conti dei club: chi aspettava quel giocatore ha di nuovo soldi e posto."""
    st, cx, m = lega.stagione, lega.contesto, lega.stagione.mercato
    foglio = next((x for x in m.fogli if x.id == gid), None) if m is not None else None
    if foglio is None:
        raise ValueError("Per questo giocatore non c'è un'offerta da pareggiare")
    lega.liberi = mc.rispondi_foglio(m, lega.squadre, lega.liberi, foglio, si, lega.regole.tetto, cx.tetto, st.conteggi)
    if not m.fogli and not m.finito:
        mc.sondaggio(m, lega.squadre, lega.liberi, lega.regole.tetto, cx.tetto, cx.riferimento, lega.rnd)
        m.risposte = risposte_mercato(lega, m)


def decidi_fogli(lega):
    """LEG285: se il mercato va avanti senza le risposte dell'utente, si pareggia come farebbe un club del computer."""
    m, u = lega.stagione.mercato, lega.utente
    for x in list(m.fogli) if m is not None else ():
        rispondi_foglio(lega, x.id, mc.conviene_pareggiare(lega.giocatori[x.id], u, x, lega.regole.tetto,
                                                           lega.contesto.tetto, lega.rnd))


def risposte_mercato(lega, m):
    """LEG208: che cosa risponde chi ha un'offerta dell'utente e non ha ancora firmato: quanto chiede per firmare
    domani senza opzioni (None se i soldi non bastano), che cosa impedisce la firma (ostacolo: «rosa» piena, «tetto» o
    None), se quello che chiede non entra nel tetto (troppo) e il club con cui sta per firmare, se l'offerta dell'utente
    non basta."""
    u, cx, modo = lega.utente, lega.contesto, lega.regole.tetto
    if u is None or m.finito or not u.offerte:
        return {}
    quadro = mc.stati_club(lega.squadre, lega.rnd, m.protetti)
    risposte, in_sospeso = {}, {x.id for x in m.fogli}
    for gid in sorted(set(u.offerte) - in_sospeso):
        g = lega.giocatori[gid]
        offerte = mc.offerte_di_oggi(lega.squadre, g, modo, cx.tetto, cx.riferimento, lega.rnd, m, quadro)
        altre = [x for x in offerte if x["squadra"] is not u]
        soglia = mc.soglia_firma(m, m.giorno + 1, mc.caso_giocatore(m, g, lega.squadre)[0])
        chiede = mc.per_firmare(m, g, u, lega.squadre, offerte, modo, cx.tetto, cx.riferimento, lega.rnd, quadro)
        ostacolo = mc.ostacolo_offerta(g, u, u.offerte[gid], modo, cx.tetto)
        sotto = mc.sotto_qualificante(u, g)   # LEG295: conta la qualificante
        quanto = g.pareggio[1] if sotto else mc.gradita(u, g)
        basta = ostacolo is None and chiede is not None and chiede <= quanto + 1e-9
        vicino = altre[0]["squadra"].numero if altre and altre[0]["utilita"] >= soglia and not basta else None
        risposte[gid] = {"giorno": m.giorno, "vicino": vicino, "chiede": chiede, "sotto": sotto,
                         "ostacolo": ostacolo, "basta": basta, "troppo": chiede is not None
                         and mc.ostacolo_offerta(g, u, chiede, modo, cx.tetto) in ("tetto", "conti")}
    return risposte


def svincolati(lega):
    """21. Le giornate del mercato degli svincolati che restano (LEG207), poi la prelazione della Summer League e il diritto
    di pareggiare finiscono."""
    while not mercato(lega).finito:
        giornata_mercato(lega)
    decidi_fogli(lega)
    for g in lega.giocatori.values():   # LEG202, LEG285: valgono solo in questo mercato
        g.prelazione = g.pareggio = None
    allinea_intesa(lega, estate=True)


def completamento(lega):
    """22. Tagli sopra i 15, riserve del computer cambiate con svincolati più forti (LEG233) e completamento delle rose
    (LEG025-LEG026), piani che non valgono più tolti (LEG076), riassunto, poi la stagione dopo."""
    st = lega.stagione
    ordine = [lega.per_numero[k] for k in st.ordine_draft]
    prime = prime_scelte(lega)
    tagli = sum(len(draft.taglia_esuberi(s, lega.rnd, lega.liberi, prime)) for s in ordine)
    lega.liberi, cambi = draft.rinnova_panchine(ordine, lega.liberi, lega.rnd, prime)
    lega.liberi, conte = draft.completa_rose(ordine, lega.liberi, lega.riserva, lega.rnd)
    mc.completa_contratti(lega.squadre, lega.contesto.tetto)
    st.conteggi["giovani"] = giovani_computer(lega, ordine)
    st.conteggi.update({"tagli": tagli, "cambi_panchina": cambi, **conte})
    for s in lega.squadre:
        al.pulisci(s, lega.giocatori, lega.contesto.medie_tre)
    allinea_intesa(lega, estate=True)
    st.problemi += lg.controlla(lega)
    lega.storico.append(riassunto(lega))
    lega.contesto.stagione += 1


PASSI = (
    ("inizio", inizio),
    ("andata", andata),
    ("final_eight", final_eight),
    ("meta_stagione", meta_stagione),
    ("ritorno", ritorno),
    ("playoff", playoff),
    ("salute_e_premi", salute_e_premi),
    ("rendimenti", rendimenti),
    ("conoscenza", conoscenza),
    ("allenamento", allenamento),
    ("invecchiamento", invecchiamento),
    ("cassa", cassa),
    ("tecnici", tecnici),
    ("staff", staff),
    ("contratti", contratti),
    ("espansione", espansione),
    ("draft", draft_annuale),
    ("summer_league", summer_league),
    ("riunione", riunione),
    ("scambi", scambi),
    ("svincolati", svincolati),
    ("completamento", completamento),
)
NOMI_PASSI = tuple(nome for nome, _ in PASSI)
PASSI_STAGIONE = ("andata", "final_eight", "meta_stagione", "ritorno", "playoff")   # LEG205: si rinnova chi scade


def esegui(lega, fino=None):
    """Esegue i passi dal prossimo in poi, fino al passo «fino» compreso o alla fine della stagione.
    Restituisce il nome dell'ultimo passo eseguito."""
    if fino is not None and fino not in NOMI_PASSI:
        raise ValueError(f"passo sconosciuto: {fino}")
    while True:
        nome, passo = PASSI[lega.contesto.passo]
        passo(lega)
        lega.contesto.passo = (lega.contesto.passo + 1) % len(PASSI)
        if nome == fino or lega.contesto.passo == 0:
            return nome


def gioca_stagione(lega):
    """Tutti i passi che restano della stagione in corso."""
    return esegui(lega)


# ---------------------------------------------------------------- riassunto

def riassunto(lega):
    """Numeri della stagione per lo storico e per i controlli (non applica regole)."""
    st = lega.stagione
    rose = [len(s.rosa) for s in lega.squadre]
    eta = [g.eta for s in lega.squadre for g in s.rosa]
    forze_rose = list(st.forze_rose.values())
    finale = st.playoff[-1][0]
    tabella = st.tabella
    vittorie = [tabella[k]["vinte"] / (tabella[k]["vinte"] + tabella[k]["perse"]) for k in st.classifica]
    # DEC27: col motore la correlazione si misura sulla forza media della formazione che gioca ogni gara di regular
    # season; senza motore non ci sono assenti né scelte del tecnico e si usa la forza della rosa di inizio stagione
    def media(somme):
        return ([somme[k][0] / somme[k][1] for k in st.classifica] if somme
                else [st.forze_rose[k] + 0.0 for k in st.classifica])
    formazioni, disponibili = media(st.forze_gare), media(st.forze_disponibili)
    in_panchina = [s.tecnico for s in lega.squadre if s.tecnico is not None]
    return {
        "stagione": st.numero,
        "campione": st.campione,
        "finalista": finale.perdente,
        "final_eight": st.final_eight[-1][0].vincente if st.final_eight else None,
        "classifica": list(st.classifica),
        "forze": dict(st.forze_rose),
        "forza_media": statistics.fmean(forze_rose),
        "forza_dev": statistics.pstdev(forze_rose),
        "vittorie_dev": statistics.pstdev(vittorie),
        "correlazione_inizio": statistics.correlation([st.forze_rose[k] + 0.0 for k in st.classifica], vittorie),
        "correlazione_disponibili": statistics.correlation(disponibili, vittorie),
        "correlazione": statistics.correlation(formazioni, vittorie),
        "eta_media": statistics.fmean(eta),
        "rosa_min": min(rose), "rosa_max": max(rose), "rosa_media": statistics.fmean(rose),
        "ritiri": len(st.ritirati),
        "ritiri_in_rosa": sum(1 for g in st.ritirati if st.minutaggi.get(g.id) is not None),
        "classe": len(st.classe),
        "scelte": len(st.scelte),
        "lotteria": list(st.estratte),
        "ordine_draft": list(st.ordine_draft),
        "prima_scelta": st.scelte[0][3] if st.scelte else None,
        "svincolati": len(lega.liberi),
        "riserva": len(lega.riserva),
        "tecnici_liberi": len(tc.liberi(lega.tecnici)),
        "tecnici_riserva": sum(1 for t in lega.tecnici if t.stato == tc.RISERVA),
        "senza_tecnico": len(lega.squadre) - len(in_panchina),
        "indice_panchine": statistics.fmean(tc.indice(s.tecnico) for s in lega.squadre),
        "ex_in_panchina": sum(1 for t in in_panchina if t.ex_giocatore),
        "fiducia_media": statistics.fmean(s.direttore.fiducia for s in lega.squadre),
        "premi": dict(st.premi),
        "indice_staff": statistics.fmean(sf.indice_club(s) or 0.0 for s in lega.squadre),
        **partite(st),
        **salute_stagione(lega),
        **tattica_stagione(lega),
        **allenamento_stagione(lega),
        **mercato_stagione(lega),
        **st.conteggi,
        "problemi": list(st.problemi),
    }


def mercato_stagione(lega):
    """Monti, tetto, tassa, cassa, stipendi e scambi della stagione (a fine estate, dopo il completamento)."""
    st, cx, modo = lega.stagione, lega.contesto, lega.regole.tetto
    monti = [s.monte() for s in lega.squadre]
    casse = [s.cassa for s in lega.squadre]
    soglia = ct.soglia_tassa(modo, cx.tetto)
    stipendi = [g.contratto.stipendio for s in lega.squadre for g in s.rosa]
    scambi_fatti = [x for _, x in st.scambi]
    return {
        "tetto": cx.tetto,
        "riferimento": cx.riferimento,
        "monte_medio": statistics.fmean(monti),
        "monte_max": max(monti), "monte_min": min(monti),
        "sopra_tetto": sum(1 for m in monti if m > cx.tetto + 1e-9),
        "sopra_soglia": sum(1 for m in monti if m > soglia + 1e-9),
        "tasse_pagate": len(st.tasse),
        "tassa_totale": sum(x[0] for x in st.tasse.values()),
        "tassa_mancante": sum(x[1] for x in st.tasse.values()),
        "cassa_media": statistics.fmean(casse), "cassa_min": min(casse),
        "casse_vuote": sum(1 for v in casse if v < 0.5),
        "stipendio_medio": statistics.fmean(stipendi),
        "stipendio_max": max(stipendi),
        "al_minimo": sum(1 for g in (g for s in lega.squadre for g in s.rosa)
                        if g.contratto.stipendio <= ct.minimo(cx.tetto) + ct.EPS),
        "esordienti": sum(1 for s in lega.squadre for g in s.rosa if g.contratto.esordiente),
        "stipendio_tecnici": statistics.fmean(s.tecnico.contratto.stipendio for s in lega.squadre
                                              if s.tecnico is not None),
        "scambi": len(scambi_fatti),
        "scambi_crediti": sum(1 for x in scambi_fatti if x["crediti"] > 0),
        "scambi_scelte": sum(x.get("scelte", 0) for x in scambi_fatti),
        "scambi_future": sum(x.get("future", 0) for x in scambi_fatti),
        "scambi_vero_min": min((min(x["vero_da"], x["vero_a"]) for x in scambi_fatti), default=0.0),
        "scambi_vero_medio": (statistics.fmean(x["vero_da"] + x["vero_a"] for x in scambi_fatti) / 2
                              if scambi_fatti else 0.0),
        "scambi_senso_unico": sum(1 for x in scambi_fatti if min(x["vero_da"], x["vero_a"]) < -SENSO_UNICO),
    }


def allenamento_stagione(lega):
    """Piani, intensità, fattori dell'allenamento e conoscenza della stagione."""
    st = lega.stagione
    tipi = [p.tipo for s in lega.squadre for p in s.piani.values()]
    regular = [x[2] for x in st.intensita if x[0] == REGULAR]
    fattori = list(st.fattori.values())
    livelli = [s.conoscenza.livello(g) for s in lega.squadre for x in lega.squadre if x is not s for g in x.rosa]
    return {
        **{f"piani_{t}": tipi.count(t) for t in al.TIPI},
        "posizioni_imparate": sum(1 for x in st.imparate if x[2] == al.POSIZIONE),
        "tre_allenato": sum(x[3] for x in st.imparate if x[2] == al.TRE),
        "fattore_crescita": statistics.fmean(f[0] for f in fattori) if fattori else 1.0,
        "fattore_declino": statistics.fmean(f[1] for f in fattori) if fattori else 1.0,
        **{f"intensita_{k}": regular.count(k) / max(1, len(regular)) for k in al.INTENSITA},
        "conoscenza_avversari": statistics.fmean(livelli) if livelli else 0.0,
    }


def tattica_stagione(lega):
    """Intesa, adesione, mandati, piano partita, priorità, discorsi e morale della stagione (vuoto senza motore)."""
    st, x = lega.stagione, lega.intesa
    if not lega.regole.motore:
        return {}
    coppie = list(x.coppie.values())
    giocatori = [g for s in lega.squadre for g in s.rosa]
    spostamenti = [abs(v) for g in giocatori for v in g.spostamenti.values()]
    mandati = list(st.mandati.values())
    esiti = {k: [e[k] for _, e in mandati if k in e] for k in ("quintetto", "dimensione", "giovani")}
    regular = [p for p in st.piani if p[0] == REGULAR]
    gare_regular = [x for x in st.importanze if x[0] == REGULAR]
    stelle = st.condizioni_stelle
    in_uso = [(s, a, s.schemi.in_uso(a)) for s in lega.squadre if s.schemi is not None for a in (True, False)]   # DEC91
    forme = [f for f in st.formazioni.values() if f.punti_difese]
    return {
        "schemi": {n: sum(x == n for _, _, x in in_uso) for n in (*sk.ATTACCHI, *sk.DIFESE)},
        "schemi_nuovi": sum(not sk.casa(tecnico_in_panchina(lega, s), n) for s, _, n in in_uso) / max(1, len(in_uso)),
        "schemi_attacco": [f.punti_attacco for f in forme],
        "schemi_difesa": [f.punti_difese.get(f.difesa, 0.0) for f in forme],
        "intesa_media": statistics.fmean(coppie) if coppie else 0.0,
        "intesa_alta": sum(1 for v in coppie if v >= 50) / max(1, len(coppie)),
        "familiarita_media": statistics.fmean(x.familiarita.values()) if x.familiarita else 0.0,
        "spostamento_tendenze": statistics.fmean(spostamenti) if spostamenti else 0.0,
        "adesione_media": st.adesioni[0] / max(1, st.adesioni[1]),
        "adesione_bassa": st.adesioni[2] / max(1, st.adesioni[1]),
        "mandati": len(mandati),
        **{f"mandati_{k}": len(v) for k, v in esiti.items()},
        **{f"accettati_{k}": statistics.fmean(v) if v else 0.0 for k, v in esiti.items()},
        "piano_giusto": sum(p[3] for p in regular) / max(1, len(regular)),
        "piano_rallenta": sum(p[2] == tt.RALLENTARE for p in regular) / max(1, len(regular)),
        "piano_accelera": sum(p[2] == tt.ACCELERARE for p in regular) / max(1, len(regular)),
        "priorita_massima": sum(1 for p in st.priorita if p[2] == tt.MASSIMA),
        "priorita_riposo": sum(1 for p in st.priorita if p[2] == tt.RIPOSO),
        **{f"importanza_{k}": sum(x[2] == k for x in gare_regular) / max(1, len(gare_regular)) for k in tt.IMPORTANZE},
        "riposi_poco": sum(x[3] for x in gare_regular if x[2] == tt.POCO),
        "riposi_normale": sum(x[3] for x in gare_regular if x[2] == tt.NORMALE),
        "stelle_condizione": statistics.median(stelle) if stelle else 0.0,
        "stelle_condizione_1": statistics.quantiles(stelle, n=100)[0] if len(stelle) > 1 else 0.0,
        "stelle_sotto_95": sum(1 for v in stelle if v < 95.0) / max(1, len(stelle)),
        "discorsi": len(st.discorsi),
        "discorso_medio": statistics.fmean(d[4] for d in st.discorsi) if st.discorsi else 0.0,
        "morale_fine": statistics.fmean(s.morale for s in lega.squadre),
        "morale_dev": statistics.pstdev(s.morale for s in lega.squadre),
        "umore_medio": statistics.fmean(g.umore for s in lega.squadre for g in s.rosa),   # DEC45
        "cessioni_aperte": sum(1 for s in lega.squadre for g in s.rosa if g.cessione),
        "quota_scontenti": st.conteggi.get("giornate_scontente", 0) / max(1, st.conteggi.get("giornate_umore", 0)),
    }


def salute_stagione(lega):
    """Infortuni e squalifiche della stagione giocata dal motore (vuoto senza motore)."""
    st = lega.stagione
    if not lega.regole.motore:
        return {}
    giocatori = sum(len(s.rosa) for s in lega.squadre)
    regular = [x for x in st.infortuni if x[0] == REGULAR]
    gravi = sum(1 for x in st.infortuni if x[4] in ("grave", "gravissimo"))
    return {
        "infortuni": len(st.infortuni),
        "infortuni_giocatore": len(regular) / giocatori,
        "indisponibili": st.conteggi.get("assenze_infortunio", 0) / max(1, st.conteggi.get("gare_squadra", 1)),
        "quota_gravi": gravi / max(1, len(st.infortuni)),
        "infortuni_partita": sum(1 for x in st.infortuni if x[3] == "partita") / max(1, len(st.infortuni)),
        "giornate_squalifica": sum(x[3] for x in st.squalifiche),
        "squalificati": len({x[2] for x in st.squalifiche}),
    }


def partite(st):
    """Medie a squadra della regular season giocata dal motore (vuoto senza motore)."""
    regular = st.statistiche.get(REGULAR)
    if regular is None or not regular.partite:
        return {}
    righe = list(regular.giocatori.values())
    somma = {v: sum(x[v] for x in righe) for v in ("punti", "t3t", "t3f", "tlt", "assist", "palle_perse")}
    gare_squadra = 2 * regular.partite
    marcatori = [x["punti"] / x["partite"] for x in righe
                 if x["partite"] >= sts.QUOTA_PREMI * regular.squadre[x["squadra"]]["giocate"]]
    return {
        "punti_media": somma["punti"] / gare_squadra,
        "tre_tentati": somma["t3t"] / gare_squadra,
        "tre_percentuale": 100.0 * somma["t3f"] / somma["t3t"] if somma["t3t"] else 0.0,
        "liberi_tentati": somma["tlt"] / gare_squadra,
        "assist_media": somma["assist"] / gare_squadra,
        "palle_perse_media": somma["palle_perse"] / gare_squadra,
        "miglior_marcatore": max(marcatori, default=0.0),
    }

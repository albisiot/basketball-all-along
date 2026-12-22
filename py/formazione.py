"""Rotazione del motore partita (SPECIFICA, sezione 5, «Ingressi»; LEG101): dalla rosa e dal tecnico alla Formazione
che il motore gioca.

- Quintetto: abbinamento goloso giocatore-posto sul quintetto tipo del tecnico; si passa a un altro quintetto tipo solo
  se la media migliora di più di 3·(1 − flessibilità/100). «Due lunghi» ha i posti del classico; «Senza ruoli» prende
  i cinque migliori e non ha posti fuori ruolo.
- Importanza della partita (DEC74, LEG173; tattica.USO): in quelle importanti e decisive la rotazione si accorcia di 1 e
  2 uomini, i minuti vanno di più ai migliori (fino a 38 e 42 a testa) e il tecnico lascia più facilmente il suo
  quintetto tipo, se così è più forte tutta la rotazione; in quelle poco importanti c'è un uomo in più e nessuno
  supera i 34 minuti.
- Rotazione: lunga quanto dice il tecnico (da 8 a 11); le riserve sono i migliori tra gli altri, con 3 punti di
  bonus a chi copre (in posizione principale o secondaria) un posto del quintetto che nessuna riserva copre ancora.
- Minuti previsti: i minuti di partenza della lunghezza (costanti.MINUTI_ROTAZIONE) × exp(0,04·(valore − media della
  rotazione)), × 1,1 per il sesto uomo realizzatore, riportati a 240 con un massimo di 36 a testa (nelle partite
  normali; con pochi disponibili il massimo sale a 240 diviso i disponibili).
- Compiti: prima i preferiti del tecnico, ciascuno al più adatto che non ne ha ancora uno, poi per ognuno il più
  adatto; adatto = media delle capacità del compito − 0,15 × distanza delle tendenze dagli intervalli tattici.
  Il sesto uomo realizzatore (CMP12) solo a chi parte dalla panchina.
- Mandato sui giovani accettato (tattica.py, LEG068): i giocatori fino a 22 anni hanno 6 punti di vantaggio nella
  scelta del quintetto e delle riserve e nei minuti previsti.
- Le tendenze sono quelle di oggi (giocatori.Giocatore.tendenze_attuali, LEG066).

Il tecnico è un tecnici.Tecnico (o il traghettatore); il motore non legge file: formule delle capacità, compiti e
dimensioni arrivano da lega.Dati.
"""
import math

import costanti as c
import partita as pt
import tattica as tt

CAMBIO_QUINTETTO = 3.0
SESTO_UOMO = "CMP12"
MINUTI_SESTO_UOMO = 1.1
DISTANZA_COMPITO = 0.15
SCHIERAMENTI_ALTERNATIVI = ("Classico", "Piccolo")   # «Due lunghi» ha gli stessi posti del classico
BONUS_COPERTURA = 3.0         # punti di valore in più, nella scelta delle riserve, a chi copre un posto scoperto


def punteggio_compito(capacita, tendenze, compito, regole):
    """Quanto un giocatore è adatto a un compito: media delle capacità − 0,15 × distanza dagli intervalli DIM."""
    media = sum(capacita[k] for k in compito["capacita"]) / len(compito["capacita"])
    distanza = sum(max(0.0, a - tendenze[regole[d]["tendenza"]], tendenze[regole[d]["tendenza"]] - b)
                   for d, (a, b) in compito["intervalli"].items())
    return media - DISTANZA_COMPITO * distanza


def assegna_compiti(elenco, preferiti, compiti, regole):
    """elenco: [(giocatore, capacità, titolare)]. Restituisce un compito per ognuno, nello stesso ordine."""
    esito = [None] * len(elenco)

    def ammesso(k, codice):
        g, _, titolare = elenco[k]
        return g.posizione in compiti[codice]["posizioni"] and not (titolare and codice == SESTO_UOMO)

    for codice in preferiti:
        if codice not in compiti:
            continue
        liberi = [k for k in range(len(elenco)) if esito[k] is None and ammesso(k, codice)]
        if liberi:
            k = max(liberi, key=lambda k: (punteggio_compito(elenco[k][1], elenco[k][0].tendenze_attuali(),
                                                             compiti[codice], regole), -k))
            esito[k] = codice
    for k, (g, capacita, _) in enumerate(elenco):
        if esito[k] is None:
            adatti = [codice for codice in compiti if ammesso(k, codice)]
            tendenze = g.tendenze_attuali()
            esito[k] = max(adatti, key=lambda codice: (punteggio_compito(capacita, tendenze, compiti[codice], regole),
                                                      codice)) if adatti else ""
    return esito


def valore(g):
    return g.valore


def abbina(rosa, posti, scelta=valore):
    """Abbinamento goloso giocatore-posto: (media dei valori in posizione, [(giocatore, posto)] nell'ordine dei
    posti). Un posto scoperto conta zero. scelta: valore usato per scegliere (con il bonus dei giovani)."""
    coppie = sorted(((scelta(g) + c.scarto_posizione(g.posizione, g.secondarie, p), i, j)
                     for i, g in enumerate(rosa) for j, p in enumerate(posti)), key=lambda x: (-x[0], x[1], x[2]))
    usati, scelti = set(), {}
    for v, i, j in coppie:
        if i not in usati and j not in scelti:
            usati.add(i)
            scelti[j] = (i, v)
            if len(scelti) == len(posti):
                break
    media = sum(v for _, v in scelti.values()) / len(posti)
    return media, [(rosa[scelti[j][0]], posti[j]) for j in sorted(scelti)]


def quintetto(rosa, tecnico, scelta=valore, cambio=1.0, prova=None):
    """(titolari [(giocatore, posto)], senza ruoli) secondo il quintetto tipo del tecnico (LEG101). cambio: quota della
    soglia per passare a un altro quintetto (LEG173); prova: la forza di tutta la rotazione con questi titolari, se
    deve migliorare anche quella (un centro fuori ruolo per 42 minuti può costare più di quanto dà il quintetto)."""
    tipo = tecnico.quintetto if tecnico.quintetto in c.QUINTETTI_TIPO else "Classico"
    posti = c.QUINTETTI_TIPO[tipo]
    if posti is None:
        migliori = sorted(rosa, key=lambda g: (-scelta(g), g.id))[:c.IN_CAMPO]
        return [(g, g.posizione) for g in migliori], True
    media, titolari = abbina(rosa, posti, scelta)
    soglia = cambio * CAMBIO_QUINTETTO * (1.0 - tecnico.competenze.get("flessibilita", 50.0) / 100.0)
    for altro in SCHIERAMENTI_ALTERNATIVI:
        if c.QUINTETTI_TIPO[altro] == posti:
            continue
        media_altro, titolari_altro = abbina(rosa, c.QUINTETTI_TIPO[altro], scelta)
        if media_altro > media + soglia and (prova is None or prova(titolari_altro) > prova(titolari)):
            media, titolari = media_altro, titolari_altro
    return titolari, False


def scegli_riserve(candidati, posti, n, senza_ruoli, scelta=valore):
    """Le n riserve: le migliori, con un bonus a chi copre un posto del quintetto che nessuna riserva copre ancora
    (in posizione principale o secondaria)."""
    scelte, coperti = [], set()
    restanti = list(candidati)
    for _ in range(min(n, len(restanti))):
        def punteggio(g):
            if senza_ruoli:
                return scelta(g)
            copre = any(p not in coperti and c.scarto_posizione(g.posizione, g.secondarie, p) >= c.SCARTO_SECONDARIA
                        for p in posti)
            return scelta(g) + (BONUS_COPERTURA if copre else 0.0)
        g = max(restanti, key=lambda g: (punteggio(g), scelta(g)))
        restanti.remove(g)
        scelte.append(g)
        coperti.update(p for p in posti if c.scarto_posizione(g.posizione, g.secondarie, p) >= c.SCARTO_SECONDARIA)
    return sorted(scelte, key=lambda g: (-scelta(g), g.id))


def minuti(valori, sesti, lunghezza, importanza=tt.NORMALE):
    """Minuti previsti della rotazione (stesso ordine dei valori: titolari, poi riserve), secondo l'importanza della
    partita (LEG173)."""
    uso = tt.USO[importanza]
    base = c.MINUTI_ROTAZIONE[lunghezza]
    media = sum(valori) / len(valori)
    grezzi = [m * math.exp(uso.peso * (v - media)) * (MINUTI_SESTO_UOMO if sesto else 1.0)
              for m, v, sesto in zip(base, valori, sesti)]
    massimo = max(uso.massimo, c.MINUTI_SQUADRA / len(valori))   # con pochi disponibili il tetto sale
    fissati = [None] * len(grezzi)
    while True:
        restanti = c.MINUTI_SQUADRA - sum(m for m in fissati if m is not None)
        liberi = [k for k in range(len(grezzi)) if fissati[k] is None]
        if not liberi:   # tutti al tetto: succede solo con 5 disponibili (5 × 48 = 240)
            return fissati
        scala = restanti / sum(grezzi[k] for k in liberi)
        sopra = [k for k in liberi if grezzi[k] * scala > massimo + 1e-9]
        if not sopra:
            return [fissati[k] if fissati[k] is not None else grezzi[k] * scala for k in range(len(grezzi))]
        for k in sopra:
            fissati[k] = float(massimo)


def forza(f):
    """DEC27: forza della formazione che gioca: valore di ognuno nel suo posto (le riserve nella loro posizione),
    pesato sui minuti previsti."""
    return sum(x.minuti * (x.valore + c.scarto_posizione(x.posizione, x.secondarie, x.posto or x.posizione))
               for x in f.giocatori) / c.MINUTI_SQUADRA


def prepara(nome, rosa, tecnico, dati, importanza=tt.NORMALE, giovani=0.0):
    """La Formazione di una squadra per il motore. dati: lega.Dati (formule delle capacità, compiti, dimensioni);
    importanza: il livello della partita (LEG172), che cambia rotazione, minuti e quintetto (LEG173); giovani: punti di
    vantaggio dei giocatori fino a 22 anni (mandato accettato, LEG068)."""
    uso = tt.USO[importanza]
    vantaggio = giovani * uso.giovani

    def scelta(g):
        return g.valore + (vantaggio if g.eta <= tt.ETA_GIOVANI else 0.0)
    lunghezza = max(min(c.MINUTI_ROTAZIONE), min(max(c.MINUTI_ROTAZIONE), tecnico.rotazione + uso.rotazione, len(rosa)))

    def con_riserve(titolari, senza_ruoli=False):
        """Titolari con i minuti più alti a chi vale di più, riserve e chi resta fuori."""
        titolari = sorted(titolari, key=lambda x: -scelta(x[0]))
        scelti = {id(g) for g, _ in titolari}
        altri = sorted((g for g in rosa if id(g) not in scelti), key=lambda g: (-scelta(g), g.id))
        riserve = scegli_riserve(altri, [p for _, p in titolari], lunghezza - c.IN_CAMPO, senza_ruoli, scelta)
        return titolari, riserve, [g for g in altri if g not in riserve]

    def prova(titolari):
        titolari, riserve, _ = con_riserve(titolari)
        previsti = minuti([scelta(g) for g, _ in titolari] + [scelta(g) for g in riserve],
                          [False] * (c.IN_CAMPO + len(riserve)), lunghezza, importanza)
        valori = [g.valore + c.scarto_posizione(g.posizione, g.secondarie, p) for g, p in titolari]
        return sum(m * v for m, v in zip(previsti, valori + [g.valore for g in riserve]))
    titolari, senza_ruoli = quintetto(rosa, tecnico, scelta, uso.cambio, prova if uso.cambio < 1.0 else None)
    titolari, riserve, fuori = con_riserve(titolari, senza_ruoli)
    ordine = [g for g, _ in titolari] + riserve + fuori
    capacita = [g.capacita_attuali(dati.formule) for g in ordine]
    elenco = [(g, k, i < c.IN_CAMPO) for i, (g, k) in enumerate(zip(ordine, capacita))]
    assegnati = assegna_compiti(elenco, tecnico.compiti, dati.compiti, dati.dimensioni)
    rotazione = ordine[:lunghezza]
    previsti = minuti([scelta(g) for g in rotazione], [x == SESTO_UOMO for x in assegnati[:lunghezza]], lunghezza,
                      importanza)
    previsti += [0.0] * (len(ordine) - lunghezza)
    posti = {id(g): p for g, p in titolari}
    giocatori = []
    for g, k, compito, m in zip(ordine, capacita, assegnati, previsti):
        delta = g.delta_aree()
        giochi = {pt.GIOCHI_COMPITO[x]: v for x, v in dati.compiti.get(compito, {}).get("giochi", {}).items()}
        giocatori.append(pt.Schierato(
            id=g.id, nome=g.nome, posizione=g.posizione, secondarie=tuple(g.secondarie), valore=g.valore,
            capacita=k, tendenze=g.tendenze_attuali(), men=g.aree["MEN"] + delta["MEN"],
            ten=g.aree["TEN"] + delta["TEN"],
            compito=compito, giochi=giochi, minuti=m, posto=posti.get(id(g))))
    # i titolari nell'ordine dei posti del quintetto tipo
    giocatori[:c.IN_CAMPO] = sorted(giocatori[:c.IN_CAMPO], key=lambda s: c.SCALA[s.posto])
    return pt.Formazione(nome=nome, giocatori=giocatori, dimensioni=dict(tecnico.dimensioni),
                         competenze=dict(tecnico.competenze), sistema=tecnico.sistema, difesa=tecnico.difesa,
                         senza_ruoli=senza_ruoli)

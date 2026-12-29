"""La lega: regole, contesto, dati del catalogo, club, giocatori e tecnici, e la creazione di una carriera nuova
(SPECIFICA, sezione 4; DEC10). Niente variabili globali: tutto ciò che cambia sta dentro la Lega e si passa come
parametro; il caso della carriera è un solo random.Random con il seme della carriera.

La creazione è a tappe (PASSI_INIZIALI, scritte una volta sola come i passi della stagione, DEC11): tecnici, staff,
osservatori, draft iniziale e contratti. nuova() le esegue tutte; l'app si ferma al turno dell'utente (DEC31)."""
import math
import random
import statistics
from dataclasses import dataclass, field

import allenamento as al
import calendario as cal
import bilancio as bl
import cassa as cs
import club
import contratti as ct
import costanti as c
import direttore as dr
import draft
import giocatori as gm
import intesa as it
import inventati as inv
import mercato as mc
import nba
import nomi as nm
import nomi_club as nc
import regolamento as rg
import rivali as rv
import staff as sf
import tattica as tt
import tecnici as tc


# LEG221, DEC95: quando nella riserva restano meno di 2 classi del draft entra una leva di inventati per 10 stagioni
CLASSI_MINIME = 2
STAGIONI_LEVA = 10


DEBITO_ANOMALO = 4   # entrate: un debito così alto di un club del computer è un problema della simulazione

@dataclass(frozen=True)
class Regole:
    """Impostazioni della carriera, scelte all'inizio. Lotteria, incontri, playoff e numero di squadre possono cambiare
    con un voto della lega (DEC93, DEC94): allora la carriera prende un oggetto nuovo."""
    squadre: int = c.SQUADRE_BASE
    lotteria: str = draft.MODERNA  # formato della lotteria (LEG022, DEC56, DEC61); vero/falso valgono moderna/nessuna
    giri_annuali: int = 2
    livello: str = "Normale"     # difficoltà: competenza media dei direttori del computer
    motore: bool = False         # partite giocate dal motore; False = risultati estratti dalla forza (LEG018)
    tetto: str = ct.NBA          # modo del tetto ingaggi (DEC04, LEG085)
    esonero: bool = True         # la proprietà può esonerare l'utente (LEG042)
    inventati: bool = False      # giocatori e tecnici inventati al posto di quelli veri (LEG027, LEG035, DEC37)
    playoff: int = 0             # squadre ai playoff, 4, 8 o 16; 0 = secondo il numero di squadre (DEC35, DEC51)
    play_in: bool = True         # gli ultimi due posti dei playoff si giocano nel play-in (LEG008, DEC51)
    gironi: int = 2              # incontri tra due club in regular season: 2, 3 (il terzo in campo neutro) o 4 (DEC60)
    oggi: bool = False           # giocatori veri della stagione 2026-27, giovani del draft inventati (LEG166, DEC62)
    nba: bool = False            # con «oggi»: le 30 squadre NBA con le loro rose, senza draft iniziale (LEG299, DEC140)
    conti: str = bl.NORMALI      # penalità per chi chiude in rosso: leggere, normali o severe (LEG242, LEG244)
    soldi: float = 1.0           # livello degli stipendi, che muove anche cassa, tecnici e staff (LEG235, DEC107)
    # DEC111, LEG246: le altre regole che la lega può votare (regolamento.py), con il valore di sempre
    tassa: str = rg.NORMALE
    massimo: str = rg.NORMALE
    eccezione: bool = False
    seconda_soglia: bool = False
    tassa_divisa: bool = False
    tassa_rigida: str = rg.ASSENTE       # LEG262: la tassa di lusso con i tetti rigidi
    tagli_pieni: bool = False
    esordienti: int = ct.DURATA_ESORDIENTE
    prime_protette: bool = False
    rosa: int = c.ROSA_MASSIMA
    due_vie: int = 0
    posto_infortuni: bool = False
    protetti: int = rg.PROTETTI
    scadenza: str = rg.META
    coppa: bool = True
    premio_coppa: str = rg.NESSUNO
    primo_turno: int = 7
    scelta_avversario: bool = False
    conference: bool = False
    presenze_premi: int = 60

    def __post_init__(self):
        object.__setattr__(self, "lotteria", draft.modo_lotteria(self.lotteria))
        if self.oggi and self.inventati:
            raise ValueError("giocatori: veri di tutte le epoche, inventati o della stagione 2026-27, uno solo")
        if self.nba and not self.oggi:
            raise ValueError("le squadre NBA hanno i giocatori della stagione 2026-27")
        if not c.SQUADRE_MINIME <= self.squadre <= c.SQUADRE_ESPANSIONE:   # oltre 30 solo con le espansioni (DEC101)
            raise ValueError(f"squadre: da {c.SQUADRE_MINIME} a {c.SQUADRE_ESPANSIONE}")
        if self.livello not in dr.LIVELLI:
            raise ValueError(f"livello sconosciuto: {self.livello}")
        if self.tetto not in ct.TETTI:
            raise ValueError(f"tetto sconosciuto: {self.tetto}")
        cal.formato(self.squadre, self.playoff, self.play_in)      # LEG158: almeno una squadra resta fuori
        for x in rg.REGOLE.values():
            if getattr(self, x.campo) not in x.valori:
                raise ValueError(f"{x.nome}: valore sconosciuto ({getattr(self, x.campo)})")
        if self.gironi not in cal.GIRONI:
            raise ValueError(f"incontri in regular season: {', '.join(map(str, cal.GIRONI))}")

    @property
    def patto(self):
        """LEG246: le regole sui soldi che viaggiano con il tetto."""
        return ct.Patto(self.tassa, self.massimo, self.eccezione, self.seconda_soglia, self.esordienti,
                        self.tassa_rigida)

    @property
    def limiti(self):
        """LEG246: le regole su rose e tagli, uguali per tutti i club."""
        return club.Limiti(self.rosa, self.due_vie, self.posto_infortuni, self.tagli_pieni, self.protetti)

    @property
    def cassa(self):
        """Entrata, massimo e scala della cassa per il modo del tetto (LEG090)."""
        return cs.parametri(self.tetto, self.soldi)


@dataclass
class Contesto:
    """Valori della carriera che cambiano nel tempo: tra gli altri il riferimento degli stipendi e il tetto."""
    stagione: int = 1
    passo: int = 0                       # indice del prossimo passo della stagione
    con_summer: bool = True              # i salvataggi di prima della Summer League hanno un passo in meno (DEC86)
    con_riunioni: bool = True            # quelli di prima delle riunioni di lega due in meno (DEC93)
    riforme: dict = field(default_factory=dict)   # campi di Regole approvati, dalla prossima stagione (LEG216)
    nuove_squadre: int = 0               # quante ne entrano la prossima estate (LEG217)
    aumento: float = 0.0                 # quanto il tetto sale in più la prossima estate, per un voto (LEG216)
    soglie_tecnici: tuple = (0.0, 0.0, 0.0)
    medie_filosofia: dict = field(default_factory=dict)
    medie_tendenze: dict = field(default_factory=dict)   # posizione → {TNDnnn: media del catalogo} (LEG067)
    medie_tre: dict = field(default_factory=dict)        # posizione → media di TR3 del catalogo (LEG076)
    riferimento: float = 70.0            # RIF: forza media delle rotazioni, aggiornata ogni estate (LEG083)
    est: tuple = ()                      # LEG259: i club della conference dell'Est; vuoto senza conference
    tetto: float = math.inf              # tetto ingaggi della stagione (LEG085), con il livello degli stipendi (LEG235)
    media_tecnici: float = 70.0          # indice medio dei tecnici del catalogo, per i loro stipendi (LEG091)


@dataclass
class Dati:
    """Catalogo che la carriera legge e non cambia."""
    giocatori: dict     # id → {nome, fascia, livello, posizione, secondarie, aree, tendenze, capacita}
    tecnici: list       # schede calcolate: id, nome, indice, fascia, filosofia, id_giocatore e la scheda del motore
    pesi_aree: dict     # area → {posizione: peso}
    dimensioni: dict    # DIMnn → {costante, pesi, tendenza}
    formule: dict = field(default_factory=dict)    # CAPnnn → (area1, area2, peso): capacità di oggi dal delta
    compiti: dict = field(default_factory=dict)    # CMPnn → {nome, posizioni, capacita, intervalli, giochi}
    nazioni: dict = field(default_factory=dict)    # id → tupla delle nazioni del catalogo (intesa, LEG062)
    compagni: frozenset = frozenset()              # coppie (a, b) con a < b di compagni di squadra veri (LEG062)
    info: dict = field(default_factory=dict)       # id → nazione, anno, mano, altezza, peso, circuito, squadre (app)
    info_tecnici: dict = field(default_factory=dict)   # id → nazione, nascita, periodo, stile, note (app)
    nomi: dict = field(default_factory=dict)       # aree, capacita, tendenze, compiti, dimensioni… → {codice: nome}
    veri: object = None    # nelle carriere inventate, i Dati veri: «Simile a» cerca lì (LEG099)
    oggi: dict = field(default_factory=dict)       # stagione 2026-27: giocatori {id: eta, valore…}, tecnici (LEG166)
    maglie: dict = field(default_factory=dict)     # id → numeri di maglia veri, dal più suo (LEG245)

    @classmethod
    def da_pacchetto(cls, p):
        """Dal contenuto del pacchetto dell'app (SPECIFICA, sezione 3), fatto solo di tipi di base: così il pickle del
        pacchetto non dipende dai nomi delle classi del motore."""
        d = p["dati"]
        return cls(giocatori=p["catalogo"], tecnici=p["tecnici"], pesi_aree=d["pesi_aree"], dimensioni=d["dimensioni"],
                   formule=d["formule"], compiti=d["compiti"], nazioni=d["nazioni"], compagni=frozenset(d["compagni"]),
                   info=p.get("info", {}), info_tecnici=p.get("info_tecnici", {}), nomi=p.get("nomi", {}),
                   oggi=p.get("oggi") or {}, maglie=p.get("maglie") or {})


@dataclass
class Stagione:
    """Stato della stagione in corso; a fine stagione il riassunto va nello storico."""
    numero: int
    calendario: list = field(default_factory=list)
    neutre: set = field(default_factory=set)          # giornate (da 0) giocate in campo neutro (DEC60, LEG164)
    giorni: list = field(default_factory=list)        # per giornata, il giorno di ogni gara del calendario (LEG286)
    giornata: int = 0
    risultati: list = field(default_factory=list)
    obiettivi: dict = field(default_factory=dict)
    forze_rose: dict = field(default_factory=dict)
    classifica_meta: list = field(default_factory=list)
    giornate_coppa: list = field(default_factory=list)   # giornate (da 1) che valgono anche per la coppa (LEG274)
    classifica_coppa: list = field(default_factory=list)   # la classifica della coppa a metà stagione (LEG274)
    graduatorie: dict = field(default_factory=dict)   # graduatorie.py: tipo → le uscite della stagione (DEC127, DEC128)
    final_eight: list = field(default_factory=list)   # turni della Final Eight (quelli del tabellone)
    tabellone_final_eight: object = None              # calendario.Tabellone in corso (DEC31)
    classifica: list = field(default_factory=list)
    tabella: dict = field(default_factory=dict)
    play_in: list = field(default_factory=list)
    teste_play_in: tuple = ()
    playoff: list = field(default_factory=list)       # turni dei playoff (quelli del tabellone)
    tabellone_play_in: object = None                  # calendario.PlayIn in corso
    tabellone_playoff: object = None                  # calendario.Tabellone in corso
    avversari: dict = field(default_factory=dict)     # LEG258: testa di serie → l'avversario che ha scelto
    torneo: object = None                             # LEG261: calendario.Torneo per la prima scelta, in corso o finito
    campione: int | None = None
    minutaggi: dict = field(default_factory=dict)
    rendimenti: dict | None = None     # dal motore partita; None = senza motore (rendimento casuale, LEG017)
    formazioni: dict = field(default_factory=dict)    # numero → partita.Formazione, solo con il motore
    chiavi: dict = field(default_factory=dict)        # numero → (disponibili, tecnico, importanza) della formazione
    forze_formazioni: dict = field(default_factory=dict)  # numero → forza della formazione di oggi (DEC27)
    migliori: dict = field(default_factory=dict)      # numero → forza della migliore rotazione dei disponibili di oggi
    forze_gare: dict = field(default_factory=dict)    # numero → [somma delle forze delle formazioni, gare], in
                                                      #  regular season e solo con il motore (DEC27)
    forze_disponibili: dict = field(default_factory=dict)   # numero → [somma delle migliori rotazioni, gare]
    promesse: list = field(default_factory=list)      # spogliatoio.Promessa dell'utente nella stagione (LEG190)
    conferenze: list = field(default_factory=list)    # (giornata, tono) dell'utente (LEG191)
    presidenza: list = field(default_factory=list)    # presidente.Richiesta della stagione, dell'utente (DEC84, DEC85)
    storie: list = field(default_factory=list)        # (giornata, club, tipo, ids) dello spogliatoio (DEC82)
    amici: dict = field(default_factory=dict)         # id → (club, amici) dopo l'ultima giornata (LEG189)
    attriti: set = field(default_factory=set)         # coppie che non si sopportano già raccontate (LEG189)
    infortuni: list = field(default_factory=list)     # (competizione, squadra, id, causa, gravità, tipo, descrizione,
                                                      #  durata)
    squalifiche: list = field(default_factory=list)   # (competizione, squadra, id, giornate)
    statistiche: dict = field(default_factory=dict)   # competizione → statistiche.Statistiche, solo con il motore
    in_campo: dict = field(default_factory=dict)      # numero → tattica.InCampo: il tecnico dopo il mandato (LEG068)
    richieste: dict = field(default_factory=dict)     # numero → {id: tendenze chieste dal tecnico} della formazione
    profilo: dict = field(default_factory=dict)       # schema → (media, scarto) tra i club, da schemi.profilo (LEG211)
    adatti: dict = field(default_factory=dict)        # numero → {schema: adattamento} della formazione (LEG211)
    record: dict = field(default_factory=dict)        # numero → [vinte, differenza punti] della regular season
    provvisoria: dict = field(default_factory=dict)   # numero → posizione dopo l'ultima giornata, senza sorteggi
    mandati: dict = field(default_factory=dict)       # numero → (tattica.Mandato, esito) della stagione
    imparati: dict = field(default_factory=dict)      # numero → schema in più del tecnico a inizio stagione (LEG209)
    discorsi: list = field(default_factory=list)      # (momento, giornata, squadra, tono, variazione del morale)
    piani: list = field(default_factory=list)         # (competizione, squadra, approccio, giusto) di ogni gara
    priorita: list = field(default_factory=list)      # (giornata, squadra, priorità) se non è la normale (LEG074)
    importanze: list = field(default_factory=list)    # (competizione, squadra, livello, a riposo) di ogni gara (LEG172)
    condizioni_stelle: list = field(default_factory=list)   # condizione delle 3 stelle dei club del computer prima
                                                      #  di ogni gara di regular season (controllo di LEG074)
    adesioni: list = field(default_factory=lambda: [0.0, 0, 0])   # adesione per giocatore e gara di regular
                                                      #  season: somma, conteggio, quante sotto −2
    allenamento: dict = field(default_factory=dict)   # (id, chiave del piano) → settimane pesate (LEG076)
    intensita: list = field(default_factory=list)     # (competizione, squadra, intensità) di ogni gara (LEG077)
    fattori: dict = field(default_factory=dict)       # id → (crescita, declino) dell'allenamento (LEG075-LEG076)
    imparate: list = field(default_factory=list)      # (squadra, id, tipo, posizione o punti di TR3) (LEG076)
    tasse: dict = field(default_factory=dict)         # numero → (tassa dovuta, quanta la cassa non copriva) all'inizio
    annate: dict = field(default_factory=dict)        # numero → bilancio.Annata a fine playoff (LEG239)
    retrocesse: list = field(default_factory=list)    # club con la prima scelta in fondo al giro per i debiti (LEG242)
    finestra: object = None                           # scambi.Finestra aperta (della stagione o d'estate), o None
    quadro: object = None                             # scambi.Quadro della finestra aperta
    scambi: list = field(default_factory=list)        # (momento, scambio tra club del computer) (LEG095)
    rifiuti_svincolati: dict = field(default_factory=dict)   # id → offerte dell'utente rifiutate in stagione (LEG160)
    coperti: set = field(default_factory=set)         # id degli infortunati per cui il computer ha cercato un sostituto
    firme_stagione: list = field(default_factory=list)   # (giornata, club, id, stipendio, tagliato) del computer (LEG161)
    matricole: set = field(default_factory=set)       # id scelti nel draft annuale della stagione prima
    valutazioni_prima: dict = None                    # id → valutazione media della regular season prima (LEG120)
    premi: dict = field(default_factory=dict)
    all_star: object = None                           # DEC76: all_star.AllStar, solo con il motore
    periodi: dict = field(default_factory=dict)       # DEC76, LEG178: settimana e mese in corso → [prima giornata,
                                                      #  statistiche.Statistiche]
    premi_periodi: dict = field(default_factory=dict)   # settimana e mese → premi già assegnati (all_star.chiudi)
    attese: dict = field(default_factory=dict)        # LEG294: club → quota di vittorie che ci si aspetta dalla rosa
    panchine: dict = field(default_factory=dict)      # LEG294: club → {id del tecnico: [gare in panchina, vinte]}
    classe: list = field(default_factory=list)
    ritirati: list = field(default_factory=list)
    ordine_draft: list = field(default_factory=list)
    ordine_base: list = field(default_factory=list)   # ordine del draft prima della lotteria
    estratte: list = field(default_factory=list)
    anno_draft: int = 0                               # il draft delle scelte di questa stagione (DEC57)
    esiti_scelte: list = field(default_factory=list)  # protette e coppie risolte al draft (LEG162, LEG163)
    scelte: list = field(default_factory=list)
    dall_europa: list = field(default_factory=list)   # LEG301: id di chi è arrivato dall'Europa d'estate, dal più forte
    rinunce: list = field(default_factory=list)       # id delle scelte che l'utente non ha firmato (DEC100, LEG234)
    draft: object = None                              # draft.Draft annuale in corso o finito (DEC31)
    ex_in_campo: list = field(default_factory=list)   # DEC114: (casa, ospite, id, il club che ha lasciato, come, punti) degli
                                                      #  ex nelle gare dell'utente, solo con il motore
    provini: object = None                            # DEC113: provini.Provini dell'estate, prima del draft
    summer: object = None                             # DEC86: summer.SummerLeague dell'estate
    mercato: object = None                            # DEC90: mercato.Mercato, le giornate degli svincolati
    riunione: object = None                           # DEC93: riunioni.Riunione dell'estate
    espansione: object = None                         # DEC94: espansione.Espansione dell'estate, se entrano squadre nuove
    esonero_utente: int | None = None                 # club che l'utente ha lasciato perché esonerato (LEG042)
    giorno: int = 0                                   # giornate giocate in tutte le competizioni (DEC32)
    dettagli: dict = field(default_factory=dict)      # chiave della gara → dettaglio, solo con l'utente (DEC32)
    massimi: dict = field(default_factory=dict)       # DEC43: voce → i migliori record di gara della stagione
                                                      #  (albo.registra_gara), solo con l'utente
    club_offerti: list = field(default_factory=list)  # club con un direttore nuovo che offrono il posto all'utente
    conteggi: dict = field(default_factory=dict)
    cessioni: list = field(default_factory=list)   # DEC45: (giornata, club, id, "chiede" o "ritira")
    problemi: list = field(default_factory=list)


@dataclass
class Lega:
    regole: Regole
    seme: int
    rnd: random.Random
    contesto: Contesto
    dati: Dati
    squadre: list
    per_numero: dict
    giocatori: dict           # id → Giocatore, tutto il catalogo
    liberi: list              # svincolati
    riserva: list             # non ancora entrati nella lega
    tecnici: list
    staff: sf.Mercato = field(default_factory=sf.Mercato)
    intesa: it.Intesa = field(default_factory=it.Intesa)   # intesa delle coppie e familiarità (LEG062-LEG066)
    ritirati: set = field(default_factory=set)
    stagione: Stagione | None = None
    storico: list = field(default_factory=list)
    inizio: dict = field(default_factory=dict)   # creazione: ordine del draft iniziale, tappa, turni; poi le scelte
    inventati: dict | None = None   # catalogo inventato della carriera (inventati.genera), None con quello vero
    riunioni: list = field(default_factory=list)   # tutte le riunioni di lega, dalla più vecchia (DEC93)
    europa: list = field(default_factory=list)     # LEG301: chi gioca ancora in EuroLeague, solo con le squadre NBA
    rivali: rv.Memoria = field(default_factory=rv.Memoria)   # DEC114: rivalità, scontri diretti, arrivi e addii
    leva: dict | None = None   # giocatori inventati entrati a riserva finita: numero di leve, giocatori, info, nazioni
                               #  (inventati.genera_leva, LEG221); None finché basta la riserva di partenza

    @property
    def utente(self):
        """Il club dell'utente, o None."""
        return next((s for s in self.squadre if s.utente), None)


def crea(regole, dati, seme, utente=None):
    """Prima tappa di una carriera nuova: giocatori della carriera, club con i direttori, bacino, tecnici del mercato,
    ordine sorteggiato del draft iniziale, prima entrata della cassa e mercato dello staff. utente: posizione nel draft
    iniziale del club dell'utente (da 1 a N), o None; il suo direttore è quello dell'utente (LEG040). Con
    regole.inventati giocatori e tecnici sono quelli inventati dal seme della carriera (LEG027, LEG035): dati resta il
    catalogo vero, la carriera usa quello inventato. Con regole.oggi il bacino sono i giocatori veri della stagione
    2026-27 con l'età e il valore di oggi, la riserva da cui nascono le classi del draft è inventata, i tecnici della
    lega moderna sono tutti sul mercato da subito (LEG166, DEC62) e quelli inventati stanno nella riserva, da cui ne
    entrano 3 a stagione (LEG167, DEC63). Con regole.nba i club sono le 30 squadre NBA, già con tecnico, staff, rosa e
    contratti: la creazione finisce qui, e utente è il numero del club (LEG299)."""
    veri = dati
    if regole.oggi:
        if not veri.oggi.get("giocatori") or (regole.nba and not nba.dati_nba(veri)):
            raise ValueError("Mancano i giocatori della stagione 2026-27 (strumenti/stagione_2026.py, nba_oggi.py)")
        if regole.nba and regole.squadre != nba.SQUADRE:
            raise ValueError(f"Le squadre NBA sono {nba.SQUADRE}")
        inventati = inv.genera_oggi(veri, seme, regole.nba)
    else:
        inventati = inv.genera(veri, seme) if regole.inventati else None
    dati = inv.dati_carriera(veri, inventati)
    rnd = random.Random(seme)
    media_tecnici = statistics.fmean(t["indice"] for t in dati.tecnici)
    ids = sorted(dati.giocatori)
    profili = gm.profili_medi([dati.giocatori[i] for i in ids], dati.pesi_aree)
    giocatori = {i: gm.crea(i, dati.giocatori[i], rnd, dati.pesi_aree, profili, copia=inventati is None) for i in ids}
    for i in ids:
        giocatori[i].z_pubblico = rnd.gauss(0, 1)
    rnd.shuffle(list(range(c.SQUADRE_MASSIME)))   # qui si mescolavano i nomi: il caso del resto della lega resta lo stesso
    nomi = ([q["nome"] for q in nba.dati_nba(veri)["squadre"]] if regole.nba   # LEG299
            else nc.componi(random.Random(f"{seme}|nomi"), regole.squadre))   # LEG238
    squadre = [club.Squadra(numero=k, nome=nomi[k - 1], direttore=dr.nuovo(rnd, regole.livello))
               for k in range(1, regole.squadre + 1)]
    if regole.oggi:
        di_oggi = nba.giocatori_di_oggi(veri) if regole.nba else veri.oggi["giocatori"]
        bacino, riserva = draft.bacino_oggi(giocatori, di_oggi, rnd)
        scelti = set(inventati["oggi"]["tecnici"])
        tecnici = (tc.iniziali([t for t in dati.tecnici if t["id"] in scelti], rnd, quota=1.0)
                   + tc.iniziali([t for t in dati.tecnici if t["id"] not in scelti], rnd, quota=0.0))
    else:
        bacino, riserva = draft.estrai_bacino(list(giocatori.values()), rnd)
        tecnici = tc.iniziali(dati.tecnici, rnd)
    ordine = list(squadre)
    rnd.shuffle(ordine)
    for posizione, s in enumerate(ordine, start=1):
        s.posizione_iniziale = posizione
    cs.inizia(squadre, regole.cassa)
    if utente is not None:
        if not 1 <= utente <= len(squadre):
            raise ValueError(f"{'club' if regole.nba else 'posizione nel draft'}: da 1 a {len(squadre)}")
        u = (squadre if regole.nba else ordine)[utente - 1]
        u.utente, u.direttore = True, dr.utente()
        u.conoscenza.seme = f"{seme}|utente"     # DEC32: le stime dell'utente non usano il caso della lega
    vietati = {x["nome"] for d in (dati, veri) for x in list(d.giocatori.values()) + list(d.tecnici)}
    mercato = sf.crea(len(squadre), seme, vietati=vietati)
    contesto = Contesto(soglie_tecnici=tc.soglie_fasce(dati.tecnici), medie_filosofia=tc.medie_filosofia(dati.tecnici),
                        medie_tendenze=tt.medie_tendenze([dati.giocatori[i] for i in ids]),
                        medie_tre=medie_area([dati.giocatori[i] for i in ids], al.AREA_TRE),
                        media_tecnici=media_tecnici)
    turni = [s.numero for s in ordine[::-1]]
    lega = Lega(regole=regole, seme=seme, rnd=rnd, contesto=contesto, dati=dati, squadre=squadre,
                per_numero={s.numero: s for s in squadre}, giocatori=giocatori, liberi=[], riserva=riserva,
                tecnici=tecnici, staff=mercato,
                inizio={"ordine": [s.numero for s in ordine], "passo": 0, "bacino": bacino,
                        "turni_tecnici": list(turni), "turni_staff": list(turni), "draft": None},
                inventati=inventati)
    if regole.nba:
        nba.comincia(lega, veri, bacino)
        applica_regole(lega)
    return lega


def regole_nba(**altre):
    """LEG299: le regole di una carriera con le squadre NBA: 30 club, due conference, 16 ai playoff con il play-in."""
    return Regole(squadre=nba.SQUADRE, oggi=True, nba=True, conference=True, playoff=16, play_in=True, **altre)


def rifornisci(lega):
    """LEG221, DEC95: se nella riserva restano meno di 2 classi del draft, entra una leva: tanti giocatori inventati
    quanti ne servono per 10 stagioni, con le stesse fasce e posizioni della riserva di partenza. Vale per tutte le
    carriere. Non usa il caso della lega: fino alla prima leva la carriera resta identica. Restituisce quanti ne sono
    entrati."""
    classe = draft.quanti_in_classe(len(lega.squadre), lega.regole.giri_annuali)
    if len(lega.riserva) >= CLASSI_MINIME * classe:
        return 0
    veri = lega.dati.veri if lega.dati.veri is not None else lega.dati
    prima = lega.leva or {"numero": 0, "giocatori": {}, "info": {}, "nazioni": {}}
    numero = prima["numero"] + 1
    # la riserva di partenza: quello che resta del catalogo dopo il bacino, o tutti gli inventati (LEG166)
    quote = {f: 1.0 if lega.regole.oggi else 1.0 - q for f, q in draft.BACINO.items()}
    primo = 1 + max((int(i[len(inv.PREFISSO_GIOCATORI):]) for i in lega.giocatori
                     if i.startswith(inv.PREFISSO_GIOCATORI)), default=0)
    persone = [x.nome for x in (*lega.giocatori.values(), *lega.tecnici, *lega.staff.persone)]
    vietati = {nm.normalizza(x) for x in persone + [x["nome"] for x in (*veri.giocatori.values(), *veri.tecnici)]}
    nuova = inv.genera_leva(veri, lega.seme, numero, STAGIONI_LEVA * classe, quote, primo, vietati)
    lega.leva = {"numero": numero, **{k: {**prima[k], **nuova[k]} for k in ("giocatori", "info", "nazioni")}}
    lega.dati = inv.con_leva(lega.dati, nuova)
    lega.staff.vietati = lega.staff.vietati | {nm.normalizza(x["nome"]) for x in nuova["giocatori"].values()}
    rnd = random.Random(f"{lega.seme}|leva|{numero}|carriera")
    profili = gm.profili_medi(list(veri.giocatori.values()), veri.pesi_aree)
    for i, scheda in nuova["giocatori"].items():
        g = lega.giocatori[i] = gm.crea(i, scheda, rnd, veri.pesi_aree, profili, copia=False)
        g.z_pubblico = rnd.gauss(0, 1)
        lega.riserva.append(g)
    return len(nuova["giocatori"])


def ordine_iniziale(lega):
    return [lega.per_numero[k] for k in lega.inizio["ordine"]]


def tecnici_iniziali(lega, fino_all_utente=False):
    """LEG032, LEG091: i club prendono il tecnico in ordine inverso al primo giro del draft iniziale. Con
    fino_all_utente si ferma al turno dell'utente (che sceglie da sé). Restituisce True se tutti hanno scelto."""
    turni = lega.inizio["turni_tecnici"]
    while turni:
        s = lega.per_numero[turni[0]]
        if s.utente and fino_all_utente:
            return False
        turni.pop(0)
        tc.assumi([s], lega.tecnici, lega.rnd, lega.regole.cassa, lega.contesto.media_tecnici)
    return True


def staff_iniziale(lega, fino_all_utente=False):
    """LEG051, LEG091: poi lo staff, nello stesso ordine. Con fino_all_utente si ferma al turno dell'utente.
    Restituisce True se tutti hanno scelto."""
    turni = lega.inizio["turni_staff"]
    while turni:
        s = lega.per_numero[turni[0]]
        if s.utente and fino_all_utente:
            return False
        turni.pop(0)
        sf.iniziali([s], lega.staff, lega.regole.cassa)
    return True


def osservatori(lega):
    """LEG081: gli incarichi dei capi osservatori sul bacino, prima del draft iniziale."""
    draft.osservatori_iniziali(ordine_iniziale(lega), lega.inizio["bacino"], lega.rnd, lega.dati.nazioni)


def apri_draft_iniziale(lega):
    if lega.inizio["draft"] is None:
        lega.inizio["draft"] = draft.apri_iniziale(ordine_iniziale(lega), lega.inizio["bacino"])
    return lega.inizio["draft"]


def draft_iniziale(lega, fino_all_utente=False):
    """LEG020: draft iniziale a 14 giri, una scelta alla volta. Con fino_all_utente si ferma al turno dell'utente.
    Restituisce True se è finito."""
    d = apri_draft_iniziale(lega)
    while not d.finito:
        if fino_all_utente and lega.per_numero[d.turno[2]].utente:
            return False
        draft.avanza(d, lega.per_numero, lega.rnd)
    return True


def applica_regole(lega):
    """LEG246: porta le regole di oggi dove servono: quelle sui soldi nel tetto, quelle su rose e tagli nei club."""
    r, cx = lega.regole, lega.contesto
    if cx.tetto is not None:
        cx.tetto = ct.Tetto(cx.tetto, ct.livello(cx.tetto), r.patto)
    for s in lega.squadre:
        s.limiti = r.limiti


def contratti_iniziali(lega):
    """Fine della creazione: svincolati, prime scelte, scelte del primo draft annuale, riferimento degli stipendi,
    contratti iniziali e tetto (LEG083, LEG085)."""
    d = lega.inizio.pop("draft")
    del lega.inizio["bacino"]
    lega.liberi = d.candidati.rimasti()
    lega.inizio["scelte"] = list(d.fatte)
    lega.inizio["prime_scelte"] = [x[3] for x in d.fatte if x[0] == 1]
    draft.nuove_scelte(lega.squadre, lega.regole.giri_annuali, lega.contesto.stagione)
    lega.contesto.riferimento = mc.riferimento(lega.squadre)
    lega.contesto.tetto = mc.contratti_iniziali(lega.squadre, lega.regole.tetto, lega.contesto.riferimento, lega.rnd)
    applica_regole(lega)


PASSI_INIZIALI = (
    ("tecnici", tecnici_iniziali),
    ("staff", staff_iniziale),
    ("osservatori", osservatori),
    ("draft", draft_iniziale),
    ("contratti", contratti_iniziali),
)
NOMI_INIZIALI = tuple(nome for nome, _ in PASSI_INIZIALI)


def esegui_inizio(lega, fino=None):
    """Esegue le tappe della creazione dalla prossima in poi, fino a «fino» compresa o alla fine. Restituisce il nome
    dell'ultima tappa eseguita, o None se la creazione era già finita."""
    if fino is not None and fino not in NOMI_INIZIALI:
        raise ValueError(f"tappa sconosciuta: {fino}")
    nome = None
    while lega.inizio.get("passo", len(PASSI_INIZIALI)) < len(PASSI_INIZIALI):
        nome, passo = PASSI_INIZIALI[lega.inizio["passo"]]
        passo(lega)
        lega.inizio["passo"] += 1
        if nome == fino:
            break
    return nome


def creata(lega):
    """Vero quando tutte le tappe della creazione sono fatte."""
    return lega.inizio.get("passo", len(PASSI_INIZIALI)) >= len(PASSI_INIZIALI)


def nuova(regole, dati, seme, utente=None):
    """Carriera nuova con tutte le tappe: tecnici e poi staff scelti in ordine inverso al primo giro, osservatori,
    draft iniziale a 14 giri, contratti (LEG020, LEG051, LEG081)."""
    lega = crea(regole, dati, seme, utente)
    esegui_inizio(lega)
    return lega


def medie_area(schede, area):
    """Media di un'area nel catalogo per posizione principale."""
    somme = {}
    for s in schede:
        x = somme.setdefault(s["posizione"], [0.0, 0])
        x[0] += s["aree"][area]
        x[1] += 1
    return {p: v[0] / v[1] for p, v in somme.items()}


def controlla(lega):
    """Problemi delle rose e degli elenchi (vuoto se tutto è in regola)."""
    problemi = []
    visti = {}
    for s in lega.squadre:
        if not c.ROSA_MINIMA <= len(s.rosa) <= s.posti:
            problemi.append(f"{s.nome}: {len(s.rosa)} giocatori")
        for r in c.RUOLI:
            if s.conta(r) < c.MINIMI[r]:
                problemi.append(f"{s.nome}: {s.conta(r)} {r.lower()}")
        for g in s.rosa:
            if g.id in visti:
                problemi.append(f"{g.id} in due rose")
            visti[g.id] = s.numero
            if g.squadra != s.numero:
                problemi.append(f"{g.id}: squadra {g.squadra} invece di {s.numero}")
            if g.ritirato or g.id in lega.ritirati:
                problemi.append(f"{g.id} ritirato in rosa")
        if len(s.giovani) > s.limiti.due_vie:   # LEG253
            problemi.append(f"{s.nome}: {len(s.giovani)} giovani fuori rosa")
        for g in s.giovani:
            if g.id in visti:
                problemi.append(f"{g.id} in due rose")
            visti[g.id] = s.numero
            if g.squadra != s.numero or g.ritirato or g.contratto is None or not g.contratto.giovane:
                problemi.append(f"{g.id} in uno stato sbagliato tra i giovani di {s.nome}")
        if s.tecnico is not None and (s.tecnico.squadra != s.numero or s.tecnico.stato != tc.SQUADRA):
            problemi.append(f"{s.nome}: tecnico {s.tecnico.id} in uno stato sbagliato")
        for ruolo, p in s.staff.items():
            if p.ruolo != ruolo or p.squadra != s.numero or p.stato != sf.SQUADRA or p.contratto is None:
                problemi.append(f"{s.nome}: staff {p.id} in uno stato sbagliato")
        in_rosa = {g.id for g in s.rosa}
        if len(s.piani) > al.POSTI or any(gid not in in_rosa for gid in s.piani):
            problemi.append(f"{s.nome}: piani di allenamento fuori posto")
        senza = [g.id for g in s.rosa if g.contratto is None or g.contratto.anni <= 0]
        if senza:
            problemi.append(f"{s.nome}: {len(senza)} giocatori senza contratto")
        if not s.utente and s.cassa < -DEBITO_ANOMALO * lega.regole.cassa.entrata:
            problemi.append(f"{s.nome}: debiti troppo alti ({s.cassa:.1f})")
        if any(x.contratto is None for x in cs.persone(s)):
            problemi.append(f"{s.nome}: tecnico o staff senza contratto")
    for nome, elenco in (("svincolati", lega.liberi), ("riserva", lega.riserva), ("chi è in Europa", lega.europa)):
        for g in elenco:
            if g.id in visti:
                problemi.append(f"{g.id} in rosa e tra {nome}")
            if g.ritirato or g.id in lega.ritirati:
                problemi.append(f"{g.id} ritirato tra {nome}")
            if g.squadra is not None:
                problemi.append(f"{g.id} tra {nome} con una squadra")
            if g.contratto is not None:
                problemi.append(f"{g.id} tra {nome} con un contratto")
    fuori = [g.id for g in lega.liberi + lega.riserva + lega.europa]
    if len(set(fuori)) != len(fuori):
        problemi.append("giocatori ripetuti tra svincolati, riserva ed Europa")
    occupati = [p for p in lega.staff.persone if p.stato == sf.SQUADRA]
    if len(occupati) != sum(len(s.staff) for s in lega.squadre):
        problemi.append("staff occupato fuori dai club")
    in_squadra = [t for t in lega.tecnici if t.stato == tc.SQUADRA]
    if len({t.squadra for t in in_squadra}) != len(in_squadra):
        problemi.append("due tecnici nella stessa squadra")
    return problemi + controlla_scelte(lega)


def controlla_scelte(lega):
    """DEC57, LEG162, LEG163: ogni scelta dei 7 draft (club d'origine, giro, anno) è di un solo club, semplice o
    protetta, oppure in una coppia di cui un club ha la migliore e un altro (o lo stesso) la peggiore."""
    problemi = []
    scelte = [x for s in lega.squadre for x in s.scelte]
    if not scelte:
        return ["nessuna scelta del draft"]
    prossimo, usate = min(x.anno for x in scelte), set()
    st = lega.stagione
    if st is not None and st.draft is not None and max(x.anno for x in scelte) < st.anno_draft + club.ANNI_SCELTE:
        prossimo = st.anno_draft          # LEG296: il draft non è chiuso, le scelte già fatte non ci sono più
        usate = {(origine, giro, prossimo) for giro, origine, _ in st.draft.turni[:st.draft.indice]}
    coperte, coppie = {}, {}
    for x in scelte:
        if x.quale:
            coppie.setdefault((x.origine, x.altra, x.giro, x.anno), []).append(x.quale)
        else:
            coperte[x.chiave] = coperte.get(x.chiave, 0) + 1
    for (o, altra, giro, anno), quali in coppie.items():
        if sorted(quali) != sorted([club.MIGLIORE, club.PEGGIORE]):
            problemi.append(f"coppia di scelte {o}-{altra} del draft {anno} incompleta")
        for k in ((o, giro, anno), (altra, giro, anno)):
            coperte[k] = coperte.get(k, 0) + 1
    attese = {(s.numero, giro, anno) for s in lega.squadre for giro in range(1, lega.regole.giri_annuali + 1)
              for anno in range(prossimo, prossimo + club.ANNI_SCELTE)} - usate
    for k in sorted(attese | set(coperte)):
        if coperte.get(k, 0) != 1:
            problemi.append(f"scelta {k[0]}-{k[1]} del draft {k[2]}: {coperte.get(k, 0)} volte")
    return problemi

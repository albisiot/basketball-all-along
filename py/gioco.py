"""Orchestratore dell'app (SPECIFICA, sezione 6; fase 10): la Carriera dell'utente con la macchina a fasi, i comandi di
gioco.api, salva e ripristina.

La Carriera tiene la lega del motore (lega.Lega) e quello che serve solo all'app: la fase, i colori dei club, le
notizie, la storia. L'ordine resta quello delle tappe della creazione (lega.PASSI_INIZIALI) e dei passi della stagione
(stagione.PASSI), scritto una volta sola (DEC11): la Carriera si ferma dove decide l'utente, gioca a pezzi i passi
lunghi (giornate, turni della Final Eight, gare dei playoff, scelte del draft) e poi lascia finire il passo al motore
(DEC31).

Fasi della carriera, in ordine: tecnico_iniziale, staff_iniziale, draft_iniziale; poi a ogni stagione prestagione,
stagione (girone d'andata), final_eight, meta, stagione (girone di ritorno), playoff, fine_stagione (o esonerato e
fine_carriera), tecnico, rinnovi, espansione (solo quando entrano squadre nuove), lotteria, provini, draft, summer,
riunione, scambi, svincolati, completamento.

Le letture dell'app stanno in viste.py (fase 10, blocco 2) e non cambiano la carriera (DEC32). La Carriera tiene anche
quello che il motore non conserva: le statistiche delle stagioni passate di ogni giocatore, i suoi infortuni, i
movimenti della lega (dal confronto prima e dopo ogni azione), le notizie.

L'unico stato del modulo è SESSIONE: i dati del catalogo e la carriera aperta. Nessuna regola sta fuori dalla Lega
(DEC10): ripristinare un salvataggio non chiede di reimpostare niente.
"""
import dataclasses
import inspect
import json
import math
import random
import traceback
from datetime import date

import albo
import all_star as asg
import summer as sm
import allenamento as al
import calendario as cal
import bilancio as bl
import cassa as cs
import club as cb
import conoscenza as cn
import contratti as ct
import contromosse as cm
import costanti as c
import direttore as dr
import draft
import espansione as es
import graduatorie as gd
import inventati as inv
import lega as lg
import maglie as mg
import mercato as mc
import nba
import nomi_club as nc
import presidente as pd
import regolamento as rg
import riunioni as ru
import rivali as rv
import salvataggio as sv
import scambi as sc
import schemi as sk
import spogliatoio as sp
import staff as sf
import stagione as sg
import statistiche as sts
import tattica as tt
import tecnici as tc
import umore as um
import viste as vs

VERSIONE_UNICA = 1          # i salvataggi di prima di DEC118: un pickle solo
NOME_MASSIMO = 40
NOTIZIE_TENUTE = 300        # notizie conservate nella carriera
NOTIZIE_STATO = 40          # notizie restituite con lo stato
ULTIME_SCELTE = 6           # scelte del draft mostrate nello stato
MOVIMENTI_TENUTI = 3000     # movimenti della lega conservati nella carriera
PRIME_FIRME_NOTE = 5        # LEG309: firme elencate per nome nella notizia dell'inizio
FIRME_NOTIZIA = 3           # le firme più ricche del mercato che diventano notizia
FASCE_NOTIZIA = ("S", "A")  # ritiri dei club del computer che diventano notizia
PUNTI_EX = 30               # DEC114: punti di un ex contro l'utente che diventano notizia ogni volta
PARTITE_NOTIZIA = 3         # infortuni dell'utente che diventano notizia: fuori almeno 3 partite secondo il medico

FASI = {
    "tecnico_iniziale": "Tecnico", "staff_iniziale": "Staff", "draft_iniziale": "Draft iniziale",
    "prestagione": "Pre-stagione", "stagione": "Regular season", "final_eight": "Final Eight",
    "meta": "Metà stagione", "playoff": "Playoff", "fine_stagione": "Fine stagione", "esonerato": "Esonero",
    "fine_carriera": "Fine carriera", "tecnico": "Tecnico e staff", "rinnovi": "Rinnovi", "lotteria": "Lotteria",
    "espansione": "Draft di espansione", "provini": "Provini", "draft": "Draft",
    "firme_draft": "Firma dei giovani", "summer": "Summer League", "riunione": "Riunione di lega",
    "scambi": "Scambi", "svincolati": "Svincolati", "completamento": "Completamento",
}
FASI_STAGIONE = ("prestagione", "stagione", "final_eight", "meta", "playoff")
# non in «Rinnovi»: lì il taglio peserebbe sulla stagione appena finita, cioè niente (LEG268)
FASI_TAGLI = ("lotteria", "provini", "draft", "firme_draft", "scambi", "svincolati", "completamento")
FASI_FIRME = ("svincolati", "completamento")   # senza scambi: chi cambia club è stato tagliato e poi firmato
FASI_ANTICIPATO = FASI_STAGIONE + ("lotteria", "provini", "draft", "firme_draft", "scambi", "svincolati",
                                   "completamento")   # LEG205
FASI_DOPO_LOTTERIA = ("provini", "draft", "firme_draft", "summer", "riunione")   # LEG296: qui scambia solo l'utente
FASI_SCAMBI = ("prestagione", "stagione", "final_eight", "meta") + FASI_DOPO_LOTTERIA + ("scambi",)   # DEC54, DEC137
FASI_DISCORSO = ("prestagione", "stagione", "meta", "playoff")
GIOCA = ("giornata", "meta", "fine_regular", "tutto")
GIOCA_PLAYOFF = ("gara", "serie", "turno", "tutto")
GIOCA_SUMMER = ("giornata", "tutto")


class Sessione:
    """I dati del catalogo caricati all'avvio e la carriera aperta."""

    def __init__(self):
        self.dati = None
        self.carriera = None


SESSIONE = Sessione()


def carica_dati_gioco(dati):
    """I dati del catalogo che ogni carriera usa e che non si salvano con lei: un lega.Dati o il contenuto del
    pacchetto dell'app (un dizionario, SPECIFICA, sezione 3)."""
    SESSIONE.dati = lg.Dati.da_pacchetto(dati) if isinstance(dati, dict) else dati


def cifra(x):
    return sg.cifra(x)


def leggi_variazione(x):
    """LEG236: di quanto lo stipendio cambia ogni stagione, dall'app; niente vale «sempre uguale»."""
    try:
        return float(x or 0.0)
    except (TypeError, ValueError):
        raise ValueError("Variazione dello stipendio non valida") from None


def leggi_cifra(x):
    """LEG298: lo stipendio scritto dall'utente per un rinnovo, al centesimo; niente vale «quello che chiede»."""
    return None if x in (None, "") else round(vs.numero_scritto(x, "Stipendio non valido"), 2)


def incontri(gironi):
    """DEC60: quante volte si incontrano due club, dalla pagina."""
    try:
        return int(gironi or 2)
    except (TypeError, ValueError):
        raise ValueError("Numero di incontri non valido") from None


def sigla(nome):
    """Prime 3 lettere dell'ultima parola del nome, in maiuscolo."""
    parole = nome.split()
    return (parole[-1] if parole else "?")[:3].upper()


def nomi_scelti(nome, nomi, squadre):
    """DEC39: il nome del club dell'utente e quelli degli altri club, ripuliti e controllati (al massimo 40 caratteri,
    nessun nome due volte, maiuscole comprese). Restituisce i nomi degli altri club, uno per club ("" = un nome a
    caso)."""
    nome = (nome or "").strip()
    nomi = [] if nomi is None else nomi
    if not isinstance(nomi, (list, tuple)) or not all(isinstance(x, str) for x in nomi):
        raise ValueError("I nomi degli altri club vanno dati come elenco")
    if len(nomi) > squadre - 1:
        raise ValueError(f"Gli altri club sono {squadre - 1}: troppi nomi")
    nomi = [x.strip() for x in nomi] + [""] * (squadre - 1 - len(nomi))
    if any(len(x) > NOME_MASSIMO for x in [nome, *nomi]):
        raise ValueError(f"Il nome del club ha al massimo {NOME_MASSIMO} caratteri")
    visti = set()
    for x in (x for x in [nome, *nomi] if x):
        if x.casefold() in visti:
            raise ValueError(f"Due club con lo stesso nome: {x}")
        visti.add(x.casefold())
    return nomi


def rinomina(lega, u, nome, nomi):
    """DEC39: i club prendono i nomi scelti (l'utente il suo, gli altri nell'ordine dei numeri); un club rimasto con un
    nome a caso che ha la città o il soprannome di uno scelto ne prende un altro (LEG238)."""
    altri = [s for s in lega.squadre if s is not u]
    scelti = {s.numero: x for s, x in zip(altri, nomi) if x}
    if nome:
        scelti[u.numero] = nome
    for s in lega.squadre:
        s.nome = scelti.get(s.numero, s.nome)
    rnd = random.Random(f"{lega.seme}|nomi|altri")
    for s in lega.squadre:
        if s.numero not in scelti and nc.somiglia(s.nome, scelti.values()):
            s.nome = nc.componi(rnd, 1, [x.nome for x in lega.squadre])[0]


class Carriera:
    """Una carriera dell'utente. Si salva in due parti (salvataggio.py) senza i dati del catalogo, che si ricollegano al
    ripristino."""

    fondo = None   # DEC118: salvataggio.Fondo, la parte del salvataggio che non cambia; None finché non si salva

    def __init__(self, lega, numero, colori):
        self.lega = lega
        self.numero = numero              # club dell'utente (anche dopo l'esonero, finché non ne sceglie un altro)
        self.colori = colori              # numero → [primo colore, secondo colore]
        self.fase = "tecnico_iniziale"
        self.notizie = []                 # {s: stagione, t: testo, k: tipo}; tipo «utente» per le proprie
        self.trofei = []                  # DEC125: quelli assegnati dall'ultima azione, per gli avvisi: non si salvano
        self.cambio_meta = None           # stagione in cui l'utente ha già cambiato tecnico a metà stagione
        self.riepilogo = None             # della stagione appena finita
        self.storia = []                  # una voce per stagione: campione, Final Eight, premi
        self.archivio_draft = []          # draft annuali conclusi
        self.carriere = {}                # id → [(stagione, club, regular, playoff)], voci di viste.VOCI_CARRIERA
        self.tratti = {}                  # DEC120: (id, stagione) → [(club, regular)], voci di statistiche.VOCI_TRATTO
        self.infortuni = {}               # id → [(stagione, descrizione, gravità, partite)] delle stagioni finite
        self.movimenti = []               # (stagione, fase, tipo, id, da, a, stipendio, anni), dal più vecchio
        self.albo = {}                    # DEC43: voce → record di gara delle stagioni finite (albo.unisci)
        self.hall = []                    # LEG154: (id, stagione dell'ingresso, punteggio) nella Hall of Fame
        self.valutati = set()             # id dei ritirati già valutati per la Hall of Fame
        self.maglie = {}                  # LEG155: club → [(id, stagione)] delle maglie ritirate
        self.sigle = {}                   # LEG299: club → la sigla vera delle squadre NBA (gli altri: sigla())
        self.presentato = None            # il club di cui si è già presentato il presidente (DEC84)
        self.valori = {}                  # DEC44: id → [(stagione, valore × 10)] a fine regular season e playoff

    # ------------------------------------------------------------ creazione

    @classmethod
    def nuova(cls, dati, nome="", colori=None, squadre=c.SQUADRE_BASE, livello="Normale", posizione=None,
              esonero=True, tetto=ct.NBA, lotteria=draft.MODERNA, inventati=False, seme=None, motore=True,
              nomi=None, playoff=0, play_in=True, gironi=2, oggi=False, nba=""):
        """Carriera nuova (sezione 6, «Il percorso del giocatore»): posizione nel draft iniziale da 1 a N, o None per
        il sorteggio; inventati vero per giocatori e tecnici inventati (DEC37); oggi vero per i giocatori veri della
        stagione 2026-27, con i giovani del draft inventati e i tecnici della lega moderna (DEC62); nomi, i nomi degli altri club
        nell'ordine dei loro numeri ("" o mancante = un nome a caso, DEC39); playoff, le squadre ai playoff (4, 8 o
        16; 0 = secondo il numero di squadre) e play_in, se gli ultimi due posti si giocano nel play-in (DEC51);
        lotteria, il formato della lotteria del draft (moderna, 2027 per la 3-2-1, 1994, 1985 o nessuna; vero e falso
        valgono moderna e nessuna, DEC56, DEC61); gironi, quante volte si incontrano due club in regular season (2, 3 con il terzo in campo
        neutro o 4, DEC60); motore falso solo per le prove (risultati estratti dalla forza); nba, la sigla della squadra
        NBA dell'utente nella carriera «NBA di oggi»: nomi, colori, squadre e playoff sono quelli della NBA (DEC140)."""
        if dati is None:
            raise ValueError("Dati del gioco non caricati")
        if nba:
            return cls.nuova_nba(dati, nba, seme, livello=livello, motore=bool(motore), tetto=tetto, lotteria=lotteria,
                                 esonero=bool(esonero), gironi=incontri(gironi))
        nome = (nome or "").strip()
        if len(nome) > NOME_MASSIMO:
            raise ValueError(f"Il nome del club ha al massimo {NOME_MASSIMO} caratteri")
        if colori is not None and (len(colori) != 2 or not all(isinstance(x, str) and x for x in colori)):
            raise ValueError("Servono due colori")
        try:
            squadre = int(squadre)
        except (TypeError, ValueError):
            raise ValueError("Numero di squadre non valido") from None
        if squadre > c.SQUADRE_MASSIME:   # DEC101: di più solo con le espansioni
            raise ValueError(f"Una carriera comincia con {c.SQUADRE_MINIME}-{c.SQUADRE_MASSIME} squadre")
        try:
            playoff = int(playoff or 0)
        except (TypeError, ValueError):
            raise ValueError("Numero di squadre ai playoff non valido") from None
        gironi = incontri(gironi)
        regole = lg.Regole(squadre=squadre, lotteria=lotteria, livello=livello, motore=bool(motore),
                           tetto=tetto, esonero=bool(esonero), inventati=bool(inventati), playoff=playoff,
                           play_in=bool(play_in), gironi=gironi, oggi=bool(oggi))
        nomi = nomi_scelti(nome, nomi, squadre)
        seme = random.SystemRandom().randrange(2 ** 31) if seme is None else int(seme)
        if posizione in (None, "", "sorteggio"):
            posizione = random.Random(f"{seme}|posizione").randint(1, squadre)
        try:
            posizione = int(posizione)
        except (TypeError, ValueError):
            raise ValueError("Posizione nel draft non valida") from None
        lega = lg.crea(regole, dati, seme, utente=posizione)
        u = lega.utente
        # i colori vanno con il soprannome; a un nome scritto dall'utente restano quelli del nome estratto
        estratti = [s.nome for s in lega.squadre]
        rinomina(lega, u, nome, nomi)
        tavolozza = dict(zip([s.numero for s in lega.squadre], nc.colori([s.nome for s in lega.squadre], estratti)))
        if colori is not None:
            tavolozza[u.numero] = list(colori)
        carriera = cls(lega, u.numero, tavolozza)
        carriera.notizia(f"Nasce la lega: {squadre} squadre, {regole.tetto}, difficoltà {livello}"
                         f"{', giocatori e tecnici inventati' if regole.inventati else ''}"
                         f"{', giocatori della stagione 2026-27' if regole.oggi else ''}. Scegli per "
                         f"{posizione}° nel draft iniziale.", "utente")
        lg.tecnici_iniziali(lega, fino_all_utente=True)
        return carriera

    @classmethod
    def nuova_nba(cls, dati, sigla_utente, seme, **scelte):
        """LEG299, DEC140: la carriera «NBA di oggi» comincia dalla pre-stagione della squadra scelta."""
        squadre = nba.dati_nba(dati).get("squadre")
        if not squadre:
            raise ValueError("Mancano le squadre NBA (strumenti/nba_oggi.py)")
        numero = nba.numero(dati, sigla_utente)
        seme = random.SystemRandom().randrange(2 ** 31) if seme is None else int(seme)
        lega = lg.crea(lg.regole_nba(**scelte), dati, seme, utente=numero)
        carriera = cls(lega, numero, {k: list(q["colori"]) for k, q in enumerate(squadre, start=1)})
        carriera.sigle = {k: q["sigla"] for k, q in enumerate(squadre, start=1)}
        u = lega.utente
        carriera.notizia(f"Comincia la stagione NBA {dati.oggi['stagione']}: guidi {u.nome}, con {u.tecnico.nome} in "
                         f"panchina e {len(u.rosa)} giocatori. Tetto {lega.regole.tetto}, difficoltà "
                         f"{lega.regole.livello}.", "utente")
        nomi = [f"{p.nome} ({sf.NOMI_RUOLI[r].lower()})" for r, p in u.staff.items()]
        carriera.notizia("Staff: " + (", ".join(nomi) if nomi else "nessuno") + ".", "utente")
        carriera.notizia("Sul mercato ci sono tutti gli svincolati, compreso chi gioca in EuroLeague, e scegli per primo: "
                         "appena ne firmi uno, o quando giochi la prima partita, firmano anche le altre squadre.", "mercato")
        tassa = ct.tassa(lega.regole.tetto, lega.contesto.tetto, u.monte())
        if tassa > 0:
            carriera.notizia(f"Gli stipendi superano la soglia della tassa di lusso. In questa stagione non si paga, dalla "
                             f"prossima sì: con gli stipendi di oggi sarebbero {ct.in_crediti(tassa)}.", "utente")
        carriera.inizia()
        carriera.notizie_rivali({})
        mg.sistema(lega, carriera.maglie)
        return carriera

    # ------------------------------------------------------------ utilità

    @property
    def u(self):
        return self.lega.per_numero[self.numero]

    @property
    def stagione(self):
        return self.lega.contesto.stagione

    def nome(self, numero):
        return self.lega.per_numero[numero].nome if numero is not None else None

    def notizia(self, testo, tipo="lega"):
        self.notizie.append({"s": self.stagione, "t": testo, "k": tipo})
        del self.notizie[:-NOTIZIE_TENUTE]

    def trofeo(self, tipo, club=None, **altro):
        """DEC125: un premio appena assegnato, per l'avviso della pagina: quale, a quale club (del premiato, o che ha
        vinto) e se è dell'utente."""
        self.trofei.append({"tipo": tipo, "stagione": self.stagione, "club": vs.club(self, club),
                            "mio": club == self.numero, **altro})

    @property
    def formato(self):
        """Coppa di metà stagione, playoff e play-in della lega (DEC35)."""
        return sg.formato(self.lega)

    def nome_fase(self):
        """Il nome della fase di oggi: la coppa ha il nome del formato (Final Eight o Final Four)."""
        return self.formato.coppa if self.fase == "final_eight" else FASI[self.fase]

    def in_fase(self, *fasi):
        if self.fase not in fasi:
            raise ValueError(f"Ora non si può: siamo in «{self.nome_fase()}»")

    def prossimo_passo(self):
        return sg.NOMI_PASSI[self.lega.contesto.passo]

    # ------------------------------------------------------------ tecnico e staff

    def scegli_tecnico(self, id, anni=None):
        L, u = self.lega, self.u
        if self.fase == "tecnico_iniziale":
            if L.inizio["turni_tecnici"][:1] != [u.numero]:
                raise ValueError("Non è il tuo turno")
            t = sg.prendi_tecnico(L, u, id, anni)
            L.inizio["turni_tecnici"].pop(0)
            lg.esegui_inizio(L, "tecnici")
            self.notizia(f"Hai scelto {t.nome} come tecnico ({ct.in_stagioni(t.contratto.anni)} a "
                         f"{ct.in_crediti(t.contratto.stipendio)}).", "utente")
            lg.staff_iniziale(L, fino_all_utente=True)
            self.fase = "staff_iniziale"
        elif self.fase == "tecnico":
            vecchio = u.tecnico
            t = sg.prendi_tecnico(L, u, id, anni)
            self.notizia(f"Nuovo tecnico: {t.nome}" + (f" al posto di {vecchio.nome}" if vecchio else "")
                         + f", {ct.in_stagioni(t.contratto.anni)} a {ct.in_crediti(t.contratto.stipendio)}.", "utente")
        elif self.fase == "meta":
            if self.cambio_meta == self.stagione:
                raise ValueError("A metà stagione il tecnico si cambia una volta sola")
            vecchio = u.tecnico
            t = sg.prendi_tecnico(L, u, id, anni)
            self.cambio_meta = self.stagione
            self.notizia(f"Esonerato {vecchio.nome if vecchio else 'il traghettatore'}: arriva {t.nome}.", "utente")
        else:
            raise ValueError("Ora non si può scegliere il tecnico")

    def rinnova_contratto(self, chi, anni=None):
        self.in_fase("tecnico")
        x = sg.rinnova_scaduto(self.lega, self.u, chi, anni)
        self.notizia(f"Rinnovato {x.nome} per {ct.in_stagioni(x.contratto.anni)} a "
                     f"{ct.in_crediti(x.contratto.stipendio)}.", "utente")

    def scegli_staff(self, id, anni=None):
        self.in_fase("staff_iniziale", "tecnico")
        L, u = self.lega, self.u
        if self.fase == "staff_iniziale" and L.inizio["turni_staff"][:1] != [u.numero]:
            raise ValueError("Non è il tuo turno")
        vecchio = u.staff.get(persona_ruolo(L, id))
        p = sg.prendi_staff(L, u, id, anni)
        if self.fase == "tecnico":
            self.notizia(f"Nuovo {sf.NOMI_RUOLI[p.ruolo].lower()}: {p.nome}"
                         + (f" al posto di {vecchio.nome}." if vecchio else "."), "utente")

    def conferma_staff(self):
        if self.fase == "tecnico":
            return self.tieni_tecnico()
        self.in_fase("staff_iniziale")
        L, u = self.lega, self.u
        L.inizio["turni_staff"].pop(0)
        lg.esegui_inizio(L, "staff")
        nomi = [f"{p.nome} ({sf.NOMI_RUOLI[r].lower()})" for r, p in u.staff.items()]
        self.notizia("Staff: " + (", ".join(nomi) if nomi else "nessuno") + ".", "utente")
        self.fase = "draft_iniziale"

    def tieni_tecnico(self):
        """Fine delle scelte estive di tecnico e staff: chi ha il contratto scaduto e non rinnovato se ne va."""
        self.in_fase("tecnico")
        L, u = self.lega, self.u
        media, par = L.contesto.media_tecnici, L.regole.cassa
        if sg.in_corso(u.tecnico) is None:
            puo = [t for t in tc.liberi(L.tecnici) if cs.accessibile(u, tc.stipendio(t, media, par))]
            if (u.tecnico is not None and not sg.rifiuta_rinnovo(u)
                    and cs.accessibile(u, tc.stipendio(u.tecnico, media, par))):
                puo.append(u.tecnico)
            if puo:
                raise ValueError("Rinnova il tecnico o scegline un altro")
        for x in sg.lascia_scaduti(u):
            self.notizia(f"{x.nome} lascia il club a fine contratto.", "utente")
        self.fase = "rinnovi"
        self.prepara_rinnovi()
        return {"tetto_nuovo": not math.isinf(L.contesto.tetto)}   # DEC138: la pagina dice di quanto sale

    # ------------------------------------------------------------ draft

    def draft_in_corso(self):
        if self.fase == "draft_iniziale":
            d = self.lega.inizio.get("draft")
            if d is None:
                raise ValueError("Il draft non è ancora cominciato")
            return d
        if self.fase == "draft":
            return self.lega.stagione.draft
        raise ValueError("Ora non c'è un draft")

    def tocca_utente(self, d):
        return not d.finito and d.turno[2] == self.numero

    def avvia_draft(self):
        """Draft iniziale: gli osservatori fanno i loro incarichi, poi si comincia."""
        self.in_fase("draft_iniziale")
        L = self.lega
        if L.inizio.get("draft") is not None:
            raise ValueError("Il draft è già cominciato")
        lg.esegui_inizio(L, "osservatori")
        lg.apri_draft_iniziale(L)
        self.notizia("Comincia il draft iniziale: 14 giri a serpentina.", "lega")

    def scelta(self, d, g=None):
        L = self.lega
        if self.fase == "draft":
            fatto = sg.scelta_draft(L, g.id if g is not None else None)
        else:
            fatto = draft.avanza(d, L.per_numero, L.rnd, g)
        giro, _, chi, _ = d.fatte[-1]
        if chi == self.numero and fatto is not None:
            self.notizia(f"Scelta {d.indice}, giro {giro}: prendi {fatto.nome} ({fatto.posizione}).", "utente")
        return fatto

    def dopo_scelta(self, d):
        self.club_ripensano()
        if d.finito:
            self.fine_draft()

    def club_ripensano(self):
        """LEG296: il draft è andato avanti: chi non rifarebbe la sua proposta di scambio la ritira."""
        if self.fase in FASI_DOPO_LOTTERIA:
            for k in sg.ripensano_draft(self.lega):
                self.notizia(f"{self.nome(k)} ritira la sua proposta di scambio: il draft è andato avanti.", "utente")

    def apri_finestra_draft(self):
        """LEG296 (DEC137): a lotteria fatta l'utente può già scambiare."""
        sg.apri_finestra_draft(self.lega)
        self.notizie_finestra()

    def avanza_draft(self, modo="una"):
        d = self.draft_in_corso()
        if modo == "una":
            if self.tocca_utente(d):
                raise ValueError("Tocca a te scegliere")
            self.scelta(d)
        elif modo == "fino_a_me":
            while not d.finito and not self.tocca_utente(d):
                self.scelta(d)
        else:
            raise ValueError(f"Modo sconosciuto: {modo}")
        self.dopo_scelta(d)

    def scegli_giocatore(self, id):
        d = self.draft_in_corso()
        if not self.tocca_utente(d):
            raise ValueError("Non è il tuo turno")
        self.scelta(d, self.lega.giocatori[id])
        self.dopo_scelta(d)

    def scelta_automatica(self):
        d = self.draft_in_corso()
        if not self.tocca_utente(d):
            raise ValueError("Non è il tuo turno")
        self.scelta(d)
        self.dopo_scelta(d)

    def completa_draft(self):
        d = self.draft_in_corso()
        while not d.finito:
            self.scelta(d)
        self.dopo_scelta(d)

    def fine_draft(self):
        L = self.lega
        if self.fase == "draft_iniziale":
            lg.esegui_inizio(L)
            self.notizia(f"Draft iniziale finito: la tua rosa ha {len(self.u.rosa)} giocatori.", "utente")
            self.inizia()
            return
        st = L.stagione
        d = st.draft
        self.archivio_draft.append({"stagione": self.stagione, "ordine": list(st.ordine_draft),
                                    "estratte": list(st.estratte), "scelte": list(d.fatte)})
        prima = next((x for x in d.fatte if x[3]), None)
        if prima is not None:
            g = L.giocatori[prima[3]]
            self.notizia(f"Prima scelta del draft: {self.nome(prima[2])} prende {g.nome} ({g.posizione}, {g.eta} "
                         "anni).", "lega")
        mie = [L.giocatori[x[3]].nome for x in d.fatte if x[2] == self.numero and x[3]]
        self.notizia("Draft finito" + (": prendi " + ", ".join(mie) if mie else ", senza scelte per te") + ".",
                     "utente")
        if sg.scelte_da_firmare(L):   # anche i giovani avuti con uno scambio (LEG296)
            self.fase = "firme_draft"
        else:
            self.dopo_draft()

    def firma_scelte(self, rinunce=()):
        """LEG234: i giovani appena scelti firmano da esordienti, tranne quelli a cui l'utente rinuncia (rinunce: id),
        che diventano svincolati."""
        self.in_fase("firme_draft")
        if not isinstance(rinunce, (list, tuple)) or not all(isinstance(i, str) for i in rinunce):
            raise ValueError("Elenco delle rinunce non valido")
        fuori = sg.rinuncia_scelte(self.lega, rinunce)
        dentro = [g for _, _, g, _ in sg.scelte_da_firmare(self.lega) if g not in fuori]
        if dentro:
            self.notizia(f"{', '.join(g.nome for g in dentro)}: contratto da esordiente firmato.", "utente")
        if fuori:
            self.notizia(f"Rinunci a {', '.join(g.nome for g in fuori)}: ora "
                         f"{'è svincolato' if len(fuori) == 1 else 'sono svincolati'}.", "utente")
        self.dopo_draft()

    def dopo_draft(self):
        """Le firme delle scelte, poi la Summer League."""
        L = self.lega
        sg.esegui(L, "draft")
        self.club_ripensano()
        self.archivio_draft[-1]["rinunce"] = list(L.stagione.rinunce)   # anche quelle del computer (LEG251)
        if L.regole.motore:
            sg.apri_summer(L)
            self.fase = "summer"
        else:   # senza partite non c'è niente da scegliere: si danno solo i premi
            self.apri_riunione()
            self.notizie_summer()

    # ------------------------------------------------------------ Summer League (DEC86, DEC87)

    def convoca_summer(self, propri=None, invitati=()):
        """LEG203: conferma i convocati: chi mandi tra i tuoi e gli svincolati che vuoi, dal preferito; i posti che
        restano li riempie lo staff. Senza niente sceglie tutto lo staff."""
        self.in_fase("summer")
        for elenco in (propri, invitati):
            if elenco is not None and not isinstance(elenco, (list, tuple)):
                raise ValueError("Elenco dei convocati non valido")
        sg.convoca_summer(self.lega, propri, invitati)

    def gioca_summer(self, fino="giornata", avanzamento=None):
        """Una giornata della Summer League o tutto quello che resta; dopo la finale assegna i premi."""
        self.in_fase("summer")
        if fino not in GIOCA_SUMMER:
            raise ValueError(f"Fino a dove? {', '.join(GIOCA_SUMMER)}")
        L = self.lega
        t = sg.apri_summer(L)
        if t.finita:
            raise ValueError("La Summer League è finita")
        while sm.prossimo_turno(t) is not None:
            sg.turno_summer(L)
            fatte, totale = t.partite[-1]["giornata"], len(t.turni) + len(sm.ULTIMI_TURNI)
            if avanzamento is not None:
                avanzamento(fatte, totale, f"Summer League · giornata {fatte} di {totale}")
            if fino == "giornata":
                break
        if sm.prossimo_turno(t) is None:
            sg.chiudi_summer(L)
            self.notizie_summer()

    def chiudi_summer(self):
        """Finita la Summer League i club si trovano per la riunione di lega."""
        self.in_fase("summer")
        if not self.lega.stagione.summer.finita:
            raise ValueError("La Summer League non è finita")
        self.apri_riunione()

    def apri_scambi(self):
        sg.esegui(self.lega, "scambi")
        self.notizie_finestra()
        self.fase = "scambi"

    # ------------------------------------------------------------ riunioni di lega ed espansione (DEC93, DEC94)

    def apri_riunione(self):
        sg.esegui(self.lega, "summer_league")
        sg.apri_riunione(self.lega)
        self.fase = "riunione"

    def presenta(self, tema, opzione, decido=False):
        """LEG230: la proposta dell'utente (opzione: il posto tra quelle elencate per il tema); decido (LEG237): una in
        più, tra tutte quelle possibili."""
        self.in_fase("riunione")
        p = sg.presenta_proposta(self.lega, tema, opzione, decido is True)
        self.notizia(f"Riunione di lega: presenti la proposta «{ru.titolo(p)}».", "utente")

    def convinci(self, tema, club, verso, voto=False):
        """LEG231: un colloquio con un club su una proposta; voto = in cambio gli prometti il tuo su un'altra."""
        self.in_fase("riunione")
        k = sg.convinci_club(self.lega, tema, club, verso, voto, self.amici())
        chi, r = self.nome(club), self.lega.stagione.riunione
        si = "sì" if verso else "no"
        testo = {ru.CONVINTO: f"{chi} cambia idea e voterà {si}.", ru.FERMO: f"{chi} resta della sua idea.",
                 ru.GIA_CON_TE: f"{chi} era già con te: voterà {si}."}[k.esito]
        if k.in_cambio is not None:
            testo += f" In cambio voterai {'sì' if r.impegni[k.in_cambio] else 'no'} a «{ru.titolo(r.su(k.in_cambio))}»."
        elif voto and k.esito != ru.FERMO:
            testo += " Non ti chiede niente in cambio."
        return {"colloquio": {"esito": k.esito, "testo": testo}}

    def amici(self):
        """LEG231: i club con cui l'utente ha fatto uno scambio di giocatori in questa stagione."""
        return {x for m in self.movimenti if m[0] == self.stagione and m[2] == "scambio" and self.numero in m[4:6]
                for x in m[4:6]} - {self.numero, None}

    def vota(self, voti=None, decido=False):
        """LEG215: il voto del club su ogni proposta (tema → vero o falso); poi si sa che cosa è passato. decido
        (LEG237): non è un voto, è la decisione."""
        self.in_fase("riunione")
        r = sg.vota_riunione(self.lega, voti, decido is True)
        for p in r.proposte:
            nome = f"{'la tua proposta ' if p.utente else ''}«{ru.titolo(p)}»"
            if p.forzata:
                self.notizia(f"Riunione di lega: decidi tu, {'passa' if p.approvata else 'non passa'} {nome}."
                             + (f" {ru.quando(p)}" if p.approvata else ""), "lega")
                continue
            if p.superata:   # LEG271
                altra = r.su(p.superata)
                esito = (f"non passa {nome}: {p.favorevoli} sì bastavano, ma non sta insieme a «{ru.titolo(altra)}», che "
                         f"ne ha avuti {altra.favorevoli}.")
            else:
                esito = (f"passa {nome} con {p.favorevoli} sì su {r.squadre}. {ru.quando(p)}" if p.approvata else
                         f"non passa {nome}: {p.favorevoli} sì, ne servivano {ru.servono(r.squadre)}.")
            self.notizia(f"Riunione di lega: {esito}", "lega")

    def chiudi_riunione(self):
        """Dopo il voto si apre la finestra estiva degli scambi."""
        self.in_fase("riunione")
        if not self.lega.stagione.riunione.votata:
            raise ValueError("Prima vota le proposte della riunione")
        self.apri_scambi()

    def proteggi(self, ids=None):
        """LEG218: i giocatori che l'utente protegge (None = come farebbe il computer), poi le scelte delle squadre
        nuove, che da qui sono nella lega."""
        self.in_fase("espansione")
        if ids is not None and not isinstance(ids, (list, tuple)):
            raise ValueError("Elenco dei protetti non valido")
        L, n = self.lega, self.numero
        e = sg.fai_espansione(L, ids)
        persi = [f"{L.giocatori[gid].nome} ({self.nome(a)})" for a, gid, da in e.scelte if da == n]
        self.notizia("Draft di espansione: " + (f"perdi {' e '.join(persi)}" if persi else "non perdi nessuno")
                     + f". Ricevi {ct.in_crediti(e.crediti[n])}.", "utente")
        self.notizia("Entrano nella lega: " + "; ".join(
            f"{s.nome}, tecnico {s.tecnico.nome if s.tecnico else 'da trovare'}, {len(s.rosa)} giocatori scelti"
            for s in e.nuove) + ".", "lega")

    def chiudi_espansione(self):
        self.in_fase("espansione")
        if not self.lega.stagione.espansione.fatta:
            raise ValueError("Prima scegli chi proteggere")
        self.verso_draft()

    def verso_draft(self):
        """Dopo i contratti e l'eventuale espansione: la lotteria, o subito i provini se non c'è."""
        L = self.lega
        sg.esegui(L, "espansione")
        if L.regole.lotteria not in (draft.NESSUNA, draft.TORNEO):   # LEG261: le prime scelte si sanno già
            self.fase = "lotteria"
        else:
            sg.apri_draft(L)
            self.fase = "provini"
            self.apri_finestra_draft()

    def fai_provini(self, scelti=()):
        """LEG263: i giovani che l'utente invita (id, al massimo 6); i posti liberi li riempie il capo osservatore."""
        self.in_fase("provini")
        if not isinstance(scelti, (list, tuple)):
            raise ValueError("Elenco dei provini non valido")
        L = self.lega
        visti = sg.fai_provini(L, scelti).inviti[self.numero]
        if visti:
            self.notizia("Provini: hai visto da vicino " + ", ".join(L.giocatori[i].nome for i in visti) + ".", "utente")

    def chiudi_provini(self):
        """Dai rapporti al draft."""
        self.in_fase("provini")
        p = self.lega.stagione.provini
        if p is None or not p.fatti:
            raise ValueError("Prima fai i provini")
        self.fase = "draft"

    def notizie_summer(self):
        """DEC86: campione, MVP, premi rari della lega e, per i convocati dell'utente, premi e infortuni."""
        L, t = self.lega, self.lega.stagione.summer
        nome = lambda i: L.giocatori[i].nome
        if t.campione is not None:
            self.trofeo("summer", t.campione, premiato=vs.giocatore_premio(self, t.mvp, next(
                (n for n, ids in t.convocati.items() if t.mvp in ids), None)) if t.mvp else None)
            self.notizia(f"Summer League: vince {self.nome(t.campione)}"
                         + (f", MVP {nome(t.mvp)}" if t.mvp else "") + ".", "lega")
        for n, i, _, _, descrizione, durata in t.infortuni:
            if n == self.numero and durata >= PARTITE_NOTIZIA:
                self.notizia(f"Infortunio a {nome(i)} in Summer League: {descrizione}.", "utente")
        for p in t.premi:
            mio = p["club"] == self.numero
            if mio or p["livello"] == sm.RARO:
                self.notizia(f"Summer League: {nome(p['id'])} ha giocato molto bene, +{p['punti']} al {p['tipo']}"
                             + ("" if mio else f" ({self.nome(p['club'])})")
                             + (". È svincolato: su di lui hai la prelazione" if mio and p["id"] in t.invitati else "")
                             + ".", "utente" if mio else "lega")

    def osserva(self, id):
        """Aggiunge (o toglie, se c'è già) un giocatore agli incarichi del capo osservatore (LEG081): nel draft iniziale
        prima che cominci, sul bacino; poi per la fine della stagione."""
        L, u = self.lega, self.u
        ids = [i for i in sg.da_osservare(L, u) if i != id]   # chi intanto è arrivato da te non conta più
        if id not in u.incarichi:
            ids.append(id)
        if not lg.creata(L):
            if self.fase != "draft_iniziale" or L.inizio.get("draft") is not None:
                raise ValueError("Ora non si possono dare incarichi agli osservatori")
            nel_bacino = {g.id for g in L.inizio["bacino"]}
            if any(i not in nel_bacino for i in ids):
                raise ValueError("Non è tra i giocatori del draft")
            if len(ids) > cn.INCARICHI:
                raise ValueError(f"al massimo {cn.INCARICHI} incarichi")
            u.incarichi = ids
            return
        if self.fase in ("fine_carriera", "esonerato"):
            raise ValueError("Ora non si possono dare incarichi agli osservatori")
        sg.scegli_incarichi(L, u, ids)

    # ------------------------------------------------------------ stagione

    def inizia(self):
        """Passo 1 della stagione nuova, poi la pre-stagione."""
        L = self.lega
        sg.esegui(L, "inizio")
        u = self.u
        a, b = u.direttore.obiettivo
        self.notizia(f"Stagione {self.stagione}: la proprietà chiede di chiudere tra {vs.posto_n('il', a)} e "
                     f"{vs.posto_n('il', b)} posto.",
                     "utente")
        self.avvisa_leva()
        self.avvisa_figli()
        self.presenta_presidente()
        if u.numero in L.stagione.imparati:   # LEG209
            self.notizia(f"{u.tecnico.nome} torna dall'estate con uno schema in più: "
                         f"«{L.stagione.imparati[u.numero]}».", "utente")
        self.notizia_schemi("In questa stagione")
        tassa = L.stagione.tasse.get(u.numero)
        if tassa is not None:
            dovuta, mancano = tassa
            self.notizia(f"Tassa di lusso: {ct.in_crediti(dovuta)}" + (
                f", {cifra(mancano)} più di quanto avevi in cassa: sei in debito e la proprietà se ne ricorda"
                if mancano > 0 else "") + ".", "utente")
        self.fase = "prestagione"

    def avvisa_leva(self):
        """LEG221: nelle carriere con i veri di sempre, la prima volta che entrano gli inventati."""
        L = self.lega
        if L.stagione.conteggi.get("leva") and L.leva["numero"] == 1 and not (L.regole.inventati or L.regole.oggi):
            self.notizia("I giocatori veri rimasti fuori dalla lega stanno per finire: da questa stagione nei draft "
                         "arrivano anche giovani inventati.", "lega")

    def avvisa_figli(self):
        """LEG314: i figli d'arte nella classe del prossimo draft; una notizia per l'utente se il padre è un suo ex."""
        for g in self.lega.stagione.classe:
            if g.padre is not None:
                padre = self.lega.giocatori[g.padre]
                tuo = any(r[1] == self.numero for r in self.carriere.get(padre.id, ()))
                self.notizia(f"Figlio d'arte: nel prossimo draft c'è {g.nome}, {g.eta} anni, figlio di {padre.nome}"
                             + (", che ha giocato da te." if tuo else "."), "utente" if tuo else "lega")

    def presenta_presidente(self):
        """DEC84, LEG192: alla prima stagione con un club il presidente si presenta."""
        L, u = self.lega, self.u
        if not L.regole.motore or self.presentato == self.numero:
            return
        self.presentato = self.numero
        nome, testo = pd.CARATTERI[sg.carattere_presidente(L, u)][:2]
        self.notizia(f"Il presidente è {sg.nome_presidente(L, u)}. {nome}: {testo}. Durante la stagione ti chiederà "
                     "qualcosa.", "utente")

    def mandato(self, quintetto=None, dimensione=None, verso=1, giovani=False):
        self.in_fase("prestagione", "stagione", "meta")
        if quintetto is not None and quintetto not in sg.QUINTETTI_MANDATO:
            raise ValueError(f"Quintetto sconosciuto: {quintetto}")
        if dimensione is not None and dimensione not in self.lega.dati.dimensioni:
            raise ValueError(f"Dimensione sconosciuta: {dimensione}")
        if verso not in (1, -1):
            raise ValueError("Il verso è 1 (di più) o −1 (di meno)")
        m = tt.Mandato(quintetto, (dimensione, verso) if dimensione else None, bool(giovani))
        esito = sg.dai_mandato(self.lega, self.u, m)
        return {"esito_mandato": esito}

    def priorita(self, priorita):
        self.in_fase("prestagione", "stagione", "meta")
        sg.scegli_priorita(self.u, priorita)

    def puo_ruotare(self):
        return self.fase in FASI_STAGIONE

    def scegli_rotazione(self, quale=tt.TUTTE, uomini=None, ruoli=None, minuti=None):
        """DEC75, LEG174: la rotazione decisa dall'utente, tutta in una volta: quanti uomini, i ruoli (id → titolare,
        panchina o fuori) e i minuti fissati (id → minuti). quale: sempre («tutte») o nelle gare importanti e decisive
        («importanti»). Quello che manca lo decide il tecnico; senza niente decide tutto lui. Con «summer» quella della
        Summer League (LEG203)."""
        if quale == sm.SUMMER:
            self.in_fase("summer")
            sg.scegli_rotazione_summer(self.lega, vs.leggi_indicazioni(uomini, ruoli, minuti))
            return
        self.in_fase(*FASI_STAGIONE)
        sg.scegli_rotazione(self.u, quale, vs.leggi_indicazioni(uomini, ruoli, minuti))

    def scegli_schemi(self, attacco=None, difesa=None):
        """DEC91, LEG210: l'attacco e la difesa che l'utente chiede al tecnico, dalla prossima gara, tra quelli che
        conosce; quello che manca lo decide lui."""
        self.in_fase(*FASI_STAGIONE)
        tecnico = sg.tecnico_in_panchina(self.lega, self.u)
        for nome, e_attacco in ((attacco, True), (difesa, False)):   # prima tutti i controlli, poi si cambia
            if nome is not None and nome not in sk.noti(tecnico, e_attacco):
                raise ValueError(f"{tecnico.nome} non conosce «{nome}»: puoi farglielo studiare")
        sg.scegli_schema(self.lega, self.u, True, attacco)
        sg.scegli_schema(self.lega, self.u, False, difesa)

    def studia_schema(self, nome=None):
        """DEC91, LEG209: lo schema che il tecnico studia, uno alla volta; senza nome smette."""
        self.in_fase(*FASI_STAGIONE)
        sg.studia_schema(self.lega, self.u, nome)

    def scegli_gerarchie(self, prima=None, seconda=None, terza=None, regia=None, finale=None):
        """DEC92, LEG212: prima, seconda e terza scelta in attacco, chi porta palla e chi tira nel finale; senza niente
        decide il gioco, come sempre."""
        self.in_fase(*FASI_STAGIONE)
        sg.scegli_gerarchie(self.u, sk.Gerarchie(prima, seconda, terza, regia, finale))

    def piano_avversario(self, club=None, marcatore=None, raddoppio=None, lasciato=None):
        """DEC96, LEG226: chi marca la stella di un avversario, quanto raddoppiarla e a chi lasciare il tiro («» = a
        nessuno), in tutte le gare contro quel club di questa stagione; quello che manca lo decide il tecnico. Senza
        club vale per il prossimo avversario."""
        self.in_fase(*FASI_STAGIONE)
        if club is None:
            gara = vs.prossima_gara(self)
            if gara is None or gara[1] is None:
                raise ValueError("Il prossimo avversario non si conosce ancora")
            club = gara[1]
        if club not in self.lega.per_numero:
            raise ValueError(f"Club sconosciuto: {club}")
        sg.scegli_piano(self.u, self.lega.per_numero[club], cm.Piano(marcatore, raddoppio, lasciato))

    def scegli_situazioni(self, finale=None, pressing=cm.TECNICO, zona=cm.TECNICO):
        """DEC97, LEG227-LEG229: fino a cinque giocatori per i finali punto a punto, il pressing quando si è sotto e la
        zona a partita in corso; senza niente decide il tecnico."""
        self.in_fase(*FASI_STAGIONE)
        sg.scegli_situazioni(self.u, cm.Situazioni(tuple(finale or ()), pressing, zona))

    def notizia_schemi(self, quando):
        """LEG210: che cosa ha scelto il tecnico, a inizio e a metà stagione, se qualcosa non è di casa sua."""
        L, u = self.lega, self.u
        if not L.regole.motore:
            return
        x, t = sg.schemi_club(L, u, scrivi=False), sg.tecnico_in_panchina(L, u)
        nuovi = [n for n in (x.in_uso(True), x.in_uso(False)) if not sk.casa(t, n)]
        if nuovi:
            self.notizia(f"{quando} {t.nome} giocherà con: " + ", ".join(f"«{n}»" for n in nuovi) + ".", "utente")

    def togli_rotazione(self, quale):
        """DEC75: toglie una rotazione: quella di sempre torna al tecnico; al posto della seconda vale la prima."""
        self.in_fase(*FASI_STAGIONE)
        sg.scegli_rotazione(self.u, quale, None)

    def playoff_iniziati(self):
        """Giocata la prima gara del play-in o, senza play-in (DEC51), dei playoff."""
        st = self.lega.stagione
        p, t = st.tabellone_play_in, st.tabellone_playoff
        return self.fase == "playoff" and ((p is not None and bool(p.gare))
                                           or (t is not None and any(s.gare for s in t.turni[0])))

    def puo_parlare(self):
        """Se ora l'utente può fare un discorso (LEG073): uno per girone e uno prima della prima gara dei playoff."""
        return self.fase in FASI_DISCORSO and not self.playoff_iniziati() and sg.puo_parlare(self.lega, self.u)

    def discorso(self, tono):
        self.in_fase(*FASI_DISCORSO)
        if self.playoff_iniziati():
            raise ValueError("Il discorso dei playoff si fa prima della prima gara")
        delta = sg.parla(self.lega, self.u, tono)
        if delta is None:
            raise ValueError("In questo momento non puoi parlare alla squadra: un discorso per girone e uno prima dei "
                             "playoff")
        return {"discorso": round(delta, 1)}

    def prometti(self, id, tipo):
        """DEC83, LEG190: una promessa a un giocatore della rosa."""
        self.in_fase("stagione", "final_eight", "meta")
        g = self.lega.giocatori[id]
        p = sg.prometti(self.lega, self.u, g, tipo)
        testo = vs.testo_promessa(p)
        self.notizia(f"Hai promesso a {g.nome}: {testo[0].lower()}{testo[1:]}.", "utente")

    def conferenza(self, tono):
        """DEC83, LEG191: l'utente parla ai giornalisti."""
        self.in_fase("stagione", "final_eight", "meta")
        prima, dopo = sg.conferenza(self.lega, self.u, tono)
        return {"conferenza": [round(prima), round(dopo)]}

    def rispondi(self, risposta):
        """DEC84, DEC85 (LEG194-LEG197): la risposta alla richiesta di oggi del presidente o del tecnico."""
        self.in_fase("stagione", "final_eight", "meta")
        storie = len(self.lega.stagione.storie)
        prima = self.u.direttore.fiducia, self.u.rapporto
        r, esito = sg.rispondi(self.lega, self.u, risposta)
        self.notizie_spogliatoio(storie)
        return {"risposta_richiesta": {"testo": vs.testo_risposta(self, r, risposta, esito),
                                       "fiducia": [round(prima[0]), round(self.u.direttore.fiducia)],
                                       "rapporto": [round(prima[1]), round(self.u.rapporto)]}}

    def richiesta_nuova(self):
        """DEC84, DEC85: dopo una giornata, se il presidente o il tecnico chiedono qualcosa: notizia e vero."""
        r = sg.nuova_richiesta(self.lega, self.u)
        if r is None:
            return False
        chi = "Il presidente" if r.da == pd.PRESIDENTE else self.u.tecnico.nome
        testo = vs.testo_richiesta(self, r)
        self.notizia(f"{chi} ti chiede: {testo[0].lower()}{testo[1:]}.", "utente")
        return True

    def scegli_intensita(self, intensita):
        self.in_fase(*FASI_STAGIONE)
        sg.scegli_intensita(self.u, intensita)

    def assegna_piano(self, id, tipo, pos=None):
        self.in_fase(*FASI_STAGIONE)
        sg.dai_piano(self.lega, self.u, id, tipo, pos)

    def togli_piano(self, id):
        self.in_fase(*FASI_STAGIONE)
        if id not in self.u.piani:
            raise ValueError("Nessun piano per questo giocatore")
        al.togli(self.u, id)

    def piani_automatici(self):
        """LEG076: i piani li sceglie il tecnico, come per i club del computer."""
        self.in_fase(*FASI_STAGIONE)
        L, u = self.lega, self.u
        al.scegli(u, L.rnd, u.direttore.competenza, L.contesto.medie_tre, L.dati.pesi_aree, sg.insegnamento(L, u))

    def gioca(self, fino="giornata", avanzamento=None, data=None, richieste=False):
        """Regular season: una giornata, fino a metà stagione (poi la Final Eight), fino alla fine della regular season
        (fermandosi a Final Eight e metà stagione) o tutto il resto della stagione, playoff compresi, senza fermarsi.
        Con una data (DEC46, LEG156: «AAAA-MM-GG» del calendario) tutte le giornate fino a quel giorno compreso,
        fermandosi anche lì a metà stagione e alla fine della regular season. Dopo ogni giornata l'avanzamento riceve
        anche la gara dell'utente (JSON, come una riga di viste.calendario), così la pagina la mostra subito.
        richieste (DEC84, DEC85): vero se il presidente e il tecnico possono chiedere qualcosa; quando succede si smette
        di giocare, così l'utente risponde, e nella risposta c'è «fermata»: quante giornate mancavano ancora (DEC139). Falso
        per chi gioca tutto di seguito: nessuno chiede niente."""
        self.in_fase("prestagione", "stagione")
        if fino not in GIOCA:
            raise ValueError(f"Fino a dove? {', '.join(GIOCA)}")
        L, st = self.lega, self.lega.stagione
        andata = self.prossimo_passo() == "andata"
        if fino == "meta" and not andata:
            raise ValueError("La metà stagione è già passata")
        fine = sg.meta(L) if andata else len(st.calendario)
        if data is not None:
            if fino != "giornata":
                raise ValueError("Con una data si gioca fino a quel giorno: niente «fino»")
            try:
                giorno = date.fromisoformat(str(data))
            except ValueError:
                raise ValueError("Data non valida") from None
            obiettivo = sg.giornate_fino(st, giorno, self.numero)
            if obiettivo <= st.giornata:
                raise ValueError("Fino a quel giorno non c'è nessuna giornata da giocare")
        else:
            obiettivo = st.giornata + 1 if fino == "giornata" else fine
        self.fase, fermata, prime = "stagione", None, sg.prime_firme_attese(L)
        while st.giornata < min(obiettivo, fine):
            storie = len(st.storie)
            sg.gioca_giornate(L, st.giornata + 1)
            if prime:
                prime = False
                self.notizie_prime_firme()
            self.notizie_umore()
            self.notizie_spogliatoio(storie)
            self.notizie_triple()
            self.notizie_premi()
            self.notizie_graduatorie()
            self.notizie_coppa()
            self.notizie_mercato()
            if avanzamento is not None:
                avanzamento(st.giornata, len(st.calendario), f"Giornata {st.giornata} di {len(st.calendario)}",
                            json.dumps({**vs.gara_calendario(self, st.giornata), "record": vs.record_club(self)},
                                       ensure_ascii=False))
            if richieste and st.giornata < fine and self.richiesta_nuova():
                fermata = min(obiettivo, fine) - st.giornata
                break
        if st.giornata >= fine and andata:
            self.fine_andata()
        elif st.giornata >= fine:
            self.fine_regular()
        if fino == "tutto":
            self.tutto(avanzamento)
        return None if fermata is None else {"fermata": fermata}

    def notizie_umore(self):
        """DEC45: le richieste di cessione della giornata appena giocata, della rosa dell'utente e degli altri club."""
        L, st = self.lega, self.lega.stagione
        for giornata, numero, gid, esito in st.cessioni:
            if giornata != st.giornata:
                continue
            g = L.giocatori[gid]
            if numero == self.numero:
                causa = um.causa(g.cause)
                self.notizia(f"{g.nome} chiede la cessione" + (f": {um.TESTI_CAUSE[causa]}" if causa else "") + "."
                             if esito == "chiede" else f"{g.nome} non chiede più la cessione.", "utente")
            elif esito == "chiede":
                self.notizia(f"{g.nome} chiede a {self.nome(numero)} di essere ceduto.", "lega")

    def notizie_spogliatoio(self, da):
        """DEC82, DEC83: le storie nuove (da Stagione.storie, dalla posizione «da») del club dell'utente; degli altri
        club solo la pressione dei media molto alta."""
        L, st = self.lega, self.lega.stagione
        nome = lambda i: L.giocatori[i].nome    # noqa: E731
        for _, numero, tipo, ids in st.storie[da:]:
            if numero != self.numero:
                if tipo == "pressione":
                    self.notizia(f"{self.nome(numero)}: i giornalisti non danno tregua alla squadra.", "lega")
                continue
            if tipo == "leader":
                testo = f"{nome(ids[0])} è il leader dello spogliatoio."
            elif tipo == "attrito":
                testo = f"{nome(ids[0])} e {nome(ids[1])} non vanno d'accordo."
            elif tipo == "amico_partito":
                testo = f"{nome(ids[0])} ci è rimasto male: {nome(ids[1])}, suo amico, non è più nella squadra."
            elif tipo == "schema_imparato":   # LEG209
                testo = (f"{sg.tecnico_in_panchina(L, self.u).nome} ha imparato «{ids[0]}»: ora puoi chiederglielo "
                         "dalla pagina «Schemi e gerarchie».")
            elif tipo == "pressione":
                testo = "La pressione dei media è molto alta: puoi parlare ai giornalisti dall'Ufficio."
            elif tipo.startswith("richiesta_"):
                testo = vs.testo_esito_richiesta(self, st.presidenza[ids[0]])
            else:
                cosa = sp.PROMESSE[ids[1]].lower()
                testo = (f"Promessa mantenuta a {nome(ids[0])} ({cosa})." if tipo == "promessa_mantenuta"
                         else f"Promessa mancata a {nome(ids[0])} ({cosa}): non si fida più di te, e i compagni l'hanno "
                              "notato.")
            self.notizia(testo, "utente")

    def notizie_triple(self):
        """DEC81: le triple doppie dei giocatori dell'utente nella giornata appena giocata."""
        st = self.lega.stagione
        for chiave, d in st.dettagli.items():
            if not d["utente"] or d["competizione"] != sg.REGULAR or not chiave.startswith(f"r{st.giornata}-"):
                continue
            lato = 0 if d["casa"] == self.numero else 1
            for gid, _, *voci, _, _ in sg.tabellini(d)[0][lato]:
                x = dict(zip(sg.VOCI_TABELLINO, voci))
                if sts.doppie(x) >= 3:
                    cifre = [f"{n} {nome}" for nome, n in (
                        ("punti", x["punti"]), ("rimbalzi", x["rimbalzi_offensivi"] + x["rimbalzi_difensivi"]),
                        ("assist", x["assist"]), ("recuperi", x["recuperi"]), ("stoppate", x["stoppate"]))
                        if nome == "punti" or n >= sts.SOGLIA_DOPPIA]
                    self.notizia(f"Tripla doppia di {self.lega.giocatori[gid].nome}: {', '.join(cifre)}.", "utente")

    def notizie_premi(self):
        """DEC76, LEG178: i premi assegnati dopo l'ultima giornata: sempre il giocatore del mese (due con le conference,
        LEG311), quello della settimana solo se è dell'utente."""
        st = self.lega.stagione
        for tipo, v in [(tipo, v) for tipo, voci in st.premi_periodi.items() for v in voci if v["al"] == st.giornata]:
            mio, conference = v["club"] == self.numero, v.get("conference")
            quando = vs.periodo_premio(tipo, v, len(st.calendario))
            nome = self.lega.giocatori[v["id"]].nome
            self.trofeo(tipo, v["club"], quando=quando, conference=conference,
                        premiato={**vs.giocatore_premio(self, v["id"], v["club"]), "cifre": v["cifre"]})
            if tipo == asg.MESE:
                di = f" dell'{conference}" if conference else ""
                self.notizia(f"Giocatore del mese{di} ({quando}): {nome} ({self.nome(v['club'])}).",
                             "utente" if mio else "lega")
            elif mio:
                self.notizia(f"Giocatore della settimana ({quando}): {nome}.", "utente")

    def notizie_graduatorie(self):
        """DEC127: alla fine del mese il posto nella classifica di forza e chi guida la corsa all'MVP."""
        st = self.lega.stagione
        forza = st.graduatorie[gd.FORZA]
        if not forza or forza[-1]["giornata"] != st.giornata:
            return
        d = vs.classifica_forza(self)
        mia = next(r for r in d["righe"] if r["club"]["numero"] == self.numero)
        salto = (mia["prima"] or mia["posizione"]) - mia["posizione"]
        come = ("" if mia["prima"] is None else ", come prima" if not salto
                else f", {abs(salto)} {'posto' if abs(salto) == 1 else 'posti'} più {'su' if salto > 0 else 'giù'}")
        self.notizia(f"Classifica di forza ({d['quando']}): sei {mia['posizione']}° su {len(d['righe'])}{come}.", "utente")
        corsa = vs.corsa_mvp(self)["righe"]
        if corsa:
            miei = [f"{r['nome']} {r['posizione']}°" for r in corsa if r["numero"] == self.numero and r["posizione"] > 1]
            self.notizia(f"Corsa all'MVP ({d['quando']}): in testa {corsa[0]['nome']} ({corsa[0]['club']})"
                         + (f". Dei tuoi: {', '.join(miei)}" if miei else "") + ".",
                         "utente" if miei or corsa[0]["numero"] == self.numero else "lega")

    def notizie_coppa(self):
        """DEC126, LEG274: dopo una giornata di coppa, come è messo il club dell'utente nella sua classifica."""
        L, st = self.lega, self.lega.stagione
        if st.giornata not in st.giornate_coppa:
            return
        ordine, tabella = sg.tabella_coppa(L)
        x, resta = tabella[self.numero], sum(1 for g in st.giornate_coppa if g > st.giornata)
        gare = x["vinte"] + x["perse"]
        if gare:
            quante = f"{x['vinte']} {'vinta' if x['vinte'] == 1 else 'vinte'} su {gare}"
            finora = " finora" if resta else ""
            self.notizia(f"Classifica della coppa: sei {ordine.index(self.numero) + 1}° su {len(ordine)}{finora}, con "
                         f"{quante}. Alla {self.formato.coppa} vanno le prime {self.formato.squadre_coppa}.", "utente")

    def notizie_all_star(self):
        """DEC76, DEC135: i convocati (dopo l'andata) o i risultati dell'All-Star Weekend (a metà stagione)."""
        d = vs.all_star_breve(self)
        if d is None:
            return
        if d["gara"] is None:
            capitani = " e ".join(f"{x['nome']} ({x['club']['nome']})" for x in d["capitani"])
            self.trofeo("convocati", self.numero if d["miei"] else None, miei=[{"id": x["id"], "nome": x["nome"]} for x in d["miei"]],
                        capitani=[{"id": x["id"], "nome": x["nome"], "club": x["club"]["nome"]} for x in d["capitani"]])
            self.notizia(f"All-Star Game, i convocati: in testa ai voti {capitani}.", "lega")
            if d["miei"]:
                self.notizia("All-Star Game: " + (f"{len(d['miei'])} convocati tuoi: " if len(d["miei"]) > 1
                                                  else "convocato ") + ", ".join(x["nome"] for x in d["miei"]) + ".",
                             "utente")
            return
        if d["weekend"]:
            mio = any(x["premiato"]["numero"] == self.numero for x in d["weekend"])
            self.notizia("All-Star Weekend: " + "; ".join(
                f"{vs.NOMI_PREMI[x['premio']].replace('Gara', 'gara')} {x['premiato']['nome']} ({x['premiato']['club']})"
                for x in d["weekend"]) + ".",
                "utente" if mio else "lega")
        g = d["gara"]
        prima, seconda = (0, 1) if g["punti"][0] > g["punti"][1] else (1, 0)
        nomi = (g["casa"]["nome"], g["ospite"]["nome"])
        self.trofeo("all_star", d["mvp"]["numero"], squadre=list(nomi), punti=g["punti"], premiato=d["mvp"],
                    miei=[{"id": x["id"], "nome": x["nome"]} for x in d["miei"]], weekend=d["weekend"])
        self.notizia(f"All-Star Game: {nomi[prima]} batte {nomi[seconda]} {g['punti'][prima]}-{g['punti'][seconda]}. "
                     f"MVP {d['mvp']['nome']} ({d['mvp']['club']}).",
                     "utente" if d["mvp"]["numero"] == self.numero else "lega")

    def tutto(self, avanzamento=None):
        """Il resto della stagione senza fermarsi: Final Eight, metà stagione senza scelte, ritorno, playoff."""
        while self.fase in ("stagione", "final_eight", "meta", "playoff"):
            if self.fase == "stagione":
                self.gioca("fine_regular", avanzamento)
            elif self.fase == "final_eight":
                self.gioca_final_eight(avanzamento)
            elif self.fase == "meta":
                self.continua_meta()
            else:
                self.gioca_playoff("tutto", avanzamento)

    def fine_andata(self):
        L = self.lega
        sg.esegui(L, "andata")
        coppa = self.formato.coppa
        dentro = self.numero in sg.ordine_coppa(L)[:self.formato.squadre_coppa]
        meta = "Finito il girone d'andata" if sg.gironi(L) == 2 else "Siamo a metà regular season"
        if not L.regole.coppa:   # LEG256: senza coppa si passa subito a metà stagione
            self.notizia(f"{meta}.", "utente")
            self.notizie_all_star()
            sg.esegui(L, "final_eight")
            self.meta_stagione()
            return
        self.notizia(f"{meta}: {'sei' if dentro else 'non sei'} nella {coppa}.", "utente")
        self.notizie_all_star()
        self.fase = "final_eight"

    def gioca_final_eight(self, avanzamento=None):
        """Il prossimo turno della Final Eight (o Four), se ci sei ancora; altrimenti tutta quella che resta."""
        self.in_fase("final_eight")
        L = self.lega
        coppa = self.formato.coppa
        t = sg.apri_final_eight(L)
        if gioca_ancora(t.turno, self.numero):
            self.notizie_gare(sg.giornata_final_eight(L), coppa)
        while not t.finito and not gioca_ancora(t.turno, self.numero):
            self.notizie_gare(sg.giornata_final_eight(L), coppa)
        if t.finito:
            sg.esegui(L, "final_eight")
            premio = PREMI_COPPA.get(L.regole.premio_coppa)   # LEG256
            self.notizia(f"{self.nome(t.vincente)} vince la {coppa}" + (
                f" e riceve {premio.format(ct.in_crediti(sg.PREMIO_CREDITI * L.regole.cassa.livello))}" if premio else "") + ".",
                "utente" if premio and t.vincente == self.numero else "lega")
            self.trofeo("coppa", t.vincente, nome=coppa, premiato=vs.mvp_competizione(self, sg.FINAL_EIGHT, t.vincente))
            self.meta_stagione()

    def meta_stagione(self):
        """Dopo la coppa: il passo di metà stagione con le sue notizie."""
        L = self.lega
        tecnici = {s.numero: s.tecnico for s in L.squadre}
        prima = vs.schemi_breve(self)
        sg.esegui(L, "meta_stagione")
        dopo = vs.schemi_breve(self)
        if any(prima[k]["nome"] != dopo[k]["nome"] for k in ("attacco", "difesa")):   # LEG210
            self.notizia(f"Dopo metà stagione cambia il gioco: in attacco «{dopo['attacco']['nome']}», in difesa "
                         f"«{dopo['difesa']['nome']}».", "utente")
        self.notizie_all_star()
        for s in L.squadre:
            if s.tecnico is not tecnici[s.numero] and s.tecnico is not None:
                self.notizia(f"{s.nome} cambia tecnico: arriva {s.tecnico.nome}.", "tecnici")
        if not sg.scade_dopo(L):   # LEG255: se gli scambi vanno avanti, a metà stagione non c'è un giro in più
            self.notizie_finestra()
        self.fase = "meta"

    def continua_meta(self):
        self.in_fase("meta")
        if not sg.scade_dopo(self.lega):
            self.chiudi_finestra()
        self.fase = "stagione"

    def fine_regular(self):
        L = self.lega
        storie = len(L.stagione.storie)
        sg.esegui(L, "ritorno")
        self.notizie_spogliatoio(storie)
        posizione = L.stagione.classifica.index(self.numero) + 1
        self.notizia(f"Fine della regular season: chiudi {vs.posto_n('al', posizione)} posto.", "utente")
        self.fase = "playoff"
        if not self.formato.con_play_in:        # DEC51: senza play-in il tabellone si sa subito
            sg.apri_playoff(L, aspetta=True)    # LEG258: prima però l'utente può scegliere l'avversario

    def serie_utente(self):
        """La serie ancora aperta dell'utente nei playoff, «play_in» se deve giocare la prossima giornata del
        play-in, «torneo» se è ancora nel torneo per la prima scelta (LEG261), o None."""
        st = self.lega.stagione
        p = st.tabellone_play_in or cal.PlayIn(sg.ordine_playoff(self.lega), formato=self.formato)   # lettura
        if not p.finito:
            return "play_in" if self.numero in p.prossimi else None
        t = st.tabellone_playoff
        if t is None:
            return None
        if self.gara_torneo() is not None:
            return "torneo"
        return next((s for s in t.turno if s.vincente is None and self.numero in (s.alta, s.bassa)), None)

    def gara_torneo(self):
        """LEG261: la prossima gara dell'utente nel torneo per la prima scelta: (turno, chi gioca in casa, ospite), con None
        al posto dei club se passa il turno; None se non è nel torneo."""
        t = self.lega.stagione.torneo
        if t is None or t.finito:
            return None
        gara = next((x for x in t.prossime if self.numero in x[1:]), None)
        return gara or ((t.prossime[0][0], None, None) if self.numero in t.dentro else None)

    def scegli_avversario(self, club):
        """LEG258: l'avversario del primo turno, se tocca all'utente."""
        self.in_fase("playoff")
        k = vs.numero(club, "Club")
        sg.avversario_utente(self.lega, k)
        self.notizia(f"Primo turno: hai scelto di affrontare {self.nome(k)}.", "utente")

    def gioca_playoff(self, fino="gara", avanzamento=None):
        """Play-in e playoff: la prossima giornata (una gara per serie), fino alla fine della serie dell'utente,
        fino alla fine del turno o fino alla fine."""
        self.in_fase("playoff")
        if fino not in GIOCA_PLAYOFF:
            raise ValueError(f"Fino a dove? {', '.join(GIOCA_PLAYOFF)}")
        L = self.lega
        st = L.stagione
        sg.apri_playoff(L)
        if fino == "serie":
            mia = self.serie_utente()
            if mia is None:
                fino = "turno"
            elif isinstance(mia, str):          # play-in o torneo per la prima scelta: finché ci sei dentro
                while not sg.playoff_finiti(L) and self.serie_utente() == mia:
                    self.giornata_playoff(avanzamento)
            else:
                while mia.vincente is None:
                    self.giornata_playoff(avanzamento)
        if fino == "gara":
            self.giornata_playoff(avanzamento)
        elif fino == "turno":
            if not st.tabellone_play_in.finito:
                while not st.tabellone_play_in.finito:
                    self.giornata_playoff(avanzamento)
            else:
                corrente = st.tabellone_playoff.turno
                while any(s.vincente is None for s in corrente):
                    self.giornata_playoff(avanzamento)
        elif fino == "tutto":
            while not sg.playoff_finiti(L):
                self.giornata_playoff(avanzamento)
        if sg.playoff_finiti(L):
            self.fine_playoff()

    def giornata_playoff(self, avanzamento=None):
        L = self.lega
        st = L.stagione
        fatte = sg.giornata_playoff(L)
        nome = cal.PLAYIN_NOME if fatte and fatte[0][0].turno in self.formato.turni_play_in else cal.PLAYOFF_NOME
        torneo = [x for x in fatte if st.torneo is not None and any(x[0] is s for t in st.torneo.turni for s in t)]
        self.notizie_gare([x for x in fatte if x not in torneo], nome)
        self.notizie_gare(torneo, vs.NOME_TORNEO)
        if torneo and st.torneo.finito:
            self.notizia(f"{vs.NOME_TORNEO}: vince {self.nome(st.torneo.scelte[0])}, che ha la prima scelta del draft.",
                         "lega")
        if avanzamento is not None and fatte:
            s = next((s for s, _ in fatte if self.numero in (s.alta, s.bassa)), fatte[0][0])
            gare = 1 if len(s.gare) == 1 and s.vincente is not None else 2 * st.tabellone_playoff.servono() - 1
            avanzamento(len(s.gare), max(gare, len(s.gare)), f"{s.turno} · gara {len(s.gare)}")

    def notizie_gare(self, fatte, nome):
        """Le gare dell'utente e le serie decise."""
        for s, r in fatte:
            if self.numero in (r.casa, r.ospite):
                fatti, subiti = (r.punti_casa, r.punti_ospite) if r.casa == self.numero else (r.punti_ospite,
                                                                                               r.punti_casa)
                altro = r.ospite if r.casa == self.numero else r.casa
                esito = "vinci" if fatti > subiti else "perdi"
                self.notizia(f"{nome}, {s.turno}: {esito} {fatti}-{subiti} contro {self.nome(altro)}.", "utente")
            if s.vincente is not None and len(s.gare) > 1:
                self.notizia(f"{nome}, {s.turno}: {self.nome(s.vincente)} batte {self.nome(s.perdente)} "
                             f"{s.vittorie(s.vincente)}-{s.vittorie(s.perdente)}.", "lega")

    def fine_playoff(self):
        """Fine dei playoff, poi i passi di fine stagione fino al giudizio della proprietà (passo 13)."""
        L = self.lega
        st = L.stagione
        sg.esegui(L, "playoff")
        self.notizia(f"{self.nome(st.campione)} vince i playoff ed è campione della stagione {self.stagione}.", "lega")
        u = self.u
        fiducia = u.direttore.fiducia
        tecnici = {s.numero: s.tecnico for s in L.squadre}
        prima = {g.id: (g.valore, vs.stima(self, g)[0]) for g in u.rosa}   # DEC40: la rosa prima della fine stagione
        for g in L.giocatori.values():   # DEC44: il valore di ogni giocatore in un club, prima di crescita e declino
            if g.squadra is not None and not g.ritirato:
                self.valori.setdefault(g.id, []).append((st.numero, round(10 * g.valore)))
        vincitori = self.vincitori()
        sg.esegui(L, "tecnici")
        if chiesti := sum(x["tuo"] for x in u.rapporti):   # DEC122
            self.notizia(f"Il capo osservatore ha finito {'il rapporto che gli avevi chiesto' if chiesti == 1 else f'i {chiesti} rapporti che gli avevi chiesto'}: "
                         "li trovi nella Lega, sotto Draft, in «Osservati».", "utente")
        posizione = st.classifica.index(self.numero) + 1
        premi = vs.premi_stagione(self)
        self.archivia_stagione()
        self.notizia_conti()
        self.trofeo("titolo", st.campione, premiato=premi.get("mvp_finali"))
        della_stagione = {k: v for k, v in premi.items() if k in st.premi and k not in ("mvp_finali", "mvp_final_eight")}
        if della_stagione.get("mvp"):
            self.trofeo("premi", della_stagione["mvp"]["numero"], premi=della_stagione)
        if premi:
            self.notizia("Premi della stagione: " + "; ".join(
                f"{vs.nome_premio(k, self.formato)} {v['nome']} ({v['club']}{vs.cifra_notizia(k, v)})"
                for k, v in premi.items() if isinstance(v, dict) and k in st.premi)
                + ".", "lega")
        if (premi.get("allenatore") or {}).get("numero") == self.numero:   # DEC136
            self.notizia(f"Il tuo tecnico {premi['allenatore']['nome']} è l'allenatore dell'anno.", "utente")
        self.riepilogo = {"stagione": st.numero, "posizione": posizione, "obiettivo": list(st.obiettivi[self.numero]),
                          "fiducia_prima": round(fiducia), "fiducia": round(u.direttore.fiducia),
                          "campione": self.nome(st.campione), "final_eight": self.nome(st.final_eight[-1][0].vincente) if st.final_eight else None,
                          "premi": {k: v for k, v in premi.items() if k in st.premi},
                          "esonerato": st.esonero_utente is not None,
                          "squadra": vs.andamento_rosa(self, prima)}
        self.storia.append({"stagione": st.numero, "campione": self.nome(st.campione),
                            "final_eight": self.riepilogo["final_eight"], "premi": premi,
                            "all_star": vs.gara_all_star(self),
                            "utente": {"club": u.nome, "posizione": posizione}, **vincitori})
        self.archivia_albo()
        for s in L.squadre:
            if s.numero != self.numero and s.tecnico is not tecnici[s.numero] and s.tecnico is not None:
                self.notizia(f"{s.nome}: arriva il tecnico {s.tecnico.nome}.", "tecnici")
        if u.tecnico is None and tecnici[self.numero] is not None:
            self.notizia(f"Il tuo tecnico {tecnici[self.numero].nome} si ritira: scegline un altro.", "utente")
        if st.esonero_utente is not None:
            self.notizia("La proprietà ti ha esonerato." + (" Ti offrono il posto: " + ", ".join(
                self.nome(k) for k in st.club_offerti) + "." if st.club_offerti else ""), "utente")
            self.fase = "esonerato"
        else:
            self.fase = "fine_stagione"

    def archivia_stagione(self):
        """Le righe di statistiche della stagione (regular season e playoff) e gli infortuni, che la stagione nuova
        non conserva."""
        st = self.lega.stagione
        regular, playoff = st.statistiche.get(sg.REGULAR), st.statistiche.get(sg.PLAYOFF)
        for gid, x in (regular.giocatori.items() if regular is not None else ()):
            p = playoff.giocatori.get(gid) if playoff is not None else None
            self.carriere.setdefault(gid, []).append(
                (st.numero, x["squadra"], tuple(x.get(v, 0) for v in vs.VOCI_CARRIERA),
                 tuple(p.get(v, 0) for v in vs.VOCI_CARRIERA) if p else None))
            if tratti := sts.tratti(regular, gid):   # DEC120: ha cambiato club a stagione in corso
                self.tratti[gid, st.numero] = [(k, tuple(t[v] for v in sts.VOCI_TRATTO)) for k, t in tratti]
        for x in st.infortuni:
            self.infortuni.setdefault(x[2], []).append((st.numero, x[6] or x[5], x[4], x[7]))

    def vincitori(self):
        """DEC43: chi ha giocato i playoff per il campione e la coppa per chi l'ha vinta, e il record di regular season
        di ogni club ([club, vinte, giocate]), per l'albo."""
        st = self.lega.stagione
        esito = {}
        coppa = st.final_eight[-1][0].vincente if st.final_eight else None   # LEG256: può non esserci
        for chiave, competizione, club in (("campioni", sg.PLAYOFF, st.campione), ("coppa", sg.FINAL_EIGHT, coppa)):
            stat = st.statistiche.get(competizione)
            esito[chiave] = sorted(i for i, x in (stat.giocatori.items() if stat else ()) if x["squadra"] == club)
        regular = st.statistiche.get(sg.REGULAR)
        esito["classifica"] = [[k, x["vinte"], x["giocate"]] for k, x in sorted((regular.squadre if regular else {}).items())]
        return esito

    def archivia_albo(self):
        """DEC43: i record di gara della stagione vanno nell'albo; i ritirati entrano nella Hall of Fame se hanno il
        punteggio (LEG154). Al primo passaggio di un salvataggio di prima si valutano tutti i ritirati che hanno giocato
        nella lega."""
        st = self.lega.stagione
        self.albo = albo.unisci(self.albo, st.massimi)
        st.massimi = {}
        palmares = albo.palmares(self.storia)
        nuovi = []
        for g in self.lega.giocatori.values():
            if g.ritirato and g.id not in self.valutati and g.id in self.carriere:
                self.valutati.add(g.id)
                righe, premi = self.carriere[g.id], palmares.get(g.id, {})
                if albo.entra_in_hall(righe, premi):
                    self.hall.append((g.id, st.numero, round(albo.punteggio(righe, premi), 1)))
                    nuovi.append(g.nome)
        if nuovi:
            self.notizia(f"Entrano nella Hall of Fame: {', '.join(nuovi)}.", "lega")

    def ritira_maglia(self, id):
        """LEG155: il club dell'utente ritira la maglia di un suo ex giocatore già ritirato, con almeno 2 stagioni nel
        club."""
        if self.fase == "fine_carriera":
            raise ValueError("La carriera è finita")
        g = self.lega.giocatori.get(id)
        if g is None:
            raise ValueError("Giocatore non trovato")
        if any(x[0] == id for x in self.maglie.get(self.numero, ())):
            raise ValueError("La sua maglia è già ritirata")
        if not albo.puo_avere_la_maglia(self.carriere.get(id, []), self.numero, g.ritirato):
            raise ValueError(f"Si ritira la maglia di un ex giocatore del club che ha smesso di giocare, con almeno "
                             f"{albo.STAGIONI_MAGLIA} stagioni nel club")
        self.maglie.setdefault(self.numero, []).append((id, self.stagione))
        self.notizia(f"{self.u.nome} ritira la maglia di {g.nome}.", "utente")

    def nuovo_club(self, club=None):
        self.in_fase("esonerato")
        if club is None:
            self.notizia("Fine della carriera.", "utente")
            self.fase = "fine_carriera"
            return
        s = sg.nuovo_club(self.lega, int(club))
        self.numero = s.numero
        self.notizia(f"Riparti da {s.nome}.", "utente")
        self.fase = "fine_stagione"

    # ------------------------------------------------------------ estate

    def continua(self):
        """Dal riepilogo all'estate: staff dei club del computer (passo 14), poi tecnico e staff dell'utente."""
        self.in_fase("fine_stagione")
        L, u = self.lega, self.u
        sg.esegui(L, "staff")
        scaduti = [x.nome for x in cs.persone(u) if sg.in_corso(x) is None]
        if scaduti:
            self.notizia("Contratti scaduti: " + ", ".join(scaduti) + ". Rinnova o scegli chi li sostituisce.",
                         "utente")
        self.fase = "tecnico"

    def in_scadenza(self):
        """I giocatori dell'utente all'ultima stagione di contratto, e quelli a cui resta solo la stagione a scelta
        (LEG282)."""
        return [g for g in self.u.rosa if g.contratto is not None and (g.contratto.anni <= 1 or g.contratto.si_decide)]

    def prepara_rinnovi(self):
        """LEG282, LEG284: all'inizio della fase dei rinnovi sono già segnate le ultime stagioni che decide il club
        dell'utente, e le offerte qualificanti a chi secondo le sue stime vale almeno tanto. Si possono togliere."""
        L, u = self.lega, self.u
        rif, tetto = mc.riferimento(L.squadre), sg.prossimo_tetto(L)
        for g in self.in_scadenza():
            if g.contratto.si_decide:
                if g.contratto.ultima == ct.SQUADRA:
                    u.rinnovi[g.id] = True
            elif mc.restricted(g) and (ct.qualificante(g.contratto, g.eta, tetto)
                                       <= vs.richiesta(self, g, vs.stima(self, g)[0], rif, tetto) + 1e-9):
                u.qualificanti.append(g.id)

    def rinnova(self, id, tipo="tieni", anni=None, variazione=None, ultima=None, stipendio=None):
        """LEG084, LEG282: chi scade, o ha l'ultima stagione a scelta del club, si tiene con l'opzione («tieni»); con tutti ci
        si può accordare prima che il mercato apra («tratta», LEG206), per le stagioni che l'utente sceglie, con lo
        stipendio che resta uguale, sale o scende (LEG236) e con l'ultima stagione sicura o a scelta (LEG281). stipendio:
        quello della prima stagione, e il giocatore risponde (LEG298); None = quello che chiede. Gli altri diventano
        svincolati e si possono rifirmare sul mercato, con i diritti Bird; i restricted con l'offerta qualificante
        («qualificante», «non_qualificante»: LEG284)."""
        self.in_fase("rinnovi")
        u = self.u
        g = self.lega.giocatori[id]
        if g not in self.in_scadenza():
            raise ValueError(f"{g.nome} non è in scadenza")
        if g.contratto.ultima == ct.GIOCATORE and id not in sg.trattative_rinnovi(self.lega, u):
            raise ValueError(f"{g.nome} ha deciso di restare per l'ultima stagione: dopo i rinnovi puoi allungargli il "
                             "contratto")
        if tipo == "libera":
            self.segna_rinnovo(id)
            return
        if tipo in ("qualificante", "non_qualificante"):
            if g.contratto.anni > 1 or not mc.restricted(g):
                raise ValueError(f"{g.nome} non può diventare un restricted")
            u.qualificanti = [x for x in u.qualificanti if x != id] + [id] * (tipo == "qualificante")
            return
        if tipo == "tratta":
            x = sg.trattative_rinnovi(self.lega, u)[id]
            offerto = leggi_cifra(stipendio)
            if x["perche"] is not None and (offerto is None or x["perche"] != "tetto"):   # con meno potrebbe entrarci
                raise ValueError(f"{g.nome}: {vs.PERCHE_TRATTATIVA[x['perche']]}")
            try:
                anni = x["anni"] if anni in (None, "") else int(anni)
            except ValueError:
                raise ValueError("Durata non valida") from None
            if offerto is not None:
                return self.offri_rinnovo(g, x, offerto, anni, leggi_variazione(variazione), ultima or "")
            if not x["minimo"] <= anni <= x["massimo"]:
                raise ValueError(f"Il nuovo contratto {ct.durata_tra(x['minimo'], x['massimo'])}")
            tetto, base = sg.prossimo_tetto(self.lega), x["base"]
            if (ultima := ultima or "") not in ct.ULTIME:
                raise ValueError("Opzione non valida")
            medio = ct.chiesto(base, ultima if anni > 1 else "", ct.minimo(tetto), ct.massimo(g.eta, tetto))
            variazione = self.variazione_rinnovo(g, medio, anni, leggi_variazione(variazione))
            ultima = mc.controlla_ultima(ultima, ct.prima_stagione(medio, anni, variazione), anni, tetto)
            self.scegli_rinnovo(g, anni, variazione, ultima)
            return vs.risposta_rinnovo(g, True, medio, medio, medio, None)
        if tipo != "tieni":
            raise ValueError("Tipo sconosciuto: tieni, tratta, libera, qualificante o non_qualificante")
        if self.tenibile(g) is None:
            raise ValueError(f"Su {g.nome} non hai un'opzione: puoi trattare con lui ora o fargli un'offerta "
                             "sul mercato degli svincolati, con i diritti Bird")
        self.scegli_rinnovo(g, True)

    def offri_rinnovo(self, g, x, offerto, anni, variazione, ultima):
        """LEG298: nella trattativa prima del mercato l'utente scrive lo stipendio della prima stagione e il giocatore
        risponde. x: la sua trattativa di adesso. Se dice di no non cambia niente, ma da qui alla fine dei rinnovi chiede il
        5% in più. Con un accordo già fatto la cifra può salire, o scendere solo fino a quello che chiede."""
        u, tetto = self.u, sg.prossimo_tetto(self.lega)
        mc.controlla_cifra(g, offerto, tetto)
        massimo = ct.durata_firmata(x["pieno"], offerto, offerto, ct.minimo(tetto))
        if not x["minimo"] <= anni <= massimo:
            raise ValueError(f"Il nuovo contratto {ct.durata_tra(x['minimo'], massimo)}")
        variazione = mc.controlla_variazione(g, u, offerto, anni, variazione, tetto)
        ultima = mc.controlla_ultima(ultima, offerto, anni, tetto)
        vuole = lambda medio: mc.con_opzione(g, medio, ultima, tetto)
        medio, prima = ct.media(offerto, anni, variazione), self.scelta_rinnovo(g.id)
        accordo = prima[0] is not None and prima[0] is not True
        basta = sg.basta_rinnovo(self.lega, u, g)
        if accordo:
            basta = max(basta, min(x["base"], round(ct.gradito(x["stipendio"], prima[2] or ""), 2)))
        si = mc.dice_si(medio, vuole(basta))
        if accordo and not si:
            raise ValueError(f"Con {g.nome} vi siete già accordati: per meno di {ct.in_crediti(vuole(basta))} non cambia idea")
        self.scegli_rinnovo(g, anni, variazione, ultima, offerto)   # solleva se non entra nel tetto
        dopo = None
        if not si:
            self.segna_rinnovo(g.id, prima)
            u.rifiuti[g.id] = u.rifiuti.get(g.id, 0) + 1
            dopo = sg.trattative_rinnovi(self.lega, u)[g.id].get("base")   # manca se ora vuole provare il mercato
        return vs.risposta_rinnovo(g, si, medio, vuole(x["base"]), vuole(basta), dopo and vuole(dopo))

    def scelta_rinnovo(self, gid):
        """LEG206, LEG298: che cosa ha scelto l'utente per chi scade: stagioni (o True, con un'opzione), variazione, chi decide
        l'ultima e cifra; None quello che manca."""
        u = self.u
        return tuple(d.get(gid) for d in (u.rinnovi, u.forme, u.ultime, u.cifre))

    def segna_rinnovo(self, gid, scelta=(None,) * 4):
        u = self.u
        for d, x in zip((u.rinnovi, u.forme, u.ultime, u.cifre), scelta):
            if x is None:
                d.pop(gid, None)
            else:
                d[gid] = x

    def variazione_rinnovo(self, g, medio, anni, variazione):
        """LEG236: di quanto cambia ogni stagione lo stipendio di chi resta, con il tetto della prossima estate; il primo
        anno di un contratto che scende non supera lo stipendio massimo."""
        tetto = sg.prossimo_tetto(self.lega)
        primo = ct.prima_stagione(medio, anni, variazione)
        variazione = mc.controlla_variazione(g, self.u, primo, anni, variazione, tetto)
        massimo = ct.massimo(g.eta, tetto)
        if variazione < 0 and primo > max(medio, massimo) + 1e-9:
            raise ValueError(f"Scendendo così il primo anno prenderebbe {ct.in_crediti(primo)}: alla sua età lo stipendio "
                             f"massimo è {cifra(massimo)}")
        return variazione

    def scegli_rinnovo(self, g, scelta, variazione=0.0, ultima="", offerto=None):
        """LEG206: segna la scelta, se nel tetto resta posto anche per gli accordi già presi."""
        u, prima = self.u, self.scelta_rinnovo(g.id)
        self.segna_rinnovo(g.id, (scelta, variazione, ultima, offerto))
        accordi = sg.trattative_rinnovi(self.lega, u)
        saltano = [self.lega.giocatori[i].nome for i, x in u.rinnovi.items()
                   if x is not True and accordi[i]["perche"] is not None]
        if saltano:
            self.segna_rinnovo(g.id, prima)
            raise ValueError(f"Con {g.nome} nel tetto non c'è più posto per {', '.join(saltano)}: lasciane andare uno"
                             if g.nome not in saltano else f"A questa cifra {g.nome} non entra nelle regole del tetto: "
                             "offri meno o lascia andare qualcuno" if offerto is not None else
                             f"Con gli accordi già presi {g.nome} non entra nel tetto: lascia andare qualcuno")

    def tenibile(self, g):
        """Come l'utente può tenere chi è in scadenza: con l'«opzione» sugli esordienti (LEG084), con quella della
        «squadra» sull'ultima stagione (LEG282) o None."""
        k = g.contratto
        if k.si_decide:
            return "squadra" if k.ultima == ct.SQUADRA else None
        return "opzione" if k.esordiente and k.opzione else None

    def conferma_rinnovi(self):
        self.in_fase("rinnovi")
        L, u = self.lega, self.u
        accordi = {gid for gid, x in u.rinnovi.items() if x is not True}
        scadono = [(g, g.contratto, g.contratto.si_decide and g.contratto.ultima) for g in self.in_scadenza()]
        prima = L.contesto.tetto
        sg.esegui(L, "contratti")
        self.notizia_tetto(prima)
        for g, k, decide in scadono:
            if g.squadra == u.numero:
                come = ("" if g.contratto is not k else ", ha scelto di giocare l'ultima stagione" if decide == ct.GIOCATORE
                        else ", con la tua opzione")
                self.notizia(f"{g.nome} resta{come}: {vs.testo_contratto(g.contratto)}.", "utente")
            elif g.pareggio is not None:   # LEG284
                self.notizia(f"{g.nome} è svincolato ma restricted: se sceglie l'offerta di un altro club la puoi pareggiare.",
                             "utente")
            else:
                come = ("esce dal contratto ed è svincolato" if decide == ct.GIOCATORE else
                        "è svincolato: hai rinunciato all'opzione" if decide else "è svincolato")
                self.notizia(f"{g.nome} {come}" + (" (con l'accordo il nuovo stipendio non entra nelle regole del "
                                                   "tetto)" if g.id in accordi else "")
                             + ("; " if decide == ct.SQUADRA else ": ") + "puoi fargli un'offerta sul mercato.", "utente")
        e = sg.apri_espansione(L)
        if e is not None:
            self.colori.update({s.numero: list(nc.COLORI[nc.soprannome(s.nome)]) for s in e.nuove})
            self.fase = "espansione"
        else:
            self.verso_draft()

    def estrai_lotteria(self):
        self.in_fase("lotteria")
        L = self.lega
        sg.apri_draft(L)
        estratte = L.stagione.estratte
        if estratte:
            self.notizia("Lotteria del draft: " + ", ".join(f"{i}ª scelta a {self.nome(k)}"
                                                           for i, k in enumerate(estratte, start=1)) + ".", "lega")
        attesi = [r for r in vs.mock_draft(self)["scelte"] if r["club"]["numero"] == self.numero]
        if attesi:   # DEC128
            self.notizia("Mock draft dopo la lotteria, per te: " + ", ".join(
                f"{r['numero']}ª {r['giocatore']['nome']}" for r in attesi) + ".", "utente")
        giu = getattr(L.stagione, "retrocesse", [])   # LEG242
        if giu:
            self.notizia("Conti in rosso: la prima scelta va in fondo al giro per " + ", ".join(map(self.nome, giu)) + ".",
                         "utente" if self.numero in giu else "lega")
        self.fase = "provini"
        self.apri_finestra_draft()

    def taglia(self, id):
        g = self.lega.giocatori.get(id)
        if g in self.u.giovani:   # LEG253
            testo = f"{g.nome} lascia il posto per i giovani e torna svincolato."
        elif g in self.u.rosa and g.contratto is not None:
            x = vs.costo_taglio(self.u, g)
            testo = f"Hai tagliato {g.nome}: " + (
                "metà del suo stipendio resta nel monte della stagione." if not x["pieno"] else
                "il suo stipendio resta tutto nel monte " + ("della stagione." if x["stagioni"] == 1 else
                                                             f"per {x['stagioni']} stagioni."))
        else:
            testo = ""
        if self.fase in FASI_STAGIONE:   # DEC54: in stagione finché si firmano svincolati
            self.mercato_stagione()
            sg.taglia_in_stagione(self.lega, self.u, id)
        else:
            self.in_fase(*FASI_TAGLI)
            sg.taglia(self.lega, self.u, id)
        self.notizia(testo, "utente")

    def mercato_stagione(self):
        """DEC54: in stagione gli svincolati si firmano finché mancano almeno 10 giornate."""
        if self.fase not in FASI_STAGIONE or not sg.svincolati_aperti(self.lega):
            raise ValueError(f"In stagione si firmano svincolati e si taglia finché mancano almeno {mc.MANCANO_FIRME} "
                             "giornate alla fine della regular season")

    def rinnova_anticipato(self, id, anni=None, variazione=None, ultima=None, stipendio=None):
        """LEG087, LEG298: stipendio è quello della prima stagione del contratto nuovo, e il giocatore risponde subito; None =
        quello che chiede, in media. Se è meno di oggi il contratto nuovo comincia quando finisce quello in corso
        (LEG302). Ogni no gli fa chiedere il 5% in più."""
        self.in_fase(*FASI_ANTICIPATO)
        g, u = self.lega.giocatori[id], self.u
        nuovo = sg.rinnovo_anticipato(self.lega, u, id, anni=anni, variazione=leggi_variazione(variazione),
                                      ultima=ultima or "", offerto=leggi_cifra(stipendio))
        dopo = None
        if nuovo["accetta"]:
            self.notizia(f"{g.nome} rinnova in anticipo: {vs.testo_contratto(g.contratto)}.", "utente")
        else:
            u.rifiuti[id] = u.rifiuti.get(id, 0) + 1
            dopo = sg.chiede_anticipato(self.lega, u, g)   # None se ora vuole provare il mercato
            dopo = dopo and mc.con_opzione(g, dopo, nuovo["ultima"], self.lega.contesto.tetto)
        return vs.risposta_rinnovo(g, nuovo["accetta"], nuovo["stipendio"], nuovo["chiede"], nuovo["basta"], dopo)

    # ------------------------------------------------------------ scambi

    def finestra(self):
        self.in_fase(*FASI_SCAMBI)
        L = self.lega
        if self.fase in FASI_STAGIONE and L.stagione.finestra is None and sg.finestra_stagione(L):
            sg.apri_finestra_stagione(L)   # salvataggi di prima della finestra della stagione (DEC54)
        if self.fase in FASI_STAGIONE and L.stagione.finestra is None:
            quando = f"alla giornata {sg.scadenza(L)}" if sg.scade_dopo(L) else "a metà campionato"   # LEG255
            raise ValueError(f"Gli scambi in stagione si fanno fino {quando}: si riaprono d'estate, prima del draft")
        return sg.finestra_aperta(L)

    def notizie_mercato(self):
        """DEC54: scambi tra club del computer, firme per infortunio e proposte ricevute della giornata appena
        giocata."""
        L, st = self.lega, self.lega.stagione
        f = st.finestra
        if f is not None and f.meta:
            self.notizie_finestra()
        if sg.scade_dopo(L) and st.giornata == sg.scadenza(L):   # LEG255
            self.notizia("Gli scambi della stagione sono chiusi.", "mercato")
        for giornata, numero, gid, stipendio, tagliato in st.firme_stagione:
            if giornata == st.giornata:
                self.notizia(f"{self.nome(numero)} firma {L.giocatori[gid].nome} per l'infortunio di un suo giocatore"
                             + (f" e taglia {L.giocatori[tagliato].nome}" if tagliato else "") + ".", "mercato")

    def notizie_prime_firme(self):
        """LEG309: gli svincolati firmati dai club del computer prima della prima giornata, in una notizia sola con i più
        noti; tutti gli altri si leggono nei movimenti della lega."""
        L = self.lega
        firme = [(L.giocatori[gid], numero) for giornata, numero, gid, *_ in L.stagione.firme_stagione if giornata == 0]
        if not firme:
            return
        firme.sort(key=lambda x: (-cn.pubblico(x[0]), x[0].id))
        noti = "; ".join(f"{g.nome} a {self.nome(numero)}" for g, numero in firme[:PRIME_FIRME_NOTE])
        quanti = f"{len(firme)} svincolati" if len(firme) > 1 else "uno svincolato"
        self.notizia(f"Prima dell'inizio della stagione le altre squadre firmano {quanti}: {noti}"
                     + (". Le altre firme sono nei Movimenti della lega." if len(firme) > PRIME_FIRME_NOTE else "."), "mercato")

    def notizie_finestra(self):
        """Scambi tra club del computer e proposte all'utente del giro appena fatto: all'apertura della finestra
        estiva, a metà stagione e dopo ogni giornata della finestra della stagione (DEC54)."""
        st = self.lega.stagione
        f = st.finestra
        if f is None:
            return
        for x in f.computer:
            if x.get("giornata", st.giornata) == st.giornata:
                self.notizia(f"Scambio: {self.nome(x['da'])} cede {self.elenco_elementi(x['cede_da'])} a "
                             f"{self.nome(x['a'])} per {self.elenco_elementi(x['cede_a'])}."
                             + "".join(f" {self.lega.giocatori[i].nome} aveva chiesto la cessione."   # LEG184
                                       for i in x.get("scontenti", ())), "mercato")
        for giornata, numero in f.ritirate:   # LEG270
            if giornata == st.giornata:
                self.notizia(f"{self.nome(numero)} ci ripensa e ritira la sua proposta di scambio.", "utente")
        if f.meta and st.giornata < sg.scadenza(self.lega) and self.fase != "final_eight":
            for p in f.ricevute:
                if p.get("giornata") == st.giornata:
                    self.notizia(f"{self.nome(p['club'])} ti propone uno scambio: vale per {sc.RICEVUTE_GIORNATE} "
                                 "giornate.", "utente")
        elif f.ricevute:
            self.notizia(f"Hai {len(f.ricevute)} propost{'a' if len(f.ricevute) == 1 else 'e'} di scambio.", "utente")

    def elenco_elementi(self, ids):
        """Giocatori, scelte e diritti di scambio (DEC57, DEC58) e crediti (CR<importo>) di uno scambio, in
        parole."""
        parole = []
        for i in ids:
            x = cb.leggi_scelta(i) if isinstance(i, str) else None
            if i in self.lega.giocatori:
                parole.append(self.lega.giocatori[i].nome)
            elif i.startswith("CR"):
                parole.append(sc.Crediti(i[2:]).nome)
            elif x is not None:
                nome = vs.nome_scelta(self, x)
                articolo = "il " if isinstance(x, cb.Diritto) else "" if x.quale else "la "
                parole.append(articolo + nome[0].lower() + nome[1:])
            else:
                parole.append(i)
        if not parole:
            return "niente"
        return parole[0] if len(parole) == 1 else ", ".join(parole[:-1]) + " e " + parole[-1]

    def elementi(self, ids):
        """Id di giocatori e scelte, più i crediti come CR<importo> (arrotondati a 0,5)."""
        altri, crediti = [], 0.0
        for i in ids or ():
            if isinstance(i, str) and i.startswith("CR"):
                crediti += vs.numero_scritto(i[2:], f"Crediti non validi: {i[2:]}")
            else:
                altri.append(i)
        return altri, round(crediti * 2) / 2

    def proponi_scambio(self, club, dai=(), ricevi=()):
        self.finestra()
        cede, dati = self.elementi(dai)
        riceve, chiesti = self.elementi(ricevi)
        accetta, motivo, contro = sg.proponi_scambio(self.lega, self.u, int(club), cede, riceve, dati, chiesti)
        if accetta:
            self.notizia(f"Scambio fatto con {self.nome(int(club))}.", "utente")
        return {"risposta_scambio": {"accettato": accetta, "motivo": motivo,
                                     "controproposta": {"dai": contro[0], "ricevi": contro[1]} if contro else None}}

    def cerca_offerte(self, dai=()):
        """LEG168 (DEC65): ricerca di scambi. L'utente mette sul mercato giocatori e scelte («dai»); i club del computer
        interessati rispondono ognuno con un'offerta, che si accetta con proponi_scambio (il club dice sì) o si
        cambia nel foglio dello scambio. Non conta come proposta né come rifiuto. Restituisce le prime
        sc.RICERCA_OFFERTE offerte, dalla migliore per l'utente secondo la stima pubblica, ognuna con quello che
        cambia per lui (come anteprima_scambio), quanti club sono interessati e quanti lo sarebbero se non fosse per il
        posto in rosa, gli stipendi o i ruoli dell'utente («fermi», LEG312)."""
        self.finestra()
        cede, dati = self.elementi(dai)
        L, u = self.lega, self.u
        trovate, fermi = sg.cerca_offerte(L, u, cede, dati)
        q, impegni = sg.quadro_lettura(L), vs.impegni_scelte(self)
        pacchetto = sg.elementi(L, u, cede, dati)
        offerte = []
        for numero, riceve, _, _ in trovate[:sc.RICERCA_OFFERTE]:
            s = L.per_numero[numero]
            effetti = vs.effetti_scambio(self, s, pacchetto, sg.elementi(L, s, *self.elementi(riceve)), q, impegni)
            offerte.append({**effetti, "ids": riceve})
        return {"offerte_scambio": {"dai": [x.id for x in pacchetto], "offerte": offerte, "interessati": len(trovate),
                                    "club": len(L.squadre) - 1, "fermi": [{"motivi": sorted(f), "club": n} for f, n in
                                                                          sorted(fermi.items(), key=lambda z: (-z[1], sorted(z[0])))]}}

    def chiedi_prezzo(self, club, ricevi=()):
        """LEG278 (DEC129): «Che cosa volete per lui?». L'utente sceglie giocatori e scelte di un club («ricevi») e il club
        risponde con al massimo sc.PREZZI richieste diverse, che accetterebbe con proponi_scambio, o dice perché non ne
        ha. Non conta come proposta né come rifiuto. Ogni richiesta ha gli id delle due parti, quello che il club ci mette
        in più per far quadrare gli stipendi e quello che cambia per l'utente (come anteprima_scambio)."""
        self.finestra()
        L, u = self.lega, self.u
        numero = vs.numero(club, "Club")
        s = L.per_numero[numero]
        chiesti, crediti = self.elementi(ricevi)
        trovate, motivo = sg.chiedi_prezzo(L, u, numero, chiesti, crediti)
        q, impegni = sg.quadro_lettura(L), vs.impegni_scelte(self)
        pacchetto = sg.elementi(L, s, chiesti, crediti)
        dentro = {x.id for x in pacchetto}
        richieste = []
        for dai, da, _, _ in trovate:
            effetti = vs.effetti_scambio(self, s, sg.elementi(L, u, *self.elementi(dai)),
                                         sg.elementi(L, s, *self.elementi(da)), q, impegni)
            richieste.append({**effetti, "ids": [dai, da], "in_piu": [i for i in da if i not in dentro]})
        return {"prezzo_scambio": {"club": self.club(s), "motivo": motivo, "richieste": richieste,
                                   "chiesti": [vs.elemento(self, x, q, impegni) for x in pacchetto]}}

    def mosse(self, mosse):
        """Le mosse di uno scambio a più squadre dalla pagina, [{id, da, a}]: (id, o crediti come numero, da, a)."""
        esito = []
        for m in mosse or ():
            try:
                i, da, a = m["id"], int(m["da"]), int(m["a"])
            except (KeyError, TypeError, ValueError):
                raise ValueError("Mossa non valida") from None
            altri, crediti = self.elementi([i])
            if altri or crediti > 0:
                esito.append((altri[0] if altri else float(crediti), da, a))
        return esito

    def proponi_scambio_multiplo(self, club=(), mosse=()):
        """LEG280 (DEC130): uno scambio a 3 o 4 squadre. club: gli altri 2 o 3; mosse: [{id, da, a}] con i numeri dei club
        (i crediti come CR<importo>). Si fa se dicono tutti sì. La risposta ha che cosa dice ogni club e, dopo un no, le
        mosse a cui direbbero tutti sì, se ci sono, con quello che cambia: «in_piu» e «in_meno»."""
        self.finestra()
        club, mosse = [vs.numero(n, "Club") for n in club], self.mosse(mosse)
        L, u = self.lega, self.u
        fatto, risposte, rilancio = sg.proponi_a_piu(L, u, club, mosse)
        if fatto:
            nomi = [self.nome(n) for n in club]
            self.notizia(f"Scambio a {len(club) + 1} squadre fatto con {', '.join(nomi[:-1])} e {nomi[-1]}.", "utente")
        nuovo = None
        if rilancio is not None:
            prima = {(f"CR{x:g}" if isinstance(x, float) else x, da, a) for x, da, a in mosse}
            nuovo = {"mosse": [{"id": i, "da": da, "a": a} for i, da, a in rilancio],
                     **{k: [vs.elemento_mosso(self, m) for m in elenco] for k, elenco in (
                         ("in_piu", [m for m in rilancio if m not in prima]),
                         ("in_meno", sorted(prima - set(rilancio))))}}
        return {"risposta_multipla": {"accettato": fatto, "rilancio": nuovo, "risposte": [
            {"club": self.club(L.per_numero[n]), "accetta": si, "motivo": motivo} for n, si, motivo in risposte]}}

    def accetta_controproposta(self, club):
        self.finestra()
        sg.accetta_controproposta(self.lega, self.u, int(club))
        self.notizia(f"Scambio fatto con {self.nome(int(club))} (controproposta).", "utente")

    def rifiuta_controproposta(self, club):
        f = self.finestra()
        if f.contro.pop(int(club), None) is None:
            raise ValueError("Nessuna controproposta aperta con questo club")

    def accetta_proposta(self, indice):
        self.finestra()
        p = sg.accetta_proposta(self.lega, self.u, int(indice))
        self.notizia(f"Accetti la proposta di {self.nome(p['club'])}.", "utente")

    def rifiuta_proposta(self, club):
        """Si rifiuta per club (ognuno ne ha al massimo una aperta), non per posto nell'elenco: un secondo tocco non
        manda via la proposta dopo."""
        f = self.finestra()
        p = next((p for p in f.ricevute if p["club"] == int(club)), None)
        if p is None:
            raise ValueError("Questa proposta non c'è più")
        f.ricevute.remove(p)

    def chiudi_finestra(self):
        L = self.lega
        f = L.stagione.finestra
        fatti = [e for e in f.esiti if e["accettato"]] if f is not None else []
        sg.chiudi_finestra(L)
        return fatti

    def chiudi_scambi(self):
        self.in_fase("scambi")
        self.chiudi_finestra()
        sg.apri_mercato(self.lega)
        self.fase = "svincolati"

    # ------------------------------------------------------------ svincolati e completamento

    def notizia_tetto(self, prima):
        """LEG235: di quanto sono saliti il tetto e lo stipendio minimo quest'estate."""
        tetto = self.lega.contesto.tetto
        minimo = f"o stipendio minimo è {ct.in_crediti(ct.minimo(tetto))}"
        if math.isinf(tetto):
            self.notizia(f"L{minimo}.", "lega")
            return
        self.notizia(f"Il tetto ingaggi sale a {ct.in_crediti(tetto)} (+{cifra(tetto - prima)}, cioè "
                     f"+{cifra(round(100 * (tetto / prima - 1), 1))}%) e l{minimo}.", "lega")

    def offri(self, id, stipendio, anni=None, variazione=None, ultima=None):
        """stipendio: quello della prima stagione, poi cambia ogni anno di «variazione» (LEG236). ultima: chi decide
        l'ultima stagione (LEG281). D'estate l'offerta vale finché non la ritiri o il mercato finisce, e il giocatore
        risponde alla fine di ogni giornata (LEG207); in stagione (DEC54) risponde subito."""
        if self.fase in FASI_STAGIONE:
            self.mercato_stagione()
        else:
            self.in_fase("svincolati")
        stipendio = vs.numero_scritto(stipendio, "Stipendio non valido")
        try:
            anni = None if anni in (None, "") else int(anni)
        except (TypeError, ValueError):
            raise ValueError("Durata non valida") from None
        variazione, ultima = leggi_variazione(variazione), ultima or ""
        if self.fase not in FASI_STAGIONE:
            sg.offri(self.lega, self.u, id, stipendio, anni, variazione, ultima)
            return None
        g, prime = self.lega.giocatori[id], sg.prime_firme_attese(self.lega)
        firmato = sg.firma_in_stagione(self.lega, self.u, id, stipendio, anni, variazione, ultima)
        if firmato:
            self.notizia(f"{g.nome} firma per te: {vs.testo_contratto(g.contratto)}.", "utente")
            if prime:
                self.notizie_prime_firme()
        return {"risposta_offerta": {"firmato": firmato, "nome": g.nome, "altre": firmato and prime,
                                     "motivo": "Firma subito." if firmato else
                                     "Chiede di più: ogni offerta rifiutata lo rende un po' più esigente."}}

    def ritira_offerta(self, id):
        self.in_fase("svincolati")
        for scelte in (self.u.durate, self.u.forme, self.u.ultime):
            scelte.pop(id, None)
        if self.u.offerte.pop(id, None) is None:
            raise ValueError("Nessuna offerta per questo giocatore")

    def senza_fogli(self):
        """LEG285: il mercato va avanti solo quando l'utente ha risposto alle offerte che può pareggiare."""
        m = sg.mercato(self.lega)
        if m.fogli:
            nomi = " e ".join(self.lega.giocatori[x.id].nome for x in m.fogli)
            raise ValueError(f"Prima decidi se pareggiare l'offerta per {nomi}")
        return m

    def giornata_mercato(self):
        """LEG207: una giornata del mercato degli svincolati; l'ultima lo chiude."""
        self.in_fase("svincolati")
        self.senza_fogli()
        self.avanza_mercato(1)

    def chiudi_mercato(self):
        """LEG207: tutte le giornate che restano, con le offerte di adesso; si ferma se c'è un'offerta da pareggiare
        (LEG285)."""
        self.in_fase("svincolati")
        self.senza_fogli()
        self.avanza_mercato(mc.GIORNI_MERCATO)

    def avanza_mercato(self, giornate):
        L = self.lega
        offerte, m = dict(self.u.offerte), sg.mercato(L)
        prima = m.risposte
        while giornate and not m.finito and not m.fogli:
            sg.giornata_mercato(L)
            m = L.stagione.mercato
            giornate -= 1
        self.notizie_offerte(offerte, prima)
        for x in m.fogli:   # LEG285
            g = L.giocatori[x.id]
            self.notizia(f"{g.nome} ha scelto l'offerta di {self.nome(x.offerta.numero)}, "
                         f"{vs.testo_contratto(x.contratto)}: la puoi pareggiare.", "utente")
        self.fine_mercato()

    def fine_mercato(self):
        m = sg.mercato(self.lega)
        if m.finito and not m.fogli:
            sg.esegui(self.lega, "svincolati")
            self.fase = "completamento"

    def pareggia(self, id, si=True):
        """LEG285: l'utente pareggia l'offerta che il suo restricted ha scelto, o lo lascia andare; dopo l'ultima giornata il
        mercato si chiude quando ha risposto a tutte."""
        self.in_fase("svincolati")
        g = self.lega.giocatori[id]
        sg.rispondi_foglio(self.lega, id, bool(si))
        self.notizia(f"Pareggi l'offerta: {g.nome} resta, {vs.testo_contratto(g.contratto)}." if si else
                     f"Lasci andare {g.nome}: firma con {self.nome(g.squadra)}.", "utente")
        self.fine_mercato()

    def notizie_offerte(self, offerte, prima=None):
        """LEG208: le risposte a chi l'utente aveva fatto un'offerta: firma, sceglie un altro club, aspetta. prima: le
        risposte della giornata precedente; quelle uguali non si ripetono."""
        gia = {gid: vs.testo_svincolato(self, "", r) for gid, r in (prima or {}).items()}
        L, u = self.lega, self.u
        m = L.stagione.mercato
        risposte, in_sospeso = m.risposte, {x.id for x in m.fogli}
        pareggiate = {gid for _, gid, chi, _, fatto in m.pareggi if fatto and chi == u.numero}   # LEG285
        for gid in offerte:
            g = L.giocatori[gid]
            if gid in in_sospeso:
                continue
            if gid in pareggiate:
                self.notizia(f"{g.nome} aveva scelto la tua offerta, ma {self.nome(g.squadra)} l'ha pareggiata e lo tiene.",
                             "utente")
            elif g.squadra == u.numero:
                self.notizia(f"{g.nome} firma per te: {vs.testo_contratto(g.contratto)}.", "utente")
            elif g.squadra is not None:
                self.notizia(f"{g.nome} sceglie {self.nome(g.squadra)}.", "utente")
            elif gid not in risposte:
                self.notizia(f"{g.nome} resta svincolato.", "utente")
            elif vs.testo_svincolato(self, "", risposte[gid]) != gia.get(gid):
                self.notizia(vs.testo_svincolato(self, g.nome, risposte[gid]), "utente")

    def firma_minimo(self, id):
        self.in_fase("completamento")
        g = self.lega.giocatori[id]
        sg.firma_minimo(self.lega, self.u, id)
        self.notizia(f"{g.nome} firma per una stagione al minimo.", "utente")

    def firma_giovane(self, id):
        """LEG253: uno svincolato fino a 23 anni in un posto per i giovani, a rose fatte o in stagione."""
        if self.fase in FASI_STAGIONE:
            self.mercato_stagione()
        else:
            self.in_fase("completamento")
        g = self.lega.giocatori[id]
        sg.firma_giovane(self.lega, self.u, id)
        self.notizia(f"{g.nome} occupa un posto per i giovani: cresce nella squadra di sviluppo.", "utente")

    def promuovi(self, id):
        """LEG253: un tuo giovane passa in rosa al minimo, fino ai playoff."""
        self.in_fase("completamento", *(x for x in FASI_STAGIONE if x != "playoff"))
        g = self.lega.giocatori[id]
        sg.promuovi(self.lega, self.u, id)
        self.notizia(f"{g.nome} passa dalla squadra di sviluppo alla rosa, al minimo.", "utente")

    def completa_minimi(self):
        self.in_fase("completamento")
        arrivati = sg.completa_utente(self.lega, self.u)
        if arrivati:
            self.notizia("Completano la rosa al minimo: " + ", ".join(g.nome for g in arrivati) + ".", "utente")

    def inizia_stagione(self):
        self.in_fase("completamento")
        L, u = self.lega, self.u
        if len(u.rosa) > u.posti:
            n = len(u.rosa) - u.posti
            raise ValueError(f"La rosa ha {len(u.rosa)} giocatori: tagliane {n}")
        prima = {g.id for g in u.rosa}
        sg.esegui(L, "completamento")
        arrivati = [g.nome for g in u.rosa if g.id not in prima]
        if arrivati:
            self.notizia("Completano la rosa al minimo: " + ", ".join(arrivati) + ".", "utente")
        self.inizia()

    # ------------------------------------------------------------ letture

    def contratto(self, x):
        k = x.contratto if x is not None else None
        return {"stipendio": k.stipendio, "anni": k.anni} if k is not None else None

    def persona(self, x, stipendio):
        """Tecnico o persona dello staff dell'utente nello stato; nell'estate, se il contratto è scaduto, lo
        stipendio del rinnovo."""
        d = {"id": x.id, "nome": x.nome, "contratto": self.contratto(x), "scaduto": sg.in_corso(x) is None}
        if d["scaduto"] and self.fase == "tecnico":
            d["rinnovo"] = round(stipendio, 2)
            d["rifiuta"] = x is self.u.tecnico and sg.rifiuta_rinnovo(self.u)   # LEG196
        return d

    def club(self, s):
        return {"numero": s.numero, "nome": s.nome, "colori": self.colori[s.numero],
                "sigla": self.sigle.get(s.numero) or sigla(s.nome)}

    def stato_conti(self):
        """DEC107: per l'Ufficio: la cassa attesa alla chiusura, se i conti sono in rosso e se il mercato è bloccato."""
        p = sg.previsione(self.lega, self.u)
        return {"attesa": p["attesa"] if p is not None else None, "aperta": p is not None and p["aperta"],
                "rosso": self.u.cassa < 0, "mercato_fermo": self.u.mercato_fermo}

    def notizia_conti(self):
        """LEG240, LEG242: il bilancio appena chiuso, e chi altro è finito in rosso."""
        L, u = self.lega, self.u
        if not u.conti or u.conti[-1]["stagione"] != L.stagione.numero:
            return
        x = vs.righe_conti(u.conti[-1])
        self.notizia(f"Bilancio della stagione {L.stagione.numero}: guadagni {cifra(sum(y for _, y in x['guadagni']))}, spese "
                     f"{cifra(sum(y for _, y in x['spese']))}, in cassa {cifra(u.cassa)}."
                     + (f" Sei in rosso: {self.testo_penalita()}." if u.cassa < 0 else ""), "utente")
        altri = [s.nome for s in L.squadre if s.cassa < 0 and s is not u]
        if altri:
            self.notizia(f"Conti in rosso: {', '.join(altri)}.", "lega")

    def testo_penalita(self):
        """LEG242: che cosa succede a chi chiude in rosso, con la regola di oggi."""
        testi = {bl.LEGGERE: "paghi gli interessi e la proprietà si fida meno di te",
                 bl.NORMALI: "paghi gli interessi, la proprietà si fida meno di te e il mercato è bloccato finché la cassa "
                             "non torna sopra zero",
                 bl.SEVERE: "paghi gli interessi, la proprietà si fida meno di te, il mercato è bloccato e la tua prima scelta "
                            "di quest'estate va in fondo al giro, se è ancora tua"}
        return testi[self.lega.regole.conti]

    def stato(self):
        """Lo stato per l'Ufficio e la testata: sempre fase, stagione, club (e tutti i club della lega), fiducia,
        obiettivo, tetto e tassa, monte, cassa, tecnico, staff, allenamento, ultime notizie; il resto dipende dalla
        fase."""
        L, u = self.lega, self.u
        st = L.stagione
        modo = L.regole.tetto
        esito = {
            "fase": self.fase, "nome_fase": self.nome_fase(), "stagione": self.stagione, "coppa": self.formato.coppa,
            "gironi": sg.gironi(L), "giri": L.regole.giri_annuali,
            "protezioni_vietate": draft.protezioni_vietate(L.regole.lotteria, len(L.squadre),
                                                           self.formato.qualificate, self.formato.con_play_in,
                                                           self.formato.quanti),
            "club": self.club(u), "club_lega": [self.club(s) for s in L.squadre],
            "fiducia": 0 if self.fase == "esonerato" else round(u.direttore.fiducia),   # lì c'è già il dirigente dopo
            "obiettivo": list(u.direttore.obiettivo), "stagioni_elenchi": vs.stagioni_elenchi(self),   # DEC124
            "tetto": round(L.contesto.tetto, 2) if L.contesto.tetto != float("inf") else None,
            "soglia_tassa": (round(ct.soglia_tassa(modo, L.contesto.tetto), 2)
                             if ct.soglia_tassa(modo, L.contesto.tetto) != float("inf") else None),
            "stipendio_minimo": ct.minimo(L.contesto.tetto),   # LEG235: quello di quest'anno
            "monte": round(u.monte(), 2), "cassa": round(u.cassa, 2), "disponibile": round(cs.disponibile(u), 2),
            "tecnico": (self.persona(u.tecnico, tc.stipendio(u.tecnico, L.contesto.media_tecnici, L.regole.cassa))
                        if u.tecnico is not None else None),
            "staff": {r: self.persona(p, sf.stipendio(p, L.regole.cassa)) for r, p in u.staff.items()},
            "allenamento": {"intensita": u.intensita, "piani": [{"id": gid, "nome": L.giocatori[gid].nome,
                                                                 "tipo": p.tipo} for gid, p in u.piani.items()]},
            "incarichi": sg.da_osservare(L, u), "rapporti": len(u.rapporti), "rosa": len(u.rosa), "rosa_massima": u.posti,
            "posto_infortunio": u.limiti.infortuni and u.posto_infortunio,
            "giovani": [vs.giovane(self, g, vs.statistiche(self)) for g in u.giovani], "posti_giovani": u.limiti.due_vie,
            "tagli_pieni": u.limiti.tagli_pieni, "medio": vs.medio(self), "ruoli": {r: u.conta(r) for r in c.RUOLI},
            "notizie": self.notizie[-NOTIZIE_STATO:][::-1], "matricole": sorted(vs.matricole(self)),   # DEC153
            "umore": vs.umore_squadra(self), "spogliatoio": vs.spogliatoio(self),
            "presidenza": vs.presidenza(self), "conti": self.stato_conti(),
        }
        if st is not None and self.fase in FASI_STAGIONE:
            esito.update({"giornata": st.giornata, "giornate": len(st.calendario), "morale": round(u.morale, 1),
                          "priorita": u.priorita, "importanza": vs.importanza_prossima(self), "sfida": vs.sfida(self),
                          "rotazione": vs.rotazione_breve(self), "schemi": vs.schemi_breve(self),
                          "contromosse": vs.contromosse_breve(self),
                          "mandato": dataclasses.asdict(u.mandato) if u.mandato is not None else None,
                          "posizione": st.provvisoria.get(self.numero), "puo_parlare": self.puo_parlare(),
                          "esperti": vs.posto_esperti(self),
                          "record": vs.record_club(self)})
        if self.fase in ("tecnico_iniziale", "staff_iniziale", "draft_iniziale", "draft"):
            esito["draft"] = self.stato_draft()
        esito["con_coppa"] = L.regole.coppa
        if self.fase == "final_eight":
            t = st.tabellone_final_eight or cal.apri_final_eight(sg.ordine_coppa(L))   # lettura: non lo salva
            esito["final_eight"] = {"turno": t.turno[0].turno, "in_gara": gioca_ancora(t.turno, self.numero)}
        if self.fase in ("final_eight", "meta"):
            esito["all_star"] = vs.all_star_breve(self)   # DEC76
        if self.fase == "playoff":
            esito["playoff"] = self.situazione_playoff()
        if self.fase in ("fine_stagione", "esonerato", "fine_carriera"):
            # chi ha accettato un altro posto dopo un esonero vede ancora la stagione con il club di prima, con il suo nome;
            # la fiducia era finita a zero, non a quella del dirigente arrivato dopo
            esito["riepilogo"] = self.riepilogo and {**self.riepilogo, "club": self.storia[-1]["utente"]["club"],
                                                     **({"fiducia": 0} if self.riepilogo.get("esonerato") else {})}
        if self.fase == "esonerato":
            esito["club_offerti"] = [self.club(L.per_numero[k]) for k in st.club_offerti]
        if self.fase == "meta":
            esito["cambio_tecnico"] = self.cambio_meta != self.stagione
        if self.fase == "rinnovi":   # DEC53: con quello che costa tenerli o rifirmarli e la prossima stagione
            esito.update(vs.rinnovi(self))
        if self.fase in FASI_ANTICIPATO:   # DEC53: chi si può rinnovare in anticipo, per l'avviso dell'Ufficio
            esito["anticipati"] = vs.anticipati(self)
        if self.fase == "firme_draft":   # DEC100
            esito["firme_draft"] = vs.firme_draft(self)
        if self.fase == "lotteria" or (self.fase in ("provini", "draft") and st.estratte):
            esito["lotteria"] = [self.nome(k) for k in st.estratte]
        if self.fase in FASI_SCAMBI and st.finestra is not None:
            f = st.finestra
            # LEG296: con il numero vero delle scelte di quest'anno e i giovani che non hanno ancora firmato
            q = sg.quadro_lettura(L) if self.fase in FASI_DOPO_LOTTERIA and (f.ricevute or f.contro) else None
            esito["scambi"] = {"ricevute": [{**self.proposta(p["club"], p["cede_u"], p["cede_s"], q),
                                             "scade": (min(p["giornata"] + sc.RICEVUTE_GIORNATE, sg.scadenza(L))
                                                       if f.meta and p.get("giornata") is not None
                                                       and p["giornata"] < sg.scadenza(L) else None)}
                                            for p in f.ricevute],
                               "controproposte": [self.proposta(k, *v, q) for k, v in f.contro.items()],
                               "fatte": dict(f.proposte), "rifiuti": dict(f.rifiuti), "rialzo": sc.RIALZO,
                               "stagione": f.meta, "fino_giornata": sg.scadenza(L) if f.meta else None,
                               "draft": self.fase in FASI_DOPO_LOTTERIA,   # LEG296
                               "dopo_meta": bool(f.meta and sg.scade_dopo(L)),
                               "massimi": {"giocatori": sc.MASSIMO_PER_PARTE, "scelte": sc.MASSIMO_SCELTE}}
        if self.fase in FASI_STAGIONE and st is not None and st.calendario:   # DEC54: svincolati in stagione
            esito["mercato_stagione"] = {"aperto": sg.svincolati_aperti(L), "scegli_prima": sg.prime_firme_attese(L),
                                         "fino_giornata": len(st.calendario) - mc.MANCANO_FIRME}
        if L.contesto.nuove_squadre:   # DEC94: quante ne entrano la prossima estate
            esito["squadre_in_arrivo"] = L.contesto.nuove_squadre
        if st is not None and st.summer is not None:   # DEC87
            esito["summer"] = vs.summer_breve(self)
        if self.fase == "svincolati":
            esito["mercato"] = vs.giornate_mercato(self)
            esito["invitati_summer"] = vs.invitati_summer(self)
            esito["offerte"] = dict(u.offerte)
            esito["trattative"] = [vs.offerta_fatta(self, L.giocatori[gid]) for gid in u.offerte
                                   if not vs.in_sospeso(self, gid)]
            esito["tuoi_scaduti"] = vs.tuoi_scaduti(self)   # DEC53
        if self.fase == "completamento":
            esito["mancanti"] = {r: max(0, c.MINIMI[r] - u.conta(r)) for r in c.RUOLI}
        return esito

    def situazione_playoff(self):
        """Dove sta l'utente nei playoff: il play-in da giocare, la sua serie (aperta, o vinta in attesa del turno
        dopo, o persa), l'attesa della fine del play-in per chi è già dentro, o fuori."""
        st = self.lega.stagione
        liberi = sg.scelta_avversario(self.lega)
        if liberi:                      # LEG258: tocca all'utente scegliere l'avversario
            return {"scegli": [vs.avversario_possibile(self, k) for k in liberi]}
        mia = self.serie_utente()
        if mia == "play_in":
            return {"play_in": True}
        if mia == "torneo":             # LEG261
            turno, casa, ospite = self.gara_torneo()
            return {"torneo": {"turno": turno, "in_casa": casa == self.numero, "avversario": None if casa is None else
                               self.nome(ospite if casa == self.numero else casa)}}
        t = st.tabellone_playoff
        if mia is None and t is not None:
            giocate = [s for turno in t.turni for s in turno if self.numero in (s.alta, s.bassa)]
            mia = giocate[-1] if giocate else None
        if mia is None:
            attesa = t is None and sg.ai_playoff_diretta(self.lega, self.numero)
            scelta = st.torneo.scelte.index(self.numero) + 1 if (
                st.torneo is not None and self.numero in st.torneo.scelte) else None
            if attesa:
                return {"attesa": True}
            poi = self.lega.regole.lotteria == draft.TORNEO and st.torneo is None and not sg.playoff_finiti(self.lega)
            return {"fuori": True, **({"scelta_vinta": scelta} if scelta else {}), **({"torneo_poi": True} if poi else {})}
        vinte = mia.vittorie(self.numero)
        return {"turno": mia.turno, "vinte": vinte, "perse": len(mia.gare) - vinte, "finita": mia.vincente is not None,
                "fuori": mia.vincente not in (None, self.numero),
                "avversario": self.nome(mia.bassa if mia.alta == self.numero else mia.alta)}

    def puo_osservare(self, g):
        """Se ora l'utente può dare l'incarico di osservare g (LEG081): prima del draft iniziale solo il bacino."""
        L = self.lega
        if g.ritirato or g.squadra == self.numero:
            return False
        if not lg.creata(L):
            return (self.fase == "draft_iniziale" and L.inizio.get("draft") is None
                    and g.id in {x.id for x in L.inizio["bacino"]})
        return self.fase not in ("fine_carriera", "esonerato")

    def azioni_giocatore(self, g):
        """Le azioni dell'utente su un giocatore nella fase di oggi, per la scheda."""
        u = self.u
        if g.squadra == self.numero:
            azioni = []
            if g in u.giovani:   # LEG253
                if self.fase == "completamento" or (self.fase in FASI_STAGIONE and self.fase != "playoff"):
                    azioni.append("promuovi")
                if self.fase == "completamento" or sg.svincolati_aperti(self.lega):
                    azioni.append("taglia")
                return azioni
            if self.fase in FASI_STAGIONE:
                azioni += ["piano", "togli_piano"] if g.id in u.piani else ["piano"]
            if g.contratto is None:   # scelto nel draft di quest'estate: firma o rinuncia a draft finito (LEG234)
                return azioni
            if self.fase in FASI_TAGLI or (self.fase in FASI_STAGIONE and sg.svincolati_aperti(self.lega)):
                azioni.append("taglia")
            if self.fase in FASI_ANTICIPATO:
                azioni.append("rinnova_anticipato")
            return azioni
        azioni = []
        d = vs.draft_in_corso(self)
        if d is not None and self.tocca_utente(d) and g.squadra is None and not g.ritirato:
            azioni.append("scegli")
        if self.puo_osservare(g):
            azioni.append("osserva")
        # solo gli svincolati: un giovane del prossimo draft non ha un club, ma non si può firmare
        if (vs.mercato_aperto(self) and vs.senza_club(self, g) == "svincolato" and not cb.ha_tagliato(u, g)
                and not vs.in_sospeso(self, g.id)):
            azioni.append("firma_minimo" if self.fase == "completamento" else "offri")
            x = vs.posto_giovane(self, g)
            if x is not None and x["motivo"] is None:
                azioni.append("firma_giovane")
        return azioni

    def azioni_tecnico(self, t):
        """Le azioni dell'utente su un tecnico nella fase di oggi, per la scheda: sceglierlo, se è libero."""
        if t not in tc.liberi(self.lega.tecnici):
            return []
        cambio = self.fase == "meta" and self.cambio_meta != self.stagione
        return ["scegli"] if self.fase in ("tecnico_iniziale", "tecnico") or cambio else []

    def proposta(self, numero, cede_u, cede_s, q=None):
        """Una proposta di scambio nello stato: il club e gli elementi (giocatori, scelte, crediti) delle due parti."""
        return {"club": self.club(self.lega.per_numero[numero]), "dai": [vs.elemento(self, x, q) for x in cede_u],
                "ricevi": [vs.elemento(self, x, q) for x in cede_s]}

    def stato_draft(self):
        L = self.lega
        d = L.inizio.get("draft") if self.fase != "draft" else L.stagione.draft
        if d is None:
            return {"avviato": False}
        ultime = [{"numero": n, "giro": giro, "club": self.nome(chi),
                   "giocatore": L.giocatori[gid].nome if gid else None}
                  for n, (giro, _, chi, gid) in enumerate(d.fatte, start=1)][-ULTIME_SCELTE:]
        turno = d.turno
        u = self.u
        esito = {"avviato": True, "scelta": d.indice + 1, "totale": len(d.turni), "finito": d.finito,
                 "giro": turno[0] if turno else None, "club": self.nome(turno[2]) if turno else None,
                 "tocca_a_te": self.tocca_utente(d), "ultime": ultime,
                 "mie": [k for k, x in enumerate(d.turni, start=1) if x[2] == self.numero and k > d.indice]}
        if esito["tocca_a_te"]:
            esito["ruoli_ammessi"] = draft.ruoli_ammessi(u, draft.posti(d, u))
        if self.fase == "draft" and L.stagione.finestra is not None:   # LEG296: la scelta di turno, se si può scambiare
            for k, giro, origine, chi in draft.normali(d):
                if k == d.indice + 1:
                    esito["in_vendita"] = {"id": cb.Scelta(origine, giro, L.stagione.anno_draft).id, "club": chi}
        return esito

    def tecnici_liberi(self):
        """I tecnici liberi con lo stipendio e se la cassa li paga (per scegliere)."""
        L, u = self.lega, self.u
        media, par = L.contesto.media_tecnici, L.regole.cassa
        vecchio = sg.in_corso(u.tecnico)
        return [{"id": t.id, "nome": t.nome, "indice": t.indice, "fascia": t.fascia,
                 "stipendio": tc.stipendio(t, media, par),
                 "pagabile": cs.puo_sostituire(u, vecchio, tc.stipendio(t, media, par))}
                for t in sorted(tc.liberi(L.tecnici), key=lambda t: (-t.indice, t.id))]

    def staff_liberi(self):
        L, u = self.lega, self.u
        par = L.regole.cassa
        return [{**vs.persona(p), "stipendio": sf.stipendio(p, par),
                 "pagabile": cs.puo_sostituire(u, sg.in_corso(u.staff.get(p.ruolo)), sf.stipendio(p, par))}
                for ruolo in sf.RUOLI for p in sorted(L.staff.liberi(ruolo), key=lambda p: (-p.indice, p.id))]

    def info(self):
        """Le informazioni del salvataggio per la copertina."""
        u = self.u
        return {"club": u.nome, "colori": self.colori[u.numero], "stagione": self.stagione, "fase": self.nome_fase()}

    # ------------------------------------------------------------ azioni: movimenti e notizie

    def azione(self, metodo, argomenti):
        """Un'azione dell'utente, con i movimenti della lega e le notizie di infortuni e squalifiche che ha
        prodotto. Restituisce le risposte del comando."""
        L = self.lega
        fase, stagione, st = self.fase, self.stagione, L.stagione
        prima = self.fotografia()
        conti = (len(st.infortuni), len(st.squalifiche)) if st is not None else (0, 0)
        posto = self.u.posto_infortunio
        numero, rivali, ex = self.numero, self.livelli_rivali(), len(st.ex_in_campo) if st is not None else 0
        self.trofei = []
        extra = metodo(**argomenti) or {}
        if self.trofei:
            extra = {**extra, "trofei": self.trofei}
        if self.numero == numero and self.u.limiti.infortuni and self.u.posto_infortunio and not posto:   # LEG254
            self.notizia(f"Un infortunio lungo: fino a fine stagione puoi avere {self.u.posti} giocatori in rosa.", "utente")
        nuovi = self.registra_movimenti(prima, fase, stagione)
        if st is not None:
            self.notizie_salute(st, *conti)
            self.notizie_ex(st, ex)
        if self.numero == numero:
            self.notizie_rivali(rivali)
        self.notizie_movimenti(nuovi, fase == "svincolati")
        mg.sistema(L, self.maglie)   # DEC110
        return extra

    def fotografia(self):
        """Club, contratto (con stipendio e durata) e ritiro di ogni giocatore, prima di un'azione. Chi non ha club, né
        contratto, e non si è ritirato (la riserva e gli svincolati, la gran parte) c'è solo come None."""
        return {g.id: (g.squadra, g.contratto, g.contratto.stipendio if g.contratto else None,
                       g.contratto.durata if g.contratto else None, g.ritirato)
                if g.squadra is not None or g.contratto is not None or g.ritirato else None
                for g in self.lega.giocatori.values()}

    def registra_movimenti(self, prima, fase, stagione):
        """I movimenti dell'ultima azione, dal confronto con la fotografia di prima: draft, firma, rinnovo, scambio,
        taglio, rinuncia (LEG234, LEG251), scadenza, ritiro. Restituisce i nuovi."""
        L = self.lega
        nuovi = []
        for gid, x in prima.items():
            g = L.giocatori[gid]
            if x is None and g.squadra is None and not g.ritirato:
                continue
            da, k, stipendio, durata, ritirato = x or (None, None, None, None, False)
            a, nuovo = g.squadra, g.contratto
            if k is None and nuovo is not None and da is not None and da == a:
                self.contratto_della_scelta(gid, nuovo)   # le scelte del draft firmano a draft finito
                continue
            if g.ritirato and not ritirato:
                if da is None and not g.stagioni_in_rosa:
                    continue
                tipo, x = "ritiro", k
            elif da is not None and a is not None and da != a and k is not None and nuovo is not k \
                    and fase in FASI_FIRME:   # tagliato da un club e firmato da un altro nella stessa azione
                nuovi.append((stagione, fase, "taglio", gid, da, None, round(stipendio, 2), k.anni))
                da, tipo, x = None, "giovane" if nuovo.giovane else "firma", nuovo
            elif da is not None and a is not None and da != a:
                tipo, x = "espansione" if fase == "espansione" else "scambio", nuovo
            elif a is not None and nuovo is not None and nuovo.giovane and nuovo is not k:   # LEG253
                tipo, x = "giovane", nuovo
            elif da is not None and da == a and k is not None and k.giovane and nuovo is not None and nuovo is not k:
                tipo, x = "promozione", nuovo
            elif da is None and a is not None:
                tipo, x = ("draft" if fase in vs.FASI_DRAFT else "firma"), nuovo
            elif da is not None and a is None and k is None and L.stagione is not None and gid in L.stagione.rinunce:
                tipo, x = "rinuncia", None
            elif da is not None and a is None:
                tipo, x = ("scadenza" if g.ex_squadra == da or (k is not None and k.anni <= 0) else "taglio"), k
            elif a is not None and nuovo is not None and (nuovo is not k or nuovo.durata != durata):
                tipo, x = "rinnovo", nuovo   # lo stesso contratto con un altro stipendio è solo passato alla stagione dopo
            else:
                continue
            stipendio, anni = (vs.parte_nuova(x) if tipo == "rinnovo" else (x.stipendio, x.anni)) if x is not None else (None, None)
            nuovi.append((stagione, fase, tipo, gid, da, a, None if stipendio is None else round(stipendio, 2), anni))
        d = vs.draft_in_corso(self)
        if d is not None:
            ordine = {x[3]: i for i, x in enumerate(d.fatte)}
            nuovi.sort(key=lambda m: ordine.get(m[3], -1))
        self.movimenti += nuovi
        del self.movimenti[:-MOVIMENTI_TENUTI]
        return nuovi

    def contratto_della_scelta(self, gid, k):
        """Stipendio e durata nel movimento del draft di chi ha firmato dopo la scelta, e in quelli degli scambi fatti prima
        della firma (LEG296)."""
        for i in range(len(self.movimenti) - 1, -1, -1):
            m = self.movimenti[i]
            if m[3] == gid:
                if m[2] not in ("draft", "scambio") or m[6] is not None:
                    return
                self.movimenti[i] = m[:6] + (round(k.stipendio, 2), k.anni)
                if m[2] == "draft":
                    return

    def notizie_salute(self, st, infortuni, squalifiche):
        """Infortuni e squalifiche dei giocatori dell'utente nell'ultima azione."""
        if st is not self.lega.stagione:
            return
        L, n = self.lega, self.numero
        for x in st.infortuni[infortuni:]:
            g = L.giocatori[x[2]]
            basso, alto = g.salute.stima
            if x[1] == n and alto >= PARTITE_NOTIZIA:
                stima = f"{alto} partite" if basso == alto else f"da {basso} a {alto} partite"
                self.notizia(f"Infortunio a {g.nome}: {x[6] or x[5]}, fuori {stima} secondo il medico.", "utente")
        for _, squadra, gid, giornate in st.squalifiche[squalifiche:]:
            if squadra == n:
                self.notizia(f"{L.giocatori[gid].nome} è squalificato per {giornate} "
                             f"{'giornata' if giornate == 1 else 'giornate'}.", "utente")

    def livelli_rivali(self):
        """DEC114: gli altri club con cui c'è rivalità, con il livello."""
        L = self.lega
        return {s.numero: x for s in L.squadre if s.numero != self.numero
                and (x := rv.livello(L.rivali, self.numero, s.numero))}

    def notizie_rivali(self, prima):
        """DEC114: le rivalità nate o cresciute con l'ultima azione; quando comincia la carriera, i rivali di sempre."""
        ora = self.livelli_rivali()
        if not prima and self.stagione == 1 and ora:
            self.notizia("I tuoi rivali di sempre: " + ", ".join(self.nome(k) for k in ora) + ".", "utente")
            return
        for k, x in ora.items():
            if x > prima.get(k, 0):
                self.notizia(f"Tra {self.nome(self.numero)} e {self.nome(k)} "
                             + ("è rivalità accesa." if x == 2 else "adesso c'è rivalità."), "utente")

    def notizie_ex(self, st, da):
        """DEC114: gli ex nelle gare dell'utente: la prima volta in stagione, poi solo se segnano tanto."""
        visti = {(i, altro) for _, _, i, altro, _, _ in st.ex_in_campo[:da]}
        for casa, _, i, altro, come, punti in st.ex_in_campo[da:]:
            nome, prima = self.lega.giocatori[i].nome, (i, altro) not in visti
            visti.add((i, altro))
            quanti = "un punto" if punti == 1 else f"{punti} punti"
            if altro != self.numero:
                if prima:
                    self.notizia(f"{nome} ritrova {self.nome(altro)}, la sua ex squadra: {quanti}.", "utente")
            elif prima and come == rv.PARTITO:
                self.notizia(f"{nome} ti ritrova da ex" + (", tra i fischi del tuo pubblico" if casa == self.numero else "")
                             + f": {quanti}.", "utente")
            elif prima:
                self.notizia(f"{nome} ti ritrova da ex e vuole dimostrare qualcosa: {quanti}.", "utente")
            elif punti >= PUNTI_EX:
                self.notizia(f"L'ex colpisce ancora: {nome} segna {quanti} contro di te.", "utente")

    def notizie_movimenti(self, nuovi, firme):
        """Ritiri dei giocatori dell'utente e dei più forti della lega; con firme, i contratti più ricchi del mercato
        degli svincolati per i club del computer."""
        L, n = self.lega, self.numero
        for _, _, tipo, gid, da, _, _, _ in nuovi:
            g = L.giocatori[gid]
            if tipo == "ritiro" and da == n:
                self.notizia(f"{g.nome} si ritira a {g.eta} anni.", "utente")
            elif tipo == "ritiro" and g.fascia in FASCE_NOTIZIA:
                self.notizia(f"Si ritira {g.nome}" + (f" ({self.nome(da)})" if da is not None else "")
                             + f", {g.eta} anni.", "lega")
        if firme:
            ricche = sorted((m for m in nuovi if m[2] == "firma" and m[5] != n),
                            key=lambda m: (-(m[6] or 0.0), m[3]))[:FIRME_NOTIZIA]
            for _, _, _, gid, _, a, stipendio, anni in ricche:
                self.notizia(f"Mercato: {L.giocatori[gid].nome} firma con {self.nome(a)}, "
                             f"{ct.in_stagioni(anni)} a {ct.in_crediti(stipendio)}.", "mercato")

    # ------------------------------------------------------------ salvataggio

    def __getstate__(self):
        stato = dict(self.__dict__)
        stato.pop("fondo", None)
        stato.pop("trofei", None)
        stato["lega"] = dataclasses.replace(self.lega, dati=None)
        return stato

    def __setstate__(self, stato):
        self.__dict__.update(stato)
        self.trofei = []
        if SESSIONE.dati is None:
            raise ValueError("Dati del gioco non caricati")
        # salvataggi di prima dei giocatori inventati (DEC37): Regole è congelata, il campo si aggiunge nel __dict__
        self.lega.__dict__.setdefault("inventati", None)
        self.lega.regole.__dict__.setdefault("inventati", False)
        self.lega.regole.__dict__.setdefault("oggi", False)     # salvataggi di prima di DEC62
        self.lega.regole.__dict__.setdefault("nba", False)      # salvataggi di prima di DEC140
        self.__dict__.setdefault("sigle", {})
        # salvataggi di prima dei formati della lotteria (DEC56): vero vale moderna, falso nessuna
        self.lega.regole.__dict__["lotteria"] = draft.modo_lotteria(self.lega.regole.lotteria)
        self.lega.__dict__.setdefault("leva", None)             # salvataggi di prima di DEC95
        self.lega.dati = inv.dati_carriera(SESSIONE.dati, self.lega.inventati, self.lega.leva)
        cx = self.lega.contesto
        if "con_summer" not in cx.__dict__:   # DEC86: il passo della Summer League sta prima degli scambi estivi
            cx.con_summer = True
            cx.passo += cx.passo > PASSI_PRIMA.index("summer_league")
        if "con_riunioni" not in cx.__dict__:   # DEC93, DEC94: due passi in più, si riparte da quello con lo stesso nome
            cx.con_riunioni, cx.riforme = True, {}
            cx.passo = sg.NOMI_PASSI.index(PASSI_PRIMA[cx.passo])
            self.lega.riunioni = []
        for r in self.lega.riunioni:   # DEC98: nelle riunioni di prima si sa solo chi vota che cosa
            for nome in ("colloqui", "impegni"):
                r.__dict__.setdefault(nome, {})
            for p in r.proposte:
                if "giudizi" not in p.__dict__:
                    p.giudizi = {k: 0.5 if x else -0.5 for k, x in p.voti.items()} if p.approvata is None else {}
        migra_margine(self.lega)
        # salvataggi del blocco 1 della fase 10
        for nome, vuoto in (("carriere", {}), ("tratti", {}), ("infortuni", {}), ("movimenti", []), ("albo", {}), ("hall", []),
                            ("valutati", set()), ("maglie", {}), ("valori", {}), ("presentato", None)):
            self.__dict__.setdefault(nome, vuoto)
        st = self.lega.stagione
        if st is not None and "dettagli" not in st.__dict__:
            st.dettagli = {}
        if st is not None and "massimi" not in st.__dict__:   # DEC43
            st.massimi = {}
        if st is not None and "cessioni" not in st.__dict__:   # DEC45
            st.cessioni = []
        if st is not None:   # DEC82, DEC83: spogliatoio, promesse e media
            for nome, vuoto in (("avversari", {}), ("promesse", []), ("conferenze", []), ("storie", []), ("amici", {}), ("attriti", set()),
                                ("presidenza", [])):
                st.__dict__.setdefault(nome, vuoto)
        if st is not None and "giornate_coppa" not in st.__dict__:   # DEC126: a stagione cominciata resta la coppa di prima
            st.giornate_coppa, st.classifica_coppa = [], []
            if st.calendario and not st.giornata:
                sg.estrai_coppa(self.lega)
        if st is not None and "giorni" not in st.__dict__:   # DEC134
            sg.fissa_giorni(self.lega)
        if st is not None and "graduatorie" not in st.__dict__:   # DEC127, DEC128: escono dalla fine del prossimo mese
            st.graduatorie = gd.vuote()
            if st.calendario and not st.giornata:
                sg.apri_graduatorie(self.lega)
        if st is not None:   # DEC86, DEC100
            st.__dict__.setdefault("summer", None)
            st.__dict__.setdefault("provini", None)   # DEC113: chi è già al draft lo finisce senza provini
            st.__dict__.setdefault("rinunce", [])
        if "rivali" not in self.lega.__dict__:   # DEC114: da quanto è nel suo club lo dicono le stagioni di fila
            self.lega.rivali = m = rv.Memoria()
            if st is not None:
                rv.prepara(m, self.lega.seme, sg.numeri(self.lega))
                quando = st.numero + bool(st.classifica)
                m.arrivi = {g.id: (s.numero, quando - g.stagioni_club, None) for s in self.lega.squadre
                            for g in s.rosa + s.__dict__.get("giovani", [])}
        if st is not None:
            st.__dict__.setdefault("ex_in_campo", [])
        if st is not None and "importanze" not in st.__dict__:   # DEC74
            st.importanze = []
        if st is not None:   # DEC76: a stagione cominciata i premi partono dalla prossima giornata
            for nome, vuoto in (("all_star", None), ("periodi", {}), ("premi_periodi", {}), ("attese", {}), ("panchine", {})):
                st.__dict__.setdefault(nome, vuoto)
        if st is not None:   # DEC54: mercato in stagione
            for nome, vuoto in (("rifiuti_svincolati", {}), ("coperti", set()), ("firme_stagione", []),
                                ("prime_firme", False)):   # LEG309
                st.__dict__.setdefault(nome, vuoto)
            if st.__dict__.get("mercato") is not None:   # DEC132
                for nome, vuoto in (("fogli", []), ("pareggi", []), ("riservati", {})):
                    st.mercato.__dict__.setdefault(nome, vuoto)
            if st.finestra is not None:
                st.finestra.__dict__.setdefault("conclusi", set())
                st.finestra.__dict__.setdefault("ritirate", [])   # LEG270
            if "adatti" not in st.__dict__:   # DEC91, DEC92: fino a metà stagione si gioca con gli schemi di casa
                st.profilo, st.adatti, st.imparati = {}, {}, {}
                st.chiavi.clear()
                st.in_campo.clear()
                for s in self.lega.squadre:
                    s.schemi = sk.nuovi(sg.tecnico_in_panchina(self.lega, s))
        u = self.u
        if u.utente and u.conoscenza.seme is None:
            u.conoscenza.seme = f"{self.lega.seme}|utente"
        # salvataggi di prima delle durate scelte dall'utente (DEC41) e della sua rotazione (DEC75)
        nuove = st.espansione.nuove if st is not None and st.espansione is not None else []
        for s in [*self.lega.squadre, *nuove]:   # DEC138: anche chi sta per entrare
            s.__dict__.setdefault("cifre", {})
            s.__dict__.setdefault("rifiuti", {})
        for s in self.lega.squadre:
            s.__dict__.setdefault("durate", {})
            s.__dict__.setdefault("forme", {})    # DEC103
            s.__dict__.setdefault("ultime", {})   # DEC131
            if "qualificanti" not in s.__dict__:   # DEC132: la prelazione scelta ai rinnovi diventa l'offerta qualificante
                s.qualificanti = [g.id for g in s.rosa if s.rinnovi.get(g.id) is True and not g.contratto.opzione]
                for gid in s.qualificanti:
                    del s.rinnovi[gid]
            s.__dict__.setdefault("rotazioni", {})
            s.__dict__.setdefault("contro", {})   # DEC96
            s.__dict__.setdefault("rapporto", pd.RAPPORTO_INIZIO)   # DEC85
            s.__dict__.setdefault("giovani", [])  # DEC111
            s.__dict__.setdefault("osservazioni", {})   # LEG272
            s.__dict__.setdefault("rapporti", [])
        # quello che le righe qui sopra non sanno: i campi nuovi senza un valore da ricavare (come i numeri delle scelte nel
        # quadro degli scambi, LEG296). Senza, i comandi che li leggono non riescono
        if st is not None:
            sv.completa(st, st.quadro, st.finestra, st.mercato)
        sv.completa(cx, self.lega, *self.lega.squadre, *nuove)
        lg.applica_regole(self.lega)              # DEC111: tetto e limiti dei club con le regole in vigore
        europa = self.lega.__dict__.pop("europa", None)
        if europa:   # LEG301: carriere con le squadre NBA create prima di DEC144
            nba.svincola_europei(self.lega, europa, cx.stagione - (cx.passo <= sg.NOMI_PASSI.index("invecchiamento")))
            self.notizia("I giocatori che erano in Europa sono tutti tra gli svincolati: da adesso li può firmare "
                         "qualunque club.", "mercato")
        migra_scelte(self.lega)
        if self.fase in FASI_DOPO_LOTTERIA:   # DEC137: carriere già oltre la lotteria: si può scambiare da adesso
            sg.apri_finestra_draft(self.lega, proposte=False)
        if sg.completa_classe(self.lega):   # DEC95: carriere già ferme, o quasi, con la riserva finita
            self.avvisa_leva()
        for s in self.lega.squadre:   # DEC110: chi è già in rosa riceve adesso il suo numero
            s.__dict__.setdefault("numeri", {})
        for g in self.lega.giocatori.values():
            g.__dict__.setdefault("maglie", {})
            if g.ritirato and not g.ritirato_nel and self.carriere.get(g.id):   # DEC151, DEC152: l'ultima in cui ha giocato
                g.ritirato_nel = self.carriere[g.id][-1][0]
        mg.sistema(self.lega, self.maglie)


# LEG256: che cosa riceve chi vince la coppa, a parole
PREMI_COPPA = {rg.CREDITI: "{}", rg.SCELTA: "una scelta in più a fine primo giro del draft",
               rg.POSTO: "un posto sicuro ai playoff"}
PASSI_PRIMA = tuple(x for x in sg.NOMI_PASSI if x not in ("espansione", "riunione"))   # prima di DEC93


def migra_margine(lega):
    """Salvataggi di prima di DEC102: il tetto di oggi resta e da qui sale ogni estate; un margine votato e non ancora
    usato diventa l'aumento della prossima estate."""
    cx = lega.contesto
    if lega.regole.__dict__.pop("margine", None) is None:
        return
    cx.riforme.pop("margine", None)
    da_fare = cx.passo <= sg.NOMI_PASSI.index("contratti")
    for r in lega.riunioni:
        if r.stagione == cx.stagione or (r.stagione == cx.stagione - 1 and da_fare):
            cx.aumento = max([cx.aumento] + [ru.aumento(p) for p in r.proposte if p.approvata], key=abs)


def migra_scelte(lega):
    """Salvataggi di prima delle scelte future (DEC57) e dei 3 o 4 incontri (DEC60): le scelte senza anno sono del
    prossimo draft (quello di questa stagione, o della prossima se il draft è già fatto), e ogni club riceve le sue
    dei 6 draft dopo; le proposte aperte si aggiornano; il quadro della finestra si rifà."""
    st = lega.stagione
    if st is not None:
        for nome, vuoto in (("neutre", set()), ("ordine_base", []), ("esiti_scelte", []), ("anno_draft", 0)):
            st.__dict__.setdefault(nome, vuoto)
    vecchie = [x for s in lega.squadre for x in s.scelte if not x.anno]
    if not vecchie and all(s.scelte for s in lega.squadre):
        return
    fatto = st is not None and st.numero == lega.contesto.stagione and st.draft is not None and st.draft.finito
    prossimo = lega.contesto.stagione + (1 if fatto else 0)
    if st is not None and st.draft is not None and not st.anno_draft:
        st.anno_draft = st.numero

    def nuova(x):
        return cb.Scelta(x.origine, x.giro, prossimo) if isinstance(x, cb.Scelta) and not x.anno else x
    for s in lega.squadre:
        s.scelte = [nuova(x) for x in s.scelte] + [cb.Scelta(s.numero, giro, a)
                                                   for a in range(prossimo + 1, prossimo + cb.ANNI_SCELTE)
                                                   for giro in range(1, lega.regole.giri_annuali + 1)]
    if st is not None and st.finestra is not None:
        f = st.finestra
        for p in f.ricevute:
            p["cede_u"], p["cede_s"] = [nuova(x) for x in p["cede_u"]], [nuova(x) for x in p["cede_s"]]
        f.contro = {k: ([nuova(x) for x in a], [nuova(x) for x in b]) for k, (a, b) in f.contro.items()}
    if st is not None and st.quadro is not None:
        st.quadro = sg.quadro_scambi(lega, st.finestra.meta) if st.finestra is not None else None


def persona_ruolo(lega, pid):
    p = next((p for p in lega.staff.persone if p.id == pid), None)
    if p is None:
        raise ValueError("Non disponibile")
    return p.ruolo


def gioca_ancora(turno, numero):
    """Il club ha una serie aperta nel turno."""
    return any(s.vincente is None and numero in (s.alta, s.bassa) for s in turno)


def nomi_a_caso():
    """LEG238: i nomi per una carriera nuova, uno per club fino a 30: il primo è per quello dell'utente."""
    return nc.componi(random.SystemRandom(), c.SQUADRE_MASSIME)


def opzioni():
    """Per la pagina, anche senza una carriera aperta: le scelte della nuova carriera con i valori predefiniti, i nomi
    delle fasi, posizioni e ruoli, i nomi dei codici del catalogo (aree, capacità, tendenze, compiti…)."""
    firma = inspect.signature(Carriera.nuova).parameters
    predefiniti = {k: firma[k].default for k in ("nome", "squadre", "livello", "posizione", "esonero", "tetto",
                                                 "lotteria", "inventati", "playoff", "play_in", "gironi",
                                                 "oggi")}
    dati = SESSIONE.dati
    squadre = range(c.SQUADRE_MINIME, c.SQUADRE_MASSIME + 1)
    # DEC51: per ogni numero di squadre, quante possono andare ai playoff con e senza play-in, e quante se non si sceglie
    playoff = {n: {"base": cal.playoff_base(n), "con": cal.playoff_possibili(n, True),
                   "senza": cal.playoff_possibili(n, False)} for n in squadre}
    return {"squadre": list(squadre), "playoff": playoff,
            "livelli": dict(dr.LIVELLI), "tetti": list(ct.TETTI), "nome_massimo": NOME_MASSIMO,
            "soprannomi": [*nc.SOPRANNOMI, *(nba.soprannomi(dati) if dati is not None else [])],
            "lotterie": dict(draft.NOMI_LOTTERIE), "gironi": list(cal.GIRONI),
            "predefiniti": predefiniti, "fasi": dict(FASI), "posizioni": list(c.POSIZIONI),
            "oggi": bool(dati is not None and dati.oggi.get("giocatori")),
            "nba": nba.presenta(dati) if dati is not None else [],
            "ruoli": {p: c.RUOLO[p] for p in c.POSIZIONI}, "nomi": dati.nomi if dati is not None else {},
            "rosa": {"minimi": dict(c.MINIMI), "massimi": dict(c.MASSIMI), "minima": c.ROSA_MINIMA,
                     "massima": c.ROSA_MASSIMA},
            "scelte": {"quintetti": list(sg.QUINTETTI_MANDATO), "priorita": list(tt.PRIORITA),
                       "importanze": dict(tt.NOMI_IMPORTANZA), "rotazioni": list(tt.ROTAZIONI),
                       "toni": dict(tt.NOMI_TONI), "intensita": list(al.INTENSITA), "piani": dict(al.NOMI_TIPI),
                       "posti_piani": al.POSTI, "piano_posizione": al.POSIZIONE, "incarichi": cn.INCARICHI,
                       "ruoli_staff": dict(sf.NOMI_RUOLI),
                       "competenze_staff": dict(sf.NOMI_COMPETENZE), "anni": list(sg.DURATE_UTENTE),
                       "anni_predefiniti": ct.DURATA_PROPOSTA, "variazioni": list(ct.VARIAZIONI), "peso_ultima": dict(ct.PESO_ULTIMA), "gioca": list(GIOCA),
                       "gioca_playoff": list(GIOCA_PLAYOFF), "ordini": list(vs.ORDINI),
                       "statistiche_elenchi": list(vs.STATISTICHE_ELENCHI), "premi": dict(vs.NOMI_PREMI),
                       "fasi_anticipato": list(FASI_ANTICIPATO), "leader": list(vs.VOCI_CLASSIFICHE),
                       "conferenze": {k: [v[0], v[1]] for k, v in sp.TONI.items()},
                       "competizioni": list(vs.COMPETIZIONI)}}


# ---------------------------------------------------------------- salvataggio e api

def salva_parti():
    """DEC118: la carriera aperta senza i dati del catalogo, in due parti: i byte della parte viva, da scrivere dopo ogni
    azione, e il salvataggio.Fondo, da scrivere solo quando cambia la sua sigla."""
    car = SESSIONE.carriera
    if car is None:
        raise ValueError("Nessuna carriera aperta")
    if car.fondo is None or not car.fondo.vale(car.lega):
        car.fondo = sv.crea_fondo(car.lega)
    return sv.scrivi_viva(car.__getstate__(), car.fondo), car.fondo


def salva():
    """I byte del file della carriera aperta (Esporta): le due parti insieme."""
    viva, fondo = salva_parti()
    return sv.componi(viva, fondo.byte)


def ripristina(dati, fondo=None):
    """Riapre una carriera: dal file di salva(), dalle due parti (con fondo, i suoi byte) o da un salvataggio di prima di
    DEC118; rifiuta le altre versioni e tutto quello che il gioco non scrive (DEC119). Se non si apre, quella aperta
    resta."""
    try:
        dati = bytes(dati)
        parti = (dati, bytes(fondo)) if fondo is not None else sv.separa(dati)
        if parti is not None:
            stato, fondo = sv.leggi(*parti)
            carriera = Carriera.__new__(Carriera)
            carriera.__setstate__(stato)
            carriera.fondo = fondo
        else:
            contenuto = sv.leggi_unico(dati)
            if not isinstance(contenuto, dict) or contenuto.get("versione") != VERSIONE_UNICA:
                raise sv.NonLeggibile("Salvataggio di una versione diversa del gioco")
            carriera = contenuto["carriera"]
        if not isinstance(carriera, Carriera) or not isinstance(carriera.lega, lg.Lega):
            raise sv.NonLeggibile()
        risposta(carriera.stato(), False)   # la prima cosa che la pagina chiede: deve riuscire
    except sv.NonLeggibile:
        raise
    except Exception as e:   # un file rovinato può sbagliare in ogni modo
        raise sv.NonLeggibile() from e
    SESSIONE.carriera = carriera
    return carriera


LETTURE = {"stato": "stato", "tecnici": "tecnici_liberi", "staff_liberi": "staff_liberi", "info": "info"}
assert not set(LETTURE) & set(vs.LETTURE)
AZIONI = {
    "scegli_tecnico", "rinnova_contratto", "tieni_tecnico", "scegli_staff", "conferma_staff",
    "avvia_draft", "avanza_draft", "scegli_giocatore", "scelta_automatica", "completa_draft", "firma_scelte", "osserva",
    "proteggi", "chiudi_espansione", "estrai_lotteria", "fai_provini", "chiudi_provini", "convoca_summer", "gioca_summer", "chiudi_summer", "vota",
    "presenta", "convinci", "chiudi_riunione", "mandato", "gioca", "gioca_final_eight", "continua_meta",
    "gioca_playoff", "scegli_avversario", "priorita", "firma_giovane", "promuovi",
    "scegli_rotazione", "togli_rotazione", "scegli_schemi", "studia_schema", "scegli_gerarchie", "piano_avversario",
    "scegli_situazioni", "discorso", "prometti", "conferenza", "rispondi", "scegli_intensita", "assegna_piano",
    "togli_piano", "piani_automatici", "continua", "nuovo_club",
    "rinnova", "conferma_rinnovi", "taglia", "rinnova_anticipato", "proponi_scambio", "cerca_offerte", "chiedi_prezzo", "proponi_scambio_multiplo",
    "accetta_controproposta", "rifiuta_controproposta", "accetta_proposta", "rifiuta_proposta", "chiudi_scambi", "offri",
    "ritira_offerta", "giornata_mercato", "chiudi_mercato", "pareggia", "firma_minimo", "completa_minimi", "inizia_stagione", "ritira_maglia",
}
CON_AVANZAMENTO = {"gioca", "gioca_final_eight", "gioca_playoff", "gioca_summer"}


def non_e_un_numero(testo):
    """NaN e Infinity, che il JSON di Python accetterebbe."""
    raise ValueError(f"Numero non valido: {testo}")


def api(comando, argomenti="{}", avanzamento=None):
    """Esegue un comando e restituisce JSON: {ok: true, dati, salva} oppure {ok: false, errore}. Le azioni
    restituiscono lo stato aggiornato (con le risposte del comando, se ci sono) e salva vero."""
    try:
        a = json.loads(argomenti, parse_constant=non_e_un_numero) if isinstance(argomenti, str) else dict(argomenti or {})
        if not isinstance(a, dict):
            raise ValueError("Argomenti non validi")
        if comando == "opzioni":
            controlla_argomenti(opzioni, comando, a)
            return risposta(opzioni(), False)
        if comando == "nomi_club":   # DEC106: i nomi a caso della nuova carriera, prima di crearla
            controlla_argomenti(nomi_a_caso, comando, a)
            return risposta(nomi_a_caso(), False)
        if comando == "nuova":
            controlla_argomenti(Carriera.nuova, comando, a, SESSIONE.dati)
            SESSIONE.carriera = Carriera.nuova(SESSIONE.dati, **a)
            return risposta(SESSIONE.carriera.stato(), True)
        carriera = SESSIONE.carriera
        if carriera is None:
            raise ValueError("Nessuna carriera aperta")
        if comando in LETTURE:
            metodo = getattr(carriera, LETTURE[comando])
            controlla_argomenti(metodo, comando, a)
            return risposta(metodo(**a), False)
        if comando in vs.LETTURE:
            lettura = vs.LETTURE[comando]
            controlla_argomenti(lettura, comando, a, carriera)
            return risposta(lettura(carriera, **a), False)
        if comando not in AZIONI:
            raise ValueError(f"Comando sconosciuto: {comando}")
        metodo = getattr(carriera, comando)
        if comando in CON_AVANZAMENTO:
            a["avanzamento"] = avanzamento
        controlla_argomenti(metodo, comando, a)
        extra = carriera.azione(metodo, a)
        return risposta({**carriera.stato(), **extra}, True)
    except KeyError as e:
        return json.dumps({"ok": False, "errore": f"Non trovato: {e.args[0] if e.args else ''}"}, ensure_ascii=False)
    except ValueError as e:
        return json.dumps({"ok": False, "errore": senza_doppi_punti(str(e))}, ensure_ascii=False)
    except Exception as e:   # un errore del gioco, o un argomento del tipo sbagliato: la pagina dice una frase, non la traccia
        traceback.print_exc()   # la traccia resta nella console del browser
        return json.dumps({"ok": False, "errore": f"Errore del gioco in «{comando}» ({type(e).__name__}): se si ripete, "
                                                  "esporta una copia della carriera"}, ensure_ascii=False)


def controlla_argomenti(funzione, comando, argomenti, *prima):
    try:
        inspect.signature(funzione).bind(*prima, **argomenti)
    except TypeError as e:
        raise ValueError(f"Argomenti sbagliati per {comando}: {e}") from None


def risposta(dati, salva_dopo):
    return senza_doppi_punti(json.dumps({"ok": True, "dati": dati, "salva": salva_dopo}, ensure_ascii=False))


def senza_doppi_punti(testo):
    """Una frase che finisce con «Jr.» o «Sr.» ha già il suo punto. Vale anche per le notizie già salvate."""
    return testo.replace("Jr..", "Jr.").replace("Sr..", "Sr.")

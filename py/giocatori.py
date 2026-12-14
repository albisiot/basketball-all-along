"""Giocatori della carriera: valore, età, crescita, declino per area, forma e ritiri (SPECIFICA, sezione 4,
«Carriera dei giocatori»).

Valore = picco − deficit − declino + deviazione. Il deficit dei giovani è uguale su tutte le aree; il declino no
(DEC07): ogni area perde secondo il suo peso nella tabella del declino e secondo quanto il giocatore è forte lì
rispetto alla media della sua posizione (DEC25). Il giocatore medio della posizione perde esattamente il declino
della tabella, un atleta puro di più, un tiratore cerebrale di meno.
"""
from dataclasses import dataclass, field

import costanti as c
import salute as sl

# LEG010-LEG011: picco della carriera e crescita dei giovani
VARIAZIONE_PICCO = 2.0
CRESCITA_ANNUA = 2.5
ETA_PICCO = 25
ULTIMA_ETA_CRESCITA = 29

# LEG012: declino annuo per età effettiva; chi ha TEN almeno 75 conta un anno in meno
DECLINO_ANNUO = {30: 1.0, 31: 2.0, 32: 2.0}
DECLINO_VELOCE = 3.0
ETA_DECLINO_VELOCE = 33
SOGLIA_TENUTA = 75

# LEG013 (DEC07): peso di ogni area nel declino
DECLINO_AREE = {"ATL": 1.6, "TEN": 1.3, "DPE": 1.2, "FIN": 1.1, "RIM": 1.0, "DIN": 1.0, "FIS": 0.9, "PAL": 0.9,
                "TMD": 0.6, "PAS": 0.6, "TR3": 0.5, "TLB": 0.3, "QI": 0.2, "MEN": 0.0}
# DEC25: fattore del profilo = 1 + (scarto dell'area − scarto medio della posizione) / PROFILO_SCALA, tra i limiti
PROFILO_SCALA = 10.0
PROFILO_LIMITI = (0.0, 3.0)

# LEG014: crescita e declino di fine stagione secondo il minutaggio e il rendimento
MINUTAGGIO_CRESCITA = {c.TITOLARE: 1.2, c.ROTAZIONE: 0.9, c.RISERVA_ROSA: 0.6, c.SVINCOLATO: 0.4}
MINUTAGGIO_DECLINO = {c.TITOLARE: 0.8, c.ROTAZIONE: 0.9, c.RISERVA_ROSA: 1.0, c.SVINCOLATO: 1.3}
PESO_RENDIMENTO = 0.25
RENDIMENTO_MASSIMO = 2.5
FORMA_PASSO = 1.0
FORMA_MASSIMA = 4.0

# LEG015: ritiro per età effettiva
RITIRO = {32: 0.04, 33: 0.08, 34: 0.15, 35: 0.25, 36: 0.40, 37: 0.55, 38: 0.75, 39: 0.90}
ETA_MASSIMA = 40


def declino_annuo(eta):
    """Punti persi nella stagione in cui si compie quest'età effettiva (giocatore medio, minutaggio normale)."""
    if eta >= ETA_DECLINO_VELOCE:
        return DECLINO_VELOCE
    return DECLINO_ANNUO.get(eta, 0.0)


@dataclass(eq=False)   # un giocatore è uguale solo a sé stesso
class Giocatore:
    id: str
    nome: str
    fascia: str
    livello: float                # valore al picco del catalogo
    posizione: str
    secondarie: tuple
    aree: dict                    # valori al picco per area
    tendenze: dict
    picco: float                  # livello + variazione della carriera
    quote_declino: dict           # punti persi da ogni area per ogni punto di declino della tabella (DEC25)
    fattore_declino: float        # punti di valore persi per ogni punto di declino della tabella (1 = medio)
    eta: int = 0
    deficit: float = 0.0          # crescita che manca al picco, uguale su tutte le aree
    declino: float = 0.0          # valore perso con l'età
    declino_aree: dict = field(default_factory=dict)
    deviazione: float = 0.0       # forma, entro ±4
    squadra: int | None = None
    ritirato: bool = False
    stagioni_in_rosa: int = 0
    stagioni_titolare: int = 0
    minutaggio: str = c.SVINCOLATO   # dell'ultima stagione giocata
    contratto: object = None      # contratti.Contratto; None per svincolati e riserva (LEG083)
    stagioni_club: int = 0        # stagioni di fila nel club, anche dopo uno scambio (diritti Bird, LEG085)
    ex_squadra: int | None = None   # club con cui gli è scaduto il contratto quest'estate (LEG084, LEG088)
    bloccato: bool = False        # firmato quest'estate o arrivato con uno scambio: non si scambia (LEG092)
    rinnovo_stagione: int = 0     # stagione dell'ultimo rinnovo anticipato dell'utente (LEG087)
    capacita: dict = field(default_factory=dict)   # CAP001-CAP040 al livello del catalogo
    salute: sl.Salute = field(default_factory=sl.Salute)             # condizione, infortuni, ritmo (LEG053-LEG059)
    disciplina: sl.Disciplina = field(default_factory=sl.Disciplina)  # tecnici e squalifiche (LEG060)
    spostamenti: dict = field(default_factory=dict)   # TNDnnn → punti verso le richieste dei tecnici (LEG066)
    allenate: dict = field(default_factory=dict)      # area → punti guadagnati con i piani (tiro da tre, LEG076)
    guadagno: float = 0.0         # valore in più dalle aree allenate (LEG076)
    apprese: tuple = ()           # posizioni imparate con i piani (LEG076)
    z_pubblico: float = 0.0       # errore fisso della stima pubblica (LEG079)

    @property
    def ruolo(self):
        return c.RUOLO[self.posizione]

    @property
    def eta_effettiva(self):
        return self.eta - (1 if self.aree.get("TEN", 0) >= SOGLIA_TENUTA else 0)

    @property
    def valore(self):
        return self.picco - self.deficit - self.declino + self.deviazione + self.guadagno

    def valore_in(self, posizione):
        return self.valore + c.scarto_posizione(self.posizione, self.secondarie, posizione)

    def aggiungi_declino(self, punti):
        """Punti di declino della tabella: il valore perde punti × fattore, ogni area secondo la sua quota."""
        self.declino += punti * self.fattore_declino
        for area, quota in self.quote_declino.items():
            self.declino_aree[area] = self.declino_aree.get(area, 0.0) + punti * quota

    def aggiungi_segno(self, punti, atl=1.0):
        """LEG059: segno permanente di un infortunio gravissimo: il valore perde i punti dati, le aree secondo le
        quote del declino (ATL × atl)."""
        self.declino += punti
        for area, quota in self.quote_declino.items():
            self.declino_aree[area] = (self.declino_aree.get(area, 0.0)
                                       + punti * quota / self.fattore_declino * (atl if area == "ATL" else 1.0))

    def allena(self, area, punti, quota):
        """LEG076: punti guadagnati in un'area con un piano; il valore sale di punti × quota (il peso dell'area nella
        posizione sulla somma dei pesi)."""
        self.allenate[area] = self.allenate.get(area, 0.0) + punti
        self.guadagno += punti * quota

    def impara(self, posizione):
        """LEG076: la posizione imparata con un piano diventa secondaria."""
        self.secondarie = tuple(self.secondarie) + (posizione,)
        self.apprese = tuple(self.apprese) + (posizione,)

    def imposta_eta(self, eta):
        """Età d'ingresso nella lega: crescita mancante e declino già avvenuto coerenti con l'età."""
        self.eta = eta
        self.deficit = CRESCITA_ANNUA * max(0, ETA_PICCO - eta)
        self.declino = 0.0
        self.declino_aree = {}
        scarto = eta - self.eta_effettiva
        for e in range(ETA_PICCO + 1, eta + 1):
            self.aggiungi_declino(declino_annuo(e - scarto))

    def tendenze_attuali(self):
        """Tendenze di oggi: quelle del catalogo più gli spostamenti verso i tecnici (LEG066), tra 0 e 100."""
        if not self.spostamenti:
            return self.tendenze
        return {k: max(0.0, min(100.0, v + self.spostamenti.get(k, 0.0))) for k, v in self.tendenze.items()}

    def delta_aree(self):
        """Valore attuale meno livello del catalogo, area per area (per il motore partita)."""
        comune = self.picco - self.livello - self.deficit + self.deviazione
        return {a: comune - self.declino_aree.get(a, 0.0) + self.allenate.get(a, 0.0) for a in self.aree}

    def capacita_attuali(self, formule):
        """Capacità di oggi per il motore partita: quelle del catalogo più il delta delle loro due aree, con i pesi
        della formula (capacità = p·area1 + (1 − p)·area2 + …), tra 1 e 99. formule: CAP → (area1, area2, p)."""
        delta = self.delta_aree()
        return {k: max(1.0, min(99.0, v + p * delta[a1] + (1 - p) * delta[a2]))
                for k, v in self.capacita.items() for a1, a2, p in (formule[k],)}

    def declino_atteso(self, stagioni):
        scarto = self.eta - self.eta_effettiva
        return self.fattore_declino * sum(declino_annuo(self.eta + k - scarto) for k in range(1, stagioni + 1))

    def proiezione(self, stagioni):
        """Valore medio atteso nelle prossime stagioni: crescita media fino a 29 anni, declino per età."""
        totale, crescita, declino = 0.0, 0.0, 0.0
        scarto = self.eta - self.eta_effettiva
        for k in range(stagioni):
            totale += self.valore + crescita - declino
            if self.eta + k + 1 <= ULTIMA_ETA_CRESCITA:
                crescita = min(self.deficit, crescita + CRESCITA_ANNUA)
            declino += self.fattore_declino * declino_annuo(self.eta + k + 1 - scarto)
        return totale / stagioni


def profili_medi(schede, pesi):
    """Scarto medio di ogni area dal livello, per posizione principale, su tutto il catalogo (DEC25).
    schede: elenco di dict con posizione, livello e aree; pesi: {area: {posizione: peso}}."""
    somme = {p: {a: 0.0 for a in pesi} for p in c.POSIZIONI}
    conte = {p: 0 for p in c.POSIZIONI}
    for s in schede:
        media = media_pesata(s["aree"], pesi, s["posizione"])
        conte[s["posizione"]] += 1
        for a in pesi:
            somme[s["posizione"]][a] += s["aree"][a] - media
    return {p: {a: somme[p][a] / conte[p] for a in pesi} for p in c.POSIZIONI if conte[p]}


def media_pesata(aree, pesi, posizione):
    totale = sum(pesi[a][posizione] for a in pesi)
    return sum(aree[a] * pesi[a][posizione] for a in pesi) / totale


def quote_declino(aree, posizione, pesi, profili):
    """DEC25: (quote per area, fattore del valore). Quota dell'area = costante della posizione × peso del declino ×
    fattore del profilo; la costante fa perdere al giocatore medio della posizione esattamente il declino della
    tabella. Il fattore del valore è la media delle quote pesata con i pesi della posizione."""
    w = {a: pesi[a][posizione] for a in pesi}
    costante = sum(w.values()) / sum(w[a] * DECLINO_AREE[a] for a in pesi)
    media = media_pesata(aree, pesi, posizione)
    basso, alto = PROFILO_LIMITI
    quote = {}
    for a in pesi:
        scarto = (aree[a] - media) - profili[posizione][a]
        profilo = max(basso, min(alto, 1 + scarto / PROFILO_SCALA))
        quote[a] = costante * DECLINO_AREE[a] * profilo
    fattore = sum(w[a] * quote[a] for a in pesi) / sum(w.values())
    return quote, fattore


def crea(id_, scheda, rnd, pesi, profili):
    """Istanza della carriera: stesso catalogo, picco leggermente diverso ogni volta (LEG010)."""
    quote, fattore = quote_declino(scheda["aree"], scheda["posizione"], pesi, profili)
    return Giocatore(id=id_, nome=scheda["nome"], fascia=scheda["fascia"], livello=scheda["livello"],
                     posizione=scheda["posizione"], secondarie=tuple(scheda["secondarie"]), aree=dict(scheda["aree"]),
                     tendenze=dict(scheda["tendenze"]), picco=scheda["livello"] + rnd.gauss(0, VARIAZIONE_PICCO),
                     quote_declino=quote, fattore_declino=fattore, capacita=dict(scheda.get("capacita", {})))


def invecchia(giocatori, minutaggi, rnd, rendimenti=None, fattori=None):
    """Fine stagione (LEG014-LEG015): crescita e declino secondo minutaggio e rendimento, età, forma, ritiri.

    minutaggi: {id: titolare, rotazione o riserva} di chi era in rosa; gli altri sono svincolati.
    rendimenti: {id: rendimento standardizzato} dal motore partita; None = senza motore, rendimento casuale
    gauss(0, 1) entro ±2,5 (LEG017).
    fattori: {id: (moltiplicatore della crescita, del declino)} dell'allenamento; None = senza.
    Restituisce i ritirati.
    """
    ritirati = []
    for g in giocatori:
        minutaggio = minutaggi.get(g.id, c.SVINCOLATO if g.squadra is None else c.RISERVA_ROSA)
        if rendimenti is None:
            rendimento = max(-RENDIMENTO_MASSIMO, min(RENDIMENTO_MASSIMO, rnd.gauss(0, 1)))
        else:
            rendimento = rendimenti.get(g.id, 0.0)
        per_crescita, per_declino = fattori.get(g.id, (1.0, 1.0)) if fattori else (1.0, 1.0)
        g.minutaggio = minutaggio
        g.stagioni_in_rosa += g.squadra is not None
        g.stagioni_club += g.squadra is not None
        g.stagioni_titolare += minutaggio == c.TITOLARE
        g.eta += 1
        if g.deficit > 0 and g.eta <= ULTIMA_ETA_CRESCITA:
            crescita = (CRESCITA_ANNUA * MINUTAGGIO_CRESCITA[minutaggio]
                        * max(0.0, 1 + PESO_RENDIMENTO * rendimento) * per_crescita)
            g.deficit = max(0.0, g.deficit - crescita)
        g.aggiungi_declino(declino_annuo(g.eta_effettiva) * MINUTAGGIO_DECLINO[minutaggio]
                           * max(0.0, 1 - PESO_RENDIMENTO * rendimento) * per_declino)
        g.deviazione = max(-FORMA_MASSIMA, min(FORMA_MASSIMA, g.deviazione + rnd.gauss(0, FORMA_PASSO)))
        eta = g.eta_effettiva
        if eta >= ETA_MASSIMA or rnd.random() < RITIRO.get(eta, 0.0):
            g.ritirato = True
            ritirati.append(g)
    return ritirati

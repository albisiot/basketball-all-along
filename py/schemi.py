"""Schemi di gioco e gerarchie (SPECIFICA, sezione 5, «Schemi e gerarchie»; DEC91, DEC92, LEG209-LEG213).

- Repertorio (LEG209): ogni tecnico conosce da 2 a 4 attacchi e 2 o 3 difese, con una padronanza da 0 a 100. Vengono
  dalla sua filosofia e dalle sue competenze, senza caso; il sistema e la difesa della sua scheda sono quelli «di casa»,
  con la padronanza più alta. Quello che usa lo impara sempre meglio; altri li studia, uno alla volta.
- Schema in uso (LEG210): lo sceglie il tecnico secondo la rosa, o l'utente tra quelli che il tecnico conosce. La squadra
  assimila uno schema nuovo giornata dopo giornata, più in fretta se il tecnico lo padroneggia e sa insegnare; quello
  di casa è sempre assimilato (conta già la familiarità, LEG065).
- Adattamento (LEG211): ogni schema chiede certi giocatori. Il voto è relativo: quanto la rosa è adatta a quello schema
  più che agli altri, rispetto agli altri club. In campo vale punti nei duelli, in attacco o in difesa.
- Gerarchie (LEG212, LEG213): prima, seconda e terza scelta in attacco, chi porta palla e chi tira nel finale. Chi ha più
  palloni trova difese più attente; chi è una stella e resta fuori dalle scelte se la prende.
Il modulo non conosce la lega: riceve tecnici, giocatori della formazione e numeri; il motore riceve i punti già calcolati.
"""
import math
import statistics
from dataclasses import dataclass, field

import costanti as c
import partita as pt
import tecnici as tc

# ---------------------------------------------------------------- repertorio (LEG209)
PADRONANZA = (60.0, 0.35)      # dello schema di casa: 60 + 0,35 × insegnamento tattico
DISTACCO = (5.0, 0.5)          # gli altri: 5 in meno, e 0,5 per ogni punto di filosofia più lontano
SOGLIA_REPERTORIO = 40.0       # la padronanza più bassa di uno schema che si può usare
NUMERO_ATTACCHI = (76.0, 84.0)   # media di flessibilità e insegnamento tattico da cui conosce il terzo e il quarto attacco
NUMERO_DIFESE = 80.0           # … e la terza difesa
MASSIMO_ATTACCHI, MASSIMO_DIFESE = 5, 4   # oltre questi il tecnico non ne impara altri da solo d'estate
PRATICA_PADRONANZA = 0.012     # quota della distanza dalla padronanza di casa recuperata ogni giornata con lo schema in uso
STUDIO = (1.0, 1.5)            # punti a giornata di uno schema in studio: 1 + 1,5 × flessibilità/100
IMPARA_ESTATE = (0.1, 0.25)    # probabilità di arrivare a inizio stagione con uno schema in più: 0,1 + 0,25 × flessibilità/100

# quanto ogni difesa è vicina alla filosofia (gli attacchi in tecnici.SISTEMA_GENERATO)
DIFESA_FILOSOFIA = (
    (pt.UOMO, lambda f: 70.0),                                      # la conoscono quasi tutti
    (pt.CAMBI, lambda f: f["cambi"]),
    (pt.DROP, lambda f: 100.0 - (f["cambi"] + f["pressione"]) / 2),
    (pt.ZONA, lambda f: 30.0 + 0.7 * f["zona"]),
    (pt.PRESSING, lambda f: (f["pressione"] + f["ritmo"]) / 2),
)

# ---------------------------------------------------------------- assimilazione (LEG210)
PARTENZA = (20.0, 0.5)         # la squadra parte da 20 + 0,5 × padronanza del tecnico
TASSO = 0.06                   # a giornata: (100 − a) × tasso × (0,4 + 0,6·padronanza/100) × (0,7 + 0,6·insegnamento/100)
RIPRESA_ESTATE = 0.85          # quota che resta da una stagione all'altra con lo stesso tecnico
COSTO_NUOVO = 1.6              # punti persi con uno schema per niente assimilato
COSTO_PADRONANZA = 2.0         # punti persi per 100 punti di padronanza sotto quella dello schema di casa
GIORNATE_PREVISTE = 15         # il tecnico valuta uno schema com'è assimilato dopo tante giornate
ERRORE_SCELTA = 1.0            # punti di errore del tecnico nel giudicare: × (1,3 − analisi/100)
SOGLIA_SCELTA = (0.2, 0.8)     # guadagno che serve per lasciare quello di casa: 0,2 + 0,8·(1 − flessibilità/100)

# ---------------------------------------------------------------- adattamento alla rosa (LEG211)
PUNTI_ADATTO = 0.8             # punti nei duelli per ogni scarto quadratico di adattamento
LIMITE_ADATTO = 2.0            # scarti al massimo
SCARTO_MINIMO = 1.0            # scarto quadratico minimo tra i club, per le leghe piccole
# nel motore alcuni schemi rendono di più a parità di rosa (misurato: da −0,5 a +0,6 punti a partita): il compenso li
# rimette alla pari, perché nessuna scelta convenga sempre
COMPENSO = {"Pick and roll": 0.4, "Motion offense": -0.1, "Triangolo": 0.8, "Princeton": -0.1, "Corsa e tiro": -0.6,
            "Gioco interno": 0.5, "Cinque fuori": -1.0,
            pt.UOMO: 0.0, pt.CAMBI: -0.1, pt.DROP: -0.5, pt.ZONA: -0.2, pt.PRESSING: 0.8}
UNO, TUTTI, LUNGHI, ESTERNI = "uno", "tutti", "lunghi", "esterni"
MINUTI_UNO = 18.0              # chi fa da riferimento gioca almeno tanto

# che cosa sa fare un giocatore, dalle capacità (come nei duelli del motore)
DOTI = {
    "portatore": {"CAP016": 0.5, "CAP014": 0.25, "CAP015": 0.25},
    "isolamento": {"CAP015": 0.4, "CAP005": 0.3, "CAP014": 0.3},
    "post": {"CAP010": 0.5, "CAP011": 0.3, "CAP012": 0.2},
    "roll": {"CAP022": 0.35, "CAP023": 0.25, "CAP024": 0.4},
    "tre": {"CAP001": 1.0},
    "movimento": {"CAP003": 0.6, "CAP021": 0.4},
    "tagli": {"CAP021": 0.6, "CAP008": 0.4},
    "passaggio": {"CAP017": 1.0},
    "passaggio_alto": {"CAP018": 1.0},
    "corsa": {"CAP020": 0.5, "CAP008": 0.25, "CAP035": 0.25},
    "rimbalzo_offensivo": {"CAP025": 1.0},
    "uomo": {"CAP028": 1.0},
    "aiuto": {"CAP031": 1.0},
    "sui_blocchi": {"CAP030": 0.6, "CAP028": 0.4},
    "difesa_post": {"CAP033": 1.0},
    "ferro": {"CAP032": 1.0},
    "contestare": {"CAP034": 1.0},
    "rimbalzo_difensivo": {"CAP026": 1.0},
    "recuperi": {"CAP029": 1.0},
    "rientro": {"CAP035": 1.0},
    "resistenza": {"CAP036": 1.0},
}
# schema → (che cosa chiede alla rosa: (dote, a chi, peso), testo per l'utente, che cosa serve)
ATTACCHI = {
    "Pick and roll": ((("portatore", UNO, 0.55), ("roll", LUNGHI, 0.45)),
                      "Il portatore attacca sul blocco del lungo.", "un portatore di palla e lunghi che bloccano e rollano"),
    "Motion offense": ((("movimento", TUTTI, 0.5), ("passaggio", TUTTI, 0.5)),
                       "Blocchi lontano dalla palla e tanti passaggi.", "tiratori in movimento e buoni passatori"),
    "Triangolo": ((("post", UNO, 0.5), ("passaggio", TUTTI, 0.3), ("tagli", TUTTI, 0.2)),
                  "Si gioca dal post, con tagli e letture.", "un uomo da post e compagni che passano e tagliano"),
    "Princeton": ((("passaggio_alto", LUNGHI, 0.5), ("tagli", TUTTI, 0.25), ("tre", TUTTI, 0.25)),
                  "Ritmo basso, passaggi dei lunghi e tagli alle spalle.", "lunghi che sanno passare e compagni che tagliano"),
    "Corsa e tiro": ((("corsa", TUTTI, 0.6), ("tre", TUTTI, 0.4)),
                     "Contropiede e tiri presto nell'azione.", "gente veloce e tiratori da tre"),
    "Gioco interno": ((("post", UNO, 0.6), ("rimbalzo_offensivo", LUNGHI, 0.4)),
                      "Palla dentro ai lunghi.", "un uomo da post e lunghi a rimbalzo offensivo"),
    "Cinque fuori": ((("tre", LUNGHI, 0.35), ("tre", TUTTI, 0.35), ("isolamento", UNO, 0.3)),
                     "Tutti oltre l'arco, area libera per chi attacca.", "lunghi che tirano da tre e un attaccante uno contro uno"),
}
DIFESE = {
    pt.UOMO: ((("uomo", ESTERNI, 0.5), ("aiuto", TUTTI, 0.5)),
              "Ognuno il suo uomo, con gli aiuti dal lato debole.", "esterni che difendono e compagni pronti all'aiuto"),
    pt.CAMBI: ((("sui_blocchi", LUNGHI, 0.6), ("difesa_post", ESTERNI, 0.4)),
               "Su ogni blocco ci si scambia l'uomo.", "lunghi mobili ed esterni robusti"),
    pt.DROP: ((("ferro", UNO, 0.6), ("contestare", ESTERNI, 0.4)),
              "Il lungo resta vicino al ferro.", "un lungo che protegge il ferro"),
    pt.ZONA: ((("rimbalzo_difensivo", LUNGHI, 0.35), ("aiuto", LUNGHI, 0.35), ("contestare", TUTTI, 0.3)),
              "Si difende lo spazio: chiude l'area e concede il tiro da tre.", "lunghi a rimbalzo e braccia lunghe sui tiri"),
    pt.PRESSING: ((("recuperi", TUTTI, 0.4), ("rientro", TUTTI, 0.4), ("resistenza", TUTTI, 0.2)),
                  "Pressione a tutto campo: palle rubate, ma più falli e fatica.", "gente rapida, che ruba palla e regge la fatica"),
}
VOTI = ((0.9, "molto adatto"), (0.3, "adatto"), (-0.3, "così così"), (-0.9, "poco adatto"))
INADATTO = "inadatto"

# ---------------------------------------------------------------- gerarchie (LEG212, LEG213)
SCELTE = ("prima", "seconda", "terza")
VOCI_GERARCHIE = (*SCELTE, "regia", "finale")
PESO_SCELTA = (1.35, 1.15, 1.05)   # moltiplicatore dell'uso di prima, seconda e terza scelta
PESO_ALTRI = 0.92                  # … e di tutti gli altri, quando almeno una scelta è decisa
UMORE_SCELTA = (3.0, 2.0, 1.0)     # punti di umore (LEG150) di chi è tra le scelte
UMORE_STELLE = (-6.0, -4.0)        # … e dei due migliori della rosa se restano senza nessun compito


# ---------------------------------------------------------------- repertorio

def e_attacco(nome):
    return nome in ATTACCHI


def _comp(t, voce):
    return (t.competenze or {}).get(voce, 50.0)


def padronanza_casa(t):
    """LEG209: padronanza dello schema di casa, e tetto di tutti gli altri."""
    base, pendenza = PADRONANZA
    return base + pendenza * _comp(t, "insegnamento_tattico")


def _ordinati(t, filosofia, casa):
    """[(nome, punteggio)] dal più vicino alla filosofia del tecnico, senza quello di casa."""
    voti = [(nome, f(t.filosofia)) for nome, f in filosofia if nome != casa]
    return sorted(voti, key=lambda x: (-x[1], x[0]))


def _padronanze(t, filosofia, casa, quanti):
    tetto, (fisso, pendenza) = padronanza_casa(t), DISTACCO
    altri = _ordinati(t, filosofia, casa)
    migliore = max([v for _, v in altri] + [dict((n, f(t.filosofia)) for n, f in filosofia).get(casa, 0.0)])
    esito = {casa: round(tetto, 1)}
    for nome, voto in altri[:quanti - 1]:
        esito[nome] = round(max(SOGLIA_REPERTORIO, tetto - fisso - pendenza * (migliore - voto)), 1)
    return esito


def repertorio(t):
    """LEG209: (attacchi, difese) che il tecnico conosce all'inizio, ognuno {nome: padronanza}."""
    media = (_comp(t, "flessibilita") + _comp(t, "insegnamento_tattico")) / 2.0
    attacchi = 2 + sum(media >= soglia for soglia in NUMERO_ATTACCHI)
    difese = 2 + (media >= NUMERO_DIFESE)
    return (_padronanze(t, tc.SISTEMA_GENERATO, t.sistema, attacchi),
            _padronanze(t, DIFESA_FILOSOFIA, t.difesa, difese))


def conosce(t):
    """Gli schemi che il tecnico può usare: {nome: padronanza}, attacchi e difese insieme. Finché non li ha usati
    nella carriera vengono dal repertorio, sempre uguali: leggerli non scrive niente (DEC32)."""
    if t.schemi is None:
        attacchi, difese = repertorio(t)
        return {**attacchi, **difese}
    return t.schemi


def scheda(t):
    """Gli stessi, scritti nella scheda del tecnico: da qui in poi possono crescere."""
    if t.schemi is None:
        t.schemi = conosce(t)
    return t.schemi


def noti(t, attacco):
    """Gli attacchi (o le difese) che conosce, dalla padronanza più alta; quello di casa è il primo."""
    casa = t.sistema if attacco else t.difesa
    return sorted((n for n in conosce(t) if e_attacco(n) == attacco),
                  key=lambda n: (n != casa, -conosce(t)[n], n))


def casa(t, nome):
    return nome in (t.sistema, t.difesa)


def da_imparare(t, attacco):
    """Il prossimo che imparerebbe da solo: il più vicino alla sua filosofia tra quelli che non conosce."""
    filosofia, sua = (tc.SISTEMA_GENERATO, t.sistema) if attacco else (DIFESA_FILOSOFIA, t.difesa)
    return next((n for n, _ in _ordinati(t, filosofia, sua) if n not in conosce(t)), None)


def pratica(t, nome):
    """LEG209: una giornata con lo schema in uso: la padronanza sale verso quella di casa."""
    p = scheda(t)
    if not casa(t, nome) and nome in p:
        p[nome] += PRATICA_PADRONANZA * max(0.0, padronanza_casa(t) - p[nome])


def estate(t, caso, quale):
    """LEG209: a inizio stagione il tecnico può arrivare con uno schema in più. caso e quale: due numeri da 0 a 1
    (se impara, e se è un attacco). Restituisce il nome o None."""
    base, pendenza = IMPARA_ESTATE
    if caso >= base + pendenza * _comp(t, "flessibilita") / 100.0:
        return None
    attacco = quale < 0.5
    if len(noti(t, attacco)) >= (MASSIMO_ATTACCHI if attacco else MASSIMO_DIFESE):
        return None
    nome = da_imparare(t, attacco)
    if nome is not None:
        scheda(t)[nome] = SOGLIA_REPERTORIO
    return nome


# ---------------------------------------------------------------- schemi del club

@dataclass
class Schemi:
    """LEG210: gli schemi di un club con il tecnico di oggi."""
    tecnico: str                                     # id del tecnico: con un altro si riparte
    attacco: str                                     # quello che ha scelto il tecnico
    difesa: str
    voluti: dict = field(default_factory=dict)       # «attacco» e «difesa» chiesti dall'utente
    assimilati: dict = field(default_factory=dict)   # nome → quanto la squadra lo ha assimilato, da 0 a 100
    studio: str | None = None                        # lo schema che il tecnico sta studiando
    progressi: dict = field(default_factory=dict)    # nome → padronanza raggiunta studiando, finché non basta

    def in_uso(self, attacco):
        return self.voluti.get("attacco" if attacco else "difesa") or (self.attacco if attacco else self.difesa)


def nuovi(t):
    """Gli schemi di un club con un tecnico appena arrivato: i suoi di casa."""
    return Schemi(tecnico=t.id, attacco=t.sistema, difesa=t.difesa)


def partenza(padronanza):
    base, pendenza = PARTENZA
    return base + pendenza * padronanza


def assimilazione(x, t, nome):
    """LEG210: quanto la squadra ha assimilato lo schema: sempre 100 quello di casa."""
    if casa(t, nome):
        return 100.0
    return x.assimilati.get(nome, partenza(conosce(t).get(nome, SOGLIA_REPERTORIO)))


def cresce(a, padronanza, insegnamento, pratica_=1.0):
    """Una giornata di lavoro su uno schema."""
    k = TASSO * (0.4 + 0.6 * padronanza / 100.0) * (0.7 + 0.6 * insegnamento / 100.0) * pratica_
    return a + (100.0 - a) * k


def giornata(x, t, pratica_=1.0):
    """LEG209, LEG210: dopo una giornata la squadra assimila gli schemi in uso, il tecnico li padroneggia di più e
    avanza in quello che studia. Restituisce lo schema appena imparato, o None."""
    insegnamento = _comp(t, "insegnamento_tattico")
    for attacco in (True, False):
        nome = x.in_uso(attacco)
        if not casa(t, nome):
            x.assimilati[nome] = cresce(assimilazione(x, t, nome), conosce(t).get(nome, SOGLIA_REPERTORIO), insegnamento,
                                        pratica_)
            pratica(t, nome)
    if x.studio is None:
        return None
    base, pendenza = STUDIO
    nome = x.studio
    x.progressi[nome] = x.progressi.get(nome, 0.0) + base + pendenza * _comp(t, "flessibilita") / 100.0
    if x.progressi[nome] < SOGLIA_REPERTORIO:
        return None
    del x.progressi[nome]
    scheda(t)[nome], x.studio = SOGLIA_REPERTORIO, None
    return nome


def giornate_studio(x, t, nome):
    """Quante giornate servono ancora per impararlo."""
    base, pendenza = STUDIO
    passo = base + pendenza * _comp(t, "flessibilita") / 100.0
    return math.ceil((SOGLIA_REPERTORIO - x.progressi.get(nome, 0.0)) / passo)


def nuova_stagione(x, t):
    """D'estate la squadra dimentica qualcosa degli schemi che non sono di casa."""
    x.assimilati = {n: max(partenza(conosce(t).get(n, SOGLIA_REPERTORIO)), RIPRESA_ESTATE * v)
                    for n, v in x.assimilati.items()}


def costo(t, nome, assimilato):
    """LEG210: punti persi con uno schema che non è di casa."""
    if casa(t, nome):
        return 0.0
    sotto = max(0.0, padronanza_casa(t) - conosce(t).get(nome, SOGLIA_REPERTORIO))
    return COSTO_NUOVO * (1.0 - assimilato / 100.0) + COSTO_PADRONANZA * sotto / 100.0


# ---------------------------------------------------------------- adattamento alla rosa

def _dote(g, dote):
    return sum(p * g.capacita[k] for k, p in DOTI[dote].items())


def _media(giocatori, dote):
    minuti = sum(g.minuti for g in giocatori)
    return sum(g.minuti * _dote(g, dote) for g in giocatori) / minuti if minuti else None


def misura(giocatori):
    """La funzione (dote, a chi) → quanto la rotazione ha quella dote, in punti di capacità. giocatori: quelli della
    formazione (partita.Schierato), con posizione, minuti e capacità di oggi."""
    dentro = [g for g in giocatori if g.minuti > 0]
    gruppi = {TUTTI: dentro, LUNGHI: [g for g in dentro if g.posizione in c.LUNGHI] or dentro,
              ESTERNI: [g for g in dentro if g.posizione not in c.LUNGHI] or dentro,
              UNO: [g for g in dentro if g.minuti >= MINUTI_UNO] or dentro}
    fatti = {}

    def voto(dote, chi):
        if (dote, chi) not in fatti:
            fatti[dote, chi] = (max(_dote(g, dote) for g in gruppi[chi]) if chi == UNO else _media(gruppi[chi], dote))
        return fatti[dote, chi]
    return voto


def grezzi(giocatori):
    """Per ogni schema quanto la rotazione ha quello che chiede, in punti di capacità."""
    voto = misura(giocatori)
    return {nome: sum(p * voto(dote, chi) for dote, chi, p in regola[0])
            for schemi in (ATTACCHI, DIFESE) for nome, regola in schemi.items()}


def profilo(tutti):
    """Media e scarto quadratico di ogni schema tra i club della lega. tutti: i grezzi di ogni club."""
    if not tutti:
        return {}
    esito = {}
    for nome in tutti[0]:
        valori = [x[nome] for x in tutti]
        esito[nome] = (statistics.fmean(valori), max(SCARTO_MINIMO, statistics.pstdev(valori)))
    return esito


def adattamento(voti, profilo_):
    """LEG211: per ogni schema quanto la rosa è adatta, in scarti quadratici: rispetto agli altri club e poi rispetto
    alla media dei propri attacchi (o difese), così una rosa forte non è «adatta» a tutto."""
    scarti = {n: (v - profilo_[n][0]) / profilo_[n][1] if n in profilo_ else 0.0 for n, v in voti.items()}
    esito = {}
    for schemi in (ATTACCHI, DIFESE):
        media = statistics.fmean(scarti[n] for n in schemi)
        for n in schemi:
            esito[n] = max(-LIMITE_ADATTO, min(LIMITE_ADATTO, scarti[n] - media))
    return esito


def testo_adatto(z):
    return next((testo for soglia, testo in VOTI if z >= soglia), INADATTO)


def grado_adatto(z):
    """Da 5 (molto adatto) a 1 (inadatto), per il colore nella pagina."""
    return 1 + sum(z >= soglia for soglia, _ in VOTI)


def resa(t, nome, z, assimilato):
    """LEG211: quanto uno schema va meglio o peggio con questa rosa e questo tecnico."""
    return PUNTI_ADATTO * z - costo(t, nome, assimilato)


def punti(t, nome, z, assimilato):
    """LEG211: punti nei duelli e nei tiri (d'attacco o di difesa) dello schema in uso."""
    return COMPENSO[nome] + resa(t, nome, z, assimilato)


def previsti(x, t, nome, z):
    """I punti che il tecnico si aspetta da uno schema: com'è assimilato tra una quindicina di giornate."""
    a = assimilazione(x, t, nome)
    for _ in range(GIORNATE_PREVISTE if not casa(t, nome) else 0):
        a = cresce(a, conosce(t).get(nome, SOGLIA_REPERTORIO), _comp(t, "insegnamento_tattico"))
    return resa(t, nome, z, a)


def scelta_del_tecnico(x, t, adatti, caso):
    """LEG210: (attacco, difesa) che il tecnico sceglie tra quelli che conosce: lascia quello di casa se un altro
    promette abbastanza di più. caso(nome) → un numero da 0 a 1, per l'errore di giudizio."""
    errore = ERRORE_SCELTA * (1.3 - _comp(t, "analisi") / 100.0)
    base, pendenza = SOGLIA_SCELTA
    soglia = base + pendenza * (1.0 - _comp(t, "flessibilita") / 100.0)
    esito = []
    for attacco in (True, False):
        nomi = noti(t, attacco)
        di_casa = nomi[0]
        attesi = {n: previsti(x, t, n, adatti[n]) + errore * (2.0 * caso(n) - 1.0) for n in nomi}
        altri = [n for n in nomi[1:] if attesi[n] > attesi[di_casa] + soglia]
        esito.append(max(altri, key=lambda n: (attesi[n], n)) if altri else di_casa)
    return tuple(esito)


# ---------------------------------------------------------------- gerarchie

@dataclass(frozen=True)
class Gerarchie:
    """LEG212: quello che l'utente ha deciso; il resto viene dal gioco, come sempre."""
    prima: str | None = None
    seconda: str | None = None
    terza: str | None = None
    regia: str | None = None                         # chi porta palla
    finale: str | None = None                        # chi tira nei finali punto a punto

    def scelte(self):
        return [i for i in (self.prima, self.seconda, self.terza) if i is not None]

    def vuote(self):
        return not self.scelte() and self.regia is None and self.finale is None

    def tutti(self):
        return {i for i in (*self.scelte(), self.regia, self.finale) if i is not None}


def problema_gerarchie(x, rosa):
    """LEG212: perché le gerarchie non stanno in piedi con questa rosa (id), o None."""
    if any(i not in rosa for i in x.tutti()):
        return "C'è un giocatore che non è nella tua rosa"
    if len(set(x.scelte())) < len(x.scelte()):
        return "Lo stesso giocatore non può essere due scelte diverse in attacco"
    if (x.seconda and not x.prima) or (x.terza and not x.seconda):
        return "Prima della seconda e della terza scelta serve quella sopra"
    return None


def senza(x, rosa):
    """Le gerarchie senza chi non è più in rosa: le scelte dopo salgono di un posto. None se non resta niente."""
    dentro = [i for i in x.scelte() if i in rosa]
    y = Gerarchie(*(dentro + [None] * 3)[:3], x.regia if x.regia in rosa else None, x.finale if x.finale in rosa else None)
    return None if y.vuote() else y


def in_campo(x, formazione):
    """LEG212: scrive nella formazione della gara l'uso di ognuno, chi porta palla e chi tira nel finale. Se manca una
    scelta salgono le altre. x None = tutto come sempre."""
    ordine = [i for i in x.scelte() if any(g.id == i and g.minuti > 0 for g in formazione.giocatori)] if x else []
    for g in formazione.giocatori:
        g.uso = (PESO_SCELTA[ordine.index(g.id)] if g.id in ordine else PESO_ALTRI) if ordine else 1.0
        g.regia = x is not None and g.id == x.regia and g.minuti > 0
        g.finale = x is not None and g.id == x.finale and g.minuti > 0


def umore(x, gid, posto):
    """LEG213: punti di umore dalle gerarchie. posto: nella rosa per valore, da 0."""
    if x is None or not x.scelte():
        return 0.0
    if gid in x.scelte():
        return UMORE_SCELTA[x.scelte().index(gid)]
    return UMORE_STELLE[posto] if posto < len(UMORE_STELLE) and gid not in x.tutti() else 0.0

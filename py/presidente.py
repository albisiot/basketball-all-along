"""Dopo la fase 13: il presidente e il tecnico che chiedono, con l'utente in mezzo (DEC84, DEC85; LEG192-LEG197).

- Presidente (LEG192): ogni club ne ha uno inventato, con un nome e un carattere che dice che cosa chiede più spesso.
- Richieste del presidente (LEG193): sei tipi, due o tre a stagione, ognuna con una scadenza che si può controllare.
- Risposte (LEG194): accettare, trattare, rifiutare; per le due che riguardano il campo si può sentire il tecnico
  (LEG195), poi convincerlo, imporglielo o difenderlo.
- Rapporto con il tecnico (LEG196), da 0 a 100: quanto ascolta i mandati e se vuole rinnovare.
- Richieste del tecnico (LEG197): un giocatore in un ruolo, o più riposo per una stella.

Valgono solo per il club dell'utente. Il modulo lavora su numeri: i dati li raccoglie stagione.py. Niente caso della
lega: tutto viene da un'impronta del seme, quindi riaprire un salvataggio e riprovare dà la stessa risposta.
"""
from dataclasses import dataclass

import spogliatoio as sp

PRESIDENTE, TECNICO = "presidente", "tecnico"
# LEG193: richieste del presidente
GIOVANE, STELLA, TASSA, PREFERITO, RITMO, PARTITA = "giovane", "stella", "tassa", "preferito", "ritmo", "partita"
# LEG197: richieste del tecnico
RUOLO, RIPOSO = "ruolo", "riposo"
NOMI = {GIOVANE: "Far giocare di più un giovane", STELLA: "Un giocatore di richiamo", TASSA: "Meno tassa di lusso",
        PREFERITO: "Non cedere il suo preferito", RITMO: "Giocare più veloce", PARTITA: "Vincere una partita sentita",
        RUOLO: "Un rinforzo nel ruolo che manca", RIPOSO: "Più riposo per una stella"}
DI_CAMPO = (GIOVANE, RITMO)            # per queste si può sentire il tecnico

# LEG192: carattere → (nome, che cosa vuol dire, peso nell'estrazione, pesi delle richieste (gli altri 1), quanto
# pesano i no e i fallimenti)
CARATTERI = {
    "ambizioso": ("Ambizioso", "vuole vincere e farsi vedere", 24, {PARTITA: 3, STELLA: 3, TASSA: 0.3}, 1.0),
    "risparmiatore": ("Risparmiatore", "guarda i conti prima della classifica", 20,
                      {TASSA: 8, GIOVANE: 2, STELLA: 0.2}, 1.0),
    "stelle": ("Tifoso delle stelle", "si affeziona ai grandi nomi", 20, {STELLA: 4, PREFERITO: 4, GIOVANE: 0.4}, 1.0),
    "giovani": ("Costruttore di giovani", "preferisce far crescere che comprare", 20,
                {GIOVANE: 6, PREFERITO: 2, STELLA: 0.3}, 0.8),
    "impaziente": ("Impaziente", "vuole tutto e subito, e i no gli pesano di più", 16,
                   {PARTITA: 3, RITMO: 3, STELLA: 2}, 1.3),
}
# LEG193: quando arrivano, in frazioni della regular season, e per quante giornate possono aspettare il loro turno
POSTI = {PRESIDENTE: (0.07, 0.36, 0.66), TECNICO: (0.22, 0.52)}
SPOSTA = 0.08                          # ogni volta arrivano un po' prima o un po' dopo
P_ULTIMA = {PRESIDENTE: 1.0, TECNICO: 0.5}   # probabilità dell'ultimo posto della lista
ATTESA_POSTO = 9
RISPOSTA = 3                           # giornate per rispondere: poi vale come un no
GARE = (3, 5, 10)                      # le gare che decidono: un terzo della regular season, tra 5 e 10
SCARTO_GARE = 3                        # giornate in più per arrivarci (infortuni, mandato dato in ritardo)
MARGINE_MERCATO = 3                    # giornate di mercato che devono restare almeno per chiedere un acquisto
# le soglie delle richieste: (piena, più leggera)
MINUTI_IN_PIU = (6, 3)
MINUTI_GIOVANE = (12, 28)
TOLLERANZA_MINUTI = 0.5
MEDIA_GIOVANE = 24.0                   # chi gioca già così non serve chiederlo
PRIMI_STELLA = (3, 5)                  # tra i primi della rosa per valore
QUOTA_TASSA = (0.0, 0.5)               # quanto dell'eccesso può restare
DIMENSIONE_RITMO = "DIM01"
RITMO_IN_PIU = (20, 10)
RITMO_MASSIMO = 75                     # un tecnico che gioca già veloce non ne ha bisogno
SCARTO_PARTITA = (0, 5)                # la versione leggera ammette una sconfitta fino a 5 punti
SCELTA_PREFERITO = 5                   # il preferito è tra i primi 5 della rosa
# LEG194: fiducia (riesce, fallisce, rifiuto)
FIDUCIA = {GIOVANE: (3.0, -4.0, -1.5), STELLA: (4.0, -4.0, -1.5), TASSA: (4.0, -5.0, -2.0),
           PREFERITO: (1.0, -6.0, -1.0), RITMO: (2.0, -3.0, -1.0), PARTITA: (3.0, -2.0, -1.0)}
LEGGERA = (0.5, 0.75)                  # la versione leggera: metà del premio, tre quarti della penalità
MASSIMO_GUADAGNO = 5.0                 # fiducia che le richieste possono dare in una stagione
MINIMO_FIDUCIA = 1.0                   # da sole non portano mai all'esonero
LEGGERO, CREDITI = "leggera", "crediti"
TRATTATIVE = {LEGGERO: "Chiedi meno", CREDITI: "Chiedi crediti"}
P_TRATTATIVA = (0.30, 0.50)            # base, e in più con la fiducia a 100
CREDITI_OFFERTI = 1.0                  # con il tetto normale; una volta a stagione, solo se riesce
CARATTERE_CREDITI = {"risparmiatore": -0.25, "ambizioso": 0.1, "stelle": 0.1}
# LEG195, LEG196: il tecnico
RAPPORTO_INIZIO = 50.0
SOGLIA_PARERE = {GIOVANE: 68.0, RITMO: 70.0}   # un tecnico medio dice di sì circa una volta su due
P_CONVINCI = (0.10, 0.45, 0.30)        # base, con il rapporto a 100, con la flessibilità a 100
RAPPORTO = {"concorda": 1.0, "convinto": 0.0, "non_convinto": -3.0, "imposto": -12.0, "difeso": 8.0,
            "scavalcato": -4.0, "no": -5.0, "mantenuta": 8.0, "mancata": -8.0}
ASCOLTO = 0.3                          # punti di tolleranza in più o in meno per punto di rapporto sopra o sotto 50
ASCOLTO_ACCORDO = 30.0                 # in più quando il mandato è la richiesta che ha accettato
SOGLIA_RINNOVO = 30.0                  # sotto non rinnova
ESTATE = 0.25                          # d'estate il rapporto torna di un quarto verso 50
# LEG197: le richieste del tecnico
PRIMI_RUOLO = 9
MINUTI_RIPOSO = 4                      # in meno a partita
MEDIA_RIPOSO = 30.0                    # solo chi gioca almeno così
ETA_RIPOSO = 28
P_APPOGGIO = (0.35, 0.40)              # che il presidente dica di sì: base, e in più con la fiducia a 100
CARATTERE_APPOGGIO = {RUOLO: {"risparmiatore": -0.25, "ambizioso": 0.15, "stelle": 0.1, "giovani": -0.1},
                      RIPOSO: {"stelle": -0.2, "impaziente": -0.15, "giovani": 0.15}}
FIDUCIA_SENZA = {RUOLO: 0.0, RIPOSO: -1.0}   # dire sì al tecnico senza sentire il presidente
FIDUCIA_CONTRO = -3.0                        # dirgli sì dopo il no del presidente

NUOVA, APERTA, RIUSCITA, FALLITA, RIFIUTATA, CADUTA = ("nuova", "aperta", "riuscita", "fallita", "rifiutata",
                                                       "caduta")


@dataclass
class Richiesta:
    """Una richiesta del presidente o del tecnico, dalla domanda alla fine."""
    da: str
    tipo: str
    posto: int                    # quale dei posti della stagione (LEG193)
    giornata: int                 # quando è arrivata
    scadenza: int                 # ultima giornata utile
    id: str | None = None         # il giocatore, se ce n'è uno
    soglia: float = 0.0           # minuti, monte, ritmo, posto nella rosa o scarto, secondo il tipo
    leggera_a: float = 0.0        # la stessa soglia nella versione leggera
    servono: int = 0              # gare da contare
    avversario: int | None = None
    ruolo: str | None = None
    presenti: frozenset = frozenset()   # la rosa quando è arrivata
    gare: int = 0
    somma: float = 0.0            # minuti giocati, o gare giocate al ritmo chiesto
    stato: str = NUOVA
    trattata: str | None = None   # leggera o crediti, se si è provato a trattare
    concessa: bool = False
    parere: bool | None = None    # del tecnico (LEG195), o del presidente per le richieste del tecnico (LEG197)
    convinto: bool | None = None
    accordo: bool = False         # il tecnico ci lavora lui
    prima: tuple | None = None    # la dimensione del mandato di prima, da rimettere alla fine
    fiducia: float = 0.0          # quanto l'ha mossa finora
    crediti: float = 0.0          # che arrivano se riesce

    @property
    def leggera(self):
        return self.trattata == LEGGERO and self.concessa


def carattere(seme, numero):
    """LEG192: il carattere del presidente del club."""
    x = sp.impronta(seme, "presidente", numero) * sum(v[2] for v in CARATTERI.values())
    for k, v in CARATTERI.items():
        x -= v[2]
        if x < 0:
            return k
    return "ambizioso"


def limita(x, minimo=0.0):
    return max(minimo, min(100.0, x))


def durata(giornate):
    """LEG193: le gare che decidono una richiesta, secondo la lunghezza della regular season."""
    divisore, minimo, massimo = GARE
    return max(minimo, min(massimo, giornate // divisore))


def posti(seme, stagione, giornate):
    """LEG193: i posti della stagione, in ordine di giornata: (giornata, chi, numero del posto)."""
    esito = []
    for da, quote in POSTI.items():
        for i, q in enumerate(quote):
            if i == len(quote) - 1 and sp.impronta(seme, "posto", stagione, da) >= P_ULTIMA[da]:
                continue
            q += SPOSTA * (sp.impronta(seme, "sposta", stagione, da, i) - 0.5)
            esito.append((max(1, round(q * giornate)), da, i))
    return sorted(esito)


def scegli_tipo(seme, stagione, posto, quale, tipi):
    """LEG193: il tipo della richiesta tra quelli possibili oggi, con i pesi del carattere."""
    tipi = sorted(tipi)
    pesi = [CARATTERI[quale][3].get(t, 1.0) for t in tipi]
    x = sp.impronta(seme, "richiesta", stagione, posto) * sum(pesi)
    for t, p in zip(tipi, pesi):
        x -= p
        if x < 0:
            return t
    return tipi[-1]


def effetti(r, quale):
    """LEG194: la fiducia che la richiesta del presidente muove se riesce, se fallisce e se è rifiutata."""
    riesce, fallisce, rifiuto = FIDUCIA[r.tipo]
    if r.leggera:
        riesce, fallisce = riesce * LEGGERA[0], fallisce * LEGGERA[1]
    molt = CARATTERI[quale][4]
    return tuple(round(x, 1) for x in (riesce, fallisce * molt, rifiuto * molt))


def guadagno(richieste, punti):
    """LEG194: la fiducia che si può ancora prendere nella stagione, al massimo punti."""
    presa = sum(max(0.0, r.fiducia) for r in richieste)
    return max(0.0, min(punti, MASSIMO_GUADAGNO - presa))


def p_trattativa(modo, fiducia, quale):
    base, per_fiducia = P_TRATTATIVA
    return base + per_fiducia * fiducia / 100.0 + (CARATTERE_CREDITI.get(quale, 0.0) if modo == CREDITI else 0.0)


def p_convinci(rapporto, flessibilita):
    base, per_rapporto, per_flessibilita = P_CONVINCI
    return base + per_rapporto * rapporto / 100.0 + per_flessibilita * flessibilita / 100.0


def p_appoggio(tipo, fiducia, quale):
    base, per_fiducia = P_APPOGGIO
    return base + per_fiducia * fiducia / 100.0 + CARATTERE_APPOGGIO[tipo].get(quale, 0.0)


def concorda(tipo, preferenza, flessibilita, rapporto):
    """LEG195: il parere del tecnico secondo le sue idee (preferenza: per i giovani, o il suo ritmo), quanto è
    flessibile e il rapporto con l'utente."""
    return preferenza + 0.5 * (flessibilita - 50.0) + 0.5 * (rapporto - RAPPORTO_INIZIO) >= SOGLIA_PARERE[tipo]


def ascolto(rapporto):
    """LEG196: punti di tolleranza in più o in meno sul mandato."""
    return ASCOLTO * (rapporto - RAPPORTO_INIZIO)


def risposte(r, ha_tecnico=True, crediti=True):
    """Le risposte che l'utente può dare oggi, in ordine. crediti: se si possono ancora chiedere in questa stagione."""
    if r.stato != NUOVA:
        return []
    if r.da == TECNICO:
        return (["porta"] if r.parere is None else []) + ["accetta", "rifiuta"]
    if r.parere is False:
        return (["convinci"] if r.convinto is None else []) + ["insisti", "difendi"]
    esito = ["accetta"]
    if r.tipo in DI_CAMPO and ha_tecnico:
        esito.append("senti")
    if r.trattata is None:
        esito.append(LEGGERO)
        if crediti and r.tipo != PREFERITO:
            esito.append(CREDITI)
    return esito + ["rifiuta"]


def livello_rapporto(x):
    return "ottimo" if x >= 75 else "buono" if x >= 55 else "normale" if x >= 45 else "freddo" if x >= 30 else "rotto"

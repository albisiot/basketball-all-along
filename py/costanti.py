"""Costanti del basket (DEC09): posizioni, ruoli, minuti, quintetti tipo, limiti delle rose, forza e rotazione.

Modulo foglia: non importa nessun altro modulo del progetto. Nessun altro modulo scrive «PM», «CE» o «48».
I codici LEG rimandano alla tabella delle regole nella specifica (sezione 4).
"""
import functools
from dataclasses import dataclass

# Posizioni e ruoli
POSIZIONI = ("PM", "GU", "AP", "AG", "CE")
SCALA = {p: i for i, p in enumerate(POSIZIONI, start=1)}   # PM 1 … CE 5
GUARDIA, ALA, CENTRO = "Guardia", "Ala", "Centro"
RUOLI = (GUARDIA, ALA, CENTRO)
RUOLO = {"PM": GUARDIA, "GU": GUARDIA, "AP": ALA, "AG": ALA, "CE": CENTRO}
# LEG057: i lunghi pesanti hanno più rischio di infortuni al piede (moltiplicatore della quota del piede)
PIEDE_LUNGHI = {"CE": 1.5, "AG": 1.25}
# LEG068: posizioni dei lunghi, per il costo di un cambio di quintetto tipo nel mandato
LUNGHI = ("AG", "CE")

# Partita (DEC01)
QUARTI = 4
MINUTI_QUARTO = 12
MINUTI_PARTITA = QUARTI * MINUTI_QUARTO
MINUTI_SUPPLEMENTARE = 5
FALLI_USCITA = 6
SECONDI_AZIONE = 24
SECONDI_DOPO_RIMBALZO = 14       # dopo un rimbalzo offensivo, o dopo un fallo con meno di 14 secondi da giocare
IN_CAMPO = 5
SECONDI_QUARTO = MINUTI_QUARTO * 60
SECONDI_SUPPLEMENTARE = MINUTI_SUPPLEMENTARE * 60
SECONDI_PARTITA = MINUTI_PARTITA * 60
FALLI_BONUS = 5                  # dal quinto fallo di squadra in un quarto ogni fallo vale due liberi
FALLI_BONUS_SUPPLEMENTARE = 4    # nei supplementari dal quarto
FALLI_BONUS_FINALE = 2           # negli ultimi due minuti di un periodo dal secondo fallo
SECONDI_FINALE = 120

# Valore in una posizione (LEG004)
SCARTO_SECONDARIA = -2.0
SCARTO_PASSO = -4.0

# Rotazione e forza (LEG005): minuti di riferimento del quintetto e delle quattro riserve
MINUTI_QUINTETTO = (36, 34, 33, 32, 30)
MINUTI_RISERVE = (26, 20, 16, 13)
MINUTI_SQUADRA = sum(MINUTI_QUINTETTO) + sum(MINUTI_RISERVE)
assert MINUTI_SQUADRA == IN_CAMPO * MINUTI_PARTITA
# Minuti di partenza della rotazione del motore secondo la sua lunghezza (voce «rotazione» del tecnico, da 8 a 11):
# quintetto, poi le riserve nell'ordine della rotazione (LEG101)
MINUTI_ROTAZIONE = {
    8: (37, 35, 34, 33, 31, 28, 24, 18),
    9: MINUTI_QUINTETTO + MINUTI_RISERVE,
    10: (35, 33, 32, 31, 29, 24, 19, 15, 12, 10),
    11: (34, 32, 31, 30, 28, 22, 18, 15, 12, 10, 8),
}
# Le lunghezze che può chiedere solo l'utente (DEC75): il tecnico da solo resta tra 8 e 11
MINUTI_ROTAZIONE_UTENTE = {
    7: (39, 37, 36, 35, 34, 31, 28),
    **MINUTI_ROTAZIONE,
    12: (33, 31, 30, 29, 27, 22, 17, 14, 12, 10, 8, 7),
}
assert all(len(m) == n and sum(m) == MINUTI_SQUADRA for n, m in MINUTI_ROTAZIONE_UTENTE.items())
QUINTETTI_TIPO = {
    "Classico": ("PM", "GU", "AP", "AG", "CE"),
    "Piccolo": ("PM", "GU", "GU", "AP", "AG"),
    "Due lunghi": ("PM", "GU", "AP", "AG", "CE"),   # con AG e CE entrambi lunghi di peso
    "Senza ruoli": None,                            # le posizioni non contano: riguarda solo il motore partita
}
# Per la forza contano le posizioni: «Due lunghi» ha quelle del classico, «Senza ruoli» non ne ha
SCHIERAMENTI = {"Classico": QUINTETTI_TIPO["Classico"], "Piccolo": QUINTETTI_TIPO["Piccolo"]}

# Minutaggio della stagione (LEG014): titolare da metà dei minuti possibili, rotazione da un quarto
QUOTA_TITOLARE = 0.5
QUOTA_ROTAZIONE = 0.25
TITOLARE, ROTAZIONE, RISERVA_ROSA, SVINCOLATO = "titolare", "rotazione", "riserva", "svincolato"

# Squadre (LEG001, DEC35, DEC101): la carriera comincia con 10-30, anche dispari; con le espansioni si arriva a 40
SQUADRE_BASE = 24
SQUADRE_MINIME = 10
SQUADRE_MASSIME = 30
SQUADRE_ESPANSIONE = 40
NOMI_CLUB = (
    "Albatros", "Aquiloni", "Bisonti", "Bufali", "Castori", "Comete", "Condor", "Corsari", "Delfini", "Draghi",
    "Falchi", "Fenici", "Folgori", "Gabbiani", "Giaguari", "Grifoni", "Lampi", "Leoni Marini", "Lupi", "Mustang",
    "Narvali", "Orsi", "Pellicani", "Pirati", "Puma", "Razzi", "Squali", "Stambecchi", "Tifoni", "Vichinghi",
    # solo per le squadre nuove (DEC101): all'inizio della carriera si usano i primi 30
    "Camosci", "Centauri", "Cicloni", "Cobra", "Ghepardi", "Linci", "Lontre", "Meteore", "Pantere", "Titani",
)
assert len(NOMI_CLUB) == SQUADRE_ESPANSIONE

# Rose (LEG002) e obiettivi del computer (LEG003)
ROSA_MINIMA = 12
ROSA_MASSIMA = 15
ROSA_COMPUTER = 14
MINIMI = {GUARDIA: 4, ALA: 4, CENTRO: 2}
OBIETTIVO_RUOLI = {GUARDIA: 5, ALA: 6, CENTRO: 3}
MASSIMI = {GUARDIA: 7, ALA: 7, CENTRO: 5}
OBIETTIVO_POSIZIONI = {p: 3 for p in POSIZIONI}
COPERTURA_SECONDARIA = 0.5


def scarto_posizione(principale, secondarie, posizione):
    """LEG004: 0 nella posizione principale, −2 in una secondaria, altrimenti −4 per ogni passo sulla scala."""
    if posizione == principale:
        return 0.0
    if posizione in secondarie:
        return SCARTO_SECONDARIA
    return SCARTO_PASSO * abs(SCALA[posizione] - SCALA[principale])


@functools.cache
def scarti(principale, secondarie):
    """Scarto in ogni posizione per chi ha questa posizione principale e queste secondarie (calcolato una volta)."""
    return {p: scarto_posizione(principale, secondarie, p) for p in POSIZIONI}


@dataclass(frozen=True)
class Rotazione:
    """La rotazione migliore di una rosa: quintetto (giocatore, posto), quattro riserve e forza."""
    schieramento: str
    quintetto: tuple
    riserve: tuple
    forza: float

    def minuti(self):
        """Minuti di riferimento di ogni giocatore della rotazione, per oggetto giocatore."""
        esito = {id(g): m for (g, _), m in zip(self.quintetto, MINUTI_QUINTETTO)}
        esito.update({id(g): m for g, m in zip(self.riserve, MINUTI_RISERVE)})
        return esito


def rotazione(rosa, valore):
    """LEG005: il quintetto tipo con l'abbinamento goloso giocatore-posto che rende di più, più le quattro migliori
    riserve. valore(g) è il valore del giocatore nella sua posizione; g ha «posizione» e «secondarie».
    Forza = media dei valori in posizione pesata con i minuti di riferimento (un posto scoperto conta zero)."""
    valori = [valore(g) for g in rosa]
    tabelle = [scarti(g.posizione, g.secondarie) for g in rosa]
    migliore = None
    for nome, posti in SCHIERAMENTI.items():
        # in ordine di valore nel posto decrescente, a parità per indice del giocatore e del posto
        coppie = sorted([(-(valori[i] + t[p]), i, j) for i, t in enumerate(tabelle) for j, p in enumerate(posti)])
        usati_g, scelti = set(), {}
        for meno_v, i, j in coppie:
            if i not in usati_g and j not in scelti:
                usati_g.add(i)
                scelti[j] = (i, -meno_v)
                if len(scelti) == len(posti):
                    break
        ordine_posti = sorted(scelti, key=lambda j: -scelti[j][1])   # i minuti più alti a chi vale di più
        resto = sorted((i for i in range(len(rosa)) if i not in usati_g), key=lambda i: (-valori[i], i))
        riserve = resto[:len(MINUTI_RISERVE)]
        totale = sum(scelti[j][1] * m for j, m in zip(ordine_posti, MINUTI_QUINTETTO))
        totale += sum(valori[i] * m for i, m in zip(riserve, MINUTI_RISERVE))
        forza = totale / MINUTI_SQUADRA
        if migliore is None or forza > migliore.forza:
            migliore = Rotazione(nome, tuple((rosa[scelti[j][0]], posti[j]) for j in ordine_posti),
                                 tuple(rosa[i] for i in riserve), forza)
    return migliore


class Rotatore:
    """La rotazione di una rosa con valori fissi quando si tolgono e si aggiungono pochi giocatori, per scambi e
    mercato che la rifanno migliaia di volte: stesso risultato di rotazione() sulla rosa senza i tolti e con i nuovi
    in coda, senza rifarla da capo. Nel quintetto entra solo chi è tra i primi cinque del suo posto (quando un posto si
    riempie, al massimo altri quattro sono già presi), quindi bastano i primi cinque di ogni posizione.
    valori: id → valore (può crescere dopo, per i nuovi)."""

    def __init__(self, rosa, valori):
        self.rosa, self.valori = list(rosa), valori
        self.rango = {g.id: k for k, g in enumerate(self.rosa)}
        self.per_posizione = {p: sorted((-(valori[g.id] + scarti(g.posizione, g.secondarie)[p]), k)
                                        for k, g in enumerate(self.rosa)) for p in POSIZIONI}
        self.per_valore = sorted((-valori[g.id], k) for k, g in enumerate(self.rosa))

    def rotazione(self, tolti=(), nuovi=()):
        """tolti: id dei giocatori della rosa che escono; nuovi: giocatori che entrano."""
        valori, n = self.valori, len(self.rosa)
        via = {self.rango[i] for i in tolti}
        chi = self.rosa + list(nuovi)
        quanti = len(MINUTI_QUINTETTO)
        primi = {}
        for p, lista in self.per_posizione.items():
            presi = []
            for x in lista:
                if x[1] not in via:
                    presi.append(x)
                    if len(presi) == quanti:
                        break
            presi += [(-(valori[g.id] + scarti(g.posizione, g.secondarie)[p]), n + k) for k, g in enumerate(nuovi)]
            primi[p] = sorted(presi)[:quanti]
        migliore = None
        for nome, posti in SCHIERAMENTI.items():
            coppie = sorted([(meno_v, k, j) for j, p in enumerate(posti) for meno_v, k in primi[p]])
            usati_g, scelti = set(), {}
            for meno_v, k, j in coppie:
                if k not in usati_g and j not in scelti:
                    usati_g.add(k)
                    scelti[j] = (k, -meno_v)
                    if len(scelti) == len(posti):
                        break
            ordine_posti = sorted(scelti, key=lambda j: -scelti[j][1])
            presi = []
            for meno_v, k in self.per_valore:
                if k not in via and k not in usati_g:
                    presi.append((meno_v, k))
                    if len(presi) == len(MINUTI_RISERVE):
                        break
            presi += [(-valori[g.id], n + k) for k, g in enumerate(nuovi) if n + k not in usati_g]
            riserve = [k for _, k in sorted(presi)[:len(MINUTI_RISERVE)]]
            totale = sum(scelti[j][1] * m for j, m in zip(ordine_posti, MINUTI_QUINTETTO))
            totale += sum(valori[chi[k].id] * m for k, m in zip(riserve, MINUTI_RISERVE))
            forza = totale / MINUTI_SQUADRA
            if migliore is None or forza > migliore.forza:
                migliore = Rotazione(nome, tuple((chi[scelti[j][0]], posti[j]) for j in ordine_posti),
                                     tuple(chi[k] for k in riserve), forza)
        return migliore

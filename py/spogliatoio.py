"""Dopo la fase 13: personalità e storie (DEC82, DEC83). Caratteri, leader, rapporti tra compagni, promesse e pressione
dei media: tutto passa dall'umore (umore.py, LEG150-LEG153), con tre cause in più: spogliatoio, promesse e media.

- Carattere (LEG187): ogni giocatore ne ha uno, estratto dal seme della carriera e dal suo id. È una parte del gioco,
  non un giudizio sulla persona vera: in un'altra carriera lo stesso giocatore ne ha un altro. Dice quali cause
  dell'umore gli pesano di più o di meno.
- Leader (LEG188): il compagno con più carisma, esperienza, anni nel club e valore. Se sta bene tira su gli altri, se è
  scontento li tira giù.
- Rapporti (LEG189): certe coppie si trovano bene (affinità alta, quando l'intesa è cresciuta) e poche non si
  sopportano. Chi vede partire un amico durante la stagione ci resta male.
- Promesse (LEG190): solo dell'utente ai suoi giocatori: più minuti, una cessione, un rinforzo, il play-in o i playoff.
- Media (LEG191): la pressione su ogni club, da 0 a 100; sopra 50 pesa sull'umore. L'utente può parlare ai giornalisti.

Il modulo lavora su numeri e giocatori; i dati della giornata li raccoglie stagione.py. Nessun numero casuale della
lega: carattere, carisma e affinità vengono da un'impronta del seme, quindi le carriere salvate prima li hanno già.
"""
import functools
import hashlib
from dataclasses import dataclass

import intesa as it
import umore as um

# LEG187: carattere → (nome, che cosa vuol dire, peso nell'estrazione, moltiplicatori delle cause, anche in positivo)
CARATTERI = {
    "equilibrato": ("Equilibrato", "nessuna cosa gli pesa più delle altre", 26, {}, False),
    "professionista": ("Professionista", "minuti, contratto e giornalisti gli pesano meno", 16,
                       {"minuti": 0.7, "contratto": 0.8, "media": 0.5}, False),
    "competitivo": ("Competitivo", "vive per vincere, i risultati gli pesano di più, nel bene e nel male", 16,
                    {"risultati": 1.2}, True),
    "ambizioso": ("Ambizioso", "vuole giocare, i minuti che mancano gli pesano di più", 14, {"minuti": 1.15}, False),
    "esigente": ("Esigente", "vuole essere pagato per quello che vale", 10, {"contratto": 1.4}, False),
    "gruppo": ("Uomo squadra", "accetta il suo ruolo e sente molto lo spogliatoio", 10,
               {"minuti": 0.6, "spogliatoio": 1.5}, True),
    "passionale": ("Passionale", "sente tutto più forte, nel bene e nel male, soprattutto i giornalisti", 8,
                   {**{k: 1.1 for k in um.CAUSE}, "media": 1.4}, True),
}
# LEG188: leader
PESO_CARISMA = 0.5            # su 100
ETA_LEADER = (22, 2.5, 25.0)  # 2,5 punti per ogni anno sopra i 22, fino a 25
ANNI_CLUB_LEADER = (4.0, 16.0)   # 4 punti per ogni stagione nel club, fino a 16
VALORE_LEADER = (20.0, 2.5)   # 20 al migliore della rosa, 2,5 in meno per ogni posto
SOGLIA_LEADER = 68.0
RESTA_LEADER = 8.0            # il leader di oggi lo resta finché un altro non lo supera di 8 punti
LEADER_SERENO = 55.0          # umore da cui aiuta gli altri
PUNTI_LEADER = (2.0, -3.0)    # per i compagni: leader sereno e leader sotto 40
# LEG189: rapporti
AFFINITA_AMICI = 0.80
INTESA_AMICI = 50.0
AFFINITA_ATTRITO = 0.02
PUNTI_AMICO = 0.7
MASSIMO_AMICI = 2.0
PUNTI_ATTRITO = -2.0
MINIMO_ATTRITI = -4.0
AMICO_PARTITO = -3.0          # subito, per ogni amico che lascia il club durante la stagione
# LEG190: promesse
MINUTI, CESSIONE, RINFORZO, PLAYOFF = "minuti", "cessione", "rinforzo", "playoff"
PROMESSE = {MINUTI: "Più minuti", CESSIONE: "Cederlo", RINFORZO: "Un rinforzo", PLAYOFF: "Qualificarsi ai playoff o al play-in"}
MASSIMO_APERTE = 3
GARE_MINUTI = 10              # gare in cui è disponibile su cui si giudicano i minuti
GARE_MINUTI_MINIME = 5        # se la regular season finisce prima
SCARTO_MINUTI = 3.0           # quelli promessi: 3 meno di quelli che si aspetta
MINUTI_PROMESSI = (12, 32)
GIORNATE_CESSIONE = 10
ROTAZIONE_RINFORZO = 8        # il rinforzo deve essere tra i primi 8 della rosa
APERTA, MANTENUTA, MANCATA, ANNULLATA = "aperta", "mantenuta", "mancata", "annullata"
PUNTI_PROMESSA = {APERTA: 6.0, MANTENUTA: 4.0, MANCATA: -10.0, ANNULLATA: 0.0}   # nella causa, per la stagione
SUBITO_PROMESSA = {MANTENUTA: 8.0, MANCATA: -15.0}   # sull'umore, quando si decide
COMPAGNI_MANCATA = -2.0       # sull'umore di tutti gli altri
# LEG191: media
PRESSIONE_INIZIO = 25.0
PASSO_PRESSIONE = 0.25
GIORNATE_MEDIA = 5            # nelle prime 5 giornate la classifica non conta
SOTTO_OBIETTIVO = (5.0, 35.0)    # punti per posizione sotto l'obiettivo, massimo
SOPRA_OBIETTIVO = (2.0, 10.0)
SCONFITTE_FILA = (6.0, 30.0)     # per ogni sconfitta di fila dopo la seconda
VITTORIE_FILA = (3.0, 15.0)
RICHIESTE = (8.0, 16.0)          # per ogni giocatore che ha chiesto la cessione
PROMESSE_MANCATE = (8.0, 16.0)
SOGLIA_MEDIA = 50.0
PESO_MEDIA = 0.12             # punti di umore per punto di pressione sopra 50 (−6 a 100)
MEDIA_STELLE = 1.25
ALLARME = 70.0                # sopra: notizia
# parlare ai giornalisti: (nome, che cosa fa, pressione, fiducia, umore di tutti)
DIFENDI, COLPA, STIMOLA = "difendi", "colpa", "stimola"
TONI = {DIFENDI: ("Difendi la squadra", "pressione −8, umore di tutti +2", -8.0, 0.0, 2.0),
        COLPA: ("Prenditi la colpa", "pressione −20, fiducia della proprietà −3", -20.0, -3.0, 0.0),
        STIMOLA: ("Chiedi di più", "pressione −5; piace a chi è competitivo o ambizioso, non a chi è passionale o "
                  "esigente", -5.0, 0.0, 0.0)}
EFFETTO_STIMOLO = {"competitivo": 4.0, "ambizioso": 4.0, "professionista": 2.0, "passionale": -4.0, "esigente": -3.0}
ATTESA_CONFERENZA = 8         # giornate tra una conferenza e l'altra


@dataclass
class Promessa:
    id: str
    tipo: str
    giornata: int
    scadenza: int                 # ultima giornata utile
    minuti: int = 0               # quelli promessi (LEG190)
    somma: float = 0.0
    gare: int = 0
    presenti: frozenset = frozenset()   # la rosa quando è stata fatta (rinforzo)
    stato: str = APERTA


@functools.lru_cache(maxsize=60000)
def impronta(seme, *voci):
    """Un numero da 0 a 1, sempre lo stesso per lo stesso seme e le stesse voci."""
    testo = "|".join(map(str, (seme, *voci)))
    return int.from_bytes(hashlib.blake2b(testo.encode(), digest_size=6).digest(), "big") / 256 ** 6


def carattere(seme, gid):
    """LEG187."""
    x = impronta(seme, "carattere", gid) * sum(v[2] for v in CARATTERI.values())
    for k, v in CARATTERI.items():
        x -= v[2]
        if x < 0:
            return k
    return "equilibrato"


def pesa(quale, cause):
    """LEG187: le cause (nell'ordine di umore.CAUSE) con il peso del carattere; in positivo solo per chi lo ha."""
    _, _, _, molt, anche_sopra = CARATTERI[quale]
    if not molt:
        return tuple(cause)
    return tuple(v * molt.get(k, 1.0) if v < 0 or anche_sopra else v for k, v in zip(um.CAUSE, cause))


# ---------------------------------------------------------------- leader e rapporti

def autorita(seme, g, posto):
    """LEG188: da 0 a 100 circa: carisma, età, stagioni nel club, posto nella rosa per valore (da 0)."""
    eta0, per_anno, massimo = ETA_LEADER
    return (PESO_CARISMA * 100 * impronta(seme, "carisma", g.id) + min(massimo, max(0.0, per_anno * (g.eta - eta0)))
            + min(ANNI_CLUB_LEADER[1], ANNI_CLUB_LEADER[0] * g.stagioni_club)
            + max(0.0, VALORE_LEADER[0] - VALORE_LEADER[1] * posto))


def scegli_leader(seme, rosa, posti, attuale=None):
    """LEG188: l'id del leader, o None se nessuno arriva a 68. posti: id → posto nella rosa per valore."""
    if not rosa:
        return None
    voti = {g.id: autorita(seme, g, posti[g.id]) for g in rosa}
    primo = max(voti, key=lambda i: (voti[i], i))
    if attuale in voti and voti[attuale] >= SOGLIA_LEADER and voti[primo] < voti[attuale] + RESTA_LEADER:
        return attuale
    return primo if voti[primo] >= SOGLIA_LEADER else None


def punti_leader(umore):
    return PUNTI_LEADER[0] if umore >= LEADER_SERENO else PUNTI_LEADER[1] if umore < um.SCONTENTO else 0.0


def rapporti(seme, ids, coppie):
    """LEG189: (amici, attriti): id → insieme di compagni. coppie: l'intesa di ogni coppia (intesa.Intesa.coppie)."""
    amici, attriti = {i: set() for i in ids}, {i: set() for i in ids}
    for x in range(len(ids)):
        for y in range(x + 1, len(ids)):
            k = it.chiave(ids[x], ids[y])
            a = impronta(seme, "affinita", *k)
            dove = attriti if a < AFFINITA_ATTRITO else (
                amici if a >= AFFINITA_AMICI and coppie.get(k, 0.0) >= INTESA_AMICI else None)
            if dove is not None:
                dove[k[0]].add(k[1])
                dove[k[1]].add(k[0])
    return amici, attriti


def per_spogliatoio(leader, amici, attriti):
    """La causa «spogliatoio»: leader (punti, 0 per lui stesso o se non c'è) più rapporti."""
    return leader + min(MASSIMO_AMICI, PUNTI_AMICO * amici) + max(MINIMO_ATTRITI, PUNTI_ATTRITO * attriti)


# ---------------------------------------------------------------- media

def bersaglio_pressione(distanza, striscia, richieste, mancate, giornata):
    """LEG191: distanza: posizioni sotto (+) o sopra (−) l'obiettivo; striscia: vittorie (+) o sconfitte (−) di fila."""
    p = PRESSIONE_INIZIO
    if giornata >= GIORNATE_MEDIA:
        p += min(SOTTO_OBIETTIVO[1], SOTTO_OBIETTIVO[0] * distanza) if distanza > 0 else \
            -min(SOPRA_OBIETTIVO[1], SOPRA_OBIETTIVO[0] * -distanza)
    if striscia <= -3:
        p += min(SCONFITTE_FILA[1], SCONFITTE_FILA[0] * (-striscia - 2))
    elif striscia >= 3:
        p -= min(VITTORIE_FILA[1], VITTORIE_FILA[0] * (striscia - 2))
    p += min(RICHIESTE[1], RICHIESTE[0] * richieste) + min(PROMESSE_MANCATE[1], PROMESSE_MANCATE[0] * mancate)
    return max(0.0, min(100.0, p))


def per_media(pressione, comunicazione, stella):
    """LEG191: la causa «media»: zero fino a 50; un tecnico che comunica bene protegge la squadra (da 1,3 a 0,7)."""
    if pressione <= SOGLIA_MEDIA:
        return 0.0
    return (-PESO_MEDIA * (pressione - SOGLIA_MEDIA) * (1.3 - 0.6 * comunicazione / 100.0)
            * (MEDIA_STELLE if stella else 1.0))


def livello_pressione(p):
    return "molto alta" if p >= ALLARME else "alta" if p > SOGLIA_MEDIA else "normale" if p >= 20 else "bassa"


# ---------------------------------------------------------------- promesse

def minuti_da_promettere(attesi):
    return round(max(MINUTI_PROMESSI[0], min(MINUTI_PROMESSI[1], attesi - SCARTO_MINUTI)))


def decidi(p, mantenuta, g=None, compagni=()):
    """LEG190: la promessa è mantenuta o mancata: l'umore del giocatore si muove subito, e se è mancata un poco anche
    quello dei compagni."""
    p.stato = MANTENUTA if mantenuta else MANCATA
    if g is not None:
        g.umore = um.limita(g.umore + SUBITO_PROMESSA[p.stato])
    if not mantenuta:
        for x in compagni:
            if x is not g:
                x.umore = um.limita(x.umore + COMPAGNI_MANCATA)

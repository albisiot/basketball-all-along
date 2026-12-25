"""Bilancio dei club (DEC107, DEC108; SPECIFICA, sezione 4, «Guadagni, spese e debiti»; LEG239-LEG244).

- Ogni estate (passo 12) la stagione si chiude: guadagni meno stipendi dei giocatori e palazzetto entrano in cassa, o ne
  escono. Tecnico, staff, tassa di lusso, uscite anticipate e crediti degli scambi si sono già mossi durante l'anno.
- Guadagni (LEG239): biglietti e sponsor secondo i tifosi e i risultati, maglie secondo le stelle, partite di playoff in
  casa e diritti TV. I diritti TV sono uguali per tutti e pareggiano i conti: in media a un club resta sempre la stessa
  entrata (cassa.Parametri.entrata), che serve per tecnico, staff e tassa. Chi incassa più della media o spende meno in
  stipendi ha di più.
- Tifosi (LEG241): da 0 a 100, 50 per tutti all'inizio; seguono i risultati, un pezzo alla volta.
- Debiti (LEG242): la cassa può andare sotto zero. Chi chiude in rosso paga gli interessi e perde fiducia; le altre
  penalità dipendono dalla regola sui conti, che la lega può votare (riunioni.CONTI, LEG244).
- Budget (LEG243): il monte ingaggi più alto che un club può avere senza finire in rosso: i club del computer lo
  rispettano, all'utente lo dice la pagina Bilancio.

Modulo foglia: solo numeri. Gli importi valgono al livello degli stipendi della prima stagione e salgono con lui (LEG235).
"""
from dataclasses import dataclass

# LEG239: guadagni di una stagione, in crediti
PALAZZETTO_PIENO = 10.0                # biglietti di una regular season col palazzetto sempre pieno
PRESENZE = (0.0, 0.7, 0.7)             # quota di posti venduti: fissa, coi tifosi al massimo, vincendo sempre
PRESENZE_MINIME = 0.35
SPONSOR = (0.0, 4.5)                   # fissi, e con i tifosi a 50
MAGLIE, STELLE = 0.35, 3               # per lo stipendio di mercato delle prime 3 stelle
GARA_PLAYOFF = 0.35                    # ogni partita di playoff in casa
# LEG240: spese che non si scelgono
PALAZZETTO = 4.0                       # palazzetto, viaggi e uffici
# LEG241: tifosi
TIFO_INIZIO = 50.0
TIFO_META = (3.0, 88.0, 4.0, 8.0)     # dove tendono: base, vincendo sempre, per ogni turno di playoff giocato, titolo
TIFO_PASSO = 0.4
# LEG242: debiti
INTERESSI = 0.10
SFIDUCIA = (2.0, 1.0, 10.0)            # punti di fiducia persi chiudendo in rosso: fissi, per credito di debito, al massimo
LEGGERE, NORMALI, SEVERE = "leggere", "normali", "severe"
REGOLE = (LEGGERE, NORMALI, SEVERE)
# LEG243: del saldo della prossima stagione il computer si fida a metà dei risultati di quella finita; può usare metà della
# cassa, e un debito lo ripaga tutto
PESO_RISULTATI = 0.5
QUOTA_CASSA = 0.5
GARE_PRUDENZA = 10                     # a stagione in corso i risultati contano come se ce ne fossero altre 10 in parità


@dataclass(frozen=True)
class Annata:
    """Quello che conta per i guadagni di un club in una stagione."""
    vittorie: float          # quota di partite vinte in regular season
    tifo: float
    stelle: float            # somma degli stipendi di mercato delle sue stelle, al livello della prima stagione
    playoff_casa: int = 0
    turni: int = 0           # turni di playoff giocati
    campione: bool = False


def presenze(tifo, vittorie):
    """LEG239: la quota di posti venduti in casa."""
    fissa, tifosi, vincendo = PRESENZE
    return max(PRESENZE_MINIME, min(1.0, fissa + tifosi * tifo / 100 + vincendo * vittorie))


def incassi(a, livello=1.0):
    """LEG239: i guadagni che dipendono dal club, senza i diritti TV."""
    return {"biglietti": livello * PALAZZETTO_PIENO * presenze(a.tifo, a.vittorie),
            "sponsor": livello * (SPONSOR[0] + SPONSOR[1] * a.tifo / 50),
            "maglie": livello * MAGLIE * a.stelle,
            "playoff": livello * GARA_PLAYOFF * a.playoff_casa}


def diritti_tv(incassi_club, monti, entrata, livello=1.0):
    """LEG239: i diritti TV di ogni club, uguali per tutti: con loro il saldo medio della lega è l'entrata. Mai sotto
    zero. incassi_club: un dizionario di incassi per club; monti: gli stipendi dei giocatori pagati da ognuno."""
    n = len(monti)
    return max(0.0, entrata + livello * PALAZZETTO + (sum(monti) - sum(sum(x.values()) for x in incassi_club)) / n)


def nuovo_tifo(a):
    """LEG241: i tifosi dopo la stagione."""
    base, vincendo, turno, titolo = TIFO_META
    meta = base + vincendo * a.vittorie + turno * a.turni + titolo * a.campione
    return max(0.0, min(100.0, a.tifo + TIFO_PASSO * (meta - a.tifo)))


def interessi(cassa):
    """LEG242: su un debito, da pagare alla chiusura."""
    return INTERESSI * max(0.0, -cassa)


def sfiducia(cassa, livello=1.0):
    """LEG242: i punti di fiducia che la proprietà toglie a chi chiude in rosso."""
    fissi, per_credito, massimo = SFIDUCIA
    return min(massimo, fissi + per_credito * -cassa / livello) if cassa < 0 else 0.0


def budget(cassa, margine, soglia, tassa):
    """LEG243: il monte ingaggi più alto per non finire in rosso. margine: guadagni attesi meno le spese che non sono
    stipendi dei giocatori; soglia e tassa: oltre la soglia ogni unità di monte ne costa altre «tassa»."""
    posto = margine + (QUOTA_CASSA * cassa if cassa > 0 else cassa)
    return posto if posto <= soglia else soglia + (posto - soglia) / (1 + tassa)

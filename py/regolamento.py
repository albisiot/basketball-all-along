"""Dopo la fase 13: le regole in più che la lega può votare (DEC111, DEC112; LEG246). Per ognuna: i valori possibili, come si
dicono, da quando valgono e a chi convengono. Le proposte e i voti sono in riunioni.py; quello che ogni regola cambia sta
dove serve: contratti.py (tassa, massimo, eccezione, seconda soglia, esordienti), club.py (posti in rosa, tagli),
scambi.py (scadenza, prime scelte), draft.py (giri, torneo), calendario.py (playoff e conference), stagione.py.

Il valore di partenza di ogni regola è quello di sempre: una carriera cambia solo se la lega vota.

Modulo foglia: solo dati."""
from dataclasses import dataclass, field

PROTETTI = 8                       # LEG218: quanti ne protegge ogni club nel draft di espansione, se non si vota altro
SOLDI, ROSE, STAGIONE = "soldi", "rose", "stagione"
GRUPPI = {SOLDI: "Soldi e contratti", ROSE: "Draft e rose", STAGIONE: "Stagione e playoff"}

# i valori delle regole che non sono numeri o sì e no
META, DUE_TERZI, FINE = "meta", "due_terzi", "fine"                      # scadenza degli scambi
ASSENTE, LEGGERA, NORMALE, SEVERA = "assente", "leggera", "normale", "severa"   # tassa di lusso
BASSO, ALTO = "basso", "alto"                                            # stipendio massimo (in mezzo NORMALE)
NESSUNO, CREDITI, SCELTA, POSTO = "nessuno", "crediti", "scelta", "playoff"   # premio della coppa

SUBITO, PROSSIMA, DRAFT = "subito", "prossima", "draft"
QUANDO = {SUBITO: "Vale da quest'estate, già per gli scambi e gli svincolati.",
          PROSSIMA: "Vale dalla stagione che sta per cominciare.",
          DRAFT: "Vale dal prossimo draft."}
# i tipi di tetto (LEG085): con quali esiste una regola (LEG262)
NBA, RIGIDI, SENZA = "NBA leggero", ("Stretto", "Normale", "Largo"), "Nessuno"
CON_TETTO = (NBA, *RIGIDI)
TUTTI = (*CON_TETTO, SENZA)
LIMITE = 0.8                       # quanto può pesare al massimo un interesse
SQUADRE_CONFERENCE = 20            # sotto non si propongono due conference: sarebbero troppo piccole


def tra(x):
    return max(-LIMITE, min(LIMITE, x))


@dataclass(frozen=True)
class Regola:
    """Una regola votabile. campo: quello di lega.Regole; valori, dal meno al più, un passo alla volta (scala falso: si
    può passare a uno qualsiasi); testi: come si dice ogni valore; titoli: come si chiama la proposta di arrivarci; piu e
    meno: a chi conviene andare avanti nella scala e a chi tornare indietro (dopo i due punti il perché, detto andando
    avanti); interesse: quanto conviene a un club andare avanti (riunioni.Votante → da −0,8 a 0,8); tetti: i tipi di
    tetto con cui la regola esiste (LEG262)."""
    nome: str
    gruppo: str
    campo: str
    valori: tuple
    testi: tuple
    titoli: tuple
    piu: str
    meno: str
    interesse: object = field(compare=False)
    quando: str = PROSSIMA
    scala: bool = True
    tetti: tuple = TUTTI

    def testo(self, valore):
        return self.testi[self.valori.index(valore)]

    def titolo(self, valore):
        return self.titoli[self.valori.index(valore)]


FORTI, DEBOLI = "le squadre più forti", "le più deboli"
RICCHI, POVERI = "chi ha la cassa piena", "chi ha poco in cassa"
CARI, PARCHI = "chi ha già un monte ingaggi alto", "chi spende poco"
VECCHI, GIOVANI = "chi ha una rosa anziana", "chi ha una rosa giovane"


def per_i_forti(peso):
    return lambda v: tra(peso * (0.5 - v.posto))


def per_i_deboli(peso):
    return lambda v: tra(peso * (v.posto - 0.5))


def per_i_cari(v):
    return tra(2.5 * v.monte)


def per_i_parchi(v):
    return tra(-2.5 * v.monte)


def per_i_vecchi(v):
    return tra(0.2 * v.eta)


def per_i_giovani(v):
    return tra(-0.2 * v.eta)


REGOLE = {
    # soldi e contratti
    "tassa": Regola(
        "Tassa di lusso", SOLDI, "tassa", (LEGGERA, NORMALE, SEVERA),
        ("leggera: 1 credito per ogni credito sopra il 125% del tetto",
         "normale: 1,5 crediti per ogni credito sopra il 115% del tetto",
         "severa: 2,5 crediti per ogni credito sopra il 110% del tetto"),
        ("Tassa di lusso più leggera", "Tassa di lusso normale", "Tassa di lusso più severa"),
        PARCHI, CARI, per_i_parchi, SUBITO, tetti=(NBA,)),
    "tassa_rigida": Regola(
        "Tassa di lusso", SOLDI, "tassa_rigida", (ASSENTE, LEGGERA, NORMALE, SEVERA),
        ("non c'è",
         "leggera: 1 credito per ogni credito sopra il 105% del tetto",
         "normale: 1,5 crediti per ogni credito sopra il 105% del tetto",
         "severa: 2,5 crediti per ogni credito sopra il 105% del tetto"),
        ("Togliere la tassa di lusso", "Una tassa di lusso leggera", "Una tassa di lusso normale",
         "Una tassa di lusso severa"),
        PARCHI, CARI, per_i_parchi, SUBITO, tetti=RIGIDI),
    "massimo": Regola(
        "Stipendio massimo", SOLDI, "massimo", (BASSO, NORMALE, ALTO),
        ("20, 25 e 30% del tetto secondo l'età", "25, 30 e 35% del tetto secondo l'età",
         "30, 35 e 40% del tetto secondo l'età"),
        ("Stipendio massimo più basso", "Stipendio massimo normale", "Stipendio massimo più alto"),
        "chi non ha stelle: per gli altri tenerne due o tre insieme diventa difficile",
        "chi ha le stelle: gli costano di più", per_i_deboli(1.0), SUBITO, tetti=CON_TETTO),
    "eccezione": Regola(
        "Eccezione per gli svincolati", SOLDI, "eccezione", (False, True),
        ("chi è sopra il tetto non può dare più del minimo",
         "ogni estate chi è sopra il tetto può firmarne uno a stipendio medio"),
        ("Togliere l'eccezione per gli svincolati", "Un'eccezione per gli svincolati"),
        "chi è sopra il tetto: può ancora rinforzarsi", "chi ha spazio nel tetto: avrà più concorrenti", per_i_cari,
        SUBITO, tetti=CON_TETTO),
    "seconda_soglia": Regola(
        "Seconda soglia", SOLDI, "seconda_soglia", (False, True),
        ("non c'è: chi supera la tassa paga e basta",
         "sopra il 130% del tetto negli scambi non si aggiunge stipendio, non si sommano giocatori e non si danno crediti"),
        ("Togliere la seconda soglia", "Una seconda soglia sopra la tassa"),
        PARCHI, CARI, per_i_parchi, SUBITO, tetti=(NBA,)),
    "tassa_divisa": Regola(
        "Crediti della tassa", SOLDI, "tassa_divisa", (False, True),
        ("restano alla lega", "si dividono tra i club che non la pagano"),
        ("Lasciare alla lega i crediti della tassa", "Dividere i crediti della tassa"),
        "chi non paga la tassa: riceve la sua parte", "chi la paga: finanzia i rivali", per_i_parchi,
        tetti=CON_TETTO),
    "tagli": Regola(
        "Tagli", SOLDI, "tagli_pieni", (False, True),
        ("chi tagli pesa per metà, solo in quella stagione", "chi tagli pesa per intero, per tutte le stagioni che gli restano"),
        ("Tagli meno cari", "Tagli più cari"),
        RICCHI + " e sbaglia pochi contratti", "chi cambia spesso giocatori",
        lambda v: tra(0.8 * v.cassa - 0.1 * v.panchina), SUBITO),
    "esordienti": Regola(
        "Contratti degli esordienti", SOLDI, "esordienti", (2, 3, 4),
        ("2 stagioni", "3 stagioni", "4 stagioni"),
        ("Contratti degli esordienti di 2 stagioni", "Contratti degli esordienti di 3 stagioni",
         "Contratti degli esordienti di 4 stagioni"),
        "chi sceglie in alto nel draft: tiene più a lungo i suoi giovani a poco prezzo",
        "chi prende giocatori già pronti", per_i_deboli(1.2), DRAFT),
    # draft e rose
    "giri": Regola(
        "Giri del draft", ROSE, "giri_annuali", (1, 2, 3), ("un giro", "2 giri", "3 giri"),
        ("Un giro solo nel draft", "Due giri nel draft", "Tre giri nel draft"),
        "chi ricostruisce: più scelte", "chi ha già la rosa piena", per_i_deboli(1.0), DRAFT),
    "prime_scelte": Regola(
        "Prime scelte cedute", ROSE, "prime_protette", (False, True),
        ("si possono cedere tutte", "non si resta senza prima scelta per due draft di fila"),
        ("Cedere le prime scelte senza limiti", "Un limite alle prime scelte cedute"),
        DEBOLI + ": non possono giocarsi tutto il futuro", FORTI + ", che cedono le scelte per vincere subito",
        per_i_deboli(1.0), SUBITO),
    "rosa": Regola(
        "Giocatori in rosa", ROSE, "rosa", (15, 16), ("al massimo 15", "al massimo 16"),
        ("Tornare a 15 giocatori in rosa", "Un posto in più in rosa"),
        VECCHI + " e tanti acciacchi", POVERI, lambda v: tra(0.12 * v.eta + 0.6 * v.cassa), SUBITO),
    "due_vie": Regola(
        "Posti per i giovani", ROSE, "due_vie", (0, 2),
        ("non ci sono", "2 oltre alla rosa, fino a 23 anni, a metà del minimo e per metà delle partite"),
        ("Togliere i posti per i giovani", "Due posti per i giovani"),
        GIOVANI + " o cerca talenti", VECCHI, per_i_giovani, SUBITO),
    "posto_infortuni": Regola(
        "Posto per infortunio", ROSE, "posto_infortuni", (False, True),
        ("non c'è", "un posto in più in rosa, fino a fine stagione, se un giocatore resta fuori almeno 15 partite"),
        ("Togliere il posto per infortunio", "Un posto in più per infortunio"),
        VECCHI, GIOVANI, per_i_vecchi, PROSSIMA),
    "protetti": Regola(
        "Protetti nell'espansione", ROSE, "protetti", (6, 8, 10), ("6 a club", "8 a club", "10 a club"),
        ("Meno giocatori protetti nell'espansione", "Otto protetti nell'espansione",
         "Più giocatori protetti nell'espansione"),
        "chi ha una panchina lunga: perde riserve meno forti", "chi ha una panchina corta",
        lambda v: tra(0.2 * v.panchina), PROSSIMA),
    # stagione e playoff
    "scadenza": Regola(
        "Scadenza degli scambi", STAGIONE, "scadenza", (META, DUE_TERZI, FINE),
        ("a metà campionato", "dopo due terzi del campionato", "verso la fine del campionato"),
        ("Scambi solo fino a metà campionato", "Scambi fino a due terzi del campionato",
         "Scambi fin verso la fine del campionato"),
        "chi punta al titolo: ha più tempo per rinforzarsi", DEBOLI, per_i_forti(1.0)),
    "coppa": Regola(
        "Coppa di metà stagione", STAGIONE, "coppa", (False, True), ("non si gioca", "si gioca"),
        ("Togliere la coppa di metà stagione", "Riportare la coppa di metà stagione"),
        FORTI, VECCHI + " o non si qualifica mai", lambda v: tra(1.0 * (0.5 - v.posto) - 0.1 * v.eta)),
    "premio_coppa": Regola(
        "Premio della coppa", STAGIONE, "premio_coppa", (NESSUNO, CREDITI, SCELTA, POSTO),
        ("solo il trofeo", "3 crediti a chi la vince", "una scelta in più a fine primo giro del draft",
         "un posto sicuro ai playoff"),
        ("Nessun premio per la coppa", "Crediti a chi vince la coppa", "Una scelta in più a chi vince la coppa",
         "I playoff a chi vince la coppa"),
        FORTI, DEBOLI, per_i_forti(0.9), scala=False),
    "primo_turno": Regola(
        "Primo turno dei playoff", STAGIONE, "primo_turno", (5, 7), ("al meglio di 5", "al meglio di 7"),
        ("Primo turno al meglio di 5", "Primo turno al meglio di 7"),
        FORTI + ": con più gare conta meno il caso", "chi si qualifica per ultimo", per_i_forti(1.3)),
    "avversario": Regola(
        "Avversario al primo turno", STAGIONE, "scelta_avversario", (False, True),
        ("lo decide la classifica", "lo scelgono le migliori"),
        ("Accoppiamenti secondo la classifica", "Le migliori scelgono l'avversario"),
        "chi arriva nella metà alta dei playoff", "chi si qualifica per ultimo", per_i_forti(1.3)),
    "conference": Regola(
        "Conference", STAGIONE, "conference", (False, True),
        ("una classifica sola", "Est e Ovest, con playoff separati fino alla finale"),
        ("Tornare a una classifica sola", "Due conference, Est e Ovest"),
        "chi resta fuori di poco: ha meno rivali per un posto", FORTI + ", che possono finire dalla stessa parte",
        per_i_deboli(0.9)),
    "presenze": Regola(
        "Partite per i premi", STAGIONE, "presenze_premi", (60, 70, 80),
        ("almeno il 60% delle partite", "almeno il 70% delle partite", "almeno l'80% delle partite"),
        ("Meno partite per vincere i premi", "Il 70% delle partite per vincere i premi",
         "Più partite per vincere i premi"),
        GIOVANI + ", che gioca quasi sempre", VECCHI + ", che riposa di più", per_i_giovani),
}

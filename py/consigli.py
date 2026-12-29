"""Dopo la fase 13: il resoconto di fine stagione del tecnico e dell'analista (DEC142; LEG304, LEG305) e i consigli del
tecnico per l'estate (DEC143; LEG306, LEG307).

- Pagelle (LEG304): un voto da 4 a 10 per ogni giocatore che ha finito la stagione nel club. L'analista guarda le cifre,
  rispetto ai giocatori dello stesso ruolo nella lega; il tecnico guarda anche quanto ci si aspettava da lui e come va la
  squadra quando è in campo.
- Incedibili (LEG305): al massimo tre a testa, anche nessuno. Per l'analista chi produce molto e non costa più di quello
  che dà; per il tecnico chi, se mancasse, farebbe perdere più forza alla squadra, contando un po' anche il futuro.
- Che cosa serve (LEG306): le posizioni dove un buon titolare farebbe crescere di più la rotazione, una dopo l'altra, e
  che tipo di giocatore: quello che chiedono l'attacco e la difesa del tecnico e che alla squadra manca di più.
- I nomi (LEG307): dal draft, dagli scambi e dagli svincolati, secondo la fase, quelli che un club può davvero prendere.

Sono solo consigli: non cambiano niente nella lega. Il modulo non conosce la lega: riceve numeri e giocatori come li vede
il club dell'utente; i dati li raccoglie viste.py.
"""
import costanti as c
import schemi as sk

TECNICO, ANALISTA = "tecnico", "analista"

# ---------------------------------------------------------------- pagelle (LEG304)
QUOTA_GIUDIZIO = 0.25          # partite della squadra che servono per avere un voto
MINUTI_GIUDIZIO = 8.0          # … e minuti a partita
VOTO_MEDIO, VOTO_SCARTO = 6.5, 1.1   # voto = 6,5 + 1,1 × scarto quadratico dal ruolo
VOTI = (4.0, 10.0)
# pesi: valutazione a partita, valutazione per 36 minuti, più/meno rispetto alla squadra; per il tecnico anche quanto ha
# reso in più di quello che ci si aspettava dal suo valore
PESI_ANALISTA = {"resa": 0.6, "efficienza": 0.2, "impatto": 0.2}
PESI_TECNICO = {"resa": 0.45, "sorpresa": 0.35, "impatto": 0.2}
ERRORE_VOTO = 0.4              # scarto dell'errore di chi giudica: × (1 − analisi dei dati/100)
SORPRESA = 0.7                 # scarto da cui una cosa si nota
PROTAGONISTA = 1.0             # … e quello da cui le cifre sono da protagonista
MIGLIORI = 3                   # quanti si mettono in evidenza

# ---------------------------------------------------------------- incedibili (LEG305)
INCEDIBILI = 3
RESA_INCEDIBILE = 0.6          # l'analista: scarto dal ruolo da cui un giocatore può essere incedibile
ETA_INCEDIBILE = 32            # … fino a questa età
COSTO_INCEDIBILE = 1.25        # … e se non guadagna più di tanto rispetto a quello che chiederebbe
PERDITA_INCEDIBILE = 1.3       # il tecnico: punti di forza che la squadra perderebbe
ETA_TENUTO = 34                # … fino a questa età
PUNTI_LEADER = 0.2             # … e tanto se è il leader dello spogliatoio
AFFARE = 0.8                   # guadagna al massimo questa parte di quello che chiederebbe: un affare
PESO_FUTURO = 0.06             # … più tanto per ogni punto che crescerà in 3 stagioni, × (0,5 + giovani/100)


def limita(x, minimo, massimo):
    return max(minimo, min(massimo, x))


def scarto(x, media, sd):
    return (x - media) / sd if sd > 1e-9 else 0.0


def voto(z):
    """Il voto, a mezzi punti."""
    return round(2 * limita(VOTO_MEDIO + VOTO_SCARTO * z, *VOTI)) / 2


def giudizio(pesi, voci, errore=0.0):
    """Lo scarto complessivo di un giocatore per chi giudica."""
    return sum(p * voci.get(k, 0.0) for k, p in pesi.items()) + errore


def motivo(voci):
    """Perché il tecnico gli ha dato quel voto: la cosa che si nota di più."""
    if voci["sorpresa"] >= SORPRESA:
        return "sorpresa"
    if voci["sorpresa"] <= -SORPRESA:
        return "delusione"
    if voci["impatto"] >= SORPRESA:
        return "impatto"
    return "protagonista" if voci["resa"] >= PROTAGONISTA else "atteso"


def dell_analista(z, eta, stipendio, mercato):
    """LEG305: se per l'analista un giocatore può essere incedibile."""
    return z >= RESA_INCEDIBILE and eta <= ETA_INCEDIBILE and stipendio <= COSTO_INCEDIBILE * mercato


def del_tecnico(perdita, crescita, giovani):
    """LEG305: quanto il tecnico tiene a un giocatore: la forza che la squadra perderebbe, più il futuro."""
    return perdita + PESO_FUTURO * max(0.0, crescita) * (0.5 + giovani / 100.0)


# ---------------------------------------------------------------- che cosa serve (LEG306)
BISOGNI = 3
PIU_DI_UN_TITOLARE = 2.0       # il giocatore che si immagina: il titolare medio della lega e questo
BISOGNO_MINIMO = 0.5           # punti di forza che deve dare
PESO_SCOPERTA = 0.02           # quasi alla pari vince la posizione più scoperta: per ogni punto che manca al migliore di lì
GIA_CHIESTA = 0.6              # una dote già chiesta in un'altra posizione conta tanto: non si cercano tre giocatori uguali
# a chi si può chiedere quello che uno schema vuole da un uomo solo
PM, GU, AP, AG, CE = c.POSIZIONI
UOMO_SOLO = {"portatore": (PM, GU), "isolamento": (PM, GU, AP), "post": c.LUNGHI, "ferro": c.LUNGHI}
# se allo schema non serve niente di particolare da quella posizione: in attacco, in difesa
DI_SOLITO = {PM: ("portatore", "uomo"), GU: ("tre", "uomo"), AP: ("tre", "uomo"),
             AG: ("rimbalzo_offensivo", "rimbalzo_difensivo"), CE: ("roll", "ferro")}
# che cosa sa fare, dopo «che» e «sa»
PAROLE = {
    "portatore": "guidi il pick and roll", "isolamento": "crei da solo", "post": "segni in post",
    "roll": "blocchi e vada al ferro", "tre": "tiri da tre", "movimento": "tiri in movimento",
    "tagli": "tagli verso canestro", "passaggio": "passi bene la palla", "passaggio_alto": "smisti la palla da lungo",
    "corsa": "corra in contropiede", "rimbalzo_offensivo": "prenda rimbalzi in attacco", "uomo": "difenda sull'uomo",
    "aiuto": "aiuti in difesa", "sui_blocchi": "difenda sui blocchi", "difesa_post": "difenda in post",
    "ferro": "protegga il ferro", "contestare": "contesti i tiri", "rimbalzo_difensivo": "prenda rimbalzi in difesa",
    "recuperi": "rubi palloni", "rientro": "torni in difesa", "resistenza": "regga tanti minuti",
}
QUALITA = {
    "portatore": "pick and roll", "isolamento": "uno contro uno", "post": "gioco in post", "roll": "blocchi e tagli al ferro",
    "tre": "tiro da tre", "movimento": "tiro in movimento", "tagli": "tagli", "passaggio": "passaggio",
    "passaggio_alto": "passaggi da lungo", "corsa": "contropiede", "rimbalzo_offensivo": "rimbalzi in attacco",
    "uomo": "difesa sull'uomo", "aiuto": "aiuti in difesa", "sui_blocchi": "difesa sui blocchi",
    "difesa_post": "difesa in post", "ferro": "protezione del ferro", "contestare": "tiri contestati",
    "rimbalzo_difensivo": "rimbalzi in difesa", "recuperi": "palle rubate", "rientro": "rientro in difesa",
    "resistenza": "resistenza",
}
assert set(PAROLE) == set(QUALITA) == set(sk.DOTI)


class Ideale:
    """Il giocatore che il tecnico si immagina in una posizione."""

    def __init__(self, posizione, k):
        self.id, self.posizione, self.ruolo, self.secondarie = f"ideale {k}", posizione, c.RUOLO[posizione], ()


def bisogni(rosa, valori, livello, quanti=BISOGNI):
    """LEG306: [(posizione, titolare o no, punti di forza in più)], dal più urgente. rosa: giocatori con posizione e
    secondarie (con quelli di rimpiazzo); valori: id → valore; livello: quello del giocatore che si immagina. Trovato il
    primo si fa come se ci fosse già, e si cerca il secondo. Il quintetto piccolo fa a meno di un centro: per questo, quasi
    alla pari, conta anche quanto la posizione è scoperta."""
    rosa, valori, esito = list(rosa), dict(valori), []
    for k in range(quanti):
        base = c.rotazione(rosa, lambda g: valori[g.id]).forza
        prove = []
        for i, p in enumerate(c.POSIZIONI):
            x = Ideale(p, k)
            valori[x.id] = livello
            rot = c.rotazione([*rosa, x], lambda g: valori[g.id])
            guadagno = rot.forza - base
            oggi = max((valori[g.id] + c.scarti(g.posizione, g.secondarie)[p] for g in rosa), default=0.0)
            prove.append((guadagno + PESO_SCOPERTA * max(0.0, livello - oggi), -i, guadagno, x,
                          any(g is x for g, _ in rot.quintetto)))
        _, _, guadagno, x, titolare = max(prove, key=lambda t: t[:2])
        if guadagno < BISOGNO_MINIMO:
            break
        esito.append((x.posizione, titolare, guadagno))
        rosa.append(x)
    return esito


def _serve_a(dote, chi, posizione):
    if chi == sk.UNO:
        return posizione in UOMO_SOLO.get(dote, c.POSIZIONI)
    return chi == sk.TUTTI or (chi == sk.LUNGHI) == (posizione in c.LUNGHI)


def tipo(posizione, attacco, difesa, mie, lega, gia=()):
    """LEG306: le due doti che il tecnico vuole in quella posizione, una per l'attacco e una per la difesa che usa: tra
    quelle che lo schema chiede lì, la più importante che alla squadra manca rispetto agli altri club. mie: (dote, a chi)
    → voto della squadra; lega: (dote, a chi) → (media, scarto); gia: le doti già chieste nelle altre posizioni."""
    esito = []
    for i, (schemi, nome) in enumerate(((sk.ATTACCHI, attacco), (sk.DIFESE, difesa))):
        adatte = [(dote, chi, peso) for dote, chi, peso in schemi[nome][0] if _serve_a(dote, chi, posizione)]
        if not adatte:
            esito.append(DI_SOLITO[posizione][i])
            continue

        def quanto(x):
            dote, chi, peso = x
            manca = -scarto(mie[dote, chi], *lega[dote, chi]) if (dote, chi) in mie else 0.0
            return peso * (2.0 + limita(manca, -1.5, 1.5)) * GIA_CHIESTA ** list(gia).count(dote), dote
        esito.append(max(adatte, key=quanto)[0])
    return esito


# ---------------------------------------------------------------- i nomi (LEG307)
DRAFT, SCAMBIO, SVINCOLATO = "draft", "scambio", "svincolato"
# quanti nomi per ogni bisogno, secondo la fase
PRIMA_DEL_DRAFT = {DRAFT: 1, SCAMBIO: 1, SVINCOLATO: 1}
DOPO_IL_DRAFT = {SCAMBIO: 2, SVINCOLATO: 1}
SOLO_SVINCOLATI = {SVINCOLATO: 3}
CANALI = {"lotteria": PRIMA_DEL_DRAFT, "provini": PRIMA_DEL_DRAFT, "draft": PRIMA_DEL_DRAFT, "firme_draft": DOPO_IL_DRAFT,
          "summer": DOPO_IL_DRAFT, "riunione": DOPO_IL_DRAFT, "scambi": DOPO_IL_DRAFT, "svincolati": SOLO_SVINCOLATI,
          "completamento": SOLO_SVINCOLATI}
PESO_DOTI = 0.03               # punti di forza per ogni punto delle doti sopra la media del ruolo a quel livello
MASSIMO_DOTI = 12.0
PESO_ETA = 0.25                # quanto conta l'età per un tecnico che vuole solo giovani, o solo esperti
ERRORE_NOMI = 2.0              # punti di errore del tecnico nel giudicare un giocatore: × (1,3 − analisi/100)
NOME_MINIMO = 0.1              # punti di forza che un nome deve dare, tolto chi viene dal draft
STELLE_VIETATE = 2             # i migliori di un altro club non si chiedono, se non vogliono andarsene
STIPENDI_CEDUTI = 3            # lo stipendio di chi arriva deve poter entrare: spazio nel tetto, più i tre stipendi…
SCARTO_STIPENDI = 1.25         # … più alti che si possono cedere, per tanto
DA_VAGLIARE = 24               # quanti, per strada, prova nella rotazione: i migliori che si possono prendere
DA_GUARDARE = 12               # … e di quanti guarda le doti
DOTE_BUONA = 2.0               # punti sopra la media da cui dice che quella dote ce l'ha
PESO_DRAFT = 0.1               # punti di forza per ogni punto atteso di un giovane del draft sopra il riferimento
VUOLE_GIOVANI, VUOLE_ESPERTI = 65.0, 35.0
ANTICIPO_DRAFT = 2             # un giovane previsto fino a 2 posti prima della tua scelta può arrivarci…
RITARDO_DRAFT = 12             # … e uno previsto più di 12 posti dopo sarebbe preso troppo presto


def eta_gradita(eta, giovani):
    """Quanto l'età di un giocatore piace al tecnico, in punti di forza."""
    return PESO_ETA * (giovani - 50.0) / 50.0 * limita((27.0 - eta) / 8.0, -1.0, 1.0)


def interesse(guadagno, doti, eta, giovani):
    """LEG307: quanto il tecnico vuole un giocatore: la forza che dà alla rotazione, le doti che cerca (sopra o sotto la
    media di chi ha il suo ruolo e il suo livello) e l'età."""
    return guadagno + PESO_DOTI * limita(doti, -MASSIMO_DOTI, MASSIMO_DOTI) + eta_gradita(eta, giovani)

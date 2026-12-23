"""DEC45: l'umore dei giocatori (LEG150-LEG153), uguale per tutti i club.

Ogni giocatore ha un umore da 0 a 100, che parte da 60. Ogni giornata di regular season si sposta di una quota verso
un bersaglio: 60 più otto cause (LEG150), ognuna in punti:
- minuti: quelli che il tecnico gli dà nella formazione contro quelli che si aspetta per quanto vale rispetto alla
  lega (valore − RIF: quelli che avrebbe in un club qualunque); chi gioca molto meno perde punti, chi gioca di più ne
  guadagna pochi; i giovani e i più anziani ci pesano la metà. Chi oggi è fuori (infortunio, squalifica, riposo)
  tiene la causa di prima;
- risultati: la percentuale di vittorie della squadra (tirata verso il 50% nelle prime giornate); pesano di più per i
  tre migliori della rosa e per chi ha almeno 30 anni, meno per i giovani;
- contratto: chi guadagna molto meno del suo stipendio di mercato perde punti (non gli esordienti);
- tecnico: l'adesione a quello che il tecnico gli chiede (LEG067), solo per chi è nella rotazione: sotto zero pesa
  molto più che sopra (18 punti per punto contro 4);
- spogliatoio, promesse e media (DEC82, DEC83): in spogliatoio.py, come il carattere che pesa ogni causa (LEG187);
- gerarchie (DEC92, LEG213): solo nel club dell'utente, se le ha decise; in schemi.py.

Effetti: sotto 40 il giocatore rende meno in campo (LEG151); sotto 32 per 4 giornate di fila chiede la cessione, e la
ritira quando torna almeno a 45 (LEG152): il suo club del computer lo valuta meno negli scambi; sotto 40 per
rinnovare chiede di più e sotto 25 non rinnova, né in anticipo né tornando da svincolato con il club di prima
(LEG153). Chi cambia club riparte da 60.

Il modulo lavora solo su numeri: i dati della rosa li raccoglie stagione.py.
"""
INIZIO = 60.0
LIMITI = (0.0, 100.0)
PASSO = 0.15                  # quota della distanza dal bersaglio recuperata ogni giornata

# LEG150: le cause
ATTESI_MASSIMI = 34.0        # minuti che si aspetta chi vale almeno quanto RIF
ATTESI_PENDENZA = 2.2         # minuti in meno per ogni punto di valore sotto
ATTESI_ZERO = -17.5           # valore − RIF a cui non si aspetta più minuti
TOLLERANZA_MINUTI = 4.0       # minuti di differenza che non contano
PESO_MINUTI = 1.2             # punti per minuto in meno oltre la tolleranza
MINIMO_MINUTI = -30.0
PESO_MINUTI_IN_PIU = 0.2      # punti per minuto in più oltre la tolleranza
MASSIMO_MINUTI = 4.0
ETA_GIOVANE = 22              # fino a questa età i minuti pesano la metà
ETA_ANZIANO = 34              # da questa età i minuti pesano la metà
PESO_ETA = 0.5
PESO_RISULTATI = 36.0         # punti per (percentuale − 50%) sopra il 50%
PESO_RISULTATI_SOTTO = 54.0   # e sotto: perdere pesa più che vincere
GIORNATE_PRUDENZA = 6         # le vittorie si contano come se ci fossero 3 vinte e 3 perse in più
STELLE = 3                    # i migliori della rosa, a cui i risultati pesano di più
ETA_VETERANO = 30
PESO_STELLE = 1.25
ETA_GIOVANE_RISULTATI = 23
PESO_GIOVANI_RISULTATI = 0.6
QUOTA_GIUSTA = 0.7            # sotto questa quota dello stipendio di mercato il contratto pesa
PESO_CONTRATTO = 67.5         # punti per ogni punto di quota sotto 0,7
MINIMO_CONTRATTO = -18.0
PESO_TECNICO = 18.0           # punti per punto di adesione sotto zero (l'adesione va da −4 a +0,5)
PESO_TECNICO_SOPRA = 4.0      # e sopra zero: fino a +2
MINIMO_TECNICO = -18.0
CAUSE = ("minuti", "risultati", "contratto", "tecnico", "spogliatoio", "promesse", "media",
         "gerarchie")   # spogliatoio, promesse e media: DEC82, DEC83; gerarchie: DEC92
TESTI_CAUSE = {"minuti": "gioca meno di quanto si aspetta", "risultati": "la squadra perde troppo",
               "contratto": "si sente pagato poco", "tecnico": "non si trova con il tecnico",
               "spogliatoio": "non sta bene nello spogliatoio", "promesse": "non si fida più delle tue promesse",
               "media": "soffre la pressione dei media", "gerarchie": "vuole più responsabilità in attacco"}

# LEG151: in campo
SCONTENTO = 40.0
EFFETTO = 0.025               # punti di bonus in meno per ogni punto di umore sotto 40 (−1 a zero)

# LEG152: richiesta di cessione
SOGLIA_CESSIONE = 32.0
GIORNATE_CESSIONE = 4
RITIRA_CESSIONE = 45.0
SCONTO_CESSIONE = 3.0         # punti di valore in meno per il suo club del computer, negli scambi

# LEG153: rinnovi
RINCARO_MASSIMO = 0.5         # sotto 40 lo stipendio chiesto sale fino al 50% (a 25)
RIFIUTO = 25.0                # sotto questa soglia non rinnova
FEDELTA_SCONTENTO = -2.0      # da svincolato, il club di prima conta −2 volte il peso della fedeltà invece di +1


def limita(u):
    return max(LIMITI[0], min(LIMITI[1], u))


def minuti_attesi(differenza):
    """I minuti che si aspetta un giocatore che vale «differenza» punti più di RIF: 34 da RIF in su, 2,2 in meno per
    punto sotto, zero a 17,5 sotto."""
    return max(0.0, min(ATTESI_MASSIMI, ATTESI_PENDENZA * (differenza - ATTESI_ZERO)))


def per_minuti(minuti, attesi, eta):
    differenza = minuti - attesi
    if differenza < -TOLLERANZA_MINUTI:
        punti = max(MINIMO_MINUTI, PESO_MINUTI * (differenza + TOLLERANZA_MINUTI))
    elif differenza > TOLLERANZA_MINUTI:
        punti = min(MASSIMO_MINUTI, PESO_MINUTI_IN_PIU * (differenza - TOLLERANZA_MINUTI))
    else:
        punti = 0.0
    return punti * (PESO_ETA if eta <= ETA_GIOVANE or eta >= ETA_ANZIANO else 1.0)


def per_risultati(vinte, giocate, eta, stella):
    quota = (vinte + GIORNATE_PRUDENZA / 2) / (giocate + GIORNATE_PRUDENZA)
    peso = PESO_STELLE if stella or eta >= ETA_VETERANO else PESO_GIOVANI_RISULTATI if eta <= ETA_GIOVANE_RISULTATI else 1.0
    return (PESO_RISULTATI if quota >= 0.5 else PESO_RISULTATI_SOTTO) * (quota - 0.5) * peso


def per_contratto(stipendio, mercato, esordiente):
    if esordiente or stipendio is None or mercato <= 0:
        return 0.0
    quota = stipendio / mercato
    return max(MINIMO_CONTRATTO, -PESO_CONTRATTO * (QUOTA_GIUSTA - quota)) if quota < QUOTA_GIUSTA else 0.0


def per_tecnico(adesione):
    if adesione is None:
        return 0.0
    return max(MINIMO_TECNICO, PESO_TECNICO * adesione) if adesione < 0 else PESO_TECNICO_SOPRA * adesione


def bersaglio(cause):
    """LEG150: 60 più la somma delle cause, tra 0 e 100."""
    return limita(INIZIO + sum(cause))


def settimana(g, cause):
    """LEG150, LEG152: l'umore si sposta verso il bersaglio; conta le giornate sotto 32 e decide la richiesta di
    cessione. Restituisce "chiede", "ritira" o None."""
    g.cause = tuple(round(x, 1) for x in cause)
    g.umore = limita(g.umore + PASSO * (bersaglio(cause) - g.umore))
    g.giornate_scontento = g.giornate_scontento + 1 if g.umore < SOGLIA_CESSIONE else 0
    if not g.cessione and g.giornate_scontento >= GIORNATE_CESSIONE:
        g.cessione = True
        return "chiede"
    if g.cessione and g.umore >= RITIRA_CESSIONE:
        g.cessione = False
        return "ritira"
    return None


def effetto(u):
    """LEG151: punti di bonus in campo, zero da 40 in su, −1 a zero."""
    return -EFFETTO * (SCONTENTO - u) if u < SCONTENTO else 0.0


def nuovo_club(g):
    """Chi cambia club riparte da 60, senza richiesta di cessione."""
    g.umore, g.cessione, g.giornate_scontento, g.cause = INIZIO, False, 0, ()


def rifiuta(u):
    """LEG153: troppo scontento per rinnovare."""
    return u < RIFIUTO


def rincaro(u):
    """LEG153: moltiplicatore dello stipendio chiesto per rinnovare: 1 da 40 in su, 1,5 a 25."""
    if u >= SCONTENTO:
        return 1.0
    return 1.0 + RINCARO_MASSIMO * min(1.0, (SCONTENTO - u) / (SCONTENTO - RIFIUTO))


def fedelta(u):
    """LEG153: quanto conta il club di prima per lo svincolato (1 = la fedeltà di LEG088); None = non ci torna."""
    if rifiuta(u):
        return None
    return FEDELTA_SCONTENTO if u < SCONTENTO else 1.0


def causa(cause):
    """La causa che pesa di più in negativo, o None se nessuna è negativa."""
    if not cause:
        return None
    k, v = min(zip(CAUSE, cause), key=lambda x: x[1])
    return k if v < 0 else None


def livello(u):
    """Il testo dell'umore per l'app."""
    return ("felice" if u >= 75 else "sereno" if u >= 55 else "tranquillo" if u >= SCONTENTO
            else "scontento" if u >= SOGLIA_CESSIONE else "molto scontento")

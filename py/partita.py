"""Motore partita (SPECIFICA, sezione 5): una partita possesso per possesso, in secondi di gioco, con un seme casuale
(a parità di seme la partita è identica). Regole NBA (DEC01). Ripreso nell'impianto da motore_partita.py del calcio
(seme unico, compiti, cronaca, interfaccia di gioca_partita); le regole del gioco sono nuove.

Un possesso: inizio (dopo canestro subito, rimbalzo difensivo, palla rubata o rimessa), possibile contropiede, poi
attacco schierato: un tipo di gioco, un protagonista e un duello con il difensore (fallo, palla persa, vantaggio o
no); chi ha il pallone passa (il possesso continua con un altro tipo di gioco) o tira. Il tiro ha un tipo (al ferro,
vicino, media, tre dall'angolo, tre frontale, disperato), una contestazione, la stoppata e il fallo sul tiro; poi
liberi e rimbalzi.

Ingresso: due Formazione (formazione.prepara le costruisce dalla rosa e dal tecnico). I sistemi della fase 9
arrivano come «bonus» ed «energia» dei giocatori e della squadra (condizione e ritmo partita da salute.py; morale,
adesione e piano partita da tattica.py), più il rischio di infortunio di ogni giocatore, l'intesa delle coppie
(intesa.py: dei cinque in campo nei giochi di squadra, della coppia portatore-lungo nel pick and roll) e il ritmo del
piano partita: senza di loro valgono 0, 100, 0 (nessun infortunio), nessuna intesa e ritmo 1. All'intervallo un
tecnico che legge bene la gara può cambiare difesa (LEG071). Il piano per l'avversario (chi marca la stella, quanto
raddoppiarla, a chi lasciare il tiro: LEG223-LEG225) e le situazioni di gara (cinque del finale, zona e pressing a
partita in corso: LEG227-LEG229) li prepara contromosse.py. Uscita: Esito, con punteggio, parziali, statistiche di
squadra e tabellino; nel tabellino l'infortunio in partita, i tecnici e le espulsioni, che la stagione passa a
salute.py. Con il registro anche la cronaca (canestri, stoppate, falli tecnici e antisportivi, uscite per falli,
infortuni, espulsioni, cambi, periodi) e l'andamento del punteggio: scriverli non estrae niente, la partita resta
uguale.

I codici LEG100-LEG119 rimandano alla tabella delle regole nella specifica; i numeri sono quelli della taratura
(strumenti/calibra_motore.py).
"""
import math
import random
from dataclasses import dataclass, field

import costanti as c

# ---------------------------------------------------------------- nomi

PNR, ROLLA, ISO, POST, PIAZZATO, BLOCCHI, TAGLI, SECONDI, CONTROPIEDE, ALTRO = (
    "pnr", "rolla", "iso", "post", "piazzato", "blocchi", "tagli", "secondi", "contropiede", "altro")
CIRCOLAZIONE = "circolazione"   # giro di palla senza duello: porta a un tiro piazzato, a un taglio o a un blocco
TIPI_GIOCO = (PNR, ROLLA, ISO, POST, PIAZZATO, BLOCCHI, TAGLI, SECONDI, CONTROPIEDE, ALTRO)
NOMI_GIOCO = {PNR: "Pick and roll, portatore", ROLLA: "Pick and roll, lungo", ISO: "Isolamento", POST: "Post basso",
              PIAZZATO: "Tiro piazzato dopo uno scarico", BLOCCHI: "Uscita dai blocchi e consegnati", TAGLI: "Tagli",
              SECONDI: "Secondi tiri dopo rimbalzo offensivo", CONTROPIEDE: "Contropiede",
              ALTRO: "Altro e fine dei 24\""}
GIOCHI_COMPITO = {"pnr_portatore": PNR, "pnr_lungo": ROLLA, "isolamento": ISO, "post": POST, "piazzato": PIAZZATO,
                  "blocchi": BLOCCHI, "tagli": TAGLI, "secondi": SECONDI}
FERRO, VICINO, MEDIA, TRE_ANGOLO, TRE_FRONTALE, DISPERATO = (
    "ferro", "vicino", "media", "tre_angolo", "tre_frontale", "disperato")
TIPI_TIRO = (FERRO, VICINO, MEDIA, TRE_ANGOLO, TRE_FRONTALE, DISPERATO)
NOMI_TIRO = {FERRO: "Al ferro", VICINO: "Vicino", MEDIA: "Media distanza", TRE_ANGOLO: "Tre dall'angolo",
             TRE_FRONTALE: "Tre frontale", DISPERATO: "Tiro allo scadere da lontano"}
TRE = (TRE_ANGOLO, TRE_FRONTALE, DISPERATO)
IN_AREA = (FERRO, VICINO)
# inizi di un possesso
CANESTRO, RIMBALZO, RUBATA, RIMESSA, PERIODO = "canestro", "rimbalzo", "rubata", "rimessa", "periodo"
PALLA_MORTA = (CANESTRO, RIMESSA, PERIODO)   # ai palloni morti il tecnico può cambiare
UOMO, CAMBI, DROP, ZONA, PRESSING = "Uomo con aiuti", "Cambi su tutto", "Drop", "Zona", "Pressing a tutto campo"
SISTEMI = ("Pick and roll", "Motion offense", "Triangolo", "Princeton", "Corsa e tiro", "Gioco interno", "Cinque fuori")
DIFESE = (UOMO, CAMBI, DROP, ZONA, PRESSING)

# ---------------------------------------------------------------- numeri della taratura

CENTRO = 70.0                 # capacità «media» delle formule: le percentuali di base valgono a 70 contro 70

# LEG100: tempo e possessi
DURATA_SCHIERATO = 15.8       # s di un attacco schierato con ritmo 50: 15,8 × (1,15 − 0,30 × ritmo/100)
RITMO_DURATA = (1.15, 0.30)
QUOTA_IMPOSTAZIONE = 0.60     # parte della durata prima del primo duello
QUOTA_DUELLO = 0.30           # durata di ogni duello, come parte della durata
VARIAZIONE_DURATA = (0.55, 1.45)
DURATA_CONTROPIEDE = (4.0, 8.0)
RIPARTENZA_RIMBALZO = (1.0, 4.0)   # s per riorganizzarsi dopo un rimbalzo offensivo senza tiro immediato
DUE_PER_UNO = 35.0            # con meno di tanti secondi e il possesso si cerca il «due per uno»
ULTIMO_TIRO = 8.0             # con meno di tanti secondi si tira comunque
TENERE_PALLA = (1.0, 4.0)     # ultimo possesso del periodo: si tira con tanti secondi da giocare
DUELLI_MASSIMI = 4
OROLOGIO_BREVE = 6.0          # con meno di tanti secondi sui 24 si passa molto meno

# LEG102: contropiede
SCOPERTO = (0.5, 1.0)          # chi corre si scopre: contropiedi subiti × (0,5 + ritmo del tecnico / 100)
PARTENZA_CONTROPIEDE = {RUBATA: 0.55, RIMBALZO: 0.18, CANESTRO: 0.04, RIMESSA: 0.02, PERIODO: 0.0}
SCALA_CONTROPIEDE = 2.6
FERMATO = 0.25                # il contropiede si ferma e diventa attacco schierato
VELOCITA_CONTROPIEDE = 0.03   # per punto di velocità media (CAP020) sopra 65
RIENTRO = 0.025               # per punto di velocità media della difesa (CAP035) sopra 65
BONUS_CONTROPIEDE = 0.15      # logit in più sul tiro in corsa

# LEG103: tipi di gioco e uso
BASE_GIOCO = {PNR: 0.25, ISO: 0.17, POST: 0.08, BLOCCHI: 0.07, CIRCOLAZIONE: 0.38}
FILOSOFIA_GIOCO = {PNR: ("DIM05", 0.4, 1.2), ISO: ("DIM03", 0.4, 1.2), POST: ("DIM04", 0.2, 1.6),
                   BLOCCHI: ("DIM07", 0.5, 1.0), CIRCOLAZIONE: ("DIM06", 0.5, 1.0)}
SISTEMA_GIOCO = {
    "Pick and roll": {PNR: 1.35, CIRCOLAZIONE: 0.85},
    "Motion offense": {BLOCCHI: 1.3, CIRCOLAZIONE: 1.25, ISO: 0.7, PNR: 0.85},
    "Triangolo": {POST: 1.5, CIRCOLAZIONE: 1.2, BLOCCHI: 1.1, PNR: 0.6},
    "Princeton": {CIRCOLAZIONE: 1.3, BLOCCHI: 1.2, PNR: 0.6, ISO: 0.6},
    "Corsa e tiro": {PNR: 1.1},
    "Gioco interno": {POST: 1.8, PNR: 0.8},
    "Cinque fuori": {ISO: 1.3, CIRCOLAZIONE: 1.15, POST: 0.4},
}
SISTEMA_CONTROPIEDE = {"Corsa e tiro": 1.25, "Princeton": 0.85, "Triangolo": 0.9}
SISTEMA_TRE = {"Cinque fuori": 1.2, "Corsa e tiro": 1.1, "Gioco interno": 0.85, "Triangolo": 0.9}
PESO_QUINTETTO = 0.5          # quanto l'uso dei cinque in campo cambia la frequenza di un tipo di gioco
USO_RICEVE = {PIAZZATO: 0.4, TAGLI: 0.5, ROLLA: 0.7, BLOCCHI: 0.7, CONTROPIEDE: 0.6}   # esponente dell'uso
USO_TETTO = 4.0               # l'uso si comprime verso questo tetto: u / (1 + u / tetto)
K_USO = 0.13                 # uso: exp(K_USO × (capacità del tipo di gioco − 70)) × tendenza × compito
STELLE_FINALE = 1.2           # nei finali punto a punto: uso dei due migliori in campo
SEGUITO = {                   # dopo un passaggio con vantaggio: tipo di gioco di chi riceve
    PNR: ((ROLLA, 0.70), (PIAZZATO, 0.22), (TAGLI, 0.08)),
    ISO: ((PIAZZATO, 0.75), (TAGLI, 0.15), (BLOCCHI, 0.10)),
    POST: ((PIAZZATO, 0.75), (TAGLI, 0.25)),
    BLOCCHI: ((PIAZZATO, 0.80), (TAGLI, 0.20)),
    PIAZZATO: ((PIAZZATO, 0.80), (TAGLI, 0.20)),
    TAGLI: ((PIAZZATO, 0.85), (TAGLI, 0.15)),
    ROLLA: ((PIAZZATO, 0.85), (TAGLI, 0.15)),
    CIRCOLAZIONE: ((PIAZZATO, 0.70), (TAGLI, 0.15), (BLOCCHI, 0.15)),
    CONTROPIEDE: ((TAGLI, 0.5), (PIAZZATO, 0.5)),
}
ROLLATORE = (0.1, 0.25, 0.6, 1.2, 1.4)   # chi fa il blocco del pick and roll, per posizione (dal play al centro)

# LEG212: gerarchie (Schierato.uso, regia e finale, da schemi.py)
CARICO = 3.0                  # punti d'attacco persi nei duelli per logaritmo dell'uso in più (guadagnati se in meno)
# LEG223: chi marca la stella (il più forte dell'avversario tra i cinque in campo)
MARCA_ESTERNA = (0.4, 0.0, 0.6)   # quanto uno è adatto: difesa sull'uomo, in post e contestazione, su una stella esterna …
MARCA_LUNGA = (0.3, 0.3, 0.4)     # … e su un'ala grande o un centro
MARCA_DISTANZA = 3.0          # punti di difesa persi per ogni posizione di distanza dalla stella oltre la prima
MARCA_FATICA = 1.15           # chi la marca consuma più energia: per questo …
MARCA_RISPARMIO = 4.0         # … la propria stella marca l'altra solo se il migliore dopo di lei è peggio di 4 punti
# LEG224: raddoppio sulla stella
MAI, NORMALE, SPESSO = "mai", "normale", "spesso"
RADDOPPI = (MAI, NORMALE, SPESSO)
RADDOPPIO = (0.02, 0.2)       # normale: 0,02 per punto di valore sopra il secondo in campo, al più 0,2 …
RADDOPPIO_SPESSO = 0.20       # … e spesso: 0,2 in più
SCARICO_PASSAGGIO = (82.0, 1.2)   # chi riceve dal raddoppio e tira subito è più libero: punti di contestazione in meno
SCARICO_TIRO = (70.0, 4.0)        #  per punto di passaggio della stella e di tiro da tre medio dei quattro compagni …
SCARICO_MASSIMO = 30.0            #  … da −30 a +30
# LEG225: il tiro lasciato a un avversario
LASCIATO_USO = 1.4            # i compagni lo trovano più spesso: uso del tiro piazzato e dai blocchi
LASCIATO_CONTESTO = 12.0      # punti di contestazione in meno sui suoi tiri da fuori
LASCIATO_AIUTO = 4.0          # punti di difesa in più sugli altri quattro, nei duelli e in area …
LASCIATO_SOLO = 2.0           # … e in meno su di lui

REGIA = (1.6, 0.8, 1.1)       # chi porta palla: pick and roll e giro di palla, lui e i compagni; e almeno 1,1 volte
                              #  il compagno che ne ha di più, anche se non è il suo mestiere
USO_FINALE = 2.2              # chi tira nei finali punto a punto (al posto di STELLE_FINALE)

# LEG104: duello
SATURAZIONE = 14.0            # rendimenti decrescenti: la differenza conta K·S·tanh(d/S)
K_DUELLO = 0.05               # logit per punto di differenza tra attacco e difesa
BASE_DUELLO = {PNR: 0.0, ISO: -0.15, POST: -0.05, BLOCCHI: 0.0, PIAZZATO: 0.15, TAGLI: 0.1, ROLLA: 0.1,
               CONTROPIEDE: 0.9, SECONDI: 0.6, ALTRO: -1.0, CIRCOLAZIONE: -0.1}
VANTAGGIO_PASSAGGIO = 0.8     # logit in più nel duello di chi riceve dopo un passaggio con vantaggio
MARCATURA = 0.8               # sulla stella avversaria va chi la deve marcare (LEG223), invece del difensore del posto
K_VISIONE = 0.02              # logit nei duelli per punto di passaggio medio dei cinque in campo sopra 70
PESO_BLOCCO = 0.25            # punti d'attacco nel pick and roll e nei blocchi per punto di CAP024 del miglior bloccante
K_PASSAGGIO = 0.05            # in più per punto di passaggio del passatore sopra 70
PASSA_VANTAGGIO = {PNR: 0.45, ISO: 0.25, POST: 0.35, BLOCCHI: 0.25, PIAZZATO: 0.30, TAGLI: 0.10, ROLLA: 0.20,
                   CONTROPIEDE: 0.15, SECONDI: 0.0, ALTRO: 0.0}
PASSA_SENZA = {PNR: 0.55, ISO: 0.35, POST: 0.50, BLOCCHI: 0.45, PIAZZATO: 0.45, TAGLI: 0.30, ROLLA: 0.35,
               CONTROPIEDE: 0.30, SECONDI: 0.0, ALTRO: 0.0}
CONTESTO_VANTAGGIO = (-2.0, 24.0)   # contestazione in più con e senza vantaggio

# LEG105: spaziature
TIRATORE_VERO = (60.0, 40.0)  # CAP001 e TND001 minimi
SPAZIATURA = 0.08             # logit per tiratore oltre 2 nel pick and roll, nell'isolamento e nei tagli
AREA_CHIUSA = 0.15            # logit in meno per tiratore sotto 2 nei tiri in area
GIOCHI_SPAZIATURA = (PNR, ISO, TAGLI, ROLLA, POST)

# LEG106: difese
DIFESA_DUELLO = {ZONA: {ISO: -0.15, POST: -0.15, TAGLI: -0.15, ROLLA: -0.1, PIAZZATO: 0.15},
                 CAMBI: {PNR: -0.1, BLOCCHI: -0.15},
                 DROP: {ROLLA: -0.12},
                 PRESSING: {CONTROPIEDE: 0.15}}
DIFESA_TIRO = {ZONA: {FERRO: 0.85, VICINO: 0.9, TRE_ANGOLO: 1.15, TRE_FRONTALE: 1.15},
               DROP: {MEDIA: 1.3, FERRO: 0.85}}   # moltiplica le quote dei tiri (il drop solo per il portatore)
ZONA_CONTESTO = {TRE_ANGOLO: -3.0, TRE_FRONTALE: -3.0, FERRO: 4.0, VICINO: 4.0}
PRESSING_PALLE_PERSE = 0.25   # logit
COSTO_RISCHIO = 2.5           # la difesa aggressiva concede vantaggi: logit in più all'attacco per logit di palle perse
PRESSING_FALLI = 1.25
PRESSING_INTENSITA = 20.0

# LEG107: tiro
QUOTE_TIRO = {                # ferro, vicino, media, tre dall'angolo, tre frontale
    PNR: (0.30, 0.20, 0.20, 0.0, 0.30),
    ISO: (0.28, 0.17, 0.30, 0.0, 0.25),
    POST: (0.35, 0.55, 0.10, 0.0, 0.0),
    BLOCCHI: (0.10, 0.10, 0.25, 0.08, 0.47),
    PIAZZATO: (0.15, 0.05, 0.12, 0.29, 0.39),
    TAGLI: (0.85, 0.15, 0.0, 0.0, 0.0),
    ROLLA: (0.65, 0.15, 0.05, 0.02, 0.13),
    SECONDI: (0.85, 0.15, 0.0, 0.0, 0.0),
    CONTROPIEDE: (0.62, 0.08, 0.05, 0.09, 0.16),
    ALTRO: (0.0, 0.15, 0.40, 0.03, 0.42),
}
PERCENTUALE_BASE = {FERRO: 0.655, VICINO: 0.445, MEDIA: 0.42, TRE_ANGOLO: 0.385, TRE_FRONTALE: 0.355, DISPERATO: 0.05}
SATURAZIONE_TIRO = 18.0       # rendimenti decrescenti anche per il tiratore
K_TIRO = 0.02                # logit per punto di capacità del tiratore sopra 70
K_CONTESTO = 0.02            # logit per punto di contestazione sopra 70
TENDENZA_TIRO = 45.0          # tendenza (TND001, TND002) che lascia invariata la quota
ESPONENTE_TENDENZA_TIRO = 1.3
STOPPATA = {FERRO: 0.11, VICINO: 0.08, MEDIA: 0.028, TRE_ANGOLO: 0.012, TRE_FRONTALE: 0.012, DISPERATO: 0.0}
K_STOPPATA = 0.03
K_STOPPATORE = 0.02           # in area chi prova la stoppata: peso della posizione × exp(0,02·(protezione − 70))
STOPPATA_AREA = 1.125         # e la probabilità × questo: chi prova è in media meno forte, le stoppate restano quelle
FALLO_TIRO = {FERRO: 0.23, VICINO: 0.125, MEDIA: 0.045, TRE_ANGOLO: 0.02, TRE_FRONTALE: 0.02, DISPERATO: 0.0}
AIUTO_FALLO = 0.2
CANESTRO_CON_FALLO = 0.45     # probabilità di canestro, rispetto al tiro libero da contatto, quando c'è fallo
FRETTA_TRE = 2.0              # chi è sotto di più di 3 a meno di un minuto: quota dei tiri da tre
FRETTA_PAREGGIO = (30.0, 10.0)   # chi è sotto di 3 a meno di 30 secondi cerca il tiro da tre del pareggio
FRETTA_DUE = (24.0, 0.4)         # chi è sotto di 2 a meno di 24 secondi cerca il pareggio da due: tiri da tre × 0,4
CONTESTO_TIPO = {FERRO: -4.0, VICINO: -3.0, MEDIA: 0.0, TRE_ANGOLO: -2.0, TRE_FRONTALE: -2.0, DISPERATO: 0.0}
FORZATO_CONTESTO = 10.0       # tiro forzato a fine 24 o a fine periodo

# LEG108: tiri liberi
LIBERI = (0.39, 0.0058, 0.35, 0.95)   # base + pendenza × CAP006, tra minimo e massimo
FREDDEZZA_LIBERI = (50.0, 0.03)       # MEN sotto questa soglia: −0,03 negli ultimi due minuti punto a punto

# LEG109: rimbalzi
RIMBALZO_OFFENSIVO = 0.25
K_RIMBALZO = 0.03
RIMBALZO_LUNGO = 0.10         # logit in più dopo un tiro da tre
RIMBALZO_TENDENZA = 0.01      # per punto di TND008 media sopra 40
RIMBALZO_TECNICO = 0.004      # per punto della dimensione «rimbalzo offensivo» sopra 50
RIMBALZO_ZONA = 0.05
RIMBALZO_LIBERO = 0.13        # rimbalzo offensivo dopo l'ultimo libero sbagliato
SECONDO_TIRO = 0.5            # il rimbalzista offensivo tira subito
POSIZIONE_RIMBALZO = (0.55, 0.65, 0.9, 1.25, 1.5)   # vicinanza al canestro per posizione
K_RIMBALZISTA = 0.02            # chi prende il rimbalzo: pendenza sulla capacità
POSIZIONE_RIMBALZISTA = tuple(p ** 0.5 for p in POSIZIONE_RIMBALZO)   # e radice del peso di posizione

# LEG110: palle perse e recuperi
BASE_PALLE_PERSE = {PNR: -2.3, ISO: -2.45, POST: -2.2, BLOCCHI: -2.65, PIAZZATO: -2.95, TAGLI: -2.65, ROLLA: -2.55,
                    CONTROPIEDE: -2.05, SECONDI: -3.25, ALTRO: -2.25, CIRCOLAZIONE: -3.15}
K_PALLE_PERSE = (0.03, 0.012)   # per punto di sicurezza dell'attacco e di recuperi della difesa, attorno a 70
RISCHIO_RECUPERO = 0.01       # per punto di TND009 media dei difensori sopra 50
PRESSIONE_TECNICO = 0.005     # per punto della dimensione «pressione difensiva» sopra 50
RECUPERO = 0.55               # palla rubata
K_LADRO = 0.02                # chi ruba palla: exp(0,02·(recuperi − 70))
ESPONENTE_RISCHIO = 0.5       # × radice della tendenza al rischio (TND009)
SFONDAMENTO = 0.25            # delle palle perse senza recupero: fallo in attacco
VIOLAZIONE_24 = 1.0           # secondi sotto i quali il tiro forzato diventa violazione

# LEG111: falli
FALLO_DUELLO = {PNR: 0.032, ISO: 0.04, POST: 0.065, BLOCCHI: 0.04, PIAZZATO: 0.02, TAGLI: 0.032, ROLLA: 0.032,
                CONTROPIEDE: 0.055, SECONDI: 0.05, ALTRO: 0.016, CIRCOLAZIONE: 0.012}
FALLO_DIRETTO = 0.5          # il fallo lontano dal tiro lo fa il difensore diretto, altrimenti chi aiuta
FALLO_RIMBALZO = 0.02
FALLO_RIMBALZO_DIFESA = 0.6
PRUDENZA = (2, 0.27, 0.15)    # oltre 2 falli: −27% di falli per fallo in più, fino a 0,15
TECNICO = 0.004               # per fallo personale, × (1 + quanto MEN è sotto 50 / 50)
FISICITA_DUELLO = 0.004       # logit in meno all'attacco per punto di fisicità del tecnico sopra 50
ANTISPORTIVO = 0.003          # per fallo sul tiro, × (0,5 + fisicità del tecnico / 100)
# LEG060: espulsioni
TECNICI_ESPULSIONE = 2
FLAGRANTE_GRAVE = 0.15        # quota degli antisportivi che sono flagranti gravi: espulsione e squalifica

# LEG056: infortuni in partita, con rischio 1 (Schierato.rischio da salute.py; 0 = nessun infortunio)
INFORTUNIO_CONTATTO = 0.00095 # a ogni tiro in area, duello in post, rimbalzo preso o fallo subito
INFORTUNIO_SFORZO = 0.00024   # senza contatto, per minuto in campo, × (1 + (100 − energia)/50)

# LEG112: energia
ENERGIA_CAMPO = (0.9, 0.4, 1.4)   # −(0,9 + 0,4·intensità/100)·(1,4 − TEN/100) per minuto in campo
ENERGIA_PANCHINA = 1.8
MALUS_ENERGIA = (0.06, 5.0)

# LEG113: cambi e regola dei falli
ANTICIPO_USCITA = 90.0        # s di minuti in più del previsto prima di uscire
RITARDO_INGRESSO = 60.0       # s di minuti in meno del previsto prima di entrare
ENERGIA_USCITA = 60.0
ENERGIA_INGRESSO = 70.0
PESO_ENERGIA = 20.0           # s per punto di energia sotto la soglia
PESO_POSTO = 30.0             # s per punto di scarto di posizione nel posto da coprire
CAMBI_MASSIMI = 5
RIENTRO_FALLI = (0.05, 0.005, 0.35)   # chi è in problemi di falli rientra quando resta questa quota del periodo:
                                      # 0,05 + 0,005·(lettura della gara − 50), più 0,35 nel quarto quarto

# LEG114: finale
FALLO_SISTEMATICO = (40.0, 4, 8)   # a meno di 40 s chi è sotto da 4 a 8 punti fa fallo; sotto i 24 s da 1 a 8
FINALE_PUNTO_A_PUNTO = (120.0, 5)
FREDDEZZA = (50.0, 25.0, 2.0)      # CAP038: (capacità − 50) / 25 punti, al massimo ±2
CHIUSURA = (240.0, 10)             # ultimi 4 minuti con al massimo 10 punti di scarto: giocano i migliori
ANALISI_HACK = (70.0, 35.0)        # tecnico con analisi almeno 70: fallo sul pessimo tiratore di liberi
TENERE_VANTAGGIO = 1.5             # chi è avanti negli ultimi due minuti allunga il possesso

# LEG115: partita decisa
PARTITA_DECISA = (360.0, 20)

# LEG116: supplementari
FATICA_SUPPLEMENTARI = 1.25

# LEG117: assist
ASSIST_PASSAGGIO = {PIAZZATO: 0.93, TAGLI: 0.97, ROLLA: 0.93, BLOCCHI: 0.9, ISO: 0.4, POST: 0.55, PNR: 0.45,
                    ALTRO: 0.4, CONTROPIEDE: 0.7, SECONDI: 0.0}
ASSIST_SENZA = {BLOCCHI: 0.85, POST: 0.25, CONTROPIEDE: 0.55, PNR: 0.1, ISO: 0.03, PIAZZATO: 0.8, TAGLI: 0.85,
                ROLLA: 0.85, SECONDI: 0.0, ALTRO: 0.15}

# LEG119: effetto del punteggio (chi è avanti si rilassa, chi è sotto spinge)
K_PUNTEGGIO = 0.009
LIMITE_PUNTEGGIO = 25

# LEG118: fattore campo
CAMPO_DUELLO = 0.04
CAMPO_TIRO = 0.03

# LEG064: intesa in partita (punti d'attacco nel duello)
INTESA_CINQUE = (0.03, 1.5)   # (intesa media dei cinque − 50) × 0,03, al massimo ±1,5, nei giochi di squadra
INTESA_COPPIA = (0.02, 1.0)   # (intesa della coppia portatore-lungo − 50) × 0,02, al massimo ±1, nel pick and roll
GIOCHI_SQUADRA = (BLOCCHI, PIAZZATO, TAGLI, CONTROPIEDE)

# LEG071: cambio di difesa all'intervallo
LETTURA_CAMBIO = 85.0         # lettura della gara minima del tecnico (nel catalogo va da 72 a 97)
TIRI_CAMBIO = 8               # tiri da tre dell'avversario nel primo tempo, almeno
# LEG229: la zona a partita in corso, se l'utente la chiede: alla fine di ognuno dei primi tre quarti
PRESTO, DECIDE_LUI = "presto", "tecnico"
ZONE = (MAI, DECIDE_LUI, PRESTO)
TIRI_PRESTO = 6
# LEG228: pressing da sotto
PRESSING_DA = 420.0           # negli ultimi 7 minuti della partita …
PRESSING_SOTTO = (6, 19)      # … con tanti punti di svantaggio; si smette quando sono al massimo 2 o almeno 20
PRESSING_FINE = 2
PRESSING_RITMO = 0.85         # chi attacca contro il pressing arriva prima al tiro
PRESSING_SORPRESA = 5.0       # punti di difesa in più: per pochi minuti coglie di sorpresa
TRE_MALE, TRE_BENE = 0.30, 0.42   # sotto: si passa a zona; sopra, contro la zona: si torna a uomo


def sig(x):
    return 1.0 / (1.0 + math.exp(-x))


def logit(p):
    return math.log(p / (1.0 - p))


LOGIT_BASE = {k: logit(v) for k, v in PERCENTUALE_BASE.items()}
LOGIT_RIMBALZO = logit(RIMBALZO_OFFENSIVO)


def prudenza(g):
    """Chi è carico di falli difende con più prudenza (LEG111)."""
    soglia, quota, minimo = PRUDENZA
    return 1.0 if g.falli <= soglia else max(minimo, 1.0 - quota * (g.falli - soglia))


def tendenza(x):
    """Fattore di una tendenza da 0 a 100: 1 a 50, 0,18 a 5, 1,55 a 80."""
    return (x + 5.0) / 55.0


# ---------------------------------------------------------------- ingressi e uscite

@dataclass
class Schierato:
    """Un giocatore della rosa per il motore: valori di oggi e parte nella rotazione."""
    id: str
    nome: str
    posizione: str
    secondarie: tuple
    valore: float                 # valore di oggi nella posizione principale
    capacita: dict                # CAP001-CAP040 di oggi (con il delta delle aree)
    tendenze: dict                # TND001-TND012
    men: float = 50.0             # area MEN
    ten: float = 50.0             # area TEN
    compito: str = ""
    giochi: dict = field(default_factory=dict)   # moltiplicatori d'uso del compito per tipo di gioco
    minuti: float = 0.0           # minuti previsti
    posto: str | None = None      # posizione nel quintetto per i titolari
    bonus: float = 0.0            # punti su tutte le capacità (ritmo partita; adesione e morale con la tattica)
    energia: float = 100.0        # all'inizio: la condizione (LEG053)
    rischio: float = 0.0          # moltiplicatore degli infortuni in partita (LEG055); 0 = nessun infortunio
    recidiva: float = 1.0         # in più sugli infortuni senza contatto dopo una lesione muscolare (LEG058)
    escluso: bool = False         # l'utente lo vuole fuori: entra solo se non c'è nessun altro (LEG175)
    uso: float = 1.0              # moltiplicatore dell'uso secondo le gerarchie (LEG212)
    regia: bool = False           # porta palla lui
    finale: bool = False          # nei finali punto a punto la palla è sua


@dataclass
class Formazione:
    """Una squadra pronta per il motore: i titolari nell'ordine dei posti, poi le riserve nell'ordine della
    rotazione, poi chi non è nella rotazione."""
    nome: str
    giocatori: list
    dimensioni: dict              # DIM01-DIM11 del tecnico
    competenze: dict
    sistema: str
    difesa: str
    senza_ruoli: bool = False
    bonus: float = 0.0            # punti per tutti (morale e piano partita, tattica.py)
    prevenzione: float = 1.0      # moltiplicatore degli infortuni senza contatto (preparazione, LEG056)
    intesa: dict | None = None    # (a, b) → intesa della coppia, da intesa.py; None = senza intesa (LEG064)
    ritmo: float = 1.0            # moltiplica la durata dei possessi: piano partita (LEG070)
    punti_attacco: float = 0.0    # punti in duelli e tiri d'attacco: lo schema in uso (LEG211)
    punti_difese: dict | None = None   # difesa che il tecnico conosce → punti in duelli e tiri; None = le conosce tutte
    marcatore: str | None = None  # chi marca la stella avversaria (LEG223); None = il più adatto in campo
    raddoppio: str = NORMALE      # quanto raddoppiarla (LEG224)
    lasciato: str | None = None   # l'avversario a cui lasciare il tiro (LEG225)
    ultimi: tuple = ()            # chi vuole in campo l'utente nel finale (LEG227)
    pressing: bool = False        # pressing quando è sotto nel finale (LEG228)
    zona: str = DECIDE_LUI        # quando passa a zona a partita in corso (LEG229)
    punti_situazioni: dict | None = None   # punti di zona e pressing chiesti anche se il tecnico non li conosce


@dataclass
class Esito:
    punti: tuple                  # (casa, ospite)
    parziali: list                # [(casa, ospite)] per periodo
    supplementari: int
    squadre: tuple                # (statistiche della casa, dell'ospite)
    tabellino: tuple              # ({id: riga}, {id: riga})
    cronaca: list | None = None   # [(periodo, tempo, lato, tipo, testo)], lato 0 la casa e 1 l'ospite
    andamento: list | None = None   # [(secondi giocati, punti della casa, dell'ospite)] a ogni canestro


VOCI_SQUADRA = ("punti", "possessi", "t2f", "t2t", "t3f", "t3t", "tlf", "tlt", "rimbalzi_offensivi",
                "rimbalzi_difensivi", "assist", "recuperi", "stoppate", "palle_perse", "falli", "punti_contropiede",
                "punti_area", "punti_panchina", "massimo_vantaggio", "uscite_falli", "tecnici", "antisportivi",
                "falli_sistematici", "infortuni", "espulsioni", "cambi_difesa", "raddoppi", "pressing")


# ---------------------------------------------------------------- giocatore in partita

class InCampo:
    """Un giocatore in questa partita: valori composti calcolati una volta, energia, minuti e tabellino."""
    __slots__ = ("s", "id", "nome", "scala", "valore", "titolare", "m", "posto", "pen", "scarti", "carico",
                 "a", "u", "tiri", "cap_tiri", "d_pnr", "d_uomo", "d_post", "d_contesto", "d_ferro", "d_aiuto",
                 "d_recupero", "d_transizione", "sicurezza", "passaggio", "rimb_off", "rimb_dif", "peso_rimbalzo", "libero",
                 "freddezza", "fallo_subito", "fallo_fatto", "rischio", "t3", "t_media", "t_passa", "t_rimbalzo",
                 "t_contropiede", "velocita", "tiratore", "men", "passaggi", "pesi",
                 "e0", "t0", "ritmo_energia", "in_campo", "entrato", "secondi", "falli", "fuori",
                 "fragilita", "sforzo", "controllo", "infortunio", "tecnici", "espulso", "flagrante",
                 "punti", "t2f", "t2t", "t3f", "t3t", "tlf", "tlt", "ro", "rd", "ast", "rec", "stp", "pp", "fs",
                 "ss", "piu_meno", "partenze")

    def __init__(self, s, bonus_squadra):
        self.s, self.id, self.nome = s, s.id, s.nome
        self.scala = c.SCALA[s.posizione] - 1
        self.valore = s.valore
        self.titolare = s.posto is not None
        self.m = s.minuti * 60.0
        self.posto = s.posto or s.posizione
        self.pen = 0.0
        self.scarti = c.scarti(s.posizione, tuple(s.secondarie))
        b = s.bonus + bonus_squadra
        k = {codice: v + b for codice, v in s.capacita.items()}
        t = s.tendenze
        self.men = s.men
        # attacco per tipo di gioco
        a = {PNR: 0.5 * k["CAP016"] + 0.25 * k["CAP014"] + 0.25 * k["CAP015"],
             ISO: 0.4 * k["CAP015"] + 0.3 * k["CAP005"] + 0.3 * k["CAP014"],
             POST: 0.5 * k["CAP010"] + 0.3 * k["CAP011"] + 0.2 * k["CAP012"],
             BLOCCHI: 0.6 * k["CAP003"] + 0.4 * k["CAP021"],
             ROLLA: 0.6 * max(k["CAP022"], k["CAP023"]) + 0.4 * k["CAP024"],
             PIAZZATO: 0.6 * k["CAP001"] + 0.2 * k["CAP004"] + 0.2 * k["CAP015"],
             TAGLI: 0.6 * k["CAP021"] + 0.4 * k["CAP008"],
             CONTROPIEDE: 0.5 * k["CAP020"] + 0.25 * k["CAP008"] + 0.25 * k["CAP035"],
             SECONDI: k["CAP013"],
             ALTRO: 0.5 * k["CAP005"] + 0.5 * k["CAP002"]}
        self.a = a
        # uso per tipo di gioco: capacità, tendenza e compito
        g = s.giochi
        fattori = {PNR: tendenza(t["TND004"]), ISO: tendenza(t["TND003"]), POST: tendenza(t["TND005"]),
                   BLOCCHI: tendenza(t["TND012"]) * math.sqrt(tendenza(t["TND001"])),
                   ROLLA: ROLLATORE[self.scala], PIAZZATO: tendenza(t["TND001"]), TAGLI: tendenza(t["TND012"]),
                   CONTROPIEDE: tendenza(t["TND007"]), SECONDI: 1.0, ALTRO: 1.0}
        self.u = {}
        for tipo in a:
            u = (math.exp(K_USO * (a[tipo] - CENTRO)) * fattori[tipo] * g.get(tipo, 1.0)) ** USO_RICEVE.get(tipo, 1.0)
            self.u[tipo] = u / (1.0 + u / USO_TETTO) * s.uso   # le stelle non prendono tutti i palloni
        self.carico = CARICO * math.log(s.uso)      # più palloni, difese più attente (LEG212)
        # capacità di tiro per tipo di gioco e tipo di tiro
        ferro = 0.55 * k["CAP008"] + 0.45 * k["CAP009"]
        gancio = 0.5 * k["CAP010"] + 0.5 * k["CAP011"]
        floater = k["CAP007"]
        media_piedi, media_palleggio = k["CAP004"], k["CAP005"]
        tre_piedi, tre_palleggio, tre_blocchi, tre_pop = k["CAP001"], k["CAP002"], k["CAP003"], k["CAP023"]
        self.tiri = self.cap_tiri = {
            PNR: (ferro, floater, media_palleggio, tre_palleggio),
            ISO: (ferro, floater, media_palleggio, tre_palleggio),
            POST: (ferro, gancio, 0.5 * gancio + 0.5 * media_piedi, tre_piedi),
            BLOCCHI: (ferro, floater, media_piedi, tre_blocchi),
            PIAZZATO: (ferro, floater, media_piedi, tre_piedi),
            TAGLI: (ferro, floater, media_piedi, tre_piedi),
            ROLLA: (ferro, 0.5 * floater + 0.5 * gancio, media_piedi, tre_pop),
            SECONDI: (0.7 * k["CAP013"] + 0.3 * k["CAP009"], gancio, media_piedi, tre_piedi),
            CONTROPIEDE: (0.6 * ferro + 0.4 * k["CAP020"], floater, media_palleggio, tre_piedi),
            ALTRO: (ferro, floater, media_palleggio, tre_palleggio),
        }
        # difesa
        self.d_pnr = 0.6 * k["CAP030"] + 0.4 * k["CAP028"]
        self.d_uomo, self.d_post, self.d_contesto = difesa_persona(k)
        self.d_ferro = k["CAP032"]
        self.d_aiuto = k["CAP031"]
        self.d_recupero = k["CAP029"]
        self.d_transizione = 0.5 * k["CAP035"] + 0.5 * k["CAP031"]
        self.velocita = k["CAP035"]
        self.sicurezza = 0.5 * k["CAP014"] + 0.5 * k["CAP019"]
        self.passaggio = k["CAP017"]
        self.passaggi = {PNR: 0.5 * k["CAP016"] + 0.5 * k["CAP017"], POST: k["CAP018"], ROLLA: k["CAP018"]}
        self.rimb_off = k["CAP025"]
        self.rimb_dif = 0.6 * k["CAP026"] + 0.4 * k["CAP027"]
        self.peso_rimbalzo = POSIZIONE_RIMBALZO[self.scala]
        base, pendenza, minimo, massimo = LIBERI
        self.libero = max(minimo, min(massimo, base + pendenza * s.capacita["CAP006"]))
        soglia, scala, limite = FREDDEZZA
        self.freddezza = max(-limite, min(limite, (s.capacita["CAP038"] - soglia) / scala))
        self.fallo_subito = math.exp(0.02 * (k["CAP012"] - CENTRO)) * (0.6 + 0.8 * t["TND011"] / 100.0)
        self.fallo_fatto = 0.7 + 0.6 * t["TND010"] / 100.0
        self.rischio = t["TND009"]
        self.t3, self.t_media, self.t_passa = t["TND001"], t["TND002"], t["TND006"]
        self.t_rimbalzo, self.t_contropiede = t["TND008"], t["TND007"]
        self.tiratore = s.capacita["CAP001"] >= TIRATORE_VERO[0] and t["TND001"] >= TIRATORE_VERO[1]
        # quanto pesa tra i cinque in campo: rimbalzo in attacco e in difesa, falli in area, stoppate, recuperi, passaggi
        rimbalzista = POSIZIONE_RIMBALZISTA[self.scala]
        self.pesi = (rimbalzista * math.exp(K_RIMBALZISTA * (self.rimb_off - CENTRO)) * tendenza(self.t_rimbalzo),
                     rimbalzista * math.exp(K_RIMBALZISTA * (self.rimb_dif - CENTRO)),
                     self.peso_rimbalzo * math.exp(0.08 * (self.d_ferro - CENTRO)),
                     self.peso_rimbalzo * math.exp(K_STOPPATORE * (self.d_ferro - CENTRO)),
                     math.exp(K_LADRO * (self.d_recupero - CENTRO)) * tendenza(self.rischio) ** ESPONENTE_RISCHIO,
                     math.exp(0.05 * (self.passaggio - CENTRO)) * tendenza(self.t_passa))
        # energia, minuti, falli
        self.e0, self.t0, self.ritmo_energia = s.energia, 0.0, 0.0
        self.in_campo, self.entrato, self.secondi = False, 0.0, 0.0
        self.falli, self.fuori = 0, False
        self.fragilita = s.rischio
        self.sforzo = INFORTUNIO_SFORZO * s.rischio * s.recidiva / 60.0   # per secondo, senza energia e prevenzione
        self.controllo, self.infortunio = 0.0, None
        self.tecnici, self.espulso, self.flagrante = 0, False, False
        self.punti = self.t2f = self.t2t = self.t3f = self.t3t = self.tlf = self.tlt = 0
        self.ro = self.rd = self.ast = self.rec = self.stp = self.pp = self.fs = self.ss = self.piu_meno = 0
        self.partenze = 0

    def energia(self, adesso):
        if self.in_campo:
            return self.e0 - self.ritmo_energia * (adesso - self.t0) / 60.0
        return min(100.0, self.e0 + ENERGIA_PANCHINA * (adesso - self.t0) / 60.0)

    def ancora(self, adesso):
        self.e0 = self.energia(adesso)
        self.t0 = adesso

    def malus(self, adesso):
        """Punti persi per la fatica e per il posto fuori ruolo (pen è negativa)."""
        quota, massimo = MALUS_ENERGIA
        if self.in_campo:
            manca = 100.0 - (self.e0 - self.ritmo_energia * (adesso - self.t0) / 60.0)
        else:
            manca = 100.0 - self.energia(adesso)
        punti = quota * manca if manca > 0.0 else 0.0
        return (massimo if punti > massimo else punti) - self.pen

    def marca(self, stella):
        """LEG223: quanto è adatto a marcare questa stella."""
        uomo, post, contesto = pesi_marca(stella)
        return uomo * self.d_uomo + post * self.d_post + contesto * self.d_contesto + self.pen - fuori_misura(self, stella)

    def giocati(self, adesso):
        return self.secondi + (adesso - self.entrato if self.in_campo else 0.0)

    def riga(self, adesso):
        tiri_f, tiri_t = self.t2f + self.t3f, self.t2t + self.t3t
        rimbalzi = self.ro + self.rd
        valutazione = (self.punti + rimbalzi + self.ast + self.rec + self.stp + self.fs - (tiri_t - tiri_f)
                       - (self.tlt - self.tlf) - self.pp - self.ss - self.falli)
        return {"nome": self.nome, "minuti": round(self.giocati(adesso) / 60.0, 1), "titolare": self.titolare,
                "punti": self.punti, "t2f": self.t2f, "t2t": self.t2t, "t3f": self.t3f, "t3t": self.t3t,
                "tlf": self.tlf, "tlt": self.tlt, "rimbalzi_offensivi": self.ro, "rimbalzi_difensivi": self.rd,
                "assist": self.ast, "recuperi": self.rec, "stoppate": self.stp, "palle_perse": self.pp,
                "falli": self.falli, "falli_subiti": self.fs, "stoppate_subite": self.ss, "piu_meno": self.piu_meno,
                "valutazione": valutazione, "infortunio": self.infortunio, "tecnici": self.tecnici,
                "espulso": self.espulso, "flagrante_grave": self.flagrante}


# ---------------------------------------------------------------- squadra in partita

def con_regia(giocatori, pesi, regista):
    """LEG212: i pesi (pick and roll o passaggi) quando la palla la porta il regista scelto."""
    suo, altri, minimo = REGIA
    nuovi = [p * (suo if g is regista else altri) for g, p in zip(giocatori, pesi)]
    i = giocatori.index(regista)
    nuovi[i] = max([nuovi[i]] + [minimo * p for k, p in enumerate(nuovi) if k != i])
    return nuovi


class Lato:
    """Una squadra in questa partita: giocatori, quintetto in campo, valori del quintetto e statistiche."""

    def __init__(self, f, casa, avversaria_difesa):
        self.f, self.nome, self.casa = f, f.nome, casa
        self.marcatore = self.lasciato = self.prima_del_pressing = None   # LEG223, LEG225, LEG228
        self.fuori_misura = self.raddoppio = self.scarico = self.aiuti = 0.0
        self.giocatori = [InCampo(s, f.bonus) for s in f.giocatori]
        self.salute = any(g.fragilita > 0 for g in self.giocatori)
        self.prevenzione = f.prevenzione
        self.dim = f.dimensioni
        self.comp = f.competenze
        self.senza_ruoli = f.senza_ruoli
        d = self.dim
        self.con_difesa(f.difesa)
        self.contatto = FISICITA_DUELLO * (d["DIM11"] - 50.0)
        self.passaggio_tecnico = 0.75 + 0.5 * d["DIM06"] / 100.0
        self.ritmo = f.ritmo * (RITMO_DURATA[0] - RITMO_DURATA[1] * d["DIM01"] / 100.0)
        self.intesa = f.intesa
        self.intesa_cinque, self.bloccante = 0.0, None
        self.contropiede = (SCALA_CONTROPIEDE * (0.5 + d["DIM01"] / 100.0)
                            * SISTEMA_CONTROPIEDE.get(f.sistema, 1.0))
        self.rientro = 0.6 + 0.8 * d["DIM10"] / 100.0       # chi va a rimbalzo offensivo rientra peggio
        self.scoperto = SCOPERTO[0] + SCOPERTO[1] * d["DIM01"] / 100.0
        self.tre_tecnico = (0.6 + 0.8 * d["DIM02"] / 100.0) * SISTEMA_TRE.get(f.sistema, 1.0)
        self.media_tecnico = 0.6 + 0.8 * d["DIM08"] / 100.0
        self.rimbalzo_tecnico = RIMBALZO_TECNICO * (d["DIM10"] - 50.0)
        self.base_gioco = {}
        for tipo, peso in BASE_GIOCO.items():
            dim, minimo, ampiezza = FILOSOFIA_GIOCO[tipo]
            self.base_gioco[tipo] = (peso * (minimo + ampiezza * d[dim] / 100.0)
                                     * SISTEMA_GIOCO.get(f.sistema, {}).get(tipo, 1.0))
        self.punti_attacco = f.punti_attacco
        self.regia = next((g for g in self.giocatori if g.s.regia), None)
        self.finale = next((g for g in self.giocatori if g.s.finale), None)
        if self.regia is not None:
            for g, p in zip(self.giocatori, con_regia(self.giocatori, [g.u[PNR] for g in self.giocatori], self.regia)):
                g.u[PNR] = p
        self.lettura = self.comp.get("lettura_gara", 50.0)
        self.analisi = self.comp.get("analisi", 50.0)
        self.prima = max(self.giocatori, key=lambda g: (g.m > 0, g.valore))   # la stella della squadra
        self.quote = {}      # difesa avversaria → quote di tiro di ogni giocatore
        self.contro(avversaria_difesa)
        self.campo = []
        self.punti = 0
        self.falli_periodo = 0
        self.falli_finale = 0
        self.stat = {v: 0 for v in VOCI_SQUADRA}
        self.tipi = {t: [0, 0] for t in TIPI_GIOCO}          # possessi finiti, punti
        self.tiri = {t: [0, 0, 0] for t in TIPI_TIRO}         # tentati, segnati, stoppati
        self.parziali = []

    def con_difesa(self, difesa):
        """Quello che dipende dalla difesa in uso: intensità, falli, pressione e punti dello schema (LEG106, LEG211)."""
        d, f = self.dim, self.f
        self.difesa = difesa
        self.intensita = intensita_difesa(d, difesa)
        self.fisicita = (0.85 + 0.3 * d["DIM11"] / 100.0) * (PRESSING_FALLI if difesa == PRESSING else 1.0)
        self.pressione = PRESSIONE_TECNICO * (d["DIM09"] - 50.0) + (PRESSING_PALLE_PERSE if difesa == PRESSING else 0.0)
        note, altre = f.punti_difese or {}, f.punti_situazioni or {}
        self.punti_difesa = note.get(difesa, altre.get(difesa, 0.0))

    def contro(self, difesa):
        """Quote di tiro di ogni giocatore contro questa difesa."""
        if difesa not in self.quote:
            mod = DIFESA_TIRO.get(difesa, {})
            self.quote[difesa] = [self.quote_tiro(g, mod, difesa) for g in self.giocatori]
        for g, tiri in zip(self.giocatori, self.quote[difesa]):
            g.tiri = tiri

    def accoppia(self, A):
        """Contro i cinque di A in campo ora: chi marca la stella, quanto raddoppiarla e a chi si lascia il tiro."""
        stella = A.stella
        scelto = next((g for g in self.campo if g.id == self.f.marcatore), None) if self.f.marcatore else None
        self.marcatore = scelto or max(self.campo, key=lambda g: g.marca(stella) - (MARCA_RISPARMIO if g is self.stella
                                                                                     else 0.0))
        self.fuori_misura = fuori_misura(self.marcatore, stella)
        pendenza, massimo = RADDOPPIO
        quota = max(0.0, min(massimo, pendenza * (stella.valore - A.secondo)))
        if stella is A.prima:          # la scelta vale per la stella vera: quando riposa si torna al normale
            quota = {MAI: 0.0, SPESSO: quota + RADDOPPIO_SPESSO}.get(self.f.raddoppio, quota)
        self.raddoppio = quota
        altri = [g.s.capacita["CAP001"] for g in A.campo if g is not stella]
        self.scarico = max(-SCARICO_MASSIMO, min(SCARICO_MASSIMO, SCARICO_PASSAGGIO[1] * (
            stella.passaggio - SCARICO_PASSAGGIO[0]) + SCARICO_TIRO[1] * (sum(altri) / len(altri) - SCARICO_TIRO[0])))
        self.lasciato = next((g for g in A.campo if g.id == self.f.lasciato), None) if self.f.lasciato else None
        self.aiuti = LASCIATO_AIUTO if self.lasciato is not None else 0.0

    def quote_tiro(self, g, mod, difesa):
        """Per ogni tipo di gioco: elenco cumulativo di (soglia, tipo di tiro, capacità)."""
        f3 = ((g.t3 + 2.0) / (TENDENZA_TIRO + 2.0)) ** ESPONENTE_TENDENZA_TIRO * self.tre_tecnico
        fm = ((g.t_media + 2.0) / (TENDENZA_TIRO + 2.0)) ** ESPONENTE_TENDENZA_TIRO * self.media_tecnico
        esito = {}
        for tipo, quote in QUOTE_TIRO.items():
            capacita = g.cap_tiri[tipo]
            pesi = [quote[0], quote[1], quote[2] * fm, quote[3] * f3, quote[4] * f3]
            tipi = (FERRO, VICINO, MEDIA, TRE_ANGOLO, TRE_FRONTALE)
            for i, t in enumerate(tipi):
                if t in mod and (difesa != DROP or tipo == PNR):
                    pesi[i] *= mod[t]
            totale = sum(pesi) or 1.0
            cumulata, righe = 0.0, []
            for t, p, cap in zip(tipi, pesi, capacita + (capacita[3],)):
                if p > 0:
                    cumulata += p / totale
                    righe.append((cumulata, t, cap))
            esito[tipo] = righe
        return esito

    def aggiorna_quintetto(self):
        """Valori del quintetto in campo, ricalcolati a ogni cambio (senza la fatica)."""
        campo = self.campo
        if self.senza_ruoli:
            campo.sort(key=lambda g: g.scala)
        self.tiratori = sum(1 for g in campo if g.tiratore)
        self.uso_gioco = {}
        for tipo in BASE_GIOCO:
            if tipo == CIRCOLAZIONE:
                somma = sum(tendenza(g.t_passa) for g in campo)
            else:
                somma = sum(g.u[tipo] for g in campo)
            self.uso_gioco[tipo] = self.base_gioco[tipo] * (somma / c.IN_CAMPO) ** PESO_QUINTETTO
        self.uso_totale = sum(self.uso_gioco.values())
        self.protezione = 0.6 * max(g.d_ferro + g.pen for g in campo) + 0.4 * sum(g.d_ferro + g.pen
                                                                               for g in campo) / c.IN_CAMPO
        self.aiuto = sum(g.d_aiuto + g.pen for g in campo) / c.IN_CAMPO
        self.recuperi = sum(g.d_recupero + g.pen for g in campo) / c.IN_CAMPO
        self.rischio = sum(g.rischio for g in campo) / c.IN_CAMPO
        self.transizione = sum(g.d_transizione + g.pen for g in campo) / c.IN_CAMPO
        self.velocita = sum(g.velocita for g in campo) / c.IN_CAMPO
        self.corsa = (sum(g.a[CONTROPIEDE] for g in campo) / c.IN_CAMPO,
                      sum(tendenza(g.t_contropiede) for g in campo) / c.IN_CAMPO)
        peso = sum(g.peso_rimbalzo for g in campo)
        self.rimb_off = sum((g.rimb_off + g.pen) * g.peso_rimbalzo for g in campo) / peso
        self.rimb_dif = sum((g.rimb_dif + g.pen) * g.peso_rimbalzo for g in campo) / peso
        self.va_a_rimbalzo = sum(g.t_rimbalzo for g in campo) / c.IN_CAMPO
        (self.pesi_rimb_off, self.pesi_rimb_dif, self.pesi_ferro, self.pesi_stoppatore, self.pesi_recupero,
         self.pesi_passaggio) = map(list, zip(*[g.pesi for g in campo]))
        if self.regia in campo:
            self.pesi_passaggio = con_regia(campo, self.pesi_passaggio, self.regia)
        self.migliori, self.uso_finale = sorted(campo, key=lambda g: -g.valore)[:2], STELLE_FINALE
        if self.finale in campo:
            self.migliori, self.uso_finale = [self.finale], USO_FINALE
        self.stella = max(campo, key=lambda g: g.valore)
        self.secondo = max(g.valore for g in campo if g is not self.stella)
        self.visione = K_VISIONE * (sum(g.passaggio + g.pen for g in campo) / c.IN_CAMPO - CENTRO)
        lunghi = [g for g in campo if g.scala >= 2] or campo
        self.bloccante = max(lunghi, key=lambda g: g.s.capacita["CAP024"] + g.pen)
        self.blocco = PESO_BLOCCO * (self.bloccante.s.capacita["CAP024"] + self.bloccante.pen - CENTRO)
        if self.intesa is not None:
            ids = [g.id for g in campo]
            coppie = [self.intesa.get((a, b) if a < b else (b, a), 50.0)
                      for k, a in enumerate(ids) for b in ids[k + 1:]]
            k, massimo = INTESA_CINQUE
            self.intesa_cinque = max(-massimo, min(massimo, k * (sum(coppie) / len(coppie) - 50.0)))

    def intesa_coppia(self, a, b):
        """LEG064: punti d'attacco della coppia portatore-lungo nel pick and roll."""
        if self.intesa is None or a is None or b is None or a is b:
            return 0.0
        k, massimo = INTESA_COPPIA
        v = self.intesa.get((a.id, b.id) if a.id < b.id else (b.id, a.id), 50.0)
        return max(-massimo, min(massimo, k * (v - 50.0)))


def difesa_persona(k):
    """Dalle capacità la difesa sull'uomo, in post e nel contestare i tiri."""
    return 0.8 * k["CAP028"] + 0.2 * k["CAP029"], 0.8 * k["CAP033"] + 0.2 * k["CAP031"], k["CAP034"]


def pesi_marca(stella):
    """LEG223: quanto conta ognuna delle tre difese per marcare questa stella. scala da 0 (playmaker) a 4 (centro)."""
    return MARCA_ESTERNA if stella.scala <= 2 else MARCA_LUNGA


def fuori_misura(g, stella):
    """LEG223: punti di difesa persi da chi marca una stella di un'altra taglia: niente fino a una posizione di distanza."""
    return MARCA_DISTANZA * max(0, abs(g.scala - stella.scala) - 1)


def intensita_difesa(dimensioni, difesa):
    """LEG112: media di pressione difensiva e fisicità del tecnico, +20 con il pressing (al massimo 100)."""
    intensita = (dimensioni["DIM09"] + dimensioni["DIM11"]) / 2.0 + (PRESSING_INTENSITA if difesa == PRESSING else 0.0)
    return min(100.0, intensita)


def scegli(pesi, r):
    """Indice estratto in proporzione ai pesi."""
    x = r * sum(pesi)
    for i, p in enumerate(pesi):
        x -= p
        if x < 0:
            return i
    return len(pesi) - 1


# ---------------------------------------------------------------- partita

class Partita:
    def __init__(self, casa, ospite, seme, neutro=False, playoff=False, registro=False):
        self.rng = random.Random(seme)
        self.r = self.rng.random
        self.casa = Lato(casa, True, ospite.difesa)
        self.ospite = Lato(ospite, False, casa.difesa)
        for A, D in ((self.casa, ospite), (self.ospite, casa)):   # LEG225: chi è lasciato libero riceve di più
            for g in A.giocatori:
                if D.lasciato is not None and g.id == D.lasciato:
                    g.u[PIAZZATO] *= LASCIATO_USO
                    g.u[BLOCCHI] *= LASCIATO_USO
        self.neutro, self.playoff = neutro, playoff
        self.cronaca = [] if registro else None
        self.andamento = [] if registro else None
        self.periodo = 0
        self.tempo = 0.0           # secondi che restano nel periodo
        self.adesso = 0.0          # secondi giocati dall'inizio
        self.fatica = 1.0

    # -------------------------------------------- utilità
    def altra(self, s):
        return self.ospite if s is self.casa else self.casa

    def campo_a_favore(self, s, peso):
        if self.neutro:
            return 0.0
        return peso if s.casa else -peso

    def nota(self, s, tipo, testo):
        """Un evento della cronaca (solo con il registro): non estrae niente, la partita resta la stessa."""
        if self.cronaca is not None:
            resto = max(0.0, self.tempo)
            self.cronaca.append((self.periodo, f"{int(resto // 60)}:{int(resto % 60):02d}",
                                 0 if s is self.casa else 1, tipo, testo))

    def passa(self, dt):
        dt = min(dt, self.tempo)
        self.tempo -= dt
        self.adesso += dt

    def punteggio(self, A, D):
        """LEG119: logit in più per l'attacco secondo lo svantaggio (in meno se è avanti)."""
        return K_PUNTEGGIO * max(-LIMITE_PUNTEGGIO, min(LIMITE_PUNTEGGIO, D.punti - A.punti))

    def fretta(self, A, D):
        """LEG114: quota dei tiri da tre di chi è sotto nel finale (1 se non c'è fretta)."""
        if self.periodo < c.QUARTI:
            return 1.0
        sotto = D.punti - A.punti
        if sotto == 3 and self.tempo < FRETTA_PAREGGIO[0]:
            return FRETTA_PAREGGIO[1]
        if sotto == 2 and self.tempo < FRETTA_DUE[0]:
            return FRETTA_DUE[1]
        if sotto > 3 and self.tempo < 60.0:
            return FRETTA_TRE
        return 1.0

    def finale(self):
        return self.periodo >= c.QUARTI and self.tempo <= FINALE_PUNTO_A_PUNTO[0]

    def punto_a_punto(self):
        return self.finale() and abs(self.casa.punti - self.ospite.punti) <= FINALE_PUNTO_A_PUNTO[1]

    # -------------------------------------------- partita intera
    def gioca(self):
        casa, ospite = self.casa, self.ospite
        for s in (casa, ospite):
            self.entra_quintetto(s)
        self.accoppia()
        palla_a_due = casa if self.r() < 0.5 else ospite
        while True:
            self.periodo += 1
            supplementare = self.periodo > c.QUARTI
            if supplementare:
                if casa.punti != ospite.punti:
                    self.periodo -= 1
                    break
                self.fatica = FATICA_SUPPLEMENTARI
                for s in (casa, ospite):
                    for g in s.giocatori:
                        g.ancora(self.adesso)
                        if g.in_campo:
                            g.ritmo_energia = self.ritmo_energia(s, g)
                attacco = casa if self.r() < 0.5 else ospite
            elif self.periodo in (1, c.QUARTI):
                attacco = palla_a_due
            else:
                attacco = self.altra(palla_a_due)
            self.tempo = c.SECONDI_SUPPLEMENTARE if supplementare else c.SECONDI_QUARTO
            for s in (casa, ospite):
                s.falli_periodo = s.falli_finale = 0
                s.inizio_periodo = s.punti
                if s.prima_del_pressing is not None:
                    self.fine_pressing(s)
            self.nota(attacco, "periodo", f"inizio del {self.nome_periodo()}")
            inizio, precedente = PERIODO, None
            while self.tempo > 0:
                if attacco is not precedente:
                    attacco.stat["possessi"] += 1
                precedente = attacco
                attacco, inizio = self.possesso(attacco, self.altra(attacco), inizio)
            for s in (casa, ospite):
                s.parziali.append(s.punti - s.inizio_periodo)
            self.nota(casa, "periodo", f"fine del {self.nome_periodo()}: {casa.punti}-{ospite.punti}")
            if self.periodo < c.QUARTI:
                self.cambio_difesa()
            if self.periodo >= c.QUARTI and casa.punti != ospite.punti:
                break
        return self.esito()

    def cambio_difesa(self):
        """LEG071: all'intervallo un tecnico con lettura della gara alta passa a zona se l'avversario tira male da
        tre, o torna a uomo se contro la sua zona l'avversario tira bene; solo con una difesa che conosce (LEG209).
        LEG229: se l'utente la chiede «presto» lo fa ogni tecnico alla fine di ognuno dei primi tre quarti, anche senza
        conoscere la zona; con «mai» nessuno."""
        intervallo = self.periodo == c.QUARTI // 2
        for D in (self.casa, self.ospite):
            A, quando = self.altra(D), D.f.zona
            if quando == MAI or quando == DECIDE_LUI and (not intervallo or D.lettura < LETTURA_CAMBIO):
                continue
            if A.stat["t3t"] < (TIRI_PRESTO if quando == PRESTO else TIRI_CAMBIO):
                continue
            quota = A.stat["t3f"] / A.stat["t3t"]
            if D.difesa in (UOMO, CAMBI, DROP) and quota < TRE_MALE:
                nuova = ZONA
            elif D.difesa == ZONA and quota > TRE_BENE:
                nuova = UOMO
            else:
                continue
            note = D.f.punti_difese
            if note is not None and nuova not in note and not (nuova == ZONA and quando == PRESTO):
                nuova = next((d for d in (CAMBI, DROP) if nuova == UOMO and d in note), None)
                if nuova is None:
                    continue
            self.usa_difesa(D, nuova)
            D.stat["cambi_difesa"] += 1
            momento = "all'intervallo" if intervallo else f"dopo il {self.nome_periodo()}"
            self.nota(D, "difesa", f"{momento} passa alla difesa «{nuova}»")

    def usa_difesa(self, D, nuova):
        """D cambia difesa a partita in corso."""
        D.con_difesa(nuova)
        self.altra(D).contro(nuova)
        for g in D.campo:
            g.ancora(self.adesso)
            g.ritmo_energia = self.ritmo_energia(D, g)

    def pressing(self, D):
        """LEG228: chi è sotto nel finale passa al pressing, e torna alla sua difesa quando ha ricucito o non serve più."""
        sotto = self.altra(D).punti - D.punti
        minimo, massimo = PRESSING_SOTTO
        if D.prima_del_pressing is not None:
            if sotto <= PRESSING_FINE or sotto > massimo:
                self.fine_pressing(D)
        elif minimo <= sotto <= massimo and D.difesa != PRESSING:
            D.prima_del_pressing = D.difesa
            self.usa_difesa(D, PRESSING)
            D.punti_difesa += PRESSING_SORPRESA
            D.stat["pressing"] += 1
            self.nota(D, "difesa", f"sotto di {sotto} passa al pressing a tutto campo")

    def fine_pressing(self, D):
        self.usa_difesa(D, D.prima_del_pressing)
        D.prima_del_pressing = None

    def accoppia(self):
        """LEG223: dopo i cambi si rifanno le marcature; chi marca la stella fa più fatica."""
        for D in (self.casa, self.ospite):
            prima = D.marcatore
            D.accoppia(self.altra(D))
            if D.marcatore is not prima:
                for g in (prima, D.marcatore):
                    if g is not None and g.in_campo:
                        g.ancora(self.adesso)
                        g.ritmo_energia = self.ritmo_energia(D, g)

    def nome_periodo(self):
        if self.periodo <= c.QUARTI:
            return f"{self.periodo}º quarto"
        return f"{self.periodo - c.QUARTI}º supplementare"

    def esito(self):
        casa, ospite = self.casa, self.ospite
        for s in (casa, ospite):
            s.stat["punti"] = s.punti
            for g in s.giocatori:
                if g.in_campo:
                    g.secondi += self.adesso - g.entrato
                    g.entrato = self.adesso
        tabellino = tuple({g.id: g.riga(self.adesso) for g in s.giocatori} for s in (casa, ospite))
        squadre = []
        for s in (casa, ospite):
            stat = dict(s.stat)
            stat["tipi"] = {t: tuple(v) for t, v in s.tipi.items()}
            stat["tiri"] = {t: tuple(v) for t, v in s.tiri.items()}
            squadre.append(stat)
        return Esito(punti=(casa.punti, ospite.punti), parziali=list(zip(casa.parziali, ospite.parziali)),
                     supplementari=max(0, self.periodo - c.QUARTI), squadre=tuple(squadre), tabellino=tabellino,
                     cronaca=self.cronaca, andamento=self.andamento)

    # -------------------------------------------- energia e cambi
    def ritmo_energia(self, s, g):
        base, peso, tetto = ENERGIA_CAMPO
        return ((base + peso * s.intensita / 100.0) * max(0.1, tetto - g.s.ten / 100.0) * self.fatica
                * (MARCA_FATICA if g is s.marcatore else 1.0))

    def entra(self, s, g, posto):
        g.ancora(self.adesso)
        g.in_campo, g.entrato, g.controllo = True, self.adesso, self.adesso
        g.ritmo_energia = self.ritmo_energia(s, g)
        g.posto = posto
        g.pen = 0.0 if s.senza_ruoli else g.scarti[posto]

    def esce(self, g):
        g.ancora(self.adesso)
        g.secondi += self.adesso - g.entrato
        g.in_campo = False

    def entra_quintetto(self, s):
        titolari = [g for g in s.giocatori if g.titolare][:c.IN_CAMPO]
        for g in s.giocatori:
            if len(titolari) == c.IN_CAMPO:
                break
            if g not in titolari:
                titolari.append(g)
        for g in titolari:
            self.entra(s, g, g.s.posto or g.s.posizione)
            g.partenze = 1
        s.campo = titolari
        s.aggiorna_quintetto()

    def cambi(self, s):
        """LEG113-LEG115: il tecnico segue i minuti previsti, cambia chi è stanco o in problemi di falli; nei finali
        punto a punto giocano i migliori, nelle partite decise le riserve."""
        adesso = self.adesso
        if s.salute:
            self.sforzi(s)
        trascorso = min(adesso, float(c.SECONDI_PARTITA)) / c.SECONDI_PARTITA
        diff = abs(self.casa.punti - self.ospite.punti)
        ultimo = self.periodo >= c.QUARTI
        decisa = (self.periodo == c.QUARTI and self.tempo <= PARTITA_DECISA[0] and diff >= PARTITA_DECISA[1])
        chiusura = ultimo and self.tempo <= CHIUSURA[0] and diff <= CHIUSURA[1] and not decisa
        if self.periodo > c.QUARTI:
            chiusura = diff <= CHIUSURA[1]
        soglia_falli = min(self.periodo, c.QUARTI) + 1
        quota_periodo = self.tempo / (c.SECONDI_SUPPLEMENTARE if self.periodo > c.QUARTI else c.SECONDI_QUARTO)
        base, pendenza, finale = RIENTRO_FALLI
        rientro = base + pendenza * (s.lettura - 50.0) + (finale if self.periodo == c.QUARTI else 0.0)
        problemi_falli = quota_periodo > rientro
        disponibili = [g for g in s.giocatori if not g.fuori]
        migliori = set()
        if chiusura:
            ordine = sorted((g for g in disponibili if g.falli < c.FALLI_USCITA - 1 or self.periodo >= c.QUARTI),
                            key=lambda g: -g.m)
            if s.f.ultimi:                 # LEG227: chi vuole in campo l'utente
                ordine.sort(key=lambda g: g.id not in s.f.ultimi)
            if s.finale in ordine:         # LEG212: chi tira nel finale è in campo
                ordine.remove(s.finale)
                ordine.insert(0, s.finale)
            migliori = {g.id for g in ordine[:c.IN_CAMPO]}

        # I punteggi di chi esce e di chi entra stanno qui dentro, senza funzioni: si calcolano a ogni pallone morto per
        # tutta la squadra, ed erano metà del tempo di una partita
        problemi_falli = problemi_falli and self.periodo <= c.QUARTI
        senza_ruoli, cambiato = s.senza_ruoli, False
        for _ in range(CAMBI_MASSIMI):
            panchina = [g for g in s.giocatori if not g.in_campo and not g.fuori]
            if not panchina:
                break
            uscita = None
            for g in s.campo:
                if g.fuori:
                    punti = 1e9
                else:
                    punti = g.secondi + (adesso - g.entrato) - g.m * trascorso - ANTICIPO_USCITA
                    energia = g.e0 - g.ritmo_energia * (adesso - g.t0) / 60.0
                    if energia < ENERGIA_USCITA:
                        punti += (ENERGIA_USCITA - energia) * PESO_ENERGIA
                    if problemi_falli and g.falli >= soglia_falli:
                        punti += 1000.0
                    if chiusura:
                        punti += -1000.0 if g.id in migliori else 500.0
                    if decisa and g.titolare:
                        punti += 1000.0
                if uscita is None or punti > pu:
                    uscita, pu = g, punti
            if pu <= -RITARDO_INGRESSO and not uscita.fuori:
                break
            ingresso, posto = None, uscita.posto
            for g in panchina:
                if problemi_falli and g.falli >= soglia_falli:
                    punti = -1e9
                else:
                    punti = g.m * trascorso - g.secondi - RITARDO_INGRESSO
                    if g.m <= 0:
                        punti -= 5000.0 if g.s.escluso else 400.0
                    energia = g.e0 + ENERGIA_PANCHINA * (adesso - g.t0) / 60.0   # il massimo, 100, non conta qui
                    if energia < ENERGIA_INGRESSO:
                        punti -= (ENERGIA_INGRESSO - energia) * PESO_ENERGIA
                    if not senza_ruoli:
                        punti += PESO_POSTO * g.scarti[posto]
                    if chiusura:
                        punti += 1000.0 if g.id in migliori else -500.0
                    if decisa:
                        punti += -1000.0 if g.titolare else 1000.0
                if ingresso is None or punti > pi:
                    ingresso, pi = g, punti
            if pu + pi <= 0 and not uscita.fuori:
                break
            i = s.campo.index(uscita)
            self.esce(uscita)
            self.entra(s, ingresso, posto)
            if self.cronaca is not None:
                self.nota(s, "cambio", f"entra {ingresso.nome} per {uscita.nome}")
            s.campo[i] = ingresso
            cambiato = True
        if cambiato:
            self.riassegna_posti(s)
            s.aggiorna_quintetto()
        return cambiato

    def riassegna_posti(self, s):
        """Dopo i cambi il tecnico rimescola i posti tra i cinque in campo: abbinamento goloso giocatore-posto, poi
        il quintetto in ordine di posto per gli accoppiamenti difensivi (LEG113)."""
        if s.senza_ruoli:
            return
        campo = s.campo
        posti = [g.posto for g in campo]
        coppie = sorted([(-g.scarti[p], -g.valore, i, j) for i, g in enumerate(campo) for j, p in enumerate(posti)])
        usati, presi = set(), set()
        for _, _, i, j in coppie:
            if i not in usati and j not in presi:
                usati.add(i)
                presi.add(j)
                campo[i].posto, campo[i].pen = posti[j], campo[i].scarti[posti[j]]
        campo.sort(key=lambda g: c.SCALA[g.posto])

    # -------------------------------------------- infortuni ed espulsioni (LEG056, LEG060)
    def infortunio(self, S, g, causa):
        """Il giocatore si fa male: esce al prossimo pallone morto e non rientra."""
        if g.infortunio is not None:
            return
        g.infortunio = causa
        g.fuori = True
        S.stat["infortuni"] += 1
        self.nota(S, "infortunio", f"infortunio a {g.nome}")

    def contatto(self, S, g):
        """Infortunio da contatto (tiro in area, post, rimbalzo, fallo subito)."""
        if g.fragilita and self.r() < INFORTUNIO_CONTATTO * g.fragilita:
            self.infortunio(S, g, "contatto")

    def sforzi(self, S):
        """Infortuni senza contatto dall'ultimo controllo, più probabili con poca energia."""
        adesso = self.adesso
        for g in S.campo:
            dt = adesso - g.controllo
            if dt <= 0 or not g.sforzo:
                continue
            g.controllo = adesso
            p = g.sforzo * S.prevenzione * (1 + (100.0 - g.energia(adesso)) / 50.0) * dt
            if self.r() < p:
                self.infortunio(S, g, "sforzo")

    def espelli(self, S, g, testo):
        if not g.espulso:
            g.espulso = g.fuori = True
            S.stat["espulsioni"] += 1
            self.nota(S, "espulsione", f"{g.nome} espulso ({testo})")

    # -------------------------------------------- possesso
    def possesso(self, A, D, inizio):
        """Un possesso di A. Restituisce (squadra con il prossimo possesso, inizio del prossimo possesso)."""
        r = self.r
        if inizio in PALLA_MORTA or any(g.fuori for g in A.campo) or any(g.fuori for g in D.campo):
            if self.cambi(A) | self.cambi(D):
                self.accoppia()
            if self.periodo >= c.QUARTI and self.tempo <= PRESSING_DA:
                for s in (A, D):
                    if s.f.pressing:
                        self.pressing(s)
        # fine periodo con poco tempo: tiro disperato
        if self.tempo <= 2.0 and inizio in (CANESTRO, RIMBALZO, PERIODO):
            dt = self.tempo
            self.passa(max(0.0, dt - 0.3))
            if dt >= 0.8:
                prot = A.campo[scegli([g.u[ALTRO] for g in A.campo], r())]
                return self.tiro(A, D, prot, ALTRO, False, None, forzato=DISPERATO)
            self.passa(self.tempo)
            return D, PERIODO
        # LEG114: fallo sistematico di chi è sotto
        diff = A.punti - D.punti
        minimo_t, da, a = FALLO_SISTEMATICO
        if self.periodo >= c.QUARTI and diff <= a and (
                (self.tempo < minimo_t and diff >= da) or (self.tempo < c.SECONDI_AZIONE and diff >= 1)):
            return self.fallo_sistematico(A, D)
        if (self.periodo == c.QUARTI and self.tempo > c.SECONDI_FINALE and D.analisi >= ANALISI_HACK[0]
                and abs(diff) <= 10 and self.in_bonus(D)):
            pessimo = min(A.campo, key=lambda g: g.libero)
            if pessimo.s.capacita["CAP006"] < ANALISI_HACK[1]:
                return self.fallo_sistematico(A, D, pessimo)
        orologio = float(c.SECONDI_AZIONE)
        # LEG102: contropiede
        if inizio != PERIODO:
            p = PARTENZA_CONTROPIEDE[inizio] * A.contropiede * (0.6 + 0.8 * (A.corsa[1] - 0.5))
            p *= math.exp(VELOCITA_CONTROPIEDE * (A.corsa[0] - 65.0) - RIENTRO * (D.velocita - 65.0)) * D.scoperto
            if inizio == RIMBALZO:
                p *= D.rientro
            if r() < p:
                dt = DURATA_CONTROPIEDE[0] + (DURATA_CONTROPIEDE[1] - DURATA_CONTROPIEDE[0]) * r()
                if dt < self.tempo and r() >= FERMATO:
                    self.passa(dt)
                    prot = A.campo[scegli([g.u[CONTROPIEDE] for g in A.campo], r())]
                    return self.duelli(A, D, CONTROPIEDE, prot, orologio - dt, tempo_iniziale=0.0)
                usato = max(0.0, min(dt * 0.6, self.tempo - 0.5))
                self.passa(usato)
                orologio -= usato
        return self.schierato(A, D, orologio, rimbalzo=False)

    def durata(self, A, quota):
        v0, v1 = VARIAZIONE_DURATA
        return DURATA_SCHIERATO * A.ritmo * quota * (v0 + (v1 - v0) * self.r())

    def schierato(self, A, D, orologio, rimbalzo):
        """Attacco schierato: impostazione, poi i duelli."""
        r = self.r
        if rimbalzo:
            impostazione = RIPARTENZA_RIMBALZO[0] + (RIPARTENZA_RIMBALZO[1] - RIPARTENZA_RIMBALZO[0]) * r()
        else:
            impostazione = self.durata(A, QUOTA_IMPOSTAZIONE)
        duello = DURATA_SCHIERATO * A.ritmo * QUOTA_DUELLO
        diff = A.punti - D.punti
        if self.periodo >= c.QUARTI and self.tempo <= c.SECONDI_FINALE and diff > 0:
            impostazione *= TENERE_VANTAGGIO
        if D.prima_del_pressing is not None:
            impostazione *= PRESSING_RITMO
        if self.tempo <= orologio:
            # ultimo possesso del periodo: si tiene il pallone per l'ultimo tiro
            obiettivo = self.tempo - duello - (TENERE_PALLA[0] + (TENERE_PALLA[1] - TENERE_PALLA[0]) * r())
            impostazione = max(impostazione, obiettivo)
        elif self.tempo <= DUE_PER_UNO:
            impostazione = min(impostazione, max(1.0, self.tempo - c.SECONDI_AZIONE - duello - 1.0))
        impostazione = max(0.5, min(impostazione, orologio - 2.0, self.tempo - 0.5))
        self.passa(impostazione)
        orologio -= impostazione
        tipo = self.primo_gioco(A)
        if tipo == CIRCOLAZIONE:
            return self.circolazione(A, D, orologio)
        prot = self.protagonista(A, tipo, None)
        return self.duelli(A, D, tipo, prot, orologio, tempo_iniziale=None)

    def primo_gioco(self, A):
        x = self.r() * A.uso_totale
        for tipo, peso in A.uso_gioco.items():
            x -= peso
            if x < 0:
                return tipo
        return CIRCOLAZIONE

    def protagonista(self, A, tipo, escluso):
        campo = A.campo
        if self.punto_a_punto():
            pesi = [g.u[tipo] * (A.uso_finale if g in A.migliori else 1.0) if g is not escluso else 0.0
                    for g in campo]
        else:
            pesi = [g.u[tipo] if g is not escluso else 0.0 for g in campo]
        return campo[scegli(pesi, self.r())]

    def circolazione(self, A, D, orologio):
        """Giro di palla senza duello: un passatore e un compagno che riceve con o senza vantaggio."""
        r = self.r
        passatore = A.campo[scegli(A.pesi_passaggio, r())]
        x = (BASE_DUELLO[CIRCOLAZIONE] + K_DUELLO * (passatore.passaggio - passatore.malus(self.adesso) - D.aiuto)
             + SPAZIATURA * (A.tiratori - 2) + self.campo_a_favore(A, CAMPO_DUELLO))
        ka, kd = K_PALLE_PERSE
        if r() < sig(BASE_PALLE_PERSE[CIRCOLAZIONE] + ka * (CENTRO - passatore.passaggio) + kd * (D.recuperi - CENTRO)
                     + D.pressione):
            return self.palla_persa(A, D, passatore, CIRCOLAZIONE)
        vantaggio = self.spinta_passaggio(passatore, CIRCOLAZIONE) if r() < sig(x) else 0.0
        tipo = self.seguito(CIRCOLAZIONE)
        prot = self.protagonista(A, tipo, passatore)
        return self.duelli(A, D, tipo, prot, orologio, tempo_iniziale=None, passatore=passatore,
                           vantaggio=vantaggio)

    def spinta_passaggio(self, g, tipo):
        """Logit in più per chi riceve un passaggio con vantaggio: dipende dal passaggio di chi lo dà (LEG104)."""
        return VANTAGGIO_PASSAGGIO + K_PASSAGGIO * (g.passaggi.get(tipo, g.passaggio) - g.malus(self.adesso) - CENTRO)

    def seguito(self, tipo):
        x = self.r()
        for t, p in SEGUITO[tipo]:
            x -= p
            if x < 0:
                return t
        return SEGUITO[tipo][-1][0]

    def duelli(self, A, D, tipo, prot, orologio, tempo_iniziale, passatore=None, vantaggio=0.0):
        """LEG104: duelli finché qualcuno tira, perde il pallone o subisce fallo."""
        r = self.r
        adesso = self.adesso
        duello_base = DURATA_SCHIERATO * A.ritmo * QUOTA_DUELLO
        scarico = 0.0
        for n in range(DUELLI_MASSIMI):
            if tempo_iniziale is not None and n == 0:
                dt = tempo_iniziale
            else:
                v0, v1 = VARIAZIONE_DURATA
                dt = duello_base * (v0 + (v1 - v0) * r())
            forzato = None
            if dt >= self.tempo:
                dt = max(0.0, self.tempo - 0.3)
                forzato = ALTRO if self.tempo > ULTIMO_TIRO / 4 else DISPERATO
            elif dt >= orologio:
                if orologio <= VIOLAZIONE_24:
                    self.passa(max(0.0, orologio))
                    return self.palla_persa(A, D, prot, ALTRO, violazione=True)
                dt = max(0.0, orologio - 0.5)
                forzato = ALTRO
            self.passa(dt)
            orologio -= dt
            adesso = self.adesso
            if forzato is not None:
                return self.tiro(A, D, prot, ALTRO, False, passatore, forzato=forzato)
            difensore = self.difensore_di(A, D, prot)
            if D.difesa == CAMBI and tipo in (PNR, BLOCCHI) and r() < 0.5:
                difensore = max(D.campo, key=lambda g: g.scala)   # cambio sul bloccante: spesso il lungo
            # fallo lontano dal tiro
            colpevole = difensore if r() < FALLO_DIRETTO else D.campo[scegli(
                [g.fallo_fatto * prudenza(g) for g in D.campo], r())]
            p_fallo = FALLO_DUELLO[tipo] * colpevole.fallo_fatto * D.fisicita * prudenza(colpevole)
            if r() < p_fallo:
                esito = self.fallo_difensivo(A, D, prot, colpevole, tipo)
                if esito is not None:
                    return esito
                orologio = max(orologio, float(c.SECONDI_DOPO_RIMBALZO))
                passatore, vantaggio, scarico = None, 0.0, 0.0
                tipo = self.primo_gioco(A)
                if tipo == CIRCOLAZIONE:
                    tipo = PNR
                prot = self.protagonista(A, tipo, None)
                continue
            # raddoppio sulla stella: passa a un compagno libero
            if prot is A.stella and n < DUELLI_MASSIMI - 1 and orologio >= OROLOGIO_BREVE and r() < D.raddoppio:
                D.stat["raddoppi"] += 1
                passatore = prot
                vantaggio = self.spinta_passaggio(prot, tipo)
                scarico = D.scarico
                tipo = self.seguito(tipo if tipo in SEGUITO else CIRCOLAZIONE)
                prot = self.protagonista(A, tipo, passatore)
                continue
            if tipo == POST:
                self.contatto(A, prot)
            malus_a = prot.malus(adesso)
            # palla persa
            ka, kd = K_PALLE_PERSE
            x_pp = (BASE_PALLE_PERSE[tipo] + ka * (CENTRO - prot.sicurezza + malus_a)
                    + kd * (0.5 * (difensore.d_recupero - difensore.malus(adesso)) + 0.5 * D.recuperi - CENTRO)
                    + RISCHIO_RECUPERO * (D.rischio - 50.0) + D.pressione)
            if r() < sig(x_pp):
                return self.palla_persa(A, D, prot, tipo)
            # vantaggio
            attacco = prot.a[tipo] - malus_a - prot.carico + A.punti_attacco
            if tipo in (PNR, BLOCCHI):
                attacco += A.blocco
            if A.intesa is not None:
                if tipo in GIOCHI_SQUADRA:
                    attacco += A.intesa_cinque
                elif tipo == PNR:
                    attacco += A.intesa_coppia(prot, A.bloccante)
                elif tipo == ROLLA:
                    attacco += A.intesa_coppia(passatore, prot)
            if self.punto_a_punto():
                attacco += prot.freddezza
            difesa = self.difesa_di(D, difensore, tipo) - difensore.malus(adesso) + D.punti_difesa
            if prot is A.stella and difensore is D.marcatore:
                difesa -= D.fuori_misura
            if D.lasciato is not None:
                difesa += D.aiuti if prot is not D.lasciato else -LASCIATO_SOLO
            x = (BASE_DUELLO[tipo] + K_DUELLO * SATURAZIONE * math.tanh((attacco - difesa) / SATURAZIONE)
                 + self.campo_a_favore(A, CAMPO_DUELLO)
                 + COSTO_RISCHIO * (D.pressione + RISCHIO_RECUPERO * (D.rischio - 50.0)) + self.punteggio(A, D) + A.visione
                 - D.contatto)
            if tipo in GIOCHI_SPAZIATURA:
                x += SPAZIATURA * (A.tiratori - 2)
            x += DIFESA_DUELLO.get(D.difesa, {}).get(tipo, 0.0)
            x += vantaggio
            ha_vantaggio = r() < sig(x)
            # passaggio o tiro
            p_passa = (PASSA_VANTAGGIO if ha_vantaggio else PASSA_SENZA)[tipo]
            p_passa *= (0.6 + 0.8 * prot.t_passa / 100.0) * A.passaggio_tecnico
            if orologio < OROLOGIO_BREVE:
                p_passa *= 0.3
            if n < DUELLI_MASSIMI - 1 and r() < p_passa:
                scarico = 0.0
                passatore = prot
                vantaggio = self.spinta_passaggio(prot, tipo) if ha_vantaggio else 0.0
                if ha_vantaggio:
                    tipo = self.seguito(tipo)
                else:
                    tipo = self.primo_gioco(A)
                    if tipo == CIRCOLAZIONE:
                        tipo = self.seguito(CIRCOLAZIONE)
                prot = self.protagonista(A, tipo, passatore)
                continue
            return self.tiro(A, D, prot, tipo, ha_vantaggio, passatore, difensore=difensore, scarico=scarico)
        return self.tiro(A, D, prot, tipo, False, passatore)

    def difensore_di(self, A, D, g):
        """LEG104, LEG223: il difensore diretto è quello del posto; sulla stella va spesso chi la deve marcare."""
        if g is A.stella and self.r() < MARCATURA:
            return D.marcatore
        return D.campo[A.campo.index(g)]

    def difesa_di(self, D, g, tipo):
        if tipo == PNR:
            return 0.8 * g.d_pnr + 0.2 * D.aiuto
        if tipo == ISO:
            return 0.7 * g.d_uomo + 0.3 * D.aiuto
        if tipo == POST:
            return 0.6 * g.d_post + 0.2 * D.aiuto + 0.2 * D.protezione
        if tipo == BLOCCHI:
            return 0.5 * g.d_uomo + 0.2 * g.d_pnr + 0.3 * D.aiuto
        if tipo == PIAZZATO:
            return 0.5 * g.d_contesto + 0.5 * D.aiuto
        if tipo == TAGLI:
            return 0.6 * D.aiuto + 0.4 * D.protezione
        if tipo == ROLLA:
            return 0.5 * g.d_pnr + 0.5 * D.protezione
        if tipo == CONTROPIEDE:
            return D.transizione
        if tipo == SECONDI:
            return 0.5 * D.protezione + 0.5 * D.rimb_dif
        return 0.5 * g.d_contesto + 0.5 * D.aiuto

    # -------------------------------------------- tiro
    def tiro(self, A, D, g, tipo, vantaggio, passatore, forzato=None, difensore=None, scarico=0.0):
        """LEG107: tipo di tiro, fallo sul tiro, stoppata, canestro; poi assist o rimbalzo. scarico: quanto è libero chi
        ha ricevuto dalla stella raddoppiata (LEG224)."""
        r = self.r
        adesso = self.adesso
        if difensore is None:
            difensore = self.difensore_di(A, D, g)
        if forzato == DISPERATO:
            tiro, capacita = DISPERATO, CENTRO
        else:
            righe = g.tiri[tipo]
            x = r()
            fretta = self.fretta(A, D)
            if fretta != 1.0:
                pesi = [(t, cap, (q - (righe[k - 1][0] if k else 0.0)) * (fretta if t in TRE else 1.0))
                        for k, (q, t, cap) in enumerate(righe)]
                totale = sum(p for _, _, p in pesi)
                x *= totale
                tiro, capacita = pesi[-1][0], pesi[-1][1]
                for t, cap, p in pesi:
                    x -= p
                    if x < 0:
                        tiro, capacita = t, cap
                        break
            else:
                tiro, capacita = righe[-1][1], righe[-1][2]
                for q, t, cap in righe:
                    if x < q:
                        tiro, capacita = t, cap
                        break
        tre = tiro in TRE
        # contestazione
        if tiro in IN_AREA:
            if tipo == POST and tiro == VICINO:
                contesto = 0.6 * difensore.d_post + 0.4 * D.protezione
            else:
                contesto = 0.5 * D.protezione + 0.5 * difensore.d_uomo
        elif tipo == PIAZZATO:
            contesto = 0.5 * difensore.d_contesto + 0.5 * D.aiuto
        else:
            contesto = difensore.d_contesto
        contesto += D.punti_difesa - difensore.malus(adesso) - scarico
        if D.lasciato is not None:
            if tiro in IN_AREA:
                contesto += D.aiuti if g is not D.lasciato else -LASCIATO_SOLO
            elif g is D.lasciato:
                contesto -= LASCIATO_CONTESTO
        if g is A.stella and difensore is D.marcatore:
            contesto -= D.fuori_misura
        if D.difesa == ZONA:
            contesto += ZONA_CONTESTO.get(tiro, 0.0)
        contesto += (CONTESTO_VANTAGGIO[0] if vantaggio else CONTESTO_VANTAGGIO[1]) + CONTESTO_TIPO[tiro]
        if forzato is not None:
            contesto += FORZATO_CONTESTO
        abilita = capacita - g.malus(adesso) - g.carico + A.punti_attacco
        if self.punto_a_punto():
            abilita += g.freddezza
        x = (LOGIT_BASE[tiro] + K_TIRO * SATURAZIONE_TIRO * math.tanh((abilita - CENTRO) / SATURAZIONE_TIRO)
             - K_CONTESTO * (contesto - CENTRO) + self.punteggio(A, D)
             + self.campo_a_favore(A, CAMPO_TIRO))
        if tipo == CONTROPIEDE:
            x += BONUS_CONTROPIEDE
        if tiro in IN_AREA and A.tiratori < 2:
            x -= AREA_CHIUSA * (2 - A.tiratori)
        p = sig(x)
        A.tipi[tipo][0] += 1
        if tiro in IN_AREA:
            self.contatto(A, g)
        # fallo sul tiro (in area una volta su cinque lo fa chi protegge il ferro)
        if tiro in IN_AREA and r() < AIUTO_FALLO:
            colpevole = D.campo[scegli(D.pesi_ferro, r())]
        else:
            colpevole = difensore
        if r() < FALLO_TIRO[tiro] * g.fallo_subito * colpevole.fallo_fatto * D.fisicita * prudenza(colpevole):
            difensore = colpevole
            dentro = r() < p * CANESTRO_CON_FALLO
            if dentro:
                A.tiri[tiro][0] += 1
                A.tiri[tiro][1] += 1
                if tre:
                    A.stat["t3t"] += 1
                    g.t3t += 1
                else:
                    A.stat["t2t"] += 1
                    g.t2t += 1
                self.canestro(A, D, g, tiro, tipo, passatore, tre)
            self.fallo(D, difensore, g)
            if r() < ANTISPORTIVO * (0.5 + D.dim["DIM11"] / 100.0):
                D.stat["antisportivi"] += 1
                self.nota(D, "fallo", f"antisportivo di {difensore.nome}")
                if r() < FLAGRANTE_GRAVE:
                    difensore.flagrante = True
                    self.espelli(D, difensore, "fallo flagrante")
                self.liberi(A, D, g, 2, tipo, ultimo_vale=False)
                return A, RIMESSA
            liberi = 1 if dentro else (3 if tre else 2)
            return self.liberi(A, D, g, liberi, tipo)
        A.tiri[tiro][0] += 1
        if tre:
            A.stat["t3t"] += 1
            g.t3t += 1
        else:
            A.stat["t2t"] += 1
            g.t2t += 1
        # stoppata
        if STOPPATA[tiro] > 0:
            if tiro in IN_AREA:
                stoppatore = D.campo[scegli(D.pesi_stoppatore, r())]
                base = STOPPATA[tiro] * STOPPATA_AREA
            else:
                stoppatore = difensore
                base = STOPPATA[tiro]
            if r() < base * math.exp(K_STOPPATA * (stoppatore.d_ferro - CENTRO)):
                A.tiri[tiro][2] += 1
                stoppatore.stp += 1
                D.stat["stoppate"] += 1
                g.ss += 1
                self.nota(D, "stoppata", f"{stoppatore.nome} stoppa {g.nome}")
                return self.rimbalzo(A, D, tre)
            p = min(0.98, p / (1.0 - STOPPATA[tiro]))   # la percentuale di base comprende le stoppate
        if r() < p:
            A.tiri[tiro][1] += 1
            self.canestro(A, D, g, tiro, tipo, passatore, tre)
            return D, CANESTRO
        return self.rimbalzo(A, D, tre)

    def canestro(self, A, D, g, tiro, tipo, passatore, tre):
        punti = 3 if tre else 2
        if tre:
            A.stat["t3f"] += 1
            g.t3f += 1
        else:
            A.stat["t2f"] += 1
            g.t2f += 1
        self.segna(A, D, g, punti, tipo)
        if tiro in IN_AREA:
            A.stat["punti_area"] += punti
        # LEG117: assist
        r = self.r
        if passatore is not None and passatore in A.campo:
            if r() < ASSIST_PASSAGGIO.get(tipo, 0.3):
                passatore.ast += 1
                A.stat["assist"] += 1
        elif r() < ASSIST_SENZA.get(tipo, 0.1):
            pesi = [p if x is not g else 0.0 for p, x in zip(A.pesi_passaggio, A.campo)]
            A.campo[scegli(pesi, r())].ast += 1
            A.stat["assist"] += 1
        if self.cronaca is not None:
            voce = "tre" if tre else "ferro" if tiro == FERRO else "due"
            come = "da tre" if tre else "al ferro" if tiro == FERRO else "da due"
            self.nota(A, voce, f"{g.nome} {come} ({self.casa.punti}-{self.ospite.punti})")

    def segna(self, A, D, g, punti, tipo):
        A.punti += punti
        g.punti += punti
        if self.andamento is not None:
            self.andamento.append((round(self.adesso), self.casa.punti, self.ospite.punti))
        if tipo is not None:
            A.tipi[tipo][1] += punti
        if tipo == CONTROPIEDE:
            A.stat["punti_contropiede"] += punti
        if not g.titolare:
            A.stat["punti_panchina"] += punti
        for x in A.campo:
            x.piu_meno += punti
        for x in D.campo:
            x.piu_meno -= punti
        vantaggio = A.punti - D.punti
        if vantaggio > A.stat["massimo_vantaggio"]:
            A.stat["massimo_vantaggio"] = vantaggio

    def rimbalzo(self, A, D, tre, libero=False):
        """LEG109: rimbalzo offensivo o difensivo, con il fallo sul rimbalzo."""
        r = self.r
        if r() < FALLO_RIMBALZO:
            if r() < FALLO_RIMBALZO_DIFESA:
                colpevole = D.campo[scegli(D.pesi_rimb_dif, r())]
                vittima = A.campo[scegli(A.pesi_rimb_off, r())]
                esito = self.fallo_difensivo(A, D, vittima, colpevole)
                if esito is not None:
                    return esito
                return self.schierato(A, D, float(c.SECONDI_DOPO_RIMBALZO), rimbalzo=True) if self.tempo > 0 \
                    else (D, PERIODO)
            colpevole = A.campo[scegli(A.pesi_rimb_off, r())]
            self.fallo(A, colpevole, None, conta_squadra=True)
            return D, RIMESSA
        if libero:
            x = logit(RIMBALZO_LIBERO) + K_RIMBALZO * (A.rimb_off - D.rimb_dif)
        else:
            x = (LOGIT_RIMBALZO + K_RIMBALZO * (A.rimb_off - D.rimb_dif)
                 + RIMBALZO_TENDENZA * (A.va_a_rimbalzo - 40.0) + A.rimbalzo_tecnico)
            if tre:
                x += RIMBALZO_LUNGO
            if D.difesa == ZONA:
                x += RIMBALZO_ZONA
        if r() < sig(x):
            g = A.campo[scegli(A.pesi_rimb_off, r())]
            g.ro += 1
            A.stat["rimbalzi_offensivi"] += 1
            self.contatto(A, g)
            if self.tempo <= 0:
                return D, PERIODO
            if r() < SECONDO_TIRO:
                return self.duelli(A, D, SECONDI, g, float(c.SECONDI_DOPO_RIMBALZO), tempo_iniziale=1.0 + r())
            return self.schierato(A, D, float(c.SECONDI_DOPO_RIMBALZO), rimbalzo=True)
        g = D.campo[scegli(D.pesi_rimb_dif, r())]
        g.rd += 1
        D.stat["rimbalzi_difensivi"] += 1
        self.contatto(D, g)
        return D, RIMBALZO

    # -------------------------------------------- palle perse e falli
    def palla_persa(self, A, D, g, tipo, violazione=False):
        """LEG110: recupero della difesa nel 55% dei casi, altrimenti rimessa (anche per fallo in attacco)."""
        r = self.r
        g.pp += 1
        A.stat["palle_perse"] += 1
        A.tipi[ALTRO if violazione or tipo == CIRCOLAZIONE else tipo][0] += 1
        if not violazione and r() < RECUPERO * (0.8 + 0.4 * D.rischio / 100.0):
            ladro = D.campo[scegli(D.pesi_recupero, r())]
            ladro.rec += 1
            D.stat["recuperi"] += 1
            return D, RUBATA
        if not violazione and r() < SFONDAMENTO:
            colpevole = g
            if tipo in (PNR, BLOCCHI) and r() < 0.5:
                colpevole = max(A.campo, key=lambda x: x.scala)   # blocco irregolare
            self.fallo(A, colpevole, None, conta_squadra=False)
        return D, RIMESSA

    def in_bonus(self, D):
        limite = c.FALLI_BONUS_SUPPLEMENTARE if self.periodo > c.QUARTI else c.FALLI_BONUS
        return D.falli_periodo >= limite - 1 or (self.tempo <= c.SECONDI_FINALE
                                                  and D.falli_finale >= c.FALLI_BONUS_FINALE - 1)

    def fallo(self, S, g, vittima, conta_squadra=True):
        """Fallo personale di g (squadra S): conta per il bonus se conta_squadra; tecnico e uscita per falli. Chi è già
        fuori e aspetta il cambio non ne fa altri: nella stessa azione il fallo è del compagno che ne ha meno."""
        r = self.r
        if g.fuori:
            g = min((x for x in S.campo if not x.fuori), key=lambda x: x.falli, default=g)
        g.falli += 1
        S.stat["falli"] += 1
        if conta_squadra:
            S.falli_periodo += 1
            if self.tempo <= c.SECONDI_FINALE:
                S.falli_finale += 1
        if vittima is not None:
            vittima.fs += 1
            self.contatto(self.altra(S), vittima)
        if g.falli >= c.FALLI_USCITA and not g.fuori:
            g.fuori = True
            S.stat["uscite_falli"] += 1
            self.nota(S, "fallo", f"{g.nome} esce per falli")
        if r() < TECNICO * (1.0 + max(0.0, 50.0 - g.men) / 50.0):
            S.stat["tecnici"] += 1
            g.tecnici += 1
            self.nota(S, "fallo", f"tecnico a {g.nome}")
            if g.tecnici >= TECNICI_ESPULSIONE:
                self.espelli(S, g, "due falli tecnici")
            altra = self.altra(S)
            tiratore = max(altra.campo, key=lambda x: x.libero)
            self.libero_tecnico(altra, tiratore)

    def libero_tecnico(self, A, g):
        g.tlt += 1
        A.stat["tlt"] += 1
        if self.r() < g.libero:
            g.tlf += 1
            A.stat["tlf"] += 1
            self.segna(A, self.altra(A), g, 1, None)

    def fallo_difensivo(self, A, D, vittima, colpevole, tipo=ALTRO):
        """Fallo lontano dal tiro: due liberi se D è in bonus, altrimenti rimessa (None: il possesso continua)."""
        bonus = self.in_bonus(D)
        self.fallo(D, colpevole, vittima)
        if bonus:
            A.tipi[tipo][0] += 1
            return self.liberi(A, D, vittima, 2, tipo)
        return None

    def fallo_sistematico(self, A, D, bersaglio=None):
        """LEG114: chi è sotto fa fallo subito (sul tiratore di liberi che l'attacco sceglie, o sul pessimo)."""
        r = self.r
        self.passa(1.0 + 3.0 * r())
        if bersaglio is None:
            pesi = [g.libero ** 6 for g in A.campo]
            bersaglio = A.campo[scegli(pesi, r())]
        colpevole = D.campo[scegli([1.0 / (1 + g.falli) for g in D.campo], r())]
        D.stat["falli_sistematici"] += 1
        bonus = self.in_bonus(D)
        self.fallo(D, colpevole, bersaglio)
        if not bonus:
            return A, RIMESSA
        return self.liberi(A, D, bersaglio, 2, ALTRO)

    def liberi(self, A, D, g, n, tipo, ultimo_vale=True):
        """LEG108: tiri liberi; dopo l'ultimo sbagliato c'è il rimbalzo."""
        r = self.r
        p = g.libero
        if self.punto_a_punto() and g.men < FREDDEZZA_LIBERI[0]:
            p -= FREDDEZZA_LIBERI[1]
        dentro = False
        for _ in range(n):
            g.tlt += 1
            A.stat["tlt"] += 1
            dentro = r() < p
            if dentro:
                g.tlf += 1
                A.stat["tlf"] += 1
                self.segna(A, D, g, 1, tipo)
        if not ultimo_vale:
            return A, RIMESSA
        if dentro or self.tempo <= 0:
            return D, CANESTRO
        return self.rimbalzo(A, D, False, libero=True)


def gioca_partita(casa, ospite, seme, neutro=False, playoff=False, registro=False):
    """Una partita tra due Formazione. neutro: nessun fattore campo; registro: conserva la cronaca."""
    return Partita(casa, ospite, seme, neutro, playoff, registro).gioca()

"""Dopo la fase 13: le squadre nuove e il draft di espansione (DEC94; LEG217-LEG220), l'estate dopo il voto della lega
(riunioni.py), quando i contratti scaduti sono già usciti e prima del draft annuale.

- Protetti (LEG218): ogni club ne protegge 8 tra chi ha un contratto; almeno uno resta scoperto.
- Scelte (LEG218): le squadre nuove scelgono a turno tra gli scoperti, al massimo 9 a testa, uno per club, dentro il
  tetto; i contratti passano come sono.
- Crediti (LEG219): ogni club riceve una quota per ogni squadra nuova, e di più se perde un giocatore.
- Club nuovi (LEG217, LEG220): nome tra quelli liberi, direttore, tecnico e staff dal mercato, la cassa di chi comincia,
  le loro scelte dei prossimi 7 draft; nel primo scelgono per quinti.

La creazione dei club e l'ordine dei passi stanno in stagione.py."""
import math
from dataclasses import dataclass, field

import cassa as cs
import club
import contratti as ct
import costanti as c
import draft
import mercato as mc
import umore as um

PROTETTI = 8                       # LEG218
SCELTE_MASSIME = 9                 # il resto viene da draft annuale e mercato: con 12 la rosa era già piena
PESO_CONTRATTO = 0.3               # quanto conta un contratto caro o a buon mercato, in punti di valore...
CONTRATTO_MASSIMO = 10.0           # ...su al massimo tanti punti di differenza dal mercato
QUOTA = 2.0                        # LEG219: crediti a ogni club per ogni squadra nuova
COMPENSO = 1.0                     # in più per ogni giocatore perso
SCELTA_DRAFT = 5                   # LEG220: le squadre nuove scelgono da qui in poi, in tutti i giri


@dataclass
class Espansione:
    """Il draft di espansione dell'estate. nuove: i club (nella lega entrano quando hanno scelto); protetti: numero →
    id; scelte: (club nuovo, id, club che lo perde), in ordine; crediti: numero → quanti ne riceve."""
    nuove: list
    protetti: dict = field(default_factory=dict)
    scelte: list = field(default_factory=list)
    crediti: dict = field(default_factory=dict)
    fatta: bool = False


def quanti_protetti(s):
    """LEG218: 8, ma almeno uno resta sempre scoperto."""
    return max(0, min(PROTETTI, len(s.rosa) - 1))


def affare(g, rif, valore_tetto):
    """Quanto vale il contratto, in punti: più di zero se il giocatore costa meno di quello che chiederebbe oggi."""
    if g.contratto is None:
        return 0.0
    punti = ct.RADDOPPIO * math.log2(mc.richiesta(g, rif, valore_tetto)
                                     / max(ct.minimo(valore_tetto), g.contratto.stipendio))
    return PESO_CONTRATTO * max(-CONTRATTO_MASSIMO, min(CONTRATTO_MASSIMO, punti))


def protetti(s, rnd, rif, valore_tetto):
    """LEG218: chi protegge un club del computer: i migliori per la sua stima, con il contratto che hanno."""
    ordine = sorted(s.rosa, key=lambda g: (-(club.stima(s, g, rnd) + affare(g, rif, valore_tetto)), g.id))
    return [g.id for g in ordine[:quanti_protetti(s)]]


def controlla_protetti(s, ids):
    """Le scelte dell'utente: i suoi, senza ripetizioni, fino al massimo."""
    ids = list(ids)
    if len(set(ids)) != len(ids) or not set(ids) <= {g.id for g in s.rosa}:
        raise ValueError("Puoi proteggere solo i tuoi giocatori, una volta sola")
    quanti = quanti_protetti(s)
    if len(ids) != quanti:
        raise ValueError(f"Devi proteggere {quanti} giocatori: ne hai scelti {len(ids)}")
    return ids


def passa(g, da, verso):
    """Il giocatore cambia club con il suo contratto e ricomincia le stagioni di fila: niente diritti Bird."""
    da.piani.pop(g.id, None)
    da.rosa.remove(g)
    verso.rosa.append(g)
    g.squadra, g.somma_dal, g.stagioni_club = verso.numero, None, 0
    um.nuovo_club(g)


def scegli(e, squadre, rnd, modo, valore_tetto, rif):
    """LEG218: le scelte delle squadre nuove, a serpentina: ognuna prende chi le serve di più tra gli scoperti, uno per
    club, finché ci sta nel tetto e nei ruoli."""
    vecchie = {s.numero: s for s in squadre}
    scoperti = [g for s in squadre for g in s.rosa if g.id not in e.protetti[s.numero]]
    presi_da = {s.numero: set() for s in e.nuove}
    fermi = set()
    ordine = list(e.nuove)
    rnd.shuffle(ordine)
    giro = 0
    while len(fermi) < len(ordine):
        for s in (ordine if giro % 2 == 0 else ordine[::-1]):
            if s.numero in fermi:
                continue
            ruoli, copertura, monte = draft.ruoli_ammessi(s), s.copertura(), s.monte()
            possibili = [g for g in scoperti if g.squadra not in presi_da[s.numero] and g.ruolo in ruoli
                         and (modo == ct.NESSUNO or monte + g.contratto.stipendio <= valore_tetto + ct.EPS)]
            if len(s.rosa) >= SCELTE_MASSIME or not possibili:
                fermi.add(s.numero)
                continue
            g = max(possibili, key=lambda g: (club.punteggio(s, g, rnd, copertura)
                                              + affare(g, rif, valore_tetto), g.id))
            da = vecchie[g.squadra]
            scoperti.remove(g)
            presi_da[s.numero].add(da.numero)
            passa(g, da, s)
            e.scelte.append((s.numero, g.id, da.numero))
        giro += 1


def paga(e, squadre, par):
    """LEG219: la quota delle squadre nuove e il compenso a chi ha perso qualcuno, nella scala della cassa."""
    volte = par.entrata / cs.ENTRATA
    for s in squadre:
        persi = sum(1 for _, _, da in e.scelte if da == s.numero)
        e.crediti[s.numero] = round(volte * (QUOTA * len(e.nuove) + COMPENSO * persi), 2)
        cs.muovi(s, e.crediti[s.numero], "Quota delle squadre nuove")


def nomi_liberi(squadre):
    """LEG217: i nomi del gioco che nessun club ha."""
    usati = {s.nome.casefold() for s in squadre}
    return [x for x in c.NOMI_CLUB if x.casefold() not in usati]


def in_ordine(ordine, nuove):
    """LEG220: l'ordine di un giro del draft con le squadre nuove dalla quinta scelta in poi."""
    posto = min(SCELTA_DRAFT - 1, len(ordine))
    return ordine[:posto] + list(nuove) + ordine[posto:]

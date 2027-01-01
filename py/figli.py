"""Figli d'arte (DEC151; LEG314, LEG315; SPECIFICA, sezione 4, «Draft»): ogni tanto nella classe del draft c'è il figlio
di chi gioca o ha giocato nella lega della carriera.

Si chiama come il padre: il primo «Jr.», il secondo «II», il terzo «III»; il figlio di un «Jr.» è «III». Gioca come lui,
con qualche differenza, e spesso ha tanto potenziale. Il caso viene solo dal seme della carriera e dalla stagione. Le
schede dei figli stanno con le leve (Lega.leva, LEG221): si salvano con la carriera e nei dati ci sono come gli altri.
"""
import random
import re

import draft
import giocatori as gm
import inventati as inv
import nomi as nm

# LEG314: quanti figli d'arte in una classe, con che peso, e chi può essere il padre
QUANTI = ((0, 50), (1, 40), (2, 10))
ETA_PADRE = (18, 45)            # anni del padre quando nasce
STAGIONI_PADRE = 2              # stagioni nella lega
PICCO_PADRE = 66.0              # di chi è stato qualcuno; i più forti hanno più probabilità
PESO_FRATELLI = 8               # chi ha già un figlio nella lega: i fratelli si vedono più spesso
FIGLI_MASSIMI = 3
# LEG315: quanto è forte: «erede» 7 volte su 10, altrimenti porta solo il nome
EREDI = 0.7
PICCO_EREDE, CASO_EREDE = 76.0, 4.0        # media tra il picco del padre e 76, più gauss(0; 4)
LIMITI_EREDE = (68.0, 88.0)
LIMITI_NOME = (56.0, 66.0)
FORBICE_EREDE = (10.0, 12.0)    # il potenziale di un erede è largo, con tanto BOOM e poco BUST
BOOM_EREDE, BUST_EREDE = (30, 45), (5, 20)
RUMORE_AREE, RUMORE_TENDENZE, RUMORE_CAPACITA = 4.0, 8.0, 3.0
ALTEZZA = (1.0, 4.0)            # centimetri rispetto al padre: media e deviazione
ALTRA_POSIZIONE = 0.25          # quante volte gioca in una posizione secondaria del padre
FASCE = ((80.0, "S"), (72.0, "A"), (64.0, "B"), (56.0, "C"))

SUFFISSI = ("Jr.", "II", "III", "IV", "V", "VI")
SUFFISSO = re.compile(r",?\s+(Jr|Sr|II|III|IV|V|VI)\.?$", re.IGNORECASE)
# chi ha già un figlio nel catalogo con un altro nome (LeBron James Jr. è Bronny): il prossimo è il secondo
GIA_FIGLI = {"lebron james": 0}


def nome_base(nome):
    """(«Larry Nance», 0) da «Larry Nance Jr.»: il nome senza suffisso e il posto del suffisso in SUFFISSI, −1 se non c'è."""
    m = SUFFISSO.search(nome)
    if m is None:
        return nome, -1
    s = m.group(1).upper()
    posto = -1 if s == "SR" else 0 if s == "JR" else SUFFISSI.index(s)
    return nome[:m.start()], posto


def suffissi_usati(nomi):
    """{nome senza suffisso, normalizzato: l'ultimo suffisso usato (il posto in SUFFISSI)}, per chi ne ha uno."""
    usati = dict(GIA_FIGLI)
    for nome in nomi:
        base, posto = nome_base(nome)
        if posto >= 0:
            k = nm.normalizza(base)
            usati[k] = max(posto, usati.get(k, -1))
    return usati


def nome_figlio(padre, usati):
    """LEG314: il nome del prossimo figlio: quello del padre più il primo suffisso dopo il suo e dopo quelli già usati; dopo
    un «Jr.» viene «III». None se i suffissi sono finiti."""
    base, posto = nome_base(padre)
    primo = max(posto + 1 if posto != 0 else 2, usati.get(nm.normalizza(base), -1) + 1)
    return f"{base} {SUFFISSI[primo]}" if primo < len(SUFFISSI) else None


def eta_oggi(g, stagione):
    """L'età di un giocatore nella stagione indicata: chi si è ritirato non compie più gli anni nella lega."""
    return g.eta + (max(0, stagione - 1 - g.ritirato_nel) if g.ritirato else 0)


def figli_di(lega, gid):
    return [g for g in lega.giocatori.values() if g.padre == gid]


def padri(lega, eta):
    """LEG314: chi può avere un figlio di quest'età nella classe di questa stagione: [(giocatore, peso)]."""
    quanti = {}
    for g in lega.giocatori.values():
        if g.padre is not None:
            quanti[g.padre] = quanti.get(g.padre, 0) + 1
    esito = []
    for g in lega.giocatori.values():
        if g.stagioni_in_rosa < STAGIONI_PADRE or g.picco < PICCO_PADRE or (g.ritirato and not g.ritirato_nel):
            continue
        alla_nascita = eta_oggi(g, lega.contesto.stagione) - eta
        if ETA_PADRE[0] <= alla_nascita <= ETA_PADRE[1] and quanti.get(g.id, 0) < FIGLI_MASSIMI:
            esito.append((g, (g.picco - PICCO_PADRE + 2.0) * (PESO_FRATELLI if g.id in quanti else 1)))
    return esito


def _limita(x, basso, alto):
    return max(basso, min(alto, round(x)))


def scheda(padre, nome, livello, dati, rnd):
    """LEG315: la scheda del figlio, come quelle del catalogo: le aree, le capacità e le tendenze del padre spostate al suo
    livello, con un po' di caso. Restituisce (scheda, informazioni)."""
    posizione, secondarie = padre.posizione, [p for p in padre.secondarie if p not in padre.apprese]
    if secondarie and rnd.random() < ALTRA_POSIZIONE:
        posizione, secondarie = secondarie[0], [padre.posizione]
    pesi = {a: dati.pesi_aree[a][posizione] for a in padre.aree}
    grezze = {a: v + rnd.gauss(0, RUMORE_AREE) for a, v in padre.aree.items()}
    sposta = livello - sum(grezze[a] * p for a, p in pesi.items()) / sum(pesi.values())
    aree = {a: _limita(v + sposta, 1, 99) for a, v in grezze.items()}
    capacita = {}
    for k, v in padre.capacita.items():
        a1, a2, p = dati.formule[k]
        diverso = p * (aree[a1] - padre.aree[a1]) + (1 - p) * (aree[a2] - padre.aree[a2])
        capacita[k] = _limita(v + diverso + rnd.gauss(0, RUMORE_CAPACITA), 1, 99)
    tendenze = {k: _limita(v + rnd.gauss(0, RUMORE_TENDENZE), 0, 100) for k, v in padre.tendenze.items()}
    del_padre = dati.info.get(padre.id) or {}
    alto, peso = del_padre.get("altezza"), del_padre.get("peso")
    centimetri = round(alto + rnd.gauss(*ALTEZZA)) if alto else None
    info = {"nazione": " / ".join(dati.nazioni.get(padre.id, ())), "anno": None, "circuito": "", "squadre": [],
            "mano": "sinistra" if rnd.random() < inv.QUOTA_MANCINI else "destra", "altezza": centimetri,
            "peso": round(peso * (centimetri / alto) ** 2) if alto and peso else None}
    return {"nome": nome, "fascia": next((f for soglia, f in FASCE if livello >= soglia), "D"),
            "livello": round(livello, 1), "posizione": posizione, "secondarie": secondarie, "aree": aree,
            "tendenze": tendenze, "capacita": capacita}, info


def entrano(lega):
    """LEG314, LEG315: a inizio stagione, i figli d'arte che saranno nella classe del prossimo draft, già tra i giocatori
    della carriera. Non usa il caso della lega. Restituisce i nuovi."""
    rnd = random.Random(f"{lega.seme}|figli|{lega.contesto.stagione}")
    quanti = rnd.choices([n for n, _ in QUANTI], weights=[p for _, p in QUANTI])[0]
    if not quanti:
        return []
    usati = suffissi_usati(g.nome for g in lega.giocatori.values())
    profili = None
    nuovi, schede = [], {"giocatori": {}, "info": {}, "nazioni": {}}
    primo = 1 + max((int(i[len(inv.PREFISSO_GIOCATORI):]) for i in lega.giocatori
                     if i.startswith(inv.PREFISSO_GIOCATORI)), default=0)
    for _ in range(quanti):
        eta = round(rnd.triangular(*draft.ETA_CLASSE))
        candidati = [(g, p) for g, p in padri(lega, eta) if all(x.padre != g.id for x in nuovi)
                     and nome_figlio(g.nome, usati) is not None]
        if not candidati:
            continue
        padre = rnd.choices([g for g, _ in candidati], weights=[p for _, p in candidati])[0]
        nome = nome_figlio(padre.nome, usati)
        usati.update(suffissi_usati([nome]))
        erede = rnd.random() < EREDI
        livello = (max(LIMITI_EREDE[0], min(LIMITI_EREDE[1], (padre.picco + PICCO_EREDE) / 2 + rnd.gauss(0, CASO_EREDE)))
                   if erede else rnd.uniform(*LIMITI_NOME))
        gid = f"{inv.PREFISSO_GIOCATORI}{primo + len(nuovi):05d}"
        schede["giocatori"][gid], schede["info"][gid] = scheda(padre, nome, livello, lega.dati, rnd)
        schede["nazioni"][gid] = tuple(lega.dati.nazioni.get(padre.id, ())) or (inv.NAZIONE_RIPIEGO,)
        if profili is None:
            veri = lega.dati.veri if lega.dati.veri is not None else lega.dati
            profili = gm.profili_medi(list(veri.giocatori.values()), veri.pesi_aree)
        g = gm.crea(gid, schede["giocatori"][gid], rnd, lega.dati.pesi_aree, profili, copia=False)
        g.padre, g.z_pubblico = padre.id, rnd.gauss(0, 1)
        g.imposta_eta(eta, rnd)
        if erede:
            gm.apri_potenziale(g, rnd, rnd.uniform(*FORBICE_EREDE), rnd.randint(*BOOM_EREDE), rnd.randint(*BUST_EREDE))
        draft.matura(g, rnd)
        nuovi.append(g)
    if nuovi:
        prima = lega.leva or {"numero": 0, "giocatori": {}, "info": {}, "nazioni": {}}
        lega.leva = {**prima, **{k: {**prima[k], **schede[k]} for k in schede}}
        lega.dati = inv.con_leva(lega.dati, schede)
        lega.giocatori.update((g.id, g) for g in nuovi)
    return nuovi

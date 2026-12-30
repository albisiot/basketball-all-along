"""Il salvataggio di una carriera in due parti (DEC118; SPECIFICA, sezione 6, «Salvataggio»).

- Il fondo: quello che nella carriera non cambia, circa due terzi di tutto. Le schede di ogni giocatore (aree,
  tendenze, capacità e quote del declino, che il motore non tocca mai), i giocatori della riserva per intero, che
  restano fermi finché non entrano nella lega, e i cataloghi inventati. Si scrive una volta sola e si rifà solo quando
  entra una leva (LEG221).
- La parte viva: tutto il resto, che si scrive dopo ogni azione. Ha la sigla del suo fondo: senza quello non si apre.

Il file di una carriera esportata le tiene insieme. I salvataggi di prima (versione 1) erano un pickle solo: si aprono
come sempre e diventano in due parti alla prima azione.

Chi cambia una scheda o un giocatore della riserva perde la modifica alla riapertura: `cambiati` li trova, e i test lo
controllano per stagioni intere.

Un file può arrivare da chiunque, e un pickle qualunque può far eseguire codice a chi lo apre: qui si apre solo con il
`Filtro`, che conosce le classi del gioco e poche altre (DEC119).
"""
import collections
import copyreg
import dataclasses
import datetime
import gc
import io
import os
import pickle
import random
import struct
import sys
import types
import zlib
from contextlib import contextmanager

import giocatori as gm
import salute as sl

VERSIONE = 2
FIRMA = b"BAA2"             # i primi byte del file di una carriera
LUNGHEZZA = struct.Struct("<I")
SCHEDA = ("aree", "tendenze", "capacita", "quote_declino")
MASSIMO = 128 * 1024 * 1024   # byte di una parte aperta: ora sono circa 10 milioni, una carriera lunghissima resta sotto
# DEC119: le classi di Python che una carriera può contenere, oltre a quelle del motore
DI_PYTHON = {(x.__module__, x.__name__): x for x in (
    random.Random, datetime.date, datetime.datetime, datetime.timedelta, collections.Counter, collections.defaultdict,
    collections.OrderedDict, collections.deque, types.SimpleNamespace, range)}


class NonLeggibile(ValueError):
    """Il file non è una carriera, è rovinato o contiene qualcosa che il gioco non scrive."""

    def __init__(self, testo="Salvataggio non leggibile"):
        super().__init__(testo)


class Fondo:
    """Il fondo di una carriera aperta: i byte, la sigla e che cosa contiene, per sapere quando va rifatto."""

    def __init__(self, byte, fermi, quanti, inventati, leva):
        self.byte = byte
        self.sigla = sigla(byte)
        self.fermi = fermi            # id dei giocatori che stavano nella riserva
        self.quanti = quanti          # giocatori della carriera
        self.inventati = inventati
        self.leva = leva

    def vale(self, lega):
        return (self.quanti == len(lega.giocatori) and self.inventati is lega.inventati and self.leva is lega.leva
                and all(g.id in self.fermi for g in lega.riserva))


def sigla(byte):
    return f"{zlib.crc32(byte):08x}-{len(byte)}"


@contextmanager
def senza_pause():
    """Il pickle crea e legge centinaia di migliaia di oggetti: la raccolta automatica della memoria, che li
    ripasserebbe tutti più volte, aspetta la fine."""
    attiva = gc.isenabled()
    gc.disable()
    try:
        yield
    finally:
        if attiva:
            gc.enable()


# ---------------------------------------------------------------- scrittura

def contenuto_fondo(lega):
    fermi = {g.id: g for g in lega.riserva}
    return {"versione": VERSIONE, "ordine": list(lega.giocatori), "fermi": fermi,
            "schede": {i: tuple(getattr(g, k) for k in SCHEDA) for i, g in lega.giocatori.items() if i not in fermi},
            "inventati": lega.inventati, "leva": lega.leva}


def crea_fondo(lega):
    x = contenuto_fondo(lega)
    with senza_pause():
        byte = zlib.compress(pickle.dumps(x, protocol=5), 6)
    return Fondo(byte, frozenset(x["fermi"]), len(lega.giocatori), lega.inventati, lega.leva)


def fermo(id):
    """Nella parte viva, il posto di un giocatore della riserva: lo risolve il Lettore."""
    raise ValueError("Serve il fondo della carriera")


def mosso(id):
    """Nella parte viva, un giocatore senza la sua scheda: lo risolve il Lettore."""
    raise ValueError("Serve il fondo della carriera")


def scrivi_viva(stato, fondo):
    """I byte della parte viva, non compressi. stato: Carriera.__getstate__(). Salute e disciplina di chi le ha come
    nuove (quasi tutti gli svincolati) non si scrivono: il modello è alla voce «serie»."""
    lega = stato["lega"]
    in_riserva = {g.id for g in lega.riserva}
    serie = {"salute": sl.Salute().__dict__, "disciplina": sl.Disciplina().__dict__}

    def riduci(g):
        if g.id in in_riserva:
            return fermo, (g.id,)
        x = g.__dict__.copy()
        for k in SCHEDA:
            del x[k]
        for k, nuovo in serie.items():
            if x[k].__dict__ == nuovo:
                del x[k]
        return mosso, (g.id,), x

    stato = {**stato, "lega": dataclasses.replace(
        lega, giocatori={i: g for i, g in lega.giocatori.items() if i not in in_riserva},
        riserva=tuple(g.id for g in lega.riserva), inventati=None, leva=None)}
    uscita = io.BytesIO()
    p = pickle.Pickler(uscita, protocol=5)
    p.dispatch_table = {**copyreg.dispatch_table, gm.Giocatore: riduci}
    with senza_pause():
        p.dump({"versione": VERSIONE, "fondo": fondo.sigla, "serie": serie, "stato": stato})
    return uscita.getvalue()


def componi(viva, fondo):
    """Il file di una carriera esportata, dai byte delle due parti."""
    return FIRMA + LUNGHEZZA.pack(len(fondo)) + fondo + zlib.compress(viva, 6)


# ---------------------------------------------------------------- lettura

def completa(*oggetti):
    """Mette i campi nati dopo il salvataggio, con il loro valore di partenza, agli oggetti (dataclass) che non li hanno.
    Quelli con un valore semplice li dà già la classe: mancano solo dizionari, liste e insiemi."""
    for o in oggetti:
        if o is not None:
            for f in dataclasses.fields(o):
                if f.name not in o.__dict__ and f.default_factory is not dataclasses.MISSING:
                    o.__dict__[f.name] = f.default_factory()


def decomprimi(byte):
    """I byte aperti, mai più di MASSIMO: poche migliaia di byte compressi possono diventare miliardi."""
    z = zlib.decompressobj()
    x = z.decompress(byte, MASSIMO)
    if not z.eof:
        raise NonLeggibile()
    return x


class Filtro(pickle.Unpickler):
    """DEC119: legge un pickle che può creare solo oggetti delle classi del motore (quelle definite nei suoi moduli, mai
    le funzioni) e di DI_PYTHON. Il resto non si cerca nemmeno."""

    def __init__(self, byte):
        super().__init__(io.BytesIO(byte))
        self.com_erano = {}   # classe -> i suoi attributi prima di leggere

    def find_class(self, modulo, nome):
        classe = DI_PYTHON.get((modulo, nome))
        if classe is None:
            m = sys.modules.get(modulo)
            if modulo != __name__ and os.path.dirname(getattr(m, "__file__", None) or "") == os.path.dirname(__file__):
                classe = vars(m).get(nome)
            if not isinstance(classe, type) or classe.__module__ != modulo:
                raise NonLeggibile()
        self.com_erano.setdefault(classe, dict(vars(classe)))
        return classe

    def apri(self):
        """Il contenuto. Un pickle può anche scrivere sugli attributi di una classe che ha chiesto: se lo fa la classe
        torna com'era e il file si rifiuta."""
        try:
            return self.load()
        finally:
            if any([self.rimetti(classe, prima) for classe, prima in self.com_erano.items()]):
                raise NonLeggibile()

    @staticmethod
    def rimetti(classe, prima):
        adesso = dict(vars(classe))
        cambiati = [k for k in {**prima, **adesso} if k not in prima or k not in adesso or prima[k] is not adesso[k]]
        for k in cambiati:
            if k in prima:
                setattr(classe, k, prima[k])
            else:
                delattr(classe, k)
        return bool(cambiati)


class Lettore(Filtro):
    """Legge la parte viva e rimette al loro posto le schede e i giocatori della riserva."""

    def __init__(self, viva, fondo):
        super().__init__(viva)
        self.fermi, self.schede = fondo["fermi"], fondo["schede"]

    def find_class(self, modulo, nome):
        if modulo == __name__ and nome in ("fermo", "mosso"):
            return getattr(self, nome)
        return super().find_class(modulo, nome)

    def fermo(self, id):
        return self.fermi[id]

    def mosso(self, id):
        g = gm.Giocatore.__new__(gm.Giocatore)
        f = self.fermi.get(id)   # chi è uscito dalla riserva dopo il fondo
        for k, x in zip(SCHEDA, self.schede[id] if f is None else [getattr(f, k) for k in SCHEDA]):
            setattr(g, k, x)
        return g


def leggi(viva, byte_fondo):
    """(stato della Carriera, Fondo) dai byte delle due parti."""
    with senza_pause():
        f = Filtro(decomprimi(byte_fondo)).apri()
        x = Lettore(viva, f).apri()
    if not isinstance(x, dict) or x.get("versione") != VERSIONE or f.get("versione") != VERSIONE:
        raise NonLeggibile("Salvataggio di una versione diversa del gioco")
    fondo = Fondo(byte_fondo, frozenset(f["fermi"]), len(f["ordine"]), f["inventati"], f["leva"])
    if x["fondo"] != fondo.sigla:
        raise NonLeggibile()
    stato, lega, serie = x["stato"], x["stato"]["lega"], x["serie"]
    vivi, fermi = lega.giocatori, f["fermi"]
    for g in vivi.values():
        if "salute" not in g.__dict__:
            g.salute = sl.Salute(**serie["salute"])
        if "disciplina" not in g.__dict__:
            g.disciplina = sl.Disciplina(dict(serie["disciplina"]["tecnici"]), serie["disciplina"]["squalifica"])
    lega.giocatori = {i: vivi[i] if i in vivi else fermi[i] for i in f["ordine"]}
    lega.riserva = [fermi[i] for i in lega.riserva]
    if "europa" in lega.__dict__:   # LEG301: le carriere con le squadre NBA create prima di DEC144
        lega.europa = [fermi[i] for i in lega.europa]
    lega.inventati, lega.leva = f["inventati"], f["leva"]
    return stato, fondo


def leggi_unico(file):
    """Il contenuto di un salvataggio di prima di DEC118, un pickle solo."""
    with senza_pause():
        return Filtro(decomprimi(file)).apri()


def separa(file):
    """(parte viva, fondo) dal file di una carriera esportata; None se il file è di prima (versione 1)."""
    if not file.startswith(FIRMA):
        return None
    inizio = len(FIRMA) + LUNGHEZZA.size
    fine = inizio + LUNGHEZZA.unpack_from(file, len(FIRMA))[0]
    return decomprimi(file[fine:]), file[inizio:fine]


# ---------------------------------------------------------------- controllo

def cambiati(lega, fondo):
    """Gli id di chi non è più come nel fondo, schede e giocatori della riserva (e «cataloghi» per quelli inventati):
    alla riapertura tornerebbe com'era. Deve essere sempre vuoto (tests/test_salvataggio.py)."""
    f = pickle.loads(zlib.decompress(fondo.byte))
    in_riserva = {g.id for g in lega.riserva}
    esito = []
    for i, g in lega.giocatori.items():
        nel_fondo = f["fermi"].get(i)
        scheda = f["schede"][i] if nel_fondo is None else tuple(getattr(nel_fondo, k) for k in SCHEDA)
        if scheda != tuple(getattr(g, k) for k in SCHEDA) or (i in in_riserva and vars(g) != vars(nel_fondo)):
            esito.append(i)
    if (f["inventati"], f["leva"]) != (lega.inventati, lega.leva):
        esito.append("cataloghi")
    return esito

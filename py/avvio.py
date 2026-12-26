"""Avvio nel browser (Pyodide; SPECIFICA, sezione 6, «Architettura»): il worker scrive i moduli del motore nella
cartella /gioco, poi chiama queste funzioni. Il motore usa solo la libreria standard (DEC12), quindi qui non si
creano moduli finti: si prepara la cartella, si caricano i dati del pacchetto e si passano i salvataggi tra il motore
e il worker attraverso file della cartella (il worker li legge e li scrive in IndexedDB).

Le risposte sono JSON come quelle di gioco.api: {ok, dati} oppure {ok: false, errore}.
"""
import gzip
import importlib
import json
import os
import pickle
import sys

CARTELLA = "/gioco"
GZIP = b"\x1f\x8b"


def prepara(cartella=CARTELLA):
    """Mette la cartella dei moduli nel percorso di Python e dimentica gli elenchi dei file già letti."""
    if cartella not in sys.path:
        sys.path.insert(0, cartella)
    importlib.invalidate_caches()


def carica(percorso):
    """Legge il pacchetto dei dati (gzip di un pickle fatto solo di tipi di base), lo passa a
    gioco.carica_dati_gioco e cancella il file. Restituisce le opzioni per la pagina."""
    import gioco
    with open(percorso, "rb") as f:
        dati = f.read()
    os.remove(percorso)
    if dati[:2] == GZIP:
        dati = gzip.decompress(dati)
    gioco.carica_dati_gioco(pickle.loads(dati))
    return gioco.api("opzioni")


def _scrivi(percorso, dati):
    with open(percorso, "wb") as f:
        f.write(dati)


def _leggi(percorso):
    """I byte di un file, che poi si cancella."""
    with open(percorso, "rb") as f:
        dati = f.read()
    os.remove(percorso)
    return dati


def salva(percorso):
    """DEC118: scrive in un file la parte viva della carriera aperta (gioco.salva_parti) e dice la sigla del suo fondo."""
    import gioco
    try:
        viva, fondo = gioco.salva_parti()
    except ValueError as e:
        return json.dumps({"ok": False, "errore": str(e)}, ensure_ascii=False)
    _scrivi(percorso, viva)
    return json.dumps({"ok": True, "dati": len(viva), "fondo": fondo.sigla})


def fondo(percorso):
    """Scrive in un file il fondo della carriera appena salvata: serve solo quando sul dispositivo non c'è ancora."""
    import gioco
    _scrivi(percorso, gioco.SESSIONE.carriera.fondo.byte)


def file(percorso):
    """Scrive il file della carriera aperta, com'è adesso (Esporta quando l'ultimo salvataggio non è riuscito)."""
    import gioco
    _scrivi(percorso, gioco.salva())


def componi(viva, fondo, percorso):
    """Il file di una carriera salvata, dai file delle sue due parti, che si cancellano."""
    import salvataggio
    _scrivi(percorso, salvataggio.componi(_leggi(viva), _leggi(fondo)))


def apri(percorso, fondo=None):
    """Riapre la carriera salvata nel file (gioco.ripristina), con quello del suo fondo se è in due parti, e cancella i
    file. Restituisce lo stato."""
    import gioco
    dati, byte_fondo = _leggi(percorso), _leggi(fondo) if fondo else None
    try:
        gioco.ripristina(dati, byte_fondo)
    except ValueError as e:
        return json.dumps({"ok": False, "errore": str(e)}, ensure_ascii=False)
    return gioco.api("stato")

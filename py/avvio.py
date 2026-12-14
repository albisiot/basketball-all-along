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


def salva(percorso):
    """Scrive in un file i byte del salvataggio della carriera aperta (gioco.salva)."""
    import gioco
    try:
        dati = gioco.salva()
    except ValueError as e:
        return json.dumps({"ok": False, "errore": str(e)}, ensure_ascii=False)
    with open(percorso, "wb") as f:
        f.write(dati)
    return json.dumps({"ok": True, "dati": len(dati)})


def apri(percorso):
    """Riapre la carriera salvata nel file (gioco.ripristina) e cancella il file. Restituisce lo stato."""
    import gioco
    with open(percorso, "rb") as f:
        dati = f.read()
    os.remove(percorso)
    try:
        gioco.ripristina(dati)
    except ValueError as e:
        return json.dumps({"ok": False, "errore": str(e)}, ensure_ascii=False)
    return gioco.api("stato")

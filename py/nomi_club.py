"""Nomi dei club (DEC106, LEG238): città del Nord America + soprannome in inglese, come nella NBA, ma con squadre che non
esistono. Ogni carriera ha i suoi, estratti con il suo seme, e in una lega nessuna città e nessun soprannome si ripete."""

CITTA = (
    "Albuquerque", "Anchorage", "Atlanta", "Austin", "Baltimore", "Birmingham", "Boise", "Boston", "Brooklyn", "Buffalo",
    "Calgary", "Charleston", "Charlotte", "Chicago", "Cincinnati", "Cleveland", "Columbus", "Dallas", "Denver",
    "Des Moines", "Detroit", "Edmonton", "El Paso", "Fresno", "Halifax", "Hartford", "Honolulu", "Houston",
    "Indianapolis", "Jacksonville", "Kansas City", "Las Vegas", "Little Rock", "Los Angeles", "Louisville", "Memphis",
    "Miami", "Milwaukee", "Minneapolis", "Montreal", "Nashville", "New Orleans", "New York", "Newark", "Norfolk",
    "Oakland", "Oklahoma City", "Omaha", "Orlando", "Ottawa", "Philadelphia", "Phoenix", "Pittsburgh", "Portland",
    "Providence", "Quebec City", "Raleigh", "Reno", "Richmond", "Rochester", "Sacramento", "Salt Lake", "San Antonio",
    "San Diego", "San Francisco", "San Jose", "Savannah", "Seattle", "Spokane", "St. Louis", "Tampa", "Toronto",
    "Tucson", "Tulsa", "Vancouver", "Washington", "Wichita", "Winnipeg",
)
# LEG259: longitudine ovest di ogni città, in gradi: dice chi sta a Est e chi a Ovest
LONGITUDINE = dict(zip(CITTA, (
    107, 150, 84, 98, 77, 87, 116, 71, 74, 79,
    114, 80, 81, 88, 85, 82, 83, 97, 105,
    94, 83, 114, 106, 120, 64, 73, 158, 95,
    86, 82, 95, 115, 92, 118, 86, 90,
    80, 88, 93, 74, 87, 90, 74, 74, 76,
    122, 98, 96, 81, 76, 75, 112, 80, 123,
    71, 71, 79, 120, 77, 78, 121, 112, 99,
    117, 122, 122, 81, 122, 117, 90, 82, 79,
    111, 96, 123, 77, 97, 97,
)))
# LEG288: latitudine e longitudine di ogni città, in gradi, per la lunghezza dei viaggi
COORDINATE = {
    "Albuquerque": (35.1, -106.7), "Anchorage": (61.2, -149.9), "Atlanta": (33.7, -84.4), "Austin": (30.3, -97.7),
    "Baltimore": (39.3, -76.6), "Birmingham": (33.5, -86.8), "Boise": (43.6, -116.2), "Boston": (42.4, -71.1),
    "Brooklyn": (40.65, -73.95), "Buffalo": (42.9, -78.9), "Calgary": (51.0, -114.1), "Charleston": (32.8, -79.9),
    "Charlotte": (35.2, -80.8), "Chicago": (41.9, -87.6), "Cincinnati": (39.1, -84.5), "Cleveland": (41.5, -81.7),
    "Columbus": (40.0, -83.0), "Dallas": (32.8, -96.8), "Denver": (39.7, -105.0), "Des Moines": (41.6, -93.6),
    "Detroit": (42.3, -83.0), "Edmonton": (53.5, -113.5), "El Paso": (31.8, -106.5), "Fresno": (36.7, -119.8),
    "Halifax": (44.6, -63.6), "Hartford": (41.8, -72.7), "Honolulu": (21.3, -157.9), "Houston": (29.8, -95.4),
    "Indianapolis": (39.8, -86.2), "Jacksonville": (30.3, -81.7), "Kansas City": (39.1, -94.6), "Las Vegas": (36.2, -115.1),
    "Little Rock": (34.7, -92.3), "Los Angeles": (34.1, -118.2), "Louisville": (38.3, -85.8), "Memphis": (35.1, -90.0),
    "Miami": (25.8, -80.2), "Milwaukee": (43.0, -87.9), "Minneapolis": (45.0, -93.3), "Montreal": (45.5, -73.6),
    "Nashville": (36.2, -86.8), "New Orleans": (30.0, -90.1), "New York": (40.75, -74.0), "Newark": (40.7, -74.2),
    "Norfolk": (36.9, -76.3), "Oakland": (37.8, -122.3), "Oklahoma City": (35.5, -97.5), "Omaha": (41.3, -96.0),
    "Orlando": (28.5, -81.4), "Ottawa": (45.4, -75.7), "Philadelphia": (40.0, -75.2), "Phoenix": (33.4, -112.1),
    "Pittsburgh": (40.4, -80.0), "Portland": (45.5, -122.7), "Providence": (41.8, -71.4), "Quebec City": (46.8, -71.2),
    "Raleigh": (35.8, -78.6), "Reno": (39.5, -119.8), "Richmond": (37.5, -77.4), "Rochester": (43.2, -77.6),
    "Sacramento": (38.6, -121.5), "Salt Lake": (40.8, -111.9), "San Antonio": (29.4, -98.5), "San Diego": (32.7, -117.2),
    "San Francisco": (37.8, -122.45), "San Jose": (37.3, -121.9), "Savannah": (32.1, -81.1), "Seattle": (47.6, -122.3),
    "Spokane": (47.7, -117.4), "St. Louis": (38.6, -90.2), "Tampa": (28.0, -82.5), "Toronto": (43.7, -79.4),
    "Tucson": (32.2, -110.9), "Tulsa": (36.2, -96.0), "Vancouver": (49.3, -123.1), "Washington": (38.9, -77.0),
    "Wichita": (37.7, -97.3), "Winnipeg": (49.9, -97.1),
}
# LEG299: squadre che non hanno il nome della loro città: come comincia il nome → dove giocano
ALTRI_LUOGHI = {"Golden State": "San Francisco", "Indiana": "Indianapolis", "LA": "Los Angeles", "Minnesota": "Minneapolis",
                "Utah": "Salt Lake"}
# soprannome → i due colori dello stemma. Nessuno è di una squadra NBA di oggi e le prime tre lettere sono tutte diverse:
# sono la sigla del club
COLORI = {
    "Admirals": ("#1e3a8a", "#fbbf24"), "Anchors": ("#0c4a6e", "#e2e8f0"), "Archers": ("#166534", "#fef9c3"),
    "Aviators": ("#0ea5e9", "#1e293b"), "Bandits": ("#18181b", "#f4f4f5"), "Barons": ("#6d28d9", "#fbbf24"),
    "Bears": ("#422006", "#f59e0b"), "Blizzard": ("#e2e8f0", "#0369a1"), "Captains": ("#1d4ed8", "#f8fafc"),
    "Cobras": ("#4d7c0f", "#1c1917"), "Colonels": ("#57534e", "#f97316"), "Comets": ("#4338ca", "#facc15"),
    "Condors": ("#111827", "#dc2626"), "Coyotes": ("#a8a29e", "#7c2d12"), "Cyclones": ("#64748b", "#a3e635"),
    "Dragons": ("#b91c1c", "#facc15"), "Drifters": ("#0f766e", "#fbbf24"), "Dukes": ("#1e40af", "#cbd5e1"),
    "Express": ("#facc15", "#111827"), "Falcons": ("#78350f", "#e5e7eb"), "Flames": ("#ea580c", "#7f1d1d"),
    "Foxes": ("#c2410c", "#fff7ed"), "Generals": ("#3f6212", "#fde68a"), "Glaciers": ("#1e3a8a", "#a5f3fc"),
    "Guardians": ("#334155", "#fbbf24"), "Herons": ("#155e75", "#d6d3d1"), "Huskies": ("#475569", "#f8fafc"),
    "Ironmen": ("#292524", "#a8a29e"), "Jaguars": ("#15803d", "#111827"), "Jesters": ("#86198f", "#a3e635"),
    "Knights": ("#0f172a", "#e2e8f0"), "Lancers": ("#9f1239", "#e7e5e4"), "Legends": ("#a16207", "#1c1917"),
    "Mammoths": ("#7c2d12", "#fbbf24"), "Marshals": ("#92400e", "#fef3c7"), "Meteors": ("#312e81", "#fb923c"),
    "Miners": ("#44403c", "#fde047"), "Monarchs": ("#7e22ce", "#e9d5ff"), "Mustangs": ("#9a3412", "#1e293b"),
    "Nomads": ("#b45309", "#ecfeff"), "Orcas": ("#083344", "#f8fafc"), "Outlaws": ("#7f1d1d", "#d6d3d1"),
    "Owls": ("#5b21b6", "#fef3c7"), "Panthers": ("#1c1917", "#c084fc"), "Phantoms": ("#27272a", "#22d3ee"),
    "Pilots": ("#0369a1", "#fde047"), "Pioneers": ("#065f46", "#fcd34d"), "Ravens": ("#020617", "#818cf8"),
    "Royals": ("#4c1d95", "#fde68a"), "Scorpions": ("#f59e0b", "#1c1917"), "Sentinels": ("#0f766e", "#e2e8f0"),
    "Sharks": ("#334155", "#38bdf8"), "Stallions": ("#dc2626", "#f8fafc"), "Storm": ("#365314", "#fde047"),
    "Strikers": ("#be123c", "#1e293b"), "Titans": ("#0c4a6e", "#fb7185"), "Tornadoes": ("#4b5563", "#fb923c"),
    "Vikings": ("#991b1b", "#fde68a"), "Vipers": ("#047857", "#d9f99d"), "Voyagers": ("#0891b2", "#fde68a"),
}
SOPRANNOMI = tuple(COLORI)
# squadre vere, di oggi o di ieri, di altre leghe o di altri sport: questi accostamenti non escono mai
VERE = {
    "Admirals": ("Milwaukee", "Norfolk"), "Aviators": ("Las Vegas",), "Bandits": ("Buffalo", "Tampa"),
    "Barons": ("Birmingham", "Cleveland"), "Bears": ("Chicago", "Newark"), "Blizzard": ("Buffalo",),
    "Captains": ("Cleveland",), "Colonels": ("Louisville",), "Comets": ("Houston", "Kansas City"),
    "Coyotes": ("Phoenix",), "Dragons": ("Montreal", "Seattle", "San Antonio"), "Dukes": ("Albuquerque",),
    "Express": ("Los Angeles", "Memphis"), "Falcons": ("Atlanta",), "Flames": ("Atlanta", "Calgary"),
    "Generals": ("Washington",), "Guardians": ("Cleveland", "New York", "Orlando"), "Huskies": ("Toronto",),
    "Jaguars": ("Jacksonville",), "Knights": ("Charlotte", "Las Vegas", "Nashville"), "Lancers": ("Rochester",),
    "Legends": ("Dallas",), "Mammoths": ("Denver", "Salt Lake"), "Monarchs": ("Kansas City", "Sacramento"),
    "Mustangs": ("Dallas",), "Nomads": ("Calgary",), "Orcas": ("Vancouver",), "Outlaws": ("Las Vegas", "Los Angeles", "Denver"),
    "Owls": ("Columbus", "Philadelphia"), "Panthers": ("Charlotte", "Miami", "Detroit", "Pittsburgh"),
    "Phantoms": ("Philadelphia",), "Pilots": ("Portland", "Seattle"), "Pioneers": ("Denver",), "Ravens": ("Baltimore",),
    "Royals": ("Cincinnati", "Kansas City", "Montreal", "Rochester"), "Scorpions": ("San Antonio", "Albuquerque"),
    "Sharks": ("San Jose", "Los Angeles", "Jacksonville"), "Stallions": ("Baltimore", "Birmingham"),
    "Storm": ("Seattle", "Tampa", "Portland"), "Strikers": ("Minneapolis",), "Titans": ("Nashville", "New York"),
    "Vikings": ("Minneapolis", "Cleveland"), "Vipers": ("Detroit", "Vancouver", "Orlando"),
}


def soprannome(nome):
    """Il soprannome del gioco con cui finisce un nome, se c'è («Seattle Comets» → Comets)."""
    parole = nome.split()
    ultima = parole[-1].casefold() if parole else ""
    return next((x for x in SOPRANNOMI if x.casefold() == ultima), None)


def citta(nome):
    """La città con cui comincia un nome, o dove gioca chi ha il nome di uno stato (LEG299); None se non è una di quelle
    del gioco."""
    x = nome.casefold()
    return next((k for k in CITTA if x == k.casefold() or x.startswith(k.casefold() + " ")),
                next((v for k, v in ALTRI_LUOGHI.items() if nome.startswith(k + " ")), None))


def longitudine(nome):
    """La longitudine della città con cui comincia un nome, o None se non è una di quelle del gioco."""
    return LONGITUDINE.get(citta(nome))


def a_est(nomi):
    """LEG259: chi sta nella conference dell'Est, dai nomi {numero: nome}: metà dei club, i più a est secondo la città
    (con un numero dispari l'Est ne ha uno in più). Chi ha una città che il gioco non conosce va dove c'è posto."""
    posti = (len(nomi) + 1) // 2
    note = {k: longitudine(n) for k, n in nomi.items()}
    citta = sorted((k for k in nomi if note[k] is not None), key=lambda k: (note[k], k))
    altri = [k for k in sorted(nomi) if note[k] is None]
    meta = (len(citta) + 1) // 2
    est = citta[:meta]
    est += altri[:posti - len(est)]
    return tuple(sorted(est[:posti]))


def somiglia(nome, altri):
    """Vero se un nome del gioco ha la stessa città o lo stesso soprannome di uno di questi."""
    s = soprannome(nome)
    citta = nome[:-len(s) - 1].casefold() if s else nome.casefold()
    return any(x.casefold() == citta or x.casefold().startswith(citta + " ") or soprannome(x) == s for x in altri)


def componi(rnd, quanti, usati=()):
    """Nomi nuovi a caso, con città e soprannomi che nei nomi già usati non ci sono."""
    prese = {citta(x) for x in usati}
    libere = [x for x in CITTA if x not in prese]
    liberi = [x for x in SOPRANNOMI if x not in {soprannome(n) for n in usati}]
    rnd.shuffle(libere)
    rnd.shuffle(liberi)
    esito = []
    for x in libere[:quanti]:
        s = next(s for s in liberi if x not in VERE.get(s, ()))
        liberi.remove(s)
        esito.append(f"{x} {s}")
    return esito


def colori(nomi, prima=()):
    """I colori di ogni club, nell'ordine dei nomi: quelli del suo soprannome o, se ha un nome diverso, quelli del nome che
    il caso gli aveva dato (prima); mai gli stessi per due club."""
    prima = list(prima) or [""] * len(nomi)
    esito, presi = [None] * len(nomi), set()
    for giro in (nomi, prima, SOPRANNOMI):
        for i in range(len(nomi)):
            if esito[i] is None:
                scelte = SOPRANNOMI if giro is SOPRANNOMI else [soprannome(giro[i])]
                s = next((s for s in scelte if s is not None and s not in presi), None)
                if s is not None:
                    presi.add(s)
                    esito[i] = list(COLORI[s])
    return esito

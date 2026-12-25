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


def longitudine(nome):
    """La longitudine della città con cui comincia un nome, o None se non è una di quelle del gioco."""
    x = nome.casefold()
    return next((v for k, v in LONGITUDINE.items() if x == k.casefold() or x.startswith(k.casefold() + " ")), None)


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
    presi = [x.casefold() for x in usati]
    citta = [x for x in CITTA if not any(n == x.casefold() or n.startswith(x.casefold() + " ") for n in presi)]
    liberi = [x for x in SOPRANNOMI if x not in {soprannome(n) for n in usati}]
    rnd.shuffle(citta)
    rnd.shuffle(liberi)
    esito = []
    for x in citta[:quanti]:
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

"""Planer-Kern (E0): reine Entscheidungslogik, ohne GPU, ohne Netz, ohne Tor.

Deterministisch: Zeit wird uebergeben (zustand.jetzt), nie time.time() im Kern.
Nur Standardbibliothek. Daten: planer/tabellen.py (ERGEBNIS_C).
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass, field

KARTEN = (0, 1, 2)  # SPEC Datenmodell: alle gleichberechtigt (Plan §8.1)
VRAM_JE_KARTE_MIB = 20480  # nvidia-smi (ERGEBNIS_C:2-5)

MIN_HALTE_S = 20.0  # SPEC: Mindesthaltezeit vor Umladen, aenderbar
BUENDEL_MAX = 8  # SPEC Schlange: max. Anfragen pro Buendelung
BUENDEL_T = 60.0  # SPEC Schlange: max. Dauer Buendelung in s
TOR_MAX_WAIT_S = 1800.0  # SPEC Anfrage: hartes Tor-Maximum
PRIO_STANDARD = 5  # SPEC: Standard-Prio
STRATA_UMLADE_S = 30.0  # Schwellwert: Sets mit groesserer Ladezeit (z. B. Strata) nur auf freien Karten

# --- Datenmodell -----------------------------------------------------------


@dataclass(frozen=True)
class SetInfo:
    """Beschreibung eines Sets (eine Instanz-Konfiguration)."""

    familie: str
    karten: tuple[int, ...]  # Karten, die EINE Instanz belegt
    exemplare_max: int  # gleichzeitige Instanzen des Sets (ueber alle Karten)
    ctx_je_slot: int  # Kontext je Slot
    slots: int  # parallele Slots je Instanz
    ladezeit_s: float  # Median warm (Plan §0); 60 wenn unbekannt
    vision: bool
    ports: tuple[int, ...]  # gleicher Port -> Konflikt (nie gleichzeitig)
    ram_gib: float  # RAM-Bedarf (Nemo), sonst 0
    medien: bool


@dataclass
class KartenZustand:
    """Zustand einer Karte: welches Set laeuft, wie voll, seit wann geladen."""

    set: str | None = None
    laufend: int = 0  # laufende Anfragen auf dieser Karte
    slots_frei: int = 0
    geladen_seit: float = 0.0  # Zeitstempel (zustand.jetzt-Basis)
    letzte_nutzung: float = 0.0


@dataclass
class Zustand:
    """Gesamtzustand: Karten + freier RAM + aktuelle Zeit (vom Aufrufer gesetzt)."""

    karten: dict[int, KartenZustand] = field(
        default_factory=lambda: {k: KartenZustand() for k in KARTEN}
    )
    ram_frei_gib: float = 0.0
    jetzt: float = 0.0


@dataclass
class Anfrage:
    """Eine eingehende Anfrage (GatewayHeader-Mapping, Plan §7)."""

    id: str
    modell: str  # Set- oder Familienname
    ctx_tokens: int  # Prompt + max_tokens geschätzt
    prio: int = PRIO_STANDARD  # 0 = VIP strikt vor allen; 1..9 Gewicht
    user: str = ""
    t_ein: float = 0.0
    max_wait_s: float | None = None  # None = Tor-Maximum 1800
    bilder: bool = False


@dataclass
class Entscheidung:
    """Das, was der Planer einer Anfrage zuordenet."""

    aktion: str  # senden|laden|umladen|warten|timeout|fehler
    set: str | None = None
    karten: tuple[int, ...] = ()
    grund: str = ""
    warte_geschaetzt_s: float = 0.0
    verdraengt: list[str] = field(default_factory=list)


# --- Tabellenanbindung ------------------------------------------------------


def _tab():
    """Lädt SETS/FAMILIEN/PORT-Konflikte aus tabellen.py (lazy, keine zirkuläre Importe)."""
    from mamuto import tabellen

    return tabellen


def sets_tabelle() -> dict[str, SetInfo]:
    """Gibt die SETS-Tabelle zurück."""
    return _tab().SETS


def familien_tabelle() -> dict[str, list[str]]:
    """Gibt die FAMILIEN-Tabelle zurück."""
    return _tab().FAMILIEN


def port_konflikte() -> dict[int, list[str]]:
    """Gibt Port -> belegende Sets zurück (SPEC: muse/drama 8326)."""
    return _tab().PORT_KONFLIKTE


def _ziel_varianten(modell: str) -> list[str]:
    """Loest Modellnamen (Set oder Familie) in eine Liste von Ziel-Sets auf.

    Ein Set-Name liefert die ganze Familie (alle Varianten), ein Familienname
    ebenfalls — so findet waehle_variante auch die groesseren Geschwister.
    """
    tab = _tab()
    if modell in tab.SETS:
        return list(tab.FAMILIEN[tab.SETS[modell].familie])
    if modell in tab.FAMILIEN:
        return list(tab.FAMILIEN[modell])
    return []


# --- Zustandshilfen ---------------------------------------------------------


def _belegte_sets(zustand: Zustand) -> set[str]:
    """Menge der auf Karten laufenden Sets."""
    return {kz.set for kz in zustand.karten.values() if kz.set is not None}


def _belegte_karten_von(zustand: Zustand, setname: str | None) -> set[int]:
    """Alle Karten, auf denen das genannte Set laeuft."""
    return {k for k, kz in zustand.karten.items() if kz.set == setname}


def _freie_karten(zustand: Zustand) -> list[int]:
    """Karten ohne Set (frei zum Laden)."""
    return [k for k in KARTEN if zustand.karten[k].set is None]


def _konflikt_zu(setname: str, zustand: Zustand) -> bool:
    """True, wenn ein ANDERES Set denselben Port wie setname belegt.

    Gleiches Set selbst ist kein Konflikt (mehrere Exemplare teilen sich den
    Port-Bereich; SPEC: Port-Konflikt gilt zwischen zwei SETS).
    """
    tab = _tab()
    info = tab.SETS[setname]
    for k, kz in zustand.karten.items():
        if kz.set is None or kz.set == setname:
            continue
        andere = tab.SETS[kz.set]
        if set(info.ports) & set(andere.ports):
            return True
    return False


def _exemplare_des_sets(zustand: Zustand, setname: str) -> list[KartenZustand]:
    """Kartenzustaende, die zum Set gehoeren (ein Exemplar je Karte)."""
    return [zustand.karten[k] for k in KARTEN if zustand.karten[k].set == setname]


def _slot_frei(zustand: Zustand, setname: str) -> KartenZustand | None:
    """Erste Instanz des Sets mit freiem Slot, sonst None."""
    for kz in _exemplare_des_sets(zustand, setname):
        if kz.slots_frei > 0:
            return kz
    return None


def _laden_eines_exemplars(zustand: Zustand, setname: str) -> tuple[int, ...] | None:
    """Karten-Tupel fuer EIN neues Exemplar des Sets, falls ladebar (RAM + Konflikt + Exemplare), sonst None."""
    tab = _tab()
    info = tab.SETS[setname]
    belegt = _belegte_karten_von(zustand, setname)
    if len(belegt) >= info.exemplare_max:
        return None  # max. Anzahl gleichzeitiger Instanzen erreicht
    frei = set(_freie_karten(zustand))
    if info.ram_gib > zustand.ram_frei_gib:
        return None
    if _konflikt_zu(setname, zustand):
        return None
    # Ein Exemplar belegt EINE Karte (SPEC: "Karten, die EINE Instanz belegt";
    # nemo3x = 3 Exemplare je eine Karte, Medien je eine Karte).
    if info.medien or (len(info.karten) > 1 and info.slots == len(info.karten)):
        for k in info.karten:
            if k in frei:
                return (k,)
        return None
    if len(info.karten) == 1:
        return (info.karten[0],) if info.karten[0] in frei else None
    # Chat-Sets (exemplare_max>1): ein Exemplar je Karte, auf JEDE freie Karte.
    # (SPEC: "Karten, die EINE Instanz belegt"; nemo3x = 3 Exemplare je eine Karte.)
    if info.exemplare_max > 1:
        for k in KARTEN:
            if k in frei:
                return (k,)
        return None
    # Mehrkarten-Sets (Strata 1+2): nur wenn ALLE 3 Karten frei sind — eine
    # belegte Karte blockiert das Laden (TESTSPEC Szenario 12).
    if len(frei) == len(KARTEN):
        return tuple(sorted(info.karten))
    return None


def _naechste_freie_karte(zustand: Zustand, setname: str) -> int | None:
    """Erste freie Karte fuer ein Einzelkarten-Exemplar des Sets (Reihenfolge 0,1,2).

    Einzelkarten-Set = karten-Tupel mit genau einer Karte, oder Medien-/3x-Sets
    (jede Instanz belegt eine Karte).
    """
    tab = _tab()
    info = tab.SETS[setname]
    if len(info.karten) == 1 or info.medien or info.slots == len(info.karten):
        frei = set(_freie_karten(zustand))
        for k in info.karten:
            if k in frei:
                return k
    return None


# --- Variantenwahl (SPEC: waehle_variante) ---------------------------------


def waehle_variante(familie: str, ctx_tokens: int, zustand: Zustand) -> str | None:
    """Waehlt die Ziel-Variante der Familie.

    Regeln (Plan §8-Korrektur): (1) geladene passende Variante mit freiem Slot
    -> nehmen, auch groesser; (2) mehrere -> kleinste; (3) nur wenn geladen
    werden MUSS: kleinste passende; (4) nie nur zum Verkleinern umladen.
    Kandidaten missen auch zu den freien Karten passen (STRATA_UMLADE_S).
    Ein Set-Name (z. B. nemo3u, drama) waehlt das Set selbst, nicht die
    ganze Familie — sonst koennte eine Anfrage 'nemo3u' auf nemo_u131 landen.
    Keine passende Variante -> None.
    """
    tab = _tab()
    # Ein Set-Name zaehlt als Familie: die Geschwister bleiben Alternativen
    # (Familienregel). Nur wenn das Set selbst geladen ist, gewinnt es.
    if familie in tab.SETS:
        variante_namen = _ziel_varianten(familie)
    else:
        variante_namen = tab.FAMILIEN.get(familie)
        if not variante_namen:
            return None

    def _karten_passen(n: str) -> bool:
        """Sets mit grosser Ladezeit (Strata, Nemo 3x): nur wenn alle ihre
        Karten frei sind — sie werden nicht ueber idle Karten umgeladen.
        Bereits geladene Exemplare zaehlen als 'belegt' mit (kein Umladen).
        22.12.: ein Mehrkarten-Set (Strata/nemoe: eine Instanz auf 2 Karten)
        braucht IMMER alle seine Karten frei oder selbst belegt — sonst
        'keine Variante', obwohl die Familie eine kleinere Variante hat."""
        info = tab.SETS[n]
        mehrkarten = len(info.karten) > 1 and info.slots != len(info.karten)
        frei = set(_freie_karten(zustand))
        belegt = _belegte_karten_von(zustand, n)
        if mehrkarten:
            # eine Instanz auf mehreren Karten (Strata, nemoe): alle Karten frei oder selbst belegt
            return set(info.karten) <= frei | belegt
        if info.ladezeit_s < STRATA_UMLADE_S:
            return True
        # teures Set (3x, nemo3): nicht ueber idle Karten umladen; freie Karte ODER eigenes Exemplar
        # ODER eine idle Karte, die geraeumt werden darf (laufend 0) — sonst warten statt Fehler.
        return bool(belegt) or any(kz.set is None or kz.laufend == 0 for k, kz in zustand.karten.items() if k in info.karten)

    # (1): geladene passende Variante mit freiem Slot -> nehmen, auch groesser
    # als noetig (SPEC Regel 1: kein Umladen nur zum Verkleinern).
    # (2) Mehrere -> die kleinste (SPEC Regel 2).
    passend_geladen = [
        n
        for n in variante_namen
        if tab.SETS[n].ctx_je_slot >= ctx_tokens
        and _slot_frei(zustand, n) is not None
        and _karten_passen(n)
    ]
    if passend_geladen:
        return min(passend_geladen, key=lambda n: tab.SETS[n].ctx_je_slot)
    # (3): nichts passend geladen -> kleinste passende Variante (Laden noetig).
    # Kartenfilter gilt nur fuer Mehrkarten-Sets (Strata, Nemo 3x): die werden
    # nicht ueber idle Karten umgeladen. Ein Einzelkarten-Set (drama) darf auf
    # eine freie Karte und per Umladen auch auf eine belegte Karte.
    passend = [
        n
        for n in variante_namen
        if tab.SETS[n].ctx_je_slot >= ctx_tokens
        and _karten_passen(n)
    ]
    # Medien-Sets mit karten=(0,1,2) sind Einzelkarten-Sets (SPEC: "je eine
    # Karte"); die konkrete Karte waehlt der Planer.
    if not passend and familie in tab.SETS and tab.SETS[familie].medien:
        passend = [familie]
    if passend:
        return min(passend, key=lambda n: tab.SETS[n].ctx_je_slot)
    # (4) 22.12.: keine Variante ladebar, aber das angefragte Set ist geladen und voll
    # (Exemplar-Maximum erreicht, alle Slots belegt) -> dieses Set nennen, damit
    # 'entscheide' warten statt Fehler sagt (SPEC: niemand verhungert).
    if familie in tab.SETS and _belegte_karten_von(zustand, familie) and tab.SETS[familie].ctx_je_slot >= ctx_tokens:
        return familie
    # (5) 22.12.: angefragtes Set passt vom Kontext, kann aber gerade nicht laden (Karten belegt,
    # RAM knapp, Port-Konflikt) -> Set nennen; 'entscheide' sagt dann warten (mit Schaetzung), nicht Fehler.
    if familie in tab.SETS and tab.SETS[familie].ctx_je_slot >= ctx_tokens:
        return familie
    return None


# --- Entscheidung (SPEC: entscheide) ---------------------------------------


def _wartezeit_geschaetzt(zustand: Zustand, setname: str) -> float:
    """Fruehestes Ende einer laufenden Anfrage des Sets + Ladezeit (SPEC Regel 4)."""
    tab = _tab()
    info = tab.SETS[setname]
    fruehestes = float("inf")
    for kz in _exemplare_des_sets(zustand, setname):
        # laufend>0: naechstes Ende ~ Ladezeit-Faktor nicht bekannt -> Slot-Rueckgabe
        # als Annahme: laufende Anfrage faellig nach slots_frei-Abfluss; konservativ:
        # wir schätzen mit der Ladezeit des Sets als Obere Grenze je offener Slot.
        fruehestes = min(fruehestes, info.ladezeit_s)
    if fruehestes == float("inf"):
        return info.ladezeit_s
    return fruehestes + info.ladezeit_s


def entscheide(anfrage: Anfrage, zustand: Zustand) -> Entscheidung:
    """Entscheidung fuer eine Anfrage (SPEC-Reihenfolge 1-5)."""
    tab = _tab()
    familie = anfrage.modell
    if familie not in tab.SETS and familie not in tab.FAMILIEN:
        return Entscheidung("fehler", grund=f"unbekanntes Modell {anfrage.modell}")

    # 5. max_wait_s ueberschritten -> timeout (SPEC: vor dem weiteren Vorgehen)
    grenze = anfrage.max_wait_s if anfrage.max_wait_s is not None else TOR_MAX_WAIT_S
    if zustand.jetzt - anfrage.t_ein > grenze:
        return Entscheidung(
            "timeout", grund=f"max_wait {grenze:.0f} s ueberschritten (gewartet {zustand.jetzt - anfrage.t_ein:.0f} s)"
        )

    # Ziel-Variante(n): geladene passende zuerst; sonst kleinste passende.
    variante = waehle_variante(familie, anfrage.ctx_tokens, zustand)
    if variante is None:
        return Entscheidung(
            "fehler", grund=f"keine Variante von {familie} fasst {anfrage.ctx_tokens} Token"
        )

    info = tab.SETS[variante]

    # RAM-Check vor dem Laden: ohne freien RAM kein Set (SPEC Regel 2).
    # Gilt fuer das angefragte Set selbst (nicht fuer eine andere Variante).
    angefragtes = familie if familie in tab.SETS else None
    if angefragtes is not None and tab.SETS[angefragtes].ram_gib > zustand.ram_frei_gib:
        info_a = tab.SETS[angefragtes]
        return Entscheidung(
            "warten",
            set=angefragtes,
            grund=f"RAM: {info_a.ram_gib} GiB benoetigt, frei {zustand.ram_frei_gib:.0f} GiB",
            warte_geschaetzt_s=info_a.ladezeit_s,
        )

    # 2. freie Karte(n) -> laden. VOR senden: eine Anfrage fuer ein Set, das
    # noch NICHT geladen ist, braucht erst Platz (z. B. zweites sabi-Exemplar
    # auf Karte 1, nicht senden auf Karte 0 — TESTSPEC Szenario 1: jede Karte
    # hoechstens ein Set).
    karten = _laden_eines_exemplars(zustand, variante)
    if karten is not None:
        return Entscheidung(
            "laden",
            set=variante,
            karten=karten,
            grund=f"Karte(n) frei ({','.join(map(str, karten))})",
            warte_geschaetzt_s=info.ladezeit_s,
        )

    # 1. freies Exemplar mit Slot -> senden. Nur wenn das ANGEFRAGTE Set selbst
    # geladen ist (familie in SETS und belegt) — geladene Geschwister der
    # Familie sind Alternativen, kein Grund zu senden (SPEC Regel 1).
    kz = _slot_frei(zustand, variante)
    if kz is not None and (
        familie in tab.SETS and bool(_belegte_karten_von(zustand, familie))
    ):
        karte = next(
            k for k in KARTEN if zustand.karten[k].set == variante
        )
        return Entscheidung(
            "senden",
            set=variante,
            karten=(karte,),
            grund=f"{variante} geladen auf Karte {karte}, Slot frei",
        )
    if info.ram_gib > zustand.ram_frei_gib:
        return Entscheidung(
            "warten",
            set=variante,
            grund=f"RAM: {info.ram_gib} GiB benoetigt, frei {zustand.ram_frei_gib:.0f} GiB",
            warte_geschaetzt_s=info.ladezeit_s,
        )

    # 3. Umladen: Karte mit geringster Prioritaet/aeltester Idle-Set raeumen.
    umladung = _umlade_karte(zustand, anfrage, variante)
    if umladung is not None:
        karten, opfer = umladung
        return Entscheidung(
            "umladen",
            set=variante,
            karten=karten,
            grund=f"Karte(n) {','.join(map(str, karten))} von {opfer} uebernehmen",
            warte_geschaetzt_s=info.ladezeit_s,
            verdraengt=[opfer],
        )

    # 4. warten: fruehestes Ende + Ladezeit
    return Entscheidung(
        "warten",
        set=variante,
        grund="alle Karten belegt",
        warte_geschaetzt_s=_wartezeit_geschaetzt(zustand, variante),
    )


def _umlade_karte(
    zustand: Zustand, anfrage: Anfrage, ziel: str
) -> tuple[tuple[int, ...], str] | None:
    """Waehlt Karte(n) zum Umladen (SPEC Regel 3); None wenn keine zulaessig.

    Ein Exemplar belegt eine Karte; bei Port-Konflikt (muse/drama) wird die
    Karte des kollidierenden Sets geraeumt. Mehrkarten-Sets (Strata) brauchen
    alle ihre Karten frei.
    """
    tab = _tab()
    ziel_info = tab.SETS[ziel]
    # Port-Konflikt: Ziel-Set nicht auf eine Karte legen, solange ein anderes
    # Set denselben Port haelt -> die kollidierende Karte ist Ziel-Karte.
    konflikt_karten = [
        k for k, kz in zustand.karten.items()
        if kz.set is not None and kz.set != ziel
        and set(ziel_info.ports) & set(tab.SETS[kz.set].ports)
    ]
    if konflikt_karten:
        karte = konflikt_karten[0]
        kz = zustand.karten[karte]
        if kz.laufend > 0:
            return None  # nie eine Karte mit laufend>0 raeumen
        return (karte,), kz.set
    # Mehrkarten-Instanz (Strata/nemoe: eine Instanz auf 2 Karten): nur laden, wenn ALLE ihre Karten
    # frei sind (22.12.; nie eine halbe Instanz ueber eine idle Karte legen). Sonst warten.
    if len(ziel_info.karten) > 1 and ziel_info.slots != len(ziel_info.karten):
        return None
    # Regulärer Umladen: eine freie-kartenfaehige Karte des Ziel-Sets.
    kandidaten: list[tuple[int, float, str, int]] = []
    for karte in ziel_info.karten:
        kz = zustand.karten[karte]
        if kz.set is None or kz.set == ziel:
            continue
        if kz.laufend > 0:
            continue  # nie eine Karte mit laufend>0 raeumen
        jung = zustand.jetzt - kz.geladen_seit < MIN_HALTE_S
        # zuerst nicht-junge, dann am laengsten ungenutzt (letzte_nutzung klein)
        kandidaten.append((0 if jung else 1, kz.letzte_nutzung, kz.set, karte))
    if not kandidaten:
        return None
    kandidaten.sort(key=lambda t: (t[0], t[1], t[2]))
    _, _, opfer, karte = kandidaten[0]
    return (karte,), opfer


# --- Warteschlange (SPEC: Schlange) ----------------------------------------


class Schlange:
    """Gewichtete Fair-Queue: prio 0 strikt vorn, sonst virtuelle Zeit je Nutzer.

    Buendelung: Wartende fuer ein geladenes Set vor Umladen, max BUENDEL_MAX/BUENDEL_T.
    """

    def __init__(self) -> None:
        self._anfragen: list[Anfrage] = []
        self._virt_zeit: dict[str, float] = {}  # user -> virtuelle Zeit

    def add(self, anfrage: Anfrage) -> None:
        """Legt eine Anfrage ein (Reihenfolge ergibt sich erst bei naechste())."""
        self._anfragen.append(anfrage)

    def entfernen(self, anfrage_id: str) -> bool:
        """Entfernt eine Anfrage (Client-Abbruch); True wenn gefunden."""
        for i, a in enumerate(self._anfragen):
            if a.id == anfrage_id:
                del self._anfragen[i]
                return True
        return False

    def _rang(self, a: Anfrage, zustand: Zustand) -> float:
        """Sortier-Rang: VIP (prio 0) streng vor allen (FIFO); sonst virtuellen
        Zeit je Nutzer, abgeleitet aus der Anzahl gebuchter Anfragen des Nutzers,
        damit auch die erste Anfrage eines neuen Nutzers fair eingeordnet ist."""
        if a.prio == 0:
            return float("-inf") + a.t_ein  # FIFO untereinander
        gewicht = 10 - a.prio  # kleiner prio -> groessereres Gewicht
        gebucht = sum(1 for x in self._anfragen if x.user == a.user)
        basis = max(self._virt_zeit.get(a.user, 0.0), zustand.jetzt)
        # Alterung: Rang sinkt mit Wartezeit — NICHT gedeckelt. Sonst haengt
        # ein Nutzer mit vielen eigenen Anfragen ewig vorn (TESTSPEC Szenario 5).
        alterung = (zustand.jetzt - a.t_ein) / 100.0
        return basis + (1.0 + gebucht) / gewicht - alterung

    def naechste(self, zustand: Zustand) -> Anfrage | None:
        """Naechste Anfrage; buendelt Wartende fuer geladene Sets vor Umladen.

        Eine Anfrage wird nur uebergeben, wenn entscheide() sie wirklich
        entscheidet (senden/laden/umladen/timeout/fehler). 'Warten' bleibt in
        der Schlange — sonst muesste der Aufrufer die Anfrage zuruecklegen,
        und ohne das waere sie verloren (SPEC: kein Verhungern).
        """
        if not self._anfragen:
            return None
        tab = _tab()
        geladen = _belegte_sets(zustand)

        sortiert = sorted(
            self._anfragen, key=lambda a: self._rang(a, zustand)
        )
        # Buendelung: Anfrage, deren Ziel-Set bereits geladen ist, darf vor
        # Umladen laufen — aber hoechstens BUENDEL_MAX/BUENDEL_T und nie vor
        # hoeherer Prioritaet (kleinere prio-Zahl).
        beste_geladen: tuple[float, Anfrage] | None = None
        andere: list[tuple[float, Anfrage]] = []
        buendel_kandidaten: set[str] = set()
        for a in sortiert:
            ziel = waehle_variante(a.modell, a.ctx_tokens, zustand)
            rang = self._rang(a, zustand)
            if ziel is None:
                # Kein Ziel waehlbar (z. B. ctx > alles geladene Groessen):
                # als 'andere' aufnehmen, damit timeout/fehler entscheidet
                # (SPEC: kein Verhungern).
                andere.append((rang, a))
                continue
            if ziel in geladen and _slot_frei(zustand, ziel) is not None:
                buendel_kandidaten.add(a.id)
                if beste_geladen is None or rang < beste_geladen[0]:
                    beste_geladen = (rang, a)
            andere.append((rang, a))

        if beste_geladen is not None:
            g_rang, g_a = beste_geladen
            # nie an eine hoehere Prioritaet vorbei: gleiche oder groessere prio-Zahl
            if andere and g_a.prio <= andere[0][1].prio:
                # Buendel-Schranke: hoechstens BUENDEL_MAX Anfragen am geladenen Set
                # und hoechstens BUENDEL_T s ab der ersten Wartezeit, bevor das
                # andere Set (Umladen) dran kommt.
                im_buendel = sum(1 for x in self._anfragen if x.modell == g_a.modell)
                am_aeltesten = min(x.t_ein for x in self._anfragen if x.modell == g_a.modell)
                zeit_ok = zustand.jetzt - am_aeltesten <= BUENDEL_T
                if im_buendel < BUENDEL_MAX and zeit_ok:
                    if entscheide(g_a, zustand).aktion != "warten":
                        self._buchen(g_a, zustand)
                        return g_a
                # Buendel abgelaufen: das andere Set (Umladen) hat Vorrang.
                andere = [(rang, a) for rang, a in andere if a.id not in buendel_kandidaten]
        if not andere:
            return None
        for rang, a in andere:
            if entscheide(a, zustand).aktion != "warten":
                self._buchen(a, zustand)
                return a
        return None

    def _buchen(self, a: Anfrage, zustand: Zustand) -> None:
        """Bucht virtuelle Zeit des Nutzers und entfernt die Anfrage aus der Schlange."""
        gewicht = 10 - a.prio
        self._virt_zeit[a.user] = max(self._virt_zeit.get(a.user, 0.0), zustand.jetzt) + 1.0 / gewicht
        self.entfernen(a.id)

    def position(self, anfrage_id: str, zustand: Zustand | None = None) -> int:
        """Position der Anfrage in der Sortierreihenfolge (0 = naechste)."""
        if zustand is None:
            for i, a in enumerate(self._anfragen):
                if a.id == anfrage_id:
                    return i
            return -1
        sortiert = sorted(self._anfragen, key=lambda a: self._rang(a, zustand))
        for i, a in enumerate(sortiert):
            if a.id == anfrage_id:
                return i
        return -1

    def eta(self, anfrage_id: str, zustand: Zustand) -> float:
        """Geschaezte Wartezeit in Sekunden bis Start."""
        pos = self.position(anfrage_id, zustand)
        if pos < 0:
            return 0.0
        # je vorheriger Anfrage ~ eine Ladezeit als grobe Schwellengroesse
        tab = _tab()
        s = 0.0
        sortiert = sorted(self._anfragen, key=lambda a: self._rang(a, zustand))
        for a in sortiert[:pos]:
            ziel = waehle_variante(a.modell, a.ctx_tokens, zustand)
            if ziel:
                s += tab.SETS[ziel].ladezeit_s
        return s

    def anfragen(self) -> list[Anfrage]:
        """Alle wartenden Anfragen (Einfuegeordnung)."""
        return list(self._anfragen)


# --- Statistik (SPEC: Statistik, fuer E9) ----------------------------------


class Statistik:
    """Zaehlt je Modell/Variante Anfragen und Kontextgroessen (nur Beobachten)."""

    def __init__(self) -> None:
        self._anzahl: dict[str, int] = {}
        self._ctx: dict[str, list[int]] = {}

    def vermerke(self, modell: str, ctx_tokens: int) -> None:
        """Zeichnet eine Anfrage (Modellname, geschaetzte Kontextgroesse) auf."""
        self._anzahl[modell] = self._anzahl.get(modell, 0) + 1
        self._ctx.setdefault(modell, []).append(ctx_tokens)

    def exportiere(self) -> dict:
        """Export als dict: je Modell Anzahl, min/median/max Kontext."""
        ausgang: dict[str, dict] = {}
        for modell, anzahl in self._anzahl.items():
            ctx_werte = sorted(self._ctx.get(modell, []))
            n = len(ctx_werte)
            median = ctx_werte[n // 2] if n else 0
            ausgang[modell] = {
                "anfragen": anzahl,
                "ctx_min": ctx_werte[0] if n else 0,
                "ctx_median": median,
                "ctx_max": ctx_werte[-1] if n else 0,
            }
        return ausgang


# --- Timeout-Check (SPEC: max_wait_s) --------------------------------------


def timeout_geprueft(anfrage: Anfrage, zustand: Zustand, warte_bis: float) -> bool:
    """True, wenn die max-Wartezeit der Anfrage ueberschritten ist."""
    grenze = anfrage.max_wait_s if anfrage.max_wait_s is not None else TOR_MAX_WAIT_S
    return warte_bis - anfrage.t_ein > grenze
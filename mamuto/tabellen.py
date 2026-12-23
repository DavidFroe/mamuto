"""Tabellen: SETS und FAMILIEN als Daten (E2b, abgeleitet aus ERGEBNIS_C_familien.md).

Fundstelle je Eintrag als Kommentar. Nur gelesen, nichts geaendert.
Unbekannte Werte sind None (nicht erfunden) — siehe OFFEN.md.
"""

from mamuto.planer import SetInfo

VRAM_JE_KARTE_MIB = 20480  # nvidia-smi, ERGEBNIS_C:2-5

# Karten je Einzelfamilie: GPU0, GPU1, GPU2 gleichberechtigt (Plan §8.1, ERGEBNIS_C:100).
_ALLE3 = (0, 1, 2)

SETS: dict[str, SetInfo] = {
    # --- Familie such (Qwen4-35B-A3B), ERGEBNIS_C:9-16 ---
    "such": SetInfo(  # ERGEBNIS_C:12 — Port 8296, 3 Slots, Vision ja, Ladezeit 10 (Plan §0)
        familie="such", karten=_ALLE3, exemplare_max=3, ctx_je_slot=97280,
        slots=3, ladezeit_s=10.0, vision=True, ports=(8296,), ram_gib=0, medien=False,
    ),
    "such256": SetInfo(  # ERGEBNIS_C:13 — Port 8315, 1 Slot, 256K, Ladezeit 16
        familie="such", karten=_ALLE3, exemplare_max=3, ctx_je_slot=262144,
        slots=1, ladezeit_s=16.0, vision=True, ports=(8315,), ram_gib=0, medien=False,
    ),
    "gross200": SetInfo(  # ERGEBNIS_C:14 — Port 8322, 2 Sitzungen, Ladezeit 6
        familie="such", karten=_ALLE3, exemplare_max=3, ctx_je_slot=200000,
        slots=2, ladezeit_s=6.0, vision=True, ports=(8322,), ram_gib=0, medien=False,
    ),
    # --- Ein-Varianten-Familien, ERGEBNIS_C:18-61 ---
    "sabi": SetInfo(  # ERGEBNIS_C:21 — Port 8309, 97K, 1 Slot, Ladezeit 7
        familie="sabi", karten=_ALLE3, exemplare_max=3, ctx_je_slot=97280,
        slots=1, ladezeit_s=7.0, vision=True, ports=(8309,), ram_gib=0, medien=False,
    ),
    "sabi15": SetInfo(  # ERGEBNIS_C:26 — Port 8323, 97K, 1 Slot, Ladezeit 17
        familie="sabi15", karten=_ALLE3, exemplare_max=3, ctx_je_slot=97280,
        slots=1, ladezeit_s=17.0, vision=True, ports=(8323,), ram_gib=0, medien=False,
    ),
    "coder": SetInfo(  # ERGEBNIS_C:31 — Port 8302, 97K, 1 Slot, Vision nein, Ladezeit 6
        familie="coder", karten=_ALLE3, exemplare_max=3, ctx_je_slot=97280,
        slots=1, ladezeit_s=6.0, vision=False, ports=(8302,), ram_gib=0, medien=False,
    ),
    "turbo": SetInfo(  # ERGEBNIS_C:36 — Port 8298, 97K, 1 Slot, Ladezeit 7
        familie="turbo", karten=_ALLE3, exemplare_max=3, ctx_je_slot=97280,
        slots=1, ladezeit_s=7.0, vision=True, ports=(8298,), ram_gib=0, medien=False,
    ),
    "huihui": SetInfo(  # ERGEBNIS_C:41 — Port 8299, 94000, 1 Slot, Ladezeit 6
        familie="huihui", karten=_ALLE3, exemplare_max=1, ctx_je_slot=94000,
        slots=1, ladezeit_s=6.0, vision=True, ports=(8299,), ram_gib=0, medien=False,
    ),
    "brilliance": SetInfo(  # ERGEBNIS_C:46 — Port 8300, 97K, 1 Slot, Ladezeit 7
        familie="brilliance", karten=_ALLE3, exemplare_max=1, ctx_je_slot=97280,
        slots=1, ladezeit_s=7.0, vision=True, ports=(8300,), ram_gib=0, medien=False,
    ),
    "heretic": SetInfo(  # ERGEBNIS_C:51 — Port 8301, 97K, 1 Slot, Ladezeit 8
        familie="heretic", karten=_ALLE3, exemplare_max=2, ctx_je_slot=97280,
        slots=1, ladezeit_s=8.0, vision=True, ports=(8301,), ram_gib=0, medien=False,
    ),
    "muse": SetInfo(  # ERGEBNIS_C:56 — Port 8326, 97K, 1 Slot, Ladezeit 27; Konflikt mit drama
        familie="muse", karten=_ALLE3, exemplare_max=3, ctx_je_slot=97280,
        slots=1, ladezeit_s=27.0, vision=True, ports=(8326,), ram_gib=0, medien=False,
    ),
    "inkling": SetInfo(  # ERGEBNIS_C:61 — Port 8305, 97K, 1 Slot, Ladezeit 10
        familie="inkling", karten=_ALLE3, exemplare_max=1, ctx_je_slot=97280,
        slots=1, ladezeit_s=10.0, vision=True, ports=(8305,), ram_gib=0, medien=False,
    ),
    # --- nemo-ultra, ERGEBNIS_C:63-68 ---
    "nemo_u131": SetInfo(  # ERGEBNIS_C:66 — Port 8330, GPU2, 131072, 1 Slot, 53 s, RAM 52
        familie="nemo-ultra", karten=(2,), exemplare_max=1, ctx_je_slot=131072,
        slots=1, ladezeit_s=53.0, vision=True, ports=(8330,), ram_gib=52, medien=False,
    ),
    "nemo_u261": SetInfo(  # ERGEBNIS_C:67 — Port 8331, GPU2, 261120, 1 Slot, 52 s, RAM 52
        familie="nemo-ultra", karten=(2,), exemplare_max=1, ctx_je_slot=261120,
        slots=1, ladezeit_s=52.0, vision=True, ports=(8331,), ram_gib=52, medien=False,
    ),
    "nemo3u": SetInfo(  # ERGEBNIS_C:68 — Ports 8337-8339, GPU0+1+2, je 131072, RAM 75, Vision nein
        familie="nemo-ultra", karten=_ALLE3, exemplare_max=1, ctx_je_slot=131072,
        slots=3, ladezeit_s=60.0, vision=False, ports=(8337, 8338, 8339), ram_gib=75, medien=False,
    ),
    # --- nemo-compact, ERGEBNIS_C:72-77 ---
    "nemo_c131": SetInfo(  # ERGEBNIS_C:75 — Port 8332, GPU2, 131072, 38 s, RAM 40
        familie="nemo-compact", karten=(2,), exemplare_max=1, ctx_je_slot=131072,
        slots=1, ladezeit_s=38.0, vision=True, ports=(8332,), ram_gib=40, medien=False,
    ),
    "nemo_c261": SetInfo(  # ERGEBNIS_C:76 — Port 8333, GPU2, 261120, 39 s, RAM 40
        familie="nemo-compact", karten=(2,), exemplare_max=1, ctx_je_slot=261120,
        slots=1, ladezeit_s=39.0, vision=True, ports=(8333,), ram_gib=40, medien=False,
    ),
    "nemo3c": SetInfo(  # ERGEBNIS_C:77 — Ports 8334-8336, GPU0+1+2, RAM 75, Vision nein
        familie="nemo-compact", karten=_ALLE3, exemplare_max=1, ctx_je_slot=131072,
        slots=3, ladezeit_s=60.0, vision=False, ports=(8334, 8335, 8336), ram_gib=75, medien=False,
    ),
    # --- 22.12. nachgetragen (ein Mitentwickler/der Maintainer): nemoe und g256 ---
    "nemoe": SetInfo(  # such_tor.py:150 — nemo-eigen :8340, GPU1+2 (GPU1 von pa-karte2 geliehen), 131K seit 22.12. 12:05 (KV q8_0), 1 Slot, Vision ja, 22–54 s gemessen, ram_min 30
        familie="nemo-eigen", karten=(1, 2), exemplare_max=1, ctx_je_slot=131072,
        slots=1, ladezeit_s=40.0, vision=True, ports=(8340,), ram_gib=30, medien=False,
    ),
    "g256": SetInfo(  # such_tor.py:1196 — qwen4-256k :8314 auf GPU2, 267264, 1 Slot, Vision ja; gleiche Familie wie such256 (Qwen4-256K), Ladezeit ~7 s (Log 12:08)
        familie="such", karten=(2,), exemplare_max=1, ctx_je_slot=267264,
        slots=1, ladezeit_s=7.0, vision=True, ports=(8314,), ram_gib=0, medien=False,
    ),
    # --- Strata, ERGEBNIS_C:79-82 ---
    "strata": SetInfo(  # ERGEBNIS_C:82 — Port 8320, GPU1+2, 261120, 16 Cache-Slots, Median 49 s warm; kalt >600 s (22.12.: 12 min), RAM 80 GiB (STRATA_RAM_GIB)
        familie="strata", karten=(1, 2), exemplare_max=1, ctx_je_slot=261120,
        slots=16, ladezeit_s=49.0, vision=True, ports=(8320,), ram_gib=80, medien=False,
    ),
    # --- Medien, ERGEBNIS_C:87-95 (Ladezeiten GPU2-Kontext, wo angegeben) ---
    "ohren": SetInfo(  # ERGEBNIS_C:90 — Ports 8277/8297, Ladezeit 27 s auf GPU2
        familie="ohren", karten=_ALLE3, exemplare_max=1, ctx_je_slot=8192,
        slots=2, ladezeit_s=27.0, vision=True, ports=(8277, 8297), ram_gib=0, medien=True,
    ),
    "bild": SetInfo(  # ERGEBNIS_C:91 — Port 8279, GPU2, Ladezeit 14 s
        familie="bild", karten=_ALLE3, exemplare_max=1, ctx_je_slot=8192,
        slots=1, ladezeit_s=14.0, vision=False, ports=(8279,), ram_gib=0, medien=True,
    ),
    "klang": SetInfo(  # ERGEBNIS_C:92 — Port 8281, Ladezeit 30 s auf GPU2
        familie="klang", karten=_ALLE3, exemplare_max=1, ctx_je_slot=8192,
        slots=1, ladezeit_s=30.0, vision=False, ports=(8281,), ram_gib=0, medien=True,
    ),
    "dreid": SetInfo(  # ERGEBNIS_C:93 — Port 8304, GPU2, Ladezeit 9 s
        familie="dreid", karten=_ALLE3, exemplare_max=1, ctx_je_slot=8192,
        slots=1, ladezeit_s=9.0, vision=False, ports=(8304,), ram_gib=0, medien=True,
    ),
    "drama": SetInfo(  # ERGEBNIS_C:94 — Port 8326 (Konflikt mit muse), Ladezeit unbekannt -> 60
        familie="drama", karten=_ALLE3, exemplare_max=1, ctx_je_slot=8192,
        slots=1, ladezeit_s=60.0, vision=False, ports=(8326,), ram_gib=0, medien=True,
    ),
    "video": SetInfo(  # ERGEBNIS_C:95 — Port 8317, niedrigste Prioritaet (such_tor.py:1195), Ladezeit unbekannt -> 60
        familie="video", karten=_ALLE3, exemplare_max=1, ctx_je_slot=8192,
        slots=1, ladezeit_s=60.0, vision=False, ports=(8317,), ram_gib=0, medien=True,
    ),
}

# Varianten je Familie, aufsteigend nach ctx_je_slot (SPEC Datenmodell).
FAMILIEN: dict[str, list[str]] = {}
for _name, _info in SETS.items():
    FAMILIEN.setdefault(_info.familie, []).append(_name)
for _liste in FAMILIEN.values():
    _liste.sort(key=lambda n: SETS[n].ctx_je_slot)

# Port -> Sets, die denselben Port belegen (Konflikt: nie gleichzeitig).
PORT_KONFLIKTE: dict[int, list[str]] = {}
for _name, _info in SETS.items():
    for _p in _info.ports:
        PORT_KONFLIKTE.setdefault(_p, []).append(_name)
# 22.12.: DRITT-Exemplare (GPU2) teilen Ports mit anderen Sets: dritt-heretic 8320 = Strata, dritt-turbo 8322 = gross200
# (such_tor.py:1204-1210, 2461). Das Tor schliesst sie heute per _strata["an"]/aktiv-Pruefung aus (_modell_fuer_url).
# Im Planer-Modell ist ein Set = ein Exemplar auf einer Karte; der DRITT-Port gehoert zum Exemplar auf GPU2.
# Regel fuer E5: Exemplar auf GPU2 mit Port p nicht starten, solange ein anderes Set mit Port p auf einer anderen Karte liegt.
DRITT_PORTS: dict[str, int] = {"sabi": 8318, "muse": 8328, "sabi15": 8325, "such": 8319, "heretic": 8320, "coder": 8321, "turbo": 8322}
ZWEIT_PORTS: dict[str, int] = {"such": 8306, "turbo": 8307, "coder": 8308, "sabi": 8312, "muse": 8327, "sabi15": 8324, "such256": 8316}
# Exemplar-Ports: (GPU0-Hauptport, GPU1-ZWEIT, GPU2-DRITT). Konfliktregel fuer E5 (Exemplar-Ebene):
# zwei Exemplare verschiedener Sets duerfen keinen Port teilen; Hauptports sind eindeutig, nur DRITT 8320/8322 kollidiert.
EXEMPLAR_PORTS: dict[str, tuple[int, int | None, int | None]] = {
    n: (i.ports[0], ZWEIT_PORTS.get(n), DRITT_PORTS.get(n)) for n, i in SETS.items()
}
# SPEC Planer (E0): reine Entscheidungslogik, ohne GPU, ohne Netz, ohne Tor-Änderung

Kontext: Plan `../TOR_PLAN_VEREINFACHUNG_20261221.md` (Abschnitte 0, 1, 7, 8, 9, 12), Familientabelle `../vorarbeit/ERGEBNIS_C_familien.md`, 503-Tabelle `../vorarbeit/ERGEBNIS_B_flash_503.md`.
Schreibe NUR in `planer/` (diese Dateien). `such_tor.py` und alles andere: nur lesen. Kein systemctl, kein sudo, keine Neustarts, keine GPU-Tests, kein curl auf POST. Reines Python 3.12, nur Standardbibliothek, deterministisch (Zeit wird übergeben, nie `time.time()` im Kern). Jede Funktion mit Docstring (deutsch), Typhinweise.

## Datenmodell (Modul `planer/planer.py`)
- `KARTEN = (0, 1, 2)`; alle gleichberechtigt (kein „Tante Ju", kein ZWEIT/DRITT-Sonderfall). VRAM je Karte 20480 MiB.
- `SETS: dict[str, SetInfo]` aus ERGEBNIS_C: `familie`, `karten` (Tupel der Karten, die EINE Instanz belegt, z. B. strata (1,2), nemo-3x je Instanz eine Karte), `exemplare_max` (wie viele gleichzeitige Instanzen des Sets möglich), `ctx_je_slot`, `slots`, `ladezeit_s` (Median aus Plan Abschnitt 0; Strata 49, nemo 38–53, drama/video 60 wenn unbekannt), `vision`, `ports` (Tupel; zwei Sets mit gleichem Port schließen sich aus: muse/drama 8326 → `konflikte`), `ram_gib` (nemo 52/40/75, sonst 0), `medien` (bool).
- `FAMILIEN: dict[str, list[str]]` Familie → Sets (Varianten nach ctx_je_slot aufsteigend).
- `Zustand`: je Karte `KartenZustand(set: str|None, laufend: int, slots_frei: int, geladen_seit: float, letzte_nutzung: float)`; dazu `ram_frei_gib: float`, `jetzt: float`.
- `Anfrage`: `id`, `modell` (Set- oder Familienname), `ctx_tokens` (Prompt + max_tokens geschätzt), `prio` (0=VIP strikt vor allen; 1..9 Gewicht, kleiner wichtiger; Standard 5), `user`, `t_ein`, `max_wait_s` (None = Tor-Maximum 1800), `bilder` (bool).
- `Entscheidung`: `aktion` ∈ {"senden","laden","umladen","warten","timeout","fehler"}, `set`, `karten` (Tupel), `grund` (kurz), `warte_geschaetzt_s`, `verdraengt` (Liste Sets, die weichen).

## Funktionen
- `waehle_variante(familie, ctx_tokens, zustand) -> str|None`: Regeln: (1) geladene passende Variante (ctx_je_slot ≥ ctx_tokens) mit freiem Slot → nimm sie, auch wenn größer; (2) mehrere → die kleinste; (3) nur wenn geladen werden MUSS: kleinste passende Variante; (4) nie nur zum Verkleinern umladen. Keine passende Variante → None.
- `entscheide(anfrage, zustand) -> Entscheidung`: 1. freies Exemplar mit Slot → "senden". 2. freie Karte(n) (set None, laufend 0) → "laden" (Ladezeit, RAM-Check `ram_gib` ≤ ram_frei_gib sonst "warten" mit Grund). 3. sonst Karte mit geringster Priorität/Idle zum "umladen" wählen: nie eine Karte mit laufend>0 räumen, nie ein Set, das jünger als `MIN_HALTE_S` (Konstante 20, änderbar) geladen ist, wenn andere Wahl besteht; Sets mit Konflikt (gleicher Port) nie gleichzeitig. 4. sonst "warten" mit `warte_geschaetzt_s` (frühestes Ende einer laufenden Anfrage + Ladezeit). 5. `max_wait_s` überschritten → "timeout". Medien-Sets (`medien`) gleichberechtigt, Video niedrigste Priorität.
- `class Schlange`: `add(anfrage)`, `entfernen(id)` (Client-Abbruch), `naechste(zustand) -> Anfrage|None`, `position(id) -> int`, `eta(id, zustand) -> float`. Reihenfolge: prio 0 strikt zuerst (FIFO); sonst gewichtet fair je `user` (virtuelle Zeit: Anfrage bekommt Rang = max(virt_zeit_user, jetzt) + 1/Gewicht, Gewicht = 10 − prio); niemand verhungert (Alterung: Rang sinkt mit Wartezeit). **Bündelung:** Wartende für ein bereits geladenes Set werden vor einem Umladen abgearbeitet, aber höchstens `BUENDEL_MAX=8` Anfragen oder `BUENDEL_T=60` s lang, und nie an einer Anfrage mit höherer Priorität (kleinere prio-Zahl) vorbei.
- `class Statistik`: zählt je Modell/Variante Anfragen und Kontextgrößen (für E9, nur Beobachten), `exportiere() -> dict`.

## Ausgabe
- `planer/planer.py` (Kern), `planer/tabellen.py` (SETS/FAMILIEN als Daten, aus ERGEBNIS_C abgeleitet, Fundstelle je Eintrag als Kommentar), `planer/README.md` (Schnittstelle in 20 Zeilen).
- Offene/unklare Punkte NICHT erfinden, sondern in `planer/OFFEN.md` auflisten.

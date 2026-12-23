# Simulations-Ergebnis (planer/sim_test.py)

Stand: 2026-12-22. Kern `planer/planer.py` wird parallel weitergeschrieben
(624 Zeilen beim letzten Lauf), deshalb sind Zeilenangaben Momentaufnahmen.

## Testlauf

```
cd such-set && python3 -I planer/sim_test.py
```

`python3 -I -m unittest planer.sim_test -v` (wie in TESTSPEC.md) schlägt mit
`ModuleNotFoundError: No module named 'planer'` fehl: `-I` ignoriert das
Skript-Verzeichnis und PYTHONPATH, das Projekt-Root landet nicht auf sys.path.
`sim_test.py` legt es in Zeile 15-17 selbst ein, darum funktioniert der
Direktlauf. Der Testlauf ist deterministisch (Seed 42, keine `time.time()` im
Kern, kein Netz, keine GPU).

## Ergebnis

`Ran 23 tests in 0.228s — FAILED (failures=4)`

Bestanden: Szenario 2, 3, 4, 5, 7, 8, 10, 11, 12, 13, 14.

Fehlgeschlagen (je ein echter Kern-Unterschied, kein Testfehler):

| Test | Erwartung | Verhalten des Kerns | Fundstelle |
|---|---|---|---|
| Test1 `test_drei_karten_kein_warten` | 2×sabi + 1×qwen4 auf drei Karten, je Karte ein Set | zweites sabi-Exemplar per "senden" auf derselben Karte (Slot-Wiederverwendung) → nur 2 Karten | `planer.py:379-390` (Zweit-Exemplar auf beliebiger freier Karte) |
| Test6 `test_buendel_grenze_t` | nach BUENDEL_T kommt das andere Set dran | `naechste` liefert weiter `b-0` (sabi) | `planer.py:517-546`: `zeit_ok=False` fällt auf `beste_andere[1]` zurück, `_rang` kennt geladen/nicht-geladen nicht |
| Test9 `test_geladene_grosse_bleibt` | 1K-Anfrage bleibt auf geladener such256 | liefert `such` | `planer.py:267-274`: Filter `(geladen_selbst or n == familie)` schließt geladene Geschwister aus — widerspricht SPEC Regel 1 |
| TestEigenschaften `test_invarianten` | jede Anfrage wird irgendwann entschieden | 19 Anfragen (u.a. r-154, r-1373) nie entschieden | `planer.py:517-546`: `if ziel is None: continue` — Anfragen ohne bedienbare Variante werden übersprungen und kommen nie wieder dran |

Die vier Invarianten des Eigenschaftstests (nie zwei konfliktäre Sets zugleich,
nie `laufend>0` räumen, Summe belegter Karten ≤ 3) halten über alle 2000 Schritte;
der einzige Bruch ist die Verhungern-Prüfung am Ende.

## Beobachtung

Keine Verbindungsabbrüche, keine Tor-Zugriffe. `planer.py` wuchs während der
Laufe (607→624 Zeilen); in Zeile 276-279 stand zeitweise ein doppeltes
`if passend_geladen:`-Block, zurzeit nicht mehr vorhanden.
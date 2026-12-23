# TESTSPEC Simulation (E0): `planer/sim_test.py`
Schreibe NUR in `planer/` (diese Datei und `planer/sim_ergebnis.md`). Lies `SPEC.md`. Der Kern `planer/planer.py` wird parallel von einem anderen Agenten geschrieben; arbeite gegen die in SPEC.md beschriebene Schnittstelle (`Zustand`, `KartenZustand`, `Anfrage`, `Entscheidung`, `entscheide`, `waehle_variante`, `Schlange`). Existiert die Datei noch nicht, schreibe die Tests trotzdem fertig (unittest, Standardbibliothek, deterministische Zeit, keine Netz-/GPU-Zugriffe) und trage in `sim_ergebnis.md` ein, was du nicht ausführen konntest. Sobald `planer.py` da ist: ausführen (`python3 -I -m unittest planer.sim_test -v` aus dem Ordner `such-set`) und Ergebnis melden.

Szenarien (je ein Testfall, mit erwarteter Entscheidung):
1. 2×Sabi + 1×Qwen4 (97K) bei freien Karten → drei Karten, kein Warten, jede Karte höchstens ein Set.
2. Alle 3 Karten belegt (laufend>0), neue Anfrage anderes Set → "warten", nie eine laufende Anfrage geräumt.
3. Idle-Karte mit älterem Set → "umladen", Ladezeit in `warte_geschaetzt_s` enthalten.
4. VIP (prio 0) überholt 20 wartende Anfragen mit prio 5.
5. Ein Nutzer schickt 50 Anfragen, ein anderer 1 → die eine Anfrage kommt spätestens nach wenigen Positionen dran.
6. Bündelung: 5 wartende Anfragen für das geladene Set vor einem Umladen für 1 anderes Set; aber nach `BUENDEL_MAX`/`BUENDEL_T` kommt das andere Set dran; VIP unterbricht immer.
7. Client-Abbruch: `entfernen(id)` entfernt aus Schlange, Positionen der übrigen rücken auf.
8. `max_wait_s` abgelaufen → "timeout" mit Grund.
9. Variantenwahl: 1K-Anfrage, 256K-Variante geladen mit freiem Slot → bleibt dort (kein Umladen); 1K-Anfrage, nichts geladen → kleinste Variante wird geladen; 40K→120K wachsender Kontext → größere Variante nur wenn passend, sonst "umladen" genau einmal.
10. Port-Konflikt: muse und drama (beide Port 8326) nie gleichzeitig.
11. RAM: nemo-3x (ram_gib 75) bei ram_frei_gib 60 → "warten" mit Grund RAM, nicht "laden".
12. Strata (Karten 1,2) bei nur einer freien Karte → nicht laden, "warten"/"umladen" der anderen nach Regeln; bei zwei freien → "laden".
13. Medien (bild) und Chat gleichzeitig auf getrennten Karten.
14. Determinismus: gleiche Eingaben → gleiche Entscheidung (zweimal ausführen, vergleichen).
Zusätzlich: Eigenschaftstest (Zufall mit festem Seed, 2000 Schritte): nie zwei Sets mit Konflikt zugleich; nie `laufend>0` geräumt; Summe belegter Karten ≤ 3; jede Anfrage wird irgendwann entschieden (kein Verhungern), wenn Karten frei werden.

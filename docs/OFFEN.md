# OFFEN: nicht erfundene/unklare Punkte

Nicht erfunden, nur aufgelistet (SPEC: "Offene/unklare Punkte NICHT erfinden").

1. **Ladezeiten drama/video unbekannt** — SPEC nennt 60 s als Fallback;
   ERGEBNIS_C:94/95 nennt keine Zahl. In `tabellen.py` steht `60.0` mit
   Kommentar "unbekannt -> 60". Echeterd kann spaeter anders sein.

2. **Port 8326 (muse/drama)** — beide Sets teilen Port 8326 und schliessen
   sich aus (`PORT_KONFLIKTE`). Ob drama ueberhaupt parallel zu muse laufen
   darf, ist nicht geklaert; der Planer raemt bei Konflikt die kollidierende
   Karte (SPEC Regel 3), nie eine Karte mit `laufend>0`.

3. **VRAM je Chat-Set** — SPEC nennt nur 20480 MiB je Karte und die RAM-Bedarfe
   der nemo-Sets (40/52/75 GiB). Ob ein Chat-Set (z. B. such256 mit 256K)
   zusaetzlichen RAM braucht, ist nicht dokumentiert; `ram_gib=0` fuer alle
   Chat-Sets.

4. **`python3 -I` ignoriert cwd/PYTHONPATH** — der geforderte Test
   `python3 -I -c 'import planer.planer'` aus `such-set` findet das Paket
   nicht, weil `-I` das aktuelle Verzeichnis nicht in `sys.path` legt.
   Die Tests laufen mit `sys.path.insert(0, ".")`. Ob der Auftrag den
   Import-Test ohne Workaround erwartet, ist unklar.

5. **STRATA_UMLADE_S=30** — Schwellwert, ab dem ein Set (Strata 49 s, nemo3x
   60 s) nicht ueber idle Karten umgeladen wird, sondern nur auf freie Karten.
   Wert und Semantik sind eine Annahme des Planers (SPEC nennt keine Zahl);
   in `planer.py:20` definiert, aenderbar.

6. **Medien-Sets mit `karten=(0,1,2)`** — SPEC sagt "je eine Karte" fuer
   Medien. `tabellen.py` setzt `karten=_ALLE3` mit `medien=True`; der Planer
   waehlt bei Medien die konkrete freie Karte (`_laden_eines_exemplars`).
   Ob Medien-Sets wirklich auf JEDE Karte laufen duerfen oder nur auf GPU2
   (wie in ERGEBNIS_C angegeben), ist nicht geklaert.

7. **Alterung nicht gedeckelt** — SPEC: "niemand verhungert (Alterung: Rang
   sinkt mit Wartezeit)". gedeckelte Alterung liess einen Nutzer mit vielen
   eigenen Anfragen ewig vorn (TESTSPEC Szenario 5). Uncapped ist eine
   Design-Entscheidung; ob sie der SPEC-Geist ist, ist nicht explizit.

8. **ctx=120000 ohne passende Variante** — Anfragen mit `ctx_tokens=120000`
   fuer sabi/muse/coder/turbo (max 97280) haben keine passende Variante
   (`waehle_variante` → None). `entscheide` gibt dann "fehler"; `naechste`
   nimmt sie trotzdem auf, damit timeout/fehler entscheidet (kein Verhungern).
   Ob solche Anfragen ueberhaupt erlaubt sind, ist nicht geklaert.

9. **`min_halte_s`-Konkurrenz** — SPEC nennt `MIN_HALTE_S=20` als Konstante,
   aber keine Regel, was passiert, wenn ALLE idle Karten juenger als 20 s
   sind. Der Planer raemt dann trotzdem (SPEC: "wenn andere Wahl besteht").

10. **`bilder`-Flag** — SPEC nennt `bilder: bool` in `Anfrage`, aber keine
    Regel, wie es die Entscheidung beeinflusst. Aktuell wird es nur
    transportiert, nicht ausgewertet.
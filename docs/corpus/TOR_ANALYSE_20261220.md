# Tor-Analyse 2026-12-20 18:09 — Beobachtung, kein Eingriff

## Beobachteter Zustand (18:08–18:09)

| GPU | Modell | Util | Zustand |
|-----|--------|------|---------|
| 0 | such256 (Qwen4-256K) | 0% | idle, Sabi wartet |
| 1 | Tante Ju (Brilliance) | 0% | idle, kein Slot processing |
| 2 | qwen4-256k | 90–100% | rechnet |

- `strata["an"] = True`, `strata["laufend"] = 1` — Strata-Anfrage wartet
- `warten: {sabi: 1}` — Sabi-Anfrage wartet seit 18:08:36 (>30 s)
- GPU0 idle obwohl Sabi wartet — kein Wechsel wird ausgelöst

---

## Problem 1: Strata scheitert an RAM, blockiert aber GPU1+2

**Beobachtung:** `Strata nicht nutzbar (zu wenig RAM frei (57 GiB))` — Schwellwert `STRATA_RAM_GIB = 80`.
Strata setzt `_strata["an"] = True` bevor es den RAM prüft. Schlägt der RAM-Check fehl, wird `_strata_zurueck_unlocked` aufgerufen — aber `_strata["laufend"]` bleibt 1 (der Aufrufer hat es erhöht). `_strata_stoppen` wartet auf `laufend == 0`, das passiert erst wenn die Anfrage abgebrochen wird oder auf Qwen4 ausweicht.

**Folge:** `_tante_entbehrlich` gibt `"Strata"` zurück solange `_strata["an"] = True`. GPU1 darf nicht für Sabi-Überlauf genutzt werden, obwohl Strata gar nicht lädt.

**Fix:** `_strata_bereit` muss `_strata["an"] = False` setzen bevor es bei RAM-Mangel zurückkehrt (im `finally`-Block oder direkt vor dem `return`). Aktuell steht das nur im `finally` wenn `ok = False` — aber der RAM-Check ist vor dem `try`-Block? Nein, er ist drin. Prüfen ob `finally` wirklich greift.

**Code-Stelle:** `such_tor.py` Zeile ~1533: `return f"zu wenig RAM frei (...)"` — das ist ein frühes `return` innerhalb des `try`, also greift `finally` mit `_strata_zurueck_unlocked`. Aber `_strata_zurueck_unlocked` wartet auf `_warten_bis_frei([1, 2])` — GPU1 hat Tante Ju (19 GB), GPU2 hat qwen4-256k (19 GB). Beide sind >1500 MiB → `_warten_bis_frei` wartet 90 s und gibt False zurück. Dann `_tante_zurueck_unlocked` startet Tante Ju neu — aber GPU1 ist schon belegt mit Tante Ju. Das ist ein Deadlock-ähnlicher Zustand.

---

## Problem 2: Sabi wartet, GPU0 idle, kein Wechsel

**Beobachtung:** `warten: {sabi: 1}`, GPU0 = such256 idle (0% Util), kein Wechsel.

**Ursache:** `_sicherstellen("sabi")` startet `_wechsel("sabi")`. Der Wechsel prüft `_gross_gesperrt()` — such256 ist nicht gross200, also kein Block dort. Dann prüft er MIN_HALTE_S (90 s) und WECHSEL_QUOTA (5). such256 wurde um 18:08:35 geladen, jetzt 18:09 — erst ~30 s alt. MIN_HALTE_LEER_S = 60 s, RUHE_S = 20 s. such256 hat `laufend = 0` und `letzte_nutzung` ist frisch. Der Wechsel wartet noch auf MIN_HALTE_LEER_S.

**Aber:** `_strata["an"] = True` blockiert `_tante_entbehrlich` → kein GPU1-Überlauf für Sabi. Und GPU2 ist durch qwen4-256k belegt → kein DRITT-Ausweg. Sabi wartet also bis such256 alt genug ist (~60 s nach Laden).

**Fix:** Wenn Strata nicht wirklich lädt (RAM-Mangel), `_strata["an"]` sofort auf False setzen damit GPU1 für Sabi-Überlauf freigegeben wird.

---

## Problem 3: Sabi wird von GPU2 verdrängt bevor es rechnet

**Beobachtung (18:06:39):** `GPU2: sabi bereit nach 14s` → sofort `GPU2: sabi wird entladen (256K braucht GPU2)`.

**Ursache:** `_k3_senden` für Sabi ruft `_chat_verlauf("k3", ...)` auf. `laufend["k3"]` wird erst im Streaming-Generator erhöht (`strom()` Funktion). Zwischen `_k3_wahl` (gibt URL zurück) und dem ersten `yield` im Generator ist `laufend["k3"] == 0`. `_g256_bereit` prüft `zustand["laufend"]["k3"] == 0` → wirft Sabi raus.

**Fix:** In `_k3_senden` sofort `zustand["laufend"]["k3"] += 1` setzen, und im `finally` des Generators wieder decrementieren. Oder: `_k3_wahl` reserviert einen Platz (ähnlich wie `_g256["laufend"] += 1` vor `_g256_bereit`).

**Code-Stelle:** `such_tor.py` Zeile ~1333–1341 (`_k3_senden`).

---

## Problem 4: Wartende Anfrage nach Prüfstand-Ende wird nicht neu angestoßen

**Beobachtung (05:08, 05:23):** `Anfrage fuer gross200 wartete 900s -> Ausweichweg/503` obwohl GPU0 nach dem Rendern frei war.

**Ursache:** `_sicherstellen` startet `_wechsel` einmal. Wenn der Wechsel wegen `phase == "pruefstand"` sofort abbricht, wird er nicht neu gestartet. Die wartende Anfrage sitzt in `_bereit[s].wait()` bis Timeout.

**Fix:** In `_sicherstellen` nach dem `asyncio.wait_for`-Timeout prüfen ob `_wechsel_task`.done() und kein aktiver Wechsel läuft → neuen `_wechsel`-Task starten. Oder: `_wechsel` selbst in einer Schleife laufen lassen die auf Prüfstand-Ende wartet.

**Code-Stelle:** `such_tor.py` Zeile ~899–940 (`_sicherstellen`).

---

## Priorisierung

| # | Problem | Auswirkung | Aufwand |
|---|---------|------------|---------|
| 1 | Strata RAM-Mangel blockiert GPU1 | GPU1 idle, Sabi wartet unnötig | klein: `_strata["an"] = False` vor frühem Return |
| 2 | Sabi `laufend["k3"]` zu spät gesetzt | Sabi wird sofort von GPU2 verdrängt | klein: Increment in `_k3_senden` |
| 3 | Wartende Anfrage nach Prüfstand | 900 s Timeout statt sofortigem Laden | mittel: Retry-Loop in `_sicherstellen` |
| 4 | GPU1-Überlauf für Sabi während Strata-Check | GPU1 idle obwohl Sabi wartet | folgt aus Fix 1 |

---

## Problem 5: sabi15 hat keinen Überlauf-Pfad (23:26)

**Beobachtung:** sabi15 rechnet auf GPU0 (1 Slot, belegt). GPU1 (Tante Ju) und GPU2 (qwen4-256k) idle. Zweite Sabi-Anfrage wartet im llama-server-Backend, Tor zeigt `warten: {}`.

**Ursache:** `sabi15` ist weder in `ZWEIT` noch in `DRITT` eingetragen. Kein GPU1- oder GPU2-Überlauf möglich. Tante Ju ist Brilliance, kein Sabi — kann die Anfrage nicht übernehmen.

**Fix:** `ZWEIT["sabi15"]` mit `zweit-sabi15`-Unit anlegen (GPU1, Port 8324 o.ä.), oder `DRITT["sabi15"]` mit `dritt-sabi15` (GPU2). Alternativ: sabi15 auf 2 Slots konfigurieren (`--parallel 2`) — aber das halbiert den KV-Cache pro Slot.

**Code-Stelle:** `such_tor.py` Zeile ~202–210 (`ZWEIT`, `DRITT`).

---

## Nicht geändert

Keine Datei wurde angefasst. Alle Beobachtungen aus Log und `/status`-Abfragen.

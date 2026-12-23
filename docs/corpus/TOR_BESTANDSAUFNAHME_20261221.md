# Tor (such_tor.py, :8275) – Bestandsaufnahme 2026-12-21

Zweck: Grundlage für die Vereinfachung. Ziel laut der Maintainer: **Karten-, Exemplar- und Lastverteilung macht allein das Tor.** Registry/Gateway halten dafür nichts mehr vor. Das Tor nimmt jede Anfrage an, reiht sie selbst ein, hält sie offen. 503/429 nur bei echter Überlast, mit Retry-After.

Nur gelesen, nichts geändert. Stand Datei: 3182 Zeilen, 164 KB, 154 Funktionen, 27 Endpunkte, 50+ Umgebungs-Schwellwerte, ca. 25 Sicherungen `such_tor.py.bak-*` (Dez 15–21).

## 1. Was das Tor heute tut (7 Aufgabenblöcke)

| # | Block | Funktionen (Auswahl) | Zeilen ca. |
|---|---|---|---|
| A | GPU0-Set-Wechsel (such, such256, sabi, sabi15, gross200, coder, turbo, heretic, muse, brilliance, inkling, ohren, bild, dreid, drama, klang, nemo_*, flash) | `_wechsel`, `_sicherstellen`, `_zum_grund_unlocked`, `_zum_27b_unlocked`, `_freigeben_unlocked`, `_phase`, `_backend_ruhig` | 700–1000 |
| B | Überlauf Karte 2 (ZWEIT, GPU1, Tante Ju) | `_zweit_laden/_stoppen/_wahl/_senden/_waechter`, `_tante_*`, `_gpu1_raeumen/_zurueck`, `_slots_frei` | 320–600 |
| C | Überlauf Karte 3 (DRITT, GPU2) + Medien auf GPU2 | `_k3_*`, `_g2_*`, `_gpu2_fuer_video`, `_video_innen`, `_g256_*` | 1140–1520 |
| D | Strata (176B über GPU1+2, RAM-Check 80 GiB) | `_strata_bereit/_senden/_stoppen/_zurueck_unlocked`, `_ram_frei_gib` | 1516–1655 |
| E | Vorfahrt / Schutz (WebUI-Header `X-Agent-Tool`, Prüfstand, Flash-Schutz) | `_ist_prio`, `_prio_*`, `_vorfahrt`, `_geschuetzt`, `_schutz_abwarten`, `_flash_geschuetzt` | 640–700 |
| F | Wächter | `_absturz_waechter`, `_leerlauf_waechter`, `_zweit_waechter`, `_g256_waechter`, `_engine_waechter` | verteilt |
| G | Anfragebearbeitung (Chat) | `_chat_innen` (ca. 180 Zeilen), `_weiterleiten`, `_chat_verlauf`, Universal (`_universal*`, `_univ_*`), Ausweich (`_ausweich_27b`) | 2280–3040 |

Zusätzlich (kein Lastverteilen, aber im Tor):
- **Anfrage-Veredelung:** Verlauf-Kürzung (`verlauf.py`, `verlauf_rag.py`), Denkbudget (`_denkbudget`, 8192), Effort-Angleichung (`_effort_*`), Toolcall-Heilung (`_toolcalls_heilen`), Schleifenschutz (`schleifenschutz.py`).
- **Abrechnung/Strom:** `_power_*`, `_energy_*`, `_usage_*`, `_protokolliert` (Strom-Panel :8500, 4-Header-Konvention).
- **Meta:** `meta.engine` (`engine_info.py`, `_engine_*`), `/v1/models`, X-Tor-Modell.
- **Medien-Durchreichen:** ohren, bilder, upscale, video, klang, sprache, 3D (je ein dünner Endpunkt über `_set_aufruf`).
- **Handsteuerung:** `/set/{was}`, `/pruefstand/{an|aus}`, `/zweit/{was}`, `/bedarf/27b`, Notaus-Dateien (ZWEIT_AUS, DRITT_AUS, NEMO_AUS, STRATA_AUS, DENKBUDGET_AUS, FLASH_HALTE_AUS).

## 2. Lastverteilung/Leistungszuweisung: wo sie heute liegt (an 4 Stellen)

1. **Tor** – Set-Wahl, Überlauf, Warten, Entladen (Blöcke A–D, G).
2. **Registry/Backend-API** – Backend-Auswahl, Wiederholung nach 503 („Registry wiederholt das einmal nach 10 s", Kommentar Z. 2293), Modell-IDs/port_override.
3. **Gateway** – Rollen/Kapazität (`capacity`≥2 für Karte-2-Überlauf, Briefe `BRIEF_SABI_KAPAZITAET.md`), Warten (Tante wartet 180 s).
4. **PropellerA** – Mini-OpenAI :8210, eigene Verdichtung ab 84k, Karten-Leihe (KARTEN_RAUS/KARTEN_SOLL, PA /health kennt Tor-Backends nur teilweise).

→ Vier Wartezeiten übereinander: Tor (`SET_WARTE_S` 420, set-spezifisch 300/900, `UNIVERSAL_WARTE_S` 900, `ZWEIT_WARTE_S` 900), Registry (Retry), Gateway (Timeout/Kapazität), WebUI (300 s). Das ist die Hauptquelle der „stummen" 503 und der Geister-Aufträge.

## 3. Wie das Tor heute „einreiht"

- Es gibt **keine echte Warteschlange.** Jede Anfrage wartet in einer eigenen Schleife (`_sicherstellen`/`_warten_bis_frei`), pollt Zustand, und bricht nach `warte` Sekunden mit 503 ab (Z. 960).
- Reihenfolge ist nicht fair: Wer zufällig beim Wechsel-Lock zuerst dran ist, gewinnt; `WECHSEL_QUOTA`=5 und `MIN_HALTE_S`=90 verhindern Flattern nur grob.
- **Kein Retry-After** (0 Treffer im Code). 20 Stellen mit 503, **0 mit 429**. Texte „bitte in 10 s erneut versuchen" stehen nur im Body.
- Folgen, die wir am 20.12. gesehen haben: Prüfstand-Ende stößt wartende Anfragen nicht neu an; Strata setzt `an=True` vor dem RAM-Check und blockiert damit den GPU1-Überlauf; `laufend["k3"]` wird nicht sofort bei Reservierung erhöht (Verdrängungs-Race Sabi↔256K/Strata); GPU0-Pendeln bei 0 Bedarf. Details: `TOR_ANALYSE_20261220.md`.

## 4. Zustand (globales dict `zustand`, Z. 243)

`aktiv`, `phase`, `seit`, `wechsel_zu`, `laufend{set}`, `warten{}`, `warten_seit{}`, `bedient{}`, `k2_phase`, `strata{}`, `zweit_wartend`, `universal_wartend`, Prüfstand-/Prio-Merker. Alles im Speicher: ein Neustart vergisst Wartende und Laufende (Neustart deshalb nur in freier Lücke).

## 5. Was ins Ziel-Tor gehört – und was raus

Vorschlag (zur Diskussion, nichts umgesetzt):

**Bleibt/zentral im Tor:**
- Eine **zentrale Warteschlange** mit Priorität (WebUI-Vorfahrt) und Alter statt je Anfrage eigener Poll-Schleife; ein Planer entscheidet: Exemplar laden, auf freies Exemplar legen, Set wechseln.
- Ein **Kapazitätsmodell** je Karte (VRAM, Slots, Ladezeit, Kontext) aus `SETS`/`ZWEIT`/`DRITT`, statt drei getrennter Tabellen plus `HAUPT_PLAETZE`.
- Antwort bei Überlast: **429/503 + Retry-After**, sonst Anfrage offen halten (SSE-Kommentare zählen nicht als Lebenszeichen → echte `data:`-Frames oder erst Header senden, siehe Memory „SSE-Kommentare").
- Messwerte: pro Anfrage `queue_ms`, `prefill_ms`, `decode_ms`, `*_tokens_per_s`. Das Tor kennt die Wartezeit exakt (Einreihen→Backend); `prefill_ms` enthält heute Wartezeit/Umladen bei Registry. Das Tor sollte `queue_ms` und das Lade-/Umlade-Intervall separat liefern, dann stimmt auch die GatewayStatistik (`usage.timings`).

**Raus aus Registry/Gateway:** eigene Wiederholung, `capacity`-Tricks, Kapazitäts-Briefe, port_override-Sonderfälle. Brief nötig (GatewayConfig nur per Brief).

**Auslagern aus dem Tor (macht es 30–40 % kleiner, Schätzung):**
- Verlauf-Kürzung/RAG, Denkbudget, Effort, Toolcall-Heilung, Schleifenschutz → eigene Vorfilter-Schicht (`verlauf.py` und `schleifenschutz.py` sind schon eigene Dateien).
- Strom/Abrechnung (`_power_*`, `_energy_*`) → eigenes Modul/Sidecar.
- Medien-Endpunkte (ohren…3D): dünn, aber 15 Endpunkte; in eine Tabelle (Pfad → Set → Backend) zusammenführen.

**Streichen/prüfen:** Sets ohne Nutzung (brilliance „nur von Hand", huihui, heretic – Units alle inactive), Flash-Spezialpfade (`FLASH_SETUPS`), mehrfache Notaus-Dateien, sieben getrennte Warte-Konstanten.

## 6. Risiken beim Umbau

- Das Tor ist die Produktionsschleuse für WebUI, Auto, Film-Render, Strata. Jeder Neustart verwirft Wartende.
- Die 25 `.bak`-Stände zeigen: jede Regel wurde als Reaktion auf einen Fehler eingefügt (Waise-Reranker, Absturzwache blind, Quote, Schonfrist …). Vor dem Streichen jeweils prüfen, welchen Fehler sie verhinderte (Memory: `feedback_tor_absturzwache_schloss`, `project_slot_waechter`, `project_such_set`).
- sabi15-Überlauf (zweit-/dritt-sabi15) ist neu und unter Last nie getestet.
- Ladereihenfolge/GPU0: Kokoro jetzt CPU, Reranker darf nicht liegen bleiben (Fix seit 20.12.).

## 7. Notizen von „Max"

**Nicht gefunden.** Durchsucht: Memory-Index und -Dateien, `briefe/`, `/mnt/models/*.md` (+ eine Ebene), `such-set/*.md`, die 12 jüngsten Claude-Sitzungen, Spawn-Liste (einzige Sitzung: „sabi noema", fertig), A2A-Agenten (nur `master`, `master-cc14`), `.nano_claude/sessions`. Einziger Treffer „Max": die WebUI-Zeile „4 · MINT (Max)" (Gigant-Flieger) und Qwen-„Max"-Modelle (Preset `pi-max` = qwen3.8-max). Wenn „wwen max" = „Qwen Max" gemeint war: Ergebnisse eines `pi-max`-Laufs sind nirgends abgelegt. Hinweis an der Maintainer: Wo liegt Max' Analyse (Pfad, Brief, Sitzungsname)? Dann lese ich sie und gleiche sie mit diesem Dokument ab.

## 8. Vorgeschlagene Reihenfolge

1. Max' Analyse einlesen und mit diesem Dokument abgleichen.
2. Kleine Vorab-Fixes aus `TOR_ANALYSE_20261220.md` (Strata-RAM-Check, k3-Reservierung, Neuanstoß nach Prüfstand).
3. Zentrale Warteschlange + Retry-After in einem Zug (hinter Schalter, Notaus-Datei).
4. Brief an Gateway/Registry: Vorhalt entfernen, `usage.timings` aus Tor-Zeiten füllen.
5. Vorfilter, Strom und Medien auslagern.

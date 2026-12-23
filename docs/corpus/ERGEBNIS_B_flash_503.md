# Ergebnis B: Flash-Altbestand und 503-Stellen inventarisiert (E1c, E3)

Stand: 2026-12-22. Nur gelesen, nichts geändert. Grundzustand: neither flash-next.service noch
flash-tor.service aktiv oder enabled (beide `inactive`/`disabled`); such_tor.log enthält 0 Zeilen
mit "flash" (keine Flash-Nutzung im aktuellen Log). Port 8293/8294 nicht belegt.

## Teil 1 (E1c): Flash-Altbestand in such_tor.py

### (a) Reines Flash — löschbar

| Zeile | Funktion/Bereich | Zweck |
|---|---|---|
| 5, 7 | Modul-Docstring | "GPU1 traegt IMMER das 27B" — nur Text, bleibt (gilt auch ohne Flash) |
| 70–76 | `FLASH_HALTE_S`, `_flash_geschuetzt()` | Schonfrist 176B (270 s): Flash wird nicht fuer 27B/anderes Set geraeumt. Notaus-Datei `FLASH_HALTE_AUS` existiert im Ordner |
| 78–81 | in `_flash_geschuetzt()` | toter 176B schuetzt nicht (`_set_tot("flash")`) |
| 152–155 | `SETS["flash"]` | Grossset-Definition: Unit `flash-next`, Health :8294, `gpu1: True`, ladezeit 420, warte 900 |
| 157–188 | `FLASH_URL`, `FLASH_ENV`, `FLASH_Q3`, `FLASH_HEAD512`, `FLASH_Q3_EXTRA`, `FLASH_Q3_MTP_EXTRA`, `FLASH_GSQ_MTP_EXTRA`, `FLASH_SETUPS`, `FLASH_STANDARD`, `_flash_setup_fuer()` | llama.cpp-Zuschnitte 3x96 / 1x262 / gsq-mtp2x97 / q3-261 / q3-mtp97, Modell-/MTP-Pfade, env-Datei `~/PropellerA/flash_setup.env` |
| 253 | `zustand`-Initialisierung | Felder `flash_setup`, `flash_wunsch`, `letzte_262` |
| 388 | `_tante_entbehrlich()` | `"176B"`-Sperre fuer Karte 2, wenn Flash aktiv/ziel (Zweig `SETS.get(ziel).get("gpu1")` bleibt fuer nemo3*) |
| 649–652 | `_flash_env()` | schreibt flash_setup.env aus FLASH_SETUPS |
| 864–866 | `_wechsel()` | Mindesthalte-Schleife: `alt == "flash" and _flash_geschuetzt()` -> warten |
| 898–899 | `_wechsel()` | vor dem Start: `_flash_env(zustand["flash_wunsch"])` |
| 919–920 | `_wechsel()` | nach成功: `flash_setup = flash_wunsch` |
| 1006–1049 | `_flash_sicherstellen()`, `_flash_sicherstellen_1()` | Umbau-Logik 3x96<->1x262, `systemctl restart flash-next`, phase `umbau_flash` |
| 1066–1071 | `_bedarf_27b()` | Flash-Sonderfall: Schonfrist + MIN_HALTE-Schutz |
| 1917 | `_engine_sync()` | `engine_info.alle_auffrischen(FLASH_SETUPS, zustand["flash_setup"])` |
| 2058–2069 | `models()` /v1/models | 4 Einträge: `qwen3.8-flash-next-262k`, `-gsq-2x97k-mtp`, `-q3xl-1x97k-mtp`, `-q3xl-1x261k` |
| 2312 | `_URL_MODELL` | `FLASH_URL -> "qwen3.8-flash-next-262k"` |
| 2330 | `_modell_fuer_url()` | Port-8320-Zweig liefert `"qwen3.8-flash-next-strata"` — **bleibt** (Strata) |
| 2646 | `chat()` | karte-Zuordnung `"gpu0+gpu1" if "flash-next"` (Achtung: matcht auch "strata"? nein — strata-Zweig steht davor und fängt "strata" ab; der flash-next-Zweig fängt nur Alt-Namen) |
| 2736–2742 | `_chat_innen()` | Altlast-Umleitung: `"flash-next"`-Anfragen -> `qwen4-35b-a3b-256k`. **Vorsicht:** bleibt als Abfang-Regel, bis Modell-IDs 121/126 umgestellt sind (Strata-Namen enthalten "flash-next" nicht, der strata-Zweig greift vorher) |
| 2806 | `namen`-Dict in `_chat_innen()` | `"flash": "176B"` (unbenutzt, da kein Ziel "flash" mehr erreichbar) |
| 2839–2840 | `_chat_innen()` | `if ziel == "flash": _flash_sicherstellen(...)` — toter Zweig (kein Pfad setzt ziel="flash" mehr) |
| 2878 | url-Dict in `_chat_innen()` | `"flash": FLASH_URL` — toter Eintrag |
| 2949–2951 | `_k2_bereit()` | `aktiv == "flash"` -> `_bedarf_27b()` bitten |
| 2959 | Kommentar | Rangfolge Universal: "176B (Flash)" — nur Text |
| 2985 | `_universal_ziele()` | `a != "flash"`-Ausschluss (GPU0-Set ist nie Flash) |
| 2994 | `_universal_ziele()` | brilliance nur, wenn `a != "flash"` |
| 3052 | `_univ_waehlen()` | Kolibri-Start nur, wenn `aktiv != "flash"` |

### (b) Gemischt — nur Teil entfernen

| Zeile | Was | Warum vorsichtig |
|---|---|---|
| 344–367 | `_gpu1_raeumen()`, `_gpu1_zurueck()` | Allgemein formuliert ("fuer ein Grossset"), aber **nur** durch `SETS[ziel].get("gpu1")` aufgerufen. Nach Flash-B removal bleibt `nemo3c`/`nemo3u` (`gpu1: True`, such_tor.py:149,151) als Nutzer → Funktionen und alle `gpu1`-Aufrufstellen (770–771, 783–784, 810–811, 894–895, 915–916, 1078) **behalten**, nur der Kommentar "176B braucht beide Karten" (347) ist Altbestand |
| 616–636 | `_warten_bis_frei()` | Allgemein; Aufruf 900 (`[0,1]` bei gpu1) bleibt fuer nemo3*; Kommentar "das 176B startete 4 s nach dem Stopp" (617–618) ist Historie |
| 388 | `_tante_entbehrlich()` | Ersten Teil (`aktiv == "flash"`) streichen, Zweig `SETS.get(ziel).get("gpu1")` fuer nemo3* behalten |
| 1610–1611 | `_strata_bereit()` | `"Karte 2 traegt das alte 176B-Set"` — Strata-Abfang; nach Flash-B removal entfaellt der Grund, aber die Struktur (Frueh-Check vor Raeumen) kann bleiben/streichen je nach Planer-Entwurf |
| 1917 | `_engine_sync()` | nur der `FLASH_SETUPS`/`flash_setup`-Teil streichen; `engine_info.alle_auffrischen()` bleibt (andere Modelle) |
| 2646 | `chat()` karte-Zuordnung | `"gpu0+gpu1" if "flash-next"` streichen; `"gpu1+gpu2" if "strata"` (bleibt) und `"gpu2" if "brilliance"` (bleibt) |
| 2736–2742 | Altlast-Umleitung | Bis Registry/Gateway die IDs 121/126 auf Strata/Qwen4 umstellt (Plan E1c-Hinweis), dann streichen |
| 1305 | `_g2_wechsel()` | Kommentar "Bild/Klang/3D verdraengen Qwen Flash" — Code ist Strata-Warten (`_strata["an"]`), nur Wortlaut "Qwen Flash" irreführend; Code bleibt |

### (c) Strata — bleibt

- 1565–1705: kompletter Strata-Pfad (`STRATA_UNIT`, `_strata`, `_strata_bereit`, `_strata_senden`, STRATA_URL :8320).
- 1980 (`_universal_engine_liste`), 2001–2003 (`/v1/models`-Eintrag), 2330 (`_modell_fuer_url`), 2713–2735 (`_chat_innen` strata-Zweig inkl. "fest"-Ablehnung).
- Achtung Namensverwechslung: `qwen3.8-flash-next-strata` enthaelt "flash-next" — alle grep-Treffer muessen gegen den strata-Zweig geprueft werden (Reihenfolge in `_chat_innen`: strata-Zweig 2713 **vor** flash-Zweig 2736).

### Units / Dateien / PropellerA

| Fundstelle | Status |
|---|---|
| `/etc/systemd/system/flash-next.service` | disabled, inactive; 176B via `starten.sh`, EnvironmentFile flash_setup.env |
| `/etc/systemd/system/flash-tor.service` + Drop-In `zz-eingang.conf` | disabled, inactive; ExecStart auf `flash_eingang.py` |
| `~/PropellerA/flash_tor.py` (457 Z.) | altes Drei-Karten-Tor (Port 8293), seit 2026-10-18 nur Sicherung |
| `~/PropellerA/flash_eingang.py` (127 Z.) | aktueller Eingang 8293 (Registry 121/126 -> Tor :8275); + 4 `.bak-*` |
| `~/PropellerA/flash_setup.env` (+ `.bak-20261111`) | von `such_tor._flash_env` geschrieben; aktuell gsq-mtp2x97 (FLASH_CTX=194000, PAR=2) |
| `such_tor.py.bak-*` im Projektordner | 4 Backups (20261018-flash, 20261024-flash262, 20261108-flashhalte, 20261215-flashweg) |
| `FLASH_HALTE_AUS` im Projektordner | existiert (Notaus aktiv) |
| `propellerA.py` | **Keine** Flash-Next-Fundstellen: alle "flash"-Treffer sind `flash_attn` (llama.cpp-Flag, Zeilen 57–273, 331, 926–927, 2983, 8548) oder `GSQ-RCO`-Pfade 27B (117) / `qwopus-flash` (184) — bleiben. Nur Kommentare 6617–6619 ("Flash-Tor schreibt KARTEN_RAUS") und 6660–6664 (176B-Erhoechung) erwahnen den Altbestand; Code (`_karten_aktiv`, `_tor_bedarf_27b`) ist allgemein |

### engine_info.py

| Zeile | Fundstelle | Kategorie |
|---|---|---|
| 34 | `PFAD_QUANT`: "GSQ-RCO", "Q3KXL" | flash-spezifisch, aber auch Qwen4-35B (ISTA GSQ-RCO IQ3_XXS) nutzt GSQ-RCO-Pfade → **Vorsicht**, nur Q3KXL sicher streichbar |
| 38 | Kommentar "flash/strata = Sonderwege" | Text |
| 42 | REGISTRY `qwen3.8-flash-next-strata` | **Strata, bleibt** |
| 57–60 | REGISTRY: 4 Flash-Einträge (`{"flash": ...}`) | (a) löschbar |
| 68 | `PARAMS_B["qwen3.8-flash-next"]` | Strata nutzt `_params(meta, "qwen3.8-flash-next-strata")` (506) → Schluessel muss bleiben oder umbenannt werden, **nicht** blind löschen |
| 533–568 | `bauen()`: `flash_setups`/`flash_ist`-Parameter, `r.get("flash")`-Zweig, Pfade `/models/qwen38-flash-next/...` | (a) löschbar (Parametrierung von `alle_auffrischen`/`uffrischen` 595–607 mitziehen) |
| 595–607 | `uffrischen`/`alle_auffrischen` Signatur | Parameter entfaellt, Aufrufer such_tor.py:1917 anpassen |

## Teil 2 (E3): Alle 503-Stellen in such_tor.py (22 Stellen)

Kategorie: **W** = "belegt/wird geladen" (soll im Zielbild Warten werden), **F** = echter Fehler (Notaus/Timeout/kaputt — bleibt Fehler).

| Zeile | Funktion | Grund | Text (gekürzt) | Kat. |
|---|---|---|---|---|
| 1475 | `_video_innen` | GPU2 seit 6 h durch andere Anfragen belegt | "GPU2 seit 6 Stunden belegt" | **F** (Timeout) |
| 1480 | `_video_innen` | Fehlertexte aus `_gpu2_fuer_video` (1444–1463): Nemo3-Modus, GPU2 15 min belegt, wird nicht frei | "GPU2 ist seit 15 Minuten durch andere Anfragen belegt ..." | **W** (Mischfall: Nemo3-Zweig 1447 ist Sperr-Frist, Rest Belegt) |
| 1488 | `_video_innen` | video-dienst startet nicht (60 s) | "Video-Dienst startet nicht" | **F** (Dienst kaputt) |
| 1548 | `_g256_senden` | ConnectError/Timeout — 256K-Backend startet | "256K wird noch geladen ... bitte in 10 s erneut versuchen" | **W** |
| 1691 | `_strata_senden` | ConnectError/Timeout — Strata-Backend startet | "Strata wird noch geladen ... bitte in 10 s erneut versuchen" | **W** |
| 2358 | `_weiterleiten` | Backend nicht erreichbar (ConnectError/Timeout) | "{s} wird noch geladen ... bitte in 10 s erneut versuchen" | **W** |
| 2463 | `rerank` | WebUI-Vorfahrt, `_schutz_abwarten` fehlgeschlagen | "GPU0 ist gerade fuer Propeller Labs (WebUI) reserviert ..." | **W** (Vorfahrt/Abwarten) |
| 2465 | `rerank` | `_sicherstellen("such")` False (Warte-Frist abgelaufen) | "Such-Set wird noch geladen" | **W** (Frist-Timeout, aber Belegt-Natur) |
| 2653 | `_nemo3_senden` | Notaus-Datei NEMO_AUS | "NemoChonk ist abgeschaltet (Notaus NEMO_AUS)" | **F** (Notaus) |
| 2657 | `_nemo3_senden` | `_sicherstellen` False | "{modell} wird noch geladen oder die Karten sind belegt ..." | **W** |
| 2691 | `_nemo_senden` | Notaus NEMO_AUS | wie 2653 | **F** (Notaus) |
| 2695 | `_nemo_senden` | `_sicherstellen` False | "{modell} wird noch geladen oder GPU2 ist belegt ..." | **W** |
| 2732 | `_chat_innen` (strata "fest") | Strata nicht nutzbar (zu lang / GPU1/2 belegt / RAM) | "Qwen Flash ist gerade nicht nutzbar: {grund}" | **W** (Ausweichverweigerung; "zu lang"waere eher F — Mischfall) |
| 2815 | `_chat_innen` (brilliance) | Tante Ju (Karte 2) belegt, `_k2_bereit` False nach 300 s | "Tante Ju (Karte 2) ist gerade belegt (176B) - bitte gleich erneut versuchen" | **W** |
| 2837 | `_chat_innen` | WebUI-Vorfahrt abgewartet, abgewiesen | "GPU0 ist gerade fuer Propeller Labs (WebUI) reserviert ({g}) ..." | **W** (Vorfahrt) |
| 2870 | `_chat_innen` | `_sicherstellen` False (Warte-Frist) | "{namen[ziel]} wird noch geladen, bitte erneut versuchen" | **W** |
| 2893 | `_gross_senden` | Semaphore-Timeout 1800 s | "Grosses Qwen4 ist belegt - bitte spaeter erneut versuchen" | **F** (Timeout) — Text sagt "belegt", ist aber ein harter Timeout |
| 2905 | `_gross_senden` (allein/97K-Sitzung) | Semaphore-Timeout 1800 s | wie 2893 | **F** (Timeout) |
| 2912 | `_gross_senden` | `_sicherstellen("gross200")` False | "Grosses Qwen4 wird noch geladen, bitte erneut versuchen" | **W** |
| 3114 | `_universal` | UNIVERSAL_WARTE_S (900 s) ohne Ziel, umgeladen wird nie | "universal-96k: kein geladenes Modell mit >=96K ... bitte erneut versuchen" | **W** (bewusstes Warten, dann Aufgeben) |
| 3162 | `_set_aufruf_innen` | WebUI-Vorfahrt abgewiesen | "GPU0 ist gerade fuer Propeller Labs (WebUI) reserviert ({g}) ..." | **W** (Vorfahrt) |
| 3164 | `_set_aufruf_innen` | `_sicherstellen` False | "{namen[s]} wird noch geladen, bitte erneut versuchen" | **W** |

Zusätzlich (kein eigener 503-Return, aber 503-auslosend): 996 (`_sicherstellen`-Timeout -> ruft den 503-Return des Aufrufers auf), 1283 (`_g2_sicherstellen`-Timeout), 1292 (`_g2_wechsel` wartet auf nemo3-Modus bis Tor-Frist). Kommentarstellen 34, 1240, 2354, 2958 erwahnen 503 nur textlich.

Verteilung: 15× W, 6× F (1475, 1488, 2653, 2691, 2893, 2905), 1× Mischfall (1480/2732).
Kein `status_code=503`-Keyword, keine HTTPException mit 503 — alle Stellen sind die `JSONResponse(..., 503)`-Form.

## Beobachtung

Keine Auffaelligkeiten: Verbindung zum Tor lief waehrend der ganzen Analyse stabil, kein Abbruch, keine Wartezeiten.

## Vermutetes (von Gesichertem getrennt)

- Gesichert: alle Tabellenzeilen oben per grep/Read geprueft; Units inactive/disabled per `systemctl is-active`/`list-unit-files`; kein "flash" im aktuellen such_tor.log.
- Vermutet: dass 2736–2742 (Altlast-Umleitung) erst nach der Registry/GatewayUmstellung der IDs 121/126 gestrichen werden kann (Plan TOR_PLAN_VEREINFACHUNG_20261221.md:223 sagt "Brief durch der Maintainer" — nicht geprueft, ob schon erfolgt).
- Vermutet: `namen["flash"]` (2806) und der tote `ziel == "flash"`-Zweig (2839–2840, 2878) sind seit der Umleitung 2736 bereits unerreichbar (kein Code-Pfad setzt `ziel = "flash"` mehr — grep bestaetigt: kein `ziel = "flash"`-Zuweisungs-Fundstellen ausser `wechsel_zu == "flash"`-Vergleiche).
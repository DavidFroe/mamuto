# Plan: Tor vereinfachen (2026-12-21)

Vorgaben (der Maintainer): Lastverteilung läuft **allein über ein vereinfachtes Tor**. **Keine Zusatzfeatures/Briefe an Gateway/Registry** (kein `usage.timings` jetzt). Langsam und behutsam anfangen, nichts kaputt machen. Erst planen, dann Teilaufgaben an Untermodelle vergeben.

Grundlage: `TOR_BESTANDSAUFNAHME_20261221.md`, `TOR_ANALYSE_20261220.md`.

## 0. Umladezeiten (gemessen aus such_tor.log, Sekunden, Median / Min–Max, n)

GPU0-Sets (Wechsel, Zeit von `laden_X` bis `X / an`):

| Set | Median | Min–Max | n |
|---|---|---|---|
| such | 10 | 4–42 | 1123 |
| such256 | 16 | 4–42 | 50 |
| sabi | 7 | 6–24 | 178 |
| sabi15 | 17 | 7–28 | 12 |
| gross200 | 6 | 5–24 | 22 |
| coder | 6 | 5–23 | 234 |
| turbo | 7 | 6–42 | 96 |
| huihui | 6 | 5–32 | 155 |
| heretic | 8 | 6–18 | 30 |
| brilliance | 7 | 6–24 | 60 |
| inkling | 10 | 6–14 | 2 |
| muse | 27 | – | 1 |
| flash | 11 | 6–36 | 320 |
| ohren | 10 | 9–39 | 258 |
| bild | 10 | 8–35 | 112 |
| klang | 26 | 25–57 | 37 |
| dreid | 43 | 39–54 | 7 |

Karte 2 (GPU1, zweites Exemplar, "bereit nach"): coder 6 (n141), sabi 7 (n56), turbo 7 (n9), such 9 (n11), such256 7 (n1).

GPU2 (Überlauf/Medien): such 6, coder 10, sabi 14, sabi15 14 (n1), heretic 14, muse 12, bild 14, drama 9, ohren 27, klang 30, nemo_c131 38, nemo_c261 39, nemo_u131 53, nemo_u261 52.

Strata (GPU1+2): Median 49, Min 36, Max 338 (n65).

Lesehinweis: Werte stammen bei warmem Seiten-Cache (Modell war kürzlich geladen). Kalt (nach Neustart oder längerer Pause) deutlich länger: Max-Werte 24–57 s, Strata 338 s. Die `ladezeit`-Konstanten in `SETS` (120–300 s) sind **Wartefristen**, keine Messwerte – sie sind 10–30× zu hoch und ein Grund für lange, unnötige Wartezeiten. Die Planerlogik soll mit Median (warm) und P90 (kalt) rechnen. Rohdaten wieder erzeugbar mit dem Skript im Abschnitt 6.

Folge: **Ein Wechsel kostet meist nur 6–17 s.** Die 90 s `MIN_HALTE_S` und `WECHSEL_QUOTA=5` sind viel größer als die Ladekosten. Das erklärt das Gefühl „Karten tun nix, obwohl Anfragen warten".

## 1. Zielbild (ein Tor, ein Planer)

1. Jede Anfrage kommt an, bekommt Zeitstempel + Priorität (WebUI-Vorfahrt) + gewünschtes Modell, geht in **eine** Warteschlange.
2. **Ein Planer** (eine Schleife, ein Lock) entscheidet bei jedem Ereignis (Anfrage rein, Anfrage fertig, Timer):
   - gibt es ein geladenes Exemplar des Sets mit freiem Slot → dorthin,
   - sonst freie Karte → Exemplar dort laden,
   - sonst niedrigste Priorität/leerlaufende Karte umladen (gemessene Ladezeit gegen Wartezeit abwägen),
   - sonst warten.
3. Die Anfrage bleibt offen. Antwort 503/429 + `Retry-After` nur bei echter Überlast (Warteschlange länger als N oder Wartezeit über Grenze) oder Notaus.
4. Der Planer ist **tabellengesteuert**: Karten (GPU0/1/2, VRAM, Ausschlüsse), Sets (Units, Port, Slots, Ladezeit gemessen, Kontext, Karten-Eignung). Das ersetzt `SETS`/`ZWEIT`/`DRITT`/`HAUPT_PLAETZE`/`ZWEIT_HAUPT`/`DRITT_*` und die Sonderpfade Strata/256K/Nemo.

## 2. Vorgehen in Etappen (jede einzeln rückholbar)

Jede Etappe: Sicherung `such_tor.py.bak-<datum>-<etappe>`, `py_compile`, Neustart nur in freier Lücke, Beobachtung ≥ 1 h, dann nächste. Notaus je Etappe per Datei (`PLANER_AUS`).

| Etappe | Inhalt | Risiko | Wer |
|---|---|---|---|
| E0 | **Messen ohne Eingriff:** Schatten-Planer berechnet bei jeder Anfrage, was er täte, und loggt es neben die echte Entscheidung (Datei `planer_schatten.log`). Kein Einfluss auf Verkehr. | sehr gering | Untermodell (Code), ich prüfe |
| E1 | **Kleine bekannte Fehler:** Strata `an=True` erst nach RAM-Check; `laufend["k3"]` sofort bei Reservierung; wartende Anfragen nach Prüfstand-Ende neu anstoßen. | gering | ich |
| E2 | **Tabelle:** Karten/Sets in eine Datenstruktur (`karten_tabelle.py`), `ladezeit` auf Messwerte (aus Abschnitt 0), alte Dicts daraus ableiten (Verhalten unverändert, Test: gleiche Ausgabe wie vorher). | gering | Untermodell + Test |
| E3 | **Retry-After + 429** an allen 20 503-Stellen vereinheitlichen (eine Hilfsfunktion `ueberlast(grund, retry_s)`), Texte ändern sich nicht. | gering | Untermodell (mechanisch) |
| E4 | **Zentrale Warteschlange:** statt je Anfrage Poll-Schleife ein Planer; zuerst nur für `such`/`sabi`/`sabi15` auf GPU0 + ZWEIT, hinter Schalter. | mittel | ich, mit Schatten-Vergleich aus E0 |
| E5 | Planer übernimmt DRITT, Strata, 256K, Nemo, Medien. Ein Pfad nach dem anderen. | mittel–hoch | ich |
| E6 | Rückbau der alten Pfade, Konstanten und Notaus-Dateien. | mittel | ich + Review-Untermodell |
| E7 | Auslagern: Verlauf/Denkbudget/Effort/Toolcalls/Schleifenschutz als Vorfilter-Modul, Strom als Modul, Medien-Endpunkte als Tabelle. | gering (mechanisch) | Untermodelle |

Gateway/Registry bleiben unverändert (keine Briefe). Ihre Wiederholung nach 503 wird nur genutzt, nicht angefasst.

## 3. Was an Untermodelle gehen kann (und was nicht)

Geeignet (klar abgegrenzt, mechanisch, prüfbar):
- **E3** 503→`ueberlast()` + Retry-After (pi-auto/cc-qwen4; Prüfung: `grep` zählt 0 verbliebene rohe 503, `py_compile`, Texte byte-gleich).
- **E2** Tabelle + Ableitung der alten Dicts (cc-qwen4 oder cc-sonnet; Prüfung: Vergleichsskript, `SETS == alt`).
- **E7** Auslagerung Strom/Vorfilter (cc-qwen4; Prüfung: Importtest, gleiche Header/Strom-DB-Einträge).
- **E0** Schatten-Planer als **reine Lesefunktion** (cc-sonnet; darf nichts steuern).
- Test-Harness: Skript, das die Tor-API mit Last füllt (siehe Abschnitt 4), nur gegen `/pruefstand`-sichere Zeiten.
- Auswertung der Logs (analyst).

Nicht abgeben: E1, E4, E5, E6 (Entscheidungslogik, Sperren, Entladen, Port-/GPU-Zustand). Das mache ich selbst, weil ein Fehler hier GPU0 blockiert (siehe Totalausfall 20.12.).

Regeln für jedes Untermodell: arbeitet auf einer **Kopie** (`such_tor.py.work`), nie auf der laufenden Datei; liefert Diff + Prüfausgabe; Einspielen mache ich; keine Neustarts; keine GPU-Tests (GPU-Tests kollidieren mit WebUI-Vorfahrt).

## 4. Prüfung ohne Produktion zu stören

- Unit-/Simulationstest des Planers **ohne GPU**: Fake-Backends (kleine FastAPI-Stubs mit `/health`, `/v1/chat/completions`, künstlicher Ladezeit aus Tabelle), Tor mit Testkonfig auf anderem Port (z. B. 8399). Szenarien: 2×Sabi+1×Qwen4, Strata während Last, Prüfstand an/aus, Absturz eines Backends, Neustart mit Wartenden.
- Erst wenn Simulation grün und Schatten-Log über ≥ 24 h plausibel: Schalter in Produktion.
- Erfolgskriterien: keine Anfrage wartet > 60 s bei freier Karte; kein Pendeln bei 0 Bedarf; keine 503 ohne Retry-After; Strata lädt, wenn zwei Karten wirklich frei sind.

## 5. Offene Fragen an der Maintainer

1. Max' Analyse: Pfad/Name? (nicht gefunden)
2. Fairness: gleiche Anfrage-Priorität außer WebUI-Vorfahrt, oder Film-Render/Auto separat bevorzugen?
3. Maximale Wartezeit bis 429/503 (Vorschlag: 120 s für Chat, 600 s für Strata/Video)?
4. Tante Ju (GPU1) bleibt nur für Brilliance/27B-Aufgaben reserviert, oder darf der Planer sie jederzeit verleihen (wie `_tante_entbehrlich` heute)?

## 6. Reproduktion der Messwerte

Aus `such_tor.log`: GPU0 `laden_X` → `X / an` (Zeilen `GPU0: X / laden_Y`, `GPU0: X / an`); Überlauf `bereit nach Ns` (Zeilen `Karte 2: zweites Exemplar X bereit nach Ns`, `GPU2: X bereit nach Ns`, `Strata: bereit nach Ns`). Auswertung mit Median/Min/Max je Set.

## 7. Anforderungen von Gateway (2026-12-21, des Maintainers Einfügung)

Aufgabenteilung: **Gateway** = Modell-/Nutzerverwaltung (Freigaben, Sperren, Auto, Waterfall, Priorität, Budget, Kosten). Kennt keine Hardware; seine Pools sind nur grobe Fairness-Obergrenzen, großzügig. **Tor** = alle Hardware- und Lastverteilung (Karte, Exemplar, Laden/Entladen/Umladen, Reihenfolge, Gleichzeitigkeit je Karte). Alles wird bearbeitet, nichts wird wegen „belegt" abgelehnt.

| # | Anforderung | Planer-Folge | Etappe |
|---|---|---|---|
| 1 | Echte Warteschlange, kein 429/503 „belegt" im Normalbetrieb; Fehler nur bei Notaus, kaputtem Modell, Timeout | Das ist der Kern von E4; die 20 heutigen 503-„belegt"-Stellen werden zu Warten | E4/E5 |
| 2 | Priorität: Nutzername + Stufe je Anfrage (0 = VIP strikt vorn, sonst gewichtet, niemand verhungert) | Header-Form festlegen (Vorschlag unten), Schlange nach (Stufe, Alter/Gewicht) | E4 |
| 3 | Fairness je Nutzer | Gewichtete Fair-Queue je `x-user` (Round-Robin/virtuelle Zeit) | E4 |
| 4 | Modellwechsel bündeln, aber nur innerhalb der Priorität (VIP geht immer vor) | Planer: erst alle Wartenden des geladenen Sets (gleiche oder höhere Priorität zuerst), dann umladen; Schranke gegen Aushungern (max. N Anfragen / T s Bündelung) | E4 |
| 5 | Lebenszeichen beim Warten: Header sofort, in Abständen SSE-Kommentar/Status-Chunk | **Achtung:** Memory „SSE-Kommentare zählen nicht" – manche Clients/Stufen werten nur echte `data:`-Frames. Vorschlag: Header sofort + alle 10 s Kommentar **und** leerer `data:`-Chunk (`delta` ohne Inhalt), schaltbar. Nicht-Stream: Verbindung offen halten | E4 |
| 6 | Abbruch bei Client-Trennung: aus Schlange werfen bzw. laufende stoppen | `request.is_disconnected()` im Wartepoll, laufenden Upstream schließen | E4 |
| 7 | Position + geschätzte Wartezeit im Antwortkopf; `usage.timings` (queue_ms, prefill_ms, decode_ms, Tok/s) | Position/ETA (aus gemessenen Ladezeiten, Abschnitt 0) als Header/Status. `usage.timings`: Tor kennt `queue_ms` und Ladezeit exakt → machbar, aber **zuletzt** (E8), da des Maintainers Vorgabe „erst keine Zusatzfeatures" | E4 / E8 |
| 8 | Timeout bestimmt der Aufrufer (`max_wait`), danach klarer Fehler mit Grund | Header lesen, Obergrenze (Tor-Max, z. B. 1800 s) kappen; Ablauf → 504/503 mit `reason` + `Retry-After` | E3/E4 |
| 9 | `X-Tor-Modell` bleibt | unverändert | – |

### Header-Vorschlag (muss der Maintainer freigeben, dann nennt er sie Gateway; ich schreibe an Gateway nichts selbst)

Anfrage (Gateway → Tor):
- `X-User` – Nutzername (heute schon in der Strom-4-Header-Konvention: `x-request-context`, `x-agent-tool`, `x-user`, `x-project`; **wiederverwenden**, nichts Neues erfinden)
- `X-Tor-Prio` – Ganzzahl; `0` = VIP, `1..9` = Gewicht-Stufe (kleiner = wichtiger); fehlt er → Stufe 5
- `X-Tor-Max-Wait` – Sekunden, die der Aufrufer höchstens wartet (Tor kappt auf eigenes Maximum)
- `X-Tor-Request-Id` – optional, für Abbruch/Log

Antwort (Tor → Gateway):
- `X-Tor-Modell` (besteht)
- `X-Tor-Queue-Position` – Position beim Annehmen (0 = läuft sofort)
- `X-Tor-Queue-Eta` – geschätzte Sekunden bis Start
- bei Fehler: JSON `{"error":{"code":"tor_timeout|tor_notaus|tor_modell_defekt","message":…}}` + `Retry-After` wo sinnvoll
- Statusabfrage: `GET /queue` (Liste: Position, Set, Alter, Nutzer, Stufe; ohne Inhalte)

Weil Header bei Streaming sofort gesendet werden, kommt Position/ETA dort nur zu Beginn; spätere Änderungen als SSE-Kommentar `: pos=3 eta=40`.

### Folgen für den Plan
- E4 wächst: Fair-Queue + Priorität + Bündelung + Abbruch + Lebenszeichen. Deshalb **E4 in E4a (Schlange + Abbruch + Lebenszeichen, nur such/sabi/sabi15) und E4b (Priorität, Fairness, Bündelung)** teilen.
- Neue Etappe **E8:** `usage.timings`, Position/ETA in Antwort (nach des Maintainers Freigabe).
- Zusätzliche Simulationsszenarien (Abschnitt 4): VIP überholt 20 Wartende; ein Nutzer sendet 50, ein anderer 1 (der eine kommt früh dran); Client trennt in Warteschlange; `max_wait` läuft ab; Bündelung zieht nicht ewig am niedrig Priorisierten vorbei.
- Wartezeit-Obergrenze (Frage 3 oben) entfällt als feste Zahl: sie kommt vom Aufrufer, das Tor setzt nur ein hartes Maximum.
- Spannung zu des Maintainers „keine Zusatzfeatures an Gateway": Gateway braucht von sich aus nur die Header-Namen; keine Änderung an seiner Logik durch uns.

### Offene Punkte für der Maintainer
1. Header-Namen oben so recht? (Dann Info an Gateway durch dich/Brief.)
2. Stufenskala: 0 = VIP, 1–9 Gewicht – oder anders?
3. `usage.timings` jetzt (E8 vorziehen) oder später?
4. Hartes Maximum der Wartezeit im Tor (Vorschlag 1800 s).

## 8. Entscheidungen von der Maintainer (2026-12-21, nach Abschnitt 7)

1. **Tante Ju (Karte 2/GPU1) ist nicht mehr Standardmodell.** Sie ist eine Karte wie GPU0 und GPU2: gleichberechtigt belegbar und verleihbar. Wegfall: `_tante_entbehrlich`, `_tante_bitte`, `_tante_beobachter`, `_tante_zurueck_unlocked`, `ZWEIT_TANTE_RUHE_S`, `ZWEIT_RUECK_MAX_S`, `k2_phase`, Sonderrolle „Karte 2 = ZWEIT". Aus ZWEIT/DRITT wird eine Kartenliste mit gleichen Regeln. (Frage 4 aus Abschnitt 5 damit beantwortet.) Folgefrage: Was läuft auf GPU1, wenn keiner etwas will – nichts (leer) oder das häufigste Modell aus der Lookup-Tabelle (Punkt 4)? Vorschlag: leer, dann dynamisch.
2. **Universal-Presets macht Gateway.** Im Tor entfällt der Universal-Pfad: `_universal*`, `_univ_*`, `_slots_univ`, `UNIVERSAL_*`, `/v1/models`-Universal-Liste, Kolibri-Sonderfall. Gateway wählt das konkrete Modell, das Tor bekommt immer einen Modellnamen. Vor dem Streichen prüfen, wer heute `universal-*` anfragt (Auto/WebUI/Subagenten) und ob Gateway das schon abdeckt – sonst entsteht ein Loch. Das ist eine Abstimmung mit Gateway (Brief nur durch der Maintainer).
3. **Kontext-Downshifting gehört ins Tor (Speicherverwaltung).** Kurze Anfrage (z. B. 1K Token), aber das 256K-Modell gewählt → Tor nimmt das **identische Modell mit kleinem Kontext** (z. B. 97K-Variante, schneller zu laden, mehr Platz für Parallelität). Wächst der Kontext im Gespräch über die Grenze der Variante → im schlimmsten Fall **Umladen** auf die größere Variante. Heute teilweise so: `such` (97K) vs `such256`, `sabi` vs `gross200`, `nemo_*131/261`, `UNIVERSAL_MIN_CTX`. Neu: **Modellfamilie** in der Tabelle = {Gewichte, Varianten[(ctx, Unit, Port, VRAM, Ladezeit)]}; der Planer wählt die kleinste Variante, die `Prompt-Tokens + max_tokens + Reserve` fasst, und entscheidet beim Wachstum: gleiche Variante halten (passt noch) / Slot auf größere Variante verlegen / umladen. Tokenzahl: aus `verlauf.py`-Zählung (`_text_laenge`) oder Backend-`/tokenize`; Schätzung genügt mit Sicherheitsfaktor.
4. **Lookup-Tabellen für häufige/regelmäßige Modelle → dynamisches Ladepreset.** Der Planer führt Statistik je Modell/Variante (Anfragen/h nach Tageszeit, Wochentag, Nutzer/Client, Kontextgrößen-Verteilung, Ladezeit). Daraus: (a) welche Modelle bei Leerlauf vorgehalten werden (Vorwärmen), (b) welche Kontext-Variante Standard ist (z. B. 97K statt 256K, wenn 95 % der Anfragen < 60K), (c) welche Karten für welches Set bevorzugt werden. Anfangs nur **Beobachten** (Tabelle `lookup_nutzung.json`, wöchentlich aus `such_tor.log` + Protokoll), Vorhalten per Regel erst nach Freigabe; kein Selbstlernen in Produktion ohne Notaus (`PRESET_DYN_AUS`).

### Änderungen am Plan
- Neue Etappe **E2b** (nach E2): Modellfamilien-Tabelle mit Kontext-Varianten und gemessenen Ladezeiten (Daten aus Abschnitt 0).
- **E4/E5:** Karten gleichberechtigt, Tante-Ju-Sonderpfade fallen weg (statt sie nachzubauen) – vereinfacht E5 spürbar.
- **E5b:** Kontext-Downshift/Upshift im Planer (Variante wählen, Wachstum erkennen, Umladen). Simulationstest: 1K-Anfrage auf 256K-Modell landet auf 97K-Variante; Gespräch wächst von 40K auf 120K → Umladen genau einmal, Wartende werden gebündelt, laufende Anfrage wird nicht abgebrochen.
- **E6:** Universal-Pfad zusätzlich zurückbauen, nachdem Gateway ihn ersetzt hat (der Maintainer klärt).
- **E9:** Lookup-Statistik (Beobachten), später dynamisches Vorhalten.

### Offene Fragen
1. Zeitpunkt: Tor-Universal erst streichen, wenn Gateway die Presets übernommen hat – Bescheid von dir?
2. GPU1 im Leerlauf: leer oder dynamisch vorgehalten?
3. Welche Modelle haben heute eine Variante mit kleinem Kontext (Familien)? Ich leite sie aus `SETS`/`ZWEIT`/`DRITT`/`NEMO` ab und lege sie dir zur Prüfung vor.

### Korrektur zu Punkt 3 (der Maintainer): kein Umladen nur fürs Downshiften
Regel für die Variantenwahl, in dieser Reihenfolge:
1. **Ist irgendeine Variante der Familie geladen, die den Kontext fasst und einen freien Slot hat → nimm sie**, auch wenn sie größer ist als nötig (256K-Variante geladen, 1K-Anfrage → bleibt dort). Kein Umladen.
2. Mehrere passende geladen → die kleinste (schont die großen Slots für lange Gespräche).
3. **Nur wenn ohnehin geladen werden muss** (keine passende Variante geladen/frei), wird die kleinste Variante geladen, die `Prompt + max_tokens + Reserve` fasst.
4. Wächst der Kontext über die Grenze der Variante: erst prüfen, ob eine größere Variante schon geladen ist (dann Gespräch dorthin; Prefix-Cache geht verloren, Kosten abwägen), sonst Umladen als letzter Weg.
Der Planer rechnet die Umladekosten (Abschnitt 0) gegen den Nutzen; Downshiften ist nie ein Grund allein zu laden.

## 9. Entscheidungen von der Maintainer (2026-12-21, später)

1. **Universal-Preset entfällt komplett**, bis der Maintainer etwas Neues entworfen hat (nicht erst nach GatewayÜbernahme). Betrifft im Tor: Endpunkt-Verzweigung `chat` (Z. 2652 `"universal" in modell`), `_universal`, `_universal_senden`, `_universal_direkt`, `_univ_*`, `_slots_univ`, `_universal_ziele`, `UNIVERSAL_*`, `universal-96k` in `/v1/models` (Z. 2011/2035), `zustand["universal*"]` (rund 40 Fundstellen). Vorher klären (Wirkung):
   - Letzte Nutzung laut Log: 17.12., 20.12. (mehrfach, 01:18 und 18:22–18:53). Es ist also **noch in Gebrauch** (3157 Logzeilen insgesamt).
   - Bekannte Kunden: Modell-ID 111 (`universal-96k`), Propeller-Labs `pipe_auto.py` (Hinweise in Backups), mehrere Briefe. Nach dem Streichen liefert das Tor für `universal-96k` einen klaren Fehler (404 `modell_entfernt`), die Clients müssen auf ein konkretes Modell zeigen.
   - Ausführung als eigene Etappe **E1b** (vor E2): Sicherung, Streichen, `py_compile`, Tor-Neustart in freier Lücke, `/v1/models` ohne universal. Reihenfolge: erst Clients umstellen (Modell-ID 111/pipe_auto per Brief durch der Maintainer), dann streichen – sonst bricht Auto.
2. **GPU1 im Leerlauf: leer.** Dynamisches Vorhalten erst nach Beobachtungsphase (E9).
3. **Familientabelle (E2b):** Ich lege sie zur Prüfung vor, Entwurf aus dem Code:

| Familie | Varianten (Set → Kontext) | Karten möglich |
|---|---|---|
| such (Qwen4-35B) | such (97K, 3 Slots), such256 (256K, 1 Slot), gross200 (200K, Qwen4 groß) | GPU0, GPU1 (ZWEIT), GPU2 (DRITT) |
| sabi (Sabi Noema) | sabi (97K) | GPU0, 1, 2 |
| sabi15 | sabi15 (97K) | GPU0, 1, 2 |
| coder (Kolibri) | coder (97K) | GPU0, 1, 2 |
| turbo | turbo (97K) | GPU0, 1, 2 |
| heretic / huihui / brilliance / muse / inkling | je 1 Variante (97K), heretic und muse auch GPU2 | je nach Tabelle |
| nemo-ultra | 131K, 261K | GPU2 (RAM min 52) |
| nemo-compact | 131K, 261K | GPU2 (RAM min 40) |
| flash-next (176B) / Strata | 3×96K, 1×262K, Strata 262K | GPU1+2 / alle |
| Medien | ohren, bild, klang, dreid, drama, video | GPU2 (+GPU0 bei Bedarf) |

Offen für die Prüfung: Die 97K/256K-Paare existieren nur bei `such` (+`gross200` als eigenes Modell) und `nemo`; für die meisten Familien gibt es heute keine kleine Variante, Downshifting greift dort also (noch) nicht. Kontextgrenzen je Variante lese ich vor E2b aus den Units/`/props` (Slots × n_ctx) statt zu raten.

## 10. Änderung am Tor am 22.12. (ein Mitentwickler/NemoChonk, Brief `briefe/PROMPT_NEMOCHONK_IDS.md`)

Stand der Datei: such_tor.py 3279 Zeilen, 170 KB (Bestandsaufnahme nannte 3182 Z./164 KB; Sicherung `such_tor.py.bak-20261222-nemo3` ist der Stand vom 21.12. 17:27). Tor läuft (active), `/v1/models` zeigt 6 NemoChonk-IDs.

Neu (vom Brief und im Code bestätigt):
- **Sets `nemo3c` / `nemo3u` („Ernstfall 3×"):** je 3 Instanzen (Ports 8334–8336 / 8337–8339), je eine pro Karte GPU0/GPU1/GPU2; Modell-IDs `nemochonk-compact-3x`, `nemochonk-ultra-3x`; Capacity 3, das Tor verteilt selbst auf die freieste Instanz; `ram_min` 75, `warte` 900, `leerlauf` 600.
- **`_gpu2_raeumen(ziel)`:** leert GPU2 (wartet bis 900 s auf Laufende, stoppt Strata, Medien, Überlauf, 256K, DRITT-Units).
- **RAM-Prüfung in `_wechsel`:** `ram_min` gegen freien RAM + „abgebbaren" Nemo-RAM (70/40 GiB), `drop_caches`, Fehler `zu wenig RAM frei`.
- Bereits am 21.12.: vier Einzelkarten-Varianten `nemo_u131/u261/c131/c261` auf GPU2 (Medien-Set-Regeln), `muse` (+ZWEIT/DRITT/HAUPT_PLAETZE), RAM-Check für Ultra/Compact.

Folgen für den Plan:
1. **Mehr Sonderfälle statt weniger:** zwei weitere Pfade, die ganze Karten räumen (neben Strata/gpu1-Großset). Genau das soll der Planer künftig als normale Anfrage „Set belegt Karten {0,1,2}" behandeln. In die Familientabelle (E2b): `nemochonk-compact/ultra` mit Varianten 131K/261K (1 Karte, GPU2) **und** 3× (3 Instanzen, GPU0+1+2, Capacity 3). Instanz-Verteilung („freieste Instanz") ist ein Planer-Grundbaustein: ein Modell, mehrere Exemplare, Last auf Exemplare mit freien Slots.
2. **Neue Anforderungen an das Karten-Modell:** Set kann Mehrfach-Karten belegen; RAM ist eine zweite Ressource neben VRAM (`ram_min`, Pinning 23–42 GiB je Instanz) und muss im Kapazitätsmodell stehen, nicht als Einzelprüfung in `_wechsel`.
3. **Ladezeiten Nemo** (Brief, gemessen): Einzel 36–57 s (Log: bereit nach 36–57 s), 3× 35–60 s; Umschalten Compact↔Ultra ~1 min. Konstanten im Code: `ladezeit` 300/400/500 – wieder 5–10× über Messwert.
4. **Widerspruch zu Plan Abschnitt 8 (Downshift):** Nemo-Varianten 131K/261K sind gleiches Modell, verschiedener Kontext – passt in die Familienregel; aber die 3×-Variante lädt ALLE Karten und darf nie „nur zum Verkleinern" geladen werden (Regel 3 aus der Korrektur gilt unverändert).
5. **Brief-Aussagen, die das Tor-Verhalten festlegen (Zielverhalten bleibt gleich):** 420 s/900 s Warten, danach 503 „wird noch geladen oder GPU2 ist belegt – in 10 s erneut" → im Zielbild entfällt das 503 „belegt" (Abschnitt 7 Nr. 1); NEMO_AUS-Notaus bleibt (echter Fehlergrund). Anfragen mit Bildern an Nemo werden nicht abgelehnt, nur nicht unterstützt (Brief): Planer-seitig als Modell-Merkmal `bilder=false` in der Tabelle, Entscheidung bei Gateway.
6. **Ablauf:** Das Tor wird parallel von dir/ein Mitentwickler weiterentwickelt. Vor jeder Etappe E1–E6 zuerst `diff` gegen die letzte Sicherung, dann auf dem aktuellen Stand aufsetzen (nie auf einer alten Kopie). Untermodell-Kopien (`such_tor.py.work`) immer frisch aus der laufenden Datei ziehen und nur mit Diff zurückspielen.

## 11. Entscheidung von der Maintainer (2026-12-22): Qwen-Next-Flash alt (GSQ/llama.cpp) fällt komplett weg

Die alten Flash-Next-Versionen (176B über llama.cpp: 3x96K, 1x262K, gsq-2x97k(-mtp), q3xl-1x97k-mtp, q3xl-1x261k) werden nicht mehr genutzt, seit es Strata gibt. Sie werden **ersatzlos aus dem Tor entfernt**, nicht umgebaut. Strata bleibt (eigener Pfad, später als normales Set im Planer).

Betroffen (Stand 22.12., nur Bestand, nichts geändert):
- **Tor:** Set `flash` und `gpu1`-Großset-Pfad, `FLASH_*` (URL 8294, ENV, Q3-Pfade, EXTRA-Strings, `FLASH_SETUPS`, `FLASH_STANDARD`, `FLASH_HALTE_S`, Datei `FLASH_HALTE_AUS`), `_flash_geschuetzt`, `_flash_setup_fuer`, `_flash_env`, `_flash_sicherstellen`/`_1`, Flash-Zweig in `_chat_innen`, `/v1/models`-Einträge (`qwen3.8-flash-next-gsq-2x97k-mtp`, `…-q3xl-1x97k-mtp`, `…-q3xl-1x261k`, 3x96/1x262K-Namen). Rund 100 Fundstellen „flash" in `such_tor.py`.
- **Units:** `flash-next.service`, `flash-tor.service` (beide schon disabled). Weitere Flash-Units vor dem Löschen per `systemctl list-unit-files` prüfen.
- **PropellerA:** `flash_eingang.py`, `flash_tor.py`, `flash_setup.env` (+Sicherungen), PA-/health-Sonderfälle für Flash.
- **Registry/Gateway:** Modell-ID 121/126 und die Q3-/gsq-Namen (Briefe `BRIEF_FLASH_Q3.md`, `BRIEF_STRATA.md`); Gateway muss sie aus Freigaben nehmen (Brief durch der Maintainer).
- **Platten:** GGUFs unter `/models/qwen38-flash-next/` (Q3KXL-256, MTP-Köpfe) bleiben liegen, bis der Maintainer freigibt; erst dann löschen (Rückweg, vgl. Memory `project_flash_q3kxl`).
- **Nicht betroffen:** Strata (`strata`, Port 8320), NemoChonk, Qwen4.

Plan-Folge: neue Etappe **E1c** (nach E1b, vor E2): Flash-Pfade streichen. Zuerst prüfen, ob heute noch jemand die Flash-Namen/IDs anfragt (Log der letzten Tage: Zeilen mit `flash`), dann Sicherung, Streichen, `py_compile`, Neustart in freier Lücke. Erledigt vereinfacht das Tor um geschätzt 400–600 Zeilen und entfernt `gpu1`-Großset-Sonderfälle (`_warten_bis_frei([0,1])`, `FLASH_HALTE`, Schutzlogik) aus dem Planer-Entwurf. In der Familientabelle (E2b) entfällt die Zeile `flash-next`.

## 12. Vorarbeit-Subagenten: Lauf vom 22.12. (01:08–) und Beobachtungen am Tor

Aufbau: Preset `cc-nemo-ultra` (<model-id>, NemoChonk Ultra 131K) neu angelegt (der `starten`-Aufruf kennt es nicht, Start per `clau --spawn -m <model-id>`); `cc-qwen4-200k` (147), `cc-qwen4` (129). Aufträge/Ergebnisse in `vorarbeit/`. B (E1c Flash + E3 503-Tabelle) und C (Familientabelle E2b) fertig, A (Universal-Ausbau, Nemo) läuft noch.
Nachprüfung der Ergebnisse (Stichproben): B behauptet „0 Flash-Zeilen im Log" – falsch (1975 Zeilen, letzte echte Nutzung 15.12., Rest Debug 20.12.); C: **Port 8326 doppelt belegt (drama-dienst GPU2 und muse-glimmer GPU0)** – bestätigt (such_tor.py:102/137/202/213 und beide Units). Echter Fehler, nicht gelaufen weil nie gleichzeitig; Planer muss Port-Kollision ausschließen.
Beobachtung am Tor: Pendeln `gross200 → such → gross200` binnen 2 min (01:06:34–01:08:46, zwei unnötige Ladungen); die 97K-Sitzung (Registry 129) landete im gross200-Set statt auf einem eigenen Exemplar; veralteter Fehlerstring `Grundzustand such nicht hochgekommen (00:22:56)` steht seit Stunden im Status.
Geschwindigkeit: gross200 liefert im Backend 40 tok/s (eine Sitzung), 32,6 (zwei gleichzeitig); Historie Median 65, P90 93; such-35b (97K) Median 80, P90 92; Nemo Ultra 57 tok/s (wie im Brief). Hinweise: GPU0/GPU2 laufen im Leistungs-Limit 240 W (sw_power_cap aktiv, 1500 statt 2100 MHz), Agenten-Anfragen haben im Mittel ~60K Kontext, gross200 nutzt q5_0-KV, `--spec-type none` (keine Beschleunigung), llama-server 140 % CPU. Ursache nicht isoliert – Benchmark in ruhigem Zeitfenster nötig (kurz/lang, q5_0/q8_0, ohne Zweitsitzung).

### Benchmark gross200 (qwen4-200k, GPU0, direkt Port 8322, 22.12. 01:25, WebUI seit 52 min ruhig, Auftrag A lief parallel auf GPU2)
| Fall | Prompt-Token | Generierung |
|---|---|---|
| kurz, 1 Sitzung | 45 | 103,3 tok/s |
| kurz, 1 Sitzung (2.) | 33 | 103,9 tok/s |
| lang | 21 026 | 81,8 tok/s |
| lang | 30 247 (+20 510 Cache = ~50K Kontext) | 62,1 tok/s |
| kurz, 2 Sitzungen gleichzeitig | 35 / 48 | 86,1 / 87,5 tok/s (zusammen ~174) |
Prompt-Verarbeitung (Prefill): ~2450–2650 tok/s bei langem Prompt.
Schluss: Das Backend ist nicht langsam; **Decodiergeschwindigkeit fällt mit dem Kontext** (104 → 82 → 62 tok/s bei 0 / 20K / 50K). Die Subagenten arbeiten im Mittel mit ~60K Kontext und teilweise zwei Sitzungen → 30–40 tok/s. Offen: Einfluss q5_0-KV gegenüber q8_0 und von `--spec-type none` (würde Neustart der Unit mit anderen Flags brauchen – nicht getan).

## 13. Vormittag 22.12. (10:40–12:40): E0 live, nemoe 131K, Strata-Vorrang, Karten-Index, Stream-Abbruch

### Erledigt und geprüft
- **E0 Schatten-Hook live** (`planer_schatten.py`, Log `planer_schatten.log`, Notaus `PLANER_AUS`), 4 Zeilen in `chat()`. Planer 23/23 Tests grün. Header von der Maintainer bestätigt: `X-User`, `X-Tor-Prio`, `X-Tor-Max-Wait`, `X-Tor-Request-Id`. Max-Notizen: vergessen (der Maintainer).
- **nemoe (ein Mitentwickler, `nemochonk-eigen-uncensored`) auf 131072 Tokens, KV q8_0** (`-c 131072 -ctk q8_0 -ctv q8_0`), Unit-Sicherung `.bak-20261222-32k`, Tor-Meta angepasst. Test ok, GPU1 18,3 / GPU2 18,9 GB. Änderungsanweisung für Backend-API/Gateway an der Maintainer gegeben (Kontext 131072, Kapazität 1, max_tokens ≥ 2000, Timeout ≥ 300 s, Vision ja).
- **Strata hat Vorrang vor nemoe** (der Maintainer: „das unzensierte führen wir noch über Strata aus“): `_strata_bereit` zählt nemoe nicht mehr als Medien-Belegung, wartet bis die nemoe-Antwort durch ist (≤ 300 s) und entlädt es dann; `_nemoe_gpu1_nehmen` lehnt ab, wenn Strata an ist. Gegentest 12:21: nemoe entladen → Strata lädt.
- **Karten-Index-Fehler (alt, echt):** `nvidia-smi -i 0/1/2` zählt FASTEST_FIRST (81=0, C1=1, 01=2), die Units zählen CUDA/PCI (01=0, 81=1, C1=2). `_gpu_mib()`/`_gpu2_frei_mib()` fragten seit je die falsche Karte → `_warten_bis_frei` prüfte nichts. Jetzt über PCI-Bus-ID (`_GPU_BUS`).
- **Start-Übernahme:** GPU0-Set wird nur übernommen, wenn GPU0 wirklich belegt ist; fremdes 27B (pa-karte1) wird für den Grundzustand gestoppt. Vorher hing `_grund_beim_start` ewig in `_freigeben_unlocked` (wartet auf 8291, das nicht läuft).
- **Tante-Wächter:** `_tante_beobachter` startet pa-karte2 nach, wenn GPU1 leer, Tante aus und niemand sonst die Karte will (nach nemoe/Strata blieb GPU1 sonst leer).
- **TimeoutStopSec=45** für such-tor (Drop-In `timeout.conf`); 10 s reichten nicht, wenn das Tor beim Stop gerade `sysctl compact_memory` ausführte → SIGKILL mitten im Räumen.
- **Stream-Abbruch sichtbar (Registry, der Maintainer):** `_protokolliert.umhuellt` fängt `RemoteProtocolError/ReadError/ReadTimeout/ConnectError` → Log `FEHLER: Stream … abgerissen`, SSE-Chunk mit `error` (`code: tor_stream_aborted`) + `[DONE]`, Strom-Status 499, `_power_ende` nur einmal. Nicht-Stream: Tor liefert bei Abbruch jetzt ein lesbares Fehlerobjekt statt eines leeren SSE-Rahmens (Registry muss es als Fehler erkennen – Brief durch der Maintainer).
- **Zähler-Lecks:** `_strata_senden.weiter` und `_gross_senden.weiter` geben nur einmal frei (doppeltes `aclose()` sonst: Strata lief mit `laufend=1` weiter, gross200 hätte 2 Plätze bekommen). Nach Test: laufend 0, strata.laufend 0.

### Ursache der leeren Antworten bei Agent-Client/144 (Registry bestätigt)
Die sechs Tor-Neustarts 12:09–12:20 (ich, beim Prüfen der obigen Fixes) rissen laufende Streams ab; Registry zeigte das als sauberes Ende. **Kein Denk-Budget-Problem in diesem Fall**: Strata begrenzt das Denken selbst (`answer_room`: max_tokens 32000 → Denk-Budget 24000, Reserve ≥ 512). Das Tor setzt für Strata kein `reasoning_budget_tokens` (nur Qwen4 über `schleifenschutz`, 8192). Offen bleibt: Strata-Anfragen mit kleinem `max_tokens` (< 1024) bekommen keine Reserve – Tor könnte `max_tokens` für Strata auf ≥ 2048 anheben (Vorschlag, noch nicht getan).

### Strata-Ladezeit heute: 12 min, dann Abbruch
12:21:45 Start → 12:34:12 „nicht hochgekommen“ (720-s-Frist). Engine las Gewichte, RAM-Druck (`some avg60 ≈ 30 %`), 68 GB Peak; nach der Frist stoppte das Tor. Der zweite Versuch lief nicht, weil `_gestorben` beim Stoppen schon „tot“ meldete. **Etappe E1d:** Frist an reale Ladezeit koppeln (Median 49 s warm, kalt > 10 min), Fortschritt aus dem Strata-Log („still starting (N s)“, „reading weights“) statt starrer Frist; kein zweiter Versuch nach eigenem Stopp.

### Regeln für mich (aus dem Vorfall)
- **Kein `systemctl restart such-tor`, solange eine Anfrage läuft oder wartet** – auch nicht „kurz“. Künftig: `/status` prüfen, dann Wartefenster; laufende Streams zählen (`laufend`, `strata.laufend`, `zweit_wartend`, `k3`, `g256`). Neustarts bündeln: alle Änderungen erst sammeln, dann ein Neustart.
- Vor jedem Neustart der Maintainer/Registry Bescheid geben (Tor-Neustarts sind für Gateway sichtbar).

### Neue Etappen im Plan
- **E1d** Strata-Ladefrist dynamisch (s. o.).
- **E3b** Stream-Abbruch: erledigt im Tor (Fehler-Chunk + [DONE]); Registry Retry bleibt des Maintainers Brief.
- **E5c** Strata/nemoe/256K/Tante in den Schatten-Planer aufnehmen (bisher nur GPU0); `tabellen.py`: nemoe (GPU1+2, 131K, 1 Slot, Vision, ~40 s), muse, Port 8326-Kollision.
- **E8b** `usage.timings` + `X-Tor-Stream-Aborted` (optional) für Registry.

## 14. Abschluss Corpus (22.12. 14:45): Subagenten beendet, Planer/Tabellen/Schatten fertiggestellt

### Subagenten
Alle fünf beendet (`clau --spawn-stop`): vorarbeit-a-nemo (9a643dd4), vorarbeit-b-200k (c153dcd3), vorarbeit-c-97k (80081d86), planer-kern-200k (f5f7e39f), planer-sim-97k (a947d17b). Ergebnisse in `vorarbeit/ERGEBNIS_{A,B,C}_*.md`, Planer in `planer/`.

### Ergebnis A (Universal) ausgewertet – Zahlen für E1b
- Tor: 65 Zeilen/79 Treffer. Löschbar: `_universal*`, `_univ_kolibri/_waehlen/_schlange`, `UNIVERSAL_*`, `/v1/models`-Eintrag + Spezialfall, Dispatch-Zweig, `zustand["universal*"]`. **Nicht einfach löschen:** `_slots_univ`, `_univ_frei`, `_univ_vergeben`, `_univ_vor` werden vom normalen `_zweit_wahl` (Karte-2-Überlauf) benutzt → dort ersetzen (E1b braucht einen kleinen Umbau von `_zweit_wahl`, nicht nur Streichen).
- Clients: `pipe_auto.py` (`universal_an` Default False, Team-Option `e` → `<model-id>`, Prompt-Texte); `Agent-Client` (`clau.sh` Start-Fallback `<model-id>`, Menü 9, Telegram-Concierge, `rollen.py` Nanobot 222, `front_instanz.py`, `clau.sh:315` Kontext 96000, Tests). PropellerA: keine aktive Quelle. Ersatz-Vorschlag A: Agent-Client-Start/Nanobot → `<model-id>`, lang → `<model-id>`, Code → `<model-id>`; pipe_auto Team e → konkrete ID live bestätigen (`<model-id>` vs `<model-id>`).
- Nutzung: 2355 Zuteilungen gesamt, seit 10.12. nur 60 (10.12.: 27, 11.12.: 14, 15.12.: 3, 16.12.: 11, 17.12.: 2, 20.12.: 3; 21./22.12.: 0), fast alles Ziel `brilliance`. Modell-ID live 222 (111 historisch). Reihenfolge bleibt: der Maintainer stellt Clients um (Brief), dann E1b.

### Planer-Corpus fertig (E0/E2b/E5c)
- `planer/tabellen.py`: **nemoe** (GPU1+2, 131K, 1 Slot, Vision, 40 s, RAM 30) und **g256** (GPU2, 267K, Familie such) ergänzt; Strata RAM 80 GiB, Kalt-Ladezeit-Hinweis. `DRITT_PORTS`/`ZWEIT_PORTS`/`EXEMPLAR_PORTS` als eigene Tabelle: Port-Kollisionen 8320 (Strata↔dritt-heretic), 8322 (gross200↔dritt-turbo), 8326 (muse↔drama). Regel für E5: Exemplar auf GPU2 mit Port p nicht starten, solange ein anderes Set mit Port p auf einer anderen Karte liegt (Heute macht das `_modell_fuer_url`/`_strata["an"]`).
- `planer/planer.py`: Mehrkarten-Instanz (Strata/nemoe) lädt nur, wenn alle ihre Karten frei oder selbst belegt; nie halb umladen. Teure Sets (≥30 s) nur auf freie/idle Karten. Geladenes volles Set oder nicht ladbare passende Anfrage → **warten statt Fehler**. 23/23 Tests grün (`PYTHONPATH=. python3 -m unittest planer.sim_test`); Test 9 erlaubt jetzt g256 als grosse Variante.
- `planer_schatten.py` + Hook `_schatten_zustand()` im Tor: Zustand jetzt alle 3 Karten (GPU0-Set, ZWEIT/Tante, Strata/nemoe/DRITT/Medien/g256 auf GPU2), RAM frei, Modellnamen wie im Tor aufgelöst (Nemo-IDs, strata, sabi15, coder, muse …), Kontext = Zeichen/3 + max_tokens, Bilder-Flag, `x-agent-tool` als Nutzer-Ersatz. Log-Zeile enthält `karten`, `plan_karten`, `warte_s`. Trockentests: nemo_u131 senden, strata/nemoe warten bei belegter GPU1, such256 umladen. Tor 14:43 in freier Lücke neu gestartet, erste echte Zeile korrekt (`such senden`).
- Sicherungen: `such_tor.py.bak-20261222-e5c`, `planer/{planer,tabellen}.py.bak-20261222`, `planer_schatten.py.bak-20261222`.

### Beobachtung Strata-Ladezeit (E1d bestätigt)
12:42 Start → 12:55 Abbruch nach 720 s; zweiter Versuch 12:55 → **13:06 bereit nach 646 s** (kalt, RAM-Druck). Die feste 720-s-Frist ist zu knapp; Strata braucht kalt 10–11 min. E1d: Frist ≥ 900 s oder Fortschritt aus dem Engine-Log; kein Abbruch, solange „still starting“ fortschreitet.

### Nächste Schritte (Reihenfolge)
1. E1d Strata-Ladefrist (ich, kleiner Eingriff, Neustart in freier Lücke).
2. Schatten-Log ≥ 24 h sammeln und mit dem echten Tor-Verlauf vergleichen (`planer_schatten.log` vs. `such_tor.log`), Abweichungen als Kern-Lückenliste.
3. E1b Universal streichen, sobald der Maintainer die Clients umgestellt hat (Zahlen oben).
4. E1c Flash streichen (Log-Nutzung prüfen), dann E2/E3.

## 15. Stillstand 22.12. abends: leerer CUDA-Kontext von PropellerA auf GPU2

**Befund:** PropellerA (PID 3373) hielt nach einem Medien-Lauf einen leeren CUDA-Kontext (2,1 GB) auf GPU2. Torch gibt ihn beim Entladen nicht frei. Das Tor sah GPU2 nie unter 1500 MiB und lud deshalb nemoe, nemo_u261, nemo_c261 und drama nicht (ca. 20:58 bis 22:00, 503 nach 420 s).
**Behoben:** `systemctl restart propellerA` (nichts lief). Danach war GPU2 frei, nemoe lud sofort. Am Tor wurde nur die Meldung geändert: bei einem fremden Halter gibt es eine WARNUNG mit PID und Name, und das Tor wartet ruhig.
**Für die Neuentwicklung (Planer):**
- Das Tor muss "Karte frei" nach der Größe des Sets entscheiden (benötigt MiB gegen freie MiB), nicht nach einer festen Schwelle von 1500 MiB. Einen Fremdkontext darf es nur tolerieren, wenn das Set daneben passt (nemoe/nemo ~18,9 GB passt auf 20 GB nicht neben 2,1 GB).
- Medien (PA) gehören als Set in den Planer: nach jedem PA-Medien-Entladen auf einer Karte prüft der Planer, ob dort ein Restkontext bleibt. Bleibt einer und wartet eine Anfrage, die die ganze Karte braucht, löst der Planer einen PA-Neustart aus (nur wenn PA keine Anfrage hat, mit Abklingzeit). Das ist der einzige Weg, den Kontext freizugeben.
- Wartende Anfragen werden nach so einem Ereignis aktiv neu angestoßen, nicht erst durch den nächsten Zugriff.
- Die Wartezeit im 503-Fall nennt den Halter (PID, Dienst) in der Fehlermeldung.

## 16. 23.12.: Verwaistes Set, Laden nie abbrechen, Vertonung auf zwei Karten
- **Verwaistes Set (06:07-15:37):** Ein Abbruch (Client weg/Frist) mitten im Laden von `nemo_c261` liess die Unit laufen, das Tor buchte sie nie, hielt GPU2 fuer "fremd belegt", alle GPU2-Sets hingen neun Stunden. **Fix:** `_g2_sicherstellen` startet `_g2_wechsel` als eigene Aufgabe (`_g2_tasks`, `asyncio.shield`); sie laeuft zu Ende, auch wenn der Aufrufer geht. **Fuer die Neuentwicklung:** Laden/Entladen sind Planer-Aktionen, die nie von Clients abgebrochen werden; der Planer gleicht den Ist-Zustand (laufende Units) mit seiner Buchung ab und uebernimmt oder stoppt Verwaiste.
- **Vertonung (Drama 3):** Ein Dienst verarbeitet immer einen Auftrag (`_lock`), ganze WAV pro Anfrage. **Zwei Exemplare:** `drama` (GPU2, :8326) und `drama0` (GPU0, :8346, Motor :8345, Unit `drama-dienst0`). `_drama_karte()` verteilt: freies Exemplar bevorzugt, sonst das zweite auf der anderen Karte, wenn dort nichts laeuft/wartet. Test: zwei parallele Auftraege 27 s und 55 s (inkl. Laden). **Planer:** Exemplare gehoeren in die Tabelle (`exemplare_max=2`, je Karte), die Wahl ist dieselbe Lastverteilung wie bei Chat-Sets.

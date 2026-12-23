# Ergebnis A: Bestandsaufnahme für das Entfernen von `universal` / `universal-96k`

Stand: 2026-12-22. Reine Bestandsaufnahme, keine Entfernung und keine Client-Änderung. `such_tor.py` war bereits vorher uncommittet verändert (`M such_tor.py`); diese Änderung wurde nicht angefasst. Geprüft: 3279 Zeilen in `such_tor.py`, 25875 Zeilen in `such_tor.log`.

## 1. `such_tor.py`: alle Universal-Fundstellen

Case-insensitiv für `universal|univ_|UNIVERSAL_`: 65 Zeilen mit 79 Treffern. Die folgende Liste enthält alle diese Zeilen; globale Kommentare/Konfiguration sind als `GLOBAL` gekennzeichnet.

### Globale Kommentare, Konstanten und Zustand

| Zeile | Zweck |
|---|---|
| `such_tor.py:518` | Kommentar: Reihenfolge der normalen Zweit-Karten-Warteschlange gegen `Universal-96k` nach Ankunftszeit. |
| `such_tor.py:2301` | Kommentar zu `X-Tor-Modell` und `X-Tor-Slot` bei Universal; die gemeinsame Funktion `_tor_kopf` steht bei 2336–2341. |
| `such_tor.py:2956–2958` | Kommentar zum Universal-Verhalten und Nennung der Modell-ID `111`. |
| `such_tor.py:2960` | `UNIVERSAL_MIN_CTX`, Umgebungsvariable `TOR_UNIVERSAL_MIN_CTX`, Default `96000`. |
| `such_tor.py:2961` | `UNIVERSAL_WARTE_S`, Umgebungsvariable `TOR_UNIVERSAL_WARTE_S`, Default `900`. |
| `such_tor.py:2962` | `_univ_vergeben = {}` für Reservierungen und Race-Schutz. |
| `such_tor.py:2963` | `UNIVERSAL_LEER_S`, Umgebungsvariable `TOR_UNIVERSAL_LEER_S`, Default `30`. |
| `such_tor.py:2964` | `UNIVERSAL_KOLIBRI`, Umgebungsvariable `TOR_UNIVERSAL_KOLIBRI`, Default `"1"`. |
| `such_tor.py:2965` | `_univ_kolibri_ts = 0.0` für die Kolibri-Notstart-Sperre. |
| `such_tor.py:3022` | `_univ_schlange: list = []`, FIFO-Warteschlange für Universal-Tickets. |

### Funktionen mit Universal-Treffern

| Funktion / Zeilen | Fundstellen und Zweck |
|---|---|
| `_univ_vor` (`such_tor.py:530–532`) | 530–532: prüft, ob eine ältere Universal-Anfrage wartet und die aktuelle nicht priorisierte Anfrage für `coder`, `turbo`, `sabi` oder `sabi15` zurückstellen soll. |
| `_zweit_wahl` (`such_tor.py:535–573`) | 551: ruft `_univ_vor(t, s)` auf und verwendet `spaeter` für die GPU0-/Karte-2-Auswahl. 562: verwendet `_slots_univ(z["url"])` und `_univ_frei("zweit:" + s, ...)` zur Reservierung eines freien Karte-2-Slots. 563: schreibt `_univ_vergeben["k2"]`. |
| `_universal_engine_liste` (`such_tor.py:1958–1991`) | 1958–1959: erstellt die Liste geladener Chat-Modelle mit `context_tokens >= UNIVERSAL_MIN_CTX`. 1989: Filter auf geladene Engine und ausreichenden Kontext. Kandidaten aus GPU0, Karte 3, Karte 2, Brilliance, Strata und GPU2-256K. |
| `models` (`such_tor.py:1994–2100`) | 2070–2072: fügt `/v1/models` den Eintrag `{"id": "universal-96k", ... "meta": {"set": "universal", "n_ctx_slot": 96000, "slots": "geteilt", ...}}` hinzu; 2072 enthält den Hinweis mit `universell` und Registry `222`. 2094–2095: Spezialfall `universal-96k`; `meta.engine` wird mit `_universal_engine_liste()` gefüllt. Der `else`-Zweig 2096–2099 liefert Engine-Metadaten für andere Modelle und muss bleiben. |
| `_chat_innen` (`such_tor.py:2703–2882`) | 2749–2750: leitet jeden Modellnamen, der `universal` enthält, an `_universal(body, hdr)` weiter. |
| `_universal_ziele` (`such_tor.py:2980–2996`) | Baut mögliche Ziele aus aktivem GPU0, `27b` auf `:8291`, `_k3`, `_k2` und Brilliance; schließt Flash in relevanten Zweigen aus. |
| `_universal_direkt` (`such_tor.py:2999–3010`) | Streamt direkt an `base + "/v1/chat/completions"` und wendet `_tor_kopf` an. |
| `_univ_kolibri` (`such_tor.py:3013–3017`) | Ruft `_wechsel("coder", prio=False)` auf und loggt Fehler. |
| `_univ_frei` (`such_tor.py:3025–3034`) | Berechnet freie Slots abzüglich Reservierungen. Verwendet `_gpu0_belegt` für `ZWEIT_HAUPT`-Ziele und `_univ_vergeben` für andere Ziele. Wird auch von `_zweit_wahl` aufgerufen. |
| `_univ_waehlen` (`such_tor.py:3037–3066`) | Prüft Ziele, Kontext, freie Slots und Priorität der Zweit-Karten-Warteschlange. Startet optional Kolibri bei leerer GPU0. Reserviert über `_zweit_vergeben` oder `_univ_vergeben`. |
| `_universal_senden` (`such_tor.py:3069–3084`) | Wendet `schleifenschutz`, Effort-Behandlung und Thinking-Budget an. Leitet über `_zweit_senden`, `_k3_senden`, `_universal_direkt` oder `_chat_verlauf` weiter. |
| `_universal` (`such_tor.py:3087–3114`) | Eigene FIFO-Schleife, wartet bis `UNIVERSAL_WARTE_S`, loggt `Universal-96k -> ...`, aktualisiert `zustand["universal"]` und `zustand["universal_wartend"]`, wiederholt Verbindungsfehler und liefert schließlich 503. Der finale Fehlertext beginnt mit `universal-96k: kein geladenes Modell mit >=96K Kontext und freiem Slot (es wird nie umgeladen) - bitte erneut versuchen`. |

### Universal-only-Löschkandidaten

Nach dem Entfernen aller Clients und nach Anpassung der gemeinsamen Hooks sind dies die eigenständigen Universal-Bausteine:

- `_universal_engine_liste` (`such_tor.py:1958–1991`)
- `_universal_ziele` (`such_tor.py:2980–2996`)
- `_universal_direkt` (`such_tor.py:2999–3010`)
- `_univ_kolibri` (`such_tor.py:3013–3017`)
- `_univ_waehlen` (`such_tor.py:3037–3066`)
- `_universal_senden` (`such_tor.py:3069–3084`)
- `_universal` (`such_tor.py:3087–3114`)
- die Universal-Konstanten und `_univ_kolibri_ts` (`such_tor.py:2960–2965`)
- `_univ_schlange` (`such_tor.py:3022`)
- der `/v1/models`-Eintrag (`such_tor.py:2070–2072`) und der Spezialfall in `models` (`such_tor.py:2094–2095`)
- der Dispatch-Zweig in `_chat_innen` (`such_tor.py:2749–2750`)
- die Universal-Zustandsschlüssel `zustand["universal"]` und `zustand["universal_wartend"]` (`such_tor.py:3090, 3099, 3101, 3113`)

### Gemeinsame Funktionen und Hooks, die nicht einfach gelöscht werden dürfen

Diese Funktionen haben trotz ihres Namens oder ihrer Universal-Verwendung auch normale Routing-Pfade:

- `_slots_univ` (`such_tor.py:2968–2977`): fragt `/slots` ab und liefert freie Slots, Slotzahl und kleinsten `n_ctx`; wird bei `561` und `3042` verwendet. Nach dem Entfernen von Universal bleibt der Aufruf bei `561` für den normalen Zweit-Karten-Pfad relevant.
- `_univ_frei` (`such_tor.py:3025–3034`): wird bei `562` und `3048` aufgerufen. Der Aufruf bei `562` gehört zum normalen `_zweit_wahl`-Pfad und muss angepasst werden, nicht einfach gelöscht.
- `_univ_vergeben` (`such_tor.py:2962`): wird bei `563`, `3031–3032` und `3065` verwendet; der normale `_zweit_wahl`-Pfad schreibt ebenfalls in `_univ_vergeben["k2"]`.
- `_univ_vor` (`such_tor.py:530–532`): wird bei `551` verwendet und hängt von `_univ_schlange` ab. Der normale `_zweit_wahl`-Pfad muss ohne Universal-Warteschlange weiter funktionieren.
- `_slots_frei` (`such_tor.py:370–379`): wird vom normalen `_zweit_wahl` verwendet; Aufruf bei `548`.
- `_zweit_vergeben` (`such_tor.py:238`) und `_gpu0_belegt` (`such_tor.py:506–513`): werden vom normalen Overflow-Pfad und Universal verwendet; Aufruf bei `554` und `3028`; Schreibzugriffe unter anderem `555` und `3063`.
- `_zweit_wahl` (`such_tor.py:535–573`): wird bei `2871` aufgerufen.
- `_zweit_senden` (`such_tor.py:576–585`): wird bei `2822`, `2872` und `3077` verwendet.
- `_k3_senden` (`such_tor.py:1433–1441`): wird bei `2826`, `2854` und `3079` verwendet.
- `_chat_verlauf` (`such_tor.py:2381` ff.): wird unter anderem bei `585`, `1441`, `2817`, `2879` und `3084` verwendet.
- `_tor_kopf` (`such_tor.py:2336–2341`): wird bei `1561`, `1704`, `2378`, `2441` und `3009` verwendet.
- `_denkbudget` (`such_tor.py:2541`): wird bei `2801`, `3077`, `3079` und `3084` verwendet.
- `_effort_angleichen` (`such_tor.py:2563`): wird bei `2714`, `2760`, `2762`, `3077–3081` und `3120` verwendet.
- `_effort_qwen4` (`such_tor.py:2590`): wird bei `2744`, `2792` und `3075` verwendet.
- `schleifenschutz`: Import bei `such_tor.py:42`, Anwendung bei `2746` und `3071`.
- `_wechsel` (`such_tor.py:838` ff.): wird bei `962`, `972`, `989` und `3015` verwendet.
- `_modell_fuer_url` (`such_tor.py:2326–2333`): wird bei `2378`, `2441` und `3010` verwendet.

Wichtig: `_zweit_wahl` ruft `_univ_vor`, `_slots_univ`, `_univ_frei` und `_univ_vergeben` für die normale Karte-2-Auswahl. Ein vollständiges Löschen dieser Hooks ohne Ersatz würde den normalen Overflow-Pfad verändern.

## 2. Clients und Fundstellen

### Aktive Client-Codepfade

#### `/models/propeller-labs/pipe_auto.py`

- `:357–358`: `universal_an: bool = Field(default=False, ...)` und `universal_modell: str = Field(default="universal-96k")`. Der Schalter ist im aktiven Default **False**.
- `:684–685`: bei `weg == "tj"`, ohne Bild und mit `universal_an` sowie Schwierigkeit 1/2 wird `return None, ""` zurückgegeben; Kommentar: Universal sucht selbst einen freien Platz.
- `:3686`: Prompttext `Brilliance plant, Universal programmiert ...`.
- `:3734`: `if re.search(r"universal|\b222\b", t):` mappt eine Universal-/222-Auswahl auf Team-Option `e`.
- `:3744`: Prompt-Mapping `"e": "Brilliance plant, Universal programmiert"`.
- `:3761`: `plan["agent_modell"] = {"b": self.valves.Agent-Client, "d": "<model-id>" + CLOUD["condor"]["id"], "e": "<model-id>"}.get(team, self.valves.Agent-Client)`; dies ist eine zusätzliche aktive `222`-Referenz.
- `:6004–6006`: bei `universal_an`, Schwierigkeit 1/2 und weiteren Bedingungen wird `mdl = self.valves.universal_modell` gesetzt und ein Statustext ausgegeben.

Relevante vorhandene Defaults zur späteren Vorschlagsprüfung:

- `:331` `schnell = "qwen4-35b-a3b"`
- `:332` `standard = "qwen4-35b-a3b"`
- `:333` `schwer = "qwen3.8-flash-next-strata"`
- `:334` `coder = "qwen3.8-27b-qwopus-coder"`
- `:362` `gigant_modell = "qwen4-35b-a3b-256k"`
- `:370` `rw_agent_modell = "<model-id>"`
- `:371` `Agent-Client = "<model-id>"`
- `:397` `Agent-Client = "<model-id>"`
- `:401` `excel_helfer_modell = "<model-id>"`

#### `~/Agent-Client/`

- `rollen.py:51`: Agent-Anzeige `(Anbieter-Start, sonst <model-id>)`.
- `rollen.py:54`: Nanobot-Standard `"modell": "222"`.
- `rollen.py:7–10,81–87`: Vorrang von Umgebung, Ordner-/Sitzungskonfiguration und `rollen.json`; der tatsächliche Laufzeit-Default kann daher durch andere Konfiguration überschrieben sein. Der Kommentar bei `:49` bezeichnet `STANDARD` als Anzeige, die Programme haben dieselben Standards.
- `front_instanz.py:357–360`: `bot_modell()` verwendet `CLAU_FRONT_MODELL > rollen.json (nanobot) > 222`.
- `front_instanz.py:615–617`: `modelPresets.qq.model` verwendet denselben Fallback auf `222`; Kommentar bezeichnet 222 als Universal. `:620` setzt `context_window_tokens: 94000`.
- `clau.sh:315`: `REG_CONTEXT_WINDOWS["222"]="96000"`.
- `clau.sh:486`: Default-Timeout für 222 `1800000` ms; `:516`: Maximum `3600000`.
- `clau.sh:1076` und `:1442`: `CLAU_TG_BRAIN_MODEL` beziehungsweise Concierge-Modell mit Fallback `222`; `:1428` kommentiert 222 als Universal.
- `clau.sh:4022,4056`: Modellmenü und Auswahl `9` = `<model-id>`; `c` = `<model-id>` (Sabi).
- `clau.sh:4153–4155`: Startmodell-Fallback `CLAU_MODEL="<model-id>"`.
- Weitere `clau.sh`-Referenzen: `:4541` (Menü-Hilfe), `:4634` (Concierge-Beispiel), `:4712` (Modell-Hilfe), `:4824` (Auswahl `9` = `<model-id>`), `:4832` (Fehlerhilfe), `:5042` (`REG_PRESETS` mit `"9"="222"`), `:5051` (ID `222` aus Liste ausgenommen), `:5127` (Menüeintrag Universal), `:9375`, `:9384`, `:9414` (Telegram-Concierge-Menü und Fallback `222`).
- `README.md:32,296,1259,1273`: Dokumentation zu `<model-id>` beziehungsweise `CLAU_TG_BRAIN_MODEL="222"`.
- `tests/test_rollen.py:150`, `tests/test_front.py:93`, `tests/test_projekte_prompt.py:108`: Tests erwarten Modell `222` in Konfiguration/Prompts. Viele andere `111`/`222`-Treffer in Tests sind Telegram-IDs, Tokens oder numerische False-Positive.
- `clau_webui.py:184` (`color:#222`), `vendor/nano/NOTICE-README.md:231`, `tracker/berichte/randfaelle-2026-12-07.md:51` und ähnliche Treffer sind False-Positive.
- `clau.sh.bak-*` enthalten weitere alte Universal-/222-Referenzen, sind aber Backups und nicht der aktive Client. Die letzten Scans fanden Treffer in:
  - `clau.sh.bak-20261111-zeitrate`
  - `clau.sh.bak-20261116-maxwait`
  - `clau.sh.bak-20261117-sessmenu`
  - `clau.sh.bak-20261117-startinfo`
  - `clau.sh.bak-20261117-tmuxinfo`
  - `clau.sh.bak-20261118-browser`
  - `clau.sh.bak-20261120-subagenten`
- Ein Scan über `Agent-Client` JSON-Dateien ohne `vendor`/`tests` lieferte keine Treffer.

`~/.config/clau/rollen.json` wurde erneut gelesen. Die Datei enthält nur einen `subagent`-Block mit Presets; es gibt keine `agent`- oder `nanobot`-Schlüssel und damit keine explizite Überschreibung des `222`-Fallbacks in dieser Datei. Vorhandene Presets verwenden unter anderem `<model-id>`, `<model-id>`, `<model-id>`, `sonnet`, `haiku`, `<model-id>`, `<model-id>`, `<model-id>`, `<model-id>`, `<model-id>` und `<model-id>`.

Für die Ersatzvorschläge sind insbesondere diese vorhandenen Zuordnungen belegt:

- `Agent-Client/clau.sh:317–319`: `141` = Sabi Noema 27B, `129` = Qwen4 35B-A3B lokal 97K, `142` = Qwen4 35B-A3B 256K.
- `Agent-Client/README.md:298–299`: `<model-id>` = Qwen4 35B-A3B 97K, `<model-id>` = Qwen4 35B-A3B 256K.
- `Agent-Client/README.md:480,495–502`: `<model-id>` als Standard für lokale/pi-/Team-Modelle. Achtung: Der Text bei `495–497` enthält intern einen Widerspruch (`<model-id>` einmal als Qwen4 35B-A3B, einmal als Flash-Next 176B); für die ID-Zuordnung sind `clau.sh:317–319` und die Presets klarer.
- `~/.config/clau/rollen.json:26–31`: Preset `cc-141` mit `<model-id>` für Entwicklung.
- `~/.config/clau/rollen.json:108–113`: Preset `cc-qwen4` mit `<model-id>`.
- `~/.config/clau/rollen.json:116–121`: Preset `cc-qwen4-200k` mit `<model-id>`.
- `~/.config/clau/rollen.json:124–129`: Preset `cc-flash144` mit `<model-id>`.
- `~/.config/clau/rollen.json:132–137`: Preset `cc-sabi15` mit `<model-id>`.
- `~/.config/clau/rollen.json:140–145`: Preset `cc-qwen4-261k` mit `<model-id>`.
- `~/.config/clau/rollen.json:148–154`: Preset `cc-nemo-ultra` mit `<model-id>`.

#### `~/PropellerA/`

- Der aktive Quelltext-Scan ohne JSONL/Logs/Backups fand keine echte Universal-Quelle. `render/templates.py:13` (`color: #111`) ist ein CSS-False-Positive; weitere numerische Treffer sind z. B. `PROMPT_WEBDEV_3D.md:116` (`0x222222`) und `PROMPT_BACKEND_KORREKTUR_SJCPU_FRANKENSTEIN.md:90` (Ports `8221–8222`).
- `power-activity.jsonl` ist ein Aktivitätslog, keine Client-Konfiguration. Eine direkte JSON-Aggregation ohne `rg`-Präfix ergab:
  - `4718` Datensätze mit `"model": "universal-96k"`
  - `2361` `request_start`
  - `2357` `request_end`
  - erste/letzte Trefferzeile `142098` / `239003`
  - alle unter `chat/completions`
  - seit `2026-12-10`: `120` Universal-Ereignisdatensätze (Start+Ende) in diesem Protokoll: `2026-12-10` 54, `2026-12-11` 28, `2026-12-15` 6, `2026-12-16` 26, `2026-12-20` 6.
- Zeitbereich der Universal-Ereignisse aus der früheren Aggregation: `1794163037.3999162` bis `1797789204.1590674` (2026-11-08 bis 2026-12-20). Das sind **nicht** die geforderten `such_tor.log`-Zählungen.
  - `x-request-context`: `chat` 4362, `front-verwalter` 182, `t026-nanobot` 100, `test` 20, `Registry` 4, `stress-C3/C4/C5` je 4, `compact`/`abnahme-137`/`abnahmetest`/`univ-1`/`univ-2`/`univ-3`/`univ-4`/`queue-check`/`claude-code` je 2; 17 verschiedene Werte.
- Diese Header sind nur Attributionshinweise und beweisen keine eindeutige Client-Zuordnung. Es gibt keine aktive Universal-Quelle in `PropellerA`.
- Beispiele aus dem früheren Log-Scan: `power-activity.jsonl:142098` und `:142099` sind `request_start`/`request_end` mit `"model": "universal-96k"`, `karte: "gpu0"`; `:142100–142101` folgen weitere Start/End-Paare; `:142160–142161` ebenfalls; `:142318–142319` weitere Paare.
- Ein roher `rg`-Scan über `power-activity.jsonl` mit dem Muster `universal-96k|<model-id>|\b222\b|\b111\b` lieferte überwiegend numerische False-Positive (Dauern, Tokenzahlen usw.), nicht Universal-Nachweise. Für diesen Log ist die direkte JSON-Aggregation maßgeblich.

**Wichtige Fehlerkorrektur:** Die zuletzt ausgeführte Aggregation wurde als `rg -n ... power-activity.jsonl | python3 ...` ausgeführt. `rg -n` stellt jeder JSON-Zeile eine Zeilennummer und einen Doppelpunkt voran; das Python-Skript versuchte daher `json.loads()` auf Strings wie `142098:{...}` und verwarf sie. Die Ausgabe `JSON_UNIVERSAL_EVENTS 0 {}` ist deshalb **kein gültiger Negativbefund**. Die direkte JSON-Aggregation ohne `rg`-Präfix bestätigt die 4718 Ereignisse.

Die frisch geprüften Universal-Stichproben haben die Schlüssel `ts`, `event`, `karte`, `model`, `path`; `request_end` enthält zusätzlich `dauer_s`, `status`, `tokens`. Es gibt in diesen Stichproben keine Header-Felder. Die frühere Header-Aggregation darf daher nicht als Universal-spezifische Client-Zuordnung verwendet werden. `abbruch_berichte.log:115` enthält eine IP mit `.111`, ebenfalls ein False-Positive.

`propellerA.py:548–550` definiert `POWER_LOG_PATH` und die Attribution-Header; `:594–629` liest das Modell aus dem Request-Body und schreibt `request_start`/`request_end`. Das erklärt die Logstruktur, ist aber kein Universal-Client.

### `~/briefe/`

Ein breiter Scan fand 19 `universal`-Vorkommen, 8 `id111`- und 3 `id222`-Vorkommen in 9 Dateien. Der neueste breitere Scan mit numerischen IDs meldete 9 Dateien und 23 Treffer. Es handelt sich überwiegend um Dokumentation:

- `PROMPT_REG_ENGINE_MIDDLEWARE.md:12,20,38,39,62–63`: beschreibt `universal-96k` als ID `222`, Engine-Liste und `X-Tor-Modell`; `:63` sagt `222 (war 111)`. Die zuletzt gelesene Zeile `:60` nennt außerdem `148 (sabi15)` und `147 (gross200)`.
- `BRIEF_FLASH_Q3.md:13–17,32,37`: ursprüngliche Dokumentation mit ID `111`, Backend `http://<host>:8275/v1`, kein Failover und Timeouts >= 20 min.

Diese Dateien sind keine aktiven Client-Codepfade; sie dokumentieren Gateway/Registry-Konfiguration und müssen später mit den gewählten Ersatzmodellen abgestimmt werden. Ein Scan über Nicht-Markdown-Dateien in `~/briefe/` lieferte keine weiteren Treffer.

### `/models/propeller-labs/` – Daten, Backups und False Positives

Der breite Scan über `/models/propeller-labs/` fand zahlreiche `universal`-, `id111`- und `id222`-Vorkommen in 90 Dateien. Darunter sind zahlreiche `pipe_auto.py.v-*`-Backups sowie `auto-statistik/*.json`, `auto-zustand/*.json` und Persona-/Textdateien. Diese Daten und Backups müssen im Bericht von aktiven Clients getrennt werden.

Aktuelle Zustandsinventur:

- Eine frühere gezielte Inventur fand in `auto-statistik` 60 Dateien, 11 Treffer und 10 `universal-96k`-Tokens; in `auto-zustand` 113 Dateien, 2 Treffer und 1 `universal-96k`-Token; in `auto-kosten` 5 Dateien und 0 Treffer.
- Beispiele: `auto-statistik/b7c63af0-57cd-4876-9479-a56640e518dc.json:1`, `auto-zustand/b7c63af0-57cd-4876-9479-a56640e518dc.json:146`.
- `auto-zustand/9ed19f87-99fa-4b98-860b-85699ccf0dcc.json:14` enthält außerdem einen gespeicherten Gesprächstext mit der Universal-Option `e`.
- Ein späterer breiter Scan mit dem Muster `universal|univ_|UNIVERSAL_|<model-id>|\b222\b|\b111\b` meldete `auto-statistik` 11 Dateien/11 Treffer und `auto-zustand` 3 Dateien/4 Treffer (`5af982c4-ea14-4324-a5a1-4c079d7f955d.json` 2, `9ed19f87-99fa-4b98-860b-85699ccf0dcc.json` 1, `b7c63af0-57cd-4876-9479-a56640e518dc.json` 1), `auto-kosten` 0. Dieses Muster enthält auch numerische `111`/`222` und ist daher **nicht** mit den gezielten Universal-Zählungen gleichzusetzen; die Treffer müssen vor der Berichterstattung klassifiziert werden.

Die aktuellen `auto-statistik`-Treffer sind Laufzeitstatistiken, keine aktiven Client-Konfigurationen. Dazu gehören unter anderem:

- `auto-statistik/cc7be371-0340-4830-8e82-ccba52228447.json:1`
- `auto-statistik/c96c78d4-d636-4f2e-94ce-7a5e3efc6ea3.json:1`
- `auto-statistik/24cca1f6-1663-4b30-95e4-22721bcb6a8f.json:1`
- `auto-statistik/47ceab5b-7dcd-4c9d-8d9a-4193a79b8066.json:1`
- `auto-statistik/c9c3dbde-3297-4eb9-b332-efda34c75085.json:1`
- `auto-statistik/71962512-598e-4652-a12a-b62cbf2d96b8.json:1`
- `auto-statistik/b7c63af0-57cd-4876-9479-a56640e518dc.json:1`
- `auto-statistik/a338912c-d994-4450-bc93-19ea153fceb6.json:1`
- `auto-statistik/4b110d77-eebf-43c8-9e47-89b41fd5191c.json:1`
- `auto-statistik/8779cdb6-3730-42b4-8ea6-9463025eb202.json:1`

`auto-statistik/aced9ef6-20ee-46c9-ab2f-ee6195458fe2.json:1` enthält nur einen numerischen `111`-Treffer in Statistikwerten, keinen Universal-Client-Nachweis.

Backups wie `pipe_auto.py.vor-jevcheck`, `pipe_auto.py.vor-cloudcheck` und zahlreiche `pipe_auto.py.v-*` enthalten weitere Referenzen, sind aber nicht der aktive Client. `__pycache__/pipe_auto.cpython-312.pyc` und `tests/fehler.png` liefern binäre Treffer. `matlab-log/aced9ef620ee46c9.log:1995` enthält einen Treffer, ist aber kein aktiver Client-Codepfad; die Zeile enthält `111 Denk-Token`.

`persona_tante_ju.txt:3`, `persona_tante_ju.txt.v2:1`, `persona_tante_ju.txt.v1:1` und `personas/joker.txt:86` enthalten nur sprachliche Verwendungen wie `Universalgelehrte`/`universal human response`, keine Modellclients.


## 3. Nutzung im Log

Die Logzählung betrifft nur erfolgreiche Zuteilungszeilen mit dem exakten Text `Universal-96k ->`, nicht jede eingehende Universal-Anfrage und nicht jede Wartelogzeile.

Ein Python-Lese-Skript über das Log ergab:

- `TOTAL_ALL 2355` Zeilen mit `Universal-96k ->` im gesamten Log.
- `SINCE_2026-12-10 60` Zeilen seit `2026-12-10`.
- Beim letzten `wc`-Aufruf: `25875` Zeilen; die Datei wird weiter geschrieben, daher ist die Zählung eine Momentaufnahme.
- Log-Zeitbereich beim letzten Scan: `2026-10-05` bis `2026-12-22`.

Vollständige Tageszählung seit `2026-12-10`:

| Tag | Anzahl | Ziel-Sets | erste/letzte Trefferzeile |
|---|---:|---|---|
| `2026-12-10` | 27 | `brilliance` 27 | `21655–21682` |
| `2026-12-11` | 14 | `brilliance` 14 | `21683–21696` |
| `2026-12-12` | 0 | – | – |
| `2026-12-13` | 0 | – | – |
| `2026-12-14` | 0 | – | – |
| `2026-12-15` | 3 | `brilliance` 3 | `21769–21806` |
| `2026-12-16` | 11 | `brilliance` 10, `sabi` 1 | `22415–22449` |
| `2026-12-17` | 2 | `such` 1, `brilliance` 1 | `22450–22451` |
| `2026-12-18` | 0 | – | – |
| `2026-12-19` | 0 | – | – |
| `2026-12-20` | 3 | `brilliance` 1, `such256` 1, `sabi` 1 | `23680–24717` |
| `2026-12-21` | 0 | – | – |
| `2026-12-22` | 0 | – | – |

Gesamt seit `2026-12-10`: `brilliance` 56, `sabi` 2, `such` 1, `such256` 1. An den übrigen Tagen seit `2026-12-10` gab es keine Treffer.

Beispiele:

- `such_tor.log:21655`: `2026-12-10 22:10:46 Universal-96k -> brilliance (1/1 Slots frei, 99328 Token/Slot, gewartet 0s, 0 warten dahinter)`
- `such_tor.log:21683`: erster Treffer am `2026-12-11`
- `such_tor.log:21769`: erster Treffer am `2026-12-15`
- `such_tor.log:22415`: `sabi`-Treffer am `2026-12-16`; `22420`: `brilliance`-Treffer am selben Tag
- `such_tor.log:22450`: `such`-Treffer am `2026-12-17`; `22451`: `brilliance`-Treffer am selben Tag
- `such_tor.log:23680`: `brilliance`-Treffer am `2026-12-20`
- `such_tor.log:24404`: `2026-12-20 18:23:34 Universal-96k -> such256 (1/1 Slots frei, 267264 Token/Slot, gewartet 54s, 0 warten dahinter)`
- `such_tor.log:24717`: `2026-12-20 18:53:23 Universal-96k -> sabi (1/1 Slots frei, 99328 Token/Slot, gewartet 0s, 0 warten dahinter)`

## 4. Vorschlag: konkrete Ersatzmodelle (nur Vorschläge, keine Entscheidungen)

Die folgenden Vorschläge sind aus vorhandenen Defaults und dokumentierten Zuordnungen abgeleitet. Sie sind keine Änderungen und keine Live-Bestätigung der Modell-ID-Zuordnung.

### `pipe_auto.py`

- Normale/mittlere Aufgaben ohne Bild: `qwen4-35b-a3b` (bereits `schnell`/`standard` bei `pipe_auto.py:331–332`).
- Lange Kontexte: `qwen4-35b-a3b-256k` (bereits `gigant_modell` bei `pipe_auto.py:362`).
- Code-/Agentenaufgaben: `qwen3.8-27b-qwopus-coder` (bereits `coder` bei `pipe_auto.py:334`).
- Teamoption `e`: konkrete Registry-Schreibweise (`<model-id>` versus direkte `<model-id>`) vor einer Änderung live bestätigen; nicht blind eine neue ID erfinden.

### `Agent-Client`

- Hauptsitzung/Startmodell: `<model-id>` (Qwen4 35B-A3B 97K) als konkreter lokaler Standard; für lange Kontexte `<model-id>` (256K).
- Nanobot/Telegram-Concierge: `<model-id>` für normale Antworten; bei Bedarf `<model-id>` (Sabi) oder `<model-id>` für längere Kontexte.
- Entwicklung/Code: `<model-id>` (Sabi) beziehungsweise vorhandenes Preset `cc-141`; für Qwen4 `cc-qwen4` mit `<model-id>`.
- Alle Menüpunkte, Fallbacks, Timeout-Einträge und Tests, die `222` erwarten, müssen gemeinsam angepasst werden.

### `PropellerA`

- Es gibt keine aktive Universal-Quelle; eine Client-Zuordnung aus dem Aktivitätslog ist zunächst nötig. Die vielen Universal-Einträge sind Logs, keine Konfiguration.

### Offene Punkte / ungesichert

- Modell-ID-Widerspruch `111` versus `222`: `such_tor.py:2956` nennt `111`, `such_tor.py:2070–2072` nennt `222`; `PROMPT_REG_ENGINE_MIDDLEWARE.md:62–63` sagt `222 (war 111)`. Der lokale Registry-Cache wurde früher als Bestätigung für ID `222` = `universal-96k` gewertet; ID `111` bleibt historisch/ältere Dokumentation, sofern keine externe GatewayZuordnung gefunden wird. Es wurde keine externe GatewayAbfrage durchgeführt.
- `pipe_auto.py` verwendet zusätzlich die Schreibweise `<model-id>`, während `Agent-Client` überwiegend `<model-id>` verwendet. Diese Schreibweisen dürfen nicht ohne Prüfung als identisch behandelt werden.
- Die `power-activity.jsonl`-Einträge lassen sich ohne weitere Konfiguration nicht eindeutig einem Client zuordnen.

## Beobachtung

- Während dieser Analyse wurden keine Verbindungshänger, Wartezeiten oder Abbrüche beobachtet; alle Reads und Scans waren erfolgreich.
- Der aktuelle `/status`-Fehler `Grundzustand such nicht hochgekommen (00:22:56)` bleibt als separater Router-Zustand zu vermerken und wurde wegen der Read-only-Regeln nicht behoben.
- Es wurden keine Router-, Unit- oder Client-Änderungen vorgenommen; `such_tor.py` blieb in seinem bereits vorhandenen uncommitteten Zustand.

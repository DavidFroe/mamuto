# Ideen und Erweiterungen

Sammelstelle für alles, was ins neue Tor einfließen soll. Ziel: **möglichst flexibel und universal** –
keine Namen, Ports oder Karten im Code, alles aus einer Konfiguration.

## Architektur
- Konfiguration als Datei (YAML/JSON): Karten (Anzahl, VRAM), Sets (Dienst, Port, Slots, Kontext je Slot, Ladezeit, RAM-Bedarf,
  Karten), Familien (Varianten), Port-Konflikte, Medien-Sets, Leerlaufzeiten.
- Adapter statt Sonderfälle: Start/Stopp (systemd, Docker, Prozess), Health-Check, Protokoll (OpenAI-Chat, Audio, Bild, Embeddings),
  Zähler für laufende Aufträge je Slot.
- Reiner Entscheidungskern ohne Zeit, Netz und GPU; Zeit und Zustand werden übergeben (testbar, simulierbar).
- Schattenbetrieb: Planer läuft neben dem bestehenden Tor und protokolliert nur, was er entschieden hätte.

## Anfragen und Warteschlange
- Jede Anfrage wird angenommen, eingereiht und offen gehalten; 503/429 nur bei echter Überlast, mit `Retry-After`.
- Header: `X-User`, `X-Tor-Prio` (0 = VIP, 1–9, Standard 5), `X-Tor-Max-Wait`, `X-Tor-Request-Id`; Antwort `X-Tor-Queue-Position`, `X-Tor-Queue-Eta`; `GET /queue`.
- Fairness je Nutzer (virtuelle Zeit, Gewicht 10 − prio), Bündelung gleicher Modelle (max. 8 / 60 s).
- Wartefrist richtet sich nach der Restlaufzeit des Halters, nicht nach einer festen Zahl.

## Platzierung
- Familien mit Varianten: geladene passende Variante zuerst (auch größer); nie nur zum Verkleinern umladen; sonst kleinste passende.
- Mehrkarten-Sets laden nur bei allen freien Karten, nie halb umladen.
- „Karte frei“ nach Größe des Sets (benötigt gegen frei MiB), nicht nach fester Schwelle.
- Mehrere Exemplare desselben Dienstes auf verschiedenen Karten, Lastverteilung nach laufenden + wartenden Aufträgen
  (Beispiel Vertonung: je ein Exemplar auf zwei Karten, eigene Ports).
- Medien-Sets (Bild, Klang, 3D, Sprache) sind normale Sets, nach dem Entladen wird ein Restkontext erkannt; bleibt einer
  und braucht eine Anfrage die ganze Karte, löst der Planer einen kontrollierten Neustart des Halters aus.

## Robustheit
- **Laden nie abbrechen**: das Laden eines Sets läuft als eigene Aufgabe weiter, auch wenn Client oder Frist enden
  (sonst bleibt eine verwaiste Unit, die als „fremd“ gilt und die Karte blockiert).
- Verwaiste eigene Units erkennen und übernehmen oder stoppen.
- Fremde Halter einer Karte (PID, Dienst) benennen; ruhig warten statt Fehlerschleife.
- Abgebrochene Streams als expliziter Fehler-Chunk (`tor_stream_aborted`) + `[DONE]`, nie als stilles Ende.
- Keine Neustarts, solange Aufträge laufen **oder Sets laden**; Neustart nur in einer Lücke (laufend, wartend, ladend leer).
- GPU-Zählung eindeutig über PCI-Bus-ID (nvidia-smi zählt anders als CUDA).
- Ladefrist dynamisch (Fortschrittsmeldungen des Dienstes), kein zweiter Versuch nach eigenem Stopp.
- Antwort-Reserve für Denk-Modelle (`max_tokens` nie so klein, dass nach dem Denken nichts bleibt).

## Beobachtbarkeit
- Statistik je Set (Ladezeiten, Wartezeiten, Treffer), `GET /queue`, Planer-Schattenlog.
- Strom-/Energie-Zuordnung je Anfrage (Header-Konvention).

## Engines und Quellen (siehe `docs/ENGINES.md`)
- Adapter für llama.cpp, Ollama, vLLM, SGLang, TGI, Strata u. a.; Hugging Face als Modellquelle (`hf:org/name`).
- `mamuto install <engine>` holt Engines aus ihren GitHub-Repositories (verlinkt, versioniert); viele Schnittstellen nach vorn
  (OpenAI, Ollama-API) und nach hinten (je Engine ein Adapter).

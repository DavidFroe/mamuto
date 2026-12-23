# Engines und Modellquellen

**Ziel:** Mamuto hängt sich direkt an Inferenz-Engines. Man gibt ein Modell (z. B. `hf:org/name`) und eine Engine an,
Mamuto holt/baut die Engine aus deren GitHub-Repository, holt das Modell, startet es auf den Karten, die der Planer
bestimmt, und räumt es wieder ab. Viele Anschlussmöglichkeiten, viele Schnittstellen, ein Planer darüber.

## Schichten
1. **Planer** (`mamuto/planer.py`): kennt nur Sets, Karten, Slots, Ladezeit. Keine Engine.
2. **Engine-Adapter** (`mamuto/engines/base.py`): `installiert`, `installieren`, `modell_holen`, `start`, `stopp`, `bereit`,
   `laufende`, `fortschritt`. Pro Engine ein Adapter.
3. **Modellquellen:** `hf:` (Hugging Face), `ollama:`, lokaler Pfad, URL.
4. **Protokoll-Schicht (Front):** OpenAI-kompatibel (Chat, Completions, Embeddings, Audio, Bild), zusätzlich Ollama-API;
   weitere (TGI-Stil) als Übersetzer. Der Client sieht eine Schnittstelle, egal welche Engine dahinter läuft.

## Installation über Mamuto
`mamuto install <engine>` klont das Repository der Engine (festgelegte Version/Tag), baut oder lädt das Binary
(CUDA-Variante nach Karte erkannt) und trägt es ein. Die GitHub-Repositories der Engines sind **verlinkt** (in
`mamuto/engines/registry.py`), nicht kopiert; Mamuto holt sie bei Bedarf und hält sie über Versionen aktuell. Rückweg: je Engine
eine gepinnte Version, ältere bleiben liegen.

## Eingetragen (gesichert)
llama.cpp, Ollama, vLLM, SGLang, TGI (Hugging Face), Strata (lokal, Repo nachzutragen). Hugging Face als Modellquelle.

## Offen (bitte vom Maintainer präzisieren, nichts erfunden)
- „basalt“ und „balst orger“: welche Engines sind gemeint (Name, GitHub-Repository, API)?
- Strata: öffentliches Repository und Installationsweg.
- Welche Engines zuerst (Reihenfolge der Adapter)? Vorschlag: llama.cpp, Ollama, vLLM, Strata, dann Rest.
- Mehrkarten je Engine (Tensor-Parallel vs. Layer-Split) als Set-Eigenschaft.
- Medien-Engines (Bild, Sprache, ASR) als gleichberechtigte Adapter über dieselbe Schnittstelle.

## Stufe E10 (neu im Plan)
Adapter-Schnittstelle + llama.cpp-Adapter (aus der vorhandenen Start-/Health-Logik des Tors abgeleitet) + HF-Quelle,
danach Ollama, vLLM, Strata. Konfiguration (YAML/JSON) beschreibt Sets mit `engine:` und `modell:`.

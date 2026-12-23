# Ergebnis C (E2b): Familientabelle mit Kontextgrenzen

Stand: 2026-12-22, nur gelesen (REGELN eingehalten). Fundstelle je Zeile: `such_tor.py:Z` (SETS/ZWEIT/DRITT/NEMO), `systemctl cat <unit>` (Unit-Datei), `/models/engines/strata/terminal/strata-*.json` (Strata-Konfigs), TOR_PLAN_VEREINFACHUNG_20261221.md Abschnitt 0 (Ladezeiten), `GET /props` bzw. `/v1/models` (laufende Dienste).

Karten: GPU0/1/2 je RTX 3080, 20480 MiB (`nvidia-smi`). VRAM-Bedarf je Set: im Code nur `ram_min` (RAM, nicht VRAM) bei Nemo; sonst **unbekannt**.

## Chat-Modell-Familien

### Familie such (Qwen4-35B-A3B ISTA GSQ-RCO IQ3_XXS, gleiche Gewichte) — 3 Kontext-Varianten, Downshift möglich
| Set | Unit | Port | Karte | Kontext | Slots | Vision | Ladezeit (Median warm, Plan §0) | Exemplare |
|---|---|---|---|---|---|---|---|---|
| such | such-35b (+such-rerank) | 8296 | GPU0 | 297984 (3×97K) | 3 | ja (Encoder CPU, `-ot per_layer_token_embd=CPU`) | 10 s (4–42, n1123) | ZWEIT zweit-such 8306 GPU1 (3 Slots), DRITT dritt-such 8319 GPU2 (3 Slots) |
| such256 | such-256k-g0 | 8315 | GPU0 | 262144 (MTP; Alternativen 245760/267264 je Bild-Modus) | 1 | ja (mmproj, je nach Modus GPU/CPU) | 16 s (4–42, n50) | ZWEIT zweit-256k 8316 GPU1; GPU2-Instanz qwen4-256k 8314 (`_g256`, Unit qwen4-256k, CUDA_VISIBLE_DEVICES=2) |
| gross200 | qwen4-200k (+rerank-cpu-gross) | 8322 | GPU0 | 304128 gesamt, 2 Sitzungen (200K + 97K, `/v1/models`-Hinweis such_tor.py:2006; `/props` total_slots=2, live) | 2 | ja (mmproj auf GPU) | 6 s (5–24, n22) | keine ZWEIT/DRITT-Einträge |

Anfangszustand 22.12.: gross200 aktiv (2 laufend), nemo_u131 aktiv (1 laufend); alle übrigen Chat-Sets inactive (`systemctl is-active`).

### Familie sabi (Sabi Noema 27B i1 IQ4_XS + MTP/ngram) — 1 Variante
| Set | Unit | Port | Karte | Kontext | Slots | Vision | Ladezeit | Exemplare |
|---|---|---|---|---|---|---|---|---|
| sabi | sabi-27b | 8309 | GPU0 | 99328 (97K) | 1 | ja (mmproj, CPU) | 7 s (6–24, n178) | ZWEIT zweit-sabi 8312 GPU1, DRITT dritt-sabi 8318 GPU2 |

### Familie sabi15 (Sabi Noema 1.5 27B LoopRes IQ3_S + DFlash2) — 1 Variante
| Set | Unit | Port | Karte | Kontext | Slots | Vision | Ladezeit | Exemplare |
|---|---|---|---|---|---|---|---|---|
| sabi15 | sabi15-27b | 8323 | GPU0 | 99328 (97K) | 1 | ja (mmproj auf GPU) | 17 s (7–28, n12) | ZWEIT zweit-sabi15 8324 GPU1, DRITT dritt-sabi15 8325 GPU2 |

### Familie coder (Qwopus3.8-27B-Coder-Flash IQ4_XS, „Kolibri") — 1 Variante
| Set | Unit | Port | Karte | Kontext | Slots | Vision | Ladezeit | Exemplare |
|---|---|---|---|---|---|---|---|---|
| coder | coder-27b | 8302 | GPU0 | 99328 (97K) | 1 | nein (ohne mmproj, Unit-ExecStart) | 6 s (5–23, n234) | ZWEIT zweit-coder 8308 GPU1, DRITT dritt-coder 8321 GPU2 |

### Familie turbo (Qwen3.8-27B TURBO Fable LOW-MTP IQ4_XS) — 1 Variante
| Set | Unit | Port | Karte | Kontext | Slots | Vision | Ladezeit | Exemplare |
|---|---|---|---|---|---|---|---|---|
| turbo | turbo-test | 8298 | GPU0 | 99328 (97K) | 1 | ja (mmproj, CPU) | 7 s (6–42, n96) | ZWEIT zweit-turbo 8307 GPU1, DRITT dritt-turbo 8322 GPU2 |

### Familie huihui (Qwen3.8-27B abliterated UD-IQ4_XS) — 1 Variante
| Set | Unit | Port | Karte | Kontext | Slots | Vision | Ladezeit | Exemplare |
|---|---|---|---|---|---|---|---|---|
| huihui | huihui-27b | 8299 | GPU0 | 94000 | 1 | ja (mmproj, CPU) | 6 s (5–32, n155) | keine ZWEIT/DRITT |

### Familie brilliance (Qwen3.8-27B Turbo-Brilliance 50X NEO-MTP IQ4_XS) — 1 Variante
| Set | Unit | Port | Karte | Kontext | Slots | Vision | Ladezeit | Exemplare |
|---|---|---|---|---|---|---|---|---|
| brilliance | brilliance-27b | 8300 | GPU0 | 99328 (97K) | 1 | ja (mmproj, CPU) | 7 s (6–24, n60) | keine ZWEIT/DRITT (K2/Tante Ju historisch, Sonderrolle entfällt nach §8.1) |

### Familie heretic (Qwen3.8-27B Heretic RVN IQ4_XS) — 1 Variante
| Set | Unit | Port | Karte | Kontext | Slots | Vision | Ladezeit | Exemplare |
|---|---|---|---|---|---|---|---|---|
| heretic | heretic-27b | 8301 | GPU0 | 99328 (97K) | 1 | ja (mmproj, CPU) | 8 s (6–18, n30) | DRITT dritt-heretic 8320 GPU2 |

### Familie muse (Muse Glimmer 1.5 30B UD-Q4_K_XL + DFlash2) — 1 Variante
| Set | Unit | Port | Karte | Kontext | Slots | Vision | Ladezeit | Exemplare |
|---|---|---|---|---|---|---|---|---|
| muse | muse-glimmer | 8326 | GPU0 | 99328 (97K) | 1 | ja (mmproj auf GPU) | 27 s (n1) | ZWEIT zweit-muse 8327 GPU1, DRITT dritt-muse 8328 GPU2 |

### Familie inkling (Inkling-2-Mini UD-IQ4_XS, MoE) — 1 Variante
| Set | Unit | Port | Karte | Kontext | Slots | Vision | Ladezeit | Exemplare |
|---|---|---|---|---|---|---|---|---|
| inkling | inkling-mini | 8305 | GPU0 | 99328 (97K) | 1 | ja (mmproj, CPU) | 10 s (6–14, n2) | keine ZWEIT/DRITT |

### Familie nemo-ultra (NemoChonk Nano 95B Ultra, Strata) — 3 Varianten (131K/261K/3×), Downshift möglich
| Set | Unit | Port | Karte | Kontext | Slots | Vision | Ladezeit | RAM |
|---|---|---|---|---|---|---|---|---|
| nemo_u131 | nemo-ultra-131k | 8330 | GPU2 | 131072 (Config `--ctx`; live `/props` n_ctx=131072, total_slots=1) | 1 | ja, CPU (`--vision-mode cpu`) | 53 s (GPU2) | ram_min 52 (such_tor.py:142) |
| nemo_u261 | nemo-ultra-261k | 8331 | GPU2 | 261120 | 1 | ja, CPU | 52 s (GPU2) | ram_min 52 |
| nemo3u | nemo3u-a/b/c | 8337–8339 | GPU0+1+2 (je eine Instanz) | 131072 je Instanz (`--ctx` in strata-nemo3u-*.json) | 1 je Instanz, Capacity 3 | nein (kein `--vision` in 3×-Config) | 35–60 s (Brief §10.3) | ram_min 75, `--ram-gib 20` je Instanz |

VRAM je Einzel-Instanz: `--vram-gib 17.5` (strata-nemo-*.json). Keine ZWEIT/DRITT-Einträge.

### Familie nemo-compact (NemoChonk Nano 95B Compact, Strata) — 3 Varianten, analog
| Set | Unit | Port | Karte | Kontext | Slots | Vision | Ladezeit | RAM |
|---|---|---|---|---|---|---|---|---|
| nemo_c131 | nemo-compact-131k | 8332 | GPU2 | 131072 | 1 | ja, CPU | 38 s (GPU2) | ram_min 40 |
| nemo_c261 | nemo-compact-261k | 8333 | GPU2 | 261120 | 1 | ja, CPU | 39 s (GPU2) | ram_min 40 |
| nemo3c | nemo3c-a/b/c | 8334–8336 | GPU0+1+2 | 131072 je Instanz | 1 je Instanz, Capacity 3 | nein (kein `--vision` in 3×-Config) | 35–60 s | ram_min 75 |

### Familie Strata (Qwen3.8-Flash-Next 176B UD-Q4_K_XL, Strata-Engine) — 1 Service
| Set | Unit | Port | Karte | Kontext | Slots | Vision | Ladezeit |
|---|---|---|---|---|---|---|---|
| strata | strata.service | 8320 | GPU1+GPU2 | max-context 261120, kv int8, kv-resident 32768, `--conversation-cache-slots 16` (strata-unsloth-ud-q4_k_xl.json) | 16 Cache-Slots | ja (`--vision`) | Median 49 s (36–338, n65) |

### flash-next (176B, GSQ/llama.cpp) — entfällt
Nach §11 (Entscheidung der Maintainer 22.12.): Set `flash` (such_tor.py:154, Unit flash-next, Port 8294, GPU0+1) und alle Q3/gsq-Varianten werden ersatzlos entfernt (E1c). In dieser Tabelle nur als Bestand vermerkt, keine Zeile für den Planer. Units flash-next/flash-tor bereits disabled.

## Medien (separat, GPU2-Medienregeln, GPU2_SETS such_tor.py:1223)
| Set | Unit | Port | Karte | Modell/Kontext | Ladezeit |
|---|---|---|---|---|---|
| ohren | ohren-dienst + ohren-omni | 8277/8297 | GPU0 (Beschreibung Unit; lebt auf GPU2 per GPU2_SETS) | Whisper medium + Qwen2.5-Omni-7B Q4_K_M, 2×4K (ctx 8192, parallel 2) | 10 s (9–39, n258); GPU2: 27 s |
| bild | bild-comfy + bild-dienst | 8279 (Comfy intern 8298) | GPU2 | Qwen-Image 2.1 Q5_K_M | 10 s (8–35, n112); GPU2: 14 s |
| klang | klang-dienst | 8281 | GPU0 (GPU2_SETS) | Stable Audio 3 Medium | 26 s (25–57, n37); GPU2: 30 s |
| dreid | dreid-dienst | 8304 | GPU2 | Hunyuan3D-2.1 | 43 s (39–54, n7); GPU2: 9 s |
| drama | drama-dienst | 8326 | GPU2 | Fish Drama 3 Q3_K (audio.cpp) | unbekannt (nicht in §0-Tabelle) |
| video | video-dienst | 8317 | GPU2 | MiniMax-H3 (stable-diffusion.cpp), niedrigste Priorität (such_tor.py:1195–1197) | unbekannt |

Anmerkung Port-Kollision: drama und muse nutzen beide Port 8326 (SETS such_tor.py:102/137) — sie teilen sich den Port bzw. es gibt eine Überdeckung; vor E2b klären.

## Familien mit ≥2 Kontext-Varianten (Downshift möglich)
1. **such/Qwen4-35B**: 97K (such, 3 Slots), 256K (such256, 1 Slot), 200K+97K (gross200, 2 Slots) — auf allen 3 Karten möglich (GPU0, ZWEIT GPU1, DRITT GPU2).
2. **nemo-ultra**: 131K / 261K (GPU2) + 3×-Variante 131K (GPU0+1+2, Capacity 3).
3. **nemo-compact**: wie ultra.

Alle übrigen Familien (sabi, sabi15, coder, turbo, huihui, brilliance, heretic, muse, inkling) haben genau eine Kontext-Variante (97K bzw. 94K bei huihui) — kein Downshift heute möglich, passt zu Plan §9.3 („Offen für die Prüfung").

## Unbekannt / offen
- VRAM-Bedarf (nvidia-smi-Spitzenwerte) je Chat-Set: im Code nicht erfasst → unbekannt. Nur `ram_min` (RAM) bei Nemo und `--cache-ram 24576` (coder) bekannt.
- Slots der ZWEIT/DRITT-Instanzen: aus Unit `-np`/`--parallel` (such: 3, alle anderen: 1), ZWEIT-Dict bestätigt (such_tor.py:221–227).
- Ladezeiten für drama/video: nicht in §0.
- Port 8326 doppelt (drama/muse).

## Beobachtung
Keine Verbindungshänger oder Abbrüche während der Arbeit (Stand 22.12.).
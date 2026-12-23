"""Bekannte Engines. Nur eintragen, was gesichert ist; Unbekanntes steht in docs/ENGINES.md unter "Offen"."""
from mamuto.engines.base import EngineInfo

ENGINES: dict[str, EngineInfo] = {
    "llama.cpp": EngineInfo("llama.cpp", "https://github.com/ggml-org/llama.cpp", "openai", ("hf", "datei", "url"), "build", True,
                            "llama-server; -hf laedt direkt von Hugging Face; Slots, /health, /slots, /props"),
    "ollama": EngineInfo("ollama", "https://github.com/ollama/ollama", "ollama", ("ollama", "hf"), "binary", True,
                         "eigene API (/api/chat, /api/generate) und OpenAI-Kompatibilitaet unter /v1"),
    "vllm": EngineInfo("vllm", "https://github.com/vllm-project/vllm", "openai", ("hf",), "pip", True,
                       "Tensor-Parallel ueber mehrere Karten"),
    "sglang": EngineInfo("sglang", "https://github.com/sgl-project/sglang", "openai", ("hf",), "pip", True, ""),
    "tgi": EngineInfo("tgi", "https://github.com/huggingface/text-generation-inference", "tgi", ("hf",), "docker", True, ""),
    "strata": EngineInfo("strata", None, "openai", ("datei",), "vorhanden", True,
                         "lokale Engine (.strata-Modelle, Flash-Next und NemoChonk); Repository vom Maintainer nachzutragen"),
}

MODELL_QUELLEN = {
    "hf": "Hugging Face (hf:org/name[:quant]) per huggingface_hub, mit Cache und Wiederaufnahme",
    "ollama": "Ollama-Bibliothek (ollama:name)",
    "datei": "lokaler Pfad",
    "url": "direkter Download",
}

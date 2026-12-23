"""Adapter-Schnittstelle fuer Inferenz-Engines (Entwurf, Stufe E10).

Eine Engine wird nur ueber diese Schnittstelle angesprochen. Der Planer (mamuto.planer)
kennt keine Engine; er sieht nur Sets mit Karten, Slots und Ladezeit.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol


@dataclass(frozen=True)
class EngineInfo:
    name: str                     # "llama.cpp"
    repo: str | None              # Quell-Repository, aus dem Mamuto installiert/baut (None = nicht oeffentlich)
    api: str                      # "openai" | "ollama" | "tgi" | "audio" | ...
    quellen: tuple[str, ...] = ()  # Modellquellen: "hf", "ollama", "datei", "url"
    installieren: str = "build"    # "build" | "binary" | "pip" | "docker" | "vorhanden"
    mehrkarten: bool = False       # kann ein Modell ueber mehrere Karten legen
    notizen: str = ""


@dataclass
class StartPlan:
    """Alles, was zum Starten eines Sets noetig ist (vom Adapter aus der Set-Konfiguration gebaut)."""
    set: str
    karten: tuple[int, ...]
    port: int
    modell: str                    # Pfad oder Quelle (hf:org/name, ollama:name)
    ctx_je_slot: int
    slots: int
    extra: dict = field(default_factory=dict)


class Engine(Protocol):
    info: EngineInfo

    def installiert(self) -> bool: ...
    def installieren(self) -> None: ...                 # holt/baut aus info.repo
    def modell_holen(self, quelle: str) -> str: ...     # hf:..., ollama:..., Pfad -> lokaler Pfad
    def start(self, plan: StartPlan) -> None: ...
    def stopp(self, port: int) -> None: ...
    def bereit(self, port: int) -> bool: ...            # Health
    def laufende(self, port: int) -> int: ...           # Auftraege in Arbeit (Slots/Queue der Engine)
    def fortschritt(self, port: int) -> float | None: ...  # 0..1 beim Laden, falls die Engine es meldet

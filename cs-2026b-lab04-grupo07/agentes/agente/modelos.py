"""
Interfaz Strategy `Modelo` y sus adaptadores (Paso 7 — Lab 07 + Lab 10).

Permite intercambiar el cerebro del agente entre decisiones grabadas reproducibles
(`ModeloGrabado`) y ejecución asistida desde navegador sin API key (`ModeloInteractivo`).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
import json
import pathlib
from typing import Any


class Modelo(ABC):
    """Puerto Strategy para desacoplar el núcleo del agente del proveedor LLM."""

    @abstractmethod
    def decidir(self, historial: list[dict[str, str]]) -> Any:
        """Devuelve la siguiente decisión estructurada del agente a partir del historial."""


class ModeloGrabado(Modelo):
    """Reproduce una secuencia determinista de decisiones grabadas (archivo JSON o lista)."""

    def __init__(self, fuente: str | pathlib.Path | list[Any]) -> None:
        if isinstance(fuente, list):
            self.ruta: pathlib.Path | None = None
            self._decisiones: list[Any] = list(fuente)
        else:
            self.ruta = pathlib.Path(fuente)
            self._decisiones = json.loads(self.ruta.read_text(encoding="utf-8"))
        self._indice = 0

    def decidir(self, historial: list[dict[str, str]]) -> Any:
        del historial
        if self._indice >= len(self._decisiones):
            return {
                "pensamiento": "No quedan más decisiones grabadas.",
                "final": "(fin de trayectoria grabada)",
            }
        decision = self._decisiones[self._indice]
        self._indice += 1
        return decision


class ModeloInteractivo(Modelo):
    """Permite operar sin clave de API copiando el contexto al asistente y grabando la decisión."""

    def __init__(self, ruta_salida: str | pathlib.Path) -> None:
        self.ruta_salida = pathlib.Path(ruta_salida)
        self.ruta_salida.parent.mkdir(parents=True, exist_ok=True)
        self._grabadas: list[Any] = []

    def decidir(self, historial: list[dict[str, str]]) -> Any:
        print("\n=== CONTEXTO PARA EL ASISTENTE ===")
        print(historial[-1]["content"])
        print("=== PEGUE LA DECISIÓN JSON (una línea) ===")
        crudo = input("> ").strip()
        try:
            decision: Any = json.loads(crudo)
        except json.JSONDecodeError:
            decision = crudo
        self._grabadas.append(decision)
        self.ruta_salida.write_text(
            json.dumps(self._grabadas, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return decision

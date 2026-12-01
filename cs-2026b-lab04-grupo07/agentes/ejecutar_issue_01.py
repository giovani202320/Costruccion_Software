"""Ejecuta un agente ReAct único sobre ISSUE-01 (Entregable E2)."""

from __future__ import annotations

import pathlib
import sys

RAIZ_REPO = pathlib.Path(__file__).resolve().parent.parent
if str(RAIZ_REPO) not in sys.path:
    sys.path.insert(0, str(RAIZ_REPO))

from agentes.agente.herramientas import Herramientas  # noqa: E402
from agentes.agente.modelos import ModeloGrabado, ModeloInteractivo  # noqa: E402
from agentes.agente.nucleo import Agente  # noqa: E402
from agentes.agente.politica import Politica  # noqa: E402


def main() -> None:
    modo_interactivo = "--interactivo" in sys.argv
    h = Herramientas(RAIZ_REPO)
    ruta_tray = RAIZ_REPO / "agentes" / "trayectorias" / "issue_01_react.json"
    modelo = ModeloInteractivo(ruta_tray) if modo_interactivo else ModeloGrabado(ruta_tray)

    agente = Agente(
        nombre="ejecutor",
        modelo=modelo,
        herramientas=h,
        politica=Politica(max_pasos=12),
        objetivo=f"Resuelve issues/ISSUE-01.md sin modificar tests/. Herramientas: {h.catalogo()}",
        traza_archivo=RAIZ_REPO / "agentes" / "trazas" / "issue_01_react.jsonl",
    )
    resultado = agente.ejecutar()
    print(f"RESULTADO ISSUE-01: {resultado}")
    print(f"Contexto final (caracteres): {agente.contexto_caracteres()}")


if __name__ == "__main__":
    main()

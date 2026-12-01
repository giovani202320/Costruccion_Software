"""Ejecuta un agente ReAct con mapa_repo() y memoria de notas sobre ISSUE-03 (Entregable E4)."""

from __future__ import annotations

import pathlib
import sys

RAIZ_REPO = pathlib.Path(__file__).resolve().parent.parent
if str(RAIZ_REPO) not in sys.path:
    sys.path.insert(0, str(RAIZ_REPO))

from agentes.agente.herramientas import Herramientas  # noqa: E402
from agentes.agente.modelos import ModeloGrabado  # noqa: E402
from agentes.agente.nucleo import Agente  # noqa: E402
from agentes.agente.politica import Politica  # noqa: E402


def main() -> None:
    notas = RAIZ_REPO / "agentes" / "trazas" / "notas.md"
    if notas.exists():
        notas.unlink()

    h = Herramientas(RAIZ_REPO)
    agente = Agente(
        nombre="ejecutor",
        modelo=ModeloGrabado(RAIZ_REPO / "agentes" / "trayectorias" / "issue_03_memoria.json"),
        herramientas=h,
        politica=Politica(max_pasos=12),
        objetivo=f"Resuelve issues/ISSUE-03.md usando mapa_repo y memoria de notas. Herramientas: {h.catalogo()}",
        traza_archivo=RAIZ_REPO / "agentes" / "trazas" / "issue_03_memoria.jsonl",
    )
    resultado = agente.ejecutar()
    print(f"RESULTADO ISSUE-03: {resultado}")
    print(f"Contexto final (caracteres): {agente.contexto_caracteres()}")


if __name__ == "__main__":
    main()

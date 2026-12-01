"""
Orquestador Actor-Crítico para el sistema agéntico de San Camilo en Línea (Lab 10 - E5/E6).

Coordina tres roles acotados:
  - Planificador (sin herramientas): descompone el issue en pasos.
  - Ejecutor (edición permitida, máx. 12 pasos): aplica el cambio y ejecuta pruebas.
  - Revisor (solo lectura, máx. 8 pasos): inspecciona git diff, código y pruebas;
    responde APROBADO o CAMBIOS SOLICITADOS.

Límite duro: máximo 2 rondas de revisión para evitar bucles infinitos.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Callable

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
if str(RAIZ_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROYECTO))

from agentes.agente.herramientas import Herramientas  # noqa: E402
from agentes.agente.modelos import Modelo, ModeloGrabado, ModeloInteractivo  # noqa: E402
from agentes.agente.nucleo import Agente  # noqa: E402
from agentes.agente.politica import Politica, pedir_aprobacion_humana  # noqa: E402

MAX_RONDAS = 2

HERRAMIENTAS_EJECUTOR = {
    "leer_archivo",
    "buscar",
    "mapa_repo",
    "editar_archivo",
    "ejecutar_pruebas",
    "ver_cambios",
    "ejecutar_comando",
    "anotar",
    "leer_notas",
}

HERRAMIENTAS_REVISOR = {
    "ver_cambios",
    "leer_archivo",
    "buscar",
    "ejecutar_pruebas",
}


def ejecutar_actor_critico(
    raiz: Path,
    objetivo: str,
    modelos: dict[str, Modelo],
    dir_trazas: Path,
    prefijo_traza: str = "issue_02",
    aprobar_edicion: Callable[[dict], bool] | None = None,
) -> dict[str, object]:
    """Ejecuta el flujo Planificador -> (Ejecutor <-> Revisor) con máximo 2 rondas."""
    herramientas = Herramientas(raiz)
    dir_trazas.mkdir(parents=True, exist_ok=True)
    trazas: list[Path] = []

    # 1. Planificador (sin herramientas)
    traza_plan = dir_trazas / f"{prefijo_traza}_planificador.jsonl"
    planificador = Agente(
        nombre="Planificador",
        modelo=modelos["planificador"],
        herramientas=herramientas,
        politica=Politica(
            herramientas_permitidas=set(),
            max_pasos=2,
        ),
        objetivo=f"Planifica en 3 pasos breves cómo resolver el siguiente issue:\n{objetivo}",
        traza_archivo=traza_plan,
    )
    texto_plan = planificador.ejecutar()
    trazas.append(traza_plan)

    observaciones_revisor = ""
    veredicto = ""
    rondas_ejecutadas = 0
    resultados_rondas: list[dict[str, str]] = []

    for ronda in range(1, MAX_RONDAS + 1):
        rondas_ejecutadas = ronda
        traza_ej = dir_trazas / f"{prefijo_traza}_ejecutor_r{ronda}.jsonl"
        traza_rev = dir_trazas / f"{prefijo_traza}_revisor_r{ronda}.jsonl"

        prompt_ejecutor = f"Objetivo:\n{objetivo}\n\nPlan:\n{texto_plan}"
        if observaciones_revisor:
            prompt_ejecutor += (
                f"\n\nObservaciones del Revisor (ronda {ronda - 1}):\n{observaciones_revisor}"
            )

        ejecutor = Agente(
            nombre=f"Ejecutor_R{ronda}",
            modelo=modelos[f"ejecutor_ronda_{ronda}"],
            herramientas=herramientas,
            politica=Politica(
                herramientas_permitidas=set(HERRAMIENTAS_EJECUTOR),
                max_pasos=12,
                aprobar_edicion=aprobar_edicion,
            ),
            objetivo=prompt_ejecutor,
            traza_archivo=traza_ej,
        )
        res_ej = ejecutor.ejecutar()
        trazas.append(traza_ej)

        revisor = Agente(
            nombre=f"Revisor_R{ronda}",
            modelo=modelos[f"revisor_ronda_{ronda}"],
            herramientas=herramientas,
            politica=Politica(
                herramientas_permitidas=set(HERRAMIENTAS_REVISOR),
                max_pasos=8,
            ),
            objetivo=(
                f"Revisa los cambios propuestos para:\n{objetivo}\n\n"
                f"Resumen del ejecutor: {res_ej}\n"
                "Responde iniciando con APROBADO o CAMBIOS SOLICITADOS."
            ),
            traza_archivo=traza_rev,
        )
        res_rev = revisor.ejecutar()
        trazas.append(traza_rev)
        resultados_rondas.append({"ejecutor": res_ej, "revisor": res_rev})
        veredicto = res_rev.strip()

        if veredicto.upper().startswith("APROBADO"):
            break
        observaciones_revisor = veredicto

    return {
        "plan": texto_plan,
        "rondas": rondas_ejecutadas,
        "veredicto": veredicto,
        "aprobado": veredicto.upper().startswith("APROBADO"),
        "trazas": trazas,
        "resultados_rondas": resultados_rondas,
    }


def _cargar_modelos_grabados(ruta_trayectoria: Path) -> dict[str, Modelo]:
    datos = json.loads(ruta_trayectoria.read_text(encoding="utf-8"))
    return {rol: ModeloGrabado(pasos) for rol, pasos in datos.items()}


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Orquestador Actor-Crítico para San Camilo en Línea (Lab 10)."
    )
    parser.add_argument(
        "--trayectoria",
        type=Path,
        default=RAIZ_PROYECTO / "agentes" / "trayectorias" / "issue_02_actor_critico.json",
        help="Ruta al archivo JSON con las decisiones grabadas por rol.",
    )
    parser.add_argument(
        "--interactivo",
        action="store_true",
        help="Usa ModeloInteractivo por consola en lugar de una trayectoria grabada.",
    )
    parser.add_argument(
        "--humano",
        action="store_true",
        help="Activa confirmación humana (s/n) antes de cada editar_archivo (E6).",
    )
    parser.add_argument(
        "--issue",
        default="issues/ISSUE-02.md",
        help="Ruta relativa del archivo de issue a resolver.",
    )
    args = parser.parse_args()

    objetivo = (
        f"Resuelve el issue descrito en {args.issue} sin dejar código ni comentarios "
        "inseguros, y verifica que las pruebas correspondientes pasen en verde."
    )
    if args.interactivo:
        modelos: dict[str, Modelo] = {
            "planificador": ModeloInteractivo(),
            "ejecutor_ronda_1": ModeloInteractivo(),
            "revisor_ronda_1": ModeloInteractivo(),
            "ejecutor_ronda_2": ModeloInteractivo(),
            "revisor_ronda_2": ModeloInteractivo(),
        }
    else:
        modelos = _cargar_modelos_grabados(args.trayectoria)

    aprobador = pedir_aprobacion_humana if args.humano else None
    resultado = ejecutar_actor_critico(
        raiz=RAIZ_PROYECTO,
        objetivo=objetivo,
        modelos=modelos,
        dir_trazas=RAIZ_PROYECTO / "agentes" / "trazas",
        prefijo_traza="issue_02",
        aprobar_edicion=aprobador,
    )
    print(f"Rondas ejecutadas: {resultado['rondas']}")
    print(f"Aprobado: {resultado['aprobado']}")
    print(f"Veredicto final: {resultado['veredicto']}")


if __name__ == "__main__":
    main()

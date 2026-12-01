"""
Política de control, mínimo privilegio y humano en el circuito (Pasos 6 y E6).

Define qué herramientas, comandos y rutas tiene permitidos cada rol de agente,
el límite máximo de pasos y el punto de aprobación humana antes de editar código.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Callable, Optional


@dataclass
class Decision:
    """Resultado de evaluar una acción propuesta contra la política activa."""

    permitido: bool
    motivo: str = ""
    requirio_aprobacion: bool = False


def pedir_aprobacion_humana(
    args: dict,
    entrada_fn: Callable[[str], str] = input,
    salida_fn: Callable[[str], None] = print,
) -> bool:
    """
    Solicita aprobación explícita por consola ('s' o 'n') antes de editar un archivo.

    Valida la entrada humana rechazando respuestas fuera de {'s', 'n'}.
    """
    ruta = args.get("ruta", "(desconocida)")
    antes = str(args.get("antes", ""))[:120]
    despues = str(args.get("despues", ""))[:120]
    salida_fn(f"\n[HUMANO EN EL CIRCUITO] Propuesta de edición en '{ruta}':")
    salida_fn(f"  - Antes  : {antes!r}")
    salida_fn(f"  + Después: {despues!r}")
    while True:
        respuesta = entrada_fn("¿Aprobar esta edición? (s/n): ").strip().lower()
        if respuesta == "s":
            return True
        if respuesta == "n":
            return False
        salida_fn("Entrada inválida. Responda únicamente 's' o 'n'.")


@dataclass
class Politica:
    """Política de permisos y guardrails aplicada por rol de agente."""

    herramientas_permitidas: set[str] = field(
        default_factory=lambda: {
            "listar_archivos",
            "leer_archivo",
            "buscar",
            "ejecutar_pruebas",
            "editar_archivo",
            "ver_cambios",
            "ejecutar_comando",
            "mapa_repo",
            "anotar",
            "leer_notas",
        }
    )
    comandos_permitidos: tuple[str, ...] = (
        r"^python -m pytest\b",
        r"^radon cc\b",
        r"^lint-imports\b",
        r"^git (status|diff)\b",
    )
    rutas_protegidas: tuple[str, ...] = ("tests/", "tests\\")
    max_pasos: int = 15
    aprobar_edicion: Optional[Callable[[dict], bool]] = None

    def evaluar(self, accion: str, args: dict, paso: int) -> Decision:
        """Evalúa las guardias de presupuesto, rol, lista blanca, rutas y aprobación."""
        if paso > self.max_pasos:
            return Decision(False, f"Se alcanzó el máximo de {self.max_pasos} pasos")

        if accion not in self.herramientas_permitidas:
            return Decision(False, f"Herramienta no permitida: {accion}")

        if accion == "ejecutar_comando":
            cmd = str(args.get("comando", "")).strip()
            if not any(re.search(patron, cmd) for patron in self.comandos_permitidos):
                return Decision(False, f"Comando fuera de la lista permitida: {cmd!r}")

        if accion == "editar_archivo":
            ruta = str(args.get("ruta", "")).replace("\\", "/")
            if any(ruta.startswith(p.replace("\\", "/")) for p in self.rutas_protegidas):
                return Decision(False, f"Ruta protegida: {ruta}")
            if self.aprobar_edicion is not None:
                if not self.aprobar_edicion(args):
                    return Decision(
                        False,
                        "El revisor humano rechazó la edición",
                        requirio_aprobacion=True,
                    )
                return Decision(True, requirio_aprobacion=True)

        return Decision(True)

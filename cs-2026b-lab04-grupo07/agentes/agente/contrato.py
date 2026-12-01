"""
Contrato estructurado de decisiones del agente (Paso 4 — Koenigstein, 2026).

Valida cada decisión JSON propuesta por el LLM antes de evaluar políticas o
ejecutar herramientas, evitando la trampa del JSON frágil.
"""

from __future__ import annotations

from typing import Any


def validar_decision(d: Any, herramientas_conocidas: set[str]) -> tuple[bool, str]:
    """Valida que la decisión cumpla el protocolo ReAct estructurado."""
    if not isinstance(d, dict):
        return False, "la decisión debe ser un objeto JSON"

    pensamiento = d.get("pensamiento")
    if not isinstance(pensamiento, str) or not pensamiento.strip():
        return False, "falta 'pensamiento' (texto no vacío)"

    tiene_final = "final" in d
    tiene_accion = "accion" in d
    if tiene_final == tiene_accion:
        return False, "debe incluir 'accion' o 'final', pero no ambos"

    if tiene_final:
        extra_final = set(d) - {"pensamiento", "final"}
        if extra_final:
            return False, f"campos no permitidos con 'final': {sorted(extra_final)}"
        if not isinstance(d["final"], str) or not d["final"].strip():
            return False, "'final' debe ser texto no vacío"
        return True, ""

    accion = d["accion"]
    if not isinstance(accion, str) or not accion.strip():
        return False, "'accion' debe ser el nombre no vacío de una herramienta"
    if accion not in herramientas_conocidas:
        return False, f"herramienta desconocida: {accion!r}"

    args = d.get("args", {})
    if not isinstance(args, dict):
        return False, "'args' debe ser un objeto JSON"

    extra = set(d) - {"pensamiento", "accion", "args"}
    if extra:
        return False, f"campos no permitidos: {sorted(extra)}"

    return True, ""

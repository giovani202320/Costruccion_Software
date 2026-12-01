"""
Calcula métricas reales a partir de las trazas JSONL del Lab 10 y genera
el gráfico comparativo `agentes/trazas/metricas_lab10.png` (E7).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
DIR_TRAZAS = RAIZ / "agentes" / "trazas"


def analizar_trazas(rutas: list[Path]) -> dict[str, Any]:
    eventos: list[dict[str, Any]] = []
    for ruta in rutas:
        for linea in ruta.read_text(encoding="utf-8").splitlines():
            if linea.strip():
                eventos.append(json.loads(linea))

    acciones = [e for e in eventos if e.get("tipo") == "accion"]
    finales = [e for e in eventos if e.get("tipo") == "final"]
    bloqueadas = [
        e for e in acciones if e.get("bloqueada") and e.get("estado") != "CONTRATO_INVALIDO"
    ]
    contrato_invalido = [e for e in acciones if e.get("estado") == "CONTRATO_INVALIDO"]
    herramientas_usadas = [
        e.get("accion")
        for e in acciones
        if not e.get("bloqueada") and e.get("estado") != "CONTRATO_INVALIDO"
    ]
    chars_observaciones = sum(len(str(e.get("observacion", ""))) for e in acciones)
    duracion_ms = sum(int(e.get("ms", 0)) for e in finales) or sum(
        int(e.get("ms", 0)) for e in eventos if e.get("tipo") == "final"
    )
    return {
        "pasos_decision": len(acciones) + len(finales),
        "llamadas_herramienta": len(herramientas_usadas),
        "bloqueadas_politica": len(bloqueadas),
        "contrato_invalido": len(contrato_invalido),
        "chars_observaciones": chars_observaciones,
        "duracion_ms": duracion_ms,
        "archivos_traza": len(rutas),
    }


def main() -> None:
    grupos = {
        "ISSUE-01\n(ReAct E2)": [DIR_TRAZAS / "issue_01_react.jsonl"],
        "ISSUE-03\n(AST+Notas E4)": [DIR_TRAZAS / "issue_03_memoria.jsonl"],
        "ISSUE-02\n(Único E5)": [DIR_TRAZAS / "issue_02_unico.jsonl"],
        "ISSUE-02\n(Actor-Crítico E5)": [
            DIR_TRAZAS / "issue_02_planificador.jsonl",
            DIR_TRAZAS / "issue_02_ejecutor_r1.jsonl",
            DIR_TRAZAS / "issue_02_revisor_r1.jsonl",
            DIR_TRAZAS / "issue_02_ejecutor_r2.jsonl",
            DIR_TRAZAS / "issue_02_revisor_r2.jsonl",
        ],
    }

    resultados = {nombre: analizar_trazas(rutas) for nombre, rutas in grupos.items()}
    print(json.dumps(resultados, indent=2, ensure_ascii=False))

    etiquetas = list(resultados.keys())
    pasos = [resultados[k]["pasos_decision"] for k in etiquetas]
    herramientas = [resultados[k]["llamadas_herramienta"] for k in etiquetas]
    bloqueos = [
        resultados[k]["bloqueadas_politica"] + resultados[k]["contrato_invalido"]
        for k in etiquetas
    ]
    chars = [resultados[k]["chars_observaciones"] for k in etiquetas]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8), dpi=150)
    x = range(len(etiquetas))
    w = 0.25

    ax1.bar([i - w for i in x], pasos, width=w, label="Decisiones totales", color="#2563EB")
    ax1.bar(x, herramientas, width=w, label="Herramientas ejecutadas", color="#10B981")
    ax1.bar([i + w for i in x], bloqueos, width=w, label="Bloqueos / Contrato inv.", color="#EF4444")
    ax1.set_xticks(list(x))
    ax1.set_xticklabels(etiquetas, fontsize=8.5)
    ax1.set_ylabel("Cantidad de eventos")
    ax1.set_title("Pasos, herramientas y guardrails por ejecución")
    ax1.legend(fontsize=8)
    ax1.grid(axis="y", linestyle="--", alpha=0.4)

    barras = ax2.bar(x, chars, width=0.5, color=["#6366F1", "#0EA5E9", "#F59E0B", "#8B5CF6"])
    ax2.set_xticks(list(x))
    ax2.set_xticklabels(etiquetas, fontsize=8.5)
    ax2.set_ylabel("Caracteres de observaciones")
    ax2.set_title("Volumen de observaciones acumuladas en contexto")
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    for b in barras:
        ax2.text(
            b.get_x() + b.get_width() / 2,
            b.get_height() + 40,
            f"{int(b.get_height())}",
            ha="center",
            va="bottom",
            fontsize=8.5,
        )

    fig.suptitle("San Camilo en Línea — Métricas reales de trazas agénticas (Lab 10)", fontsize=11, fontweight="bold")
    fig.tight_layout()
    salida = DIR_TRAZAS / "metricas_lab10.png"
    fig.savefig(salida, bbox_inches="tight")
    plt.close(fig)
    print(f"Gráfico guardado en: {salida}")


if __name__ == "__main__":
    main()

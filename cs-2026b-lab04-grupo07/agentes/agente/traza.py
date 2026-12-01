"""
Generador automático de diagramas de secuencia Mermaid (.mmd) y gráficos (.png)
a partir de trazas JSONL reales (Paso 9 — Diagram as Code).
"""

from __future__ import annotations

import json
import pathlib
import sys
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def cargar_eventos(rutas: list[pathlib.Path]) -> list[dict[str, Any]]:
    eventos: list[dict[str, Any]] = []
    for ruta in rutas:
        for linea in ruta.read_text(encoding="utf-8").splitlines():
            if linea.strip():
                eventos.append(json.loads(linea))
    return eventos


def generar_mermaid(eventos: list[dict[str, Any]], titulo: str = "Trayectoria del agente") -> str:
    """Convierte eventos de traza JSONL en un diagrama de secuencia Mermaid."""
    lineas = [
        "sequenceDiagram",
        "    autonumber",
        f"    Note over Humano,Herramientas: {titulo}",
        "    actor Humano",
    ]
    agentes_vistos: list[str] = []
    for e in eventos:
        ag = str(e.get("agente", "agente")).capitalize()
        if ag not in agentes_vistos:
            agentes_vistos.append(ag)
            lineas.append(f"    participant {ag}")
    lineas.append("    participant Politica as Política/Contrato")
    lineas.append("    participant Herramientas")

    for e in eventos:
        ag = str(e.get("agente", "agente")).capitalize()
        tipo = e.get("tipo")
        estado = e.get("estado", "")
        if tipo == "objetivo":
            resumen = str(e.get("texto", "")).splitlines()[0][:55].replace('"', "'")
            lineas.append(f"    Humano->>{ag}: objetivo ({resumen})")
        elif tipo == "aprobacion":
            marca = "APROBADO" if e.get("aprobada") else "RECHAZADO"
            lineas.append(f"    Politica->>Humano: aprobar_edicion({e.get('accion')}) -> {marca}")
        elif tipo == "accion":
            accion = e.get("accion", "")
            if estado == "CONTRATO_INVALIDO":
                lineas.append(f"    {ag}--xPolitica: decisión inválida (CONTRATO_INVALIDO)")
            elif e.get("bloqueada"):
                lineas.append(f"    {ag}--xPolitica: {accion}() [{estado}]")
            else:
                args = e.get("args") or {}
                arg_txt = str(next(iter(args.values()), ""))
                arg_corto = (arg_txt.splitlines()[0] if arg_txt.splitlines() else "")[:28].replace('"', "'")
                lineas.append(f"    {ag}->>Herramientas: {accion}({arg_corto})")
                obs_raw = str(e.get("observacion", ""))
                obs = (obs_raw.splitlines()[0] if obs_raw.splitlines() else "")[:45].replace('"', "'")
                lineas.append(f"    Herramientas-->>{ag}: {obs}")
        elif tipo == "final":
            txt_raw = str(e.get("texto", ""))
            txt = (txt_raw.splitlines()[0] if txt_raw.splitlines() else "")[:55].replace('"', "'")
            lineas.append(f"    {ag}-->>Humano: FINAL ({txt})")

    return "\n".join(lineas) + "\n"


def renderizar_trayectoria_png(
    eventos: list[dict[str, Any]],
    ruta_png: pathlib.Path,
    titulo: str,
) -> None:
    """Renderiza una vista visual limpia de la trayectoria de pasos y bloqueos en PNG."""
    pasos_visibles = [e for e in eventos if e.get("tipo") in {"accion", "final", "aprobacion"}]
    n = max(len(pasos_visibles), 1)
    fig, ax = plt.subplots(figsize=(11.5, max(3.6, 0.52 * n + 1.6)), dpi=150)
    fig.patch.set_facecolor("white")
    ax.set_xlim(0, 10)
    ax.set_ylim(-0.5, n + 0.5)
    ax.axis("off")
    ax.set_title(titulo, fontsize=11.5, fontweight="bold", pad=12, color="#1B2631")

    colores = {
        "OBSERVANDO": ("#D5F5E3", "#1E8449"),
        "CONTRATO_INVALIDO": ("#FADBD8", "#C0392B"),
        "BLOQUEADO": ("#FADBD8", "#C0392B"),
        "LIMITE_ALCANZADO": ("#FDEBD0", "#CA6F1E"),
        "ESPERANDO_APROBACION": ("#FCF3CF", "#B7950B"),
        "FINALIZADO": ("#D6EAF8", "#1F618D"),
    }

    for idx, e in enumerate(pasos_visibles):
        y = n - 1 - idx
        estado = str(e.get("estado", "OBSERVANDO"))
        bg, fg = colores.get(estado, ("#EAECEE", "#2C3E50"))
        ag = str(e.get("agente", "agente")).upper()
        paso_num = e.get("paso", idx + 1)

        if e.get("tipo") == "final":
            etiqueta = f"[{ag}] Paso {paso_num} · FINALIZADO → {str(e.get('texto', ''))[:78]}"
        elif e.get("tipo") == "aprobacion":
            etiqueta = f"[{ag}] Paso {paso_num} · ESPERANDO_APROBACION → {'APROBADA' if e.get('aprobada') else 'RECHAZADA'}"
        else:
            obs = str(e.get("observacion", "")).splitlines()[0][:55]
            etiqueta = f"[{ag}] Paso {paso_num} · {estado} · {e.get('accion')}() → {obs}"

        ax.barh(y, 9.6, left=0.2, height=0.68, color=bg, edgecolor=fg, linewidth=1.1)
        ax.text(0.4, y, etiqueta, va="center", ha="left", fontsize=8.5, color="#17202A", family="DejaVu Sans")

    plt.tight_layout()
    ruta_png.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(ruta_png, dpi=150)
    plt.close(fig)


def main() -> None:
    if len(sys.argv) < 3:
        raise SystemExit("Uso: python agentes/agente/traza.py <salida_base_sin_ext> <traza1.jsonl> [traza2.jsonl ...]")
    salida_base = pathlib.Path(sys.argv[1])
    rutas = [pathlib.Path(p) for p in sys.argv[2:]]
    eventos = cargar_eventos(rutas)
    titulo = f"Trayectoria — {salida_base.name}"

    mmd = generar_mermaid(eventos, titulo=titulo)
    salida_base.with_suffix(".mmd").write_text(mmd, encoding="utf-8")
    renderizar_trayectoria_png(eventos, salida_base.with_suffix(".png"), titulo=titulo)
    print(f"Generados: {salida_base.with_suffix('.mmd')} y {salida_base.with_suffix('.png')}")


if __name__ == "__main__":
    main()

"""
Núcleo del agente ReAct implementado como máquina de estados finitos (Paso 3).

Estados emitidos en la traza JSONL:
INICIO -> DECIDIENDO -> VALIDANDO_CONTRATO -> (CONTRATO_INVALIDO | FINALIZADO |
EVALUANDO_POLITICA -> (ESPERANDO_APROBACION) -> (BLOQUEADO | LIMITE_ALCANZADO |
EJECUTANDO -> OBSERVANDO))
"""

from __future__ import annotations

import json
import pathlib
import time
from typing import Any

from .contrato import validar_decision
from .herramientas import Herramientas
from .modelos import Modelo
from .politica import Politica


class Agente:
    """Agente ReAct gobernado por contrato estructurado, política por rol y traza JSONL."""

    def __init__(
        self,
        nombre: str,
        modelo: Modelo,
        herramientas: Herramientas,
        politica: Politica,
        objetivo: str,
        traza_archivo: str | pathlib.Path,
    ) -> None:
        self.nombre = nombre
        self.modelo = modelo
        self.h = herramientas
        self.politica = politica
        self.traza_archivo = pathlib.Path(traza_archivo)
        self.historial: list[dict[str, str]] = [{"role": "user", "content": objetivo}]
        self.eventos: list[dict[str, Any]] = []
        self._t0: float = 0.0

    def _registrar(self, **campos: Any) -> None:
        evento = {
            "agente": self.nombre,
            "t_ms": round((time.perf_counter() - self._t0) * 1000, 1),
            **campos,
        }
        self.eventos.append(evento)

    def contexto_caracteres(self) -> int:
        """Tamaño acumulado del historial en caracteres (aprox. 4 caracteres por token)."""
        return sum(len(m["content"]) for m in self.historial)

    def ejecutar(self) -> str:
        """Ejecuta el bucle ReAct hasta respuesta final o agotamiento de pasos."""
        self._t0 = time.perf_counter()
        self._registrar(tipo="objetivo", estado="INICIO", texto=self.historial[0]["content"])
        conocidas = set(self.h.catalogo())

        for paso in range(1, self.politica.max_pasos + 2):
            d = self.modelo.decidir(self.historial)  # DECIDIENDO
            serializada = json.dumps(d, ensure_ascii=False) if isinstance(d, (dict, list)) else str(d)
            self.historial.append({"role": "assistant", "content": serializada})

            ok, motivo = validar_decision(d, conocidas)  # VALIDANDO_CONTRATO
            if not ok:
                obs = f"ERROR DE CONTRATO: {motivo}. Responda solo con el JSON del protocolo."
                self._registrar(
                    tipo="accion",
                    estado="CONTRATO_INVALIDO",
                    paso=paso,
                    pensamiento=str(d)[:200],
                    accion="(ninguna)",
                    args={},
                    observacion=obs,
                    bloqueada=True,
                )
            elif "final" in d:
                self._registrar(
                    tipo="final",
                    estado="FINALIZADO",
                    paso=paso,
                    pensamiento=d["pensamiento"],
                    texto=d["final"],
                    contexto_chars=self.contexto_caracteres(),
                )
                break
            else:
                accion = d["accion"]
                args = d.get("args", {})
                veredicto = self.politica.evaluar(accion, args, paso)  # EVALUANDO_POLITICA
                if veredicto.requirio_aprobacion:
                    self._registrar(
                        tipo="aprobacion",
                        estado="ESPERANDO_APROBACION",
                        paso=paso,
                        accion=accion,
                        aprobada=veredicto.permitido,
                    )

                if veredicto.permitido:
                    try:
                        obs = getattr(self.h, accion)(**args)  # EJECUTANDO
                    except Exception as exc:  # el error también es una observación
                        obs = f"ERROR: {type(exc).__name__}: {exc}"
                    self._registrar(
                        tipo="accion",
                        estado="OBSERVANDO",
                        paso=paso,
                        pensamiento=d["pensamiento"],
                        accion=accion,
                        args=args,
                        observacion=str(obs)[:600],
                        bloqueada=False,
                    )
                else:
                    obs = f"BLOQUEADO POR LA POLÍTICA: {veredicto.motivo}"
                    limite = "máximo" in veredicto.motivo
                    self._registrar(
                        tipo="accion",
                        estado="LIMITE_ALCANZADO" if limite else "BLOQUEADO",
                        paso=paso,
                        pensamiento=d["pensamiento"],
                        accion=accion,
                        args=args,
                        observacion=obs,
                        bloqueada=True,
                    )
                    if limite:
                        break

            self.historial.append({"role": "user", "content": f"Observación: {obs}"})  # OBSERVANDO -> DECIDIENDO

        self.traza_archivo.parent.mkdir(parents=True, exist_ok=True)
        with self.traza_archivo.open("w", encoding="utf-8") as f:
            for e in self.eventos:
                f.write(json.dumps(e, ensure_ascii=False) + "\n")

        return str(self.eventos[-1].get("texto", "(sin respuesta final)"))

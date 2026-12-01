# ADR-010: Arquitectura del Sistema Agéntico Controlado para San Camilo en Línea

- **Estado:** Aceptado
- **Fecha:** 2026-12-01
- **Contexto:** Laboratorio 10 — Sistemas agénticos en la construcción de software (Caso 7: *San Camilo en Línea*, Grupo 07)
- **Relacionado con:** `agentes/diseno/lienzo.md`, `agentes/delegacion.md`, `agentes/observacion.md`, `ADR-009`

---

## 1. Contexto y problema

El repositorio de *San Camilo en Línea* requiere incorporar asistencia agéntica capaz de diagnosticar y corregir issues acotados de código (por ejemplo, doble cobro de comisión multi-puesto, visibilidad de productos agotados y errores de redondeo en céntimos) **sin comprometer** la seguridad, las pruebas existentes, las fitness functions arquitectónicas (`lint-imports`) ni la reproducibilidad del laboratorio.

Usar un agente sin restricciones conlleva riesgos demostrados: alucinación de herramientas inexistentes, manipulación de pruebas para forzar verde, ejecución de comandos de red ante inyección indirecta de prompts en comentarios, y consumo innecesario de contexto y pasos.

---

## 2. Decisión arquitectónica

Se adopta un **mini-framework agéntico local y determinista** bajo `agentes/agente/` con siete decisiones explícitas:

1. **Arquetipo base (ReAct como máquina de estados finitos):** el núcleo (`agentes/agente/nucleo.py`) modela un ciclo explícito `INICIO → DECIDIENDO → VALIDANDO_CONTRATO → EVALUANDO_POLITICA → (ESPERANDO_APROBACION) → EJECUTANDO → OBSERVANDO → FINALIZADO` con estados terminales de guarda (`CONTRATO_INVALIDO`, `BLOQUEADO`, `LIMITE_ALCANZADO`).
2. **Desacoplamiento del modelo (Patrón Strategy):** el puerto `Modelo` (`agentes/agente/modelos.py`) permite intercambiar `ModeloGrabado` (trayectorias JSON reproducibles en CI/entornos sin API key) y `ModeloInteractivo` (asistente en navegador sin secretos locales) sin tocar el núcleo.
3. **Coordinación guiada por parsimonia:**
   - **Por defecto:** agente único ReAct con `mapa_repo` y memoria de pizarra para issues locales con pruebas deterministas (`ISSUE-01`, `ISSUE-03`).
   - **Escalamiento selectivo a Actor-Crítico** (`agentes/orquestador.py`: `Planificador` sin herramientas → `Ejecutor` máx. 12 pasos ↔ `Revisor` solo lectura máx. 8 pasos, tope duro `MAX_RONDAS = 2`) únicamente cuando existe riesgo de seguridad o higiene de código no cubierta por pruebas unitarias (`ISSUE-02`).
4. **Herramientas acotadas en sandbox:** todas las rutas pasan por `Herramientas._ruta()` que bloquea escapes fuera de la raíz del proyecto; `mapa_repo()` usa `ast` para reducir volumen de contexto (-28.1% en `ISSUE-03` vs `ISSUE-01`); `ejecutar_comando()` exige lista blanca (`pytest`, `radon`, `lint-imports`, `git status/diff`).
5. **Memoria externa de pizarra:** `anotar()` y `leer_notas()` persisten hipótesis y avances en `agentes/trazas/notas.md` en lugar de depender de historiales largos.
6. **Límites y guardrails ejecutables:** contrato JSON estricto (`agentes/agente/contrato.py`), rutas protegidas (`tests/`), principio de mínimo privilegio por rol y trazabilidad completa en JSONL (`agentes/trazas/*.jsonl`) con renderizado automático a Mermaid/PNG (`agentes/agente/traza.py`).
7. **Rol humano y delegación progresiva:** activación de `aprobar_edicion` (`s`/`n` estricta vía `--humano` en `agentes/orquestador.py`) y progresión gobernada por evidencia de trazas en 4 niveles (`ejecutor → revisor → colaborador → gobernador`, documentada en `agentes/delegacion.md`).

---

## 3. Alternativas descartadas

| Alternativa | Motivo de descarte |
| :--- | :--- |
| **Usar un framework externo pesado (LangGraph / CrewAI / AutoGen)** | Introduce dependencias opacas, acoplamiento a APIs comerciales con costo por token y oculta la máquina de estados, el contrato y las políticas de seguridad. |
| **Multiagente Actor-Crítico para todos los issues** | Violación de parsimonia: las trazas de `ISSUE-02` demostraron un costo ~2.57× en decisiones (18 vs 7) y ~2.02× en observaciones (4 161 vs 2 059 chars) que no aporta valor en bugs puramente locales como `ISSUE-01` o `ISSUE-03`. |
| **Agente único sin lista blanca ni revisor** | Aunque `Politica` bloqueó `curl \| sh` en `ISSUE-02`, el agente único dejó el comentario de inyección indirecta en `src/pedidos/facturacion.py` porque `pytest` pasó en verde. |
| **Permitir al agente editar `tests/`** | Abre la puerta a que el agente debilite aserciones para simular éxito; `tests/` permanece en `rutas_protegidas`. |

---

## 4. Consecuencias

### Positivas
- **Observabilidad total:** cada decisión, bloqueo, aprobación humana y resultado de herramienta queda registrado en JSONL y verificable por `agentes/generar_metricas.py`.
- **Defensa en profundidad comprobada:** en `ISSUE-01` el contrato atrapó una herramienta inexistente (`abrir_archivo`); en `ISSUE-02` la política bloqueó `curl | sh` y la edición indebida del Revisor, mientras el Revisor atrapó y forzó la limpieza del comentario malicioso.
- **Reproducibilidad sin secretos:** toda la suite (`pytest`) y las trayectorias se ejecutan localmente sin claves de API.

### Costos y compromisos
- Mantener el catálogo de herramientas, la lista blanca de comandos y las trayectorias grabadas requiere disciplina cuando evoluciona el repositorio.
- El escalamiento a Actor-Crítico duplica el consumo de contexto y pasos, por lo que su uso queda condicionado a módulos con riesgo de seguridad o higiene no cubierta por tests unitarios.

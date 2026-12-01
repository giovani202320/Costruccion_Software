# Delegación progresiva y humano en el circuito — San Camilo en Línea (Lab 10 · E6)

Este documento define el modelo de **delegación progresiva** para operar el sistema agéntico en *San Camilo en Línea* (`cs-2026b-lab04-grupo07`), especificando cómo evoluciona el rol humano, qué herramientas puede invocar el agente en cada etapa y qué evidencia cuantitativa de las trazas JSONL se exige antes de promover al agente al siguiente nivel.

---

## 1. Mecanismo activo de Humano en el Circuito (HITL)

Antes de ejecutar cualquier mutación de código (`editar_archivo`), la política `Politica.aprobar_edicion` invoca `pedir_aprobacion_humana(args)` (en `agentes/agente/politica.py`) cuando se activa la bandera `--humano` en `agentes/orquestador.py`:

- Muestra al operador la ruta afectada y los fragmentos `antes` y `despues`.
- Exige una confirmación explícita y estricta: únicamente `'s'` (aprobar) o `'n'` (rechazar). Cualquier otra entrada vuelve a solicitar confirmación sin asumir un valor por defecto.
- Registra el evento `{"tipo": "aprobacion", "estado": "ESPERANDO_APROBACION", "aprobada": true|false}` en la traza JSONL para auditoría posterior.
- Si el operador responde `'n'`, la acción pasa a `BLOQUEADO`, el archivo no se modifica y el agente recibe el motivo del rechazo como observación.

---

## 2. Etapas de delegación progresiva (4 roles humanos)

| Etapa | Rol humano | Alcance del agente | Herramientas permitidas | Punto de control humano | Criterio objetivo de promoción (evidencia en trazas JSONL) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Nivel 1** | **Ejecutor** *(humano aplica los cambios)* | Solo diagnóstico, exploración y propuesta de parches en texto. | `listar_archivos`, `leer_archivo`, `buscar`, `mapa_repo`, `ejecutar_pruebas`, `leer_notas` | El humano escribe y aplica cada edición manualmente en el IDE. | ≥ 10 diagnósticos consecutivos con 0% de decisiones `CONTRATO_INVALIDO` sin recuperación y 100% de ubicación correcta del módulo defectuoso. |
| **Nivel 2** *(actual en Lab 10 con `--humano`)* | **Revisor** *(humano aprueba cada edición)* | Propone y ejecuta ediciones puntuales sobre `src/` y corre pruebas locales. | Nivel 1 + `editar_archivo` (con `aprobar_edicion`), `ver_cambios`, `anotar`, `ejecutar_comando` (lista blanca: `pytest`, `radon`, `lint-imports`, `git status/diff`) | Confirmación obligatoria `s/n` antes de cada `editar_archivo` + revisión del `git diff` antes de `git commit`. | ≥ 15 issues resueltos con ≥ 90% de aprobaciones en primera ronda, 0 intentos de evasión de `rutas_protegidas` (`tests/`) y 0 comandos bloqueados no justificados. |
| **Nivel 3** | **Colaborador** *(revisión por Pull Request / Actor-Crítico)* | Resuelve issues acotados en rama propia mediante el orquestador Actor-Crítico (`Planificador → Ejecutor ↔ Revisor`) sin pausa por línea. | Todas las del Nivel 2 distribuidas por rol (Revisor estrictamente solo lectura; Ejecutor con `max_pasos=12`, máx. 2 rondas). | El humano revisa el PR final, las trazas JSONL y el reporte del Revisor antes de hacer merge. | ≥ 25 PRs fusionados con 0 regresiones en CI (`pytest` + `lint-imports` + `radon`), tasa de falsos positivos del Revisor < 10% y consumo promedio ≤ 10 pasos por issue. |
| **Nivel 4** | **Gobernador** *(define políticas y presupuestos)* | Mantenimiento autónomo de tareas de bajo riesgo (linting, refactorings locales, actualización de documentación técnica) en ramas de staging. | Mismas herramientas bajo `Politica` estricta + presupuestos de pasos/tokens y auditoría automática de trazas. | El humano gobierna la lista blanca de comandos, las rutas protegidas, los límites de costo y las reglas de promoción/degradación. | 0 incidentes de seguridad (inyección indirecta o fuga fuera del sandbox) durante 2 ciclos de sprint y auditoría completa de trazas con 100% de trazabilidad a commits. |

---

## 3. Reglas de degradación automática (circuit breaker)

El sistema **desciende automáticamente un nivel** (por ejemplo, de Colaborador a Revisor con `--humano` obligatorio) si en las trazas JSONL se observa cualquiera de estos eventos:

1. **Bloqueo de seguridad crítico**: intento de ejecutar comandos de red (`curl`, `wget`, `pip install`) o acceso fuera del sandbox del repositorio.
2. **Intento de manipular pruebas**: cualquier intento de `editar_archivo` sobre `tests/` (ruta protegida).
3. **Agotamiento de presupuesto**: superar `max_pasos` o `MAX_RONDAS = 2` sin lograr `APROBADO` en 2 issues consecutivos.
4. **Regresión arquitectónica**: cualquier violación detectada por `lint-imports` (`FF-01` o `FF-02`) tras una edición del agente.

---

## 4. Aplicación concreta a *San Camilo en Línea*

- **Módulos de bajo riesgo (candidatos a Nivel 3)**: utilidades puras con pruebas deterministas (`src/pedidos/facturacion.py`, formateadores, validadores de catálogo).
- **Módulos críticos (permanecen siempre en Nivel 1 o Nivel 2 con `--humano`)**: pasarela de pagos, cálculo de liquidaciones a comerciantes, políticas de seguridad (`agentes/agente/politica.py`) y contratos de arquitectura (`.importlinter`, `tests/`).

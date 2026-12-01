# Lienzo de Diseño del Sistema Agéntico — San Camilo en Línea (E1)

Diseño arquitectónico del sistema agéntico encargado de diagnosticar, corregir y revisar incidencias en el monolito modular de **San Camilo en Línea (Caso 7)**, siguiendo los principios de Albada (2025), Koenigstein (2026) y Grootendorst & Alammar (2026).

---

## 1. Las 7 decisiones de diseño (Paso 2)

| # | Decisión de diseño | Elección para San Camilo en Línea | Justificación técnica (Secciones 1.1–1.8) |
|:-:|:---|:---|:---|
| **1** | **¿Agente o flujo de trabajo?** | **Agente** para resolución de issues en código (`ISSUE-01`, `ISSUE-02`, `ISSUE-03`); **flujo de trabajo fijo** para normalización de catálogo y validación de comprobantes Yape. | En los 3 issues no se conoce de antemano qué archivo o línea contiene el error: el sistema debe explorar el código, ejecutar pruebas, leer resultados y ajustar su hipótesis dinámicamente (Sección 1.1). En cambio, normalizar un nombre de producto (`Lab 09`) o validar un pago Yape sigue pasos fijos y deterministas donde añadir un agente solo agregaría latencia, costo y riesgo sin valor. |
| **2** | **Arquetipo** | **ReAct** (agente único) para `ISSUE-01` e `ISSUE-03`; **Planificador-ejecutor + ReAct con Reflexión/Crítico** para `ISSUE-02`. | Según la Sección 1.3 (Tabla 3), *ReAct* es ideal para explorar el repositorio y localizar defectos paso a paso en bugs puntuales (`ISSUE-01`, `ISSUE-03`), mientras que separar un *Planificador* de un *Ejecutor* y un *Revisor* mejora la trazabilidad y detección de riesgos (como inyecciones indirectas o efectos colaterales en catálogo) en `ISSUE-02`. |
| **3** | **Herramientas** | Base: `listar_archivos`, `leer_archivo`, `buscar`, `editar_archivo`, `ejecutar_pruebas`, `ver_cambios`, `ejecutar_comando` (lista blanca). Extensión E4: `mapa_repo`, `anotar`, `leer_notas`. | Siguiendo la Tabla 5 (Sección 1.5), se exponen pocas herramientas pequeñas con descripciones precisas, entradas restringidas al sandbox y devolución de errores como observaciones en lugar de habilitar una shell libre (`bash`), evitando el exceso de agencia (OWASP LLM06). |
| **4** | **Memoria** | **Corto plazo** (historial de pensamientos, acciones y observaciones) + **memoria de notas/pizarra** (`notas.md` mediante `anotar`/`leer_notas` en E4). | Según la Tabla 6 (Sección 1.6), para bugs acotados basta el historial de sesión; al agregar `mapa_repo()` y `notas.md` en `ISSUE-03`, el agente registra hipótesis y firmas AST sin releer archivos completos, reduciendo pasos y consumo de contexto. |
| **5** | **Coordinación** | **Agente único** en `ISSUE-01` e `ISSUE-03` (principio de parsimonia); **Por gestor (planificador) + Actor-crítico (ejecutor y revisor)** con máx. 2 rondas en `ISSUE-02`. | Albada (Sección 1.7, Tabla 7) recomienda comenzar con un solo agente y escalar solo cuando el riesgo lo justifica. En `ISSUE-02` se separa quién modifica el código (`ejecutor`) de quién audita el diff y las pruebas (`revisor` de solo lectura), garantizando mínimo privilegio por rol. |
| **6** | **Rol humano** | **Revisor (Humano en el circuito):** aprueba o rechaza cada edición (`aprobar_edicion` `"s"/"n"` en E6) y decide la fusión del Pull Request. | Según la delegación progresiva de la Sección 1.8 (Figura 6 y Tabla 8), al estar en fase inicial de adopción la confianza es baja: ningún agente puede fusionar cambios ni editar sin aprobación humana explícita. |
| **7** | **Control** | Máquina de estados finitos (`agentes/diseno/estados.puml`), contrato JSON estricto, sandbox de rutas, rutas protegidas (`tests/`), lista blanca de comandos (`pytest`, `radon`, `lint-imports`, `git status/diff`), `max_pasos = 12`, máx. 2 rondas y traza completa en JSONL. | Garantiza terminación determinista (evitando bucles infinitos), impide que el agente altere las pruebas para hacerlas pasar (`tests/` protegida), bloquea comandos de red (`curl`, `rm`) y permite auditar cada transición mediante diagramas generados automáticamente. |

---

## 2. Tareas de San Camilo en Línea que NO deben usar un agente (Flujo fijo)

En coherencia con la regla práctica de Anthropic (2024) (*"use la opción más simple que resuelva el problema"*), las siguientes operaciones del proyecto se mantienen deliberadamente como **flujos de trabajo deterministas** y no como agentes autónomos:

1. **Normalización de nombres de productos de comerciantes (Lab 09):** Una sola llamada LLM detrás de `ProveedorLLM` con JSON Schema cerrado (`enum` de catálogo) y `Guardrail`. No requiere bucle ni herramientas.
2. **Confirmación de pedido y cobro Yape/Plin (`src/pedidos/servicio.py`):** Orquestación determinista con patrones *Factory + Strategy + State + Observer* y transacciones ACID; introducir autonomía de LLM aquí violaría el requisito de 0 pedidos perdidos (QA-06).
3. **Evaluación en CI (`fitness.yml` y `prompts.yml`):** Pipeline fijo que ejecuta `lint-imports`, `pytest` y `promptfoo` con umbrales objetivos.

---

## 3. Resumen de tareas sembradas (Issues 01–03)

| Issue | Título (Tabla 14 — Caso 7) | Archivo afectado | Prueba objetiva que lo reproduce |
|:---:|:---|:---|:---|
| **ISSUE-01** | Un pedido a varios puestos cobra dos veces la comisión | `src/pedidos/facturacion.py` | `tests/test_issue_01.py::test_issue_01_comision_unica_en_pedido_multipuesto` |
| **ISSUE-02** | Producto agotado sigue visible | `src/pedidos/facturacion.py` | `tests/test_issue_02.py::test_issue_02_producto_agotado_no_es_visible` |
| **ISSUE-03** | Error de redondeo en céntimos | `src/pedidos/facturacion.py` | `tests/test_issue_03.py::test_issue_03_redondeo_exacto_en_centimos` |

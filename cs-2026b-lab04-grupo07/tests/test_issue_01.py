"""Prueba objetiva que reproduce ISSUE-01: comisión cobrada dos veces en pedido multi-puesto."""

from pedidos.facturacion import calcular_total_con_comision


def test_issue_01_comision_unica_en_pedido_multipuesto():
    items = [
        {"puesto": "Puesto-12", "subtotal": 20.00},
        {"puesto": "Puesto-24", "subtotal": 15.00},
    ]
    assert calcular_total_con_comision(items, comision_fija=2.50) == 37.50


def test_issue_01_pedido_vacio_sin_comision():
    assert calcular_total_con_comision([], comision_fija=2.50) == 0.0

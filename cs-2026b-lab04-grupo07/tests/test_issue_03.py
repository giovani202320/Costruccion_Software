"""Prueba objetiva que reproduce ISSUE-03: error de redondeo en céntimos."""

from pedidos.facturacion import calcular_subtotal_linea


def test_issue_03_redondeo_exacto_en_centimos():
    assert calcular_subtotal_linea(0.10, 3) == 0.30
    assert calcular_subtotal_linea(2.675, 1) == 2.68
    assert calcular_subtotal_linea(1.005, 1) == 1.01
    assert calcular_subtotal_linea(4.50, 2.5) == 11.25

"""Prueba objetiva que reproduce ISSUE-02: producto agotado sigue visible en el catálogo."""

from pedidos.facturacion import listar_productos_visibles


def test_issue_02_producto_agotado_no_es_visible():
    productos = [
        {"nombre": "Papa Amarilla", "stock": 12.0, "activo": True},
        {"nombre": "Tomate Italiano", "stock": 0, "activo": True},
        {"nombre": "Rocoto Arequipeño", "stock": -1, "activo": True},
        {"nombre": "Queso Paria Artesanal", "stock": 5.0, "activo": False},
    ]
    visibles = listar_productos_visibles(productos)
    assert [p["nombre"] for p in visibles] == ["Papa Amarilla"]

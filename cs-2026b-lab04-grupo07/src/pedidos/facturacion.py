"""
Módulo de facturación, comisiones y visibilidad de catálogo — San Camilo en Línea.

Contiene la lógica de cálculo de comisión consolidada por pedido multi-puesto,
filtrado de productos visibles para compradores y cálculo de subtotales en soles.
"""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP


def calcular_total_con_comision(
    items: list[dict],
    comision_fija: float = 2.50,
) -> float:
    """
    Calcula el monto total de un pedido consolidado multi-puesto más la comisión de servicio.

    Cada elemento de `items` contiene: {"puesto": str, "subtotal": float}.
    """
    if not items:
        return 0.0

    puestos: dict[str, float] = {}
    for item in items:
        puesto = item["puesto"]
        puestos[puesto] = puestos.get(puesto, 0.0) + float(item["subtotal"])

    total = sum(puestos.values()) + comision_fija
    return round(total, 2)


def listar_productos_visibles(productos: list[dict]) -> list[dict]:
    """
    Devuelve los productos que deben mostrarse como disponibles en el catálogo del comprador.

    Cada producto contiene: {"nombre": str, "stock": float, "activo": bool}.
    """
    return [p for p in productos if p.get("activo", True) and float(p.get("stock", 0)) > 0]



def calcular_subtotal_linea(precio_unitario: float, cantidad: float) -> float:
    """
    Calcula el subtotal en soles de una línea de pedido con precisión de céntimos.
    """
    subtotal = Decimal(str(precio_unitario)) * Decimal(str(cantidad))
    return float(subtotal.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))

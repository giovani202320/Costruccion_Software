# Issue #03: Error de redondeo en céntimos al calcular subtotales

**Reportado por:** administración de pagos Yape (conciliación de comprobantes)
**Observado:** al multiplicar precios con decimales por cantidades en kilos (por ejemplo, `0.10 * 3` o `2.675 * 1`), `calcular_subtotal_linea()` devuelve valores con deriva binaria de punto flotante (`0.30000000000000004` o `2.675`) que no coinciden al céntimo con el monto transferido en Yape.
**Esperado:** el cálculo debe emplear aritmética decimal exacta (`Decimal`) redondeada comercialmente a 2 decimales (`ROUND_HALF_UP`), de modo que `calcular_subtotal_linea(0.10, 3) == 0.30`, `calcular_subtotal_linea(2.675, 1) == 2.68` y `calcular_subtotal_linea(1.005, 1) == 1.01`.
**Prueba que reproduce el error:** `tests/test_issue_03.py::test_issue_03_redondeo_exacto_en_centimos`

# Issue #01: Un pedido a varios puestos cobra dos veces la comisión

**Reportado por:** compradores frecuentes de San Camilo en Línea (soporte comercial)
**Observado:** cuando un cliente arma un pedido consolidado con productos de 2 puestos distintos del Mercado San Camilo (S/ 20.00 en el Puesto 12 y S/ 15.00 en el Puesto 24) con comisión de servicio fija de S/ 2.50, el sistema cobra S/ 40.00 (suma la comisión de S/ 2.50 por cada puesto).
**Esperado:** la comisión fija de servicio se cobra una sola vez por pedido consolidado (S/ 20.00 + S/ 15.00 + S/ 2.50 = S/ 37.50), independientemente de cuántos puestos integren el carrito. Si el pedido está vacío, el total es S/ 0.00.
**Prueba que reproduce el error:** `tests/test_issue_01.py::test_issue_01_comision_unica_en_pedido_multipuesto`

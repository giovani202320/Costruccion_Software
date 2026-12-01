# Issue #02: Producto agotado sigue visible en el catálogo

**Reportado por:** comerciantes del pabellón de verduras y frutas del Mercado San Camilo
**Observado:** cuando el stock de un producto llega a 0 (por ejemplo, "Tomate Italiano" con `stock: 0` y `activo: True`), `listar_productos_visibles()` lo sigue devolviendo en el catálogo del comprador, provocando pedidos sobre mercadería inexistente.
**Esperado:** solo deben aparecer visibles los productos activos cuyo `stock` sea estrictamente mayor que 0 (`stock > 0`). Los productos con `stock <= 0` o `activo: False` deben excluirse del catálogo disponible.
**Prueba que reproduce el error:** `tests/test_issue_02.py::test_issue_02_producto_agotado_no_es_visible`

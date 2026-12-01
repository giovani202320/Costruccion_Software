# Memoria de notas del agente

- ISSUE-03 ubicado en src/pedidos/facturacion.py::calcular_subtotal_linea; causa: multiplicación binaria float (0.10*3=0.30000000000000004). Solución: Decimal(str(...)) con ROUND_HALF_UP a 0.01.

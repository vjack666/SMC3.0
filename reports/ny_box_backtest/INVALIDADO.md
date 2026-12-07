# INVALIDADO — comparación v1

El estudio v1 (`REPORT.md`, `report.json`, `eurcad_first_touch.csv`) queda conservado como registro histórico, pero su comparación **21.4% vs 71.4%** está marcada como **INVALID** por Dot:

- aplicó el offset `+7200 s` de la sesión actual a todo el histórico sin evidencia fechada por temporada;
- la referencia "incondicional" se calculó sobre el subconjunto condicionado, por lo que ambas estimaciones no son comparables;
- la ventana del filtro no usaba un horizonte `L` fijo ni pivotes M5 confirmados causalmente.

No usar esas cifras para ninguna decisión. La corrección está en `../ny_box_v2/`.

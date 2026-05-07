# ecommerce-pipeline

Prueba técnica – Desarrollador Python (Enfoque en Tinybird)

Pipeline de validación y métricas para eventos de e-commerce en tiempo real.

---

## Estructura del proyecto

```
ecommerce-pipeline/
├── src/
│   ├── __init__.py
│   ├── validator.py      # Parte 1 – validación de eventos
│   ├── metrics.py        # Parte 2 – cálculo de métricas
│   └── api.py            # Parte 3 – get_metrics() con filtros
├── tests/
│   ├── conftest.py       # fixtures compartidos
│   ├── test_validator.py
│   ├── test_metrics.py
│   └── test_api.py
├── design/
│   └── tinybird_design.md  # Parte 4 – diseño en Tinybird
├── requirements.txt
└── README.md
```

---

## Instalación

```bash
# Clonar y entrar al proyecto
git clone https://github.com/jquispa1/ecommerce-pipeline.git
cd ecommerce-pipeline

# Instalar dependencias (solo pytest)
pip install -r requirements.txt
```

---

## Correr los tests

```bash
# Todos los tests con detalle
pytest tests/ -v

# Con reporte de cobertura
pytest tests/ -v --cov=src --cov-report=term-missing

# Solo una parte específica
pytest tests/test_validator.py -v
pytest tests/test_metrics.py -v
pytest tests/test_api.py -v
```

---

## Uso directo

### Parte 1 – Validar eventos

```python
from src.validator import validate_events

events = [
    {
        "event_id": "evt_001",
        "user_id": "u_123",
        "event_type": "purchase",
        "product_id": "p_10",
        "timestamp": "2026-05-01T10:00:00Z",
        "price": 99.9,
        "country": "CO",
    },
    {
        "event_id": "evt_002",
        "user_id": "u_456",
        "event_type": "product_view",
        "product_id": "p_20",
        "timestamp": "2026-05-01T11:00:00Z",
        "price": 0,
        "country": "CR",
    },
]

result = validate_events(events)
print(result)
# {
#   "total_events": 2,
#   "valid_events": 2,
#   "invalid_events": 0,
#   "duplicated_events": 0,
#   "valid_events_list": [...],
#   ...
# }
```

### Parte 2 – Calcular métricas

```python
from src.metrics import calculate_metrics

metrics = calculate_metrics(result["valid_events_list"])
print(metrics)
# {
#   "total_revenue": 99.9,
#   "purchases": 1,
#   "unique_users": 2,
#   "conversion_rate": 0.0,
#   "top_products": [{"product_id": "p_10", "purchase_count": 1}]
# }
```

### Parte 3 – API con filtros

```python
from src.api import get_metrics

# Sin filtros
result = get_metrics(events)

# Filtrado por país
result = get_metrics(events, country="CO")

# Filtrado por rango de fechas
result = get_metrics(
    events,
    from_date="2026-05-01T00:00:00Z",
    to_date="2026-05-31T23:59:59Z",
)

# Combinado
result = get_metrics(
    events,
    country="CO",
    from_date="2026-05-01T00:00:00Z",
    to_date="2026-05-31T23:59:59Z",
)

print(result)
# {
#   "filters": { "country": "CO", "from_date": "...", "to_date": "..." },
#   "validation": { "total_events": 1, "valid_events": 1, ... },
#   "metrics": { "total_revenue": 99.9, "purchases": 1, ... }
# }
```

---

## Validaciones implementadas (Parte 1)

| Regla | Descripción |
|---|---|
| `event_id` requerido | El campo no puede ser nulo ni vacío |
| `user_id` requerido | El campo no puede ser nulo ni vacío |
| `event_type` válido | Debe ser `product_view`, `add_to_cart` o `purchase` |
| `timestamp` válido | Debe ser formato ISO 8601 parseable |
| `purchase` → `price > 0` | Los eventos de compra deben tener precio positivo |
| Duplicados por `event_id` | Eventos con el mismo ID se contabilizan separados |

---

## Decisiones técnicas

**Sin dependencias externas para la lógica principal**
Todo el pipeline (Partes 1, 2 y 3) usa únicamente stdlib de Python:
`datetime`, `collections.Counter`, y `typing`. Esto facilita el despliegue
y evita conflictos de versiones.

**Orden: filtrar → validar → calcular**
En `get_metrics()` primero se filtra por país/fecha para reducir el dataset,
luego se valida para detectar inválidos y duplicados, y finalmente se calculan
las métricas. Invertir este orden desperdiciaría ciclos validando eventos que
nunca se usarán.

**`argMax` para deduplicación en Tinybird**
En el pipe `get_metrics` se usa `argMax(campo, timestamp)` en lugar de `FINAL`
para deduplicar eventos en tiempo de consulta. Es más eficiente porque no
bloquea los merges del engine y garantiza los datos más recientes por `event_id`.

---

## Diseño en Tinybird (Parte 4)

Ver [`design/tinybird_design.md`](design/tinybird_design.md) para:
- Schema completo de la Data Source (`ReplacingMergeTree`)
- Los 4 pipes con SQL real de Tinybird
- Estrategia de deduplicación en 3 capas
- Escalado con Materialized Views y Copy Pipes

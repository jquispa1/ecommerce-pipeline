# Parte 4 – Diseño en Tinybird

## 1. Modelado de la Data Source

Se crea una única Data Source llamada `ecommerce_events` que recibe todos los eventos del pipeline.

### Schema

```sql
-- ecommerce_events.datasource

DESCRIPTION >
    Eventos de e-commerce en tiempo real: product_view, add_to_cart, purchase.

SCHEMA >
    `event_id`    String                 `json:$.event_id`,
    `user_id`     String                 `json:$.user_id`,
    `event_type`  LowCardinality(String) `json:$.event_type`,
    `product_id`  String                 `json:$.product_id`,
    `timestamp`   DateTime               `json:$.timestamp`,
    `price`       Float32                `json:$.price`,
    `country`     LowCardinality(String) `json:$.country`

ENGINE "ReplacingMergeTree"
ENGINE_SORTING_KEY "event_id, timestamp"
ENGINE_PARTITION_KEY "toYYYYMM(timestamp)"
```

### Decisiones de diseño

**`ReplacingMergeTree` como engine**
Permite que ClickHouse fusione filas con el mismo `event_id` durante los merges en background,
conservando solo la versión más reciente (por `timestamp`). Es la forma nativa de manejar
duplicados a nivel de storage sin lógica adicional en el pipeline.

**`LowCardinality(String)` para `event_type` y `country`**
Ambos campos tienen baja cardinalidad: solo 3 tipos de evento y ~200 países posibles.
`LowCardinality` aplica compresión de diccionario internamente, reduciendo el tamaño en disco
y acelerando los `GROUP BY` y `WHERE` sobre estos campos.

**`ENGINE_PARTITION_KEY "toYYYYMM(timestamp)"`**
Particionar por mes permite que ClickHouse descarte particiones enteras cuando las queries
incluyen filtros de fecha (partition pruning). Para un volumen alto de eventos, esto reduce
drásticamente el I/O de disco en consultas históricas.

**`ENGINE_SORTING_KEY "event_id, timestamp"`**
La clave de ordenación define el índice primario de ClickHouse. Ordenar por `event_id` primero
permite que `ReplacingMergeTree` identifique y fusione duplicados eficientemente. `timestamp`
como segundo campo optimiza las queries de rango temporal dentro del mismo evento.

---

## 2. Pipes

Se crean 4 pipes, cada uno con una responsabilidad clara.

### Pipe 1: `revenue_metrics`

Calcula ingresos totales y conteo de compras, con filtros opcionales.

```sql
NODE filtered
SQL >
    %
    SELECT *
    FROM ecommerce_events
    WHERE event_type = 'purchase'
    {% if defined(country) %}
      AND country = {{ String(country) }}
    {% end %}
    {% if defined(from_date) %}
      AND timestamp >= {{ DateTime(from_date) }}
    {% end %}
    {% if defined(to_date) %}
      AND timestamp <= {{ DateTime(to_date) }}
    {% end %}

NODE metrics
SQL >
    SELECT
        sum(price)    AS total_revenue,
        count()       AS purchases,
        uniq(user_id) AS unique_buyers
    FROM filtered
```

### Pipe 2: `conversion_funnel`

Calcula la tasa de conversión: usuarios que compraron / usuarios que vieron productos.

```sql
NODE viewers
SQL >
    SELECT uniq(user_id) AS users_viewed
    FROM ecommerce_events
    WHERE event_type = 'product_view'

NODE buyers
SQL >
    SELECT uniq(user_id) AS users_purchased
    FROM ecommerce_events
    WHERE event_type = 'purchase'

NODE result
SQL >
    SELECT
        viewers.users_viewed                                      AS unique_viewers,
        buyers.users_purchased                                    AS unique_buyers,
        buyers.users_purchased / nullIf(viewers.users_viewed, 0) AS conversion_rate
    FROM viewers
    CROSS JOIN buyers
```

### Pipe 3: `top_products`

Ranking de productos por número de compras.

```sql
NODE ranked
SQL >
    %
    SELECT
        product_id,
        count()    AS purchase_count,
        sum(price) AS product_revenue
    FROM ecommerce_events
    WHERE event_type = 'purchase'
    {% if defined(country) %}
      AND country = {{ String(country) }}
    {% end %}
    GROUP BY product_id
    ORDER BY purchase_count DESC
    LIMIT {{ Int32(limit, 10) }}
```

### Pipe 4: `get_metrics` (endpoint principal)

Endpoint unificado con deduplicación explícita y todos los filtros opcionales.

```sql
NODE deduplicated
SQL >
    SELECT
        event_id,
        argMax(user_id,    timestamp) AS user_id,
        argMax(event_type, timestamp) AS event_type,
        argMax(product_id, timestamp) AS product_id,
        argMax(timestamp,  timestamp) AS timestamp,
        argMax(price,      timestamp) AS price,
        argMax(country,    timestamp) AS country
    FROM ecommerce_events
    GROUP BY event_id

NODE filtered
SQL >
    %
    SELECT *
    FROM deduplicated
    WHERE 1=1
    {% if defined(country) %}
      AND country = {{ String(country) }}
    {% end %}
    {% if defined(from_date) %}
      AND timestamp >= {{ DateTime(from_date) }}
    {% end %}
    {% if defined(to_date) %}
      AND timestamp <= {{ DateTime(to_date) }}
    {% end %}

NODE metrics
SQL >
    SELECT
        sumIf(price, event_type = 'purchase')
            AS total_revenue,
        countIf(event_type = 'purchase')
            AS purchases,
        uniq(user_id)
            AS unique_users,
        uniqIf(user_id, event_type = 'purchase') /
            nullIf(uniqIf(user_id, event_type = 'product_view'), 0)
            AS conversion_rate
    FROM filtered
```

---

## 3. Estrategia de deduplicación

Se implementan tres capas de defensa complementarias:

### Capa 1 — En ingesta (script Python)

Antes de enviar eventos a Tinybird, el script de validación (Parte 1) detecta y descarta
duplicados por `event_id`. Es la capa más barata porque elimina duplicados antes de que
lleguen al sistema.

### Capa 2 — Engine (`ReplacingMergeTree`)

ClickHouse fusiona filas duplicadas por `event_id` durante los merges en background.
Esta capa es asíncrona: durante el periodo entre inserciones y el merge pueden coexistir
duplicados temporalmente en la tabla.

### Capa 3 — En el pipe (deduplicación explícita con `argMax`)

Para garantía total en tiempo de consulta, el pipe `get_metrics` aplica deduplicación
explícita antes de calcular métricas usando `argMax(campo, timestamp)`, que retorna el valor
del campo correspondiente al timestamp más alto — equivale a quedarse con la versión más
reciente del evento. Es más eficiente que `FINAL` porque no bloquea merges.

**Recomendación de producción:** Capa 1 + Capa 3. La Capa 2 es un beneficio adicional del
engine elegido, no una garantía en tiempo real.

---

## 4. Estrategia de escalado

### Materialized Views

Pre-agregar métricas en tiempo de ingesta para no recalcularlas en cada consulta:

```sql
NODE daily_agg
SQL >
    SELECT
        toDate(timestamp) AS date,
        country,
        sum(price)        AS daily_revenue,
        count()           AS daily_purchases
    FROM ecommerce_events
    WHERE event_type = 'purchase'
    GROUP BY date, country

TYPE materialized
DATASOURCE revenue_by_day
```

### Ingesta via Events API

```python
import httpx, json

def send_events_batch(events: list[dict], token: str) -> None:
    ndjson = "\n".join(json.dumps(e) for e in events)
    httpx.post(
        "https://api.tinybird.co/v0/events?name=ecommerce_events",
        headers={"Authorization": f"Bearer {token}"},
        content=ndjson,
    )
```

### Copy Pipes para reportes pesados

Para métricas que no necesitan ser en tiempo real, un Copy Pipe corre cada hora y escribe
el resultado en una Data Source separada, evitando escanear millones de filas en cada query.

### Arquitectura completa

```
Script Python (validación + dedup — Parte 1)
        │ NDJSON batch
        ▼
Events API de Tinybird
        │
        ▼
ecommerce_events  (ReplacingMergeTree, particionado por mes)
        │
   ┌────┴──────────────────────────┐
   ▼                               ▼
Materialized Views            Copy Pipes (horario)
revenue_by_day                top_products_cache
   │                               │
   └─────────────┬─────────────────┘
                 ▼
           get_metrics pipe
           (dedup con argMax + filtros dinámicos)
                 │
                 ▼
           API endpoint público
```

---

## 5. Consideraciones adicionales

**Tokens y acceso**
Generar tokens con permisos granulares: un token de solo escritura para ingesta y un token
de solo lectura para el endpoint `get_metrics`.

**Monitoreo**
Tinybird expone métricas de latencia y errores por pipe en su dashboard. Para alertas
se puede integrar con Grafana o DataDog vía la API de Service Data Sources.

**Backfill**
Para cargar datos históricos usar el endpoint `/v0/datasources/{name}/append` con archivos
Parquet o CSV, más eficiente que la Events API para volúmenes grandes en batch.

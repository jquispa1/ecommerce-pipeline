"""
Parte 3 – API sin framework.
Implementa get_metrics() con filtros opcionales de país y rango de fechas.
Orquesta validator.py y metrics.py sin repetir lógica.
"""
from datetime import datetime, timezone
from typing import Optional

from .validator import validate_events
from .metrics import calculate_metrics


def _parse_date(value: Optional[str]) -> Optional[datetime]:
    """
    Convierte string ISO 8601 a datetime aware (UTC).
    Retorna None si el valor es None o tiene formato inválido.
    """
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        # Aseguramos que sea aware para poder comparar con timestamps de eventos
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except (ValueError, AttributeError):
        return None


def _get_event_timestamp(event: dict) -> Optional[datetime]:
    """Extrae y parsea el timestamp de un evento."""
    return _parse_date(event.get("timestamp"))


def _filter_events(
    events: list[dict],
    country: Optional[str],
    date_from: Optional[datetime],
    date_to: Optional[datetime],
) -> list[dict]:
    """
    Aplica filtros opcionales en cadena.
    Si un parámetro es None, ese filtro no se aplica.
    """
    result = events

    if country is not None:
        result = [e for e in result if e.get("country") == country]

    if date_from is not None:
        result = [
            e for e in result
            if (ts := _get_event_timestamp(e)) is not None and ts >= date_from
        ]

    if date_to is not None:
        result = [
            e for e in result
            if (ts := _get_event_timestamp(e)) is not None and ts <= date_to
        ]

    return result


def get_metrics(
    events: list[dict],
    country: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
) -> dict:
    """
    Retorna métricas de eventos filtrados por país y/o rango de fechas.
    No usa ningún framework HTTP — es lógica pura de Python.

    Args:
        events:    Lista de eventos crudos (pueden incluir inválidos y duplicados).
        country:   Código de país para filtrar (ej: "CO", "CR"). None = sin filtro.
        from_date: Fecha inicio en formato ISO 8601 (ej: "2026-05-01T00:00:00Z"). None = sin límite.
        to_date:   Fecha fin en formato ISO 8601. None = sin límite.

    Retorna:
        {
            "filters":    { country, from_date, to_date },
            "validation": { total_events, valid_events, invalid_events, duplicated_events },
            "metrics":    { total_revenue, purchases, unique_users, conversion_rate, top_products },
        }

    Orden de operaciones:
        1. Filtrar por país y fecha  →  reduce el dataset antes de validar
        2. Validar eventos filtrados →  detecta inválidos y duplicados
        3. Calcular métricas        →  solo sobre eventos válidos
    """
    date_from = _parse_date(from_date)
    date_to   = _parse_date(to_date)

    # 1. Filtrar
    filtered = _filter_events(events, country, date_from, date_to)

    # 2. Validar (reutiliza Parte 1)
    validation = validate_events(filtered)

    # 3. Calcular métricas (reutiliza Parte 2)
    metrics = calculate_metrics(validation["valid_events_list"])

    return {
        "filters": {
            "country":   country,
            "from_date": from_date,
            "to_date":   to_date,
        },
        "validation": {
            "total_events":      validation["total_events"],
            "valid_events":      validation["valid_events"],
            "invalid_events":    validation["invalid_events"],
            "duplicated_events": validation["duplicated_events"],
        },
        "metrics": metrics,
    }

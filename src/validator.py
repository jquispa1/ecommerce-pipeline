"""
Parte 1 – Procesamiento y validación de eventos de e-commerce.
"""
from datetime import datetime
from typing import Any

VALID_EVENT_TYPES = {"product_view", "add_to_cart", "purchase"}


def _parse_timestamp(value: Any) -> datetime | None:
    """Convierte string ISO 8601 a datetime. Retorna None si es inválido."""
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _validate_single(event: Any) -> list[str]:
    """
    Valida un evento individual.
    Retorna lista de errores (vacía si el evento es válido).
    """
    if not isinstance(event, dict):
        return ["event must be a dict"]

    errors: list[str] = []

    # event_id requerido
    if not event.get("event_id"):
        errors.append("event_id is required")

    # user_id requerido
    if not event.get("user_id"):
        errors.append("user_id is required")

    # event_type válido
    event_type = event.get("event_type")
    if event_type not in VALID_EVENT_TYPES:
        errors.append(f"event_type '{event_type}' is not valid. Must be one of {VALID_EVENT_TYPES}")

    # timestamp válido
    if _parse_timestamp(event.get("timestamp")) is None:
        errors.append("timestamp is missing or has invalid format (expected ISO 8601)")

    # purchase requiere price > 0
    if event_type == "purchase":
        price = event.get("price")
        if not isinstance(price, (int, float)) or price <= 0:
            errors.append("purchase events require price > 0")

    return errors


def validate_events(events: list[dict]) -> dict:
    """
    Valida una lista de eventos y retorna un resumen con contadores
    y las listas separadas de cada categoría.

    Retorna:
        {
            "total_events":        int,
            "valid_events":        int,
            "invalid_events":      int,
            "duplicated_events":   int,
            "valid_events_list":   list[dict],
            "invalid_events_list": list[dict],  # incluye razón del error
            "duplicated_events_list": list[dict],
        }
    """
    valid: list[dict] = []
    invalid: list[dict] = []
    duplicated: list[dict] = []
    seen_ids: set[str] = set()

    for event in events:
        event_id = event.get("event_id") if isinstance(event, dict) else None

        # Detectar duplicado antes de validar el resto
        if event_id and event_id in seen_ids:
            duplicated.append(event)
            continue

        errors = _validate_single(event)

        if errors:
            invalid.append({**event, "_errors": errors})
        else:
            valid.append(event)
            seen_ids.add(event_id)

    return {
        "total_events":           len(events),
        "valid_events":           len(valid),
        "invalid_events":         len(invalid),
        "duplicated_events":      len(duplicated),
        "valid_events_list":      valid,
        "invalid_events_list":    invalid,
        "duplicated_events_list": duplicated,
    }

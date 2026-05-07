"""
Fixtures compartidos para todos los tests.
Se cargan automáticamente por pytest.
"""
import pytest


@pytest.fixture
def valid_product_view():
    return {
        "event_id":   "evt_001",
        "user_id":    "u_001",
        "event_type": "product_view",
        "product_id": "p_10",
        "timestamp":  "2026-05-01T10:00:00Z",
        "price":      0,
        "country":    "CO",
    }


@pytest.fixture
def valid_add_to_cart():
    return {
        "event_id":   "evt_002",
        "user_id":    "u_001",
        "event_type": "add_to_cart",
        "product_id": "p_10",
        "timestamp":  "2026-05-01T10:05:00Z",
        "price":      0,
        "country":    "CO",
    }


@pytest.fixture
def valid_purchase():
    return {
        "event_id":   "evt_003",
        "user_id":    "u_001",
        "event_type": "purchase",
        "product_id": "p_10",
        "timestamp":  "2026-05-01T10:10:00Z",
        "price":      99.9,
        "country":    "CO",
    }


@pytest.fixture
def invalid_no_event_id():
    return {
        "user_id":    "u_002",
        "event_type": "product_view",
        "product_id": "p_20",
        "timestamp":  "2026-05-01T11:00:00Z",
        "price":      0,
        "country":    "CR",
    }


@pytest.fixture
def invalid_no_user_id():
    return {
        "event_id":   "evt_004",
        "event_type": "product_view",
        "product_id": "p_20",
        "timestamp":  "2026-05-01T11:00:00Z",
        "price":      0,
        "country":    "CR",
    }


@pytest.fixture
def invalid_event_type():
    return {
        "event_id":   "evt_005",
        "user_id":    "u_003",
        "event_type": "unknown_type",
        "product_id": "p_30",
        "timestamp":  "2026-05-01T12:00:00Z",
        "price":      0,
        "country":    "MX",
    }


@pytest.fixture
def invalid_timestamp():
    return {
        "event_id":   "evt_006",
        "user_id":    "u_004",
        "event_type": "product_view",
        "product_id": "p_40",
        "timestamp":  "not-a-date",
        "price":      0,
        "country":    "MX",
    }


@pytest.fixture
def invalid_purchase_zero_price():
    return {
        "event_id":   "evt_007",
        "user_id":    "u_005",
        "event_type": "purchase",
        "product_id": "p_50",
        "timestamp":  "2026-05-01T13:00:00Z",
        "price":      0,
        "country":    "CO",
    }


@pytest.fixture
def duplicate_event(valid_product_view):
    """Mismo event_id que valid_product_view."""
    return {**valid_product_view, "user_id": "u_999"}


@pytest.fixture
def mixed_events(
    valid_product_view,
    valid_add_to_cart,
    valid_purchase,
    invalid_no_event_id,
    invalid_purchase_zero_price,
    duplicate_event,
):
    """Lista mixta para probar el pipeline completo."""
    return [
        valid_product_view,
        valid_add_to_cart,
        valid_purchase,
        invalid_no_event_id,
        invalid_purchase_zero_price,
        duplicate_event,
    ]


@pytest.fixture
def multi_country_events():
    """Eventos de varios países para probar filtros en get_metrics."""
    return [
        {
            "event_id": "e1", "user_id": "u1", "event_type": "product_view",
            "product_id": "p1", "timestamp": "2026-05-01T08:00:00Z",
            "price": 0, "country": "CO",
        },
        {
            "event_id": "e2", "user_id": "u1", "event_type": "purchase",
            "product_id": "p1", "timestamp": "2026-05-01T09:00:00Z",
            "price": 120.0, "country": "CO",
        },
        {
            "event_id": "e3", "user_id": "u2", "event_type": "product_view",
            "product_id": "p2", "timestamp": "2026-05-02T10:00:00Z",
            "price": 0, "country": "CR",
        },
        {
            "event_id": "e4", "user_id": "u3", "event_type": "purchase",
            "product_id": "p3", "timestamp": "2026-05-03T11:00:00Z",
            "price": 45.5, "country": "MX",
        },
    ]

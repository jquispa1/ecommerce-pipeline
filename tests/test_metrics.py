"""Tests para src/metrics.py — Parte 2."""
import pytest
from src.metrics import calculate_metrics


@pytest.fixture
def eventos_completos():
    """Set de eventos válidos con diferentes tipos y usuarios."""
    return [
        # u1 vio y compró p1
        {"event_id": "e1", "user_id": "u1", "event_type": "product_view",
         "product_id": "p1", "timestamp": "2026-05-01T10:00:00Z", "price": 0, "country": "CO"},
        {"event_id": "e2", "user_id": "u1", "event_type": "purchase",
         "product_id": "p1", "timestamp": "2026-05-01T10:05:00Z", "price": 100.0, "country": "CO"},
        # u2 solo vio p2
        {"event_id": "e3", "user_id": "u2", "event_type": "product_view",
         "product_id": "p2", "timestamp": "2026-05-01T11:00:00Z", "price": 0, "country": "CO"},
        # u3 vio y compró p1 también
        {"event_id": "e4", "user_id": "u3", "event_type": "product_view",
         "product_id": "p1", "timestamp": "2026-05-01T12:00:00Z", "price": 0, "country": "CO"},
        {"event_id": "e5", "user_id": "u3", "event_type": "purchase",
         "product_id": "p1", "timestamp": "2026-05-01T12:05:00Z", "price": 50.0, "country": "CO"},
    ]


class TestRevenue:
    def test_revenue_total(self, eventos_completos):
        result = calculate_metrics(eventos_completos)
        assert result["total_revenue"] == 150.0

    def test_revenue_cero_sin_purchases(self):
        events = [
            {"event_id": "e1", "user_id": "u1", "event_type": "product_view",
             "product_id": "p1", "timestamp": "2026-05-01T10:00:00Z", "price": 0, "country": "CO"},
        ]
        result = calculate_metrics(events)
        assert result["total_revenue"] == 0.0

    def test_purchases_count(self, eventos_completos):
        result = calculate_metrics(eventos_completos)
        assert result["purchases"] == 2

    def test_lista_vacia(self):
        result = calculate_metrics([])
        assert result["total_revenue"] == 0.0
        assert result["purchases"] == 0
        assert result["unique_users"] == 0
        assert result["conversion_rate"] == 0.0
        assert result["top_products"] == []


class TestUniqueUsers:
    def test_unique_users(self, eventos_completos):
        result = calculate_metrics(eventos_completos)
        assert result["unique_users"] == 3

    def test_mismo_usuario_varios_eventos(self):
        events = [
            {"event_id": "e1", "user_id": "u1", "event_type": "product_view",
             "product_id": "p1", "timestamp": "2026-05-01T10:00:00Z", "price": 0, "country": "CO"},
            {"event_id": "e2", "user_id": "u1", "event_type": "add_to_cart",
             "product_id": "p1", "timestamp": "2026-05-01T10:02:00Z", "price": 0, "country": "CO"},
            {"event_id": "e3", "user_id": "u1", "event_type": "purchase",
             "product_id": "p1", "timestamp": "2026-05-01T10:05:00Z", "price": 80.0, "country": "CO"},
        ]
        result = calculate_metrics(events)
        assert result["unique_users"] == 1


class TestConversionRate:
    def test_conversion_rate_correcta(self, eventos_completos):
        # u1, u2, u3 vieron productos → 3 viewers
        # u1, u3 compraron → 2 buyers
        # rate = 2/3
        result = calculate_metrics(eventos_completos)
        assert result["conversion_rate"] == round(2 / 3, 4)

    def test_conversion_rate_cero_sin_compras(self):
        events = [
            {"event_id": "e1", "user_id": "u1", "event_type": "product_view",
             "product_id": "p1", "timestamp": "2026-05-01T10:00:00Z", "price": 0, "country": "CO"},
        ]
        result = calculate_metrics(events)
        assert result["conversion_rate"] == 0.0

    def test_conversion_rate_cero_sin_views(self):
        # Solo compras sin product_views → denominador 0 → rate 0
        events = [
            {"event_id": "e1", "user_id": "u1", "event_type": "purchase",
             "product_id": "p1", "timestamp": "2026-05-01T10:00:00Z", "price": 50.0, "country": "CO"},
        ]
        result = calculate_metrics(events)
        assert result["conversion_rate"] == 0.0

    def test_conversion_rate_maximo(self):
        # Todos los que vieron compraron → rate 1.0
        events = [
            {"event_id": "e1", "user_id": "u1", "event_type": "product_view",
             "product_id": "p1", "timestamp": "2026-05-01T10:00:00Z", "price": 0, "country": "CO"},
            {"event_id": "e2", "user_id": "u1", "event_type": "purchase",
             "product_id": "p1", "timestamp": "2026-05-01T10:05:00Z", "price": 99.9, "country": "CO"},
        ]
        result = calculate_metrics(events)
        assert result["conversion_rate"] == 1.0


class TestTopProducts:
    def test_top_products_orden(self, eventos_completos):
        # p1 tiene 2 compras, ningún otro producto tiene compras
        result = calculate_metrics(eventos_completos)
        assert result["top_products"][0]["product_id"] == "p1"
        assert result["top_products"][0]["purchase_count"] == 2

    def test_top_products_limite(self):
        events = [
            {"event_id": f"e{i}", "user_id": f"u{i}", "event_type": "purchase",
             "product_id": f"p{i}", "timestamp": "2026-05-01T10:00:00Z",
             "price": 10.0, "country": "CO"}
            for i in range(10)
        ]
        result = calculate_metrics(events, top_n=3)
        assert len(result["top_products"]) == 3

    def test_top_products_vacio_sin_compras(self):
        events = [
            {"event_id": "e1", "user_id": "u1", "event_type": "product_view",
             "product_id": "p1", "timestamp": "2026-05-01T10:00:00Z", "price": 0, "country": "CO"},
        ]
        result = calculate_metrics(events)
        assert result["top_products"] == []

"""Tests para src/api.py — Parte 3."""
import pytest
from src.api import get_metrics


class TestSinFiltros:
    def test_retorna_estructura_correcta(self, multi_country_events):
        result = get_metrics(multi_country_events)
        assert "filters" in result
        assert "validation" in result
        assert "metrics" in result

    def test_filtros_son_none_por_defecto(self, multi_country_events):
        result = get_metrics(multi_country_events)
        assert result["filters"]["country"] is None
        assert result["filters"]["from_date"] is None
        assert result["filters"]["to_date"] is None

    def test_total_events_sin_filtro(self, multi_country_events):
        result = get_metrics(multi_country_events)
        assert result["validation"]["total_events"] == len(multi_country_events)

    def test_lista_vacia(self):
        result = get_metrics([])
        assert result["validation"]["total_events"] == 0
        assert result["metrics"]["total_revenue"] == 0.0


class TestFiltroPorPais:
    def test_filtra_por_pais_co(self, multi_country_events):
        result = get_metrics(multi_country_events, country="CO")
        # Solo 2 eventos de CO: product_view + purchase
        assert result["validation"]["total_events"] == 2

    def test_filtra_por_pais_cr(self, multi_country_events):
        result = get_metrics(multi_country_events, country="CR")
        assert result["validation"]["total_events"] == 1

    def test_pais_sin_resultados(self, multi_country_events):
        result = get_metrics(multi_country_events, country="AR")
        assert result["validation"]["total_events"] == 0
        assert result["metrics"]["total_revenue"] == 0.0

    def test_revenue_correcto_por_pais(self, multi_country_events):
        result = get_metrics(multi_country_events, country="CO")
        assert result["metrics"]["total_revenue"] == 120.0


class TestFiltroPorFecha:
    def test_filtra_desde_fecha(self, multi_country_events):
        # Solo eventos desde el 2 de mayo en adelante
        result = get_metrics(multi_country_events, from_date="2026-05-02T00:00:00Z")
        assert result["validation"]["total_events"] == 2  # e3 (CR) y e4 (MX)

    def test_filtra_hasta_fecha(self, multi_country_events):
        # Solo eventos hasta el 1 de mayo
        result = get_metrics(multi_country_events, to_date="2026-05-01T23:59:59Z")
        assert result["validation"]["total_events"] == 2  # e1 (CO) y e2 (CO)

    def test_rango_de_fechas(self, multi_country_events):
        result = get_metrics(
            multi_country_events,
            from_date="2026-05-01T00:00:00Z",
            to_date="2026-05-01T23:59:59Z",
        )
        assert result["validation"]["total_events"] == 2

    def test_fecha_invalida_ignorada(self, multi_country_events):
        # from_date inválido → no filtra por fecha
        result = get_metrics(multi_country_events, from_date="not-a-date")
        assert result["validation"]["total_events"] == len(multi_country_events)


class TestFiltrosCombinados:
    def test_pais_y_fecha(self, multi_country_events):
        result = get_metrics(
            multi_country_events,
            country="CO",
            from_date="2026-05-01T00:00:00Z",
            to_date="2026-05-01T23:59:59Z",
        )
        assert result["validation"]["total_events"] == 2
        assert result["metrics"]["total_revenue"] == 120.0

    def test_pais_y_fecha_sin_resultados(self, multi_country_events):
        result = get_metrics(
            multi_country_events,
            country="CO",
            from_date="2026-05-03T00:00:00Z",
        )
        assert result["validation"]["total_events"] == 0


class TestValidacionIntegrada:
    def test_invalidos_no_afectan_metricas(self):
        events = [
            # válido
            {"event_id": "e1", "user_id": "u1", "event_type": "purchase",
             "product_id": "p1", "timestamp": "2026-05-01T10:00:00Z", "price": 50.0, "country": "CO"},
            # inválido: purchase sin price
            {"event_id": "e2", "user_id": "u2", "event_type": "purchase",
             "product_id": "p1", "timestamp": "2026-05-01T11:00:00Z", "price": 0, "country": "CO"},
        ]
        result = get_metrics(events)
        assert result["validation"]["valid_events"] == 1
        assert result["validation"]["invalid_events"] == 1
        assert result["metrics"]["total_revenue"] == 50.0

    def test_duplicados_no_afectan_metricas(self):
        events = [
            {"event_id": "e1", "user_id": "u1", "event_type": "purchase",
             "product_id": "p1", "timestamp": "2026-05-01T10:00:00Z", "price": 50.0, "country": "CO"},
            # duplicado del mismo event_id
            {"event_id": "e1", "user_id": "u1", "event_type": "purchase",
             "product_id": "p1", "timestamp": "2026-05-01T10:00:00Z", "price": 50.0, "country": "CO"},
        ]
        result = get_metrics(events)
        assert result["validation"]["duplicated_events"] == 1
        assert result["metrics"]["total_revenue"] == 50.0  # solo se cuenta una vez
        assert result["metrics"]["purchases"] == 1

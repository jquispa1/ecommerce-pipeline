"""Tests para src/validator.py — Parte 1."""
import pytest
from src.validator import validate_events


class TestValidEventos:
    def test_evento_valido_product_view(self, valid_product_view):
        result = validate_events([valid_product_view])
        assert result["valid_events"] == 1
        assert result["invalid_events"] == 0
        assert result["duplicated_events"] == 0

    def test_evento_valido_add_to_cart(self, valid_add_to_cart):
        result = validate_events([valid_add_to_cart])
        assert result["valid_events"] == 1

    def test_evento_valido_purchase(self, valid_purchase):
        result = validate_events([valid_purchase])
        assert result["valid_events"] == 1

    def test_lista_vacia(self):
        result = validate_events([])
        assert result["total_events"] == 0
        assert result["valid_events"] == 0


class TestEventosInvalidos:
    def test_sin_event_id(self, invalid_no_event_id):
        result = validate_events([invalid_no_event_id])
        assert result["invalid_events"] == 1
        assert result["valid_events"] == 0
        assert "_errors" in result["invalid_events_list"][0]

    def test_sin_user_id(self, invalid_no_user_id):
        result = validate_events([invalid_no_user_id])
        assert result["invalid_events"] == 1

    def test_event_type_invalido(self, invalid_event_type):
        result = validate_events([invalid_event_type])
        assert result["invalid_events"] == 1
        errors = result["invalid_events_list"][0]["_errors"]
        assert any("event_type" in e for e in errors)

    def test_timestamp_invalido(self, invalid_timestamp):
        result = validate_events([invalid_timestamp])
        assert result["invalid_events"] == 1
        errors = result["invalid_events_list"][0]["_errors"]
        assert any("timestamp" in e for e in errors)

    def test_purchase_price_cero(self, invalid_purchase_zero_price):
        result = validate_events([invalid_purchase_zero_price])
        assert result["invalid_events"] == 1
        errors = result["invalid_events_list"][0]["_errors"]
        assert any("price" in e for e in errors)

    def test_purchase_price_negativo(self):
        event = {
            "event_id": "evt_neg", "user_id": "u_x",
            "event_type": "purchase", "product_id": "p_x",
            "timestamp": "2026-05-01T10:00:00Z", "price": -10, "country": "CO",
        }
        result = validate_events([event])
        assert result["invalid_events"] == 1

    def test_event_id_vacio(self):
        event = {
            "event_id": "", "user_id": "u_x",
            "event_type": "product_view", "product_id": "p_x",
            "timestamp": "2026-05-01T10:00:00Z", "price": 0, "country": "CO",
        }
        result = validate_events([event])
        assert result["invalid_events"] == 1


class TestDuplicados:
    def test_duplicado_detectado(self, valid_product_view, duplicate_event):
        result = validate_events([valid_product_view, duplicate_event])
        assert result["duplicated_events"] == 1
        assert result["valid_events"] == 1

    def test_duplicado_no_cuenta_como_invalido(self, valid_product_view, duplicate_event):
        result = validate_events([valid_product_view, duplicate_event])
        assert result["invalid_events"] == 0

    def test_triple_duplicado(self, valid_product_view):
        dup1 = {**valid_product_view}
        dup2 = {**valid_product_view}
        result = validate_events([valid_product_view, dup1, dup2])
        assert result["valid_events"] == 1
        assert result["duplicated_events"] == 2


class TestContadores:
    def test_total_events_correcto(self, mixed_events):
        result = validate_events(mixed_events)
        assert result["total_events"] == len(mixed_events)

    def test_suma_consistente(self, mixed_events):
        result = validate_events(mixed_events)
        assert (
            result["valid_events"]
            + result["invalid_events"]
            + result["duplicated_events"]
        ) == result["total_events"]

    def test_lista_validos_contiene_eventos(self, valid_product_view, valid_purchase):
        result = validate_events([valid_product_view, valid_purchase])
        assert len(result["valid_events_list"]) == 2

    def test_lista_invalidos_tiene_errores(self, invalid_no_event_id):
        result = validate_events([invalid_no_event_id])
        assert "_errors" in result["invalid_events_list"][0]
        assert isinstance(result["invalid_events_list"][0]["_errors"], list)

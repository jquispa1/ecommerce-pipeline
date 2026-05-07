"""
Parte 2 – Cálculo de métricas de e-commerce.
Recibe únicamente eventos válidos (ya procesados por validator.py).
"""
from collections import Counter


def calculate_metrics(valid_events: list[dict], top_n: int = 5) -> dict:
    """
    Calcula métricas de negocio a partir de eventos válidos.

    Args:
        valid_events: Lista de eventos ya validados (sin inválidos ni duplicados).
        top_n: Cuántos productos devolver en top_products (default 5).

    Retorna:
        {
            "total_revenue":   float,
            "purchases":       int,
            "unique_users":    int,
            "conversion_rate": float,   # entre 0.0 y 1.0
            "top_products":    list[dict],  # [{"product_id": ..., "count": ...}]
        }
    """
    total_revenue: float = 0.0
    purchases: int = 0

    users_who_viewed: set[str] = set()
    users_who_purchased: set[str] = set()
    all_users: set[str] = set()

    product_counter: Counter = Counter()

    for event in valid_events:
        user_id = event.get("user_id")
        event_type = event.get("event_type")
        product_id = event.get("product_id")

        if user_id:
            all_users.add(user_id)

        if event_type == "product_view":
            if user_id:
                users_who_viewed.add(user_id)

        elif event_type == "purchase":
            purchases += 1
            total_revenue += float(event.get("price", 0))
            if user_id:
                users_who_purchased.add(user_id)
            if product_id:
                product_counter[product_id] += 1

        elif event_type == "add_to_cart":
            if product_id:
                pass  # se podría extender para métricas de carrito

    # conversion_rate: usuarios que compraron / usuarios que vieron productos
    conversion_rate: float = 0.0
    if users_who_viewed:
        conversion_rate = len(users_who_purchased) / len(users_who_viewed)

    top_products = [
        {"product_id": pid, "purchase_count": count}
        for pid, count in product_counter.most_common(top_n)
    ]

    return {
        "total_revenue":   round(total_revenue, 2),
        "purchases":       purchases,
        "unique_users":    len(all_users),
        "conversion_rate": round(conversion_rate, 4),
        "top_products":    top_products,
    }

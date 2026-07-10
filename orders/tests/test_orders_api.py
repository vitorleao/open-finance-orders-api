import pytest
from rest_framework.test import APIClient

from orders.models import Order
from orders.services import CreateOrderService
from outbox.models import OutboxEvent


def create_order(customer="Acme", product_name="Keyboard", quantity=1, unit_price="12.00"):
    return CreateOrderService().execute(
        customer=customer,
        items=[{"product_name": product_name, "quantity": quantity, "unit_price": unit_price}],
    )


@pytest.mark.django_db
def test_create_order_with_items_creates_outbox_event():
    client = APIClient()
    payload = {
        "customer": "Acme",
        "items": [
            {"product_name": "Keyboard", "quantity": 2, "unit_price": "10.00"},
            {"product_name": "Mouse", "quantity": 1, "unit_price": "5.50"},
        ],
    }

    response = client.post("/orders/", payload, format="json")

    assert response.status_code == 201
    assert response.data["customer"] == "Acme"
    assert response.data["total_amount"] == "25.50"
    assert Order.objects.count() == 1
    assert Order.objects.get().items.count() == 2
    assert OutboxEvent.objects.count() == 1
    assert OutboxEvent.objects.get().event_type == "order.created"


@pytest.mark.django_db
def test_retrieve_existing_order():
    client = APIClient()
    order = create_order()

    response = client.get(f"/orders/{order.id}/")

    assert response.status_code == 200
    assert response.data["customer"] == "Acme"


@pytest.mark.django_db
def test_update_order_status():
    client = APIClient()
    order = create_order()

    response = client.patch(f"/orders/{order.id}/status/", {"status": "confirmed"}, format="json")

    assert response.status_code == 200
    assert response.data["status"] == "confirmed"


@pytest.mark.django_db
def test_list_orders_can_be_filtered_by_status_and_customer():
    client = APIClient()
    create_order(customer="Acme", product_name="Keyboard")
    create_order(customer="Beta", product_name="Mouse", unit_price="4.00")

    response = client.get('/orders/?status=pending&customer=Acme')

    assert response.status_code == 200
    assert response.data["count"] == 1
    assert response.data["results"][0]["customer"] == "Acme"


@pytest.mark.django_db
def test_list_orders_can_be_filtered_by_date_range():
    client = APIClient()
    order = create_order(customer="Acme")

    response = client.get(
        f"/orders/?start_date={order.created_at.date()}&end_date={order.created_at.date()}"
    )

    assert response.status_code == 200
    assert response.data["count"] == 1
    assert response.data["results"][0]["id"] == order.id


@pytest.mark.django_db
def test_create_order_rejects_invalid_payload():
    client = APIClient()
    payload = {
        "customer": "Acme",
        "items": [{"product_name": "Keyboard", "quantity": 0, "unit_price": "10.00"}],
    }

    response = client.post("/orders/", payload, format="json")

    assert response.status_code == 400
    assert Order.objects.count() == 0
    assert OutboxEvent.objects.count() == 0


@pytest.mark.django_db
def test_update_order_status_rejects_invalid_transition():
    client = APIClient()
    order = create_order()
    client.patch(f"/orders/{order.id}/status/", {"status": "cancelled"}, format="json")

    response = client.patch(f"/orders/{order.id}/status/", {"status": "confirmed"}, format="json")

    assert response.status_code == 400
    order.refresh_from_db()
    assert order.status == Order.STATUS_CANCELLED

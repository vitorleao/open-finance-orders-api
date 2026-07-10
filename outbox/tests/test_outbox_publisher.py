import pytest
from django.core.management import call_command

from orders.services import CreateOrderService
from outbox.models import OutboxEvent
from outbox.services import process_published_events, publish_pending_events


@pytest.mark.django_db
def test_publish_pending_events_marks_outbox_records_as_published():
    CreateOrderService().execute(customer='Acme', items=[{'product_name': 'Keyboard', 'quantity': 1, 'unit_price': '12.00'}])
    event = OutboxEvent.objects.get()

    assert event.status == OutboxEvent.STATUS_PENDING

    publish_pending_events()

    event.refresh_from_db()
    assert event.status == OutboxEvent.STATUS_PUBLISHED
    assert event.published_at is not None

    process_published_events()

    event.refresh_from_db()
    assert event.status == OutboxEvent.STATUS_CONSUMED


@pytest.mark.django_db
def test_publish_outbox_events_command_processes_events_locally_by_default():
    CreateOrderService().execute(customer='Acme', items=[{'product_name': 'Keyboard', 'quantity': 1, 'unit_price': '12.00'}])

    call_command('publish_outbox_events')

    event = OutboxEvent.objects.get()
    assert event.status == OutboxEvent.STATUS_CONSUMED
    assert event.payload['consumers'] == ['email', 'inventory', 'analytics']


@pytest.mark.django_db
def test_publish_outbox_events_command_can_skip_local_processing():
    CreateOrderService().execute(customer='Acme', items=[{'product_name': 'Keyboard', 'quantity': 1, 'unit_price': '12.00'}])

    call_command('publish_outbox_events', skip_local_processing=True)

    event = OutboxEvent.objects.get()
    assert event.status == OutboxEvent.STATUS_PUBLISHED

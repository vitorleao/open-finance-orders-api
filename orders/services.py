from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction

from orders.models import Order, OrderItem
from outbox.models import OutboxEvent


class CreateOrderService:
    def execute(self, customer: str, items: list[dict]) -> Order:
        with transaction.atomic():
            order = Order.objects.create(customer=customer, total_amount=Decimal('0.00'))
            total_amount = Decimal('0.00')

            for item_data in items:
                quantity = int(item_data['quantity'])
                unit_price = Decimal(str(item_data['unit_price']))
                total_price = unit_price * quantity
                OrderItem.objects.create(
                    order=order,
                    product_name=item_data['product_name'],
                    quantity=quantity,
                    unit_price=unit_price,
                    total_price=total_price,
                )
                total_amount += total_price

            order.total_amount = total_amount.quantize(Decimal('0.01'))
            order.save(update_fields=['total_amount'])

            OutboxEvent.objects.create(
                event_type='order.created',
                aggregate_type='order',
                aggregate_id=order.id,
                payload={
                    'order_id': order.id,
                    'customer': order.customer,
                    'status': order.status,
                    'total_amount': str(order.total_amount),
                },
            )
            return order


class UpdateOrderStatusService:
    def __init__(self, order: Order, new_status: str):
        self.order = order
        self.new_status = new_status

    def execute(self) -> Order:
        current_status = self.order.status
        if current_status == self.new_status:
            return self.order

        valid_transitions = {
            'pending': {'confirmed', 'cancelled'},
            'confirmed': {'cancelled'},
            'cancelled': set(),
        }

        if self.new_status not in valid_transitions.get(current_status, set()):
            raise ValidationError(f'Invalid status transition from {current_status} to {self.new_status}')

        self.order.status = self.new_status
        self.order.save(update_fields=['status', 'updated_at'])
        return self.order

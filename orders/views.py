from datetime import date, timedelta

from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils.dateparse import parse_date
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Order
from .serializers import OrderCreateSerializer, OrderSerializer, OrderStatusUpdateSerializer
from .services import CreateOrderService, UpdateOrderStatusService


class OrderViewSet(viewsets.ModelViewSet):
    queryset = Order.objects.prefetch_related('items').order_by('-created_at')
    serializer_class = OrderSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        status_filter = self.request.query_params.get('status')
        customer_filter = self.request.query_params.get('customer')
        start_date = self.request.query_params.get('start_date')
        end_date = self.request.query_params.get('end_date')
        period = self.request.query_params.get('period')

        if status_filter:
            queryset = queryset.filter(status=status_filter)
        if customer_filter:
            queryset = queryset.filter(customer__icontains=customer_filter)

        if period:
            today = date.today()
            if period == 'today':
                start_date, end_date = today, today
            elif period == 'last_7_days':
                start_date, end_date = today - timedelta(days=7), today
            elif period == 'last_30_days':
                start_date, end_date = today - timedelta(days=30), today

        if start_date:
            parsed_start = parse_date(start_date)
            if parsed_start:
                queryset = queryset.filter(created_at__date__gte=parsed_start)
        if end_date:
            parsed_end = parse_date(end_date)
            if parsed_end:
                queryset = queryset.filter(created_at__date__lte=parsed_end)
        return queryset

    def create(self, request, *args, **kwargs):
        serializer = OrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order = CreateOrderService().execute(
            customer=serializer.validated_data['customer'],
            items=serializer.validated_data['items'],
        )
        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['patch'], url_path='status')
    def update_status(self, request, pk=None):
        order = self.get_object()
        serializer = OrderStatusUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            order = UpdateOrderStatusService(order, serializer.validated_data['status']).execute()
        except DjangoValidationError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(OrderSerializer(order).data)

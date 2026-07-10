from django.utils import timezone as django_timezone

from .models import OutboxEvent


def publish_pending_events() -> int:
    pending_events = OutboxEvent.objects.filter(status=OutboxEvent.STATUS_PENDING).order_by('created_at')
    published_count = 0

    for event in pending_events:
        event.status = OutboxEvent.STATUS_PUBLISHED
        event.published_at = django_timezone.now()
        event.save(update_fields=['status', 'published_at'])
        published_count += 1

    return published_count


def process_published_events() -> int:
    published_events = OutboxEvent.objects.filter(status=OutboxEvent.STATUS_PUBLISHED).order_by('published_at')
    processed_count = 0

    for event in published_events:
        if event.event_type == 'order.created':
            event.payload.setdefault('consumers', []).extend(['email', 'inventory', 'analytics'])

        event.status = OutboxEvent.STATUS_CONSUMED
        event.save(update_fields=['status', 'payload'])
        processed_count += 1

    return processed_count

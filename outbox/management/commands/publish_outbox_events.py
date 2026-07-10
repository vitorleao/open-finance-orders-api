from django.core.management.base import BaseCommand

from outbox.services import process_published_events, publish_pending_events


class Command(BaseCommand):
    help = 'Publish pending outbox events to the asynchronous layer.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--skip-local-processing',
            action='store_true',
            help='Only mark events as published. Do not run the local consumer simulation.',
        )

    def handle(self, *args, **options):
        published_count = publish_pending_events()
        self.stdout.write(self.style.SUCCESS(f'Published {published_count} outbox event(s).'))

        if options['skip_local_processing']:
            return

        processed_count = process_published_events()
        self.stdout.write(self.style.SUCCESS(f'Processed {processed_count} published event(s) locally.'))

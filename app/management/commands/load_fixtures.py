from django.core.management.base import BaseCommand
from django.core.management import call_command
from django.db import transaction
import os


class Command(BaseCommand):
    help = 'Load fixtures for seeding the database'

    def add_arguments(self, parser):
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear existing data before loading fixtures',
        )

    def handle(self, *args, **options):
        self.stdout.write(
            self.style.SUCCESS('Loading fixtures...')
        )

        if options['clear']:
            self.stdout.write('Clearing existing data...')
            call_command('clear_database', '--confirm')

        with transaction.atomic():
            # Load fixtures in order of dependencies
            fixtures = [
                'grades.json',
                'subjects.json',
                'payment_methods.json',
                'users.json',
                'devices.json',
                'exams.json',
                'questions.json',
                'choices.json',
                'chapters.json',
                'videos.json',
                'notes.json',
                'news.json',
                'packages.json',
                'payments.json',
            ]

            for fixture in fixtures:
                fixture_path = os.path.join('app', 'fixtures', fixture)
                if os.path.exists(fixture_path):
                    self.stdout.write(f'Loading {fixture}...')
                    call_command('loaddata', fixture_path)
                else:
                    self.stdout.write(
                        self.style.WARNING(f'Fixture {fixture} not found, skipping...')
                    )

        self.stdout.write(
            self.style.SUCCESS('Fixtures loaded successfully!')
        )

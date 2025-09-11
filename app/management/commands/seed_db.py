from django.core.management.base import BaseCommand
from django.core.management import call_command


class Command(BaseCommand):
    help = 'Simple alias for database seeding - just run: python manage.py seed_db'

    def add_arguments(self, parser):
        parser.add_argument(
            '--quick',
            action='store_true',
            help='Create minimal test data (default action)'
        )
        
        parser.add_argument(
            '--full',
            action='store_true',
            help='Create comprehensive test data'
        )
        
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear all data from database'
        )
        
        parser.add_argument(
            '--reset',
            action='store_true',
            help='Clear and create minimal test data'
        )
        
        parser.add_argument(
            '--users',
            type=int,
            default=50,
            help='Number of users for full seeding (default: 50)'
        )
        
        parser.add_argument(
            '--exams',
            type=int,
            default=20,
            help='Number of exams for full seeding (default: 20)'
        )

    def handle(self, *args, **options):
        # If no specific action is provided, default to quick
        if not any([options['quick'], options['full'], options['clear'], options['reset']]):
            options['quick'] = True
        
        self.stdout.write(
            self.style.SUCCESS('🌱 Django Entrance Tricks - Quick Database Seeder')
        )
        self.stdout.write('=' * 50)
        
        try:
            if options['quick']:
                self.stdout.write('Creating minimal test data...')
                call_command('quick_seed')
                self.stdout.write(
                    self.style.SUCCESS('✅ Minimal test data created!')
                )
                self._show_credentials()
                
            elif options['full']:
                self.stdout.write(f'Creating comprehensive test data ({options["users"]} users, {options["exams"]} exams)...')
                call_command('seed_database', users=options['users'], exams=options['exams'])
                self.stdout.write(
                    self.style.SUCCESS('✅ Comprehensive test data created!')
                )
                
            elif options['clear']:
                self.stdout.write('Clearing all data...')
                call_command('clear_database', '--confirm')
                self.stdout.write(
                    self.style.SUCCESS('✅ Database cleared!')
                )
                
            elif options['reset']:
                self.stdout.write('Resetting database with minimal data...')
                call_command('clear_database', '--confirm')
                call_command('quick_seed')
                self.stdout.write(
                    self.style.SUCCESS('✅ Database reset with minimal data!')
                )
                self._show_credentials()
                
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error: {str(e)}')
            )

    def _show_credentials(self):
        """Show test user credentials"""
        self.stdout.write('')
        self.stdout.write(self.style.WARNING('🔑 Test User Credentials:'))
        self.stdout.write('  Phone: 77777777777')
        self.stdout.write('  Password: admin123')
        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS('💡 Usage Examples:'))
        self.stdout.write('  python manage.py seed_db                    # Quick seed (default)')
        self.stdout.write('  python manage.py seed_db --full             # Full seed')
        self.stdout.write('  python manage.py seed_db --full --users 100 # Custom users')
        self.stdout.write('  python manage.py seed_db --clear            # Clear data')
        self.stdout.write('  python manage.py seed_db --reset            # Reset with minimal data')

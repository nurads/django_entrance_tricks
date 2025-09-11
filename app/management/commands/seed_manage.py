from django.core.management.base import BaseCommand
from django.core.management import call_command
import sys


class Command(BaseCommand):
    help = 'Django-based database seeding management (replaces shell script)'

    def add_arguments(self, parser):
        parser.add_argument(
            'action',
            choices=['quick', 'full', 'clear', 'reset', 'reset-full', 'help'],
            help='Action to perform'
        )
        
        parser.add_argument(
            '--users',
            type=int,
            default=50,
            help='Number of users to create for full seeding (default: 50)'
        )
        
        parser.add_argument(
            '--exams',
            type=int,
            default=20,
            help='Number of exams to create for full seeding (default: 20)'
        )

    def handle(self, *args, **options):
        action = options['action']
        
        if action == 'help':
            self.show_help()
            return
        
        self.stdout.write(
            self.style.SUCCESS('🌱 Django Entrance Tricks - Database Seeder')
        )
        self.stdout.write('=' * 50)
        
        try:
            if action == 'quick':
                self.quick_seed()
            elif action == 'full':
                self.full_seed(options['users'], options['exams'])
            elif action == 'clear':
                self.clear_database()
            elif action == 'reset':
                self.reset_database('quick')
            elif action == 'reset-full':
                self.reset_database('full', options['users'], options['exams'])
                
        except KeyboardInterrupt:
            self.stdout.write(
                self.style.ERROR('\nOperation cancelled by user.')
            )
            sys.exit(1)
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error: {str(e)}')
            )
            sys.exit(1)

    def show_help(self):
        """Show help information"""
        self.stdout.write(
            self.style.SUCCESS('Django Entrance Tricks - Database Seeding')
        )
        self.stdout.write('')
        self.stdout.write('Usage: python manage.py seed_manage [COMMAND] [OPTIONS]')
        self.stdout.write('')
        self.stdout.write('Commands:')
        self.stdout.write('  quick       - Create minimal test data (1 of each model)')
        self.stdout.write('  full        - Create comprehensive test data (50 users, 20 exams)')
        self.stdout.write('  clear       - Clear all data from database')
        self.stdout.write('  reset       - Clear and create minimal test data')
        self.stdout.write('  reset-full  - Clear and create comprehensive test data')
        self.stdout.write('  help        - Show this help message')
        self.stdout.write('')
        self.stdout.write('Options for \'full\' command:')
        self.stdout.write('  --users N   - Number of users to create (default: 50)')
        self.stdout.write('  --exams N   - Number of exams to create (default: 20)')
        self.stdout.write('')
        self.stdout.write('Examples:')
        self.stdout.write('  python manage.py seed_manage quick                    # Create minimal test data')
        self.stdout.write('  python manage.py seed_manage full --users 100        # Create 100 users with default exams')
        self.stdout.write('  python manage.py seed_manage reset                   # Clear and create minimal data')
        self.stdout.write('  python manage.py seed_manage clear                   # Clear all data')

    def quick_seed(self):
        """Create minimal test data"""
        self.stdout.write(
            self.style.WARNING('Creating minimal test data...')
        )
        
        call_command('quick_seed')
        
        self.stdout.write(
            self.style.SUCCESS('✅ Minimal test data created successfully!')
        )
        self._show_quick_seed_info()

    def full_seed(self, users, exams):
        """Create comprehensive test data"""
        self.stdout.write(
            self.style.WARNING(f'Creating comprehensive test data ({users} users, {exams} exams)...')
        )
        
        call_command('seed_database', users=users, exams=exams)
        
        self.stdout.write(
            self.style.SUCCESS('✅ Comprehensive test data created successfully!')
        )
        self._show_full_seed_info(users, exams)

    def clear_database(self):
        """Clear all data from database"""
        self.stdout.write(
            self.style.ERROR('⚠️  This will delete ALL data from the database!')
        )
        confirm = input('Are you sure you want to continue? (yes/no): ')
        if confirm.lower() not in ['yes', 'y']:
            self.stdout.write(
                self.style.WARNING('Operation cancelled.')
            )
            return
        
        self.stdout.write(
            self.style.WARNING('Clearing all data from database...')
        )
        
        call_command('clear_database', '--confirm')
        
        self.stdout.write(
            self.style.SUCCESS('✅ Database cleared successfully!')
        )

    def reset_database(self, seed_type, users=50, exams=20):
        """Clear database and create new data"""
        self.stdout.write(
            self.style.ERROR('⚠️  This will delete ALL existing data and create new data!')
        )
        confirm = input('Are you sure you want to continue? (yes/no): ')
        if confirm.lower() not in ['yes', 'y']:
            self.stdout.write(
                self.style.WARNING('Operation cancelled.')
            )
            return
        
        # Clear database
        self.clear_database()
        
        # Create new data
        if seed_type == 'quick':
            self.quick_seed()
        else:
            self.full_seed(users, exams)
        
        self.stdout.write(
            self.style.SUCCESS('✅ Database reset completed!')
        )

    def _show_quick_seed_info(self):
        """Show information about quick seed data"""
        self.stdout.write('\n' + self.style.SUCCESS('Quick Seed Data Created:'))
        info = [
            '• 1 Grade (Grade 12)',
            '• 1 Subject (Mathematics)',
            '• 1 User (77777777777 / admin123)',
            '• 1 Device',
            '• 1 Exam with 1 Question and 4 Choices',
            '• 1 Chapter, Video, Note, News item',
            '• 1 Package with 1 Payment'
        ]
        for item in info:
            self.stdout.write(f'  {item}')
        
        self.stdout.write('\n' + self.style.WARNING('Test User Credentials:'))
        self.stdout.write('  Phone: 77777777777')
        self.stdout.write('  Password: admin123')

    def _show_full_seed_info(self, users, exams):
        """Show information about full seed data"""
        self.stdout.write('\n' + self.style.SUCCESS('Full Seed Data Created:'))
        info = [
            '• 5 Grades (Grade 9-12, University Prep)',
            '• 8 Subjects (Mathematics, Physics, Chemistry, etc.)',
            '• 3 Payment Methods (Kazakhstan banks)',
            f'• {users} Users with realistic Kazakh names',
            '• 1-3 Devices per user',
            f'• {exams} Exams with different types',
            '• 10-20 Questions per exam with 4 choices each',
            '• 5-8 Chapters per subject',
            '• 3-5 Videos per subject',
            '• 20 Notes and 15 News items',
            '• 4 Packages (Basic, Standard, Premium, Annual)',
            '• Payments for 30% of users'
        ]
        for item in info:
            self.stdout.write(f'  {item}')
        
        self.stdout.write('\n' + self.style.WARNING('Sample User Credentials:'))
        self.stdout.write('  Phone: 77777777777 (from quick seed)')
        self.stdout.write('  Password: admin123')
        self.stdout.write('  (Other users have random phone numbers)')

from django.core.management.base import BaseCommand, CommandError
from django.core.management import call_command
from django.db import transaction
import sys


class Command(BaseCommand):
    help = 'Django-based database seeding command with multiple options'

    def add_arguments(self, parser):
        parser.add_argument(
            'action',
            choices=['quick', 'full', 'clear', 'reset', 'reset-full'],
            help='Action to perform: quick (minimal data), full (comprehensive data), clear (remove all data), reset (clear + minimal), reset-full (clear + comprehensive)'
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
        
        parser.add_argument(
            '--force',
            action='store_true',
            help='Skip confirmation prompts (use with caution)'
        )

    def handle(self, *args, **options):
        action = options['action']
        
        self.stdout.write(
            self.style.SUCCESS(f'Django Entrance Tricks - Database Seeding')
        )
        self.stdout.write('=' * 50)
        
        try:
            if action == 'quick':
                self.quick_seed()
            elif action == 'full':
                self.full_seed(options['users'], options['exams'])
            elif action == 'clear':
                self.clear_database(options['force'])
            elif action == 'reset':
                self.reset_database('quick', options['force'])
            elif action == 'reset-full':
                self.reset_database('full', options['force'], options['users'], options['exams'])
                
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

    def quick_seed(self):
        """Create minimal test data"""
        self.stdout.write(
            self.style.WARNING('Creating minimal test data...')
        )
        
        call_command('quick_seed')
        
        self.stdout.write(
            self.style.SUCCESS('✓ Minimal test data created successfully!')
        )
        self._show_quick_seed_info()

    def full_seed(self, users, exams):
        """Create comprehensive test data"""
        self.stdout.write(
            self.style.WARNING(f'Creating comprehensive test data ({users} users, {exams} exams)...')
        )
        
        call_command('seed_database', users=users, exams=exams)
        
        self.stdout.write(
            self.style.SUCCESS('✓ Comprehensive test data created successfully!')
        )
        self._show_full_seed_info(users, exams)

    def clear_database(self, force=False):
        """Clear all data from database"""
        if not force:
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
            self.style.SUCCESS('✓ Database cleared successfully!')
        )

    def reset_database(self, seed_type, force=False, users=50, exams=20):
        """Clear database and create new data"""
        if not force:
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
        self.clear_database(force=True)
        
        # Create new data
        if seed_type == 'quick':
            self.quick_seed()
        else:
            self.full_seed(users, exams)
        
        self.stdout.write(
            self.style.SUCCESS('✓ Database reset completed!')
        )

    def _show_quick_seed_info(self):
        """Show information about quick seed data"""
        self.stdout.write('\n' + self.style.SUCCESS('Quick Seed Data Created:'))
        self.stdout.write('  • 1 Grade (Grade 12)')
        self.stdout.write('  • 1 Subject (Mathematics)')
        self.stdout.write('  • 1 User (77777777777 / admin123)')
        self.stdout.write('  • 1 Device')
        self.stdout.write('  • 1 Exam with 1 Question and 4 Choices')
        self.stdout.write('  • 1 Chapter, Video, Note, News item')
        self.stdout.write('  • 1 Package with 1 Payment')
        self.stdout.write('\n' + self.style.WARNING('Test User Credentials:'))
        self.stdout.write('  Phone: 77777777777')
        self.stdout.write('  Password: admin123')

    def _show_full_seed_info(self, users, exams):
        """Show information about full seed data"""
        self.stdout.write('\n' + self.style.SUCCESS('Full Seed Data Created:'))
        self.stdout.write('  • 5 Grades (Grade 9-12, University Prep)')
        self.stdout.write('  • 8 Subjects (Mathematics, Physics, Chemistry, etc.)')
        self.stdout.write('  • 3 Payment Methods (Kazakhstan banks)')
        self.stdout.write(f'  • {users} Users with realistic Kazakh names')
        self.stdout.write('  • 1-3 Devices per user')
        self.stdout.write(f'  • {exams} Exams with different types')
        self.stdout.write('  • 10-20 Questions per exam with 4 choices each')
        self.stdout.write('  • 5-8 Chapters per subject')
        self.stdout.write('  • 3-5 Videos per subject')
        self.stdout.write('  • 20 Notes and 15 News items')
        self.stdout.write('  • 4 Packages (Basic, Standard, Premium, Annual)')
        self.stdout.write('  • Payments for 30% of users')
        
        self.stdout.write('\n' + self.style.WARNING('Sample User Credentials:'))
        self.stdout.write('  Phone: 77777777777 (from quick seed)')
        self.stdout.write('  Password: admin123')
        self.stdout.write('  (Other users have random phone numbers)')

from django.core.management.base import BaseCommand
from django.db import transaction
from django.contrib.auth import get_user_model

from auth.models import User, Device
from app.models import (
    Grade, Subject, Exam, Question, Choice, Note, Chapter, 
    Video, News, Package, PaymentMethod, Payment
)

User = get_user_model()


class Command(BaseCommand):
    help = 'Clear all data from the database'

    def add_arguments(self, parser):
        parser.add_argument(
            '--confirm',
            action='store_true',
            help='Confirm that you want to clear all data',
        )

    def handle(self, *args, **options):
        if not options['confirm']:
            self.stdout.write(
                self.style.ERROR(
                    'This will delete ALL data from the database!\n'
                    'Use --confirm flag to proceed.'
                )
            )
            return

        self.stdout.write(
            self.style.WARNING('Clearing all data from database...')
        )

        with transaction.atomic():
            # Delete in reverse order of dependencies
            deleted_counts = {}
            
            deleted_counts['Payments'] = Payment.objects.count()
            Payment.objects.all().delete()
            
            deleted_counts['Packages'] = Package.objects.count()
            Package.objects.all().delete()
            
            deleted_counts['News'] = News.objects.count()
            News.objects.all().delete()
            
            deleted_counts['Notes'] = Note.objects.count()
            Note.objects.all().delete()
            
            deleted_counts['Videos'] = Video.objects.count()
            Video.objects.all().delete()
            
            deleted_counts['Chapters'] = Chapter.objects.count()
            Chapter.objects.all().delete()
            
            deleted_counts['Choices'] = Choice.objects.count()
            Choice.objects.all().delete()
            
            deleted_counts['Questions'] = Question.objects.count()
            Question.objects.all().delete()
            
            deleted_counts['Exams'] = Exam.objects.count()
            Exam.objects.all().delete()
            
            deleted_counts['Devices'] = Device.objects.count()
            Device.objects.all().delete()
            
            deleted_counts['Users'] = User.objects.count()
            User.objects.all().delete()
            
            deleted_counts['Payment Methods'] = PaymentMethod.objects.count()
            PaymentMethod.objects.all().delete()
            
            deleted_counts['Subjects'] = Subject.objects.count()
            Subject.objects.all().delete()
            
            deleted_counts['Grades'] = Grade.objects.count()
            Grade.objects.all().delete()

        self.stdout.write(
            self.style.SUCCESS('Database cleared successfully!')
        )
        
        self.stdout.write('\nDeleted records:')
        for model_name, count in deleted_counts.items():
            if count > 0:
                self.stdout.write(f'- {model_name}: {count} records')

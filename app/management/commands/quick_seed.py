from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from datetime import timedelta
import random

from auth.models import User, Device
from app.models import (
    Grade, Subject, Exam, Question, Choice, Note, Chapter, 
    Video, News, Package, PaymentMethod, Payment
)

User = get_user_model()


class Command(BaseCommand):
    help = 'Quick seed command for minimal test data'

    def handle(self, *args, **options):
        self.stdout.write(
            self.style.SUCCESS('Starting quick database seeding...')
        )

        with transaction.atomic():
            self.create_minimal_data()

        self.stdout.write(
            self.style.SUCCESS('Quick database seeding completed!')
        )

    def create_minimal_data(self):
        """Create minimal test data"""
        
        # Create one grade
        grade, _ = Grade.objects.get_or_create(
            name='Grade 12',
            defaults={'is_active': True}
        )
        
        # Create one subject
        subject, _ = Subject.objects.get_or_create(
            name='Mathematics',
            defaults={
                'grade': grade,
                'description': 'Advanced mathematics for entrance exams',
                'is_active': True
            }
        )
        
        # Create one payment method
        payment_method, _ = PaymentMethod.objects.get_or_create(
            bank_name='Test Bank',
            defaults={
                'account_name': 'Test Account',
                'account_number': 'KZ123456789012345678',
                'is_active': True
            }
        )
        
        # Create one user
        user, created = User.objects.get_or_create(
            phone_number='77777777777',
            defaults={
                'first_name': 'Test',
                'last_name': 'User',
                'email': 'test@example.com',
                'is_active': True,
                'is_staff': True,
            }
        )
        
        if created:
            user.set_password('admin123')
            user.save()
        
        # Create one device
        Device.objects.get_or_create(
            user=user,
            device_id='test_device_001',
            defaults={
                'name': 'Test Device',
                'os': 'Android'
            }
        )
        
        # Create one exam
        exam, _ = Exam.objects.get_or_create(
            name='Mathematics Practice Test',
            defaults={
                'subject': subject,
                'date': timezone.now() + timedelta(days=7),
                'exam_type': 'Practice Test',
                'is_active': True
            }
        )
        
        # Create one question with choices
        question, _ = Question.objects.get_or_create(
            exam=exam,
            content='What is 2 + 2?',
            defaults={'is_active': True}
        )
        
        # Create choices
        Choice.objects.get_or_create(
            question=question,
            content='3',
            defaults={'is_correct': False}
        )
        
        Choice.objects.get_or_create(
            question=question,
            content='4',
            defaults={'is_correct': True}
        )
        
        Choice.objects.get_or_create(
            question=question,
            content='5',
            defaults={'is_correct': False}
        )
        
        Choice.objects.get_or_create(
            question=question,
            content='6',
            defaults={'is_correct': False}
        )
        
        # Create one chapter
        Chapter.objects.get_or_create(
            title='Basic Arithmetic',
            defaults={
                'description': 'Introduction to basic arithmetic operations',
                'subject': subject,
                'is_active': True
            }
        )
        
        # Create one video
        Video.objects.get_or_create(
            title='Mathematics Introduction',
            defaults={
                'file': 'videos/math_intro.mp4',
                'subject': subject,
                'is_active': True
            }
        )
        
        # Create one note
        Note.objects.get_or_create(
            title='Important Formulas',
            defaults={
                'content': 'Here are some important mathematical formulas to remember for the exam.'
            }
        )
        
        # Create one news item
        News.objects.get_or_create(
            title='Welcome to Django Entrance Tricks',
            defaults={
                'content': 'Welcome to our platform! Start your exam preparation journey today.',
                'is_active': True
            }
        )
        
        # Create one package
        package, _ = Package.objects.get_or_create(
            name='Basic Package',
            defaults={
                'description': 'Basic access to study materials',
                'price': 5000.00,
                'duration_days': 30,
                'is_active': True
            }
        )
        
        # Add subject and exam to package
        package.subjects.add(subject)
        package.exams.add(exam)
        
        # Create one payment
        Payment.objects.get_or_create(
            user=user,
            package=package,
            method=payment_method,
            defaults={
                'amount': package.price,
                'successful': True,
                'timestamp': timezone.now()
            }
        )
        
        # Add user to package
        package.users.add(user)
        
        self.stdout.write('Created minimal test data:')
        self.stdout.write(f'- 1 Grade: {grade.name}')
        self.stdout.write(f'- 1 Subject: {subject.name}')
        self.stdout.write(f'- 1 User: {user.phone_number}')
        self.stdout.write(f'- 1 Exam: {exam.name}')
        self.stdout.write(f'- 1 Question with 4 choices')
        self.stdout.write(f'- 1 Package: {package.name}')
        self.stdout.write(f'- 1 Payment')
        self.stdout.write(f'- 1 Chapter, Video, Note, News item')

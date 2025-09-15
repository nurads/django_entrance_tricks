import os
import random
from datetime import datetime, timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from app.models import (
    Chapter,
    Choice,
    Exam,
    Grade,
    News,
    Note,
    Package,
    Payment,
    PaymentMethod,
    Question,
    Subject,
    Video,
)
from auth.models import Device, User

User = get_user_model()


class Command(BaseCommand):
    help = "Seed the database with sample data for development and testing"

    def add_arguments(self, parser):
        parser.add_argument(
            "--clear",
            action="store_true",
            help="Clear existing data before seeding",
        )
        parser.add_argument(
            "--users",
            type=int,
            default=50,
            help="Number of users to create (default: 50)",
        )
        parser.add_argument(
            "--exams",
            type=int,
            default=20,
            help="Number of exams to create (default: 20)",
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS("Starting database seeding..."))

        if options["clear"]:
            self.clear_data()

        with transaction.atomic():
            self.create_grades()
            self.create_subjects()
            self.create_payment_methods()
            self.create_users(options["users"])
            self.create_devices()
            self.create_exams(options["exams"])
            self.create_questions_and_choices()
            self.create_chapters()
            self.create_videos()
            self.create_notes()
            self.create_news()
            self.create_packages()
            self.create_payments()

        self.stdout.write(
            self.style.SUCCESS("Database seeding completed successfully!")
        )

    def clear_data(self):
        """Clear existing data"""
        self.stdout.write("Clearing existing data...")

        # Delete in reverse order of dependencies
        Payment.objects.all().delete()
        Package.objects.all().delete()
        News.objects.all().delete()
        Note.objects.all().delete()
        Video.objects.all().delete()
        Chapter.objects.all().delete()
        Choice.objects.all().delete()
        Question.objects.all().delete()
        Exam.objects.all().delete()
        Device.objects.all().delete()
        User.objects.all().delete()
        PaymentMethod.objects.all().delete()
        Subject.objects.all().delete()
        Grade.objects.all().delete()

    def create_grades(self):
        """Create sample grades"""
        self.stdout.write("Creating grades...")

        grades_data = [
            {"name": "Grade 9", "is_active": True},
            {"name": "Grade 10", "is_active": True},
            {"name": "Grade 11", "is_active": True},
            {"name": "Grade 12", "is_active": True},
            {"name": "University Prep", "is_active": True},
        ]

        for grade_data in grades_data:
            Grade.objects.get_or_create(name=grade_data["name"], defaults=grade_data)

    def create_subjects(self):
        """Create sample subjects"""
        self.stdout.write("Creating subjects...")

        subjects_data = [
            {
                "name": "Mathematics",
                "description": "Advanced mathematics including calculus, algebra, and geometry",
            },
            {
                "name": "Physics",
                "description": "Fundamental physics concepts and problem solving",
            },
            {
                "name": "Chemistry",
                "description": "Organic and inorganic chemistry principles",
            },
            {
                "name": "Biology",
                "description": "Cell biology, genetics, and human anatomy",
            },
            {"name": "English", "description": "Literature, grammar, and composition"},
            {"name": "History", "description": "World history and historical analysis"},
            {"name": "Geography", "description": "Physical and human geography"},
            {
                "name": "Computer Science",
                "description": "Programming and computer fundamentals",
            },
        ]

        grades = list(Grade.objects.all())

        for subject_data in subjects_data:
            subject, created = Subject.objects.get_or_create(
                name=subject_data["name"],
                defaults={
                    "grade": random.choice(grades),
                    "description": subject_data["description"],
                    "is_active": True,
                },
            )

    def create_payment_methods(self):
        """Create sample payment methods"""
        self.stdout.write("Creating payment methods...")

        payment_methods_data = [
            {
                "bank_name": "Kazakhstan National Bank",
                "account_name": "Django Entrance Tricks",
                "account_number": "KZ123456789012345678",
            },
            {
                "bank_name": "Halyk Bank",
                "account_name": "Django Entrance Tricks",
                "account_number": "KZ987654321098765432",
            },
            {
                "bank_name": "Kaspi Bank",
                "account_name": "Django Entrance Tricks",
                "account_number": "KZ555566667777888899",
            },
        ]

        for pm_data in payment_methods_data:
            PaymentMethod.objects.get_or_create(
                bank_name=pm_data["bank_name"],
                defaults={
                    "account_name": pm_data["account_name"],
                    "account_number": pm_data["account_number"],
                    "is_active": True,
                },
            )

    def create_users(self, count):
        """Create sample users"""
        self.stdout.write(f"Creating {count} users...")

        first_names = [
            "Aidar",
            "Aisulu",
            "Almas",
            "Amina",
            "Arman",
            "Askar",
            "Ayaulym",
            "Bakhyt",
            "Dana",
            "Daniyar",
            "Elena",
            "Gulnara",
            "Ilyas",
            "Kairat",
            "Madina",
            "Nurlybek",
            "Saltanat",
            "Serik",
            "Zhuldyz",
            "Zhanar",
        ]

        last_names = [
            "Akhmetov",
            "Bekzhanov",
            "Kazakhov",
            "Nurpeisov",
            "Omarov",
            "Rakhimov",
            "Suleimenov",
            "Tulegenov",
            "Umarov",
            "Zhaksybekov",
        ]

        for i in range(count):
            first_name = random.choice(first_names)
            last_name = random.choice(last_names)
            phone_number = f"7{random.randint(100000000, 999999999)}"

            user, created = User.objects.get_or_create(
                phone_number=phone_number,
                defaults={
                    "first_name": first_name,
                    "last_name": last_name,
                    "email": f"{first_name.lower()}.{last_name.lower()}@example.com",
                    "is_active": random.choice([True, True, True, False]),  # 75% active
                    "is_staff": random.choice([True, False, False, False]),  # 25% staff
                },
            )

            if created:
                user.set_password("password123")
                user.save()

    def create_devices(self):
        """Create sample devices for users"""
        self.stdout.write("Creating devices...")

        device_names = [
            "iPhone 13",
            "Samsung Galaxy S21",
            "iPad Pro",
            "MacBook Pro",
            "Windows Laptop",
        ]
        operating_systems = ["iOS", "Android", "macOS", "Windows", "Linux"]

        users = list(User.objects.all())

        for user in users:
            # Each user has 1-3 devices
            device_count = random.randint(1, 3)
            for _ in range(device_count):
                Device.objects.get_or_create(
                    user=user,
                    device_id=f"device_{user.id}_{random.randint(1000, 9999)}",
                    defaults={
                        "name": random.choice(device_names),
                        "os": random.choice(operating_systems),
                    },
                )

    def create_exams(self, count):
        """Create sample exams"""
        self.stdout.write(f"Creating {count} exams...")

        exam_types = ["Midterm", "Final", "Quiz", "Practice Test", "Mock Exam"]
        subjects = list(Subject.objects.all())

        for i in range(count):
            subject = random.choice(subjects)
            exam_date = timezone.now() + timedelta(days=random.randint(-30, 90))

            Exam.objects.create(
                name=f"{subject.name} {random.choice(exam_types)} {i+1}",
                subject=subject,
                date=exam_date,
                exam_type=random.choice(exam_types),
                is_active=random.choice([True, True, False]),  # 67% active
            )

    def create_questions_and_choices(self):
        """Create sample questions and choices"""
        self.stdout.write("Creating questions and choices...")

        question_templates = [
            "What is the main concept discussed in this topic?",
            "Which of the following statements is correct?",
            "What would be the result of this calculation?",
            "Which principle best explains this phenomenon?",
            "What is the primary function of this system?",
            "Which method is most appropriate for solving this problem?",
            "What are the key characteristics of this concept?",
            "Which factor has the greatest impact on this outcome?",
        ]

        choice_templates = [
            ["Option A", "Option B", "Option C", "Option D"],
            ["True", "False", "Partially True", "Cannot be determined"],
            ["Method 1", "Method 2", "Method 3", "Method 4"],
            ["Factor A", "Factor B", "Factor C", "Factor D"],
        ]

        exams = list(Exam.objects.all())

        for exam in exams:
            # Each exam has 10-20 questions
            question_count = random.randint(10, 20)
            for i in range(question_count):
                question = Question.objects.create(
                    exam=exam,
                    content=f"{random.choice(question_templates)} (Question {i+1})",
                    is_active=True,
                )

                # Each question has 4 choices
                choices_data = random.choice(choice_templates)
                correct_choice_index = random.randint(0, 3)

                for j, choice_text in enumerate(choices_data):
                    Choice.objects.create(
                        question=question,
                        content=choice_text,
                        is_correct=(j == correct_choice_index),
                    )

    def create_chapters(self):
        """Create sample chapters"""
        self.stdout.write("Creating chapters...")

        chapter_templates = [
            "Introduction to {subject}",
            "Fundamentals of {subject}",
            "Advanced {subject} Concepts",
            "Applications of {subject}",
            "Problem Solving in {subject}",
            "Historical Development of {subject}",
            "Modern Approaches to {subject}",
            "Future of {subject}",
        ]

        subjects = list(Subject.objects.all())

        for subject in subjects:
            # Each subject has 5-8 chapters
            chapter_count = random.randint(5, 8)
            for i in range(chapter_count):
                Chapter.objects.create(
                    name=random.choice(chapter_templates).format(subject=subject.name),
                    description=f"This chapter covers important concepts in {subject.name}.",
                    chapter_number=i + 1,
                    subject=subject,
                    is_active=True,
                )

    def create_videos(self):
        """Create sample videos"""
        self.stdout.write("Creating videos...")

        video_templates = [
            "Introduction to {subject}",
            "{subject} Basics Tutorial",
            "Advanced {subject} Techniques",
            "{subject} Problem Solving",
            "{subject} Review Session",
        ]

        subjects = list(Subject.objects.all())

        for subject in subjects:
            # Each subject has 3-5 videos
            video_count = random.randint(3, 5)
            for i in range(video_count):
                Video.objects.create(
                    title=random.choice(video_templates).format(subject=subject.name),
                    file=f"videos/{subject.name.lower()}_video_{i+1}.mp4",
                    subject=subject,
                    is_active=True,
                )

    def create_notes(self):
        """Create sample notes"""
        self.stdout.write("Creating notes...")

        note_templates = [
            "Important formulas and equations",
            "Key concepts summary",
            "Study tips and strategies",
            "Common mistakes to avoid",
            "Practice problems solutions",
            "Exam preparation guide",
            "Reference materials",
            "Quick revision notes",
        ]

        for i in range(20):  # Create 20 notes
            Note.objects.create(
                title=random.choice(note_templates),
                content=f"This is a detailed note about {random.choice(note_templates).lower()}. "
                f"It contains important information that students should remember for their exams. "
                f"Lorem ipsum dolor sit amet, consectetur adipiscing elit. "
                f"Sed do eiusmod tempor incididunt ut labore et dolore magna aliqua.",
            )

    def create_news(self):
        """Create sample news"""
        self.stdout.write("Creating news...")

        news_templates = [
            "New exam dates announced",
            "Updated study materials available",
            "Important announcement for students",
            "New features added to the platform",
            "Exam results published",
            "Registration for new courses open",
            "Holiday schedule update",
            "Technical maintenance notice",
        ]

        for i in range(15):  # Create 15 news items
            News.objects.create(
                title=random.choice(news_templates),
                content=f"This is a news article about {random.choice(news_templates).lower()}. "
                f"Students are advised to read this carefully as it contains important information. "
                f"Please check back regularly for updates and announcements.",
                is_active=random.choice([True, True, False]),  # 67% active
            )

    def create_packages(self):
        """Create sample packages"""
        self.stdout.write("Creating packages...")

        package_data = [
            {
                "name": "Basic Package",
                "description": "Access to basic study materials and practice tests",
                "price": 5000.00,
                "duration_days": 30,
            },
            {
                "name": "Standard Package",
                "description": "Full access to all subjects, exams, and video content",
                "price": 15000.00,
                "duration_days": 90,
            },
            {
                "name": "Premium Package",
                "description": "Complete access with personal tutoring and premium features",
                "price": 30000.00,
                "duration_days": 180,
            },
            {
                "name": "Annual Package",
                "description": "Full year access to all features and content",
                "price": 50000.00,
                "duration_days": 365,
            },
        ]

        subjects = list(Subject.objects.all())
        exams = list(Exam.objects.all())

        for package_info in package_data:
            package = Package.objects.create(
                name=package_info["name"],
                description=package_info["description"],
                price=package_info["price"],
                duration_days=package_info["duration_days"],
                is_active=True,
            )

            # Add random subjects and exams to packages
            package.subjects.set(
                random.sample(subjects, random.randint(3, len(subjects)))
            )
            package.exams.set(
                random.sample(exams, random.randint(5, min(20, len(exams))))
            )

    def create_payments(self):
        """Create sample payments"""
        self.stdout.write("Creating payments...")

        users = list(User.objects.all())
        packages = list(Package.objects.all())
        payment_methods = list(PaymentMethod.objects.all())

        # Create payments for 30% of users
        users_with_payments = random.sample(users, len(users) // 3)

        for user in users_with_payments:
            # Each user can have 1-3 payments
            payment_count = random.randint(1, 3)
            for _ in range(payment_count):
                package = random.choice(packages)
                payment_method = random.choice(payment_methods)

                Payment.objects.create(
                    user=user,
                    package=package,
                    method=payment_method,
                    amount=package.price,
                    successful=random.choice(
                        [True, True, True, False]
                    ),  # 75% successful
                    timestamp=timezone.now() - timedelta(days=random.randint(0, 30)),
                )

                # Add user to package if payment is successful
                if Payment.objects.filter(
                    user=user, package=package, successful=True
                ).exists():
                    package.users.add(user)

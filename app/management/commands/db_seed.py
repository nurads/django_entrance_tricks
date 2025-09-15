import os
import sys

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.utils import timezone

User = get_user_model()


class Command(BaseCommand):
    help = "Advanced Django database seeding with statistics and validation"

    def add_arguments(self, parser):
        # Main action
        parser.add_argument(
            "action",
            choices=[
                "quick",
                "full",
                "clear",
                "reset",
                "reset-full",
                "status",
                "validate",
            ],
            help="Action to perform",
        )

        # Seeding options
        parser.add_argument(
            "--users",
            type=int,
            default=50,
            help="Number of users to create for full seeding (default: 50)",
        )

        parser.add_argument(
            "--exams",
            type=int,
            default=20,
            help="Number of exams to create for full seeding (default: 20)",
        )

        parser.add_argument(
            "--force",
            action="store_true",
            help="Skip confirmation prompts (use with caution)",
        )

        # Advanced options
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Show what would be done without actually doing it",
        )

        parser.add_argument(
            "--verbose", action="store_true", help="Show detailed output"
        )

    def handle(self, *args, **options):
        self.verbose = options["verbose"]
        self.dry_run = options["dry_run"]

        # Show header
        self._show_header()

        try:
            action = options["action"]

            if action == "status":
                self.show_status()
            elif action == "validate":
                self.validate_database()
            elif action == "quick":
                self.quick_seed(options)
            elif action == "full":
                self.full_seed(options)
            elif action == "clear":
                self.clear_database(options)
            elif action == "reset":
                self.reset_database("quick", options)
            elif action == "reset-full":
                self.reset_database("full", options)

        except KeyboardInterrupt:
            self.stdout.write(self.style.ERROR("\nOperation cancelled by user."))
            sys.exit(1)
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Error: {str(e)}"))
            if self.verbose:
                import traceback

                self.stdout.write(traceback.format_exc())
            sys.exit(1)

    def _show_header(self):
        """Show command header"""
        self.stdout.write(
            self.style.SUCCESS("🌱 Django Entrance Tricks - Database Seeder")
        )
        self.stdout.write("=" * 60)
        self.stdout.write(f'Timestamp: {timezone.now().strftime("%Y-%m-%d %H:%M:%S")}')
        self.stdout.write(f'Database: {connection.settings_dict["NAME"]}')
        if self.dry_run:
            self.stdout.write(
                self.style.WARNING("🔍 DRY RUN MODE - No changes will be made")
            )
        self.stdout.write("")

    def show_status(self):
        """Show current database status"""
        self.stdout.write(self.style.SUCCESS("📊 Database Status:"))
        self.stdout.write("")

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

        models = [
            ("Grades", Grade),
            ("Subjects", Subject),
            ("Users", User),
            ("Devices", Device),
            ("Exams", Exam),
            ("Questions", Question),
            ("Choices", Choice),
            ("Chapters", Chapter),
            ("Videos", Video),
            ("Notes", Note),
            ("News", News),
            ("Packages", Package),
            ("Payment Methods", PaymentMethod),
            ("Payments", Payment),
        ]

        for name, model in models:
            count = model.objects.count()
            status = "✅" if count > 0 else "❌"
            self.stdout.write(f"  {status} {name}: {count} records")

        # Show some statistics
        if User.objects.exists():
            active_users = User.objects.filter(is_active=True).count()
            staff_users = User.objects.filter(is_staff=True).count()
            self.stdout.write("")
            self.stdout.write(self.style.SUCCESS("👥 User Statistics:"))
            self.stdout.write(f"  • Active Users: {active_users}")
            self.stdout.write(f"  • Staff Users: {staff_users}")

        if Payment.objects.exists():
            from django.db import models

            successful_payments = Payment.objects.filter(successful=True).count()
            total_amount = (
                Payment.objects.filter(successful=True).aggregate(
                    total=models.Sum("amount")
                )["total"]
                or 0
            )
            self.stdout.write("")
            self.stdout.write(self.style.SUCCESS("💰 Payment Statistics:"))
            self.stdout.write(f"  • Successful Payments: {successful_payments}")
            self.stdout.write(f"  • Total Revenue: {total_amount:,.2f} KZT")

    def validate_database(self):
        """Validate database integrity"""
        self.stdout.write(self.style.SUCCESS("🔍 Validating Database Integrity..."))
        self.stdout.write("")

        issues = []

        # Check for orphaned records
        from app.models import Choice, Exam, Question, Subject

        # Check for questions without exams
        orphaned_questions = Question.objects.filter(exam__isnull=True).count()
        if orphaned_questions > 0:
            issues.append(f"Found {orphaned_questions} questions without exams")

        # Check for choices without questions
        orphaned_choices = Choice.objects.filter(question__isnull=True).count()
        if orphaned_choices > 0:
            issues.append(f"Found {orphaned_choices} choices without questions")

        # Check for exams without subjects
        orphaned_exams = Exam.objects.filter(subject__isnull=True).count()
        if orphaned_exams > 0:
            issues.append(f"Found {orphaned_exams} exams without subjects")

        # Check for questions without correct answers
        questions_without_correct = (
            Question.objects.filter(choices__is_correct=True).distinct().count()
        )
        total_questions = Question.objects.count()
        if total_questions > 0 and questions_without_correct < total_questions:
            issues.append(
                f"Found {total_questions - questions_without_correct} questions without correct answers"
            )

        if issues:
            self.stdout.write(self.style.ERROR("❌ Database Issues Found:"))
            for issue in issues:
                self.stdout.write(f"  • {issue}")
        else:
            self.stdout.write(self.style.SUCCESS("✅ Database validation passed!"))

    def quick_seed(self, options):
        """Create minimal test data"""
        if self.dry_run:
            self.stdout.write(
                self.style.WARNING("🔍 DRY RUN: Would create minimal test data")
            )
            return

        self.stdout.write(self.style.WARNING("🌱 Creating minimal test data..."))

        call_command("quick_seed")

        self.stdout.write(
            self.style.SUCCESS("✅ Minimal test data created successfully!")
        )
        self._show_quick_seed_info()

    def full_seed(self, options):
        """Create comprehensive test data"""
        users = options["users"]
        exams = options["exams"]

        if self.dry_run:
            self.stdout.write(
                self.style.WARNING(
                    f"🔍 DRY RUN: Would create {users} users and {exams} exams"
                )
            )
            return

        self.stdout.write(
            self.style.WARNING(
                f"🌱 Creating comprehensive test data ({users} users, {exams} exams)..."
            )
        )

        call_command("seed_database", users=users, exams=exams)

        self.stdout.write(
            self.style.SUCCESS("✅ Comprehensive test data created successfully!")
        )
        self._show_full_seed_info(users, exams)

    def clear_database(self, options):
        """Clear all data from database"""
        if self.dry_run:
            self.stdout.write(
                self.style.WARNING("🔍 DRY RUN: Would clear all database data")
            )
            return

        if not options["force"]:
            self.stdout.write(
                self.style.ERROR("⚠️  This will delete ALL data from the database!")
            )
            confirm = input("Are you sure you want to continue? (yes/no): ")
            if confirm.lower() not in ["yes", "y"]:
                self.stdout.write(self.style.WARNING("Operation cancelled."))
                return

        self.stdout.write(self.style.WARNING("🗑️  Clearing all data from database..."))

        call_command("clear_database", "--confirm")

        self.stdout.write(self.style.SUCCESS("✅ Database cleared successfully!"))

    def reset_database(self, seed_type, options):
        """Clear database and create new data"""
        if self.dry_run:
            self.stdout.write(
                self.style.WARNING(
                    f"🔍 DRY RUN: Would reset database with {seed_type} data"
                )
            )
            return

        if not options["force"]:
            self.stdout.write(
                self.style.ERROR(
                    "⚠️  This will delete ALL existing data and create new data!"
                )
            )
            confirm = input("Are you sure you want to continue? (yes/no): ")
            if confirm.lower() not in ["yes", "y"]:
                self.stdout.write(self.style.WARNING("Operation cancelled."))
                return

        # Clear database
        self.clear_database({"force": True})

        # Create new data
        if seed_type == "quick":
            self.quick_seed(options)
        else:
            self.full_seed(options)

        self.stdout.write(self.style.SUCCESS("✅ Database reset completed!"))

    def _show_quick_seed_info(self):
        """Show information about quick seed data"""
        self.stdout.write("\n" + self.style.SUCCESS("📋 Quick Seed Data Created:"))
        info = [
            "• 1 Grade (Grade 12)",
            "• 1 Subject (Mathematics)",
            "• 1 User (77777777777 / admin123)",
            "• 1 Device",
            "• 1 Exam with 1 Question and 4 Choices",
            "• 1 Chapter, Video, Note, News item",
            "• 1 Package with 1 Payment",
        ]
        for item in info:
            self.stdout.write(f"  {item}")

        self.stdout.write("\n" + self.style.WARNING("🔑 Test User Credentials:"))
        self.stdout.write("  Phone: 77777777777")
        self.stdout.write("  Password: admin123")

    def _show_full_seed_info(self, users, exams):
        """Show information about full seed data"""
        self.stdout.write("\n" + self.style.SUCCESS("📋 Full Seed Data Created:"))
        info = [
            "• 5 Grades (Grade 9-12, University Prep)",
            "• 8 Subjects (Mathematics, Physics, Chemistry, etc.)",
            "• 3 Payment Methods (Kazakhstan banks)",
            f"• {users} Users with realistic Kazakh names",
            "• 1-3 Devices per user",
            f"• {exams} Exams with different types",
            "• 10-20 Questions per exam with 4 choices each",
            "• 5-8 Chapters per subject",
            "• 3-5 Videos per subject",
            "• 20 Notes and 15 News items",
            "• 4 Packages (Basic, Standard, Premium, Annual)",
            "• Payments for 30% of users",
        ]
        for item in info:
            self.stdout.write(f"  {item}")

        self.stdout.write("\n" + self.style.WARNING("🔑 Sample User Credentials:"))
        self.stdout.write("  Phone: 77777777777 (from quick seed)")
        self.stdout.write("  Password: admin123")
        self.stdout.write("  (Other users have random phone numbers)")

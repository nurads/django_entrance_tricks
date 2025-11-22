"""
Management command to warm up application cache with frequently accessed data.
"""

from django.conf import settings
from django.core.cache import cache
from django.core.management.base import BaseCommand

from app.cache_utils import cache_exam_questions, cache_exams_by_grade, get_cache_key
from app.models import Exam, Grade, Question
from app.serializers import ExamSerializer, QuestionSerializer


class Command(BaseCommand):
    help = "Warm up application cache with frequently accessed data"

    def add_arguments(self, parser):
        parser.add_argument(
            "--exams",
            action="store_true",
            help="Warm up exam caches",
        )
        parser.add_argument(
            "--questions",
            action="store_true",
            help="Warm up question caches",
        )
        parser.add_argument(
            "--all",
            action="store_true",
            help="Warm up all caches",
        )

    def handle(self, *args, **options):
        warm_exams = options.get("exams")
        warm_questions = options.get("questions")
        warm_all = options.get("all")

        if warm_all:
            warm_exams = True
            warm_questions = True

        if warm_exams:
            self._warmup_exams()

        if warm_questions:
            self._warmup_questions()

        if not (warm_exams or warm_questions or warm_all):
            self.stdout.write(
                self.style.WARNING(
                    "No cache warming option specified. Use --help for options."
                )
            )

    def _warmup_exams(self):
        """Warm up exam caches per grade."""
        self.stdout.write(
            self.style.WARNING(
                "Skipping exam cache warmup - exams are device-specific and require device_id in cache key"
            )
        )
        self.stdout.write(
            "  ℹ Exam caches will be populated on first user request with device_id"
        )

    def _warmup_questions(self):
        """Warm up question caches per exam."""
        self.stdout.write(
            self.style.WARNING(
                "Skipping question cache warmup - questions are device-specific and require device_id in cache key"
            )
        )
        self.stdout.write(
            "  ℹ Question caches will be populated on first user request with device_id"
        )

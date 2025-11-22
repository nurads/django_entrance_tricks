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
        self.stdout.write("Warming up exam caches per grade...")
        
        grades = Grade.objects.filter(is_active=True)
        total_cached = 0
        
        for grade in grades:
            # Get exams for this grade
            exams = Exam.objects.filter(
                grades__in=[grade.id],
                is_active=True
            ).select_related('subject', 'chapter').prefetch_related('grades', 'devices')
            
            if exams.exists():
                # Serialize and cache
                serializer = ExamSerializer(exams, many=True)
                cache_key = cache_exams_by_grade(grade.id)
                cache_timeout = settings.CACHE_TTL.get("exams_per_grade", 900)
                
                cache.set(cache_key, serializer.data, cache_timeout)
                total_cached += 1
                
                self.stdout.write(f"  ✓ Cached {exams.count()} exams for grade: {grade.name}")
        
        self.stdout.write(
            self.style.SUCCESS(f"✓ Warmed up {total_cached} exam grade caches")
        )

    def _warmup_questions(self):
        """Warm up question caches per exam."""
        self.stdout.write("Warming up question caches per exam...")
        
        exams = Exam.objects.filter(is_active=True)
        total_cached = 0
        
        for exam in exams:
            # Get questions for this exam
            questions = Question.objects.filter(
                exam_id=exam.id,
                is_active=True
            ).select_related('exam', 'exam__subject').prefetch_related('choices')
            
            if questions.exists():
                # Serialize and cache
                serializer = QuestionSerializer(questions, many=True)
                cache_key = cache_exam_questions(exam.id)
                cache_timeout = settings.CACHE_TTL.get("questions_per_exam", 1800)
                
                cache.set(cache_key, serializer.data, cache_timeout)
                total_cached += 1
                
                if total_cached % 10 == 0:
                    self.stdout.write(f"  Cached questions for {total_cached} exams...")
        
        self.stdout.write(
            self.style.SUCCESS(f"✓ Warmed up {total_cached} question caches")
        )


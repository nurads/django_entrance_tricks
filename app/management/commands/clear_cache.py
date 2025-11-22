"""
Management command to clear application cache.
"""

from django.core.cache import cache
from django.core.management.base import BaseCommand

from app.cache_utils import CacheManager


class Command(BaseCommand):
    help = "Clear application cache"

    def add_arguments(self, parser):
        parser.add_argument(
            "--pattern",
            type=str,
            help="Clear cache keys matching pattern (e.g., 'exams', 'questions')",
        )
        parser.add_argument(
            "--all",
            action="store_true",
            help="Clear all cache",
        )

    def handle(self, *args, **options):
        pattern = options.get("pattern")
        clear_all = options.get("all")

        if clear_all:
            self.stdout.write("Clearing all cache...")
            success = CacheManager.clear_all()
            if success:
                self.stdout.write(
                    self.style.SUCCESS("✓ All cache cleared successfully")
                )
            else:
                self.stdout.write(self.style.ERROR("✗ Failed to clear cache"))
            return

        if pattern:
            self.stdout.write(f"Clearing cache with pattern: {pattern}")
            from app.cache_utils import invalidate_cache_pattern

            count = invalidate_cache_pattern(pattern)
            self.stdout.write(
                self.style.SUCCESS(f"✓ Cleared {count} cache keys matching '{pattern}'")
            )
            return

        # Default: clear common caches
        self.stdout.write("Clearing common cache patterns...")
        from app.cache_utils import invalidate_exam_cache, invalidate_grade_cache

        invalidate_exam_cache()
        invalidate_grade_cache()

        self.stdout.write(self.style.SUCCESS("✓ Common caches cleared"))

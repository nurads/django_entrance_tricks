"""
Cache utility functions and decorators for optimizing Django views and queries.
"""

from functools import wraps
from typing import Any, Callable, Optional

from django.conf import settings
from django.core.cache import cache
from django.db.models import QuerySet


def get_cache_key(prefix: str, *args, **kwargs) -> str:
    """
    Generate a cache key from prefix and arguments.

    Args:
        prefix: Cache key prefix
        *args: Positional arguments to include in key
        **kwargs: Keyword arguments to include in key

    Returns:
        Formatted cache key string
    """
    key_parts = [prefix]

    # Add positional arguments
    for arg in args:
        if arg is not None:
            key_parts.append(str(arg))

    # Add keyword arguments (sorted for consistency)
    for key, value in sorted(kwargs.items()):
        if value is not None:
            key_parts.append(f"{key}_{value}")

    return ":".join(key_parts)


def cache_queryset(
    cache_key: str,
    timeout: Optional[int] = None,
    key_suffix_param: Optional[str] = None,
) -> Callable:
    """
    Decorator to cache queryset results.

    Args:
        cache_key: Base cache key
        timeout: Cache timeout in seconds (uses settings default if None)
        key_suffix_param: Parameter name to append to cache key

    Returns:
        Decorated function
    """

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            # Build full cache key
            full_key = cache_key
            if key_suffix_param and key_suffix_param in kwargs:
                full_key = f"{cache_key}:{kwargs[key_suffix_param]}"

            # Try to get from cache
            result = cache.get(full_key)

            if result is None:
                # Execute function and cache result
                result = func(*args, **kwargs)

                # Convert queryset to list for caching
                if isinstance(result, QuerySet):
                    result = list(result)

                cache_timeout = timeout or settings.CACHE_TTL.get("default", 300)
                cache.set(full_key, result, cache_timeout)

            return result

        return wrapper

    return decorator


def invalidate_cache_pattern(pattern: str) -> int:
    """
    Invalidate all cache keys matching a pattern.

    Args:
        pattern: Cache key pattern to match

    Returns:
        Number of keys deleted
    """
    from django_redis import get_redis_connection

    try:
        conn = get_redis_connection("default")
        keys = conn.keys(f"*{pattern}*")

        if keys:
            conn.delete(*keys)
            return len(keys)

        return 0
    except Exception as e:
        # Log error but don't break application
        print(f"Error invalidating cache pattern '{pattern}': {e}")
        return 0


def cache_exam_questions(exam_id: int) -> str:
    """
    Generate cache key for exam questions.

    IMPORTANT: When using this key, append device_id to ensure user-specific
    content (locked/unlocked questions) is cached separately per device.
    Example: f"{cache_exam_questions(exam_id)}:{device_id}"

    Args:
        exam_id: Exam ID

    Returns:
        Cache key string (should be suffixed with device_id)
    """
    return get_cache_key("questions", "exam", exam_id)


def cache_exams_by_grade(grade_id: int, **filters) -> str:
    """
    Generate cache key for exams filtered by grade.

    IMPORTANT: This MUST include device_id in filters to ensure user-specific
    content (locked/unlocked exams) is cached separately per device.

    Args:
        grade_id: Grade ID
        **filters: Additional filters (exam_type, subject_id, device, only_unlocked, etc.)
                  Must include 'device' parameter for security!

    Returns:
        Cache key string
    """
    return get_cache_key("exams", "grade", grade_id, **filters)


def invalidate_exam_cache(exam_id: Optional[int] = None):
    """
    Invalidate exam-related caches.

    Args:
        exam_id: Optional specific exam ID to invalidate
    """
    if exam_id:
        # Invalidate specific exam (including device-specific variants)
        invalidate_cache_pattern(f"questions:exam:{exam_id}")
        invalidate_cache_pattern(f"questions:exam:{exam_id}:")
        invalidate_cache_pattern(f"exam:{exam_id}")
    else:
        # Invalidate all exam caches
        invalidate_cache_pattern("questions:exam")
        invalidate_cache_pattern("exams:grade")


def invalidate_grade_cache(grade_id: Optional[int] = None):
    """
    Invalidate grade-related caches.

    Args:
        grade_id: Optional specific grade ID to invalidate
    """
    if grade_id:
        invalidate_cache_pattern(f"exams:grade:{grade_id}")
        invalidate_cache_pattern(f"subjects:grade:{grade_id}")
    else:
        invalidate_cache_pattern("exams:grade")
        invalidate_cache_pattern("subjects:grade")


class CacheManager:
    """Manager class for cache operations."""

    @staticmethod
    def get_questions_by_exam(exam_id: int, timeout: Optional[int] = None):
        """
        Get or set cached questions for an exam.

        Args:
            exam_id: Exam ID
            timeout: Cache timeout in seconds

        Returns:
            Cache key and timeout tuple
        """
        cache_key = cache_exam_questions(exam_id)
        cache_timeout = timeout or settings.CACHE_TTL.get("questions_per_exam", 1800)
        return cache_key, cache_timeout

    @staticmethod
    def get_exams_by_grade(grade_id: int, timeout: Optional[int] = None, **filters):
        """
        Get or set cached exams for a grade.

        Args:
            grade_id: Grade ID
            timeout: Cache timeout in seconds
            **filters: Additional filters

        Returns:
            Cache key and timeout tuple
        """
        cache_key = cache_exams_by_grade(grade_id, **filters)
        cache_timeout = timeout or settings.CACHE_TTL.get("exams_per_grade", 900)
        return cache_key, cache_timeout

    @staticmethod
    def clear_all():
        """Clear all application caches."""
        try:
            cache.clear()
            return True
        except Exception as e:
            print(f"Error clearing cache: {e}")
            return False

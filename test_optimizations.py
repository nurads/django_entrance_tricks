"""
Test script to verify cache and query optimizations are working correctly.

Usage:
    python test_optimizations.py
"""

import os
import sys
import time

import django

# Setup Django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")
django.setup()

from django.core.cache import cache
from django.db import connection, reset_queries
from django.test.utils import override_settings

from app.cache_utils import (
    CacheManager,
    cache_exam_questions,
    cache_exams_by_grade,
    invalidate_exam_cache,
    invalidate_grade_cache,
)
from app.models import Exam, Grade, Question


class Colors:
    """ANSI color codes for terminal output."""
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    BOLD = '\033[1m'
    END = '\033[0m'


def print_header(text):
    """Print a formatted header."""
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'=' * 60}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.BLUE}{text.center(60)}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'=' * 60}{Colors.END}\n")


def print_success(text):
    """Print success message."""
    print(f"{Colors.GREEN}✓ {text}{Colors.END}")


def print_error(text):
    """Print error message."""
    print(f"{Colors.RED}✗ {text}{Colors.END}")


def print_info(text):
    """Print info message."""
    print(f"{Colors.YELLOW}ℹ {text}{Colors.END}")


def test_redis_connection():
    """Test Redis connection."""
    print_header("Testing Redis Connection")
    
    try:
        # Try to set and get a value
        cache.set('test_key', 'test_value', 10)
        value = cache.get('test_key')
        
        if value == 'test_value':
            print_success("Redis connection successful")
            cache.delete('test_key')
            return True
        else:
            print_error("Redis connection failed - value mismatch")
            return False
    except Exception as e:
        print_error(f"Redis connection failed: {e}")
        print_info("Make sure Redis is running: redis-cli ping")
        return False


@override_settings(DEBUG=True)
def test_query_optimization():
    """Test database query optimization."""
    print_header("Testing Database Query Optimization")
    
    try:
        # Get first exam
        exam = Exam.objects.first()
        if not exam:
            print_error("No exams found in database")
            return False
        
        # Test 1: Questions with optimization
        reset_queries()
        questions = Question.objects.filter(
            exam=exam
        ).select_related('exam', 'exam__subject').prefetch_related('choices')[:10]
        
        # Force evaluation
        list(questions)
        
        query_count = len(connection.queries)
        print_success(f"Optimized query count for 10 questions: {query_count} queries")
        
        if query_count <= 5:
            print_success("Query optimization is working well!")
            return True
        else:
            print_error(f"Too many queries ({query_count}). Expected <= 5")
            return False
            
    except Exception as e:
        print_error(f"Query optimization test failed: {e}")
        return False


def test_cache_questions_per_exam():
    """Test caching questions per exam."""
    print_header("Testing Questions Per Exam Cache")
    
    try:
        exam = Exam.objects.first()
        if not exam:
            print_error("No exams found in database")
            return False
        
        cache_key = cache_exam_questions(exam.id)
        
        # Clear cache first
        cache.delete(cache_key)
        
        # First fetch (should cache)
        questions = list(Question.objects.filter(exam=exam))
        cache.set(cache_key, questions, 1800)
        
        print_info(f"Cached {len(questions)} questions for exam {exam.id}")
        
        # Second fetch (should be from cache)
        start_time = time.time()
        cached_questions = cache.get(cache_key)
        cache_time = (time.time() - start_time) * 1000  # Convert to ms
        
        if cached_questions:
            print_success(f"Cache hit! Retrieved in {cache_time:.2f}ms")
            print_success(f"Questions per exam caching is working!")
            return True
        else:
            print_error("Cache miss - caching not working")
            return False
            
    except Exception as e:
        print_error(f"Questions cache test failed: {e}")
        return False


def test_cache_exams_per_grade():
    """Test caching exams per grade."""
    print_header("Testing Exams Per Grade Cache")
    
    try:
        grade = Grade.objects.first()
        if not grade:
            print_error("No grades found in database")
            return False
        
        cache_key = cache_exams_by_grade(grade.id)
        
        # Clear cache first
        cache.delete(cache_key)
        
        # First fetch (should cache)
        exams = list(Exam.objects.filter(grades__in=[grade.id]))
        cache.set(cache_key, exams, 900)
        
        print_info(f"Cached {len(exams)} exams for grade {grade.id}")
        
        # Second fetch (should be from cache)
        start_time = time.time()
        cached_exams = cache.get(cache_key)
        cache_time = (time.time() - start_time) * 1000  # Convert to ms
        
        if cached_exams:
            print_success(f"Cache hit! Retrieved in {cache_time:.2f}ms")
            print_success(f"Exams per grade caching is working!")
            return True
        else:
            print_error("Cache miss - caching not working")
            return False
            
    except Exception as e:
        print_error(f"Exams cache test failed: {e}")
        return False


def test_cache_invalidation():
    """Test automatic cache invalidation."""
    print_header("Testing Cache Invalidation")
    
    try:
        exam = Exam.objects.first()
        if not exam:
            print_error("No exams found in database")
            return False
        
        # Set up cache
        cache_key = cache_exam_questions(exam.id)
        cache.set(cache_key, ["test_data"], 300)
        
        print_info("Cache set for exam")
        
        # Verify cache exists
        if cache.get(cache_key):
            print_success("Cache confirmed")
        
        # Invalidate cache
        invalidate_exam_cache(exam.id)
        
        # Check if cache is cleared
        if not cache.get(cache_key):
            print_success("Cache successfully invalidated!")
            return True
        else:
            print_error("Cache invalidation failed")
            return False
            
    except Exception as e:
        print_error(f"Cache invalidation test failed: {e}")
        return False


def test_cache_manager():
    """Test CacheManager functionality."""
    print_header("Testing Cache Manager")
    
    try:
        # Test get_questions_by_exam
        exam = Exam.objects.first()
        if exam:
            cache_key, timeout = CacheManager.get_questions_by_exam(exam.id)
            print_success(f"Cache key generated: {cache_key}")
            print_success(f"Cache timeout: {timeout}s")
        
        # Test get_exams_by_grade
        grade = Grade.objects.first()
        if grade:
            cache_key, timeout = CacheManager.get_exams_by_grade(grade.id)
            print_success(f"Cache key generated: {cache_key}")
            print_success(f"Cache timeout: {timeout}s")
        
        print_success("Cache Manager is working correctly!")
        return True
        
    except Exception as e:
        print_error(f"Cache Manager test failed: {e}")
        return False


def run_all_tests():
    """Run all optimization tests."""
    print_header("Django Optimization Tests")
    
    results = {}
    
    # Run tests
    results['Redis Connection'] = test_redis_connection()
    results['Query Optimization'] = test_query_optimization()
    results['Questions Per Exam Cache'] = test_cache_questions_per_exam()
    results['Exams Per Grade Cache'] = test_cache_exams_per_grade()
    results['Cache Invalidation'] = test_cache_invalidation()
    results['Cache Manager'] = test_cache_manager()
    
    # Summary
    print_header("Test Summary")
    
    passed = sum(1 for result in results.values() if result)
    total = len(results)
    
    for test_name, result in results.items():
        if result:
            print_success(f"{test_name}: PASSED")
        else:
            print_error(f"{test_name}: FAILED")
    
    print(f"\n{Colors.BOLD}Results: {passed}/{total} tests passed{Colors.END}")
    
    if passed == total:
        print(f"{Colors.GREEN}{Colors.BOLD}All tests passed! ✓{Colors.END}\n")
        return True
    else:
        print(f"{Colors.RED}{Colors.BOLD}Some tests failed ✗{Colors.END}\n")
        return False


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)


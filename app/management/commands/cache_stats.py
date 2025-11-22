"""
Management command to display cache statistics.
"""

from django.core.management.base import BaseCommand
from django_redis import get_redis_connection


class Command(BaseCommand):
    help = "Display cache statistics"

    def handle(self, *args, **options):
        try:
            conn = get_redis_connection("default")
            info = conn.info()
            
            self.stdout.write(self.style.SUCCESS("=== Cache Statistics ===\n"))
            
            # Redis version
            self.stdout.write(f"Redis Version: {info.get('redis_version', 'N/A')}")
            
            # Memory usage
            used_memory = info.get('used_memory_human', 'N/A')
            max_memory = info.get('maxmemory_human', 'N/A')
            self.stdout.write(f"Memory Used: {used_memory}")
            if max_memory != '0B':
                self.stdout.write(f"Max Memory: {max_memory}")
            
            # Keys
            total_keys = conn.dbsize()
            self.stdout.write(f"Total Keys: {total_keys}")
            
            # Hit rate
            hits = info.get('keyspace_hits', 0)
            misses = info.get('keyspace_misses', 0)
            total = hits + misses
            
            if total > 0:
                hit_rate = (hits / total) * 100
                self.stdout.write(f"Cache Hits: {hits}")
                self.stdout.write(f"Cache Misses: {misses}")
                self.stdout.write(f"Hit Rate: {hit_rate:.2f}%")
            
            # Connected clients
            clients = info.get('connected_clients', 0)
            self.stdout.write(f"Connected Clients: {clients}")
            
            # Key patterns
            self.stdout.write("\n=== Key Patterns ===")
            patterns = [
                "questions:exam:*",
                "exams:grade:*",
                "packages:*",
                "subjects:*",
                "leaderboard:*",
            ]
            
            for pattern in patterns:
                keys = conn.keys(f"*{pattern}")
                if keys:
                    self.stdout.write(f"{pattern}: {len(keys)} keys")
            
            self.stdout.write(self.style.SUCCESS("\n✓ Cache statistics retrieved successfully"))
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f"✗ Error retrieving cache statistics: {e}")
            )


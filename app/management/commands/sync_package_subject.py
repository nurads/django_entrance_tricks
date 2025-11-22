from django.core.management.base import BaseCommand
from app.models import Package
class Command(BaseCommand):
    help = "Sync package subjects"
    
    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS("Syncing package subjects..."))
        self.sync_package_subjects()
        self.stdout.write(self.style.SUCCESS("Package subjects synced successfully!"))

    def handle(self, *args, **options):
        package  = Package.objects.get(id=1)
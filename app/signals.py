from django.db.models.signals import m2m_changed, post_save
from django.dispatch import Signal, receiver

from .models import Package

payment_successful = Signal(providing_args=["user", "package", "amount", "payment"])


@receiver(m2m_changed, sender=Package.subjects.through)
def subjects_changed(sender, instance, action, **kwargs):
    if action in ["post_add", "post_remove", "post_clear"]:
        pass  # Add your logic here


@receiver(post_save, sender=Package.users.through)
def users_changed(sender, instance, created, **kwargs):
    if created:
        pass


@receiver(post_save, sender=Package.exams.through)
def exams_changed(sender, instance, created, **kwargs):
    if created:
        pass

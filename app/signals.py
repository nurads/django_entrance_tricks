from django.db.models.signals import m2m_changed, post_save
from django.dispatch import Signal, receiver
from django.contrib import messages

from .models import Package, Payment

payment_successful = Signal()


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


@receiver(payment_successful)
def handle_payment_approval(sender, user, package, amount, payment, **kwargs):
    """
    Signal handler to add user to package content when payment is approved.
    This adds the user to the package's users many-to-many relationship.
    """
    try:
        # Add user to the package
        package.users.add(user)
        
        # If there's a device associated with the payment, add it to the package as well
        if payment.device:
            package.devices.add(payment.device)
            
            # Add device to all subjects in the package
            for subject in package.subjects.all():
                subject.devices.add(payment.device)
            
            # Add device to all exams in the package
            for exam in package.exams.all():
                exam.devices.add(payment.device)
        
        print(f"User {user.phone_number} has been added to package '{package.name}' after payment approval.")
        
    
        
    except Exception as e:
        print(f"Error adding user to package after payment approval: {str(e)}")
        # In a production environment, you might want to log this error
        # or send a notification to administrators

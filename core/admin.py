from django.contrib import admin
from django.contrib.admin import AdminSite
from django.utils.html import format_html
from django.urls import path
from django.shortcuts import render
from django.db.models import Count, Sum
from django.utils import timezone
from datetime import timedelta

from auth.models import User, Device
from app.models import (
    Grade, Subject, Exam, Question, Choice, Note, Chapter, 
    Video, News, Package, PaymentMethod, Payment
)


class CustomAdminSite(AdminSite):
    site_header = "Django Entrance Tricks Administration"
    site_title = "Django Entrance Tricks Admin"
    index_title = "Welcome to Django Entrance Tricks Administration"
    
    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('dashboard/', self.admin_view(self.dashboard_view), name='dashboard'),
        ]
        return custom_urls + urls
    
    def dashboard_view(self, request):
        # Get statistics for the dashboard
        context = {
            'title': 'Dashboard',
            'total_users': User.objects.count(),
            'active_users': User.objects.filter(is_active=True).count(),
            'total_exams': Exam.objects.count(),
            'active_exams': Exam.objects.filter(is_active=True).count(),
            'total_questions': Question.objects.count(),
            'total_payments': Payment.objects.count(),
            'successful_payments': Payment.objects.filter(successful=True).count(),
            'recent_payments': Payment.objects.filter(
                timestamp__gte=timezone.now() - timedelta(days=7)
            ).count(),
            'total_packages': Package.objects.count(),
            'active_packages': Package.objects.filter(is_active=True).count(),
        }
        return render(request, 'admin/dashboard.html', context)


# Create custom admin site instance
admin_site = CustomAdminSite(name='custom_admin')

# Register all models with the custom admin site
from auth.admin import UserAdmin, DeviceAdmin
from app.admin import (
    GradeAdmin, SubjectAdmin, ExamAdmin, QuestionAdmin, ChoiceAdmin, 
    NoteAdmin, ChapterAdmin, VideoAdmin, NewsAdmin, PackageAdmin, 
    PaymentMethodAdmin, PaymentAdmin, ChoiceInline
)

# Register auth models
admin_site.register(User, UserAdmin)
admin_site.register(Device, DeviceAdmin)

# Register app models
admin_site.register(Grade, GradeAdmin)
admin_site.register(Subject, SubjectAdmin)
admin_site.register(Exam, ExamAdmin)
admin_site.register(Question, QuestionAdmin)
admin_site.register(Choice, ChoiceAdmin)
admin_site.register(Note, NoteAdmin)
admin_site.register(Chapter, ChapterAdmin)
admin_site.register(Video, VideoAdmin)
admin_site.register(News, NewsAdmin)
admin_site.register(Package, PackageAdmin)
admin_site.register(PaymentMethod, PaymentMethodAdmin)
admin_site.register(Payment, PaymentAdmin)

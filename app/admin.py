from dis import Instruction

from django.contrib import admin, messages
from django.db.models import Count
from django.urls import reverse
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from .models import (
    FAQ,
    AppHeaderText,
    Chapter,
    Choice,
    Competetion,
    CompetitionExamScore,
    Exam,
    Grade,
    News,
    Note,
    Notification,
    Package,
    Payment,
    PaymentMethod,
    Question,
    QuestionInstruction,
    ScoreBoard,
    StudyPlan,
    Subject,
    SuccessStory,
    SuccessStoryCategory,
    Testimonial,
    UserAnswer,
    Video,
)


class ChoiceInline(admin.TabularInline):
    model = Choice
    extra = 4
    fields = ("content", "is_correct")


@admin.register(Grade)
class GradeAdmin(admin.ModelAdmin):
    list_display = ("name", "is_active", "app_package", "subjects_count")
    list_filter = ("is_active", "app_package")
    search_fields = ("name", "app_package")
    list_editable = ("is_active", "app_package")
    actions = ["activate_grades", "deactivate_grades"]
    readonly_fields = ("users",)

    def subjects_count(self, obj):
        return obj.subjects.count()

    subjects_count.short_description = "Subjects Count"

    def activate_grades(self, request, queryset):
        updated = queryset.update(is_active=True)
        self.message_user(request, f"{updated} grades were successfully activated.")

    activate_grades.short_description = "Activate selected grades"

    def deactivate_grades(self, request, queryset):
        updated = queryset.update(is_active=False)
        self.message_user(request, f"{updated} grades were successfully deactivated.")

    deactivate_grades.short_description = "Deactivate selected grades"


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "is_active",
        "exams_count",
        "chapters_count",
        "videos_count",
        "is_free",
    )
    list_filter = ("is_active", "grades")
    search_fields = ("name", "description")
    list_editable = ("is_active",)
    filter_horizontal = ("devices", "grades")
    readonly_fields = ("devices",)

    def exams_count(self, obj):
        return obj.exams.count()

    exams_count.short_description = "Exams Count"

    def chapters_count(self, obj):
        return obj.chapters.count()

    chapters_count.short_description = "Chapters Count"

    def videos_count(self, obj):
        return obj.videos.count()

    videos_count.short_description = "Videos Count"


@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "subject",
        "date",
        "exam_type",
        "is_active",
        "grades_count",
        "questions_count",
        "chapter",
        "devices_count",
    )
    list_filter = ("is_active", "exam_type", "date", "subject__grades")
    search_fields = ("name", "subject__name")
    list_editable = ("is_active",)
    date_hierarchy = "date"
    filter_horizontal = ("devices",)
    raw_id_fields = ("subject", "chapter")
    actions = ["copy_exams"]
    readonly_fields = ("devices",)

    def questions_count(self, obj):
        return obj.questions.count()

    questions_count.short_description = "Questions Count"

    def grades_count(self, obj):
        return obj.grades.count()

    grades_count.short_description = "Grades Count"

    def devices_count(self, obj):
        return obj.devices.count()

    devices_count.short_description = "Devices Count"

    def copy_exams(self, request, queryset):
        """Copy selected exams with all their questions and choices"""
        copied_count = 0
        for original_exam in queryset:
            # Get all related data before copying
            original_grades = list(original_exam.grades.all())
            original_devices = list(original_exam.devices.all())
            original_questions = original_exam.questions.all()

            # Copy the exam
            exam_copy = Exam.objects.get(pk=original_exam.pk)
            exam_copy.pk = None
            exam_copy.id = None
            exam_copy.name = f"{original_exam.name} (Copy)"
            exam_copy.save()

            # Copy ManyToMany relationships for exam
            exam_copy.grades.set(original_grades)
            exam_copy.devices.set(original_devices)

            # Copy all questions and their choices
            for original_question in original_questions:
                original_choices = list(original_question.choices.all())

                # Copy the question
                question_copy = Question.objects.get(pk=original_question.pk)
                question_copy.pk = None
                question_copy.id = None
                question_copy.exam = exam_copy
                question_copy.save()

                # Copy all choices for this question
                for original_choice in original_choices:
                    choice_copy = Choice.objects.get(pk=original_choice.pk)
                    choice_copy.pk = None
                    choice_copy.id = None
                    choice_copy.question = question_copy
                    choice_copy.save()

            copied_count += 1

        self.message_user(
            request,
            f"{copied_count} exam(s) were successfully copied with all questions and choices.",
            messages.SUCCESS,
        )

    copy_exams.short_description = "Copy selected exams (with questions and choices)"


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = (
        "content_preview",
        "exam",
        "is_active",
        "choices_count",
        "explanation",
        "correct_choices_count",
    )
    list_filter = ("is_active", "exam__subject", "exam__exam_type")
    search_fields = ("content", "exam__name")
    list_editable = ("is_active", "explanation")
    inlines = [ChoiceInline]
    raw_id_fields = ("instruction",)

    def content_preview(self, obj):
        return obj.content[:100] + "..." if len(obj.content) > 100 else obj.content

    content_preview.short_description = "Content Preview"

    def choices_count(self, obj):
        return obj.choices.count()

    choices_count.short_description = "Choices Count"

    def correct_choices_count(self, obj):
        return obj.choices.filter(is_correct=True).count()

    correct_choices_count.short_description = "Correct Choices"


@admin.register(QuestionInstruction)
class QuestionInstructionAdmin(admin.ModelAdmin):
    list_display = ("content", "created_at")
    list_filter = ("created_at",)
    search_fields = ("content",)


@admin.register(Choice)
class ChoiceAdmin(admin.ModelAdmin):
    list_display = ("content", "question_preview", "is_correct")
    list_filter = ("is_correct", "question__exam__subject")
    search_fields = ("content", "question__content")
    list_editable = ("is_correct",)

    def question_preview(self, obj):
        return (
            obj.question.content[:50] + "..."
            if len(obj.question.content) > 50
            else obj.question.content
        )

    question_preview.short_description = "Question Preview"


@admin.register(Note)
class NoteAdmin(admin.ModelAdmin):
    list_display = ("title", "created_at", "updated_at", "chapter")
    list_filter = ("grades", "created_at", "updated_at")
    search_fields = ("title", "content")
    readonly_fields = ("created_at", "updated_at")
    date_hierarchy = "created_at"
    raw_id_fields = ("chapter", "subject")
    filter_horizontal = ("grades",)
    actions = ["copy_notes"]

    def copy_notes(self, request, queryset):
        """Copy selected notes with all their properties"""
        copied_count = 0
        for original_note in queryset:
            # Get all related data before copying
            original_grades = list(original_note.grades.all())

            # Copy the note
            note_copy = Note.objects.get(pk=original_note.pk)
            note_copy.pk = None
            note_copy.id = None
            note_copy.title = f"{original_note.title} (Copy)"
            note_copy.save()

            # Copy ManyToMany relationships
            note_copy.grades.set(original_grades)

            copied_count += 1

        self.message_user(
            request,
            f"{copied_count} note(s) were successfully copied.",
            messages.SUCCESS,
        )

    copy_notes.short_description = "Copy selected notes"


@admin.register(Chapter)
class ChapterAdmin(admin.ModelAdmin):
    list_display = ("name", "subject", "is_active")
    list_filter = ("is_active", "subject__grades")
    search_fields = ("name", "description", "subject__name")
    list_editable = ("is_active",)
    raw_id_fields = ("subject",)


@admin.register(Video)
class VideoAdmin(admin.ModelAdmin):
    list_display = ("title", "subject", "is_active", "file_preview")
    list_filter = ("is_active", "subject__grades")
    search_fields = ("title", "subject__name")
    list_editable = ("is_active",)
    raw_id_fields = ("chapter", "subject")
    actions = ["copy_videos"]

    def file_preview(self, obj):
        if obj.file:
            return format_html(
                '<a href="{}" target="_blank">View File</a>', obj.file.url
            )
        return "No file"

    file_preview.short_description = "File"

    def copy_videos(self, request, queryset):
        """Copy selected videos with all their properties"""
        copied_count = 0
        for original_video in queryset:
            # Copy the video
            video_copy = Video.objects.get(pk=original_video.pk)
            video_copy.pk = None
            video_copy.id = None
            video_copy.title = f"{original_video.title} (Copy)"
            video_copy.save()

            copied_count += 1

        self.message_user(
            request,
            f"{copied_count} video(s) were successfully copied.",
            messages.SUCCESS,
        )

    copy_videos.short_description = "Copy selected videos"


@admin.register(News)
class NewsAdmin(admin.ModelAdmin):
    list_display = ("title", "is_active", "created_at")
    list_filter = ("is_active", "created_at")
    search_fields = ("title", "content")
    list_editable = ("is_active",)
    readonly_fields = ("created_at",)
    date_hierarchy = "created_at"


@admin.register(Package)
class PackageAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "price",
        "duration_days",
        "invite_point",
        "is_active",
        "exams_count",
        "subjects_count",
        "users_count",
    )
    list_filter = ("is_active", "duration_days", "grade")
    search_fields = ("name", "description")
    list_editable = ("is_active", "price", "invite_point")
    filter_horizontal = ("exams", "subjects", "users", "devices")
    readonly_fields = ("users", "devices")

    def exams_count(self, obj):
        return obj.exams.count()

    exams_count.short_description = "Exams Count"

    def subjects_count(self, obj):
        return obj.subjects.count()

    subjects_count.short_description = "Subjects Count"

    def users_count(self, obj):
        return obj.users.count()

    users_count.short_description = "Users Count"


@admin.register(PaymentMethod)
class PaymentMethodAdmin(admin.ModelAdmin):
    list_display = (
        "bank_name",
        "account_name",
        "account_number",
        "is_active",
        "image_preview",
    )
    list_filter = ("is_active", "bank_name")
    search_fields = ("bank_name", "account_name", "account_number")
    list_editable = ("is_active",)

    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" width="50" height="30" />', obj.image.url)
        return "No image"

    image_preview.short_description = "Image Preview"


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        "user_phone",
        "package",
        "amount",
        "method",
        "referral_code",
        "successful",
        "created_at",
    )
    list_filter = ("successful", "created_at", "method__bank_name", "package__name")
    search_fields = (
        "user__phone_number",
        "package__name",
        "method__bank_name",
        "referral_code",
    )
    readonly_fields = ("created_at",)
    date_hierarchy = "created_at"
    actions = ["approve_payments", "mark_payments_successful", "mark_payments_failed"]

    def user_phone(self, obj):
        return obj.user.phone_number

    user_phone.short_description = "User Phone"
    user_phone.admin_order_field = "user__phone_number"

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("user", "package", "method")

    def approve_payments(self, request, queryset):
        from django.db.models.signals import post_save
        from django.dispatch import Signal

        # Import the signal from signals.py
        from .signals import payment_successful

        approved_count = 0
        for payment in queryset:
            if (
                not payment.successful
            ):  # Only approve payments that aren't already successful
                payment.successful = True
                payment.save()

                # Send the signal to add user to package content
                payment_successful.send(
                    sender=Payment,
                    user=payment.user,
                    package=payment.package,
                    amount=payment.amount,
                    payment=payment,
                )
                approved_count += 1

        if approved_count > 0:
            self.message_user(
                request,
                f"{approved_count} payments were successfully approved and users added to package content.",
                messages.SUCCESS,
            )
        else:
            self.message_user(
                request,
                "No payments were approved. All selected payments are already successful.",
                messages.WARNING,
            )

    approve_payments.short_description = (
        "Approve selected payments and add users to package content"
    )

    def mark_payments_successful(self, request, queryset):
        updated = queryset.update(successful=True)
        self.message_user(request, f"{updated} payments were marked as successful.")

    mark_payments_successful.short_description = "Mark selected payments as successful"

    def mark_payments_failed(self, request, queryset):
        updated = queryset.update(successful=False)
        self.message_user(request, f"{updated} payments were marked as failed.")

    mark_payments_failed.short_description = "Mark selected payments as failed"


@admin.register(FAQ)
class FAQAdmin(admin.ModelAdmin):
    list_display = ("question", "answer")
    search_fields = ("question", "answer")
    list_editable = ("answer",)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("title", "message", "type", "is_read", "created_at")
    list_filter = ("is_read", "created_at")
    search_fields = ("title", "message")
    list_editable = ("is_read",)
    readonly_fields = ("created_at",)
    date_hierarchy = "created_at"


@admin.register(AppHeaderText)
class AppHeaderTextAdmin(admin.ModelAdmin):
    list_display = ("text", "grade", "is_active")
    list_filter = ("grade", "is_active")
    search_fields = ("text", "grade__name")
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(Competetion)
class CompetetionAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "is_closed",
        "is_archived",
        "exams_count",
        "grades_count",
        "participants_count",
        "created_at",
    )
    list_filter = ("is_closed", "is_archived", "created_at")
    search_fields = ("name",)
    list_editable = ("is_closed", "is_archived")
    filter_horizontal = ("exams", "grades")
    readonly_fields = ("created_at", "updated_at")
    date_hierarchy = "created_at"

    def exams_count(self, obj):
        return obj.exams.count()

    exams_count.short_description = "Exams Count"

    def grades_count(self, obj):
        return obj.grades.count()

    grades_count.short_description = "Grades Count"

    def participants_count(self, obj):
        return obj.score_boards.count()

    participants_count.short_description = "Participants"


@admin.register(UserAnswer)
class UserAnswerAdmin(admin.ModelAdmin):
    list_display = (
        "user_phone",
        "exam_name",
        "question_preview",
        "answer_preview",
        "is_correct",
        "created_at",
    )
    list_filter = ("is_correct", "created_at", "exam__exam_type", "exam__subject")
    search_fields = (
        "user__phone_number",
        "exam__name",
        "question__content",
        "answer__content",
    )
    readonly_fields = ("created_at", "updated_at")
    date_hierarchy = "created_at"
    raw_id_fields = ("user", "exam", "question", "answer")

    def user_phone(self, obj):
        return obj.user.phone_number if obj.user else "Anonymous"

    user_phone.short_description = "User Phone"
    user_phone.admin_order_field = "user__phone_number"

    def exam_name(self, obj):
        return obj.exam.name

    exam_name.short_description = "Exam"
    exam_name.admin_order_field = "exam__name"

    def question_preview(self, obj):
        return (
            obj.question.content[:50] + "..."
            if len(obj.question.content) > 50
            else obj.question.content
        )

    question_preview.short_description = "Question"

    def answer_preview(self, obj):
        return obj.answer.content

    answer_preview.short_description = "Answer"

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .select_related("user", "exam", "question", "answer")
        )


@admin.register(CompetitionExamScore)
class CompetitionExamScoreAdmin(admin.ModelAdmin):
    list_display = (
        "user_phone",
        "competetion_name",
        "exam_name",
        "score",
        "correct_answers",
        "total_questions",
        "percentage",
        "updated_at",
    )
    list_filter = ("competetion", "exam", "updated_at")
    search_fields = (
        "user__phone_number",
        "competetion__name",
        "exam__name",
    )
    readonly_fields = (
        "score",
        "correct_answers",
        "total_questions",
        "created_at",
        "updated_at",
    )
    autocomplete_fields = ("user", "competetion", "exam")
    ordering = ("-score", "-updated_at")

    def user_phone(self, obj):
        return obj.user.phone_number if obj.user else "Anonymous"

    user_phone.short_description = "User Phone"
    user_phone.admin_order_field = "user__phone_number"

    def competetion_name(self, obj):
        return obj.competetion.name

    competetion_name.short_description = "Competition"
    competetion_name.admin_order_field = "competetion__name"

    def exam_name(self, obj):
        return obj.exam.name

    exam_name.short_description = "Exam"
    exam_name.admin_order_field = "exam__name"

    def percentage(self, obj):
        if obj.total_questions > 0:
            return f"{(obj.correct_answers / obj.total_questions * 100):.1f}%"
        return "0%"

    percentage.short_description = "Percentage"

    def get_queryset(self, request):
        return (
            super().get_queryset(request).select_related("user", "competetion", "exam")
        )


@admin.register(ScoreBoard)
class ScoreBoardAdmin(admin.ModelAdmin):
    list_display = (
        "user_phone",
        "competetion_name",
        "score",
        "exams_completed",
        "rank",
        "updated_at",
    )
    list_filter = ("competetion", "updated_at")
    search_fields = (
        "user__phone_number",
        "competetion__name",
    )
    readonly_fields = ("score", "created_at", "updated_at")
    raw_id_fields = ("user", "competetion")
    ordering = ("-score", "-updated_at")

    def user_phone(self, obj):
        return obj.user.phone_number if obj.user else "Anonymous"

    user_phone.short_description = "User Phone"
    user_phone.admin_order_field = "user__phone_number"

    def competetion_name(self, obj):
        return obj.competetion.name

    competetion_name.short_description = "Competition"
    competetion_name.admin_order_field = "competetion__name"

    def exams_completed(self, obj):
        return obj.competetion.exam_scores.filter(user=obj.user).count()

    exams_completed.short_description = "Exams Completed"

    def rank(self, obj):
        """Calculate user's rank in the competition"""
        higher_scores = ScoreBoard.objects.filter(
            competetion=obj.competetion, score__gt=obj.score
        ).count()
        return higher_scores + 1

    rank.short_description = "Rank"

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("user", "competetion")


@admin.register(StudyPlan)
class StudyPlanAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "title",
        "subject",
        "due_date",
        "is_completed",
        "repeat_days",
        "start_date",
        "end_date",
        "created_at",
        "updated_at",
        "completed_dates",
    )
    list_filter = ("is_completed", "created_at", "updated_at")
    search_fields = ("user", "title", "subject")
    readonly_fields = ("created_at", "updated_at")
    date_hierarchy = "created_at"
    autocomplete_fields = ("user",)


@admin.register(Testimonial)
class TestimonialAdmin(admin.ModelAdmin):
    list_display = ("name", "title", "is_active", "created_at")
    list_filter = ("is_active", "created_at")
    search_fields = ("name", "title", "testimonial")
    list_editable = ("is_active",)
    readonly_fields = ("created_at", "updated_at")
    date_hierarchy = "created_at"


@admin.register(SuccessStoryCategory)
class SuccessStoryCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "is_active", "success_stories_count", "created_at")
    list_filter = ("is_active", "created_at")
    search_fields = ("name", "description")
    list_editable = ("is_active",)
    readonly_fields = ("created_at", "updated_at")
    date_hierarchy = "created_at"

    def success_stories_count(self, obj):
        return obj.success_stories.count()

    success_stories_count.short_description = "Success Stories Count"


@admin.register(SuccessStory)
class SuccessStoryAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "category",
        "student_name",
        "achievement",
        "is_active",
        "created_at",
    )
    list_filter = ("is_active", "category", "created_at")
    search_fields = ("title", "content", "student_name", "achievement")
    list_editable = ("is_active",)
    readonly_fields = ("created_at", "updated_at")
    date_hierarchy = "created_at"
    raw_id_fields = ("category",)

from colorfield.fields import ColorField
from django.core import validators
from django.db import models


# Create your models here.
class Grade(models.Model):
    app_package = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        choices=[
            # ("com.entrance_tricks.app", "Entrance Tricks"),
            ("com.vector_academy.app", "Entrance Tricks"),
            # ("com.ethio_entrance_tricks.app", "Ethio Entrance Tricks"),
            ("com.freshman_tricks.app", "Freshman Tricks"),
            ("com.ministry_tricks.app", "Ministry Tricks"),
            ("com.remedial_tricks.app", "Remedial Tricks (old)"),
            ("com.remedialtricks.app", "Remedial Tricks (new)"),
            ("com.ethio_exit_exam.app", "Ethio Exit Exam"),
            ("com.zemen_academy.app", "Zemen Academy"),
            ("com.vector_academy.app", "Vector Academy"),
        ],
    )
    name = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)
    users = models.ManyToManyField("account.User", related_name="grades", blank=True)

    def __str__(self):

        return self.name


class Subject(models.Model):
    name = models.CharField(max_length=255)
    grades = models.ManyToManyField(Grade, related_name="subjects", blank=True)
    icon = models.ImageField(upload_to="subjects/", blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    devices = models.ManyToManyField(
        "account.Device", related_name="subjects", blank=True
    )
    is_active = models.BooleanField(default=True)
    is_free = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ["-created_at"]


class Chapter(models.Model):
    name = models.CharField(max_length=255)
    chapter_number = models.IntegerField(default=1)
    description = models.TextField()
    subject = models.ForeignKey(
        Subject, on_delete=models.CASCADE, related_name="chapters"
    )
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ["chapter_number"]
        unique_together = ["subject", "chapter_number"]


class Exam(models.Model):
    name = models.CharField(max_length=255)
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name="exams")
    chapter = models.ForeignKey(
        Chapter, on_delete=models.CASCADE, related_name="exams", null=True, blank=True
    )
    grades = models.ManyToManyField(Grade, related_name="exams", blank=True)
    date = models.DateField()
    exam_type = models.CharField(
        max_length=255,
        choices=[
            ("model_exam", "Model Exam"),
            (
                "past_exam",
                "Past Exam",
            ),
            ("quiz", "Quiz"),
        ],
    )
    mode_type = models.CharField(
        max_length=255,
        choices=[
            ("practice", "Practice"),
            ("exam_mode", "Exam Mode"),
            ("both", "Both"),
        ],
        default="both",
    )
    is_active = models.BooleanField(default=True)
    total_questions = models.IntegerField(default=0)
    devices = models.ManyToManyField("account.Device", related_name="exams", blank=True)
    is_free = models.BooleanField(default=False)

    given_time_in_minutes = models.IntegerField(
        default=60, help_text="Duration in minutes"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name


class QuestionInstruction(models.Model):
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.content[:50]  # Return first 50 characters of the instruction


class Question(models.Model):
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name="questions")
    image = models.ImageField(upload_to="questions/", blank=True, null=True)
    explanation = models.TextField(blank=True, null=True)
    content = models.TextField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    instruction = models.ForeignKey(
        QuestionInstruction,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="questions",
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.content[:50]  # Return first 50 characters of the question content


class Choice(models.Model):
    question = models.ForeignKey(
        Question, on_delete=models.CASCADE, related_name="choices"
    )
    content = models.CharField(max_length=255)
    is_correct = models.BooleanField(default=False)

    def __str__(self):
        return self.content


class Note(models.Model):
    title = models.CharField(max_length=255)
    content = models.CharField(max_length=255, choices=[("pdf", "PDF")])
    chapter = models.ForeignKey(
        Chapter, on_delete=models.CASCADE, related_name="notes", null=True, blank=True
    )
    subject = models.ForeignKey(
        Subject, on_delete=models.CASCADE, related_name="notes", null=True, blank=True
    )
    grades = models.ManyToManyField(Grade, related_name="notes", blank=True)
    file = models.FileField(
        upload_to="notes/",
        blank=False,
        null=True,
        validators=[validators.FileExtensionValidator(["pdf"])],
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class Video(models.Model):
    title = models.CharField(max_length=255)
    thumbnail = models.ImageField(upload_to="videos/", blank=True, null=True)
    file = models.FileField(upload_to="videos/", blank=False, null=False)
    subject = models.ForeignKey(
        Subject, on_delete=models.CASCADE, related_name="videos"
    )
    chapter = models.ForeignKey(
        Chapter, on_delete=models.CASCADE, related_name="videos", null=True, blank=True
    )
    duration_in_minutes = models.IntegerField(default=60)
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class News(models.Model):
    title = models.CharField(max_length=255)
    cover_image = models.ImageField(upload_to="news/", blank=True, null=True)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    category = models.CharField(max_length=255, default="general")
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class Package(models.Model):
    name = models.CharField(max_length=255)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    duration_days = models.IntegerField(default=365)
    invite_point = models.IntegerField(
        default=0,
        help_text="Points awarded to agent when a referred user purchases this package",
    )
    exams = models.ManyToManyField(Exam, related_name="packages", blank=True)
    subjects = models.ManyToManyField(Subject, related_name="packages", blank=True)
    grade = models.ForeignKey(
        Grade, on_delete=models.CASCADE, related_name="packages", null=True, blank=True
    )
    users = models.ManyToManyField("account.User", related_name="packages", blank=True)
    devices = models.ManyToManyField(
        "account.Device", related_name="packages", blank=True
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name


class PaymentMethod(models.Model):
    image = models.ImageField(upload_to="payment_methods/")
    bank_name = models.CharField(max_length=255)
    account_number = models.CharField(max_length=255)
    account_name = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.bank_name} - {self.account_name}"


class Payment(models.Model):
    user = models.ForeignKey(
        "account.User", on_delete=models.CASCADE, related_name="payments"
    )
    package = models.ForeignKey(
        Package, on_delete=models.CASCADE, related_name="payments"
    )
    device = models.ForeignKey(
        "account.Device",
        on_delete=models.CASCADE,
        related_name="payments",
        null=True,
        blank=True,
    )
    method = models.ForeignKey(
        PaymentMethod, on_delete=models.CASCADE, related_name="payments"
    )
    receipt = models.FileField(upload_to="payments/", blank=True, null=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    successful = models.BooleanField(default=False)
    referral_code = models.CharField(
        max_length=5,
        null=True,
        blank=True,
        help_text="Referral code used for this payment (case-insensitive)",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Payment of {self.amount} by {self.user}"


class Notification(models.Model):
    user = models.ForeignKey(
        "account.User",
        on_delete=models.CASCADE,
        related_name="notifications",
        blank=True,
        null=True,
    )
    title = models.CharField(max_length=255)
    message = models.TextField()
    type = models.CharField(
        max_length=50,
        choices=[
            ("system", "System"),
            ("payment", "Payment"),
            ("new_content", "New Content"),
        ],
        default="system",
    )
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Notification for {self.user}: {self.title}"


class FAQ(models.Model):
    question = models.CharField(max_length=255)
    answer = models.TextField()
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.question


class AppHeaderText(models.Model):
    text = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)
    gradient_start_color = ColorField(blank=True, null=True)
    gradient_end_color = ColorField(blank=True, null=True)
    grade = models.ForeignKey(
        Grade,
        on_delete=models.CASCADE,
        related_name="app_header_texts",
        null=True,
        blank=True,
    )
    tag_line_text_color = ColorField(blank=True, null=True)
    text_color = ColorField(blank=True, null=True)
    show_tag_line_text = models.BooleanField(default=False)
    tag_line_text = models.CharField(max_length=255, blank=True, null=True)
    telegram_channel_url = models.URLField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class UserAnswer(models.Model):
    user = models.ForeignKey(
        "account.User",
        on_delete=models.CASCADE,
        related_name="user_answers",
        null=True,
        blank=True,
    )
    exam = models.ForeignKey(
        Exam, on_delete=models.CASCADE, related_name="user_answers"
    )
    question = models.ForeignKey(
        Question, on_delete=models.CASCADE, related_name="user_answers"
    )
    answer = models.ForeignKey(
        Choice, on_delete=models.CASCADE, related_name="user_answers"
    )
    is_correct = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user.username} - {self.exam.name} - {self.question.content}"


class Competetion(models.Model):
    name = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    exams = models.ManyToManyField(Exam, related_name="competetions", blank=True)
    grades = models.ManyToManyField(
        Grade,
        related_name="competetions",
        blank=True,
    )
    closing_date = models.DateTimeField(blank=True, null=True)
    opening_date = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_closed = models.BooleanField(default=False)
    is_archived = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name


class ScoreBoard(models.Model):
    user = models.ForeignKey(
        "account.User",
        on_delete=models.CASCADE,
        related_name="score_boards",
        null=True,
        blank=True,
    )
    competetion = models.ForeignKey(
        Competetion, on_delete=models.CASCADE, related_name="score_boards"
    )
    score = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ["user", "competetion"]
        ordering = ["-score", "updated_at"]

    def __str__(self):
        return f"{self.user} - {self.competetion.name} - {self.score}"


class CompetitionExamScore(models.Model):
    """Store score of every exam for every user in a competition"""

    user = models.ForeignKey(
        "account.User",
        on_delete=models.CASCADE,
        related_name="competition_exam_scores",
        null=True,
        blank=True,
    )
    competetion = models.ForeignKey(
        Competetion, on_delete=models.CASCADE, related_name="exam_scores"
    )
    exam = models.ForeignKey(
        Exam, on_delete=models.CASCADE, related_name="competition_scores"
    )
    score = models.IntegerField(default=0)
    total_questions = models.IntegerField(default=0)
    correct_answers = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ["user", "competetion", "exam"]
        ordering = ["-score", "updated_at"]

    def __str__(self):
        return (
            f"{self.user} - {self.competetion.name} - {self.exam.name} - {self.score}"
        )


class StudyPlan(models.Model):
    user = models.ForeignKey(
        "account.User",
        on_delete=models.CASCADE,
        related_name="study_plans",
        null=True,
        blank=True,
    )
    title = models.CharField(max_length=255)
    description = models.TextField()
    subject = models.CharField(max_length=255, null=True, blank=True)
    due_date = models.DateTimeField(blank=True, null=True)
    is_completed = models.BooleanField(default=False)
    repeat_days = models.JSONField(
        default=list,
        blank=True,
        null=True,
    )
    completed_dates = models.JSONField(
        default=list,
        blank=True,
        null=True,
    )
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class UserExamAttempt(models.Model):
    user = models.ForeignKey(
        "account.User",
        on_delete=models.CASCADE,
        related_name="user_exam_attempts",
        null=True,
        blank=True,
    )
    exam = models.ForeignKey(
        Exam, on_delete=models.CASCADE, related_name="user_exam_attempts"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

        unique_together = ["user", "exam"]

    def __str__(self):
        return f"{self.user} - {self.exam.name}"


class Testimonial(models.Model):
    name = models.CharField(max_length=255)
    title = models.CharField(max_length=255, blank=True, null=True)
    image = models.ImageField(upload_to="testimonials/", blank=True, null=True)
    testimonial = models.TextField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name


class SuccessStoryCategory(models.Model):
    name = models.CharField(max_length=255, unique=True)
    description = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "Success Story Categories"

    def __str__(self):
        return self.name


class SuccessStory(models.Model):
    title = models.CharField(max_length=255)
    content = models.TextField()
    category = models.ForeignKey(
        SuccessStoryCategory,
        on_delete=models.CASCADE,
        related_name="success_stories",
    )
    image = models.ImageField(upload_to="success_stories/", blank=True, null=True)
    student_name = models.CharField(max_length=255, blank=True, null=True)
    student_photo = models.ImageField(
        upload_to="success_stories/students/", blank=True, null=True
    )
    achievement = models.CharField(max_length=255, blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "Success Stories"

    def __str__(self):
        return self.title

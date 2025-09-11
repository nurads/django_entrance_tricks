from django.db import models


# Create your models here.
class Grade(models.Model):
    name = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)

    def __str__(self):

        return self.name


class Subject(models.Model):
    name = models.CharField(max_length=255)
    grade = models.ForeignKey(Grade, on_delete=models.CASCADE, related_name="subjects")
    icon = models.ImageField(upload_to="subjects/", blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    devices = models.ManyToManyField(
        "account.Device", related_name="subjects", blank=True
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class Exam(models.Model):
    name = models.CharField(max_length=255)
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name="exams")
    date = models.DateField()
    exam_type = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)
    devices = models.ManyToManyField("account.Device", related_name="exams", blank=True)

    def __str__(self):
        return self.name


class Question(models.Model):
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name="questions")
    image = models.ImageField(upload_to="questions/", blank=True, null=True)
    content = models.TextField()
    is_active = models.BooleanField(default=True)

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
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title


class Chapter(models.Model):
    title = models.CharField(max_length=255)
    description = models.TextField()
    subject = models.ForeignKey(
        Subject, on_delete=models.CASCADE, related_name="chapters"
    )
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.title


class Video(models.Model):
    title = models.CharField(max_length=255)
    file = models.FileField(upload_to="videos/")
    subject = models.ForeignKey(
        Subject, on_delete=models.CASCADE, related_name="videos"
    )
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.title


class News(models.Model):
    title = models.CharField(max_length=255)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.title


class Package(models.Model):
    name = models.CharField(max_length=255)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    duration_days = models.IntegerField(default=365)
    exams = models.ManyToManyField(Exam, related_name="packages", blank=True)
    subjects = models.ManyToManyField(Subject, related_name="packages", blank=True)
    users = models.ManyToManyField("account.User", related_name="packages", blank=True)
    devices = models.ManyToManyField("account.Device", related_name="packages", blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class PaymentMethod(models.Model):
    image = models.ImageField(upload_to="payment_methods/")
    bank_name = models.CharField(max_length=255)
    account_number = models.CharField(max_length=255)
    account_name = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.bank_name} - {self.account_name}"


class Payment(models.Model):
    user = models.ForeignKey(
        "account.User", on_delete=models.CASCADE, related_name="payments"
    )
    package = models.ForeignKey(
        Package, on_delete=models.CASCADE, related_name="payments"
    )
    method = models.ForeignKey(
        PaymentMethod, on_delete=models.CASCADE, related_name="payments"
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    timestamp = models.DateTimeField(auto_now_add=True)
    successful = models.BooleanField(default=False)

    def __str__(self):
        return f"Payment of {self.amount} by {self.user}"

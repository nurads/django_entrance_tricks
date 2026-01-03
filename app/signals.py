from django.contrib import messages
from django.db.models import Avg, Count, Q, Sum
from django.db.models.signals import m2m_changed, post_delete, post_save
from django.dispatch import Signal, receiver

from .cache_utils import (
    invalidate_cache_pattern,
    invalidate_exam_cache,
    invalidate_grade_cache,
)
from .models import (
    Competetion,
    CompetitionExamScore,
    Exam,
    Package,
    Payment,
    Question,
    ScoreBoard,
    Subject,
    UserAnswer,
)

# Import Agent model from auth app
try:
    from auth.models import Agent
except ImportError:
    Agent = None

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
                # Invalidate subject cache for this device (using glob pattern *)
                invalidate_cache_pattern(
                    f"subjects:grade:*:device_{payment.device.device_id}"
                )
                invalidate_cache_pattern(
                    f"subjects:*:device_{payment.device.device_id}"
                )

            # Add device to all exams in the package
            for exam in package.exams.all():
                exam.devices.add(payment.device)
                # Invalidate exam-related caches for this device
                invalidate_exam_cache(exam.id)
                # Invalidate device-specific question cache (matches questions:exam:{id}:device_{device_id})
                invalidate_cache_pattern(
                    f"questions:exam:{exam.id}:device_{payment.device.device_id}"
                )
                # Invalidate all device-specific exam caches
                invalidate_cache_pattern("exams:grade:*:device_")
                # Invalidate grade caches that might include this exam
                for grade in exam.grades.all():
                    invalidate_grade_cache(grade.id)

            # Invalidate package cache
            invalidate_cache_pattern("packages:")

        # Award coins to agent if payment has a referral code
        if Agent and payment.referral_code:
            try:
                agent = Agent.objects.filter(
                    referral_code__iexact=payment.referral_code, is_approved=True
                ).first()
                if agent and package.invite_point > 0:
                    # Award coins based on package's invite_point
                    agent.coins += package.invite_point
                    agent.save()
                    print(
                        f"Agent {agent.user.phone_number} (referral: {agent.referral_code}) awarded {package.invite_point} coins for user {user.phone_number}'s purchase of package '{package.name}'."
                    )
            except Exception as e:
                print(f"Error awarding coins to agent: {str(e)}")

        print(
            f"User {user.phone_number} has been added to package '{package.name}' after payment approval."
        )

    except Exception as e:
        print(f"Error adding user to package after payment approval: {str(e)}")
        # In a production environment, you might want to log this error
        # or send a notification to administrators


@receiver(post_save, sender=UserAnswer)
def calculate_user_score(sender, instance, created, **kwargs):
    """
    Signal handler to calculate and update user scores when answers are submitted.
    Updates both CompetitionExamScore and ScoreBoard.
    """
    if not instance.user or not instance.exam:
        return

    try:
        # Calculate score for this exam
        exam_answers = UserAnswer.objects.filter(user=instance.user, exam=instance.exam)

        total_questions = exam_answers.values("question").distinct().count()
        correct_answers = (
            exam_answers.filter(is_correct=True).values("question").distinct().count()
        )

        # Calculate score (percentage or points)
        score = (
            int((correct_answers / total_questions * 100)) if total_questions > 0 else 0
        )

        # Update or create CompetitionExamScore for each competition this exam belongs to
        competitions = Competetion.objects.filter(
            exams=instance.exam, is_closed=False, is_archived=False
        )

        for competition in competitions:
            # Update or create exam score
            exam_score, created = CompetitionExamScore.objects.get_or_create(
                user=instance.user,
                competetion=competition,
                exam=instance.exam,
                defaults={
                    "score": score,
                    "total_questions": total_questions,
                    "correct_answers": correct_answers,
                },
            )

            if not created:
                exam_score.score = score
                exam_score.total_questions = total_questions
                exam_score.correct_answers = correct_answers
                exam_score.save()

            # Update or create total ScoreBoard for this competition
            # Sum all exam scores for this user in this competition
            total_score = (
                CompetitionExamScore.objects.filter(
                    user=instance.user, competetion=competition
                ).aggregate(total=Sum("score"))["total"]
                or 0
            )

            score_board, created = ScoreBoard.objects.get_or_create(
                user=instance.user,
                competetion=competition,
                defaults={"score": total_score},
            )

            if not created:
                score_board.score = total_score
                score_board.save()

            # Invalidate leaderboard cache
            invalidate_cache_pattern(f"leaderboard:competition:{competition.id}")

            # # Generate suggestions based on performance
            # if score < 60:  # If score is below 60%
            #     generate_suggestions_for_user(instance.user, instance.exam)

    except Exception as e:
        print(f"Error calculating user score: {str(e)}")
        # In a production environment, you might want to log this error


# Cache invalidation signals
@receiver(post_save, sender=Exam)
def invalidate_exam_cache_on_save(sender, instance, **kwargs):
    """Invalidate exam-related caches when an exam is saved."""
    invalidate_exam_cache(instance.id)
    # Invalidate all device-specific question caches for this exam
    invalidate_cache_pattern(f"questions:exam:{instance.id}:")
    # Invalidate all device-specific exam caches (using glob pattern *)
    invalidate_cache_pattern("exams:grade:*:device_")

    # Invalidate grade caches if exam is associated with grades
    for grade in instance.grades.all():
        invalidate_grade_cache(grade.id)


@receiver(post_delete, sender=Exam)
def invalidate_exam_cache_on_delete(sender, instance, **kwargs):
    """Invalidate exam-related caches when an exam is deleted."""
    invalidate_exam_cache(instance.id)
    # Invalidate all device-specific question caches for this exam
    invalidate_cache_pattern(f"questions:exam:{instance.id}:")
    # Invalidate all device-specific exam caches (using glob pattern *)
    invalidate_cache_pattern("exams:grade:*:device_")

    # Invalidate grade caches
    for grade in instance.grades.all():
        invalidate_grade_cache(grade.id)


@receiver(post_save, sender=Question)
def invalidate_question_cache_on_save(sender, instance, **kwargs):
    """Invalidate question caches when a question is saved."""
    invalidate_exam_cache(instance.exam_id)
    # Invalidate all device-specific question caches for this exam
    # Pattern matches: questions:exam:{exam_id}:{device_id}
    invalidate_cache_pattern(f"questions:exam:{instance.exam_id}:")


@receiver(post_delete, sender=Question)
def invalidate_question_cache_on_delete(sender, instance, **kwargs):
    """Invalidate question caches when a question is deleted."""
    invalidate_exam_cache(instance.exam_id)
    # Invalidate all device-specific question caches for this exam
    # Pattern matches: questions:exam:{exam_id}:{device_id}
    invalidate_cache_pattern(f"questions:exam:{instance.exam_id}:")


@receiver(m2m_changed, sender=Exam.grades.through)
def invalidate_exam_grade_cache(sender, instance, action, **kwargs):
    """Invalidate grade caches when exam-grade relationships change."""
    if action in ["post_add", "post_remove", "post_clear"]:
        invalidate_exam_cache(instance.id)
        # Invalidate all device-specific caches (using glob pattern *)
        invalidate_cache_pattern(f"questions:exam:{instance.id}:")
        invalidate_cache_pattern("exams:grade:*:device_")

        # Invalidate all grade caches
        for grade in instance.grades.all():
            invalidate_grade_cache(grade.id)


@receiver(m2m_changed, sender=Exam.devices.through)
def invalidate_exam_device_cache(sender, instance, action, **kwargs):
    """Invalidate exam caches when device-exam relationships change."""
    if action in ["post_add", "post_remove", "post_clear"]:
        invalidate_exam_cache(instance.id)
        # Invalidate all device-specific question caches for this exam
        invalidate_cache_pattern(f"questions:exam:{instance.id}:")
        # Invalidate all device-specific exam caches (using glob pattern *)
        invalidate_cache_pattern("exams:grade:*:device_")
        # Invalidate grade caches
        for grade in instance.grades.all():
            invalidate_grade_cache(grade.id)


@receiver(m2m_changed, sender=Subject.devices.through)
def invalidate_subject_device_cache(sender, instance, action, **kwargs):
    """Invalidate subject caches when device-subject relationships change."""
    if action in ["post_add", "post_remove", "post_clear"]:
        # Invalidate all subject caches (device-specific)
        invalidate_cache_pattern("subjects:")
        # Also invalidate exam caches for exams in this subject
        for exam in instance.exams.all():
            invalidate_exam_cache(exam.id)
            invalidate_cache_pattern(f"questions:exam:{exam.id}:")


@receiver(post_save, sender=Subject)
def invalidate_subject_cache_on_save(sender, instance, **kwargs):
    """Invalidate subject caches when a subject is saved."""
    invalidate_cache_pattern("subjects:")


@receiver(post_save, sender=Package)
def invalidate_package_cache_on_save(sender, instance, **kwargs):
    """Invalidate package caches when a package is saved."""
    invalidate_cache_pattern("packages:")


@receiver(post_save, sender=CompetitionExamScore)
def invalidate_leaderboard_cache_on_score_update(sender, instance, **kwargs):
    """Invalidate leaderboard cache when scores are updated."""
    invalidate_cache_pattern(f"leaderboard:competition:{instance.competetion_id}")
    invalidate_cache_pattern(f"leaderboard:exam:{instance.exam_id}")

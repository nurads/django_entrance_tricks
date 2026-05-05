from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.db.models import F, Prefetch, Q, Sum, Value
from django.db.models.expressions import Window
from django.db.models.functions import Concat, DenseRank, Rank
from django.shortcuts import redirect, render
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_http_methods
from django.views.decorators.vary import vary_on_headers
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.mixins import CreateModelMixin, ListModelMixin
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import GenericViewSet

from .cache_utils import (
    CacheManager,
    cache_exam_questions,
    cache_exams_by_grade,
    get_cache_key,
    invalidate_exam_cache,
    invalidate_grade_cache,
)
from .models import (
    FAQ,
    AppHeaderText,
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
    ScoreBoard,
    StudyPlan,
    Subject,
    SuccessStory,
    SuccessStoryCategory,
    Testimonial,
    UserAnswer,
    UserExamAttempt,
    Video,
)
from .serializers import (
    AppHeaderTextSerializer,
    CompetetionSerializer,
    CompetitionExamScoreSerializer,
    ExamSerializer,
    FAQSerializer,
    FullExamSerializer,
    GradeSerializer,
    LeaderboardEntrySerializer,
    NewsSerializer,
    NoteReadSerializer,
    NotificationSerializer,
    PackageSerializer,
    PaymentMethodSerializer,
    PaymentSerializer,
    QuestionSerializer,
    ScoreBoardSerializer,
    StudyPlanSerializer,
    SubjectSerializer,
    SuccessStoryCategorySerializer,
    SuccessStorySerializer,
    TestimonialSerializer,
    UserAnswerSerializer,
    VideoReadSerializer,
)

User = get_user_model()

# Create your views here.


class PackageViewset(viewsets.ReadOnlyModelViewSet):
    queryset = (
        Package.objects.filter(is_active=True)
        .select_related("grade")
        .prefetch_related("exams", "subjects", "users", "devices")
    )
    serializer_class = PackageSerializer
    filterset_fields = ["grade", "subjects"]
    search_fields = ["name", "description"]
    ordering_fields = ["price", "duration_days"]
    ordering = ["-price"]
    pagination_class = None  # Disable pagination for simplicity

    def get_queryset(self):
        queryset = super().get_queryset()

        grade = self.request.query_params.get("grade")
        subject = self.request.query_params.get("subject")

        if grade:
            queryset = queryset.filter(grade_id=grade)
        if subject:
            queryset = queryset.filter(subjects__id=subject)
        return queryset.distinct()

    @extend_schema(
        summary="Get packages by device",
        description="Get packages by device",
        parameters=[
            OpenApiParameter(
                name="device", description="Device ID", required=True, type=str
            ),
        ],
    )
    def list(self, request, *args, **kwargs):
        # Cache packages list (device-independent as packages are static)
        # grade = request.query_params.get("grade", "")
        # subject = request.query_params.get("subject", "")
        # cache_key = get_cache_key("packages", grade=grade, subject=subject)

        # cached_response = cache.get(cache_key)
        # if cached_response:
        #     return Response(cached_response)

        response = super().list(request, *args, **kwargs)

        # Cache for 30 minutes
        # cache.set(cache_key, response.data, settings.CACHE_TTL.get("packages", 1800))

        return response


class GradeViewset(viewsets.ReadOnlyModelViewSet):
    queryset = Grade.objects.all()
    serializer_class = GradeSerializer
    pagination_class = None  # Disable pagination for simplicity
    filterset_fields = ["is_active"]
    search_fields = ["name", "app_package"]
    ordering_fields = ["name"]
    ordering = ["name"]

    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    def get_queryset(self):
        queryset = super().get_queryset()
        app_package = self.request.query_params.get("app_package")

        if app_package:
            if app_package.lower() == "com.entrancetricks.app":
                queryset = queryset.filter(Q(app_package="com.vector_academy.app"))
            else:
                queryset = queryset.filter(app_package=app_package)

        return queryset.distinct()


class SubjectViewset(viewsets.ReadOnlyModelViewSet):
    serializer_class = SubjectSerializer
    pagination_class = None  # Disable pagination for simplicity
    filterset_fields = ["grade", "is_active"]
    search_fields = ["name", "description"]
    ordering_fields = ["name"]
    ordering = ["name"]

    def get_queryset(self):
        grade_id = self.request.query_params.get("grade")
        if grade_id:
            return Subject.objects.filter(
                grades__in=[grade_id], is_active=True
            ).prefetch_related("grades", "devices")
        user = self.request.user
        if user.is_authenticated and user.is_staff:
            return Subject.objects.filter(is_active=True).prefetch_related(
                "grades", "devices"
            )
        return Subject.objects.filter(is_active=True).prefetch_related(
            "grades", "devices"
        )

    @extend_schema(
        summary="Get subjects by device",
        description="Get subjects by device",
        parameters=[
            OpenApiParameter(
                name="device", description="Device ID", required=True, type=str
            ),
            OpenApiParameter(
                name="grade", description="Grade ID", required=False, type=str
            ),
        ],
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    # def list(self, request, *args, **kwargs):
    #     # Cache subjects by grade and device
    #     # SECURITY: Device ID is REQUIRED in cache key to ensure users only see
    #     # subjects they have access to (locked vs unlocked content)
    #     grade_id = request.query_params.get("grade", "")
    #     device_id = request.query_params.get("device", "")

    #     if grade_id and device_id:
    #         # Include device_id in cache key for user-specific content
    #         cache_key = get_cache_key("subjects", "grade", grade_id, device=device_id)

    #         cached_response = cache.get(cache_key)
    #         if cached_response:
    #             return Response(cached_response)

    #         response = super().list(request, *args, **kwargs)

    #         # Cache for 1 hour
    #         cache.set(
    #             cache_key, response.data, settings.CACHE_TTL.get("subjects", 3600)
    #         )

    #         return response

    #     return super().list(request, *args, **kwargs)


class ExamViewset(viewsets.ReadOnlyModelViewSet):
    queryset = (
        Exam.objects.all()
        .select_related("subject", "chapter")
        .prefetch_related("grades", "devices", "questions")
    )
    serializer_class = ExamSerializer
    filterset_fields = ["subject", "date", "exam_type", "is_active"]
    search_fields = ["name", "exam_type"]
    ordering_fields = ["date", "name"]
    ordering = ["-date"]
    pagination_class = None  # Disable pagination for simplicity

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        exam_type = self.request.query_params.get("exam_type")
        subject_id = self.request.query_params.get("subject")
        grade_id = self.request.query_params.get("grade")
        exclude_exam_type = self.request.query_params.get("exclude_exam_type")
        chapter_id = self.request.query_params.get("chapter")
        only_unlocked = self.request.query_params.get("only_unlocked")
        device_id = self.request.query_params.get("device")
        mode_type = self.request.query_params.get("mode_type")
        if exam_type:
            queryset = queryset.filter(exam_type=exam_type)
        if subject_id:
            queryset = queryset.filter(subject=subject_id)
        if grade_id:
            queryset = queryset.filter(grades__in=[grade_id])
        if chapter_id:
            queryset = queryset.filter(chapter=chapter_id)
        if exclude_exam_type:
            queryset = queryset.exclude(~Q(exam_type=exclude_exam_type))
        if only_unlocked and user.is_authenticated and not user.is_staff:

            queryset = queryset.filter(
                Q(subject__devices__device_id=device_id, exam_type="quiz")
                | Q(subject__is_free=True, exam_type="quiz")
                | Q(chapter__chapter_number=1, exam_type="quiz")
                | Q(devices__device_id=device_id)
                | Q(is_free=True)
            )
        if mode_type:
            queryset = queryset.filter(Q(mode_type=mode_type) | Q(mode_type="both"))
        return queryset.distinct()

    @extend_schema(
        summary="Get exams by device",
        description="Get exams by device",
        parameters=[
            OpenApiParameter(
                name="device", description="Device ID", required=True, type=str
            ),
            OpenApiParameter(
                name="subject", description="Subject ID", required=False, type=str
            ),
            OpenApiParameter(
                name="grade", description="Grade ID", required=False, type=str
            ),
            OpenApiParameter(
                name="chapter", description="Chapter ID", required=False, type=str
            ),
            OpenApiParameter(
                name="exam_type", description="Exam Type", required=False, type=str
            ),
        ],
    )
    def list(self, request, *args, **kwargs):
        # Cache exams per grade (considering device and lock status)
        # SECURITY: Device ID and only_unlocked params are REQUIRED in cache key
        # to ensure users only see exams they have access to (locked vs unlocked)

        return super().list(request, *args, **kwargs)
        grade_id = request.query_params.get("grade", "")
        exam_type = request.query_params.get("exam_type", "")
        subject_id = request.query_params.get("subject", "")
        chapter_id = request.query_params.get("chapter", "")
        device_id = request.query_params.get("device", "")
        only_unlocked = request.query_params.get("only_unlocked", "")
        mode_type = request.query_params.get("mode_type", "")

        # Only cache if we have device_id to ensure user-specific content
        if grade_id and device_id:
            cache_key = cache_exams_by_grade(
                int(grade_id) if grade_id else 0,
                exam_type=exam_type,
                subject=subject_id,
                chapter=chapter_id,
                device=device_id,
                only_unlocked=only_unlocked,
                mode_type=mode_type,
            )

            cached_response = cache.get(cache_key)
            if cached_response:
                return Response(cached_response)

            response = super().list(request, *args, **kwargs)

            # Cache for 15 minutes
            cache.set(
                cache_key, response.data, settings.CACHE_TTL.get("exams_per_grade", 900)
            )

            return response

        return super().list(request, *args, **kwargs)

    @action(
        detail=True,
        methods=["get"],
        url_path="leaderboard/entries",
        serializer_class=LeaderboardEntrySerializer,
    )
    def get_leaderboard_entries(self, request, *args, **kwargs):
        exam = self.get_object()
        leaderboard = (
            exam.competition_scores.values(
                "user_id",
            )
            .annotate(
                score=Sum("score"),
                user_name=Concat(
                    F("user__first_name"), Value(" "), F("user__last_name")
                ),
                user_image=F("user__profile_pic"),
                exam_name=F("exam__name"),
                competition_name=F("competetion__name"),
                exam_id=F("exam__id"),
                competition_id=F("competetion_id"),
                rank=Window(expression=Rank(), order_by=F("score").desc()),
            )
            .order_by("-score", "updated_at")[:10]
        )
        return Response(leaderboard)

    @action(
        detail=True,
        methods=["post"],
        url_path="submit",
    )
    def attempt(self, request, *args, **kwargs):
        exam = self.get_object()
        UserExamAttempt.objects.get_or_create(user=request.user, exam=exam)
        return Response(status=status.HTTP_200_OK)


class QuestionViewset(viewsets.ReadOnlyModelViewSet):
    queryset = (
        Question.objects.all()
        .select_related("exam", "exam__subject")
        .prefetch_related("choices")
    )
    serializer_class = QuestionSerializer
    filterset_fields = ["exam", "is_active"]
    search_fields = ["content"]
    ordering_fields = ["id"]
    ordering = ["id"]
    pagination_class = None  # Disable pagination for simplicity

    def get_queryset(self):
        exam_id = self.request.query_params.get("exam")
        device_id = self.request.query_params.get("device")
        queryset = super().get_queryset()
        queryset = queryset.filter(is_active=True)
        if not device_id:
            return queryset.none()

        if exam_id:
            queryset = queryset.filter(exam_id=exam_id)

        if self.request.user.is_authenticated and self.request.user.is_staff:
            queryset = queryset.all()

        else:
            queryset = queryset.filter(
                Q(exam__devices__device_id=device_id)
                | Q(exam__is_free=True)
                | Q(exam__subject__devices__device_id=device_id, exam__exam_type="quiz")
                | Q(exam__subject__is_free=True, exam__exam_type="quiz")
                | Q(exam__chapter__chapter_number=1, exam__exam_type="quiz")
                | Q(exam__mode_type="exam_mode")
                | Q(exam__mode_type="both")
            )

        return queryset.distinct().order_by("id")

    @extend_schema(
        summary="Get questions by device",
        description="Get questions by device",
        parameters=[
            OpenApiParameter(
                name="device", description="Device ID", required=True, type=str
            ),
            OpenApiParameter(
                name="exam", description="Exam ID", required=False, type=str
            ),
        ],
    )
    def list(self, request, *args, **kwargs):
        # Cache questions per exam
        # SECURITY: Device ID is REQUIRED in cache key to ensure users only see
        # questions they have access to (locked vs unlocked exams)
        exam_id = request.query_params.get("exam", "")
        device_id = request.query_params.get("device", "")

        if exam_id and device_id:
            # Use consistent cache key format with device included
            cache_key = get_cache_key("questions", "exam", exam_id, device=device_id)

            cached_response = cache.get(cache_key)
            if cached_response:
                return Response(cached_response)

            response = super().list(request, *args, **kwargs)

            # Cache for 30 minutes
            cache.set(
                cache_key,
                response.data,
                settings.CACHE_TTL.get("questions_per_exam", 1800),
            )

            return response

        return super().list(request, *args, **kwargs)


class PaymentMethodViewset(viewsets.ReadOnlyModelViewSet):
    queryset = PaymentMethod.objects.filter(is_active=True)
    serializer_class = PaymentMethodSerializer
    filterset_fields = ["is_active"]
    search_fields = ["bank_name", "account_name"]
    ordering_fields = ["bank_name"]
    ordering = ["bank_name"]
    pagination_class = None  # Disable pagination for simplicity


class PaymentViewset(viewsets.ModelViewSet):
    queryset = Payment.objects.all().select_related(
        "user", "package", "device", "method"
    )
    permission_classes = [IsAuthenticated]
    serializer_class = PaymentSerializer
    filterset_fields = ["package", "user", "method"]
    search_fields = ["package__name", "user__name", "method__name"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]
    pagination_class = None  # Disable pagination for simplicity

    def get_queryset(self):
        user = self.request.user
        device_id = self.request.query_params.get("device")
        queryset = super().get_queryset()
        queryset = queryset.filter(user=user)
        if not device_id:
            return queryset.none()
        queryset = queryset.filter(device__device_id=device_id)
        return queryset


class NewsViewset(
    viewsets.mixins.ListModelMixin,
    viewsets.mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    queryset = News.objects.filter(is_active=True)
    serializer_class = NewsSerializer
    filterset_fields = ["category", "is_active"]
    search_fields = ["title", "content"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]
    pagination_class = None  # Disable pagination for simplicity

    def get_queryset(self):
        queryset = super().get_queryset()
        category = self.request.query_params.get("category")
        if category:
            queryset = queryset.filter(category=category)
        return queryset.order_by("-created_at")


class NoteViewset(viewsets.ReadOnlyModelViewSet):
    queryset = (
        Note.objects.filter(file__isnull=False)
        .exclude(file="")
        .select_related("chapter", "chapter__subject", "subject")
        .prefetch_related("grades")
    )
    serializer_class = NoteReadSerializer
    filterset_fields = ["chapter", "is_active"]
    search_fields = ["title", "content"]
    ordering_fields = ["id"]
    ordering = ["id"]
    pagination_class = None  # Disable pagination for simplicity

    def get_queryset(self):
        queryset = super().get_queryset()
        chapter_id = self.request.query_params.get("chapter")
        subject_id = self.request.query_params.get("subject")
        grade_id = self.request.query_params.get("grade")
        device_id = self.request.query_params.get("device")
        if not device_id:
            return queryset.none()
        if chapter_id:
            queryset = queryset.filter(chapter_id=chapter_id)
        if subject_id:
            queryset = queryset.filter(chapter__subject_id=subject_id)
        if grade_id:
            queryset = queryset.filter(grades__in=[grade_id])

        queryset = queryset.filter(
            Q(subject__devices__device_id=device_id)
            | Q(subject__is_free=True)
            | Q(chapter__chapter_number=1)
        )
        return queryset.distinct()

    @extend_schema(
        summary="Get notes by device",
        description="Get notes by device",
        parameters=[
            OpenApiParameter(
                name="device", description="Device ID", required=True, type=str
            ),
            OpenApiParameter(
                name="chapter", description="Chapter ID", required=False, type=str
            ),
            OpenApiParameter(
                name="subject", description="Subject ID", required=False, type=str
            ),
            OpenApiParameter(
                name="grade", description="Grade ID", required=False, type=str
            ),
        ],
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)


class VideoViewset(viewsets.ReadOnlyModelViewSet):
    queryset = Video.objects.filter(is_active=True).select_related("subject", "chapter")
    serializer_class = VideoReadSerializer
    filterset_fields = ["chapter", "is_active", "subject"]
    search_fields = ["title", "content"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]
    pagination_class = None  # Disable pagination for simplicity

    def get_queryset(self):
        device_id = self.request.query_params.get("device")

        chapter_id = self.request.query_params.get("chapter")
        subject_id = self.request.query_params.get("subject")
        grade_id = self.request.query_params.get("grade")
        queryset = super().get_queryset()
        if not device_id:
            return queryset.none()
        queryset = queryset.filter(is_active=True)
        if chapter_id:
            queryset = queryset.filter(chapter=chapter_id)
        if subject_id:
            queryset = queryset.filter(subject=subject_id)
        if grade_id:
            queryset = queryset.filter(subject__grades__in=[grade_id])

        queryset = queryset.filter(
            Q(subject__devices__device_id=device_id)
            | Q(subject__is_free=True)
            | Q(chapter__chapter_number=1)
        )
        return queryset.distinct()

    @extend_schema(
        summary="Get videos by device",
        description="Get videos by device",
        parameters=[
            OpenApiParameter(
                name="device", description="Device ID", required=True, type=str
            ),
            OpenApiParameter(
                name="chapter", description="Chapter ID", required=False, type=str
            ),
            OpenApiParameter(
                name="subject", description="Subject ID", required=False, type=str
            ),
        ],
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)


class FAQViewset(viewsets.ReadOnlyModelViewSet):
    queryset = FAQ.objects.filter(is_active=True)
    serializer_class = FAQSerializer
    filterset_fields = ["is_active"]
    search_fields = ["question", "answer"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]
    pagination_class = None  # Disable pagination for simplicity


def privacy_policy(request):
    return render(request, "app/privacy_policy.html")


def terms_of_service(request):
    return render(request, "app/tos.html")


@csrf_protect
@require_http_methods(["GET", "POST"])
def delete_account(request):
    if request.method == "POST":
        phone_number = request.POST.get("phone_number", "").strip()
        confirmation = request.POST.get("confirmation", "").strip()

        if not phone_number:
            messages.error(request, "Phone number is required.")
            return render(request, "app/delete_account.html")

        if confirmation.lower() != "delete":
            messages.error(request, "Please type 'DELETE' to confirm account deletion.")
            return render(request, "app/delete_account.html")

        try:
            # Find the user by phone number
            user = User.objects.get(phone_number=phone_number)

            # Delete the user account
            user_name = user.first_name
            user.delete()

            messages.success(
                request,
                f"Account for {user_name} (phone: {phone_number}) has been successfully deleted.",
            )
            return redirect("delete-account-success")

        except User.DoesNotExist:
            messages.error(request, "No account found with this phone number.")
            return render(request, "app/delete_account.html")
        except Exception as e:
            messages.error(
                request,
                "An error occurred while deleting the account. Please try again.",
            )
            return render(request, "app/delete_account.html")

    return render(request, "app/delete_account.html")


def delete_account_success(request):
    return render(request, "app/delete_account_success.html")


class NotificationViewset(viewsets.ModelViewSet):
    queryset = Notification.objects.all().select_related("user")
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["user", "is_read"]
    search_fields = ["title", "message"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]
    pagination_class = None  # Disable pagination for simplicity

    def get_queryset(self):
        user = self.request.user
        return Notification.objects.filter(Q(user=user) | Q(type="system"))


class CompetetionViewset(viewsets.ReadOnlyModelViewSet):
    queryset = Competetion.objects.all().prefetch_related(
        "exams", "grades", "exam_scores"
    )
    serializer_class = CompetetionSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["is_closed", "is_archived"]
    search_fields = ["name"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]
    pagination_class = None  # Disable pagination for simplicity

    def get_queryset(self):
        queryset = super().get_queryset()
        # Filter out archived competitions by default
        exclude_archived = self.request.query_params.get("exclude_archived", "true")
        if exclude_archived.lower() == "true":
            queryset = queryset.filter(is_archived=False)
        return queryset

    @action(
        detail=True,
        methods=["get"],
        serializer_class=LeaderboardEntrySerializer,
        url_path="leaderboard/entries",
    )
    def get_leaderboard_entries(self, request, *args, **kwargs):
        competetion = self.get_object()

        # Cache leaderboard
        cache_key = get_cache_key("leaderboard", "competition", competetion.id)
        cached_response = cache.get(cache_key)

        if cached_response:
            return Response(cached_response)

        leaderboard = (
            competetion.exam_scores.select_related("user")
            .values(
                "user_id",
            )
            .annotate(
                score=Sum("score"),
                user_name=Concat(
                    F("user__first_name"), Value(" "), F("user__last_name")
                ),
                user_image=F("user__profile_pic"),
                exam_name=F("exam__name"),
                exam_id=F("exam__id"),
                competition_name=F("competetion__name"),
                competition_id=F("competetion__id"),
                # rank=Rank("score")
            )
            .annotate(rank=Window(expression=Rank(), order_by=F("score").desc()))
            .order_by("-score", "updated_at")[:10]
        )
        domain = request.build_absolute_uri("/")[:-1]
        for entry in leaderboard:
            entry["user_image"] = f"{domain}{settings.MEDIA_URL}{entry['user_image']}"

        # Cache for 5 minutes
        cache.set(cache_key, leaderboard, settings.CACHE_TTL.get("leaderboard", 300))

        return Response(leaderboard)

    @action(
        detail=False,
        methods=["get"],
        url_path="users/stats",
    )
    def get_users_stats(self, request, *args, **kwargs):
        users_stats = ScoreBoard.objects.annotate(
            rank=Window(
                expression=DenseRank(),
                order_by=[F("score").desc(), F("updated_at").asc()],
            ),
        )
        user_stats = (
            users_stats.filter(user_id=request.user.id)
            .order_by("-score", "updated_at")
            .first()
        )

        if user_stats:
            return Response(
                {
                    "exams_taken": user_stats.competetion.exam_scores.filter(
                        user_id=request.user.id
                    ).count(),
                    "total_score": user_stats.score,
                    "rank": user_stats.rank,
                }
            )
        else:
            return Response(
                {
                    "exams_taken": 0,
                    "total_score": 0,
                    "rank": 0,
                }
            )

    @action(
        detail=True,
        methods=["get"],
        url_path="user/stats",
    )
    def get_user_stats(self, request, *args, **kwargs):
        """Get current user's stats for a specific competition"""
        competetion = self.get_object()
        user = request.user

        # Get all exams in this competition
        all_exams = competetion.exams.all().order_by("name")

        # Get all exam scores for this user in this competition as a dictionary for quick lookup
        exam_scores_dict = {
            exam_score.exam_id: exam_score
            for exam_score in CompetitionExamScore.objects.filter(
                user=user, competetion=competetion
            ).select_related("exam")
        }

        # Get or create scoreboard entry for this user and competition
        score_board, created = ScoreBoard.objects.get_or_create(
            user=user, competetion=competetion, defaults={"score": 0}
        )

        # Calculate total score from exam scores if scoreboard is 0 or was just created
        total_score = sum(
            exam_scores_dict[exam_id].score for exam_id in exam_scores_dict.keys()
        )
        score_board.score = total_score
        score_board.save()

        # Calculate total score
        total_score = score_board.score

        # Build response data using the specified format - include all exams
        exams_list = []
        for exam in all_exams:
            exam_score = exam_scores_dict.get(exam.id)
            exams_list.append(
                {
                    "exam_name": exam.name,
                    "score": exam_score.correct_answers if exam_score else 0,
                    "total_questions": exam.questions.count(),
                    "correct_answers": exam_score.correct_answers if exam_score else 0,
                }
            )

        has_user_attempted = UserAnswer.objects.filter(
            user=user, exam__in=all_exams
        ).exists()

        total_questions = sum(exam.questions.count() for exam in all_exams)

        total_score = sum(exam["score"] for exam in exams_list)

        response_data = {
            "exams": exams_list,
            "total_score": total_score,
            "average_score": (
                total_score / total_questions if total_questions > 0 else 0
            ),
            "competition_name": competetion.name,
            "competition_id": competetion.id,
            "has_user_attempted": has_user_attempted,
            "total_questions": total_questions,
        }

        return Response(response_data)


class UserAnswerViewset(CreateModelMixin, GenericViewSet):
    serializer_class = UserAnswerSerializer
    permission_classes = [IsAuthenticated]

    @action(
        detail=False,
        methods=["post"],
        url_path="bulk-submit",
    )
    def bulk_submit(self, request, *args, **kwargs):
        user_answers = UserAnswerSerializer(
            data=request.data, many=True, context={"request": request}
        )
        user_answers.is_valid(raise_exception=True)
        user_answers.save()
        return Response(status=status.HTTP_200_OK)


class AppHeaderTextViewset(viewsets.ReadOnlyModelViewSet):
    serializer_class = AppHeaderTextSerializer
    queryset = AppHeaderText.objects.filter(is_active=True)
    permission_classes = [AllowAny]

    def get_queryset(self):
        queryset = super().get_queryset()
        grade_id = self.request.query_params.get("grade")
        if grade_id:
            queryset = queryset.filter(grade=grade_id)
        return queryset.distinct().order_by("-created_at")

    @extend_schema(
        summary="Get app header texts by grade",
        description="Get app header texts by grade",
        parameters=[
            OpenApiParameter(
                name="grade", description="Grade ID", required=False, type=str
            ),
        ],
    )
    @method_decorator(cache_page(60 * 60))
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)


class StudyPlanViewset(viewsets.ModelViewSet):
    serializer_class = StudyPlanSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["user", "subject", "is_completed"]
    search_fields = ["title", "description"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]
    pagination_class = None  # Disable pagination for simplicity

    def get_queryset(self):
        user = self.request.user
        return StudyPlan.objects.filter(user=user).select_related("user")


class TestimonialViewset(viewsets.ReadOnlyModelViewSet):
    queryset = Testimonial.objects.filter(is_active=True)
    serializer_class = TestimonialSerializer
    filterset_fields = ["is_active"]
    search_fields = ["name", "title", "testimonial"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]
    pagination_class = None  # Disable pagination for simplicity


class SuccessStoryCategoryViewset(viewsets.ReadOnlyModelViewSet):
    queryset = SuccessStoryCategory.objects.filter(is_active=True)
    serializer_class = SuccessStoryCategorySerializer
    filterset_fields = ["is_active"]
    search_fields = ["name", "description"]
    ordering_fields = ["name"]
    ordering = ["name"]
    pagination_class = None  # Disable pagination for simplicity


class SuccessStoryViewset(viewsets.ReadOnlyModelViewSet):
    queryset = SuccessStory.objects.filter(is_active=True).select_related("category")
    serializer_class = SuccessStorySerializer
    filterset_fields = ["category", "is_active"]
    search_fields = ["title", "content", "student_name", "achievement"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]
    pagination_class = None  # Disable pagination for simplicity

    def get_queryset(self):
        queryset = super().get_queryset()
        category = self.request.query_params.get("category")
        if category:
            queryset = queryset.filter(category_id=category)
        return queryset


class EntranceTricksStatsViewset(ListModelMixin, GenericViewSet):

    pagination_class = None  # Disable pagination for simplicity

    def list(self, request, *args, **kwargs):

        exams = Exam.objects.filter()

        students = User.objects.filter()

        questions = Question.objects.filter()

        return Response(
            {
                "practice_exams": exams.count(),
                "total_students": students.count(),
                "questions": questions.count(),
            }
        )

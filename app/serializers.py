from django.contrib.auth import authenticate, get_user_model
from rest_framework import serializers
from rest_framework.exceptions import ValidationError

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


class BasicChapterSerializer(serializers.ModelSerializer):
    class Meta:
        model = Chapter
        fields = ["id", "chapter_number", "subject", "name", "description"]


class ChoiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Choice
        fields = ["id", "content", "is_correct"]


class GradeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Grade
        fields = ["id", "name"]


class SubjectSerializer(serializers.ModelSerializer):
    chapters = BasicChapterSerializer(many=True, read_only=True)
    is_locked = serializers.SerializerMethodField()

    class Meta:
        model = Subject
        fields = [
            "id",
            "name",
            "description",
            "chapters",
            "created_at",
            "updated_at",
            "is_locked",
            "icon",
        ]

    def get_is_locked(self, obj):
        device_id = self.context.get("request").query_params.get("device")
        user = self.context.get("request").user
        if user.is_authenticated and user.is_staff:
            return False
        if not device_id:
            return True
        return not (obj.devices.filter(device_id=device_id).exists() or obj.is_free)


class ChapterSerializer(serializers.ModelSerializer):
    class Meta:
        model = Chapter
        fields = ["id", "title", "chapter_number", "description", "subject"]


class ExamSerializer(serializers.ModelSerializer):
    subject = SubjectSerializer(read_only=True)
    is_locked = serializers.SerializerMethodField()
    total_questions = serializers.SerializerMethodField()
    has_user_attempted = serializers.SerializerMethodField()

    class Meta:
        model = Exam

        fields = [
            "id",
            "name",
            "subject",
            "date",
            "exam_type",
            "mode_type",
            "given_time_in_minutes",
            "has_user_attempted",
            "total_questions",
            "created_at",
            "updated_at",
            "is_locked",
        ]

    def get_is_locked(self, obj):
        device_id = self.context.get("request").query_params.get("device")
        user = self.context.get("request").user
        if user.is_authenticated and user.is_staff:
            return False
        if not device_id:
            return True

        if obj.exam_type == "quiz":
            subject = obj.subject
            is_first_chapter_preview = (
                obj.chapter is not None and obj.chapter.chapter_number == 1
            )

            return not (
                subject.is_free
                | obj.is_free
                | subject.devices.filter(device_id=device_id).exists()
                | is_first_chapter_preview
            )

        return not (obj.devices.filter(device_id=device_id).exists() | obj.is_free)

    def get_total_questions(self, obj):
        return obj.questions.count()

    def get_has_user_attempted(self, obj):
        user = self.context.get("request").user
        if user.is_anonymous:
            return False
        return UserExamAttempt.objects.filter(user=user, exam=obj).exists()


class PackageSerializer(serializers.ModelSerializer):
    # subjects = SubjectSerializer(many=True, read_only=True)
    # exams = ExamSerializer(many=True, read_only=True)
    is_locked = serializers.SerializerMethodField()

    class Meta:
        model = Package
        fields = [
            "id",
            "name",
            "price",
            "duration_days",
            "invite_point",
            "description",
            "grade",
            "subjects",
            "exams",
            "is_locked",
        ]

    def get_is_locked(self, obj):
        user = self.context.get("request").user
        device = self.context.get("request").query_params.get("device")
        if user.is_staff:
            return False
        if user.is_anonymous:
            return True
        if not device:
            return True
        return not (obj.devices.filter(device_id=device).exists() or obj.price == 0)


class QuestionSerializer(serializers.ModelSerializer):
    choices = ChoiceSerializer(many=True, read_only=True)
    has_user_answered = serializers.SerializerMethodField()
    instruction = serializers.StringRelatedField(source="instruction.content")

    class Meta:
        model = Question
        fields = [
            "id",
            "content",
            "explanation",
            "instruction",
            "exam",
            "choices",
            "image",
            "has_user_answered",
        ]

    def get_has_user_answered(self, obj):
        user = self.context.get("request").user
        if user.is_anonymous:
            return False
        return UserAnswer.objects.filter(user=user, question=obj).exists()


class FullExamSerializer(serializers.ModelSerializer):
    questions = QuestionSerializer(many=True, read_only=True)

    class Meta:
        model = Exam
        fields = ["id", "name", "subject", "date", "exam_type", "questions"]


class PaymentMethodSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentMethod
        fields = [
            "id",
            "bank_name",
            "account_name",
            "account_number",
            "is_active",
            "image",
        ]


class PaymentSerializer(serializers.ModelSerializer):
    from auth.models import Device

    user = serializers.HiddenField(default=serializers.CurrentUserDefault())
    device = serializers.SlugRelatedField(
        slug_field="device_id", queryset=Device.objects.all()
    )
    receipt = serializers.FileField(required=True, allow_empty_file=False)
    referral_code = serializers.CharField(
        max_length=5,
        required=False,
        allow_blank=True,
        allow_null=True,
        help_text="Optional referral code (case-insensitive)",
    )

    class Meta:
        model = Payment
        fields = [
            "id",
            "amount",
            "created_at",
            "successful",
            "package",
            "device",
            "user",
            "method",
            "receipt",
            "referral_code",
        ]
        read_only_fields = ["created_at", "successful"]

    def validate_referral_code(self, value):
        """Validate referral code if provided"""
        if value:
            value = value.upper().strip()
            # Check if agent with this referral code exists and is approved
            from auth.models import Agent

            if not Agent.objects.filter(
                referral_code__iexact=value, is_approved=True
            ).exists():
                raise serializers.ValidationError(
                    "Invalid or unapproved referral code."
                )
        return value


class NewsSerializer(serializers.ModelSerializer):
    class Meta:
        model = News
        fields = [
            "id",
            "title",
            "content",
            "category",
            "created_at",
            "is_active",
            "cover_image",
        ]


class NoteReadSerializer(serializers.ModelSerializer):
    content = serializers.SerializerMethodField()
    file = serializers.FileField(read_only=True)
    is_locked = serializers.SerializerMethodField()

    def get_content(self, obj):

        return obj.content

    class Meta:
        model = Note
        fields = [
            "id",
            "title",
            "file",
            "content",
            "chapter",
            "subject",
            "is_locked",
            "created_at",
            "updated_at",
        ]

    def get_is_locked(self, obj):
        device_id = self.context.get("request").query_params.get("device")
        user = self.context.get("request").user
        if user.is_staff:
            return False
        if not device_id:
            return True
        subject = obj.subject

        if not subject:
            return True

        is_first_chapter_preview = (
            obj.chapter is not None and obj.chapter.chapter_number == 1
        )

        return not (
            subject.devices.filter(device_id=device_id).exists()
            or subject.is_free
            or is_first_chapter_preview
        )


class VideoReadSerializer(serializers.ModelSerializer):

    file = serializers.SerializerMethodField()
    is_locked = serializers.SerializerMethodField()

    def get_file(self, obj):
        device_id = self.context.get("request").query_params.get("device")
        request = self.context.get("request")
        if not device_id:
            return None

        user = self.context.get("request").user
        if user.is_authenticated and user.is_staff:
            return request.build_absolute_uri(obj.file.url)

        subject = obj.subject
        if not subject:
            return None

        is_first_chapter_preview = (
            obj.chapter is not None and obj.chapter.chapter_number == 1
        )

        if not (
            subject.devices.filter(device_id=device_id).exists() or subject.is_free
            or is_first_chapter_preview
        ):
            return None

        request = self.context.get("request")
        return request.build_absolute_uri(obj.file.url)

    def get_is_locked(self, obj):
        device_id = self.context.get("request").query_params.get("device")
        user = self.context.get("request").user
        if user.is_authenticated and user.is_staff:
            return False
        if not device_id:
            return True
        subject = obj.subject

        if not subject:
            return True

        is_first_chapter_preview = (
            obj.chapter is not None and obj.chapter.chapter_number == 1
        )

        return not (
            subject.devices.filter(device_id=device_id).exists()
            or subject.is_free
            or is_first_chapter_preview
        )

    class Meta:
        model = Video
        fields = [
            "id",
            "title",
            "thumbnail",
            "file",
            "chapter",
            "subject",
            "is_locked",
            "duration_in_minutes",
            "created_at",
            "updated_at",
        ]


class FAQSerializer(serializers.ModelSerializer):
    class Meta:
        model = FAQ
        fields = ["id", "question", "answer"]


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ["id", "title", "message", "type", "is_read", "created_at"]


class AppHeaderTextSerializer(serializers.ModelSerializer):
    class Meta:
        model = AppHeaderText
        fields = [
            "id",
            "text",
            "gradient_start_color",
            "gradient_end_color",
            "tag_line_text_color",
            "text_color",
            "grade",
            "show_tag_line_text",
            "tag_line_text",
            "telegram_channel_url",
        ]


class CompetitionExamScoreSerializer(serializers.ModelSerializer):
    exam_name = serializers.CharField(source="exam.name", read_only=True)

    class Meta:
        model = CompetitionExamScore
        fields = [
            "id",
            "exam",
            "exam_name",
            "score",
            "total_questions",
            "correct_answers",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["score", "total_questions", "correct_answers"]


class ScoreBoardSerializer(serializers.ModelSerializer):
    user_name = serializers.SerializerMethodField()
    exam_scores = serializers.SerializerMethodField()

    class Meta:
        model = ScoreBoard
        fields = [
            "id",
            "user",
            "user_name",
            "competetion",
            "score",
            "exam_scores",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["score"]

    def get_user_name(self, obj):
        if obj.user:
            return (
                f"{obj.user.first_name} {obj.user.last_name}".strip()
                or obj.user.phone_number
            )
        return "Anonymous"

    def get_exam_scores(self, obj):
        """Get exam scores for this user in this competition"""
        exam_scores = CompetitionExamScore.objects.filter(
            user=obj.user, competetion=obj.competetion
        )
        return CompetitionExamScoreSerializer(exam_scores, many=True).data


class CompetetionSerializer(serializers.ModelSerializer):
    exam_scores = serializers.SerializerMethodField()
    leaderboard = serializers.SerializerMethodField()
    user_score = serializers.SerializerMethodField()
    user_rank = serializers.SerializerMethodField()

    class Meta:
        depth = 1
        model = Competetion
        fields = [
            "id",
            "name",
            "exams",
            "grades",
            "is_closed",
            "is_archived",
            "exam_scores",
            "leaderboard",
            "user_score",
            "user_rank",
            "created_at",
            "updated_at",
        ]

    def get_exam_scores(self, obj):
        """Get exam scores for the current user in this competition"""
        request = self.context.get("request")
        if request and request.user and not request.user.is_anonymous:
            exam_scores = CompetitionExamScore.objects.filter(
                user=request.user, competetion=obj
            )
            return CompetitionExamScoreSerializer(exam_scores, many=True).data
        return []

    def get_leaderboard(self, obj):
        """Get top 10 users in the leaderboard"""
        score_boards = (
            ScoreBoard.objects.filter(competetion=obj)
            .select_related("user")
            .order_by("-score", "updated_at")[:10]
        )
        return ScoreBoardSerializer(score_boards, many=True).data

    def get_user_score(self, obj):
        """Get current user's total score in this competition"""
        request = self.context.get("request")
        if request and request.user and not request.user.is_anonymous:
            try:
                score_board = ScoreBoard.objects.get(user=request.user, competetion=obj)
                return score_board.score
            except ScoreBoard.DoesNotExist:
                return 0
        return None

    def get_user_rank(self, obj):
        """Get current user's rank in this competition"""
        request = self.context.get("request")
        if request and request.user and not request.user.is_anonymous:
            try:
                user_score_board = ScoreBoard.objects.get(
                    user=request.user, competetion=obj
                )
                # Count how many users have higher scores
                rank = (
                    ScoreBoard.objects.filter(
                        competetion=obj, score__gt=user_score_board.score
                    ).count()
                    + 1
                )
                return rank
            except ScoreBoard.DoesNotExist:
                return None
        return None


class UserAnswerSerializer(serializers.ModelSerializer):
    user = serializers.HiddenField(default=serializers.CurrentUserDefault())
    exam = serializers.PrimaryKeyRelatedField(queryset=Exam.objects.all())

    class Meta:
        model = UserAnswer
        fields = [
            "id",
            "user",
            "exam",
            "question",
            "answer",
            "is_correct",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["is_correct", "created_at", "updated_at"]

    def validate(self, attrs):
        """Validate that the answer belongs to the question"""
        question = attrs.get("question")
        answer = attrs.get("answer")

        if question and answer:
            if answer.question != question:
                raise serializers.ValidationError(
                    "The selected answer does not belong to this question."
                )

        if attrs.get("exam") and attrs.get("exam") != question.exam:
            raise serializers.ValidationError(
                "The selected exam does not belong to this question."
            )
        if UserAnswer.objects.filter(
            user=self.context.get("request").user, question=question
        ).exists():
            raise serializers.ValidationError(
                "You have already answered this question."
            )

        return attrs

    def create(self, validated_data):
        """Override create to set is_correct automatically"""
        answer = validated_data.get("answer")
        if answer:
            validated_data["is_correct"] = answer.is_correct

        return super().create(validated_data)


class LeaderboardEntrySerializer(serializers.ModelSerializer):
    competition_name = serializers.CharField(source="competetion.name", read_only=True)
    exam_name = serializers.CharField(source="exam.name", read_only=True)
    user_name = serializers.CharField(source="user.name", read_only=True)
    user_image = serializers.CharField(
        source="user.profile_picture.url", read_only=True
    )

    class Meta:
        model = CompetitionExamScore
        fields = [
            "id",
            "user",
            "score",
            "created_at",
            "updated_at",
            "competition_name",
            "exam_name",
            "competetion_id",
            "exam_id",
            "user_name",
            "user_image",
        ]


class StudyPlanSerializer(serializers.ModelSerializer):

    user = serializers.HiddenField(default=serializers.CurrentUserDefault())

    class Meta:
        model = StudyPlan
        fields = [
            "id",
            "user",
            "title",
            "start_date",
            "end_date",
            "description",
            "subject",
            "due_date",
            "is_completed",
            "repeat_days",
            "created_at",
            "updated_at",
            "completed_dates",
        ]


class TestimonialSerializer(serializers.ModelSerializer):
    class Meta:
        model = Testimonial
        fields = [
            "id",
            "name",
            "title",
            "image",
            "testimonial",
            "is_active",
            "created_at",
            "updated_at",
        ]


class SuccessStoryCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = SuccessStoryCategory
        fields = [
            "id",
            "name",
            "description",
            "is_active",
            "created_at",
            "updated_at",
        ]


class SuccessStorySerializer(serializers.ModelSerializer):
    category = SuccessStoryCategorySerializer(read_only=True)
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=SuccessStoryCategory.objects.filter(is_active=True),
        source="category",
        write_only=True,
        required=False,
    )

    class Meta:
        model = SuccessStory
        fields = [
            "id",
            "title",
            "content",
            "category",
            "category_id",
            "image",
            "student_name",
            "student_photo",
            "achievement",
            "is_active",
            "created_at",
            "updated_at",
        ]

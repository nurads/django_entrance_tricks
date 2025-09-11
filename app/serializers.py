from rest_framework import serializers
from .models import Subject, Grade, Chapter, Package, Exam, Question, Choice
from django.contrib.auth import get_user_model, authenticate
from rest_framework.exceptions import ValidationError


class BasicChapterSerializer(serializers.ModelSerializer):
    class Meta:
        model = Chapter
        fields = ["id", "title", "description"]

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

    class Meta:
        model = Subject
        fields = ["id", "name", "chapters"]


class ChapterSerializer(serializers.ModelSerializer):
    class Meta:
        model = Chapter
        fields = ["id", "name", "description"]


class PackageSerializer(serializers.ModelSerializer):
    subjects = SubjectSerializer(many=True, read_only=True)
    has_user_access = serializers.SerializerMethodField()

    class Meta:
        model = Package
        fields = [
            "id",
            "name",
            "price",
            "duration_days",
            "description",
            "subjects",
            "has_user_access",
        ]

    def get_has_user_access(self, obj):
        user = self.context.get("request").user
        device = self.context.get("request").query_params.get("device")
        if user.is_anonymous:
            return False
        return obj.devices.filter(device_id=device).exists() or obj.price == 0


class ExamSerializer(serializers.ModelSerializer):
    subject = SubjectSerializer(read_only=True)

    class Meta:
        model = Exam

        fields = ["id", "name", "subject", "date", "exam_type"]


class QuestionSerializer(serializers.ModelSerializer):
    choices = ChoiceSerializer(many=True, read_only=True)
    class Meta:
        model = Question
        fields = ["id", "content", "exam",'choices','image']
        
        
class FullExamSerializer(serializers.ModelSerializer):
    questions = QuestionSerializer(many=True, read_only=True)
    class Meta:
        model = Exam
        fields = ["id", "name", "subject", "date", "exam_type", "questions"]

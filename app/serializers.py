from django.contrib.auth import authenticate, get_user_model
from rest_framework import serializers
from rest_framework.exceptions import ValidationError

from .models import (
    Chapter,
    Choice,
    Exam,
    Grade,
    News,
    Note,
    Package,
    Payment,
    PaymentMethod,
    Question,
    Subject,
    Video,
    FAQ,
    Notification,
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
            'icon',
        ]

    def get_is_locked(self, obj):
        user = self.context.get("request").user
        device_id = self.context.get("request").query_params.get("device")
        if not device_id:
            return True
        
        print(obj.is_free)

        if user.is_anonymous:
            return not obj.is_free
        
        if not obj.devices.filter(device_id=device_id).exists():
            return not obj.is_free
        
        return False


class ChapterSerializer(serializers.ModelSerializer):
    class Meta:
        model = Chapter
        fields = ["id", "title", "chapter_number", "description", "subject"]






class ExamSerializer(serializers.ModelSerializer):
    subject = SubjectSerializer(read_only=True)
    is_locked = serializers.SerializerMethodField()

    class Meta:
        model = Exam

        fields = [
            "id",
            "name",
            "subject",
            "date",
            "exam_type",
            "given_time_in_minutes",
            "total_questions",
            "created_at",
            "updated_at",
            "is_locked",
        ]

    def get_is_locked(self, obj):
        user = self.context.get("request").user
        device_id = self.context.get("request").query_params.get("device")
        if not device_id:
            return True
        
        if not obj.devices.filter(device_id=device_id).exists():
            subject = obj.subject
            if subject and not subject.devices.filter(device_id=device_id).exists() and obj.type=='quiz':
                return not (subject.is_free | obj.is_free)
            return not obj.is_free
        
        
        return False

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
            "description",
            "grade",
            "subjects",
            "exams",
            "is_locked",
        ]

    def get_is_locked(self, obj):
        user = self.context.get("request").user
        device = self.context.get("request").query_params.get("device")
        if user.is_anonymous:
            return True
        if not device:
            return True
        return not obj.devices.filter(device_id=device).exists() or obj.price == 0

class QuestionSerializer(serializers.ModelSerializer):
    choices = ChoiceSerializer(many=True, read_only=True)

    class Meta:
        model = Question
        fields = ["id", "content", "exam", "choices", "image"]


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
    user=serializers.HiddenField(default=serializers.CurrentUserDefault())
    
    device = serializers.SlugRelatedField(slug_field="device_id",queryset=Device.objects.all()) 
    receipt = serializers.FileField(required=True,allow_empty_file=False)
    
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
        ]
        read_only_fields = ["created_at", "successful"]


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
    is_locked= serializers.SerializerMethodField()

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
        
    def get_is_locked(self,obj):
        device_id = self.context.get("request").query_params.get("device")
        if not device_id:
            return True
        subject = obj.subject
        if not subject:
            return True
        
        if not subject.devices.filter(device_id=device_id).exists():
            return not subject.is_free
        return False

class VideoReadSerializer(serializers.ModelSerializer):
    
    file = serializers.SerializerMethodField()
    is_locked = serializers.SerializerMethodField()
    def get_file(self, obj):
        device_id = self.context.get("request").query_params.get("device")
        if not device_id:
            return None
        
        subject = obj.subject
        if not subject.devices.filter(device_id=device_id).exists() and not subject.is_free:
            return None
        
        request = self.context.get("request")
        return request.build_absolute_uri(obj.file.url)
    
    def get_is_locked(self, obj):
        device_id = self.context.get("request").query_params.get("device")
        if not device_id:
            return False
        subject = obj.subject
        if not subject.devices.filter(device_id=device_id).exists():
            return not subject.is_free
        return  False
    
          
    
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
from rest_framework.routers import DefaultRouter

from .views import (
    ExamViewset,
    GradeViewset,
    NewsViewset,
    PackageViewset,
    PaymentMethodViewset,
    PaymentViewset,
    QuestionViewset,
    SubjectViewset,
    NoteViewset,
    VideoViewset,
)

router = DefaultRouter()

router.register(r"packages", PackageViewset, basename="package")
router.register(r"grades", GradeViewset, basename="grade")
router.register(r"subjects", SubjectViewset, basename="subject")
router.register(r"exams", ExamViewset, basename="exam")
router.register(r"questions", QuestionViewset, basename="question")
router.register(r"payment-methods", PaymentMethodViewset, basename="payment-method")
router.register(r"payments", PaymentViewset, basename="payment")
router.register(r"news", NewsViewset, basename="news")
router.register(r"notes", NoteViewset, basename="notes")
router.register(r"videos", VideoViewset, basename="videos")
urlpatterns = router.urls
urlpatterns += []

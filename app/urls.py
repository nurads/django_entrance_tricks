from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import (
    AppHeaderTextViewset,
    CompetetionViewset,
    EntranceTricksStatsViewset,
    ExamViewset,
    FAQViewset,
    GradeViewset,
    NewsViewset,
    NoteViewset,
    NotificationViewset,
    PackageViewset,
    PaymentMethodViewset,
    PaymentViewset,
    QuestionViewset,
    StudyPlanViewset,
    SubjectViewset,
    SuccessStoryCategoryViewset,
    SuccessStoryViewset,
    TestimonialViewset,
    UserAnswerViewset,
    VideoViewset,
    delete_account,
    delete_account_success,
    privacy_policy,
    terms_of_service,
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
router.register(r"notifications", NotificationViewset, basename="notifications")
router.register(r"faqs", FAQViewset, basename="faqs")
router.register(r"competitions", CompetetionViewset, basename="competitions")
router.register(r"user-answers", UserAnswerViewset, basename="user-answers")
router.register(r"app-header-texts", AppHeaderTextViewset, basename="app-header-texts")
router.register(r"study-plans", StudyPlanViewset, basename="study-plans")
router.register(r"testimonials", TestimonialViewset, basename="testimonials")
router.register(
    r"success-story-categories",
    SuccessStoryCategoryViewset,
    basename="success-story-categories",
)
router.register(r"success-stories", SuccessStoryViewset, basename="success-stories")
router.register(
    r"entrance-tricks-stats",
    EntranceTricksStatsViewset,
    basename="entrance-tricks-stats",
)
urlpatterns = router.urls
urlpatterns += [
    path("privacy-policy/", privacy_policy, name="privacy-policy"),
    path("terms-of-service/", terms_of_service, name="terms-of-service"),
    path("delete-account/", delete_account, name="delete-account"),
    path(
        "delete-account-success/", delete_account_success, name="delete-account-success"
    ),
]

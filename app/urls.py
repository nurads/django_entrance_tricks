from rest_framework.routers import DefaultRouter
from .views import PackageViewset, GradeViewset, SubjectViewset, ExamViewset, QuestionViewset

router = DefaultRouter()

router.register(r"packages", PackageViewset, basename="package")
router.register(r"grades", GradeViewset, basename="grade")
router.register(r"subjects", SubjectViewset, basename="subject")
router.register(r"exams", ExamViewset, basename="exam")
router.register(r"questions", QuestionViewset, basename="question")
urlpatterns = router.urls
urlpatterns += []

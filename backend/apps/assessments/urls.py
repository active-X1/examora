from django.urls import path

from . import exam_views, library_views, views

urlpatterns = [
    path("practice/sessions/", views.PracticeSessionCreateView.as_view(), name="practice-create"),
    path("practice/sessions/<uuid:pk>/", views.PracticeSessionDetailView.as_view(), name="practice-detail"),
    path("practice/sessions/<uuid:pk>/answers/", views.PracticeAnswerView.as_view(), name="practice-answer"),
    path("exams/sessions/", exam_views.ExamCreateView.as_view(), name="exam-create"),
    path("exams/sessions/<uuid:pk>/", exam_views.ExamDetailView.as_view(), name="exam-detail"),
    path("exams/sessions/<uuid:pk>/answers/", exam_views.ExamAnswerView.as_view(), name="exam-answer"),
    path("exams/sessions/<uuid:pk>/flag/", exam_views.ExamFlagView.as_view(), name="exam-flag"),
    path("exams/sessions/<uuid:pk>/submit/", exam_views.ExamSubmitView.as_view(), name="exam-submit"),
    path("results/<uuid:pk>/", exam_views.ResultView.as_view(), name="result"),
    path("results/<uuid:pk>/review/", exam_views.ResultReviewView.as_view(), name="result-review"),
    path("bookmarks/", library_views.BookmarkListCreateView.as_view(), name="bookmarks"),
    path("bookmarks/<uuid:pk>/", library_views.BookmarkDeleteView.as_view(), name="bookmark-delete"),
    path("history/", library_views.HistoryView.as_view(), name="history"),
]

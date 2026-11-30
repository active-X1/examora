from django.urls import path

from . import views

urlpatterns = [
    path("questions/", views.QuestionListView.as_view(), name="questions"),
    path("questions/<uuid:pk>/", views.QuestionDetailView.as_view(), name="question-detail"),
    path("admin/questions/", views.AdminQuestionListCreateView.as_view(), name="admin-questions"),
    path("admin/questions/import/", views.ImportView.as_view(), name="admin-question-import"),
    path("admin/questions/<uuid:pk>/", views.AdminQuestionDetailView.as_view(), name="admin-question-detail"),
    path("admin/questions/<uuid:pk>/submit-review/", views.SubmitForReviewView.as_view(), name="admin-question-submit"),
    path("admin/questions/<uuid:pk>/review/", views.ReviewView.as_view(), name="admin-question-review"),
    path("admin/questions/<uuid:pk>/publish/", views.PublishView.as_view(), name="admin-question-publish"),
    path("admin/questions/<uuid:pk>/unpublish/", views.UnpublishView.as_view(), name="admin-question-unpublish"),
]

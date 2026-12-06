from django.urls import path

from . import views

urlpatterns = [
    path("examinations/", views.ExaminationListView.as_view(), name="examinations"),
    path("subjects/", views.SubjectListView.as_view(), name="subjects"),
    path("topics/", views.TopicListView.as_view(), name="topics"),
]

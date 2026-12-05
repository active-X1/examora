from django.urls import path

from . import views

urlpatterns = [path("ai/ask/", views.AskView.as_view(), name="ai-ask")]

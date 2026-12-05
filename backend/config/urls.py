from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path(
        "api/v1/",
        include(
            [
                path("", include("apps.core.urls")),
                path("", include("apps.accounts.urls")),
                path("", include("apps.examinations.urls")),
                path("", include("apps.question_bank.urls")),
                path("", include("apps.assessments.urls")),
                path("", include("apps.ai_tutor.urls")),
            ]
        ),
    ),
]

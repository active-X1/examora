from django.contrib import admin

from .models import Examination, ExaminationSeason, ExaminationSubject, Subject

admin.site.register(Examination)
admin.site.register(ExaminationSeason)
admin.site.register(Subject)
admin.site.register(ExaminationSubject)

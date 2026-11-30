from django.contrib import admin

from .models import AccessRule, Entitlement, UsageRecord

admin.site.register(AccessRule)
admin.site.register(Entitlement)
admin.site.register(UsageRecord)

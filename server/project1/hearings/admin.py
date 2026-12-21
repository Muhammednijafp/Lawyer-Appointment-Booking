from django.contrib import admin
from .models import Hearing


@admin.register(Hearing)
class HearingAdmin(admin.ModelAdmin):
    list_display = ['title', 'case', 'court_name', 'hearing_date', 'status']
    list_filter = ['status', 'hearing_date']
    search_fields = ['title', 'court_name', 'case__title']

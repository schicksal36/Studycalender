"""
일정 및 시험 관리자 설정
"""
from django.contrib import admin
from .models import Event


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'start_at', 'end_at', 'created_at')
    list_filter = ('created_at', 'start_at')
    search_fields = ('title', 'user__username')
    date_hierarchy = 'start_at'

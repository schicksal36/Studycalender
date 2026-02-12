"""
일정 및 시험 관련 시리얼라이저
"""
from rest_framework import serializers
from .models import Event


class CalendarSerializer(serializers.ModelSerializer):
    """일정 시리얼라이저"""
    
    class Meta:
        model = Event
        fields = ['id', 'title', 'start_at', 'end_at', 'description', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']



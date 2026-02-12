"""
일정 및 시험 관련 URL 라우팅
"""
from django.urls import path
from . import views

app_name = 'calendars'

urlpatterns = [
    # 일정 (GET 목록 / POST 생성)
    path('events/', views.CalendarListCreateView.as_view(), name='event-list-create'),
    path('events/<int:pk>/', views.CalendarDetailView.as_view(), name='event-detail'),
]

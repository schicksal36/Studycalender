"""
통계 관련 URL 라우팅

현재 앱 기준:
- study: StudyEvent, StudyContent, StudyTimer
- calendars: Event
"""
from django.urls import path
from . import views

app_name = 'reports'

urlpatterns = [
    # ========== 스터디 앱 기준 통계 ==========
    # 스터디 이벤트(제목)별 공부 시간 비율
    path('statistics/study/time-by-event/', views.StudyTimeByEventView.as_view(), name='stat-study-time-by-event'),
    # 총 공부 시간 요약 (StudyContent + StudyTimer)
    path('statistics/study/time-summary/', views.StudyTimeSummaryView.as_view(), name='stat-study-time-summary'),
]

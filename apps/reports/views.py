"""
통계 관련 API 뷰

현재 앱 기준:
- study: StudyEvent, StudyContent, StudyTimer
- calendars: Event
"""
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import extend_schema
from django.db.models import Sum

from apps.study.models import StudyEvent, StudyContent, StudyTimer
from .serializers import StatisticsSerializer


# ========== 스터디 앱 기준 통계 ==========


@extend_schema(
    tags=['통계 - 스터디'],
    summary='스터디 이벤트별 공부 시간 비율',
    description='StudyEvent(제목)별 공부 시간 비율. StudyContent.duration_minutes 기준',
    responses={200: StatisticsSerializer(many=True)},
)
class StudyTimeByEventView(APIView):
    """스터디 이벤트별 공부 시간 비율"""
    permission_classes = [IsAuthenticated]
    serializer_class = StatisticsSerializer

    def get(self, request):
        user = request.user
        study_contents = StudyContent.objects.filter(
            study_event__user=user
        ).values('study_event__title').annotate(
            total_minutes=Sum('duration_minutes')
        )
        total_time = sum(item['total_minutes'] or 0 for item in study_contents)
        statistics = []
        for item in study_contents:
            mins = item['total_minutes'] or 0
            ratio = (mins / total_time * 100) if total_time > 0 else 0.0
            statistics.append({
                'label': item['study_event__title'] or '(제목 없음)',
                'value': round(ratio, 2)
            })
        return Response(StatisticsSerializer(statistics, many=True).data, status=status.HTTP_200_OK)


@extend_schema(
    tags=['통계 - 스터디'],
    summary='총 공부 시간 요약',
    description='StudyContent(공부 내용) + StudyTimer(타이머) 기준 총 공부 시간',
    responses={200: StatisticsSerializer(many=True)},
)
class StudyTimeSummaryView(APIView):
    """총 공부 시간 요약"""
    permission_classes = [IsAuthenticated]
    serializer_class = StatisticsSerializer

    def get(self, request):
        user = request.user
        content_sum = StudyContent.objects.filter(
            study_event__user=user
        ).aggregate(Sum('duration_minutes'))['duration_minutes__sum'] or 0
        timer_sum = StudyTimer.objects.filter(
            study_event__user=user
        ).aggregate(Sum('total_minutes'))['total_minutes__sum'] or 0
        statistics = [
            {'label': '공부 내용 기준 (분)', 'value': float(content_sum)},
            {'label': '타이머 기준 (분)', 'value': float(timer_sum)},
            {'label': '합계 (분)', 'value': float(content_sum + timer_sum)},
        ]
        return Response(StatisticsSerializer(statistics, many=True).data, status=status.HTTP_200_OK)

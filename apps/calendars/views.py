"""
일정 및 시험 관련 API 뷰

SOLID 원칙:
- Single Responsibility: HTTP 요청/응답 처리만 담당
- Dependency Inversion: 서비스 레이어에 의존
"""
from rest_framework import status, generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema, extend_schema_view

from .models import Event
from .services import EventService
from .serializers import CalendarSerializer


@extend_schema_view(
    get=extend_schema(
        tags=['일정'],
        summary='일정 목록 조회 (GET)',
        description='전체 일정을 조회합니다 (페이지네이션 지원).',
    ),
    post=extend_schema(
        tags=['일정'],
        summary='일정 생성 (POST)',
        description='학습 또는 개인 일정을 생성합니다.',
    ),
)
class CalendarListCreateView(generics.ListCreateAPIView):
    """일정 목록 조회(GET) + 일정 생성(POST) API"""
    permission_classes = [IsAuthenticated]
    serializer_class = CalendarSerializer

    def get_queryset(self):
        """서비스 레이어를 통해 일정 목록 조회"""
        return EventService.get_user_events(self.request.user)

    def perform_create(self, serializer):
        """일정 생성 시 서비스 레이어 사용"""
        event = EventService.create_event(
            user=self.request.user,
            validated_data=serializer.validated_data
        )
        serializer.instance = event


@extend_schema_view(
    get=extend_schema(
        tags=['일정'],
        summary='일정 상세 조회 (GET)',
        description='일정의 상세 정보를 조회합니다.',
    ),
    put=extend_schema(
        tags=['일정'],
        summary='일정 전체 수정 (PUT)',
        description='일정을 전체 수정합니다. 모든 필드를 포함해야 합니다.',
    ),
    patch=extend_schema(
        tags=['일정'],
        summary='일정 일부 수정 (PATCH)',
        description='일정의 일부 필드만 수정합니다.',
    ),
    delete=extend_schema(
        tags=['일정'],
        summary='일정 삭제 (DELETE)',
        description='일정을 삭제합니다.',
    ),
)
class CalendarDetailView(generics.RetrieveUpdateDestroyAPIView):
    """일정 상세/수정/삭제 API"""
    permission_classes = [IsAuthenticated]
    serializer_class = CalendarSerializer
    
    def get_queryset(self):
        """서비스 레이어를 통해 일정 조회"""
        return EventService.get_user_events(self.request.user)
    
    def perform_update(self, serializer):
        """일정 수정 시 서비스 레이어 사용"""
        event = EventService.update_event(
            user=self.request.user,
            event_id=self.kwargs['pk'],
            validated_data=serializer.validated_data
        )
        serializer.instance = event
    
    def perform_destroy(self, instance):
        """일정 삭제 시 서비스 레이어 사용"""
        EventService.delete_event(
            user=self.request.user,
            event_id=self.kwargs['pk']
        )

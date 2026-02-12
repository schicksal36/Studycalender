"""
일정 및 시험 관련 비즈니스 로직 서비스 레이어

SOLID 원칙:
- Single Responsibility: 각 서비스 클래스는 하나의 책임만 가짐
- Open/Closed: 확장에는 열려있고 수정에는 닫혀있음
- Dependency Inversion: 뷰는 서비스 추상화에 의존
"""
from django.utils import timezone
from django.db import transaction

from .models import Event


class EventService:
    """일정 관련 비즈니스 로직 서비스"""
    
    @staticmethod
    def create_event(user, validated_data):
        """
        일정 생성
        
        :param user: 현재 사용자
        :param validated_data: 검증된 데이터
        :return: 생성된 Event 인스턴스
        """
        validated_data['user'] = user
        return Event.objects.create(**validated_data)
    
    @staticmethod
    def get_user_events(user):
        """
        사용자의 일정 목록 조회
        
        :param user: 현재 사용자
        :return: QuerySet
        """
        return Event.objects.filter(user=user)
    
    @staticmethod
    def get_event_by_id(user, event_id):
        """
        특정 일정 조회
        
        :param user: 현재 사용자
        :param event_id: 일정 ID
        :return: Event 인스턴스
        :raises: CalendarException
        """
        try:
            return Event.objects.get(id=event_id, user=user)
        except Event.DoesNotExist:
            from .exceptions import EventNotFoundException
            raise EventNotFoundException()
    
    @staticmethod
    def update_event(user, event_id, validated_data):
        """
        일정 수정
        
        :param user: 현재 사용자
        :param event_id: 일정 ID
        :param validated_data: 검증된 데이터
        :return: 수정된 Event 인스턴스
        """
        event = EventService.get_event_by_id(user, event_id)
        for key, value in validated_data.items():
            setattr(event, key, value)
        event.save()
        return event
    
    @staticmethod
    def delete_event(user, event_id):
        """
        일정 삭제
        
        :param user: 현재 사용자
        :param event_id: 일정 ID
        :return: None
        """
        event = EventService.get_event_by_id(user, event_id)
        event.delete()

"""
일정 관련 모델
"""
from django.db import models
from django.conf import settings


class Event(models.Model):
    """
    일정 모델
    
    사용자별 일정을 저장하는 모델
    """
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='events',
        help_text="일정 소유자"
    )
    title = models.CharField(max_length=200, help_text="일정 제목")
    description = models.TextField(blank=True, help_text="일정 설명")
    start_at = models.DateTimeField(help_text="시작 시간")
    end_at = models.DateTimeField(help_text="종료 시간")
    created_at = models.DateTimeField(auto_now_add=True, help_text="생성 시간")
    updated_at = models.DateTimeField(auto_now=True, help_text="수정 시간")
    
    class Meta:
        verbose_name = '일정'
        verbose_name_plural = '일정들'
        ordering = ['start_at']
    
    def __str__(self):
        return f"{self.title} ({self.user.username})"

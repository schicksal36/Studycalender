from django.utils import timezone
from django.core.cache import cache
from django.core.mail import send_mail
from django.conf import settings
from typing import Dict, Optional

from .models import CustomUser
from .utils import CodeGenerator, TokenService, DateTimeService
from .exceptions import (
    UserNotFoundError,
    AuthenticationError,
    InvalidVerificationCodeError,
    ExpiredVerificationCodeError,
    InactiveUserError,
    InvalidPasswordError,
    EmailAlreadyExistsError,
)

# 캐시 키/TTL (미가입 이메일 인증용)
EMAIL_VERIFICATION_CACHE_PREFIX = "email_verification:"
EMAIL_VERIFIED_CACHE_PREFIX = "email_verified:"
EMAIL_VERIFICATION_TTL = 600   # 10분
EMAIL_VERIFIED_TTL = 600       # 인증 완료 후 10분 내 가입 가능


def _get_from_email() -> str:
    """발신 이메일 주소 반환. 없으면 ValueError."""
    from_email = (
        getattr(settings, "DEFAULT_FROM_EMAIL", None)
        or getattr(settings, "EMAIL_HOST_USER", None)
    )
    if not from_email or not str(from_email).strip():
        raise ValueError(
            "이메일 발송을 위해 .env에 EMAIL_HOST_USER(발신 이메일 주소)를 설정해 주세요. "
            "예: EMAIL_HOST_USER=your_id@naver.com"
        )
    return str(from_email).strip()


class EmailService:
    """이메일 발송 서비스 (인증 코드, 비밀번호 재설정 코드)"""

    @staticmethod
    def send_verification_code_email(to_email: str, code: str) -> None:
        """회원가입/이메일 인증용 코드 발송"""
        subject = "[스터디 캘린더] 이메일 인증 코드"
        message = f"인증 코드는 [{code}] 입니다. 10분 내에 입력해 주세요."
        send_mail(
            subject,
            message,
            _get_from_email(),
            [to_email],
            fail_silently=False,
        )

    @staticmethod
    def send_password_reset_code_email(to_email: str, code: str) -> None:
        """비밀번호 재설정 코드 발송"""
        subject = "[스터디 캘린더] 비밀번호 재설정 인증 코드"
        message = f"비밀번호 재설정 인증 코드는 [{code}] 입니다. 30분 내에 입력해 주세요."
        send_mail(
            subject,
            message,
            _get_from_email(),
            [to_email],
            fail_silently=False,
        )


class UserService:
    """
    사용자 도메인의 핵심 비즈니스 로직을 담당하는 서비스

    책임:
    - 사용자 생성
    - 사용자 조회
    - 사용자 인증
    - 로그인 시간 관리
    """

    @staticmethod
    def create_user(email: str, password: str, nickname: str = '') -> CustomUser:
        """
        신규 사용자 생성

        - CustomUserManager.create_user()를 사용하여
          비밀번호 해싱 및 기본 필드 초기화를 처리한다.
        - 중복 이메일인 경우 EmailAlreadyExistsError 발생
        """
        from django.db import IntegrityError
        
        try:
            return CustomUser.objects.create_user(
                email=email,
                password=password,
                nickname=nickname,
            )
        except IntegrityError:
            raise EmailAlreadyExistsError()

    @staticmethod
    def get_user_by_email(email: str) -> CustomUser:
        """
        이메일을 기준으로 사용자 조회

        - 사용자가 존재하지 않으면 UserNotFoundError 발생
        """
        try:
            return CustomUser.objects.get(email=email)
        except CustomUser.DoesNotExist:
            raise UserNotFoundError()

    @staticmethod
    def authenticate_user(email: str, password: str) -> CustomUser:
        """
        이메일 + 비밀번호 기반 사용자 인증

        검증 순서:
        1. 이메일 존재 여부 확인
        2. 비밀번호 검증
        3. 계정 활성화 여부 확인
        """
        # 이메일로 사용자 조회 (대소문자 구분 없이)
        try:
            user = CustomUser.objects.get(email__iexact=email)
        except CustomUser.DoesNotExist:
            raise AuthenticationError()

        if not user.check_password(password):
            raise AuthenticationError()

        if not user.is_active:
            raise InactiveUserError()

        return user

    @staticmethod
    def update_last_login(user: CustomUser) -> None:
        """
        사용자의 마지막 로그인 시간을 현재 시각으로 갱신
        """
        user.last_login = timezone.now()
        user.save(update_fields=['last_login'])

    @staticmethod
    def check_email_exists(email: str) -> bool:
        """
        이메일 중복 여부 확인

        - 회원가입 시 중복 체크 용도로 사용
        """
        return CustomUser.objects.filter(email=email).exists()


class EmailVerificationService:
    """
    이메일 인증 관련 비즈니스 로직 서비스

    책임:
    - 이메일 인증 코드 발급 (가입 여부 무관)
    - 이메일 인증 코드 검증
    - 미가입 이메일은 캐시에 코드 저장, 가입자면 DB에 저장
    """

    @staticmethod
    def send_verification_code(email: str) -> Optional[str]:
        """
        이메일 인증 코드 발급 후 이메일로 발송.

        - 이미 가입된 사용자: DB에 코드·만료시간 저장 후 메일 발송
        - 미가입 이메일: 캐시에 코드 저장(10분 TTL) 후 메일 발송
        - 보안상 응답에는 코드를 넣지 않고, 개발 시에만 반환값 사용 가능
        """
        code = CodeGenerator.generate_verification_code()
        expires_at = DateTimeService.get_expiration_time(minutes=10)

        try:
            user = UserService.get_user_by_email(email)
            user.email_verification_code = code
            user.email_verification_code_expires_at = expires_at
            user.save(update_fields=["email_verification_code", "email_verification_code_expires_at"])
        except UserNotFoundError:
            cache_key = f"{EMAIL_VERIFICATION_CACHE_PREFIX}{email}"
            cache.set(cache_key, code, EMAIL_VERIFICATION_TTL)

        EmailService.send_verification_code_email(email, code)
        return code if settings.DEBUG else None

    @staticmethod
    def verify_code(email: str, code: str) -> None:
        """
        이메일 인증 코드 검증 및 인증 완료 처리.

        - 가입자: DB 코드·만료 검사 후 email_verified=True 처리
        - 미가입자: 캐시 코드 검사 후 email_verified 캐시에 표시 (회원가입 시 확인용)
        """
        try:
            user = UserService.get_user_by_email(email)
            if user.email_verification_code != code:
                raise InvalidVerificationCodeError()
            if DateTimeService.is_expired(user.email_verification_code_expires_at):
                raise ExpiredVerificationCodeError()
            user.email_verified = True
            user.email_verification_code = None
            user.email_verification_code_expires_at = None
            user.save(update_fields=[
                "email_verified",
                "email_verification_code",
                "email_verification_code_expires_at",
            ])
            return
        except UserNotFoundError:
            pass

        # 미가입 이메일: 캐시에서 검증
        cache_key = f"{EMAIL_VERIFICATION_CACHE_PREFIX}{email}"
        stored = cache.get(cache_key)
        if stored is None or stored != code:
            raise InvalidVerificationCodeError()
        cache.delete(cache_key)
        verified_key = f"{EMAIL_VERIFIED_CACHE_PREFIX}{email}"
        cache.set(verified_key, "1", EMAIL_VERIFIED_TTL)

    @staticmethod
    def is_email_verified_for_signup(email: str) -> bool:
        """미가입 이메일이 방금 인증 완료했는지(캐시) 확인. 회원가입 시 사용."""
        return cache.get(f"{EMAIL_VERIFIED_CACHE_PREFIX}{email}") == "1"


class PasswordResetService:
    """
    비밀번호 재설정 관련 비즈니스 로직 서비스

    책임:
    - 비밀번호 재설정 코드 발급 후 이메일 발송
    - 코드 검증 후 비밀번호 변경 처리
    """

    @staticmethod
    def request_reset(email: str) -> Optional[str]:
        """
        비밀번호 재설정 요청 처리: 코드 생성·저장 후 이메일 발송.

        - 재설정 코드 만료 시간 30분
        - 응답에는 코드 미포함(이메일로만 전달). DEBUG 시에만 반환값 사용 가능
        """
        user = UserService.get_user_by_email(email)
        code = CodeGenerator.generate_reset_code()
        user.email_verification_code = code
        user.email_verification_code_expires_at = DateTimeService.get_expiration_time(minutes=30)
        user.save(update_fields=["email_verification_code", "email_verification_code_expires_at"])
        EmailService.send_password_reset_code_email(email, code)
        return code if settings.DEBUG else None

    @staticmethod
    def confirm_reset(email: str, code: str, new_password: str) -> None:
        """
        비밀번호 재설정 완료: 이메일·인증 코드 검증 후 새 비밀번호로 변경.

        - 코드 일치·만료 여부 확인 후 비밀번호 변경
        - 사용된 인증 코드는 초기화
        """
        user = UserService.get_user_by_email(email)
        if user.email_verification_code != code:
            raise InvalidVerificationCodeError()
        if DateTimeService.is_expired(user.email_verification_code_expires_at):
            raise ExpiredVerificationCodeError()
        user.set_password(new_password)
        user.email_verification_code = None
        user.email_verification_code_expires_at = None
        user.save(update_fields=[
            "password",
            "email_verification_code",
            "email_verification_code_expires_at",
        ])


class AuthService:
    """
    인증 흐름을 조합하는 파사드(Facade) 서비스

    - UserService, TokenService를 조합하여
      로그인 / 회원가입 플로우를 완성한다.
    """

    @staticmethod
    def login(email: str, password: str) -> Dict:
        """
        로그인 처리

        처리 흐름:
        1. 사용자 인증
        2. 마지막 로그인 시간 업데이트
        3. JWT 토큰 발급
        """
        user = UserService.authenticate_user(email, password)

        UserService.update_last_login(user)

        tokens = TokenService.generate_tokens(user)

        return {
            'user': {
                'id': user.id,
                'email': user.email,
                'nickname': user.nickname,
            },
            'tokens': tokens,
        }

    @staticmethod
    def register(email: str, password: str, nickname: str = '') -> Dict:
        """
        회원가입 처리

        - 사용자 생성
        - 이메일 인증 완료(캐시) 여부 확인 후 email_verified 반영
        - 즉시 JWT 토큰 발급
        """
        user = UserService.create_user(email, password, nickname)
        if EmailVerificationService.is_email_verified_for_signup(email):
            user.email_verified = True
            user.save(update_fields=["email_verified"])
            cache.delete(f"{EMAIL_VERIFIED_CACHE_PREFIX}{email}")

        tokens = TokenService.generate_tokens(user)
        return {
            "user": {
                "id": user.id,
                "email": user.email,
                "nickname": user.nickname,
            },
            "tokens": tokens,
        }

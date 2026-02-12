"""
로컬/개발 환경에서 SSL 인증서 검증 실패 시 사용하는 SMTP 백엔드.

회사 프록시·방화벽 또는 macOS 인증서 저장소 이슈로
CERTIFICATE_VERIFY_FAILED / self-signed certificate in certificate chain
이 발생할 때 인증서 검증을 끄고 메일 발송을 가능하게 합니다.

⚠️ 로컬/개발 전용. 프로덕션에서는 사용하지 마세요.
"""
import ssl
from django.core.mail.backends.smtp import EmailBackend as SMTPBackend
from django.utils.functional import cached_property


class UnverifiedSSLEmailBackend(SMTPBackend):
    """SSL 인증서 검증을 하지 않는 SMTP 백엔드 (개발용)."""

    @cached_property
    def ssl_context(self):
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        return ctx

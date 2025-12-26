from __future__ import annotations

from typing import Any, Dict


class FriendlyAIException(Exception):
    """
    AI 모듈 전반에서 사용자 친화적인 메시지와 함께 전달되는 예외.

    error_code: 백엔드/웹훅으로 전달할 식별자
    metadata: 디버깅을 돕기 위한 부가 정보 (예: exceptionType, 입력 값)
    """

    def __init__(
        self,
        error_code: str,
        message: str,
        *,
        metadata: Dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.error_code = error_code
        self.user_message = message
        self.metadata: Dict[str, Any] = metadata or {}


def build_exception_metadata(
    exc: Exception | None = None, **context: Any
) -> Dict[str, Any]:
    """
    공통적으로 exceptionType과 호출 컨텍스트를 metadata 형태로 조합한다.
    """
    metadata: Dict[str, Any] = {}
    if exc is not None:
        metadata["exceptionType"] = exc.__class__.__name__
    for key, value in context.items():
        if value is None:
            continue
        metadata[key] = value
    return metadata

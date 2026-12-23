"""프로그램이 안내 문구를 보여 주고 끝낼 때 쓰는 예외입니다."""


class AppError(Exception):
    """사용자에게 원인을 알려 주는 오류. main.py가 받아서 [ERROR]로 출력합니다."""

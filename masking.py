"""AI API로 보내기 전에 비밀로 보이는 문자열을 가립니다."""

import re
from collections.abc import Sequence

MASK = "[MASKED]"

# 개인 키 블록: END 줄이 없으면 그 파일의 diff 끝까지 가립니다.
PRIVATE_KEY = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY(?: BLOCK)?-----.*?"
    r"(?:-----END [A-Z ]*PRIVATE KEY(?: BLOCK)?-----|(?=^diff --git )|\Z)",
    re.DOTALL | re.MULTILINE,
)

# 앞부분 모양이 정해져 있는 API 키와 토큰입니다.
TOKENS = re.compile(
    r"AIza[0-9A-Za-z_\-]{20,}"  # Google API 키
    r"|\bAQ\.[0-9A-Za-z_\-]{20,}"  # Google 인증 키
    r"|\bsk-[0-9A-Za-z_\-]{16,}"  # OpenAI, Anthropic 형식
    r"|\bgh[pousr]_[0-9A-Za-z]{20,}"  # GitHub 토큰
    r"|\bgithub_pat_[0-9A-Za-z_]{20,}"
    r"|\bAKIA[0-9A-Z]{16}"  # AWS 액세스 키
    r"|\bxox[abprs]-[0-9A-Za-z\-]{10,}"  # Slack 토큰
    r"|\beyJ[0-9A-Za-z_\-]+\.[0-9A-Za-z_\-]+\.[0-9A-Za-z_\-]+"  # JWT
)

# Authorization 헤더와 주소 속 비밀번호입니다.
BEARER = re.compile(r"(\bBearer\s+)[0-9A-Za-z._~+/\-]{8,}=*")
URL_PASSWORD = re.compile(r"(://[^/\s:@]+:)[^/\s@]+(?=@)")

# password = "..." 처럼 비밀 이름에 값을 넣는 줄입니다. 이름은 남기고 값만 가립니다.
ASSIGNMENT = re.compile(
    r"(?P<head>(?:password|passwd|pwd|secret|token(?!s)|api[_\-]?key|access[_\-]?key|private[_\-]?key|credential)"
    r"[\w\-]*[\"']?\]?"  # 이름의 나머지와 닫는 따옴표
    r"(?:[ \t]*:[ \t]*(?:str|bytes|Optional\[str\]|str \| None))?"  # 파이썬 타입 힌트
    r"[ \t]*(?:===|==|!=|:=|=>|=|:)[ \t]*)"
    # 함수 호출이나 None 같은 코드는 비밀값이 아니므로 건너뜁니다.
    r"(?![\"']?\[MASKED\])"  # 이미 가린 값
    r"(?!(?:None|null|True|False|str|bytes)\b|[A-Za-z_][\w.]*[(\[])"
    r"(?P<value>\"[^\"\n]+\"|'[^'\n]+'|[^\s\"',;)}=>:][^\s\"',;)}]*)",
    re.IGNORECASE,
)

# 이메일. 첫 글자를 영문·숫자로 제한해 diff의 "+@decorator.name" 줄은 건드리지 않습니다.
EMAIL = re.compile(r"\b[A-Za-z0-9_][\w.+\-]*@[\w\-]+(?:\.[\w\-]+)*\.[A-Za-z]{2,}")


# safe mode에서만 더 가립니다. 버전 번호나 예제 주소까지 가릴 수 있어 기본으로는 켜지 않습니다.
SAFE_PATTERNS = [
    re.compile(r"(?<![\w-])01[016789][- ]?\d{3,4}[- ]?\d{4}(?![\w-])"),  # 휴대전화 번호
    re.compile(r"(?<![\w-])\d{6}-[1-8]\d{6}(?![\w-])"),  # 주민등록번호 모양
    re.compile(r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?!\w|\.\d)"),  # IPv4 주소
    re.compile(r"(?<=/home/)[^/\s\"']+|(?<=/Users/)[^/\s\"']+|(?<=\\Users\\)[^\\\s\"']+"),  # 경로 속 사용자 이름
]


def _mask_value(match: re.Match[str]) -> str:
    """따옴표는 남기고 값만 바꿉니다."""
    value = match["value"]
    quote = value[0] if value[0] in "\"'" else ""
    return f"{match['head']}{quote}{MASK}{quote}"


def mask(text: str, extra: Sequence[re.Pattern[str]] = ()) -> tuple[str, int]:
    """가린 문자열과 가린 개수를 돌려줍니다. extra는 추가로 가릴 정규식입니다."""
    total = 0
    # 큰 덩어리(개인 키)부터 가려야 안쪽 일부만 바뀌는 일이 없습니다.
    rules = [
        (PRIVATE_KEY, MASK + "\n"),
        (TOKENS, MASK),
        (BEARER, r"\g<1>" + MASK),
        (URL_PASSWORD, r"\g<1>" + MASK),
        (EMAIL, MASK),
        *((pattern, MASK) for pattern in extra),
    ]
    for pattern, replacement in rules:
        text, count = pattern.subn(replacement, text)
        total += count
    # 대입문은 따옴표를 살려야 해서 함수로 바꿉니다.
    text, count = ASSIGNMENT.subn(_mask_value, text)
    return text, total + count

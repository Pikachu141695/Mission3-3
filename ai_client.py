"""Google Gemini generateContent를 REST로 한 번 호출합니다."""

import http.client
import json
import urllib.error
import urllib.request
from typing import Any

from errors import AppError

API_BASE = "https://generativelanguage.googleapis.com/v1beta"
TIMEOUT_SECONDS = 60

# HTTP 상태 코드별로 덧붙일 안내입니다.
HINTS = {
    400: "요청 값이나 API 키가 올바른지 확인하세요.",
    401: "API 키를 확인하세요.",
    403: "API 키가 올바른지, 사용 권한이 있는지 확인하세요.",
    404: "모델 이름을 확인하세요(--model).",
    429: "요청 한도를 넘었습니다. 잠시 뒤에 다시 실행하거나 AI Studio에서 한도를 확인하세요.",
}


def build_body(system: str, user: str, temperature: float, max_tokens: int) -> dict[str, Any]:
    """보낼 JSON 본문입니다. --dry-run도 이 함수를 써서 실제 요청과 같은 내용을 보여 줍니다."""
    return {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": user}]}],
        "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens},
    }


def generate(
    api_key: str, model: str, system: str, user: str, temperature: float, max_tokens: int
) -> tuple[str, str]:
    """요청을 보내고 (답변, 종료 이유)를 돌려줍니다. 다시 시도하지 않습니다."""
    body = build_body(system, user, temperature, max_tokens)
    # 키는 주소가 아니라 헤더에 넣어 기록에 남지 않게 합니다.
    request = urllib.request.Request(
        f"{API_BASE}/models/{model}:generateContent",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
        method="POST",
    )
    # 통신 실패는 종류별로 원인을 담은 AppError로 바꿉니다. HTTPError가 가장 먼저여야 합니다.
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            raw = response.read()
    except urllib.error.HTTPError as error:
        raise AppError(_http_message(error, api_key))
    except TimeoutError:
        raise AppError(f"API 응답 시간이 {TIMEOUT_SECONDS}초를 넘었습니다.")
    except urllib.error.URLError as error:
        raise AppError(f"API 서버에 연결하지 못했습니다(네트워크 오류): {error.reason}")
    except (OSError, http.client.HTTPException) as error:
        raise AppError(f"API 통신 중 연결이 끊겼습니다: {type(error).__name__}")
    return parse_response(raw)


def _http_message(error: urllib.error.HTTPError, api_key: str) -> str:
    """오류 응답 {"error": {"status", "message"}}에서 원인을 꺼냅니다."""
    try:
        info = json.loads(error.read())["error"]
        detail = f"{info.get('status', '')} {info.get('message', '')}".strip()
    except (ValueError, KeyError, TypeError, AttributeError, OSError, http.client.HTTPException):
        detail = str(error.reason)
    hint = HINTS.get(error.code, "서버 오류입니다. 잠시 뒤에 다시 실행하세요." if error.code >= 500 else "")
    # 서버 문구에 키가 섞여 있어도 화면에 나오지 않게 지웁니다.
    return f"API 요청이 실패했습니다 (HTTP {error.code}): {detail} {hint}".replace(api_key, "***").strip()


def parse_response(raw: bytes) -> tuple[str, str]:
    """응답 JSON에서 답변 글과 finishReason을 꺼냅니다."""
    try:
        data: Any = json.loads(raw)
        # 입력이 차단되면 candidates 없이 promptFeedback만 옵니다.
        block = data.get("promptFeedback", {}).get("blockReason")
        if block:
            raise AppError(f"입력이 차단되었습니다 (blockReason={block}).")
        candidate = data["candidates"][0]
        reason = str(candidate.get("finishReason", ""))
        parts = candidate.get("content", {}).get("parts", [])
        # thought 표시가 있는 조각은 모델의 생각이므로 뺍니다.
        text = "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()
    except (ValueError, KeyError, IndexError, TypeError, AttributeError):
        raise AppError("API 응답을 해석하지 못했습니다(JSON 형식이 예상과 다릅니다).")
    if not text:
        if reason == "MAX_TOKENS":
            raise AppError(
                "답변이 비어 있습니다 (finishReason=MAX_TOKENS). 모델이 생각하는 데 토큰을 다 썼을 수 있습니다. "
                "--max-tokens 값을 늘려 주세요."
            )
        raise AppError(f"답변이 비어 있습니다 (finishReason={reason or '없음'}).")
    return text, reason

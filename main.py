"""Git 변경 사항으로 커밋 메시지나 PR 초안을 만드는 명령줄 프로그램입니다."""

import argparse
import json
import os
import re
import sys
from pathlib import Path

import ai_client
import convention
import formatter
import git_changes
import masking
import prompt
from errors import AppError

DEFAULT_MODEL = "gemini-3.1-flash-lite"
DEFAULT_TEMPERATURE = 0.2
DEFAULT_MAX_TOKENS = 2048
MAX_TOKENS_LIMIT = 65536
SAFE_MAX_FILES = 10
SAFE_MAX_LINES = 200

KEY_HELP = """설정 방법:
  PowerShell : $env:AI_API_KEY = "발급받은 키"
  bash       : export AI_API_KEY="발급받은 키\""""


def log(message: str) -> None:
    """진행 상황은 stderr로 보내, stdout에는 초안만 남깁니다."""
    print(message, file=sys.stderr, flush=True)


# 아래 세 함수는 옵션 값의 범위를 검사합니다.
def temperature_value(text: str) -> float:
    try:
        value = float(text)
    except ValueError:
        value = -1.0
    if not 0.0 <= value <= 2.0:  # nan도 여기서 걸립니다.
        raise argparse.ArgumentTypeError("0.0에서 2.0 사이의 숫자여야 합니다.")
    return value


def max_tokens_value(text: str) -> int:
    try:
        value = int(text)
    except ValueError:
        value = 0
    if not 1 <= value <= MAX_TOKENS_LIMIT:
        raise argparse.ArgumentTypeError(f"1에서 {MAX_TOKENS_LIMIT} 사이의 정수여야 합니다.")
    return value


def limit_value(text: str) -> int:
    if not (text.isascii() and text.isdigit() and int(text) >= 1):
        raise argparse.ArgumentTypeError("1 이상의 정수여야 합니다.")
    return int(text)


def pattern_value(text: str) -> re.Pattern[str]:
    try:
        pattern = re.compile(text)
    except re.error as error:
        raise argparse.ArgumentTypeError(f"올바른 정규식이 아닙니다: {error}")
    # 빈 글자에도 맞는 식(예: a*)은 모든 글자 사이에 끼어들므로 막습니다.
    if pattern.search(""):
        raise argparse.ArgumentTypeError("빈 글자에도 맞는 정규식은 쓸 수 없습니다.")
    return pattern


def model_value(text: str) -> str:
    # 모델 이름은 주소에 들어가므로 정해진 글자만 허용합니다.
    if not re.fullmatch(r"[A-Za-z0-9._\-]+", text):
        raise argparse.ArgumentTypeError("영문, 숫자, '.', '_', '-'만 쓸 수 있습니다.")
    return text


def build_parser() -> argparse.ArgumentParser:
    """commit과 pr이 같은 옵션을 쓰도록 공통 부모에 정의합니다."""
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--model", type=model_value, default=DEFAULT_MODEL, help="모델 이름 (기본 %(default)s)")
    common.add_argument("--temperature", type=temperature_value, default=DEFAULT_TEMPERATURE,
                        help="0.0~2.0, 낮을수록 일정한 결과 (기본 %(default)s)")
    common.add_argument("--max-tokens", type=max_tokens_value, default=DEFAULT_MAX_TOKENS,
                        help="답변의 최대 토큰 수 (기본 %(default)s)")
    common.add_argument("--safe-mode", action="store_true",
                        help="전송량을 제한하고 전화번호, IP 주소 등을 더 가림")
    common.add_argument("--safe-files", type=limit_value, metavar="N",
                        help=f"safe mode에서 보낼 최대 파일 수 (기본 {SAFE_MAX_FILES})")
    common.add_argument("--safe-lines", type=limit_value, metavar="N",
                        help=f"safe mode에서 보낼 최대 diff 줄 수 (기본 {SAFE_MAX_LINES})")
    common.add_argument("--safe-mask", type=pattern_value, action="append", metavar="REGEX",
                        help="safe mode에서 더 가릴 정규식 (여러 번 쓸 수 있음)")
    common.add_argument("--dry-run", action="store_true", help="API를 부르지 않고 보낼 내용만 출력 (키 필요 없음)")
    common.add_argument("--convention", metavar="FILE", help="팀 컨벤션 JSON 파일 (예: convention.json)")
    common.add_argument("--reason", default="", help="변경 이유 (Why를 쓰는 근거)")

    parser = argparse.ArgumentParser(prog="main.py", description="Git 변경 사항으로 커밋/PR 초안을 만듭니다.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("commit", parents=[common], help="커밋 메시지 초안")
    commands.add_parser("pr", parents=[common], help="PR 제목과 본문 초안")
    return parser


def read_api_key() -> str:
    """키는 환경변수에서만 읽고, 어디에도 출력하지 않습니다."""
    key = os.environ.get("AI_API_KEY", "").strip()
    if not key:
        raise AppError(f"AI_API_KEY 환경변수가 설정되지 않았습니다.\n{KEY_HELP}")
    # 줄바꿈이나 한글이 섞인 키는 HTTP 헤더 오류에 값이 노출될 수 있어 미리 막습니다.
    if not (key.isascii() and key.isprintable()):
        raise AppError("AI_API_KEY에 사용할 수 없는 문자가 있습니다. 키를 다시 복사해 주세요.")
    return key


def print_request(args: argparse.Namespace, system_text: str, user_text: str) -> None:
    """API로 보낼 내용을 그대로 보여 줍니다. 본문은 실제 요청과 같은 함수로 만듭니다."""
    body = ai_client.build_body(system_text, user_text, args.temperature, args.max_tokens)
    log("[INFO] AI API 호출 횟수: 0회 (dry run)")
    print(f"--- Request ---\nmodel: {args.model}\ngenerationConfig: {json.dumps(body['generationConfig'])}\n")
    print(f"--- systemInstruction ---\n{body['systemInstruction']['parts'][0]['text']}\n")
    print(f"--- contents ---\n{body['contents'][0]['parts'][0]['text']}")


def run(args: argparse.Namespace) -> None:
    """수집 → 가리기 → 요청 → 후처리 → 출력 순서로 진행합니다."""
    # safe mode 없이 제한만 적으면 적용된 줄 오해할 수 있어 멈춥니다.
    if not args.safe_mode and (args.safe_files or args.safe_lines or args.safe_mask):
        raise AppError("--safe-files, --safe-lines, --safe-mask는 --safe-mode와 함께 써야 합니다.")
    max_files = args.safe_files or SAFE_MAX_FILES
    max_lines = args.safe_lines or SAFE_MAX_LINES
    extra = [*masking.SAFE_PATTERNS, *(args.safe_mask or [])] if args.safe_mode else []
    rules = convention.load(args.convention) if args.convention else None

    # 1) 명령을 실행한 폴더의 Git 상태를 모읍니다.
    root = git_changes.find_root(Path.cwd())
    changes = git_changes.get_status(root)
    if not changes:
        log("[INFO] 변경 사항이 없습니다. 파일을 수정한 뒤 다시 실행해 주세요.")
        return
    log(f"[INFO] Git status 수집 완료: {len(changes)}개 파일 변경 감지")

    # 2) safe mode는 앞에서부터 정해진 수의 파일만 고릅니다.
    selected = changes[:max_files] if args.safe_mode else changes
    diff = git_changes.get_diff(root, selected if args.safe_mode else None)
    log(f"[INFO] Git diff 수집 완료: {len(diff.splitlines())}줄")
    branch = git_changes.get_branch(root) if args.command == "pr" else ""
    if branch:
        log(f"[INFO] 현재 브랜치: {branch}")

    # dry run은 키 없이도 됩니다. 키가 있으면 실제 요청과 똑같이 가리려고 읽습니다.
    api_key = "" if args.dry_run and not os.environ.get("AI_API_KEY", "").strip() else read_api_key()

    # 3) 보내는 모든 글에서 비밀값을 가립니다. 줄을 자르기 전에 가려야 개인 키 블록이 온전히 잡힙니다.
    status = "\n".join(
        f"{c.code} {c.old_path} -> {c.path}" if c.old_path else f"{c.code} {c.path}" for c in selected
    )
    masked: list[str] = []
    hidden = 0
    for text in (status, diff, branch, args.reason):
        text, count = masking.mask(text.replace(api_key, masking.MASK) if api_key else text, extra)
        masked.append(text)
        hidden += count
    status, diff, branch, reason = masked
    if hidden:
        log(f"[INFO] 비밀로 보이는 값 {hidden}곳을 가렸습니다.")

    # 4) safe mode의 줄 수 제한과, 무엇을 뺐는지에 대한 안내입니다.
    notes: list[str] = []
    if args.safe_mode:
        if len(changes) > len(selected):
            names = ", ".join(c.path for c in changes[max_files:])
            notes.append(f"파일 {len(changes) - len(selected)}개 제외")
            log(f"[WARN] safe mode: 제외한 파일: {names}")
        lines = diff.splitlines()
        if len(lines) > max_lines:
            diff = "\n".join(lines[:max_lines])
            notes.append(f"diff {len(lines)}줄 중 뒤의 {len(lines) - max_lines}줄 제외")
        for note in notes:
            log(f"[WARN] safe mode: {note}")

    # 5) 실행마다 API는 정확히 한 번만 호출합니다.
    user_text = prompt.user_prompt(status, diff, branch, reason, ", ".join(notes))
    system_text = prompt.system_prompt(args.command, rules.rules(args.command) if rules else "")
    if rules:
        log(f"[INFO] 컨벤션 적용: {args.convention}")
    if args.dry_run:
        print_request(args, system_text, user_text)
        return
    log("[INFO] AI API 요청 중...")
    try:
        answer, finish = ai_client.generate(
            api_key, args.model, system_text, user_text,
            args.temperature, args.max_tokens,
        )
    finally:
        log("[INFO] AI API 호출 횟수: 1회")
    if finish == "MAX_TOKENS":
        log("[WARN] 답변이 중간에 잘렸습니다. --max-tokens 값을 늘려 다시 실행해 보세요.")
    elif finish not in ("", "STOP"):
        log(f"[WARN] 답변이 정상 종료되지 않았습니다 (finishReason={finish}).")

    # 6) 규칙에 맞게 고친 뒤 출력합니다. 커밋이나 PR은 만들지 않습니다.
    if args.command == "commit":
        message, warnings = formatter.format_commit(answer, rules)
        sections = [("Commit Message", message)]
    else:
        title, body, warnings = formatter.format_pr(answer, rules)
        sections = [("PR Title", title), ("PR Body", body)]
    for warning in warnings:
        log(f"[WARN] {warning}")
    log("[DONE] 초안을 만들었습니다. 내용을 확인한 뒤 직접 사용하세요.")
    for name, content in sections:
        print(f"--- {name} ---\n{content}\n")


def main(argv: list[str] | None = None) -> int:
    """종료 코드: 정상 0, 오류 1, 옵션 오류 2, Ctrl+C 130."""
    # 출력 인코딩이 표현하지 못하는 글자가 있어도 멈추지 않게 합니다.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    args = build_parser().parse_args(argv)
    try:
        run(args)
    except AppError as error:
        log(f"[ERROR] {error}")
        return 1
    except KeyboardInterrupt:
        log("[ERROR] 사용자가 중단했습니다.")
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())

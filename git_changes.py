"""git 명령을 실행해 현재 변경 사항을 모읍니다. 읽기 명령만 실행합니다."""

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path

from errors import AppError


@dataclass
class Change:
    """git status의 한 항목입니다."""

    code: str  # 상태 두 글자 (예: " M", "A ", "??")
    path: str  # 저장소 최상위 폴더 기준 경로
    old_path: str | None = None  # 이름을 바꾼 경우의 예전 경로


def run_git(args: list[str], cwd: Path) -> str:
    """git을 실행해 출력을 UTF-8 문자열로 돌려줍니다."""
    # 인자를 리스트로 넘겨 셸 해석을 피하고, 한글 파일 이름을 그대로 받습니다.
    command = ["git", "--no-optional-locks", "--literal-pathspecs", "-c", "core.quotepath=false", *args]
    try:
        # LC_ALL=C: 오류 문구를 영어로 고정해 아래에서 알아볼 수 있게 합니다.
        env = {**os.environ, "LC_ALL": "C"}
        result = subprocess.run(command, cwd=cwd, input=b"", capture_output=True, env=env)
    except FileNotFoundError:
        raise AppError("git을 찾을 수 없습니다. Git을 설치한 뒤 다시 실행해 주세요.")
    # Windows의 기본 인코딩에 맡기지 않고 직접 UTF-8로 읽습니다.
    if result.returncode != 0:
        reason = result.stderr.decode("utf-8", errors="replace").strip()
        raise AppError(f"git {args[0]} 실행에 실패했습니다: {reason}")
    return result.stdout.decode("utf-8", errors="replace")


def find_root(cwd: Path) -> Path:
    """명령을 실행한 폴더가 속한 Git 프로젝트의 최상위 폴더를 찾습니다."""
    try:
        output = run_git(["rev-parse", "--show-toplevel"], cwd)
    except AppError as error:
        if "not a git repository" in str(error) or "work tree" in str(error):
            raise AppError("Git 프로젝트가 아닙니다. Git 프로젝트 폴더에서 실행해 주세요.")
        raise
    return Path(output.rstrip("\r\n"))


def get_status(root: Path) -> list[Change]:
    """git status 결과를 파일 목록으로 바꿉니다."""
    # -z는 항목을 NUL 문자로 나눠 공백이나 한글이 든 이름도 안전합니다.
    output = run_git(["status", "--porcelain=v1", "-z", "--untracked-files=all"], root)
    fields = iter(output.split("\0"))
    changes: list[Change] = []
    for field in fields:
        if not field:
            continue
        code, path = field[:2], field[3:]
        # 이름 변경(R)과 복사(C)는 바로 다음 칸에 예전 경로가 옵니다.
        old_path = next(fields) if "R" in code or "C" in code else None
        changes.append(Change(code, path, old_path))
    return changes


def get_diff(root: Path, changes: list[Change] | None = None) -> str:
    """마지막 커밋(HEAD)과 비교한 diff를 가져옵니다. staged와 unstaged가 모두 들어갑니다.

    changes를 주면 그 파일들의 diff만 가져옵니다. 추적하지 않는 파일은 들어가지 않습니다.
    """
    args = ["diff", "--no-color", "--no-ext-diff", "--no-textconv", base_revision(root), "--"]
    if changes is not None:
        for change in changes:
            if change.code != "??":
                args += [p for p in (change.old_path, change.path) if p]
        if args[-1] == "--":
            return ""  # 경로가 없으면 git이 전체 diff를 내므로 여기서 끝냅니다.
    return run_git(args, root)


def base_revision(root: Path) -> str:
    """비교 기준을 정합니다. 커밋이 하나도 없으면 빈 트리와 비교합니다."""
    try:
        run_git(["rev-parse", "--verify", "--quiet", "HEAD"], root)
        return "HEAD"
    except AppError:
        return run_git(["hash-object", "-t", "tree", "--stdin"], root).strip()


def get_branch(root: Path) -> str:
    """현재 브랜치 이름입니다. 분리된 HEAD 상태면 빈 결과를 안내 문구로 바꿉니다."""
    return run_git(["branch", "--show-current"], root).strip() or "(detached HEAD)"

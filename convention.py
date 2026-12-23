"""팀 컨벤션 파일(JSON)을 읽어 지시문과 제목 검사에 씁니다."""

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from errors import AppError

SCOPES = {
    "none": "범위(scope)는 쓰지 않습니다.",
    "optional": "바뀐 곳이 한 모듈이면 feat(main): 처럼 괄호 안에 범위(scope)를 씁니다. 아니면 생략합니다.",
    "required": "feat(main): 처럼 괄호 안에 범위(scope)를 반드시 씁니다.",
}
TITLE = re.compile(r"^([A-Za-z]+)\s*(?:\(\s*([^()]+?)\s*\))?\s*:\s*(.+)$")


@dataclass
class Convention:
    """제목 앞에 붙일 종류와 범위 규칙, PR 체크리스트입니다."""

    types: dict[str, str]
    scope: str = "optional"
    style: str = ""
    checklist: tuple[str, ...] = ()

    def rules(self, kind: str) -> str:
        """지시문 뒤에 붙일 규칙입니다. 커밋 제목과 PR 제목에 같은 규칙을 씁니다."""
        lines = ["팀 컨벤션입니다.", '- 제목은 "종류: 내용" 모양으로 씁니다. 종류는 아래에서 하나만 고릅니다.']
        lines += [f"  - {name}: {meaning}" for name, meaning in self.types.items()]
        lines.append(f"- {SCOPES[self.scope]}")
        if self.style:
            lines.append(f"- {self.style}")
        if kind == "pr" and self.checklist:
            lines.append("- 체크리스트는 프로그램이 붙이므로 쓰지 않습니다.")
        return "\n".join(lines)

    def fix_title(self, title: str) -> str:
        """대소문자와 띄어쓰기만 맞춥니다. 예: "Feat (main) : 내용" → "feat(main): 내용"."""
        match = TITLE.match(title)
        if not match or match[1].lower() not in self.types:
            return title
        scope = f"({match[2]})" if match[2] else ""
        return f"{match[1].lower()}{scope}: {match[3]}"

    def check_title(self, title: str) -> list[str]:
        """어긋난 점을 경고로 돌려줍니다. 종류를 추측해서 붙이지는 않습니다."""
        match = TITLE.match(title)
        if not match or match[1] not in self.types:
            return [f"제목이 컨벤션의 종류({', '.join(self.types)})로 시작하지 않습니다. 직접 붙여 주세요."]
        if self.scope == "required" and not match[2]:
            return ["제목에 범위(scope)가 없습니다. 직접 붙여 주세요."]
        if self.scope == "none" and match[2]:
            return ["컨벤션에서는 범위(scope)를 쓰지 않습니다. 직접 지워 주세요."]
        return []

    def checklist_block(self) -> str:
        """사람이 확인할 항목이므로 항상 빈 칸으로 둡니다."""
        return "## Checklist\n" + "\n".join(f"- [ ] {item}" for item in self.checklist) if self.checklist else ""


def load(path: str) -> Convention:
    """파일을 읽고 모양을 검사합니다. 잘못되면 API를 부르기 전에 멈춥니다."""
    try:
        # utf-8-sig: Windows 메모장이 앞에 붙이는 BOM도 읽습니다.
        data: Any = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except OSError as error:
        raise AppError(f"컨벤션 파일을 읽지 못했습니다: {path} ({error.strerror})")
    except ValueError as error:
        raise AppError(f"컨벤션 파일이 올바른 JSON이 아닙니다: {path} ({error})")
    try:
        commit, pr = data["commit"], data.get("pr", {})
        result = Convention(
            types=dict(commit["types"]),
            scope=commit.get("scope", "optional"),
            style=commit.get("style", ""),
            checklist=tuple(pr.get("checklist", [])),
        )
        # 잘못 적은 이름(예: "scopes")을 조용히 넘기지 않습니다.
        known = set(data) <= {"commit", "pr"} and set(commit) <= {"types", "scope", "style"} and set(pr) <= {"checklist"}
        names = bool(result.types) and all(re.fullmatch(r"[a-z]+", name) for name in result.types)
        texts = all(isinstance(t, str) for t in (*result.types.values(), result.style, *result.checklist))
        valid = known and names and texts and result.scope in SCOPES
    except (KeyError, TypeError, ValueError, AttributeError):
        valid = False
    if not valid:
        raise AppError(f"컨벤션 파일의 항목이 올바르지 않습니다: {path} (README의 컨벤션 항목 표를 확인하세요)")
    return result

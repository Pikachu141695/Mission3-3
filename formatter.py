"""AI 답변을 규칙에 맞게 고칩니다. 다시 요청하지 않고 여기서 손봅니다."""

import re

from convention import Convention

COMMIT_TITLE_MAX = 72
COMMIT_TITLE_RECOMMENDED = 50
PR_TITLE_MAX = 80
MAX_COMMIT_BULLETS = 3
SECTIONS = ("Why", "What", "How to Test")

BULLET = re.compile(r"^\s*(?:[-*+•]|\d+[.)])\s+(?=\S)")
SECTION_HEADING = re.compile(r"^\s*(?:#{1,6}\s*|\*\*)?(why|what|how to test)\s*:?\s*(?:\*\*)?\s*:?\s*$", re.IGNORECASE)


def clean_lines(text: str) -> list[str]:
    """코드 블록 표시(```) 줄과 앞뒤 빈 줄을 없앱니다."""
    lines = [line.rstrip() for line in text.splitlines() if not line.strip().startswith("```")]
    return "\n".join(lines).strip("\n").split("\n")


def clean_title(line: str) -> str:
    """제목에 붙어 온 #, 굵게 표시, "제목:" 같은 꾸밈을 뗍니다."""
    title = line.strip().lstrip("#").strip().strip("*").strip()
    title = re.sub(r"^(?:(?:PR |커밋 )?제목|(?:PR )?title|subject)\s*:\s*", "", title, flags=re.IGNORECASE)
    title = title.strip("*").strip()
    # 제목 전체를 감싼 따옴표만 뗍니다.
    if len(title) > 1 and title[0] == title[-1] and title[0] in "\"'`":
        title = title[1:-1].strip()
    return title


def shorten(title: str, limit: int) -> str:
    """제한보다 길면 단어 경계에서 자릅니다. 띄어쓰기가 없으면 글자 수로 자릅니다."""
    if len(title) <= limit:
        return title
    head = title[: limit + 1]  # 한 글자 더 봐야 마지막 단어가 딱 맞는지 알 수 있습니다.
    cut = head.rsplit(" ", 1)[0] if " " in head else title[:limit]
    return cut[:limit].rstrip(" ,:;-(")


def format_commit(text: str, convention: Convention | None = None) -> tuple[str, list[str]]:
    """(커밋 메시지, 경고 목록)을 돌려줍니다."""
    warnings: list[str] = []
    lines = clean_lines(text)
    title = clean_title(lines[0])
    if not title:
        title = "변경 사항 반영"
        warnings.append("제목이 없어 기본 제목을 넣었습니다. 직접 고쳐 주세요.")
    if convention:
        title = convention.fix_title(title)
        warnings += convention.check_title(title)
    if len(title) > COMMIT_TITLE_MAX:
        title = shorten(title, COMMIT_TITLE_MAX)
        warnings.append(f"커밋 제목이 {COMMIT_TITLE_MAX}자를 넘어 줄였습니다.")
    if len(title) > COMMIT_TITLE_RECOMMENDED:
        warnings.append(f"커밋 제목이 {len(title)}자입니다. {COMMIT_TITLE_RECOMMENDED}자 이내를 권장합니다.")

    # 본문의 각 줄을 bullet로 맞춥니다. 들여쓴 줄은 앞 항목에 이어 붙입니다.
    bullets: list[str] = []
    for line in lines[1:]:
        if not line.strip():
            continue
        if bullets and line[0].isspace() and not BULLET.match(line):
            bullets[-1] += " " + line.strip()
        else:
            bullets.append("- " + BULLET.sub("", line).strip())
    if len(bullets) > MAX_COMMIT_BULLETS:
        bullets = bullets[:MAX_COMMIT_BULLETS]
        warnings.append(f"커밋 본문은 {MAX_COMMIT_BULLETS}줄까지만 남겼습니다.")
    message = title + ("\n\n" + "\n".join(bullets) if bullets else "")
    return message, warnings


def format_pr(text: str, convention: Convention | None = None) -> tuple[str, str, list[str]]:
    """(PR 제목, PR 본문, 경고 목록)을 돌려줍니다."""
    warnings: list[str] = []
    lines = clean_lines(text)

    # 첫 줄이 바로 섹션 제목이면 PR 제목이 빠진 것입니다.
    title = "" if SECTION_HEADING.match(lines[0]) else clean_title(lines[0])
    rest = lines[1:] if title else lines
    if not title:
        title = "변경 사항 반영"
        warnings.append("PR 제목이 없어 기본 제목을 넣었습니다. 직접 고쳐 주세요.")
    if convention:
        title = convention.fix_title(title)
        warnings += convention.check_title(title)
    if len(title) > PR_TITLE_MAX:
        title = shorten(title, PR_TITLE_MAX)
        warnings.append(f"PR 제목이 {PR_TITLE_MAX}자를 넘어 줄였습니다.")

    # 줄을 섹션별로 나눠 담습니다. 첫 섹션 앞의 글은 버리지 않고 preamble에 둡니다.
    preamble: list[str] = []
    found: dict[str, list[str]] = {}
    current = preamble
    for line in rest:
        match = SECTION_HEADING.match(line)
        if match:
            name = next(s for s in SECTIONS if s.lower() == match[1].lower())
            current = found.setdefault(name, [])
        else:
            current.append(line)

    # 항상 Why, What, How to Test 순서로 다시 만들고, bullet이 없으면 채워 넣습니다.
    blocks: list[str] = []
    if "\n".join(preamble).strip():
        blocks.append("\n".join(preamble).strip())
    for name in SECTIONS:
        content = "\n".join(found.get(name, [])).strip("\n")
        if not any(BULLET.match(line) for line in content.split("\n")):
            content = (content + "\n" if content else "") + f"- ({name} 내용을 직접 채워 주세요)"
            warnings.append(f"'## {name}' 섹션이나 bullet이 없어 채울 자리를 넣었습니다.")
        blocks.append(f"## {name}\n{content}")
    if convention and convention.checklist:
        blocks.append(convention.checklist_block())
    return title, "\n\n".join(blocks), warnings

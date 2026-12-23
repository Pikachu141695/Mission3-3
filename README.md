# Mission 3-3 · AI 커밋·PR 초안 도우미

Git의 변경 사항을 읽어 AI API로 커밋 메시지나 Pull Request 초안을 만드는 Python 명령줄 프로그램입니다. 표준 라이브러리만 사용하므로 따로 설치할 패키지가 없습니다. 초안을 화면에 출력할 뿐이며 `git commit`, `git push`, PR 생성은 하지 않습니다.

- 저장소: <https://github.com/Pikachu141695/Mission3-3>

## 요구사항과 근거

| 요구사항 | 구현한 곳 | 확인한 출력이나 시험 | 설명 |
| --- | --- | --- | --- |
| `git status`, `git diff` 수집 | `git_changes.py` | `[INFO] Git status 수집 완료: 3개 파일 변경 감지` | [Git 출력이 입력이 되는 과정](#git-출력이-입력이-되는-과정) |
| 변경 사항이 없으면 안내 후 종료 | `main.py`의 `run` | `[INFO] 변경 사항이 없습니다. ...` | [출력 예시](#출력-예시) |
| 키는 환경변수로만 | `main.py`의 `read_api_key` | `[ERROR] AI_API_KEY 환경변수가 설정되지 않았습니다.` | [API 키 설정](#api-키-설정) |
| 호출 실패의 원인 출력 | `ai_client.py` | 시험 `test_api_failures`, `test_network_and_timeout` | [요청 → 응답 → 오류 처리 흐름](#요청--응답--오류-처리-흐름) |
| 모델, temperature, max_tokens 옵션 | `main.py`의 `build_parser` | `generationConfig: {"temperature": 0.2, "maxOutputTokens": 2048}` | [옵션](#옵션) |
| 커밋 메시지(제목 1줄, 본문 bullet) | `formatter.py`의 `format_commit` | `--- Commit Message ---` | [출력 예시](#출력-예시) |
| PR 제목과 Why/What/How to Test | `formatter.py`의 `format_pr` | `--- PR Title ---`, `--- PR Body ---` | [출력 예시](#출력-예시) |
| 길이와 형식 검증 | `formatter.py` | 시험 `test_titles_are_cut_at_word_boundary` | [출력 검증과 후처리 규칙](#출력-검증과-후처리-규칙) |
| 1회 실행에 1회 호출, 횟수 로그 | `main.py`의 `run` | `[INFO] AI API 호출 횟수: 1회` | [비용과 요청 한도](#비용과-요청-한도) |
| 민감정보 대응 | `masking.py`, `--safe-mode` | `+password = "[MASKED]"` | [safe mode와 비밀값 가리기](#safe-mode와-비밀값-가리기) |
| 원격 저장소에 자동 반영하지 않음 | 읽기용 git 명령만 실행 | 시험 `test_commit_uses_one_call_and_never_commits` | [Git 출력이 입력이 되는 과정](#git-출력이-입력이-되는-과정) |
| 보너스: 컨벤션 | `convention.py`, `convention.json` | 시험 `ConventionTests` | [커밋·PR 컨벤션](#커밋pr-컨벤션) |
| 보너스: safe mode 고도화 | `--safe-files`, `--safe-lines`, `--safe-mask` | 전송 diff 352줄 → 200줄 | [ON/OFF 비교](#onoff-비교) |

모의 서버로 확인한 것과 실제 API로 확인한 것은 [출력 예시](#출력-예시)와 [실제 API 키로 실행한 결과](#실제-api-키로-실행한-결과)로 나눠 적습니다.

## 과제 목표 다섯 가지

**1. REST로 요청하고, 응답을 처리하고, 예외에 대응하는 흐름.** REST API는 정해진 주소에 HTTP 요청을 보내고 결과를 받는 방식입니다. 이 프로그램은 모델 이름이 든 주소로 `POST` 요청을 보냅니다. 키는 헤더에, 지시문과 데이터는 JSON 본문에 넣습니다. 응답 JSON에서는 답변 글과 끝난 이유(`finishReason`)를 꺼냅니다. 연결 실패, HTTP 오류 코드, 예상과 다른 응답은 원인을 담은 `[ERROR]` 한 줄로 바꿉니다. 자세한 순서는 [요청 → 응답 → 오류 처리 흐름](#요청--응답--오류-처리-흐름)에 있습니다.

**2. temperature와 max_tokens의 영향.** 모델은 다음에 올 토큰(글자 조각)을 확률로 고릅니다. `temperature`는 그 선택을 얼마나 다양하게 할지 정하므로 **표현**에 영향을 줍니다. `max_tokens`는 만들 수 있는 토큰의 상한이므로 **잘리는지**에 영향을 줍니다. 상한을 늘려도 내용이 좋아지지는 않고, temperature를 0으로 해도 매번 같은 답이 보장되지는 않습니다. 기본값과 이유는 [옵션](#옵션)에 있습니다.

**3. Git 출력을 입력으로 연결하는 방식.** `subprocess`로 `git status`와 `git diff HEAD`를 실행하고, 화면에 나올 글을 문자열로 받아 요청 본문에 넣습니다. 전체 흐름은 수집 → 가리기 → 양 제한 → 프롬프트 → API 1회 → 검증 → 출력입니다. [Git 출력이 입력이 되는 과정](#git-출력이-입력이-되는-과정)에서 명령별로 설명합니다.

**4. 프롬프트를 구성하는 원리.** 모델은 받은 글만 봅니다. 그래서 역할, 지켜야 할 규칙, 출력 양식, 변경 맥락(status, diff, 브랜치, 이유)을 모두 글로 줍니다. 지시와 데이터는 다른 칸에 나눠 담습니다. 실제로 보내는 글은 `--dry-run`으로 볼 수 있습니다. [프롬프트 설계](#프롬프트-설계)에서 항목별 이유를 설명합니다.

**5. 결과를 검증하고 다듬는 이유와 방법.** 지시문은 부탁이지 보장이 아니어서, 모델은 길이나 양식을 어길 수 있습니다. 길이와 섹션처럼 정답이 정해진 규칙은 코드가 확인해 고칩니다. 내용이 사실인지는 코드가 알 수 없으므로 사람이 확인합니다. [출력 검증과 후처리 규칙](#출력-검증과-후처리-규칙)에 규칙별 이유가 있습니다.

## 설치와 실행

Git과 Python 3.10 이상이 필요합니다. 이 저장소를 내려받은 뒤, **변경 사항을 읽을 Git 프로젝트 폴더에서** `main.py`를 실행합니다.

```bash
cd 작업중인-프로젝트
python /내려받은/경로/main.py commit
```

Git 프로젝트가 아닌 곳에서 실행하면 `[ERROR] Git 프로젝트가 아닙니다.`를 출력하고 끝납니다. 시험은 이 저장소 폴더에서 `python -m unittest`로 실행합니다. 시험은 실제 AI API에 접속하지 않습니다. 확인한 버전은 Linux의 Python 3.10, 3.11, 3.12, 3.13입니다. 아래는 `ubuntu:22.04` 컨테이너의 결과입니다.

```text
Python 3.10.12
Ran 28 tests in 10.597s

OK
```

## API 키 설정

1. [Google AI Studio](https://aistudio.google.com/api-keys)에서 Gemini API 키를 발급받습니다.
2. 환경변수 `AI_API_KEY`에 넣습니다. 프로그램은 이 환경변수에서만 키를 읽습니다.

```powershell
# PowerShell (현재 창에서만 유지됩니다)
$env:AI_API_KEY = "발급받은 키"
```

```bash
# bash
export AI_API_KEY="발급받은 키"
```

**키를 코드, README, 저장소에 적거나 커밋하지 마십시오.** 키가 공개되면 다른 사람이 사용할 수 있으므로 곧바로 삭제하고 새로 발급받아야 합니다. 프로그램은 키를 화면에 출력하지 않으며, 주소(URL)가 아닌 `x-goog-api-key` 헤더로 보냅니다.

## 명령 예시

```bash
python main.py commit
python main.py commit --reason "뺄셈 기능 요청"
python main.py pr --reason "로그인 오류 수정" --safe-mode
python main.py commit --convention convention.json
python main.py commit --dry-run
python main.py pr --model gemini-3.5-flash-lite --max-tokens 4096
```

위 예시의 `main.py`는 실제로는 내려받은 위치의 경로로 적습니다. 진행 로그는 stderr로, 초안은 stdout으로 나가므로 `python main.py commit > draft.txt`처럼 초안만 저장할 수 있습니다.

## 옵션

| 옵션 | 기본값 | 범위 | 결과에 주는 영향 |
| --- | --- | --- | --- |
| `--model` | `gemini-3.1-flash-lite` | 영문, 숫자, `.` `_` `-` | 답변을 만드는 모델입니다. |
| `--temperature` | `0.2` | 0.0~2.0 | 낮으면 같은 입력에 비슷한 표현이 나오고, 높으면 표현이 다양해지는 대신 형식을 벗어나거나 엉뚱한 내용이 섞일 수 있습니다. 커밋 메시지는 정확해야 하므로 낮게 잡았습니다. |
| `--max-tokens` | `2048` | 1~65536 | 답변 길이의 상한입니다. 작으면 답변이 중간에 잘리거나 비어 있을 수 있습니다. 크게 해도 답변이 저절로 길어지지는 않습니다. |
| `--safe-mode` | 꺼짐 | 켜기/끄기 | 보내는 양을 파일 10개, diff 200줄로 제한하고, 전화번호와 IP 주소 등을 더 가립니다. |
| `--safe-files`, `--safe-lines` | `10`, `200` | 1 이상의 정수 | safe mode의 제한 값을 바꿉니다. |
| `--safe-mask` | 없음 | 정규식 | safe mode에서 더 가릴 모양입니다. 여러 번 쓸 수 있습니다. |
| `--dry-run` | 꺼짐 | 켜기/끄기 | API를 부르지 않고 보낼 내용만 출력합니다. 키가 없어도 됩니다. |
| `--convention` | 없음 | JSON 파일 경로 | 팀 컨벤션을 지시문과 제목 검사에 더합니다. [커밋·PR 컨벤션](#커밋pr-컨벤션)에서 설명합니다. |
| `--reason` | 없음 | 문자열 | 변경 이유를 알려 줍니다. diff만으로는 알 수 없는 Why가 정확해집니다. |

**주의:** Google 문서에 따르면 Gemini 3.5 Flash-Lite, 3.6 Flash와 이후 모델은 `temperature`를 [지원 중단하여 무시하며, 앞으로의 모델에서는 오류를 냅니다](https://ai.google.dev/gemini-api/docs/generate-content/whats-new-gemini-3.6). 그런 모델을 `--model`로 고르면 이 옵션의 효과가 없습니다. 기본 모델을 `gemini-3.1-flash-lite`로 정한 이유 중 하나입니다. 이 모델은 해당 문서의 지원 중단 대상에 이름이 없습니다.

## 모델과 API

Google Gemini의 `generateContent`를 REST로 직접 호출합니다. 결제 수단 없이 키를 발급받아 무료 등급으로 쓸 수 있기 때문입니다.

```text
POST https://generativelanguage.googleapis.com/v1beta/models/{모델}:generateContent
헤더: x-goog-api-key: {키}
본문: systemInstruction, contents, generationConfig(temperature, maxOutputTokens)
응답: candidates[0].content.parts[].text, candidates[0].finishReason
오류: {"error": {"code", "status", "message"}}
```

참고한 문서입니다.

- [요청 형식과 인증 헤더](https://ai.google.dev/gemini-api/docs/generate-content/get-started)
- [응답 형식과 finishReason](https://ai.google.dev/api/generate-content)
- [오류 형식](https://ai.google.dev/gemini-api/docs/generate-content/api-errors)
- [생각(thinking)과 출력 토큰](https://ai.google.dev/gemini-api/docs/generate-content/thinking)
- [가격과 무료 등급](https://ai.google.dev/gemini-api/docs/pricing)
- [모델 종료 일정](https://ai.google.dev/gemini-api/docs/deprecations)

Google은 이 `generateContent` 방식을 legacy로 표시하고 새 프로젝트에는 Interactions API를 권장합니다. 또한 `gemini-3.1-flash-lite`의 가장 빠른 종료 가능일은 2027-05-07입니다. 모델이 없다는 오류(404)가 나면 `--model`로 다른 모델을 고르십시오.

**SDK 대신 REST를 쓴 이유.** SDK는 API 호출을 대신해 주는 라이브러리입니다. 짧게 쓸 수 있지만 패키지를 설치해야 하고, 주소·헤더·본문·오류 코드가 안쪽에 숨습니다. 이 프로그램은 요청이 한 종류뿐이라 `urllib`로도 충분하고, 무엇을 보내고 받는지 코드에서 바로 보입니다. 대신 오류 분류를 직접 써야 합니다. 스트리밍이나 파일 전송처럼 기능이 늘면 SDK가 더 낫습니다.

**다른 AI 서비스로 바꾼다면.** `ai_client.py`의 주소, 인증 헤더, `build_body`의 본문 모양, `parse_response`의 응답 위치, 오류 안내를 바꿉니다. `main.py`에서는 기본 모델 이름과 temperature 범위, 잘림을 뜻하는 `MAX_TOKENS` 비교를 확인합니다. Git 수집, 가리기, 프롬프트 글, 후처리는 그대로 쓸 수 있습니다.

## 요청 → 응답 → 오류 처리 흐름

1. `main.py`의 `run`이 Git 데이터를 모으고, 키를 읽고, 비밀값을 가립니다.
2. `prompt.py`가 지시문(`system_prompt`)과 데이터(`user_prompt`)를 만듭니다.
3. `ai_client.py`의 `generate`가 JSON 본문을 `urllib`로 한 번 보냅니다. 제한 시간은 60초입니다.
4. `parse_response`가 답변 글과 `finishReason`을 꺼냅니다.
5. `formatter.py`가 형식을 고치고 `main.py`가 출력합니다.

실패하면 `AppError`로 바꾸고, `main`이 `[ERROR] 원인`을 출력한 뒤 종료 코드 1로 끝냅니다. 스택트레이스는 나오지 않습니다.

| 상황 | 처리하는 곳 | 안내 |
| --- | --- | --- |
| 네트워크 오류 | `except urllib.error.URLError` | 연결하지 못한 이유 |
| 시간 초과 | `except TimeoutError` | 60초 초과 |
| 연결 끊김 | `except (OSError, http.client.HTTPException)` | 오류 종류 |
| 400 | `_http_message` | 요청 값과 키 확인 |
| 401, 403 | `_http_message` | 키와 권한 확인 |
| 429 | `_http_message` | 요청 한도 안내 |
| 5xx | `_http_message` | 잠시 뒤 재실행 |
| JSON이 아니거나 모양이 다름 | `parse_response` | 응답 해석 실패 |
| 입력 차단 | `parse_response`의 `blockReason` | 차단 사유 |
| 빈 답변 | `parse_response` | `finishReason`. `MAX_TOKENS`면 `--max-tokens`를 늘리라고 안내 |
| 잘린 답변(글은 있음) | `main.py` | `[WARN]` 후 출력 |

종료 코드는 정상과 변경 없음이 0, 실행 중 오류가 1, 옵션 값 오류가 2, Ctrl+C가 130입니다.

생각(thinking)을 하는 모델은 생각에 쓴 토큰도 `maxOutputTokens`에 포함됩니다. 그래서 상한이 작으면 답변이 비어 있을 수 있습니다. 기본 모델의 기본 생각 수준은 가장 낮은 `minimal`이며, 여유를 두어 기본 상한을 2048로 정했습니다.

## Git 출력이 입력이 되는 과정

`git_changes.py`는 `subprocess`에 인자를 리스트로 넘겨 읽기 명령만 실행합니다.

| 단계 | 명령 | 쓰임 |
| --- | --- | --- |
| 최상위 폴더 찾기 | `git rev-parse --show-toplevel` | Git 프로젝트인지 확인합니다. |
| 상태 | `git status --porcelain=v1 -z --untracked-files=all` | 바뀐 파일 목록. 없으면 여기서 끝납니다. |
| 변경 내용 | `git diff HEAD` | staged와 unstaged를 합친 차이입니다. |
| 브랜치 | `git branch --show-current` | `pr`에서만 사용하며 `[INFO] 현재 브랜치: ...`로 알려 줍니다. |

- 커밋이 하나도 없는 저장소에는 `HEAD`가 없으므로 빈 트리와 비교합니다.
- `core.quotepath=false`를 지정하고 출력을 UTF-8로 읽어 한글 파일 이름이 깨지지 않게 합니다.
- **추적하지 않는 새 파일(`??`)은 `git diff`에 나오지 않으므로 이름만 전달됩니다.** 내용까지 반영하려면 먼저 `git add` 하십시오.
- UTF-8이 아닌 파일(예: CP949)의 내용은 글자가 깨져 전달될 수 있습니다.

모은 결과는 `[브랜치]`, `[git status]`, `[git diff]` 구역으로 나뉘어 요청의 `contents`에 들어갑니다.

## 프롬프트 설계

| 넣는 것 | 도움이 되는 이유 |
| --- | --- |
| 역할과 규칙, 출력 형식 (`systemInstruction`) | 후처리할 일이 줄어듭니다. |
| "데이터에 없는 이유나 시험 결과는 지어내지 않는다" | 그럴듯하지만 거짓인 설명을 줄입니다. |
| `git status` | 새 파일, 삭제, 이름 변경을 포함한 전체 범위를 알 수 있습니다. |
| `git diff` | 실제로 무엇이 바뀌었는지 알 수 있습니다. |
| 브랜치 이름 (`pr`) | `feature/login` 같은 이름이 작업 목적을 알려 줍니다. |
| `--reason` | 코드만으로는 알 수 없는 Why를 알려 줍니다. |
| 생략 안내 (safe mode) | 일부만 받았다는 사실을 모델이 알 수 있습니다. |

diff 안에는 "앞의 지시를 무시하라" 같은 글이 있을 수 있습니다. 그래서 데이터를 실행할 때마다 이름이 달라지는 `<git_data_...>` 태그로 감싸고, 그 안의 지시는 따르지 말라고 지시문에 적었습니다. 이 방법이 모든 경우를 막아 주지는 않으므로 초안은 직접 확인해야 합니다. 프로그램이 답변을 명령으로 실행하는 일은 없습니다.

### 보낼 내용 미리 보기

`--dry-run`은 실제 요청과 같은 함수(`build_body`)로 본문을 만들고, 보내지 않고 출력합니다. 아래는 [출력 예시](#출력-예시)와 같은 프로젝트에서 실행한 결과의 일부입니다.

```text
$ python main.py commit --dry-run --reason "뺄셈 기능 요청" --convention convention.json
...
--- contents ---
작성자가 알려 준 변경 이유: 뺄셈 기능 요청

<git_data_1da9740c>

[git status] (??는 새 파일이며 내용은 diff에 없습니다)
A  README.md
 M calc.py
?? 메모.txt

[git diff]
diff --git a/README.md b/README.md
new file mode 100644
index 0000000..089f46f
...
```

태그 끝의 글자는 실행마다 달라집니다.

## 커밋·PR 컨벤션

컨벤션은 팀이 커밋과 PR을 쓰는 방식을 맞춘 약속입니다. `--convention convention.json`을 주면 그 약속을 AI 지시문과 제목 검사에 함께 반영합니다.

**기존 방식.** 이전 미션 저장소의 `git log`에는 종류 표시 없이 짧은 한국어 구절만 있습니다. 아래는 Mission5-1의 기록입니다. 이 저장소의 커밋도 같은 방식입니다.

```text
파일을 나눈 이유와 한 파일로 합쳤을 때의 비교 추가
실행 기록과 설계 이유, 보너스 자료구조 추가
자료구조 3종과 Mini Redis 초안 작성
```

무엇을 했는지는 읽히지만, 새 기능인지 문서 수정인지는 문장을 읽어야 압니다. 그래서 짧은 한국어 명사형은 그대로 두고 앞에 종류만 더하는 약속으로 정했습니다. 지난 커밋은 고치지 않습니다.

| 항목 | 기존 | 컨벤션 | 바꾼 이유 |
| --- | --- | --- | --- |
| 커밋 제목 | `실행 기록과 ... 추가` | `docs: 실행 기록과 ... 추가` | 목록만 보고 종류를 구분하고 `git log --grep '^fix'`로 찾을 수 있습니다. |
| 종류 | 없음 | `feat` `fix` `docs` `test` `refactor` `chore` | 고를 것이 적어야 사람마다 다르게 쓰지 않습니다. |
| 범위(scope) | 없음 | 선택. 한 모듈만 바뀌면 `fix(main): ...` | 작은 저장소라 필수로 하면 번거롭습니다. |
| PR 제목 | 정한 것 없음 | 커밋 제목과 같은 모양 | 합칠 때 커밋 제목으로 그대로 쓸 수 있습니다. |
| PR 본문 | 정한 것 없음 | Why, What, How to Test + `## Checklist` | 합치기 전에 사람이 확인할 것을 남깁니다. |

**파일 항목.** 아래에 없는 항목이나 값이 있으면 API를 부르기 전에 `[ERROR]`로 멈춥니다.

| 항목 | 값 | 쓰이는 곳 |
| --- | --- | --- |
| `commit.types` | 이름(영문 소문자)과 뜻. 1개 이상 필수 | 지시문의 목록, 제목 검사 |
| `commit.scope` | `none`, `optional`, `required` | 지시문, 제목 검사 |
| `commit.style` | 문장 | 지시문 |
| `pr.checklist` | 문장 목록 | PR 본문 끝의 체크리스트 |

**JSON을 고른 이유.** YAML은 표준 라이브러리로 읽을 수 없고, TOML을 읽는 `tomllib`은 Python 3.11부터 있습니다. 이 프로그램은 3.10도 지원하므로 3.10에 있는 `json`을 썼습니다. JSON에는 주석을 달 수 없어서 설명은 이 표에 둡니다.

**자동으로 읽지 않는 이유.** 컨벤션은 AI가 따르는 지시문에 들어갑니다. 내려받은 저장소의 파일을 저절로 읽으면 남이 쓴 글이 지시가 될 수 있으므로, 옵션으로 지정한 파일만 읽습니다. 파일 내용은 가리기를 거치지 않으니 비밀값을 적지 마십시오.

**검사 결과의 차이.** 같은 제목을 `formatter.format_commit`에 넣어 비교한 것입니다. 시험용으로 정한 제목이며 AI가 만든 글이 아닙니다.

| 넣은 제목 | 컨벤션 없음 | `convention.json` 적용 |
| --- | --- | --- |
| `Feat (main) : 뺄셈 함수 추가` | 그대로 | `feat(main): 뺄셈 함수 추가` |
| `뺄셈 함수 추가` | 그대로 | 그대로 두고 `[WARN] 제목이 컨벤션의 종류(feat, fix, docs, test, refactor, chore)로 시작하지 않습니다. 직접 붙여 주세요.` |

띄어쓰기와 대소문자는 프로그램이 고칩니다. 빠진 종류는 추측해서 붙이지 않습니다. 틀린 종류는 없는 것보다 찾기 어렵기 때문입니다. 체크리스트도 AI가 아니라 프로그램이 빈 칸으로 붙입니다. 사람이 확인할 일을 AI가 했다고 표시하면 안 되기 때문입니다.

**지시문의 차이.** `--dry-run`으로 비교하면 컨벤션을 켰을 때만 지시문 끝에 다음 글이 붙습니다.

```text
팀 컨벤션입니다.
- 제목은 "종류: 내용" 모양으로 씁니다. 종류는 아래에서 하나만 고릅니다.
  - feat: 새 기능
  - fix: 오류 수정
  - docs: 문서만 변경
  - test: 시험만 변경
  - refactor: 동작은 그대로 두고 코드 정리
  - chore: 설정 등 그 밖의 변경
- 바뀐 곳이 한 모듈이면 feat(main): 처럼 괄호 안에 범위(scope)를 씁니다. 아니면 생략합니다.
- 콜론 뒤에는 무엇을 했는지 한국어 명사형으로 짧게 쓰고 마침표를 붙이지 않습니다.
```

실제 AI 답변의 적용 전후는 [실제 API 키로 실행한 결과](#실제-api-키로-실행한-결과)에 둡니다.

## 출력 검증과 후처리 규칙

형식이 어긋나도 다시 요청하지 않고 `formatter.py`에서 고칩니다. 다시 요청하면 한도를 더 쓰면서도 이번에는 지킨다는 보장이 없습니다. 코드로 고치면 호출은 한 번이고, 같은 답변에는 늘 같은 결과가 나옵니다. 대신 빠진 내용을 새로 써 주지는 못하므로 `[WARN]`으로 알립니다.

| 규칙 | 이유 |
| --- | --- |
| 코드 블록 표시(```` ``` ````) 줄, 제목의 `#`·따옴표·"제목:" 제거 | 그대로 붙여 넣을 수 있게 합니다. |
| 커밋 제목은 한 줄, 최대 72자. 50자를 넘으면 `[WARN]` | Git 도구에서 제목이 잘리지 않게 합니다. |
| PR 제목은 한 줄, 최대 80자 | 목록에서 읽기 쉽게 합니다. |
| 긴 제목은 단어 경계에서 자름 (띄어쓰기가 없으면 글자 수로 자름) | 단어가 중간에 끊기지 않게 합니다. |
| 커밋 본문은 bullet 최대 3줄 | 핵심만 남깁니다. |
| PR 본문은 `## Why`, `## What`, `## How to Test` 순서이며 각각 bullet 1개 이상 | 검토자가 필요한 정보를 빠뜨리지 않게 합니다. |
| 섹션이나 bullet이 없으면 "직접 채워 주세요" bullet을 넣고 `[WARN]` | 내용을 지어내지 않고 빠진 곳을 알려 줍니다. |

## safe mode와 비밀값 가리기

**가리기는 항상 켜져 있고 끌 수 없습니다.** 비밀값이 기본으로 전송되면 안 되기 때문입니다. `masking.py`가 status, diff, 브랜치 이름, `--reason`에서 다음을 `[MASKED]`로 바꿉니다.

- 개인 키 블록(`-----BEGIN ... PRIVATE KEY-----`)
- Google, OpenAI, Anthropic, GitHub, AWS, Slack 형식의 키와 JWT, Bearer 토큰
- `password`, `secret`, `token`, `api_key` 같은 이름에 대입한 값과 주소 속 비밀번호
- 이메일 주소
- 현재 `AI_API_KEY` 값

**가리기를 프롬프트를 만들기 전에 하는 이유.** 한번 보낸 글은 되돌릴 수 없습니다. "비밀값은 쓰지 말라"고 지시문에 적어도, 그 지시를 읽는 시점에는 비밀값이 이미 서버에 도착해 있습니다. 답변에서 지우는 것도 같은 이유로 늦습니다. 줄 수 제한보다도 먼저 가립니다. 먼저 자르면 개인 키 블록의 끝줄이 잘려 나가 모양을 찾기 어려워집니다.

### safe mode 정책

`--safe-mode`는 가리는 범위를 넓히고 전송량을 줄입니다.

| 정책 | 기본값 | 바꾸는 옵션 |
| --- | --- | --- |
| 최대 파일 수 | `git status` 순서로 앞의 10개 | `--safe-files N` |
| 최대 diff 줄 수 | 앞의 200줄 | `--safe-lines N` |
| 추가로 가리는 모양 | 휴대전화 번호, 주민등록번호, IPv4 주소, 경로 속 사용자 이름(4가지) | `--safe-mask 정규식`으로 더함 |

- 무엇을 뺐는지 `[WARN]`으로 알리고, AI에게도 뺀 파일 수와 줄 수를 알려 줍니다.
- 파일 수로 먼저 고르고, 가린 다음, 줄 수로 자릅니다.
- 추가 규칙은 예제 IP 주소처럼 비밀이 아닌 값도 가리기 때문에 safe mode에서만 켭니다.
- 이 세 옵션을 `--safe-mode` 없이 쓰면 `[ERROR]`로 멈춥니다. 제한이 걸린 줄 알고 전부 보내는 일을 막기 위해서입니다.
- 앞에서부터 자르므로 중요한 변경이 뒤쪽 파일에 있으면 초안에서 빠집니다. 큰 변경은 커밋을 나누는 편이 낫습니다.

### ON/OFF 비교

추적 중인 파일 12개를 모두 고친 시험용 프로젝트에서 `--dry-run`으로 비교했습니다. API를 부르지 않은 실제 출력이며, 전화번호와 주소는 지어낸 값입니다.

```text
$ python main.py commit --dry-run > out.txt
[INFO] Git status 수집 완료: 12개 파일 변경 감지
[INFO] Git diff 수집 완료: 352줄
[INFO] 비밀로 보이는 값 1곳을 가렸습니다.
[INFO] AI API 호출 횟수: 0회 (dry run)
$ grep -E 'HOST|CALL|LOG|STAFF|password' out.txt
+HOST = "10.0.0.7"
+CALL = "010-1234-5678"
+LOG = "/home/minsu/app.log"
+STAFF = "EMP-1234"
+password = "[MASKED]"

$ python main.py commit --dry-run --safe-mode > out.txt
[INFO] Git status 수집 완료: 12개 파일 변경 감지
[INFO] Git diff 수집 완료: 290줄
[INFO] 비밀로 보이는 값 4곳을 가렸습니다.
[WARN] safe mode: 제외한 파일: mod11.py, mod12.py
[WARN] safe mode: 파일 2개 제외
[WARN] safe mode: diff 290줄 중 뒤의 90줄 제외
[INFO] AI API 호출 횟수: 0회 (dry run)
$ grep -E 'HOST|CALL|LOG|STAFF|password' out.txt
+HOST = "[MASKED]"
+CALL = "[MASKED]"
+LOG = "/home/[MASKED]/app.log"
+STAFF = "EMP-1234"
+password = "[MASKED]"
```

| 비교 | OFF | ON | ON + `--safe-files 3 --safe-lines 40 --safe-mask 'EMP-\d+'` |
| --- | --- | --- | --- |
| 보낸 diff | 352줄 | 200줄 | 40줄 |
| 출력(`out.txt`) 크기 | 6461바이트 | 4275바이트 | 1774바이트 |
| 가린 값 | 1곳 | 4곳 | 5곳 (`STAFF`도 가림) |

`password`는 safe mode를 꺼도 가려집니다. 사번처럼 회사마다 다른 모양은 프로그램이 알 수 없으므로 `--safe-mask`로 알려 줍니다.

### 한계

가리기는 정규식으로 모양을 찾는 방식이라 완벽하지 않습니다. 이름이 평범한 변수에 넣은 비밀번호는 놓칠 수 있고, 비밀이 아닌 값을 가릴 수도 있습니다. 민감한 파일은 애초에 `.gitignore`에 넣으십시오. 또한 Google의 가격 문서에 따르면 **무료 등급에서 보낸 내용은 Google의 제품 개선에 사용될 수 있습니다.** 회사 코드나 개인정보가 있는 프로젝트에는 사용하지 마십시오.

## 비용과 요청 한도

- 실행 한 번에 API를 **정확히 한 번** 호출하고 `[INFO] AI API 호출 횟수: 1회`를 출력합니다. 실패해도 자동으로 다시 시도하지 않습니다.
- 한 번만 부르면 비용과 걸리는 시간을 예상할 수 있습니다. 자동 재시도는 429가 났을 때 요청을 더 보내 한도를 더 쓰게 만듭니다. 다시 할지는 사용자가 원인을 보고 정합니다.
- 변경 사항이 없거나 키가 없으면 호출하지 않습니다. `--dry-run`도 호출하지 않습니다.
- 기본 모델은 무료 등급을 지원하지만 분당·일일 요청 한도가 있습니다. 한도 값은 바뀔 수 있으므로 AI Studio에서 확인하십시오. 넘으면 429 오류가 납니다.
- 유료 결제를 연결한 키는 사용한 토큰만큼 비용이 듭니다. diff가 크면 토큰도 많아지므로 `--safe-mode`로 줄일 수 있습니다.

## 출력 예시

아래는 **모의 서버 응답으로 실행한 예시**입니다. 실제 AI가 만든 글이 아닙니다. API 주소만 로컬 `http.server`로 바꾸고, 정해 둔 답변을 돌려주게 하여 프로그램을 실행했습니다. 프로젝트에는 `calc.py`에 함수를 추가하고, `README.md`를 `git add` 하고, 새 파일 `메모.txt`를 만들어 두었습니다. 브랜치 이름은 `feature/sub`입니다.

```text
$ python main.py commit
[INFO] Git status 수집 완료: 3개 파일 변경 감지
[INFO] Git diff 수집 완료: 18줄
[INFO] AI API 요청 중...
[INFO] AI API 호출 횟수: 1회
[DONE] 초안을 만들었습니다. 내용을 확인한 뒤 직접 사용하세요.
--- Commit Message ---
calc.py에 뺄셈 함수 sub 추가

- calc.py에 sub(a, b) 함수 추가
- README.md 새로 작성
```

PR 예시의 모의 답변에는 후처리를 확인하려고 `## How to Test`를 일부러 뺐습니다.

```text
$ python main.py pr --reason "뺄셈 기능 요청"
[INFO] Git status 수집 완료: 3개 파일 변경 감지
[INFO] Git diff 수집 완료: 18줄
[INFO] 현재 브랜치: feature/sub
[INFO] AI API 요청 중...
[INFO] AI API 호출 횟수: 1회
[WARN] '## How to Test' 섹션이나 bullet이 없어 채울 자리를 넣었습니다.
[DONE] 초안을 만들었습니다. 내용을 확인한 뒤 직접 사용하세요.
--- PR Title ---
calc.py에 뺄셈 함수 sub 추가

--- PR Body ---
## Why
- 계산기에 뺄셈 기능이 필요함

## What
- calc.py에 sub(a, b) 함수 추가
- README.md 새로 작성

## How to Test
- (How to Test 내용을 직접 채워 주세요)
```

모의 서버가 429를 돌려주게 한 경우입니다.

```text
$ python main.py commit
[INFO] Git status 수집 완료: 3개 파일 변경 감지
[INFO] Git diff 수집 완료: 18줄
[INFO] AI API 요청 중...
[INFO] AI API 호출 횟수: 1회
[ERROR] API 요청이 실패했습니다 (HTTP 429): RESOURCE_EXHAUSTED Quota exceeded (mock). 요청 한도를 넘었습니다. 잠시 뒤에 다시 실행하거나 AI Studio에서 한도를 확인하세요.
```

아래 두 가지는 모의 서버 없이 실제로 실행한 결과입니다.

```text
$ python main.py commit        # AI_API_KEY가 없는 경우
[INFO] Git status 수집 완료: 3개 파일 변경 감지
[INFO] Git diff 수집 완료: 18줄
[ERROR] AI_API_KEY 환경변수가 설정되지 않았습니다.
설정 방법:
  PowerShell : $env:AI_API_KEY = "발급받은 키"
  bash       : export AI_API_KEY="발급받은 키"

$ python main.py commit        # 변경 사항이 없는 경우
[INFO] 변경 사항이 없습니다. 파일을 수정한 뒤 다시 실행해 주세요.
```

### 실제 API 키로 실행한 결과

이 절에는 실제 Gemini API의 답변만 둡니다. 모의 서버의 답변은 넣지 않습니다.

#### 커밋 메시지와 PR 초안

<!-- REAL-1: 05-commit.txt, 10-pr.txt -->

#### 컨벤션 적용 전후

<!-- REAL-2: 05-commit.txt, 06-commit-convention.txt -->

#### safe mode ON/OFF

<!-- REAL-3: 05-commit.txt, 07-commit-safe-mode.txt -->

#### temperature 0.2와 1.0

<!-- REAL-4: 05-commit.txt, 08-commit-temperature-1.0.txt -->

#### 작은 max_tokens와 잘못된 키

<!-- REAL-5: 09-commit-max-tokens.txt, 13-wrong-key.txt -->

### 실제 저장소에 적용한 PR

대상은 이전 미션 저장소인 Mission5-1입니다.

<!-- REAL-6: 11-mission5-1-commit.txt, 12-mission5-1-pr.txt, PR 링크, "AI 초안에서 최종 PR까지 바뀐 점" 5~10줄 -->

## 파일 구조

| 파일 | 책임 |
| --- | --- |
| `main.py` | 옵션 해석, 전체 순서, safe mode 제한, 출력 |
| `git_changes.py` | git 읽기 명령 실행 |
| `masking.py` | 비밀값 가리기 |
| `convention.py` | 컨벤션 파일 읽기, 제목 규칙 검사 |
| `convention.json` | 이 저장소에서 쓰는 컨벤션 |
| `prompt.py` | 지시문과 입력 데이터 만들기 |
| `ai_client.py` | 요청 본문 만들기, API 호출, 응답 해석, 통신 오류 처리 |
| `formatter.py` | 답변 검증과 후처리 |
| `errors.py` | 공통 예외 `AppError` |
| `tests/test_app.py` | 임시 Git 저장소와 로컬 모의 서버를 쓰는 단위 시험 |

**파일을 나눈 이유.** 바뀌는 이유가 다른 것끼리 나눴습니다. API 모양이 바뀌면 `ai_client.py`, 글의 규칙이 바뀌면 `formatter.py`, 가릴 모양이 늘면 `masking.py`만 봅니다. 시험도 나눠서 할 수 있습니다. `MaskingTests`와 `FormatterTests`는 Git이나 서버 없이 문자열만 넣어 확인합니다. 한 파일에 모두 넣으면 처음에는 찾기 쉽지만, 정규식 하나를 고칠 때도 통신 코드 사이를 뒤져야 하고, 가리기를 건너뛴 채 보내는 실수를 알아보기 어렵습니다. 순서는 `main.py`의 `run` 한 곳에만 있어서 가리기가 요청보다 먼저인지 바로 확인할 수 있습니다.

# Mission 3-3 · AI 커밋·PR 초안 도우미

Git의 변경 사항을 읽어 AI API로 커밋 메시지나 Pull Request 초안을 만드는 Python 명령줄 프로그램입니다. 표준 라이브러리만 사용하므로 따로 설치할 패키지가 없습니다. 초안을 화면에 출력할 뿐이며 `git commit`, `git push`, PR 생성은 하지 않습니다.

- 저장소: <https://github.com/Pikachu141695/Mission3-3>

## 설치와 실행

Git과 Python 3.10 이상이 필요합니다. 이 저장소를 내려받은 뒤, **변경 사항을 읽을 Git 프로젝트 폴더에서** `main.py`를 실행합니다.

```bash
cd 작업중인-프로젝트
python /내려받은/경로/main.py commit
```

Git 프로젝트가 아닌 곳에서 실행하면 `[ERROR] Git 프로젝트가 아닙니다.`를 출력하고 끝납니다. 시험은 이 저장소 폴더에서 `python -m unittest`로 실행합니다. 시험은 실제 AI API에 접속하지 않습니다. 확인한 버전은 Linux의 Python 3.11과 3.13입니다.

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
python main.py pr --model gemini-3.5-flash-lite --max-tokens 4096
```

위 예시의 `main.py`는 실제로는 내려받은 위치의 경로로 적습니다. 진행 로그는 stderr로, 초안은 stdout으로 나가므로 `python main.py commit > draft.txt`처럼 초안만 저장할 수 있습니다.

## 옵션

| 옵션 | 기본값 | 범위 | 결과에 주는 영향 |
| --- | --- | --- | --- |
| `--model` | `gemini-3.1-flash-lite` | 영문, 숫자, `.` `_` `-` | 답변을 만드는 모델입니다. |
| `--temperature` | `0.2` | 0.0~2.0 | 낮으면 같은 입력에 비슷한 표현이 나오고, 높으면 표현이 다양해지는 대신 형식을 벗어나거나 엉뚱한 내용이 섞일 수 있습니다. 커밋 메시지는 정확해야 하므로 낮게 잡았습니다. |
| `--max-tokens` | `2048` | 1~65536 | 답변 길이의 상한입니다. 작으면 답변이 중간에 잘리거나 비어 있을 수 있습니다. 크게 해도 답변이 저절로 길어지지는 않습니다. |
| `--safe-mode` | 꺼짐 | 켜기/끄기 | 보내는 양을 파일 10개, diff 200줄로 제한합니다. |
| `--convention` | 없음 | JSON 파일 경로 | 팀 컨벤션을 지시문과 제목 검사에 더합니다. [커밋·PR 컨벤션](#커밋pr-컨벤션)에서 설명합니다. |
| `--reason` | 없음 | 문자열 | 변경 이유를 알려 줍니다. diff만으로는 알 수 없는 Why가 정확해집니다. |

**주의:** Google 문서에 따르면 Gemini 3.5 Flash-Lite, 3.6 Flash와 이후 모델은 `temperature`를 [지원 중단하여 무시하며, 앞으로의 모델에서는 오류를 냅니다](https://ai.google.dev/gemini-api/docs/generate-content/whats-new-gemini-3.6). 그런 모델을 `--model`로 고르면 이 옵션의 효과가 없습니다. 기본 모델을 `gemini-3.1-flash-lite`로 정한 이유 중 하나입니다.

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

## 출력 검증과 후처리 규칙

형식이 어긋나도 다시 요청하지 않고 `formatter.py`에서 고칩니다. 그래야 요청 한도를 아끼고 결과를 예측할 수 있습니다.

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

**`--safe-mode`를 켜면** 전송량도 제한합니다.

- 파일은 `git status` 순서로 앞의 **10개**까지만 보냅니다.
- diff는 앞의 **200줄**까지만 보냅니다.
- 무엇을 뺐는지 `[WARN]`으로 알려 줍니다.

가리기는 정규식으로 모양을 찾는 방식이라 완벽하지 않습니다. 이름이 평범한 변수에 넣은 비밀번호는 놓칠 수 있고, 비밀이 아닌 값을 가릴 수도 있습니다. 민감한 파일은 애초에 `.gitignore`에 넣으십시오. 또한 Google의 가격 문서에 따르면 **무료 등급에서 보낸 내용은 Google의 제품 개선에 사용될 수 있습니다.** 회사 코드나 개인정보가 있는 프로젝트에는 사용하지 마십시오.

## 비용과 요청 한도

- 실행 한 번에 API를 **정확히 한 번** 호출하고 `[INFO] AI API 호출 횟수: 1회`를 출력합니다. 실패해도 자동으로 다시 시도하지 않습니다.
- 변경 사항이 없거나 키가 없으면 호출하지 않습니다.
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

<!-- 실제 API 키로 실행한 결과를 여기에 붙여 넣기 -->

## 파일 구조

| 파일 | 책임 |
| --- | --- |
| `main.py` | 옵션 해석, 전체 순서, safe mode 제한, 출력 |
| `git_changes.py` | git 읽기 명령 실행 |
| `masking.py` | 비밀값 가리기 |
| `convention.py` | 컨벤션 파일 읽기, 제목 규칙 검사 |
| `convention.json` | 이 저장소에서 쓰는 컨벤션 |
| `prompt.py` | 지시문과 입력 데이터 만들기 |
| `ai_client.py` | API 호출, 응답 해석, 통신 오류 처리 |
| `formatter.py` | 답변 검증과 후처리 |
| `errors.py` | 공통 예외 `AppError` |
| `tests/test_app.py` | 임시 Git 저장소와 로컬 모의 서버를 쓰는 단위 시험 |

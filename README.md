# Mission 3-3 · AI 커밋·PR 초안 도우미

Git의 변경 사항을 읽어 AI API로 커밋 메시지나 Pull Request(PR, 변경을 합쳐 달라는 요청) 초안을 만드는 Python 명령줄 프로그램으로, 고친 내용을 글로 적는 수고를 덜어 줍니다. 초안을 화면에 출력할 뿐이며 `git commit`, `git push`, PR 생성은 하지 않습니다.

## 한눈에 보기

| 항목 | 내용 |
| --- | --- |
| 만든 것 | `commit`과 `pr` 명령으로 커밋 메시지와 PR 초안을 만드는 터미널 프로그램 |
| 실제 AI 답변 기록 | 아직 없음. AI의 답이 필요한 결과는 모의 서버(정해 둔 답을 주는 가짜 서버)로만 확인했습니다. |
| 사용 기술 | Python 표준 라이브러리만 사용(설치할 패키지 없음), Google Gemini REST API |
| 필수 요구사항 | 29개 중 22개 충족, 7개 일부 충족. 그중 6개는 실제 AI의 답이 있어야 확인됩니다. |
| 보너스 과제 | 3개 중 main에 완료한 것은 0개. 컨벤션과 safe mode 고도화는 브랜치에만 있고, 실제 저장소 PR 1건은 하지 않았습니다. |
| 자동 시험 | 21개 모두 통과 (Ubuntu 24.04, Python 3.10부터 3.13까지) |
| 저장소 | <https://github.com/Pikachu141695/Mission3-3> |

## 둘러보는 순서

위에서부터 차례로 보면 결과의 모양, 입력, AI에게 보내는 글, 안전 장치의 순서로 이어집니다.

| # | 볼 것 | 핵심 |
| --- | --- | --- |
| 1 | [출력 예시](#출력-예시) | 커밋 메시지와 PR 초안의 모양을 봅니다. 지금 글은 모의 서버의 정해 둔 답이며 실제 AI의 글이 아닙니다. |
| 2 | [Git 출력이 입력이 되는 과정](#git-출력이-입력이-되는-과정) | `git status`와 `git diff`(바뀐 줄 비교)를 읽어 AI에게 보낼 글로 만듭니다. 저장소는 바꾸지 않습니다. |
| 3 | [프롬프트 설계](#프롬프트-설계) | 프롬프트는 AI에게 보내는 글입니다. 양식을 정해 주고, 데이터에 없는 내용은 지어내지 말라고 적습니다. |
| 4 | [요청과 오류 처리](#요청--응답--오류-처리-흐름) | 실행 한 번에 API를 한 번만 부르고, 실패하면 원인을 알려 주고 끝납니다. |
| 5 | [후처리 규칙](#출력-검증과-후처리-규칙) | AI가 길이를 넘기거나 섹션을 빠뜨리면 코드가 자르거나 채웁니다. 그래서 다시 요청하지 않습니다. |
| 6 | [비밀값 가리기](#safe-mode와-비밀값-가리기) | 보내기 전에 비밀번호 같은 값을 가립니다. 한번 보낸 글은 되돌릴 수 없기 때문입니다. |
| 7 | [실제로 확인한 실패](#틀린-키로-실제-서버에-보낸-결과) | 틀린 키와 끊긴 네트워크에서 나온 실제 출력입니다. 정상 답변을 받은 기록은 아직 없습니다. |

### 짧은 시연

저장소를 새로 받은 폴더에서 명령 6개를 차례로 입력합니다(`git clone https://github.com/Pikachu141695/Mission3-3` 뒤 `cd Mission3-3`). API 키 없이 됩니다. AI의 답까지 보려면 키가 필요합니다. `$`로 시작하는 줄이 입력이고 나머지는 2026-12-24에 Ubuntu 24.04, Python 3.13.18에서 나온 출력입니다.

```text
$ python3 main.py commit
[INFO] 변경 사항이 없습니다. 파일을 수정한 뒤 다시 실행해 주세요.
$ python3 main.py commit --help
usage: main.py commit [-h] [--model MODEL] [--temperature TEMPERATURE] [--max-tokens MAX_TOKENS]
                      [--safe-mode] [--reason REASON]

options:
  -h, --help            show this help message and exit
  --model MODEL         모델 이름 (기본 gemini-3.1-flash-lite)
  --temperature TEMPERATURE
                        0.0~2.0, 낮을수록 일정한 결과 (기본 0.2)
  --max-tokens MAX_TOKENS
                        답변의 최대 토큰 수 (기본 2048)
  --safe-mode           파일 10개, diff 200줄까지만 전송
  --reason REASON       변경 이유 (Why를 쓰는 근거)
$ git init -q ../demo33 && cd ../demo33 && echo "total = 1 + 2" > calc.py && git add calc.py
$ AI_API_KEY= python3 ../Mission3-3/main.py commit
[INFO] Git status 수집 완료: 1개 파일 변경 감지
[INFO] Git diff 수집 완료: 7줄
[ERROR] AI_API_KEY 환경변수가 설정되지 않았습니다.
설정 방법:
  PowerShell : $env:AI_API_KEY = "발급받은 키"
  bash       : export AI_API_KEY="발급받은 키"
$ cd .. && python3 Mission3-3/main.py commit
[ERROR] Git 프로젝트가 아닙니다. Git 프로젝트 폴더에서 실행해 주세요.
$ cd Mission3-3 && python3 -m unittest
.....................
----------------------------------------------------------------------
Ran 21 tests in 8.730s

OK
```

- 1번: 받은 직후라 바뀐 것이 없어 바로 끝납니다.
- 2번: 모델, temperature, 최대 토큰 수를 바꾸는 옵션과 기본값이 나옵니다.
- 3번: 연습용 프로젝트 `demo33`을 저장소 옆에 만들고 파일 하나를 `git add`합니다. 끝난 뒤 지워도 됩니다.
- 4번: `AI_API_KEY=`는 이번 한 번만 키를 비운다는 뜻입니다. 변경을 모은 다음 키가 없어 멈춥니다.
- 5번: 저장소를 받은 바깥 폴더는 Git 프로젝트가 아니라서 거절합니다.
- 6번: 자동 시험 21개를 돌립니다.

위 명령은 bash 문법이라 Windows에서는 PowerShell이 아니라 Git Bash에서 입력합니다. Git Bash에서는 확인하지 않았습니다. 그 환경에서는 `python3` 대신 `python`을 쓰고, 한글이 깨지면 `export PYTHONUTF8=1`을 먼저 입력해 봅니다.

## 요구사항 달성표

과제에 적힌 요구사항을 옮기고, 실제 결과와 확인할 곳을 붙였습니다. 실제 AI의 답이 있어야 확인할 수 있는 항목은 △입니다. O는 충족, △는 일부 충족, X는 하지 않은 것입니다.

### 최종 결과물

| 요구사항 | 달성 | 실제 결과 | 확인할 곳 |
| --- | --- | --- | --- |
| AI API 연동: 한 번의 실행으로 수집, API 호출, 요약·커밋·PR 출력 | △ | 요약은 커밋 본문과 PR의 What에 담음. 모의 서버로만 확인, 실제 API의 답변 기록은 아직 없음 | [모의 실행](#출력-예시), [흐름](#요청--응답--오류-처리-흐름), [코드](main.py#L91-L163) |
| GitHub 리포지토리에 push, 소스 코드와 파일 구조 확인 | O | `e47d2e4`에 Python 파일 7개와 `tests/` | [저장소](https://github.com/Pikachu141695/Mission3-3), [파일 구조](#파일-구조) |
| 커밋 히스토리와 브랜치 작업 흐름 확인 | △ | 커밋 기록이 보이고, 기능 브랜치 3개를 나눠 올림. PR과 병합은 아직 없음 | [기록](#저장소-상태), [브랜치](https://github.com/Pikachu141695/Mission3-3/branches) |

### Git 변경 사항 수집

| 요구사항 | 달성 | 실제 결과 | 확인할 곳 |
| --- | --- | --- | --- |
| Git이 초기화된 프로젝트 루트에서 실행 | O | `[ERROR] Git 프로젝트가 아닙니다. Git 프로젝트 폴더에서 실행해 주세요.` | [시연](#짧은-시연), [코드](git_changes.py#L37-L45) |
| `git status`로 바뀐 파일 목록, `git diff`로 변경 내용 수집 | O | `Git status 수집 완료: 3개 파일 변경 감지`, `Git diff 수집 완료: 18줄` | [기록](#틀린-키로-실제-서버에-보낸-결과), [코드](git_changes.py#L48-L76) |
| 변경 사항이 없으면 안내하고 종료 | O | `[INFO] 변경 사항이 없습니다. 파일을 수정한 뒤 다시 실행해 주세요.` | [시연](#짧은-시연), [코드](main.py#L95-L98) |

### AI API 연동

| 요구사항 | 달성 | 실제 결과 | 확인할 곳 |
| --- | --- | --- | --- |
| API Key는 환경변수로만 관리, 코드에 하드코딩하지 않음 | O | `AI_API_KEY 환경변수가 설정되지 않았습니다.`, 전체 기록의 키 모양 0건 | [시연](#짧은-시연), [검색](#저장소-상태), [코드](main.py#L80-L88) |
| 실행하면 AI API를 부르고 생성된 글을 터미널에 출력 | △ | 모의 서버로 확인, 실제 API의 답변 기록은 아직 없음 | [모의 실행](#출력-예시), [코드](ai_client.py#L24-L52) |
| API 호출 실패 시 원인 출력: 인증 실패 | O | `(HTTP 400): INVALID_ARGUMENT API key not valid.` | [기록](#틀린-키로-실제-서버에-보낸-결과), [코드](ai_client.py#L55-L64) |
| API 호출 실패 시 원인 출력: 네트워크 오류 | O | `(네트워크 오류): [Errno -3] Temporary failure in name resolution` | [기록](#네트워크를-끊고-실행한-결과), [코드](ai_client.py#L41-L51) |
| 모델, temperature, max_tokens를 CLI 옵션으로 변경, 기본값 있음 | O | `--model`, `--temperature`(기본 0.2), `--max-tokens`(기본 2048) | [시연](#짧은-시연), [옵션](#옵션), [코드](main.py#L64-L68) |

### 커밋 메시지 자동 생성

| 요구사항 | 달성 | 실제 결과 | 확인할 곳 |
| --- | --- | --- | --- |
| `commit` 명령으로 변경 요약에 기반한 커밋 메시지를 생성해 출력 | △ | 모의 답 `calc.py에 뺄셈 함수 sub 추가`. 실제 API의 답변 기록은 아직 없음 | [모의 실행](#출력-예시), [코드](main.py#L137-L155) |
| 커밋 제목 1줄 필수 | O | 답의 첫 줄을 제목으로 씀. 비면 `변경 사항 반영`을 넣고 `[WARN]` | [코드](formatter.py#L44-L48), [시험](tests/test_app.py#L158-L162) |
| 본문(선택): 바뀐 파일 1~3개 언급 또는 핵심 변경 불릿 | △ | 본문 줄을 `- ` 불릿으로 맞춰 3줄까지 남김. 내용은 실제 답변으로 확인 필요 | [규칙](#출력-검증과-후처리-규칙), [코드](formatter.py#L55-L67) |

### Pull Request 제목과 본문

| 요구사항 | 달성 | 실제 결과 | 확인할 곳 |
| --- | --- | --- | --- |
| `pr` 명령으로 PR 제목과 본문 초안 생성 | △ | 모의 서버로 확인, 실제 API의 답변 기록은 아직 없음 | [모의 실행](#출력-예시), [코드](main.py#L156-L163) |
| 본문에 Why, What, How to Test 헤더와 각 섹션 불릿 1개 이상 | O | 섹션이 없는 글에도 세 제목과 `- (Why 내용을 직접 채워 주세요)`를 넣음 | [기록](#길이와-형식-규칙-확인), [코드](formatter.py#L98-L107), [시험](tests/test_app.py#L319-L325) |
| PR 제목 1줄, 본문과 함께 터미널에서 확인 | O | `--- PR Title ---` 아래 제목 1줄, 이어서 `--- PR Body ---` | [모의 실행](#출력-예시), [코드](formatter.py#L76-L84) |

### 출력 형식 검증과 다듬기

| 요구사항 | 달성 | 실제 결과 | 확인할 곳 |
| --- | --- | --- | --- |
| 길이·형식 규칙 적용: 검증 후 재생성 또는 후처리 중 택1 | O | 후처리를 선택. 다시 요청하지 않고 코드로 고침 | [규칙](#출력-검증과-후처리-규칙), [코드](formatter.py#L41-L108) |
| 커밋 제목 50자 권장, 최대 72자. PR 제목 최대 80자 | O | `커밋 제목이 72자를 넘어 줄였습니다.` | [기록](#길이와-형식-규칙-확인), [코드](formatter.py#L32-L53), [시험](tests/test_app.py#L308-L317) |
| 구분선·헤더로 구획을 나눠 출력, 복사해서 적용 가능 | O | `--- Commit Message ---`. 진행 로그와 섞이지 않아 초안만 파일로 저장 가능 | [설명](#명령-예시), [시험](tests/test_app.py#L158-L171) |

### 문서 (README)

| 요구사항 | 달성 | 실제 결과 | 확인할 곳 |
| --- | --- | --- | --- |
| 설치·실행 방법, 환경변수(API Key) 설정, 커밋/PR 명령 예시 | O | 세 가지 모두 아래 절에 있음 | [설치](#설치와-실행), [키 설정](#api-키-설정), [명령](#명령-예시) |
| 출력 예시(커밋 메시지, PR 본문) | △ | 모의 서버의 답으로 만든 예시. 실제 AI의 답으로 만든 예시는 아직 없음 | [예시](#출력-예시) |
| 민감정보 대응 안내, 비용·요청 한도 안내 중 1개 이상 | O | 두 가지 모두 있음 | [민감정보](#safe-mode와-비밀값-가리기), [비용](#비용과-요청-한도) |

### 개발 환경과 제약 사항

| 요구사항 | 달성 | 실제 결과 | 확인할 곳 |
| --- | --- | --- | --- |
| Python 3.10 이상, 웹 화면 없는 터미널 프로그램 | O | Python 3.10, 3.11, 3.12, 3.13에서 `Ran 21 tests`, 모두 통과 | [기록](#자동-시험), [실행](#설치와-실행) |
| 1회 실행에 요청 1~2회 이내, `commit`·`pr` 각 1회 호출과 횟수 로그 | O | `[INFO] AI API 호출 횟수: 1회` | [기록](#틀린-키로-실제-서버에-보낸-결과), [코드](main.py#L137-L146), [시험](tests/test_app.py#L158-L171) |
| Git 수집은 `git status`, `git diff` 범위 | O | 변경 내용은 두 명령으로만 수집. 그 밖은 폴더, 비교 기준, 브랜치를 확인하는 읽기 명령 | [검색](#저장소-상태), [코드](git_changes.py#L37-L90) |
| 초안 출력까지만. `git push`, GitHub PR 생성 자동화 없음 | O | 쓰기 git 명령 없음. 실행 뒤 커밋 수가 그대로인지 시험 | [검색](#저장소-상태), [시험](tests/test_app.py#L158-L171) |
| 민감정보를 프롬프트에 넣지 않게 함: (A) 마스킹 또는 (B) 일부만 전송 | O | (A)는 항상, (B)는 `--safe-mode`. `password = "[MASKED]"`, `diff 290줄 중 뒤의 90줄 제외` | [가리기](#비밀값-가리기-확인), [safe mode](#safe-mode-실행), [코드](main.py#L109-L135) |
| 생성 문구는 최종 정답이 아니며 사용자가 검토 후 적용 | O | `초안을 만들었습니다. 내용을 확인한 뒤 직접 사용하세요.` | [모의 실행](#출력-예시), [코드](main.py#L161) |

### 보너스 과제

| 요구사항 | 달성 | 실제 결과 | 확인할 곳 |
| --- | --- | --- | --- |
| 실제 저장소에 PR 1건, PR 링크와 'AI 초안에서 최종 PR까지' 변경 요약 | X | 아직 하지 않음. 실제 API 키로 초안을 만들어야 함 | |
| 팀 컨벤션(커밋·PR 쓰는 약속)을 정하고 도구에 반영 | △ | 브랜치에 있음, main에는 아직 합치지 않음. `--convention` 옵션 | [코드](https://github.com/Pikachu141695/Mission3-3/blob/feature/safe-mode-policy/convention.py), [설명](https://github.com/Pikachu141695/Mission3-3/blob/feature/safe-mode-policy/README.md#커밋pr-컨벤션) |
| 컨벤션 적용 전/후 생성 결과 비교 1회 | X | 실제 AI의 답이 필요해 아직 없음. 지시문과 제목 검사의 차이만 확인 | [설명](https://github.com/Pikachu141695/Mission3-3/blob/feature/safe-mode-policy/README.md#커밋pr-컨벤션) |
| safe mode 고도화: 마스킹 규칙 확장 또는 파일·줄 제한 조정 | △ | 브랜치에 있음, main에는 아직 합치지 않음. `--safe-files`, `--safe-lines`, `--safe-mask` | [코드](https://github.com/Pikachu141695/Mission3-3/blob/feature/safe-mode-policy/masking.py), [정책](https://github.com/Pikachu141695/Mission3-3/blob/feature/safe-mode-policy/README.md#safe-mode-정책) |
| safe mode 정책(숫자 기준)과 ON/OFF 결과 비교 | △ | 브랜치에서 API 호출 없이 비교: OFF `352줄`, ON은 200줄. main에는 없음 | [비교](https://github.com/Pikachu141695/Mission3-3/blob/feature/safe-mode-policy/README.md#onoff-비교) |

## 과제 목표별 설명

| 과제 목표 | 한 문장 답 | 자세히 |
| --- | --- | --- |
| AI API를 REST 방식으로 연동하는 요청, 응답 처리, 예외 대응 흐름 | 모델 주소로 JSON을 담은 HTTP 요청을 보내고, 응답에서 글을 꺼내며, 실패하면 원인을 알려 줍니다. | [흐름](#요청--응답--오류-처리-흐름), [API](#모델과-api) |
| temperature, max_tokens가 결과 품질에 주는 영향 | temperature는 표현의 다양함을, max_tokens는 답이 잘리는지를 정합니다. 정확한 글이 필요해 0.2로 낮췄습니다. | [옵션](#옵션) |
| `git status`, `git diff` 결과를 입력으로 연결하는 자동화 흐름 | Python이 git을 실행해 출력을 글로 받고, 비밀값을 가린 뒤 요청에 넣는 일을 한 번에 합니다. | [Git 출력](#git-출력이-입력이-되는-과정) |
| 양식과 변경 맥락을 담아 프롬프트를 구성하는 원리 | AI는 받은 글만 보므로 역할, 규칙, 양식, 바뀐 내용을 모두 주고 지시와 데이터를 나눠 담습니다. | [프롬프트](#프롬프트-설계) |
| 생성된 글을 규칙에 맞게 검증하고 다듬는 이유와 방법 | 지시는 보장이 아니어서 길이와 섹션은 코드가 고치고, 내용이 사실인지는 사람이 확인합니다. | [규칙](#출력-검증과-후처리-규칙) |

## 자주 묻는 질문

### 실행하면 커밋이나 PR까지 자동으로 되나요?

아니요. 초안을 화면에 출력하고 끝납니다. 프로그램이 실행하는 git 명령은 읽기 명령뿐이라 저장소는 바뀌지 않고, 초안을 쓸지는 사람이 읽고 정합니다. ([확인](#저장소-상태), [코드](git_changes.py#L37-L90))

### Google에는 무엇을 보내고 무엇을 가리나요?

지시문과 함께 바뀐 파일 목록, diff, `--reason`, `pr`에서는 브랜치 이름을 보내며, 새 파일은 `git add` 전이면 이름만 갑니다. API 키는 본문이 아닌 인증 헤더에 넣고, 키·토큰·비밀번호·이메일처럼 보이는 값은 `[MASKED]`로 바꿉니다. 모양으로 찾는 방식이라 모두 걸러지지는 않으며, 무료 등급에서 보낸 내용은 Google의 제품 개선에 쓰일 수 있습니다. ([설명](#safe-mode와-비밀값-가리기))

### diff가 아주 크면 어떻게 되나요?

기본 상태에서는 전부 보내므로 토큰(글자 조각)과 비용이 늘고 요청 한도에 가까워집니다. `--safe-mode`를 켜면 앞의 파일 10개, diff 200줄까지만 보내고 무엇을 뺐는지 `[WARN]`으로 알려 줍니다. 뒤쪽의 중요한 변경이 빠질 수 있으니 큰 변경은 커밋을 나누는 편이 낫습니다. ([기록](#safe-mode-실행), [코드](main.py#L123-L135))

### 커밋 제목은 왜 72자에서 자르나요?

과제의 커밋 제목 규칙이 최대 72자이고, 긴 제목은 커밋 목록에서 읽기 어렵기 때문입니다. 50자를 넘으면 `[WARN]`만 띄우고, 72자를 넘으면 띄어쓰기 자리에서(띄어쓰기가 없으면 글자 수로) 자릅니다. 잘린 제목은 말이 끊길 수 있으니 읽고 고쳐야 합니다. ([코드](formatter.py#L32-L53), [기록](#길이와-형식-규칙-확인))

### 429 오류(요청 한도 초과)가 나면 어떻게 되나요?

`요청 한도를 넘었습니다. 잠시 뒤에 다시 실행하거나 AI Studio에서 한도를 확인하세요.`라는 안내를 붙여 원인을 출력하고 끝납니다. 자동으로 다시 시도하지 않는데, 재시도가 한도를 더 쓰게 만들 수 있기 때문입니다. 이 처리는 모의 서버와 시험으로 확인했고 실제 429를 받은 기록은 없습니다. ([예시](#출력-예시), [코드](ai_client.py#L14-L21))

### AI가 없는 내용을 지어내면 어떻게 알 수 있나요?

프로그램은 알 수 없어서, 사용자가 초안을 `git diff`와 비교해야 합니다. 지시문에 주어진 데이터에 있는 내용만 쓰라고 적어 줄이려 할 뿐이고, 코드가 확인하는 것은 길이와 섹션 같은 형식입니다. 형식 검사도 `## Why (변경 배경)`처럼 제목에 말이 덧붙으면 섹션으로 알아보지 못합니다. ([프롬프트](#프롬프트-설계), [기록](#길이와-형식-규칙-확인))

### 실제 AI로도 확인했나요?

아직 아닙니다. 실제 Google 서버에는 틀린 키로 한 번 보내 거절 응답(HTTP 400)을 받은 것까지 확인했습니다. 정상 답변을 받는 흐름은 모의 서버의 정해 둔 답으로만 확인했고, 커밋 메시지와 PR 초안의 품질은 확인하지 못했습니다. ([기록](#틀린-키로-실제-서버에-보낸-결과))

## 설치와 실행

Git과 Python 3.10 이상이 필요합니다. 이 저장소를 내려받은 뒤, **변경 사항을 읽을 Git 프로젝트 폴더에서** `main.py`를 실행합니다.

```bash
cd 작업중인-프로젝트
python /내려받은/경로/main.py commit
```

Git 프로젝트가 아닌 곳에서 실행하면 `[ERROR] Git 프로젝트가 아닙니다.`를 출력하고 끝납니다. 시험은 이 저장소 폴더에서 `python -m unittest`로 실행합니다. 시험은 실제 AI API에 접속하지 않습니다. 확인한 버전은 Linux의 Python 3.10, 3.11, 3.12, 3.13이며 결과는 [자동 시험](#자동-시험)에 있습니다.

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
| 브랜치 | `git branch --show-current` | `pr`에서만 사용합니다. |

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

아래는 **모의 서버 응답으로 실행한 예시**입니다. 실제 AI가 만든 글이 아닙니다. API 주소만 로컬 `http.server`로 바꾸고, 정해 둔 답변을 돌려주게 하여 프로그램을 실행했습니다. 프로젝트에는 `calc.py`에 함수를 추가하고, `README.md`를 `git add` 하고, 새 파일 `메모.txt`를 만들어 두었습니다.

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

실제 AI가 답한 기록은 아직 없습니다. 아래 두 기록은 정상 답변이 아니라, 유효한 키 없이 확인할 수 있는 실패 상황을 실제로 실행한 것입니다.

### 틀린 키로 실제 서버에 보낸 결과

2026-12-24에 Ubuntu 24.04, Python 3.13.18, git 2.43.0에서 실행했습니다. 연습 프로젝트는 위 모의 예시와 같은 구성입니다(`calc.py` 수정, `README.md` 추가, 새 파일 `메모.txt`). `wrong-key`는 지어낸 값이며, Google 서버에 한 번 보내 거절당했습니다.

```text
$ date
Thu Dec 24 06:20:42 KST 2026
$ python3 --version && git --version
Python 3.13.18
git version 2.43.0
$ git status --short
A  README.md
 M calc.py
?? 메모.txt
$ AI_API_KEY=wrong-key python3 ../Mission3-3/main.py commit
[INFO] Git status 수집 완료: 3개 파일 변경 감지
[INFO] Git diff 수집 완료: 18줄
[INFO] AI API 요청 중...
[INFO] AI API 호출 횟수: 1회
[ERROR] API 요청이 실패했습니다 (HTTP 400): INVALID_ARGUMENT API key not valid. Please pass a valid API key. 요청 값이나 API 키가 올바른지 확인하세요.
$ echo $?
1
```

### 네트워크를 끊고 실행한 결과

같은 프로젝트를 네트워크가 없는 컨테이너에서 같은 명령으로 실행했습니다. `m33-nonet:tmp`는 이 기록을 만들 때만 쓴 임시 이미지로, Ubuntu 24.04에 python3와 git을 설치한 것입니다. 호출 횟수 1회는 한 번 시도했다는 뜻이며 서버에는 닿지 않았습니다.

```text
$ date
Thu Dec 24 06:20:50 KST 2026
$ docker run --rm --network none m33-nonet:tmp sh -c '. /etc/os-release; echo "$PRETTY_NAME"; python3 --version; git --version'
Ubuntu 24.04.5 LTS
Python 3.12.3
git version 2.43.0
$ docker run --rm --network none -e AI_API_KEY=wrong-key -v "$PWD":/work:ro -w /work/demo m33-nonet:tmp python3 ../Mission3-3/main.py commit
[INFO] Git status 수집 완료: 3개 파일 변경 감지
[INFO] Git diff 수집 완료: 18줄
[INFO] AI API 요청 중...
[INFO] AI API 호출 횟수: 1회
[ERROR] API 서버에 연결하지 못했습니다(네트워크 오류): [Errno -3] Temporary failure in name resolution
$ echo $?
1
```

## 확인 기록

2026-12-24에 Ubuntu 24.04에서 `main`(커밋 `e47d2e4`)을 확인한 기록입니다. 여기 있는 명령에서는 실제 AI API에 요청이 닿지 않습니다.

### 저장소 상태

2026-12-26에 커밋 작성자 표시를 바꾸면서 커밋 번호가 달라졌습니다. 내용은 그대로이고, 아래 기록에는 실행할 때의 번호가 남아 있습니다. `7666d70`은 `e47d2e4`, `9c98377`은 `d62d356`, `38e0dff`는 `62051f2`, `ccdbd93`은 `dbf2781`이 되었습니다.

프로그램 코드가 든 `main`의 커밋 `e47d2e4` 위에 기능 브랜치 3개가 차례로 쌓여 있습니다. 아직 합치지 않았고 PR도 만들지 않았습니다. `main`에서 그 뒤에 더한 커밋은 이 문서만 고친 것이라 아래 기록에는 나오지 않습니다. 전체 기록에서 Google 키 모양의 글자는 0건입니다. 마지막 명령은 프로그램이 git을 실행하는 줄을 모두 찾은 것이며, 모두 읽기 명령입니다.

```text
$ git log --oneline --graph --all
* ccdbd93 (origin/feature/safe-mode-policy) safe mode 제한을 옵션으로 바꾸고 보낼 내용 미리 보기 추가
* 38e0dff (origin/feature/convention) 컨벤션 파일로 커밋 제목 규칙과 PR 체크리스트 바꾸기
* 9c98377 (origin/feature/branch-log) PR 초안을 만들 때 현재 브랜치를 로그로 보여 주기
* 7666d70 (HEAD -> main, origin/main, origin/HEAD) AI 커밋과 PR 초안 도우미 만들기
$ git log -p --all | grep -cE 'AIza[0-9A-Za-z_-]{30,}'
0
$ grep -nE 'run_git\(|args = \[' git_changes.py
20:def run_git(args: list[str], cwd: Path) -> str:
40:        output = run_git(["rev-parse", "--show-toplevel"], cwd)
51:    output = run_git(["status", "--porcelain=v1", "-z", "--untracked-files=all"], root)
69:    args = ["diff", "--no-color", "--no-ext-diff", "--no-textconv", base_revision(root), "--"]
76:    return run_git(args, root)
82:        run_git(["rev-parse", "--verify", "--quiet", "HEAD"], root)
85:        return run_git(["hash-object", "-t", "tree", "--stdin"], root).strip()
90:    return run_git(["branch", "--show-current"], root).strip() or "(detached HEAD)"
```

### 비밀값 가리기 확인

지어낸 비밀번호와 예시 이메일을 가리기 함수에 넣은 결과입니다.

```text
$ python3 -c 'import masking; print(masking.mask("password = \"hunter2\"\nmail me@example.com")[0])'
password = "[MASKED]"
mail [MASKED]
```

### safe mode 실행

파일 12개를 고친 연습 프로젝트를 네트워크 없는 컨테이너(위와 같은 이미지, Python 3.12.3)에서 `--safe-mode`로 실행했습니다. 첫 파일에는 지어낸 비밀번호가 들어 있습니다. 파일 2개를 빼고, 1곳을 가리고, 90줄을 잘라 낸 뒤 요청을 시도하지만 네트워크가 없어 밖으로 나간 것은 없습니다.

```text
$ date
Thu Dec 24 06:20:51 KST 2026
$ git -C many status --short | wc -l
12
$ git -C many diff HEAD | wc -l
352
$ docker run --rm --network none -e AI_API_KEY=wrong-key -v "$PWD":/work:ro -w /work/many m33-nonet:tmp python3 ../Mission3-3/main.py commit --safe-mode
[INFO] Git status 수집 완료: 12개 파일 변경 감지
[INFO] Git diff 수집 완료: 290줄
[INFO] 비밀로 보이는 값 1곳을 가렸습니다.
[WARN] safe mode: 제외한 파일: mod11.py, mod12.py
[WARN] safe mode: 파일 2개 제외
[WARN] safe mode: diff 290줄 중 뒤의 90줄 제외
[INFO] AI API 요청 중...
[INFO] AI API 호출 횟수: 1회
[ERROR] API 서버에 연결하지 못했습니다(네트워크 오류): [Errno -3] Temporary failure in name resolution
```

### 길이와 형식 규칙 확인

AI의 답 대신 시험용 글을 후처리 함수에 넣었습니다. 긴 제목은 커밋 72자, PR 78자로 띄어쓰기 자리에서 잘리고, 섹션이 하나도 없는 글에도 세 섹션이 생깁니다. 마지막 실행에서 보듯 `## Why (변경 배경)`처럼 쓰면 섹션으로 알아보지 못해, 그 내용은 위에 남고 빈 Why가 새로 생깁니다.

```text
$ python3 -c 'import formatter; title, warnings = formatter.format_commit("뺄셈 함수를 추가하고 설명을 고침 " * 6); print(len(title), title); print(warnings)'
72 뺄셈 함수를 추가하고 설명을 고침 뺄셈 함수를 추가하고 설명을 고침 뺄셈 함수를 추가하고 설명을 고침 뺄셈 함수를 추가하고 설명을
['커밋 제목이 72자를 넘어 줄였습니다.', '커밋 제목이 72자입니다. 50자 이내를 권장합니다.']
$ python3 -c 'import formatter; title, body, warnings = formatter.format_pr("뺄셈 함수를 추가하고 설명을 고침 " * 6); print(len(title), title); print(body)'
78 뺄셈 함수를 추가하고 설명을 고침 뺄셈 함수를 추가하고 설명을 고침 뺄셈 함수를 추가하고 설명을 고침 뺄셈 함수를 추가하고 설명을 고침 뺄셈
## Why
- (Why 내용을 직접 채워 주세요)

## What
- (What 내용을 직접 채워 주세요)

## How to Test
- (How to Test 내용을 직접 채워 주세요)
$ python3 -c 'import formatter; print(formatter.format_pr("제목\n\n## Why (변경 배경)\n- 이유\n## What\n- 내용")[1])'
## Why (변경 배경)
- 이유

## Why
- (Why 내용을 직접 채워 주세요)

## What
- 내용

## How to Test
- (How to Test 내용을 직접 채워 주세요)
```

범위를 벗어난 옵션 값은 API를 부르기 전에 거절합니다.

```text
$ python3 main.py commit --max-tokens 0
usage: main.py commit [-h] [--model MODEL] [--temperature TEMPERATURE] [--max-tokens MAX_TOKENS] [--safe-mode] [--reason REASON]
main.py commit: error: argument --max-tokens: 1에서 65536 사이의 정수여야 합니다.
$ python3 main.py commit --temperature 3
usage: main.py commit [-h] [--model MODEL] [--temperature TEMPERATURE] [--max-tokens MAX_TOKENS] [--safe-mode] [--reason REASON]
main.py commit: error: argument --temperature: 0.0에서 2.0 사이의 숫자여야 합니다.
```

### 자동 시험

`main`을 새로 받아 Python 네 버전에서 돌렸습니다. 시험은 실제 AI API에 접속하지 않고 로컬 모의 서버를 씁니다.

```text
$ python3.10 --version && python3.10 -m unittest
Python 3.10.20
.....................
----------------------------------------------------------------------
Ran 21 tests in 8.685s

OK
$ python3.11 --version && python3.11 -m unittest
Python 3.11.18
.....................
----------------------------------------------------------------------
Ran 21 tests in 8.158s

OK
$ python3.12 --version && python3.12 -m unittest
Python 3.12.3
.....................
----------------------------------------------------------------------
Ran 21 tests in 7.645s

OK
$ python3.13 --version && python3.13 -m unittest
Python 3.13.18
.....................
----------------------------------------------------------------------
Ran 21 tests in 8.156s

OK
```

시험 이름별 결과입니다.

```text
$ python3.13 -m unittest -v
test_api_failures (tests.test_app.CliTests.test_api_failures) ... ok
test_bad_key_characters_are_not_printed (tests.test_app.CliTests.test_bad_key_characters_are_not_printed) ... ok
test_commit_uses_one_call_and_never_commits (tests.test_app.CliTests.test_commit_uses_one_call_and_never_commits) ... ok
test_masking_is_always_on (tests.test_app.CliTests.test_masking_is_always_on) ... ok
test_missing_key (tests.test_app.CliTests.test_missing_key) ... ok
test_network_and_timeout (tests.test_app.CliTests.test_network_and_timeout) ... ok
test_no_changes (tests.test_app.CliTests.test_no_changes) ... ok
test_option_ranges (tests.test_app.CliTests.test_option_ranges) ... ok
test_pr_sends_branch_and_prints_sections (tests.test_app.CliTests.test_pr_sends_branch_and_prints_sections) ... ok
test_safe_mode_limits (tests.test_app.CliTests.test_safe_mode_limits) ... ok
test_truncated_answer_warns (tests.test_app.CliTests.test_truncated_answer_warns) ... ok
test_commit_fences_and_bullets (tests.test_app.FormatterTests.test_commit_fences_and_bullets) ... ok
test_pr_without_title_or_bullets (tests.test_app.FormatterTests.test_pr_without_title_or_bullets) ... ok
test_titles_are_cut_at_word_boundary (tests.test_app.FormatterTests.test_titles_are_cut_at_word_boundary) ... ok
test_no_commits_yet_with_korean_names (tests.test_app.GitTests.test_no_commits_yet_with_korean_names) ... ok
test_not_git_project (tests.test_app.GitTests.test_not_git_project) ... ok
test_script_runs_from_other_folder (tests.test_app.GitTests.test_script_runs_from_other_folder) ... ok
test_staged_unstaged_and_rename (tests.test_app.GitTests.test_staged_unstaged_and_rename) ... ok
test_ordinary_code_is_kept (tests.test_app.MaskingTests.test_ordinary_code_is_kept) ... ok
test_secrets_are_hidden (tests.test_app.MaskingTests.test_secrets_are_hidden) ... ok
test_diff_is_delimited (tests.test_app.PromptTests.test_diff_is_delimited) ... ok

----------------------------------------------------------------------
Ran 21 tests in 7.602s

OK
```

## 파일 구조

| 파일 | 책임 |
| --- | --- |
| `main.py` | 옵션 해석, 전체 순서, safe mode 제한, 출력 |
| `git_changes.py` | git 읽기 명령 실행 |
| `masking.py` | 비밀값 가리기 |
| `prompt.py` | 지시문과 입력 데이터 만들기 |
| `ai_client.py` | API 호출, 응답 해석, 통신 오류 처리 |
| `formatter.py` | 답변 검증과 후처리 |
| `errors.py` | 공통 예외 `AppError` |
| `tests/test_app.py` | 임시 Git 저장소와 로컬 모의 서버를 쓰는 단위 시험 |

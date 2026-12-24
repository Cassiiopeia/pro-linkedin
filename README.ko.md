<img src="site/img/mark.svg" width="64" height="64" alt="pro-linkedin logo">

# pro-linkedin (링꾸)

![가상 인물의 프로필을 수정하기 전과 후입니다. 처음에는 단순한 배너와 한 줄 소개, 경력 두 건이 있습니다. 수정한 뒤에는 배너가 바뀌고 한 줄 소개에 수치가 들어갔습니다. 소개 글과 대표 작업이 추가되고 경력에는 성과가 적혀 있습니다.](site/img/linkku-before-after.ko.jpg)

**해 온 일에 어울리는 프로필, 링꾸(Linkku)와 대화하면서 만드세요.**

만든 앱이나 받은 상 이야기를 AI 에이전트에게 들려주세요. 링꾸가 지금 프로필을 읽고 배너, 헤드라인, 소개 글, 대표 작업, 경력을 새로 제안합니다. 전과 후를 나란히 보고 마음에 드는 것만 승인하면 됩니다.

- **프로필 꾸미기**: 배너, 헤드라인, 소개 글, 대표 작업, 경력, 그리고 자랑하고 싶은 일을 알리는 글
- **내 말투로 쓰기**: 내 프로젝트에서 글감을 찾아 평소 말투로 글, 댓글, 답글 초안 작성
- **반응 보기**: 노출, 반응, 댓글, 내 프로필을 본 사람
- **결정은 내가**: 바뀔 내용을 먼저 보고, 승인한 것만 게시

[English](README.md) | [소개 페이지](https://cassiiopeia.github.io/pro-linkedin/ko.html) | [앞으로의 계획](https://github.com/Cassiiopeia/pro-linkedin/milestones)

## 설치

쓰는 에이전트에 맞는 줄을 고르세요. 어느 방법이든 같은 `skills/pro-linkedin`이 설치되고, 새 버전은 업데이트 명령으로 받습니다.

| 에이전트 | 설치 | 업데이트 |
|---|---|---|
| Claude Code | `claude plugin marketplace add Cassiiopeia/pro-linkedin`<br>`claude plugin install pro-linkedin@pro-linkedin-marketplace --scope user` | `claude plugin marketplace update pro-linkedin-marketplace`<br>`claude plugin update pro-linkedin@pro-linkedin-marketplace`, 또는 `/plugin`에서 이 마켓플레이스의 자동 업데이트 켜기 |
| Codex CLI | `codex plugin marketplace add Cassiiopeia/pro-linkedin`<br>`codex plugin add pro-linkedin@pro-linkedin-marketplace` | `codex plugin marketplace upgrade pro-linkedin-marketplace` |
| omp (oh-my-pi) | `omp plugin marketplace add Cassiiopeia/pro-linkedin`<br>`omp plugin install pro-linkedin@pro-linkedin-marketplace` | `omp plugin marketplace update pro-linkedin-marketplace`<br>`omp plugin upgrade pro-linkedin@pro-linkedin-marketplace`, 또는 한 번 `omp config set marketplace.autoUpdate auto` |
| pi | `pi install git:github.com/Cassiiopeia/pro-linkedin` | `pi update --extensions` |
| Qwen Code | `qwen extensions install Cassiiopeia/pro-linkedin:pro-linkedin` | `qwen extensions update pro-linkedin` |
| Gemini CLI | `gemini extensions install https://github.com/Cassiiopeia/pro-linkedin` | `gemini extensions update pro-linkedin` |
| Antigravity | `npx skills add Cassiiopeia/pro-linkedin -g -a antigravity` | `npx skills update -g` |
| Cursor, GitHub Copilot 등 | `npx skills add Cassiiopeia/pro-linkedin -g -a cursor` (또는 `-a github-copilot` 등) | `npx skills update -g` |
| Claude 앱 (계정 플러그인) | Customize > Plugins > Add > Add marketplace에서 `Cassiiopeia/pro-linkedin` 입력 후 `pro-linkedin` 추가 | Check for updates, 또는 Sync automatically 켜기 |

설치했으면 에이전트에게 한 마디면 됩니다.

> 링꾸로 내 링크드인 프로필 꾸며줘.

링꾸는 내 컴퓨터의 Chrome을 움직이므로 내 컴퓨터에서 도는 에이전트에서 동작합니다. Claude 앱에서는 계정에 추가되어 Claude Code로 동기화되고, 채팅만으로는 LinkedIn을 열 수 없습니다.

스킬 없이 명령어만 설치하려면 `npm install -g pro-linkedin`을 실행하세요(Node.js 18 이상, Python 3.9 이상). 업데이트는 `npm install -g pro-linkedin@latest`입니다.

설정과 로그인은 스킬 폴더 밖의 `~/.pro-linkedin/`에 저장되므로 업데이트해도 그대로 남습니다.

설치가 끝나면 에이전트에게 “pro-linkedin 설정해 줘”라고 하세요. 사용자가 해야 할 일이 생기면 알려 줍니다.
터미널에서 진행할 때는 각 단계에 표시되는 다음 명령을 복사해 쓰세요.

1. `setup`을 한 번 실행하면 `~/.pro-linkedin/`에 Playwright와 키체인 라이브러리가 설치됩니다.
2. `doctor`는 Chrome과 필요한 패키지, 저장한 로그인 정보를 점검하고 문제가 있으면 해결할 명령을 보여 줍니다.
3. `login`을 실행하면 LinkedIn 로그인 창이 열립니다. Google, Microsoft, Apple, 이메일 중 평소 쓰던 방법으로 로그인하세요. 로그인은 계속 유지됩니다.

다음 로그인부터 자동으로 하고 싶다면 `login --ask`를 실행하세요. Google이나 LinkedIn 비밀번호를 시스템 키체인에 저장해 둘 수 있습니다.

필요한 것: Python 3.9+, Chrome(또는 Edge/Chromium), macOS, Windows, Linux.

사이트: <https://cassiiopeia.github.io/pro-linkedin/>, 도움말: [SUPPORT.md](SUPPORT.md)

## 이런 일을 합니다

- 글, 댓글, 답글 작성과 수상, 자격증 관리
- 프로필을 본 사람과 게시글 성과 확인
- 무엇이든 물어보면 확인: 피드, 회사 페이지와 공지, 프로필, 사람과 게시글과 채용 검색, 초대, 저장한 글 (읽기만, [목록](skills/pro-linkedin/references/viewing.md))
- 프로젝트와 최근 작업에서 글감을 모아 연재 순서를 정하고 내 말투로 초안 쓰기
- 내가 고친 부분과 의견을 내 컴퓨터에 저장해 다음 초안에 반영하기

## 원칙

1. 확인 없이 게시하거나 보내거나 바꾸지 않습니다.
2. 설정과 초안, 기록은 내 컴퓨터에 저장합니다. 에이전트가 읽은 내용은 사용 중인 AI 모델로 전달됩니다.
3. 정해진 일은 스크립트가 하고, 판단은 에이전트가 합니다.

## 확인한 환경

| 항목 | 확인한 곳 |
|---|---|
| 글 게시, 사진 1장 글, 내 글에 댓글과 답글, 내 글과 댓글 삭제, 노출과 반응, 알림 확인 | 실제 LinkedIn |
| 글, 수상, 자격증, 학력을 한 번에 반영(`profile apply`), 이어 하기와 되돌리기 정보 저장 | 테스트 페이지 |
| 사진 여러 장 글 | 테스트 페이지 |
| 수상과 자격증 추가와 수정, 프로필 사진, 한국어 LinkedIn 화면 | 테스트 페이지 |
| 헤드라인, 소개, 배너, 경력, 스킬, 대표 작업 | 한 번 "네" 하면 링꾸가 넣기(`profile set`). 저장은 테스트 페이지에서 확인 |

동영상과 문서는 첨부하지 않고, 게시글에 누가 반응했는지는 읽지 않습니다.

실제 계정 확인은 2026년 12월 LinkedIn 영어 화면에서 했습니다.

## 설치 화면의 보안 평가 안내

`npx skills add`는 설치 전에 [skills.sh](https://skills.sh/Cassiiopeia/pro-linkedin)의 평가를 보여 주고, 이 스킬을 **Critical**로 표시할 수 있습니다. 터미널에서 실행했다면 내용을 읽고 `y`를 입력하세요(Enter는 취소). AI 에이전트가 실행하거나 터미널이 아니면 `SKILLS_AUDIT_BLOCKED`로 멈춥니다. 명령을 터미널에서 실행하거나 위의 에이전트별 설치 명령을 쓰세요.

평가 항목의 내용은 이렇습니다.

- **로그인 정보(W007)**　터미널에 입력한 Google 또는 LinkedIn 비밀번호는 화면에 표시되지 않고 시스템 키체인에 저장됩니다. AI 도우미는 비밀번호를 볼 수 없습니다. 저장을 원하지 않으면 브라우저에서 로그인하세요.
- **댓글과 알림(W011)**　링꾸는 내 글에 달린 댓글과 알림, 반응 수를 읽습니다. 누군가 댓글에 AI를 속이는 지시를 적을 수도 있습니다. 링꾸는 댓글을 자료로만 다루지만 AI가 속을 수 있으니 승인 전에 미리보기를 읽어 주세요.
- **내 컴퓨터에서 바뀌는 점(W013)**　로그인 정보를 저장하면 키체인에 보관합니다. 링꾸는 `~/.pro-linkedin/`에 파일을 저장하고 전용 브라우저 창을 열 때 로컬 디버깅 포트도 엽니다. 창이 열려 있으면 내 컴퓨터의 다른 프로그램이 그 창을 조작할 수 있습니다. 사용 후 `close`로 닫으세요.

## 라이선스

MIT

<sub>LinkedIn은 LinkedIn Corporation의 상표이며, 링꾸는 독립 프로젝트입니다.</sub>

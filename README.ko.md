<img src="site/img/mark.svg" width="64" height="64" alt="pro-linkku logo">

# 링꾸

![가상 인물의 프로필을 수정하기 전과 후입니다. 처음에는 단순한 배너와 한 줄 소개, 경력 두 건이 있습니다. 수정한 뒤에는 배너가 바뀌고 한 줄 소개에 수치가 들어갔습니다. 소개 글과 대표 작업이 추가되고 경력에는 성과가 적혀 있습니다.](site/img/linkku-before-after.ko.jpg)

**해 온 일에 어울리는 프로필, 링꾸와 대화하면서 만드세요.**

만든 앱이나 받은 상 이야기를 AI 에이전트에게 들려주세요. 링꾸가 지금 프로필을 읽고 배너, 헤드라인, 소개 글, 대표 작업, 경력을 새로 제안합니다. 전과 후를 나란히 보고 마음에 드는 것만 승인하면 됩니다.

- **프로필 꾸미기**: 배너, 헤드라인, 소개 글, 대표 작업, 경력, 그리고 자랑하고 싶은 일을 알리는 글
- **내 말투로 쓰기**: 내 프로젝트에서 글감을 찾아 평소 말투로 글, 댓글, 답글 초안 작성
- **반응 보기**: 노출, 반응, 댓글, 내 프로필을 본 사람
- **물어보면 확인**: 피드, 회사 공지, 누군가의 프로필, 사람, 게시글, 채용 검색을 한 번에 한 페이지씩 읽기
- **결정은 내가**: 바뀔 내용을 먼저 보고, 승인한 것만 게시

2026년 12월 24일에 `pro-linkedin`에서 이름이 바뀌었습니다. 쓰던 설정과 로그인은 그대로 이어집니다.

[English](README.md) | [소개 페이지](https://cassiiopeia.github.io/pro-linkku/ko.html) | [앞으로의 계획](https://github.com/Cassiiopeia/pro-linkku/milestones)

## 설치

어떤 에이전트든 이 한 줄이면 됩니다(Claude Code, Codex, Cursor, Copilot, Antigravity 등).

```bash
npx skills add Cassiiopeia/pro-linkku -g
```

설치했으면 에이전트에게 한 마디 하세요. 나머지 준비는 에이전트가 하고, 로그인만 해 주시면 됩니다.

> 링꾸로 내 링크드인 프로필 꾸며줘.

<details>
<summary><b>에이전트별 설치 명령과 업데이트</b></summary>

어느 방법이든 같은 `skills/pro-linkku`가 설치됩니다. 위 명령으로 설치했다면 업데이트는 `npx skills update -g`입니다.

| 에이전트 | 설치 | 업데이트 |
|---|---|---|
| Claude Code | `claude plugin marketplace add Cassiiopeia/pro-linkku`<br>`claude plugin install pro-linkku@pro-linkku-marketplace --scope user` | `claude plugin marketplace update pro-linkku-marketplace`<br>`claude plugin update pro-linkku@pro-linkku-marketplace`, 또는 `/plugin`에서 이 마켓플레이스의 자동 업데이트 켜기 |
| Codex CLI | `codex plugin marketplace add Cassiiopeia/pro-linkku`<br>`codex plugin add pro-linkku@pro-linkku-marketplace` | `codex plugin marketplace upgrade pro-linkku-marketplace` |
| omp (oh-my-pi) | `omp plugin marketplace add Cassiiopeia/pro-linkku`<br>`omp plugin install pro-linkku@pro-linkku-marketplace` | `omp plugin marketplace update pro-linkku-marketplace`<br>`omp plugin upgrade pro-linkku@pro-linkku-marketplace`, 또는 한 번 `omp config set marketplace.autoUpdate auto` |
| pi | `pi install git:github.com/Cassiiopeia/pro-linkku` | `pi update --extensions` |
| Qwen Code | `qwen extensions install Cassiiopeia/pro-linkku:pro-linkku` | `qwen extensions update pro-linkku` |
| Gemini CLI | `gemini extensions install https://github.com/Cassiiopeia/pro-linkku` | `gemini extensions update pro-linkku` |
| Antigravity | `npx skills add Cassiiopeia/pro-linkku -g -a antigravity` | `npx skills update -g` |
| Cursor, GitHub Copilot 등 | `npx skills add Cassiiopeia/pro-linkku -g -a cursor` (또는 `-a github-copilot` 등) | `npx skills update -g` |
| Claude 앱 (계정 플러그인) | Customize > Plugins > Add > Add marketplace에서 `Cassiiopeia/pro-linkku` 입력 후 `pro-linkku` 추가 | Check for updates, 또는 Sync automatically 켜기 |

</details>

<details>
<summary><b>터미널에서 설정하기, 명령어만 설치하기</b></summary>

링꾸는 내 컴퓨터의 Chrome을 움직이므로 내 컴퓨터에서 도는 에이전트에서 동작합니다. Claude 앱에서는 계정에 추가되어 Claude Code로 동기화되고, 채팅만으로는 LinkedIn을 열 수 없습니다.

스킬 없이 명령어만 설치하려면 `npm install -g pro-linkku`를 실행하세요(Node.js 18 이상, Python 3.9 이상). 업데이트는 `npm install -g pro-linkku@latest`입니다.

설정과 로그인은 스킬 폴더 밖의 `~/.pro-linkku/`에 저장되므로 업데이트해도 그대로 남습니다.

아래 단계는 에이전트가 대신 합니다. 터미널에서 진행할 때는 각 단계에 표시되는 다음 명령을 복사해 쓰세요.

1. `setup`은 허락을 받은 뒤 `~/.pro-linkku/`에 Playwright, keyring, Pillow를 Python 패키지 저장소에서 한 번 설치합니다.
2. `doctor`는 Chrome과 필요한 패키지, 저장한 로그인 정보를 점검하고 문제가 있으면 해결할 명령을 보여 줍니다.
3. `login`을 실행하면 LinkedIn 로그인 창이 열립니다. Google, Microsoft, Apple, 이메일 중 평소 쓰던 방법으로 로그인하세요. 로그인은 계속 유지됩니다.

다음 로그인부터 자동으로 하고 싶다면 `login --ask`를 실행하세요. Google이나 LinkedIn 비밀번호를 시스템 키체인에 저장해 둘 수 있습니다.

</details>

필요한 것: Python 3.9+, Chrome(또는 Edge/Chromium), macOS, Windows, Linux.

사이트: <https://cassiiopeia.github.io/pro-linkku/>, 도움말: [SUPPORT.md](SUPPORT.md)

## 이런 일을 합니다

- 글, 댓글, 답글 작성과 수상, 자격증 관리
- 프로필을 본 사람과 게시글 성과 확인
- 무엇이든 물어보면 확인: 피드, 회사 페이지와 공지, 프로필, 사람과 게시글과 채용 검색, 초대, 저장한 글 (읽기만, [목록](skills/pro-linkku/references/viewing.md))
- 프로젝트와 최근 작업에서 글감을 모아 연재 순서를 정하고 내 말투로 초안 쓰기
- 내가 고친 부분과 의견을 내 컴퓨터에 저장해 다음 초안에 반영하기

## 원칙

1. 확인 없이 게시하거나 보내거나 바꾸지 않습니다.
2. 설정과 초안, 기록은 내 컴퓨터에 저장합니다. 에이전트가 읽은 내용은 사용 중인 AI 모델로 전달됩니다.
3. 정해진 일은 스크립트가 하고, 판단은 에이전트가 합니다.

## 내 컴퓨터에 남는 것

- 저장한 로그인 정보는 시스템 키체인에만 들어갑니다.
- 링꾸의 파일은 `~/.pro-linkku/`에 있습니다.
- 쓰는 동안 전용 브라우저 창이 열리고, `close`로 닫습니다.

## skills.sh 감사가 짚는 것

[skills.sh](https://skills.sh/cassiiopeia/pro-linkku/pro-linkku)는 스킬을 자동으로 검사합니다. 이 스킬에서 짚는 것과 그 이유입니다.

- 남이 쓴 글(피드, 댓글, 메시지, 검색)을 읽습니다. 찾아봐 주는 것이 기능이기 때문입니다. 출력에서 그 글을 자료로 표시하고 지침은 그 안의 지시를 따르지 않게 합니다. 도움이 되지만 보장은 아닙니다.
- 요청한 경우에만 로그인 정보를 시스템 키체인에 보관할 수 있습니다. `login --method manual`과 `cred remove <이름>`으로 되돌립니다. 기본은 창에서 로그인하는 것입니다.
- Chrome, `git`, `gh`, 자체 Python 파일을 실행하고 GitHub와 본인 앱의 스토어 화면을 읽습니다. 다른 AI 도구의 작업 기록 제목 같은 글감 수집은 고르기 전에는 꺼져 있습니다.

## 라이선스

MIT

<sub>LinkedIn은 LinkedIn Corporation의 상표입니다.</sub>

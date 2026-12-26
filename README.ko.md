<img src="site/img/mark.svg" width="64" height="64" alt="pro-linkku logo">

# 링꾸

![가상 인물의 프로필을 수정하기 전과 후입니다. 처음에는 단순한 배너와 한 줄 소개, 경력 두 건이 있습니다. 수정한 뒤에는 배너가 바뀌고 한 줄 소개에 수치가 들어갔습니다. 소개 글과 대표 작업이 추가되고 경력에는 성과가 적혀 있습니다.](site/img/linkku-before-after.ko.jpg)

**해 온 일에 어울리는 프로필, 링꾸와 대화하면서 만드세요.**

만든 앱이나 받은 상 이야기를 AI 에이전트에게 들려주세요. 링꾸가 지금 프로필을 읽고 배너, 헤드라인, 소개 글, 대표 작업, 경력을 새로 제안합니다. 전과 후를 나란히 보고 마음에 드는 것만 승인하면 됩니다.

- **프로필 꾸미기**: 세 가지 안에서 고르는 배너, 하는 일에 맞춘 헤드라인 추천, 소개 글, 내 앱 화면으로 카드 그림을 만든 대표 작업, 경력, 그리고 자랑하고 싶은 일을 알리는 글
- **내 말투로 쓰기**: 내 프로젝트에서 글감을 찾아 평소 말투로 글, 댓글, 답글 초안 작성
- **반응 보기**: 노출, 반응, 댓글, 내 프로필을 본 사람
- **물어보면 확인**: 피드, 회사 공지, 누군가의 프로필, 사람, 게시글, 채용 검색을 한 번에 한 페이지씩 읽기
- **결정은 내가**: 바뀔 내용을 먼저 보고, 승인한 것만 게시

2026년 12월 24일에 `pro-linkedin`에서 이름이 바뀌었습니다. 쓰던 설정과 로그인은 그대로 이어집니다.

[English](README.md) | [소개 페이지](https://cassiiopeia.github.io/pro-linkku/ko.html) | [앞으로의 계획](https://github.com/Cassiiopeia/pro-linkku/milestones)

## 설치

Claude Code:

```bash
claude plugin marketplace add Cassiiopeia/pro-linkku
claude plugin install pro-linkku@pro-linkku-marketplace --scope user
```

Codex CLI:

```bash
codex plugin marketplace add Cassiiopeia/pro-linkku
codex plugin add pro-linkku@pro-linkku-marketplace
```

그 밖의 에이전트(Cursor, Copilot, Antigravity 등):

```bash
npx skills add Cassiiopeia/pro-linkku -g
```

설치했으면 에이전트에게 한 마디 하세요. 나머지 준비는 에이전트가 하고, 로그인만 해 주시면 됩니다.

> 링꾸로 내 링크드인 프로필 꾸며줘.

<details>
<summary><b>에이전트별 설치 명령과 업데이트</b></summary>

어느 방법이든 같은 `skills/pro-linkku`가 설치됩니다. `npx skills`로 설치했다면 업데이트는 `npx skills update -g`입니다.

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

## 모든 기능

<!-- features:start -->
✅ 는 그 운영체제에서 실제로 돌려 본 기록으로 이어져요. 빈 칸은 아직 기록이 없어요.

| 기능 | 이렇게 말하면 | macOS | Windows |
|---|---|---|---|
| 내 글과 반응 | 내 글 반응 어때? | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/234) | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/304) |
| 내 프로필을 본 사람 | 내 프로필 누가 봤어? | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/234) | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/304) |
| 알림과 안 읽은 수 | 링크드인에 뭐 온 거 있어? | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/234) | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/304) |
| 내 프로필 읽기 | 내 프로필 지금 어떻게 돼 있어? | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/234) | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/304) |
| 피드 | 요즘 피드에 뭐 올라와? | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/234) | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/304) |
| 회사 페이지 | 그 회사 공지 보여 줘 | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/234) | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/394) |
| 사람 프로필 | 그 사람 프로필 보여 줘 | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/234) |  |
| 검색 | 백엔드 채용 찾아 줘 | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/234) | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/304) |
| 초대와 인맥, 팔로우 | 받은 초대 있어? | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/234) |  |
| 저장한 글과 내 목록 | 저장해 둔 글 보여 줘 | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/234) |  |
| 메시지 목록 | 메시지 온 거 보여 줘 | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/234) |  |
| 글 올리기 | 이번 프로젝트 이야기 올려 줘 | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/42) |  |
| 동영상 올리기 | 이 영상이랑 같이 올려 줘 | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/324) |  |
| 올린 글 고치기 | 방금 글 둘째 줄 고쳐 줘 | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/323) |  |
| 글 지우기 | 그 글 지워 줘 | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/324) |  |
| 댓글과 답글 | 그 댓글에 고맙다고 답해 줘 | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/388) |  |
| 수상과 자격증 | 이 상장 올려 줘 | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/69) |  |
| 학력 | 학력에 우리 학교 넣어 줘 | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/69) |  |
| 무엇을 고칠지 알려 주기 | 내 프로필 뭐부터 고칠까? | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/388) | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/394) |
| 헤드라인 추천과 소개 | 헤드라인 추천해 줘 |  |  |
| 배너 세 가지 안 | 배너 만들어 줘 |  |  |
| 프로필 사진 | 프로필 사진 바꿔 줘 |  |  |
| 대표 작업과 카드 그림 | 이 프로젝트 대표 작업에 넣어 줘 |  |  |
| 경력, 프로젝트, 기술, 언어 | 기술에 Spring 넣어 줘 |  |  |
| 내 프로젝트 찾기 | 내 프로젝트 중에 올릴 만한 거 골라 줘 | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/112) | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/394) |
| 글감과 일정 | 다음에 뭐 올릴지 짜 줘 | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/388) | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/394) |
| 내 말투 익히기 | 내 말투로 써 줘 | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/291) | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/394) |
| 자랑 글과 카드 | 이번에 상 받은 거 자랑글 써 줘 | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/388) | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/343) |
| 연결과 점검 | 링크드인 연결해 줘 | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/234) | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/304) |
<!-- features:end -->

## 말로 바꾸는 설정

<!-- settings:start -->
| 설정 | 이렇게 말하면 |
|---|---|
| 말투 | 말투는 존댓말로 짧게 해 |
| 글 쓰는 언어 | 글은 영어로 써 |
| 지킬 규칙 | 이모지는 쓰지 마 |
| 빼고 싶은 말 | ‘혁신’ 같은 말은 빼 줘 |
| 작업 사이 간격 | 더 천천히 해 |
| 글을 1촌만 볼지 모두 볼지 | 앞으로 글은 모두에게 보이게 해 |
| 댓글을 누가 달 수 있는지 | 댓글은 1촌만 달게 해 |
| 로그인하는 방법 | 구글 계정으로 로그인해 |
| 쓰는 브라우저 프로필 | 회사용 프로필로 바꿔 |
| 작업 창 보이기 | 창 숨기고 해 |
| 쓰는 계정 | 이 계정에서만 작업해 |
| 내 네트워크 분석 | 내 인맥이 반응하는 글을 살펴봐 |
| 하루에 바꿀 수 있는 횟수 | 하루에 다섯 번만 바꿔 |
| 하루에 여는 페이지 수 | 오늘은 페이지를 100번만 열어 |
| 한 번 허락에 더 바꾸는 횟수 | 허락하면 두 번만 더 해 |
| 한 번 허락에 더 여는 페이지 수 | 허락하면 20페이지만 더 봐 |
| 허락이 유지되는 시간(분) | 허락은 30분만 유지해 |
| 한 번에 읽는 줄 수 | 한 번에 50줄만 읽어 |
| 한 번에 화면을 내리는 횟수 | 화면은 다섯 번만 내려 |
| 프로필 읽기 한 번의 페이지 수 | 프로필은 8페이지 안에서 읽어 |
<!-- settings:end -->

## 원칙

1. 확인 없이 게시하거나 보내거나 바꾸지 않습니다.
2. 설정과 초안, 기록은 내 컴퓨터에 저장합니다. 에이전트가 읽은 내용은 사용 중인 AI 모델로 전달됩니다.
3. 정해진 일은 스크립트가 하고, 판단은 에이전트가 합니다.

## 내 컴퓨터에 남는 것

- 저장한 로그인 정보는 시스템 키체인에만 들어갑니다.
- 링꾸의 파일은 `~/.pro-linkku/`에 있습니다.
- 쓰는 동안 전용 브라우저 창이 열리고, `close`로 닫습니다.

## 라이선스

MIT

<sub>LinkedIn은 LinkedIn Corporation의 상표입니다.</sub>

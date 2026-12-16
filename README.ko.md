# pro-linkedin (링꾸)

![전과 후: 가상의 테스트 프로필](site/img/linkku-before-after.ko.jpg)

**링꾸(Linkku)** 는 대화하면서 **내** LinkedIn 프로필을 꾸며 주는 도구입니다. 배너, 헤드라인, 소개, 추천, 경력, 자랑하고 싶은 일을
알리는 글까지 다룹니다. 로그인은 한 번만 합니다. 만들거나 받은 것을 말하면 전과 후를 보여 주고, 확인을 한 번 하면 `profile apply` 가 게시글, 수상,
자격증, 학력, 추천 항목을 프로필에 올립니다. 글과 댓글, 읽기는 보조 기능입니다. 패키지 이름은 `pro-linkedin` 그대로이고, 위 그림 속 사람은 가상입니다.

**지금 되는 것(로컬 테스트 사이트에서만 확인):** `profile apply` 로 게시글, 수상, 자격증, 학력 올리기. 보안 점검이 끼면 이어서 진행하고, 항목마다 되돌릴 정보를 남깁니다.
**실제 사이트에서는 거부:** 추천(Featured, 아직 학습 전). **아직 적용 안 됨, 손으로 넣으세요:** 헤드라인, 소개, 배너 업로드, 경력, 스킬.
**실제 사이트에서 확인 전:** `profile apply` 와 프로필을 다시 읽어 확인하는 단계, 휴대폰 화면의 배너 모양, 제3자 자료로 잡은 글자 수 제한, 그림 스타일 선택. 첫 실제 사용은 시험으로 보세요.

AI 에이전트와 대화해서 **내** LinkedIn 을 쓰고 관리합니다. 초안을 만들고, 무엇을 할지 그대로 보여 준 뒤,
승인한 것만 게시합니다.

[English](README.md)

> **사용에 따른 책임은 본인에게 있습니다.** LinkedIn [이용약관](https://www.linkedin.com/legal/user-agreement)은
> 자동화를 제한합니다. 본인 브라우저에서 본인 계정으로, 한 번에 한 건씩 확인을 받고 사람 속도로 동작하며 기본은
> 읽기 위주지만, 그래도 계정이 제한될 수 있습니다.

**상태: 초기 단계.** 첫 릴리스(v0.1.0)가 npm 에 올라갔습니다. 다음 계획은 [마일스톤](https://github.com/Cassiiopeia/pro-linkedin/milestones)을 보세요.

## 설치

```bash
npx skills add Cassiiopeia/pro-linkedin -g -a claude-code    # 또는 -a codex; 에이전트에 스킬을 추가합니다
```

또는 npm 으로 명령만 설치합니다: `npm install -g pro-linkedin` (Node 18+ 와 Python 3.9+ 필요).

그다음 에이전트에게 pro-linkedin 을 쓰라고 하면 아래 단계를 알아서 진행하고, 사람만 할 수 있는 한 가지만 알려 줍니다.
손으로 하려면(모든 명령이 붙여넣을 수 있는 전체 `cli` 명령을 출력합니다):

1. `setup`: `~/.pro-linkedin/` 에 Playwright 와 키체인 라이브러리를 설치합니다(한 번).
2. `doctor`: 무엇이 빠졌는지(Chrome, 패키지, 저장된 자격 증명)와 고치는 명령을 정확히 알려 줍니다.
3. `login`: 어떤 계정으로 어떻게 로그인할지(Google, LinkedIn 비밀번호, 창에 손으로 입력) 먼저 묻고,
   `login --method google|password --account <이름>` 또는 `login --method manual` 로 답하면 저장합니다.
4. google/password 는 먼저 본인 터미널에서 `cred set <이름>`(비밀번호는 숨김 입력, 인자로 넘기지 않음)을 실행합니다.
5. 휴대폰이나 LinkedIn 앱 승인이 필요하면 `login` 이 알려 주고 기다립니다(`--wait 0` 이면 기다리지 않음).

필요한 것: Python 3.9+, Chrome(또는 Edge/Chromium), macOS, Windows, Linux.

알려진 한계(초기 버전): `pro-linkedin --version` 은 아직 지원하지 않습니다([#34](https://github.com/Cassiiopeia/pro-linkedin/issues/34)). `HOME` 을 빈 폴더로 바꾸면 스킬의 브라우저가 동작하지 않으므로([#31](https://github.com/Cassiiopeia/pro-linkedin/issues/31)) 실제 `HOME` 으로 실행하세요.

사이트: <https://cassiiopeia.github.io/pro-linkedin/>, 도움말: [SUPPORT.md](SUPPORT.md)

### 설치할 때 "High Risk"가 뜨는 이유

`npx skills add` 는 [skills.sh](https://skills.sh/Cassiiopeia/pro-linkedin) 의 평가를 함께 보여 줍니다. Snyk 은 이 스킬을
High 로 매깁니다. 지적 세 가지와 실제 동작은 아래와 같습니다.

- **로그인 정보 (W007).** Google 또는 LinkedIn 비밀번호를 저장해 둘 수 있습니다. 터미널에서 화면에 안 보이게 입력하면
  시스템 키체인에 들어가고, AI 도우미는 비밀번호를 보지 않습니다. 아무것도 저장하기 싫으면 창에서 손으로 로그인하면 됩니다.
- **남이 쓴 글 (W011).** 도우미는 내 글의 댓글, 알림, 수치를 읽습니다. 누군가 거기에 도우미를 속이려는 글을 쓸 수
  있습니다. 스킬은 그런 글을 자료로만 다루고 승인 없이는 아무것도 쓰지 않지만, AI 는 속을 수 있습니다. 승인하기 전에
  미리보기를 꼭 읽으세요.
- **내 컴퓨터에 생기는 변화 (W013).** 로그인을 저장하면 키체인에 쓰고, `~/.pro-linkedin/` 에 파일을 두고, 전용 브라우저
  창을 로컬 디버깅 포트와 함께 엽니다. 창이 열려 있는 동안에는 내 컴퓨터의 다른 프로그램이 그 창을 조작할 수 있습니다.
  `close` 명령으로 닫습니다.

## 할 수 있게 하려는 것

- 글, 댓글, 답글 작성과 수상, 자격증 관리
- 프로필을 본 사람과 게시글 성과 확인
- 프로젝트와 최근 작업을 게시글 백로그와 시리즈로 정리하고 내 말투로 초안 작성
- 초안을 고친 내용과 피드백을 내 컴퓨터에 기억해 다음 초안에서 덜 고치게 하기

## 원칙

1. 확인 없이 게시하거나 보내거나 바꾸지 않습니다.
2. 개인 데이터는 내 컴퓨터(`~/.pro-linkedin/`)에만 둡니다.
3. 정해진 일은 스크립트가 하고, 판단은 에이전트가 합니다.

## 라이선스

MIT

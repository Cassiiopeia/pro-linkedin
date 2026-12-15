// 가상 인물 3명(수준별) 내용: 한국어 먼저, 영어는 두 번째 버전. 모든 숫자는 예시
const PEOPLE = {
  jiwoo: {
    level: "beginner", skin: "#d9b79c", hair: "#2b2320", accent: "#2f7d6d",
    name: { ko: "박지우", en: "Jiwoo Park" },
    place: { ko: "부산 · 예시대학교", en: "Busan · Example University" },
    headline: { ko: "컴퓨터공학과 3학년 | Flutter · Java | 스터디 그룹 앱 제작 | 2027 여름 인턴 지원 중", en: "CS student, 3rd year | Flutter · Java | Building a study-group app | Applying for summer 2027 internships" },
    headlineBefore: { ko: "예시대학교 컴퓨터공학과 재학", en: "Example University, Computer Science" },
    bannerText: { proof: { ko: "직접 만든|앱 두 개", en: "Two apps|I built" }, person: { ko: "박지우의 첫|앱 만들기", en: "Jiwoo's|first apps" }, topic: { ko: "함께|공부하는 앱", en: "An app to|study together" } },
    about: { ko: "스터디 그룹 앱을 친구 두 명과 만들고 있습니다. Flutter로 화면을, Firebase로 로그인과 그룹 기능을 만들었고 팀원 12명이 매주 씁니다. 2027년 여름 모바일 또는 백엔드 인턴을 찾고 있습니다.", en: "I am building a study-group app with two friends: screens in Flutter, login and groups in Firebase. 12 teammates use it every week. I am looking for a mobile or backend internship in summer 2027." },
    featured: [
      { title: { ko: "스터디 그룹 앱", en: "Study-group app" }, sub: { ko: "링크 · Flutter, Firebase, 3인 팀", en: "Link · Flutter, Firebase, team of 3" } },
      { title: { ko: "캠퍼스 해커톤 시간표 봇", en: "Campus hackathon timetable bot" }, sub: { ko: "링크 · 참가작", en: "Link · entry" } }],
    experience: [],
    education: [{ logo: "EU", title: { ko: "예시대학교", en: "Example University" }, sub: { ko: "컴퓨터공학 학사 · 2024 - 2028", en: "B.S. Computer Science · 2024 - 2028" }, lines: { ko: ["자료구조, 데이터베이스, 운영체제 수강"], en: ["Data structures, databases, operating systems"] } }],
    awards: [], projects: [{ logo: "EC", title: { ko: "캠퍼스 해커톤 시간표 봇", en: "Campus hackathon timetable bot" }, sub: { ko: "예시동아리 · 2026.11", en: "Example club · Nov 2026" } }],
    certs: [],
    skills: ["Flutter", "Java", "Git", "SQL", "Firebase"],
    order: ["about", "featured", "education", "projects", "skills"],
    post: { text: { ko: "이번 주에 팀원 12명에게 첫 버전을 열었습니다. 로그인 오류를 두 번 만났고, 원인은 토큰 만료 처리였습니다. 고친 방법을 정리했습니다.", en: "This week I opened the first version to 12 teammates. I hit a login error twice; the cause was token expiry handling. Here is how I fixed it." }, card: { ko: "첫 배포에서 배운 것", en: "What the first release taught me" } }
  },
  minji: {
    level: "junior", skin: "#e0bfa5", hair: "#1c1a1a", accent: "#c2593b",
    name: { ko: "한민지", en: "Minji Han" },
    place: { ko: "서울 · 예시스튜디오", en: "Seoul · Example Studio" },
    headline: { ko: "백엔드 개발자 | Java · Spring · PostgreSQL | 주문 목록 응답 1.8초 → 0.2초 단축", en: "Backend developer | Java · Spring · PostgreSQL | Cut order-list response from 1.8 s to 0.2 s" },
    headlineBefore: { ko: "백엔드 개발자 · 예시스튜디오", en: "Backend developer at Example Studio" },
    bannerText: { proof: { ko: "느린 쿼리를|고칩니다", en: "I fix slow|queries" }, person: { ko: "한민지의|개발 노트", en: "Minji's|dev notes" }, topic: { ko: "버스,|기다리지 마세요", en: "Bus: stop|waiting" } },
    about: { ko: "학생 3,200명이 매일 쓰는 캠퍼스 버스 앱의 서버를 만듭니다. 주문 목록 쿼리를 고쳐 응답을 1.8초에서 0.2초로 줄였고, 주문 흐름 통합 테스트를 작성해 실패한 배포를 줄였습니다.", en: "I build the server of a campus bus app that 3,200 students use every day. I fixed the order-list query (1.8 s to 0.2 s) and wrote integration tests for the order flow, which cut failed deploys." },
    featured: [
      { title: { ko: "캠퍼스 버스 앱", en: "Campus bus app" }, sub: { ko: "링크 · Spring, PostgreSQL", en: "Link · Spring, PostgreSQL" } },
      { title: { ko: "해커톤 정리 문서", en: "Hackathon write-up" }, sub: { ko: "문서 · 2위", en: "Document · 2nd place" } },
      { title: { ko: "오픈소스 패치", en: "Open-source patch" }, sub: { ko: "링크 · 병합됨", en: "Link · merged" } }],
    experience: [
      { logo: "ES", title: { ko: "백엔드 개발자", en: "Backend developer" }, sub: { ko: "예시스튜디오 · 2025.01 - 현재", en: "Example Studio · Jan 2025 - present" }, lines: { ko: ["주문 목록 쿼리 개선: 응답 1.8초 → 0.2초", "주문 흐름 통합 테스트 작성: 실패한 배포 감소"], en: ["Order-list query: response 1.8 s to 0.2 s", "Integration tests for the order flow: fewer failed deploys"] } },
      { logo: "EL", title: { ko: "백엔드 인턴", en: "Backend intern" }, sub: { ko: "예시랩스 · 2024.07 - 2024.12", en: "Example Labs · Jul - Dec 2024" }, lines: { ko: ["고객지원팀이 쓰는 관리자 내보내기 기능 제작"], en: ["Built the admin export used by the support team"] } }],
    education: [], awards: [],
    certs: [{ logo: "EI", title: { ko: "예시 SQL 자격증", en: "Example SQL certificate" }, sub: { ko: "예시기관 · 2026.03", en: "Example Institute · Mar 2026" } }],
    skills: ["Java", "Spring Boot", "PostgreSQL", "Docker", "Git", "REST API", "테스트"],
    order: ["about", "featured", "experience", "certs", "skills"],
    post: { text: { ko: "주문 목록이 느렸던 이유는 조인 하나였습니다. 쿼리를 고친 과정과 전후 응답 시간을 정리했습니다.", en: "The slow order list came down to one join. Here is the fix and the before/after response times." }, card: { ko: "쿼리 하나로 0.2초", en: "0.2 s from one query" } }
  },
  donghyun: {
    level: "senior", skin: "#cfae94", hair: "#3b3a3a", accent: "#27506f",
    name: { ko: "오동현", en: "Donghyun Oh" },
    place: { ko: "서울 · 예시페이", en: "Seoul · Example Pay" },
    headline: { ko: "결제 플랫폼 스태프 엔지니어 | 장애 대응 · 무중단 이전 | 서비스 40개를 쿠버네티스로 이전", en: "Staff engineer, payments platform | Incident response · zero-downtime migration | Moved 40 services to Kubernetes" },
    headlineBefore: { ko: "스태프 엔지니어 · 예시페이", en: "Staff engineer at Example Pay" },
    bannerText: { proof: { ko: "밤새|안 깨지는 배포", en: "Deploys that|let you sleep" }, person: { ko: "오동현,|장애를 막는 사람", en: "Donghyun,|stops outages" }, topic: { ko: "멈추지 않는|결제", en: "Payments that|do not stop" } },
    about: { ko: "결제 플랫폼 팀 9명을 이끕니다. 서비스 40개를 고객 장애 없이 쿠버네티스로 옮겼고, 분기당 결제 장애 시간을 절반으로 줄였습니다. 장애 회고와 이전 경험을 발표하고 글로 씁니다.", en: "I lead the 9-person payments platform team. We moved 40 services to Kubernetes with no customer-facing outage and halved incident minutes per quarter. I speak and write about incident reviews and migrations." },
    featured: [
      { title: { ko: "발표: 장애 회고 하는 법", en: "Talk: how to run incident reviews" }, sub: { ko: "링크 · 예시컨퍼런스 2026", en: "Link · Example Conf 2026" } },
      { title: { ko: "재시도 라이브러리 관리자", en: "Maintainer: retry library" }, sub: { ko: "링크 · 오픈소스", en: "Link · open source" } },
      { title: { ko: "글: 무중단 이전", en: "Article: zero-downtime migration" }, sub: { ko: "링크 · 기술 블로그", en: "Link · engineering blog" } }],
    experience: [
      { logo: "EP", title: { ko: "스태프 엔지니어, 결제 플랫폼", en: "Staff engineer, payments platform" }, sub: { ko: "예시페이 · 2021 - 현재", en: "Example Pay · 2021 - present" }, lines: { ko: ["팀 9명 리드, 서비스 40개 이전", "분기당 결제 장애 시간 절반으로"], en: ["Led 9 people, moved 40 services", "Halved incident minutes per quarter"] } },
      { logo: "EC", title: { ko: "시니어 엔지니어", en: "Senior engineer" }, sub: { ko: "예시커머스 · 2016 - 2021", en: "Example Commerce · 2016 - 2021" }, lines: { ko: ["3개 지역에서 쓰는 결제 서비스 설계"], en: ["Designed the checkout service used in 3 regions"] } }],
    earlier: { ko: "이전: 두 회사에서 엔지니어, 2015 - 2016", en: "Earlier: engineer at two companies, 2015 - 2016" },
    education: [], awards: [], certs: [],
    skills: ["분산 시스템", "안정성 설계", "쿠버네티스", "결제", "멘토링"],
    order: ["about", "featured", "experience", "skills"],
    post: { text: { ko: "서비스 40개를 옮기며 배운 세 가지: 되돌릴 길을 먼저 만들 것, 트래픽은 1%부터, 회고는 사람이 아니라 절차를 본다.", en: "Three things from moving 40 services: build the way back first, start at 1% traffic, review the process, not the person." }, card: { ko: "이전에서 배운 세 가지", en: "Three lessons from the migration" } }
  }
};
const STYLES = { proof: { ko: "증거", en: "Proof" }, person: { ko: "사람", en: "Person" }, topic: { ko: "주제", en: "Topic" } };
const UI = {
  about: { ko: "정보", en: "About" }, featured: { ko: "추천", en: "Featured" }, experience: { ko: "경력", en: "Experience" },
  education: { ko: "학력", en: "Education" }, certs: { ko: "자격증", en: "Licenses & certifications" }, awards: { ko: "수상 경력", en: "Honors & awards" }, projects: { ko: "프로젝트", en: "Projects" },
  skills: { ko: "스킬", en: "Skills" }, activity: { ko: "활동", en: "Activity" }, before: { ko: "수정 전", en: "Before" }, after: { ko: "수정 후", en: "After" },
  note: { ko: "가상 인물, 모든 내용은 예시", en: "Made-up person, all content is an example" }
};

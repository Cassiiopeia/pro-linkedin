"""Words and addresses of LinkedIn and Google screens, English and Korean, in one table
When a screen changes, look here first. Names that actions press are in recipes.json; browser.py joins this file into the page scripts"""
import re


# Addresses that two or more files use
LOGIN_PATHS = ("/login", "/authwall", "/checkpoint", "/uas/", "/signup")
# LinkedIn's own security check of the browser: a challenge path, or what security_check sees on the page
PROTECTION_PATHS = ("/checkpoint/challenge",)
OWN_PROFILE_PATH = "/in/me/"  # the site answers with the member's own address /in/<name>/
ACTIVITY_PATH = "/in/me/recent-activity/all/"

# Pages and lists
MORE_BUTTONS = ["Show more results", "Show more", "결과 더보기", "더보기", "더 보기"]
# 목록을 더 불러오는 버튼만 (다른 동작 버튼은 누르지 않음)
VIEW_MORE_BUTTONS = ["Show more results", "결과 더보기"]
PREMIUM_MARKS = ("unlock all", "try premium", "browse up to", "premium으로", "premium 무료", "프리미엄")
PHOTO_IMAGE_SELECTOR = ("a[aria-label*='Profile photo'] img, a[aria-label*='프로필 사진'] img, "
                        "img[alt*='Profile photo'], img[alt*='프로필 사진']")
NEXT_CARD_BUTTONS = "button[aria-label='Next'], button[aria-label='다음']"
POST_NOT_FOUND = re.compile(r"post (was )?not found|this post (cannot|can.t) be displayed|게시물을 찾을 수 없습니다", re.IGNORECASE)

# Profile read
COUNT_LINE = re.compile(r"^(팔로워\s*)?[\d,.]+\+?\s*(followers?|connections?|명|$)|^1촌\s*[\d,.]+", re.I)
CUT_OFF_WORDS = ("show all", "see all", "모두 보기", "전체 보기")
ABOUT_NAMES = ("about", "정보", "소개")
# 카드 첫 줄이 종류 이름이면 제목은 다음 줄
CARD_KINDS = ("link", "post", "article", "newsletter", "media", "document", "image", "링크", "게시물", "글", "뉴스레터", "미디어", "문서", "이미지")

# Forms
# 저장·보내기 버튼은 `form save` 만 누름, 삭제·유료·다른 사람에게 가는 버튼은 누르지 않음
FORM_SENDING_WORDS = re.compile(r"^(save( changes)?|apply|done|add|submit|post|publish|send|confirm|저장|변경 ?사항 저장|적용|완료|추가|제출|게시|보내기|확인)$", re.IGNORECASE)
FORM_FORBIDDEN_WORDS = re.compile(r"delete|remove|deactivate|discard|^(connect|follow|message|invite)\b|premium|slideshow|삭제|제거|탈퇴|팔로우|1촌 ?(맺기|신청)|^메시지|프리미엄|슬라이드 ?쇼", re.IGNORECASE)
# 인맥 알림 스위치: 사람이 켜 달라고 하지 않으면 항상 끔
FORM_NOTIFY_WORDS = re.compile(r"notify|share (this|these|it|with|your|profile)|your network|인맥|네트워크에|알리", re.IGNORECASE)
FORM_TRY_AGAIN_WORDS = re.compile(r"^(try again|retry|다시 시도.{0,6}|재시도)$", re.IGNORECASE)
FORM_DELETE_WORDS = re.compile(r"^(delete|remove|삭제|제거)( .*)?$|(삭제|제거)$", re.IGNORECASE)
FORM_ADD_SECTION_WORDS = r"^add (profile )?section|^add to profile|프로필 섹션 추가|섹션 추가|프로필 항목 추가"
FORM_FIELD_PREFIXES = re.compile(r"^(issued by|발행처|발행 기관|발행|발급 기관|수여 기관)\s*:?\s+", re.IGNORECASE)
FORM_SAVING_WORDS = re.compile(r"^\s*(saving|저장 중|저장하는 중)\b.{0,20}$", re.IGNORECASE)

# Recipe checks
# A label kept by `override` can never point a step at a destructive button, or a step before the final one at a send button
DESTRUCTIVE_WORDS = ("delete", "remove", "deactivate", "close account", "삭제", "제거", "탈퇴")
SEND_WORDS = ("post", "send", "comment", "reply", "save", "submit", "게시", "보내기", "댓글", "답글", "저장")

# Real account test
# Sections whose content moves by itself (counts, suggestions, ads) and says nothing about what the owner wrote
VOLATILE_SECTION = re.compile(r"analytics|resources|suggested|people (also|you may)|viewers also|also viewed|more profiles|"
                              r"you might|promoted|activity|분석|리소스|추천|광고|활동|좋아하실 만한|회원님을 위한 제안|아는 사람 찾기", re.IGNORECASE)
# Follower and connection counts grow on their own
AUDIENCE_COUNT = re.compile(r"[\d,.]+\s*[KMk만천]?\+?\s*(followers|connections)|(팔로워|1촌)\s*[\d,.]+\s*[만천]?명?\+?",
                            re.IGNORECASE)
# Whole lines of a post card that move by themselves: counts, age, reaction summaries, lazily added controls
MOVING_LINE = re.compile(r"^([\d,.]+\s*[KMk만천]?(\s*(impressions|reactions?|comments?|reposts?|노출|회))?|"
                         r"\d+\s*(s|m|h|d|w|mo|yr|초|분|시간|일|주|개월|년)\s*•.*|.*\band [\d,]+ others|"
                         r"…\s*more|show translation|번역 보기|view analytics|분석 보기|\u200b)$", re.IGNORECASE)
COMPOSER_CLOSE_BUTTONS = ["Dismiss", "Close", "닫기"]
SELF_CHANGING_SECTIONS = ("Dashboard", "대시보드")  # LinkedIn 이 스스로 바꾸는 숫자 칸, 비교에서 제외

# Sign in (Google window, LinkedIn check)
# Screen kinds in the order they are tested: (kind, url part or None, words that must appear in the page text)
SCREEN_MARKERS = [
    ("offer", "/speedbump/", r"."),
    ("offer", None, r"sign in faster|빠르게 로그인|본인 기기인 경우에만"),
    ("rejected", None, r"wrong password|잘못된 비밀번호"),
    ("account_list", None, r"choose an account|계정 선택|계정을 선택"),
    ("confirm", None, r"signing back in to|다시 로그인(하는 중|합니다)"),
    ("passkey", "/challenge/pk", r"passkey|패스키"),
    ("passkey", None, r"use your passkey|패스키를 사용"),
    ("phone_prompt", None, r"check your (phone|tablet)|sent a notification|휴대전화를 확인|알림을 보냈"),
    ("second_step_list", None, r"choose how you want to sign in|로그인 방법을 선택|로그인 방법 선택"),
    ("other_way_list", None, r"enter your password|비밀번호 입력|비밀번호를 입력"),
]
LINKEDIN_APP_PROMPT = re.compile(r"linkedin app|check your phone|approve (the )?sign.?in|"
                                 r"링크드인 앱|LinkedIn 앱|앱에서 .{0,10}(확인|승인)", re.IGNORECASE)
PRESS_TRY_ANOTHER_WAY = re.compile(r"try another way|다른 방법", re.IGNORECASE)
PRESS_ENTER_PASSWORD = re.compile(r"enter your password|비밀번호 입력|비밀번호를 입력", re.IGNORECASE)
PRESS_NOT_NOW = re.compile(r"not now|나중에|건너뛰기", re.IGNORECASE)
PRESS_CONTINUE = re.compile(r"^(continue|계속)$", re.IGNORECASE)
PRESS_OTHER_ACCOUNT = re.compile(r"use another account|다른 계정 사용", re.IGNORECASE)
PRESS_TAP_YES = re.compile(r"tap .?yes|휴대전화 또는 태블릿에서|예.{0,3}탭", re.IGNORECASE)
PRESS_RESEND = re.compile(r"다시 받기|재전송|다시 보내기|resend|send again", re.IGNORECASE)
ROBOT_CHECK_TEXT = re.compile(r"빠른 보안 인증|로봇이 아닙니다|quick security (check|verification)|not a robot|"
                              r"verify (that )?you(\s+a|')re (a )?human", re.IGNORECASE)

# Words used inside one step
FORM_ENTRY_VERB_PATTERN = r"^(edit|delete|remove)\s+|\s*(수정|편집|삭제|제거)$"
FORM_ENTRY_DELETE_BUTTON_PATTERN = r"^(delete|remove)\b|삭제|제거"
FORM_EDIT_BUTTON_PATTERN = r"^edit\b|수정|편집"
FORM_VIEW_BUTTON_PATTERN = r"^view\b|보기$"
VIEWER_TOTAL_PATTERN = r"profile viewers in|프로필 조회"
VIEWER_WINDOW_PATTERN = r"(past|지난)\s*\d+"
FEATURED_HEADINGS = ("featured", "추천")
PROMOTED_PREFIXES = ("Promoted", "광고")

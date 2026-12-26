"""Waits, timeouts and repeat counts that two or more files use with the same meaning.
A value only one file uses stays at the top of that file. browser.py joins this file in front of the page scripts"""

DAY_SECONDS = 86400
PAGE_DEFAULT_TIMEOUT_MILLISECONDS = 30_000  # 탭의 기본 대기 상한
PAGE_CONTENT_SETTLE_MILLISECONDS = 1500  # 주소를 연 뒤 내용이 올라오는 시간
ELEMENT_POLL_MILLISECONDS = 300  # 나타날 요소를 다시 보는 간격
ITEM_READ_TIMEOUT_MILLISECONDS = 2000  # 목록 한 줄 읽기 상한
STEP_WAIT_SECONDS = 12
SUCCESS_WAIT_SECONDS = 20
SCROLL_PAUSE_MILLISECONDS = 1200
POSTS_SCROLL_ROUNDS = 40
FORM_WAIT_SECONDS = 8
FORM_SAVE_WAIT_SECONDS = 20
FORM_LOOK_MILLISECONDS = 150

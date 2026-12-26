# Changelog

**Current version:** 0.21.1  
**Last updated:** 2026-12-26T15:32:44Z  

---

## [0.21.1] - 2026-12-26

**PR:** #436  

**Bug fixes**
- Text in your headline or About box that you have not seen is no longer written over: it is shown to you first, next to the new text
- A picture that changed after your yes, or cannot be compared, is not saved: you are asked again
- Both were tried on test pages only

---

## [0.21.0] - 2026-12-26

**PR:** #432  

**New features**
- Featured card pictures made from your own app screens: one per card, with your brand colour and a short title, and nothing saved until you choose
- When it cannot tell which box is your headline or About, nothing is saved: you see the list of boxes and pick one

**Bug fixes**
- The app screen in banner direction C no longer ends in the middle of a row
- Making pictures again keeps a dated copy of the earlier ones

---

## [0.20.1] - 2026-12-26

**PR:** #423  

**Bug fixes**
- The filter tabs above a list are no longer counted as skills
- Banner words stay clear of the profile photo in a narrow browser window too; a little less text fits than before
- Your earlier sign-in and history stay in reach after the rename: the older folder is used only when the new one holds nothing of yours
- A copy is kept before your recommendation list or profile photo file is replaced

---

## [0.20.0] - 2026-12-26

**PR:** #413  

**New features**
- Banner: three directions to choose from, each shown with your photo on it, on a computer and on a phone
- Banner words shrink to the largest size that fits, and you are told why when one cannot be drawn
- Headline ideas for your kind of work, offered as suggestions: nothing is saved without your yes
- The words on a link card are shown in the preview and checked before a post goes out

**Bug fixes**
- When a deletion cannot be confirmed, you are told why, and it is not deleted again on its own
- Pictures of your profile keep only your own sections
- Text read from pages is marked as information, so it is not followed as an instruction
- A wrong brag post type or a missing card is answered by name

---

## [0.19.0] - 2026-12-26

**PR:** #397  

**New features**
- The site and README list every feature and setting, with the words to say for each
- HEIC photos work on Windows; it asks before installing what is needed

**Bug fixes**
- Windows checks secure connections against the Windows certificate store
- Korean text files saved on Windows are read correctly, or refused instead of garbled
- A converted HEIC photo keeps its direction and drops its location data
- The command instructions work as written on Windows
- On Windows, run setup once after updating

**Improvements**
- Tidier internals, so new settings and LinkedIn screen changes are quicker to support

---

## [0.18.3] - 2026-12-25

**PR:** #387  

**New features**
- A post with a link now tells you whether the link preview card was seen before you publish

**Bug fixes**
- `setup` asks before it installs anything, and says what it installs and how to remove it
- Saving a sign-in asks for your words first, and names what is saved and how to undo it
- Text read from LinkedIn is marked as data, so instructions inside it are not followed (addresses what the skills.sh audit points at)

---

## [0.18.2] - 2026-12-25

**PR:** #383  

**New features**
- Set headline and About in one go
- Add languages to your profile
- Link checks also answer the share picture
- See the command for each profile task
- The window closes itself when unused
- Window pictures stay in your folder for a day

**Bug fixes**
- Success only after it is read back
- Window pictures show your own parts only
- Stops on languages other than English or Korean
- Opens an entry by its exact name
- Stops when the Korean font is missing

---

## [0.18.1] - 2026-12-25

**PR:** #370  

**Improvements**
- A profile draft is written from what was found, even when every question is answered with "I don't know".
- Languages of your described projects come first in the skill ranking.
- A repository you name is kept in the project list.

**Bug Fixes**
- A hyphenated product name stays on one line on a composed card.

---

## [0.18.0] - 2026-12-24

**PR:** #367  

**New features**
- `actions` shows, for each thing you can enter, the command and when it was last confirmed on LinkedIn.

**Bug fixes**
- A page that could not be read is no longer treated as empty, and the score says so when nothing could be read.
- A GitHub sign-in that does not say who you are is no longer reported as connected.
- Banner text turns white on a dark background colour.

---

## [0.17.0] - 2026-12-24

**PR:** #361  

**New features**
- Choose your own limits: seconds between changes (25 and up, or a range), up to 100 changes and 600 page loads a day, and `--until today` so a raised limit goes back by itself. `limit show` lists what holds now.

**Improvements**
- The website and README say what Linkku does in plain words.

---

## [0.16.1] - 2026-12-24

**PR:** #356  

**Bug fixes**
- Turning comments off on a connections-only post is now refused when the post is prepared, because it cannot be proven there.

---

## [0.15.3] - 2026-12-24

**PR:** #353  

**Improvements**
- `config` without an action shows the settings.
- The repository checks fail on a document link to a file that does not exist.
- Sample pictures are WebP, about 30 MB smaller to clone.

---

## [0.15.2] - 2026-12-24

**PR:** #351  

**Bug fixes**
- On a signed-out window, reading your current photo now asks you to sign in instead of saving the sign-in page as the undo copy

---

## [0.15.1] - 2026-12-24

**PR:** #349  

**Bug fixes**
- Reading your profile no longer counts the page footer links as honors or certifications

---

## [0.15.0] - 2026-12-24

**PR:** #346  

**New features**
- Posts can carry a video (MP4, MOV, WEBM, MKV up to 100 MB)
- Length, size and first frame are shown before your yes

**Bug fixes**
- After posting, the comparison with the draft is shown again
- On Windows, banners and cards save to a relative path

---

## [0.14.1] - 2026-12-24

**PR:** #340  

**Documentation**
- The README starts with one install command
- Measured results and what ran on real LinkedIn
- First steps for contributors and AI agents
- Questions now have a place in Discussions

---

## [0.14.0] - 2026-12-24

**PR:** #334  

**New Features**
- 이름이 `pro-linkedin`에서 `pro-linkku`(링꾸, 영어로는 Linkku)로 바뀌었습니다. 쓰던 설정과 로그인은 그대로 이어집니다.
- 소개 페이지가 새 주소로 옮겨졌고 검색과 링크 공유에 필요한 정보를 보강했습니다.

**Documentation**
- 설치 명령과 문서를 새 이름으로 바꿨습니다.

---

## [0.13.0] - 2026-12-24

**PR:** #331  

**New Features**
- 하루 페이지 제한에 닿으면 몇 번 더 열지 물어보고, 허락한 만큼만 1시간 동안 더 엽니다.

**Refactor**
- 동의 확인 코드 계산을 한곳으로 모으고 쓰지 않는 예시 파일을 지웠습니다.

---

## [0.12.1] - 2026-12-24

**PR:** #328  

**Bug Fixes**
- 예전에 설치한 환경에서 사진이 있는 글을 준비할 수 없던 문제를 고쳤습니다. 필요한 패키지가 없으면 설치 방법을 알려 줍니다.
- 5MB가 넘는 휴대폰 사진이 거절되던 문제와 세로 사진의 비율을 잘못 읽던 문제를 고쳤습니다.
- 글의 일부를 지우는 수정도 저장됐는지 정확히 확인합니다.
- 명령에 걸린 시간이 0초로 기록되던 문제를 고쳤습니다.

---

## [0.12.0] - 2026-12-24

**PR:** #326  

**New Features**
- 올린 글의 문장을 고칠 수 있습니다. 바뀌는 곳만 미리 보여 주고, 저장한 뒤 글 전체를 대조합니다.
- 그림을 올리기 전에 형식, 크기, 비율을 확인합니다. 아이폰 사진(HEIC)은 JPG로 바꾸고 5MB가 넘으면 줄입니다.
- 명령마다 걸린 시간과 오늘 남은 횟수를 볼 수 있습니다.

**Bug Fixes**
- 글을 올린 뒤 주소를 찾느라 1분 넘게 기다리던 문제를 고쳤습니다.
- 하루 횟수나 글을 쓰는 계정 같은 보호 설정은 사용자가 허락한 말이 있어야 바뀝니다.

**Documentation**
- 새 기능을 만드는 순서와 동의 규칙을 정리했습니다.

---

## [0.11.0] - 2026-12-24

**PR:** #321  

**New features**
- At the daily limit you are asked, and can allow one more change without changing the setting
- Your feed can be sorted into kinds of post, without ads, to see what gets reactions

**Documentation**
- The guide looks at what people write today, not only at older posts
- The README shows the logo and no progress states

---

## [0.10.4] - 2026-12-24

**PR:** #317  

**Bug fixes**
- Replying to a comment works when the post's own comment box appears late

**Documentation**
- The README shows the logo and lists replying to a comment as checked on the real site

---

## [0.10.3] - 2026-12-23

**PR:** #311  

**Bug fixes**
- Posts you say are not yours leave the learned voice at once, even when none are left
- When LinkedIn shows a robot check, the tool stops and waits instead of going on

**Documentation**
- Commenting on your own post and deleting comments are listed as checked on the real site

---

## [0.10.2] - 2026-12-23

**PR:** #301  

**Bug fixes**
- Drafts no longer add exclamation marks or emoji you never use, even before your own posts are read

---

## [0.10.1] - 2026-12-23

**PR:** #299  

**Bug fixes**
- Drafts no longer use the Korean word 직접 unless you said it yourself

---

## [0.10.0] - 2026-12-23

**PR:** #297  

**New features**
- Learns how you write from your own LinkedIn posts, so drafts sound like you
- Asks one open question first, and nothing more when you already said a lot
- Points out a wrong Korean particle after an English name

**Improvements**
- The check for AI-sounding Korean now knows how current Claude, GPT and Gemini write
- Everyday expressions people use are no longer refused in posts and comments
- Example posts are written again in plainer Korean

**Bug fixes**
- A signed-out window no longer reads as an empty profile
- Homepage captures keep to public addresses

**Documentation**
- The site shows what Linkku does, and search engines can find every language page

---

## [0.9.0] - 2026-12-23

**PR:** #278  

**New features**
- Korean posts now read like the person wrote them
- Drafts that sound like AI are caught before you see them
- Tips that make a post worth reading

**Improvements**
- Everyday words, emoji and longer posts are no longer refused

**Documentation**
- The site shows the install command for each AI tool right away

---

## [0.8.1] - 2026-12-22

**PR:** #270  

**Bug fixes**
- Undo now covers every entry that a plan added, also when two sections give their entries the same id.
- If a saved change has no undo record, nothing further is saved and you are told.

---

## [0.8.0] - 2026-12-22

**PR:** #268  

**Bug fixes**
- After cards, skills or other entries are saved or removed, a later talk no longer offers the same item again.
- The sign-in message says again that the first sign-in happens once at the computer, and the phone is enough after that.

**Improvements**
- A first talk about a profile loads less than half as much text.

---

## [0.7.6] - 2026-12-22

**PR:** #265  

**Bug fixes**
- A saved repair address can only point at your own profile or the feed, so no page that someone else notices opens without your yes.

---

## [0.7.5] - 2026-12-22

**PR:** #261  

**Bug fixes**
- The question before visiting another profile can no longer be skipped by writing the address differently.

---

## [0.7.4] - 2026-12-22

**PR:** #259  

**Bug fixes**
- The npm command names itself in usage and next-step messages

**Documentation**
- The README starts with one sentence to say to the agent

---

## [0.7.3] - 2026-12-22

**PR:** #256  

**Bug fixes**
- Posting works again after LinkedIn started sending the feed to a new address.

---

## [0.7.2] - 2026-12-22

**PR:** #252  

**Bug fixes**
- A removal code now works once and only for 24 hours, so the same yes cannot delete twice.
- Undoing a change also empties the fields that were empty before.
- The attached pictures are counted again right before a post is sent.

**Improvements**
- Opening another person's profile now asks first, because they can see the visit. The message list keeps asking every time.

---

## [0.7.1] - 2026-12-22

**PR:** #247  

**Bug fixes**
- A post or entry that was confirmed on the page is no longer reported as unknown when reading it back afterwards fails.

---

## [0.7.0] - 2026-12-22

**PR:** #243  

**New features**
- Ask to see your feed, a company page and its notices, a person's profile, or a full post.
- Search people, companies, posts, jobs, groups and events, read only.
- See invitations, connections, followed pages, saved posts and unread counts.
- The message list opens only after you agree, since it can mark a chat as read.

---

## [0.6.0] - 2026-12-22

**PR:** #241  

**Bug fixes**
- The real-account test now puts the composer's comment setting back and no longer reports LinkedIn's own dashboard counters as a change.
- On macOS the browser no longer hangs when `HOME` points somewhere else.
- `doctor` now says that presses on a local test site are not counted.

**Documentation**
- Added a page about the architecture and data formats.

---

## [0.5.1] - 2026-12-22

**PR:** #236  

**Bug fixes**
- `profile apply` works again, including headline, About and posts.
- `--resume` continues only a plan you already said yes to.
- Undo and resume no longer pick an older entry or post as the new one.
- `form press` cannot react, repost or endorse when no form is open.
- A delete is reported as done only when the post's own page says it is gone.
- Accounts whose profile address is not plain English letters can write.

---

## [0.5.0] - 2026-12-22

**PR:** #227  

**New features**
- `pro-linkedin --version` shows the installed version
- Stronger headlines on the website

**Bug fixes**
- Profile reading no longer calls sections empty by mistake
- Errors are answered clearly instead of a crash dump
- Headline check catches skills you never mentioned

---

## [0.4.2] - 2026-12-18

**PR:** #211  

**Bug fixes**
- write the README version on main, the branch GitHub shows

---


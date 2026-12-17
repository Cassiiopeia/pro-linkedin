# Changelog

Entries follow the `feat` and `fix` commits. Versions follow [SemVer](https://semver.org/).

## [0.4.1]

### Added
- After posting, the post itself is opened and its text and number of pictures are compared with your draft

## [0.4.0]

### Added
- **Posts with up to 20 pictures**, in your order, entered with one command
- Picture candidates on one numbered sheet: answer "3, 1, 5" and that is the post
- `start`: the first talk needs one command and far less reading, so the answer comes sooner

## [0.3.3]

### Fixed
- `profile read` calls Featured empty only after opening its own list

## [0.3.2]

### Added
- `profile set` also enters skills, experience, projects, education, certificates and awards
- Title, text or picture of Featured cards that are already there: several at once, one yes, with undo

## [0.3.1]

You talk, Linkku does the rest: your stories become posts, and one yes fills your profile.

### Added
- **Posts from your own stories**: tell it as it comes. `story` keeps your thoughts and scenes, looks for real moments in
  your records, asks one question when something is missing, and checks the draft against what you said
- **Only what you name changes**: every shown version is kept and can come back; sentences that went away are found before you see the text
- **One command, one yes**: `profile set` enters the banner and all Featured cards in one go, and goes on where it stopped
- Banner upload, headline and About on the real site, with undo
- `featured preview`: the whole row in one picture before it goes public; card pictures from the project or a real screen
- Projects from organizations and other people's repositories you work in
- Sign-in with Google, Microsoft, Apple or email in LinkedIn's own window

### Changed
- The first sign-in opens at once and goes straight on to what you asked for
- Card titles say the point and the product name within 27 characters, so nothing is cut

### Fixed
- `profile read` finds every Featured card and takes half the time
- Commands work without Playwright in the calling Python

## [0.2.0]

Linkku (링꾸): decorating your own profile by conversation. **Most of it has only run on a local test site.**

### Added
- `profile read` and `recommend`: what to change, one item at a time, each with its own yes; only approved items are kept
- On the real site the headline and About cannot be written: Linkku says so first, then gives the text to copy and where
  to paste it
- `profile apply`: post, award, certificate and education entries after one yes, with resume and undo data
- Banner, post card and preview pictures; level-based profile check; headline, About and post drafts with a natural-text
  check
- Your own projects from GitHub, local folders and store pages; `next` suggests one thing to add; post ideas kept for later
- Writing a headline or About from the approved list, with undo, on the local test site

### Fixed
- The first `login` opens nothing until you have heard and accepted the account risk
- A job title is not narrowed on its own, and hidden-parts or waiting-time claims are made only when known
- `status` no longer says signed in after the session is gone
- A run stopped right after the press no longer posts twice on resume
- A first write asks whose account it is; errors say what to do next; a post kept for later keeps its text and picture
- Company-internal numbers and a wish to change jobs need their own yes before they are shown

### Not tested on real LinkedIn
- `profile apply` and its read-back, every profile entry action, `profile read` of each section, sign-in from a phone,
  the banner crop on a phone, and everything listed as test site only above
- Refused on the real site until the screens are learned: headline, About, featured. Not applied at all: banner upload,
  skills, experience
- Only a text post to connections and its deletion were run on the real site (0.1.0)

## [0.1.0]

First release of the standalone skill.

### Added
- Own browser engine, Chrome window and home folder (`~/.pro-linkedin`); runs without any other tool
- Sign-in by hand, with Google or with a LinkedIn password; secrets stay in the system keychain
- Waiting for phone, passkey and LinkedIn app approval, in English and Korean
- `login` asks which account and method to use when nothing is chosen; it never picks a stored account by itself
- Actions with a preview and a confirmation code: post (audience choices), comment, reply, awards, certifications,
  profile photo, deleting your own posts and comments
- Reads: your posts, post numbers, profile viewers, notifications, awards, certifications, comments
- Real-account test mode: baseline, one connections-only test post, delete by exact id, comparison

### Fixed
- The first preview carries the User Agreement risk notice, and `doctor` no longer shows an unchosen sign-in method as
  saved
- Real-account test mode holds on the live site: inner scrolling, lazy profile sections, moving counts, the messaging
  pop-up, unsent drafts and deletion safety
- Late Discovery numbers in post statistics and the comment audience check

### Known limits
- Only a text post to connections and its deletion were run on the real site; treat other actions' first use as a trial
- Video and document attachments are not supported

# Changelog

Entries follow the `feat` and `fix` commits. Versions follow [SemVer](https://semver.org/).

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

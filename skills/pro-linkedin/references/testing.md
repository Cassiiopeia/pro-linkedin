# Testing on the user's own account

Only with the user's approval, and only through the test mode: `realtest start` (read-only baseline) → one post whose text
starts with `pro-linkedin test `, visibility and comments `connections` → `post-delete` of that exact id →
`realtest finish`, which puts the composer's audience back and compares posts (first 200 characters), profile sections
(without viewer, follower and reaction counts), awards, certifications and the audience with the baseline. Any
difference answers `baseline_differs`: stop, do not repair by guessing. Run `start` and `finish` once without a post
first: it must answer `identical` before anything is posted. If the new post's id could not be read, `realtest find`
reads it again; nothing is deleted by guess. Deleting the test's own post is always allowed, without the pacing wait.
`realtest status` shows where the test stands. Profile actions and images are refused while it runs. A composer that
holds an unsent draft is left as it is (`leftover_text`).

# Plan: Git Internals: a Quick Intro
shape: quick intro
starting point: use it at work
goal: after a bad reset, rebase or branch delete, find the lost commits in .git and get them back, knowing why they were still there
## Lessons
1. Where a commit actually lives
2. Branches are just files: refs, HEAD and the reflog
3. Getting lost work back, and when it really is gone
## Practicals
0. A commit with no git commit
1. The rescue

## Details
- slug: git-internals-intro; for: uses git daily at work, wants what's underneath, so lost work stops being scary
- lesson 1: .git/objects is a content-addressed store: blob, tree, commit; same content, same id; zlib + header
- lesson 2: a branch is a 41-byte file holding a commit id; HEAD; packed-refs; moving a ref deletes nothing; the reflog records every move
- P0 (after lesson 2): in an empty folder, build blobs, a tree and a commit with plumbing only (hash-object, update-index/write-tree, commit-tree, update-ref); predict hashes; break it: corrupt an object, read fsck
- P1 capstone (after lesson 3): from an empty folder build a small history, lose work four ways (reset --hard, deleted unmerged branch, dropped stash, git add-ed but never committed file), recover each; break it: the gc that makes one truly gone
- labs: setup L, just this computer: git + a terminal; ./lab (python3) makes an empty workspace and checks objects and refs
- language: shell only (git plumbing commands)
- verified: every command run on this Mac with Apple git 2.39.3; captures in captures/
- reviewer: course-reviewer checks each batch
- stops: after lessons 1-2 + P0; after lesson 3; after the capstone; after the whole-course review (4 sessions)

## Promises

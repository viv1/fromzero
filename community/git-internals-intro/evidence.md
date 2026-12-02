# Where each number and claim comes from

All captures: Apple git 2.39.3 on macOS 14.1, with GIT_AUTHOR_*/GIT_COMMITTER_* fixed to Ada <ada@example.com>,
2026-01-01T10:00:00Z, so hashes repeat.

# Front page
- 41 bytes: 02-head-and-branch.txt
- 40 = 41 - 1                                       the hash plus a newline

# Lesson 1
- 40 hex characters: every id in 01-hash-object.txt (ce013625030ba8dba906f756967f9e9ca394464a)
- 160 = 40 × 4                                      bits in a SHA-1 id: 4 bits per hex character
- 64 hex characters: 01-sha256.txt (sha256 id)
- 256 = 64 × 4
- 6 bytes: 01-cat-blob.txt (cat-file -s); "hello" plus a newline
- 21 bytes on disk: 01-object-size.txt (zlib-compressed "blob 6\0hello\n", 13 bytes, 01-raw-object.txt: od offset 0000015 octal = 13)
- 13 = 6 + 7                                        "blob 6" (6) + NUL (1) + content (6): 01-raw-object.txt
- 3 objects after the first commit: 01-objects-after-commit.txt (blob ce01362, tree 57e9529, commit c96d6e7)
- 1 object after git add: 01-objects-after-add.txt
- 5 objects after the second commit: 01-same-content.txt
- 2 = 5 - 3                                         the copy adds only a tree and a commit; the blob is shared (both names point at ce01362 in 01-same-content.txt)
- 2 directory characters: .git/objects/ce/0136...: 01-objects-after-add.txt
- 38 = 40 - 2                                       the file name after the two-character directory
- 1767261600: 01-timestamp.txt (Thu Jan 1 10:00:00 UTC 2026)
- 100644: 01-cat-tree.txt (a normal file); 040000 for a directory: P0-cat-root-tree.txt
- 7 characters: git log --oneline short ids in 02-log-before.txt (785c398)
- claim "a changed file changes its blob, its tree and the commit; unchanged files keep their blob": 01-change-one-file.txt (the copy keeps ce01362, the greeting file becomes 3b18e51, a new tree 775a696, the commit has parent e3c5d4b)

- 2 GB: example: the made-up video in Check yourself 1
- 20 = 160 / 8                                     raw bytes of a binary SHA-1 id inside a tree entry
- 2017: source: SHAttered, https://shattered.io/
- 1970: the Unix epoch, 01-timestamp.txt decodes 1767261600
- 10:00, 1 January 2026: 01-timestamp.txt
- 2.39: guide.toml tested; claim "SHA-256 is experimental and can't in general share work with SHA-1": source: git-init 2.39 docs (local man git-init), https://git-scm.com/docs/git-init/2.39.0

# Lesson 2
- 41 bytes: 02-head-and-branch.txt
- 40 = 41 - 1
- 3 commits: 02-log-before.txt
- HEAD~2: 02-reset-hard.txt
- 7 entries in HEAD's reflog: 02-reflog-head-after-undo.txt
- 4 entries in main's reflog: 02-reflog.txt
- 40 zeros: the first line of .git/logs/refs/heads/main, 02-reflog.txt
- claim "reset --hard only rewrote the branch file; the commit is still there": 02-reset-hard.txt (main now 8de11ef) + 02-object-still-there.txt (785c398 is still a commit). Note: feature still points at 785c398 in that repo, so the reflog is not the only thing keeping it; lesson 2 says so; lesson 3 shows a commit nothing points to.
- claim "pack-refs moves branch files into one file; git still finds them": 02-packed-refs.txt
- claim "a detached HEAD holds a commit id, not a ref": 02-detached.txt, 02-symbolic-ref-detached.txt
- main@{1}: 02-reflog.txt, 02-undo-with-reflog.txt
- 3: example: HEAD~3 in lesson 2's Check yourself 1
- claim "deleting a branch deletes its reflog file": 02-delete-branch-reflog.txt
- claim "a loose ref wins over packed-refs": 02-loose-wins.txt
- claim "a clone writes remote-tracking refs into packed-refs": 02-clone-packed-refs.txt
- claim "origin/<branch> survives the remote's delete until fetch --prune": 02-remote-deleted-prune.txt
- claim "reflogs are never pushed or fetched": source: git-reflog docs, https://git-scm.com/docs/git-reflog ; 02-clone-reflog.txt shows the clone has only its own clone: line
- 2 (2.hours.ago): example: syntax from gitrevisions, https://git-scm.com/docs/gitrevisions
- 1 (main@{1}), 0 (main@{0}), 6 (HEAD@{6}): 02-reflog.txt, 02-reflog-head-after-undo.txt
- detached HEAD at 785c398: 02-detached-after-undo.txt (taken after the undo, as the page orders it)

# Practical 0
- blob ce01362 / tree 57e9529 same as lesson 1, in a new repo: P0-hash-object-w.txt, P0-write-tree.txt vs 01-cat-tree.txt, 01-cat-commit.txt
- exit 3 (corrupt) / exit 2 (missing) / exit 0 (clean) / exit 128 (cat-file): P0-break-corrupt.txt, P0-break-missing.txt, P0-fsck-clean.txt, P0-walk-*
- 100644 in the update-index cacheinfo argument: P0-write-tree.txt
- stage 0: P0-write-tree.txt (ls-files --stage)
- 22b548d, 1d8b58e: P0-walk-reflog.txt (the walk's own commit ids; the reader's differ, and the page says so)
- 11 checks: P0-walk-check-after.txt (11/11)
- claim "a packed object is restored with cat-file blob | hash-object -w, after removing the damaged file": P0-repair-from-clone.txt, P0-repair-corrupt-from-clone.txt (without rm, fsck still exits 3; after rm, 0)
- claim "git commit may start git gc on its own": source: git-gc docs, https://git-scm.com/docs/git-gc ("check whether the repository has grown substantially ... and if so run git gc automatically")

# Lesson 3
Lesson 3's repo has its own ids (files named a.txt, not lesson 2's): one e7488a1, two 785785b, three 3411c6e (03-reset-lost.txt). 03-gc-real-dates.txt is run WITHOUT fixed dates (ids 131f58f/01d376b/1edeef9), because with the fixed 2026-01-01 dates the reflog entries are already 11 months old and a plain gc expires them (03-gc-keeps-recent.txt shows an empty reflog after the first gc).
- 90 days: source: man git-config 2.39, gc.reflogExpire "defaults to 90 days"; https://git-scm.com/docs/git-config/2.39.0
- 30 days: source: man git-config 2.39, gc.reflogExpireUnreachable "not reachable from the current tip; defaults to 30 days"
- claim "for HEAD's reflog, reachable means from any branch or tag": source: git v2.39.0 reflog.c, reflog_expiry_prepare: is_head(refname) selects UE_HEAD, whose tips come from for_each_ref(push_tip_to_list), i.e. every ref; https://github.com/git/git/blob/v2.39.0/reflog.c; P1-walk-t6-reflog.txt (after the expire HEAD still has commit: f1 / commit: f2, which only feature reaches)
- 2 weeks: source: man git-gc 2.39, --prune "Prune loose objects older than date (default is 2 weeks ago, overridable by the config variable gc.pruneExpire)"; https://git-scm.com/docs/git-gc/2.39.0
- 6700: source: man git-config 2.39, gc.auto "The default value is 6700."
- 50: source: man git-config 2.39, gc.autoPackLimit "The default value is 50."
- 3 weeks: example: the made-up rebase in Check yourself 1
- 2.41: source: Git 2.41 release notes, cruft packs made the default for gc; https://github.blog/open-source/git/highlights-from-git-2-41/
- 2.39: source: guide.toml tested = git 2.39.3; gc.cruftPacks "The default is false." in man git-config 2.39, https://git-scm.com/docs/git-config/2.39.0
- 2 parents of a stash commit: 03-stash.txt (cat-file -p stash@{0}: parent 3411c6e, parent 5622c56; show --stat: Merge: 3411c6e 5622c56)
- 6 unreachable objects, 1 dangling: 03-reset-lost.txt (fsck --unreachable --no-reflogs lists 6; fsck --no-reflogs prints one dangling commit 3411c6e)
- 2 commits = three and two in that list: 03-reset-lost.txt
- 9 objects packed, 0 loose: 03-gc-real-dates.txt (count 0, in-pack 9 after the first gc) and 03-packfiles.txt (verify-pack: non delta: 9 objects)
- 6 loose, 3 packed after expire + gc: 03-gc-real-dates.txt (count 6, in-pack 3)
- 6 = 9 - 3                                         the objects only three and two used: 2 commits, 2 trees, 2 blobs (03-reset-lost.txt lists the same 6 kinds)
- 3 = the objects of commit one still reachable from main (commit, tree, blob): 03-gc-real-dates.txt in-pack 3
- exit 128: 03-gc-prune-now.txt, 03-gc-real-dates.txt
- HEAD@{1}: 03-reset-lost.txt, 03-branch-D.txt
- 0 (stash@{0}): 03-stash.txt; 1 (stash@{1}): 03-stash-reflog.txt
- claim "plain fsck --unreachable doesn't list commits a reflog still holds": 03-reset-lost.txt (prints nothing; with --no-reflogs it prints 6 lines)
- claim "dangling = an unreachable tip; its parents are unreachable but not dangling": 03-reset-lost.txt (785785b unreachable, not dangling; 3411c6e dangling); stash: 5622c56 unreachable, 0fd67c5 dangling (03-stash.txt)
- claim "branch -D deletes the branch's reflog; HEAD's reflog keeps the commits made on it": 03-branch-D.txt (ls .git/logs/refs/heads shows only main; HEAD@{1} 24b6130 commit: f2)
- claim "branch -D prints the id it had": 03-branch-D.txt "Deleted branch feature (was 24b6130)."
- claim "the stash list is refs/stash's reflog": 03-stash-reflog.txt (git reflog stash = git stash list; .git/logs/refs/stash has 2 lines)
- claim "a dropped stash is found with fsck --unreachable, even without --no-reflogs": 03-stash.txt
- claim "stash apply <id> brings back both the edit and the staged new file": 03-stash.txt (status --short: modified a, added b)
- claim "an added-never-committed file comes back as a dangling blob in .git/lost-found/other, without its name": 03-added-not-committed.txt
- claim "only the git add-ed version comes back; later unstaged edits are gone": 03-added-then-edited.txt (blob holds "v1 added" only)
- claim "edits never git add-ed make no object, so nothing finds them": 03-unstaged-gone.txt (count-objects identical before/after the edit; fsck --lost-found prints nothing)
- claim "gc packs objects a reflog still holds; after the reflog entry expires, a plain gc keeps the commit as a loose file; gc --prune=now removes it": 03-gc-real-dates.txt
- claim "after the prune, git can't read or reset to the id": 03-gc-prune-now.txt (fatal: git cat-file: could not get object info; fatal: Could not parse object)
- claim "gc runs reflog expire itself": 03-gc-keeps-recent.txt (old-dated entries gone after a plain gc); source: man git-gc 2.39 (DESCRIPTION: "pruning reflog" is among the housekeeping tasks gc runs)
- claim "the branch's reflog shows rebase (finish); the line below it is the pre-rebase tip; HEAD's has rebase (start)/(pick)": 03-rebase-reflog.txt
- claim "stashing adds only a reset: moving to HEAD line to HEAD's reflog, not the stash id": 03-stash-not-in-head-reflog.txt
- claim "the 2 weeks count from the object file's age; once the files are older, the plain gc that runs after the reflog line expires deletes the commit": 03-gc-old-objects.txt (files touched to 2026-01-01, expire + plain gc: cat-file fails, exit 128); source: man git-gc 2.39 "Prune loose objects older than date"
- claim "the gc that expires the line can delete them in the same run": 03-gc-old-objects.txt
- claim "for a packed object the 2 weeks count from the pack's age; each gc rewrites the pack; with frequent gc the protections mostly add up, with no gc in between they overlap": source: git 2.39.0 builtin/pack-objects.c, loosen_unused_packed_objects() loosens an unreachable packed object with force_object_loose(&oid, p->mtime) (the pack's mtime) and skips it when p->mtime is older than --unpack-unreachable, https://github.com/git/git/blob/v2.39.0/builtin/pack-objects.c; man git-repack 2.39 -A "any unreachable objects in a previous pack become loose ... pruned according to normal expiry rules", https://git-scm.com/docs/git-repack/2.39.0; consistent with 03-gc-real-dates.txt (packed by the first gc, left loose by the second because the pack was minutes old)
- January: 03-gc-old-objects.txt (touch -t 202601010000)
- claim "the 30 days count from when each line was written": 03-rebase-reflog.txt (topic@{1}: commit: t1 is the commit's own line); source: man git-config 2.39 gc.reflogExpireUnreachable "removes reflog entries older than this time"
- claim "git gc --auto runs after some commands": source: man git-gc 2.39 (quoted)
- claim "plain stash apply restores new files staged; --index restores the rest of the staged state": 03-stash.txt (the new file comes back as A); source: git-stash docs, https://git-scm.com/docs/git-stash

# Practical 1
- claim "the design run used the real clock, so its ids differ from the lessons and the reader": P1-history.txt (a2e7ddb three, not lesson 3 ids)
- 6 objects that --no-reflogs lists (2 commits, 2 trees, 2 blobs): P1-reset-fsck-noreflogs.txt
- claim "plain fsck --unreachable prints nothing after the reset": P1-reset-fsck.txt (header line only)
- HEAD@{1}: P1-reset-reflog.txt, P1-branch-reflog.txt
- claim "-d refuses the unmerged branch, -D deletes it and prints its id": P1-branch-refused.txt, P1-branch-force-delete.txt
- claim "the branch's reflog goes with it, HEAD's has f1 and f2": P1-branch-logs.txt (only main), P1-branch-reflog.txt
- 2 unreachable commits after the drop (the stash and its index commit): P1-stash-fsck.txt, P1-stash-which.txt (WIP on main / index on main)
- claim "git stash store puts the dropped stash back in git stash list": P1-stash-store.txt
- claim "the stored stash holds the edit and the staged new file": P1-stash-show.txt, P1-stash-tree.txt
- claim "the added-then-reset file is one dangling blob in .git/lost-found/other": P1-lost-found.txt, P1-lost-found-other.txt, P1-notes-back.txt
- 27 objects in the pack after the first gc: P1-gc1.txt (in-pack: 27) = 3 commits one-three × 3 objects (9) + f1, f2 × 3 (6) + stash: 2 commits, 2 trees, 2 blobs (6) + Recover notes × 3 (3) + doomed × 3 (3)
- 27 = 9 + 6 + 6 + 3 + 3
- 24 = 27 - 3
- 3 objects of doomed (commit, tree, blob) left loose after expire + gc: P1-expire-count.txt (count: 3, in-pack: 24)
- claim "doomed survives the first gc (reflog) and the expire + gc (younger than 2 weeks), not gc --prune=now": P1-gc1-still.txt, P1-expire.txt, P1-prune.txt
- claim "the rescued stash and feature survive the expire and both gcs": P1-stash-survives.txt, P1-after-prune.txt (fsck --unreachable --no-reflogs prints nothing)
- 2 weeks: gc.pruneExpire; source: https://git-scm.com/docs/git-gc/2.39.0
- claim "the expire removed the doomed lines and kept HEAD's commit: f1 / commit: f2 lines, which feature reaches": P1-walk-t6-reflog.txt; P1-stash-survives.txt

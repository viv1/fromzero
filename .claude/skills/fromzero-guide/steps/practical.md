# fromzero-guide: writing a practical

Part of the `fromzero-guide` skill (read before the batch's first practical). The rest of the skill's rules still apply.
Paths such as `assets/` and `templates/` are in `.claude/skills/fromzero-guide/`.

## Writing practicals

- Requirements, not answers: names, labels, versions, ports; the hint gives the shape; the solution is hidden in `<details>`.
- **Set up each thing in the practical that first uses it.** P0 sets up only what P0 and the next practical need; a
  later practical adds its own piece (a published port, a library, a second container) where it starts using it.
  Every extra piece in P0 is one more thing that can fail before the learner has seen the topic. Publish a port
  only when something outside the container connects to it, and give the "port already taken" way out right there.
- Explain every non-obvious command or flag in a table or a one-line "*Why:*".
- At least one **Predict first** and one **Break it** per practical, with real error messages and the order to
  investigate in. Always tell the learner to put their files back in sync with the live system.
- **Code in the course's language**: solutions, given files, error messages and tracebacks are real output from that
  language's toolchain, which must be installed here to verify them (if it isn't, say so and ask before installing).
  Use the language's ordinary tools (its package manager, test runner, formatter) and pin their versions in P0. The
  checker stays a python3 script: it runs the learner's code as a command (`go run .`, `node search.js`, `cargo run`)
  against a small contract (arguments or stdin in, stdout out) that P0 states, with a time limit.
- Given app code (capstone etc.): standard library where possible, configurable port/env, a health endpoint that
  reflects dependencies. Files a practical hands out live next to its README (or in `tools/`); the book serves
  them, so the practical says `curl -fo <dest> http://localhost:8800/<slug>/labs/lab-NN-x/<file>`. Write
  `http://localhost:8800` exactly like that, whatever port you're serving on: the book replaces it with the address
  the reader has it open at, so it works on any port.
- **The lab script, `tools/lab`** (`templates/lab.example`): the same name and verbs in every course, so the learner
  learns them once and spends attention on the topic, not on plumbing. P0's first task downloads it
  (`curl -fo lab http://localhost:8800/<slug>/tools/lab && chmod +x lab`); after that, pages only say `./lab ...`:
  - `./lab setup pN`: everything pN needs that **isn't its topic**: given files (`fetch`: never overwrites the
    learner's copy), a container, sample data. It is quiet by default: one plain line per step ("✓ Postgres 19.0 in a
    container named explain-db", "✓ shop data loaded: 200,000 customers (62 s)"; before a slow step, how long it
    takes), and a last line with the one command the learner uses next. Every command and its full output go to
    `lab.log` in the workspace, `-v` shows them live, and a failing step prints its command and its output's last
    lines: nothing is hidden, it's just not in the way. Decide per course, in the plan, what is plumbing and what is the lesson: in a deep
    dive on EXPLAIN the Postgres container is plumbing (`./lab setup p0` starts it); in a course where building the
    environment is the topic (P0 and P1 of a full course), setup only fetches files and the learner types the rest. A
    command the learner will need again on their own (`docker exec -it <name> psql`) is run by setup *and* explained
    on the page. **Setup never does a task the practical teaches**, and never what an earlier practical taught.
  - `./lab check pN`: the checker: `check(ok, msg, hint)`; read-only; checks objects AND behaviour (e.g. make a
    request and expect 401; read data back). A copy that doesn't know pN yet says `./lab update`.
  - `./lab reset pN`: a clean start at pN after a Break it gone too far, a skipped practical or a month away. It asks
    first, removes only what the course's practicals made, never the learner's files: setup labels what it
    creates (`--label fromzero.course=<slug>` on containers and volumes; `docker run -v name:/path` makes an unlabelled
    volume, so setup runs `docker volume create --label …` first, and refuses to build on an unlabelled volume of the
    same name), and reset refuses anything without that label
    (a container the learner pointed it at by name could be their own). On a refusal it says what it found and
    that it won't remove it, and the way out: remove it yourself if it's this course's (one made by hand before the
    lab script, without the label), or rename it and run `./lab setup p0`, then
    replays `SOLUTIONS` for the earlier practicals: their solutions' commands **copied from the pages**, in order.
    Practicals whose topic is building the lab by hand are before `FIRST_RESETTABLE`; reset says to redo them.
  - `./lab update`: replaces itself from `SELF_URL` (where the book serves `tools/lab`). Practicals never tell the
    learner to download anything again.
  - `./lab` alone lists the practicals and which verbs each has.
  - On the page, a setup step shows the command, the few lines it prints, and only what the learner needs from it
    for the topic ("fixed seed: your rows match the lessons"). What setup did and why (the container, volume, mount,
    that it's safe to run again) goes in one collapsed `<details><summary>What setup did</summary>`, together with
    taking its commands apart; never explain it twice.
- Lima specifics (setup V: mounts, `user-v2`, the home-directory link, NAT addresses): `templates/lab-setups.md`.

## Lab setup conventions (from "Lab setups" in `intake.md`)

Conventions that make one course text work on every setup:
- **One workspace** `~/<ws>` on the learner's computer, the source of truth for everything they write. D, M: a bind
  mount at the same path (`-v "$HOME/<ws>:$HOME/<ws>"`) plus `~/<ws>` linked inside. V: Lima's mount (below). R: rsync.
- **`./on <machine> [command]`**, a 5-line script the learner writes in P0: no command opens a shell there, in
  `~/<ws>`; a command runs it there. Practicals say `./on kf2 sudo bash ./prep.sh`, never `limactl shell` / `ssh` /
  `docker exec` directly. Commands whose output must land in the workspace run from the learner's computer:
  `./on n1 some-tool --print-id > id.txt`.
- **R only: `./push`** (rsync to every machine; script in `templates/lab-setups.md`). Every practical that
  changes files ends with "push". Never `--delete`, and anything programs write **on** a machine goes to `~/<ws>/out/`
  (excluded), never next to the learner's files, or the next push overwrites it.
- **`./lab check`** detects the setup (`templates/lab.example`: `setup()`), runs host-side checks on the learner's
  computer through `on`, and in R compares a checksum of the workspace on each machine with the local copy, so
  "forgot to push" is a FAIL whose hint is `./push`.

## Walking and checking a practical (from "Verify, don't trust memory")

- **Walk every practical as the learner will, from nothing, with the `lab-walker` agent** (Agent tool,
  `subagent_type: "lab-walker"`, and `model:` set to `[write] walker_model` when it's set; otherwise the agent runs on Sonnet). Give it the
  kit's absolute path, the course folder, the practical, a capture prefix (`41-walk-p1`) and its scratch names
  (`<kit>/.fz/scratch/<slug>/walk-p1/` written out absolute, `fzv-<slug>-walk1-<what>`, a free port). It walks in its own context, saves every output to `captures/` and
  reports only what differs from the page, so the setup output and re-runs never fill this session. Fix what it
  reports (the page, or the lab script). Walk it yourself only when the agent isn't available.
- **Walk again at most once per practical** in a batch, and only when a fix changed a command, an expected output, a
  file the reader uses, a check or the lab script. A wording-only fix needs no rewalk (lint covers it),
  and neither does putting the walk's own captured output on the page. Make every fix
  the walk and the reviewer asked for first, then rewalk once. (A walk that was itself done wrong, such as
  captures that don't show the commands really run, doesn't count: repeat it once.) If the second walk still finds
  something, fix it, then start a fresh setup, bring it to that point (`./lab reset pN`, the earlier tasks) and run
  and capture only the affected steps and what depends on them, including `./lab check` when the check or anything
  it tests changed. No third walk. Say in the batch report, and in `## Progress`, which practical wasn't walked in
  full after its last fix, and why; the final check, if it runs, walks it.
- These walks test the commands and outputs; the other verbs (`setup` again, `reset`, `update`, the unlabelled
  lookalike) and a walk of the text exactly as published come once, in the final check (`steps/review.md`).
  A load-bearing time, or count that depends on timing (one a conclusion or a check rests on), is never one run's
  value on the page: the walker runs that step three times; give the range or what to compare. An illustrative
  one is worded as this run's ("in this run, 486 were missing"). See "Spend measuring effort" in the skill.
  What a walk must be: A long-running instance you measure lessons on
  remembers what you did to it (warm caches, pages already changed, objects left over), and the learner's doesn't.
  So once a practical is written, follow it start to finish on a fresh setup: a new container, VM or folder under
  scratch names, the same image or release, then its tasks in order with exactly the commands the page gives,
  including the Break it and `./lab check`. Every "you'll see" output in a practical, and every value its text tells
  the reader to look for (`hit=13`, a `dirtied=` count, a row count), comes from that walk-through's captures. Where
  it differs from what the lessons measured, the practical says what may differ ("hit + read = 13") rather than
  quoting one run's split. A later practical starts where the earlier ones left the learner: its walk begins on a
  new setup where you first replay the earlier practicals' solutions exactly as written, with `./lab reset pN`
  (so the walk tests the learner's reset too), never on an instance you have measured lessons on or experimented with. Tell the
  user, in the batch report, which practicals were walked through this way.
- The verbs must hold up (the final walk tests them): `setup` on a fresh workspace (and again, keeping the
  learner's files), `update`, `reset` from a state with leftovers (a Break it left broken), and `reset` against a
  lookalike without the course's label (e.g. a plain `docker run` of the same image under the course's container
  name): it must refuse and remove nothing.

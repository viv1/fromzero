# fromzero-guide: intake, plan and scaffold

Part of the `fromzero-guide` skill (steps 1–2, new courses only). The rest of the skill's rules still apply.
Paths such as `assets/` and `templates/` are in `.claude/skills/fromzero-guide/`.

## Shapes and sizes

Three shapes, chosen in the intake (below). Title and slug follow the shape. The title always names the technology,
since it's all a reader sees on the guides page: "Postgres: Reading EXPLAIN in Depth", not "Reading EXPLAIN in Depth". Practical counts include P0 and the
capstone.

**One practical per two lessons.** Pair each two neighbouring lessons whose mechanisms one practical can exercise;
the practical comes after the second, and the capstone pairs with the last two (or the last one, when the count is
odd). Hands-on work in one practical that ties two lessons together teaches more than two small ones, and it halves
the setup, the walking and the reading of instructions. A lesson whose mechanism can't share a practical with its
neighbour (it needs a different setup, or the practical would pass the word limit) may get its own: the plan
says why, in one line under `## Practicals`: `- Own practical: lesson N, because <why>` (lint warns when the count is off, and doesn't fail on it). The first lesson of a pair ends with "Try it" pointing ahead ("Practical N, after lesson
N+1, has you …"); that's a promise, recorded like the others. P0 is the first of them, not a separate warm-up: it
starts by getting the lab (`./lab setup p0`, or building it in a full course), then the tasks of its two lessons.
So the counts below follow from the lessons (P0 after lesson 2, the capstone last):

| Shape | Size | Arc | Title, slug |
|---|---|---|---|
| **Quick intro** | 3 lessons, 2 practicals | why it exists → the mental model → the 2–3 things you do most → P0 after lesson 2, a small capstone after the last. Go deeper kept light | "Postgres: a Quick Intro", `postgres-intro` |
| **Deep dive on one part** | 4 lessons, 2 practicals | 1 the problem this part solves and the idea of its solution (plain words, an animation of the situation), then what it depends on (only those concepts, briefly) → 2 lessons on the part's mechanisms at production depth (internals, edge cases, failure modes, real numbers, links to source and design documents) → "in production" (operating it, debugging it, the gotchas). P0 (after lesson 2) gets a working environment in one step, `./lab setup p0`, and spends the rest on the topic: at most 5 tasks, its Break it about the topic (not about Docker or the install); setup tricks go in a Go deeper. The capstone, after "in production", covers lessons 3–4, with a Break it, built around the learner's goal (a fifth lesson, a third mechanism, adds a practical after lessons 3–4, with a Break it; the capstone then follows lesson 5) | "Kafka ACLs in Depth", `kafka-acls-deep` |
| **Standard full course** | 8 lessons, 4 practicals | 1 why it exists → 2 architecture → P0 and P1 build the environment by hand → one core concept per lesson, a practical after each two → "putting it together" + capstone → "what really happens when you run <the main operation>" (traces the whole system) | "Postgres from Zero", `postgres-zero` |

**Size.** Plan the shape's lesson count. One more or one fewer when the topic needs it (a mechanism that won't fit,
or one too few to fill a lesson), with the reason in the plan preview, so the user approves it before anything is
written. When the user asks for more lessons (in the request, the form's Other box, or at "Change something"),
plan the size they ask for, with no upper limit. Either way, `plan.md` keeps the reason as a line under `## Lessons`:
`- Size: 12 lessons, because <why, or "the user asked">`.

Whatever the shape, the learner's goal sentence (if they gave one) decides what the capstone builds and which
mechanisms get the most room.

## Step 1. Intake

1. **Intake: a short form, then the plan, before anything is written.**
   - Read the `[learner]` section of `my-guides/config.toml` (saved answers: language, OS, RAM, Docker, labs,
     machines, background; empty or commented out means "ask"). Never ask what it answers. Read nothing else yet:
     the form comes first.
   - **One form** with the AskUserQuestion tool: always these questions, in this order. Options keep the order
     given here (so the form looks the same every time); mark the recommended one "(Recommended)" where it stands
     rather than moving it first. Question text is just the question: no notes about other folders or earlier
     attempts (say those in plain text before the form, if at all).
     1. **What kind of course**: Quick intro (3 lessons) · Deep dive on one part (4 lessons) · Standard full course
        (8 lessons); each option's description adds "or say how many you want". Recommend the deep dive
        when the request names a part of something ("kafka acls", "postgres vacuum"), else the full course.
     2. **Where are you starting**: new to it · used it a bit · use it at work.
     3. **Language** for the code in the practicals: the saved one, else Python first; skip this question when the
        topic fixes the language (a Rust course is in Rust).
     4. **Where the labs run**: the setup you recommend for this topic first (see "Lab setups"), then the others
        that work for it; skip it when only one makes sense. Before asking, check which work on this computer
        (`docker info`, `limactl --version`), and say in each option's description whether it's ready ("Docker:
        not running here: install or start it before the first batch").
        Every number in the course comes from running it here, so a choice that isn't ready blocks writing.
   - **Then a second, short form** (AskUserQuestion again, never a question in plain text), fitted to the answers:
     - **What you want to be able to do at the end** (always): 3 concrete goals for this topic at this shape and
       starting point, each a sentence the learner might say ("take a slow query from my app's logs and say why it's
       slow and what would fix it"), the most useful one first and marked "(Recommended)", then **No particular
       goal**. The form's own "Other" box is where they write their own sentence; don't add an option for it.
     - Only when needed, in the same form: which part (a deep dive whose part wasn't named), how many machines and
       their names (own machines), OS / RAM / Docker (not saved and needed for the lab choice). fromzero supports
       macOS and Linux only: on Windows, say so plainly rather than writing Windows instructions.
   - **Show the plan** as text: title and slug, who it's for, shape, the number of lessons (and why, when it isn't
     the shape's) and of batches and sessions it means (the capstone's ends with a whole-course review; with `[write] final_check` on, or if they ask, also the final check: a last walk of every practical as published, 20-60 minutes more on a heavy lab, which `./fz share` requires), the outline (each lesson's title; each
     practical's title and one line "you build…"), the capstone, the lab setup and what to install (and, when it isn't ready on this computer, what to install or start before you can write, as the first thing in the plan), what `./lab setup`
     does for the learner and what they type themselves, the language,
     what you'll verify by running it, whether a second reader checks each batch, and where you'll stop for them to
     read (from `[write]` `batches`, e.g. "after lessons 1–2 and P0, then after lessons 3–4, then after the capstone and
     its final check"; the user can
     change both here for this course). Then ask with AskUserQuestion: **Create it** · **Change something** ·
     **Cancel** (Change something's description: "e.g. more or fewer lessons"), plus whether to save the answers that apply to every course in `[learner]` (uncomment and set the
     lines, keep the file's comments). Change something: ask what, update the plan, show it again.
   - Pick a slug no course in `my-guides/` or `samples/` has (another session may be writing one at the same time:
     look again just before you create the folder, and choose another slug if it appeared).
   - Nothing is created before "Create it". Then write the plan as shown to `plan.md`, in this form (`./fz lint`
     reads the `shape:` line and the two numbered lists; keep the rest of what you showed below them):
     ```markdown
     # Plan: Reading EXPLAIN in Depth
     shape: deep dive
     starting point: used it a bit
     goal: take a slow query from my app's logs and say why it's slow and what would fix it
     ## Lessons
     1. Why a query is slow
     2. Reading a plan
     ## Practicals
     0. Your Postgres
     1. Where the time goes, and why
     ```
     When the outline changes later (the user asks, a lesson splits), change `plan.md` first.

2. **Scaffold, then read the sample**: create the directories; copy `assets/*` → `chapters/_shared/`. Then read
   the sample course's front page (`samples/binary-search-intro/README.md`), one lesson
   (`chapters/02-the-window/concepts.md`) and one practical (`labs/lab-00-your-binary-search/README.md`). They're a
   finished example of the format: match their tone, length and page structure, not their topic, their shape or
   their lab setup. For the lab script, follow `templates/lab.example` and `templates/lab-setups.md`; read the sample's `tools/lab`
   when this course uses setup L (just this computer, like the sample), for how it runs the learner's code, or
   `samples/redis-persistence-deep/tools/lab` when it uses Docker, for the labelled containers and volumes.
   When you tell the user, call it "the sample course".

## Lab setups (decide in step 1; P0 and the checker are written for the choice)

Where the learner's lab runs. Pick by what the topic needs, recommend one, and let the learner choose
(`templates/lab-setups.md` has the building blocks for each: P0 skeleton, the `on` and `push` scripts, checker detection).

| Setup | Use it when | What the learner has |
|---|---|---|
| **L. Just this computer** | the topic needs only a language runtime or a tool: algorithms, a language, git, regex | the runtime (e.g. Python 3.9+) in a workspace folder; no `on` script; the checker imports and runs their code in a subprocess with a time limit, so an endless loop is a FAIL, not a hang |
| **D. Docker: app containers** | the topic is the software itself, not machines (SQL, Redis commands, an API, a framework) | official images (`postgres:17`, `redis:8`), `docker run` / compose they write themselves |
| **M. Docker: machine-like containers** | the topic needs several Linux "machines" with services, users and files, but not their kernel or hardware (most clustered software: install by hand, configure, systemd, kill a node) | Ubuntu containers running systemd, one per node, on one Docker network |
| **V. VMs** (Lima, Multipass) | the topic needs a real kernel: sysctl, kernel modules, firewalls/iptables, disks and mounts, networking between interfaces, kubeadm, real memory limits | one VM per node |
| **R. Their own machines** | they have spare PCs, Raspberry Pis, cloud or home-lab VMs, and want the real thing | N Linux machines reached by `ssh` from their computer |

**Pick the lightest setup that teaches the topic**: L when no infrastructure is involved, else Docker (D, else M): lighter, faster to reset, the same on macOS and Linux. Use V only when
a practical needs something a container can't give (list those practicals to the user when you recommend V). Offer R
whenever the learner says they have machines; ask **how many (N)** and design around it. If the topic needs more nodes
than they have, offer mixing (the rest as M or V) or several roles per machine (own ports and data directories), and
say what that hides (one failure takes out several "nodes"). A course may support more than one setup when the
differences stay inside P0, the `on` script and the checker; mark any practical that only works on some setups.

Machine-like containers (M) have limits the course must respect (kernel settings are the host's, `--memory` can be
ignored, privileged means trusted): `templates/lab-setups.md`, section M, lists them with the verified flags.

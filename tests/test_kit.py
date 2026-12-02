"""Fast checks of the kit's own logic: ./fz test (or python -m unittest discover -s tests).
No network, no Claude, no Docker; everything temporary goes in a temporary folder."""
import io
import json
import inspect
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fromzero import build, cli  # noqa: E402


class Samples(unittest.TestCase):
    def test_every_sample_lints_clean(self):
        for d in sorted((ROOT / "samples").iterdir()):     # the folder itself: a my-guides/ copy of the same name
            if d.is_dir():                                  # would hide it from `./fz lint <slug>`
                r = subprocess.run([sys.executable, "-m", "fromzero", "lint", "--dir", str(d)], cwd=ROOT,
                                   capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=str(ROOT)))
                self.assertEqual(r.returncode, 0, f"{d.name}:\n{r.stdout}{r.stderr}")

    def test_eval_cases_still_apply(self):
        """Each planted mistake's text is still in its sample exactly once (a sample edit can break a case)."""
        for f in sorted((ROOT / "evals" / "cases").glob("*.json")):
            case = json.loads(f.read_text())
            for p in case.get("plant", []):
                text = (ROOT / case["base"] / p["file"]).read_text()
                self.assertEqual(text.count(p["old"]), 1, f"{f.name}: {p['file']}")


class Progress(unittest.TestCase):
    def test_next_steps_lists_only_unfinished_courses(self):
        with tempfile.TemporaryDirectory() as t:
            mine = Path(t)
            (mine / "a").mkdir()
            (mine / "a" / "plan.md").write_text("# a\n## Progress\n- done: l1\n- next: /fromzero-guide continue a (l2)\n")
            (mine / "b").mkdir()
            (mine / "b" / "plan.md").write_text("## Progress\n- next: none: the course is complete\n")
            (mine / "c").mkdir()
            (mine / "c" / "plan.md").write_text("# no progress yet\n- next: not in a Progress section\n")
            with mock.patch.object(build, "MINE", mine):
                self.assertEqual(build.next_steps(), [("a", "/fromzero-guide continue a (l2)")])


class Renamed(unittest.TestCase):
    def test_old_command_names_in_progress_still_work(self):
        with tempfile.TemporaryDirectory() as tmp:
            mine = Path(tmp)
            (mine / "old").mkdir()
            (mine / "old" / "plan.md").write_text("## Progress\n- next: /from-zero-guide continue old (lesson 3)\n")
            with mock.patch.object(build, "MINE", mine):
                self.assertEqual(build.next_steps(), [("old", "/fromzero-guide continue old (lesson 3)")])

    def test_old_names_become_new(self):
        self.assertEqual(build.current_names("run /guide-fix, then /from-zero-fix, then /from-zero-guide"),
                         "run /fromzero-fix, then /fromzero-fix, then /fromzero-guide")


class TestedOn(unittest.TestCase):
    def test_platform_name(self):
        cases = {"macOS 14.1, Apple M3 Pro": "macOS", "Debian GNU/Linux 13 (trixie), Raspberry Pi 4": "Linux (Raspberry Pi)",
                 "Ubuntu 22.04, 4 cores": "Linux", "Windows 11 with WSL 2": "WSL", "": "", None: "",
                 "FreeBSD 14, amd64": "FreeBSD 14"}
        for machine, want in cases.items():
            self.assertEqual(build.platform_name(machine), want, machine)

    def test_where_tested(self):
        self.assertEqual(build.where_tested({}), "")
        self.assertEqual(build.where_tested({"machine": "macOS 15", "date": "2026-11-26", "tested": ["Redis 8.1"]}),
                         "tested 2026-11-26 on macOS 15 · with Redis 8.1")


class Upstream(unittest.TestCase):
    def test_github_remote_forms(self):
        from fromzero.server import github_repo
        for url in ("git@github.com:o/r.git", "https://github.com/o/r", "https://github.com/o/r.git\n",
                    "ssh://git@github.com/o/r.git"):
            self.assertEqual(github_repo(url), "https://github.com/o/r", url)
        self.assertIsNone(github_repo("https://gitlab.com/o/r"))


class Clean(unittest.TestCase):
    def test_deletes_only_named_scratch_folders(self):
        with tempfile.TemporaryDirectory() as t:
            scratch = Path(t) / "scratch"
            (scratch / "course-a" / "x").mkdir(parents=True)
            (scratch / "course-b").mkdir()
            outside = Path(t) / "keep"
            outside.mkdir()
            with mock.patch.object(build, "SCRATCH", scratch), redirect_stdout(io.StringIO()) as out, \
                 mock.patch.object(cli, "course_leftovers", return_value={}):
                cli.cmd_clean(["course-a", "../keep", "nope", "--yes"])
            self.assertFalse((scratch / "course-a").exists())
            self.assertTrue((scratch / "course-b").exists())
            self.assertTrue(outside.exists())
            self.assertIn("skipped '../keep'", out.getvalue())

    def test_leftovers_go_to_the_longest_matching_course_and_a_learners_container_is_not_one(self):
        names = {("ps", "-a"): "fzv-pg-explain-in-depth-db\nfzv-pg-explain-x\nexplain-db\nother",
                 ("volume", "ls"): "fzv-pg-explain-in-depth-data\nexplain-data", ("network", "ls"): "bridge"}
        def run(cmd, **kw):
            return subprocess.CompletedProcess(cmd, 0, names[tuple(cmd[1:3])] if cmd[1] == "ps" else names[tuple(cmd[1:3])], "")
        with mock.patch.object(shutil, "which", return_value="/x/docker"), mock.patch.object(subprocess, "run", run):
            left = cli.course_leftovers(["pg-explain", "pg-explain-in-depth"])
        self.assertEqual(left["pg-explain-in-depth"], [("container", "fzv-pg-explain-in-depth-db"), ("volume", "fzv-pg-explain-in-depth-data")])
        self.assertEqual(left["pg-explain"], [("container", "fzv-pg-explain-x")])

    def test_clean_asks_first_and_never_removes_without_an_answer(self):
        with tempfile.TemporaryDirectory() as t:
            scratch = Path(t) / "scratch"
            (scratch / "course-a").mkdir(parents=True)
            with mock.patch.object(build, "SCRATCH", scratch), redirect_stdout(io.StringIO()), \
                 mock.patch.object(cli, "course_leftovers", return_value={}), mock.patch.object(sys.stdin, "isatty", return_value=False):
                with self.assertRaises(SystemExit):
                    cli.cmd_clean(["course-a"])
            self.assertTrue((scratch / "course-a").exists())


    def test_finds_and_stops_only_what_a_course_left_running(self):
        with tempfile.TemporaryDirectory() as t:
            scratch = Path(t).resolve() / "scratch"
            (scratch / "course-a" / "m1").mkdir(parents=True)
            (scratch / "course-a-deep").mkdir()
            def start(cmd, cwd):
                return subprocess.Popen(["bash", "-c", cmd], cwd=cwd, start_new_session=True,
                                        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
            loop = start(f"while [ ! -f {scratch}/course-a/m1/done ]; do sleep 0.2; done; true", t)
            deep = start(f"while [ ! -f {scratch}/course-a-deep/done ]; do sleep 0.2; done; true", t)
            inside = start("while true; do sleep 0.2; done", scratch / "course-a" / "m1")
            named = start("while [ -n 'fzv-course-a-db' ]; do sleep 0.2; done; true", t)
            other = start("while true; do sleep 0.2; done", t)
            all_ = [loop, deep, inside, named, other]
            try:
                time.sleep(0.5)
                with mock.patch.object(build, "SCRATCH", scratch):
                    found = cli.course_processes(["course-a", "course-a-deep"])
                    a = {pid for pid, _ in found["course-a"]}
                    self.assertLessEqual({loop.pid, inside.pid, named.pid}, a)
                    self.assertFalse(a & {deep.pid, other.pid, os.getpid(), os.getppid()})
                    self.assertIn(deep.pid, {pid for pid, _ in found["course-a-deep"]})
                    threading.Thread(target=lambda: [p.wait() for p in (loop, inside, named)], daemon=True).start()
                    self.assertEqual(cli.stop_processes([f for f in found["course-a"] if f[0] in (loop.pid, inside.pid, named.pid)]), [])
                self.assertIsNone(deep.poll())
                self.assertIsNone(other.poll())
            finally:
                for p in all_:
                    try:
                        p.kill()
                    except OSError:
                        pass
                for p in (deep, other):
                    p.wait()


class Doctor(unittest.TestCase):
    def which(self, tools):
        return lambda c: f"/x/{c}" if c in tools else None

    def labels(self, platform, tools, env=None):
        with mock.patch.object(sys, "platform", platform), mock.patch.object(shutil, "which", self.which(tools)), \
                mock.patch.dict(os.environ, env or {}, clear=False):
            if not env:
                os.environ.pop("SSH_CONNECTION", None)
                os.environ.pop("SSH_TTY", None)
            fix = cli._docker_fix(False, "")
        return fix, [c[0] for c in fix[1]]

    def test_mac_with_homebrew(self):
        fix, labels = self.labels("darwin", {"brew"})
        self.assertEqual(labels, ["Colima", "Docker Desktop", "OrbStack", "Other"])
        self.assertIs(fix[2], True)

    def test_fresh_mac_over_ssh_offers_colima_without_homebrew(self):
        fix, labels = self.labels("darwin", set(), {"SSH_CONNECTION": "1.2.3.4 5 6.7.8.9 22"})
        self.assertEqual(labels, ["Colima", "Docker Desktop", "OrbStack", "Other"])
        choices = {c[0]: c for c in fix[1]}
        self.assertIs(choices["Colima"][2], cli._install_colima_local)
        self.assertEqual(choices["Docker Desktop"][3], "ask")          # only shows an address over ssh
        self.assertIn("ssh", choices["Docker Desktop"][4])

    def test_linux(self):
        _, labels = self.labels("linux", {"apt-get", "curl", "systemctl"})
        self.assertEqual(labels, ["your distribution's Docker", "Docker Engine from Docker", "Podman", "Other"])

    def test_choosing_a_download_page_is_not_reported_as_done(self):
        opened = []
        choices = [("Docker Desktop", "opens a page", lambda: opened.append(1), "ask", None)]
        checks = [(cli.LAB, "docker: not installed", False, "", ("choose one", choices, "ask"))]
        with mock.patch.object(cli, "_checks", return_value=checks), mock.patch.object(sys.stdin, "isatty", return_value=True), \
                mock.patch("builtins.input", return_value="1"), redirect_stdout(io.StringIO()) as out:
            cli.cmd_doctor([])
        self.assertEqual(opened, [1])
        self.assertNotIn("done: Docker Desktop", out.getvalue())
        self.assertIn("nothing was changed", out.getvalue())

    def test_git_missing_offers_apples_tools(self):
        with mock.patch.object(build, "real_git", return_value=None), mock.patch.object(sys, "platform", "darwin"):
            group, name, ok, _hint, fix = cli._git_check()
        self.assertFalse(ok)
        self.assertTrue(group.startswith("versions"))
        self.assertIn("xcode-select --install", fix[0])
        self.assertIs(fix[2], True)                                  # changes the system: asks, default no

    def test_checksum(self):
        import hashlib
        data = b"colima"
        sums = f"{hashlib.sha256(data).hexdigest()}  colima-Darwin-arm64\n".encode()
        cli._sha_check(data, sums, "colima-Darwin-arm64")
        with self.assertRaises(OSError):
            cli._sha_check(b"tampered", sums, "colima-Darwin-arm64")
        with self.assertRaises(OSError):
            cli._sha_check(data, sums, "something-else")


class Lint(unittest.TestCase):
    def test_writing_process_words_are_flagged(self):
        from fromzero import lint
        bad = ["This is covered in the next batch.", "As we saw in checkpoint 2,", "Lesson 7, in a later batch, adds NAT.",
               "Routing (batch 2) builds on this.", "Batch 3 adds the firewall lessons."]
        fine = ["Kafka sends records in a batch of up to batch.size bytes.", "The producer batches writes.",
                "A WAL checkpoint writes pages back.", "Batch jobs run at night.",
                "Every batch it sends carries the PID.", "If batch 2 fails and batch 3 succeeds, the leader refuses 3."]
        for line in bad:
            self.assertTrue(lint.PROCESS.search(line), line)
        for line in fine:
            self.assertFalse(lint.PROCESS.search(line), line)


class Share(unittest.TestCase):
    def test_credit(self):
        self.assertEqual(build.credit({"author": "Jane Doe", "github": "jane"}), "Jane Doe (@jane)")
        self.assertEqual(build.credit({"author": "jane", "github": "@jane"}), "@jane")
        self.assertEqual(build.credit({"github": "jane"}), "@jane")
        self.assertEqual(build.credit({"author": "Jane", "github": "not a user!"}), "Jane")
        self.assertEqual(build.credit({}), "")

    def test_progress_is_not_shared(self):
        from fromzero import share
        plan = "# Plan\n\n## Outline\n1. a\n\n## Progress\n- next: x\n- from the user: my notes\n"
        self.assertEqual(share.without_progress(plan), "# Plan\n\n## Outline\n1. a\n")
        plan2 = "# P\n## Progress\n- next: x\n## Promises\n- kept\n"
        self.assertIn("## Promises", share.without_progress(plan2))
        self.assertNotIn("next: x", share.without_progress(plan2))

    def test_set_field_keeps_the_rest(self):
        from fromzero import share
        with tempfile.TemporaryDirectory() as tmp:
            g = Path(tmp)
            (g / "guide.toml").write_text('author = "Jane"   # who\nlicence = "CC-BY-4.0"\n')
            share.set_field(g, "github", "jane")
            share.set_field(g, "author", "Jane Doe")
            text = (g / "guide.toml").read_text()
            self.assertIn('author = "Jane Doe"   # who', text)
            self.assertIn('github = "jane"', text)
            self.assertIn('licence = "CC-BY-4.0"', text)

    def test_email_check_skips_made_up_examples(self):
        from fromzero import share
        email = next(p for p, what in share.personal_patterns() if "e-mail" in what)
        for real in ("jane@gmail.com", "dev@corp.io", "x@mail.example.co.uk"):
            self.assertTrue(email.search(real), real)
        for fake in ("a@b.c", "me@example.com", "user@localhost"):
            self.assertFalse(email.search(fake), fake)


class CombinedFix(unittest.TestCase):
    def test_version_message_says_what_changed(self):
        from fromzero.fixer import short
        self.assertEqual(short("You're right. The 2 weeks count from the pack's age."), "The 2 weeks count from the pack's age.")
        self.assertEqual(short("Your note is correct. Lesson 3 now says any ref."), "Lesson 3 now says any ref.")
        self.assertEqual(short("Good catch: the table said 6 lines. It now says 2."), "The table said 6 lines.")
        self.assertEqual(short("1. Lesson 3: packs. 2. Line 29: HEAD."), "Lesson 3: packs.")
        self.assertEqual(short("Correct is the wrong word here: it now says exact."), "Correct is the wrong word here: it now says exact.")
        self.assertEqual(short("You're right."), "You're right.")

    def test_prompt_lists_every_flag(self):
        from fromzero import fixer, store
        lead = {"id": "aaaaaaaaaaaa", "guide": "binary-search-intro", "page": "chapters/01-why-halving/concepts.html",
                "selected": "first passage", "tags": ["unclear"], "fix": {"state": "requested", "group": ["bbbbbbbbbbbb"]}}
        other = {"id": "bbbbbbbbbbbb", "guide": "binary-search-intro", "page": "chapters/01-why-halving/concepts.html",
                 "heading": "Counting", "selected": "second passage", "note": "say roughly", "status": "open",
                 "fix": {"state": "grouped", "lead": "aaaaaaaaaaaa"}}
        with mock.patch.object(store, "flags", return_value=[lead, other]):
            prompt = fixer.build_prompt(lead, None)
        self.assertIn("flagged 2 passages and asked for one combined fix", prompt)
        self.assertIn("## Flag 2", prompt)
        self.assertIn("second passage", prompt)
        self.assertIn("say roughly", prompt)

    def test_change_many_saves_all(self):
        from fromzero import store
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(store, "FEEDBACK", Path(tmp) / "feedback.jsonl"):
                store.add({"id": "a", "status": "open"})
                store.add({"id": "b", "status": "open"})
                store.change_many(lambda items: [i.update(status="fixed") for i in items])
                self.assertEqual([i["status"] for i in store.flags()], ["fixed", "fixed"])


class Archives(unittest.TestCase):
    def test_safe_member(self):
        import tarfile

        def entry(name, link=None, kind=tarfile.REGTYPE):
            m = tarfile.TarInfo(name)
            m.type = kind if link is None else tarfile.SYMTYPE
            m.linkname = link or ""
            return m
        self.assertTrue(cli._safe_member(entry("./bin/limactl")))
        self.assertTrue(cli._safe_member(entry("./share/doc/lima/templates", "../../lima/templates")))   # Lima's own
        self.assertFalse(cli._safe_member(entry("../evil")))
        self.assertFalse(cli._safe_member(entry("/etc/passwd")))
        self.assertFalse(cli._safe_member(entry("./bin/x", "../../../.ssh/authorized_keys")))
        self.assertFalse(cli._safe_member(entry("./bin/x", "/etc/passwd")))
        self.assertFalse(cli._safe_member(entry("./dev/sda", kind=tarfile.BLKTYPE)))


class Hooks(unittest.TestCase):
    def test_launcher_runs_session_start(self):
        r = subprocess.run([str(ROOT / ".claude" / "hooks" / "run"), "session-start"], input='{"session_id": "unittest"}',
                           capture_output=True, text=True, timeout=60)
        (ROOT / ".fz" / "hooks" / "checked-unittest").unlink(missing_ok=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        if r.stdout.strip():
            self.assertIn("systemMessage", json.loads(r.stdout))

    def test_scheduling_tools_are_denied(self):
        deny = json.loads((ROOT / ".claude" / "settings.json").read_text())["permissions"]["deny"]
        for tool in ("ScheduleWakeup", "CronCreate", "RemoteTrigger"):
            self.assertIn(tool, deny)

    def test_settings_use_the_launcher(self):
        settings = json.loads((ROOT / ".claude" / "settings.json").read_text())
        commands = [h["command"] for event in settings["hooks"].values() for entry in event for h in entry["hooks"]]
        self.assertTrue(commands)
        for c in commands:
            self.assertIn(".claude/hooks/run", c)
            self.assertNotRegex(c, r"^python3? ")


class Docs(unittest.TestCase):
    def test_settings_page_is_up_to_date(self):
        from fromzero import config
        self.assertEqual((ROOT / "docs" / "settings.md").read_text(), config.markdown() + "\n",
                         "docs/settings.md is out of date: ./fz config --markdown > docs/settings.md")


class Packaging(unittest.TestCase):
    def test_pyproject_lists_the_same_dependencies_as_requirements(self):
        req = {re.split(r"[<>=;\s]", line)[0].lower() for line in (ROOT / "requirements.txt").read_text().splitlines()
               if line.strip() and not line.startswith("#")}
        text = (ROOT / "pyproject.toml").read_text()
        deps = re.search(r"^dependencies = \[(.*?)\]", text, re.S | re.M).group(1)
        listed = {re.split(r"[<>=;\s]", d.strip().strip('"'))[0].lower() for d in deps.split(",") if d.strip()}
        self.assertEqual(req, listed)


class Export(unittest.TestCase):
    def test_static_start_page_has_only_the_kits_guides_and_keeps_progress_in_the_browser(self):
        guides = build.discover(build.KIT)
        self.assertTrue(guides and all(g["kind"] != "mine" for g in guides))
        with tempfile.TemporaryDirectory() as d:
            build.landing(guides, out=d, repo="https://github.com/viv1/fromzero")
            page = (Path(d) / "index.html").read_text()
            self.assertTrue((Path(d) / "favicon.svg").is_file() and (Path(d) / "favicon.png").is_file())
        self.assertIn('<link rel="icon" href="/favicon.svg"', page)        # the tab icon (each book has its own copy)
        self.assertIn('rel="icon"', build.NOT_FOUND)
        self.assertIn('"favicon.svg", "favicon.png"', inspect.getsource(build._build_one))   # mdbook's theme/favicon.*
        self.assertIn(">My guides</h2>", page)            # how to write your own, even on the hosted site
        self.assertIn("/fromzero-guide", page)
        self.assertNotIn("/api/", page)
        self.assertIn('localStorage.getItem("fz-progress")', page)
        self.assertIn('href="https://github.com/viv1/fromzero"', page)
        self.assertEqual(page.count('class="card"'), len(guides))

    def test_served_start_page_is_unchanged(self):
        self.assertIn('fetch("/api/progress")', build.SERVED_PROGRESS)
        self.assertNotIn("//", build.STATIC_PROGRESS.split("||")[0])      # a // comment would swallow the .then() after it

    def test_reader_has_a_static_mode(self):
        js = (ROOT / "theme" / "reader.js").read_text()
        for bit in ("window.FZ_STATIC", 'const LOCAL = "fz-progress"', "STATIC ? siteApi(", "function siteNote(",
                    "On this website nothing runs"):
            self.assertIn(bit, js)
        body = js.split("function siteApi(")[1].split("\n  }\n")[0]
        self.assertNotIn("fetch(", body)          # the website copy keeps flags and questions in the browser: nothing is sent

    def test_export_refuses_a_folder_it_did_not_make(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "keep.txt").write_text("mine")
            out = []
            self.assertFalse(build.export(d, log=out.append))
            self.assertTrue((Path(d) / "keep.txt").is_file())
            self.assertIn("aren't an earlier export", out[0])

    def test_headers_are_one_rule(self):          # Cloudflare joins overlapping rules' values: keep a single /* rule
        rules = [l for l in build.HEADERS.splitlines() if l and not l.startswith(" ")]
        self.assertEqual(rules, ["/*"])
        self.assertIn("Cache-Control: public, max-age=600", build.HEADERS)

    def test_a_shared_link_shows_title_summary_and_picture(self):
        with tempfile.TemporaryDirectory() as d:
            out, src = Path(d) / "out", Path(d) / "src"
            (out / "c" / "chapters").mkdir(parents=True)
            src.mkdir()
            (src / "README.md").write_text("# C\n\nA hook.\n\n<iframe src=x></iframe>\n\nThis course has **you** say \"hi\" to [it](x).\n")
            book = '<!DOCTYPE HTML>\n<html><head><!-- Book generated using mdBook --><title>{}</title><meta name="description" content="">'
            (out / "index.html").write_text("<html><head><title>Guides</title>")
            (out / "c" / "index.html").write_text(book.format("C - C"))
            (out / "c" / "chapters" / "concepts.html").write_text(book.format("1 &amp; 2 - C"))
            (out / "c" / "chapters" / "anim-x.html").write_text("<html><head><title>anim</title>")
            g = [{"slug": "c", "path": src, "title": "C"}]
            build.add_link_previews(out, g, "https://x.example/")
            front, page = (out / "c" / "index.html").read_text(), (out / "c" / "chapters" / "concepts.html").read_text()
            self.assertIn('property="og:title" content="C"', front)
            self.assertIn('property="og:description" content="This course has you say &quot;hi&quot; to it."', front)
            self.assertIn('content="https://x.example/social.png"', front)
            self.assertIn('property="og:title" content="1 &amp; 2 - C"', page)
            self.assertEqual(page.count('name="description"'), 1)
            self.assertNotIn("og:", (out / "c" / "chapters" / "anim-x.html").read_text())
            self.assertTrue((out / "social.png").is_file())
            (out / "c" / "index.html").write_text(book.format("C - C"))
            build.add_link_previews(out, g)                       # no address known: no picture, the rest stays
            self.assertNotIn("og:image", (out / "c" / "index.html").read_text())


class Frontmatter(unittest.TestCase):
    def test_agent_and_skill_headers_are_valid_yaml(self):
        # an unquoted ": " inside a value breaks strict YAML parsers (GitHub shows "Error in user YAML")
        files = sorted((ROOT / ".claude" / "agents").glob("*.md")) + sorted((ROOT / ".claude" / "skills").glob("*/SKILL.md"))
        self.assertTrue(files)
        for f in files:
            head = f.read_text().split("---")[1]
            for line in head.strip().splitlines():
                key, _, value = line.partition(": ")
                value = value.strip()
                if value[:1] not in "\"'":
                    self.assertNotIn(": ", value, f"{f.name}: quote the {key} value, or drop the ': ' in it")


class Version(unittest.TestCase):
    def test_one_version_everywhere(self):
        from fromzero import version
        toml = (ROOT / "pyproject.toml").read_text()
        self.assertIn(f'version = "{version.VERSION}"', toml)
        log = (ROOT / "CHANGELOG.md").read_text()
        heads = re.findall(r"^## (.+)$", log, re.M)
        self.assertEqual(heads[0], "Unreleased")
        self.assertTrue(heads[1].startswith(version.VERSION + " "), heads[1])   # the newest release is this one

    def test_only_tagged_commits_are_versions(self):
        from fromzero import version
        git = shutil.which("git")
        if not git:
            self.skipTest("no git")
        with tempfile.TemporaryDirectory() as d:
            g = lambda *a: subprocess.run([git, "-C", d, "-c", "user.name=t", "-c", "user.email=t@example.com", *a],
                                          capture_output=True, text=True, check=True).stdout.strip()
            g("init", "-q")
            (Path(d) / "a").write_text("1")
            g("add", "a"); g("commit", "-qm", "one")
            with mock.patch.object(version, "ROOT", Path(d)):
                self.assertTrue(version.describe().startswith(version.VERSION + " (unreleased, "))
                g("tag", "-a", "v0.1.0", "-m", "r")
                self.assertEqual(version.describe(), "0.1.0")
                (Path(d) / "a").write_text("2")
                g("commit", "-qam", "two")
                sha = g("rev-parse", "--short", "HEAD")
                self.assertEqual(version.describe(), f"0.1.0+1 ({sha})")
                (Path(d) / "a").write_text("3")
                self.assertEqual(version.describe(), f"0.1.0+1 ({sha}, with local changes)")

    def test_version_command_needs_no_packages(self):
        r = subprocess.run([sys.executable, "-m", "fromzero", "--version"], cwd=ROOT, capture_output=True, text=True,
                           env=dict(os.environ, PYTHONPATH=str(ROOT)))
        self.assertTrue(r.stdout.startswith("fromzero 0."), r.stdout + r.stderr)


class Mine(unittest.TestCase):
    def test_versions_start_once_git_is_installed(self):
        if not build.real_git():
            self.skipTest("no git")
        with tempfile.TemporaryDirectory() as d:
            mine = Path(d) / "my-guides"
            mine.mkdir()                                     # made earlier, on a machine without git
            with mock.patch.object(build, "MINE", mine), \
                 mock.patch.object(build.config, "FILE", mine / "config.toml"):
                build.ensure_mine()
            self.assertTrue((mine / ".git").is_dir())


class LintCopyAndAnimations(unittest.TestCase):
    def test_a_code_span_split_across_lines_is_flagged(self):
        from fromzero import lint
        with tempfile.TemporaryDirectory() as d:
            g = Path(d) / "x"
            (g / "chapters" / "01-a").mkdir(parents=True)
            page = g / "chapters" / "01-a" / "concepts.md"
            page.write_text("# 1 · A\n\nRun `curl -s http://127.0.0.1:8811/x -d '{\"a\":\n1}'` to see it. And `ok` here.\n")
            probs = lint.check_page(g, page, None, False, None, "")
            self.assertTrue(any("goes on to the next line" in p[-1] for p in probs), probs)
            page.write_text("# 1 · A\n\nRun\n`curl -s http://127.0.0.1:8811/x -d '{\"a\":1}'` to see it.\n")
            self.assertFalse(any("goes on to the next line" in p[-1] for p in lint.check_page(g, page, None, False, None, "")))

    def test_animation_numbers_are_read_and_code_is_skipped(self):
        from fromzero import lint
        with tempfile.TemporaryDirectory() as d:
            a = Path(d) / "anim-x.html"
            a.write_text('{ caption: "it took <b>304 ms</b> in <code>objects/ce/013625</code>", values: [43.8, 9.7], tone: "#2da44e" }\n')
            self.assertEqual([t for n, t in lint.anim_numbers(a)], ["304", "43.8", "9.7"])

    def test_numbers_in_a_comma_list_are_captured(self):
        from fromzero import lint
        have = lint._captured_numbers({"c": ["{0.9009333,0.0596,0.029833334} and 2,000,000 rows"]})
        self.assertIn("0.0298", have)                    # rounded from 0.029833334
        self.assertIn("2000000", have)
        self.assertIn("2.98", have)                      # the same fraction as a percentage

    def test_share_needs_a_final_check(self):
        from fromzero import share
        with tempfile.TemporaryDirectory() as d:
            shutil.copytree(ROOT / "samples" / "binary-search-intro", Path(d) / "x")
            rows = [{"slug": "x", "label": "capstone + whole-course review", "must": 0}]
            with mock.patch.object(build, "MINE", Path(d)), mock.patch("fromzero.cli.read_stats", return_value=rows), \
                 mock.patch.object(share, "gh_login", return_value=""):
                self.assertTrue(any("no final check" in p for p in share.check("x")[0]))
                rows[0]["label"] = "capstone + final check"
                self.assertFalse(any("no final check" in p for p in share.check("x")[0]))

    def test_build_output_and_caches_in_a_course_are_flagged_once(self):
        from fromzero import lint
        with tempfile.TemporaryDirectory() as d:
            g = Path(d) / "x"
            (g / "tools" / "__pycache__").mkdir(parents=True)
            (g / "tools" / "__pycache__" / "lab.cpython-39.pyc").write_bytes(b"")
            (g / "tools" / "measure").mkdir()
            (g / "tools" / "measure" / "Committer.java").write_text("class Committer {}\n")
            (g / "tools" / "measure" / "Committer.class").write_bytes(b"")
            found = sorted(str(p[0]) for p in lint.check_stray(g))
            self.assertEqual(found, ["tools/__pycache__", "tools/measure/Committer.class"])   # the source stays

    def test_the_folder_claude_code_leaves_in_a_fix_copy_is_not_the_fix_s_problem(self):
        from fromzero import fixer, lint
        with tempfile.TemporaryDirectory() as d:
            g = Path(d) / "binary-search-intro"
            shutil.copytree(ROOT / "samples" / "binary-search-intro", g)
            before = fixer.lint_keys(g)
            (g / ".claude" / ".cc-writes").mkdir(parents=True)
            self.assertEqual(fixer.new_problems(before, g), [])                  # no second pass, no refused fix
            r = subprocess.run([sys.executable, "-m", "fromzero", "lint", "--dir", str(g)], cwd=ROOT, capture_output=True, text=True)
            self.assertNotIn(".claude", r.stdout)                                # nor in the worker's own lint
            (g / "chapters" / ".claude" / ".cc-writes").mkdir(parents=True)
            self.assertEqual(lint.check_stray(g), [])                            # empty ones are skipped in a course too
            (g / "chapters" / ".claude" / "notes.md").write_text("x")
            self.assertEqual([str(p[0]) for p in lint.check_stray(g)], ["chapters/.claude"])   # one with files still counts
            (g / "chapters" / ".claude" / "notes.md").unlink()
            (g / "tools" / "__pycache__").mkdir(parents=True, exist_ok=True)
            self.assertEqual([str(p[0]) for p in fixer.new_problems(before, g)], ["tools/__pycache__"])



class Browser(unittest.TestCase):
    def test_a_standalone_browser_wins_over_a_snap(self):
        which = {"chromium": "/snap/bin/chromium", "google-chrome": "/usr/bin/google-chrome"}
        with mock.patch.object(shutil, "which", lambda n: which.get(n)), mock.patch.object(os.path, "exists", return_value=False):
            self.assertEqual(cli.find_chrome(), "/usr/bin/google-chrome")
        with mock.patch.object(shutil, "which", lambda n: which.get(n) if n == "chromium" else None), \
             mock.patch.object(os.path, "exists", return_value=False), mock.patch.object(Path, "glob", return_value=[]):
            self.assertEqual(cli.find_chrome(), "/snap/bin/chromium")        # a snap is better than nothing

    def test_doctor_flags_a_snap_on_linux_and_offers_a_fix(self):
        with mock.patch.object(cli, "chrome_bin", return_value="/snap/bin/chromium"), mock.patch.object(cli, "chrome_starts", return_value=""), \
             mock.patch.object(sys, "platform", "linux"), mock.patch.object(shutil, "which", return_value="/usr/bin/npx"):
            g, name, ok, hint, fix = cli._chrome_check()
        self.assertFalse(ok)
        self.assertIn("snap", name)
        self.assertIn("playwright", fix[0])
        self.assertIs(fix[2], True)                                          # always asked, never pre-approved

    def test_lint_in_the_sandbox_with_a_snap_warns_once_instead_of_failing_every_animation(self):
        from fromzero import lint
        g = ROOT / "samples" / "binary-search-intro"
        warns = []
        with mock.patch.object(cli, "chrome_bin", return_value="/snap/bin/chromium"), mock.patch.dict(os.environ, {"SANDBOX_RUNTIME": "1"}):
            probs = lint.check_guide("binary-search-intro", anims=True, g=g, warns=warns)
        self.assertFalse(any("render" in p[2] for p in probs))
        self.assertEqual(sum("animations not rendered" in w[2] for w in warns), 1)


if __name__ == "__main__":
    unittest.main()

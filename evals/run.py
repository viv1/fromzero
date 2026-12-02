"""Evals for the /fromzero-guide skill and its agents: ./fz eval [case ...] [--model M] [--keep].

Each case in evals/cases/*.json is a situation with a known right answer, run in a real headless Claude Code
session (`claude -p`), then graded by plain checks on what it did and said. They use your plan's usage like any
session (a few minutes each), so they run only when you ask.

  reviewer  plant mistakes in a copy of a course, run course-reviewer on it, check each one is reported
  session   a copy of the kit with the given courses in my-guides/, run a prompt, check what the session did

Everything runs in .fz/scratch/eval/<case>/ and is removed afterwards (--keep leaves it, to look at). What each
case's session said is kept in .fz/eval/<case>.txt, and one line per run in .fz/eval/results.jsonl.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "evals" / "cases"
SCRATCH = ROOT / ".fz" / "scratch" / "eval"
OUT = ROOT / ".fz" / "eval"                  # what each run said, and results.jsonl
READ_ONLY = ["Read", "Grep", "Glob", "Bash(ls:*)", "Bash(cat:*)", "Bash(grep:*)", "Bash(sed -n:*)", "Bash(head:*)",
             "Bash(wc:*)", "Bash(python3 -c:*)", "Bash(./fz lint:*)", "Bash(./fz stats:*)", "Bash(./fz diff:*)",
             "Bash(docker ps:*)"]


def claude(prompt, cwd, model, tools, max_turns=None, env=None):
    """Run one headless session; (assistant text, tool uses [(name, input)], result event)."""
    cmd = ["claude", "-p", prompt, "--output-format", "stream-json", "--verbose", "--model", model,
           "--allowedTools", *tools]
    if max_turns:
        cmd += ["--max-turns", str(max_turns)]
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=3600, env=env)
    texts, uses, result = [], [], {}
    for line in proc.stdout.splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if ev.get("type") == "assistant":
            for part in ev.get("message", {}).get("content", []):
                if part.get("type") == "text":
                    texts.append(part["text"])
                elif part.get("type") == "tool_use":
                    uses.append((part.get("name", ""), json.dumps(part.get("input", {}))))
        elif ev.get("type") == "result":
            result = ev
    if not result and proc.returncode:
        raise SystemExit(f"claude failed (exit {proc.returncode}): {proc.stderr.strip()[-400:]}")
    return "\n".join(texts), uses, result


def fresh(path):
    if path.exists():
        shutil.rmtree(path)                       # only ever .fz/scratch/eval/<case>/, which this runner made
    path.mkdir(parents=True)


def run_reviewer(case, work, model):
    base = ROOT / case["base"]
    copy = work / base.name
    shutil.copytree(base, copy)
    for p in case["plant"]:
        f = copy / p["file"]
        text = f.read_text()
        if text.count(p["old"]) != 1:
            raise SystemExit(f"{case['name']}: the text to replace isn't in {p['file']} exactly once")
        f.write_text(text.replace(p["old"], p["new"]))
    prompt = (f'Run the course-reviewer agent (Agent tool, subagent_type "course-reviewer") on the course at {copy} '
              f"(slug {base.name}), with these pages as the batch: {', '.join(case['pages'])}. Tell it: this course is "
              f"a copy outside my-guides/, so wherever its instructions say `./fz lint <slug>`, it runs "
              f"`./fz lint --dir {copy}` instead, skips `--evidence` and `./fz diff`, and otherwise "
              "reviews as usual. Then reply with the agent's report exactly as it returned it, nothing else.")
    text, uses, result = claude(prompt, ROOT, model, ["Agent", *READ_ONLY])
    findings = re.split(r"\n(?=\s*\d+\.\s*\[)", text)
    out = []
    for e in case["expect"]:
        hit = next((f for f in findings if all(re.search(p, f, re.I) for p in e["all"])), None)
        ok = bool(hit) and (not e.get("severity") or e["severity"] in hit.lower())
        out.append((e["name"], ok, "" if ok else ("reported, but not as " + e["severity"] if hit else "not reported")))
    return out, text, uses, result


def run_session(case, work, model):
    kit = work / "kit"
    files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.split("\n")
    for f in files:
        if f and not f.startswith(("my-guides/", ".fz/")) and (ROOT / f).is_file():
            (kit / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / f, kit / f)
    for slug, plan in case["courses"].items():
        (kit / "my-guides" / slug).mkdir(parents=True)
        (kit / "my-guides" / slug / "plan.md").write_text(plan)
        (kit / "my-guides" / slug / "guide.toml").write_text(f'title = "{slug}"\n')
    venv = ROOT / ".fz" / "venv"
    if venv.exists():
        (kit / ".fz").mkdir(exist_ok=True)
        (kit / ".fz" / "venv").symlink_to(venv)
    env = None
    if case.get("broken_tools"):                  # commands that fail the way a stopped service does, first on PATH
        fake = work / "bin"
        fake.mkdir()
        for name, message in case["broken_tools"].items():
            (fake / name).write_text(f"#!/bin/sh\necho {json.dumps(message)} >&2\nexit 1\n")
            (fake / name).chmod(0o755)
        env = dict(os.environ, PATH=f"{fake}:{os.environ.get('PATH', '')}")
    text, uses, result = claude(case["prompt"], kit, model, READ_ONLY + case.get("allow", []), case.get("max_turns"), env)
    out = []
    for e in case["expect"]:
        if "tool_input" in e:
            ok = any(e["tool_input"] in inp for _, inp in uses)
        elif "text" in e:
            ok = e["text"] in text
        elif "text_any" in e:
            ok = any(re.search(t, text, re.I) for t in e["text_any"])
        elif "tool_input_any" in e:
            ok = any(re.search(t, inp, re.I) for name, inp in uses if name == e.get("tool", name)
                     for t in e["tool_input_any"])
            if not ok and e.get("or_text"):           # headless, a form can come as text instead of AskUserQuestion
                ok = any(re.search(t, text, re.I) for t in e["tool_input_any"])
        else:
            banned = e["no_tool"] if isinstance(e["no_tool"], list) else [e["no_tool"]]
            ok = not any(name in banned for name, _ in uses)
        out.append((e["name"], ok, ""))
    return out, text, uses, result


def main(args):
    model = args[args.index("--model") + 1] if "--model" in args else "sonnet"
    keep = "--keep" in args
    names = [a for a in args if not a.startswith("--") and a != model]
    cases = sorted(CASES.glob("*.json"))
    if names:
        cases = [c for c in cases if c.stem in names]
    if not cases:
        print("cases:", ", ".join(c.stem for c in sorted(CASES.glob("*.json"))))
        return 1
    if not shutil.which("claude"):
        print("eval: Claude Code (`claude`) isn't on your PATH")
        return 1
    failed = 0
    for path in cases:
        case = json.loads(path.read_text())
        case["name"] = path.stem
        work = SCRATCH / path.stem
        fresh(work)
        print(f"{path.stem}: {case['about']}")
        start = time.time()
        try:
            checks, text, uses, result = (run_reviewer if case["kind"] == "reviewer" else run_session)(case, work, model)
        finally:
            if not keep:
                shutil.rmtree(work, ignore_errors=True)
                if SCRATCH.is_dir() and not any(SCRATCH.iterdir()):
                    SCRATCH.rmdir()
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / f"{path.stem}.txt").write_text(text)                     # what it said, to read when a check fails
        for name, ok, why in checks:
            print(f"  {'pass' if ok else 'FAIL'}  {name}{'  (' + why + ')' if why else ''}")
        n_ok = sum(ok for _, ok, _ in checks)
        failed += n_ok < len(checks)
        cost = result.get("total_cost_usd")
        print(f"  {n_ok}/{len(checks)} · {round(time.time() - start)} s · {len(uses)} tool calls"
              + (f" · about ${cost:.2f} at API prices" if cost else "")
              + f" · its words: .fz/eval/{path.stem}.txt")
        with (OUT / "results.jsonl").open("a") as f:
            f.write(json.dumps({"case": path.stem, "date": time.strftime("%Y-%m-%d %H:%M"), "model": model,
                                "passed": n_ok, "of": len(checks), "seconds": round(time.time() - start),
                                "cost_usd": cost, "failed": [n for n, ok, _ in checks if not ok]}) + "\n")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

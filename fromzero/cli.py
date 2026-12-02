"""fz: build and serve your guides.

  ./fz serve [--port N] [--host H] [--no-build]             build every guide, then serve the books + Flag / Ask / Fix
  ./fz build [slug ...]                                     rebuild guides (the running server picks them up)
  ./fz export [--out DIR] [--repo URL] [--site URL]         the samples and community guides as a static site to host
  ./fz flags [list [slug] [--status open,proposed] [--json] | set <id> <status> ["resolution"] | counts]
  ./fz autostart on [--port N] | off | status               optional: start the server when you log in
  ./fz config                                               the settings in effect (edit my-guides/config.toml)
  ./fz doctor [--fix]                                       list what's missing + the fix for each; asks before every fix
  ./fz --version                                            which release this is (and how many commits after it)
  ./fz install-mdbook                                       download mdbook into .fz/bin (no system install)
  ./fz shot <anim.html> <step> <out.png>                    screenshot one animation step (layout check)
  ./fz lint <slug> [--no-anims] | --file <path>             check a course for broken links, made-up output, wrong counts...
  ./fz lint <slug> --evidence                               what a reviewer must check: cut output, numbers no capture has
  ./fz test                                                 the kit's own tests (fast; no network, Claude or Docker)
  ./fz eval [case ...] [--model M] [--keep]                 run the skill's evals (headless Claude sessions; uses your plan)
  ./fz history <slug> [page]                                a guide's versions, newest first, and what each changed
  ./fz diff <slug> [version]                                what a version changed (default: changes since the last one)
  ./fz save <slug> "message"                                save the guide as it is now as a new version
  ./fz restore <slug> <version>                             put the guide back as it was (saved as a new version)
  ./fz undo <slug> <version>                                take out only what that version changed (saved as a new version)
  ./fz checkpoint <slug> "label" [--lint N] [--must N ...]  the writer, at a checkpoint: save a version + a stats line
  ./fz stats [slug]                                         first-draft quality per checkpoint: lint and reviewer findings
  ./fz share <slug> [--check] [--update]                    check a guide of yours and copy it to community/ for a pull request
  ./fz clean [slug ... | --all] [--yes]                     list or remove the writer's leftovers: .fz/scratch/<slug>/ and fzv-<slug>- containers, volumes, networks, processes
"""
import hashlib
import io
import json
import os
import platform
import re
import shutil
import signal
import subprocess
import sys
import tarfile
import time
import urllib.request
from pathlib import Path

from . import build, config, store
from .config import C

ROOT = build.ROOT
VENV = build.STATE / "venv"
USAGE = __doc__
STRIP = re.compile(r"[\s*_`>#|\\-]")          # whitespace + markdown punctuation that never reaches the rendered text


def install_deps():
    """Create .fz/venv with the server's packages (fastapi, uvicorn)."""
    py = VENV / "bin" / "python"
    base = getattr(sys, "_base_executable", sys.executable) if Path(sys.prefix).resolve() == VENV.resolve() else sys.executable
    print("installing the server's Python packages into .fz/venv ...")
    shutil.rmtree(VENV, ignore_errors=True)
    subprocess.check_call([base, "-m", "venv", str(VENV)])
    subprocess.check_call([str(py), "-m", "pip", "install", "-q", "--disable-pip-version-check", "-r", str(ROOT / "requirements.txt")])


def ensure_deps():
    """fastapi + uvicorn live in a private venv (.fz/venv), created on first use; then re-run fz inside it."""
    try:
        import fastapi, uvicorn  # noqa: F401
        if sys.version_info < (3, 11):
            import tomli  # noqa: F401
        return
    except ImportError:
        pass
    if Path(sys.prefix).resolve() == VENV.resolve():
        sys.exit("the server's Python packages are broken: delete .fz/venv and run ./fz serve again")
    py = str(VENV / "bin" / "python")
    if _deps_ok():                                     # run with another Python (python3 -m fromzero ...): use the
        os.execv(py, [py, "-m", "fromzero", *sys.argv[1:]])   # working venv, never rebuild it
    install_deps()
    os.execv(py, [py, "-m", "fromzero", *sys.argv[1:]])


def cmd_serve(args):
    port, host = C["server"]["port"], C["server"]["host"]
    if "--port" in args:
        port = int(args[args.index("--port") + 1])
    if "--host" in args:
        host = args[args.index("--host") + 1]
    ensure_deps()
    if not build.mdbook_bin():
        print("mdbook is missing: downloading it into .fz/bin")
        cmd_install_mdbook([])
    if "--no-build" not in args:
        build.build()
    if host not in ("127.0.0.1", "localhost", "::1"):
        print(f"\nWARNING: listening on {host}. There is no login: anyone who can reach this port can read your guides and\n"
              "make Claude Code run on this machine with your account (Ask, Fix). Only do this on a network you trust.\n")
    from . import fixer
    problem = fixer.sandbox_problem()
    if problem:
        print(f"note: 'Fix now' is off until this is solved: {problem}")
    if not shutil.which("claude"):
        print("note: Ask and Fix need Claude Code (the `claude` command), which is not installed")
    print(f"\n  books:  http://{'localhost' if host == '127.0.0.1' else host}:{port}/\n")
    os.environ["FZ_HOST"] = host                       # the server refuses other Host names when this is local
    import uvicorn
    uvicorn.run("fromzero.server:app", host=host, port=port, log_level="warning")


def server_up(port):
    import socket
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=1):
            return True
    except OSError:
        return False


def cmd_build(args):
    slugs = [a for a in args if not a.startswith("-")]
    ok = build.build(slugs or None)
    port = C["server"]["port"]
    built = [g["slug"] for g in build.discover() if not slugs or g["slug"] in slugs]
    for slug in built if slugs else []:                  # the exact address, so nobody has to guess the slug
        print(f"  read it: http://localhost:{port}/{slug}/")
    if not server_up(port):
        print(f"  the book server isn't running: start it in another terminal with\n    cd {ROOT} && ./fz serve")
    sys.exit(0 if ok else 1)


def cmd_export(args):
    """A static, read-only copy of the samples and community guides (never yours)."""
    out = Path(args[args.index("--out") + 1]) if "--out" in args else build.STATE / "export"
    repo = args[args.index("--repo") + 1] if "--repo" in args else ""
    if not repo:
        try:
            r = subprocess.run(["git", "-C", str(ROOT), "remote", "get-url", "origin"], capture_output=True, text=True, timeout=5)
            repo = r.stdout if r.returncode == 0 else ""
        except (OSError, subprocess.SubprocessError):
            repo = ""
    m = re.match(r"^(?:git@github\.com:|ssh://git@github\.com/|https://github\.com/)([\w.-]+)/([\w.-]+?)(?:\.git)?/?$", repo.strip())
    repo = f"https://github.com/{m[1]}/{m[2]}" if m else None
    site = args[args.index("--site") + 1] if "--site" in args else ""
    if site and not re.match(r"^https?://[\w.:-]+(/\S*)?$", site):
        sys.exit("--site takes the site's address, e.g. https://guides.example.com")
    site = site or os.environ.get("CF_PAGES_URL", "")
    ok = build.export(out, repo, site=site)
    if ok:
        print(f"exported to {out}" + (f" (footer links {repo})" if repo else " (no GitHub remote: the footer has no links; --repo URL adds them)"))
        print(f"  look at it: cd {out} && python3 -m http.server 8900, then open http://localhost:8900")
    sys.exit(0 if ok else 1)


def _deps_ok():
    """The server's packages are importable here, or in .fz/venv."""
    try:
        import fastapi, uvicorn  # noqa: F401
        if sys.version_info < (3, 11):
            import tomli  # noqa: F401
        return True
    except ImportError:
        return (VENV / "bin" / "python").exists() and subprocess.run(
            [str(VENV / "bin" / "python"), "-c", "import fastapi, uvicorn, sys\nif sys.version_info < (3, 11): import tomli"],
            capture_output=True).returncode == 0


def _linux_install(pkgs):
    """The command that installs distro packages here, or None."""
    for pm, cmd in (("apt-get", ["apt-get", "install", "-y"]), ("dnf", ["dnf", "install", "-y"]),
                    ("pacman", ["pacman", "-S", "--noconfirm"]), ("zypper", ["zypper", "install", "-y"]),
                    ("apk", ["apk", "add"])):
        if shutil.which(pm):
            return (["sudo"] if os.geteuid() != 0 else []) + cmd + pkgs
    return None


def _checks():
    """(group, name, ok, hint, fix): fix is (description, function, system) when fz can fix it, else None.
    system=True means the fix changes things outside this folder (an installer, sudo): it always asks, default No.
    system="ask": it changes nothing but still asks first, default No (opening a download page)."""
    linux = sys.platform.startswith("linux")
    out = [
        ("books", f"Python {sys.version.split()[0]} (3.9 or newer)", sys.version_info >= (3, 9),
         "install Python 3.9+ or uv, then run ./fz again", None),
        ("books", "server packages (fastapi, uvicorn) in .fz/venv", _deps_ok(), "",
         ("install them into .fz/venv (nothing outside this folder)", install_deps, False)),
        ("books", "mdbook", bool(build.mdbook_bin()), "",
         ("download mdbook into .fz/bin (nothing outside this folder)", lambda: cmd_install_mdbook([]), False)),
        ("guides, Ask, Fix", "Claude Code (`claude`)", bool(shutil.which("claude")), "https://claude.com/claude-code",
         ("run Anthropic's installer (curl -fsSL https://claude.ai/install.sh | bash), then log in by running `claude` once",
          lambda: subprocess.check_call(["bash", "-c", "curl -fsSL https://claude.ai/install.sh | bash"]), True)),
    ]
    if linux:
        missing = [pkg for b, pkg in (("bwrap", "bubblewrap"), ("socat", "socat"), ("diff", "diffutils"), ("patch", "patch"))
                   if not shutil.which(b)]
        cmd = _linux_install(missing) if missing else None
        out.append(("Fix now (sandbox)", "bubblewrap, socat, diff, patch", not missing,
                    f"install: {' '.join(missing)}",
                    (f"run: {' '.join(cmd)}", lambda: subprocess.check_call(cmd), True) if cmd else None))
    elif sys.platform == "darwin":
        out.append(("Fix now (sandbox)", "diff and patch (the sandbox is built into macOS)",
                    bool(shutil.which("diff") and shutil.which("patch")), "install Apple's command line tools: xcode-select --install",
                    ("run: xcode-select --install (opens Apple's installer window)",
                     lambda: subprocess.check_call(["xcode-select", "--install"]), True)))
    else:
        out.append(("Fix now (sandbox)", f"a supported system (this is {sys.platform})", False, "fromzero supports macOS and Linux only", None))
    out += _lab_tools()
    out.append(_git_check())
    out.append(_chrome_check())
    # A personal skill (~/.claude/skills/<name>) wins over this repository's skill of the same name, so an older
    # copy there would quietly run instead of the kit's.
    personal = Path.home() / ".claude" / "skills"
    clash = sorted(d.name for d in (ROOT / ".claude" / "skills").iterdir() if (personal / d.name).exists())
    for name in clash:
        out.append(("skills", f"/{name}: your personal copy in {personal / name} runs instead of this kit's", False,
                    f"rename or remove {personal / name} (its folder and the name: line in its SKILL.md)", None))
    if not clash:
        out.append(("skills", "/fromzero-guide and /fromzero-fix are this kit's (no personal copy overrides them)", True, "", None))
    for p in config.problems:
        out.append(("settings", p, False, "edit the file; ./fz config shows the settings in effect", None))
    if not config.problems:
        out.append(("settings", f"{config.FILE.name} ({'yours' if config.FILE.is_file() else 'defaults: created on first ./fz serve'})", True, "", None))
    return out


LAB = "lab tools (optional: extra support for courses whose practicals run servers or Linux VMs)"


def _sh(script):
    """A fix that runs a shell script (it asks for sudo itself when it needs it)."""
    return lambda: subprocess.check_call(["bash", "-c", script])


def _docker_fix(installed, why):
    """(description, function, True) to install or start Docker here, or None when fz doesn't know how.
    Every one changes your system, so doctor asks first and the default is No."""
    sudo = "sudo " if os.geteuid() != 0 else ""
    mac = sys.platform == "darwin"
    if installed:
        if "permission denied" in why.lower() and not mac:
            return ("add you to the docker group (sudo usermod -aG docker $USER); log out and in afterwards",
                    _sh(f'{sudo}usermod -aG docker "$USER"'), True)
        if mac and Path("/Applications/Docker.app").exists():
            return ("start Docker Desktop (open -a Docker); it takes a minute the first time", _sh("open -a Docker"), True)
        if mac and shutil.which("orb"):
            return ("start OrbStack (orb start)", _sh("orb start"), True)
        if shutil.which("colima"):
            return ("start Colima (colima start)", _sh("colima start"), True)
        if not mac and shutil.which("systemctl"):
            return (f"start the Docker service ({sudo}systemctl enable --now docker)",
                    _sh(f"{sudo}systemctl enable --now docker"), True)
        return None
    # Not installed: a choice of tools, each (label, what it does, function, system, group). Doctor shows them
    # numbered under their group; Enter picks none.
    choices = []
    if mac:
        brew = shutil.which("brew")
        remote = bool(os.environ.get("SSH_CONNECTION") or os.environ.get("SSH_TTY"))
        cli_only = "command line only (works over ssh and on a fresh Mac)"
        screen = "apps you start at the Mac's screen" + (" (you're on ssh: you'll need to be at the Mac once)" if remote else "")
        if brew:
            choices.append(("Colima", "free and open source, no app window; runs Docker in a small Linux VM "
                            "(brew install colima docker && colima start --vm-type vz --memory 4)",
                            _sh("brew install colima docker && colima start --vm-type vz --memory 4"), True, cli_only))
        else:
            what = "Colima and the docker command" + ("" if shutil.which("limactl") else ", with Lima")
            choices.append(("Colima", "free and open source, no app window; runs Docker in a small Linux VM. Downloads "
                            f"{what} from their official releases into ~/.local/bin (checksums checked where published; "
                            "no Homebrew, no password), then runs colima start",
                            _install_colima_local, True, cli_only))
        for label, licence, cask, app, page in (
                ("Docker Desktop", "the most widely used; free for personal use and small companies",
                 "docker-desktop", "Docker", "https://docs.docker.com/desktop/setup/install/mac-install/"),
                ("OrbStack", "lighter and faster to start; free for personal use, paid for work use",
                 "orbstack", "OrbStack", "https://orbstack.dev/download")):
            if brew:
                choices.append((label, f"{licence}. Installs with Homebrew (brew install --cask {cask}) and starts it",
                                _sh(f"brew install --cask {cask} && open -a {app}"), True, screen))
            elif remote:
                choices.append((label, f"{licence}. Shows its download address, {page}",
                                (lambda page=page: print(f"  download it from {page} at the Mac (or copy it there)")),
                                "ask", screen))
            else:
                choices.append((label, f"{licence}. Opens its download page, {page} (no Homebrew here to install it with)",
                                _sh(f"open {page}"), "ask", screen))
    else:
        group = f'{sudo}usermod -aG docker "$USER"' if os.geteuid() != 0 else "true"
        pkg = next((name for pm, name in (("apt-get", "docker.io"), ("dnf", "moby-engine"), ("pacman", "docker"),
                                          ("zypper", "docker"), ("apk", "docker")) if shutil.which(pm)), None)
        cmd = _linux_install([pkg]) if pkg else None
        if cmd:
            choices.append(("your distribution's Docker", f"{' '.join(cmd)}, start it, add you to the docker group "
                            "(log out and in afterwards)",
                            _sh(f"{' '.join(cmd)} && {sudo}systemctl enable --now docker && {group}"), True, None))
        if shutil.which("curl") and shutil.which("systemctl"):
            choices.append(("Docker Engine from Docker", "newer than most distributions' package; runs Docker's own "
                            f"install script (curl -fsSL https://get.docker.com | {sudo}sh), then adds you to the "
                            "docker group (log out and in afterwards)",
                            _sh(f"curl -fsSL https://get.docker.com | {sudo}sh && {group}"), True, None))
        pod = next((["podman", "podman-docker"] for pm in ("apt-get", "dnf", "pacman") if shutil.which(pm)), None)
        if pod:
            choices.append(("Podman", "no background service; podman-docker gives it the docker command the courses "
                            f"use (mostly compatible; courses are tested with Docker): {' '.join(_linux_install(pod))}",
                            _sh(" ".join(_linux_install(pod))), True, None))
    other = ("Rancher Desktop, or Podman Desktop with its docker compatibility turned on" if mac else
             "Rancher Desktop, or your distribution's moby or containerd packages")
    choices.append(("Other", f"a tool you install yourself; anything that gives you a working docker command works, "
                    f"such as {other}. Install it, then run ./fz doctor again",
                    None, False, "or" if mac else None))
    system = True if any(c[3] is True for c in choices) else "ask"   # only download pages: nothing changes by itself
    return ("choose one to install: " + ", ".join(c[0] for c in choices), choices, system)


def _fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "fromzero-doctor"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def _sha_check(data, sums, name):
    """Raise unless data's SHA-256 is the one sums (a SHA256SUMS-style file) gives for name."""
    for line in sums.decode().splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[-1].lstrip("*").split("/")[-1] == name:
            if hashlib.sha256(data).hexdigest() != parts[0].lower():
                raise OSError(f"{name}: the download doesn't match its published checksum")
            return
    raise OSError(f"{name}: no published checksum for it")


def _colima_assets():
    """[(what, url, sums url or None, how)] for Lima (when missing), Colima and the docker command on this Mac."""
    arch = "arm64" if platform.machine() in ("arm64", "aarch64") else "x86_64"
    out = []
    if not shutil.which("limactl"):
        tag = json.loads(_fetch("https://api.github.com/repos/lima-vm/lima/releases/latest"))["tag_name"]
        base = f"https://github.com/lima-vm/lima/releases/download/{tag}/"
        out.append((f"Lima {tag}", base + f"lima-{tag.lstrip('v')}-Darwin-{arch}.tar.gz", base + "SHA256SUMS", "tree"))
    base = "https://github.com/abiosoft/colima/releases/latest/download/"
    out.append(("Colima", base + f"colima-Darwin-{arch}", base + f"colima-Darwin-{arch}.sha256sum", "colima"))
    index = "https://download.docker.com/mac/static/stable/" + ("aarch64" if arch == "arm64" else "x86_64") + "/"
    versions = re.findall(r"docker-(\d+)\.(\d+)\.(\d+)\.tgz", _fetch(index).decode())
    newest = ".".join(max(versions, key=lambda v: tuple(map(int, v))))
    out.append((f"the docker command {newest}", index + f"docker-{newest}.tgz", None, "docker"))
    return out


def _safe_member(m):
    """True when a tar entry stays inside the folder it's extracted into: no absolute or ../ name, no device, and a
    link only to somewhere inside (Lima ships share/doc/lima/templates -> ../../lima/templates, which is fine)."""
    if m.name.startswith("/") or ".." in Path(m.name).parts or m.isdev():
        return False
    if m.issym() or m.islnk():
        if os.path.isabs(m.linkname):
            return False
        base = os.path.dirname(m.name) if m.issym() else ""     # a hard link's target is relative to the top
        target = os.path.normpath(os.path.join(base, m.linkname))
        return not (target == ".." or target.startswith("../"))
    return True


def _install_colima_local():
    """Lima (when missing), Colima and the docker command into ~/.local, from their official release downloads,
    checked against the published SHA-256 where there is one (Docker publishes none for these); then colima start.
    No Homebrew and no password, so it works over ssh on a fresh Mac."""
    local = Path.home() / ".local"
    bindir = local / "bin"
    bindir.mkdir(parents=True, exist_ok=True)
    for what, url, sums, how in _colima_assets():
        print(f"  downloading {what}: {url}")
        data = _fetch(url)
        name = url.rsplit("/", 1)[1]
        if sums:
            _sha_check(data, _fetch(sums), name)
        else:
            print("    (no published checksum for this one; downloaded over https from Docker)")
        if how == "colima":
            (bindir / "colima").write_bytes(data)
            (bindir / "colima").chmod(0o755)
            continue
        with tarfile.open(fileobj=io.BytesIO(data)) as t:
            for m in t.getmembers():
                if not _safe_member(m):
                    raise OSError(f"{name}: unsafe path in the archive: {m.name}")
            if how == "tree":                                  # Lima: bin/limactl, share/lima, ... under ~/.local
                t.extractall(local)
            else:                                              # docker: only docker/docker, as ~/.local/bin/docker
                f = t.extractfile("docker/docker")
                (bindir / "docker").write_bytes(f.read())
                (bindir / "docker").chmod(0o755)
    env = dict(os.environ, PATH=f"{bindir}:{os.environ.get('PATH', '')}")
    print("  starting Colima (colima start --vm-type vz --memory 4); the first start downloads its VM image ...")
    subprocess.check_call([str(bindir / "colima"), "start", "--vm-type", "vz", "--memory", "4"], env=env)
    if str(bindir) not in os.environ.get("PATH", "").split(":"):
        print(f'  add ~/.local/bin to your PATH: put  export PATH="$HOME/.local/bin:$PATH"  in ~/.zshrc')
    print("  after a restart of the Mac, run: colima start")


def _docker_off_path():
    """Where an installed docker command is when it isn't on the PATH (Docker Desktop, OrbStack and Rancher
    Desktop put it in their own folders), or ''."""
    home = Path.home()
    for f in (home / ".docker/bin/docker", Path("/Applications/Docker.app/Contents/Resources/bin/docker"),
              home / ".orbstack/bin/docker", Path("/Applications/OrbStack.app/Contents/MacOS/xbin/docker"),
              home / ".rd/bin/docker"):
        if f.exists():
            return str(f).replace(str(home), "~", 1)
    return ""


def _git_check():
    """git keeps the versions of your guides (checkpoints, history, undo of a fix): required."""
    group = "versions of your guides"
    if build.real_git():
        return (group, "git", True, "", None)
    if sys.platform == "darwin":
        return (group, "git: not installed (macOS has only a placeholder until Apple's command line tools are in). "
                "Without git, versions of your guides won't be saved (no checkpoints, history or undo of a fix)", False,
                "install Apple's command line tools: xcode-select --install (at the Mac's screen)",
                ("install Apple's command line tools (xcode-select --install opens Apple's installer window)",
                 lambda: subprocess.check_call(["xcode-select", "--install"]), True))
    cmd = _linux_install(["git"])
    return (group, "git: not installed. Without git, versions of your guides won't be saved (no checkpoints, history "
            "or undo of a fix)", False, "install git with your package manager",
            (f"run: {' '.join(cmd)}", lambda: subprocess.check_call(cmd), True) if cmd else None)


def _lab_tools():
    """The container and VM tools found on this computer. None is required: doctor offers to install or start
    Docker (and, on a Mac with Homebrew, Lima), always asking first, default No. Courses use the docker command,
    whichever tool provides it."""
    out = []
    if shutil.which("docker"):
        try:
            r = subprocess.run(["docker", "info", "--format", "{{.OperatingSystem}}"], capture_output=True, text=True,
                               timeout=15)
            code, os_name, why = r.returncode, r.stdout.strip(), r.stderr
        except (OSError, subprocess.TimeoutExpired) as e:
            code, os_name, why = 1, "", str(e)
        out.append((LAB, f"docker: running ({os_name})" if code == 0 else "docker: installed, not running", code == 0,
                    "start it (Docker Desktop, OrbStack or Colima), or on Linux check you're in the docker group",
                    None if code == 0 else _docker_fix(True, why)))
    elif _docker_off_path():
        where = _docker_off_path()
        out.append((LAB, f"docker: installed ({where}), but not on your PATH", False,
                    f'add it to your PATH: put  export PATH="{os.path.dirname(where).replace("~", "$HOME", 1)}:$PATH"  in ~/.zshrc (or your '
                    "shell's startup file) and open a new terminal" + ("; or in Docker Desktop: Settings > Advanced > "
                    "System (asks for your password)" if "Docker.app" in where or ".docker" in where else ""), None))
    else:
        out.append((LAB, "docker: not installed (Docker Desktop, OrbStack, Colima or Podman provide it)", False,
                    "only if you want it: https://docs.docker.com/get-started/get-docker/", _docker_fix(False, "")))
    for cmd, what in (("podman", "Podman"), ("nerdctl", "nerdctl"), ("colima", "Colima"), ("orb", "OrbStack"),
                      ("multipass", "Multipass, for Ubuntu VMs")):
        if shutil.which(cmd):
            note = ("; courses use the docker command: install podman-docker, or alias docker=podman"
                    if cmd == "podman" and not shutil.which("docker") else "")
            out.append((LAB, f"{what} ({cmd}){note}", True, "", None))
    lima_fix = (("install Lima with Homebrew (brew install lima)", _sh("brew install lima"), True)
                if sys.platform == "darwin" and shutil.which("brew") else None)
    out.append((LAB, "Lima, for Linux VMs (limactl)" if shutil.which("limactl") else "Lima, for Linux VMs: not installed",
                bool(shutil.which("limactl")), "only if you want it: https://lima-vm.io/docs/installation/", lima_fix))
    return out


def chrome_bin():
    return C["tools"]["chrome"] or find_chrome()


def _report(checks):
    group = None
    for g, name, ok, hint, fix in checks:
        if g != group:
            print(f"{g}:")
            group = g
        tail = "" if ok else (f"\n            fix: {fix[0]}" + ("  [changes your system]" if fix[2] is True else "")
                              if fix else f"\n            you: {hint}" if hint else "")
        soft = g.startswith(("lab tools", "optional"))         # nice to have / any one is enough: not a problem
        print(f"  {'ok     ' if ok else 'no     ' if soft else 'PROBLEM' if g in ('settings', 'skills') else 'MISSING'} {name}{tail}")


def cmd_doctor(args):
    """Report what's missing and the fix for each, then ask before every fix.
    --fix pre-approves the fixes that stay inside this folder; fixes that change your system are always asked."""
    from .version import describe
    print(f"fromzero {describe()}")                      # first line: what a bug report needs
    checks = _checks()
    _report(checks)
    todo = [c for c in checks if not c[2] and c[4]]
    if not any(c[2] and c[1].startswith("docker") for c in checks if c[0] == LAB):
        lima = shutil.which("limactl")
        print("\nnote: no running docker. You don't need it to read guides, or for courses that run on this computer as\n"
              "it is (Git, SQLite, a language, an algorithm). A course you create later may want one, for practicals that\n"
              "run a server in a container" + (" (Lima is here for ones that need a Linux VM)" if lima else
                                               ", or Lima for ones that need a Linux VM") + ".\n"
              "To add one now, pick it from the list below; Enter skips.")
    if not todo:
        print("\nnothing to fix" + ("" if all(c[2] for c in checks) else ": the rest is up to you (see the hints above)"))
        print(f"guides: {', '.join(g['slug'] for g in build.discover()) or 'none'}")
        return
    auto = "--fix" in args
    tty = sys.stdin.isatty()
    if not tty and not (auto and any(not c[4][2] for c in todo)):
        print("\nnothing was changed. Run ./fz doctor in a terminal to approve the fixes above one by one.")
        return
    print(f"\n{len(todo)} fix(es) proposed. Nothing changes unless you say yes.")
    done = 0
    for _g, name, _ok, _hint, (what, fn, system) in todo:
        if isinstance(fn, list):                       # a choice: numbered, Enter for none; never pre-approved
            if not tty:
                print(f"skipped: {name}: it needs a choice in a terminal")
                continue
            print(f"{name}\n  {what.split(':')[0]}" + (" (each changes your system):" if system is True else ":"))
            heading = None
            for i, (label, desc, _f, _s, grp) in enumerate(fn, 1):
                if grp and grp != heading:
                    print(f"   {grp}:")
                    heading = grp
                print(f"    {i}) {label}: {desc}")
            try:
                answer = input(f"  Which one? [1-{len(fn)}, Enter for none] ").strip()
            except EOFError:
                answer = ""
            if not (answer.isdigit() and 1 <= int(answer) <= len(fn)):
                print("  skipped")
                continue
            name, fn, system = fn[int(answer) - 1][0], fn[int(answer) - 1][2], fn[int(answer) - 1][3]
            if fn is None:                             # Other: the learner installs it themselves
                print("  install it and start it, then run ./fz doctor again to see it listed")
                continue
        elif auto and not system:
            print(f"{name}: {what} (pre-approved by --fix)")
        elif not tty:
            print(f"skipped: {name}: it needs a yes in a terminal")
            continue
        else:
            q = f"{name}\n  will {what}\n  " + ("This changes your system. Do it? [y/N] " if system is True else
                                                  "Do it? [y/N] " if system else "Do it? [Y/n] ")
            try:
                answer = input(q).strip().lower()
            except EOFError:
                answer = "n"
            if answer not in (("y", "yes") if system else ("", "y", "yes")):
                print("  skipped")
                continue
        try:
            fn()
            if system == "ask":                        # it only opened a page: the install is the learner's
                print(f"  opened its download page in your browser (if nothing opened, use the address above).\n"
                      f"  Install {name}, start it once, then run ./fz doctor again.")
                continue
            print(f"  done: {name}")
            done += 1
        except (subprocess.CalledProcessError, OSError, SystemExit) as e:
            print(f"  failed: {name}: {e}")
    if not done:
        print("\nnothing was changed")
        return
    print("\nafter fixing:")
    _report(_checks())
    if not shutil.which("claude"):
        print("\nif Claude Code was just installed, open a new terminal (so it's on your PATH) and run `claude` once to log in")


MDBOOK_VERSION = "v0.5.3"
MDBOOK_BUILDS = {("Darwin", "arm64"): "aarch64-apple-darwin", ("Darwin", "x86_64"): "x86_64-apple-darwin",
                 ("Linux", "x86_64"): "x86_64-unknown-linux-musl", ("Linux", "aarch64"): "aarch64-unknown-linux-musl"}


def cmd_install_mdbook(_):
    """Download the mdbook release binary for this machine into .fz/bin (nothing is installed system-wide)."""
    import tarfile
    import urllib.request
    target = MDBOOK_BUILDS.get((platform.system(), platform.machine()))
    if not target:
        sys.exit(f"no prebuilt mdbook for {platform.system()} {platform.machine()}: "
                 "see https://rust-lang.github.io/mdBook/guide/installation.html")
    url = f"https://github.com/rust-lang/mdBook/releases/download/{MDBOOK_VERSION}/mdbook-{MDBOOK_VERSION}-{target}.tar.gz"
    dest = build.STATE / "bin"
    dest.mkdir(parents=True, exist_ok=True)
    print(f"downloading {url}")
    tgz, _ = urllib.request.urlretrieve(url)
    with tarfile.open(tgz) as t:
        member = t.getmember("mdbook")
        with t.extractfile(member) as src, open(dest / "mdbook", "wb") as out:
            shutil.copyfileobj(src, out)
    os.chmod(dest / "mdbook", 0o755)
    print(subprocess.run([str(dest / "mdbook"), "--version"], capture_output=True, text=True).stdout.strip(), "->", dest / "mdbook")


# --- optional: start the server at login --------------------------------------------
#
# Linux: a systemd *user* unit. macOS: a launchd agent. Both are per-user files (no sudo), run `fz serve`
# from this folder with the PATH you have now (so claude, mdbook and uv are found), restart it if it
# dies, and log to .fz/serve.log. `./fz autostart off` removes them again.

UNIT = Path.home() / ".config" / "systemd" / "user" / "fromzero.service"
PLIST = Path.home() / "Library" / "LaunchAgents" / "dev.fromzero.serve.plist"
LABEL = "dev.fromzero.serve"


def autostart_files(port):
    log = build.STATE / "serve.log"
    path = os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin")
    unit = f"""[Unit]
Description=fromzero guides (books, Ask and Fix) on http://localhost:{port}
After=network-online.target

[Service]
WorkingDirectory={ROOT}
Environment=PATH={path}
ExecStart="{ROOT / 'fz'}" serve --port {port}
Restart=on-failure
RestartSec=10
StandardOutput=append:{log}
StandardError=append:{log}

[Install]
WantedBy=default.target
"""
    esc = lambda t: str(t).replace("&", "&amp;").replace("<", "&lt;")
    plist = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>{LABEL}</string>
  <key>ProgramArguments</key><array><string>{esc(ROOT / 'fz')}</string><string>serve</string><string>--port</string><string>{port}</string></array>
  <key>WorkingDirectory</key><string>{esc(ROOT)}</string>
  <key>EnvironmentVariables</key><dict><key>PATH</key><string>{esc(path)}</string></dict>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><dict><key>SuccessfulExit</key><false/></dict>
  <key>StandardOutPath</key><string>{esc(log)}</string>
  <key>StandardErrorPath</key><string>{esc(log)}</string>
</dict></plist>
"""
    return unit, plist


def cmd_autostart(args):
    action = args[0] if args else "status"
    port = int(args[args.index("--port") + 1]) if "--port" in args else C["server"]["port"]
    mac = sys.platform == "darwin"
    if not mac and not (sys.platform.startswith("linux") and shutil.which("systemctl")):
        sys.exit("autostart supports macOS (launchd) and Linux with systemd; elsewhere, start ./fz serve yourself")
    target = f"gui/{os.getuid()}"
    quiet = dict(stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if action == "on":
        ensure_deps()                                        # so the first automatic start doesn't have to install anything
        build.STATE.mkdir(parents=True, exist_ok=True)
        unit, plist = autostart_files(port)
        if mac:
            PLIST.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(["launchctl", "bootout", target, str(PLIST)], **quiet)
            PLIST.write_text(plist)
            subprocess.check_call(["launchctl", "bootstrap", target, str(PLIST)])
            print(f"on: starts when you log in ({PLIST})")
        else:
            UNIT.parent.mkdir(parents=True, exist_ok=True)
            UNIT.write_text(unit)
            subprocess.check_call(["systemctl", "--user", "daemon-reload"])
            subprocess.check_call(["systemctl", "--user", "enable", "--now", "fromzero.service"])
            print(f"on: starts when you log in ({UNIT})")
            print("    to start it at boot, before anyone logs in:  sudo loginctl enable-linger $USER")
        print(f"    http://localhost:{port}/   log: {build.STATE / 'serve.log'}   undo: ./fz autostart off")
    elif action == "off":
        if mac:
            subprocess.run(["launchctl", "bootout", target, str(PLIST)], **quiet)
            PLIST.unlink(missing_ok=True)
        else:
            subprocess.run(["systemctl", "--user", "disable", "--now", "fromzero.service"], **quiet)
            UNIT.unlink(missing_ok=True)
            subprocess.run(["systemctl", "--user", "daemon-reload"], **quiet)
        print("off: the server no longer starts by itself (and was stopped if autostart had started it)")
    elif action == "status":
        f = PLIST if mac else UNIT
        if not f.exists():
            return print("autostart is off")
        if mac:
            up = subprocess.run(["launchctl", "print", f"{target}/{LABEL}"], **quiet).returncode == 0
        else:
            up = subprocess.run(["systemctl", "--user", "is-active", "--quiet", "fromzero.service"]).returncode == 0
        print(f"autostart is on ({f}); the server is {'running' if up else 'NOT running: see .fz/serve.log'}")
    else:
        sys.exit("usage: ./fz autostart on [--port 8800] | off | status")


PLAYWRIGHT = "1.49.1"     # the version `./fz doctor` installs a standalone Chromium with (npx playwright install chromium)


def is_snap(path):
    """A snap's launcher (Ubuntu's chromium): it can't start inside Claude Code's sandbox on Linux, because snap asks
    systemd for a confinement scope over D-Bus and systemd refuses a process from the sandbox's own process namespace."""
    try:
        return str(Path(path).resolve()).startswith("/snap/") or str(path).startswith("/snap/")
    except OSError:
        return False


def find_chrome():
    """The browser lint and ./fz shot use: a standalone one first; a snap only when there's nothing else."""
    found = [shutil.which(n) for n in ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable", "chrome")]
    found += [p for p in ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                          "/Applications/Chromium.app/Contents/MacOS/Chromium") if os.path.exists(p)]
    cached = sorted(Path.home().glob(".cache/ms-playwright/chromium-*/chrome-linux/chrome"))      # a Playwright download
    found += [str(cached[-1])] if cached else []
    found = [f for f in found if f]
    return next((f for f in found if not is_snap(f)), found[0] if found else None)


def chrome_starts(chrome):
    """'' when the browser starts and renders a page; otherwise the reason, in one line."""
    try:
        r = subprocess.run([chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--dump-dom",
                            "data:text/html,<p id=fz>ok</p>"], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError) as e:
        return str(e)[:200]
    if 'id="fz"' in r.stdout:
        return ""
    lines = [l for l in r.stderr.splitlines() if l.strip() and "dbus" not in l.lower()] or ["no output"]
    return lines[-1].strip()[:200]


def _chrome_check():
    """doctor: is there a browser for the animation checks, does it start, and will it start inside Claude Code's
    sandbox (a snap won't, on Linux)? Fix: a standalone Chromium from Playwright, in ~/.cache (no sudo)."""
    name = "Chrome or Chromium (Claude checks animation layouts by rendering them)"
    chrome = chrome_bin()
    npx = shutil.which("npx")
    fix = None
    if sys.platform.startswith("linux") and npx:
        cmd = [npx, "-y", f"playwright@{PLAYWRIGHT}", "install", "chromium"]
        fix = (f"download a standalone Chromium into ~/.cache/ms-playwright (about 150 MB, no sudo): {' '.join(cmd[1:])}; "
               "lint uses it from then on", lambda: subprocess.check_call(cmd), True)
    if not chrome:
        return ("optional", name, False, "install Chrome or Chromium, or set tools.chrome in my-guides/config.toml", fix)
    why = chrome_starts(chrome)
    if why:
        return ("optional", f"{name}: {chrome} doesn't start ({why})", False,
                "install another Chrome or Chromium, or set tools.chrome in my-guides/config.toml", fix)
    if sys.platform.startswith("linux") and is_snap(chrome):
        return ("optional", f"{name}: {chrome} is a snap, which can't start inside Claude Code's sandbox, so animations "
                            "aren't checked while Claude writes (they are when you run ./fz lint yourself)", False,
                "install a standalone Chromium (npx playwright install chromium) or set tools.chrome in my-guides/config.toml", fix)
    return ("optional", name, True, "", None)


def cmd_shot(args):
    """Screenshot one step of an animation (static mode, no transitions), to check its layout."""
    if len(args) != 3:
        sys.exit("usage: ./fz shot <anim.html> <step> <out.png>")
    chrome = chrome_bin()
    if not chrome:
        sys.exit("no Chrome/Chromium found: install one or set tools.chrome in my-guides/config.toml")
    url = Path(args[0]).resolve().as_uri() + f"#step={args[1]}&static"
    subprocess.run([chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", "--window-size=1000,860",
                    "--virtual-time-budget=2500", f"--screenshot={Path(args[2]).resolve()}", url],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(args[2] if Path(args[2]).is_file() else "no screenshot was written")


# --- flags: what the /fromzero-fix skill uses -----------------------------------------

def source_file(f):
    return build.guide_dir(f["guide"]) / build.source_rel(f.get("page"), f.get("anim"))


def locate(path, text):
    """Line range of `text` in the file, comparing with whitespace/markdown punctuation removed. None if not found."""
    if not path.is_file():
        return None
    chars, line_of = [], []
    for n, line in enumerate(open(path, encoding="utf-8", errors="replace"), 1):
        for ch in STRIP.sub("", line):
            chars.append(ch)
            line_of.append(n)
    hay, needle = "".join(chars), STRIP.sub("", text)
    for part in (needle, needle[:60], needle[-60:], needle[:25]):
        if len(part) >= 8 or part == needle:
            i = hay.find(part) if part else -1
            if i >= 0:
                return line_of[i], line_of[min(i + len(part), len(line_of)) - 1]
    return None


def cmd_flags(args):
    sub = args[0] if args else "list"
    rest = args[1:]
    if sub == "set":
        if len(rest) < 2 or rest[1] not in store.STATUSES:
            sys.exit(f"usage: ./fz flags set <id> <{'|'.join(sorted(store.STATUSES))}> [\"resolution\"]")
        print("ok" if store.set_status(rest[0], rest[1], rest[2] if len(rest) > 2 else None) else "no such flag")
        return
    if sub == "counts":
        counts = {}
        for f in store.flags():
            if f.get("status") in ("open", "proposed"):
                counts.setdefault(f["guide"], {"open": 0, "proposed": 0})[f["status"]] += 1
        for g, c in sorted(counts.items()):
            print(f"{g:24} open {c['open']:3}   proposed {c['proposed']:3}")
        if not counts:
            print("no open flags")
        return
    if sub != "list":
        sys.exit(USAGE)
    status = rest[rest.index("--status") + 1] if "--status" in rest else "open,proposed"
    slug = next((a for a in rest if not a.startswith("--") and a != status), None)
    items = [f for f in store.flags() if f.get("status") in status.split(",") and (not slug or f.get("guide") == slug)]
    for f in items:
        src = source_file(f)
        f["source"] = str(src.relative_to(ROOT)) if src.is_relative_to(ROOT) else str(src)
        loc = None if f.get("anim") else locate(src, f["selected"])
        f["lines"] = list(loc) if loc else None
    if "--json" in rest:
        print(json.dumps(items, indent=1, ensure_ascii=False))
        return
    for f in items:
        where = f["source"]
        if f.get("anim"):
            where += f"  (animation step {f['step']})"
        elif f["lines"]:
            where += f":{f['lines'][0]}" + (f"-{f['lines'][1]}" if f["lines"][1] != f["lines"][0] else "")
        else:
            where += "  (text not found: search by hand; the source may have changed)"
        fix = (f.get("fix") or {}).get("state")
        print(f"\n[{f['id']}] {f['status'].upper()}{'  (fix ' + fix + ')' if fix else ''}  {where}")
        print(f"  heading : {f.get('heading', '')}")
        print(f"  reasons : {', '.join(f.get('tags') or []) or '-'}")
        print(f"  note    : {f.get('note') or '-'}")
        sel = " ".join(f["selected"].split())
        print(f"  flagged : {sel[:300]}{'…' if len(sel) > 300 else ''}")
        if f.get("thread_id"):
            print(f"  thread  : .fz/threads/{f['thread_id']}.json  (the Ask discussion behind this flag)")
        if f.get("resolution"):
            print(f"  proposed/resolution: {f['resolution']}")
    print(f"\n{len(items)} flag(s)" if items else f"no flags with status {status}" + (f" for {slug}" if slug else ""))


def _slug(args, usage):
    slugs = [a for a in args if not a.startswith("--")]
    if not slugs or not build.VALID_SLUG.match(slugs[0]) or not build.guide_dir(slugs[0]).is_dir():
        sys.exit(f"usage: {usage}" + (f"\nno guide {slugs[0]!r}" if slugs else ""))
    return slugs[0], slugs[1:]


def cmd_history(args):
    from . import history
    slug, rest = _slug(args, "./fz history <slug> [page source, e.g. chapters/02-x/concepts.md]")
    page = rest[0] if rest else None
    w = history.where(slug)
    if not w:
        sys.exit(f"{slug}: not in a git repository, so it has no versions")
    vs = history.versions(slug, page)
    pend = history.pending(slug) if w[2] else []           # a sample's uncommitted files are the kit's business
    if pend:
        print(f"not saved yet: {len(pend)} file(s) changed since the last version  (./fz diff {slug}; ./fz save {slug} \"...\")")
    for v in vs:
        changed = ", ".join(f"{f['path']} +{f['added']} -{f['removed']}" for f in v["files"][:4])
        more = f", {len(v['files']) - 4} more" if len(v["files"]) > 4 else ""
        print(f"{v['rev']}  {history.when(v['ts'])}  {v['message']}\n          {changed}{more}")
    if not vs:
        print(f"{slug}: no versions yet" + ("" if w[2] else " (a sample's versions are the kit's git history)"))


def cmd_diff(args):
    from . import history
    slug, rest = _slug(args, "./fz diff <slug> [version] [page]")
    rev = next((r for r in rest if re.fullmatch(r"[0-9a-f]{4,40}", r)), None)
    page = next((r for r in rest if r != rev), None)
    try:
        out = history.diff(slug, rev, page)
    except ValueError as e:
        sys.exit(str(e))
    print(out.rstrip() or ("no changes since the last version" if not rev else "that version didn't change this guide"))


def cmd_save(args):
    from . import history
    slug, rest = _slug(args, './fz save <slug> "what changed"')
    try:
        rev = history.save(slug, " ".join(rest) or "saved by hand")
    except RuntimeError as e:
        sys.exit(str(e))
    print(f"{slug}: saved as version {rev}" if rev else f"{slug}: nothing changed since the last version")


def cmd_restore(args):
    from . import history
    slug, rest = _slug(args, "./fz restore <slug> <version>")
    if not rest:
        sys.exit(f"usage: ./fz restore <slug> <version>   (./fz history {slug} lists them)")
    try:
        rev = history.restore(slug, rest[0])
    except (RuntimeError, ValueError) as e:
        sys.exit(str(e))
    print(f"{slug}: back to version {rest[0]}, saved as {rev}" if rev else f"{slug}: already as it was at {rest[0]}")
    build.build([slug])


def cmd_undo(args):
    from . import history
    slug, rest = _slug(args, "./fz undo <slug> <version>")
    if not rest:
        sys.exit(f"usage: ./fz undo <slug> <version>   (./fz history {slug} lists them)")
    try:
        rev = history.undo(slug, rest[0], f"undid version {rest[0]}")
    except (RuntimeError, ValueError) as e:
        sys.exit(str(e))
    print(f"{slug}: took out what version {rest[0]} changed, saved as {rev}")
    build.build([slug])


STATS = build.STATE / "stats.jsonl"
COUNTS = ("lint", "evidence", "must", "should", "consider")


def cmd_checkpoint(args):
    """Called by /fromzero-guide at each checkpoint: a version of the guide, and one line of first-draft stats."""
    from . import history, lint
    slug, rest = _slug(args, './fz checkpoint <slug> "label" [--lint N] [--evidence N] [--must N] [--should N] [--consider N]')
    nums = {}
    for k in COUNTS:
        if f"--{k}" in args:
            v = args[args.index(f"--{k}") + 1]
            if not v.isdigit():
                sys.exit(f"--{k} takes a number")
            nums[k] = int(v)
    label = " ".join(r for r in rest if not r.isdigit()) or "checkpoint"
    g = build.guide_dir(slug)
    rows = read_stats()
    prev = [r for r in rows if r["slug"] == slug]
    files = [p for p in g.rglob("*") if p.is_file() and ".git" not in p.parts]
    start = prev[-1]["ts"] if prev else min((p.stat().st_mtime for p in files), default=time.time())
    lessons, practicals = sorted(g.glob("chapters/[0-9]*/concepts.md")), sorted(g.glob("labs/*/README.md"))
    words = sum(lint.main_words(p)[0] for p in lessons + practicals)
    from .share import set_date
    set_date(g)                                        # guide.toml: its commands were last run today
    try:
        rev = history.save(slug, f"checkpoint: {label}")
    except RuntimeError as e:
        rev = None
        print(f"note: no version saved ({e})")
    row = {"ts": int(time.time()), "slug": slug, "label": label, "batch": len(prev) + 1,
           "minutes": round((time.time() - start) / 60), "lessons": len(lessons), "practicals": len(practicals),
           "words": words, "version": rev, **nums}
    STATS.parent.mkdir(parents=True, exist_ok=True)
    with build.locked("stats"), open(STATS, "a") as f:
        f.write(json.dumps(row) + "\n")
    print(f"{slug}: checkpoint {row['batch']} recorded ({label})" + (f", saved as version {rev}" if rev else ""))
    known = sorted({g["slug"] for g in build.discover()} | {slug})
    ps = course_processes(known)[slug]
    boxes = [n for k, n in course_leftovers(known)[slug] if k == "container"]
    if ps or boxes:
        print("left by this course (fine only if Progress lists it under left running; otherwise ./fz clean "
              f"{slug} --yes removes it):")
        for pid, cmd in ps:
            print(f"  process {pid}  {_short_command(cmd)}")
        for n in boxes:
            print(f"  container {n}")


def read_stats():
    rows = []
    try:
        for l in STATS.read_text().splitlines():
            try:
                rows.append(json.loads(l))
            except json.JSONDecodeError:
                pass
    except OSError:
        pass
    return rows


def cmd_stats(args):
    slug = next((a for a in args if not a.startswith("--")), None)
    rows = [r for r in read_stats() if not slug or r["slug"] == slug]
    if not rows:
        sys.exit("no checkpoints recorded yet: /fromzero-guide records one at each checkpoint (./fz checkpoint)")
    print("First-draft quality at each checkpoint. lint: problems on the first ./fz lint of the batch; evidence:\n"
          "numbers with no evidence then; must/should/consider: the reviewer's findings. Lower is better.\n"
          "new: words the batch added; m+s/1k: must + should per 1,000 of them. A round that added no lesson or\n"
          "practical (fixes, a whole-course review) shows '-' there and doesn't count in the summary.\n")
    head = (f"{'date':10}  {'guide':22} {'#':>2}  {'label':24} {'min':>4} {'pages':>5} {'words':>6} {'new':>6}"
            + "".join(f"{k:>9}" for k in COUNTS) + f"{'m+s/1k':>8}")
    print(head + "\n" + "-" * len(head))
    last, writing = {}, []                                # per guide: the previous row's pages and words
    for r in rows:
        pages = r.get("lessons", 0) + r.get("practicals", 0)
        pp, pw = last.get(r["slug"], (0, 0))
        last[r["slug"]] = (pages, r.get("words", 0))
        new = r.get("words", 0) - pw
        rate = None
        if pages > pp and new > 0 and all(k in r for k in ("must", "should")):
            rate = (r["must"] + r["should"]) / (new / 1000)
            writing.append((r, rate))
        print(f"{time.strftime('%Y-%m-%d', time.localtime(r['ts']))}  {r['slug'][:22]:22} {r.get('batch', 0):>2}  "
              f"{r.get('label', '')[:24]:24} {r.get('minutes', 0):>4} {pages:>5} {r.get('words', 0):>6} "
              f"{new if pages > pp else '-':>6}"
              + "".join(f"{r[k] if k in r else '-':>9}" for k in COUNTS)
              + f"{f'{rate:.1f}' if rate is not None else '-':>8}")
    if len(writing) > 1:
        print(f"\nmust + should per 1,000 new words, in batches that added pages: first {writing[0][1]:.1f}, "
              f"latest {writing[-1][1]:.1f}, all {sum(x for _, x in writing) / len(writing):.1f} on average "
              f"({len(writing)} batches)")


def course_leftovers(slugs):
    """{slug: [(kind, name)]}: Docker containers, volumes and networks the writer or its agents left behind for each
    course: named fzv-<slug>-... (the skill names everything it starts that way). A learner's own practical
    containers (named by the course, with its label) aren't matched: ./lab reset is theirs. Empty without Docker."""
    docker = shutil.which("docker")
    out = {s: [] for s in slugs}
    if not docker or not slugs:
        return out
    by_len = sorted(slugs, key=len, reverse=True)          # fzv-pg-explain-in-depth-db belongs to the longer slug
    for kind, cmd in (("container", ["ps", "-a"]), ("volume", ["volume", "ls"]), ("network", ["network", "ls"])):
        try:
            r = subprocess.run([docker, *cmd, "--format", "{{.Names}}" if kind == "container" else "{{.Name}}"],
                               capture_output=True, text=True, timeout=20)
        except (OSError, subprocess.SubprocessError):
            return out
        for name in r.stdout.split() if r.returncode == 0 else []:
            s = next((s for s in by_len if name.startswith(f"fzv-{s}-")), None)
            if s:
                out[s].append((kind, name))
    return out


def _process_table():
    """[(pid, parent, has a terminal, command)] of this user's processes."""
    try:
        r = subprocess.run(["ps", "-axww", "-o", "pid=,ppid=,uid=,tty=,command="], capture_output=True, text=True,
                           errors="replace", timeout=20)
    except (OSError, subprocess.SubprocessError):
        return []
    out = []
    for line in r.stdout.splitlines():
        p = line.split(None, 4)
        if len(p) == 5 and all(x.isdigit() for x in p[:3]) and int(p[2]) == os.getuid():
            out.append((int(p[0]), int(p[1]), not p[3].startswith("?"), p[4]))
    return out


def _process_folders(pids):
    """{pid: the folder it runs in}, where the system tells."""
    if Path("/proc/self/cwd").exists():
        out = {}
        for pid in pids:
            try:
                out[pid] = os.readlink(f"/proc/{pid}/cwd")
            except OSError:
                pass
        return out
    lsof = shutil.which("lsof")
    if not lsof:
        return {}
    try:
        r = subprocess.run([lsof, "-a", "-u", str(os.getuid()), "-d", "cwd", "-Fpn"], capture_output=True, text=True,
                           errors="replace", timeout=20)
    except (OSError, subprocess.SubprocessError):
        return {}
    out, pid = {}, None
    for line in r.stdout.splitlines():
        if line[:1] == "p" and line[1:].isdigit():
            pid = int(line[1:])
        elif line[:1] == "n" and pid is not None:
            out[pid] = line[1:]
    return out


def course_processes(slugs):
    """{slug: [(pid, command)]}: shells and programs the writer or its agents left running for each course: their
    command names its scratch folder or its fzv-<slug>- objects, or they run in that folder. Never this command or
    the ones that started it, a claude session, or anything in a terminal (that's someone at work). Inside a
    sandbox that hides other processes, none are seen."""
    table = _process_table()
    parent = {pid: pp for pid, pp, _, _ in table}
    mine, p = set(), os.getpid()
    while p and p not in mine:
        mine.add(p)
        p = parent.get(p, 0)
    table = [t for t in table if t[0] not in mine and not t[2]
             and os.path.basename(t[3].split(None, 1)[0]) != "claude"]
    folders = _process_folders([t[0] for t in table])
    out = {s: [] for s in slugs}
    roots = {str(build.SCRATCH), str(build.SCRATCH.resolve())}
    by_len = sorted(slugs, key=len, reverse=True)
    for pid, _, _, cmd in table:
        cwd = folders.get(pid, "").removesuffix(" (deleted)")
        s = next((s for s in by_len if any(cwd == f"{r}/{s}" or cwd.startswith(f"{r}/{s}/") for r in roots)
                  or re.search(rf"(?:{'|'.join(map(re.escape, sorted(roots)))})/{re.escape(s)}(?![\w.-])", cmd)
                  or re.search(rf"(?<![\w-])fzv-{re.escape(s)}-", cmd)), None)
        if s:
            out[s].append((pid, cmd))
    return out


def _short_command(cmd):
    """One line of it, without the wrapper Claude Code puts around a shell command."""
    cmd = re.sub(r"^\S*(?:bash|zsh|sh) -c source .*?\beval '", "", " ".join(cmd.split()))
    return cmd if len(cmd) <= 110 else cmd[:107] + "..."


def stop_processes(found):
    """Ask each to end, then make it. found: [(pid, command)]. Only one that is still the same command: pids get
    reused. Returns the pids still running."""
    for sig, wait in ((signal.SIGTERM, 3), (signal.SIGKILL, 2)):
        now = {pid: cmd for pid, _, _, cmd in _process_table()}
        left = [(pid, cmd) for pid, cmd in found if now.get(pid) == cmd]
        for pid, _ in left:
            try:
                os.kill(pid, sig)
            except OSError:
                pass
        end = time.time() + wait
        while left and time.time() < end:
            time.sleep(0.2)
            now = {pid: cmd for pid, _, _, cmd in _process_table()}
            left = [(pid, cmd) for pid, cmd in left if now.get(pid) == cmd]
        if not left:
            return []
    return [pid for pid, _ in left]


def cmd_clean(args):
    """Delete a course's scratch folder (.fz/scratch/<slug>/) and the Docker containers, volumes and networks the
    writer left for it (named fzv-<slug>-...), and stop the shells and programs it left running, after showing them
    and asking; nothing else. No argument: list them."""
    have = dict(build.scratch_dirs())
    yes = "--yes" in args
    args = [a for a in args if a != "--yes"]
    known = set(have) | {g["slug"] for g in build.discover()}
    slugs = sorted(n for n in known if build.VALID_SLUG.match(n))
    left, procs = course_leftovers(slugs), course_processes(slugs)
    found = sorted(set(have) | {s for s, objs in left.items() if objs} | {s for s, ps in procs.items() if ps})
    if not args:
        names = found
        if not names:
            print("nothing to clean: no scratch folders, no fzv- containers, volumes or networks, nothing left running")
            return
        for name in names:
            parts = [f"scratch {build.human(have[name])}"] if name in have else []
            objs = left.get(name) or []
            for kind in ("container", "volume", "network"):
                n = sum(1 for k, _ in objs if k == kind)
                if n:
                    parts.append(f"{n} {kind}{'s' if n > 1 else ''}")
            ps = procs.get(name) or []
            if ps:
                parts.append(f"{len(ps)} process{'es' if len(ps) > 1 else ''} still running")
            print(f"  {name:<28} " + " · ".join(parts))
            for pid, cmd in ps:
                print(f"      {pid}  {_short_command(cmd)}")
        print("./fz clean <slug> removes one course's (it shows them and asks first), ./fz clean --all every course's")
        return
    names = found if args == ["--all"] else args
    plan = []
    for name in names:
        d = build.SCRATCH / name
        ok_dir = name in have and build.VALID_SLUG.match(name) and d.resolve().parent == build.SCRATCH.resolve()
        objs = left.get(name) or []
        ps = procs.get(name) or []
        if not ok_dir and not objs and not ps:
            print(f"skipped {name!r}: no folder in .fz/scratch/, nothing named fzv-{name}- and nothing running")
            continue
        plan.append((name, d if ok_dir else None, objs, ps))
    if not plan:
        return
    print("This removes or stops:")
    for name, d, objs, ps in plan:
        for pid, cmd in ps:
            print(f"  process {pid}  {_short_command(cmd)}")
        if d:
            print(f"  .fz/scratch/{name}  ({build.human(have[name])})")
        for kind, obj in objs:
            print(f"  {kind} {obj}")
    if not yes:
        if not sys.stdin.isatty():
            sys.exit("not removed: run it in a terminal to answer, or add --yes")
        if input("Remove them? [y/N] ").strip().lower() not in ("y", "yes"):
            print("nothing removed")
            return
    docker = shutil.which("docker")
    for name, d, objs, ps in plan:
        if ps:                                                         # first: one may be writing to the rest
            still = stop_processes(ps)
            print(f"stopped {len(ps) - len(still)} process(es) of {name}" +
                  (f"; still running: {', '.join(map(str, still))}" if still else ""))
        for kind in ("container", "network", "volume"):                # containers first: they hold the others
            batch = [o for k, o in objs if k == kind]
            if batch and docker:
                cmd = {"container": ["rm", "-f"], "network": ["network", "rm"], "volume": ["volume", "rm"]}[kind]
                r = subprocess.run([docker, *cmd, *batch], capture_output=True, text=True)
                print(f"removed {len(batch)} {kind}(s) of {name}" if r.returncode == 0 else
                      f"couldn't remove every {kind} of {name}: {(r.stderr.strip().splitlines() or [''])[-1][:200]}")
        if d is None:
            continue
        failed = []
        if d.is_symlink() or not d.is_dir():
            d.unlink()
        else:
            shutil.rmtree(d, onerror=lambda fn, path, exc: failed.append(path))
        if failed:
            print(f"removed part of .fz/scratch/{name}; {len(failed)} path(s) could not be deleted (a container may "
                  f"own them), e.g. {failed[0]}")
        else:
            print(f"removed .fz/scratch/{name} ({build.human(have[name])})")


def main(argv):
    cmds = {"serve": cmd_serve, "build": cmd_build, "flags": cmd_flags, "doctor": cmd_doctor, "shot": cmd_shot,
            "lint": lambda a: __import__("fromzero.lint", fromlist=["main"]).main(a),
            "history": cmd_history, "diff": cmd_diff, "save": cmd_save, "restore": cmd_restore, "undo": cmd_undo,
            "checkpoint": cmd_checkpoint, "stats": cmd_stats, "clean": cmd_clean,
            "test": lambda a: sys.exit(subprocess.call([sys.executable, "-m", "unittest", "discover", "-s",
                                                        str(ROOT / "tests"), *a], cwd=ROOT)),
            "eval": lambda a: sys.exit(subprocess.call([sys.executable, str(ROOT / "evals" / "run.py"), *a])),
            "share": lambda a: __import__("fromzero.share", fromlist=["main"]).main(a),
            "install-mdbook": cmd_install_mdbook, "export": cmd_export, "autostart": cmd_autostart, "config": lambda a: (print(config.markdown()) if "--markdown" in a else config.show())}
    if argv and argv[0] in ("--version", "version"):
        from .version import describe
        print(f"fromzero {describe()}")
        return
    if not argv or argv[0] not in cmds:
        sys.exit(USAGE)
    no_server = ("doctor", "install-mdbook", "config", "autostart") + (("export",) if sys.version_info >= (3, 11) else ())
    if argv[0] not in no_server:         # export needs no server packages, only tomli before 3.11 (a host's build image)
        ensure_deps()                  # reading guide.toml needs tomli on Python < 3.11: never run without it
    cmds[argv[0]](argv[1:])

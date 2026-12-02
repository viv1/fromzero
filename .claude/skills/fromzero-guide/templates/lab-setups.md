# Lab setups: building blocks for P0, `on`, `push` and `./lab`

Placeholders: `<ws>` the workspace folder name (e.g. `redis-zero`), `n1 n2 n3` the machine names, `<user>` the
learner's user name. Adapt names, sizes and versions to the topic; verify every command on the user's machine (with
their OK) before writing "you will see".

P0 always ends with: the machines exist and run, `./on` works for each, the machines reach **each other** by name,
the workspace is the same folder everywhere (or pushed), and `./lab check p0` passes.

## D · Docker: app containers

For topics that are the software itself. No `on` script needed: the learner runs official images with
`docker run` / a compose file **they write**, and uses `docker exec -it <name> <client>` (e.g. `psql`, `redis-cli`).

- Pin image versions (`postgres:17.6`, never `latest`) and link the image's page for the newest tag.
- When `./lab setup` creates the container (a deep dive, where it's plumbing): label both, and create the volume
  first, because `docker run -v` would make it unlabelled:
  `docker volume create --label fromzero.course=<slug> <vol>` then `docker run -d --name <name> --label fromzero.course=<slug> -v <vol>:/data/path ...`.
  Check a label with `docker inspect -f '{{ index .Config.Labels "fromzero.course" }}' <name>` (volumes: `{{ index .Labels ... }}`).
- Workspace: bind-mount `~/<ws>/<sub>` where the software reads files (init scripts, config).
- Teach the container basics the topic needs (ports, volumes, `docker logs`) in P0, briefly, with a "Why".

## M · Docker: machine-like containers

Several Ubuntu "machines" running systemd. The learner writes this Dockerfile themselves in P0 (requirements → hint
→ solution), so they know what is in their machine. Solution:

```dockerfile
# ~/<ws>/machine/Dockerfile: a small Ubuntu 24.04 machine that runs systemd, with you as a sudo user
FROM ubuntu:24.04
ARG USER
ARG UID
RUN apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq \
      systemd systemd-sysv sudo iproute2 iputils-ping curl ca-certificates python3 >/dev/null \
 && rm -rf /var/lib/apt/lists/*
# the image has a user "ubuntu" with uid 1000, which collides with the first user on most Linux computers
RUN (userdel -r ubuntu 2>/dev/null || true) && useradd -m -u "$UID" -s /bin/bash "$USER" \
 && echo "$USER ALL=(ALL) NOPASSWD:ALL" > /etc/sudoers.d/lab
# privileged containers can write the host's kernel settings: keep the image's own sysctl files off it
RUN ln -sf /dev/null /etc/systemd/system/systemd-sysctl.service
ENV container=docker
STOPSIGNAL SIGRTMIN+3
CMD ["/sbin/init"]
```

```bash
cd ~/<ws>
docker build -t <ws>-machine --build-arg USER="$(id -un)" --build-arg UID="$(id -u)" machine
docker network create <ws>
for m in n1 n2 n3; do
  docker run -d --name $m --hostname $m --network <ws> \
    --privileged --cgroupns=private --tmpfs /run --tmpfs /run/lock \
    -v "$HOME/<ws>:$HOME/<ws>" <ws>-machine
  docker exec $m ln -sfn "$HOME/<ws>" "/home/$(id -un)/<ws>"
done
```

| Piece | Why |
|---|---|
| `--privileged --cgroupns=private`, the two `--tmpfs` | what systemd needs to run as PID 1 in a container |
| `ENV container=docker`, `systemd-sysctl` masked | in a privileged container `/proc/sys` is the host's: without these, systemd's boot-time sysctl service and `procps` (its `sysctl --system` runs whenever a package installs a sysctl file, unless `container=` is set) apply the image's kernel settings to **the learner's computer** |
| `STOPSIGNAL SIGRTMIN+3` | the signal that makes systemd shut down cleanly, so `docker stop` is fast |
| same `UID` as yours | files written in the shared workspace belong to you on the host |
| `-v "$HOME/<ws>:$HOME/<ws>"` + the link | the workspace at the same path as on your computer, and `~/<ws>` works inside too |
| `--network <ws>` | a private network where the containers find each other by name (Docker's DNS) |

What M can and can't do:
- systemd works: services, `systemctl enable --now`, `journalctl`, service users;
- containers on one network find each other by name (Docker's DNS): no hosts file and only one network interface,
  so the "wrong interface" lesson of V doesn't exist here (say so);
- **kernel settings are the host's**: a privileged container that writes a `sysctl` changes the learner's computer
  (on macOS, Docker Desktop's VM). Practicals only read them. Any privileged container a course starts (M, or a
  single `--privileged` one) sets `container=docker` (`-e`, or `ENV` in its image), or an `apt-get install` inside it
  (anything that pulls in a sysctl file, e.g. `systemd`) silently applies the image's sysctl files to the host;
- `--memory` limits are silently ignored on some kernels (e.g. Raspberry Pi OS): don't build a lesson on them.

Say in P0: privileged containers can change the host, so they are for this lab only; kernel settings (`sysctl`) are
your computer's, so practicals only read them; `docker stop n2` is how a "machine dies"; start over with
`docker rm -f n1 n2 n3`.

`~/<ws>/on`:

```sh
#!/bin/sh
# on <machine> [command ...]: a shell on a lab machine, or one command there, in ~/<ws>
m=$1; shift
t=; [ -t 0 ] && t=-t
if [ $# -eq 0 ]; then exec docker exec -it -u "$(id -un)" -w "$HOME/<ws>" "$m" bash -l; fi
exec docker exec -i $t -u "$(id -un)" -w "$HOME/<ws>" "$m" bash -lc "$*"
```

## V · VMs with Lima (macOS or Linux)

Lima runs the same commands on macOS and Linux (on Linux it uses QEMU with KVM; check `/dev/kvm` exists).

```bash
for m in n1 n2 n3; do
  limactl create --name $m --cpus 2 --memory 2 --disk 20 --network lima:user-v2 --containerd none \
    --mount-only "$HOME/<ws>:w" -y template:ubuntu-24.04
  limactl start $m
  limactl shell $m sh -c "ln -sfn $HOME/<ws> ~/<ws>"
done
```

- One workspace folder on the host mounted into the VMs (`--mount-only "$HOME/<ws>:w"`), `--network lima:user-v2`
  for VM-to-VM traffic, `template:ubuntu-24.04`.
- Inside a VM `~` is `/home/<user>.linux` while the share is mounted at the host path: the `ln -sfn` above links
  `~/<ws>` to it (the host shell expands `$HOME`, the VM's shell expands `~`). P0 checks the link.
- `user-v2` addresses aren't reachable from the host: run load generators and curl tests inside a VM.
- VMs have several network interfaces, one of them (`eth0`, `192.168.5.15`) identical on every VM: the learner picks
  the `lima0` address explicitly for the hosts file, and the course teaches why (this is a real-world lesson).

`~/<ws>/on`:

```sh
#!/bin/sh
# on <machine> [command ...]: a shell on a lab machine, or one command there, in ~/<ws>
m=$1; shift
cd "$HOME/<ws>" && exec limactl shell "$m" "$@"
```

## R · Their own machines (ssh + rsync)

Requirements to state in P0: N machines with one stated OS (e.g. Ubuntu 24.04 or Debian 12, amd64 or arm64), a user
with sudo, reachable from the learner's computer **and from each other** (home routers: same network; cloud: a
security group / firewall rule between them). Mixed architectures are fine if the software ships for both.

P0 tasks: an `~/.ssh/config` entry per machine (`Host n1` / `HostName <address>` / `User <user>`), key login
(`ssh-copy-id n1`), check `ssh n1 true`, sudo (`./on n1 sudo -v`), clocks in sync (`./on n1 timedatectl`), the
addresses the machines see **each other** on (that's what goes in the hosts file). The first `./push` creates
`~/<ws>` on each machine, so `./on` only works after it.

`~/<ws>/on`:

```sh
#!/bin/sh
# on <machine> [command ...]: a shell on a lab machine, or one command there, in ~/<ws>
m=$1; shift
if [ $# -eq 0 ]; then exec ssh -t "$m" 'cd ~/<ws> && exec "$SHELL" -l'; fi
t=; [ -t 0 ] && t=-t
exec ssh $t "$m" "cd ~/<ws> && $*"
```

(`$*` is sent as one command line and parsed again by the remote shell: quote arguments for it, as with any ssh.)

`~/<ws>/push`:

```sh
#!/bin/sh
# push: copy the workspace to every lab machine. Your computer's copy is the master; never edit the copies there.
set -e
for m in n1 n2 n3; do
  rsync -a --exclude /out/ --exclude __pycache__/ "$HOME/<ws>/" "$m:<ws>/" && echo "pushed to $m"
done
```

- No `--delete`: a mistake can't wipe what a machine wrote. Programs that write files **on** a machine write them to
  `~/<ws>/out/` (excluded from the push), so a push never overwrites them.
- Every practical that changes files says "push" before running anything that reads them.

## The lab script

Copy the `setup()`, `on()` and `pushed()` helpers from `lab.example`. `setup()` reads the learner's own `on`
script (which tool it calls), so no extra file is needed; inside a machine it tells M (`/.dockerenv`) and V
(hostname `lima-*`) from R. Host-side checks (p0) run on the learner's computer through `on`; per-machine checks run
inside a machine. In R, every check that reads workspace files starts with `pushed()`.

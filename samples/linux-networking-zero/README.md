# Linux Networking from Zero

Your app calls another service, and all you get back is one line: `Could not connect to server`.

<iframe class="stage" src="chapters/_intro/anim-problem.html?frame=1" style="width:100%;height:180px;border:0" loading="lazy"></iframe>

That same line comes from at least three different problems. Nothing is listening, there's no route, or nobody on
the network has that address. The only visible difference is how long it took: 0 ms, 0 ms or 3 seconds.

<iframe class="stage" src="chapters/_intro/anim-problem.html?frame=2" style="width:100%;height:180px;border:0" loading="lazy"></iframe>

So people guess: restart the container, open the firewall, blame DNS. But every connection asks the same six
questions in the same order.

<iframe class="stage" src="chapters/_intro/anim-problem.html?frame=3" style="width:100%;height:180px;border:0" loading="lazy"></iframe>

Ask them one by one with the right Linux tool, and the first "no" is your problem.

<iframe class="stage" src="chapters/_intro/anim-problem.html?frame=4-6" style="width:100%;height:180px;border:0" loading="lazy"></iframe>
<script src="chapters/_shared/embed.js"></script>

This course builds networks with you from zero, inside one container on your own computer: namespaces as machines,
virtual cables, a router, a switch, a firewall. You build each piece yourself, so you know what each tool's output
means and what breaks when it's missing.

**By the end you'll be able to:**

- read a machine's interfaces, addresses, routes, neighbours and listening sockets, and say what each one means for
  a connection;
- connect isolated "machines" with virtual cables, a bridge and a router, the way Docker does;
- tell "refused", "unreachable", "no route to host" and "timed out" apart, and know which part of the system each
  points to;
- write firewall and NAT rules that let in only what you mean;
- trace "it can't connect" step by step with a script you wrote yourself, and say where it breaks.

## How it works

Each **lesson** starts from zero with an animated, step-by-step picture (press **Play**, or step with the arrow
keys), then explains in plain words, with optional **Go deeper** sections. Each **practical** has you build the
network yourself, with requirements, a hint, a hidden solution, a "predict first" question and a part where you
**break it** on purpose. One script, `./lab`, checks your work:

- `./lab setup pN` gets what a practical needs that isn't its topic (in Practical 0, just a check that Docker runs).
- `./lab check pN` tells you whether your lab is right. Checks only read, except p3's: it breaks your lab on purpose,
  one way at a time, and undoes each break.
- `./lab reset pN` rebuilds the lab as the earlier practicals left it, when an experiment went too far.

All you need is **Docker Engine** on your Linux server, and a few hundred MB of disk. Everything runs inside one lab container
that you start yourself.

## Path

| Lesson | Practical | You'll be able to |
|---|---|---|
| [1 · What happens when you connect](chapters/01-connect/concepts.md) | | name the six questions every connection asks, and match an error to one |
| [2 · The Linux network stack](chapters/02-the-stack/concepts.md) | [0 · Your lab: two namespaces and a cable](labs/lab-00-your-lab/index.html) | read the five tables; build two machines and a cable; diagnose an unplugged cable |
| [3 · IP addresses and subnets](chapters/03-addresses/concepts.md) | | say which addresses are on your link and which need a router |
| [4 · Routing](chapters/04-routing/concepts.md) | [1 · A router between two networks](labs/lab-01-router/index.html) | route between networks, and trace a missing route |
| [5 · ARP and bridges](chapters/05-arp-bridges/concepts.md) | | see how a frame finds a machine on a link; build a switch |
| [6 · Ports, sockets and TCP](chapters/06-ports-tcp/concepts.md) | [2 · A switch and a service](labs/lab-02-switch-service/index.html) | watch the handshake; tell refused from timed out |
| [7 · Firewalls and NAT](chapters/07-firewalls-nat/concepts.md) | | drop, reject, masquerade and forward ports with iptables and nft |
| [8 · What really happens when you run curl](chapters/08-curl/concepts.md) | [3 · Capstone: netcheck](labs/lab-03-netcheck/index.html) | trace a connection end to end; write a script that names the broken step |

<details><summary>What your folder will look like</summary>

```diagram
 ~/linux-networking-zero/       on your computer, and at the same path inside netlab
 ├── lab        the lab script: ./lab setup|check|reset pN
 ├── lab.log    every command ./lab ran, with its output
 ├── on         your 5-line script: ./on opens a shell in netlab (Practical 0)
 ├── p0.sh      rebuilds red and blue after a restart (Practical 0)
 ├── ...        one script per practical: p1.sh, p2.sh, p3.sh
 └── netcheck/  your capstone: the netcheck script (Practical 3)
```
</details>

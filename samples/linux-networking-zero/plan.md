# Plan: Linux Networking from Zero
shape: full course
starting point: new to it
goal: when a service or container can't reach another, trace it step by step (address, route, ARP, firewall, DNS, port) and say where it breaks
## Lessons
1. What happens when you connect
2. The Linux network stack
3. IP addresses and subnets
4. Routing
5. ARP and bridges
6. Ports, sockets and TCP
7. Firewalls and NAT
8. What really happens when you run curl
## Practicals
0. Your lab: two namespaces and a cable
1. A router between two networks
2. A switch and a service
3. Capstone: netcheck

## Details
- For: new to Linux networking; goal: debug "it can't connect".
- Language: Bash only (scripts around ip, ss, iptables/nft, tcpdump, getent).
- Lab setup: M-style, one privileged Ubuntu 26.04 Docker container the learner starts with `docker run` and installs
  tools into by hand (P0). Inside it, network namespaces are the "machines". `./lab setup` creates nothing; the
  capstone's checker breaks the lab network on purpose. `./lab check pN` inspects with `docker exec`.
- Lessons in outline:
  1. packets, addresses, layers; starting from a failing curl.
  2. interfaces, addresses, routing table, neighbours, sockets; a namespace is a separate copy of them.
  3. prefixes, on-link vs needs a router.
  4. route lookup, default gateway, `ip route get`, forwarding.
  5. ARP finds a MAC on the link; a bridge is a virtual switch.
  6. handshake, `ss`, refused vs timed out.
  7. netfilter, iptables (nft backend) with nft alongside, DROP vs REJECT, MASQUERADE, DNAT.
  8. DNS (resolv.conf, getent, dig), then the whole path end to end.
- Practicals: P0 lab container + two namespaces joined by a veth, ping; P1 three namespaces, ip_forward, routes,
  break a route; P2 bridge + several namespaces, a TCP service, tcpdump the handshake, ss; P3 capstone `netcheck`,
  a Bash script from an empty folder that names the broken layer; the checker breaks the network several ways.
- Verify: every command run in throwaway containers named `fzv-linux-networking-zero-<what>` (ubuntu:26.04,
  privileged, --init); outputs in captures/. Reviewer after each batch.
- Batches [2, 4]: 1–2 + P0; 3–6 + P1, P2; 7–8; capstone + whole-course review.

## Promises
(none open: the capstone kept the last three; its lab adds a router in front of blue, explained in lesson 8 and P3)

# Front page
- 0 ms, 0 ms or 3 seconds: 01-v-refused-remote.txt, 01-noroute-curl.txt, 01-noarp-curl.txt (3076 ms ≈ 3 s)
- six questions: source: the list in lesson 1 (name, route, neighbour, firewall, port, answer)
- a few hundred MB of disk (no number on the page): 00-disk-size.txt (126MB, virtual 263MB) and 00-image-size.txt (181MB) count differently; every figure is in the hundreds of MB
- 5-line script: source: the on script in Practical 0, task 2 (5 lines)
- 3076 ms in the intro animation: 01-noarp-curl.txt

# Lesson 1
- under a second for the name failure: 01-dns-fail.txt (0.308 s), 01-dns-fail-verbose.txt (0.008 s): depends on the resolver
- 3076 ms, 5002 milliseconds, 0 ms: 01-noarp-curl.txt, 01-drop-curl.txt, 01-refused-remote.txt, 01-noroute-curl.txt
- 3 ≈ 3076 / 1000
- 5 s: --max-time 5 in 01-drop-curl.txt
- 12 packets = 13 - 1                                  01-tcpdump.txt: 13 captured, one is an unrelated IPv6 router solicitation
- 2 for ARP, 3 to open, 4 for request and reply, 3 to close: 01-tcpdump.txt lines 4-5, 6-8, 9-12, 13-15
- 0.2 milliseconds ≈ 256.905 - 256.706                 01-tcpdump.txt: first packet .256706, last of the exchange .256905
- 13 microseconds = 573879 - 573866                   01-why-refused-tcpdump.txt: SYN at .573866, RST at .573879
- 3 ARP requests about 1 s apart: 01-why-arp-tcpdump.txt (41.761, 42.811, 43.835); mcast_solicit = 3 and retrans_time_ms = 1000: 01-why-arp-sysctl.txt
- 10 resent SYNs, last 68 s after the first: 01-why-drop-tcpdump.txt (11 SYNs with the same seq, 14:10:54.408 to 14:12:02.747)
- 68 ≈ 122.747 - 54.408                                 the last SYN at 14:12:02.747 is 122.747 s past 14:11:00
- 134 s: 01-why-drop-curl.txt (after 133876 ms)
- 134 ≈ 133876 / 1000
- 6 for tcp_syn_retries: 01-why-drop-syn_retries.txt
- 8080, 10.0.0.x: source: the lab's own addresses and port, in every 01- capture
- cause of the timing differences: refused = RST came back (01-why-refused-tcpdump.txt); unreachable = no route, no packet sent (01-v-noroute.txt "Immediate connect fail"); no route to host = ARP unanswered then FAILED (01-why-arp-tcpdump.txt, 01-why-arp-neigh.txt); timed out = SYNs resent, nothing back (01-why-drop-tcpdump.txt)

# Lesson 2
- 0.029, 0.034, 0.037 ms and 0.03 ms in the animation: 02-4-ping-both-up.txt (avg 0.033)
- if822, 172.17.0.3/16, MACs: 02-1-ip-br-link.txt, 02-1-ip-br-addr.txt, 02-4-red-neigh.txt, 02-4-blue-link-show.txt
- four lines of Error: Peer netns reference is invalid.: 02-8-netns-list.txt
- @if3 is the partner's index: 02-3-red-br-link.txt (veth-red@if3), 02-4-red-link-show.txt (link-netns blue)
- route added by the kernel only once the link is up: 02-4-red-route-down.txt (empty while down), 02-4-red-route-redup.txt (linkdown), 02-4-red-route-bothup.txt
- deleting one end deletes both: 02-7-red-br-link.txt (only lo left in red after deleting veth-blue in blue)
- five tables: source: the five commands listed (link, addr, route, neigh, ss)

- @if822 / @if841, host end in docker0: 02-1-ip-br-link.txt, 02-docker-eth0.txt, 02-host-veth-end.txt

# Practical 0
- one kernel: the lab container reports the host's kernel 6.8.0-1049-oracle and lists nf_tables, nf_nat, nf_conntrack in /proc/modules: 00-fix-modules.txt
- a module iptables needs is loaded on use and stays loaded after the rule and the namespace are gone: 00-fix-module-load.txt (xt_statistic: 0, then 1 with the rule, still 1 after)
- 0.156 s instead of 10.3 s: 02-8-stop.txt (real 0m0.156s, with --init), 00-stop-without-init.txt (real 0m10.261s, without)
- 10.3 s: 00-stop-without-init.txt (real 0m10.261s)
- 2 s wait of the ping: -W2 in the page's command; 100% packet loss: 02-4-ping-red-up.txt
- 26 checks: 00-check-p0-strong.txt (26/26 passed, a lab built with P0's solutions)
- a few hundred MB: 00-disk-size.txt
- 40 minutes: example: a time estimate
- Operation not permitted (plain docker run): 00-netns-unprivileged.txt; Permission denied with only --cap-add NET_ADMIN --cap-add SYS_ADMIN: 00-netns-caps-only.txt
- first ping after the fix may report Destination Host Unreachable: 02-6-ping-back.txt, 00-walk-p0-fix-ping.txt; and right after task 4's bring-up: 00-walk-p0-ping3.txt
- why: an INCOMPLETE entry left by the unanswered ping gives up and drops the queued ping; about 3 s, and waiting avoids it: 00-fix-replug-sweep.txt (plugged in and pinged 1.5 s or 2 s after the unplugged ping, entry INCOMPLETE: Destination Host Unreachable; at 0 or 1 s, INCOMPLETE but a reply, 42.6 and 48.7 ms; at 2.5 s and later, entry FAILED, reply in 0.04 ms); 00-fix-replug-now.txt (INCOMPLETE after the unplugged ping); 3 probes 1 s apart: 01-why-arp-sysctl.txt (mcast_solicit = 3, retrans_time_ms = 1000); task 4's predict ping with only red up starts that ARP: 00-walk-p0-pre-redup.txt

# Lesson 4
- 10.0.1.x / 10.0.2.x addresses, interface names: source: the topology in 04-0-build.txt
- ttl=63 through the router, ttl=64 from the router itself: 04-5-ping-blue.txt, 04-5-ping-router.txt
- 63 = 64 - 1                                          one router on the way
- 3 requests seen on r-red, 0 on r-blue with forwarding off: 04-4-tcpdump-r-red.txt (3 packets captured), 04-4-tcpdump-r-blue.txt (0 packets captured)
- forwarding off sends no error back: 04-4-tcpdump-r-red.txt shows only the 3 echo requests, and ping shows no "From" line (04-4-tcpdump-r-blue.txt)
- 3 requests reach blue, no replies, without blue's route back: 04-6-tcpdump-blue.txt (3 captured, all "echo request")
- 100% packet loss: 04-4-tcpdump-r-red.txt, 04-6-tcpdump-blue.txt
- ip_forward = 1 in the container, red and router before any change: 04-1-ip-forward-container.txt, 04-1-ip-forward-red.txt, 04-1-ip-forward-router.txt; still 1 in the container after router set 0: 04-4-forward-container.txt
- copied from the host, where Docker Engine turned it on: source: kernel docs, net.core.devconf_inherit_init_net (default 0: IPv4 settings inherited from init_net), https://docs.kernel.org/admin-guide/sysctl/net.html; Docker "enables net.ipv4.ip_forward", https://docs.docker.com/engine/network/firewall-iptables/; a fresh namespace shows ip_forward = 1: 03-fix-rp-inherit.txt
- /25 = 128 addresses, 10.0.2.128-255: 128 = 2 ** (32 - 25); 10.0.2.200 in it, 10.0.2.2 not: 04-7-get-200.txt, 04-7-get-2.txt
- 25 > 0: the /25 wins over default (0.0.0.0/0, prefix length 0): source: ip-route(8), "longest match"
- ttl starts at 64: 04-5-ping-router.txt (ttl=64 from a neighbour); source: net.ipv4.ip_default_ttl default 64, https://docs.kernel.org/networking/ip-sysctl.html
- 62, 10.0.1.5, 192.168.1.x: example: Check yourself 2 and 3, the problem paragraph
- 2 = 64 - 62                                         routers in Check yourself 2 (example)

# Lesson 3
- 950: source: RFC 950, https://www.rfc-editor.org/rfc/rfc950
- 919: source: RFC 919, https://www.rfc-editor.org/rfc/rfc919
- 1918: source: RFC 1918, https://www.rfc-editor.org/rfc/rfc1918
- 32 bits, four numbers of 8 bits, 0 to 255: source: RFC 791 (32-bit addresses), https://www.rfc-editor.org/rfc/rfc791
- 256 = 16 × 16                                         addresses in a /24: 2 to the power 8 (32 - 24 = 8 host bits)
- 65,536 = 256 × 256                                    addresses in a /16: 2 to the power 16
- 16,777,216 = 65,536 × 256                             addresses in a /8: 2 to the power 24
- 4 = 2 × 2                                             addresses in a /30: 2 to the power 2
- 1 address in a /32: source: RFC 4632 (a /32 is one host address), https://www.rfc-editor.org/rfc/rfc4632
- 254 = 256 - 2                                         the network (all host bits 0) and broadcast (all 1) addresses are kept: source: RFC 919, https://www.rfc-editor.org/rfc/rfc919
- 255.255.255.0 = /24 and 255.255.0.0 = /16: 24 and 16 one-bits followed by zeros; source: RFC 950, https://www.rfc-editor.org/rfc/rfc950
- 10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16 private ranges: source: RFC 1918, https://www.rfc-editor.org/rfc/rfc1918
- 172.17.0.0/16, gateway 172.17.0.1: 03-6-docker-ipam.txt, 03-6-route.txt
- 10.0.0.77, 10.0.1.2, 10.0.7.77, 10.0.5.1: source: the experiments' own addresses (03-1, 03-4, 03-5 captures)
- Network is unreachable for 10.0.1.2 with /24s: 03-1-ping.txt, 03-1-get-blue.txt; /16s work: 03-2-ping.txt (3 received)
- red ARPs 3 times about 1 s apart, unanswered: 03-3-blue-tcpdump.txt (49.085, 50.107, 51.131); red neigh FAILED: 03-3-red-neigh.txt; 100% loss: 03-3-red-ping.txt
- why blue doesn't answer: it has no route to 10.0.0.1 (03-3-blue-get.txt); tested: with 10.0.0.0/16 added in blue (03-3b-blue-route.txt) blue answers the ARP (03-3b-blue-tcpdump.txt "Reply 10.0.1.2 is-at") and 3 of 3 pings come back (03-3b-red-ping.txt); arp_ignore = 0 and rp_filter = 2 in 03-3b-sysctl.txt
- rp_filter is why blue stays silent: with the default rp_filter = 2, no ARP reply (03-fix-rp-default.txt, INCOMPLETE); with rp_filter = 0 in blue's namespace, blue answers the ARP at once but no echo reply goes back (03-fix-rp0.txt: "ARP, Reply 10.0.1.2 is-at", 100% loss, blue's route get 10.0.0.1 "Network is unreachable")
- a new namespace copies the host's IPv4 settings: source: kernel docs, net.core.devconf_inherit_init_net (default 0: IPv4 settings inherited from init_net), https://docs.kernel.org/admin-guide/sysctl/net.html; a fresh namespace shows rp_filter = 2 and ip_forward = 1: 03-fix-rp-inherit.txt
- the /32 adds no route: 03-4-route.txt shows only 10.0.0.0/16 while 03-4-br.txt lists 10.0.5.1/32
- 10.0.7.77/24 gives route 10.0.7.0/24: 03-5-route.txt
- no brd shown by ip addr: 03-1-red-addr.txt
- 0.04 ms: 03-2-ping.txt (avg 0.040)
- 192.168.1.10, 192.168.1.200, 192.168.2.10, 192.168.1.255, 10.0.0.200: example: Check yourself 1, Try it
- 00001010.00000000.00000000.00000001: 10 = 8 + 2 in binary; source: RFC 791

# Lesson 5
- MACs 9e:5f:c1:50:6d:6b (red), 7e:ef:d2:7a:28:8d (blue), 6e:fd:8f:a0:41:5f (green): 05-1-red-link.txt, 05-1-blue-link.txt, 05-1-green-link.txt, 05-3-blue-tcpdump.txt
- 10.0.0.1-3, 10.0.0.9: source: the topology in 05-0-build.txt and the experiment address
- green sees only the ARP request of red's ping to blue: 05-2-green-tcpdump.txt (one ARP line; the other 4 frames are IPv6 router solicitations to 33:33:00:00:00:02, not from the ping); no ICMP
- the bridge learned one MAC per port: 05-2-fdb.txt (entries without "permanent": 9e:5f on sw-red, 7e:ef on sw-blue, 6e:fd on sw-green)
- 3 ARP requests 1 s apart then FAILED: mcast_solicit = 3, retrans_time_ms = 1000 (05-4-sysctl.txt); lesson 1's 01-why-arp-tcpdump.txt shows the 3 requests ~1 s apart
- 3 ≈ 3.113                                            05-5-nc-time.txt real 0m3.113s
- 3 = 3 * 1                                            mcast_solicit × retrans_time 1 s
- Destination Host Unreachable from 10.0.0.1 (red itself): 05-5-ping-nobody.txt
- No route to host: 05-5-nc-time.txt; 10.0.0.9 FAILED: 05-5-neigh.txt
- REACHABLE then STALE after about 70 s: 05-4-neigh-fresh.txt, 05-4-neigh-after-60s.txt (measurer waited ~70 s)
- 30 s base_reachable_time: 30000 ms in 05-4-sysctl.txt; 30 = 30000 / 1000; randomised between 15 and 45 s: source: arp(7), base_reachable_time ("a random value between base_reachable_time/2 and 3*base_reachable_time/2"), https://man7.org/linux/man-pages/man7/arp.7.html
- 15 = 30 / 2
- 45 = 3 * 30 / 2
- unplugged port: green still UP, LOWER_UP (05-6-green-link.txt), sw-green gone from bridge link (05-6-bridge-link.txt), 100% loss (05-6-ping.txt), FAILED (05-6-neigh.txt)
- docker0 is a bridge with one port, the lab container's veth: 05-7-docker0-d.txt, 05-7-docker0-ports.txt, 05-7-docker0-bridge.txt (the page shows the ip -br line, vethbc0bbc6@if2, from 05-7-docker0-ports.txt; bridge link printed @enp0s6 for the same port)
- docker0's MAC ea:92:21:b2:12:84 is the one lesson 2's container learned for 172.17.0.1: 05-7-docker0-d.txt, 02-1-ip-neigh.txt
- 0.061 and 0.048 ms after replugging: 05-6-ping-after.txt
- docker0 has 172.17.0.1: 05-7-docker0-addr.txt

# Lesson 6
- 8080, 10.0.0.1, 10.0.0.2: source: Practical 0's lab, in every 06- capture
- LISTEN 0.0.0.0:8080 by nc: 06-1-ss-tln.txt, 06-1-ss-tlnp.txt (pid 2623)
- handshake [S], [S.], [.] then data and close: 06-2-tcpdump.txt (8 packets, client port 55578)
- ESTAB 10.0.0.1:54260 <-> 10.0.0.2:8080 on both sides: 06-3-red-ss-tn.txt, 06-3-blue-ss-tn.txt
- ephemeral range 32768 to 60999: 06-3-red-portrange.txt
- 28,232 = 60999 - 32768 + 1
- TIME-WAIT only on red, the side that closed first: 06-3-N-red-ss-tan.txt, 06-3-N-blue-ss-tan.txt (only LISTEN); red sent the first [F.] in 06-2-tcpdump.txt
- TIME-WAIT lasts 60 s: source: TCP_TIMEWAIT_LEN (60*HZ) in include/net/tcp.h, https://github.com/torvalds/linux/blob/master/include/net/tcp.h
- refused: [S] then [R.] 13 microseconds later, no listener: 06-4-ss-tln.txt (empty), 06-4-tcpdump.txt (.006349, .006362)
- 13 microseconds = 6362 - 6349                          06-4-tcpdump.txt
- 0.003 s for the refused nc: 06-4-time.txt
- 0 ms in curl: 06-4-curl.txt
- 127.0.0.1:8080 refused from red, works from blue: 06-5-ss-tln.txt, 06-5-red-nc.txt, 06-5-blue-nc.txt
- timed out: blue's route to 10.0.0.0/24 deleted (06-6-route-del.txt, 06-6-route.txt), 5 SYNs about 1 s apart with no answer (06-6-tcpdump.txt), nc timed out after 5.008 s with -w5 (06-6-time.txt), SYN-SENT in red (06-6-red-synsent.txt)
- 5 s timeout: 06-6-time.txt (real 0m5.008s)
- about 1 s apart: 03.828, 04.891, 05.915, 06.939, 07.963 in 06-6-tcpdump.txt
- the kernel completes the handshake for a listening socket before the program accepts it: source: listen(2), "queue of pending connections", https://man7.org/linux/man-pages/man2/listen.2.html
- 1 to 65535 ports: source: RFC 9293 (16-bit port numbers), https://www.rfc-editor.org/rfc/rfc9293
- 6 bytes = 7 - 1: hello + newline, "seq 1:7 ... length 6" in 06-2-tcpdump.txt
- 4 ports in TIME-WAIT: 06-3-N-red-ss-tan.txt (4 lines)
- hundreds, tens of thousands, thousands: example: Check yourself 3, Go deeper (no measured value)
- 5-second limit: -w5 in 06-6-time.txt

# Practical 1
- outputs and descriptions in Practical 1: 41-walk-p1-t1-see.txt, 41-walk-p1-t2-routeget.txt, 41-walk-p1-t3-tcpdump-rred.txt, 41-walk-p1-t3-tcpdump-rblue.txt, 41-walk-p1-t3-ping3.txt, 41-walk-p1-t3-ping-t1.txt
- 31 checks: 41-walk-p1-check.txt (31/31 passed)
- 37 checks: 42-walk-p2-check-fixed.txt (37/37 passed)
- 3 and 6 in tcpdump -c 3, timeout 6, -c 6: source: the options the page's own commands set

# Practical 2
- about 3 seconds for No route to host: 05-5-nc-time.txt (3.113 s) and the walk's time capture

# Lesson 8
- web.lab, 10.0.0.1-3, 8080: source: the lesson's lab, 08-0-build.txt, 08-0-service.txt
- resolv.conf nameserver 169.254.169.254, written by Docker Engine from the host's: 08-1-resolv.txt
- hosts: files dns: 08-1-nsswitch.txt
- dig example.com: 2 answers, Query time 15 msec, SERVER 169.254.169.254#53 (UDP): 08-1-dig-full.txt; query on UDP port 53 in 08-1-tcpdump-eth0.txt
- web.lab A 10.0.0.2, aa flag, TTL 0, SERVER 10.0.0.3#53, 0 msec: 08-4-dig-full.txt
- nosuch.lab status REFUSED: 08-4-dig-nosuch.txt
- /etc/hosts 10.0.0.9 wins for getent and curl, not dig: 08-5-getent.txt, 08-5-dig.txt, 08-5-curl.txt (3088 ms)
- 3 ≈ 3088 / 1000
- DNS server down: connection refused + ICMP port unreachable: 08-6-dig-tcpdump.txt; curl 5.015 s: 08-6-curl.txt; getent 0.003 s, exit 2: 08-6-getent.txt
- 5 s, curl with the DNS server stopped: 08-6-curl.txt (real 0m5.015s)
- wrong DNS server address: curl 6.136 s, dig timed out: 08-7-curl.txt, 08-7-dig.txt
- 6 s, curl with a wrong DNS server: 08-7-curl.txt (real 0m6.136s)
- unknown name: curl for nosuch.lab, Could not resolve host: nosuch.lab, 0.009 s: 08-fix-curl-nosuch.txt (p3's lab, same dnsmasq flags as lesson 8's; 08-9-curl-noname.txt gave 0.010 s for web)
- REFUSED because dnsmasq has no upstream (--no-resolv, no --server): 08-3-dnsmasq-start.txt for the flags; the same flags give REFUSED, adding --local=/lab/ gives NXDOMAIN: 08-fix-refused-why.txt
- getent hosts asks AAAA then A, one after the other; getent ahosts and curl (getaddrinfo) send A and AAAA together from one port: 08-fix-dns-getent-hosts.txt, 08-fix-dns-getent-ahosts.txt, 08-fix-dns-curl.txt (tcpdump on green)
- DNS server stopped: alone, getent hosts 0.003 s and curl 0.009 s, every query answered by ICMP port unreachable: 08-fix-dnsdown-getent-hosts.txt, 08-fix-dnsdown-curl.txt; back to back, curl alternates 0.009 s and 5.014 s, and tcpdump shows the ICMP answers stop after 6 in a row: 08-fix-dnsdown-ratelimit.txt (icmp_ratelimit = 1000, icmp_ratemask = 6168); lesson 8's 5.015 s (08-6-curl.txt) came right after dig and getent
- icmp_ratelimit limits ICMP of the types in icmp_ratemask sent to one target (default 1000 ms); default mask 6168 includes type 3, destination unreachable: source: kernel docs, https://docs.kernel.org/networking/ip-sysctl.html
- whole path order and timing: 08-8-whole-path.txt; the page shows 14 of its 18 packets
- 0.48 ≈ (6.929804 - 6.929323) × 1000                    ms: last ACK minus first ARP, seconds part of 16:18:06.929804 and .929323, 08-8-whole-path.txt
- 18 = 2 + 4 + 2 + 3 + 4 + 3                            ARP, DNS, ARP, handshake, request/response with ACKs, close
- curl timings dns 0.000573 connect 0.000675 total 0.000755: 08-4-curl-timing.txt
- /etc/netns/NAME/ files bind-mounted over /etc for ip netns exec: source: ip-netns(8), https://man7.org/linux/man-pages/man8/ip-netns.8.html; seen in 08-2-red-resolv.txt vs 08-2-container-resolv.txt
- 76 bytes GET, 44 bytes response: 08-8-whole-path.txt
- three pure ACKs and red's FIN left out: 08-8-whole-path.txt lines for .929727, .929754, .929804 (pure ACKs) and .929789 (red's FIN)
- 18 packets: 08-8-whole-path.txt, first ARP to last ACK
- api, db, 10.0.5.20, 10.0.9.9: example: Check yourself 1-2
- 300 s TTL for example.com: 08-1-dig-full.txt
- REFUSED, NXDOMAIN, SERVFAIL, NOERROR meanings: source: RFC 1035 section 4.1.1 (RCODE), https://www.rfc-editor.org/rfc/rfc1035
- 1035: source: RFC 1035, https://www.rfc-editor.org/rfc/rfc1035

# Lesson 7
- iptables v1.8.11 (nf_tables), nftables v1.1.6: 07-1-iptables-version.txt, 07-1-nft-version.txt
- Practical 1's lab, service nc -lk 8080 on blue, 9090: source: 07-0-build.txt and the experiments' own port
- DROP: timed out after 5.008 s with -w5: 07-3-drop-nc.txt; SYNs arrive, no answer: 07-3-drop-tcpdump.txt; counters 8 packets 480 bytes: 07-3-drop-counters.txt; ping still works: 07-3-drop-ping.txt
- 5 seconds of DROP: 07-3-drop-nc.txt (real 0m5.008s)
- 60 = 480 / 8                                          bytes per SYN
- REJECT: ICMP tcp port 8080 unreachable from 10.0.2.2, refused in 0.003 s: 07-4-reject-tcpdump.txt, 07-4-reject-nc.txt; curl 0 ms: 07-4-reject-curl.txt
- REJECT --reject-with tcp-reset: [R.] from 10.0.2.2.8080, refused 0.003 s: 07-5-rst-tcpdump.txt, 07-5-rst-nc.txt
- REJECT --reject-with icmp-host-prohibited: ICMP host 10.0.2.2 unreachable - admin prohibited, nc No route to host in 0.003 s, curl 0 ms: 07-fix-reject-hostprohib.txt; curl -v "failed: No route to host": 07-fix-reject-hostprohib-curlv.txt (p3's lab, the same red 10.0.1.2 and blue 10.0.2.2 as lesson 7's)
- FORWARD drop on router: timed out, 3 packets counted, ping works: 07-6-fwd-nc.txt, 07-6-fwd-counters.txt, 07-6-fwd-ping.txt; blue's INPUT has no rule and counted only 2 packets (pings, 168 bytes): 07-6-fwd-blue-input.txt
- default deny: 07-7-S.txt; nc succeeds 07-7-red-nc.txt; ping 100% loss 07-7-red-ping.txt; blue's own ping out works 07-7-blue-ping.txt
- nft table inet lab drop: 07-8-nft-list.txt, timed out 07-8-nft-nc.txt
- MASQUERADE: without blue's route back, timed out 07-9-nc-fail.txt; with it, succeeded 07-9-nc-ok.txt; blue sees 10.0.2.1 as the source 07-9-tcpdump-blue.txt; red sees its own 10.0.1.2 07-9-tcpdump-red.txt; 3 packets counted 07-9-nat-counters.txt; nft view 07-9-nft.txt
- DNAT: 10.0.1.1:9090 succeeded 07-10-nc-9090.txt; blue sees 10.0.1.2 > 10.0.2.2.8080 07-10-tcpdump-blue.txt; 8080 on router refused 07-10-nc-8080.txt; counters 07-10-counters.txt; ip_forward=0 timed out 07-10-fwd0-nc.txt, =1 succeeded 07-10-fwd1-nc.txt
- Docker: "Docker creates firewall rules to implement network isolation, port publishing and filtering", https://docs.docker.com/engine/network/packet-filtering-firewalls/; "outgoing packets from containers are masqueraded" and published ports use NAT, https://docs.docker.com/engine/network/port-publishing/; enables net.ipv4.ip_forward and sets FORWARD policy DROP, DOCKER-USER chain for your rules, https://docs.docker.com/engine/network/firewall-iptables/
- ESTABLISHED/RELATED and NAT replies rest on connection tracking: source: iptables-extensions(8), conntrack match and the nat table description, https://man7.org/linux/man-pages/man8/iptables-extensions.8.html
- 5432: example: the port in Check yourself 1 (172.17.x.x in Check yourself 3 is Docker's network, 03-6-docker-ipam.txt)
- 0.003 s: 07-4-reject-nc.txt (real 0m0.003s)
- 5002 milliseconds: 01-drop-curl.txt
- 3 packets 180 bytes counted by the router's FORWARD DROP: 07-6-fwd-counters.txt
- 0.003 s getent with the server stopped: 08-6-getent.txt
- 8080 on 10.0.1.1 refused: 07-10-nc-8080.txt

# Practical 3
- eleven breaks: the BREAKS list in tools/lab, one PASS line each in 43-walk-p3-t4-check.txt
- 56 checks: 43-fix-p3-check-labelled.txt (56/56 passed: the 55 of 43-walk-p3-t4-check.txt plus the label check added before the breaks)
- the breaks need the label, without it the check fails and changes nothing: 43-fix-p3-check-unlabelled.txt (FAIL on the label, 42/43), 43-fix-p3-unlabelled-state.txt (state identical before and after)
- ~90 minutes: example: an estimate of the practical's length
- 5 seconds (curl -m5 with forwarding off): 43-walk-p3-t1-predict.txt (Connection timed out after 5002 milliseconds)
- about 15 s for the wrong DNS server: 43-walk-p3-t2-break2.txt (real 14.3 s)
- curl exit code 7 = couldn't connect: source: curl(1), EXIT CODES, https://curl.se/docs/manpage.html
- 2xx/3xx: HTTP status classes (success, redirection), source: RFC 9110 section 15, https://www.rfc-editor.org/rfc/rfc9110#section-15
- port 8081, 10.0.1.9, 10.0.1.x/10.0.2.x addresses: source: the lab as P3 task 1 defines it (p3.sh) and BREAKS in tools/lab
- counter packets 5 bytes 300: 43-walk-p3-gd-nft-list.txt; 5002 milliseconds: 43-walk-p3-gd-nft-netcheck.txt
- icmp DROP gives arp with lladdr present: 43-walk-p3-gd-icmp.txt
- frozen service: the kernel completes the handshake, curl connects then times out: 43-walk-p3-t4-check.txt (app PASS); the netcheck app branch requires time_connect != 0

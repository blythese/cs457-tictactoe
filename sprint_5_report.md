# Sprint 5 — Link Degradation, Stateful Reconnection and Final Report
CS457 | SB | Final project

## Part A — Impairment and stateful reconnection
### Network baseline
The Sprint 4 CML topology connects Client1 (192.168.10.2) through Gi0/1 (192.168.10.1), Client2 (192.168.11.2) through Gi0/2 (192.168.11.1), and server (192.168.20.100) through Gi0/3 (192.168.20.1). R1 provides routing, DHCP and DNS. Gi0/0 obtained 192.168.255.195 and default route via 192.168.255.1 during Sprint 4. Both clients resolved server.blythe.edu and reached the server with zero loss in the four-packet baseline tests. See sprint_4_network_report.md and sprint_4_dns_lookup.pcap.

![Sprint 4 topology](sprint_4_report_images/topology.png)

### Impairment setup (pending CML verification)
Proposed server-link conditions: target RTT 200 ms, jitter 20 ms, packet loss 10%. Record actual settings and measured RTT here: **[pending]**. Insert screenshot of active link condition. TCP retransmits lost data and preserves ordered byte delivery; application framing is independent of TCP segments.

### Degraded trace analysis (pending)
Capture filename: sprint_5_degraded_network.pcap. Insert annotated screenshots and actual frame numbers for retransmission (tcp.analysis.retransmission), duplicate ACK (tcp.analysis.duplicate_ack), out-of-order delivery (tcp.analysis.out_of_order), and timeout/delay analysis. Compare original and retransmitted sequence ranges, repeated ACK numbers, and measured ACK RTT or retransmission interval. Do not infer an RTO solely from a long gap. **No degraded capture has been supplied yet.**

### Reconnection design and verification
Unexpected EOF or socket error reserves the player role and alias for 60 seconds. The server logs TEMPORARILY_DISCONNECTED, retains the board, scores and turn, and broadcasts a paused STATE_UPDATE. A returning CONNECT with the same alias replaces the old socket and broadcasts STATE_RESUME. Moves are rejected while either player is disconnected. Explicit quit remains a forfeit; expiry ends the round. State survives socket loss, not server restart.

Local automated test: see sprint_5_local_test.txt. It exercises real loopback TCP connections, a move, abrupt socket closure, pause, reconnect, comparison of board/scores/turn, and continued play. This is not a CML impairment test.

CML console evidence: **[pending: server disconnect log, both client resume outputs, before/after board and score, continued gameplay]**.

## Part B — Architectural choices and retrospective
### Concurrency
The existing thread-per-client design was retained. An acceptor starts a worker for each connection; blocking receives do not block other workers. An RLock serializes shared state changes, per-player locks serialize writes, and a Timer handles grace expiry. Socket identity checks prevent an old worker or timer from deleting a replacement session. Threads are straightforward for two players, but thread stacks and context switching increase overhead at scale. Blocking writes under the game lock can delay other workers during severe congestion. A selectors design could handle many sockets with fewer threads but requires explicit nonblocking buffers, readiness handling, and timer scheduling. A production design would use bounded outbound queues and authenticated reconnect tokens.

| Library | Purpose |
|---|---|
| socket | IPv4 TCP, DNS resolution, send/receive |
| argparse | CLI flags and port validation |
| json | NDJSON serialization and parsing |
| threading | workers, locks, grace timers |
| queue | client input and receive event handoff |
| time | timestamps and monotonic grace deadlines |
| logging | server state and connection diagnostics |
| sys | client exit status |
| typing | server type annotations |

### Retrospective
The existing NDJSON framing, authoritative game logic, and verified three-subnet deployment provided a useful foundation. Sprint 4 initially encountered an inactive external interface; the later interface and routing output confirmed recovery. Sprint 5 replaces immediate forfeiture on unexpected disconnect with a bounded recovery period. Future improvements include authenticated identities, durable state, application heartbeat for silent partitions, and nonblocking outbound queues. CML loss testing remains to be performed before making claims about degraded-network performance.

### Submission
Video: **[insert playable URL or MP4 filename after recording]**. Include actual degraded PCAP, report evidence, final code, README, prior sprint documentation and topology in the public repository.

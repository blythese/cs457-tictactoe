# Sprint 5: Link Degradation Testing, Stateful Reconnection & Final Report

**Sean Blythe | CS457 | Networked Tic-Tac-Toe**

## Part A: Impairment & Stateful Reconnection Testing

### 1. Network architecture and link conditions

The application uses the one-router, three-subnet CML topology developed in Sprint 4. SB-R1 routes traffic between both clients and the authoritative game server. It also supplies DHCP leases and local DNS resolution for `server.blythe.edu`. The application uses TCP port 8080 and newline-delimited JSON (NDJSON) messages.

| Node | IPv4 address | Router interface | Gateway |
|---|---|---|---|
| SB-Client1 | 192.168.10.2 | Gi0/1 | 192.168.10.1 |
| SB-Client2 | 192.168.11.2 | Gi0/2 | 192.168.11.1 |
| SB-Server | 192.168.20.100 | Gi0/3 | 192.168.20.1 |

The Sprint 4 baseline demonstrated successful DNS resolution and four successful ICMP replies from each client with zero packet loss. Sprint 5 introduces artificial network impairments to evaluate TCP recovery and application resilience.

| Link condition | Configured value | Assignment target |
|---|---:|---|
| Latency | 100 ms | 100–250 ms RTT |
| Jitter | 20 ms | 20 ms |
| Packet loss | 8% | 5–10% |
| Bandwidth | 0 kbps (no explicit cap) | Not specified |
| Enable | On | Enabled |

![CML link condition settings](sprint_5_report_images/link_conditions.png)

*Figure 1. CML link condition settings. The highlighted link is SB-Client1 to SB-R1 (Gi0/1), an allowed client access link. The screenshot shows the enabled setting and configured values; it does not independently establish whether Apply was clicked or whether other links were also impaired. The configured latency is distinguished from measured acknowledgment RTT below.*

### 2. Wireshark link degradation analysis

The degraded gameplay trace contains TCP communication between the server and both clients. The required raw capture filename is `sprint_5_degraded_network.pcap`. The analysis below uses the supplied Wireshark screenshots rather than an independent examination of the raw capture.

#### 2.1 TCP retransmissions

Display filter: `tcp.analysis.retransmission`

![Retransmission filter](sprint_5_report_images/retransmissions.png)

*Figure 2. Three visible retransmissions from the server on TCP port 8080.*

| Frame | Capture time (s) | Destination | TCP sequence | Frame length |
|---:|---:|---|---:|---:|
| 30 | 36.071102 | 192.168.10.2 | 317 | 373 bytes |
| 31 | 36.646982 | 192.168.10.2 | 317 | 373 bytes |
| 131 | 194.087830 | 192.168.11.2 | 817 | 377 bytes |

Frames 30 and 31 repeat sequence number 317 on the same connection, demonstrating retransmission of server data. The selected frame also shows a JSON `STATE_UPDATE` payload in the bytes pane. Frame 131 demonstrates another retransmission on a connection to Client 2. This is consistent with degraded delivery, but the screenshots alone cannot identify whether data or acknowledgments were lost or establish which link caused each retransmission.

#### 2.2 TCP duplicate ACKs and out-of-order delivery

Display filters: `tcp.analysis.duplicate_ack` and `tcp.analysis.out_of_order`.

![Duplicate ACK filter](sprint_5_report_images/duplicate_ack.png)

*Figure 3. No duplicate ACK frames were displayed.*

![Out-of-order filter](sprint_5_report_images/out_of_order.png)

*Figure 4. No out-of-order frames were displayed.*

Neither filter returned matching packets in the supplied capture view. Tic-Tac-Toe exchanges relatively small messages at human input speeds, so there may be insufficient subsequent segments in flight to produce duplicate acknowledgments after a loss. Retransmissions can occur without duplicate ACKs. This is a plausible explanation, not a verified cause. These two required packet categories remain unobserved; a longer capture with additional traffic on the impaired link may provide evidence.

#### 2.3 Timeouts and acknowledgment delay

Display filter: `tcp.analysis.ack_rtt >= 0.1`

![ACK RTT filter](sprint_5_report_images/ack_rtt.png)

*Figure 5. Wireshark displays multiple acknowledgments with calculated RTT of at least 100 ms.*

![Original transmission and recovery](sprint_5_report_images/packet_sequence.png)

*Figure 6. Original transmission, repeated segments and eventual acknowledgment.*

| Frame pair | Observation | Elapsed time |
|---|---|---:|
| 9–10 | SYN to SYN-ACK | 101.257 ms |
| 12–13 | Data to acknowledgment | 102.638 ms |
| 28–30 | Original transmission to first retransmission | 623.860 ms |
| 30–31 | First to second retransmission | 575.880 ms |
| 31–32 | Second retransmission to acknowledgment | 103.699 ms |
| 28–32 | Original transmission to cumulative acknowledgment | 1,303.439 ms |

Frame 28 begins at sequence 317. Frames 30 and 31 repeat that sequence, and frame 32 acknowledges sequence 624. The observed recovery interval is approximately 1.303 seconds. The retransmission gaps are consistent with timeout-based recovery, but the exact sender retransmission timeout and trigger cannot be determined from these screenshots alone. The normal acknowledgment example exceeds 100 ms, consistent with the intended delay test. The capture demonstrates that TCP can recover data delivery despite delays and repeated transmissions; it does not measure the actual overall packet-loss percentage.

### 3. Stateful disconnect and reconnection

#### 3.1 Implementation

The server separates the player session from the TCP socket. Unexpected EOF or socket errors are handled without immediately deleting the active game. A disconnected player is marked `TEMPORARILY_DISCONNECTED`, and the server reserves the player's alias and role for a 60-second grace period. The server retains the board, scores and active turn in memory. The implementation sends a state update to the remaining player and pauses moves while a player is absent. A returning player using the same alias is associated with a new socket and receives a `STATE_RESUME` update. This is in-memory recovery, not persistence across a server restart.

#### 3.2 Actual server console evidence

The server accepted connections from both subnets and started a match between Percy (X) and Thaila (O). The first game reached `GAME_OVER` at 04:17:50. A subsequent match started at 04:19:04 and processed four moves before Percy disconnected.

```text
[SERVER] 04:15:49 INFO: Listening on 0.0.0.0:8080
[SERVER] 04:16:04 INFO: TCP connection from 192.168.10.2:46928
[SERVER] 04:16:13 INFO: TCP connection from 192.168.11.2:37752
[SERVER] 04:16:13 INFO: Game started: Percy (X) vs Thaila (O).
[SERVER] 04:17:50 INFO: FSM: EVALUATE_MOVE -> GAME_OVER
[SERVER] 04:17:50 INFO: FSM: GAME_OVER -> CLEANUP
[SERVER] 04:17:51 INFO: FSM: CLEANUP -> WAITING_FOR_PLAYERS
[SERVER] 04:19:00 INFO: TCP connection from 192.168.10.2:47106
[SERVER] 04:19:04 INFO: TCP connection from 192.168.11.2:52434
[SERVER] 04:19:04 INFO: Game started: Percy (X) vs Thaila (O).
[SERVER] 04:20:36 INFO: TEMPORARILY_DISCONNECTED Percy; preserving board=['X', 'X', 'O', '-', '-', '-', '-', 'O', '-'] scores={'Player_1': 1, 'Player_2': 0} turn=Player_1 for 60 seconds
[SERVER] 04:20:43 INFO: TCP connection from 192.168.10.2:49528
[SERVER] 04:20:44 INFO: STATE_RESUME Percy board=['X', 'X', 'O', '-', '-', '-', '-', 'O', '-'] scores={'Player_1': 1, 'Player_2': 0} turn=Player_1
```

*Console excerpt from the supplied server logs; intervening move evaluation messages omitted.*

#### 3.3 State comparison

| Property | At disconnection | At resumption |
|---|---|---|
| Player alias | Percy | Percy |
| Player role | X | X (same session) |
| Board | X, X, O, -, -, -, -, O, - | X, X, O, -, -, -, -, O, - |
| Player 1 score | 1 | 1 |
| Player 2 score | 0 | 0 |
| Active turn | Player_1 | Player_1 |
| Client TCP source port | 47106 | 49528 |

```text
 X | X | O
---+---+---
 - | - | -
---+---+---
 - | O | -
```

The server accepted the new TCP connection seven seconds after the disconnection and logged `STATE_RESUME` eight seconds after disconnection, within the 60-second grace period. The changed source port demonstrates a new connection, while the identical state values demonstrate preservation of the existing session. The server remained operational throughout this recorded event.

The server-side recovery test passed. The supplied logs do not explicitly show a `ConnectionResetError` or `BrokenPipeError`, and do not include client-side notification, receipt of `STATE_RESUME`, or a subsequent successful move. An orderly TCP close or EOF can also exercise the recovery path. Client console evidence and a post-resumption move should be retained to complete end-to-end verification.

## Part B: Architectural Choices & Project Retrospective

### 4. Architectural model selection: threads versus selectors

The application retains a thread-per-client server architecture. The listening socket accepts incoming connections and starts a worker thread for each client. Blocking socket reads in one worker do not prevent the other worker from receiving messages. This model is suitable for a two-player turn-based game and makes connection handling and state transitions straightforward.

Shared state must be synchronized because both workers and grace-period timers can access the same session. The implementation uses a reentrant lock (`threading.RLock`) for shared game state, per-player send locks to serialize writes, and `threading.Timer` for grace-period expiration. Socket identity checks protect a replacement connection from cleanup by an obsolete worker. Client-side queues hand off input and network events between threads.

| Consideration | Threading (selected) | Selectors (alternative) |
|---|---|---|
| Resource overhead | Thread stacks and worker resources per connection | Fewer threads for many sockets |
| Context switching | Increases with active worker count | Event loop reduces thread scheduling overhead |
| Synchronization | Locks required for shared board, score and session state | Single event loop can serialize updates; worker offloading may still need locks |
| State isolation | Per-connection workers; shared authoritative game object | Explicit per-socket buffers and session records |
| Complexity | Straightforward blocking reads and exception handling | Nonblocking reads/writes, partial messages and readiness management |
| Scalability | Appropriate for two players | Better suited to many simultaneous connections |

The Python GIL limits parallel execution of CPU-bound Python code, but this application is primarily I/O-bound. A limitation is that blocking writes while holding the game lock can delay other workers under congestion. A larger implementation could use bounded outbound queues, dedicated writers or a selector-based event loop. NDJSON framing remains necessary in either model because TCP is a byte stream rather than a message transport.

### 5. Python library choices and rationale

The following table reflects imports in the supplied Sprint 5 client and server source files.

| Library | Use and rationale |
|---|---|
| `socket` | IPv4 TCP connections, hostname resolution, listening, accepting, sending and receiving application data. |
| `argparse` | Parses hostname, port, alias and server options; provides command-line help and validation. |
| `threading` | Concurrent workers, client receive/input threads, shared-state locks, send locks and grace timers. |
| `json` | Serializes and parses structured NDJSON protocol messages, including state updates and resumption. |
| `queue` | Thread-safe handoff of client input and network events. |
| `time` | Monotonic grace deadlines and timing-related operations. |
| `logging` | Records server connections, FSM transitions, disconnections and recovery evidence. |
| `sys` | Client process exit handling and status reporting. |
| `typing` | Server type annotations for clearer session and state structures. |
| `select` / `selectors` | Evaluated as an alternative; not imported or used by the current client/server implementation. |

The application uses Python standard libraries rather than third-party runtime dependencies, simplifying deployment on Alpine Linux.

### 6. Project retrospective

#### What went right

The Sprint 4 three-subnet topology provided a working foundation for the final application. DHCP and DNS allowed the clients to connect by hostname, and directly connected routes simplified internal routing. The authoritative server and structured NDJSON protocol provided a consistent representation of moves and game state. The FSM logs show normal game progression and cleanup. The Sprint 5 screenshots demonstrate retransmissions and acknowledgment delays, and the reconnection logs show that a player can recover the existing board, score and turn within the grace period.

#### What could be improved

Deployment required troubleshooting a missing static IPv4 address on the server, installing Python on Alpine Linux, and updating the older client version that did not recognize the alias argument. Persisting network configuration and documenting a repeatable deployment procedure would reduce these issues. The packet capture did not show duplicate ACKs or out-of-order delivery, so future testing should collect a longer trace and compare baseline and impaired conditions using repeatable workloads. Client-side recovery logs should also be collected to verify the full message exchange.

The current in-memory recovery model does not survive a server restart. Durable session storage, authenticated reconnect tokens instead of alias-only identity, heartbeat-based detection of silent network partitions, bounded outbound queues and support for multiple game rooms would improve reliability and scalability. Automated integration tests should cover invalid moves, simultaneous reconnect attempts, grace-period expiry and continued gameplay after recovery.

### 7. Conclusion and submission status

The supplied evidence demonstrates successful server-side stateful reconnection and TCP retransmissions under the Sprint 5 test setup. Percy resumed the same game eight seconds after disconnecting, with identical board, scores and active turn. The Wireshark screenshots also show acknowledgment delays exceeding 100 ms. Duplicate ACKs and out-of-order delivery were not observed, and the exact timeout trigger was not established. These limitations are recorded rather than represented as successful tests.

The final submission should include this report and its image folder, the original `sprint_5_degraded_network.pcap`, the student-narrated `sprint_5_video_walkthrough.mp4` or playable URL, the final Python source and README, and the previous sprint documentation and CML topology. The raw degraded PCAP, video and client-side recovery logs were not supplied for this report revision.

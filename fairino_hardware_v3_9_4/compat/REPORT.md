# Compatibility report – fairino_hardware_v3_9_4 vs installed controller

Progress log and findings. See `PLAN.md` for the method. Newest status first
in each section.

## Status

| Phase | State |
|---|---|
| 0 Test infrastructure | in progress |
| 1 Transport / protocol | in progress |
| 2 Static API matrix | – |
| 3 Simulator dynamic tests | – |
| 4 Real robot (staged) | – |
| 5 Fixes | 4 committed (see below) |
| 6 MoveIt2 readiness | – |

## Fixes committed

| Commit | Fix |
|---|---|
| b220f2c | English log table had one extra entry; messages from id 21 onward were shifted |
| 85ad9f4 | `~FRRobot()` called by hand on a `unique_ptr` → double free on shutdown |
| 853bdb3 | 8081 frame assembly overflowed when frame larger than `CTRL_STATE` |
| 429f779 | Launcher ran `source`/`trap SIGINT` through dash |

## Findings

### F1 – Controller identity (8080 `GetSoftwareVersion`)
- Real: `FR5-V1-001(V5.0),v3.9.4,V3.9.22-QX`
- Sim:  `FR5-V1-002(V6.0),v3.9.1,V3.9.5-LX`
- The launcher's regex picks the WebApp version (`v3.9.4`). The controller build
  (`V3.9.22-QX`) is what defines the 8081 struct, and it isn't checked.

### F2 – 8081 non-RT state (`CTRL_STATE`)
- Real robot frame_len 9875 vs 9861 expected (+14 B). Verified field by field:
  offsets up to ~8073 decode correctly (`robposJointTF` = `jt_cur_pos`,
  `robposCartTF` = `flange_cur_pos`). The extra bytes come later. Everything the node
  publishes except `UDPCmdState` lies before that point.
- Sim frame_len 10892: a different layout. No package in the repo matches either
  controller (packages have 9875, 10856 or 10334).
- Upstream dropped the 8081 reader in v4_0_2 and takes state from the SDK
  instead (`GetRobotRealTimeState`).

### F3 – 20004 RT state (`ROBOT_STATE_PKG`, used by the SDK and the ros2_control plugin)
- Both controllers: 1236-byte packets = `sizeof(ROBOT_STATE_PKG)` in SDK 2.3.4 ✔
- Field-level check: pending.

### F4 – 20003 XML-RPC
- Sim exposes 476 methods via `system.listMethods`.
- Real: pending (refused during the outage, see F5).

### F5 – Controller outage during read-only probing (2026-12-17 ~19:00)
- All controller TCP services (8080, 8081, 8083, 20003, 20004) stopped
  accepting connections for ~5 min; ping and the web UI (:80) stayed up.
- Preceded only by: TCP connect probes, one 8080 `GetSoftwareVersion`, passive
  reads of 8081 and 20004. Cause unknown. Being monitored.

### F6 – CNDE (UDP 20006)
- `CNDE_recv_thread` sends stop/config/start frames and expects 104-byte
  packets. `recvfrom` is passed `sizeof(udp_client1)` (a pointer) as the address
  length. Pending live check.

### F7 – Hard-coded controller IP
- `192.168.58.2` is compiled into the launcher, the cmd server, the CNDE node and
  the hardware interface, so the stack can't be pointed at the simulator.

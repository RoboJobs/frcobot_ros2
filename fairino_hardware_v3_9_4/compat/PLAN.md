# frcobot_ros2 (fairino_hardware_v3_9_4) ↔ controller compatibility plan

Goal: a `ros2_cmd_server` + `FairinoHardwareInterface` that work reliably with the
installed robot, so that MoveIt2 can be layered on top. Scope is the
communication/API surface, not kinematics or dynamics.

## Targets

| | Real robot | Simulator |
|---|---|---|
| IP | 192.168.58.2 | 192.168.50.2 (podman `fairino-container`) |
| Model | FR5-V1-001 (V5.0) | FR5-V1-002 (V6.0) |
| WebApp / controller | v3.9.4 / V3.9.22-QX | v3.9.1 / V3.9.5-LX |
| 8081 frame_len | 9875 (pkg expects 9861) | 10892 |
| 20004 packet | 1236 B (= SDK 2.3.4 `ROBOT_STATE_PKG`) | 1236 B |

The simulator runs older software than the robot. A result is only treated as
valid for the real robot when the controller method list/signature is the same on both.

## Safety rules (real robot)

1. Read-only first. Anything that writes goes to the simulator first.
2. On the real robot, never: write DO/AO/tool DO (may actuate equipment), change
   safety/collision/limit configuration, run/load Lua programs, drag/teach mode,
   peripherals (gripper, welding, ext-axis, conveyor, FT).
3. Config setters on the real robot are only exercised by writing back the
   value just read (no net change), and only where a matching getter exists.
4. Motion on the real robot: only at the very end, after everything else
   passes on the simulator. ≤ 2 mm Cartesian / ≤ 0.2° joint, relative to the
   current pose, speed ≤ 5 %, then return. Robot must report no error, not in
   program-run, before each move.
5. Watch controller availability throughout. On 2026-12-17 all controller ports
   (except the web UI on :80) dropped for ~5 min during read-only probing. Cause unknown.
   Any repeat stops the test run.

## Phase 0 – Test infrastructure
- Make the controller IP configurable (env `FAIRINO_ROBOT_IP`, default
  192.168.58.2) in the launcher, cmd server, CNDE node, state node and
  hardware interface.
- A **capture rig**: local fake controller (XML-RPC 20003 logger, 20004 / 8081
  replay of real captured frames, 20006 UDP) so every ROS command can be
  traced to the exact XML-RPC method + parameters the SDK sends without
  touching any robot.
- Test runner that calls `/fairino_remote_command_service` with a command
  table (category, args, target allow-list) and records the results.

## Phase 1 – Transport / protocol layer
| Channel | Used by | Check |
|---|---|---|
| 20003 XML-RPC | SDK (all commands, plugin) | `system.listMethods` on both, diff with what SDK sends |
| 20004 TCP RT state | SDK `GetRobotRealTimeState`, plugin joint feedback | size ✔; decode fields, cross-check with 8081 |
| 8081 TCP non-RT state | `robot_recv_thread` → `/nonrt_state_data` | real +14 B, sim different layout → replace source |
| 20006 UDP CNDE | `CNDE_recv_thread` → shared memory | handshake, packet size (code expects 104 B) |
| 8080 TCP | launcher version query | ✔ |

## Phase 2 – Static API-surface matrix (capture rig)
For each of the 180 ROS commands: ROS parser → SDK call → XML-RPC method/params
→ present on real / sim controller? Also review handlers for argument parsing
and buffer-size bugs against `robot.h`.

## Phase 3 – Dynamic tests on simulator
Getters (all), setters (set → get → restore), IO, motion (MoveJ/MoveL/ServoJ/
stop/pause/resume), error reset, programs, peripherals (accepted / sensible
error only). Robustness: controller restart/reconnect, clean shutdown,
concurrency, long-run publishing.

## Phase 4 – Real robot (staged per safety rules)
A: getters. B: write-back-same-value setters. C: one tiny motion test via
cmd server and via the ros2_control plugin.

## Phase 5 – Fixes
Already done: English message table, 8081 receive overflow, `~FRRobot` double
free, `bash -c` in launcher. Fixes found in phases 1–4 are listed in `REPORT.md`.

## Phase 6 – MoveIt2 readiness
- `FairinoHardwareInterface` on sim (activate, read, ServoJ write, deactivate);
  ServoJ cmdT vs controller_manager rate; ServoMoveStart/End bracketing;
  upstream issue #35 (heap corruption in `FRRobot()` during activate).
- Robot description: the repo only has `fairino5_v6`; the real arm is FR5 **V5.0**.
  The kinematic differences need to be checked before MoveIt is used on the real robot.

## Revisions (2026-12-17 evening)
- **No more XML-RPC format sweeps** (`sig_probe.py`). The "invalid requests never execute"
  assumption was wrong for methods without parameters (44 ran on the simulator) and the burst
  of ~440 malformed calls took the simulator's controller down. Formats are checked instead by
  (a) sending only the requests the SDK itself sends for each ROS command, at a normal rate,
  through `fr_proxy.py`, and (b) comparing statically with the Python SDK (`pysdk_formats.py`),
  which is known to work on the real robot.
- **No bare TCP connects** to controller ports (suspected cause of the real controller's outages,
  F5). Health checks use `tools/state_probe` (complete SDK session, read-only).
- **Simulator writes in two stages**: transient commands first; commands that persist controller
  settings (frames, DI/DO config, install pose, collision/friction, ext-axis, UDP driver, welding)
  only after the container has been snapshotted, so it can be restored.
- **Joint positions for any generated motion come from the SDK realtime state**, never from 8081;
  the runner refuses all-zero readings.

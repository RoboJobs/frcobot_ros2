# Compatibility report – fairino_hardware_v3_9_4 vs installed controller

Progress log and findings. See `PLAN.md` for the method and `tools/` for how
each result was produced.

## Status (2026-12-17 23:55)

| Phase | State |
|---|---|
| 0 Test infrastructure | done: configurable IP, fake controller, logging proxy, signature probe, runner, analysis, plugin bench |
| 1 Transport / protocol | done for 8080/8081/20003/20004; 20006 (CNDE) verified on the simulator |
| 2 Static API matrix | done offline (`data/offline/matrix.md`); controller side partial (see F4) |
| 3 Simulator dynamic tests | stage A done (reads, local, IO, program, transient config, motion block) and plugin bench passed (F13, F14); stage B (persistent writes) done (F15) |
| 4 Real robot (staged) | read-only stage passed (F5, 00:29); operator-run soak, plugin activation and joint 6 motion passed (F17). Open: end-of-move lag, goal tolerances, joints 1-5 |
| 5 Fixes | see table below |
| 6 MoveIt2 readiness | plugin + fairino5 config verified on the simulator (F16); MoveIt 2.12.4 plans and executes on the mock, the simulator and the real robot (F18). Open: tool and obstacles in the scene, V5.0 dimensions, goal tolerances |

## Fixes committed (branch `feature/fix-incompatible`)

| Commit | Area | Fix |
|---|---|---|
| b220f2c | cmd server | English log table had an extra entry; messages from id 21 on were shifted |
| 85ad9f4 | cmd server | `~FRRobot()` called by hand on a `unique_ptr` → double free |
| 853bdb3 | cmd server | 8081 frame assembly overflowed when the frame is bigger than `CTRL_STATE` |
| 429f779 | launcher | `source`/`trap SIGINT` ran in dash |
| fc2dd23 | all | controller IP configurable (`FAIRINO_ROBOT_IP`, URDF `controller_ip`); `FAIRINO_HW_VERSION` override |
| 9e04933 | build | SDK installed with soname links; source tree no longer rewritten; binaries loadable without the launcher |
| 38b4ce4 | cmd server | `GET` and `GetWeldingBreakOffState` had no return statement (the latter aborted the server) |
| 83514e4 | cmd server | SDK use-after-free on shutdown (`CloseRPC()` before destroy); SDK exceptions caught |
| 416dc67 | plugin | teardown leak/use-after-free, ignored read errors, NaN check skipped joint 6, ServoJ cmdT vs update rate, ServoMoveStart/End, exception safety |
| c1e16b1 | plugin | version-specific plugin name (12 packages register the same name) |
| a5ce3a9 | cmd server | `ServoJ` command period truncated to `int` (0.008 → 0) |
| 8dc7e8c | cmd server | file names sent without terminator / possible stack overflow |
| 722c873 | cmd server | `MoveJ/MoveL/MoveC/SplinePTP/NewSplinePoint` read past the arguments when speed/tool/user were missing; now rejected |
| a6d1e2b | CNDE | `recvfrom` address length/overwrite; stream stopped and socket closed on exit |
| 050ae3b | MoveIt config | fairino5: `use_fake_hardware:=false` loads the fixed plugin (`FAIRINO_USE_FAKE_HARDWARE`, `FAIRINO_ROBOT_IP`) |
| 28a68d6 | cmd server | outputs printed uninitialised on SDK errors (114 locals); `GetExDevProtocol` SDK bug; `GetTrajectoryStartPose` hid errors |
| 239270f | cmd server | `MoveC` with JNT points sent unset joint positions (shadowed locals) |
| e3ec159 | cmd server | `nonrt_state_data` joints/poses/IO/errors from the SDK realtime state; unknown 8081 layouts no longer published |

## Findings

### F1 – Controller identity (8080 `GetSoftwareVersion`)
- Real: `FR5-V1-001(V5.0),v3.9.4,V3.9.22-QX`
- Sim:  `FR5-V1-002(V6.0),v3.9.1,V3.9.5-LX`
- The launcher picks the package from the WebApp version only (`v3.9.4`).

### F2 – 8081 non-RT state (`CTRL_STATE`)
- Real: frame_len 9875 vs 9861 expected (+14 B). Offsets up to ~8073 are
  verified (`robposJointTF` = `jt_cur_pos`, `robposCartTF` = `flange_cur_pos`). The extra
  bytes come later. Of the published fields, only `UDPCmdState` lies after that point.
- Sim: frame_len 10892, a different layout. No package in the repo matches either.
- Upstream v4_0_2 dropped the 8081 reader and uses the SDK state.
- Fixed in e3ec159: the topic's state fields come from the SDK realtime state; 8081-only
  fields are published only for the verified sizes 9861/9875 (F13 shows why).

### F3 – 20004 RT state (`ROBOT_STATE_PKG`), used by the SDK and the plugin
- Both controllers send 1236 B = `sizeof(ROBOT_STATE_PKG)` in SDK 2.3.4 ✔
- Checksum = 16-bit byte sum. The SDK accepts synthetic packets built that way (fake controller).
- `GetRobotRealTimeState` writes exactly 1236 B (canary test) ✔

### F4 – 20003 XML-RPC
- The controller is xmlrpc-c. Parameter count/type errors come back as faults
  -501/-502 **before** the method runs; the SDK maps them to error -4
  (`ERR_XMLRPC_CMD_FAILED`), no crash.
- **A reply of an unexpected shape (a scalar where the SDK expects an array) makes
  libfairino throw `XmlRpc::XmlRpcException`**. Uncaught, it aborts the process.
  Now caught in the command server and the plugin.
- Zero-parameter methods ignore extra arguments and **run**.
- Sim: 476 methods. Parameter formats recovered for 149 (sweep stopped, F9).
- SDK → controller mapping for every ROS command: `data/offline/matrix.md`.
  The SDK sends 18 methods that the **simulator does not have**: the 16
  DI/DO configuration getters/setters (`Get/SetDIConfig`, `DOConfig`,
  `ToolDIConfig`, their `…Level` variants, `Standard DI/DO Level`) and
  `SetExAxisCmdDoneTime`. Whether the real controller (v3.9.4) has them is
  pending (needs one `system.listMethods`).
- Where the sim format is known, everything the SDK sends matches it (21 ok, 0 mismatches),
  including `ServoJ` (`A A d d d d d i`).
- XmlRpc++ opens a new TCP connection per call: the plugin's ServoJ stream is
  100 connections/s at 100 Hz. The SDK offers UDP (`comType=1`, port 20007), untested.

### F5 – Real controller: communication outages (2026-12-17 ~19:00 and 19:57)
- Twice, all controller TCP services (8080, 8081, 8083, 20003, 20004) stopped
  accepting connections for ~5 min; ping and the web UI (:80) stayed up. The robot did not move.
- Both times this followed a bare TCP connect/close (no request) to the
  controller ports, including 20003. Second time: 4 bare connects, then the next
  20003 connection was refused at once.
- Hypothesis (to be tested on the simulator, not the robot): a connection to
  20003 that sends no request takes the controller's communication process down.
  The SDK always sends complete requests. Port scanners or health checks would not.
- Since then, nothing touches the robot's ports except complete requests.
- **Second outage did not recover on its own**: still refused (20003 and 8080)
  at 20:14, 17 min after it started. The first one recovered after ~5 min.
  The controller probably needs a restart (WebApp or power cycle).
- Restarted by the operator. Read-only check at 22:57 with `tools/state_probe`
  (SDK `RPC` + `GetRobotRealTimeState` + `GetRobotErrorCode`): main/sub code 0/0,
  e-stop 0, enabled, stopped, manual mode, motion queue 0.
- **Third outage (2026-12-17 ~23:25)**, operator reports a failure state on the robot.
  Traffic to the robot in the minutes before: one `tools/state_probe` run (~23:24): SDK `RPC()`
  opens TCP 20004 (state stream, read ~1 s) and TCP 8080 (nothing sent: an SDK session writes
  to 8080 only for StopMotion/StopExtAxisJog, see offline log), one XML-RPC `GetRobotErrorCode`
  (answered 0/0), then `CloseRPC()` closes both. ~23:26 `system.listMethods` → connection refused
  (never delivered). 23:27 ping + HTTP GET of the web page. No motion, settings or program commands.
  The identical probe at 22:57 was not followed by an observed outage.
- Updated hypothesis: short-lived client sessions (connect and close of 8080/20004 within a few
  seconds, with nothing sent on 8080) bring down the controller's communication process.
  Long-lived sessions (ros2_cmd_server, the plugin, the Python SDK) keep their connections open.
  To be reproduced on the simulator only. **No further connections to the real robot until the
  operator says so.**
- Symptom seen by the operator: robot LEDs cycling red/green/blue/off, WebApp shows the red
  robot icon ("not connected"). Recovered after a power cycle. **Operator instruction: never repeat
  this sequence on the real robot.**
- Simulator check (23:35, `tools/short_session_test.py`): 10 short SDK sessions, 10 bare
  open/close on 8080, 10 on 20004, health via XML-RPC after each: **no failure**. The software-only
  v3.9.1 simulator does not reproduce it; the trigger on the real v3.9.4 controller remains
  unconfirmed. Practical rule: one long-lived session per program; no probes or check-ins.
- **Fourth outage (2026-12-17 23:52:38), during one long-lived read-only ros2_cmd_server session**
  (first contact after the operator's power cycle; no WebApp or other client open; `data/real/`).
  Twelve reads answered normally (robot v3.9.4, controller V3.9.22-QX, error 0/0, TCP offset,
  DH compensation). `GetLuaList` was answered at 23:52:37.9 (36 programs, some with non-ASCII
  names; libfairino then miscounts them, 36 vs 32, and returns -1). At 23:52:38.0 the controller
  closed the 8081 connection and refused 20004 from then on; `GetDIConfig` and later got no reply.
  Same symptoms (LEDs cycling, WebApp "not connected").
- Outages so far: ~19:00 (bare connects + reads), 19:57 (bare connects), 23:25 (short SDK session),
  23:52 (long session, right after `GetLuaList`). No single trigger explains all four; the
  simulator reproduces none. **Testing on the real robot is stopped.** The controller's own log
  (WebApp log export after an outage) is needed to see what crashes.
- **Change after the fourth outage (9f00566): the ROS server now has the Python SDK's footprint**
  (photobot runs for hours on it): only the SDK's 20004 + 8080 connections and per-call XML-RPC.
  No 8081 client (it also had a busy loop and went unread for ~3 s at startup, after which the
  controller closed it), no CNDE stream, `GetLuaList` simulator-only, ROS discovery kept off the
  robot network (`ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST`), runner watchdog stops the server at
  the first controller error.
- **Read-only session on the real robot with that setup (2026-12-18 00:29–00:30)**: 60 s idle with
  the session open, then 33 read/local commands, clean exit; no error in the server log
  (`data/real/results_read2.jsonl`). Robot v3.9.4 / V3.9.22-QX, error 0/0.
  - The DI/DO configuration methods **exist and work on v3.9.4** (`GetDIConfig`, `GetDOConfig`,
    `GetToolDIConfig`, `Get*ConfigLevel`, `GetStandardDILevel/DOLevel`); only the v3.9.1 simulator
    lacks them (F4/F13).
  - `GetExDevProtocol` → -1 (libfairino bug, F13). Everything else answered with plausible values.

### F6 – CNDE (UDP 20006)
- `CNDE_recv_thread` sends stop/config/start frames and expects 104-byte
  packets. `recvfrom` is given `sizeof(udp_client1)` (a pointer) as the address length.
  Live check pending.

### F7 – Hard-coded controller IP → fixed (fc2dd23)

### F8 – ROS command layer (offline fake controller, all 180 commands)
- Server crashes found and fixed: `GetWeldingBreakOffState` (no return),
  SDK exceptions (F4). Other handlers: no crash in 204 calls.
- `GET` fell off the end on errors (fixed). `ServoJ` truncated cmdT (fixed).
  `LoadTrajectoryJ` sent garbage after the file name (fixed).
- `Circle` is not implemented (returns -1).
- `MoveJ/MoveL/MoveC/SplinePTP/NewSplinePoint` read `speed,tool,user` only
  if present; with fewer arguments they are used uninitialised (compiler
  warnings). Not fixed yet.
- `StopMotion` and `StopExtAxisJog` go over the 8080 TCP instruction protocol
  (`/f/bIII…STOP…III/b/f`), not XML-RPC.

### F9 – Simulator controller process down (since ~19:13)
- During the full signature sweep (~440 calls at 10/s), after `GetExDevProtocol`, the
  simulator stopped answering on 8080/8081/20003/20004 (web UI and :9999 up).
  It has not recovered. Restarting the root-owned podman container needs sudo.
- The sweep had run several zero-parameter methods (they ignore arguments), e.g.
  `FT_CalCenterStart`, `ConveyorTrackEnd`, `ExtDevLoadUDPDriver`.
  `sig_probe.py` now refuses a full sweep without `--all-methods`.
- Exactly 44 methods ran (every one whose count probe returned a value instead
  of fault -502; all are recorded as `"n": null, "note": ["EXECUTED", ...]` in
  `data/sim_formats.json`). Most are reads. The ones that change controller state:
  `ExtDevLoadUDPDriver`, `ExtDevUnloadUDPDriver`, `ExtDevUDPClientComReset`,
  `ExtDevUDPClientComClose`, `FT_CalCenterStart`, `FT_ComplianceStop`,
  `ConveyorPointARecord`/`BRecord`/`IORecord`/`RefPointRecord`, `ConveyorTrackEnd`,
  `ConveyorComDetectTrigger`, `ArcWeldTraceReplayStart`/`End`,
  `DataPackageDownloadPrepare`, `AllDataSourceDownloadPrepare`.
- **After the operator restarted the container (~22:50) the controller still does
  not come up**: 20003 and 20004 refuse connections, ping and web UI answer, and the
  web UI shows an error state (it has no controller to talk to; the simulator has no e-stop).
  A setting persisted by one of the methods above (UDP extension-axis driver or
  conveyor configuration) that makes the controller fail at startup is the
  leading suspect. Needs the container logs or a reset of the simulator's config.

### F12 – C++ SDK 2.3.4 vs Python SDK 2.2.1 (known to work on the real robot)
- `tools/pysdk_formats.py` reads the Python SDK's `Robot.py` with `ast` and infers the
  XML-RPC types of each `self.robot.<Method>(...)` call (425 methods). It compares them with
  the requests the C++ SDK sent to the fake controller (`data/pysdk_vs_cpp.md`).
- 115 of 134 methods sent by the C++ SDK match, including `ServoJ`, `ServoMoveStart/End`, `MoveJ`,
  `SplinePTP`, `GetInverseKin`, the tool/wobj setters.
- The 17 methods the simulator lacks (F4: `Get/Set{DI,DO,ToolDI}Config[Level]`,
  `Get/SetStandard{DI,DO}Level`, `SetExAxisCmdDoneTime`) are **also absent from the Python
  SDK**: they are newer, C++-SDK-only methods. The ROS commands of the same names depend on them.
- `SetWeldMachineCtrlMode`: C++ sends `(mode, ioType)`, Python sends `(mode)`. To be checked
  on the simulator.

### F13 – Simulator, stage A (2026-12-17 23:07, `data/sim/`)
- 60 commands (reads, local, IO, program, transient config) + motion block, through the proxy.
  Server never died. Controller-side results:
  - `Get/Set{DI,DO,ToolDI}Config[Level]`, `Get/SetStandard{DI,DO}Level`: fault -506
    "method not defined" (v3.9.1 simulator; also absent from the Python SDK, F12).
    The ROS layer printed stack garbage after the -4 → fixed (28a68d6).
  - `GetExDevProtocol`: controller replies `[0, 4096]`; libfairino 2.3.4 returns 0 and leaves the
    output unset (reproduced with a 5-line SDK program) → ROS returns -1 now.
  - `GetTrajectoryStartPose` (missing file): controller error 8, ROS reported a zero pose → fixed.
  - `ComputeTcp4` without recorded points: fault -500 (controller cannot encode NaN). Controller quirk.
  - `SetAuxDO/AO` 116, `ScriptLoad`/`LuaDelete` 144, `LoadTrajectoryJ` 8: expected errors
    (no aux board / file). The requests were well-formed.
- **Motion block with joints from `/nonrt_state_data` read all zeros** (8081 layout mismatch, F2):
  the simulator was commanded towards the zero pose, stopped at about (0.1,-77.8,77.8,-77.8,-77.8,0)
  with fault 1/3. Fixed in e3ec159 (topic now from the SDK state) and the runner refuses
  all-zero joint readings. **This would have been dangerous on the real robot.**
- `MoveC` returned 69: the request carried zero joint positions (shadowing bug) → fixed (239270f).
- Rerun after the fixes (`results_motion.jsonl`): every motion command returns 0, including MoveC,
  spline, jog, ServoJ and StopMotion; the simulator ended fault-free at its start pose.

### F14 – ros2_control plugin on the simulator (2026-12-17 23:16)
- `plugin_test/run_plugin_test.sh 127.0.0.2` (through the proxy), 100 Hz, JTC goals: hold,
  +1° on j1 in 3 s, back. All three SUCCEEDED and the simulator followed exactly
  (0.136° → 1.136° → 0.136°). `/joint_states` equals the SDK reading.
- Controller traffic: `ServoMoveStart` ×1 (0), 4143 `ServoJ` at 100.0/s (gap p50 10.0 ms,
  p95 11.0 ms, max 16.9 ms), cmdT 0.01, all replies 0; `ServoMoveEnd` ×1 (0).
- SIGINT: "System successfully stopped", deactivate/shutdown successful, exit 0.

### F15 – Simulator, stage B: persistent config / peripheral writes (2026-12-17 23:40)
- Run after the operator snapshotted the container (`fairino_sim_baseline`); 77 commands, server
  never died, simulator healthy afterwards. **The simulator's settings now differ from the snapshot**
  (tool/wobj 1, ext-tool 1, load, install angle, collision, friction, aux servo, welding, UDP params).
- **`SetWeldMachineCtrlMode`: real format mismatch.** libfairino 2.3.4 sends `(mode, ioType)`, the
  v3.9.1 controller requires exactly 1 item (fault -502), as the Python SDK sends. Which form v3.9.4
  takes is unknown (method list of the real controller not yet obtained). Not fixable in the ROS
  layer without bypassing the SDK; documented.
- Not on v3.9.1 (fault -506): `Set{DI,DO,ToolDI}Config[Level]`, `SetStandard{DI,DO}Level`,
  `SetExAxisCmdDoneTime`.
- `ExtAxisSetHoming` blocks in the SDK until homing ends (~30 s here, then error 14: no axis);
  ROS clients need a long service timeout.
- `FT_InsertComp`: listed in the docs but commented out by the vendor (not in SDK 2.3.4) → -1.
- `SetTcp4RefPoint`/`SetToolPoint` 37, `ExtAxisServoOn`/`TractorEnable` 140, `ExtDevLoadUDPDriver` 14,
  `SetAirControlExtDoNum` 116, `SetCtrlOpenLUAName` 144: controller errors for missing hardware /
  state / files, requests well-formed.

### F16 – MoveIt config with the plugin, on the simulator (2026-12-17 23:48)
- `fairino5_v6_moveit2_config` now takes `use_fake_hardware` / `fairino_plugin` / `controller_ip`
  (launch files: `FAIRINO_USE_FAKE_HARDWARE=false FAIRINO_ROBOT_IP=...`). Default unchanged (mock).
- MoveIt is not installed, so everything below it was run: this URDF (real FR5 description +
  plugin) and the config's `ros2_controllers.yaml` (100 Hz, `fairino5_controller`), against the
  simulator. Goals hold / +1° j1 / back: all SUCCEEDED; clean shutdown.
- At goal success the arm was ~0.012° short of the +1° target (the controller follows ServoJ one
  or two cycles behind). Set the JTC goal tolerances / `goal_time` deliberately for the real arm.
- Open: the repo's description is `fairino5_v6`; the real arm reports `FR5-V1-001(V5.0)`. Whether the
  V5.0 kinematics/meshes differ is not known from the repo; the DH parameters should be checked
  against the robot's documentation before planning near obstacles.

### F17 – Real robot: soak, plugin activation, joint 6 motion (2026-12-18, run by the operator)
- **Soak** (`data/real/soak_server.log.txt`): server log spans 455 s (10 min were planned);
  14 `GetErrorCode` polls, all 0/0; no connection errors.
- **Plugin activation**: `/joint_states` matched the pendant on all six joints within 0.0005 deg.
  The arm was held for 22 min (1319 s, 11:55-12:17) at 100 Hz ServoJ with no errors, then a clean
  shutdown in 1.8 s (`data/real/plugin_hold_node.log.txt`, ROS's own node log).
- **Motion** (`data/real/nudge_j6.csv`, `plugin_motion.log.txt`): 16 goals on joint 6, 0.2 to 10 deg,
  up to 5 deg/s, all succeeded; no ServoJ or read errors in the log. Joints 1-5 held within 0.002 deg.
  Clean shutdown after 6 min (`data/real/plugin_motion_node.log.txt`). Ctrl-C kills a plain `tee`,
  so `hold.log` misses the shutdown: use `tee -i`.
- **End-of-move lag**: read about 0.5 s after "Goal reached", joint 6 was still short of the target by
  about 0.021 s x speed (0.02 deg at 1.25 deg/s, 0.11 deg at 5 deg/s). The next run started at 51.483
  again, so it converges later. Cause not determined (command delay or slow settling); needs
  commanded vs actual position over time.
- `status 4` does not prove arrival: `ros2_controllers.yaml` sets no goal tolerances.

### F18 – MoveIt 2 on the simulator and the real robot (2026-12-18, run by the operator)
- **Simulator** (15:47-16:03): 4 executions succeeded, no plugin errors, clean plugin shutdown.
- **Real robot** (16:18-16:33, `data/real/moveit_real.log.txt`): connected for 15 min, 5 executions
  succeeded, no plugin errors or controller outage, clean plugin shutdown in 1.4 s. The log does not
  record which joints moved, how far, or the speed scaling.
- MoveIt refused 2 executions on the simulator and 1 on the real robot: the plan's start state
  differed from the robot's by more than 0.01 rad. Set Start State to `<current>` before planning.
- **RViz crashed once (simulator session, 16:02:26)**, no move running: SIGSEGV in
  `AllowedCollisionMatrix::getEntry`, called from `MotionPlanningDisplay::drawQueryGoalState`
  (MoveIt 2.12.4, not this package). Cause not determined; did not recur in the real-robot session.
- `move_group` hangs on Ctrl-C and is killed after 5 s in every session, mock hardware included.
- Not covered: the model has no tool (offset ~400 mm) and no obstacles, and it is a V6 (arm is V5.0).

### F10 – Packaging
- The binaries could not load `libfairino.so.2` after a rebuild unless the
  launcher had run (it created the link at runtime). Fixed (9e04933).
- All 12 version packages register `fairino_hardware/FairinoHardwareInterface`.
  pluginlib picks one by path order (v4_0_2 first). Fixed with a unique name (c1e16b1).

### F11 – ros2_control plugin (fixed in 416dc67, verified on the fake controller)
- controller_manager + joint_trajectory_controller at 100 Hz: activation,
  ServoMoveStart, ServoJ with cmdT 0.01 s, trajectory SUCCEEDED, ServoMoveEnd,
  clean shutdown.
- The vendor MoveIt config (`fairino5_v6_moveit2_config`) runs at 100 Hz. The old
  plugin sent cmdT 0.008.
- The real arm is FR5 **V5.0**. The repo only has a `fairino5_v6` description.

## How to reproduce

```bash
# read-only health check (no motion): fault codes, e-stop, mode, joints
L=../libfairino; g++ -std=c++17 tools/state_probe.cpp -I$L/include \
  -L../../../../build/fairino_hardware_v3_9_4/libfairino -lfairino -lpthread -o /tmp/state_probe
LD_LIBRARY_PATH=../../../../build/fairino_hardware_v3_9_4/libfairino /tmp/state_probe 192.168.58.2

# offline: fake controller + all ROS commands
python3 -I tools/fake_ctrl.py --listen 127.0.0.3 --log calls.jsonl --frame8081 data/real_8081_frame.bin &
python3 tools/run_cmds.py --target fake --ip 127.0.0.3 --out results.jsonl
python3 -I tools/analyze.py --results results.jsonl --calls calls.jsonl \
    --formats data/sim_formats.json --method-list 192.168.50.2=data/sim_methods.txt --md matrix.md

# simulator through the logging proxy
python3 -I tools/fr_proxy.py --target 192.168.50.2 --log calls.jsonl &
python3 tools/run_cmds.py --target sim --ip 127.0.0.2 --out results.jsonl

# ros2_control plugin bench
plugin_test/run_plugin_test.sh <controller-ip> <logdir>
```

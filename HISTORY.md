# Work history: MoveIt 2 bring-up for Fairino, AUBO and Dobot arms

What was done on this workspace from the first MoveIt 2 bring-up of the Fairino FR5 until
now, in order, with the results and the reasons behind the decisions. How to set up a
computer with the result is in [SETUP.md](SETUP.md).

Detailed evidence for the Fairino work (logs, test data, per-finding notes) is in
[fairino_hardware_v3_9_4/compat/REPORT.md](fairino_hardware_v3_9_4/compat/REPORT.md) and
[PLAN.md](fairino_hardware_v3_9_4/compat/PLAN.md). Commit IDs refer to the branch
`feature/fix-incompatible` of this repository.

## Contents

1. [Starting point](#1-starting-point-2026-12-15)
2. [Fairino FR5: driver compatibility with controller v3.9.4](#2-fairino-fr5-driver-compatibility-with-controller-v394-2026-12-17)
3. [Fairino FR5: hardware tests and MoveIt 2](#3-fairino-fr5-hardware-tests-and-moveit-2-2026-12-18)
4. [Fairino FR5: plugin safety hardening](#4-fairino-fr5-plugin-safety-hardening-2026-12-19)
5. [Camera trajectories: robot model, Drake vs MoveIt, planner design](#5-camera-trajectories-robot-model-drake-vs-moveit-planner-design-2026-12-19)
6. [AUBO i3 in simulation](#6-aubo-i3-in-simulation-2026-12-23)
7. [Dobot Nova2 in simulation](#7-dobot-nova2-in-simulation-2026-12-23)
8. [Fairino FR3 in simulation](#8-fairino-fr3-in-simulation-2026-12-23)
9. [Setup guide and script](#9-setup-guide-and-script-2026-12-23)
10. [AUBO i3-10: real robot with MoveIt 2](#10-aubo-i3-10-real-robot-with-moveit-2-2026-12-24)
11. [Open items](#11-open-items)
12. [Lessons learned](#12-lessons-learned)

## 1. Starting point (2026-12-15)

- Fork of Fairino's `frcobot_ros2` (vendor version V2.0), base commit `37a337b`. It holds one
  `fairino_hardware_*` package per controller software version (v3.8.2.11 to v4.0.2), a ROS
  command server (`ros2_cmd_server`), a ros2_control plugin and MoveIt configs generated
  with the MoveIt Setup Assistant for each arm.
- ROS 2 Jazzy on Ubuntu 24.04; ros2_control built from source in a separate workspace
  (`ros2_control_ws`, official `ros_controls.jazzy.repos`). MoveIt was not installed yet.
- Robots: a real FR5 (reports `FR5-V1-001(V5.0)`, software v3.9.4) and a Fairino software
  simulator on the network (reports `FR5-V1-002(V6.0)`, v3.9.1).
- The team's camera application (photobot: a camera on the FR5) had run for hours at a time
  with Fairino's **Python** SDK and stored Lua trajectories. The goal was to drive the same
  robot from ROS 2 and MoveIt 2.

## 2. Fairino FR5: driver compatibility with controller v3.9.4 (2026-12-17)

**Trigger.** The ROS driver logged errors against the real controller. Root cause of the first
one: the controller's non-realtime state frame (TCP 8081) is 14 bytes longer than the layout
compiled into the v3.9.4 package (9875 vs 9861 bytes); the simulator sends yet another layout.

**Method** (see `PLAN.md`): test infrastructure first, then protocol checks, an offline API
matrix, simulator tests in stages, and only then staged tests on the real robot.
- Tools in `fairino_hardware_v3_9_4/compat/tools/`: a fake controller (`fake_ctrl.py`), a
  logging proxy, a request-format probe, a command runner with a watchdog, a read-only state
  probe, analysis scripts.
- All 180 ROS commands ran against the fake controller; the C++ SDK's request formats were
  compared with the Python SDK's (the one known to work on this robot).

**Fixes** (18 commits, table in `REPORT.md`). The most important:
- ros2_control plugin (`416dc67`, `c1e16b1`, `a5ce3a9`): teardown use-after-free, read errors
  ignored, the NaN check skipped joint 6, `ServoJ` period truncated to an integer (0.008 → 0),
  servo start/end, exception safety; a unique plugin name (all 12 version packages registered
  the same one, and pluginlib picked v4.0.2 by path order).
- Command server: double free and use-after-free on shutdown, functions with no return value
  (one aborted the server), uninitialised outputs, `MoveC` with unset joints, reads past the
  arguments, unterminated file names, the 8081 frame overflow (`853bdb3`, `e3ec159`).
- Configurable controller IP (`fc2dd23`, `FAIRINO_ROBOT_IP`), SDK installed with its soname
  links (`9e04933`), launcher running in bash (`429f779`), CNDE UDP stream fixes (`a6d1e2b`).
- The FR5 MoveIt config can load the real-robot plugin (`050ae3b`): `FAIRINO_USE_FAKE_HARDWARE`,
  `FAIRINO_ROBOT_IP`, `FAIRINO_PLUGIN`. Default unchanged (mock hardware).

**Simulator results.** Stage A (reads, IO, programs, transient config, a motion block) and
stage B (persistent writes) passed; the plugin held and moved the simulated arm at 100 Hz.

**Real controller outages.** Four times the controller's communication process stopped (all
ports refused, LEDs cycling, web app "not connected"); the operator had to restart or
power-cycle it. They followed bare TCP connects with nothing sent, a short SDK session, and
once a long read-only session right after `GetLuaList`. The simulator reproduced none of them.
Real-robot testing was stopped, and the command server was changed to the Python SDK's
footprint (`9f00566`): only the SDK's own connections, no 8081 client, no CNDE stream,
`GetLuaList` never sent to the real robot (`140c36c`), ROS discovery kept on localhost, and a
watchdog that stops the server at the first controller error (`dc0123d`). With that, a
read-only session on the real robot passed (`d519126`).

## 3. Fairino FR5: hardware tests and MoveIt 2 (2026-12-18)

All real-robot runs were started by the operator; motions were kept to a few degrees.
- **Soak:** server session of 455 s, all error polls 0/0, no connection errors.
- **Plugin activation and hold** (`fr5_hold.launch.py`: ros2_control without MoveIt):
  `/joint_states` matched the pendant within 0.0005°; the arm was held 22 min at 100 Hz ServoJ
  with no errors; clean shutdown in 1.8 s.
- **Joint 6 motion** (`jtc_nudge.py`): 16 goals from 0.2° to 10° at up to 5°/s, all succeeded;
  joints 1-5 stayed within 0.002°. Found: an end-of-move lag of about 0.02 s × speed (not
  explained yet), and no goal tolerances in `ros2_controllers.yaml`.
- **MoveIt 2.12.4** installed from apt. With the FR5 config: 4 executions on the simulator and
  5 on the real robot, all succeeded, no plugin errors, clean shutdown (`c9ae340`). MoveIt
  refused a few executions whose start state was stale: set Start State to `<current>`.
  `move_group` always hangs on Ctrl-C and is killed after 5 s; RViz crashed once inside MoveIt.
- Pull request opened: https://github.com/RoboJobs/frcobot_ros2/pull/1. Python bytecode removed
  from the repository (`3356299`).

## 4. Fairino FR5: plugin safety hardening (2026-12-19)

Merged through https://github.com/RoboJobs/frcobot_ros2/pull/2:
- `4c47290`: a rejected `ServoJ` used to be logged and reported as OK, and the controller kept
  streaming. Now the first rejection, SDK exception or failed read ends servo mode, sends
  `StopMotion` and faults the hardware. With the fake controller: before, 388 more setpoints
  after a rejection; after, one rejection, one stop, controllers inactive.
- `f0c8d25`: activation fails on an unexpected robot model (`expected_robot`); `read()` faults
  when the state packet counter stops for 0.1 s (the SDK keeps returning the last packet);
  a controller fault code or the emergency stop faults the hardware.

## 5. Camera trajectories: robot model, Drake vs MoveIt, planner design (2026-12-19)

**Goal.** Replace the camera application's stored Lua trajectories with trajectories planned
before each take for the subject's position: the camera keeps pointing at the subject and
stays level, with smooth, artistic motion. The person is never within reach of the robot, and
nothing adapts during a take. Constraints from the team: proven open-source components, no
custom controllers or planners, portable (x86-64; aarch64 nice to have).

**Robot model.** The repository's FR5 description is the V6 arm; the real arm is V5.0. With the
camera tool, the V6 model is off by up to about 127 mm (V5.0 has a different flange and wrist
offset). The controller reports its arm calibration (`GetDHCompensation`, corrections of up to
about 1 mm). Nominal V5.0 dimensions plus those corrections reproduce 410 poses saved by the
controller within 0.004 mm. The collision meshes are V6 too. A V5.0 model has not been added to
the repository yet.

**Streaming.** The plugin streams `ServoJ` at 100 Hz over XML-RPC, with a new TCP connection per
call (gap p50 10.0 ms, p95 11.0 ms, max 16.9 ms). 250-500 Hz would need the SDK's UDP `ServoJ`
(untested) or batched `ServoJ` (SDK ≥ 3.9.9 only). The stored trajectories play at 500 Hz in
Lua on the controller.

**MoveIt alone can't do it.** OMPL with a "keep the camera aimed and level" path constraint
solved 19 of 30 runs and none on the hardest shot; MoveIt's Cartesian path 0 of 30; STOMP failed
with any path constraint. MoveIt plans paths and then times them; it doesn't optimise a smooth
trajectory under aiming constraints.

**Drake vs MoveIt benchmark.** A prototype planner interface with Drake
(`KinematicTrajectoryOptimization`, gaze and angle constraints, SNOPT; BSD licence, pip wheels
for x86-64 and aarch64) and MoveIt (OMPL and Cartesian, in a private `move_group`), fed from the
application's shot designs (keyframes and constraints), 6 shots × 5 runs:

| Planner | Runs passing all checks |
|---|---|
| Drake | 30 / 30 |
| MoveIt OMPL | 19 / 30 |
| MoveIt Cartesian | 0 / 30 |

Aiming at a subject 3 m away during the whole hardest shot: Drake 3 of 3 (aim error ≤ 0.76°,
keyframes within 29 mm), OMPL 0 of 3. Planning takes 0.1-7 s from keyframes and 10-16 s with
continuous aiming, which fits "plan before each take". No collision checking yet, and nothing
was played on a robot.

**Review of the migration plan.** The team's migration plan proposed per-sample look-at with
seeded IK. Tested on two shots, that method needed joint speeds of 408-1141°/s (limits 180-200°/s)
and left the path by 41-241 mm. The recommendations: trajectory optimisation (Drake) behind a
planner interface; first play the existing trajectories unchanged through ros2_control and
check them with a 240 fps camera as a go/no-go; correct the V5.0 model; build on this
repository's fixed v3.9.4 driver; don't reconnect to switch backends. A planner contract
(request with goals, limits, reference trajectory and tolerances; result with time, position,
velocity and acceleration) was written up with the prototype's full source.

**Not in this repository, on purpose:** the prototype (`camera_motion_planning/`) and the
planner contract contain this robot's calibration and camera offset, and this repository is
public. They are kept outside version control.

## 6. AUBO i3 in simulation (2026-12-23)

Goal: plan and execute with MoveIt 2 on a simulated AUBO i3, with commands as simple as the
FR5's, without changing AUBO's code.
- AUBO's `main` branch is for Humble; the `jazzy` branch (2026-12-04) is the one to use. The
  robot models are a git submodule (`aubo_description`) that must be initialised; AUBO's
  `prepare_description.py` removes 6 broken mesh links in it.
- Build: the AUBO build passes `--cmake-args`, which replaced the colcon Python pin, and failed
  on the wrong Python; adding `-DPython3_EXECUTABLE=/usr/bin/python3` fixed it. `aubo_gazebo` is
  skipped (Gazebo Classic). The build downloads AUBO's C++ SDK. Its real-time capability step
  only runs with passwordless sudo and otherwise does nothing.
- Result: `aubo_control.launch.py use_fake_hardware:=true` (mock hardware) plus
  `aubo_moveit.launch.py`: a 2.0 s plan executed with SUCCESS, final joint error 0.0007 rad.
- AUBO ships the two launch files separately (so RViz can run on another computer). A small
  wrapper, `aubo_sim.launch.py`, starts both from one command and reads `AUBO_TYPE`,
  `AUBO_USE_FAKE_HARDWARE`, `AUBO_ROBOT_IP`; same test passed. It is written by
  `setup_workspace.sh`.
- No code changes in AUBO's repository.

## 7. Dobot Nova2 in simulation (2026-12-23)

- Dobot's `main` branch is for Humble; the `jazzy` branch (2026-10-16) is older than `main` but
  is Dobot's Jazzy version. All 20 packages built with Dobot's own command; only
  `warehouse_ros_sqlite` was missing (optional).
- Two simulations, both one launch file selected with `DOBOT_TYPE=nova2`:
  - `moveit_demo_ros2control.launch.py`: standard MoveIt demo on ros2_control mock hardware.
    1.5 s plan executed with SUCCESS, final error < 0.001 rad. The config's `use_sim_time: true`
    on the controllers does not stall them.
  - `moveit_demo.launch.py` (the one in Dobot's README): Dobot's Python `fake_demo_server`
    instead of ros2_control. 1.0 s plan executed with SUCCESS.
- The real robot uses Dobot's `action_move_server`, which sends each trajectory point with a
  `ServoJ` service call (not ros2_control). Not tested.
- No code changes in Dobot's repository.

## 8. Fairino FR3 in simulation (2026-12-23)

- The FR3 config (`fairino3_v6_moveit2_config`) always uses mock hardware; the real-robot switch
  added for FR5 (section 2) does not exist there.
- Every plan failed before execution: "No acceleration limit was defined for joint j1".
  MoveIt on Jazzy needs acceleration limits to time a trajectory, and FR3's `joint_limits.yaml`
  had `has_acceleration_limits: false` on all joints. Of the twelve Fairino configs, only FR5
  had limits.
- Fix `9b6839f`: `has_acceleration_limits: true`, `max_acceleration: 0.7` rad/s² on j1-j6, the
  values of Fairino's FR5 file (conservative, not FR3's rated limit). A 4.1 s plan then executed
  with SUCCESS, final error 0.0009 rad. Added to pull request #1.

## 9. Setup guide and script (2026-12-23)

[SETUP.md](SETUP.md) and [setup_workspace.sh](setup_workspace.sh) reproduce the workspace on
another computer: ROS 2 Jazzy and MoveIt 2 from apt, ros2_control from source at the tested
commits, this repository and the AUBO and Dobot `jazzy` branches, their dependencies and builds.

Tested in a clean Ubuntu 24.04 container. The first run failed at `gz_ros2_control` ("could not
find gz-sim8"): rosdep had installed the Gazebo vendor packages after ROS was sourced, so their
environment hooks were missing. The script now sources ROS again before building. The second run
built everything (ros2_control 82 packages, Fairino 5, AUBO 7, Dobot 20), and FR5, FR3, AUBO i3
and Dobot Nova2 each planned and executed a joint goal through MoveIt with SUCCESS (final error
≤ 0.001 rad).

## 10. AUBO i3-10: real robot with MoveIt 2 (2026-12-24)

Goal: plan and move a real AUBO i3-10 with MoveIt 2, using the same setup as the simulation.
The operator ran every real-robot step; nothing was sent to the robot during development.
- The driver connected on the first try, but RViz drew the arm about 1000 times too large and
  jumbled. Cause: AUBO's `aubo_i3_10.urdf` uses `.3ds` visual meshes in millimetres (one link
  spans 309.5 units, against 0.133 in the `.DAE`), and RViz reads them as metres. The
  kinematics and the collision meshes are correct and identical to the `aubo_i3`'s. Fix: point
  the 7 visual links to the metre-based `.DAE` files in the same folder. About 70 other AUBO
  models use `.3ds` meshes and were not checked.
- Using `aubo_i3` as a stand-in was rejected: same shape, but ±360° joint limits instead of
  the i3-10's ±175°. With the fix, MoveIt keeps goals within ±175° (checked in simulation:
  goals at 177.6°, 229° and -183° were moved to the limit).
- `aubo_sim.launch.py` changes:
  - Only MoveIt's RViz opens (the driver opened a second one).
  - The top-level switch is now `rviz`: an argument passed to an included launch file stays set
    for the rest of the launch, so the driver's `launch_rviz=false` also switched off MoveIt's
    RViz. Scoping the driver's arguments instead broke the driver, which reads them later.
  - New variables `AUBO_READ_ONLY` (AUBO's read-only mode: joint states only) and
    `AUBO_UPDATE_RATE`. At the default 200 Hz the robot answered `servoJoint result=2
    (queue full)` every 5 s; AUBO validated continuous trajectories at 100 Hz.
- AUBO's RViz configs listened for planned paths on `move_group/display_planned_path` (MoveIt
  publishes on `/display_planned_path`) and hid the preview robot. Fixed in `moveit.rviz` and
  both A3 configs from the settings the operator saved in RViz.
- Forks, cloned over SSH:
  - [RoboJobs/aubo_description](https://github.com/RoboJobs/aubo_description), branch
    `fix/i3_10-meshes`, `2a0962d`: the
    i3-10 mesh fix, the 6 broken `aubo_i10HL` links removed, generated `urdf/*.urdf.xacro`
    ignored.
  - [RoboJobs/aubo_ros2_driver](https://github.com/RoboJobs/aubo_ros2_driver) `f26b3e2`:
    submodule pointed at the description fork (tracking its branch), RViz fix. Made on branch
    `fix/i3_10-meshes`, then fast-forwarded into the fork's `jazzy`, which stays one commit
    ahead of AUBO's.
  - `setup_workspace.sh` clones the driver fork, pinned to `f26b3e2`.
- Result: with `AUBO_READ_ONLY=false` and `AUBO_UPDATE_RATE=100`, MoveIt planned and executed
  motions on the real robot.

## 11. Open items

Fairino:
- V5.0 FR5 model (kinematics and collision meshes) with the controller's calibration; the
  camera tool and obstacles in the planning scene.
- Goal tolerances and `goal_time` in `ros2_controllers.yaml`; the end-of-move lag (needs
  commanded vs actual position over time).
- Acceleration limits for the other ten configs: FR10, FR16, FR20, FR30, 3C, 3MT, 3WML, 3WMS,
  5C, 5WML.
- Real-robot switch (`FAIRINO_*`) for configs other than FR5.
- The other `fairino_hardware_*` versions (for example v3.9.0.1 and v4.0.2) still have the
  plugin problems fixed in v3.9.4.
- Faster streaming (UDP `ServoJ`, 250-500 Hz), tested on the simulator first.
- The controller outages: the controller's own log after an outage is needed to find the
  trigger.
- Tracked `libfairino.so` links in v3.8.2.11, v3.9.0 and v3.9.0.1 show as changed after a build
  of those packages; they could be untracked.

Camera trajectories:
- Collision checking in the planner; reference trajectories and deviation limits in the
  prototype; playing planned trajectories on the robot.

AUBO: URDF calibration (`use_calibrated:=true`) not done; other `.3ds`-mesh models not
checked; the fixes are only in the RoboJobs forks, not offered to AUBO.

Dobot: real robot not tested.

## 12. Lessons learned

- **Test with a fake controller and the simulator first.** Most driver bugs were found offline;
  the real robot was only used for staged, operator-run tests.
- **The Fairino controller is fragile to short or empty connections.** One long-lived client,
  the Python SDK's footprint, no probes or port checks, no `GetLuaList`.
- **Use the vendor's ROS 2 Jazzy branch**, not `main` (AUBO and Dobot `main` are Humble).
- **Pin the Python for colcon** (`~/.colcon/defaults.yaml`), and repeat the pin whenever a
  build passes `--cmake-args`.
- **MoveIt-generated configs need acceleration limits on Jazzy**, or every plan fails at the
  timing step.
- **Check the robot model in RViz before moving a real robot**, in a read-only mode if the
  driver has one: vendor models can be wrong even when the driver works.
- **Run one robot stack per ROS domain**, and keep discovery on localhost near real robots.
- **For constrained, smooth camera motion, use trajectory optimisation (Drake)**; sampling
  planners with path constraints are unreliable and per-sample IK breaks joint limits.

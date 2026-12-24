# Workspace setup: ROS 2 Jazzy + MoveIt 2 for Fairino, AUBO and Dobot arms

This sets up a computer to plan and execute motions with MoveIt 2 for four arms:

| Arm | Repository | Simulation | Real robot |
|---|---|---|---|
| Fairino FR5 | this repository, branch `feature/fix-incompatible` | ros2_control mock hardware | tested (controller software v3.9.4) |
| Fairino FR3 | this repository, branch `feature/fix-incompatible` | ros2_control mock hardware | not supported by the config yet |
| AUBO i3, i3-10 | [RoboJobs/aubo_ros2_driver](https://github.com/RoboJobs/aubo_ros2_driver) (fork of AUBO's `jazzy`), branch `fix/i3_10-meshes` | ros2_control mock hardware | i3-10 tested |
| Dobot Nova2 | [Dobot-Arm/DOBOT_6Axis_ROS2_V4](https://github.com/Dobot-Arm/DOBOT_6Axis_ROS2_V4), branch `jazzy` | ros2_control mock hardware, or Dobot's fake server | not tested |

What was done and tested, and why, is in [HISTORY.md](HISTORY.md).

## Requirements

- Ubuntu 24.04 (ROS 2 Jazzy needs it). x86-64 for the real Fairino robot: Fairino's
  `libfairino` is x86-64 only. On aarch64 everything else builds, including the Fairino
  MoveIt configs on mock hardware.
- A user with sudo (apt and `rosdep init` only).
- About 15 GB of disk and an internet connection. The AUBO build downloads AUBO's C++ SDK
  from `download.aubo-robotics.cn`.
- For AUBO: a GitHub SSH key (`ssh -T git@github.com` works). The AUBO fork and its
  `aubo_description` submodule are cloned over SSH.

## Automated setup

```bash
mkdir -p ~/ros2_ws/src
git clone --branch feature/fix-incompatible https://github.com/RoboJobs/frcobot_ros2.git ~/ros2_ws/src/frcobot_ros2
~/ros2_ws/src/frcobot_ros2/setup_workspace.sh
```

[setup_workspace.sh](setup_workspace.sh) does every step in [Manual setup](#manual-setup):
ROS 2 Jazzy and MoveIt 2 from apt, ros2_control from source in `~/ros2_control_ws`, the three
robot repositories in `~/ros2_ws/src`, their system dependencies, and the builds. It uses the
commits that were tested (listed in the script); `--latest` uses the branch heads instead.

| Option | Effect |
|---|---|
| `--robots fairino,aubo,dobot` | only some of the robots (default: all) |
| `--ws DIR`, `--control-ws DIR` | other workspace folders (default `~/ros2_ws`, `~/ros2_control_ws`) |
| `--latest` | branch heads instead of the tested commits |
| `--skip-apt` | no sudo: only checks that the system packages are there |
| `--skip-build` | clone and install dependencies only |
| `--jobs N` | parallel build jobs |

It can be run again. Existing clones are never changed (it warns if one is on another branch),
and builds are incremental. On a clean Ubuntu 24.04 it was tested in a container: about 70
minutes for apt (about 1,100 packages; depends on the mirror), then about 8 minutes of builds on
20 cores (ros2_control 3.5 min, Fairino 0.5, AUBO 1.2, Dobot 2.2). All four simulated robots
then planned and executed through MoveIt.

## Manual setup

The same steps by hand. `~/ros2_ws` and `~/ros2_control_ws` can be any folders.

### 1. ROS 2 Jazzy, MoveIt 2 and tools

Install ROS 2 Jazzy following the [official instructions](https://docs.ros.org/en/jazzy/Installation/Ubuntu-Install-Debs.html), then:

```bash
sudo apt install ros-jazzy-desktop ros-jazzy-moveit \
  python3-colcon-common-extensions python3-vcstool python3-rosdep git curl build-essential
sudo rosdep init        # once per computer; skip if it says it is already initialised
rosdep update
```

MoveIt 2.12.4 from apt was used.

### 2. Pin the Python that colcon uses

CMake picks the first `python3.X` it finds on `PATH`. If uv, conda, Gurobi or similar put
one there, ament fails during the build (for example `No module named 'catkin_pkg'`).
Create `~/.colcon/defaults.yaml`:

```yaml
build:
  cmake-args:
    - -DPython3_EXECUTABLE=/usr/bin/python3
```

A `--cmake-args` on the command line **replaces** this list, so any build command that passes
`--cmake-args` must include `-DPython3_EXECUTABLE=/usr/bin/python3` too (the commands below do).

### 3. ros2_control from source (`~/ros2_control_ws`)

The official repositories file from ros-controls, `jazzy` branches:

```bash
mkdir -p ~/ros2_control_ws/src && cd ~/ros2_control_ws
curl -fsSLO https://raw.githubusercontent.com/ros-controls/ros2_control_ci/master/ros_controls.jazzy.repos
vcs import --input ros_controls.jazzy.repos src
source /opt/ros/jazzy/setup.bash
rosdep install --from-paths src --ignore-src -r -y --rosdistro jazzy
source /opt/ros/jazzy/setup.bash   # again: loads the packages rosdep just installed (Gazebo vendor packages)
colcon build --symlink-install --cmake-args -DPython3_EXECUTABLE=/usr/bin/python3
```

Without the second `source`, `gz_ros2_control` fails with "Could not find a package
configuration file provided by gz-sim8" on a fresh machine.

This was tested with ros2_control 4.50.0 (+32 commits) and ros2_controllers 4.43.1; the exact
commits are in `setup_workspace.sh`. apt now also has ros2_control 4.50.0
(`ros-jazzy-ros2-control`, `ros-jazzy-ros2-controllers`); that would probably work too, but
it has not been tested here.

Keep it as a separate workspace (an underlay): a clean rebuild of `~/ros2_ws` then doesn't
rebuild ros2_control. After rebuilding `~/ros2_control_ws`, rebuild `~/ros2_ws` too: the C++
plugins link against it.

### 4. Robot repositories (`~/ros2_ws/src`)

```bash
mkdir -p ~/ros2_ws/src && cd ~/ros2_ws/src
git clone --branch feature/fix-incompatible https://github.com/RoboJobs/frcobot_ros2.git
git clone --branch fix/i3_10-meshes git@github.com:RoboJobs/aubo_ros2_driver.git
git clone --branch jazzy https://github.com/Dobot-Arm/DOBOT_6Axis_ROS2_V4.git
cd ~/ros2_ws
git -C src/aubo_ros2_driver submodule update --init --recursive    # AUBO robot models
python3 src/aubo_ros2_driver/scripts/prepare_description.py         # AUBO's own step
```

- The AUBO and Dobot `main` branches are for ROS 2 Humble. Use `jazzy` for Dobot. For AUBO use
  the RoboJobs fork: its branch `fix/i3_10-meshes` is AUBO's `jazzy` plus
  - the robot models from the fork
    [RoboJobs/aubo_description](https://github.com/RoboJobs/aubo_description), branch
    `fix/i3_10-meshes`. It fixes `aubo_i3_10`, whose visual meshes are in millimetres and showed
    1000 times too large in RViz, and removes 6 broken mesh links;
  - RViz configs that show the planned motion when you click Plan.
- `prepare_description.py` is part of AUBO's install steps. With the fork it has nothing left
  to delete; it is harmless to run.
- The submodule follows branch `fix/i3_10-meshes`: `git submodule update --remote` moves it to
  the newest commit there; a plain `git submodule update` uses the commit the driver records.

### 5. System dependencies

```bash
cd ~/ros2_ws
source ~/ros2_control_ws/install/setup.bash
rosdep install --from-paths src/frcobot_ros2/fairino_msgs src/frcobot_ros2/fairino_description \
  src/frcobot_ros2/fairino_hardware_v3_9_4 src/frcobot_ros2/fairino3_v6_moveit2_config \
  src/frcobot_ros2/fairino5_v6_moveit2_config \
  --ignore-src -r -y --rosdistro jazzy --skip-keys="warehouse_ros_mongo"
rosdep install --from-paths src/aubo_ros2_driver --ignore-src -r -y --rosdistro jazzy \
  --skip-keys="gazebo_ros gazebo_ros2_control docker.io"
rosdep install --from-paths src/DOBOT_6Axis_ROS2_V4 --ignore-src -r -y --rosdistro jazzy
```

Skipped on purpose: `warehouse_ros_mongo` (no Jazzy release; the demos don't use it),
`gazebo_ros*` (`aubo_gazebo` needs Gazebo Classic, which Jazzy doesn't have) and `docker.io`
(AUBO's own tests).

### 6. Build

```bash
cd ~/ros2_ws
source ~/ros2_control_ws/install/setup.bash
# Fairino: only the packages that were fixed and tested (drop fairino_hardware_v3_9_4 on aarch64)
colcon build --symlink-install --base-paths src/frcobot_ros2 \
  --packages-up-to fairino_hardware_v3_9_4 fairino5_v6_moveit2_config fairino3_v6_moveit2_config
# AUBO (aubo_gazebo needs Gazebo Classic)
colcon build --base-paths src/aubo_ros2_driver --packages-skip aubo_gazebo \
  --cmake-args -DCMAKE_BUILD_TYPE=Release -DPython3_EXECUTABLE=/usr/bin/python3
# Dobot
colcon build --symlink-install --base-paths src/DOBOT_6Axis_ROS2_V4
```

Don't run a plain `colcon build` in `~/ros2_ws`: it would also build `aubo_gazebo` (fails
without Gazebo Classic) and the eleven other `fairino_hardware_*` versions in this repository,
which were not fixed. Keep `--base-paths` and the package selection, or add an empty
`COLCON_IGNORE` file to the folders you never want built.

### 7. AUBO single-command launch (optional)

AUBO ships the driver and MoveIt as two launch files. `setup_workspace.sh` writes
`~/ros2_ws/aubo_sim.launch.py`, which starts both from one command. It reads these
environment variables:

| Variable | Default | Meaning |
|---|---|---|
| `AUBO_TYPE` | `aubo_i3` | robot model (URDF name in `aubo_description/urdf`) |
| `AUBO_USE_FAKE_HARDWARE` | `true` | `false` for a real robot |
| `AUBO_ROBOT_IP` | `127.0.0.1` | controller IP (real robot only) |
| `AUBO_READ_ONLY` | `false` | `true`: show the real robot's joint angles only, never move it |
| `AUBO_UPDATE_RATE` | driver default (200) | control rate in Hz; use `100` on a real robot |

Only MoveIt's RViz is opened; pass `rviz:=false` for none. Its source is in the script; without
it, use the two-terminal commands below.

Other AUBO models that use `.3ds` meshes probably have the same 1000-times problem as
`aubo_i3_10` had; only `aubo_i3_10` was fixed (in the `aubo_description` fork) and checked.

## Running

In every terminal first:

```bash
source ~/ros2_ws/install/setup.bash
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
```

Run one robot at a time. Two stacks on the same ROS domain share `/joint_states` and
`/move_action`; to run two at once, give each terminal a different `export ROS_DOMAIN_ID=<n>`.

In RViz: drag the interactive marker (or choose a goal state), set **Start State** to
`<current>`, then **Plan & Execute**. The Fairino configs default to 0.1 velocity and
acceleration scaling, so motions are slow until you raise the sliders.

### Fairino FR5

Simulated (mock hardware):

```bash
export FAIRINO_USE_FAKE_HARDWARE=true
ros2 launch fairino5_v6_moveit2_config demo.launch.py 2>&1 | tee -i ~/moveit_fr5.log
```

Real robot (read the safety notes below first):

```bash
export FAIRINO_USE_FAKE_HARDWARE=false
export FAIRINO_ROBOT_IP=192.168.58.2        # the controller's IP; 192.168.58.2 is Fairino's default
ros2 launch fairino5_v6_moveit2_config demo.launch.py 2>&1 | tee -i ~/moveit_real.log
```

| Variable | Default | Meaning |
|---|---|---|
| `FAIRINO_USE_FAKE_HARDWARE` | `true` | `false` loads the real-robot plugin |
| `FAIRINO_ROBOT_IP` | `192.168.58.2` | controller IP |
| `FAIRINO_PLUGIN` | `fairino_hardware_v3_9_4/FairinoHardwareInterface` | plugin for another controller software version |

Planning group `fairino5_v6_group`, controller `fairino5_controller`.

### Fairino FR3

```bash
ros2 launch fairino3_v6_moveit2_config demo.launch.py 2>&1 | tee -i ~/moveit_fr3.log
```

Always mock hardware: the `FAIRINO_*` variables only exist in the FR5 config. Planning group
`fairino3_v6_group`, controller `fairino3_controller`.

### AUBO i3

One terminal (with `aubo_sim.launch.py`):

```bash
export AUBO_TYPE=aubo_i3
export AUBO_USE_FAKE_HARDWARE=true
ros2 launch ~/ros2_ws/aubo_sim.launch.py 2>&1 | tee -i ~/aubo_sim.log
```

Or AUBO's own two launch files, in two terminals (wait for `Controllers ready` in the first):

```bash
ros2 launch aubo_ros2_driver aubo_control.launch.py aubo_type:=aubo_i3 use_fake_hardware:=true
ros2 launch aubo_moveit_config aubo_moveit.launch.py aubo_type:=aubo_i3
```

Planning group `manipulator`. Other models: `aubo_i3_10`, `aubo_i3H`, `aubo_i5` ... (the URDF
names in `aubo_description/urdf`).

### Real AUBO i3-10

Tested on a real i3-10 (2026-12-24): MoveIt planned and moved the robot.

```bash
export AUBO_TYPE=aubo_i3_10
export AUBO_USE_FAKE_HARDWARE=false
export AUBO_ROBOT_IP=<controller IP>
export AUBO_UPDATE_RATE=100
export AUBO_READ_ONLY=true     # first run: check the model matches the robot; then false
ros2 launch ~/ros2_ws/aubo_sim.launch.py 2>&1 | tee -i ~/aubo_real.log
```

- With `AUBO_READ_ONLY=true` the trajectory controller is not loaded, so Execute fails with
  "Action client not connected to action server". Set it to `false` and restart to move.
- The robot must be powered on with brakes released: the driver activates the trajectory
  controller only when the robot reports Running (`Activated controllers: ...
  joint_trajectory_controller` in the log).
- `AUBO_UPDATE_RATE=100`: at the default 200 Hz the robot rejects targets
  (`servoJoint result=2 (queue full)`); AUBO validated continuous trajectories at 100 Hz.
- MoveIt keeps goals inside the URDF joint limits (±175° on the i3-10): a goal beyond them is
  moved to the limit and still reported as success.
- AUBO recommends their URDF calibration for real robots (`use_calibrated:=true`, see AUBO's
  README); not done here.
- Click Plan to see the planned motion (a purple copy of the arm) before Execute. The fork's
  RViz config does this; AUBO's original listens on the wrong topic and hides the preview.

### Dobot Nova2

```bash
export DOBOT_TYPE=nova2
ros2 launch dobot_moveit moveit_demo_ros2control.launch.py 2>&1 | tee -i ~/nova2_moveit.log
```

Standard MoveIt demo on ros2_control mock hardware. Dobot's README lists
`ros2 launch dobot_moveit moveit_demo.launch.py` instead, which replaces ros2_control with their
Python `fake_demo_server`; both work. Planning group `nova2_group`. Other models: `DOBOT_TYPE`
= `cr3`, `cr5`, `cr7`, `cr10`, `cr12`, `cr16`, `cr20`, `cr30h`, `me6`, `nova5`. Real robot (not
tested): `export IP_address=192.168.5.1`, then `ros2 launch dobot_bringup_v4
dobot_bringup_ros2.launch.py` and `ros2 launch dobot_moveit dobot_moveit.launch.py`.

## Real Fairino robot: safety notes

Learned on an FR5 with controller software v3.9.4 (details in
[compat/REPORT.md](fairino_hardware_v3_9_4/compat/REPORT.md)):

- **Only one SDK client at a time.** Close the Fairino web app and stop other programs that
  talk to the controller before launching.
- **Don't open short or empty connections to the controller ports** (port scans, `nc`, health
  checks, rapid connect/disconnect test scripts). Several times this stopped the controller's
  communication process; it needed a restart from the web app or a power cycle.
- Don't send `GetLuaList` to the real robot.
- `move_group` doesn't stop on Ctrl-C; launch kills it after 5 s (sometimes with a segfault).
  That is harmless, but always check that the plugin printed its clean shutdown.
- Use `tee -i` for logs: a plain `tee` dies on Ctrl-C and loses the shutdown messages.
- The plugin stops the arm and faults the hardware on a rejected `ServoJ`, a failed or stale
  state read, a controller fault code or the emergency stop. After that, restart the launch.
- The repository's FR5 model is the V6 arm. A V5.0 arm differs by up to about 100 mm at the
  flange; don't plan near obstacles with it. The scene has no tool and no obstacles.

## Troubleshooting

| Problem | Cause and fix |
|---|---|
| AUBO i3-10 drawn huge and jumbled in RViz | AUBO's original `aubo_description`: use the RoboJobs forks (step 4) and rebuild `aubo_description` |
| AUBO: RViz doesn't show the planned motion | AUBO's original RViz config: use the fork, or in MotionPlanning → Planned Path set Trajectory Topic to `display_planned_path` and tick Show Robot Visual |
| AUBO: Execute fails, "Action client not connected" | `AUBO_READ_ONLY=true`, or the robot is not Running yet |
| `No module named 'catkin_pkg'` / `urllib` during a build | wrong Python: see step 2 and keep `-DPython3_EXECUTABLE=/usr/bin/python3` in any `--cmake-args` |
| `gz_ros2_control`: could not find `gz-sim8` | source `/opt/ros/jazzy/setup.bash` again (or open a new terminal) after `rosdep install` |
| `aubo_gazebo` fails to build | needs Gazebo Classic: use `--packages-skip aubo_gazebo` or add `COLCON_IGNORE` to it |
| FR3 or another Fairino config: every plan fails, "No acceleration limit was defined for joint j1" | the config's `joint_limits.yaml` has no acceleration limits. Fixed for FR3 (commit 9b6839f); FR10, FR16, FR20, FR30, 3C, 3MT, 3WML, 3WMS, 5C and 5WML still need the same change (`has_acceleration_limits: true`, `max_acceleration: 0.7`) |
| MoveIt refuses to execute: start state differs | set Start State to `<current>` before planning |
| Robot moves in RViz of another stack / two robots fight | two stacks on one ROS domain: use different `ROS_DOMAIN_ID` |
| `Could not enable FIFO RT scheduling policy` | harmless in simulation |
| colcon: `'control_msgs' is in: /opt/ros/jazzy` (already built in an underlay) | expected: MoveIt from apt installs `control_msgs`, and the source build overrides it |
| AUBO: `Error parsing the limits ... {-2*pi}` | harmless: the URDF limits still apply |
| Many `load_yaml() ... deprecated` warnings, KDL root-link inertia warning | harmless |
| `No 3D sensor plugin(s) defined for octomap updates` | harmless: no depth sensor configured |

#!/usr/bin/env bash
# setup_workspace.sh - set up ROS 2 Jazzy + MoveIt 2 workspaces for the Fairino FR3/FR5,
# AUBO i3 and Dobot Nova2 arms, as tested in this repository (see SETUP.md and HISTORY.md).
#
# Creates two colcon workspaces:
#   ~/ros2_control_ws  ros2_control built from source (official ros_controls.jazzy.repos)
#   ~/ros2_ws          this repository + the AUBO and Dobot ROS 2 repositories, built on top
#
# Run it as your normal user on Ubuntu 24.04 (sudo is used for apt and rosdep only).
# It can be run again: existing clones are left as they are, and builds are incremental.
#
#   ./setup_workspace.sh                      # everything, tested commits
#   ./setup_workspace.sh --robots fairino     # only the Fairino packages
#   ./setup_workspace.sh --skip-apt           # no sudo: system packages already installed
#   ./setup_workspace.sh --help
set -euo pipefail

WS="${HOME}/ros2_ws"
CONTROL_WS="${HOME}/ros2_control_ws"
ROBOTS="fairino,aubo,dobot"
LATEST=false
SKIP_APT=false
SKIP_BUILD=false
JOBS="$(nproc)"

FRCOBOT_URL="https://github.com/RoboJobs/frcobot_ros2.git"
FRCOBOT_BRANCH="feature/fix-incompatible"
# RoboJobs fork, branch jazzy (AUBO's jazzy plus one commit): fixed aubo_i3_10 model and RViz planned-path display.
# Cloned over SSH (its aubo_description submodule URL is SSH too): needs a GitHub SSH key.
AUBO_URL="git@github.com:RoboJobs/aubo_ros2_driver.git"
AUBO_BRANCH="jazzy"
AUBO_TESTED="f26b3e2f14ac86e86f4088e3a7b4ac858b00541f"
DOBOT_URL="https://github.com/Dobot-Arm/DOBOT_6Axis_ROS2_V4.git"
DOBOT_BRANCH="jazzy"
DOBOT_TESTED="89d47c66a6e0c654dbbe6819f2291132ad0ce979"
ROS2_CONTROL_REPOS_URL="https://raw.githubusercontent.com/ros-controls/ros2_control_ci/master/ros_controls.jazzy.repos"
# CMake's FindPython3 takes the first python3.X on PATH (uv, conda, gurobi ...); ROS Jazzy needs this one.
PY_PIN="-DPython3_EXECUTABLE=/usr/bin/python3"

usage() {
  cat <<EOF
Usage: $0 [options]

  --ws DIR            main workspace (default: ${WS})
  --control-ws DIR    ros2_control source workspace (default: ${CONTROL_WS})
  --robots LIST       comma-separated: fairino,aubo,dobot (default: ${ROBOTS})
  --latest            use the branch heads instead of the commits tested in HISTORY.md
  --skip-apt          do not install system packages or run 'sudo rosdep init'
  --skip-build        clone and install dependencies only
  --jobs N            parallel build jobs (default: ${JOBS})
  -h, --help          show this help
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --ws) WS="$2"; shift 2 ;;
    --control-ws) CONTROL_WS="$2"; shift 2 ;;
    --robots) ROBOTS="$2"; shift 2 ;;
    --latest) LATEST=true; shift ;;
    --skip-apt) SKIP_APT=true; shift ;;
    --skip-build) SKIP_BUILD=true; shift ;;
    --jobs) JOBS="$2"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage; exit 2 ;;
  esac
done

WS="$(realpath -m "${WS}")"
CONTROL_WS="$(realpath -m "${CONTROL_WS}")"
want() { [[ ",${ROBOTS}," == *",$1,"* ]]; }
step() { printf '\n\033[1;34m==> %s\033[0m\n' "$*"; }
info() { printf '    %s\n' "$*"; }
warn() { printf '\033[1;33mWARNING:\033[0m %s\n' "$*" >&2; }
die() { printf '\033[1;31mERROR:\033[0m %s\n' "$*" >&2; exit 1; }
if [[ ${EUID} -eq 0 ]]; then SUDO=""; else SUDO="sudo"; fi
# ROS setup files read unset variables; source them with nounset off.
ros_source() { set +u; # shellcheck disable=SC1090
  source "$1"; set -u; }

for r in ${ROBOTS//,/ }; do
  case "$r" in fairino|aubo|dobot) ;; *) die "unknown robot '$r' in --robots" ;; esac
done

# ----------------------------------------------------------------------------------------------
step "Checking the system"
. /etc/os-release
[[ "${VERSION_CODENAME:-}" == "noble" ]] || die "Ubuntu 24.04 (noble) is required for ROS 2 Jazzy; found ${PRETTY_NAME:-unknown}"
ARCH="$(uname -m)"
info "${PRETTY_NAME}, ${ARCH}, workspace ${WS}, ros2_control ${CONTROL_WS}, robots ${ROBOTS}"
if want fairino && [[ "${ARCH}" != "x86_64" ]]; then
  warn "Fairino's libfairino is x86-64 only: the FR3/FR5 MoveIt configs will be built (mock hardware), the real-robot plugin will not."
fi

# ----------------------------------------------------------------------------------------------
if ! ${SKIP_APT}; then
  step "Installing ROS 2 Jazzy, MoveIt 2 and build tools (apt)"
  export DEBIAN_FRONTEND=noninteractive
  if [[ ! -f /opt/ros/jazzy/setup.bash ]]; then
    # Official instructions: https://docs.ros.org/en/jazzy/Installation/Ubuntu-Install-Debs.html
    ${SUDO} apt-get update
    ${SUDO} apt-get install -y software-properties-common curl ca-certificates locales
    ${SUDO} add-apt-repository -y universe
    ${SUDO} locale-gen en_US.UTF-8 >/dev/null
    ver="$(curl -fsSL https://api.github.com/repos/ros-infrastructure/ros-apt-source/releases/latest \
           | grep -F '"tag_name"' | awk -F'"' '{print $4}')"
    [[ -n "${ver}" ]] || die "could not look up the ros-apt-source release"
    tmp_deb="$(mktemp --suffix=.deb)"
    curl -fsSL -o "${tmp_deb}" \
      "https://github.com/ros-infrastructure/ros-apt-source/releases/download/${ver}/ros2-apt-source_${ver}.${VERSION_CODENAME}_all.deb"
    ${SUDO} dpkg -i "${tmp_deb}"
    rm -f "${tmp_deb}"
  fi
  ${SUDO} apt-get update
  ${SUDO} apt-get install -y \
    ros-jazzy-desktop ros-jazzy-moveit \
    python3-colcon-common-extensions python3-vcstool python3-rosdep \
    git curl build-essential
  if [[ ! -f /etc/ros/rosdep/sources.list.d/20-default.list ]]; then
    ${SUDO} rosdep init
  fi
else
  step "Skipping apt (--skip-apt)"
  [[ -f /opt/ros/jazzy/setup.bash ]] || die "/opt/ros/jazzy is missing; run without --skip-apt"
  for t in colcon vcs rosdep git curl; do command -v "$t" >/dev/null || die "'$t' is not installed"; done
fi
rosdep update --rosdistro jazzy >/dev/null
ros_source /opt/ros/jazzy/setup.bash

# rosdep install, or a check only with --skip-apt (rosdep install needs sudo for apt).
rosdep_deps() {
  local skip="$1"; shift
  if ${SKIP_APT}; then
    rosdep check --from-paths "$@" --ignore-src --rosdistro jazzy --skip-keys="${skip}" \
      || warn "missing system dependencies above; install them or run without --skip-apt"
  else
    rosdep install --from-paths "$@" --ignore-src -r -y --rosdistro jazzy --skip-keys="${skip}"
  fi
}

# ----------------------------------------------------------------------------------------------
step "Pinning the Python used by colcon/CMake (~/.colcon/defaults.yaml)"
mkdir -p "${HOME}/.colcon"
if [[ ! -f "${HOME}/.colcon/defaults.yaml" ]]; then
  cat > "${HOME}/.colcon/defaults.yaml" <<'EOF'
# Pin the Python that CMake/ament use to the system Python that ROS 2 Jazzy is built for.
# Without this, CMake's FindPython3 takes the first versioned python3.X found on PATH
# (e.g. one from uv, conda or gurobi) and the build fails in ament.
# Note: an explicit --cmake-args on the command line replaces this list; add the
# -DPython3_EXECUTABLE line there too in that case.
build:
  cmake-args:
    - -DPython3_EXECUTABLE=/usr/bin/python3
EOF
  info "created"
elif grep -q 'Python3_EXECUTABLE' "${HOME}/.colcon/defaults.yaml"; then
  info "already set"
else
  warn "~/.colcon/defaults.yaml exists without -DPython3_EXECUTABLE; the builds below pass it explicitly"
fi

# ----------------------------------------------------------------------------------------------
step "ros2_control from source (${CONTROL_WS})"
mkdir -p "${CONTROL_WS}/src"
if ${LATEST}; then
  repos="${CONTROL_WS}/ros_controls.jazzy.repos"
  curl -fsSL -o "${repos}" "${ROS2_CONTROL_REPOS_URL}"
else
  # The upstream file (same repositories and branches) pinned to the commits that were tested.
  repos="${CONTROL_WS}/ros_controls.jazzy.tested.repos"
  cat > "${repos}" <<'EOF'
repositories:
  ros-controls/control_msgs:
    type: git
    url: https://github.com/ros-controls/control_msgs.git
    version: d0cf4dc1729aa7000c0c0a4957838f158b024806
  ros-controls/control_toolbox:
    type: git
    url: https://github.com/ros-controls/control_toolbox.git
    version: b919e2d0ec9ff5c97b0811fe106d9c1e04e1f016
  ros-controls/gz_ros2_control:
    type: git
    url: https://github.com/ros-controls/gz_ros2_control.git
    version: b005b2e183a9c29d74d6d9caabea314864a422f3
  ros-controls/kinematics_interface:
    type: git
    url: https://github.com/ros-controls/kinematics_interface.git
    version: 09ba1f37399d1a69fa94ac6b0f9cea6ed269f0ea
  ros-controls/realtime_tools:
    type: git
    url: https://github.com/ros-controls/realtime_tools.git
    version: e15ef176ec99080a4def11c34f36f7e471680a2e
  ros-controls/ros2_control:
    type: git
    url: https://github.com/ros-controls/ros2_control.git
    version: 11ad43d5a9e75b358807ea82e2cc55214f758153
  ros-controls/ros2_control_demos:
    type: git
    url: https://github.com/ros-controls/ros2_control_demos.git
    version: a4089b736c756065703333389818d1dba20c555e
  ros-controls/ros2_controllers:
    type: git
    url: https://github.com/ros-controls/ros2_controllers.git
    version: bf44820dcca609507a1e29c1af02b31e03f8c39a
  ros-controls/ros2_control_cmake:
    type: git
    url: https://github.com/ros-controls/ros2_control_cmake.git
    version: 57bc9bcb33f11aa151c30a43a3db2e15317ffd0a
  ros-controls/topic_based_hardware_interfaces:
    type: git
    url: https://github.com/ros-controls/topic_based_hardware_interfaces.git
    version: 5809b66ba4fb7bab56909118cb9036a66ebdae94
  ros-controls/mujoco_ros2_control:
    type: git
    url: https://github.com/ros-controls/mujoco_ros2_control.git
    version: dc31cc9ee6c870324e565a7ef14ee28bd9ea7252
EOF
fi
vcs import --input "${repos}" "${CONTROL_WS}/src"
rosdep_deps "" "${CONTROL_WS}/src"
if ! ${SKIP_BUILD}; then
  # Source again: packages rosdep just installed (e.g. the Gazebo vendor packages) add
  # environment hooks (CMAKE_PREFIX_PATH ...) that the earlier source did not load.
  ros_source /opt/ros/jazzy/setup.bash
  (cd "${CONTROL_WS}" && colcon build --symlink-install --parallel-workers "${JOBS}" --cmake-args "${PY_PIN}")
fi

# ----------------------------------------------------------------------------------------------
step "Robot repositories (${WS}/src)"
mkdir -p "${WS}/src"

# clone_repo DIR URL BRANCH TESTED_COMMIT: new clones only; existing ones are never changed.
clone_repo() {
  local dir="$1" url="$2" branch="$3" tested="$4"
  if [[ -d "${dir}/.git" ]]; then
    info "$(basename "${dir}"): exists, left as is (branch $(git -C "${dir}" branch --show-current), $(git -C "${dir}" rev-parse --short HEAD))"
    local cur; cur="$(git -C "${dir}" branch --show-current)"
    [[ "${cur}" == "${branch}" ]] || warn "$(basename "${dir}") is on '${cur}', expected '${branch}'"
    return
  fi
  git clone --branch "${branch}" "${url}" "${dir}"
  if [[ -n "${tested}" ]] && ! ${LATEST}; then
    git -C "${dir}" reset -q --hard "${tested}"
    info "$(basename "${dir}"): pinned to tested commit ${tested:0:7} on branch ${branch}"
  fi
}

if want fairino; then
  clone_repo "${WS}/src/frcobot_ros2" "${FRCOBOT_URL}" "${FRCOBOT_BRANCH}" ""
fi
if want aubo; then
  clone_repo "${WS}/src/aubo_ros2_driver" "${AUBO_URL}" "${AUBO_BRANCH}" "${AUBO_TESTED}"
  # The robot models are a git submodule (RoboJobs aubo_description fork, branch
  # fix/i3_10-meshes). It already removes the 6 broken mesh links, so
  # prepare_description.py has nothing left to do.
  git -C "${WS}/src/aubo_ros2_driver" submodule update --init --recursive
  python3 "${WS}/src/aubo_ros2_driver/scripts/prepare_description.py"
fi
if want dobot; then
  clone_repo "${WS}/src/DOBOT_6Axis_ROS2_V4" "${DOBOT_URL}" "${DOBOT_BRANCH}" "${DOBOT_TESTED}"
fi

# ----------------------------------------------------------------------------------------------
step "System dependencies of the robot packages (rosdep)"
ros_source "${CONTROL_WS}/install/setup.bash" 2>/dev/null || true
if want fairino; then
  F="${WS}/src/frcobot_ros2"
  paths=("${F}/fairino_msgs" "${F}/fairino_description" "${F}/fairino3_v6_moveit2_config" "${F}/fairino5_v6_moveit2_config")
  [[ "${ARCH}" == "x86_64" ]] && paths+=("${F}/fairino_hardware_v3_9_4")
  # warehouse_ros_mongo has no Jazzy release; the MoveIt demos do not use it.
  rosdep_deps "warehouse_ros_mongo" "${paths[@]}"
fi
if want aubo; then
  # aubo_gazebo needs Gazebo Classic (not in Jazzy); docker.io is only for AUBO's own tests.
  rosdep_deps "gazebo_ros gazebo_ros2_control docker.io" "${WS}/src/aubo_ros2_driver"
fi
if want dobot; then
  rosdep_deps "" "${WS}/src/DOBOT_6Axis_ROS2_V4"
fi

# ----------------------------------------------------------------------------------------------
if want aubo && [[ ! -f "${WS}/aubo_sim.launch.py" ]]; then
  step "Writing ${WS}/aubo_sim.launch.py (AUBO driver + MoveIt in one command)"
  cat > "${WS}/aubo_sim.launch.py" <<'EOF'
"""Start the AUBO driver and MoveIt (with RViz) from one command.

Wraps the two launch files shipped in AUBO's aubo_ros2_driver repository (jazzy branch)
without changing them. Arguments: aubo_type (default aubo_i3), use_fake_hardware (default
true), robot_ip (only used when use_fake_hardware is false), rviz (default true),
update_rate (Hz, empty = driver default) and read_only (default false; real robot only:
publish joint states, never move). Each defaults from the matching AUBO_* environment
variable. Only MoveIt opens RViz. MoveIt starts after a delay so the driver's controllers
are up first.
"""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, TimerAction
from launch.substitutions import EnvironmentVariable, LaunchConfiguration, PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    aubo_type = LaunchConfiguration("aubo_type")
    driver = IncludeLaunchDescription(
        PathJoinSubstitution([FindPackageShare("aubo_ros2_driver"), "launch", "aubo_control.launch.py"]),
        launch_arguments={
            "aubo_type": aubo_type,
            "use_fake_hardware": LaunchConfiguration("use_fake_hardware"),
            "robot_ip": LaunchConfiguration("robot_ip"),
            "update_rate": LaunchConfiguration("update_rate"),
            "read_only": LaunchConfiguration("read_only"),
            "launch_rviz": "false",
        }.items(),
    )
    moveit = IncludeLaunchDescription(
        PathJoinSubstitution([FindPackageShare("aubo_moveit_config"), "launch", "aubo_moveit.launch.py"]),
        launch_arguments={"aubo_type": aubo_type, "launch_rviz": LaunchConfiguration("rviz")}.items(),
    )
    return LaunchDescription([
        DeclareLaunchArgument("aubo_type", default_value=EnvironmentVariable("AUBO_TYPE", default_value="aubo_i3")),
        DeclareLaunchArgument("use_fake_hardware",
                              default_value=EnvironmentVariable("AUBO_USE_FAKE_HARDWARE", default_value="true")),
        DeclareLaunchArgument("robot_ip", default_value=EnvironmentVariable("AUBO_ROBOT_IP", default_value="127.0.0.1")),
        DeclareLaunchArgument("update_rate", default_value=EnvironmentVariable("AUBO_UPDATE_RATE", default_value="")),
        DeclareLaunchArgument("read_only", default_value=EnvironmentVariable("AUBO_READ_ONLY", default_value="false")),
        # Named "rviz", not "launch_rviz": arguments given to an included launch file stay set
        # afterwards, so the driver's launch_rviz=false would otherwise switch off MoveIt's RViz.
        DeclareLaunchArgument("rviz", default_value="true"),
        driver,
        TimerAction(period=8.0, actions=[moveit]),
    ])
EOF
fi

# ----------------------------------------------------------------------------------------------
if ! ${SKIP_BUILD}; then
  ros_source "${CONTROL_WS}/install/setup.bash"
  cd "${WS}"
  if want fairino; then
    step "Building the Fairino packages"
    if [[ "${ARCH}" == "x86_64" ]]; then
      targets=(fairino_hardware_v3_9_4 fairino5_v6_moveit2_config fairino3_v6_moveit2_config)
    else
      targets=(fairino5_v6_moveit2_config fairino3_v6_moveit2_config)
    fi
    colcon build --symlink-install --base-paths src/frcobot_ros2 --parallel-workers "${JOBS}" \
      --packages-up-to "${targets[@]}" --cmake-args "${PY_PIN}"
  fi
  if want aubo; then
    step "Building the AUBO packages (downloads AUBO's C++ SDK from download.aubo-robotics.cn)"
    colcon build --base-paths src/aubo_ros2_driver --packages-skip aubo_gazebo --parallel-workers "${JOBS}" \
      --cmake-args -DCMAKE_BUILD_TYPE=Release "${PY_PIN}"
  fi
  if want dobot; then
    step "Building the Dobot packages"
    colcon build --symlink-install --base-paths src/DOBOT_6Axis_ROS2_V4 --parallel-workers "${JOBS}" \
      --cmake-args "${PY_PIN}"
  fi
fi

# ----------------------------------------------------------------------------------------------
step "Done"
cat <<EOF
In every new terminal:
    source ${WS}/install/setup.bash
    export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST

Simulated robots (MoveIt + RViz; see SETUP.md for real robots):
EOF
want fairino && cat <<EOF
    FAIRINO_USE_FAKE_HARDWARE=true ros2 launch fairino5_v6_moveit2_config demo.launch.py   # FR5
    ros2 launch fairino3_v6_moveit2_config demo.launch.py                                  # FR3
EOF
want aubo && cat <<EOF
    AUBO_TYPE=aubo_i3 AUBO_USE_FAKE_HARDWARE=true ros2 launch ${WS}/aubo_sim.launch.py        # AUBO i3
EOF
want dobot && cat <<EOF
    DOBOT_TYPE=nova2 ros2 launch dobot_moveit moveit_demo_ros2control.launch.py             # Dobot Nova2
EOF
echo "Run one robot at a time, or give each a different ROS_DOMAIN_ID."

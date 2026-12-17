#!/usr/bin/env bash
# Bring up ros2_control_node with FairinoHardwareInterface against CONTROLLER_IP,
# spawn the broadcaster and trajectory controller, then wait for Ctrl+C / SIGTERM.
#   run_plugin_test.sh <controller_ip> <logdir>
set -u
IP=${1:?controller ip}; LOG=${2:?log dir}; mkdir -p "$LOG"
HERE=$(cd "$(dirname "$0")" && pwd)
sed "s/CONTROLLER_IP/$IP/" "$HERE/test_robot.urdf.in" > "$LOG/robot.urdf"
ros2 run robot_state_publisher robot_state_publisher --ros-args \
  -p robot_description:="$(cat "$LOG/robot.urdf")" > "$LOG/rsp.log" 2>&1 &
RSP=$!
ros2 run controller_manager ros2_control_node --ros-args --params-file "$HERE/controllers.yaml" \
  > "$LOG/cm.log" 2>&1 &
CM=$!
sleep 4
ros2 run controller_manager spawner joint_state_broadcaster arm_controller --param-file "$HERE/controllers.yaml" \
  --controller-manager-timeout 30 > "$LOG/spawner.log" 2>&1
echo "spawner exit $?"
cleanup() { kill -INT $CM 2>/dev/null; wait $CM; echo "ros2_control_node exit $?"; kill $RSP 2>/dev/null; wait $RSP 2>/dev/null; }
trap 'cleanup; exit' INT TERM
wait $CM
echo "ros2_control_node exit $? (on its own)"
kill $RSP 2>/dev/null

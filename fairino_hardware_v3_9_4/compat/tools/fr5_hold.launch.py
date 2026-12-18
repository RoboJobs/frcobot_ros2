"""ros2_control with the Fairino plugin for the FR5, no MoveIt.

Starts robot_state_publisher, ros2_control_node and the spawners for
joint_state_broadcaster and fairino5_controller. On activation the plugin reads
the current joints, calls ServoMoveStart and then streams ServoJ to that same
position at 100 Hz, so the arm holds still until a trajectory goal arrives.

  ros2 launch <this file> controller_ip:=192.168.58.2
  ros2 launch <this file> use_fake_hardware:=true      # no robot at all

Stop with Ctrl-C: the plugin calls ServoMoveEnd, StopMotion and CloseRPC.
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
import xacro


def _nodes(context):
    cfg = get_package_share_directory("fairino5_v6_moveit2_config")
    urdf = xacro.process_file(
        os.path.join(cfg, "config", "fairino5_v6_robot.urdf.xacro"),
        mappings={
            "use_fake_hardware": LaunchConfiguration("use_fake_hardware").perform(context),
            "controller_ip": LaunchConfiguration("controller_ip").perform(context),
            "fairino_plugin": "fairino_hardware_v3_9_4/FairinoHardwareInterface",
        },
    ).toxml()
    controllers = os.path.join(cfg, "config", "ros2_controllers.yaml")
    return [
        Node(package="robot_state_publisher", executable="robot_state_publisher",
             parameters=[{"robot_description": urdf}], output="screen"),
        Node(package="controller_manager", executable="ros2_control_node",
             parameters=[controllers], output="screen"),
        Node(package="controller_manager", executable="spawner",
             arguments=["joint_state_broadcaster", "fairino5_controller",
                        "--param-file", controllers],
             output="screen"),
    ]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("controller_ip", default_value="192.168.58.2"),
        DeclareLaunchArgument("use_fake_hardware", default_value="false"),
        OpaqueFunction(function=_nodes),
    ])

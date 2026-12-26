import os
from moveit_configs_utils import MoveItConfigsBuilder
from moveit_configs_utils.launches import generate_static_virtual_joint_tfs_launch


def generate_launch_description():
    moveit_config = (
        MoveItConfigsBuilder("fairino5_v6_robot", package_name="fairino5_v6_moveit2_config")
        # Real controller: FAIRINO_USE_FAKE_HARDWARE=false [FAIRINO_ROBOT_IP=...] [FAIRINO_PLUGIN=...]
        .robot_description(mappings={
            "use_fake_hardware": os.environ.get("FAIRINO_USE_FAKE_HARDWARE", "true"),
            "controller_ip": os.environ.get("FAIRINO_ROBOT_IP", "192.168.58.2"),
            "fairino_plugin": os.environ.get("FAIRINO_PLUGIN",
                                             "fairino_hardware_v3_9_4/FairinoHardwareInterface"),
        })
        .to_moveit_configs()
    )
    return generate_static_virtual_joint_tfs_launch(moveit_config)

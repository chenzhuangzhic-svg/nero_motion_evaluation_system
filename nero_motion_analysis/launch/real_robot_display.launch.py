import os

from launch import LaunchDescription
from launch.substitutions import Command
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    nero_description_dir = get_package_share_directory('nero_description')

    xacro_path = os.path.join(
        nero_description_dir,
        'urdf',
        'nero_with_gripper_description.xacro'
    )

    rviz_config_path = os.path.join(
        nero_description_dir,
        'rviz',
        'nero_display.rviz'
    )

    robot_description = ParameterValue(
        Command(['xacro ', xacro_path]),
        value_type=str
    )

    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        output='screen',
        parameters=[
            {
                'robot_description': robot_description
            }
        ]
    )

    real_joint_state_publisher = Node(
        package='nero_motion_analysis',
        executable='nero_real_joint_state_publisher',
        name='nero_real_joint_state_publisher',
        output='screen',
        parameters=[
            {
                'can_interface': 'can0',
                'publish_rate': 50.0
            }
        ]
    )

    rviz = Node(
        package='rviz2',
        executable='rviz2',
        arguments=['-d', rviz_config_path],
        output='screen'
    )

    return LaunchDescription([
        robot_state_publisher,
        real_joint_state_publisher,
        rviz
    ])

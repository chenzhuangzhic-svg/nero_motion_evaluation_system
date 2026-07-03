import os

from launch import LaunchDescription
from launch.substitutions import Command
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    nero_description_dir = get_package_share_directory('nero_description')
    nero_motion_analysis_dir = get_package_share_directory('nero_motion_analysis')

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

    record_config_path = os.path.join(
        nero_motion_analysis_dir,
        'config',
        'record_config.yaml'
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

    motion_recorder = Node(
        package='nero_motion_analysis',
        executable='motion_recorder',
        name='motion_recorder',
        output='screen',
        parameters=[
            record_config_path,
            {
                'data_source': 'real_robot',
                'test_name': 'nero_real_robot_motion',
                'test_type': 'real_robot_static_record',
                'base_frame': 'base_link',
                'ee_frame': 'gripper_base',
                'sample_period': 0.05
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
        motion_recorder,
        rviz
    ])

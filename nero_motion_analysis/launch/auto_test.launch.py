import os

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import Command, LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    nero_description_dir = get_package_share_directory('nero_description')
    nero_motion_analysis_dir = get_package_share_directory('nero_motion_analysis')

    motion_type = LaunchConfiguration('motion_type')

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

    auto_motion_config_path = os.path.join(
        nero_motion_analysis_dir,
        'config',
        'auto_motion_config.yaml'
    )

    robot_description = ParameterValue(
        Command(['xacro ', xacro_path]),
        value_type=str
    )

    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{'robot_description': robot_description}],
        output='screen'
    )

    auto_joint_motion_player = Node(
        package='nero_motion_analysis',
        executable='auto_joint_motion_player',
        name='auto_joint_motion_player',
        output='screen',
        parameters=[
            auto_motion_config_path,
            {
                'motion_type': ParameterValue(motion_type, value_type=str)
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
                'test_name': 'nero_auto_motion',
                'test_type': ParameterValue(motion_type, value_type=str),
                'data_source': 'simulation',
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
        DeclareLaunchArgument(
            'motion_type',
            default_value='standard',
            description='Auto motion type: standard, workspace, speed, posture'
        ),
        robot_state_publisher,
        auto_joint_motion_player,
        motion_recorder,
        rviz
    ])

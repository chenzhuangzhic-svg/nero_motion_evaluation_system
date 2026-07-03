from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    motion_recorder_node = Node(
        package='nero_motion_analysis',
        executable='motion_recorder',
        name='motion_recorder',
        output='screen',
        parameters=[
            {
                'data_source': 'real_robot',
                'test_name': 'nero_real_robot_motion',
                'test_type': 'real_robot_motion',
                'base_frame': 'base_link',
                'ee_frame': 'gripper_base',
                'sample_period': 0.05,
            }
        ]
    )

    return LaunchDescription([
        motion_recorder_node
    ])

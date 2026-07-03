import os

from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource

from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    nero_description_dir = get_package_share_directory('nero_description')
    nero_motion_analysis_dir = get_package_share_directory('nero_motion_analysis')

    display_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                nero_description_dir,
                'launch',
                'display.launch.py'
            )
        )
    )

    record_config = os.path.join(
        nero_motion_analysis_dir,
        'config',
        'record_config.yaml'
    )

    motion_recorder = Node(
        package='nero_motion_analysis',
        executable='motion_recorder',
        name='motion_recorder',
        output='screen',
        parameters=[record_config]
    )

    return LaunchDescription([
        display_launch,
        motion_recorder
    ])

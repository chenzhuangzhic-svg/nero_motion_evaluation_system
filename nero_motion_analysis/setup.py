import os
from glob import glob

from setuptools import find_packages, setup

package_name = 'nero_motion_analysis'

setup(
    name=package_name,
    version='0.0.1',
    packages=find_packages(exclude=['test']),
    data_files=[
        (
            'share/ament_index/resource_index/packages',
            ['resource/' + package_name]
        ),
        (
            'share/' + package_name,
            ['package.xml']
        ),
        (
            os.path.join('share', package_name, 'launch'),
            glob(os.path.join('launch', '*.launch.py'))
        ),
        (
            os.path.join('share', package_name, 'config'),
            glob(os.path.join('config', '*.yaml'))
        ),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='c',
    maintainer_email='c@example.com',
    description='NERO robot motion data recording and analysis package',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'motion_recorder = nero_motion_analysis.motion_recorder:main',
            'auto_joint_motion_player = nero_motion_analysis.auto_joint_motion_player:main',
            'generate_motion_report = nero_motion_analysis.generate_motion_report:main',
            'generate_html_report = nero_motion_analysis.generate_html_report:main',
            'generate_experiment_index = nero_motion_analysis.generate_experiment_index:main',
            'generate_experiment_comparison = nero_motion_analysis.generate_experiment_comparison:main',
            'system_check = nero_motion_analysis.system_check:main',
            'nero_real_joint_state_publisher = nero_motion_analysis.nero_real_joint_state_publisher:main',
            'nero_monitor_panel = nero_motion_analysis.nero_monitor_panel:main',
        ],
    },
)

#!/usr/bin/env python3
import csv
import json
import os
import time
from datetime import datetime

import rclpy
from rclpy.node import Node
from rclpy.duration import Duration
from rclpy.time import Time

from sensor_msgs.msg import JointState

import tf2_ros


class MotionRecorder(Node):
    def __init__(self):
        super().__init__('motion_recorder')

        self.declare_parameter('base_frame', 'base_link')
        self.declare_parameter('ee_frame', 'gripper_base')
        self.declare_parameter('data_source', 'simulation')
        self.declare_parameter('test_name', 'nero_motion_test')
        self.declare_parameter('test_type', 'standard')
        self.declare_parameter(
            'output_dir',
            os.path.expanduser('~/ros2_ws/src/nero_motion_analysis/data')
        )
        self.declare_parameter('sample_period', 0.1)
        self.declare_parameter(
            'joint_names',
            ['joint1', 'joint2', 'joint3', 'joint4', 'joint5', 'joint6', 'joint7']
        )

        self.base_frame = self.get_parameter('base_frame').value
        self.ee_frame = self.get_parameter('ee_frame').value
        self.data_source = self.get_parameter('data_source').value
        self.test_name = self.get_parameter('test_name').value
        self.test_type = self.get_parameter('test_type').value
        self.output_dir = self.get_parameter('output_dir').value
        self.sample_period = float(self.get_parameter('sample_period').value)
        self.joint_names = list(self.get_parameter('joint_names').value)

        os.makedirs(self.output_dir, exist_ok=True)

        time_str = datetime.now().strftime('%Y%m%d_%H%M%S')

        safe_test_name = str(self.test_name).replace(' ', '_')
        safe_test_type = str(self.test_type).replace(' ', '_')
        safe_source = str(self.data_source).replace(' ', '_')

        file_prefix = f'{safe_test_name}_{safe_test_type}_{safe_source}_{time_str}'

        self.csv_path = os.path.join(self.output_dir, file_prefix + '.csv')
        self.metadata_path = os.path.join(self.output_dir, file_prefix + '_metadata.json')

        self.latest_joint_positions = {
            name: 0.0 for name in self.joint_names
        }

        self.start_time = time.time()
        self.last_tf_warn_time = 0.0

        self.tf_buffer = tf2_ros.Buffer()
        self.tf_listener = tf2_ros.TransformListener(self.tf_buffer, self)

        self.joint_sub = self.create_subscription(
            JointState,
            '/joint_states',
            self.joint_state_callback,
            10
        )

        self.csv_file = open(self.csv_path, 'w', newline='')
        self.csv_writer = csv.writer(self.csv_file)

        header = (
            ['time_sec']
            + self.joint_names
            + ['x', 'y', 'z', 'qx', 'qy', 'qz', 'qw']
        )
        self.csv_writer.writerow(header)
        self.csv_file.flush()

        self.write_metadata()

        self.timer = self.create_timer(self.sample_period, self.record_once)

        self.get_logger().info('Motion recorder started.')
        self.get_logger().info(f'Data source: {self.data_source}')
        self.get_logger().info(f'Test name: {self.test_name}')
        self.get_logger().info(f'Test type: {self.test_type}')
        self.get_logger().info(f'Base frame: {self.base_frame}')
        self.get_logger().info(f'End-effector frame: {self.ee_frame}')
        self.get_logger().info(f'CSV file: {self.csv_path}')
        self.get_logger().info(f'Metadata file: {self.metadata_path}')

    def write_metadata(self):
        metadata = {
            'test_name': self.test_name,
            'test_type': self.test_type,
            'data_source': self.data_source,
            'base_frame': self.base_frame,
            'ee_frame': self.ee_frame,
            'sample_period': self.sample_period,
            'joint_names': self.joint_names,
            'csv_file': self.csv_path,
            'created_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        }

        with open(self.metadata_path, 'w') as f:
            json.dump(metadata, f, indent=4)

    def joint_state_callback(self, msg):
        for name, position in zip(msg.name, msg.position):
            if name in self.latest_joint_positions:
                self.latest_joint_positions[name] = position

    def record_once(self):
        try:
            transform = self.tf_buffer.lookup_transform(
                self.base_frame,
                self.ee_frame,
                Time(),
                timeout=Duration(seconds=0.02)
            )
        except Exception as e:
            now = time.time()
            if now - self.last_tf_warn_time > 2.0:
                self.get_logger().warn(f'Waiting for TF: {e}')
                self.last_tf_warn_time = now
            return

        t = time.time() - self.start_time

        trans = transform.transform.translation
        rot = transform.transform.rotation

        row = [t]

        for name in self.joint_names:
            row.append(self.latest_joint_positions.get(name, 0.0))

        row.extend([
            trans.x,
            trans.y,
            trans.z,
            rot.x,
            rot.y,
            rot.z,
            rot.w,
        ])

        self.csv_writer.writerow(row)
        self.csv_file.flush()

    def destroy_node(self):
        try:
            if hasattr(self, 'csv_file') and not self.csv_file.closed:
                self.csv_file.close()
        except Exception:
            pass

        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = MotionRecorder()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()

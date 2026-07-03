import math

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState


class AutoJointMotionPlayer(Node):
    def __init__(self):
        super().__init__('auto_joint_motion_player')
        
        self.declare_parameter('motion_type', 'standard')
        
        self.declare_parameter(
            'joint_names',
            ['joint1', 'joint2', 'joint3', 'joint4', 'joint5', 'joint6', 'joint7']
        )
        self.declare_parameter(
            'amplitudes',
            [0.6, 0.5, 0.5, 0.4, 0.4, 0.35, 0.3]
        )
        self.declare_parameter(
            'frequencies',
            [0.06, 0.05, 0.04, 0.07, 0.05, 0.06, 0.04]
        )
        self.declare_parameter(
            'phase_offsets',
            [0.0, 0.8, 1.6, 2.4, 3.2, 4.0, 4.8]
        )
        self.declare_parameter(
            'offsets',
            [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
        )
        self.declare_parameter('publish_period', 0.05)
        self.declare_parameter('duration_sec', 40.0)

        self.motion_type = self.get_parameter('motion_type').value
        self.joint_names = list(self.get_parameter('joint_names').value)
        self.amplitudes = list(self.get_parameter('amplitudes').value)
        self.frequencies = list(self.get_parameter('frequencies').value)
        self.phase_offsets = list(self.get_parameter('phase_offsets').value)
        self.offsets = list(self.get_parameter('offsets').value)
        self.publish_period = float(self.get_parameter('publish_period').value)
        self.duration_sec = float(self.get_parameter('duration_sec').value)
        self.apply_motion_type()

        self.publisher = self.create_publisher(JointState, '/joint_states', 10)

        self.start_time = self.get_clock().now()
        self.motion_finished = False

        self.timer = self.create_timer(self.publish_period, self.publish_joint_state)

        self.get_logger().info('Auto joint motion player started.')
        self.get_logger().info(f'Motion type: {self.motion_type}')        
        self.get_logger().info(f'Duration: {self.duration_sec} s')
        self.get_logger().info(f'Publish period: {self.publish_period} s')
        self.get_logger().info(f'Joint names: {self.joint_names}')

    def apply_motion_type(self):
        """
        根据测试类型设置不同的自动关节运动方案。
        standard：综合测试
        workspace：较大幅度，主要用于工作空间采样
        speed：较高频率，主要用于速度分析
        posture：末端姿态变化更明显，主要用于角速度分析
        """
        if self.motion_type == 'workspace':
            self.amplitudes = [0.8, 0.7, 0.7, 0.6, 0.5, 0.45, 0.4]
            self.frequencies = [0.035, 0.03, 0.028, 0.032, 0.03, 0.025, 0.022]
            self.get_logger().info('Motion type: workspace test')

        elif self.motion_type == 'speed':
            self.amplitudes = [0.35, 0.3, 0.3, 0.25, 0.25, 0.2, 0.2]
            self.frequencies = [0.12, 0.1, 0.09, 0.11, 0.1, 0.12, 0.09]
            self.get_logger().info('Motion type: speed test')

        elif self.motion_type == 'posture':
            self.amplitudes = [0.25, 0.25, 0.3, 0.6, 0.6, 0.55, 0.5]
            self.frequencies = [0.04, 0.04, 0.05, 0.08, 0.07, 0.08, 0.07]
            self.get_logger().info('Motion type: posture test')

        else:
            self.get_logger().info('Motion type: standard test')
            
    def publish_joint_state(self):
        now = self.get_clock().now()
        elapsed = (now - self.start_time).nanoseconds / 1e9

        if elapsed > self.duration_sec:
            if not self.motion_finished:
                self.get_logger().info('Auto joint motion finished.')
                self.get_logger().info('You can press Ctrl + C to stop recording.')
                self.motion_finished = True
            return

        msg = JointState()
        msg.header.stamp = now.to_msg()
        msg.name = self.joint_names

        positions = []

        for amp, freq, phase, offset in zip(
            self.amplitudes,
            self.frequencies,
            self.phase_offsets,
            self.offsets
        ):
            position = offset + amp * math.sin(2.0 * math.pi * freq * elapsed + phase)
            positions.append(position)

        msg.position = positions
        msg.velocity = []
        msg.effort = []

        self.publisher.publish(msg)


def main(args=None):
    rclpy.init(args=args)

    node = AutoJointMotionPlayer()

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

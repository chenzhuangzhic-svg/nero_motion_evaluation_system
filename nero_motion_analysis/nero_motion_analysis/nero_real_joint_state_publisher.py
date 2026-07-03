#!/usr/bin/env python3
import math
import socket
import struct
import threading
import time

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState


class NeroRealJointStatePublisher(Node):
    def __init__(self):
        super().__init__('nero_real_joint_state_publisher')

        self.declare_parameter('can_interface', 'can0')
        self.declare_parameter('publish_rate', 50.0)

        self.can_interface = self.get_parameter('can_interface').value
        self.publish_rate = float(self.get_parameter('publish_rate').value)

        self.joint_names = [
            'joint1',
            'joint2',
            'joint3',
            'joint4',
            'joint5',
            'joint6',
            'joint7',
        ]

        self.joint_deg = {
            name: 0.0 for name in self.joint_names
        }

        self.last_can_time = None
        self.running = True

        self.publisher = self.create_publisher(JointState, '/joint_states', 10)

        self.can_thread = threading.Thread(target=self.read_can_loop)
        self.can_thread.daemon = True
        self.can_thread.start()

        timer_period = 1.0 / self.publish_rate
        self.timer = self.create_timer(timer_period, self.publish_joint_states)

        self.get_logger().info('NERO real joint state publisher started.')
        self.get_logger().info(f'CAN interface: {self.can_interface}')
        self.get_logger().info('This node only reads CAN data and publishes /joint_states.')
        self.get_logger().info('It does not send any motion command to the robot.')

    def int32_be(self, data, start):
        return int.from_bytes(data[start:start + 4], byteorder='big', signed=True)

    def parse_can_frame(self, can_id, data):
        if len(data) < 8:
            return

        # 0x2A5: J1, J2, unit 0.001 deg
        if can_id == 0x2A5:
            self.joint_deg['joint1'] = self.int32_be(data, 0) * 0.001
            self.joint_deg['joint2'] = self.int32_be(data, 4) * 0.001

        # 0x2A6: J3, J4, unit 0.001 deg
        elif can_id == 0x2A6:
            self.joint_deg['joint3'] = self.int32_be(data, 0) * 0.001
            self.joint_deg['joint4'] = self.int32_be(data, 4) * 0.001

        # 0x2A7: J5, J6, unit 0.001 deg
        elif can_id == 0x2A7:
            self.joint_deg['joint5'] = self.int32_be(data, 0) * 0.001
            self.joint_deg['joint6'] = self.int32_be(data, 4) * 0.001

        # 0x2A9: J7, unit 0.001 deg
        elif can_id == 0x2A9:
            self.joint_deg['joint7'] = self.int32_be(data, 0) * 0.001

        else:
            return

        self.last_can_time = time.time()

    def read_can_loop(self):
        try:
            can_socket = socket.socket(socket.AF_CAN, socket.SOCK_RAW, socket.CAN_RAW)
            can_socket.bind((self.can_interface,))
        except OSError as e:
            self.get_logger().error(f'Failed to open CAN interface {self.can_interface}: {e}')
            self.get_logger().error('Please check: sudo ip link set can0 up')
            return

        self.get_logger().info(f'CAN socket opened on {self.can_interface}.')

        while self.running and rclpy.ok():
            try:
                frame = can_socket.recv(16)
                can_id, can_dlc, data = struct.unpack("=IB3x8s", frame)
                data = data[:can_dlc]
                self.parse_can_frame(can_id, data)
            except OSError as e:
                self.get_logger().error(f'CAN read error: {e}')
                break
            except Exception as e:
                self.get_logger().warn(f'Unexpected CAN parse error: {e}')

        can_socket.close()

    def publish_joint_states(self):
        msg = JointState()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.name = self.joint_names

        msg.position = [
            math.radians(self.joint_deg[name])
            for name in self.joint_names
        ]

        msg.velocity = []
        msg.effort = []

        self.publisher.publish(msg)

    def destroy_node(self):
        self.running = False
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = NeroRealJointStatePublisher()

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

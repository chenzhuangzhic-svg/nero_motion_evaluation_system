import os
import csv
import json
import time
import math
import argparse
from datetime import datetime

from pyAgxArm import create_agx_arm_config, AgxArmFactory, ArmModel, NeroFW


DATA_DIR = os.path.expanduser('~/ros2_ws/src/nero_motion_analysis/data')


def unwrap_msg(obj):
    if hasattr(obj, 'msg'):
        return obj.msg
    return obj


def to_number_list(obj):
    obj = unwrap_msg(obj)

    if isinstance(obj, (list, tuple)):
        return [float(x) for x in obj]

    if isinstance(obj, dict):
        values = []
        for key in ['x', 'y', 'z', 'rx', 'ry', 'rz', 'j1', 'j2', 'j3', 'j4', 'j5', 'j6', 'j7']:
            if key in obj:
                values.append(float(obj[key]))
        if values:
            return values

    attrs = ['x', 'y', 'z', 'rx', 'ry', 'rz']
    if all(hasattr(obj, a) for a in attrs):
        return [float(getattr(obj, a)) for a in attrs]

    attrs = ['j1', 'j2', 'j3', 'j4', 'j5', 'j6', 'j7']
    if all(hasattr(obj, a) for a in attrs):
        return [float(getattr(obj, a)) for a in attrs]

    raise ValueError(f'无法解析 SDK 返回数据：{obj}')


def normalize_position_to_m(x, y, z):
    """
    SDK 有可能返回 mm，也有可能返回 m。
    如果数值大于 10，基本可以认为是 mm，转成 m。
    """
    max_abs = max(abs(x), abs(y), abs(z))

    if max_abs > 10:
        return x / 1000.0, y / 1000.0, z / 1000.0

    return x, y, z


def normalize_angle_to_rad(rx, ry, rz):
    """
    姿态角可能是 deg，也可能是 rad。
    如果数值大于 2*pi，认为是 deg，转成 rad。
    """
    max_abs = max(abs(rx), abs(ry), abs(rz))

    if max_abs > 2.0 * math.pi:
        return math.radians(rx), math.radians(ry), math.radians(rz)

    return rx, ry, rz


def rpy_to_quaternion(roll, pitch, yaw):
    cr = math.cos(roll * 0.5)
    sr = math.sin(roll * 0.5)
    cp = math.cos(pitch * 0.5)
    sp = math.sin(pitch * 0.5)
    cy = math.cos(yaw * 0.5)
    sy = math.sin(yaw * 0.5)

    qw = cr * cp * cy + sr * sp * sy
    qx = sr * cp * cy - cr * sp * sy
    qy = cr * sp * cy + sr * cp * sy
    qz = cr * cp * sy - sr * sp * cy

    return qx, qy, qz, qw


def read_joint_angles(robot, timeout=5.0):
    start_time = time.monotonic()

    while time.monotonic() - start_time < timeout:
        data = robot.get_joint_angles()

        if data is not None:
            try:
                joints = to_number_list(data)

                if len(joints) >= 7:
                    return joints[:7]
            except Exception:
                pass

        time.sleep(0.05)

    raise TimeoutError('超时：SDK 没有读取到有效关节角。')


def read_flange_pose(robot, timeout=5.0):
    start_time = time.monotonic()

    while time.monotonic() - start_time < timeout:
        data = robot.get_flange_pose()

        if data is not None:
            try:
                pose = to_number_list(data)

                if len(pose) >= 6:
                    x_raw, y_raw, z_raw, rx_raw, ry_raw, rz_raw = pose[:6]

                    x_m, y_m, z_m = normalize_position_to_m(x_raw, y_raw, z_raw)
                    rx_rad, ry_rad, rz_rad = normalize_angle_to_rad(rx_raw, ry_raw, rz_raw)
                    qx, qy, qz, qw = rpy_to_quaternion(rx_rad, ry_rad, rz_rad)

                    return {
                        'x_m': x_m,
                        'y_m': y_m,
                        'z_m': z_m,
                        'rx_raw': rx_raw,
                        'ry_raw': ry_raw,
                        'rz_raw': rz_raw,
                        'qx': qx,
                        'qy': qy,
                        'qz': qz,
                        'qw': qw,
                    }
            except Exception:
                pass

        time.sleep(0.05)

    raise TimeoutError('超时：SDK 没有读取到有效末端位姿。')


def create_output_files(test_name, test_type):
    os.makedirs(DATA_DIR, exist_ok=True)

    time_tag = datetime.now().strftime('%Y%m%d_%H%M%S')
    base_name = f'{test_name}_{test_type}_real_robot_sdk_{time_tag}'

    csv_path = os.path.join(DATA_DIR, base_name + '.csv')
    metadata_path = os.path.join(DATA_DIR, base_name + '_metadata.json')

    return csv_path, metadata_path


def save_metadata(metadata_path, csv_path, sample_period, test_name, test_type):
    metadata = {
        'data_source': 'real_robot_sdk',
        'test_name': test_name,
        'test_type': test_type,
        'base_frame': 'controller_base',
        'ee_frame': 'sdk_flange_pose',
        'sample_period': sample_period,
        'source': 'pyAgxArm SDK get_joint_angles + get_flange_pose',
        'csv_path': csv_path,
        'created_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'note': 'This CSV uses controller/SDK feedback pose instead of URDF TF pose.'
    }

    with open(metadata_path, 'w') as f:
        json.dump(metadata, f, indent=4)


def main():
    parser = argparse.ArgumentParser(description='NERO SDK 真实末端位姿记录器')
    parser.add_argument('--sample-period', type=float, default=0.05, help='采样周期，默认 0.05 s')
    parser.add_argument('--test-name', type=str, default='nero_real_robot_motion', help='实验名称')
    parser.add_argument('--test-type', type=str, default='real_robot_sdk_pose', help='测试类型')
    args = parser.parse_args()

    print('====================================')
    print(' NERO SDK 真实末端位姿记录器')
    print('====================================')
    print('说明：')
    print('1. 本脚本只读取 SDK 反馈，不发送运动命令。')
    print('2. 记录 joint1~joint7 和 SDK 反馈的末端 X/Y/Z/RX/RY/RZ。')
    print('3. 按 Ctrl+C 停止记录。')
    print('')

    cfg = create_agx_arm_config(
        robot=ArmModel.NERO,
        firmeware_version=NeroFW.DEFAULT,
        interface='socketcan',
        channel='can0',
    )

    robot = AgxArmFactory.create_arm(cfg)
    robot.connect()

    print('SDK 连接成功。')
    
    print('等待 SDK 接收完整反馈数据...')

    read_joint_angles(robot, timeout=10.0)
    read_flange_pose(robot, timeout=10.0)

    print('SDK 反馈数据正常，准备开始记录。')

    csv_path, metadata_path = create_output_files(args.test_name, args.test_type)

    header = [
        'time_sec',
        'joint1', 'joint2', 'joint3', 'joint4', 'joint5', 'joint6', 'joint7',
        'x', 'y', 'z',
        'qx', 'qy', 'qz', 'qw',
        'rx_raw', 'ry_raw', 'rz_raw'
    ]

    save_metadata(
        metadata_path=metadata_path,
        csv_path=csv_path,
        sample_period=args.sample_period,
        test_name=args.test_name,
        test_type=args.test_type
    )

    print('CSV 文件：', csv_path)
    print('metadata 文件：', metadata_path)
    print('开始记录...')

    start_time = time.monotonic()
    count = 0

    with open(csv_path, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(header)

        try:
            while True:
                now = time.monotonic()
                time_sec = now - start_time

                joints = read_joint_angles(robot)
                pose = read_flange_pose(robot)

                row = [
                    time_sec,
                    joints[0], joints[1], joints[2], joints[3], joints[4], joints[5], joints[6],
                    pose['x_m'], pose['y_m'], pose['z_m'],
                    pose['rx_raw'], pose['ry_raw'], pose['rz_raw'],
                ]

                writer.writerow(row)
                f.flush()

                count += 1

                if count % 20 == 0:
                    print(
                        f'已记录 {count} 点，'
                        f'X={pose["x_m"]:.6f} m, '
                        f'Y={pose["y_m"]:.6f} m, '
                        f'Z={pose["z_m"]:.6f} m'
                    )

                time.sleep(args.sample_period)

        except KeyboardInterrupt:
            print('')
            print('收到 Ctrl+C，停止记录。')

    print('记录完成。')
    print('采样点数：', count)
    print('CSV 文件：', csv_path)


if __name__ == '__main__':
    main()
    

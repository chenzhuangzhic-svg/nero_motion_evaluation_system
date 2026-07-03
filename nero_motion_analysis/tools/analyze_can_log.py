#!/usr/bin/env python3
import os
import re
import math
from collections import Counter


LOG_PATH = os.path.expanduser(
    '~/ros2_ws/src/nero_motion_analysis/real_can_logs/nero_can_raw_001.log'
)


CONTROL_MODE_MAP = {
    0x00: 'standby',
    0x01: 'CAN command control',
    0x02: 'teaching',
    0x03: 'Ethernet control',
    0x04: 'WiFi control',
    0x05: 'remote control',
    0x06: 'master-slave teaching input',
    0x07: 'offline trajectory',
    0x08: 'TCP control',
}


ARM_STATE_MAP = {
    0x00: 'normal',
    0x01: 'emergency stop',
    0x02: 'no solution',
    0x03: 'singularity',
    0x04: 'target angle over limit',
    0x05: 'joint communication abnormal',
    0x06: 'joint brake not opened',
    0x07: 'collision detected',
    0x08: 'teaching overspeed',
    0x09: 'joint state abnormal',
    0x0A: 'other abnormal',
    0x0B: 'teaching record',
    0x0C: 'teaching execution',
    0x0D: 'teaching paused',
    0x0E: 'main controller NTC over temperature',
    0x0F: 'braking resistor NTC over temperature',
}


MOVE_MODE_MAP = {
    0x00: 'MOVE P',
    0x01: 'MOVE J',
    0x02: 'MOVE L',
    0x03: 'MOVE C',
    0x04: 'MOVE M',
    0x05: 'MOVE CPV',
}


def int16_be(data, start):
    return int.from_bytes(data[start:start + 2], byteorder='big', signed=True)


def uint16_be(data, start):
    return int.from_bytes(data[start:start + 2], byteorder='big', signed=False)


def int32_be(data, start):
    return int.from_bytes(data[start:start + 4], byteorder='big', signed=True)


def parse_line(line):
    """
    candump -L format:
    (1782976567.297330) can0 257#000000000000068B
    """
    line = line.strip()
    m = re.match(r'\((.*?)\)\s+(\S+)\s+([0-9A-Fa-f]+)#([0-9A-Fa-f]+)', line)
    if not m:
        return None

    timestamp = float(m.group(1))
    channel = m.group(2)
    can_id = int(m.group(3), 16)
    data_hex = m.group(4)

    if len(data_hex) % 2 != 0:
        return None

    data = bytes.fromhex(data_hex)

    return timestamp, channel, can_id, data


def decode_log(log_path):
    id_counter = Counter()

    latest_status = {}
    latest_pose = {}
    latest_joint_deg = {}
    latest_motor = {}

    first_time = None
    last_time = None

    with open(log_path, 'r') as f:
        for line in f:
            parsed = parse_line(line)
            if parsed is None:
                continue

            timestamp, channel, can_id, data = parsed

            if first_time is None:
                first_time = timestamp
            last_time = timestamp

            id_counter[can_id] += 1

            if len(data) < 8:
                continue

            # 0x2A1: 机械臂状态反馈
            if can_id == 0x2A1:
                control_mode = data[0]
                arm_state = data[1]
                move_mode = data[2]
                teach_state = data[3]
                motion_state = data[4]
                traj_index = data[5]
                fault_code = uint16_be(data, 6)

                latest_status = {
                    'control_mode_raw': control_mode,
                    'control_mode': CONTROL_MODE_MAP.get(control_mode, 'unknown'),
                    'arm_state_raw': arm_state,
                    'arm_state': ARM_STATE_MAP.get(arm_state, 'unknown'),
                    'move_mode_raw': move_mode,
                    'move_mode': MOVE_MODE_MAP.get(move_mode, 'unknown'),
                    'teach_state': teach_state,
                    'motion_state': motion_state,
                    'trajectory_index': traj_index,
                    'fault_code': fault_code,
                }

            # 0x2A2: X, Y，单位 0.001 mm
            elif can_id == 0x2A2:
                x_mm = int32_be(data, 0) * 0.001
                y_mm = int32_be(data, 4) * 0.001
                latest_pose['x_mm'] = x_mm
                latest_pose['y_mm'] = y_mm

            # 0x2A3: Z, RX，Z单位0.001 mm，RX单位0.001 deg
            elif can_id == 0x2A3:
                z_mm = int32_be(data, 0) * 0.001
                rx_deg = int32_be(data, 4) * 0.001
                latest_pose['z_mm'] = z_mm
                latest_pose['rx_deg'] = rx_deg

            # 0x2A4: RY, RZ，单位0.001 deg
            elif can_id == 0x2A4:
                ry_deg = int32_be(data, 0) * 0.001
                rz_deg = int32_be(data, 4) * 0.001
                latest_pose['ry_deg'] = ry_deg
                latest_pose['rz_deg'] = rz_deg

            # 0x2A5: J1, J2，单位0.001 deg
            elif can_id == 0x2A5:
                latest_joint_deg['joint1'] = int32_be(data, 0) * 0.001
                latest_joint_deg['joint2'] = int32_be(data, 4) * 0.001

            # 0x2A6: J3, J4，单位0.001 deg
            elif can_id == 0x2A6:
                latest_joint_deg['joint3'] = int32_be(data, 0) * 0.001
                latest_joint_deg['joint4'] = int32_be(data, 4) * 0.001

            # 0x2A7: J5, J6，单位0.001 deg
            elif can_id == 0x2A7:
                latest_joint_deg['joint5'] = int32_be(data, 0) * 0.001
                latest_joint_deg['joint6'] = int32_be(data, 4) * 0.001

            # 0x2A9: J7，单位0.001 deg
            elif can_id == 0x2A9:
                latest_joint_deg['joint7'] = int32_be(data, 0) * 0.001

            # 0x251~0x257: 关节驱动器高速反馈
            # byte0~1: 转速，单位0.001 rad/s
            # byte2~3: 电流，单位0.001 A
            # byte4~7: 位置，单位0.001 rad
            elif 0x251 <= can_id <= 0x257:
                joint_index = can_id - 0x250
                speed_rad_s = int16_be(data, 0) * 0.001
                current_a = uint16_be(data, 2) * 0.001
                position_rad = int32_be(data, 4) * 0.001
                latest_motor[f'joint{joint_index}'] = {
                    'speed_rad_s': speed_rad_s,
                    'current_a': current_a,
                    'position_rad': position_rad,
                    'position_deg': math.degrees(position_rad),
                }

    return {
        'first_time': first_time,
        'last_time': last_time,
        'duration_s': None if first_time is None or last_time is None else last_time - first_time,
        'id_counter': id_counter,
        'latest_status': latest_status,
        'latest_pose': latest_pose,
        'latest_joint_deg': latest_joint_deg,
        'latest_motor': latest_motor,
    }


def main():
    if not os.path.exists(LOG_PATH):
        print(f'Log file not found: {LOG_PATH}')
        return

    result = decode_log(LOG_PATH)

    print('')
    print('========== NERO CAN Log Analysis ==========')
    print(f'Log file: {LOG_PATH}')
    print(f'Duration: {result["duration_s"]:.3f} s')
    print('')

    print('---------- CAN ID Count ----------')
    for can_id, count in sorted(result['id_counter'].items()):
        print(f'0x{can_id:03X}: {count}')

    print('')
    print('---------- Arm Status 0x2A1 ----------')
    if result['latest_status']:
        for key, value in result['latest_status'].items():
            print(f'{key}: {value}')
    else:
        print('No 0x2A1 status message found.')

    print('')
    print('---------- End-effector Pose ----------')
    if result['latest_pose']:
        for key in ['x_mm', 'y_mm', 'z_mm', 'rx_deg', 'ry_deg', 'rz_deg']:
            if key in result['latest_pose']:
                print(f'{key}: {result["latest_pose"][key]:.3f}')
    else:
        print('No pose feedback message found.')

    print('')
    print('---------- Joint Angles from 0x2A5~0x2A9 ----------')
    if result['latest_joint_deg']:
        for i in range(1, 8):
            name = f'joint{i}'
            if name in result['latest_joint_deg']:
                print(f'{name}: {result["latest_joint_deg"][name]:.3f} deg')
            else:
                print(f'{name}: N/A')
    else:
        print('No joint angle feedback found.')

    print('')
    print('---------- Motor Feedback from 0x251~0x257 ----------')
    if result['latest_motor']:
        for i in range(1, 8):
            name = f'joint{i}'
            if name in result['latest_motor']:
                m = result['latest_motor'][name]
                print(
                    f'{name}: '
                    f'speed={m["speed_rad_s"]:.3f} rad/s, '
                    f'current={m["current_a"]:.3f} A, '
                    f'position={m["position_rad"]:.3f} rad '
                    f'({m["position_deg"]:.3f} deg)'
                )
            else:
                print(f'{name}: N/A')
    else:
        print('No motor feedback found.')

    print('')
    print('Analysis finished.')
    print('=========================================')


if __name__ == '__main__':
    main()

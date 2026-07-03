import time
import math
import argparse

from pyAgxArm import create_agx_arm_config, AgxArmFactory, ArmModel, NeroFW


def wait_for_joint_angles(robot, timeout=5.0):
    start_t = time.monotonic()

    while time.monotonic() - start_t < timeout:
        ja = robot.get_joint_angles()
        if ja is not None and ja.msg is not None and len(ja.msg) == 7:
            joints = list(ja.msg)

            # 避免刚启动时误读到全 0
            if max(abs(x) for x in joints) > 1e-6:
                return joints

        time.sleep(0.05)

    raise RuntimeError("超时：没有读取到有效关节角。")


def wait_motion_done(robot, timeout=5.0):
    start_t = time.monotonic()

    while time.monotonic() - start_t < timeout:
        status = robot.get_arm_status()

        if status is not None:
            try:
                # motion_status == 0 通常表示运动完成/空闲
                if status.msg.motion_status == 0:
                    return True
            except Exception:
                pass

        time.sleep(0.1)

    return False


def print_joints(title, joints):
    print("")
    print(title)
    for i, value in enumerate(joints, start=1):
        print(f"J{i}: {math.degrees(value): .3f} deg    {value: .6f} rad")


def main():
    parser = argparse.ArgumentParser(description="NERO SDK 单关节小步控制测试")
    parser.add_argument("--joint", type=int, default=1, help="关节编号，1~7，默认 1")
    parser.add_argument("--delta-deg", type=float, default=0.5, help="增量角度，单位 deg，默认 0.5")
    parser.add_argument("--speed", type=int, default=5, help="速度百分比，默认 5")
    args = parser.parse_args()

    if args.joint < 1 or args.joint > 7:
        raise ValueError("joint 必须在 1~7 之间。")

    if abs(args.delta_deg) > 2.0:
        raise ValueError("安全限制：单次增量不能超过 2 deg。")

    if args.speed < 1 or args.speed > 10:
        raise ValueError("安全限制：首次测试速度建议在 1~10 之间。")

    print("====================================")
    print(" NERO SDK 单关节小步控制测试")
    print("====================================")
    print("注意：")
    print("1. 本脚本会向真实机械臂发送 move_j 控制命令。")
    print("2. 只在当前关节角基础上做小幅增量运动。")
    print("3. 不调用 reset，不调用 disable，不调用回零。")
    print("4. 请确认机械臂周围无人、急停可用、速度较低。")
    print("")

    confirm = input("确认安全后输入 YES 继续，其它任意输入退出：")
    if confirm.strip() != "YES":
        print("已取消。")
        return

    cfg = create_agx_arm_config(
        robot=ArmModel.NERO,
        firmeware_version=NeroFW.DEFAULT,
        interface="socketcan",
        channel="can0",
    )

    robot = AgxArmFactory.create_arm(cfg)
    robot.connect()

    print("SDK 连接成功。")

    current_joints = wait_for_joint_angles(robot)
    print_joints("当前关节角：", current_joints)

    target_joints = current_joints.copy()
    joint_index = args.joint - 1
    target_joints[joint_index] += math.radians(args.delta_deg)

    print_joints(
        f"目标关节角：J{args.joint} 增量 {args.delta_deg} deg",
        target_joints
    )

    confirm2 = input("确认发送 move_j 指令？输入 MOVE 继续，其它任意输入退出：")
    if confirm2.strip() != "MOVE":
        print("已取消。")
        return

    print("正在使能机械臂...")
    start_t = time.monotonic()
    while not robot.enable():
        if time.monotonic() - start_t > 3.0:
            raise RuntimeError("使能超时。请检查机械臂状态、急停、报错和 Web 页面。")
        time.sleep(0.05)

    print(f"设置速度百分比：{args.speed}%")
    robot.set_speed_percent(args.speed)

    print("发送 move_j 小步控制指令...")
    robot.move_j(target_joints)

    finished = wait_motion_done(robot, timeout=5.0)
    if finished:
        print("运动完成。")
    else:
        print("等待运动完成超时，请观察机械臂是否已经停止。")

    time.sleep(0.5)

    after_joints = wait_for_joint_angles(robot)
    print_joints("运动后关节角：", after_joints)

    print("")
    print("测试结束。")


if __name__ == "__main__":
    main()

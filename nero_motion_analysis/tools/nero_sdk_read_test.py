import time
from pyAgxArm import create_agx_arm_config, AgxArmFactory, ArmModel, NeroFW


def main():
    print("NERO SDK 只读连接测试")
    print("注意：本脚本不发送运动命令，不调用 move_j / move_p / move_l。")

    cfg = create_agx_arm_config(
        robot=ArmModel.NERO,
        firmeware_version=NeroFW.V112,
        interface="socketcan",
        channel="can0",
    )

    print("创建配置：", cfg)

    robot = AgxArmFactory.create_arm(cfg)
    robot.connect()

    print("连接成功")
    print("通道：", robot.get_channel())

    for i in range(10):
        print("")
        print("第", i + 1, "次读取")

        try:
            print("固件信息：", robot.get_firmware())
        except Exception as e:
            print("读取固件失败：", e)

        try:
            print("机械臂状态：", robot.get_arm_status())
        except Exception as e:
            print("读取机械臂状态失败：", e)

        try:
            print("关节角：", robot.get_joint_angles())
        except Exception as e:
            print("读取关节角失败：", e)

        try:
            print("末端法兰位姿：", robot.get_flange_pose())
        except Exception as e:
            print("读取末端法兰位姿失败：", e)

        time.sleep(0.5)

    print("")
    print("只读测试结束")


if __name__ == "__main__":
    main()
    

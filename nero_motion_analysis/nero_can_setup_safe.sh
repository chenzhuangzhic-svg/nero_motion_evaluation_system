#!/bin/bash

echo "============================================================"
echo "              NERO CAN 实验前安全初始化"
echo "============================================================"
echo ""
echo "重要提醒："
echo "1. 本脚本会执行 can0 down/up，会中断 CAN 通信。"
echo "2. 不要在机械臂运动过程中执行。"
echo "3. 不要在机械臂悬空、危险姿态、正在保持姿态异常时执行。"
echo "4. 如果机械臂已经使能并处于危险姿态，请先人工确认安全。"
echo ""

read -p "确认机械臂安全静止后，输入 YES 继续，其它输入退出： " confirm

if [ "$confirm" != "YES" ]; then
    echo "已取消 CAN 初始化。"
    exit 0
fi

echo ""
echo "[1] 停止可能占用 can0 的常见程序..."
pkill -f candump 2>/dev/null
pkill -f nero_real_joint_state_publisher 2>/dev/null
pkill -f nero_sdk_motion_recorder 2>/dev/null
pkill -f nero_sdk_jog_test 2>/dev/null
pkill -f motion_recorder 2>/dev/null

echo ""
echo "[2] 检查 USB-CAN 是否连接到 Ubuntu..."
lsusb | grep -iE "OpenMoko|candle|CAN"

if [ $? -ne 0 ]; then
    echo ""
    echo "没有检测到 USB-CAN。"
    echo "请在 VMware 中执行："
    echo "虚拟机 -> 可移动设备 -> OpenMoko/candleLight USB-CAN -> 连接到此虚拟机"
    exit 1
fi

echo ""
echo "[3] 检查 CAN 网口..."
ip -br link | grep can

CAN_IF="can0"

if ip -br link | grep -q "can1"; then
    echo ""
    echo "检测到 can1，准备改名为 can0..."
    sudo ip link set can1 down
    sudo ip link set can1 name can0
    CAN_IF="can0"
fi

if ! ip link show can0 >/dev/null 2>&1; then
    echo ""
    echo "未找到 can0。尝试加载 gs_usb 驱动..."
    sudo modprobe gs_usb
fi

if ! ip link show can0 >/dev/null 2>&1; then
    echo ""
    echo "仍未找到 can0。请拔插 USB-CAN，并在 VMware 中重新连接到 Ubuntu。"
    exit 1
fi

echo ""
echo "[4] 当前 can0 状态："
ip -details link show can0

echo ""
echo "[5] 配置 can0，波特率 1000000..."
echo "注意：如果这里出现 RTNETLINK answers: Connection timed out，说明 USB-CAN/VMware 透传或 gs_usb 驱动卡住。"
echo ""

sudo ip link set can0 down

echo "can0 已设为 DOWN。"

sudo ip link set can0 type can bitrate 1000000

if [ $? -ne 0 ]; then
    echo ""
    echo "设置波特率失败。"
    echo "常见原因："
    echo "1. USB-CAN 驱动卡住。"
    echo "2. VMware USB 透传异常。"
    echo "3. 设备刚掉线后没有恢复。"
    echo ""
    echo "建议操作："
    echo "1. 拔掉 USB-CAN，等待 10 秒。"
    echo "2. 重新插入 USB-CAN。"
    echo "3. VMware 里重新连接到 Ubuntu。"
    echo "4. 再运行本脚本。"
    echo "5. 如果还失败，关闭 Ubuntu 虚拟机后重新打开。"
    exit 1
fi

echo "波特率设置完成。"

sudo ip link set can0 up

if [ $? -ne 0 ]; then
    echo ""
    echo "can0 启动失败。"
    echo "如果出现 timeout，请拔插 USB-CAN 或关机重开虚拟机。"
    exit 1
fi

echo ""
echo "[6] can0 配置结果："
ip -details link show can0

echo ""
echo "[7] 尝试读取 5 秒 CAN 数据..."
echo "如果没有数据，请在网页端点一次顶部 CAN 按钮，开启外网 CAN 推送。"
echo ""

timeout 5 candump can0

echo ""
echo "============================================================"
echo "CAN 初始化流程结束。"
echo "如果上方能看到 2A1、2A5、2A6、2A7、2A9 等帧，说明 CAN 恢复成功。"
echo "如果 can0 是 ERROR-ACTIVE 但 RX packets 仍为 0，请检查网页 CAN 推送和 CAN_H/CAN_L/GND 接线。"
echo "============================================================"

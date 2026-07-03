#!/bin/bash

echo "===================================="
echo " NERO CAN 状态检查"
echo "===================================="

echo ""
echo "[1] 检查 USB-CAN 是否连接到 Ubuntu..."
lsusb | grep -iE "OpenMoko|candle|CAN" || echo "未在 lsusb 中明显看到 USB-CAN"

echo ""
echo "[2] 检查 can0 是否存在..."
if ! ip link show can0 > /dev/null 2>&1; then
    echo "can0 不存在。请检查 VMware 是否把 USB-CAN 连接到 Ubuntu。"
    exit 1
fi

echo "can0 存在。"

echo ""
echo "[3] can0 详细状态："
ip -details link show can0

echo ""
echo "[4] CAN 收发统计："
ip -s -details link show can0

echo ""
echo "[5] 尝试读取 5 秒 CAN 数据："
echo "如果没有任何输出，通常说明网页 CAN 推送没开，或接线/推送状态异常。"
timeout 5 candump can0

echo ""
echo "检查结束。"

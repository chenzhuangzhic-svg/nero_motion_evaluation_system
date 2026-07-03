#!/bin/bash

echo "=============================================="
echo " NERO Real Robot Recording System"
echo "=============================================="

source ~/ros2_ws/install/setup.bash

echo ""
echo "Step 1: Check CAN interface"
echo "----------------------------------------------"

if ! ip link show can0 > /dev/null 2>&1; then
    echo "[ERROR] can0 not found."
    echo "Please connect USB-CAN adapter to Ubuntu first."
    exit 1
fi

ip -details link show can0

echo ""
echo "If can0 is not UP, please run:"
echo "sudo ip link set can0 down"
echo "sudo ip link set can0 type can bitrate 1000000 restart-ms 100"
echo "sudo ip link set can0 up"
echo ""

read -p "Press Enter to start real robot recording..."

echo ""
echo "Step 2: Start real robot recording"
echo "----------------------------------------------"
echo "Recording real robot data. Press Ctrl+C to stop."
echo ""

ros2 launch nero_motion_analysis real_robot_record.launch.py

echo ""
echo "Step 3: Generate report from latest CSV"
echo "----------------------------------------------"

ros2 run nero_motion_analysis generate_motion_report
ros2 run nero_motion_analysis generate_html_report
ros2 run nero_motion_analysis generate_experiment_index

echo ""
echo "Step 4: Open latest report"
echo "----------------------------------------------"

latest_report=$(ls -td ~/ros2_ws/src/nero_motion_analysis/results/report_* 2>/dev/null | head -n 1)

if [ -z "$latest_report" ]; then
    echo "[ERROR] No report folder found."
    exit 1
fi

echo "Latest report:"
echo "$latest_report/report.html"

xdg-open "$latest_report/report.html"

echo ""
echo "Real robot recording finished."
echo "=============================================="

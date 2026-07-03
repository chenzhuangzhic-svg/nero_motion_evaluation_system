#!/bin/bash

echo "=============================================="
echo " NERO Auto Motion Experiment System"
echo "=============================================="

source ~/ros2_ws/install/setup.bash

echo ""
echo "Step 1: Start NERO auto motion test"
echo "The robot will move automatically."
echo "The system will stop recording automatically."
echo ""

# 自动实验动作是 40 秒，这里给 50 秒，留出启动和收尾时间
MOTION_TYPE=${1:-standard}

echo "Motion type: ${MOTION_TYPE}"

timeout --signal=SIGINT 50s ros2 launch nero_motion_analysis auto_test.launch.py motion_type:=${MOTION_TYPE}

echo ""
echo "Step 2: Generate motion analysis report"
echo ""

ros2 run nero_motion_analysis generate_motion_report

echo ""
echo "Step 3: Generate HTML report"
echo ""

ros2 run nero_motion_analysis generate_html_report

echo ""
echo "Step 4: Generate experiment index"
echo ""

ros2 run nero_motion_analysis generate_experiment_index

echo ""
echo "Step 5: Open latest HTML report"
echo ""

latest_report=$(ls -td ~/ros2_ws/src/nero_motion_analysis/results/report_* | head -n 1)

echo "Latest report folder:"
echo "$latest_report"

xdg-open "$latest_report/report.html"

echo ""
echo "Auto experiment finished."
echo "=============================================="

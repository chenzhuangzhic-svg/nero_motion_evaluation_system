#!/bin/bash

echo "=============================================="
echo " NERO Motion Performance Evaluation System"
echo "=============================================="

source ~/ros2_ws/install/setup.bash

echo ""
echo "Step 1: Start NERO model and motion recorder"
echo "After recording, press Ctrl + C in this terminal."
echo ""

ros2 launch nero_motion_analysis record_system.launch.py

echo ""
echo "Step 2: Generate motion analysis report"
echo ""

ros2 run nero_motion_analysis generate_motion_report

echo ""
echo "Step 3: Generate HTML report"
echo ""

ros2 run nero_motion_analysis generate_html_report

echo ""
echo "Step 4: Open latest report"
echo ""

latest_report=$(ls -td ~/ros2_ws/src/nero_motion_analysis/results/report_* | head -n 1)

echo "Latest report folder:"
echo "$latest_report"

xdg-open "$latest_report/report.html"

echo ""
echo "Experiment finished."s

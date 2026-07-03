#!/bin/bash

# NERO 机械臂运动性能评估系统菜单
# Version: V0.7
# 功能：仿真实验、真实机械臂实验、CAN 检查、报告生成、系统备份、上位机监测界面

WORKSPACE_DIR="$HOME/ros2_ws"
PACKAGE_DIR="$HOME/ros2_ws/src/nero_motion_analysis"

source_ros()
{
    if [ -f "$WORKSPACE_DIR/install/setup.bash" ]; then
        source "$WORKSPACE_DIR/install/setup.bash"
    else
        echo "未找到 ROS2 工作空间安装文件：$WORKSPACE_DIR/install/setup.bash"
        echo "请先进入 ~/ros2_ws 并执行 colcon build。"
        return 1
    fi
}

pause_screen()
{
    echo ""
    read -p "按 Enter 返回主菜单..."
}

show_title()
{
    clear
    echo "============================================================"
    echo "              NERO 机械臂运动性能评估系统"
    echo "============================================================"
    echo " 当前版本：V0.7 上位机监测界面准备版"
    echo " 工作空间：$WORKSPACE_DIR"
    echo " 软件包目录：$PACKAGE_DIR"
    echo "============================================================"
    echo ""
}

show_menu()
{
    echo "---------------------- 基础功能 ----------------------"
    echo " 1. 系统自检"
    echo " 2. 查看系统版本信息"
    echo ""
    echo "---------------------- 仿真实验 ----------------------"
    echo " 3. 打开仿真模型显示界面 RViz"
    echo " 4. 运行自动仿真实验"
    echo ""
    echo "---------------------- 真实机械臂 ----------------------"
    echo " 5. 检查 CAN 状态"
    echo " 6. 实验前初始化 CAN"
    echo " 7. 启动真实机械臂 RViz 同步显示"
    echo " 8. 运行真实机械臂数据记录实验"
    echo " 9. 启动 V0.7 上位机监测界面"
    echo ""
    echo "---------------------- 报告生成 ----------------------"
    echo "10. 生成运动分析图表和汇总数据"
    echo "11. 生成中文 HTML 报告"
    echo "12. 生成实验总表"
    echo "13. 生成多次实验对比报告"
    echo "14. 打开最新 HTML 报告"
    echo ""
    echo "---------------------- 系统维护 ----------------------"
    echo "15. 备份当前系统"
    echo "16. 恢复系统备份"
    echo ""
    echo " 0. 退出"
    echo ""
    echo "============================================================"
}

open_latest_report()
{
    latest_report=$(find "$PACKAGE_DIR/results" -maxdepth 2 -name "report.html" 2>/dev/null | sort | tail -n 1)

    if [ -z "$latest_report" ]; then
        echo "没有找到 report.html。"
        echo "请先生成运动报告和 HTML 报告。"
    else
        echo "正在打开最新报告："
        echo "$latest_report"
        xdg-open "$latest_report" >/dev/null 2>&1 &
    fi
}

run_can_status()
{
    if [ -f "$PACKAGE_DIR/nero_can_status.sh" ]; then
        "$PACKAGE_DIR/nero_can_status.sh"
    else
        echo "未找到 CAN 状态检查脚本："
        echo "$PACKAGE_DIR/nero_can_status.sh"
        echo ""
        echo "请先创建 nero_can_status.sh。"
    fi
}

run_can_setup()
{
    if [ -f "$PACKAGE_DIR/nero_can_setup_safe.sh" ]; then
        "$PACKAGE_DIR/nero_can_setup_safe.sh"
    else
        echo "未找到 CAN 初始化脚本："
        echo "$PACKAGE_DIR/nero_can_setup_safe.sh"
        echo ""
        echo "请先创建 nero_can_setup_safe.sh。"
    fi
}

while true
do
    show_title
    show_menu

    read -p "请输入选项编号： " choice
    echo ""

    case $choice in
        1)
            echo "正在运行系统自检..."
            source_ros && ros2 run nero_motion_analysis system_check
            pause_screen
            ;;

        2)
            echo "正在查看系统版本信息..."
            if [ -f "$PACKAGE_DIR/VERSION.txt" ]; then
                cat "$PACKAGE_DIR/VERSION.txt"
            else
                echo "未找到 VERSION.txt。"
            fi
            pause_screen
            ;;

        3)
            echo "正在打开仿真模型显示界面 RViz..."
            echo "说明：该模式主要用于查看 URDF 模型和仿真姿态，不连接真实机械臂。"
            source_ros && ros2 launch nero_description display.launch.py
            pause_screen
            ;;

        4)
            echo "正在运行自动仿真实验..."
            source_ros && ros2 launch nero_motion_analysis auto_test.launch.py
            pause_screen
            ;;

        5)
            echo "正在检查 CAN 状态..."
            echo "说明：该功能只检查 CAN，不会向机械臂发送运动命令。"
            run_can_status
            pause_screen
            ;;

        6)
            echo "准备初始化 CAN。"
            echo "注意：请确认机械臂已经稳定，不在运动。"
            echo "不要在机械臂使能运动过程中执行该功能。"
            run_can_setup
            pause_screen
            ;;

        7)
            echo "正在启动真实机械臂 RViz 同步显示..."
            echo "说明：该模式会读取 CAN 反馈并发布 /joint_states，不发送运动命令。"
            source_ros && ros2 launch nero_motion_analysis real_robot_display.launch.py
            pause_screen
            ;;

        8)
            echo "正在运行真实机械臂数据记录实验..."
            echo "说明：按 Enter 后开始记录，Ctrl+C 后停止记录并生成报告。"
            if [ -f "$PACKAGE_DIR/run_real_robot_record.sh" ]; then
                "$PACKAGE_DIR/run_real_robot_record.sh"
            else
                echo "未找到真实记录脚本：$PACKAGE_DIR/run_real_robot_record.sh"
            fi
            pause_screen
            ;;

        9)
            echo "正在启动 V0.7 上位机监测界面..."
            echo "说明：该界面只显示状态，不发送运动控制命令。"
            echo "请先确认 /joint_states 已经正常发布。"
            source_ros && ros2 run nero_motion_analysis nero_monitor_panel
            pause_screen
            ;;

        10)
            echo "正在生成运动分析图表和汇总数据..."
            source_ros && ros2 run nero_motion_analysis generate_motion_report
            pause_screen
            ;;

        11)
            echo "正在生成中文 HTML 报告..."
            source_ros && ros2 run nero_motion_analysis generate_html_report
            pause_screen
            ;;

        12)
            echo "正在生成实验总表..."
            source_ros && ros2 run nero_motion_analysis generate_experiment_index
            pause_screen
            ;;

        13)
            echo "正在生成多次实验对比报告..."
            source_ros && ros2 run nero_motion_analysis generate_experiment_comparison
            pause_screen
            ;;

        14)
            echo "正在打开最新 HTML 报告..."
            open_latest_report
            pause_screen
            ;;

        15)
            echo "正在备份当前系统..."
            if [ -f "$PACKAGE_DIR/backup_nero_system.sh" ]; then
                "$PACKAGE_DIR/backup_nero_system.sh"
            else
                echo "未找到备份脚本：$PACKAGE_DIR/backup_nero_system.sh"
            fi
            pause_screen
            ;;

        16)
            echo "正在恢复系统备份..."
            if [ -f "$PACKAGE_DIR/restore_nero_system.sh" ]; then
                "$PACKAGE_DIR/restore_nero_system.sh"
            else
                echo "未找到恢复脚本：$PACKAGE_DIR/restore_nero_system.sh"
            fi
            pause_screen
            ;;

        0)
            echo "已退出 NERO 机械臂运动性能评估系统菜单。"
            exit 0
            ;;

        *)
            echo "输入无效，请重新选择。"
            pause_screen
            ;;
    esac

done

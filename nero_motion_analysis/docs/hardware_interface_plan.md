# NERO 运动性能评估系统真实硬件接入方案

## 1. 文档目的

本文档用于说明 NERO 运动性能评估系统在真实机械臂硬件到位后的接入思路。

当前系统处于仿真原型阶段，已完成基于 ROS2、URDF/Xacro、TF 和 joint_states 的运动数据采集、轨迹分析、速度分析、工作空间分析和实验报告生成。

真实机械臂到位后，系统应尽量保持现有分析模块不变，仅替换数据来源和控制接口。

---

## 2. 当前仿真阶段数据流

当前系统的数据流如下：

```text
手动模式：
joint_state_publisher_gui
        ↓
/joint_states
        ↓
robot_state_publisher
        ↓
TF: base_link → gripper_base
        ↓
motion_recorder
        ↓
CSV + metadata
        ↓
generate_motion_report
        ↓
generate_html_report
        ↓
experiment_index / experiment_comparison

自动模式：
auto_joint_motion_player
        ↓
/joint_states
        ↓
robot_state_publisher
        ↓
TF: base_link → gripper_base
        ↓
motion_recorder
        ↓
CSV + metadata
        ↓
分析报告

当前自动模式支持的测试类型包括：
standard：标准综合测试
workspace：工作空间测试
speed：速度测试
posture：姿态变化测试

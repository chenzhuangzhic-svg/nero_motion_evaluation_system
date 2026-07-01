# NERO Motion Performance Evaluation System

本仓库用于保存 NERO 机械臂运动性能评估系统的 ROS2 仿真原型源码。

当前版本：V0.5

## 当前功能

- NERO 机械臂模型显示
- 手动实验模式
- 自动实验模式
- 预设测试类型：standard、workspace、speed、posture
- 运动数据采集
- 末端轨迹分析
- 末端线速度分析
- 末端角速度分析
- 工作空间分析
- HTML 实验报告生成
- 实验总表生成
- 多次实验对比分析
- 系统自检
- 桌面快捷方式
- 备份与恢复
- 真实硬件接入方案文档

## 当前阶段说明

当前系统为 ROS2 仿真验证原型，主要用于真实 NERO 机械臂到位前的软件流程开发和测试方法验证。

当前结果不代表真实机械臂实物性能。后续接入真实机械臂后，需要将数据来源由 simulation 切换为 real_robot，并进一步开展负载测试、重复定位精度测试、末端位姿误差测试和动捕对比测试。

## 源码包

源码压缩包：

nero_motion_system_V0.5_source.zip
